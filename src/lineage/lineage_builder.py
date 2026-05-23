"""Data lineage builder for tracing ETL pipelines."""

from __future__ import annotations

import re

from ..mimo_client import MiMoClient
from ..models import LineageNode, QueryInfo


class LineageBuilder:
    """Traces data flow through ETL pipelines by analyzing SQL queries."""

    def __init__(self, mimo_client: MiMoClient | None = None) -> None:
        self.mimo = mimo_client

    def build_from_queries(self, queries: list[QueryInfo]) -> list[LineageNode]:
        nodes: list[LineageNode] = []
        seen: set[str] = set()

        for qi in queries:
            extracted = self._extract_lineage(qi.sql)
            for node in extracted:
                if node.id not in seen:
                    nodes.append(node)
                    seen.add(node.id)

        if self.mimo:
            ai_nodes = self._ai_enhance(nodes, queries)
            for n in ai_nodes:
                if n.id not in seen:
                    nodes.append(n)
                    seen.add(n.id)

        return nodes

    def _extract_lineage(self, sql: str) -> list[LineageNode]:
        nodes: list[LineageNode] = []
        sql_upper = sql.upper()

        source_tables = self._extract_source_tables(sql)
        target_table = self._extract_target_table(sql)

        for table in source_tables:
            node_id = f"source_{table}"
            nodes.append(LineageNode(
                id=node_id,
                name=table,
                node_type="source",
                dependencies=[],
                sql="",
                description=f"Source table: {table}",
            ))

        if target_table:
            node_id = f"target_{target_table}"
            deps = [f"source_{t}" for t in source_tables]
            nodes.append(LineageNode(
                id=node_id,
                name=target_table,
                node_type="target",
                dependencies=deps,
                sql=sql,
                description=f"Target table: {target_table}",
            ))
        elif source_tables:
            transform_id = f"transform_{hash(sql) & 0xFFFF:04x}"
            nodes.append(LineageNode(
                id=transform_id,
                name=f"transform_{transform_id[-4:]}",
                node_type="transform",
                dependencies=[f"source_{t}" for t in source_tables],
                sql=sql,
                description="SQL query transformation",
            ))

        return nodes

    def _extract_source_tables(self, sql: str) -> list[str]:
        pattern = r'(?:FROM|JOIN)\s+(\w+)'
        matches = re.findall(pattern, sql, re.IGNORECASE)
        # Filter out SQL keywords
        keywords = {"SELECT", "WHERE", "AND", "OR", "ON", "SET", "VALUES", "INTO", "AS"}
        return [m for m in matches if m.upper() not in keywords]

    def _extract_target_table(self, sql: str) -> str | None:
        match = re.match(r'INSERT\s+INTO\s+(\w+)', sql, re.IGNORECASE)
        if match:
            return match.group(1)
        match = re.match(r'CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?(\w+)', sql, re.IGNORECASE)
        if match:
            return match.group(1)
        return None

    def _ai_enhance(self, nodes: list[LineageNode], queries: list[QueryInfo]) -> list[LineageNode]:
        if not self.mimo:
            return []

        sql_text = "\n---\n".join(q.sql[:200] for q in queries[:5])
        response = self.mimo.chat(
            system="You are a data lineage expert. Analyze SQL queries and identify all data flow paths.",
            user=f"Extract data lineage from these queries:\n{sql_text}",
        )

        # Parse AI response for additional lineage insights
        return []

    def generate_mermaid(self, nodes: list[LineageNode]) -> str:
        lines = ["graph LR"]
        style_map = {
            "source": "fill:#4CAF50,color:#fff",
            "transform": "fill:#2196F3,color:#fff",
            "target": "fill:#FF9800,color:#fff",
        }

        for node in nodes:
            safe_id = node.id.replace(" ", "_")
            lines.append(f"    {safe_id}[\"{node.name}\"]")

        for node in nodes:
            for dep in node.dependencies:
                safe_from = dep.replace(" ", "_")
                safe_to = node.id.replace(" ", "_")
                lines.append(f"    {safe_from} --> {safe_to}")

        # Add styles
        for node_type, style in style_map.items():
            ids = [n.id.replace(" ", "_") for n in nodes if n.node_type == node_type]
            if ids:
                id_list = ",".join(ids)
                lines.append(f"    classDef {node_type} {style}")
                lines.append(f"    class {id_list} {node_type}")

        return "\n".join(lines)
