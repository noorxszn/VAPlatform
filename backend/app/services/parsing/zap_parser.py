"""
Parses OWASP ZAP baseline's `-J` JSON report into ParsedFinding records.
ZAP baseline is passive-only by design (per proposal Section 11), so these
findings represent passive observations, not confirmed exploitable issues
-- same as everything else, they land in pending-verification.
"""
import json
from datetime import datetime, timezone

from app.services.parsing.base import ParsedAsset, ParsedFinding, ParseResult


def parse_zap_baseline_json(json_content: str) -> ParseResult:
    result = ParseResult()

    try:
        data = json.loads(json_content)
    except json.JSONDecodeError as e:
        result.parse_errors.append(f"Malformed ZAP baseline JSON: {e}")
        return result

    for site in data.get("site", []):
        site_name = site.get("@name", "")
        # ZAP reports the site as a URL; we don't have a resolved IP here,
        # so the asset is keyed on hostname only -- normalization_service
        # will match/create the Asset accordingly.
        hostname = site_name.replace("https://", "").replace("http://", "").split("/")[0]
        asset = ParsedAsset(hostname=hostname or None)

        for alert in site.get("alerts", []):
            name = alert.get("name", "Unnamed ZAP alert")
            desc = alert.get("desc", "")
            cwe_id = alert.get("cweid")
            instances = alert.get("instances", [])
            endpoint = instances[0].get("uri") if instances else None

            result.findings.append(
                ParsedFinding(
                    asset=asset,
                    title=name[:250],
                    description=desc[:2000],
                    endpoint=endpoint,
                    protocol="tcp",
                    source_tool="zap_baseline",
                    source_rule_id=str(alert.get("pluginid", cwe_id or "unknown")),
                    raw_evidence=json.dumps(alert)[:4000],
                    observed_at=datetime.now(timezone.utc),
                )
            )

    return result
