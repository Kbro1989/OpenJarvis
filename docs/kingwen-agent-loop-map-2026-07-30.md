# King Wen → Jarvis Interaction + Skill-Usage Map

Source of truth: live `src/openjarvis/...` files, not memory summaries.
Date: 2026-07-30

## 1. Interaction Surface

| Layer | File | Role |
|---|---|---|
| Base agent wiring | `src/openjarvis/agents/_stubs.py` | `BaseAgent._emit_turn_start()` calls `provider.consult(...)` on every turn, stores `_kingwen_history`, sets voice preset/porosity/autonomy |
| Subconscious prompt injection | `src/openjarvis/agents/operative.py` | `_build_kingwen_directive()` + `_build_kingwen_directional_lore()` append King Wen blocks to system prompt before inference |
| Tool-call monitoring | `src/openjarvis/agents/operative.py` | `_update_kingwen_state_from_tools()` and `_monitor_kingwen_tool_call()` mutate latest turn weights from success/failure |
| Consensus router | `src/openjarvis/tools/kingwen_consensus_router.py` | Subscribes `KINGWEN_VOICE_COMPLETE`, republishes `KINGWEN_CONSENSUS_UPDATE` with porosity/vector/compliance |
| Actionable bridge | `src/openjarvis/tools/kingwen_actionable_bridge.py` | Registered tool `kingwen_actionable_bridge`; maps hexagram+phase+vector → Jarvis tool hint + VHDL transition check |
| Receptive map / skill cards | `src/openjarvis/tools/kingwen_receptive_map.py` | `top_k_consensus()` → `map_skill_cards_to_commands()` → executable plan; POG2 stage seeding |
| Oracle consult tool | `src/openjarvis/tools/kingwen_oracle_consult_tool.py` | Registered tool `kingwen_oracle_consult`; wraps `kingwen_engine_adapter.consult()` with full 512-state output |
| Emotion provider | `src/openjarvis/emotion/kingwen.py` | Deterministic 64-hex/512-state provider; loads registry/weights/reflections; exposes `consult()`, `voice_preset()`, `encode_tongue()` |
| Engine adapter | `src/openjarvis/emotion/kingwen_engine_adapter.py` | Wires provider into agent turn lifecycle |
| Prompts | `src/openjarvis/prompt/builder.py` | Persona/system prompt assembly; King Wen sections rebroadcast here |
| CLI surfaces | `src/openjarvis/cli/chat_cmd.py`, `ask.py` | `/oracle`, `/counsel`, `/kingwen` slash commands; chat command insertion at line 260 |

## 2. Skill Usage Paths

### A. Skill-card expansion
- Source of truth: `C:\Users\krist\Desktop\KING-WEN-I-CHING-IMMUTABLE-TABLES\scripts\build_hexagram_skill_cards.py`
- Builds `hexagram_full_expansion.json` with 64 expanded + 512 resolved
- Each hexagram gets 6 primary binary-slot cards + 6 appended legal crosswalk cards
- Category-seeded legal append: sovereign/transformer/dissipator/boundary each have distinct legal card order
- OpenJarvis renderer: `src/openjarvis/tools/kingwen_skill_card_renderer.py` mirrors the same append pattern

### B. Top-K router → executable commands
- `kingwen_receptive_map.py`: `top_k_consensus()` scores all 64 hexagrams by vector distance to consensus
- `map_skill_cards_to_commands()` converts cards → `JARVIS_TOOL_REGISTRY` commands
- `_stage_seed_commands()` injects missing POG2 stages when gap detected
- `top_k_executable_plan()` returns parallel executable plan with primary tools

### C. Consensus router
- `kingwen_consensus_router.py` listens to voice/consensus events
- Computes porosity/vector/trajectory → route_channel + tool_hint
- Channels: authoritative, coherent_execute, decisive, high_chaos, exploratory, suggest, guided_hold, local_default

### D. Actionable bridge
- `kingwen_actionable_bridge.py` registered tool
- Maps hexagram category/coherence/chaos → specific Jarvis tool call
- VHDL transition validation + Schauberger resonance + Voicebox payload generation

## 3. Agent-Layer Loop Needs

Current state:
- King Wen consult runs once at `_emit_turn_start()` per agent turn
- Result is injected into system prompt; weights are updated after tool execution
- Skills are rendered as cards → commands, but NOT dynamically selected during the agent loop
- The agent loop in `operative.py` and `orchestrator.py` uses static tool whitelist + loop guard

Gaps for skill-in-the-loop:

1. **No dynamic skill loading from King Wen cards**
   - Current: skill cards are rendered for display/Top-K plans
   - Needed: agent loop should load/activate skills matching current hexagram's legal/skill cards mid-loop

2. **No skill-card → tool binding at execution time**
   - Current: `build_skill_cards()` outputs domain → jarvis_tool mapping
   - Needed: `OperativeAgent.run()` should consult current hexagram's skill cards before tool selection, bias `self._tools` accordingly

3. **No multi-hex team routing**
   - Current: single consensus winner drives prompt
   - Needed: Top-K team (6-12 hexagrams) should partition work across parallel tool calls, not just suggest one path

4. **No skill contract validation**
   - Current: tool calls succeed/fail → weight mutation
   - Needed: verify called tool matches skill-card domain for current hex; if mismatch, update King Wen state + retry

5. **Missing phase-aware skill timer**
   - Current: porosity drives broadcast mode only
   - Needed: past/present/future phase should gate whether skills are loaded from history (past), active set (present), or pre-staged (future)

## 4. Proposed Agent-Loop Integration

Insert into `OperativeAgent.run()` and `OrchestratorAgent.run()`:

```python
# After _emit_turn_start(), before building messages
kingwen_skills = self._resolve_active_skill_cards()
if kingwen_skills:
    self._tools = self._intersect_tools_with_skills(self._tools, kingwen_skills)
    messages.append(Message(role=Role.SYSTEM, content=self._build_skill_activation_block(kingwen_skills)))
```

Helper methods to add to `BaseAgent` or `OperativeAgent`:
- `_resolve_active_skill_cards()` → from `_kingwen_history[-1]["category"]` + legal card seeds
- `_intersect_tools_with_skills(available_tools, skill_cards)` → filter/rank tools by card jarvis_tool mapping
- `_build_skill_activation_block(cards)` → system prompt fragment listing active skill paths
- `_validate_skill_contract(tool_call, skill_cards)` → post-execution compliance check

## 5. Skill Registry Contract

Skill cards now carry:
- `slot`, `bit`, `domain`, `jarvis_tool`, `symbol`
- Legal cards use `bit=L`, `symbol=⟦`
- Primary cards: slots 1-6, unchanged from legacy
- Legal cards: slots 7-12, category-seeded

Downstream consumers must preserve slot order; do not normalize or deduplicate across hexagrams.
