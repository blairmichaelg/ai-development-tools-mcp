from dataclasses import dataclass
from typing import Literal


@dataclass
class CodeIssue:
    """Represents a single code issue found by a linter."""
    line: int
    column: int
    severity: Literal["info", "warning", "error"]
    rule_id: str
    description: str
