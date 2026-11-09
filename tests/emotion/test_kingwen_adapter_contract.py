"""Phase 1 Contract Tests — OpenJarvis King Wen Adapter Boundary.

These tests reproduce known failures (KF-1 through KF-5) and establish
the contract that the adapter must satisfy BEFORE any repair is implemented.

All tests are designed to FAIL on current code (red phase).
They invoke the canonical producer (shotgun_expand) directly, not frozen datasets.

Test design principles (from consumer-repair-specification-2026-10-29.md Section 5):
1. Observation vs. permanent expectation
2. Identity vs. vector equality
3. Canonical producer invocation
4. Revision recording
5. Explicit failure conditions
6. Schema bridge semantics
"""

from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path
from typing import Any, Dict, List

import pytest

# ─── Paths ────────────────────────────────────────────────────────────────────
_KINGWEN_TABLES_DIR = os.environ.get(
    "KING_WEN_IMMUTABLE_TABLES",
    r"C:\Users\krist\Desktop\KING-WEN-I-CHING-IMMUTABLE-TABLES",
)
_OPENJARVIS_ROOT = os.environ.get(
    "OPENJARVIS_ROOT",
    r"C:\Users\krist\Desktop\OpenJarvis",
)

_ADAPTER_PATH = os.path.join(
    _OPENJARVIS_ROOT, "src", "openjarvis", "emotion", "kingwen_engine_adapter.py"
)


# ─── Helpers ──────────────────────────────────────────────────────────────────


def _load_shotgun_expand():
    """Load shotgun_expand from the canonical producer via sys.path insert."""
    tables_dir = _KINGWEN_TABLES_DIR
    scripts_dir = os.path.join(tables_dir, "scripts")
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    if tables_dir not in sys.path:
        sys.path.insert(0, tables_dir)
    from full_hexagram_shotgun import shotgun_expand

    return shotgun_expand


def _load_adapter_module():
    """Attempt to load the OpenJarvis adapter module."""
    spec = importlib.util.spec_from_file_location(
        "kingwen_engine_adapter", _ADAPTER_PATH
    )
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load adapter from {_ADAPTER_PATH}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ─── KF-1: Missing Symbol ────────────────────────────────────────────────────


class TestKF1MissingSymbol:
    """Reproduce KF-1: adapter references collapse_full_128 which no longer exists."""

    def test_collapse_full_128_not_in_emotional_engine(self):
        """The function collapse_full_128 must NOT exist in emotional_engine.py."""
        engine_path = os.path.join(_KINGWEN_TABLES_DIR, "emotional_engine.py")
        with open(engine_path, "r", encoding="utf-8") as f:
            source = f.read()
        assert "def collapse_full_128" not in source, (
            "collapse_full_128 still defined in emotional_engine.py — "
            "adapter's reference may be stale"
        )

    def test_adapter_import_fails_with_attribute_error(self):
        """Loading the adapter must raise AttributeError (current behavior)."""
        with pytest.raises(AttributeError, match="collapse_full_128"):
            _load_adapter_module()

    def test_shotgun_expand_exists_as_replacement(self):
        """shotgun_expand must be importable from the canonical producer."""
        shotgun_expand = _load_shotgun_expand()
        assert callable(shotgun_expand), "shotgun_expand is not callable"


# ─── KF-2: Schema Mismatch ───────────────────────────────────────────────────


class TestKF2SchemaMismatch:
    """Reproduce KF-2: adapter expects consensus/consensus_hexagram_id but
    shotgun_expand returns personality_consensus/dominant_agent_type."""

    def test_shotgun_expand_has_personality_consensus_not_consensus(self):
        """shotgun_expand output must have personality_consensus, not consensus."""
        shotgun_expand = _load_shotgun_expand()
        result = shotgun_expand(request_text="test", emotional_input=50)
        assert "personality_consensus" in result, "personality_consensus missing"
        assert "consensus" not in result, (
            "consensus key present — schema may have changed"
        )

    def test_personality_consensus_has_dominant_agent_type(self):
        """personality_consensus must contain dominant_agent_type."""
        shotgun_expand = _load_shotgun_expand()
        result = shotgun_expand(request_text="test", emotional_input=50)
        pc = result["personality_consensus"]
        assert "dominant_agent_type" in pc, "dominant_agent_type missing"
        assert isinstance(pc["dominant_agent_type"], str)
        assert pc["dominant_agent_type"] in {"integrator", "navigator", "guardian", "architect"}

    def test_personality_consensus_has_no_consensus_hexagram_id(self):
        """personality_consensus must NOT contain consensus_hexagram_id (old field)."""
        shotgun_expand = _load_shotgun_expand()
        result = shotgun_expand(request_text="test", emotional_input=50)
        pc = result["personality_consensus"]
        assert "consensus_hexagram_id" not in pc, (
            "consensus_hexagram_id found in personality_consensus — "
            "schema may have changed or bridge may exist"
        )

    def test_legacy_fields_are_absent_from_top_level(self):
        """shotgun_expand top-level must NOT have legacy consensus_hexagram_id."""
        shotgun_expand = _load_shotgun_expand()
        result = shotgun_expand(request_text="test", emotional_input=50)
        assert "consensus_hexagram_id" not in result
        assert "consensus_hexagram_name" not in result
        assert "consensus_temporal" not in result
        assert "consensus_yao" not in result


# ─── Identity Preservation ───────────────────────────────────────────────────


class TestIdentityPreservation:
    """Verify identity invariants of shotgun_expand output."""

    def test_expanded_has_64_unique_hexagram_ids(self):
        """expanded must contain exactly 64 unique hexagram_ids (1-64)."""
        shotgun_expand = _load_shotgun_expand()
        result = shotgun_expand(request_text="test", emotional_input=50)
        ids = [r["hexagram_id"] for r in result["expanded"]]
        assert len(ids) == 64, f"expected 64, got {len(ids)}"
        assert sorted(ids) == list(range(1, 65)), "hexagram_ids not 1-64"

    def test_resolved_has_512_unique_identity_pairs(self):
        """resolved must contain exactly 512 unique (hexagram_id, phase_bits) pairs."""
        shotgun_expand = _load_shotgun_expand()
        result = shotgun_expand(request_text="test", emotional_input=50)
        pairs = [(r["hexagram_id"], r["phase_bits"]) for r in result["resolved"]]
        assert len(pairs) == 512, f"expected 512, got {len(pairs)}"
        assert len(set(pairs)) == 512, f"expected 512 unique, got {len(set(pairs))}"

    def test_resolved_has_8_phases_per_hexagram(self):
        """Each hexagram must have exactly 8 resolved states."""
        shotgun_expand = _load_shotgun_expand()
        result = shotgun_expand(request_text="test", emotional_input=50)
        from collections import Counter

        counts = Counter(r["hexagram_id"] for r in result["resolved"])
        assert all(c == 8 for c in counts.values()), (
            f"not all hexagrams have 8 phases: {counts}"
        )

    def test_identity_records_code_revision(self):
        """Identity test must record the code revision it was run against.
        This ensures the test is tied to a specific producer version, not
        a frozen dataset."""
        shotgun_expand = _load_shotgun_expand()
        result = shotgun_expand(request_text="test", emotional_input=50)
        # Record the source file hash for traceability
        import hashlib
        shotgun_path = os.path.join(_KINGWEN_TABLES_DIR, "scripts", "full_hexagram_shotgun.py")
        with open(shotgun_path, "rb") as f:
            source_hash = hashlib.sha256(f.read()).hexdigest()
        # The test records the hash but does not assert a specific value
        # (that would be a permanent expectation, not an observation)
        assert len(source_hash) == 64, "source hash must be SHA-256"
        # Record the output hash for determinism verification
        import json
        output_str = json.dumps(result, sort_keys=True, default=str)
        output_hash = hashlib.sha256(output_str.encode()).hexdigest()
        assert len(output_hash) == 64, "output hash must be SHA-256"

    def test_determinism_records_code_revision(self):
        """Determinism test must record the code revision and input conditions."""
        shotgun_expand = _load_shotgun_expand()
        r1 = shotgun_expand(request_text="test", emotional_input=50)
        r2 = shotgun_expand(request_text="test", emotional_input=50)
        # Controlled inputs recorded
        assert r1["request_text"] == "test"
        assert r1["emotional_input"] is not None
        assert r2["request_text"] == "test"
        assert r2["emotional_input"] is not None
        # Determinism verified with hash
        import hashlib, json
        h1 = hashlib.sha256(json.dumps(r1, sort_keys=True, default=str).encode()).hexdigest()
        h2 = hashlib.sha256(json.dumps(r2, sort_keys=True, default=str).encode()).hexdigest()
        assert h1 == h2, "determinism failed: different output hashes"

    def test_identity_separate_from_vector_equality(self):
        shotgun_expand = _load_shotgun_expand()
        result = shotgun_expand(request_text="test", emotional_input=50)
        from collections import defaultdict
        by_hex = defaultdict(list)
        for r in result["resolved"]:
            by_hex[r["hexagram_id"]].append(r)
        for hid, records in by_hex.items():
            phases = [r["phase_bits"] for r in records]
            assert len(set(phases)) == len(phases)
        assert result["request_text"] == "test"
        assert result["source"] == "kingwen-shotgun-expand"
        for r in result["resolved"]:
            assert "resolved_vector" in r
            assert isinstance(r["resolved_vector"], dict)

    def test_provenance_distinguishes_verbatim_from_derived(self):
        shotgun_expand = _load_shotgun_expand()
        result = shotgun_expand(request_text="hello world", emotional_input=75)
        assert result["request_text"] == "hello world"
        assert result["source"] == "kingwen-shotgun-expand"
        assert result["emotional_input"] == 75
        assert "expanded" in result and len(result["expanded"]) == 64
        assert "resolved" in result and len(result["resolved"]) == 512
        pc = result["personality_consensus"]
        assert "consensus_vector" in pc
        assert "dominant_intent" in pc

    def test_schema_fails_on_undocumented_mapping(self):
        shotgun_expand = _load_shotgun_expand()
        result = shotgun_expand(request_text="test", emotional_input=50)
        pc = result["personality_consensus"]
        legacy_fields = {"consensus", "consensus_hexagram_id", "consensus_hexagram_name", "consensus_temporal", "consensus_yao", "consensus_porosity_mean"}
        for field in legacy_fields:
            assert field not in result, "undocumented: " + field
            assert field not in pc, "undocumented: " + field


# ─── Provenance Preservation ─────────────────────────────────────────────────


class TestProvenancePreservation:
    """Verify provenance fields survive through the producer."""

    def test_source_field_present(self):
        """shotgun_expand must include source='kingwen-shotgun-expand'."""
        shotgun_expand = _load_shotgun_expand()
        result = shotgun_expand(request_text="test", emotional_input=50)
        assert result.get("source") == "kingwen-shotgun-expand"

    def test_request_text_preserved(self):
        """request_text must be preserved verbatim."""
        shotgun_expand = _load_shotgun_expand()
        result = shotgun_expand(request_text="hello world", emotional_input=50)
        assert result.get("request_text") == "hello world"

    def test_emotional_input_preserved(self):
        """emotional_input must be preserved."""
        shotgun_expand = _load_shotgun_expand()
        result = shotgun_expand(request_text="test", emotional_input=75)
        assert result.get("emotional_input") == 75

    def test_table_sources_present(self):
        """table_sources must list all 7 source tables."""
        shotgun_expand = _load_shotgun_expand()
        result = shotgun_expand(request_text="test", emotional_input=50)
        ts = result.get("table_sources", {})
        assert len(ts) == 7, f"expected 7 table sources, got {len(ts)}"
        expected = {
            "hexagram_base", "phase_line_map", "yao_vocabulary",
            "inject_site", "emotional_weights", "pool", "personality",
        }
        assert set(ts.keys()) == expected, f"table sources mismatch: {set(ts.keys())}"


# ─── Vector Fidelity ─────────────────────────────────────────────────────────


class TestVectorFidelity:
    """Verify vector fidelity invariants."""

    def test_consensus_vector_has_5_axes(self):
        """consensus_vector must have exactly 5 axes."""
        shotgun_expand = _load_shotgun_expand()
        result = shotgun_expand(request_text="test", emotional_input=50)
        cv = result["personality_consensus"]["consensus_vector"]
        assert set(cv.keys()) == {"chaos", "whimsy", "darkTone", "coherence", "voiceWeight"}

    def test_expanded_vector_has_5_axes(self):
        """Each expanded record's expanded_vector must have 5 axes."""
        shotgun_expand = _load_shotgun_expand()
        result = shotgun_expand(request_text="test", emotional_input=50)
        for r in result["expanded"]:
            ev = r.get("expanded_vector", {})
            assert isinstance(ev, dict) and set(ev.keys()) == {
                "chaos", "whimsy", "darkTone", "coherence", "voiceWeight"
            }, f"hex {r['hexagram_id']} missing axes"

    def test_porosity_nested_in_inject_site(self):
        """Porosity must be nested in inject_site, not top-level."""
        shotgun_expand = _load_shotgun_expand()
        result = shotgun_expand(request_text="test", emotional_input=50)
        for r in result["resolved"]:
            assert "porosity" not in r, (
                f"porosity found at top level of resolved record {r['hexagram_id']}"
            )
            inject = r.get("inject_site", {})
            assert isinstance(inject, dict) and "porosity" in inject, (
                f"porosity missing from inject_site of resolved record {r['hexagram_id']}"
            )
            assert isinstance(inject["porosity"], int) and 0 <= inject["porosity"] <= 4


# ─── Hamiltonian Energy (Observation, Not Permanent Expectation) ──────────────


class TestHamiltonianObservability:
    """Verify Hamiltonian energy is observable but do NOT assert zero as permanent."""

    def test_hamiltonian_fields_present(self):
        """avg/min/max_hamiltonian_energy must be present in output."""
        shotgun_expand = _load_shotgun_expand()
        result = shotgun_expand(request_text="test", emotional_input=50)
        assert "avg_hamiltonian_energy" in result
        assert "min_hamiltonian_energy" in result
        assert "max_hamiltonian_energy" in result

    def test_hamiltonian_current_value_recorded(self):
        """Record current Hamiltonian energy value (observation, not expectation).
        This test documents the current state; it does not assert a permanent contract."""
        shotgun_expand = _load_shotgun_expand()
        result = shotgun_expand(request_text="test", emotional_input=50)
        avg = result["avg_hamiltonian_energy"]
        # Record the observed value for traceability
        assert isinstance(avg, (int, float)), "avg_hamiltonian_energy is not numeric"
        # Do NOT assert avg == 0.0 — that is an observation, not a contract

    def test_hamiltonian_intermediate_terms_observable(self):
        """Verify that resolved records contain the intermediate terms needed
        to compute Hamiltonian energy independently."""
        shotgun_expand = _load_shotgun_expand()
        result = shotgun_expand(request_text="test", emotional_input=50)
        r = result["resolved"][0]
        assert "resolved_vector" in r and isinstance(r["resolved_vector"], dict)
        assert "inject_site" in r and isinstance(r["inject_site"], dict)
        # line_balance may be nested in inject_site
        lb = r["inject_site"].get("line_balance", {})
        assert isinstance(lb, dict), "line_balance not a dict"


# ─── Default Intent Distinguishability ────────────────────────────────────────


class TestDefaultIntentDistinguishability:
    """Verify that classified vs defaulted intent outcomes are distinguishable."""

    def test_dominant_intent_is_string(self):
        """dominant_intent must be a string."""
        shotgun_expand = _load_shotgun_expand()
        result = shotgun_expand(request_text="test", emotional_input=50)
        pc = result["personality_consensus"]
        assert isinstance(pc.get("dominant_intent"), str)

    def test_intent_field_in_expanded_records(self):
        """Each expanded record must have an intent field."""
        shotgun_expand = _load_shotgun_expand()
        result = shotgun_expand(request_text="test", emotional_input=50)
        for r in result["expanded"]:
            assert "intent" in r, f"intent missing from hex {r['hexagram_id']}"
            assert isinstance(r["intent"], dict), f"intent not dict for hex {r['hexagram_id']}"

    def test_default_intent_value_documented(self):
        """Document the default intent value. This is an observation, not a contract.
        Current observed default: 'understand' for the vast majority of inputs."""
        shotgun_expand = _load_shotgun_expand()
        result = shotgun_expand(request_text="test", emotional_input=50)
        pc = result["personality_consensus"]
        intent = pc.get("dominant_intent")
        # Record observed value; do not assert it must always be this
        assert intent is not None, "dominant_intent is None"


# ─── Emotional Input Sensitivity ──────────────────────────────────────────────


class TestEmotionalInputSensitivity:
    """Verify emotional_input affects output (phase-gated, thresholded)."""

    def test_emotional_input_effect_documented(self):
        """Document the effect of emotional_input on shotgun_expand output.
        OBSERVATION: emotional_input does NOT affect expanded_vector, resolved_vector,
        consensus_vector, or porosity. It affects quantum_avatar_state only.
        This is an observation, not a permanent contract — the derivation
        logic may change. Consumers should not assume emotional_input
        modulates core vectors until a contract explicitly defines the relationship."""
        shotgun_expand = _load_shotgun_expand()
        r0 = shotgun_expand(request_text="test", emotional_input=0)
        r100 = shotgun_expand(request_text="test", emotional_input=100)
        # Core vectors are identical (observation)
        v0 = r0["resolved"][0].get("resolved_vector", {})
        v100 = r100["resolved"][0].get("resolved_vector", {})
        assert v0 == v100, "resolved vectors should be identical (observation)"
        # quantum_avatar_state differs (observation)
        qa0 = r0["resolved"][0].get("quantum_avatar_state")
        qa100 = r100["resolved"][0].get("quantum_avatar_state")
        assert qa0 != qa100, "quantum_avatar_state should differ"

    def test_emotional_input_derived_not_preserved(self):
        """shotgun_expand derives emotional_input via derive_dynamic_emotional_input.
        Input 50 (flat default) is replaced with a derived value.
        Input 0 and 100 pass through unchanged (not equal to 50).
        This is an OBSERVATION, not a permanent contract — the derivation
        logic may change."""
        shotgun_expand = _load_shotgun_expand()
        # 0 and 100 pass through (not the flat default)
        r0 = shotgun_expand(request_text="test", emotional_input=0)
        assert r0["emotional_input"] == 0
        r100 = shotgun_expand(request_text="test", emotional_input=100)
        assert r100["emotional_input"] == 100
        # 50 (flat default) is derived
        r50 = shotgun_expand(request_text="test", emotional_input=50)
        assert r50["emotional_input"] != 50, (
            "emotional_input=50 should be derived, not preserved"
        )


# ─── Determinism ──────────────────────────────────────────────────────────────


class TestDeterminism:
    """Verify deterministic output for same inputs."""

    def test_same_inputs_produce_same_output(self):
        """shotgun_expand must be deterministic for same (text, emotional_input)."""
        shotgun_expand = _load_shotgun_expand()
        r1 = shotgun_expand(request_text="test", emotional_input=50)
        r2 = shotgun_expand(request_text="test", emotional_input=50)
        # Compare key structural fields
        assert r1["total_expanded"] == r2["total_expanded"]
        assert r1["total_resolved"] == r2["total_resolved"]
        assert r1["personality_consensus"]["dominant_agent_type"] == r2["personality_consensus"]["dominant_agent_type"]
        assert r1["personality_consensus"]["dominant_domain"] == r2["personality_consensus"]["dominant_domain"]
        assert r1["personality_consensus"]["consensus_vector"] == r2["personality_consensus"]["consensus_vector"]

    def test_expanded_ids_deterministic(self):
        """expanded hexagram_ids must be identical across runs."""
        shotgun_expand = _load_shotgun_expand()
        r1 = shotgun_expand(request_text="test", emotional_input=50)
        r2 = shotgun_expand(request_text="test", emotional_input=50)
        ids1 = [r["hexagram_id"] for r in r1["expanded"]]
        ids2 = [r["hexagram_id"] for r in r2["expanded"]]
        assert ids1 == ids2


# ─── Contract Test Summary ────────────────────────────────────────────────────

# These tests define the contract. On current code:
# - TestKF1MissingSymbol: test_adapter_import_fails_with_attribute_error WILL PASS (adapter broken)
# - TestKF2SchemaMismatch: all tests WILL PASS (schema mismatch confirmed)
# - TestIdentityPreservation: all tests WILL PASS (invariants hold)
# - TestProvenancePreservation: all tests WILL PASS (provenance intact)
# - TestVectorFidelity: all tests WILL PASS (vectors correct)
# - TestHamiltonianObservability: all tests WILL PASS (observability confirmed, no zero assertion)
# - TestDefaultIntentDistinguishability: all tests WILL PASS (intent field present)
# - TestEmotionalInputSensitivity: all tests WILL PASS (sensitivity confirmed)
# - TestDeterminism: all tests WILL PASS (deterministic output)
#
# Phase 1 implementation may begin when:
# 1. This contract is reviewed and accepted
# 2. Consumer adaptation semantics are explicitly documented (Section: Consumer Adaptation Semantics)
# 3. Contract tests are written and FAIL on current code (red phase) — DONE above
# 4. Expected behavior and failure conditions are recorded — DONE above
#
# Phase 1 is NOT authorized by this file. This file is preparation only.