# Exact registry-validation subset of pinned SemCrys and Ultra.
import hashlib,json
from typing import Any
from ultra import checked,need,NS,KINDS

class SemanticRefusal(RuntimeError):
    pass


def canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def root(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def _require(condition: bool, code: str) -> None:
    if not condition:
        raise SemanticRefusal(code)


def build_registry(entries: list[dict[str, Any]]) -> dict[str, Any]:
    _require(isinstance(entries, list), "HELD_SEMANTIC_ENTRIES")
    normalized = []
    seen_ids: set[int] = set()
    seen_keys: set[str] = set()
    for row in entries:
        _require(isinstance(row, dict), "HELD_SEMANTIC_ENTRY")
        identifier = row.get("integer_id")
        key = row.get("semantic_key")
        surface = row.get("surface")
        _require(isinstance(identifier, int) and identifier > 0, "HELD_SEMANTIC_INTEGER_ID")
        _require(isinstance(key, str) and key, "HELD_SEMANTIC_KEY")
        _require(isinstance(surface, str) and surface, "HELD_SEMANTIC_SURFACE")
        _require(identifier not in seen_ids, "HELD_SEMANTIC_INTEGER_DUPLICATE")
        _require(key not in seen_keys, "HELD_SEMANTIC_KEY_DUPLICATE")
        seen_ids.add(identifier)
        seen_keys.add(key)
        normalized.append({"integer_id": identifier, "semantic_key": key, "surface": surface})
    normalized.sort(key=lambda row: row["integer_id"])
    value = {
        "schema": "semcrys.semantic-key-registry.v0.1.candidate",
        "standing": "CALLER_ASSIGNED_NO_CANONICAL_IDENTITY_EFFECT",
        "entries": normalized,
        "entry_count": len(normalized)
    }
    value["registry_root"] = root(value)
    return value


def validate_registry(value: dict[str, Any]) -> str:
    _require(value.get("schema") == "semcrys.semantic-key-registry.v0.1.candidate", "HELD_SEMANTIC_REGISTRY_SCHEMA")
    claimed = value.get("registry_root")
    subject = dict(value)
    subject.pop("registry_root", None)
    _require(isinstance(claimed, str) and claimed == root(subject), "HELD_SEMANTIC_REGISTRY_ROOT")
    rebuilt = build_registry(value.get("entries"))
    _require(rebuilt["registry_root"] == claimed, "HELD_SEMANTIC_REGISTRY_CONTENT")
    return claimed


def verify_meta(meta,registry):
    checked(meta);need(meta['namespace']==NS and validate_registry(registry)==meta['registry_root'],'REGISTRY_BINDING')
    d=meta['directory'];need(meta['record_count']==len(d)==registry['entry_count'],'DENOMINATOR');need(len({(x['kind'],x['key']) for x in d})==len(d),'DUPLICATE_ADDRESS')
    need(meta['counts']=={k:sum(x['kind']==k for x in d) for k in KINDS},'KIND_COUNTS');expected={}
    for i,(r,s) in enumerate(zip(d,registry['entries']),1):
        need(r['local_integer']==s['integer_id']==i and r['kind'] in KINDS and s['semantic_key']==r['kind']+':'+r['key'] and s['surface']==f'CUL{i:06d}','DIRECTORY_REGISTRY')
        for t in r['terms']:expected.setdefault(t,[]).append(i)
    need(expected==meta['postings'],'POSTINGS_BINDING');return meta
