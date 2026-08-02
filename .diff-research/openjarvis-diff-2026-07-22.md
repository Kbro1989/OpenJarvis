# OpenJarvis Git Diff Analysis — 2026-07-22

## 1. Diff Summary

### Changed Files
| File | Lines Changed | Type |
|------|---------------|------|
| `frontend/src/pages/JourneyPage.tsx` | +5 / -0 | Frontend palette |
| `src/openjarvis/cli/serve.py` | +23 / -0 | Startup Hermes bridge init |
| `src/openjarvis/core/events.py` | +4 / -0 | New event types |
| `src/openjarvis/core/journey_executor.py` | +20 / -0 | Hermes bridge preferred lookup |
| `src/openjarvis/emotion/kingwen.py` | +27 / -0 | Save string shotgun ingest |
| `src/openjarvis/emotion/kingwen_completion_injection.py` | +50 / -0 | Receptive inject-site literals |
| `src/openjarvis/server/kingwen/save_string.py` | +175 / -19 | Extended save string schema |
| `src/openjarvis/tools/kingwen_actionable_bridge.py` | +23 / -0 | 3D WebGL telemetry method |

**Total: 8 files, +327 insertions, -46 deletions**

---

## 2. Exact Diff Breakdown by File

### 2.1 frontend/src/pages/JourneyPage.tsx (+5/-0)

**Lines changed: 18, 120-122**

```diff
+import { applyPaletteToRoot, DEFAULT_PALETTE } from '../lib/palette_tokens';

+  useEffect(() => {
+    applyPaletteToRoot(DEFAULT_PALETTE);
+  }, []);
```

**Method inventory affected:**
- `JourneyPage()` (React functional component, line 26) — adds palette initialization side-effect

**Integration:**
- Frontend → palette_tokens module
- No backend coupling

---

### 2.2 src/openjarvis/cli/serve.py (+23/-0)

**Lines changed: 211-233**

```diff
+    # Hermes import bridge: publish learning graph + memory cards once at startup.
+    try:
+        from openjarvis.hermes_bridge import HermesBridge
+        from openjarvis.memory_card_adapter import MemoryCardAdapter
+
+        _hermes_bridge = HermesBridge(bus=bus)
+        _graph_payload = _hermes_bridge.ingest_graph()
+
+        _memory_adapter = MemoryCardAdapter(bus=bus)
+        _memory_cards = _memory_adapter.read_memory_files()
+        _memory_adapter.publish_cards(_memory_cards)
+
+        logger.info(
+            "Hermes bridge initialized: graph nodes=%d edges=%d memory_cards=%d dominant_hexagram=%s",
+            _graph_payload.node_count,
+            _graph_payload.edge_count,
+            len(_memory_cards),
+            _graph_payload.emotional_vector.get("dominant_hexagram_id") if _graph_payload.emotional_vector else None,
+        )
+    except Exception as exc:
+        logger.debug("Hermes bridge init failed: %s", exc)
```

**Method inventory affected:**
- `serve()` (line 101) — adds one-shot Hermes init block after `LEARN_AUTO_INGEST` subscription, before engine selection

**Call chain:**
`serve()` → `HermesBridge(bus=bus)` → `.ingest_graph()` → publishes `GRAPH_INGEST` events
→ `MemoryCardAdapter(bus=bus)` → `.read_memory_files()` → `.publish_cards()` → publishes `MEMORY_CARD_ARRIVAL` events

**Integration:**
- New Hermes data bridge at server startup
- Depends on: `EventBus`, `HermesBridge`, `MemoryCardAdapter`

---

### 2.3 src/openjarvis/core/events.py (+4/-0)

**Lines changed: 89-92**

```diff
+    # Hermes data ingestion bridge
+    GRAPH_INGEST = "graph_ingest"
+    MEMORY_CARD_ARRIVAL = "memory_card_arrival"
+    PALETTE_UPDATE = "palette_update"
```

**Method inventory affected:**
- `EventType` enum — 3 new members added after `LEARN_AUTO_INGEST`

**Integration:**
- Event taxonomy expansion used by `serve.py` (publisher) and downstream subscribers
- `PALETTE_UPDATE` currently only referenced in frontend; backend may subscribe later

---

### 2.4 src/openjarvis/core/journey_executor.py (+20/-0)

**Lines changed: 115-134**

```diff
+    def _run_lookup_script(self, query: str, autotags: Optional[List[str]]) -> Dict[str, Any]:
+        # Prefer live Hermes graph import; fall back to subprocess lookup script.
+        try:
+            from openjarvis.hermes_bridge import HermesBridge
+
+            _bridge = HermesBridge(bus=self.bus)
+            _payload = _bridge.ingest_graph(query)
+            return {
+                "source": "hermes-bridge",
+                "nodes": _payload.nodes,
+                "edges": _payload.edges,
+                "memory_cards": _payload.memory_cards,
+                "node_count": _payload.node_count,
+                "edge_count": _payload.edge_count,
+                "capability_transitions": _payload.capability_transitions,
+                "emotional_vector": _payload.emotional_vector,
+                "palette": _payload.palette,
+            }
+        except Exception:
+            pass
+
+        script = self.scripts_dir / "journey_lookup.py"
```

**Method inventory affected:**
- `JourneyExecutor._run_lookup_script()` — adds Hermes Bridge preference; falls back to existing subprocess

**Call chain:**
`JourneyExecutor.lookup()` → `_run_lookup_script()` → `HermesBridge.ingest_graph(query)` → enriched dict with `palette`, `emotional_vector`, `capability_transitions`

**Integration:**
- Deepens Hermes / Journey coupling
- New palette field propagates to `JourneyPage` frontend via API

---

### 2.5 src/openjarvis/emotion/kingwen.py (+27/-0)

**Lines changed: 1411-1437**

```diff
+    def ingest_shotgun_save_string(self, save_string: str) -> Dict[str, Any]:
+        """Ingests a Universal 18-Token Save String Protocol (v2.0) from King Wen POG3 substrate."""
+        try:
+            import sys
+            from pathlib import Path
+            kingwen_repo = Path(r"C:\Users\krist\Desktop\KING-WEN-I-CHING-IMMUTABLE-TABLES")
+            if str(kingwen_repo) not in sys.path:
+                sys.path.insert(0, str(kingwen_repo))
+            from src.core.pog3_hexagram_runtime_substrate import SaveStringAdapter, HexagramRuntimeEngine
+
+            adapter = SaveStringAdapter(HexagramRuntimeEngine("openjarvis_ingest"))
+            pellets = adapter.deserialize_64_hexagram_shotgun_save_string(save_string)
+            
+            return {
+                "status": "success",
+                "save_string_length": len(save_string),
+                "reconstructed_pellets_count": len(pellets),
+                "pellets": pellets
+            }
+        except Exception as exc:
+            LOGGER.error("Failed to ingest shotgun save string into OpenJarvis: %s", exc)
+            return {
+                "status": "error",
+                "reason": str(exc)
+            }
```

**Method inventory affected:**
- `KingWenEmotionProvider.ingest_shotgun_save_string()` — new public method at end of class

**Call chain:**
External/user call → `KingWenEmotionProvider.ingest_shotgun_save_string()` → dynamically imports `src.core.pog3_hexagram_runtime_substrate` → `SaveStringAdapter.deserialize_64_hexagram_shotgun_save_string()` → returns pellets

**Integration:**
- Hard dependency on absolute path `C:\Users\krist\Desktop\KING-WEN-I-CHING-IMMUTABLE-TABLES`
- Cross-repo coupling: King-Wen-I-CHING-IMMUTABLE-TABLES → OpenJarvis
- New path injection pattern; not environment-configurable except via sys.path manipulation

---

### 2.6 src/openjarvis/emotion/kingwen_completion_injection.py (+50/-0)

**Lines changed: 230-232, 238-244, 298-338**

```diff
+                    primary_pool=primary_pool or None,
+                    secondary_pool=secondary_pool or None,
+                    porosity_label=str(inject_site.get("porosity_label") or "").strip() or None,
+                    porosity_window=_compact_window(inject_site.get("porosity_window")),
+                    porosity_description=str(inject_site.get("porosity_description") or "").strip() or None,
+                    inject_reason=str(inject_site.get("reason") or "").strip() or None,
+                    line_states=_compact_line_states(res_item.get("line_states") or exp_item.get("line_states") or []),
+                    yao_vocabulary=_compact_yao_vocab(exp_item.get("yao_vocabulary") or {}),
+                    sample_paths=_compact_sample_paths(exp_item.get("sample_paths") or []),
```

Plus four compact helper functions at module level:

```diff
+def _compact_window(window: Optional[List[float]]) -> Optional[str]:
+def _compact_line_states(line_states: List[Dict[str, Any]]) -> Optional[str]:
+def _compact_yao_vocab(vocab: Dict[str, Any]) -> Optional[str]:
+def _compact_sample_paths(paths: List[Dict[str, Any]]) -> Optional[str]:
```

**Method inventory affected:**
- `KingWenCompletionInjectionEngine._build_batch()` — extended `AvatarSaveString.from_state()` kwargs with 9 new receptive fields
- New module-level helpers: `_compact_window`, `_compact_line_states`, `_compact_yao_vocab`, `_compact_sample_paths`

**Integration:**
- Bridges collapse_full_128_output.json receptive inject-site literals into compact save strings
- Prepares data for `AvatarSaveString` extended schema

---

### 2.7 src/openjarvis/server/kingwen/save_string.py (+175/-19)

**Lines changed: 10-13, 104-113, 139-151, 167-199, 206-243, 282-309, 349-367, 387-426, 442-484, 496-543**

Summary of changes:

1. **Imports:** Adds `base64`, `json`
2. **PHASE_MAP / PHASE_FULL_MAP** — expanded from 3 phases to 8 phases (`transition`, `resolution`, `dissolution`, `crystallization`, `void`)
3. **AvatarSaveString dataclass** — adds 9 new optional fields: `primary_pool`, `secondary_pool`, `porosity_label`, `porosity_window`, `porosity_description`, `inject_reason`, `line_states`, `yao_vocabulary`, `sample_paths`
4. **AvatarSaveString.to_compact()** — refactored to build `extra_fields` list, appends `INJECT=` payload via `_encode_inject_extra()`
5. **AvatarSaveString.from_compact()** — enhanced to parse `INJECT=` extra; also added extra field index expansion through index 19
6. **AvatarSaveString.from_state()** — signature expanded with 9 new keyword-only fields
7. **BatchSaveString.to_compact()** — refactored similarly for `INJECT=` handling
8. **BatchSaveString.from_compact()** — extends meta parsing through index 19
9. **New helper functions:** `_encode_inject_extra()`, `_decode_inject_extra()`, `_compact_window()`, `_compact_line_states()`, `_compact_yao_vocab()`, `_compact_sample_paths()`

**Method inventory affected:**
- `AvatarSaveString.to_compact()`, `from_compact()`, `from_state()`
- `BatchSaveString.to_compact()`, `from_compact()`
- New module-level helpers listed above

**Integration:**
- Core serialization layer for save-string protocol
- Used by `KingWenCompletionInjectionEngine._build_batch()` and `KingWenEmotionProvider.ingest_shotgun_save_string()`
- Base64+JSON envelope for extra fields is the wire format evolution

---

### 2.8 src/openjarvis/tools/kingwen_actionable_bridge.py (+23/-0)

**Lines changed: 350-370**

```diff
+    def compute_agency_3d_telemetry(
+        self,
+        hex_id: int,
+        coherence: float,
+        chaos: float,
+        rs3_actionable: str = "interact",
+    ) -> Dict[str, Any]:
+        """Binds RS3 actionables to 3D WebGL avatar posture, camera locking, and particle dispersion."""
+        mesh_stability = round(max(0.10, min(1.00, coherence)), 4)
+        camera_mode = "locked" if coherence >= 0.85 else "dynamic_pan"
+        particle_dispersion = round(chaos * 100.0, 2)
+        visual_prompt = f"Avatar executing RS3 '{rs3_actionable}' in hexagram {hex_id} spatial domain."
+
+        return {
+            "hexagram_id": hex_id,
+            "rs3_actionable": rs3_actionable,
+            "mesh_stability": mesh_stability,
+            "camera_track_mode": camera_mode,
+            "particle_dispersion": particle_dispersion,
+            "visual_prompt": visual_prompt,
+        }
```

**Method inventory affected:**
- `KingWenActionableBridgeTool.compute_agency_3d_telemetry()` — new tool method

**Integration:**
- RS3/avatar/WebGL frontend binding from King Wen oracle state
- Registered as `kingwen_actionable_bridge` tool; callable via agent tool registry

---

## 3. Full Method Inventory for Changed Files

### src/openjarvis/cli/serve.py
| Method | Line | Status |
|--------|------|--------|
| `serve()` | 101 | MODIFIED — HermesBridge init block added |

### src/openjarvis/core/events.py
| Method/Type | Line | Status |
|-------------|------|--------|
| `EventType` (Enum) | 21 | MODIFIED — +GRAPH_INGEST, +MEMORY_CARD_ARRIVAL, +PALETTE_UPDATE |

### src/openjarvis/core/journey_executor.py
| Method | Line | Status |
|--------|------|--------|
| `JourneyExecutor._run_lookup_script()` | 115 | MODIFIED — HermesBridge first, script fallback second |

### src/openjarvis/emotion/kingwen.py
| Method | Line | Status |
|--------|------|--------|
| `KingWenEmotionProvider.ingest_shotgun_save_string()` | 1411 | NEW |

### src/openjarvis/emotion/kingwen_completion_injection.py
| Method | Line | Status |
|--------|------|--------|
| `KingWenCompletionInjectionEngine._build_batch()` | 169 | MODIFIED — passes receptive inject-site literals |
| `_compact_window()` | 300 | NEW |
| `_compact_line_states()` | 306 | NEW |
| `_compact_yao_vocab()` | 316 | NEW |
| `_compact_sample_paths()` | 322 | NEW |

### src/openjarvis/server/kingwen/save_string.py
| Method | Line | Status |
|--------|------|--------|
| `AvatarSaveString.to_compact()` | 167 | MODIFIED — INJECT= envelope |
| `AvatarSaveString.from_compact()` | 201 | MODIFIED — INJECT= decode |
| `AvatarSaveString.from_state()` | 258 | MODIFIED — 9 new kwargs |
| `BatchSaveString.to_compact()` | 335 | MODIFIED — INJECT= envelope per entry |
| `BatchSaveString.from_compact()` | 369 | MODIFIED — INJECT= decode per entry |
| `_encode_inject_extra()` | 442 | NEW |
| `_decode_inject_extra()` | 460 | NEW |
| `_compact_window()` | 496 | NEW |
| `_compact_line_states()` | — | NEW |
| `_compact_yao_vocab()` | — | NEW |
| `_compact_sample_paths()` | — | NEW |

### src/openjarvis/tools/kingwen_actionable_bridge.py
| Method | Line | Status |
|--------|------|--------|
| `KingWenActionableBridgeTool.compute_agency_3d_telemetry()` | 350 | NEW |

### frontend/src/pages/JourneyPage.tsx
| Component | Line | Status |
|-----------|------|--------|
| `JourneyPage()` | 26 | MODIFIED — palette useEffect |

---

## 4. Integration Clusters

### Cluster A — Hermes Data Bridge (New Primary Cluster)
**Modules:** `cli/serve.py`, `core/events.py`, `core/journey_executor.py`, `emotion/kingwen.py`

**Dependencies:**
- `HermesBridge` → `ingest_graph()` → produces graph payload with `nodes`, `edges`, `memory_cards`, `capability_transitions`, `emotional_vector`, `palette`
- `MemoryCardAdapter` → `read_memory_files()` → `publish_cards()`
- `EventBus` ← publishes: `GRAPH_INGEST`, `MEMORY_CARD_ARRIVAL`, `PALETTE_UPDATE`

**Flow:**
```
serve() <boot>
  → HermesBridge(bus).ingest_graph() — one-shot
    → publish(GRAPH_INGEST, {nodes, edges, ...})
  → MemoryCardAdapter(bus).publish_cards()
    → publish(MEMORY_CARD_ARRIVAL)

journey_executor._run_lookup_script() <on-demand>
  → HermesBridge(bus).ingest_graph(query)
    → enriched payload includes palette+emotional_vector
    → palette propagates to JourneyPage frontend
```

---

### Cluster B — Save String Protocol Evolution
**Modules:** `server/kingwen/save_string.py`, `emotion/kingwen_completion_injection.py`

**Dependencies:**
- `AvatarSaveString` / `BatchSaveString` — serialize/deserialize extended save strings
- `_encode_inject_extra()` — base64+JSON envelope
- `_decode_inject_extra()` — base64+JSON decode
- `_compact_window()`, `_compact_line_states()`, `_compact_yao_vocab()`, `_compact_sample_paths()` — domain compactors

**Flow:**
```
kingwen_completion_injection._build_batch()
  → AvatarSaveString.from_state(primary_pool=..., secondary_pool=..., ...)
  → BatchSaveString(entries).to_compact()
    → per-entry _encode_inject_extra() → INJECT=<base64(json([...9 fields]))>

kingwen.ingest_shotgun_save_string()
  → from_compact(save_string)
    → _decode_inject_extra() → receptive fields unpacked
```

---

### Cluster C — Frontend Palette Injection
**Modules:** `frontend/src/pages/JourneyPage.tsx`, `core/events.py`

**Dependencies:**
- `applyPaletteToRoot(DEFAULT_PALETTE)` from `palette_tokens`
- `PALETTE_UPDATE` event type defined but not yet consumed server-side

**Flow:**
```
JourneyPage() mount
  → useEffect(applyPaletteToRoot, DEFAULT_PALETTE)
```

---

### Cluster D — 3D/Avatar Telemetry
**Modules:** `tools/kingwen_actionable_bridge.py`

**Dependencies:**
- Tool registry
- `KingWenActionableBridgeTool.execute()` → `compute_agency_3d_telemetry()` coined

**Flow:**
```
Agent tool call
  → compute_agency_3d_telemetry(hex_id, coherence, chaos)
    → {mesh_stability, camera_mode, particle_dispersion, visual_prompt}
    → consumed by RS3/WebGL frontend renderer
```

---

### Cluster E — King Wen Shotgun Ingest (Cross-Repo)
**Modules:** `emotion/kingwen.py`

**Dependencies:**
- Hardcoded path: `C:\Users\krist\Desktop\KING-WEN-I-CHING-IMMUTABLE-TABLES`
- External module: `src.core.pog3_hexagram_runtime_substrate.SaveStringAdapter`

**Flow:**
```
ingest_shotgun_save_string(s)
  → sys.path injection (hardcoded)
  → SaveStringAdapter(HexagramRuntimeEngine("openjarvis_ingest"))
  → adapter.deserialize_64_hexagram_shotgun_save_string(save_string)
```

---

## 5. Skill Cluster Mapping for Hermes

### Existing Skills Directly Impacted

| Skill | Impact | Action |
|-------|--------|--------|
| `openjarvis-kingwen-integration` | HIGH — New `ingest_shotgun_save_string()`, extended save string schema, 8-phase PHASE_MAP | SKILL UPDATE REQUIRED |
| `openjarvis-chat-integration` | MEDIUM — New tool `compute_agency_3d_telemetry()` registered under `kingwen_actionable_bridge` | SKILL UPDATE REQUIRED |
| `openjarvis-merge-discipline` | LOW — Merge precedence: save_string helpers duplicated between `kingwen.py` and `save_string.py` | MONITOR |
| `kingwen-learn-suite-runner` | HIGH — New GraphIngest + MemoryCard arrival events; HermesBridge boot flow | SKILL UPDATE REQUIRED |
| `hermes-self-upgrader` | LOW — LF→CRLF warnings surfaced on 4 files | NOTE |

### Suggested New Skill Additions

| Proposed Skill | Rationale |
|----------------|-----------|
| `openjarvis-hermes-bridge-pattern` | Documents one-shot Hermes init at `serve()` startup; GraphIngest/MemoryCard arrival contract; reuse pattern for `HermesBridge(bus=bus).ingest_graph()` |
| `kingwen-extended-save-string` | Documents 8-phase PHASE_MAP, INJECT= base64 envelope, 9 receptive inject-site fields, cross-module compact helper duplication |
| `openjarvis-palette-tokens` | Documents `applyPaletteToRoot(DEFAULT_PALETTE)` pattern; `PALETTE_UPDATE` event lifecycle |

### Cross-Repo Alert
The shotgun save string ingest (`kingwen.py`) introduces:
- **Hardcoded absolute path** `C:\Users\krist\Desktop\KING-WEN-I-CHING-IMMUTABLE-TABLES`
- **Dynamic sys.path injection** of a sister repository
- **Missing `KING_WEN_IMMUTABLE_TABLES` env check** in this specific method (unlike other methods in same file)

This is a maintainability risk and should be refactored to use the existing env-var pattern found elsewhere in `kingwen.py`.

---

## 6. Overlap / Duplication Notes

1. **`_compact_*` helpers defined twice:**
   - `src/openjarvis/emotion/kingwen_completion_injection.py` lines 300–338
   - `src/openjarvis/server/kingwen/save_string.py` lines ~496–543
   - Exact same logic, exact same signatures. Should be unified into a shared utility module.

2. **PHASE_MAP duplication risk:**
   - `PHASE_MAP` only in `save_string.py` now, but `kingwen.py` has inline `phase_map = {0:"past",1:"present",2:"future"}` at line 211. If new phases propagate, this local map will stale.

3. **HermesBridge bootstrap duplication:**
   - `serve.py` does one-shot init at startup (~line 218)
   - `journey_executor.py` does per-query init on fallback path (~line 120)
   - Both instantiate new `HermesBridge(bus=...)` objects. Consider singleton extraction.

---

## 7. Risk Assessment

| Risk | Severity | File |
|------|----------|------|
| Hardcoded absolute path for KING-WEN repo | HIGH | `kingwen.py:1414` |
| Duplicate `_compact_*` helper definitions | MEDIUM | `kingwen_completion_injection.py` + `save_string.py` |
| HermesBridge instantiated twice with same bus | LOW | `serve.py:217`, `journey_executor.py:120` |
| `LF → CRLF` on next git touch (cosmetic) | LOW | 4 files |
| INJECT= base64 envelope absent from legacy SINGLE_RE regex | MEDIUM | `save_string.py:486` (SINGLE_RE_LEGACY doesn't match INJECT format) |

---

*Generated by full git diff analysis of `C:\Users\krist\Desktop\OpenJarvis` against HEAD.*
