"""Tests for data models."""

from src.models import (
    AnalysisType,
    ColumnInfo,
    DataReport,
    DatabaseType,
    LineageNode,
    OptimizationResult,
    QualityCheck,
    QueryInfo,
    TableInfo,
)


def test_database_type_enum():
    assert DatabaseType.postgres.value == "postgres"
    assert DatabaseType.snowflake.value == "snowflake"
    assert len(DatabaseType) == 6
    assert DatabaseType("sqlite") == DatabaseType.sqlite


def test_table_info_creation():
    columns = [
        ColumnInfo(name="id", dtype="bigint", nullable=False, is_pk=True),
        ColumnInfo(name="email", dtype="varchar", nullable=False, fk_ref=None),
    ]
    table = TableInfo(
        name="users",
        schema="public",
        columns=columns,
        row_count=1000,
        size_bytes=50000,
        last_updated="2024-01-15T10:30:00",
        indexes=["idx_email"],
        constraints=["pk_users"],
    )
    assert table.name == "users"
    assert len(table.columns) == 2
    assert table.columns[0].is_pk is True
    assert table.row_count == 1000


def test_data_report_defaults():
    report = DataReport()
    assert report.tables_analyzed == 0
    assert report.quality_score == 0.0
    assert report.recommendations == []
    assert report.generated_at  # should be auto-populated

    report2 = DataReport(
        database="testdb",
        tables_analyzed=5,
        queries_reviewed=10,
        optimizations_found=3,
        quality_score=85.0,
        ai_summary="All good",
        recommendations=["Add index"],
    )
    assert report2.database == "testdb"
    assert report2.quality_score == 85.0
    assert len(report2.recommendations) == 1
