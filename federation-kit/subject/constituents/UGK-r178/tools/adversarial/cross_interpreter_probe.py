#!/usr/bin/env python3
"""Exact-byte-bindable cross-interpreter deterministic recurrence probe.

The probe vector intentionally excludes interpreter metadata from the digest.  A lane
receipt records interpreter metadata separately and binds the vector to an exact archive
SHA-256 supplied by the caller.  Matching digests on independently executed interpreter
lanes establish recurrence for this bounded vector only.
"""
from __future__ import annotations
import argparse, hashlib, json, platform, sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))

def canon(x): return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode("utf-8")
def h(x): return hashlib.sha256(canon(x)).hexdigest()

def run(*, archive_sha256: str, root: Path=ROOT) -> dict:
    from ugk.assurance.canonical_input import strict_json_loads
    from tools.smh.ck_canon import canonical_bytes, domain_hash
    from ugk.cgp.esr import registry_cap_ids, historical_esa_alias_map, canonicalize_cap_id
    from ugk.assurance.environment_evidence import create_environment_evidence, assemble_environment_bundle
    from ugk.assurance.adjudicator import adjudicate_adversarial_grade

    a=strict_json_loads(b'{"b":2,"a":1}')
    b=strict_json_loads('{"name":"e\\u0301"}')
    env=create_environment_evidence(
        dimension="runtime_identity",subject_commitment="11"*32,
        observer_id="recurrence-fixture",observer_tool_sha256="22"*32,grade="observed",
        observations={"implementation":"fixture","version":"fixture"},evidence_refs=("fixture:a","fixture:b"))
    bundle=assemble_environment_bundle([env],subject_commitment="11"*32)
    adjud=adjudicate_adversarial_grade(
        crypto={"adversarial_grade_eligible":False,"disposition":"ESTABLISHED"},
        environment={"adversarial_grade_eligible":False,"disposition":"NOT_ESTABLISHED"},
        execution={"pass":True,"disposition":"ESTABLISHED"},
        synchronization={"pass":True,"release_enforced":True,"disposition":"ESTABLISHED"},
        cross_interpreter={"established":False})
    ids=registry_cap_ids(); old=historical_esa_alias_map()
    vector={
        "canonical_dict":canonical_bytes(a).hex(),
        "canonical_unicode":canonical_bytes(b).hex(),
        "domain_hash":domain_hash("UGK-T3-RECURRENCE",{"x":1,"y":[True,None,"é"]}),
        "esr_ids_hash":h(list(ids)),
        "esr_historical_alias_hash":h(old),
        "historical_resolution":canonicalize_cap_id("CGP-ESA-Cap-22"),
        "environment_evidence_hash":env["evidence_hash"],
        "environment_bundle_hash":bundle["bundle_hash"],
        "adjudication":adjud,
    }
    return {
        "schema":"ugk.adversarial-grade.cross-interpreter-lane.v1",
        "pass":True,
        "archive_sha256":archive_sha256,
        "probe_digest":h(vector),
        "vector":vector,
        "environment":{
            "implementation":platform.python_implementation(),"python_version":platform.python_version(),
            "version_info":list(sys.version_info[:3]),"platform_system":platform.system(),
            "machine":platform.machine(),
        },
        "standing_effect":"RECURRENCE_EVIDENCE_ONLY",
    }

def main()->int:
    ap=argparse.ArgumentParser(); ap.add_argument('--archive-sha256',required=True); ap.add_argument('--output'); ap.add_argument('--root',default=str(ROOT)); a=ap.parse_args()
    out=run(archive_sha256=a.archive_sha256,root=Path(a.root))
    text=json.dumps(out,indent=2,sort_keys=True)+"\n"
    if a.output: Path(a.output).write_text(text,encoding='utf-8')
    else: print(text,end='')
    return 0
if __name__=='__main__': raise SystemExit(main())
