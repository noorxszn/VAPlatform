"""
Parses Nmap's `-oX` XML output into ParsedFinding records.

Note on XML safety: Python's stdlib `xml.etree.ElementTree` (backed by
expat) does not resolve external entities by default, so it isn't
vulnerable to classic XXE the way `lxml` can be if misconfigured. This
output is also produced by our own scan tasks, not accepted from an
untrusted upload, but we still avoid `lxml.etree.parse` here on principle.
"""
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from typing import Optional

from app.services.parsing.base import ParsedAsset, ParsedFinding, ParseResult

CVE_PATTERN = re.compile(r"CVE-\d{4}-\d{4,7}")


def _extract_cve_and_score(script_output: str) -> tuple[Optional[str], Optional[float]]:
    """
    Vuln-detection scripts (vulners, vulscan, etc.) print CVE IDs and often
    a CVSS score inline in their free-text output. This is a best-effort
    extraction, not a guarantee -- confirmed CVE mapping should still be
    reviewed by an analyst, which is exactly what the verification queue
    is for.
    """
    cve_match = CVE_PATTERN.search(script_output)
    cve_id = cve_match.group(0) if cve_match else None

    score = None
    # Exclude matches that are part of a longer dotted version number
    # (e.g. the "2.3" inside "vsftpd:2.3.4") by requiring the digit-dot-digit
    # not be immediately preceded or followed by another ".digit".
    for score_match in re.finditer(r"(?<!\d\.)\b(\d{1,2}\.\d)\b(?!\.\d)", script_output):
        try:
            candidate = float(score_match.group(1))
        except ValueError:
            continue
        if 0.0 <= candidate <= 10.0:
            score = candidate  # keep the last plausible match; CVSS scores
            # in vulners/vulscan output typically appear after the CVE id,
            # so later matches are more likely to be the actual score.

    return cve_id, score


def parse_nmap_xml(xml_content: str) -> ParseResult:
    result = ParseResult()

    try:
        root = ET.fromstring(xml_content)
    except ET.ParseError as e:
        result.parse_errors.append(f"Malformed Nmap XML: {e}")
        return result

    for host_el in root.findall("host"):
        address_el = host_el.find("address")
        ip_address = address_el.get("addr") if address_el is not None else None

        hostname_el = host_el.find("hostnames/hostname")
        hostname = hostname_el.get("name") if hostname_el is not None else None

        os_match_el = host_el.find("os/osmatch")
        operating_system = os_match_el.get("name") if os_match_el is not None else None

        asset = ParsedAsset(ip_address=ip_address, hostname=hostname, operating_system=operating_system)

        if ip_address is None and hostname is None:
            result.parse_errors.append("Host entry with no address or hostname skipped")
            continue

        ports_el = host_el.find("ports")
        if ports_el is None:
            continue

        for port_el in ports_el.findall("port"):
            state_el = port_el.find("state")
            if state_el is None or state_el.get("state") != "open":
                continue  # only open ports produce findings

            port_num = int(port_el.get("portid", 0))
            protocol = port_el.get("protocol", "tcp")

            service_el = port_el.find("service")
            service_name = service_el.get("name") if service_el is not None else "unknown"
            product = service_el.get("product") if service_el is not None else None
            version = service_el.get("version") if service_el is not None else None

            service_desc = " ".join(filter(None, [product, version])) or service_name

            # Baseline finding: an open port with a fingerprinted service.
            # This is informational unless a script below upgrades it.
            base_title = f"Open port {port_num}/{protocol} ({service_name})"
            base_description = f"Service detected: {service_desc}" if service_desc else "Service fingerprint unavailable."

            # Look for vuln-detection script output on this port (e.g. vulners, vulscan, http-vuln-*)
            script_findings_added = False
            for script_el in port_el.findall("script"):
                script_id = script_el.get("id", "")
                script_output = script_el.get("output", "")
                cve_id, cvss_score = _extract_cve_and_score(script_output)

                if cve_id:
                    result.findings.append(
                        ParsedFinding(
                            asset=asset,
                            title=f"{script_id}: {cve_id} on {service_name} ({port_num}/{protocol})",
                            description=script_output[:2000],
                            port=port_num,
                            protocol=protocol,
                            source_tool="nmap",
                            source_rule_id=script_id,
                            cve_id=cve_id,
                            cvss_score=cvss_score,
                            raw_evidence=script_output,
                            observed_at=datetime.now(timezone.utc),
                        )
                    )
                    script_findings_added = True

            if not script_findings_added:
                result.findings.append(
                    ParsedFinding(
                        asset=asset,
                        title=base_title,
                        description=base_description,
                        port=port_num,
                        protocol=protocol,
                        source_tool="nmap",
                        source_rule_id="open-port-discovery",
                        raw_evidence=ET.tostring(port_el, encoding="unicode"),
                        observed_at=datetime.now(timezone.utc),
                    )
                )

    return result
