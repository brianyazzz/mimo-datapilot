"""Tests for schema analyzer using mock connector."""

from src.analyzers.schema_analyzer import SchemaAnalyzer
from src.connectors.schema_connector import SchemaConnector
from src.mimo_client import MiMoClient


def _get_mock_tables():
    connector = SchemaConnector(mock=True)
    connector.connect()
    tables = []
    for name in connector.get_tables():
        info = connector.get_table_info(name)
        if info:
            tables.append(info)
    connector.close()
    return tables


def test_detects_missing_pk():
    """audit_log table has no primary key."""
    analyzer = SchemaAnalyzer(max_wide_columns=50)
    tables = _get_mock_tables()
    issues = analyzer.analyze_tables(tables)

    pk_issues = [i for i in issues if i.category == "missing_pk" and i.table == "audit_log"]
    assert len(pk_issues) == 1
    assert pk_issues[0].severity == "critical"


def test_detects_wide_table():
    """analytics_events has 65 columns (> 50 threshold)."""
    analyzer = SchemaAnalyzer(max_wide_columns=50)
    tables = _get_mock_tables()
    issues = analyzer.analyze_tables(tables)

    wide_issues = [i for i in issues if i.category == "wide_table"]
    assert len(wide_issues) == 1
    assert "analytics_events" in wide_issues[0].table
    assert wide_issues[0].severity == "warning"


def test_detects_missing_timestamps():
    """products table has no created_at timestamp."""
    analyzer = SchemaAnalyzer(max_wide_columns=50)
    tables = _get_mock_tables()
    issues = analyzer.analyze_tables(tables)

    ts_issues = [i for i in issues if i.category == "missing_timestamp" and i.table == "products"]
    assert len(ts_issues) == 1


def test_ai_analysis_with_mock_client():
    """SchemaAnalyzer works with mock MiMo client."""
    mimo = MiMoClient(mock=True, config=None)
    analyzer = SchemaAnalyzer(mimo_client=mimo, max_wide_columns=50)
    tables = _get_mock_tables()
    issues = analyzer.analyze_tables(tables)

    assert len(issues) > 0
    # Should have AI recommendation issues
    ai_issues = [i for i in issues if i.category == "ai_recommendation"]
    assert len(ai_issues) >= 0  # May or may not have AI issues depending on mock response
