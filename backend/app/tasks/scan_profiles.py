"""
Named safe scan profiles.

CRITICAL SECURITY INVARIANT: profile flag lists here are the ONLY source
of command-line arguments ever passed to a scanning tool. The API layer
accepts a `profile_name` string and looks it up here -- it never accepts
raw flags from a client. This is what prevents command injection and
keeps every scan run reproducible and auditable (see proposal Section 11:
"parameterized subprocess arguments -- never raw string concatenation").
"""
from app.models.enums import ScanTool

# Each profile maps to a fixed argument list. `{target}` is substituted
# with ONE validated target at a time by the task runner -- targets are
# never interpolated into a shell string.
NMAP_PROFILES: dict[str, list[str]] = {
    "safe-discovery": ["-sV", "-T3", "--top-ports", "100", "-Pn"],
    "safe-full-tcp": ["-sV", "-sC", "--script=safe", "-T3", "-p-", "-Pn", "--host-timeout", "10m"],
}

NIKTO_PROFILES: dict[str, list[str]] = {
    "passive-web": ["-Tuning", "1,2,3,5,7", "-nointeractive"],
}

ZAP_BASELINE_PROFILES: dict[str, list[str]] = {
    "zap-baseline-passive": ["-a"],  # -a: include alpha passive rules; baseline script is inherently passive/non-destructive
}


def get_profile_args(tool: ScanTool, profile_name: str) -> list[str]:
    table = {
        ScanTool.NMAP: NMAP_PROFILES,
        ScanTool.NIKTO: NIKTO_PROFILES,
        ScanTool.ZAP_BASELINE: ZAP_BASELINE_PROFILES,
    }[tool]

    if profile_name not in table:
        raise ValueError(
            f"Unknown or disallowed scan profile '{profile_name}' for tool '{tool.value}'. "
            f"Allowed profiles: {list(table.keys())}"
        )
    return list(table[profile_name])  # return a copy
