"""Hermes memory card adapter for OpenJarvis.

Converts Hermes ``MEMORY.md`` / ``USER.md`` memory cards into
OpenJarvis ``JourneyMatch``-compatible payloads and publishes
``MEMORY_CARD_ARRIVAL`` events onto the sovereign bus.

Hermes memory format:
- Split on ``\\n§\\n``
- Each card: source, timestamp, title, body
"""

from __future__ import annotations

import logging
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from openjarvis.core.events import EventBus, EventType, get_event_bus

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class MemoryCard:
    source: str = "memory"
    timestamp: Optional[int] = None
    title: str = ""
    body: str = ""
    tags: List[str] = field(default_factory=list)


class MemoryCardAdapter:
    """Read Hermes memory files and publish memory-card events."""

    def __init__(self, bus: Optional[EventBus] = None, hermes_home: Optional[Path] = None) -> None:
        self.bus = bus or get_event_bus()
        self.hermes_home = hermes_home or self._default_hermes_home()

    @staticmethod
    def _default_hermes_home() -> Path:
        env = os.environ.get("HERMES_HOME") or os.environ.get("APPDATA")
        if env:
            return Path(env) / "hermes"
        return Path.home() / "AppData" / "Local" / "hermes"

    def read_memory_files(self) -> List[MemoryCard]:
        """Parse MEMORY.md and USER.md into structured cards."""
        cards: List[MemoryCard] = []
        for filename in ("MEMORY.md", "USER.md"):
            path = self.hermes_home / filename
            if not path.exists():
                continue
            try:
                text = path.read_text(encoding="utf-8")
                cards.extend(self._parse_markdown(text, source=filename.lower()))
            except Exception as exc:
                logger.warning("Failed to read %s: %s", path, exc)
        return cards

    def _parse_markdown(self, text: str, source: str) -> List[MemoryCard]:
        """Split Hermes markdown memory file into cards."""
        cards: List[MemoryCard] = []
        sections = re.split(r"\n§\n", text)
        for section in sections:
            section = section.strip()
            if not section:
                continue
            card = self._parse_section(section, source)
            if card:
                cards.append(card)
        return cards

    def _parse_section(self, section: str, source: str) -> Optional[MemoryCard]:
        try:
            lines = section.splitlines()
            header = lines[0].strip() if lines else ""
            body_start = 1
            timestamp = None
            title = header
            card_source = source

            if header.startswith("## ") or header.startswith("# "):
                title = header.lstrip("# ").strip()
            elif header.startswith("§"):
                title = header.lstrip("§").strip()

            if len(lines) > 1 and lines[-1].strip().isdigit():
                timestamp = int(lines[-1].strip())
                body_start = len(lines) - 1

            body = "\n".join(lines[body_start:]).strip()
            if not body:
                body = title
                title = source

            return MemoryCard(
                source=card_source,
                timestamp=timestamp,
                title=title,
                body=body,
                tags=self._extract_tags(title + " " + body),
            )
        except Exception:
            return None

    @staticmethod
    def _extract_tags(text: str) -> List[str]:
        tags: List[str] = []
        for keyword in ("kingwen", "openjarvis", "hermes", "POG2", "voice", "king wen", "jarvis", "sovereign"):
            if keyword.lower() in text.lower():
                tags.append(keyword.lower().replace(" ", "-"))
        return tags

    def publish_cards(self, cards: Optional[List[MemoryCard]] = None) -> List[MemoryCard]:
        """Publish memory cards as MEMORY_CARD_ARRIVAL events."""
        cards = cards or self.read_memory_files()
        published: List[MemoryCard] = []
        for card in cards:
            try:
                self.bus.publish(
                    EventType.MEMORY_CARD_ARRIVAL,
                    {
                        "source": card.source,
                        "timestamp": card.timestamp,
                        "title": card.title,
                        "body": card.body[:1024],
                        "tags": card.tags,
                    },
                )
                published.append(card)
            except Exception as exc:
                logger.debug("Memory card publish failed: %s", exc)
        logger.info("Published %d memory cards", len(published))
        return published

    def to_journey_matches(self, cards: Optional[List[MemoryCard]] = None) -> List[Dict[str, Any]]:
        """Convert memory cards into JourneyMatch-compatible dicts."""
        cards = cards or self.read_memory_files()
        matches: List[Dict[str, Any]] = []
        for idx, card in enumerate(cards):
            matches.append(
                {
                    "session_id": f"memory-{card.timestamp or idx}",
                    "score": 0.7 if card.timestamp else 0.5,
                    "synaptic_weight": 0.7 if card.timestamp else 0.5,
                    "intent": card.title,
                    "cluster": card.tags or ["memory"],
                    "related_sessions": [],
                    "path": f"hermes:{card.source}",
                    "artifact_type": "memory_card",
                    "surface": "hermes",
                    "body": card.body[:1024],
                    "tags": card.tags,
                }
            )
        return matches


__all__ = ["MemoryCardAdapter", "MemoryCard"]
