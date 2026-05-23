"""Configuration models for MiMo DataPilot."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from .models import DatabaseType


@dataclass
class MiMoConfig:
    api_key: str = ""
    base_url: str = "https://api.mimo.xiaomi.com/v1"
    model: str = "mimo-v2.5-pro"
    max_tokens: int = 4096
    temperature: float = 0.1


@dataclass
class ConnectorConfig:
    db_type: DatabaseType = DatabaseType.postgres
    host: str = "localhost"
    port: int = 5432
    database: str = "mydb"
    user: str = "admin"
    password: str = ""
    mock: bool = False


@dataclass
class AnalyzerConfig:
    enable_schema_review: bool = True
    enable_query_optimization: bool = True
    enable_lineage: bool = True
    enable_quality_checks: bool = True
    enable_documentation: bool = True
    enable_cost_analysis: bool = True
    max_wide_table_columns: int = 50
    null_ratio_threshold: float = 0.3
    freshness_days: int = 7


@dataclass
class OutputConfig:
    format: str = "markdown"
    output_dir: str = "./reports"
    include_sql: bool = True
    verbose: bool = False


@dataclass
class DataPilotConfig:
    mimo: MiMoConfig = field(default_factory=MiMoConfig)
    connector: ConnectorConfig = field(default_factory=ConnectorConfig)
    analyzer: AnalyzerConfig = field(default_factory=AnalyzerConfig)
    output: OutputConfig = field(default_factory=OutputConfig)

    @classmethod
    def from_yaml(cls, path: str | Path) -> DataPilotConfig:
        p = Path(path)
        if not p.exists():
            return cls()
        with open(p) as f:
            raw: dict[str, Any] = yaml.safe_load(f) or {}

        mimo_raw = raw.get("mimo", {})
        conn_raw = raw.get("connector", {})
        analyzer_raw = raw.get("analyzer", {})
        output_raw = raw.get("output", {})

        db_type_str = conn_raw.get("db_type", "postgres")
        try:
            db_type = DatabaseType(db_type_str)
        except ValueError:
            db_type = DatabaseType.postgres

        return cls(
            mimo=MiMoConfig(**{k: v for k, v in mimo_raw.items() if k in MiMoConfig.__dataclass_fields__}),
            connector=ConnectorConfig(
                db_type=db_type,
                **{k: v for k, v in conn_raw.items() if k in ConnectorConfig.__dataclass_fields__ and k != "db_type"},
            ),
            analyzer=AnalyzerConfig(**{k: v for k, v in analyzer_raw.items() if k in AnalyzerConfig.__dataclass_fields__}),
            output=OutputConfig(**{k: v for k, v in output_raw.items() if k in OutputConfig.__dataclass_fields__}),
        )
