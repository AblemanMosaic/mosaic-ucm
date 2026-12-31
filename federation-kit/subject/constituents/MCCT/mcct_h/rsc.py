"""Native UCM selection for local research only; evidence facts are derived by campaign.
The RSC checks configurations, not machine semantics; no independent admission.
"""
from copy import deepcopy
from mcct_common import need
POLICIES={'SIZE':('BYTES','TRAIN_STEPS','REVISION_PENALTY'),'WORK':('TRAIN_STEPS','BYTES','REVISION_PENALTY'),'MAX_WORK':('MAX_TRAIN_STEPS','BYTES','REVISION_PENALTY')}

def contract(parent,group,profile,policy,choices):
    from ucm.realization import validate_contract
    c=deepcopy(parent);prev=c.pop('root');c['contract_id']='MCCT.H.LOCAL_SELECTION';c['contract_version']='0.1.0';c['revision']={'predecessor_root':prev,'migration':'Local bounded selection; no authority transfer or replacement of parent contract'}
    c['subject']['source_roots']=list(dict.fromkeys(c['subject']['source_roots']+['sha256:'+group['source_root']]));c['subject']['subject_id']='MCCT.H.COMPUTATIONAL_SUBJECT';c['subject']['subject_schema']='mosaic.mcct.bv-research-graph.v0.1';c['possibility']['intended_variation']=['Graph alternative under solver result','Direct backend revision','Declared local measurement objective'];c['authority']['claim_boundary']='LOCAL_FIXTURE_SELECTION_ONLY'
    fixed={'TARGET_ISA':'RISCV32' if profile.startswith('rv32') else 'RISCV64','PATH':'HLIR_CEIR_DIRECT','PROFILE':'RESEARCH','EVIDENCE_MODE':'FULL'}
    for a in c['axes']:
        if a['id'] in fixed:a['default']=fixed[a['id']];a['mutability']='FROZEN'
    c['axes']=c['axes']+[dict(id=i,label=i,value_type='ENUM',domain={'values':v},default=v[0],ownership='AUTHORIAL',mutability='FROZEN' if i=='TARGET_PROFILE' else 'INSTANCE',continuity='DISCRETE',authority_effect='NONE') for i,v in [('TARGET_PROFILE',[profile]),('CHOICE',choices)]]+[dict(id=i,label=i,value_type='BOOLEAN',domain={},default=True,ownership='EVIDENCE_ONLY',mutability='DERIVED',continuity='DISCRETE',authority_effect='NONE') for i in ('SEMANTIC_GATE','LOCAL_WITNESS')]
    c['constraints']=c['constraints']+[dict(id='FIXED_'+k,kind='COMPATIBILITY',severity='HARD',operator='EQUALS',terms={'axis':k,'value':v},explanation='This local selection is confined to the declared target and research configuration',refusal_code='FIXED_'+k+'_REFUSED') for k,v in fixed.items()]+[dict(id=i,kind='CLAIM_BOUNDARY',severity='HARD',operator='EQUALS',terms={'axis':i,'value':True},explanation='Derived only from graph identity or replayed encoded proof, plus local byte-execution witnesses; not general proof',refusal_code=i+'_REFUSED') for i in ('SEMANTIC_GATE','LOCAL_WITNESS')]
    c['objectives']=[dict(metric_id=k,direction='MINIMIZE',priority=3-i,measurement={'BYTES':'Exact function bytes','TRAIN_STEPS':'Total instructions in local interpreter on predeclared common training cases','MAX_TRAIN_STEPS':'Maximum observed instructions on training cases, NOT WCET','REVISION_PENALTY':'Prefer original graph and G baseline on ties'}[k],scope='PORTABLE' if k=='BYTES' else 'SESSION',unit='bytes' if k=='BYTES' else 'count') for i,k in enumerate(POLICIES[policy])]
    c['selection']={'default_policy':'OBJECTIVE_PRIORITY','policies':['OBJECTIVE_PRIORITY'],'fallback_policy':'REFUSE','seed_required_for_non_unique':False};return validate_contract(c)

def select(parent,group,profile,policy,candidates):
    from ucm.realization import select_configuration,project_to_ucl_tessera,trace_preservation
    c=contract(parent,group,profile,policy,[r['choice'] for r in candidates]);cs=[]
    for r in candidates:
        cs.append({'configuration':{'AUTHORITY':'NONE','SCOPE':'RESEARCH_ONLY','TARGET_ISA':'RISCV32' if profile.startswith('rv32') else 'RISCV64','PATH':'HLIR_CEIR_DIRECT','PROFILE':'RESEARCH','EVIDENCE_MODE':'FULL','TARGET_PROFILE':profile,'CHOICE':r['choice'],'SEMANTIC_GATE':r['semantic_gate'],'LOCAL_WITNESS':r['local_witness']},'metrics':{k:r['metrics'][k] for k in POLICIES[policy]}})
    s=select_configuration(c,cs);selected=next(r for r in candidates if r['choice']==s['selected_configuration']['CHOICE']);need(selected['semantic_gate'] and selected['local_witness'],'SELECTED_INADMISSIBLE');return {'contract':c,'projection':project_to_ucl_tessera(c),'receipt':s,'selected':selected['choice'],'candidate_evidence':candidates,'configuration_trace':trace_preservation(c,cs[0]['configuration'],s['selected_configuration'])}
