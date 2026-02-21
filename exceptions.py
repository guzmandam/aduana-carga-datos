from __future__ import annotations


class SchemaNotFoundError(KeyError):
    """Raised when a requested file_id does not exist in registry."""


class ParseError(RuntimeError):
    """Raised when an ASC file cannot be read or parsed."""


class StructuralValidationError(ValueError):
    """Raised when structural validation fails for columns, types, or nullable checks."""


class ReferentialIntegrityError(RuntimeError):
    """Raised when referential validation detects violations in strict mode."""

    def __init__(self, message: str, report: object | None = None):
        super().__init__(message)
        self.report = report


class BusinessValidationError(RuntimeError):
    """Raised when business validation detects errors in strict mode."""

    def __init__(self, message: str, report: object | None = None):
        super().__init__(message)
        self.report = report
