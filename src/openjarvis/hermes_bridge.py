"""Hermes → OpenJarvis data bridge.

Hermes is a data library only. It has no external event bus.
This module imports ``build_learning_graph()`` and Hermes memory cards
directly, wraps them with OpenJarvis/King Wen fields, and publishes
structured events onto the sovereign OpenJarvis EventBus.

Event types emitted:
- ``EventType.GRAPH_INGEST``       — full Hermes learning graph + OpenJarvis overlay
- ``EventType.MEMORY_CARD_ARRIVAL`` — individual Hermes memory cards
- ``EventType.PALETTE_UPDATE``      — Hermes terminal palette tokens for frontend
"""

from __future__ import annotations

import dataclasses
import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from openjarvis.core.events import EventBus, EventType, get_event_bus

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class HermesGraphPayload:
    """Wrapped Hermes learning graph with OpenJarvis sovereign fields."""

    source: str = "hermes"
    node_count: int = 0
    edge_count: int = 0
    nodes: List[Dict[str, Any]] = field(default_factory=list)
    edges: List[Dict[str, Any]] = field(default_factory=list)
    memory_cards: List[Dict[str, Any]] = field(default_factory=list)
    kingwen_session_id: Optional[str] = None
    capability_transitions: List[Dict[str, Any]] = field(default_factory=list)
    emotional_vector: Optional[Dict[str, Any]] = None
    palette: Optional[Dict[str, str]] = None


class HermesBridge:
    """Import bridge from Hermes learning graph into OpenJarvis EventBus."""

    def __init__(self, bus: Optional[EventBus] = None) -> None:
        self.bus = bus or get_event_bus()
        self._hermes_home: Optional[str] = None

    def _set_hermes_home(self) -> None:
        try:
            from hermes_constants import get_hermes_home  # type: ignore[import]
            self._hermes_home = str(get_hermes_home())
        except Exception:
            import os
            self._hermes_home = os.environ.get("HERMES_HOME") or str(
                __import__("pathlib").Path.home() / "AppData" / "Local" / "hermes"
            )

    def ingest_graph(self, query: Optional[str] = None) -> HermesGraphPayload:
        """Import Hermes ``build_learning_graph()`` and publish ``GRAPH_INGEST``.

        Returns the wrapped payload for downstream consumers.
        """
        try:
            from agent.learning_graph import build_learning_graph  # type: ignore[import]
            graph = build_learning_graph()
        except Exception as exc:
            logger.warning("Hermes graph import failed: %s", exc)
            graph = {"nodes": [], "edges": [], "memory_cards": []}

        nodes = graph.get("nodes", [])
        edges = graph.get("edges", [])
        memory_cards = graph.get("memory_cards", [])

        payload = HermesGraphPayload(
            source="hermes",
            node_count=len(nodes),
            edge_count=len(edges),
            nodes=nodes,
            edges=edges,
            memory_cards=memory_cards,
            kingwen_session_id=self._resolve_kingwen_session(),
            capability_transitions=self._compute_capability_transitions(nodes),
            emotional_vector=self._extract_emotional_vector(nodes),
            palette=self._load_palette(),
        )

        self.bus.publish(
            EventType.GRAPH_INGEST,
            dataclasses.asdict(payload),
        )

        for card in memory_cards:
            self.bus.publish(
                EventType.MEMORY_CARD_ARRIVAL,
                {
                    "title": card.get("title", ""),
                    "body": card.get("body", ""),
                    "source": card.get("source", "memory"),
                    "timestamp": card.get("timestamp"),
                    "graph_node_count": len(nodes),
                    "graph_edge_count": len(edges),
                },
            )

        if payload.palette:
            self.bus.publish(
                EventType.PALETTE_UPDATE,
                {
                    "palette": payload.palette,
                    "source": "hermes",
                    "dominant_hexagram_id": self._extract_dominant_hexagram(nodes),
                },
            )

        return payload

    def _resolve_kingwen_session(self) -> Optional[str]:
        try:
            from openjarvis.cli._oracle_speak import get_kingwen_session_id  # type: ignore[import]
            return get_kingwen_session_id()
        except Exception:
            return None

    def _compute_capability_transitions(self, nodes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        transitions: List[Dict[str, Any]] = []
        try:
            skill_nodes = [n for n in nodes if n.get("category") in ("skill", "plan", "tool")]
            for i in range(len(skill_nodes) - 1):
                current = skill_nodes[i]
                nxt = skill_nodes[i + 1]
                transitions.append(
                    {
                        "from": current.get("name"),
                        "to": nxt.get("name"),
                        "from_category": current.get("category"),
                        "to_category": nxt.get("category"),
                        "shared": bool(set(current.get("related", [])) & set(nxt.get("related", []))),
                        "state": "started" if nxt.get("use_count", 0) > 0 else "dropped",
                    }
                )
        except Exception as exc:
            logger.debug("Capability transitions failed: %s", exc)
        return transitions

    def _extract_emotional_vector(self, nodes: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        try:
            kingwen_nodes = [n for n in nodes if "kingwen" in n.get("name", "").lower() or "hexagram" in n.get("name", "").lower()]
            if not kingwen_nodes:
                return None
            top = kingwen_nodes[0]
            return {
                "voice_weight": float(top.get("use_count", 0)) / 100.0,
                "coherence": 0.5,
                "chaos": 0.3,
                "whimsy": 0.4,
                "dark_tone": 0.2,
                "porosity": 0.83,
                "source": "hermes-graph-voltage",
            }
        except Exception:
            return None

    def _load_palette(self) -> Optional[Dict[str, str]]:
        try:
            from agent.learning_graph_render import derive_palette  # type: ignore[import]
            try:
                from hermes_cli.skin_engine import get_active_skin  # type: ignore[import]
                skin = get_active_skin()
                primary = skin.get_color("ui_primary", "") or skin.get_color("banner_title", "#FFD700")
            except Exception:
                primary = "#FFD700"
            return derive_palette(primary, dark=True)
        except Exception:
            return None

    def _extract_dominant_hexagram(self, nodes: List[Dict[str, Any]]) -> Optional[int]:
        try:
            kingwen_nodes = [n for n in nodes if "kingwen" in n.get("name", "").lower()]
            if kingwen_nodes:
                return int(kingwen_nodes[0].get("name", "22").split("_")[-1])
            return 22
        except Exception:
            return 22


import dataclasses  # noqa: E402

__all__ = ["HermesBridge", "HermesGraphPayload"]
