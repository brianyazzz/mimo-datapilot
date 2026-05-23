"""Schema analyzer with MiMo AI integration."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ..mimo_client import MiMoClient
from ..models import TableInfo


@dataclass
class SchemaIssue:
    severity: str  # critical, warning, info
    category: str
    table: str
    message: str
    suggestion: str = ""


class SchemaAnalyzer:
    """Analyzes database schemas for design issues and optimization opportunities."""

    def __init__(self, mimo_client: MiMoClient | None = None, max_wide_columns: int = 50) -> None:
        self.mimo = mimo_client
        self.max_wide_columns = max_wide_columns

    def analyze_tables(self, tables: list[TableInfo]) -> list[SchemaIssue]:
        issues: list[SchemaIssue] = []

        for table in tables:
            issues.extend(self._check_missing_pk(table))
            issues.extend(self._check_missing_indexes(table))
            issues.extend(self._check_wide_table(table))
            issues.extend(self._check_missing_timestamps(table))
            issues.extend(self._check_missing_audit_columns(table))

        issues.extend(self._check_orphan_tables(tables))

        if self.mimo:
            ai_issues = self._ai_schema_analysis(tables)
            issues.extend(ai_issues)

        return issues

    def _check_missing_pk(self, table: TableInfo) -> list[SchemaIssue]:
        has_pk = any(c.is_pk for c in table.columns)
        if not has_pk:
            return [SchemaIssue(
                severity="critical",
                category="missing_pk",
                table=table.name,
                message=f"Table '{table.name}' has no primary key",
                suggestion=f"Add an 'id' serial/bigserial primary key column to '{table.name}'",
            )]
        return []

    def _check_missing_indexes(self, table: TableInfo) -> list[SchemaIssue]:
        issues = []
        indexed_cols = set()
        for idx in table.indexes:
            parts = idx.split("_")
            if len(parts) >= 2:
                indexed_cols.add(parts[-1])

        for col in table.columns:
            if col.is_fk and col.name not in indexed_cols:
                issues.append(SchemaIssue(
                    severity="warning",
                    category="missing_index",
                    table=table.name,
                    message=f"Foreign key column '{col.name}' in '{table.name}' has no index",
                    suggestion=f"CREATE INDEX idx_{table.name}_{col.name} ON {table.name}({col.name})",
                ))
        return issues

    def _check_wide_table(self, table: TableInfo) -> list[SchemaIssue]:
        if len(table.columns) > self.max_wide_columns:
            return [SchemaIssue(
                severity="warning",
                category="wide_table",
                table=table.name,
                message=f"Table '{table.name}' has {len(table.columns)} columns (threshold: {self.max_wide_columns})",
                suggestion=f"Consider vertical partitioning for '{table.name}' — split rarely-used columns into a separate table",
            )]
        return []

    def _check_missing_timestamps(self, table: TableInfo) -> list[SchemaIssue]:
        col_names = {c.name.lower() for c in table.columns}
        if "created_at" not in col_names and "created" not in col_names:
            return [SchemaIssue(
                severity="info",
                category="missing_timestamp",
                table=table.name,
                message=f"Table '{table.name}' lacks a created_at timestamp column",
                suggestion=f"ALTER TABLE {table.name} ADD COLUMN created_at TIMESTAMP DEFAULT NOW()",
            )]
        return []

    def _check_missing_audit_columns(self, table: TableInfo) -> list[SchemaIssue]:
        col_names = {c.name.lower() for c in table.columns}
        has_audit = "updated_at" in col_names or "modified_at" in col_names
        has_created = "created_at" in col_names or "created" in col_names
        if not has_audit and has_created:
            return [SchemaIssue(
                severity="info",
                category="missing_audit",
                table=table.name,
                message=f"Table '{table.name}' has created_at but no updated_at",
                suggestion=f"ALTER TABLE {table.name} ADD COLUMN updated_at TIMESTAMP",
            )]
        return []

    def _check_orphan_tables(self, tables: list[TableInfo]) -> list[SchemaIssue]:
        all_table_names = {t.name for t in tables}
        issues = []
        for table in tables:
            for col in table.columns:
                if col.is_fk and col.fk_ref:
                    ref_table = col.fk_ref.split(".")[0]
                    if ref_table not in all_table_names:
                        issues.append(SchemaIssue(
                            severity="warning",
                            category="orphan_reference",
                            table=table.name,
                            message=f"FK column '{col.name}' in '{table.name}' references non-existent table '{ref_table}'",
                            suggestion=f"Create the '{ref_table}' table or remove the foreign key constraint",
                        ))
        return issues

    def _ai_schema_analysis(self, tables: list[TableInfo]) -> list[SchemaIssue]:
        if not self.mimo:
            return []

        schema_desc = "\n".join(
            f"Table {t.name} ({len(t.columns)} cols, {t.row_count} rows): "
            + ", ".join(c.name for c in t.columns)
            for t in tables
        )

        response = self.mimo.chat(
            system="You are a database schema design expert. Analyze schemas and provide specific issues and recommendations in a structured format.",
            user=f"Analyze this database schema:\n\n{schema_desc}\n\nProvide issues found and recommendations.",
        )

        if "missing index" in response.lower():
            return [SchemaIssue(
                severity="warning",
                category="ai_recommendation",
                table="multiple",
                message="MiMo AI identified additional indexing opportunities",
                suggestion="See full AI analysis for details",
            )]
        return []
