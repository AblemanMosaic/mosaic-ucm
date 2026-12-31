#!/usr/bin/env python3
"""Fail-closed release synchronization for UGK v0.2.0 / r178 onboarding hardening."""
from __future__ import annotations
import argparse,json,re,sys
from pathlib import Path
HERE=Path(__file__).resolve(); DEFAULT_ROOT=HERE.parents[2]; REGISTRY_REL=Path('construction/adversarial_grade/T16/PROTECTED-SURFACE-REGISTRY.json')
def run(root:Path):
 registry=root/REGISTRY_REL
 if not registry.is_file():return False,{'pass':False,'disposition':'REFUSED','reason':'T16_REGISTRY_MISSING'}
 sys.path.insert(0,str(root/'tools/adversarial')); import model_realization_sync,pedagogy_sync,composition_sync,publish_pedagogy_sync,r178_hardening_sync
 sys.path.insert(0,str(root/'tools/grbsa')); import r178_successor_continuity_gate
 ok1,f1,d1=model_realization_sync.verify(root,registry); ok2,f2,d2=pedagogy_sync.verify(root); ok3,f3,d3=composition_sync.verify(root); ok4,f4,d4=publish_pedagogy_sync.verify(root); ok5,f5,d5=r178_hardening_sync.verify(root); ok6,d6=r178_successor_continuity_gate.run(root)
 failures=['adversarial:'+x for x in f1]+['pedagogy:'+x for x in f2]+['composition:'+x for x in f3]+['publish:'+x for x in f4]+['r178:'+x for x in f5]+(['continuity:'+x for x in d6.get('failures',[])] if not ok6 else [])
 try:
  txt=(root/'RELEASE.txt').read_text(); codex=(root/'ugk/codex/CODEX_HASH.txt').read_text().strip(); expected={'invariants_pin':d4.get('law_hash'),'LEGEND_HASH':d2.get('legend_hash'),'schema_pin':d2.get('schema_hash'),'amendment_pin':d4.get('amendment_head'),'codex_hash':codex}
  for label,want in expected.items():
   m=re.search(r'^'+re.escape(label)+r':\s+([0-9a-f]{64})\b',txt,re.M)
   if not want or not m or m.group(1)!=want:failures.append('release_projection_pin_mismatch:'+label)
  for label,want in [('gates','139'),('registry','101')]:
   m=re.search(r'^'+label+r':\s+(\d+)\b',txt,re.M)
   if not m or m.group(1)!=want:failures.append('release_projection_count_mismatch:'+label)
  m=re.search(r'^release:\s+(r\d+)\b',txt,re.M)
  if not m or m.group(1)!='r178':failures.append('release_identity_not_r178')
 except Exception as e:failures.append('release_projection_unreadable:'+type(e).__name__)
 ok=bool(ok1 and ok2 and ok3 and ok4 and ok5 and ok6 and not failures)
 return ok,{'pass':ok,'disposition':'ESTABLISHED' if ok else 'REFUSED','reason':'T16_R178_AGENT_ORIENTATION_ONBOARDING_HARDENING_AND_FRAME_STATIONARY_CONTINUITY_SYNCHRONIZED' if ok else 'PROTECTED_SURFACE_DRIFT_OR_REGISTRY_FAILURE','failures':failures,'registry_commitment':d1.get('registry_commitment'),'pedagogy_registry_commitment':d2.get('registry_commitment'),'composition_registry_commitment':d3.get('registry_commitment'),'publish_registry_commitment':d4.get('registry_commitment'),'r178_registry_commitment':d5.get('commitment'),'r178_model_package_commitment':d5.get('model_package_commitment'),'amendment_head':d4.get('amendment_head'),'release_enforced':bool(d1.get('release_enforced') and d2.get('release_enforced') and d3.get('release_enforced') and d4.get('release_enforced') and d5.get('release_enforced')),'continuity_disposition':d6.get('disposition'),'r177_predecessor_sha256':d6.get('predecessor_sha256'),'claim_boundary':'r178 is frame-stationary realization/pedagogy hardening. ugk orient is zero-authority navigation, not a planner or standing source; health/posture are read-only diagnostics; internal release identity is not publication standing; exact r177->r178 observed-diff confinement + Proof Model B remain mandatory before mint publication.'}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--root',default=str(DEFAULT_ROOT));a=ap.parse_args();ok,r=run(Path(a.root).resolve());print(json.dumps(r,indent=2,sort_keys=True));return 0 if ok else 1
if __name__=='__main__':raise SystemExit(main())
