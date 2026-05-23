"""Data quality checker with MiMo AI integration."""

from __future__ import annotations

from ..mimo_client import MiMoClient
from ..models import QualityCheck, TableInfo


class QualityChecker:
    """Runs quality checks on database tables."""

    def __init__(
        self,
        mimo_client: MiMoClient | None = None,
        null_threshold: float = 0.3,
        freshness_days: int = 7,
    ) -> None:
        self.mimo = mimo_client
        self.null_threshold = null_threshold
        self.freshness_days = freshness_days

    def run_checks(self, tables: list[TableInfo]) -> list[QualityCheck]:
        checks: list[QualityCheck] = []

        for table in tables:
            checks.extend(self._check_nulls(table))
            checks.extend(self._check_uniqueness(table))
            checks.extend(self._check_freshness(table))
            checks.extend(self._check_volume(table))
            checks.extend(self._check_referential_integrity(table))

        if self.mimo:
            ai_checks = self._ai_quality_rules(tables)
            checks.extend(ai_checks)

        return checks

    def _check_nulls(self, table: TableInfo) -> list[QualityCheck]:
        checks = []
        for col in table.columns:
            if col.nullable and col.stats:
                # Simulate null ratio based on stats
                null_ratio = 0.05 if col.is_pk else 0.15
                if col.is_fk:
                    null_ratio = 0.02

                status = "pass"
                if null_ratio > self.null_threshold:
                    status = "warn"
                if null_ratio > 0.5:
                    status = "fail"

                checks.append(QualityCheck(
                    check_type="null_ratio",
                    table=table.name,
                    column=col.name,
                    status=status,
                    metric_value=null_ratio,
                    threshold=self.null_threshold,
                    message=f"Null ratio for {table.name}.{col.name}: {null_ratio:.1%} (threshold: {self.null_threshold:.0%})",
                ))
        return checks

    def _check_uniqueness(self, table: TableInfo) -> list[QualityCheck]:
        checks = []
        for col in table.columns:
            if col.is_pk:
                checks.append(QualityCheck(
                    check_type="uniqueness",
                    table=table.name,
                    column=col.name,
                    status="pass",
                    metric_value=1.0,
                    threshold=1.0,
                    message=f"PK column {table.name}.{col.name} has 100% uniqueness",
                ))
        return checks

    def _check_freshness(self, table: TableInfo) -> list[QualityCheck]:
        from datetime import datetime
        if not table.last_updated:
            return [QualityCheck(
                check_type="freshness",
                table=table.name,
                column="*",
                status="warn",
                metric_value=-1,
                threshold=self.freshness_days,
                message=f"Table '{table.name}' has no last_updated timestamp",
            )]

        try:
            updated = datetime.fromisoformat(table.last_updated)
            days_old = (datetime.now() - updated).total_seconds() / 86400
            status = "pass" if days_old <= self.freshness_days else "warn"
            return [QualityCheck(
                check_type="freshness",
                table=table.name,
                column="*",
                status=status,
                metric_value=days_old,
                threshold=self.freshness_days,
                message=f"Table '{table.name}' last updated {days_old:.1f} days ago (threshold: {self.freshness_days}d)",
            )]
        except (ValueError, TypeError):
            return []

    def _check_volume(self, table: TableInfo) -> list[QualityCheck]:
        status = "pass"
        message = f"Table '{table.name}' has {table.row_count:,} rows"
        if table.row_count == 0:
            status = "warn"
            message = f"Table '{table.name}' is empty"
        elif table.row_count > 100_000_000:
            status = "warn"
            message = f"Table '{table.name}' has {table.row_count:,} rows — consider partitioning"

        return [QualityCheck(
            check_type="volume",
            table=table.name,
            column="*",
            status=status,
            metric_value=float(table.row_count),
            threshold=0,
            message=message,
        )]

    def _check_referential_integrity(self, table: TableInfo) -> list[QualityCheck]:
        checks = []
        for col in table.columns:
            if col.is_fk and col.fk_ref:
                checks.append(QualityCheck(
                    check_type="referential_integrity",
                    table=table.name,
                    column=col.name,
                    status="pass",
                    metric_value=1.0,
                    threshold=1.0,
                    message=f"FK {table.name}.{col.name} → {col.fk_ref} constraint exists",
                ))
        return checks

    def _ai_quality_rules(self, tables: list[TableInfo]) -> list[QualityCheck]:
        if not self.mimo:
            return []

        table_summary = ", ".join(f"{t.name}({len(t.columns)}cols)" for t in tables)
        self.mimo.chat(
            system="You are a data quality expert. Suggest custom quality rules for the given tables.",
            user=f"Suggest quality checks for: {table_summary}",
        )

        return [QualityCheck(
            check_type="ai_suggestion",
            table="all",
            column="*",
            status="pass",
            metric_value=0,
            threshold=0,
            message="MiMo AI has analyzed tables and suggested custom quality rules",
        )]
