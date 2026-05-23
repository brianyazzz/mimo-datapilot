"""Schema connector for extracting database metadata."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from ..models import ColumnInfo, QueryInfo, TableInfo


class SchemaConnector:
    """Connects to databases and extracts schema information.

    Supports real databases and a mock mode for demo/testing.
    """

    def __init__(self, mock: bool = True, **kwargs: Any) -> None:
        self.mock = mock
        self._connected = False
        self._kwargs = kwargs
        self._tables: dict[str, TableInfo] = {}

    def connect(self) -> None:
        if self.mock:
            self._tables = self._generate_mock_schema()
        self._connected = True

    def get_tables(self) -> list[str]:
        self._ensure_connected()
        return list(self._tables.keys())

    def get_table_info(self, name: str) -> TableInfo | None:
        self._ensure_connected()
        return self._tables.get(name)

    def get_queries(self) -> list[QueryInfo]:
        self._ensure_connected()
        return self._generate_mock_queries()

    def close(self) -> None:
        self._connected = False

    def _ensure_connected(self) -> None:
        if not self._connected:
            raise RuntimeError("Not connected. Call connect() first.")

    def _generate_mock_schema(self) -> dict[str, TableInfo]:
        now = datetime.now()
        tables: dict[str, TableInfo] = {}

        # users table
        tables["users"] = TableInfo(
            name="users",
            schema="public",
            columns=[
                ColumnInfo("id", "bigint", False, True, False, None, {"distinct": 150000}),
                ColumnInfo("email", "varchar(255)", False, False, False, None, {"distinct": 150000}),
                ColumnInfo("name", "varchar(100)", True, False, False, None, {"distinct": 148000}),
                ColumnInfo("password_hash", "varchar(255)", False, False, False, None, {}),
                ColumnInfo("role", "varchar(20)", True, False, False, None, {"distinct": 4}),
                ColumnInfo("created_at", "timestamp", False, False, False, None, {}),
                ColumnInfo("updated_at", "timestamp", True, False, False, None, {}),
                ColumnInfo("last_login", "timestamp", True, False, False, None, {}),
                ColumnInfo("is_active", "boolean", False, False, False, None, {}),
            ],
            row_count=150000,
            size_bytes=45_000_000,
            last_updated=(now - timedelta(hours=2)).isoformat(),
            indexes=["idx_users_email", "idx_users_created_at"],
            constraints=["pk_users_id", "uq_users_email"],
        )

        # orders table
        tables["orders"] = TableInfo(
            name="orders",
            schema="public",
            columns=[
                ColumnInfo("id", "bigint", False, True, False, None, {"distinct": 890000}),
                ColumnInfo("user_id", "bigint", False, False, True, "users.id", {"distinct": 120000}),
                ColumnInfo("status", "varchar(20)", False, False, False, None, {"distinct": 5}),
                ColumnInfo("total_amount", "decimal(12,2)", False, False, False, None, {}),
                ColumnInfo("currency", "varchar(3)", False, False, False, None, {"distinct": 8}),
                ColumnInfo("shipping_address", "text", True, False, False, None, {}),
                ColumnInfo("created_at", "timestamp", False, False, False, None, {}),
                ColumnInfo("updated_at", "timestamp", True, False, False, None, {}),
            ],
            row_count=890000,
            size_bytes=120_000_000,
            last_updated=(now - timedelta(minutes=30)).isoformat(),
            indexes=["idx_orders_user_id", "idx_orders_created_at", "idx_orders_status"],
            constraints=["pk_orders_id", "fk_orders_user_id"],
        )

        # products table
        tables["products"] = TableInfo(
            name="products",
            schema="public",
            columns=[
                ColumnInfo("id", "bigint", False, True, False, None, {"distinct": 25000}),
                ColumnInfo("name", "varchar(255)", False, False, False, None, {"distinct": 24800}),
                ColumnInfo("description", "text", True, False, False, None, {}),
                ColumnInfo("price", "decimal(10,2)", False, False, False, None, {}),
                ColumnInfo("category_id", "int", True, False, True, "categories.id", {"distinct": 45}),
                ColumnInfo("stock_quantity", "int", False, False, False, None, {}),
                ColumnInfo("is_active", "boolean", False, False, False, None, {}),
                # Note: no created_at/updated_at — intentional for testing
            ],
            row_count=25000,
            size_bytes=8_500_000,
            last_updated=(now - timedelta(days=3)).isoformat(),
            indexes=["idx_products_category_id"],
            constraints=["pk_products_id"],
        )

        # payments table
        tables["payments"] = TableInfo(
            name="payments",
            schema="public",
            columns=[
                ColumnInfo("id", "bigint", False, True, False, None, {"distinct": 920000}),
                ColumnInfo("order_id", "bigint", False, False, True, "orders.id", {"distinct": 890000}),
                ColumnInfo("amount", "decimal(12,2)", False, False, False, None, {}),
                ColumnInfo("method", "varchar(30)", False, False, False, None, {"distinct": 6}),
                ColumnInfo("status", "varchar(20)", False, False, False, None, {"distinct": 3}),
                ColumnInfo("transaction_ref", "varchar(100)", True, False, False, None, {}),
                ColumnInfo("created_at", "timestamp", False, False, False, None, {}),
            ],
            row_count=920000,
            size_bytes=95_000_000,
            last_updated=(now - timedelta(minutes=15)).isoformat(),
            indexes=["idx_payments_order_id", "idx_payments_created_at"],
            constraints=["pk_payments_id", "fk_payments_order_id"],
        )

        # sessions table
        tables["sessions"] = TableInfo(
            name="sessions",
            schema="public",
            columns=[
                ColumnInfo("id", "varchar(64)", False, True, False, None, {"distinct": 2500000}),
                ColumnInfo("user_id", "bigint", False, False, True, "users.id", {"distinct": 150000}),
                ColumnInfo("ip_address", "varchar(45)", True, False, False, None, {}),
                ColumnInfo("user_agent", "text", True, False, False, None, {}),
                ColumnInfo("created_at", "timestamp", False, False, False, None, {}),
                ColumnInfo("expires_at", "timestamp", False, False, False, None, {}),
                ColumnInfo("is_active", "boolean", False, False, False, None, {}),
            ],
            row_count=2_500_000,
            size_bytes=380_000_000,
            last_updated=(now - timedelta(minutes=5)).isoformat(),
            indexes=["idx_sessions_user_id", "idx_sessions_expires_at"],
            constraints=["pk_sessions_id", "fk_sessions_user_id"],
        )

        # audit_log table — no primary key (intentional issue for testing)
        tables["audit_log"] = TableInfo(
            name="audit_log",
            schema="public",
            columns=[
                ColumnInfo("event_time", "timestamp", False, False, False, None, {}),
                ColumnInfo("user_id", "bigint", True, False, True, "users.id", {"distinct": 100000}),
                ColumnInfo("action", "varchar(50)", False, False, False, None, {"distinct": 25}),
                ColumnInfo("resource_type", "varchar(50)", False, False, False, None, {"distinct": 12}),
                ColumnInfo("resource_id", "varchar(100)", True, False, False, None, {}),
                ColumnInfo("details", "jsonb", True, False, False, None, {}),
                ColumnInfo("ip_address", "varchar(45)", True, False, False, None, {}),
            ],
            row_count=12_000_000,
            size_bytes=2_800_000_000,
            last_updated=(now - timedelta(minutes=1)).isoformat(),
            indexes=["idx_audit_user_id", "idx_audit_event_time", "idx_audit_action"],
            constraints=["fk_audit_user_id"],  # no PK constraint
        )

        # analytics_events — very wide table (intentional issue)
        wide_columns = [
            ColumnInfo("id", "bigint", False, True, False, None, {"distinct": 50_000_000}),
            ColumnInfo("event_name", "varchar(100)", False, False, False, None, {"distinct": 200}),
            ColumnInfo("event_time", "timestamp", False, False, False, None, {}),
            ColumnInfo("user_id", "bigint", True, False, True, "users.id", {"distinct": 500000}),
            ColumnInfo("session_id", "varchar(64)", True, False, True, "sessions.id", {"distinct": 5000000}),
        ]
        for i in range(60):
            wide_columns.append(
                ColumnInfo(f"prop_{i}", "varchar(255)", True, False, False, None, {})
            )

        tables["analytics_events"] = TableInfo(
            name="analytics_events",
            schema="public",
            columns=wide_columns,
            row_count=50_000_000,
            size_bytes=15_000_000_000,
            last_updated=(now - timedelta(minutes=1)).isoformat(),
            indexes=["idx_events_event_name", "idx_events_event_time", "idx_events_user_id"],
            constraints=["pk_events_id", "fk_events_user_id", "fk_events_session_id"],
        )

        return tables

    def _generate_mock_queries(self) -> list[QueryInfo]:
        return [
            QueryInfo(
                sql="SELECT u.id, u.email, COUNT(o.id) FROM users u JOIN orders o ON o.user_id = u.id GROUP BY u.id, u.email",
                execution_time_ms=4500.0,
                rows_scanned=1_040_000,
                rows_returned=150_000,
                cost_estimate=0.23,
                plan="HashAggregate → Hash Join → Seq Scan users, Seq Scan orders",
            ),
            QueryInfo(
                sql="SELECT * FROM orders WHERE created_at > '2024-01-01' AND status = 'pending'",
                execution_time_ms=12000.0,
                rows_scanned=890_000,
                rows_returned=2_400,
                cost_estimate=0.85,
                plan="Seq Scan orders (filter: created_at > ... AND status = 'pending')",
            ),
            QueryInfo(
                sql="SELECT p.name, SUM(py.amount) FROM products p JOIN orders o ON o.id = py.order_id JOIN payments py ON py.order_id = o.id WHERE py.status = 'completed' GROUP BY p.name ORDER BY 2 DESC LIMIT 10",
                execution_time_ms=8900.0,
                rows_scanned=2_835_000,
                rows_returned=10,
                cost_estimate=1.45,
                plan="Limit → Sort → HashAggregate → Hash Join × 3 → Seq Scan",
            ),
        ]
