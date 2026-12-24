from __future__ import annotations

from collections.abc import Callable
from typing import Any


class SubAgent:
    """A lab sub-agent that can only see and call its own tools."""

    name: str
    allowed_tools: frozenset[str]
    handlers: dict[str, Callable[..., dict[str, Any]]]

    def list_tools(self) -> list[str]:
        return sorted(self.allowed_tools)

    def call(self, tool_name: str, **kwargs: Any) -> dict[str, Any]:
        if tool_name not in self.allowed_tools:
            raise PermissionError(f"{self.name} cannot use tool {tool_name}")
        handler = self.handlers[tool_name]
        return handler(**kwargs)
