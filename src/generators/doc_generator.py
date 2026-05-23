"""Documentation generator powered by MiMo AI."""

from __future__ import annotations

from datetime import datetime

from ..mimo_client import MiMoClient
from ..models import TableInfo


class DataDocGenerator:
    """Generates documentation for database schemas."""

    def __init__(self, mimo_client: MiMoClient | None = None) -> None:
        self.mimo = mimo_client

    def generate_schema_docs(self, tables: list[TableInfo]) -> str:
        lines = [
            "# Database Schema Documentation",
            f"\n*Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}*",
            f"\n**Tables:** {len(tables)}\n",
        ]

        for table in tables:
            lines.append(f"\n## {table.name}")
            lines.append(f"\n**Schema:** {table.schema}  |  **Rows:** {table.row_count:,}  |  **Size:** {self._format_size(table.size_bytes)}")
            lines.append(f"\n**Columns:**\n")
            lines.append("| Column | Type | Nullable | Key | Description |")
            lines.append("|--------|------|----------|-----|-------------|")
            for col in table.columns:
                key = "PK" if col.is_pk else ("FK" if col.is_fk else "")
                nullable = "YES" if col.nullable else "NO"
                desc = col.stats.get("description", "")
                if not desc and self.mimo:
                    desc = self._ai_describe_column(table.name, col.name, col.dtype)
                lines.append(f"| {col.name} | {col.dtype} | {nullable} | {key} | {desc} |")

            if table.indexes:
                lines.append(f"\n**Indexes:** {', '.join(table.indexes)}")
            if table.constraints:
                lines.append(f"\n**Constraints:** {', '.join(table.constraints)}")

            if self.mimo:
                table_desc = self._ai_describe_table(table)
                lines.append(f"\n**Description:** {table_desc}")

        return "\n".join(lines)

    def generate_erd_description(self, tables: list[TableInfo]) -> str:
        lines = ["# Entity Relationship Diagram\n"]
        relationships = []

        for table in tables:
            for col in table.columns:
                if col.is_fk and col.fk_ref:
                    relationships.append(f"- **{table.name}**.{col.name} → **{col.fk_ref}**")

        lines.append("## Relationships\n")
        lines.extend(relationships)

        lines.append("\n## Entity Summary\n")
        for table in tables:
            pk_cols = [c.name for c in table.columns if c.is_pk]
            fk_cols = [c.name for c in table.columns if c.is_fk]
            lines.append(f"- **{table.name}**: PK=[{','.join(pk_cols)}] FK=[{','.join(fk_cols)}] {table.row_count:,} rows")

        return "\n".join(lines)

    def generate_data_dictionary(self, tables: list[TableInfo]) -> str:
        lines = ["# Data Dictionary\n"]
        for table in tables:
            lines.append(f"\n## {table.name}\n")
            for col in table.columns:
                desc = col.stats.get("description", "")
                if not desc and self.mimo:
                    desc = self._ai_describe_column(table.name, col.name, col.dtype)
                lines.append(f"- **{col.name}** (`{col.dtype}`): {desc or 'No description available'}")
        return "\n".join(lines)

    def _ai_describe_table(self, table: TableInfo) -> str:
        if not self.mimo:
            return f"The {table.name} table with {len(table.columns)} columns and {table.row_count:,} rows."
        col_list = ", ".join(c.name for c in table.columns[:10])
        response = self.mimo.chat(
            system="Write a concise 1-2 sentence description of a database table based on its name and columns.",
            user=f"Table: {table.name}\nColumns: {col_list}\nRows: {table.row_count:,}",
        )
        return response.split("\n")[0].strip()

    def _ai_describe_column(self, table: str, column: str, dtype: str) -> str:
        if not self.mimo:
            return ""
        response = self.mimo.chat(
            system="Write a very brief description (5-10 words) of what a database column stores based on its name and type.",
            user=f"Table: {table}, Column: {column}, Type: {dtype}",
        )
        return response.split("\n")[0].strip()[:100]

    @staticmethod
    def _format_size(size_bytes: int) -> str:
        for unit in ["B", "KB", "MB", "GB", "TB"]:
            if size_bytes < 1024:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024
        return f"{size_bytes:.1f} PB"
