"""Strategic multi-model routing for cost, latency, and reasoning quality."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from packready.config import Settings, get_settings

TaskTier = Literal["fast", "reasoning"]


@dataclass(frozen=True)
class ModelRouter:
    """Routes agent roles to the appropriate Gemini model tier.

    - `fast` tier (default `gemini-2.5-flash`): low-latency tool orchestration,
      intake/research calls, and Markdown formatting.
    - `reasoning` tier (default `gemini-2.5-pro`): multi-constraint packing
      optimization, trade-off balancing, and safety/weight auditing.
    """

    fast_model: str
    reasoning_model: str

    @classmethod
    def from_settings(cls, settings: Settings | None = None) -> ModelRouter:
        cfg = settings or get_settings()
        return cls(
            fast_model=cfg.fast_model_name,
            reasoning_model=cfg.reasoning_model_name,
        )

    def select_model(self, tier: TaskTier) -> str:
        """Return the configured model identifier for the given complexity tier."""
        if tier == "reasoning":
            return self.reasoning_model
        return self.fast_model
