#!/usr/bin/env python3
"""Regenerate exact-frame pedagogical projections from the governed concept model.

This tool does not create authority.  It synchronizes current/full descriptive surfaces against
``ugk.self_description.CONCEPTS`` and the exact Amendment-31 frame. Legacy navigation entries are
retained as supplemental history where useful; the current concept set is derived, never hardcoded.
"""
from __future__ import annotations
import json, re, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from ugk.self_description import CONCEPTS, current_frame


def _legacy_codex_entries()->list[dict]:
    from ugk.implementation_codex import load_entries
    return [dict(v) for _,v in sorted(load_entries(ROOT).items()) if not v.get('modeled_current_concept')]


def _concept_codex(c, frame_id:str)->dict:
    return {
      'concept_id':c.concept_id,'concept_name':c.name,'status':'live' if not c.status.startswith('DORMANT') else 'dormant',
      'role_in_substrate':c.definition,'what_it_is_not':c.what_it_is_not,'instantiates':c.constitutional_physics,
      'source_refs':list(c.source_refs),'implementation_surfaces':list(c.implementation_surfaces),'related':list(c.related),
      'agent_operational_rule':c.operational_rule,'common_failure_mode':c.failure_mode,
      'freshness_owner':'ugk.self_description.CONCEPTS','last_verified_frame':frame_id,'claim_ceiling':c.claim_ceiling,
      'modeled_current_concept':True,'subsystem_id':c.subsystem_id,'constitutional_basis':list(c.constitutional_basis),
    }


def generate_codex()->str:
    frame=current_frame(); modeled=[_concept_codex(c,frame['frame_id']) for c in CONCEPTS]
    legacy=_legacy_codex_entries()
    lines=['# UGK Implementation Codex','',
      '**Current modeled concepts are generated from `ugk.self_description.CONCEPTS` and bound to the exact current pedagogical frame.** Supplemental legacy navigation is retained below for implementation history. This document is descriptive navigation, not law, standing, or authority.', '',
      f"Current frame: `{frame['frame_id']}`  ", f"Law: `{frame['law_hash']}`  ", f"Amendment head: `{frame['amendment_head']}`  ",
      f"Modeled current concepts: **{len(modeled)}**", '', '## Current modeled concepts','']
    for e in sorted(modeled,key=lambda x:x['concept_id']):
        lines += [f"### {e['concept_id']}", '', '```json', json.dumps(e,sort_keys=True,separators=(',',':')), '```','']
    if legacy:
        lines += ['## Supplemental legacy implementation navigation','',
          'These entries remain useful navigation/provenance. They are not the completeness oracle for the current pedagogical surface.','']
        for e in sorted(legacy,key=lambda x:x['concept_id']):
            lines += [f"### {e['concept_id']}", '', '```json', json.dumps(e,sort_keys=True,separators=(',',':')), '```','']
    return '\n'.join(lines)+'\n'


def _concept_glossary(c,frame_id):
    primary=c.aliases[0] if c.aliases else c.name
    return {
      'term':primary,'concept_id':c.concept_id,'aliases':list(c.aliases[1:]),'category':'current-governed-concept',
      'status':c.status,'short_definition':c.definition,'authoritative_sources':list(c.source_refs),
      'implementation_surfaces':list(c.implementation_surfaces),'introduced_release':'UNRELEASED-A31',
      'last_verified_frame':frame_id,'agent_rule':c.operational_rule,'not_this':c.what_it_is_not,
      'related_terms':list(c.related),'related_invariants':list(c.constitutional_basis),'related_adrs':[],
    }


def update_glossary():
    p=ROOT/'GLOSSARY.json'; doc=json.loads(p.read_text(encoding='utf-8')); frame=current_frame()
    legacy=[dict(e) for e in doc.get('terms',[]) if not e.get('concept_id')]
    # The document as a current projection is exact-frame-bound; legacy term provenance remains in introduced/old fields.
    for e in legacy: e['last_verified_frame']=frame['frame_id']
    terms=legacy+[_concept_glossary(c,frame['frame_id']) for c in CONCEPTS]
    doc.pop('verified_against_release',None); doc['verified_against_frame']=frame
    doc['note']='Generated current pedagogical term index. Navigation, not law. Current concept completeness is derived from ugk.self_description.CONCEPTS; projection-byte freshness against an undercovered source is insufficient.'
    doc['terms']=terms
    p.write_text(json.dumps(doc,indent=2,sort_keys=True)+'\n',encoding='utf-8')


def update_taxonomy():
    p=ROOT/'INVARIANT_TAXONOMY.json'; doc=json.loads(p.read_text(encoding='utf-8')); frame=current_frame()
    doc.pop('last_verified_release',None); doc['last_verified_frame']=frame
    for r in doc.get('records',[]): r['last_verified_frame']=frame['frame_id']
    p.write_text(json.dumps(doc,indent=2,sort_keys=True)+'\n',encoding='utf-8')


def main()->int:
    update_glossary(); update_taxonomy(); (ROOT/'IMPLEMENTATION_CODEX.md').write_text(generate_codex(),encoding='utf-8')
    print(f"pedagogical projections synchronized: {len(CONCEPTS)} modeled concepts frame={current_frame()['frame_id']}")
    return 0
if __name__=='__main__': raise SystemExit(main())
