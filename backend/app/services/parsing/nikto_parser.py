"""
Parses Nikto's `-Format xml` output into ParsedFinding records. Nikto
findings are informational/passive web-server checks -- they still enter
the same pending-verification queue as anything else, since Nikto is
prone to false positives on custom server configurations.
"""
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

from app.services.parsing.base import ParsedAsset, ParsedFinding, ParseResult


def parse_nikto_xml(xml_content: str) -> ParseResult:
    result = ParseResult()

    try:
        root = ET.fromstring(xml_content)
    except ET.ParseError as e:
        result.parse_errors.append(f"Malformed Nikto XML: {e}")
        return result

    for scan_el in root.findall("scandetails"):
        ip_address = scan_el.get("targetip")
        hostname = scan_el.get("targethostname")
        port = scan_el.get("targetport")

        asset = ParsedAsset(ip_address=ip_address, hostname=hostname)

        for item_el in scan_el.findall("item"):
            description_el = item_el.find("description")
            uri_el = item_el.find("uri")
            description = (description_el.text or "").strip() if description_el is not None else ""
            uri = (uri_el.text or "").strip() if uri_el is not None else None

            if not description:
                continue

            result.findings.append(
                ParsedFinding(
                    asset=asset,
                    title=description[:250],
                    description=description,
                    port=int(port) if port and port.isdigit() else None,
                    protocol="tcp",
                    endpoint=uri,
                    source_tool="nikto",
                    source_rule_id=item_el.get("osvdbid") or item_el.get("id"),
                    raw_evidence=description,
                    observed_at=datetime.now(timezone.utc),
                )
            )

    return result
