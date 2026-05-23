"""MiMo AI client with throttle, retry, and token tracking."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

from .config import MiMoConfig


@dataclass
class TokenTracker:
    total_prompt_tokens: int = 0
    total_completion_tokens: int = 0
    total_requests: int = 0

    @property
    def total_tokens(self) -> int:
        return self.total_prompt_tokens + self.total_completion_tokens

    def record(self, prompt_tokens: int, completion_tokens: int) -> None:
        self.total_prompt_tokens += prompt_tokens
        self.total_completion_tokens += completion_tokens
        self.total_requests += 1


class MiMoClient:
    """Thin wrapper around OpenAI-compatible API with retry and throttling."""

    def __init__(self, config: MiMoConfig, mock: bool = False) -> None:
        self.config = config
        self.mock = mock
        self.tracker = TokenTracker()
        self._last_request: float = 0.0
        self._min_interval: float = 0.1  # 100ms between requests
        self._max_retries: int = 3

        if not mock:
            from openai import OpenAI
            self._client = OpenAI(
                api_key=config.api_key or "sk-placeholder",
                base_url=config.base_url,
            )
        else:
            self._client = None

    def _throttle(self) -> None:
        elapsed = time.time() - self._last_request
        if elapsed < self._min_interval:
            time.sleep(self._min_interval - elapsed)
        self._last_request = time.time()

    def chat(self, system: str, user: str, temperature: float | None = None) -> str:
        if self.mock:
            return self._mock_response(system, user)

        temp = temperature if temperature is not None else self.config.temperature
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]

        for attempt in range(self._max_retries):
            try:
                self._throttle()
                resp = self._client.chat.completions.create(
                    model=self.config.model,
                    messages=messages,
                    max_tokens=self.config.max_tokens,
                    temperature=temp,
                )
                usage = resp.usage
                if usage:
                    self.tracker.record(usage.prompt_tokens, usage.completion_tokens)
                return resp.choices[0].message.content or ""
            except Exception:
                if attempt == self._max_retries - 1:
                    raise
                time.sleep(2 ** attempt)

        return ""

    def _mock_response(self, system: str, user: str) -> str:
        """Generate a deterministic mock response for testing."""
        self.tracker.record(500, 800)
        if "schema" in system.lower() or "table" in user.lower():
            return (
                "## Schema Analysis\n\n"
                "**Issues Found:**\n"
                "1. Missing index on foreign key column `user_id` in orders table\n"
                "2. Wide table detected: analytics_events has 62 columns\n"
                "3. Missing created_at timestamp on products table\n\n"
                "**Recommendations:**\n"
                "- Add composite index on (user_id, created_at) for orders\n"
                "- Consider vertical partitioning for analytics_events\n"
                "- Add audit columns (created_at, updated_at) to all tables"
            )
        if "optim" in system.lower() or "sql" in user.lower():
            return (
                "## Query Optimization\n\n"
                "**Optimized Query:**\n"
                "```sql\n"
                "WITH filtered_users AS (\n"
                "  SELECT id, email FROM users WHERE created_at > '2024-01-01'\n"
                ")\n"
                "SELECT f.id, f.email, COUNT(o.id) as order_count\n"
                "FROM filtered_users f\n"
                "JOIN orders o ON o.user_id = f.id\n"
                "GROUP BY f.id, f.email\n"
                "```\n\n"
                "**Improvement:** ~42% faster execution\n"
                "**Savings:** Estimated $120/month in compute costs"
            )
        if "lineage" in system.lower():
            return (
                "## Data Lineage\n\n"
                "Source tables: users, orders, products\n"
                "Transform: ETL aggregation pipeline\n"
                "Target: analytics_events, reporting tables"
            )
        if "quality" in system.lower():
            return (
                "## Quality Assessment\n\n"
                "Overall score: 85/100\n"
                "Critical issues: 2\n"
                "Warnings: 5"
            )
        if "document" in system.lower():
            return (
                "## Documentation\n\n"
                "The users table stores registered user accounts with authentication "
                "details, profile information, and account status."
            )
        return "MiMo analysis complete. See detailed results above."
