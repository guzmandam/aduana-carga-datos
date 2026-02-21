from __future__ import annotations

from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


ColumnType = Literal["str", "int", "decimal", "date", "datetime"]


class ColumnSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    description: str
    declared_type: str
    nullable: bool
    type: ColumnType
    logical_name: Optional[str] = None
    max_length: Optional[int] = None
    digits: Optional[int] = None
    precision: Optional[int] = None
    scale: Optional[int] = None


class ForeignKeyReference(BaseModel):
    model_config = ConfigDict(extra="forbid")

    table: str


class ForeignKeyMapping(BaseModel):
    model_config = ConfigDict(extra="forbid")

    child_column: str
    parent_column: str


class ForeignKeySchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    references: ForeignKeyReference
    column_mapping: List[ForeignKeyMapping]


class TableSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: str
    group: str
    level: str
    allows_empty: bool
    declared_column_count: int
    columns: List[ColumnSchema]
    primary_key: List[str]
    parent: Optional[str] = None
    children: List[str] = Field(default_factory=list)
    domain_catalog_refs: List[str] = Field(default_factory=list)
    foreign_keys: List[ForeignKeySchema] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_columns_and_keys(self) -> "TableSchema":
        column_names = [col.name for col in self.columns]
        if len(column_names) != len(set(column_names)):
            raise ValueError("columns contains duplicate names")
        if self.declared_column_count != len(self.columns):
            raise ValueError("declared_column_count does not match columns length")
        missing_pk = [name for name in self.primary_key if name not in column_names]
        if missing_pk:
            raise ValueError(f"primary_key contains unknown columns: {missing_pk}")
        return self


class NullNormalization(BaseModel):
    model_config = ConfigDict(extra="forbid")

    global_tokens: List[str]
    column_overrides: Dict[str, Dict[str, List[str]]] = Field(default_factory=dict)


class GlobalRules(BaseModel):
    model_config = ConfigDict(extra="forbid")

    delimiter: str
    encoding: str
    ignore_trailing_empty_line: bool
    null_normalization: NullNormalization
    timestamp_logical_name: str
    irregular_headers: Dict[str, Dict[str, str]]


class CatalogSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    observed_values: List[str]


class RegistrySchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: str
    source_doc: str
    generated_at: str
    global_rules: GlobalRules
    tables: Dict[str, TableSchema]
    catalogs: Dict[str, CatalogSchema]
