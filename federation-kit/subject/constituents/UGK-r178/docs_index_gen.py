#!/usr/bin/env python3
"""Generate typed UGK documentation projections (deterministic, stdlib-only).

Outputs:
  docs/index.md              human navigation projection
  docs/DOCUMENT_REGISTRY.json machine-readable semantic document registry

PED-S-02: a document's presence is not enough.  Current/full projections are explicitly typed and
source-bound; historical/provenance and roadmaps cannot silently masquerade as current state.
Neither output is authority.
"""
from __future__ import annotations
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
SELF = "docs/index.md"
REGISTRY = "docs/DOCUMENT_REGISTRY.json"
START = ["README.md", "GLOSSARY.md", "IMPLEMENTATION_CODEX.md", "INVARIANT_TAXONOMY.md", "SKILL.md", "docs/CAPABILITY_REGISTER.md"]

CURRENT_PROJECTIONS = {
    "README.md": ("readme_gen.py", "CURRENT_OVERVIEW"),
    "GLOSSARY.md": ("GLOSSARY.json; glossary_gen.py", "CURRENT_GLOSSARY"),
    "IMPLEMENTATION_CODEX.md": ("IMPLEMENTATION_CODEX.json", "CURRENT_NAVIGATION"),
    "INVARIANT_TAXONOMY.md": ("INVARIANT_TAXONOMY.json; invariant_taxonomy_gen.py", "CURRENT_TAXONOMY"),
    "SKILL.md": ("agent cold-boot guidance + governed sources", "CURRENT_AGENT_GUIDE"),
    "docs/CAPABILITY_REGISTER.md": ("ugk.self_description; tools/capability_projection_gen.py", "CURRENT_CAPABILITY_PROJECTION"),
    "docs/index.md": ("docs_index_gen.py; docs/DOCUMENT_REGISTRY.json", "CURRENT_DOCUMENT_INDEX"),
}

def _scope():
    files = sorted(ROOT.glob("*.md")) + sorted((ROOT / "docs").rglob("*.md"))
    out=[]
    for p in files:
        rel=p.relative_to(ROOT).as_posix()
        if rel==SELF: continue
        out.append(rel)
    return out

def _title_and_blurb(rel):
    title=rel.rsplit("/",1)[-1]; blurb=""
    try: lines=(ROOT/rel).read_text(encoding="utf-8",errors="replace").splitlines()
    except Exception: return title,blurb
    for ln in lines:
        s=ln.strip()
        if s.startswith("# "): title=s[2:].strip(); break
    for ln in lines:
        s=ln.strip()
        if not s or s.startswith("#") or s.startswith("![") or s.startswith("[![") or s.startswith("```") or s.startswith("|") or s.startswith(">"):
            continue
        blurb=s.lstrip("*_ ").rstrip("*_ ").strip()
        if len(blurb)>140: blurb=blurb[:137].rstrip()+"..."
        break
    return title,blurb

def classify(rel: str) -> dict:
    if rel in CURRENT_PROJECTIONS:
        source, role = CURRENT_PROJECTIONS[rel]
        return {"document_class":"CURRENT_GOVERNED_PROJECTION","projection_role":role,"current_frame_claim_allowed":True,"claim_ceiling":"DESCRIPTIVE_ONLY","source_binding":source}
    low=rel.lower()
    if rel.startswith("docs/provenance/") or "release_closure" in low or low.startswith("docs/b1_") or low.startswith("docs/b2_") or low.startswith("docs/b3_") or low.startswith("docs/b4"):
        return {"document_class":"HISTORICAL_PROVENANCE","projection_role":"HISTORICAL_EVIDENCE","current_frame_claim_allowed":False,"claim_ceiling":"HISTORICAL_ONLY","source_binding":"file content / historical frame"}
    if "roadmap" in low:
        return {"document_class":"ROADMAP","projection_role":"PLANNING","current_frame_claim_allowed":False,"claim_ceiling":"PROPOSAL_ONLY","source_binding":"authored roadmap"}
    if rel.startswith("docs/patterns/") or rel.startswith("docs/domain-mappings/"):
        return {"document_class":"DERIVED_PROJECTION","projection_role":"PEDAGOGICAL_MAPPING","current_frame_claim_allowed":False,"claim_ceiling":"DESCRIPTIVE_ONLY","source_binding":"ugk.projections corpus"}
    if rel.startswith("docs/doctrine/") or rel.startswith("docs/papers/"):
        return {"document_class":"DOCTRINE_REFERENCE","projection_role":"REFERENCE","current_frame_claim_allowed":False,"claim_ceiling":"REFERENCE_ONLY","source_binding":"authored source"}
    return {"document_class":"REFERENCE","projection_role":"REFERENCE","current_frame_claim_allowed":False,"claim_ceiling":"REFERENCE_ONLY","source_binding":"file content"}

def registry_records():
    recs=[]
    for rel in _scope():
        title,blurb=_title_and_blurb(rel); c=classify(rel)
        recs.append({"path":rel,"title":title,"blurb":blurb,**c})
    # index is generated from the registry and is separately current
    title="UGK documentation — typed index"
    c=classify(SELF)
    recs.append({"path":SELF,"title":title,"blurb":"Generated typed map of the documentation surface.",**c})
    return sorted(recs,key=lambda r:r["path"])

def generate_registry() -> str:
    from ugk.invariants import INVARIANT_REGISTRY
    payload={
        "schema":"ugk.document-registry.v1",
        "standing_effect":"NONE",
        "authority_effect":"NONE",
        "active_invariant_count":len(INVARIANT_REGISTRY),
        "documents":registry_records(),
    }
    return json.dumps(payload,indent=2,sort_keys=True)+"\n"

def _link(rel): return rel[len("docs/"):] if rel.startswith("docs/") else "../"+rel

def generate() -> str:
    recs=[r for r in registry_records() if r["path"] != SELF]
    by={}
    for r in recs: by.setdefault(r["document_class"],[]).append(r)
    order=["CURRENT_GOVERNED_PROJECTION","DERIVED_PROJECTION","REFERENCE","DOCTRINE_REFERENCE","ROADMAP","HISTORICAL_PROVENANCE"]
    labels={
        "CURRENT_GOVERNED_PROJECTION":"Current governed projections",
        "DERIVED_PROJECTION":"Derived pedagogical projections",
        "REFERENCE":"Reference",
        "DOCTRINE_REFERENCE":"Doctrine & papers",
        "ROADMAP":"Roadmaps / proposals (not current-state claims)",
        "HISTORICAL_PROVENANCE":"Historical provenance (not current-state claims)",
    }
    L=["# UGK documentation — typed index","", "**Generated by `docs_index_gen.py`. Do not hand-edit.** This is navigation, not authority. Documents are semantically typed so historical/proposal material cannot silently present itself as the current system.", ""]
    for cls in order:
        items=by.get(cls,[])
        if not items: continue
        L += [f"## {labels[cls]}",""]
        if cls=="CURRENT_GOVERNED_PROJECTION":
            start_rank={p:i for i,p in enumerate(START)}; items=sorted(items,key=lambda r:(start_rank.get(r["path"],999),r["path"]))
        for r in items:
            suffix=f" `{r['claim_ceiling']}`"
            line=f"- [{r['title']}]({_link(r['path'])}) — **{r['projection_role']}**{suffix}"
            if r['blurb']: line += f" — {r['blurb']}"
            L.append(line)
        L.append("")
    L += ["## Boundary","", "`CURRENT_GOVERNED_PROJECTION` means the artifact is intended to describe the current frame and is freshness-gated against its declared source. It still has **zero authority effect**. `HISTORICAL_PROVENANCE` and `ROADMAP` entries are prohibited from claiming current system state.", ""]
    return "\n".join(L)

def main() -> int:
    out=ROOT/SELF; reg=ROOT/REGISTRY
    content=generate(); reg_content=generate_registry()
    if "--check" in sys.argv:
        fail=[]
        if (out.read_text(encoding="utf-8") if out.exists() else "") != content: fail.append(SELF)
        if (reg.read_text(encoding="utf-8") if reg.exists() else "") != reg_content: fail.append(REGISTRY)
        if fail:
            print("stale: "+", ".join(fail)+" — run: python docs_index_gen.py"); return 1
        print("docs/index.md + DOCUMENT_REGISTRY.json are current."); return 0
    out.parent.mkdir(exist_ok=True); out.write_text(content,encoding="utf-8"); reg.write_text(reg_content,encoding="utf-8")
    print(f"typed docs projections written ({len(registry_records())} registry entries)"); return 0
if __name__=="__main__": raise SystemExit(main())
