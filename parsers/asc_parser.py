from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

import pandas as pd

from db.schemas import get_expected_headers, get_table_schema, load_registry
from exceptions import ParseError, SchemaNotFoundError, StructuralValidationError
from utils.cleaners import clean_whitespace, normalize_case, normalize_empty_values
from validators.structural import validate_columns, validate_nullable, validate_types

ParserIssues = List[Dict[str, Any]]
StrictFileResult = pd.DataFrame
PermissiveFileResult = Tuple[pd.DataFrame, ParserIssues]
StrictDirectoryResult = Dict[str, pd.DataFrame]
PermissiveDirectoryResult = Tuple[Dict[str, pd.DataFrame], Dict[str, ParserIssues]]


def parse_asc_file(
    file_id: str, filepath: Path, mode: str = "strict"
) -> Union[StrictFileResult, PermissiveFileResult]:
    mode = _validate_mode(mode)
    registry = load_registry()

    try:
        table_schema = get_table_schema(file_id, registry)
    except KeyError as exc:
        raise SchemaNotFoundError(str(exc)) from exc

    global_rules = registry["global_rules"]
    expected_headers = get_expected_headers(file_id, registry)
    issues: ParserIssues = []

    lines, used_encoding = _read_lines_with_fallback(filepath)
    if not lines:
        raise ParseError(f"[{file_id}] file is empty: {filepath}")

    if global_rules.get("ignore_trailing_empty_line", False):
        while lines and lines[-1].strip() == "":
            lines.pop()

    if not lines:
        raise ParseError(f"[{file_id}] file has no header after trimming: {filepath}")

    header_parts = _split_asc_line(lines[0])
    try:
        validate_columns(file_id, header_parts, expected_headers)
    except StructuralValidationError as exc:
        if mode == "strict":
            raise
        issues.append(_issue("column_validation_error", str(exc), file_id=file_id, filepath=str(filepath)))
        header_parts = expected_headers

    rows: List[Dict[str, Any]] = []
    for line_number, raw_line in enumerate(lines[1:], start=2):
        if raw_line.strip() == "":
            msg = f"[{file_id}] blank line found at line={line_number}"
            if mode == "strict":
                raise StructuralValidationError(msg)
            issues.append(_issue("blank_line", msg, file_id=file_id, filepath=str(filepath), line=line_number))
            continue

        parts = _split_asc_line(raw_line)
        if len(parts) != len(header_parts):
            msg = (
                f"[{file_id}] column count mismatch at line={line_number}: "
                f"expected={len(header_parts)} actual={len(parts)}"
            )
            if mode == "strict":
                raise StructuralValidationError(msg)
            issues.append(_issue("row_column_mismatch", msg, file_id=file_id, filepath=str(filepath), line=line_number))
            continue

        row = {header_parts[idx]: value for idx, value in enumerate(parts)}
        row["__line_number__"] = line_number
        rows.append(row)

    df = pd.DataFrame(rows, columns=[*header_parts, "__line_number__"])
    if df.empty and not table_schema["allows_empty"]:
        msg = f"[{file_id}] table is empty but allows_empty=false"
        if mode == "strict":
            raise StructuralValidationError(msg)
        issues.append(_issue("empty_not_allowed", msg, file_id=file_id, filepath=str(filepath)))

    # Ensure empty but allowed tables keep expected columns.
    if df.empty:
        df = pd.DataFrame(columns=[*expected_headers, "__line_number__"])

    df = clean_whitespace(df)
    df = normalize_empty_values(df, file_id=file_id, table_schema=table_schema, global_rules=global_rules)
    df = normalize_case(df, table_schema=table_schema)

    try:
        df = validate_types(file_id, df, table_schema)
        validate_nullable(file_id, df, table_schema)
    except StructuralValidationError as exc:
        if mode == "strict":
            raise
        issues.append(_issue("type_or_nullable_error", str(exc), file_id=file_id, filepath=str(filepath)))

    if "__line_number__" in df.columns:
        df = df.drop(columns=["__line_number__"])

    if mode == "permissive":
        if used_encoding != registry["global_rules"]["encoding"]:
            issues.append(
                _issue(
                    "encoding_fallback",
                    f"[{file_id}] used encoding fallback: {used_encoding}",
                    file_id=file_id,
                    filepath=str(filepath),
                )
            )
        return df, issues
    return df


def parse_asc_directory(
    input_dir: Path,
    mode: str = "strict",
    expected_file_ids: Optional[Sequence[str]] = None,
) -> Union[StrictDirectoryResult, PermissiveDirectoryResult]:
    mode = _validate_mode(mode)
    files = sorted(input_dir.glob("*.asc"), key=lambda p: p.name)
    target_file_ids = set(expected_file_ids) if expected_file_ids else None

    parsed: Dict[str, pd.DataFrame] = {}
    issues_by_file: Dict[str, ParserIssues] = {}

    for filepath in files:
        file_id = filepath.stem
        if target_file_ids and file_id not in target_file_ids:
            continue
        if mode == "strict":
            parsed[file_id] = parse_asc_file(file_id=file_id, filepath=filepath, mode=mode)  # type: ignore[assignment]
        else:
            df, issues = parse_asc_file(file_id=file_id, filepath=filepath, mode=mode)  # type: ignore[misc]
            parsed[file_id] = df
            issues_by_file[file_id] = issues

    if mode == "permissive":
        return parsed, issues_by_file
    return parsed


def _read_lines_with_fallback(filepath: Path) -> Tuple[List[str], str]:
    encodings = ("latin-1", "utf-8")
    data = filepath.read_bytes()
    for encoding in encodings:
        try:
            text = data.decode(encoding)
            return text.splitlines(), encoding
        except UnicodeDecodeError:
            continue
    raise ParseError(f"Unable to decode file with supported encodings: {filepath}")


def _split_asc_line(line: str) -> List[str]:
    parts = line.rstrip("\r\n").split("|")
    if parts and parts[-1] == "":
        parts = parts[:-1]
    return parts


def _validate_mode(mode: str) -> str:
    if mode not in {"strict", "permissive"}:
        raise ValueError(f"Unsupported mode={mode!r}. Expected 'strict' or 'permissive'.")
    return mode


def _issue(kind: str, message: str, **context: Any) -> Dict[str, Any]:
    issue = {"kind": kind, "message": message}
    issue.update(context)
    return issue
