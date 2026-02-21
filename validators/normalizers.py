from __future__ import annotations

import re
from typing import Optional, Tuple


def normalize_contribuyente_name(value: str) -> Tuple[str, bool]:
    raw = value or ""
    normalized = _collapse_spaces(raw).upper()
    canonical_aliases = {
        "PELIKAN MEXICO S.A DE C.V": "PELIKAN MEXICO, S.A. DE C.V.",
        "PELIKAN MEXICO S.A. DE C.V": "PELIKAN MEXICO, S.A. DE C.V.",
        "PELIKAN MEXICO, S.A DE C.V": "PELIKAN MEXICO, S.A. DE C.V.",
    }
    normalized = canonical_aliases.get(normalized, normalized)
    changed = normalized != raw
    return normalized, changed


def normalize_entidad_federativa(value: str | None) -> Tuple[Optional[str], bool]:
    if value is None:
        return None, False
    normalized = value.strip().upper()
    if normalized in {"", "PU"}:
        return None, True
    return normalized, normalized != value


def normalize_special_characters(value: str) -> Tuple[str, bool]:
    raw = value or ""
    normalized = re.sub(r"[ \t]+", " ", raw).strip()
    changed = normalized != raw
    return normalized, changed


def _collapse_spaces(value: str) -> str:
    return re.sub(r"[ \t]+", " ", value).strip()
