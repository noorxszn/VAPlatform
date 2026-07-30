"""
Pre-scan target validation.

This is the hard scope boundary described in the proposal (Section 9 / 19):
no scan job may be dispatched to Celery until every resolved target has
been checked against the project's AllowlistEntry records. An out-of-scope
target must halt the workflow and be recorded in the audit log -- it must
never silently be dropped or silently proceed.
"""
import ipaddress
from dataclasses import dataclass, field
from typing import List

from app.core.config import get_settings
from app.models.project import AllowlistEntry

settings = get_settings()


@dataclass
class ValidationResult:
    valid_targets: List[str] = field(default_factory=list)
    rejected_targets: List[str] = field(default_factory=list)

    @property
    def is_fully_valid(self) -> bool:
        return len(self.rejected_targets) == 0 and len(self.valid_targets) > 0


def _target_matches_entry(target: str, entry_value: str) -> bool:
    """
    Match a single resolved target against one allowlist entry value.
    Supports exact host/hostname match and CIDR containment for IPs.
    """
    if target == entry_value:
        return True
    try:
        network = ipaddress.ip_network(entry_value, strict=False)
        candidate = ipaddress.ip_address(target)
        return candidate in network
    except ValueError:
        # Not an IP/CIDR comparison (e.g. hostname or URL pattern) -- fall
        # back to exact match already checked above, plus simple suffix
        # match for hostnames like "*.lab.local"
        if entry_value.startswith("*.") and target.endswith(entry_value[1:]):
            return True
        return False


def validate_targets(requested_targets: List[str], allowlist_entries: List[AllowlistEntry]) -> ValidationResult:
    """
    Validate a list of requested scan targets against a project's allowlist.

    A target is valid only if it matches at least one non-exclusion entry
    AND does not match any exclusion entry. `ALLOW_UNLISTED_TARGETS` must
    remain False in all environments; it exists only so this invariant is
    explicit and auditable rather than implicit.
    """
    if settings.ALLOW_UNLISTED_TARGETS:  # pragma: no cover - safety guard, must never be True
        raise RuntimeError(
            "ALLOW_UNLISTED_TARGETS must never be enabled. Refusing to bypass allowlist validation."
        )

    allow_entries = [e.target for e in allowlist_entries if not e.is_exclusion]
    exclusion_entries = [e.target for e in allowlist_entries if e.is_exclusion]

    result = ValidationResult()

    for target in requested_targets:
        is_allowed = any(_target_matches_entry(target, entry) for entry in allow_entries)
        is_excluded = any(_target_matches_entry(target, entry) for entry in exclusion_entries)

        if is_allowed and not is_excluded:
            result.valid_targets.append(target)
        else:
            result.rejected_targets.append(target)

    return result
