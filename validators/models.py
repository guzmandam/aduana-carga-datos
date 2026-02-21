from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Union


@dataclass(slots=True)
class ReferentialViolation:
    child_table: str
    parent_table: str
    reason: str
    row_index: Optional[int] = None
    row_line: Optional[int] = None
    fk_values: Dict[str, Any] = field(default_factory=dict)
    message: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class BusinessViolation:
    file_id: str
    rule_name: str
    severity: str
    message: str
    row_index: Optional[int] = None
    row_line: Optional[int] = None
    column: Optional[str] = None
    value: Any = None
    details: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


Violation = Union[ReferentialViolation, BusinessViolation]


@dataclass(slots=True)
class ValidationReport:
    phase: str = "referential"
    violations: List[Violation] = field(default_factory=list)

    @property
    def total_violations(self) -> int:
        return len(self.violations)

    @property
    def has_violations(self) -> bool:
        return self.total_violations > 0

    @property
    def violations_by_table(self) -> Dict[str, int]:
        counts: Dict[str, int] = {}
        for violation in self.violations:
            table_id = self._table_key(violation)
            counts[table_id] = counts.get(table_id, 0) + 1
        return counts

    @property
    def error_count(self) -> int:
        total = 0
        for violation in self.violations:
            severity = getattr(violation, "severity", "error")
            if severity == "error":
                total += 1
        return total

    @property
    def warning_count(self) -> int:
        total = 0
        for violation in self.violations:
            severity = getattr(violation, "severity", "error")
            if severity == "warning":
                total += 1
        return total

    def to_dict(self) -> Dict[str, Any]:
        return {
            "phase": self.phase,
            "total_violations": self.total_violations,
            "error_count": self.error_count,
            "warning_count": self.warning_count,
            "violations_by_table": self.violations_by_table,
            "violations": [violation.to_dict() for violation in self.violations],
        }

    @staticmethod
    def _table_key(violation: Violation) -> str:
        if hasattr(violation, "child_table"):
            return getattr(violation, "child_table")
        if hasattr(violation, "file_id"):
            return getattr(violation, "file_id")
        return "unknown"
