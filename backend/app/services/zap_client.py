"""
OWASP ZAP baseline scan client.

BUG FIX: the worker image deliberately does NOT bundle a local
`zap-baseline.py` binary (see Dockerfile.worker's comment: ZAP is run via
the official `zaproxy/zap-stable` container instead, to use its own
maintained image rather than a stale local copy). But `tasks/scan_tasks.py`
was calling `subprocess.run(["zap-baseline.py", ...])` directly in the
worker container regardless -- that binary was never present there, so
every ZAP_BASELINE scan job failed immediately with "Scan tool binary not
found in worker image". Nothing ever actually drove the `zap` daemon
container docker-compose.yml stands up.

This module is the missing piece: it talks to the ZAP daemon over its REST
API (the `zap` service in docker-compose, reachable at ZAP_API_URL) and
performs the same non-destructive, passive-only baseline scan that
`zap-baseline.py` would: spider the target to discover URLs, wait for the
passive scanner to finish analyzing everything the spider found, then read
back the alerts. No active/attack scan module is ever invoked here.

The result is written to `output_path` reshaped into the same
`{"site": [{"@name": ..., "alerts": [...]}]}` structure zap-baseline.py's
`-J` flag produces, so `services/parsing/zap_parser.py` can parse it
completely unchanged.
"""
import json
import time

import httpx

from app.core.config import get_settings

settings = get_settings()


class ZapClientError(Exception):
    """Raised when the ZAP daemon can't be reached or returns an error."""


def run_zap_baseline(target: str, output_path: str, timeout_seconds: int = 900) -> None:
    base_url = settings.ZAP_API_URL

    try:
        with httpx.Client(base_url=base_url, timeout=30.0) as client:
            spider_resp = client.get("/JSON/spider/action/scan/", params={"url": target})
            spider_resp.raise_for_status()
            scan_id = spider_resp.json()["scan"]

            deadline = time.monotonic() + timeout_seconds

            # Wait for the spider to finish discovering URLs.
            while time.monotonic() < deadline:
                status_resp = client.get("/JSON/spider/view/status/", params={"scanId": scan_id})
                status_resp.raise_for_status()
                if int(status_resp.json()["status"]) >= 100:
                    break
                time.sleep(2)
            else:
                raise ZapClientError(f"Spider on {target} did not finish within {timeout_seconds}s")

            # Wait for the passive scanner to drain its queue -- this is
            # what makes it a *passive* baseline scan: we never trigger
            # ZAP's active scan module.
            while time.monotonic() < deadline:
                pending_resp = client.get("/JSON/pscan/view/recordsToScan/")
                pending_resp.raise_for_status()
                if int(pending_resp.json()["recordsToScan"]) == 0:
                    break
                time.sleep(2)
            else:
                raise ZapClientError(f"Passive scan queue for {target} did not drain within {timeout_seconds}s")

            alerts_resp = client.get("/JSON/core/view/alerts/", params={"baseurl": target})
            alerts_resp.raise_for_status()
            alerts = alerts_resp.json().get("alerts", [])

    except httpx.HTTPError as e:
        raise ZapClientError(f"Could not reach ZAP daemon at {base_url}: {e}") from e

    report = {
        "site": [
            {
                "@name": target,
                "alerts": [
                    {
                        "name": alert.get("alert", "Unnamed ZAP alert"),
                        "desc": alert.get("description", ""),
                        "cweid": alert.get("cweid"),
                        "pluginid": alert.get("pluginId"),
                        "instances": [{"uri": alert["url"]}] if alert.get("url") else [],
                    }
                    for alert in alerts
                ],
            }
        ]
    }

    with open(output_path, "w") as f:
        json.dump(report, f)
