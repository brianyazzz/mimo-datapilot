"""Main orchestration engine for MiMo DataPilot."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from .analyzers.schema_analyzer import SchemaAnalyzer
from .config import DataPilotConfig
from .connectors.schema_connector import SchemaConnector
from .generators.doc_generator import DataDocGenerator
from .lineage.lineage_builder import LineageBuilder
from .mimo_client import MiMoClient
from .models import DataReport, TableInfo
from .optimizers.query_optimizer import QueryOptimizer
from .quality.quality_checker import QualityChecker


class DataPilotEngine:
    """Orchestrates the full data intelligence pipeline."""

    def __init__(self, config: DataPilotConfig | None = None) -> None:
        self.config = config or DataPilotConfig()
        self.mock = self.config.connector.mock
        self.mimo = MiMoClient(self.config.mimo, mock=self.mock)
        self.connector = SchemaConnector(mock=self.mock)
        self.analyzer = SchemaAnalyzer(self.mimo, self.config.analyzer.max_wide_table_columns)
        self.optimizer = QueryOptimizer(self.mimo)
        self.lineage_builder = LineageBuilder(self.mimo)
        self.quality_checker = QualityChecker(
            self.mimo,
            self.config.analyzer.null_ratio_threshold,
            self.config.analyzer.freshness_days,
        )
        self.doc_generator = DataDocGenerator(self.mimo)
        self._tables: list[TableInfo] = []

    def connect(self) -> None:
        self.connector.connect()
        table_names = self.connector.get_tables()
        self._tables = []
        for name in table_names:
            info = self.connector.get_table_info(name)
            if info:
                self._tables.append(info)

    def run_full_pipeline(self) -> DataReport:
        self.connect()

        # 1. Schema analysis
        schema_issues = self.analyzer.analyze_tables(self._tables)

        # 2. Quality checks
        quality_checks = self.quality_checker.run_checks(self._tables)

        # 3. Query optimization
        queries = self.connector.get_queries()
        optimizations = [self.optimizer.optimize(q.sql) for q in queries]

        # 4. Lineage
        lineage_nodes = self.lineage_builder.build_from_queries(queries)

        # 5. Documentation
        docs = self.doc_generator.generate_schema_docs(self._tables)

        # 6. Build report
        passed = sum(1 for q in quality_checks if q.status == "pass")
        total = len(quality_checks) or 1
        quality_score = (passed / total) * 100

        recommendations = []
        for issue in schema_issues:
            if issue.suggestion:
                recommendations.append(issue.suggestion)
        for opt in optimizations:
            recommendations.extend(opt.suggestions)

        report = DataReport(
            database=self.config.connector.database,
            tables_analyzed=len(self._tables),
            queries_reviewed=len(queries),
            optimizations_found=sum(1 for o in optimizations if o.improvement_pct > 0),
            quality_score=quality_score,
            ai_summary=self.mimo.chat(
                system="Summarize a database analysis report in 2-3 sentences.",
                user=f"Tables: {len(self._tables)}, Queries: {len(queries)}, Quality: {quality_score:.0f}/100",
            ) if self.mimo else f"Analyzed {len(self._tables)} tables and {len(queries)} queries. Quality score: {quality_score:.0f}/100.",
            recommendations=recommendations[:10],
        )

        return report

    def run_schema_only(self) -> list:
        self.connect()
        return self.analyzer.analyze_tables(self._tables)

    def run_optimize(self, query: str):
        return self.optimizer.optimize(query)

    def run_quality(self) -> list:
        self.connect()
        return self.quality_checker.run_checks(self._tables)

    def run_lineage(self) -> list:
        self.connect()
        queries = self.connector.get_queries()
        return self.lineage_builder.build_from_queries(queries)

    def run_docs(self) -> str:
        self.connect()
        return self.doc_generator.generate_schema_docs(self._tables)

    def cleanup(self) -> None:
        self.connector.close()
