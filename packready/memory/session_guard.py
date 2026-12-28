"""Short-term context window guard to keep multi-turn conversations bounded."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ConversationTurn:
    """Single user/assistant turn in short-term memory."""

    role: str
    content: str


@dataclass
class SessionContextGuard:
    """Maintains a sliding window of recent turns plus a compact summary of pruned turns."""

    max_turns: int = 8
    turns: list[ConversationTurn] = field(default_factory=list)
    archived_summary: list[str] = field(default_factory=list)

    def add_turn(self, role: str, content: str) -> None:
        """Append a turn and prune oldest turns if the context window is exceeded."""
        self.turns.append(ConversationTurn(role=role, content=content.strip()))
        while len(self.turns) > self.max_turns:
            evicted = self.turns.pop(0)
            snippet = evicted.content[:120].replace("\n", " ")
            self.archived_summary.append(f"{evicted.role}: {snippet}")
            # Cap archived summary lines so memory never grows unbounded.
            if len(self.archived_summary) > 10:
                self.archived_summary.pop(0)

    def render_context_block(self) -> str:
        """Render a compact context block suitable for injecting into agent prompts."""
        lines: list[str] = []
        if self.archived_summary:
            lines.append("Earlier conversation summary:")
            lines.extend(f"- {item}" for item in self.archived_summary)
        if self.turns:
            lines.append("Recent turns:")
            lines.extend(f"- {t.role}: {t.content}" for t in self.turns)
        return "\n".join(lines)
