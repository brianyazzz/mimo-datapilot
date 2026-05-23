"""Data models for MiMo DataPilot."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class DatabaseType(str, Enum):
    postgres = "postgres"
    mysql = "mysql"
    bigquery = "bigquery"
    snowflake = "snowflake"
    redshift = "redshift"
    sqlite = "sqlite"


class AnalysisType(str, Enum):
    schema_review = "schema_review"
    query_optimization = "query_optimization"
    data_lineage = "data_lineage"
    quality_check = "quality_check"
    documentation = "documentation"
    cost_analysis = "cost_analysis"


@dataclass
class ColumnInfo:
    name: str
    dtype: str
    nullable: bool = True
    is_pk: bool = False
    is_fk: bool = False
    fk_ref: str | None = None
    stats: dict[str, Any] = field(default_factory=dict)


@dataclass
class TableInfo:
    name: str
    schema: str
    columns: list[ColumnInfo] = field(default_factory=list)
    row_count: int = 0
    size_bytes: int = 0
    last_updated: str = ""
    indexes: list[str] = field(default_factory=list)
    constraints: list[str] = field(default_factory=list)


@dataclass
class QueryInfo:
    sql: str
    execution_time_ms: float = 0.0
    rows_scanned: int = 0
    rows_returned: int = 0
    cost_estimate: float = 0.0
    plan: str = ""


@dataclass
class LineageNode:
    id: str
    name: str
    node_type: str  # source, transform, target
    dependencies: list[str] = field(default_factory=list)
    sql: str = ""
    description: str = ""


@dataclass
class QualityCheck:
    check_type: str
    table: str
    column: str
    status: str  # pass, fail, warn
    metric_value: float = 0.0
    threshold: float = 0.0
    message: str = ""


@dataclass
class OptimizationResult:
    original_query: str
    optimized_query: str
    improvement_pct: float = 0.0
    suggestions: list[str] = field(default_factory=list)
    estimated_savings: str = ""


@dataclass
class DataReport:
    generated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    database: str = ""
    tables_analyzed: int = 0
    queries_reviewed: int = 0
    optimizations_found: int = 0
    quality_score: float = 0.0
    ai_summary: str = ""
    recommendations: list[str] = field(default_factory=list)
