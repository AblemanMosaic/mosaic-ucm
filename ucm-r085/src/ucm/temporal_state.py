"""Temporal State Systems contracts and deterministic reference realizations.

The module turns event-sourcing lessons into constitutional primitives without
making an event log a new source of authority.  It is pure computation.  UCM's
existing Journal, Dependency and Evidence Graph, CCP, Operational Gateway and
Transtemporal Custody remain the owners of durable history, impact, current-use
admissibility, effects and archive reconstruction respectively.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any

from uclop.canonical import exact_keys, require, root


BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}

EVENT_KINDS = {
    "COMMAND", "DECISION", "FACT", "OBSERVATION", "CORRECTION",
    "DELIVERY", "CHECKPOINT",
}
REPLAY_MODES = {"STRICT_ORIGINAL", "UPCAST_TO_CURRENT", "MIXED_VERSION"}
CLAIM_LEVELS = {
    "EXACT_BYTES", "LOGICAL_STATE", "SEMANTIC_STATE", "OBSERVATIONAL_STATE",
    "CURRENT_USE", "BEST_EFFORT",
}
REDUCERS = {
    "PIPPI_COURTHOUSE_WITHDRAWAL_V1",
    "TRANSACTIONAL_COUNTER_V1",
    "ARCHIVE_DOCUMENT_V1",
}

READER_CONTRACTS = {
    "PIPPI_COURTHOUSE_WITHDRAWAL_V1": {
        "REQUEST_SUBMITTED:v1": "COMMAND",
        "REQUEST_WITHDRAWN:v1": "DECISION",
        "RESULT_RETURNED:v1": "OBSERVATION",
    },
    "TRANSACTIONAL_COUNTER_V1": {
        "COUNTER_INCREMENTED:v1": "FACT",
        "DELIVERY_PENDING:v1": "DELIVERY",
        "DELIVERY_ACKNOWLEDGED:v1": "DELIVERY",
    },
    "ARCHIVE_DOCUMENT_V1": {
        "DOCUMENT_SET:v1": "FACT",
        "DOCUMENT_APPEND:v1": "FACT",
        "DOCUMENT_CORRECT:v1": "CORRECTION",
    },
}


def _root_value(value: Any, code: str, *, optional: bool = False) -> str | None:
    if optional and value is None:
        return None
    require(type(value) is str and len(value) == 64
            and all(ch in "0123456789abcdef" for ch in value), code)
    return value


def _strings(value: Any, code: str) -> list[str]:
    require(type(value) is list and value == sorted(set(value))
            and all(type(row) is str and row for row in value), code)
    return list(value)


def _event_ref(history_id: str, event_id: str) -> str:
    return f"{history_id}:{event_id}"


def _reader_contract(reducer_id: str, events: list[dict[str, Any]],
                     replay_mode: str, reader_versions: list[str]) -> dict[str, Any]:
    require(reducer_id in READER_CONTRACTS, "TSS_REDUCER_UNSUPPORTED")
    require(replay_mode in REPLAY_MODES, "TSS_REPLAY_MODE_INVALID")
    require(replay_mode == "STRICT_ORIGINAL", "TSS_REPLAY_IMPLEMENTATION_UNAVAILABLE")
    readers = _strings(reader_versions, "TSS_READER_VERSIONS_INVALID")
    supported = READER_CONTRACTS[reducer_id]
    require(readers and set(readers) <= set(supported), "TSS_READER_DECLARATION_UNSUPPORTED")
    required = sorted({f"{event['event_type']}:v{event['schema_version']}" for event in events})
    require(set(required) <= set(readers), "TSS_HISTORICAL_READER_MISSING")
    for event in events:
        reader = f"{event['event_type']}:v{event['schema_version']}"
        require(supported[reader] == event["statement_kind"], "TSS_STATEMENT_KIND_READER_MISMATCH")
    body = {"schema": "mosaic.ucm.temporal-reader-contract.v0.1",
            "reducer_id": reducer_id, "replay_mode": replay_mode,
            "declared_reader_versions": readers, "required_reader_versions": required,
            "upcasters": [], **BOUNDARY}
    return {**body, "reader_contract_root": root(body)}


def temporal_state_contract() -> dict[str, Any]:
    primitives = [
        ("AUTHORITATIVE_HISTORY", "Names the exact source, epoch, genesis and current head."),
        ("TYPED_STATEMENT", "Keeps commands, decisions, facts and observations distinct."),
        ("CONDITIONAL_TRANSITION", "Commits only against a complete read set, including absence predicates."),
        ("TEMPORAL_COORDINATES", "Separates occurrence, record, valid and governance/effect time."),
        ("CAUSAL_CUT", "Names a bounded multi-stream cut and any causally missing events."),
        ("PROJECTION", "Binds derived state to exact source positions, reducer and reader versions."),
        ("REPLAY_INTERPRETER", "Pins strict, upcast or mixed-version replay behavior."),
        ("CORRECTION_AND_COMPENSATION", "Preserves original facts while separating correction from authorized compensation."),
        ("DELIVERY_STATE", "Separates source commit, publication, delivery, application, acknowledgement and witness."),
        ("RETENTION_HORIZON", "States the earliest reconstructable position for each claim level."),
    ]
    invariants = [
        ("TSS-I01", "History integrity, completeness and freshness are independent claims."),
        ("TSS-I02", "A command or decision is never laundered into an observed fact."),
        ("TSS-I03", "Every admitted write rechecks the complete declared read set atomically."),
        ("TSS-I04", "Negative and range predicates participate in conflict detection."),
        ("TSS-I05", "Per-stream order does not imply a complete multi-stream causal cut."),
        ("TSS-I06", "Projection state carries source positions, reducer identity and lag."),
        ("TSS-I07", "Replay pins historical reader/upcaster identities and refuses unknown forms."),
        ("TSS-I08", "Corrections append; original records are never rewritten."),
        ("TSS-I09", "Compensation remains a separately authorized effect."),
        ("TSS-I10", "Commit, publish, deliver, apply, acknowledge and witness are distinct states."),
        ("TSS-I11", "Uncertain effect custody is reconcile-only and never redispatched."),
        ("TSS-I12", "Snapshots are accelerators, not alternate authority records."),
        ("TSS-I13", "Retention policy cannot claim reconstruction before its declared horizon."),
        ("TSS-I14", "Writer cutover and migration remain shadowed until exact correspondence passes."),
        ("TSS-I15", "No temporal record, signature, root or successful replay grants authority."),
    ]
    owners = [
        {"concern": "APPLICATION_OBLIGATIONS", "owner": "AMCAS"},
        {"concern": "TURN_CONTEXT_AND_WORK_SELECTION", "owner": "PIPPI"},
        {"concern": "DURABLE_ORDERED_HISTORY", "owner": "INTEGRATION_JOURNAL"},
        {"concern": "DEPENDENCY_AND_INVALIDATION", "owner": "DEPENDENCY_EVIDENCE_GRAPH"},
        {"concern": "POINT_OF_USE_ADMISSIBILITY", "owner": "CCP"},
        {"concern": "EFFECT_CUSTODY", "owner": "OPERATIONAL_GATEWAY"},
        {"concern": "REVISION_RECONSTRUCTION", "owner": "TRANSTEMPORAL_CUSTODY"},
    ]
    realizations = [
        {"realization_id": "AUTHORITATIVE_EVENT_STREAM", "canonical_source": "ORDERED_EVENT_HISTORY",
         "suitable_for": ["AUDIT", "REPLAY", "TEMPORAL_CORRECTION"]},
        {"realization_id": "CURRENT_STATE_WITH_CHANGE_FEED", "canonical_source": "TRANSACTIONAL_STATE",
         "suitable_for": ["CONDITIONAL_WRITE", "OUTBOX_DELIVERY", "CURRENT_USE"]},
        {"realization_id": "BASE_SNAPSHOT_PLUS_SUFFIX", "canonical_source": "CONTENT_ADDRESSED_ARCHIVE",
         "suitable_for": ["COMPACT_CUSTODY", "RETENTION", "EXACT_RECONSTRUCTION"]},
    ]
    body = {
        "schema": "mosaic.ucm.temporal-state-contract.v0.1",
        "contract_id": "UCM.TEMPORAL_STATE_SYSTEMS.V1",
        "working_label_status": "DESCRIPTIVE_UNRESOLVED_CORPUS_TERM",
        "primitives": [{"primitive_id": key, "definition": text} for key, text in primitives],
        "invariants": [{"invariant_id": key, "statement": text, "classification": "CM1"}
                       for key, text in invariants],
        "cm2_preferences": [
            "MINIMIZE_REPLAY_COST_WITHOUT_WEAKENING_CLAIM_HORIZON",
            "MINIMIZE_PROJECTION_LAG_WITHOUT_WIDENING_AUTHORITY",
            "PREFER_REUSE_OF_EXISTING_UCM_OWNERS",
        ],
        "owners": owners,
        "realizations": realizations,
        "effect_policy": "PURE_RECORDS_ONLY_EFFECTS_REMAIN_AT_OPERATIONAL_GATEWAY",
        **BOUNDARY,
    }
    return {**body, "contract_root": root(body)}


def validate_temporal_state_contract(value: Any) -> dict[str, Any]:
    expected = temporal_state_contract()
    require(value == expected, "TSS_CONTRACT_INVALID")
    return deepcopy(expected)


def compile_temporal_state_ir(contract: dict[str, Any]) -> dict[str, Any]:
    contract = validate_temporal_state_contract(contract)
    pure = {"TSS-I03", "TSS-I04", "TSS-I05", "TSS-I06", "TSS-I07",
            "TSS-I08", "TSS-I12", "TSS-I13", "TSS-I15"}
    obligations = []
    for invariant in contract["invariants"]:
        iid = invariant["invariant_id"]
        mode = "PURE_UCL_TESSERA_PREDICATE" if iid in pure else "EXTERNAL_EVIDENCE_BOUNDARY"
        body = {"obligation_id": iid, "statement": invariant["statement"],
                "lowering_mode": mode, "effectful": iid in {"TSS-I09", "TSS-I11", "TSS-I14"}}
        obligations.append({**body, "obligation_root": root(body)})
    body = {"schema": "mosaic.ucl-tessera.temporal-state-ir.v0.1",
            "contract_root": contract["contract_root"], "obligations": obligations,
            "obligation_count": len(obligations),
            "compiler_claim": "OBLIGATION_CLASSIFICATION_NOT_NATIVE_CODE_EXECUTION",
            **BOUNDARY}
    return {**body, "ir_root": root(body)}


def _event(*, history_id: str, stream_epoch: str, position: int,
           previous_event_root: str | None, raw: dict[str, Any]) -> dict[str, Any]:
    exact_keys(raw, {"event_id", "statement_kind", "event_type", "schema_version",
                     "occurred_at", "recorded_at", "valid_from", "valid_to",
                     "governance_time", "effect_time", "causation_refs",
                     "correlation_id", "payload", "authority_root"})
    require(type(raw["event_id"]) is str and raw["event_id"], "TSS_EVENT_ID_INVALID")
    require(raw["statement_kind"] in EVENT_KINDS, "TSS_STATEMENT_KIND_INVALID")
    require(type(raw["event_type"]) is str and raw["event_type"], "TSS_EVENT_TYPE_INVALID")
    require(type(raw["schema_version"]) is int and raw["schema_version"] >= 1,
            "TSS_SCHEMA_VERSION_INVALID")
    for field in ("occurred_at", "recorded_at", "valid_from", "governance_time"):
        require(type(raw[field]) is int and raw[field] >= 0, "TSS_TIME_INVALID")
    for field in ("valid_to", "effect_time"):
        require(raw[field] is None or (type(raw[field]) is int and raw[field] >= 0),
                "TSS_TIME_INVALID")
    require(raw["valid_to"] is None or raw["valid_to"] >= raw["valid_from"],
            "TSS_VALID_INTERVAL_INVALID")
    causes = _strings(raw["causation_refs"], "TSS_CAUSATION_INVALID")
    require(all(":" in value and all(part for part in value.split(":", 1))
                for value in causes), "TSS_CAUSATION_SCOPE_INVALID")
    require(type(raw["correlation_id"]) is str and raw["correlation_id"],
            "TSS_CORRELATION_INVALID")
    require(type(raw["payload"]) is dict, "TSS_PAYLOAD_INVALID")
    _root_value(raw["authority_root"], "TSS_AUTHORITY_ROOT_INVALID", optional=True)
    body = {"schema": "mosaic.ucm.temporal-event.v0.1", "history_id": history_id,
            "stream_epoch": stream_epoch, "position": position,
            "previous_event_root": previous_event_root,
            "event_ref": _event_ref(history_id, raw["event_id"]), **deepcopy(raw),
            "causation_refs": causes, **BOUNDARY}
    return {**body, "event_root": root(body)}


def build_temporal_history(*, history_id: str, stream_epoch: str,
                           genesis_root: str, events: list[dict[str, Any]],
                           retention_horizons: dict[str, int]) -> dict[str, Any]:
    require(type(history_id) is str and history_id and type(stream_epoch) is str
            and stream_epoch, "TSS_HISTORY_ID_INVALID")
    _root_value(genesis_root, "TSS_GENESIS_ROOT_INVALID")
    require(type(events) is list, "TSS_EVENTS_INVALID")
    require(type(retention_horizons) is dict and retention_horizons,
            "TSS_RETENTION_HORIZON_INVALID")
    require(list(retention_horizons) == sorted(retention_horizons)
            and set(retention_horizons) <= CLAIM_LEVELS
            and all(type(value) is int and 0 <= value <= len(events)
                    for value in retention_horizons.values()),
            "TSS_RETENTION_HORIZON_INVALID")
    built, seen = [], set()
    previous = genesis_root
    for position, raw in enumerate(events, 1):
        event = _event(history_id=history_id, stream_epoch=stream_epoch,
                       position=position, previous_event_root=previous, raw=raw)
        require(event["event_id"] not in seen, "TSS_EVENT_ID_DUPLICATE")
        seen.add(event["event_id"]); built.append(event); previous = event["event_root"]
    body = {"schema": "mosaic.ucm.temporal-history.v0.1", "history_id": history_id,
            "stream_epoch": stream_epoch, "genesis_root": genesis_root,
            "events": built, "event_count": len(built), "head_root": previous,
            "retention_horizons": deepcopy(retention_horizons),
            "claim_levels": sorted(retention_horizons),
            "history_claims": {"integrity": "CHAIN_RECOMPUTED",
                               "completeness": "DECLARED_DENOMINATOR_ONLY",
                               "freshness": "NOT_ESTABLISHED_BY_HISTORY"},
            **BOUNDARY}
    return {**body, "history_root": root(body)}


def validate_temporal_history(value: Any) -> dict[str, Any]:
    require(type(value) is dict and type(value.get("events")) is list,
            "TSS_HISTORY_INVALID")
    raw_events = []
    derived = {"schema", "history_id", "stream_epoch", "position",
               "previous_event_root", "event_ref", "event_root", *BOUNDARY.keys()}
    for event in value["events"]:
        require(type(event) is dict, "TSS_HISTORY_INVALID")
        raw_events.append({key: deepcopy(raw) for key, raw in event.items() if key not in derived})
    expected = build_temporal_history(
        history_id=value.get("history_id"), stream_epoch=value.get("stream_epoch"),
        genesis_root=value.get("genesis_root"), events=raw_events,
        retention_horizons=value.get("retention_horizons"))
    require(value == expected, "TSS_HISTORY_INVALID")
    return deepcopy(expected)


def _reduce(reducer_id: str, events: list[dict[str, Any]], state: dict[str, Any] | None = None) -> dict[str, Any]:
    require(reducer_id in REDUCERS, "TSS_REDUCER_UNSUPPORTED")
    if reducer_id == "PIPPI_COURTHOUSE_WITHDRAWAL_V1":
        result = deepcopy(state or {"request_state": "NONE", "returned_results": 0,
                                    "admitted_results": 0})
        for event in events:
            kind = event["event_type"]
            if kind == "REQUEST_SUBMITTED": result["request_state"] = "ACTIVE"
            elif kind == "REQUEST_WITHDRAWN": result["request_state"] = "WITHDRAWN"
            elif kind == "RESULT_RETURNED":
                result["returned_results"] += 1
                if result["request_state"] == "ACTIVE": result["admitted_results"] += 1
                else: result["last_result_disposition"] = "RETAINED_NOT_ADMITTED_AFTER_WITHDRAWAL"
        return result
    if reducer_id == "TRANSACTIONAL_COUNTER_V1":
        result = deepcopy(state or {"counter": 0, "applied_operation_ids": [],
                                    "delivery_state": {}})
        for event in events:
            if event["event_type"] == "COUNTER_INCREMENTED":
                operation_id = event["payload"]["operation_id"]
                if operation_id not in result["applied_operation_ids"]:
                    result["counter"] += event["payload"]["amount"]
                    result["applied_operation_ids"].append(operation_id)
            elif event["event_type"] == "DELIVERY_PENDING":
                result["delivery_state"][event["payload"]["operation_id"]] = "PENDING"
            elif event["event_type"] == "DELIVERY_ACKNOWLEDGED":
                result["delivery_state"][event["payload"]["operation_id"]] = "ACKNOWLEDGED"
        result["applied_operation_ids"].sort()
        return result
    result = deepcopy(state or {"text": "", "corrections": []})
    for event in events:
        if event["event_type"] == "DOCUMENT_SET": result["text"] = event["payload"]["text"]
        elif event["event_type"] == "DOCUMENT_APPEND": result["text"] += event["payload"]["text"]
        elif event["event_type"] == "DOCUMENT_CORRECT":
            result["text"] = event["payload"]["corrected_text"]
            result["corrections"].append(event["event_id"])
    return result


def build_temporal_projection(*, history: dict[str, Any], reducer_id: str,
                              at_position: int, replay_mode: str,
                              reader_versions: list[str], claim_level: str) -> dict[str, Any]:
    history = validate_temporal_history(history)
    require(type(at_position) is int and 0 <= at_position <= history["event_count"],
            "TSS_PROJECTION_POSITION_INVALID")
    require(claim_level in history["claim_levels"], "TSS_CLAIM_LEVEL_UNAVAILABLE")
    require(claim_level != "CURRENT_USE", "TSS_CURRENT_USE_REQUIRES_CCP")
    require(at_position >= history["retention_horizons"][claim_level],
            "TSS_RECONSTRUCTION_BEFORE_HORIZON_REFUSED")
    selected = history["events"][:at_position]
    reader_contract = _reader_contract(reducer_id, selected, replay_mode, reader_versions)
    state = _reduce(reducer_id, selected)
    body = {"schema": "mosaic.ucm.temporal-projection.v0.1",
            "history_root": history["history_root"], "history_id": history["history_id"],
            "stream_epoch": history["stream_epoch"], "source_position": at_position,
            "source_head_root": (history["genesis_root"] if at_position == 0
                                 else selected[-1]["event_root"]),
            "reducer_id": reducer_id, "replay_mode": replay_mode,
            "reader_versions": reader_contract["declared_reader_versions"],
            "reader_contract_root": reader_contract["reader_contract_root"],
            "claim_level": claim_level,
            "state": state, "projection_lag": history["event_count"] - at_position,
            "projection_is_authority": False, **BOUNDARY}
    return {**body, "projection_root": root(body)}


def evaluate_conditional_transition(*, history: dict[str, Any],
                                    expected_history_head_root: str,
                                    read_predicates: list[dict[str, Any]],
                                    proposed_events: list[dict[str, Any]]) -> dict[str, Any]:
    history = validate_temporal_history(history)
    _root_value(expected_history_head_root, "TSS_EXPECTED_HEAD_INVALID")
    require(type(read_predicates) is list and read_predicates, "TSS_READ_SET_INVALID")
    require(type(proposed_events) is list and proposed_events, "TSS_PROPOSED_EVENTS_INVALID")
    failures = []
    event_ids = {event["event_id"] for event in history["events"]}
    event_types = {event["event_type"] for event in history["events"]}
    if expected_history_head_root != history["head_root"]:
        failures.append("HISTORY_HEAD_CHANGED")
    normalized = []
    for predicate in read_predicates:
        exact_keys(predicate, {"predicate_id", "kind", "expected"})
        require(type(predicate["predicate_id"]) is str and predicate["predicate_id"],
                "TSS_PREDICATE_ID_INVALID")
        kind, expected = predicate["kind"], predicate["expected"]
        require(kind in {"HEAD_EQUALS", "EVENT_ID_ABSENT", "EVENT_TYPE_ABSENT",
                         "RECORDED_AT_RANGE_EMPTY", "VALID_AT_EVENT_TYPE_ABSENT"},
                "TSS_PREDICATE_KIND_INVALID")
        if kind == "HEAD_EQUALS" and expected != history["head_root"]: failures.append(predicate["predicate_id"])
        if kind == "EVENT_ID_ABSENT" and expected in event_ids: failures.append(predicate["predicate_id"])
        if kind == "EVENT_TYPE_ABSENT" and expected in event_types: failures.append(predicate["predicate_id"])
        if kind == "RECORDED_AT_RANGE_EMPTY":
            require(type(expected) is dict and set(expected) == {"start", "end"}
                    and type(expected["start"]) is int and type(expected["end"]) is int
                    and 0 <= expected["start"] <= expected["end"],
                    "TSS_PREDICATE_RANGE_INVALID")
            if any(expected["start"] <= event["recorded_at"] <= expected["end"]
                   for event in history["events"]):
                failures.append(predicate["predicate_id"])
        if kind == "VALID_AT_EVENT_TYPE_ABSENT":
            require(type(expected) is dict and set(expected) == {"event_type", "at"}
                    and type(expected["event_type"]) is str and expected["event_type"]
                    and type(expected["at"]) is int and expected["at"] >= 0,
                    "TSS_PREDICATE_RANGE_INVALID")
            if any(event["event_type"] == expected["event_type"]
                   and event["valid_from"] <= expected["at"]
                   and (event["valid_to"] is None or expected["at"] <= event["valid_to"])
                   for event in history["events"]):
                failures.append(predicate["predicate_id"])
        normalized.append(deepcopy(predicate))
    require(len({row["predicate_id"] for row in normalized}) == len(normalized),
            "TSS_PREDICATE_ID_DUPLICATE")
    status = "ADMIT" if not failures else "REFUSE_CONFLICT"
    successor = None
    if status == "ADMIT":
        prior = []
        derived = {"schema", "history_id", "stream_epoch", "position", "previous_event_root",
                   "event_ref", "event_root", *BOUNDARY.keys()}
        for event in history["events"]:
            prior.append({key: deepcopy(raw) for key, raw in event.items() if key not in derived})
        successor = build_temporal_history(
            history_id=history["history_id"], stream_epoch=history["stream_epoch"],
            genesis_root=history["genesis_root"], events=prior + deepcopy(proposed_events),
            retention_horizons=history["retention_horizons"])
    proposed_events_root = root(deepcopy(proposed_events))
    body = {"schema": "mosaic.ucm.temporal-transition-decision.v0.1",
            "history_root": history["history_root"],
            "observed_history_head_root": history["head_root"],
            "expected_history_head_root": expected_history_head_root,
            "read_predicates": normalized,
            "proposed_event_count": len(proposed_events),
            "proposed_events_root": proposed_events_root,
            "status": status, "reason_codes": sorted(set(failures)),
            "successor_history": successor, "effect_authorized": False, **BOUNDARY}
    return {**body, "decision_root": root(body)}


def build_causal_cut(*, histories: list[dict[str, Any]], positions: dict[str, int],
                     expected_histories: list[dict[str, str]]) -> dict[str, Any]:
    require(type(histories) is list and histories and type(positions) is dict
            and type(expected_histories) is list and expected_histories,
            "TSS_CAUSAL_CUT_INPUT_INVALID")
    validated = [validate_temporal_history(value) for value in histories]
    by_id = {value["history_id"]: value for value in validated}
    expected_by_id = {}
    for row in expected_histories:
        exact_keys(row, {"history_id", "stream_epoch", "history_root"})
        _root_value(row["history_root"], "TSS_CAUSAL_CUT_EXPECTED_ROOT_INVALID")
        require(type(row["history_id"]) is str and row["history_id"]
                and type(row["stream_epoch"]) is str and row["stream_epoch"],
                "TSS_CAUSAL_CUT_EXPECTED_SCOPE_INVALID")
        expected_by_id[row["history_id"]] = deepcopy(row)
    require(len(expected_by_id) == len(expected_histories)
            and len(by_id) == len(validated)
            and set(positions) == set(by_id) == set(expected_by_id),
            "TSS_CAUSAL_CUT_DENOMINATOR_INVALID")
    require(all(history["stream_epoch"] == expected_by_id[history["history_id"]]["stream_epoch"]
                and history["history_root"] == expected_by_id[history["history_id"]]["history_root"]
                for history in validated), "TSS_CAUSAL_CUT_EXPECTED_SCOPE_MISMATCH")
    included, all_refs = set(), set()
    for history in validated:
        position = positions[history["history_id"]]
        require(type(position) is int and 0 <= position <= history["event_count"],
                "TSS_CAUSAL_CUT_POSITION_INVALID")
        all_refs |= {event["event_ref"] for event in history["events"]}
        included |= {event["event_ref"] for event in history["events"][:position]}
    causes = {cause for history in validated
              for event in history["events"][:positions[history["history_id"]]]
              for cause in event["causation_refs"]}
    missing = sorted(cause for cause in causes if cause in all_refs and cause not in included)
    unresolved = sorted(cause for cause in causes if cause not in all_refs)
    status = ("INCOMPLETE_UNRESOLVED_CAUSALITY" if unresolved else
              "INCOMPLETE_IN_FLIGHT_CAUSALITY" if missing else "COMPLETE")
    body = {"schema": "mosaic.ucm.temporal-causal-cut.v0.1",
            "expected_histories": [expected_by_id[key] for key in sorted(expected_by_id)],
            "history_roots": sorted(value["history_root"] for value in validated),
            "positions": {key: positions[key] for key in sorted(positions)},
            "included_event_refs": sorted(included), "missing_causal_refs": missing,
            "unresolved_causal_refs": unresolved, "status": status,
            **BOUNDARY}
    return {**body, "causal_cut_root": root(body)}


def reconstruct_from_base(*, history: dict[str, Any], base_projection: dict[str, Any],
                          target_position: int, claim_level: str) -> dict[str, Any]:
    history = validate_temporal_history(history)
    require(type(base_projection) is dict and base_projection.get("history_root") == history["history_root"],
            "TSS_BASE_PROJECTION_HISTORY_MISMATCH")
    require(base_projection.get("projection_root") == root({key: deepcopy(raw)
            for key, raw in base_projection.items() if key != "projection_root"}),
            "TSS_BASE_PROJECTION_INVALID")
    base_position = base_projection.get("source_position")
    require(type(target_position) is int and type(base_position) is int
            and claim_level in history["retention_horizons"]
            and history["retention_horizons"][claim_level] <= base_position <= target_position
            <= history["event_count"], "TSS_RECONSTRUCTION_RANGE_INVALID")
    require(claim_level in history["claim_levels"], "TSS_CLAIM_LEVEL_UNAVAILABLE")
    require(claim_level != "CURRENT_USE", "TSS_CURRENT_USE_REQUIRES_CCP")
    expected_base = build_temporal_projection(
        history=history, reducer_id=base_projection.get("reducer_id"),
        at_position=base_position, replay_mode=base_projection.get("replay_mode"),
        reader_versions=base_projection.get("reader_versions"),
        claim_level=base_projection.get("claim_level"))
    require(base_projection == expected_base, "TSS_BASE_PROJECTION_MISMATCH")
    suffix = history["events"][base_position:target_position]
    suffix_reader = _reader_contract(base_projection["reducer_id"], suffix,
                                     base_projection["replay_mode"],
                                     base_projection["reader_versions"])
    state = _reduce(base_projection["reducer_id"], suffix, base_projection["state"])
    body = {"schema": "mosaic.ucm.temporal-reconstruction.v0.1",
            "history_root": history["history_root"], "base_projection_root": base_projection["projection_root"],
            "base_position": base_position, "target_position": target_position,
            "suffix_event_roots": [event["event_root"] for event in suffix],
            "base_rederived": True,
            "suffix_reader_contract_root": suffix_reader["reader_contract_root"],
            "claim_level": claim_level, "state": state,
            "status": "PASS_RECONSTRUCTED_WITHIN_HORIZON", **BOUNDARY}
    return {**body, "reconstruction_root": root(body)}


def _event_input(event_id: str, statement_kind: str, event_type: str, time: int,
                 payload: dict[str, Any], *, causes: list[str] | None = None,
                 schema_version: int = 1, occurred_at: int | None = None,
                 valid_from: int | None = None, authority_root: str | None = None) -> dict[str, Any]:
    return {"event_id": event_id, "statement_kind": statement_kind,
            "event_type": event_type, "schema_version": schema_version,
            "occurred_at": time if occurred_at is None else occurred_at,
            "recorded_at": time, "valid_from": time if valid_from is None else valid_from,
            "valid_to": None, "governance_time": time, "effect_time": None,
            "causation_refs": sorted(causes or []), "correlation_id": "tss-demo",
            "payload": payload, "authority_root": authority_root}


def _withdrawal_demo() -> dict[str, Any]:
    genesis = "1" * 64
    pippi = build_temporal_history(history_id="PIPPI-WORK-ORDER", stream_epoch="r040",
        genesis_root=genesis, retention_horizons={"LOGICAL_STATE": 0}, events=[
            _event_input("request-1", "COMMAND", "REQUEST_SUBMITTED", 10,
                         {"work_order_root": "2" * 64}),
            _event_input("withdraw-1", "DECISION", "REQUEST_WITHDRAWN", 20,
                         {"reason_code": "GOVERNOR_WITHDREW"},
                         causes=["PIPPI-WORK-ORDER:request-1"]),
            _event_input("result-1", "OBSERVATION", "RESULT_RETURNED", 30,
                         {"result_root": "3" * 64},
                         causes=["COURTHOUSE-REVIEW:court-result-1"], occurred_at=18,
                         valid_from=18),
        ])
    courthouse = build_temporal_history(history_id="COURTHOUSE-REVIEW", stream_epoch="r040",
        genesis_root="4" * 64, retention_horizons={"LOGICAL_STATE": 0}, events=[
            _event_input("court-accept-1", "FACT", "REQUEST_ACCEPTED", 12,
                         {"work_order_root": "2" * 64},
                         causes=["PIPPI-WORK-ORDER:request-1"]),
            _event_input("court-result-1", "FACT", "RESULT_EMITTED", 18,
                         {"result_root": "3" * 64},
                         causes=["COURTHOUSE-REVIEW:court-accept-1"]),
        ])
    projection = build_temporal_projection(history=pippi,
        reducer_id="PIPPI_COURTHOUSE_WITHDRAWAL_V1", at_position=3,
        replay_mode="STRICT_ORIGINAL",
        reader_versions=["REQUEST_SUBMITTED:v1", "REQUEST_WITHDRAWN:v1", "RESULT_RETURNED:v1"],
        claim_level="LOGICAL_STATE")
    expected = [{"history_id": value["history_id"], "stream_epoch": value["stream_epoch"],
                 "history_root": value["history_root"]}
                for value in sorted([pippi, courthouse], key=lambda row: row["history_id"])]
    in_flight = build_causal_cut(histories=[pippi, courthouse],
                                 positions={"COURTHOUSE-REVIEW": 1, "PIPPI-WORK-ORDER": 3},
                                 expected_histories=expected)
    complete = build_causal_cut(histories=[pippi, courthouse],
                                positions={"COURTHOUSE-REVIEW": 2, "PIPPI-WORK-ORDER": 3},
                                expected_histories=expected)
    body = {"schema": "mosaic.ucm.tss-demonstration.v0.1",
            "demonstration_id": "PIPPI_COURTHOUSE_WITHDRAWAL_RACE",
            "realization_id": "AUTHORITATIVE_EVENT_STREAM", "histories": [pippi, courthouse],
            "projection": projection, "causal_cuts": [in_flight, complete],
            "acceptance": {"withdrawal_preserved": projection["state"]["request_state"] == "WITHDRAWN",
                           "late_result_not_admitted": projection["state"]["admitted_results"] == 0,
                           "in_flight_visible": in_flight["status"] == "INCOMPLETE_IN_FLIGHT_CAUSALITY",
                           "complete_cut_available": complete["status"] == "COMPLETE"},
            **BOUNDARY}
    return {**body, "demonstration_root": root(body)}


def _transactional_demo() -> dict[str, Any]:
    base = build_temporal_history(history_id="TRANSACTIONAL-COUNTER", stream_epoch="r040",
        genesis_root="5" * 64, retention_horizons={"LOGICAL_STATE": 0}, events=[])
    predicate = [{"predicate_id": "HEAD", "kind": "HEAD_EQUALS", "expected": base["head_root"]},
                 {"predicate_id": "OP_ABSENT", "kind": "EVENT_ID_ABSENT", "expected": "writer-a"},
                 {"predicate_id": "WRITE_WINDOW_EMPTY", "kind": "RECORDED_AT_RANGE_EMPTY",
                  "expected": {"start": 10, "end": 10}}]
    proposal = [_event_input("writer-a", "FACT", "COUNTER_INCREMENTED", 10,
                             {"operation_id": "op-a", "amount": 3}),
                _event_input("delivery-a", "DELIVERY", "DELIVERY_PENDING", 11,
                             {"operation_id": "op-a"},
                             causes=["TRANSACTIONAL-COUNTER:writer-a"])]
    writer_a = evaluate_conditional_transition(history=base,
        expected_history_head_root=base["head_root"], read_predicates=predicate,
        proposed_events=proposal)
    committed = writer_a["successor_history"]
    writer_b = evaluate_conditional_transition(history=committed,
        expected_history_head_root=base["head_root"], read_predicates=[
            {"predicate_id": "HEAD", "kind": "HEAD_EQUALS", "expected": base["head_root"]},
            {"predicate_id": "OP_B_ABSENT", "kind": "EVENT_ID_ABSENT", "expected": "writer-b"}],
        proposed_events=[_event_input("writer-b", "FACT", "COUNTER_INCREMENTED", 12,
                                     {"operation_id": "op-b", "amount": 7})])
    range_conflict = evaluate_conditional_transition(history=committed,
        expected_history_head_root=committed["head_root"], read_predicates=[
            {"predicate_id": "HEAD", "kind": "HEAD_EQUALS", "expected": committed["head_root"]},
            {"predicate_id": "WRITE_WINDOW_EMPTY", "kind": "RECORDED_AT_RANGE_EMPTY",
             "expected": {"start": 10, "end": 10}}],
        proposed_events=[_event_input("writer-c", "FACT", "COUNTER_INCREMENTED", 13,
                                     {"operation_id": "op-c", "amount": 9})])
    recovery = evaluate_conditional_transition(history=committed,
        expected_history_head_root=committed["head_root"], read_predicates=[
            {"predicate_id": "HEAD", "kind": "HEAD_EQUALS", "expected": committed["head_root"]},
            {"predicate_id": "ACK_ABSENT", "kind": "EVENT_ID_ABSENT", "expected": "ack-a"}],
        proposed_events=[_event_input("ack-a", "DELIVERY", "DELIVERY_ACKNOWLEDGED", 20,
                                     {"operation_id": "op-a"},
                                     causes=["TRANSACTIONAL-COUNTER:delivery-a"])])
    final_history = recovery["successor_history"]
    projection = build_temporal_projection(history=final_history,
        reducer_id="TRANSACTIONAL_COUNTER_V1", at_position=final_history["event_count"],
        replay_mode="STRICT_ORIGINAL",
        reader_versions=["COUNTER_INCREMENTED:v1", "DELIVERY_ACKNOWLEDGED:v1", "DELIVERY_PENDING:v1"],
        claim_level="LOGICAL_STATE")
    body = {"schema": "mosaic.ucm.tss-demonstration.v0.1",
            "demonstration_id": "TRANSACTIONAL_CONDITIONAL_WRITE_AND_DELIVERY_RECOVERY",
            "realization_id": "CURRENT_STATE_WITH_CHANGE_FEED",
            "decisions": [writer_a, writer_b, range_conflict, recovery], "history": final_history,
            "projection": projection,
            "acceptance": {"one_writer_admitted": writer_a["status"] == "ADMIT",
                           "stale_writer_refused": writer_b["status"] == "REFUSE_CONFLICT",
                           "range_predicate_conflict_detected": range_conflict["status"] == "REFUSE_CONFLICT",
                           "counter_applied_once": projection["state"]["counter"] == 3,
                           "delivery_record_reconciled_without_counter_reapply": projection["state"]["delivery_state"].get("op-a") == "ACKNOWLEDGED"},
            **BOUNDARY}
    return {**body, "demonstration_root": root(body)}


def _archive_demo() -> dict[str, Any]:
    history = build_temporal_history(history_id="ARCHIVE-DOCUMENT", stream_epoch="r040",
        genesis_root="6" * 64,
        retention_horizons={"LOGICAL_STATE": 1, "SEMANTIC_STATE": 1}, events=[
            _event_input("doc-set", "FACT", "DOCUMENT_SET", 10, {"text": "alpha"}),
            _event_input("doc-append", "FACT", "DOCUMENT_APPEND", 20, {"text": " beta"},
                         causes=["ARCHIVE-DOCUMENT:doc-set"]),
            _event_input("doc-correct", "CORRECTION", "DOCUMENT_CORRECT", 30,
                         {"corrected_text": "alpha beta gamma", "corrects_event_id": "doc-append"},
                         causes=["ARCHIVE-DOCUMENT:doc-append"], occurred_at=25, valid_from=20),
        ])
    readers = ["DOCUMENT_APPEND:v1", "DOCUMENT_CORRECT:v1", "DOCUMENT_SET:v1"]
    base = build_temporal_projection(history=history, reducer_id="ARCHIVE_DOCUMENT_V1",
        at_position=1, replay_mode="STRICT_ORIGINAL", reader_versions=readers,
        claim_level="LOGICAL_STATE")
    reconstruction = reconstruct_from_base(history=history, base_projection=base,
        target_position=3, claim_level="LOGICAL_STATE")
    horizon_refusal = None
    try:
        build_temporal_projection(history=history, reducer_id="ARCHIVE_DOCUMENT_V1",
            at_position=0, replay_mode="STRICT_ORIGINAL", reader_versions=readers,
            claim_level="LOGICAL_STATE")
    except ValueError as error:
        horizon_refusal = getattr(error, "code", str(error).split("@", 1)[0])
    body = {"schema": "mosaic.ucm.tss-demonstration.v0.1",
            "demonstration_id": "ARCHIVE_BASE_SUFFIX_RETENTION_RECONSTRUCTION",
            "realization_id": "BASE_SNAPSHOT_PLUS_SUFFIX", "history": history,
            "base_projection": base, "reconstruction": reconstruction,
            "horizon_refusal": horizon_refusal,
            "acceptance": {"logical_suffix_reconstruction": reconstruction["state"]["text"] == "alpha beta gamma",
                           "correction_preserved_append_only": len(reconstruction["state"]["corrections"]) == 1,
                           "pre_horizon_refused": horizon_refusal == "TSS_RECONSTRUCTION_BEFORE_HORIZON_REFUSED"},
            **BOUNDARY}
    return {**body, "demonstration_root": root(body)}


def run_temporal_demonstration(demonstration_id: str) -> dict[str, Any]:
    routes = {"PIPPI_COURTHOUSE_WITHDRAWAL_RACE": _withdrawal_demo,
              "TRANSACTIONAL_CONDITIONAL_WRITE_AND_DELIVERY_RECOVERY": _transactional_demo,
              "ARCHIVE_BASE_SUFFIX_RETENTION_RECONSTRUCTION": _archive_demo}
    require(demonstration_id in routes, "TSS_DEMONSTRATION_UNKNOWN")
    value = routes[demonstration_id]()
    require(all(value["acceptance"].values()), "TSS_DEMONSTRATION_ACCEPTANCE_FAILED")
    return value


def _direct_matrix_check(invariant_id: str, demo: dict[str, Any]) -> dict[str, Any]:
    """Run the invariant-specific check for one demonstrated matrix cell.

    This deliberately does not reuse the demonstration's broad ``acceptance``
    labels.  Every PASS cell has a distinct executable branch and records the
    exact observations used by that branch.
    """
    realization = demo["realization_id"]
    check_id = f"tss.matrix.{realization}.{invariant_id}"
    observations: dict[str, Any]
    passed = False
    if realization == "AUTHORITATIVE_EVENT_STREAM":
        pippi, courthouse = demo["histories"]
        projection = demo["projection"]
        cuts = demo["causal_cuts"]
        if invariant_id == "TSS-I01":
            passed = all(validate_temporal_history(row) == row for row in (pippi, courthouse))
            observations = {"history_roots": sorted([pippi["history_root"], courthouse["history_root"]])}
        elif invariant_id == "TSS-I02":
            kinds = [row["statement_kind"] for row in pippi["events"]]
            passed = kinds == ["COMMAND", "DECISION", "OBSERVATION"] and projection["state"]["admitted_results"] == 0
            observations = {"statement_kinds": kinds, "admitted_results": projection["state"]["admitted_results"]}
        elif invariant_id == "TSS-I05":
            passed = [row["status"] for row in cuts] == ["INCOMPLETE_IN_FLIGHT_CAUSALITY", "COMPLETE"]
            observations = {"causal_cut_roots": [row["causal_cut_root"] for row in cuts],
                            "statuses": [row["status"] for row in cuts]}
        elif invariant_id == "TSS-I06":
            passed = projection["history_root"] == pippi["history_root"] and projection["source_position"] == pippi["event_count"]
            observations = {"history_root": projection["history_root"], "source_position": projection["source_position"],
                            "reducer_id": projection["reducer_id"]}
        elif invariant_id == "TSS-I07":
            expected = ["REQUEST_SUBMITTED:v1", "REQUEST_WITHDRAWN:v1", "RESULT_RETURNED:v1"]
            passed = projection["replay_mode"] == "STRICT_ORIGINAL" and projection["reader_versions"] == expected
            observations = {"replay_mode": projection["replay_mode"], "reader_versions": projection["reader_versions"]}
        elif invariant_id == "TSS-I15":
            passed = all(demo[key] == value for key, value in BOUNDARY.items())
            observations = {key: demo[key] for key in BOUNDARY}
        else:
            require(False, "TSS_MATRIX_DIRECT_CHECK_UNDEFINED")
    elif realization == "CURRENT_STATE_WITH_CHANGE_FEED":
        writer_a, writer_b, range_conflict, recovery = demo["decisions"]
        history, projection = demo["history"], demo["projection"]
        if invariant_id == "TSS-I01":
            passed = validate_temporal_history(history) == history and recovery["successor_history"]["history_root"] == history["history_root"]
            observations = {"history_root": history["history_root"], "event_count": history["event_count"]}
        elif invariant_id == "TSS-I02":
            kinds = [row["statement_kind"] for row in history["events"]]
            passed = kinds == ["FACT", "DELIVERY", "DELIVERY"]
            observations = {"statement_kinds": kinds}
        elif invariant_id == "TSS-I03":
            passed = writer_a["status"] == "ADMIT" and writer_b["status"] == "REFUSE_CONFLICT" and "HEAD" in writer_b["reason_codes"]
            observations = {"initial_status": writer_a["status"], "stale_status": writer_b["status"],
                            "stale_reason_codes": writer_b["reason_codes"]}
        elif invariant_id == "TSS-I04":
            predicates = {row["kind"] for row in writer_a["read_predicates"]}
            passed = {"EVENT_ID_ABSENT", "RECORDED_AT_RANGE_EMPTY"}.issubset(predicates) and range_conflict["status"] == "REFUSE_CONFLICT"
            observations = {"predicate_kinds": sorted(predicates), "range_status": range_conflict["status"],
                            "range_reason_codes": range_conflict["reason_codes"]}
        elif invariant_id == "TSS-I06":
            passed = projection["history_root"] == history["history_root"] and projection["source_position"] == history["event_count"]
            observations = {"history_root": projection["history_root"], "source_position": projection["source_position"],
                            "reducer_id": projection["reducer_id"]}
        elif invariant_id == "TSS-I07":
            passed = projection["replay_mode"] == "STRICT_ORIGINAL" and projection["reader_versions"] == [
                "COUNTER_INCREMENTED:v1", "DELIVERY_ACKNOWLEDGED:v1", "DELIVERY_PENDING:v1"]
            observations = {"replay_mode": projection["replay_mode"], "reader_versions": projection["reader_versions"]}
        elif invariant_id == "TSS-I10":
            passed = projection["state"]["counter"] == 3 and projection["state"]["delivery_state"] == {"op-a": "ACKNOWLEDGED"}
            observations = {"counter": projection["state"]["counter"],
                            "delivery_state": projection["state"]["delivery_state"]}
        elif invariant_id == "TSS-I15":
            passed = all(demo[key] == value for key, value in BOUNDARY.items()) and all(not row["effect_authorized"] for row in demo["decisions"])
            observations = {**{key: demo[key] for key in BOUNDARY}, "all_decisions_non_authorizing": True}
        else:
            require(False, "TSS_MATRIX_DIRECT_CHECK_UNDEFINED")
    elif realization == "BASE_SNAPSHOT_PLUS_SUFFIX":
        history, base, reconstruction = demo["history"], demo["base_projection"], demo["reconstruction"]
        if invariant_id == "TSS-I01":
            passed = validate_temporal_history(history) == history
            observations = {"history_root": history["history_root"], "event_count": history["event_count"]}
        elif invariant_id == "TSS-I02":
            kinds = [row["statement_kind"] for row in history["events"]]
            passed = kinds == ["FACT", "FACT", "CORRECTION"]
            observations = {"statement_kinds": kinds}
        elif invariant_id == "TSS-I06":
            passed = base["history_root"] == history["history_root"] and reconstruction["target_position"] == history["event_count"]
            observations = {"history_root": base["history_root"], "base_position": base["source_position"],
                            "target_position": reconstruction["target_position"], "reducer_id": base["reducer_id"]}
        elif invariant_id == "TSS-I07":
            expected = ["DOCUMENT_APPEND:v1", "DOCUMENT_CORRECT:v1", "DOCUMENT_SET:v1"]
            passed = base["replay_mode"] == "STRICT_ORIGINAL" and base["reader_versions"] == expected and bool(reconstruction["suffix_reader_contract_root"])
            observations = {"replay_mode": base["replay_mode"], "reader_versions": base["reader_versions"],
                            "suffix_reader_contract_root": reconstruction["suffix_reader_contract_root"]}
        elif invariant_id == "TSS-I08":
            passed = history["event_count"] == 3 and history["events"][2]["statement_kind"] == "CORRECTION" and len(reconstruction["state"]["corrections"]) == 1
            observations = {"event_count": history["event_count"], "correction_event_root": history["events"][2]["event_root"],
                            "correction_count": len(reconstruction["state"]["corrections"])}
        elif invariant_id == "TSS-I12":
            passed = reconstruction["base_rederived"] is True and reconstruction["base_projection_root"] == base["projection_root"]
            observations = {"base_rederived": reconstruction["base_rederived"],
                            "base_projection_root": reconstruction["base_projection_root"]}
        elif invariant_id == "TSS-I13":
            passed = demo["horizon_refusal"] == "TSS_RECONSTRUCTION_BEFORE_HORIZON_REFUSED"
            observations = {"retention_horizon": history["retention_horizons"]["LOGICAL_STATE"],
                            "refusal_code": demo["horizon_refusal"]}
        elif invariant_id == "TSS-I15":
            passed = all(demo[key] == value for key, value in BOUNDARY.items())
            observations = {key: demo[key] for key in BOUNDARY}
        else:
            require(False, "TSS_MATRIX_DIRECT_CHECK_UNDEFINED")
    else:
        require(False, "TSS_MATRIX_REALIZATION_UNKNOWN")
    require(passed, "TSS_MATRIX_DIRECT_CHECK_FAILED")
    return {"check_id": check_id, "observations": observations, "observed": True}


def _coverage_cell(*, invariant_id: str, demo: dict[str, Any], status: str,
                   reason: str | None = None,
                   external_owner: str | None = None) -> dict[str, Any]:
    require(status in {"PASS_DEMONSTRATED", "EXTERNAL_EVIDENCE_REQUIRED", "NOT_APPLICABLE"},
            "TSS_MATRIX_STATUS_INVALID")
    evidence = None
    if status == "PASS_DEMONSTRATED":
        direct = _direct_matrix_check(invariant_id, demo)
        evidence = {"demonstration_root": demo["demonstration_root"], **direct}
    else:
        require(type(reason) is str and reason,
                "TSS_MATRIX_BOUNDARY_REASON_REQUIRED")
        if status == "EXTERNAL_EVIDENCE_REQUIRED":
            require(type(external_owner) is str and external_owner,
                    "TSS_MATRIX_EXTERNAL_OWNER_REQUIRED")
    body = {"schema": "mosaic.ucm.tss-matrix-cell.v0.1",
            "invariant_id": invariant_id,
            "realization_id": demo["realization_id"],
            "demonstration_id": demo["demonstration_id"],
            "status": status, "evidence": evidence, "reason": reason,
            "external_owner": external_owner, **BOUNDARY}
    return {**body, "cell_root": root(body)}


def run_temporal_demonstration_suite() -> dict[str, Any]:
    contract = temporal_state_contract()
    ir = compile_temporal_state_ir(contract)
    demos = [run_temporal_demonstration(name) for name in sorted((
        "PIPPI_COURTHOUSE_WITHDRAWAL_RACE",
        "TRANSACTIONAL_CONDITIONAL_WRITE_AND_DELIVERY_RECOVERY",
        "ARCHIVE_BASE_SUFFIX_RETENTION_RECONSTRUCTION",
    ))]
    invariant_ids = [row["invariant_id"] for row in contract["invariants"]]
    by_realization = {demo["realization_id"]: demo for demo in demos}
    event_stream = by_realization["AUTHORITATIVE_EVENT_STREAM"]
    transactional = by_realization["CURRENT_STATE_WITH_CHANGE_FEED"]
    archive = by_realization["BASE_SNAPSHOT_PLUS_SUFFIX"]
    common = ("TSS-I01", "TSS-I02", "TSS-I06", "TSS-I07", "TSS-I15")
    cells = []
    for invariant_id in common:
        cells.append(_coverage_cell(invariant_id=invariant_id, demo=event_stream,
                                    status="PASS_DEMONSTRATED"))
    cells.append(_coverage_cell(invariant_id="TSS-I05", demo=event_stream,
                                status="PASS_DEMONSTRATED"))
    for invariant_id in ("TSS-I03", "TSS-I04", "TSS-I08", "TSS-I10", "TSS-I12", "TSS-I13"):
        cells.append(_coverage_cell(invariant_id=invariant_id, demo=event_stream,
                                    status="NOT_APPLICABLE",
                                    reason="REALIZATION_DOES_NOT_IMPLEMENT_THIS_CONCERN"))
    for invariant_id, owner in (("TSS-I09", "OPERATIONAL_GATEWAY"),
                                ("TSS-I11", "OPERATIONAL_GATEWAY"),
                                ("TSS-I14", "CORRESPONDENCE_COURT")):
        cells.append(_coverage_cell(invariant_id=invariant_id, demo=event_stream,
                                    status="EXTERNAL_EVIDENCE_REQUIRED",
                                    reason="REFERENCE_DEMONSTRATION_CANNOT_ESTABLISH_EXTERNAL_EFFECT_OR_CUTOVER",
                                    external_owner=owner))

    transactional_keys = ("TSS-I01", "TSS-I02", "TSS-I03", "TSS-I04", "TSS-I06", "TSS-I07", "TSS-I10", "TSS-I15")
    for invariant_id in transactional_keys:
        cells.append(_coverage_cell(invariant_id=invariant_id, demo=transactional,
                                    status="PASS_DEMONSTRATED"))
    for invariant_id in ("TSS-I05", "TSS-I08", "TSS-I12", "TSS-I13"):
        cells.append(_coverage_cell(invariant_id=invariant_id, demo=transactional,
                                    status="NOT_APPLICABLE",
                                    reason="REALIZATION_DOES_NOT_IMPLEMENT_THIS_CONCERN"))
    for invariant_id, owner in (("TSS-I09", "OPERATIONAL_GATEWAY"),
                                ("TSS-I11", "OPERATIONAL_GATEWAY"),
                                ("TSS-I14", "CORRESPONDENCE_COURT")):
        cells.append(_coverage_cell(invariant_id=invariant_id, demo=transactional,
                                    status="EXTERNAL_EVIDENCE_REQUIRED",
                                    reason="REFERENCE_DEMONSTRATION_CANNOT_ESTABLISH_EXTERNAL_EFFECT_OR_CUTOVER",
                                    external_owner=owner))

    archive_keys = ("TSS-I01", "TSS-I02", "TSS-I06", "TSS-I07", "TSS-I08", "TSS-I12", "TSS-I13", "TSS-I15")
    for invariant_id in archive_keys:
        cells.append(_coverage_cell(invariant_id=invariant_id, demo=archive,
                                    status="PASS_DEMONSTRATED"))
    for invariant_id in ("TSS-I03", "TSS-I04", "TSS-I05", "TSS-I10"):
        cells.append(_coverage_cell(invariant_id=invariant_id, demo=archive,
                                    status="NOT_APPLICABLE",
                                    reason="REALIZATION_DOES_NOT_IMPLEMENT_THIS_CONCERN"))
    for invariant_id, owner in (("TSS-I09", "OPERATIONAL_GATEWAY"),
                                ("TSS-I11", "OPERATIONAL_GATEWAY"),
                                ("TSS-I14", "CORRESPONDENCE_COURT")):
        cells.append(_coverage_cell(invariant_id=invariant_id, demo=archive,
                                    status="EXTERNAL_EVIDENCE_REQUIRED",
                                    reason="REFERENCE_DEMONSTRATION_CANNOT_ESTABLISH_EXTERNAL_EFFECT_OR_CUTOVER",
                                    external_owner=owner))
    cells.sort(key=lambda row: (row["invariant_id"], row["realization_id"]))
    require(len(cells) == len(invariant_ids) * len(demos)
            and {(row["invariant_id"], row["realization_id"]) for row in cells}
            == {(iid, demo["realization_id"]) for iid in invariant_ids for demo in demos},
            "TSS_MATRIX_DENOMINATOR_INVALID")
    status_counts = {status: sum(row["status"] == status for row in cells)
                     for status in ("PASS_DEMONSTRATED", "EXTERNAL_EVIDENCE_REQUIRED", "NOT_APPLICABLE")}
    body = {"schema": "mosaic.ucm.tss-demonstration-suite.v0.2",
            "contract_root": contract["contract_root"], "ir_root": ir["ir_root"],
            "demonstrations": demos, "demonstration_count": len(demos),
            "matrix_cells": cells, "matrix_status_counts": status_counts,
            "requirement_count": len(invariant_ids),
            "realization_count": len(demos), "matrix_cell_count": len(invariant_ids) * len(demos),
            "status": "PASS_EXPLICIT_MATRIX_WITH_DECLARED_BOUNDARIES",
            "claim_ceiling": "LOCAL_DETERMINISTIC_REFERENCE_DEMONSTRATION",
            **BOUNDARY}
    return {**body, "suite_root": root(body)}

