from __future__ import annotations
import json
from pathlib import Path
from .core import ROOT,load_json,upstream_gate,upstream_vectors

def run_all():
    findings=[]
    ids=load_json('witnesses/SRC34_IDENTITY_ADJUDICATIONS.json')['adjudications']
    bq=load_json('witnesses/SRC34_BINDING_QUALITY_ADJUDICATIONS.json')['adjudications']
    field=load_json('witnesses/SRC34_FIELD_ADJUDICATION.json')
    cont=load_json('witnesses/SRC34_CONTINUITY_ADJUDICATIONS.json')['adjudications']
    paths=load_json('witnesses/SRC34_PATH_ADJUDICATIONS.json')['paths']
    muts=load_json('witnesses/SRC34_MUTATION_RESULTS.json')['cases']
    rulings=load_json('data/SRC34_PROJECTION_RULINGS.json')['rulings']
    availability=load_json('data/SRC34_CASE_AVAILABILITY_LEDGER.json')
    rc,ug,err=upstream_gate()
    if rc or ug.get('status')!='PASS': findings.append({'code':'UPSTREAM_SRC12_GATE','detail':err or ug})
    rc,uv,err=upstream_vectors()
    if rc or uv.get('status')!='PASS' or uv.get('pass_count')!=44: findings.append({'code':'UPSTREAM_SRC12_VECTORS','detail':err or uv})
    if len(ids)!=12 or any(x['identity_status']!='PASS_DISTINCT_IDENTITY' for x in ids): findings.append({'code':'IDENTITY_COURT','detail':len(ids)})
    if not bq or any(x['status']!='PASS' for x in bq): findings.append({'code':'BINDING_QUALITY','detail':[x for x in bq if x['status']!='PASS']})
    if field.get('status')!='PASS_FIELD_PRESERVED': findings.append({'code':'FIELD','detail':field})
    exact=[x for x in cont if x['continuity_class'].startswith('EXACT')]
    human=[x for x in cont if x['projection_family']=='HUMAN_EXPLANATORY']
    if len(exact)!=65 or any(x['status']!='PASS_BOUNDED_CONTINUITY' for x in exact): findings.append({'code':'CONTINUITY_EXACT','detail':len(exact)})
    if len(human)!=13 or any(x['status']!='PASS_PARTIAL_DISPLAY_CONTINUITY_REFUSED_AS_MACHINE_SOURCE' for x in human): findings.append({'code':'CONTINUITY_HUMAN','detail':len(human)})
    if any(x['status']!='PASS' for x in paths): findings.append({'code':'PATHS','detail':[x for x in paths if x['status']!='PASS']})
    if not muts or any(x['status']!='PASS' for x in muts): findings.append({'code':'MUTATIONS','detail':[x for x in muts if x['status']!='PASS'][:10]})
    required={'NORMALIZED_SHARED_PACK':'PROMOTED_BOUNDED_DEFAULT_COMPACT_FOR_SRC_SAMPLE','HUMAN_EXPLANATORY':'ADMITTED_DISPLAY_ONLY_PARTIAL_CONTINUITY'}
    got={x['projection_family']:x['status'] for x in rulings}
    for k,v in required.items():
        if got.get(k)!=v: findings.append({'code':'RULING','detail':{k:got.get(k)}})
    if availability.get('historical_sr3_machine_cases_available') is not False: findings.append({'code':'HISTORICAL_AVAILABILITY_OVERCLAIM'})
    # Exact manifest and hygiene.
    man=load_json('MANIFEST.json')
    import hashlib
    for r in man['files']:
        p=ROOT/r['path']
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=r['sha256'] or p.stat().st_size!=r['size_bytes']:
            findings.append({'code':'MANIFEST_MISMATCH','detail':r['path']})
    bad=[r['path'] for r in man['files'] if '__pycache__' in Path(r['path']).parts or r['path'].endswith('.pyc') or '.pytest_cache' in Path(r['path']).parts]
    if bad: findings.append({'code':'CACHE_ARTIFACTS_IN_MANIFEST','detail':bad})
    return {
      'schema':'goorrt.src34.gate_result.v0.1','status':'PASS' if not findings else 'FAIL',
      'computed_verdict':'PASS_SRC3_SRC4_SEMANTIC_STABILIZATION_CONTINUITY_ABLATION_BOUNDED_PROJECTION_RULINGS_NO_RUNTIME_NO_MCIR_NO_STANDING' if not findings else 'REFUSED_SRC34_GATE_FINDINGS',
      'identity_count':len(ids),'binding_count':len(bq),'field_status':field.get('status'),
      'bounded_exact_continuity_count':len(exact),'partial_display_count':len(human),'path_count':len(paths),
      'mutation_count':len(muts),'mutation_pass_count':sum(x['status']=='PASS' for x in muts),
      'upstream_src12_vector_count':uv.get('case_count'),'upstream_src12_vector_pass_count':uv.get('pass_count'),
      'historical_sr3_machine_replay_claimed':False,'runtime_activation':False,'execution_capability':'NONE',
      'mcir_admission':False,'standing_increase':0,'findings':findings
    }
