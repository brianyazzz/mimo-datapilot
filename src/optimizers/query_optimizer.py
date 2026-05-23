"""Query optimizer powered by MiMo AI."""

from __future__ import annotations

from ..mimo_client import MiMoClient
from ..models import OptimizationResult


class QueryOptimizer:
    """Analyzes and optimizes SQL queries using MiMo AI."""

    def __init__(self, mimo_client: MiMoClient | None = None) -> None:
        self.mimo = mimo_client

    def optimize(self, query: str) -> OptimizationResult:
        if not self.mimo:
            return self._basic_optimize(query)

        response = self.mimo.chat(
            system=(
                "You are an expert SQL query optimizer. Analyze the given query and provide:\n"
                "1. An optimized version of the query\n"
                "2. Specific suggestions for improvement\n"
                "3. Estimated performance improvement percentage\n"
                "Format: OPTIMIZED_QUERY: ... | SUGGESTIONS: ... | IMPROVEMENT: ...%"
            ),
            user=f"Optimize this SQL query:\n\n```sql\n{query}\n```",
        )

        return self._parse_optimization(query, response)

    def _basic_optimize(self, query: str) -> OptimizationResult:
        suggestions = []
        query_upper = query.upper()

        if "SELECT *" in query_upper:
            suggestions.append("Replace SELECT * with specific column names to reduce I/O")
        if "JOIN" in query_upper and "INDEX" not in query_upper:
            suggestions.append("Ensure join columns are indexed")
        if "ORDER BY" in query_upper and "LIMIT" not in query_upper:
            suggestions.append("Consider adding LIMIT if only top-N results are needed")
        if "NOT IN" in query_upper:
            suggestions.append("Consider replacing NOT IN with NOT EXISTS for better performance")
        if query_upper.count("JOIN") >= 3:
            suggestions.append("Multiple joins detected — consider using CTEs for readability and potential optimization")

        if not suggestions:
            suggestions.append("Query appears well-structured")

        return OptimizationResult(
            original_query=query,
            optimized_query=query,
            improvement_pct=0.0,
            suggestions=suggestions,
            estimated_savings="N/A (connect to MiMo for AI-powered optimization)",
        )

    def _parse_optimization(self, original: str, response: str) -> OptimizationResult:
        suggestions = []
        optimized = original
        improvement = 0.0

        for line in response.split("\n"):
            line_stripped = line.strip()
            if line_stripped.startswith("-") or line_stripped.startswith("*"):
                sug = line_stripped.lstrip("-* ").strip()
                if sug:
                    suggestions.append(sug)

        if "```sql" in response:
            parts = response.split("```sql")
            if len(parts) > 1:
                code_block = parts[1].split("```")[0].strip()
                if code_block:
                    optimized = code_block

        for token in response.split():
            if "%" in token:
                try:
                    val = float(token.replace("%", "").replace("~", "").replace(",", ""))
                    if 0 < val < 100:
                        improvement = val
                        break
                except ValueError:
                    pass

        if not suggestions:
            suggestions = ["See MiMo analysis above for detailed recommendations"]

        savings = f"~{improvement:.0f}% reduction in query execution time" if improvement > 0 else "See analysis"

        return OptimizationResult(
            original_query=original,
            optimized_query=optimized,
            improvement_pct=improvement,
            suggestions=suggestions,
            estimated_savings=savings,
        )
