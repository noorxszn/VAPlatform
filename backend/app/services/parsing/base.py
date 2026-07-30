"""
Common intermediate representation that every tool-specific parser
produces. Normalization/dedup logic downstream only ever deals with this
shape, so adding a new tool means writing one new parser function, not
touching the rest of the pipeline.
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class ParsedAsset:
    ip_address: Optional[str] = None
    hostname: Optional[str] = None
    operating_system: Optional[str] = None


@dataclass
class ParsedFinding:
    asset: ParsedAsset
    title: str
    description: str = ""
    port: Optional[int] = None
    protocol: Optional[str] = None
    endpoint: Optional[str] = None
    source_tool: str = ""
    source_rule_id: Optional[str] = None
    cve_id: Optional[str] = None
    cvss_score: Optional[float] = None
    raw_evidence: str = ""
    observed_at: Optional[datetime] = None


@dataclass
class ParseResult:
    findings: list = field(default_factory=list)  # list[ParsedFinding]
    parse_errors: list = field(default_factory=list)  # list[str]
