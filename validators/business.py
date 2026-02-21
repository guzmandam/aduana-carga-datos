from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Dict, Mapping, Optional

import pandas as pd
import yaml

from db.schemas import get_catalog, get_table_schema, load_registry
from exceptions import BusinessValidationError
from .models import BusinessViolation, ValidationReport
from .normalizers import (
    normalize_contribuyente_name,
    normalize_entidad_federativa,
    normalize_special_characters,
)

DEFAULT_RULES_PATH = Path("config/validation_rules.yaml")

CATALOG_COLUMN_MAP: Dict[str, str] = {
    "ClaveDocumento": "ClaveDocumento",
    "TipoOperacion": "TipoOperacion",
    "SeccionAduanera": "SeccionAduanera",
    "MonedaFacturacion": "MonedaFacturacion",
    "UnidadMedida": "UnidadMedida",
    "UnidadMedidaComercial": "UnidadMedida",
    "UnidadMedidaTarifa": "UnidadMedida",
    "ClaveCaso": "ClaveCaso",
    "ClavePermiso": "ClavePermiso",
    "MetodoValorizacion": "MetodoValorizacion",
    "ClaveContribucion": "ClaveContribucion",
    "FormaPago": "FormaPago",
    "TerminoFacturacion": "TerminoFacturacion",
    "DestinoMercancia": "DestinoMercancia",
    "TipoTasa": "TipoTasa",
    "TipoPedimento": "TipoPedimento",
    "ClaveGarantia": "ClaveGarantia",
    "ClaveVinculacion": "ClaveVinculacion",
    "TipoGuia": "TipoGuia",
    "PaisTransporte": "PaisTransporteFacturacionDestino",
    "PaisFacturacion": "PaisTransporteFacturacionDestino",
    "PaisDestinatario": "PaisTransporteFacturacionDestino",
    "PaisOrigenDestino": "PaisTransporteFacturacionDestino",
    "PaisCompradorVendedor": "PaisTransporteFacturacionDestino",
    "PaisContribuyente": "PaisTransporteFacturacionDestino",
    "MedioTransporteSalida": "MedioTransporte",
    "MedioTransporteArribo": "MedioTransporte",
    "MedioTransporteEntrada_Salida": "MedioTransporte",
}


def validate_business_rules(
    file_id: str,
    df: pd.DataFrame,
    *,
    rules_config: Optional[Mapping[str, Any]] = None,
    registry: Optional[Mapping[str, Any]] = None,
    strict: bool = True,
) -> ValidationReport:
    report = ValidationReport(phase="business")
    registry_data = registry or load_registry()
    table_schema = get_table_schema(file_id, registry_data)
    config = dict(rules_config) if rules_config is not None else load_rules_config()

    _validate_non_negative(file_id, df, report, config)
    _validate_sequences(file_id, df, report, config)
    _validate_catalogs(file_id, df, report, config, registry_data)
    _validate_dates(file_id, df, table_schema, report, config)
    _validate_duplicates(file_id, df, table_schema, report, config)
    _validate_patente_format(file_id, df, report, config)
    _validate_sat_specific_rules(file_id, df, report, config)
    _apply_normalization_rules(file_id, df, report, config)

    if strict and report.error_count > 0:
        raise BusinessValidationError(
            f"Business validation failed for {file_id} with {report.error_count} errors",
            report=report,
        )
    return report


def load_rules_config(path: Path = DEFAULT_RULES_PATH) -> Dict[str, Any]:
    if not path.exists():
        return {}
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return raw if isinstance(raw, dict) else {}


def _validate_non_negative(
    file_id: str, df: pd.DataFrame, report: ValidationReport, config: Mapping[str, Any]
) -> None:
    if not _is_enabled(config, "non_negative"):
        return
    severity = _severity(config, "non_negative")
    non_negative_columns = [
        col
        for col in df.columns
        if col.startswith(("Valor", "Cantidad", "Importe", "Total", "PesoBruto"))
    ]
    for column in non_negative_columns:
        for idx, value in df[column].items():
            if value in (None, ""):
                continue
            decimal_value = _to_decimal(value)
            if decimal_value is None:
                continue
            if decimal_value < 0:
                report.violations.append(
                    BusinessViolation(
                        file_id=file_id,
                        rule_name="non_negative",
                        severity=severity,
                        row_index=int(idx),
                        row_line=int(idx) + 2,
                        column=column,
                        value=value,
                        message=f"Column {column} must be >= 0",
                    )
                )


def _validate_sequences(
    file_id: str, df: pd.DataFrame, report: ValidationReport, config: Mapping[str, Any]
) -> None:
    if not _is_enabled(config, "sequence_min_one"):
        return
    severity = _severity(config, "sequence_min_one")
    sequence_columns = [col for col in df.columns if col.startswith("Secuencia")]
    for column in sequence_columns:
        for idx, value in df[column].items():
            if value in (None, ""):
                continue
            decimal_value = _to_decimal(value)
            if decimal_value is None:
                continue
            if decimal_value < 1:
                report.violations.append(
                    BusinessViolation(
                        file_id=file_id,
                        rule_name="sequence_min_one",
                        severity=severity,
                        row_index=int(idx),
                        row_line=int(idx) + 2,
                        column=column,
                        value=value,
                        message=f"Column {column} must be >= 1",
                    )
                )


def _validate_catalogs(
    file_id: str,
    df: pd.DataFrame,
    report: ValidationReport,
    config: Mapping[str, Any],
    registry: Mapping[str, Any],
) -> None:
    if not _is_enabled(config, "catalog_values"):
        return
    severity = _severity(config, "catalog_values")
    for column, catalog_name in CATALOG_COLUMN_MAP.items():
        if column not in df.columns:
            continue
        try:
            allowed = set(get_catalog(catalog_name, registry))
        except KeyError:
            continue
        if not allowed:
            continue
        for idx, value in df[column].items():
            if value in (None, ""):
                continue
            normalized = str(value).strip().upper()
            if normalized not in allowed:
                report.violations.append(
                    BusinessViolation(
                        file_id=file_id,
                        rule_name="catalog_values",
                        severity=severity,
                        row_index=int(idx),
                        row_line=int(idx) + 2,
                        column=column,
                        value=value,
                        details={"catalog": catalog_name, "allowed_size": len(allowed)},
                        message=f"Value {value!r} is not valid for catalog {catalog_name}",
                    )
                )


def _validate_dates(
    file_id: str,
    df: pd.DataFrame,
    table_schema: Mapping[str, Any],
    report: ValidationReport,
    config: Mapping[str, Any],
) -> None:
    if not _is_enabled(config, "date_consistency"):
        return
    severity = _severity(config, "date_consistency")
    today = date.today()
    date_columns = [
        column["name"]
        for column in table_schema["columns"]
        if column["type"] in {"date", "datetime"} and column["name"] in df.columns
    ]
    for column in date_columns:
        for idx, value in df[column].items():
            if value in (None, ""):
                continue
            dt_value = _as_date(value)
            if dt_value is None:
                report.violations.append(
                    BusinessViolation(
                        file_id=file_id,
                        rule_name="date_consistency",
                        severity=severity,
                        row_index=int(idx),
                        row_line=int(idx) + 2,
                        column=column,
                        value=value,
                        message=f"Date value {value!r} is not parseable",
                    )
                )
                continue
            if dt_value > today:
                report.violations.append(
                    BusinessViolation(
                        file_id=file_id,
                        rule_name="date_future",
                        severity=_severity(config, "date_future"),
                        row_index=int(idx),
                        row_line=int(idx) + 2,
                        column=column,
                        value=value,
                        message=f"Date value {value!r} is in the future",
                    )
                )


def _validate_duplicates(
    file_id: str,
    df: pd.DataFrame,
    table_schema: Mapping[str, Any],
    report: ValidationReport,
    config: Mapping[str, Any],
) -> None:
    if _is_enabled(config, "duplicates_pk"):
        pk_columns = [col for col in table_schema["primary_key"] if col in df.columns]
        if pk_columns:
            duplicated = df[df.duplicated(subset=pk_columns, keep=False)]
            if not duplicated.empty:
                severity = _severity(config, "duplicates_pk")
                for idx, row in duplicated.iterrows():
                    report.violations.append(
                        BusinessViolation(
                            file_id=file_id,
                            rule_name="duplicates_pk",
                            severity=severity,
                            row_index=int(idx),
                            row_line=int(idx) + 2,
                            details={"pk_columns": pk_columns},
                            message=f"Duplicate primary key detected for {pk_columns}",
                        )
                    )

    if file_id == "505" and _is_enabled(config, "duplicates_505_factura"):
        key_cols = ["Patente", "Pedimento", "SeccionAduanera", "NumeroFactura"]
        key_cols = [col for col in key_cols if col in df.columns]
        if len(key_cols) == 4:
            duplicated = df[df.duplicated(subset=key_cols, keep=False)]
            severity = _severity(config, "duplicates_505_factura")
            for idx, row in duplicated.iterrows():
                report.violations.append(
                    BusinessViolation(
                        file_id=file_id,
                        rule_name="duplicates_505_factura",
                        severity=severity,
                        row_index=int(idx),
                        row_line=int(idx) + 2,
                        details={"duplicate_key": {col: row[col] for col in key_cols}},
                        message="Potential duplicate factura row in table 505",
                    )
                )


def _validate_patente_format(
    file_id: str, df: pd.DataFrame, report: ValidationReport, config: Mapping[str, Any]
) -> None:
    if "Patente" not in df.columns or not _is_enabled(config, "patente_format"):
        return
    severity = _severity(config, "patente_format")
    for idx, value in df["Patente"].items():
        if value in (None, ""):
            continue
        value_str = str(value).strip()
        if len(value_str) != 4 or not value_str.isdigit():
            report.violations.append(
                BusinessViolation(
                    file_id=file_id,
                    rule_name="patente_format",
                    severity=severity,
                    row_index=int(idx),
                    row_line=int(idx) + 2,
                    column="Patente",
                    value=value,
                    message="Patente must be a 4-digit numeric code",
                )
            )


def _validate_sat_specific_rules(
    file_id: str, df: pd.DataFrame, report: ValidationReport, config: Mapping[str, Any]
) -> None:
    if file_id != "551" or not _is_enabled(config, "sat_import_requires_valor_dolares"):
        return
    if "ClaveDocumento" not in df.columns or "ValorDolares" not in df.columns:
        return
    severity = _severity(config, "sat_import_requires_valor_dolares")
    for idx, row in df.iterrows():
        clave_doc = str(row["ClaveDocumento"]).strip().upper() if row["ClaveDocumento"] is not None else ""
        if clave_doc in {"IN", "IM", "A1"} and row["ValorDolares"] in (None, "", 0, Decimal("0")):
            report.violations.append(
                BusinessViolation(
                    file_id=file_id,
                    rule_name="sat_import_requires_valor_dolares",
                    severity=severity,
                    row_index=int(idx),
                    row_line=int(idx) + 2,
                    column="ValorDolares",
                    value=row["ValorDolares"],
                    message="Import-like document requires ValorDolares",
                )
            )


def _apply_normalization_rules(
    file_id: str, df: pd.DataFrame, report: ValidationReport, config: Mapping[str, Any]
) -> None:
    if not _is_enabled(config, "normalization"):
        return
    severity = _severity(config, "normalization")

    if file_id == "501" and "NombreContribuyente" in df.columns:
        for idx, value in df["NombreContribuyente"].items():
            if value in (None, ""):
                continue
            normalized, changed = normalize_contribuyente_name(str(value))
            if changed:
                df.at[idx, "NombreContribuyente"] = normalized
                report.violations.append(
                    BusinessViolation(
                        file_id=file_id,
                        rule_name="normalize_contribuyente_name",
                        severity=severity,
                        row_index=int(idx),
                        row_line=int(idx) + 2,
                        column="NombreContribuyente",
                        value=value,
                        details={"normalized_to": normalized},
                        message="Contribuyente name normalized to canonical form",
                    )
                )

    if file_id == "501" and "EntidadFedContribuyente" in df.columns:
        for idx, value in df["EntidadFedContribuyente"].items():
            normalized, changed = normalize_entidad_federativa(value)
            if changed:
                df.at[idx, "EntidadFedContribuyente"] = normalized
                report.violations.append(
                    BusinessViolation(
                        file_id=file_id,
                        rule_name="normalize_entidad_federativa",
                        severity=severity,
                        row_index=int(idx),
                        row_line=int(idx) + 2,
                        column="EntidadFedContribuyente",
                        value=value,
                        details={"normalized_to": normalized},
                        message="Entidad federativa normalized",
                    )
                )

    if _is_enabled(config, "normalize_special_characters"):
        for column in [col for col in df.columns if col.endswith(("Contribuyente", "Mercancia", "Proveedor"))]:
            for idx, value in df[column].items():
                if value in (None, ""):
                    continue
                normalized, changed = normalize_special_characters(str(value))
                if changed:
                    df.at[idx, column] = normalized


def _is_enabled(config: Mapping[str, Any], rule_name: str) -> bool:
    rules = config.get("rules", {})
    rule = rules.get(rule_name, {})
    return bool(rule.get("enabled", True))


def _severity(config: Mapping[str, Any], rule_name: str) -> str:
    rules = config.get("rules", {})
    rule = rules.get(rule_name, {})
    severity = str(rule.get("severity", "error")).lower()
    return "warning" if severity == "warning" else "error"


def _to_decimal(value: Any) -> Decimal | None:
    if isinstance(value, Decimal):
        return value if value.is_finite() else None
    try:
        number = Decimal(str(value))
        if not number.is_finite():
            return None
        return number
    except (InvalidOperation, ValueError):
        return None


def _as_date(value: Any) -> Optional[date]:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        value = value.strip()
        if not value:
            return None
        for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S"):
            try:
                return datetime.strptime(value, fmt).date()
            except ValueError:
                continue
    return None
