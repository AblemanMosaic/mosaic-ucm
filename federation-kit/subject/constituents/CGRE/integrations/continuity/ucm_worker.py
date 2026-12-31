"""Source-pinned UCM worker for a disposable CGRE receiver qualification.
Invoked only by qualify_continuity.py; no product authority or external execution.
"""
import sys,json,hashlib
from pathlib import Path
from copy import deepcopy
ucmroot=Path(sys.argv[1]); cgreroot=Path(sys.argv[2]); sys.path[:0]=[str(cgreroot/'src'),str(ucmroot/'src')]
from mosaic_cgre.model import canonical,digest,need,compile_model
from mosaic_cgre.runtime import lower
from mosaic_cgre.integration import prepare,impact,DEPS,checked_exchange,realize_config
from mosaic_cgre.verification import replay
from uclop.canonical import Refusal,root
from ucm import realization as rsc, amcas, dependency_graph as dg, pippi, ccp_admissibility as ccp, thr_cas
from ucm.contract_workbench import initialize_amcas_contract,doctor_contract
from ucm.evidence import build_evidence_envelope,validate_evidence_envelope
from ucm.evidence_adapters import build_tool_evidence_subject
from ucm.transtemporal_archive import build_dkn_binding
from ucm.system import capability_registry
from ucm.authoring import lint_amcas_contract

def manifest():
    m=json.loads((ucmroot/'MANIFEST.json').read_bytes());rows=m['members']
    for row in rows:
        p=ucmroot/row['path'];raw=p.read_bytes();need(len(raw)==row['bytes'] and hashlib.sha256(raw).hexdigest()==row['sha256'],'UCM_MANIFEST_MEMBER')
    need(root({k:v for k,v in m.items() if k!='root'})==m['root'],'UCM_MANIFEST_ROOT')
    return {'engineering_revision':m['engineering_revision'],'member_count':len(rows),'manifest_root':m['root']}

def run(x):
    checked_exchange(x,x['exchange_root']); c=rsc.validate_contract(x['rsc']);rows=[]
    for case in x['rsc_cases']:
        try:
            v=rsc.validate_configuration(c,case['configuration']);status=v['status'];need(status in ('PASS_ADMISSIBLE','REFUSED_INADMISSIBLE'),'NATIVE_RSC_UNKNOWN');actual=status=='PASS_ADMISSIBLE'; rec={'result':v}
        except Refusal as err:
            # Only explicit axis-domain refusal is a classified exclusion.
            need(err.code=='RSC_AXIS_DOMAIN_REFUSED' and case['id'].startswith('PRECISION-OUT-'),'RSC_UNEXPECTED_REFUSAL');actual=False;rec={'refusal_code':err.code,'path':err.path}
        need(actual is case['expected_admissible'],'NATIVE_RSC_DISAGREEMENT');rows.append({'case':case,'actual':actual,**rec})
    admitted=[row['case']['configuration'] for row in rows if row['actual']];selected=rsc.select_configuration(c,admitted);need(selected['status']=='PASS_SELECTED','RSC_SELECTION')
    projection=rsc.project_to_ucl_tessera(c);need(len(projection['ucl_hard_obligations'])==len(c['constraints']),'RSC_OBLIGATION_COUNT');need({z['obligation_id'] for z in projection['ucl_hard_obligations']}=={z['id'] for z in c['constraints']},'RSC_OBLIGATION_IDS')
    # Native RSC checks each selected realization; only then evaluate the standalone subject.
    numerical=[]
    for strategy,claim,budget,expr,standing in [('FIELD','EXACT',8,'sqrt2','EXACT'),('FIELD','SIGN',8,'near_zero','EXACT'),('INTERVAL','SIGN',8,'near_zero','HELD'),('INTERVAL','SIGN',128,'near_zero','ENCLOSURE'),('INTERVAL','ENCLOSURE',32,'sqrt2','ENCLOSURE'),('BINARY64','DIAGNOSTIC',8,'sqrt2','DIAGNOSTIC_ONLY')]:
        cfg={'STRATEGY':strategy,'CLAIM':claim,'PRECISION_BITS':budget};native=rsc.validate_configuration(c,cfg);need(native['status']=='PASS_ADMISSIBLE','NATIVE_CONFIG_NOT_ADMITTED');realized=realize_config({'exchange':x,'expected_exchange_root':x['exchange_root'],'configuration':cfg,'bits':min(8,budget),'expression':expr});need(realized['certificate_check']['standing']==standing,'REALIZATION_STANDING');numerical.append({'native_configuration_check':native,'standalone_realization':realized,'authority_effect':'NONE'})
    return {'exchange_root':x['exchange_root'],'contract':c,'cases':rows,'selection':selected,'ucl_tessera_projection':projection,'numeric_realizations':numerical}

def dep(x):
    e=x['request']['executable'];m=e['projection']['model'];
    def change(b):
        ex=lower({'projection':compile_model(m),'guards':{'adapt':{'expression':'near_zero','request':{'kind':'sign','strategy':'interval','bits':8,'budget':b},'sign':1}}});return prepare({'executable':ex,'expected_root':ex['executable_root'],'software_root':x['roots']['software']})
    a,b=change(8),change(128)
    inp=sorted(set(z for deps in DEPS.values() for z in deps)-set(DEPS));p=root(DEPS);trust=root('CGRE LOCAL QUALIFICATION TRUST UNBOUND');reg=root('CGRE DECLARED DEPENDENCY PROFILE')
    def node(n,ds):return dict(node_id=n,kind='INPUT' if not ds else 'PREPARE',dependencies=[{'node_id':d,'edge_kind':'EXACT_BYTES','required':True} for d in ds],parameters={},transform_id='CGRE.DECLARED.INPUT' if not ds else 'CGRE.DECLARED.PREPARE',transform_version='0.1',semantic_contract_root=p,policy_root=p,jurisdiction_root=trust,environment_root=x['roots']['software'],closure_coverage='DECLARED',evidence_grade='DECLARED_INPUT' if not ds else 'NON_AUTHORIZING_PREPARATION',pure=True)
    graph=dg.build_graph(graph_id='CGRE.declared.impact',nodes=[node(n,[]) for n in inp]+[node(n,DEPS[n]) for n in sorted(DEPS)],adapter_id='CGRE',adapter_version='0.1',adapter_policy_root=p,schema_registry_root=reg,trust_root=trust,closure_claim='DECLARED')
    def snap(ex,i,prev):return dg.build_snapshot(graph=graph,snapshot_id='CGRE.'+str(i),inputs=[{'node_id':n,'presence':{'present':True,'value':ex['roots'][n] if n!='receiver-trust' else trust}} for n in inp],predecessor_snapshot_root=prev)
    s1=snap(a,1,None);s2=snap(b,2,s1['snapshot_root']);v1=dg.evaluate_graph(graph=graph,snapshot=s1,mode='DISABLED');v2=dg.evaluate_graph(graph=graph,snapshot=s2,mode='DISABLED');delta=dg.compare_evaluations(graph=graph,before=v1,after=v2);local=impact({'before':a,'after':b,'expected_before_root':a['exchange_root'],'expected_after_root':b['exchange_root'],'receiver_trust_changed':False});need(sorted(set(delta['changed_output'])&set(DEPS))==local['affected_projections'],'DEPENDENCY_IMPACT_MISMATCH')
    return {'graph':graph,'snapshots':[s1,s2],'evaluations':[v1,v2],'impact':delta,'local_impact':local,'closure':'DECLARED_ONLY_NO_REUSE'}

def main(q):
    x=q['exchange'];cp=q['checkpoint'];v=cp['verified'];proof=replay(v);need(proof['final_root']==cp['state_root'],'CHECKPOINT_REPLAY');m=manifest();a=run(x)
    # Native UCM requires untagged SHA-256 roots on AMCAS/evidence APIs.
    # Preserve E's exact export as historical; use explicit conversion at this receiver boundary.
    decl=deepcopy(x['amcas_initializer']);decl['subject_root']=x['roots']['model'];decl['manifest_root']=x['roots']['software'];decl['realization_contract']=a['contract'];am=initialize_amcas_contract(**decl);am=amcas.validate_contract(am);lint=lint_amcas_contract(am);doctor=doctor_contract('AMCAS',am);ir=amcas.compile_contract(am);need(ir['realization_contract_root']==a['contract']['root'],'AMCAS_RSC');need(doctor['readiness']=='PASS_AUTHORING_ONLY','AMCAS_NOT_UNBOUND');
    b=v['request']['executable']['projection'];policy=b['domains']['policy'];subject=v['expected_root'];issuer=root('LOCAL_UNAUTHENTICATED_QUALIFICATION_ISSUER');env=root({'ucm_manifest_root':m['manifest_root'],'source_profile':x['roots']['software']});verifier=root({'source':'CGRE replay','source_root':x['roots']['software']});epoch=100
    # Custom tool is NOT in the supported external-tool adapter vocabulary. Do not relabel as UNITTEST.
    try:
        build_tool_evidence_subject(tool='cgre-replay',subject_root=subject,invocation_root=v['expected_request_root'],output_root=v['expected_occurrence_root'],environment_root=env,verifier_root=verifier,policy_root=policy,issuer_root=issuer,exit_code=0,counts={'events':proof['events']},issued_at=epoch,not_after=epoch+1)
        raise ValueError('CUSTOM_TOOL_UNEXPECTEDLY_SUPPORTED')
    except Refusal as err:need(err.code=='UCM_TOOL_EVIDENCE_TOOL_UNSUPPORTED','CUSTOM_TOOL_REFUSAL');custom=err.code
    envelope=build_evidence_envelope(evidence_id='CGRE.LOCAL.REPLAY',subject_root=subject,policy_root=policy,issuer_root=issuer,verifier_root=verifier,environment_root=env,result_root=v['expected_occurrence_root'],result_status='INFORMATION_ONLY',issued_at=epoch,not_before=epoch,not_after=epoch+1);need(validate_evidence_envelope(envelope,expected_subject_root=subject,expected_policy_root=policy,now=epoch)==envelope,'NATIVE_ENVELOPE_CHECK')
    tr=thr_cas.build_thr_manifest(application_id='CGRE',payloads={'checkpoint.json':canonical(cp)},meaning={'model_root':b['model_root'],'expressions':b['domains']['expressions']},admissibility={'authority_ceiling':b['domains']['ceiling'],'current_use':'NOT_ESTABLISHED'},locality={'environment':env,'jurisdiction':'DISPOSABLE_LOCAL_UNBOUND'},receipts={'receipt_head':cp['receipt_head'],'occurrence_root':cp['occurrence_root']});tc=thr_cas.verify_thr_manifest(tr,payloads={'checkpoint.json':canonical(cp)})
    dkn=build_dkn_binding(namespace='mosaic.cgre',epoch='r001');need(dkn['status']=='DECLARED_UNBOUND','DKN_STATUS')
    cap=capability_registry();caproot=root(cap);trust=root('NO_AUTHENTICATED_CURRENT_TRUST');schema=root('CGRE_DEMO_SCHEMA');j=root('CGRE_UNBOUND_JURISDICTION');handler=root('CGRE_CHECKPOINT_RESUME');
    profile=ccp.build_jurisdiction_profile(profile_id='CGRE.fixture',application_id='CGRE',subject_root=subject,state_boundary_id='CGRE.checkpoint',state_root=cp['state_root'],manifest_root=tr['h_body'],path_policy='PORTABLE_POSIX_RELATIVE_V1',governance_jurisdiction_root=j,bound_policy_root=policy,bound_schema_registry_root=schema,bound_trust_root=trust,transition_rule_root=b['domains']['rules'],allowed_operations=['checkpoint-resume'],evidence_modes=['LOCAL']);per=ccp.build_enforcement_perimeter(perimeter_id='CGRE.fixture',jurisdiction_profile_root=profile['jurisdiction_profile_root'],adapter_root=handler,intercepted_operations=['checkpoint-resume'],excluded_bypass_classes=['UNMEDIATED_HOST'],continuing_use_policy='LAUNCH_ONLY_RECHECK_REQUIRED',qualification_status='DECLARED_ONLY');cor=ccp.build_chc_thr_correspondence(correspondence_id='CGRE.fixture',correspondence_version='v1',chc_source_root=root('UNBOUND_CHC'),chc_profile_root=root('UNBOUND_CHC_PROFILE'),thr_contract_root=tr['h_body']);
    # These are DECLARED fixture status inputs, not acquired current-use evidence.
    status_ids={k:'CGRE.'+k for k in ccp.STATUS_DOMAINS};evidence_rows=[]
    for k in sorted(status_ids):
        status='UNAVAILABLE' if k=='revocation' else 'UNRESOLVED' if k in ('checkpoint','schema') else 'PASS'; claim='CURRENT_CLEAR' if k=='revocation' else 'CURRENT';evidence_rows.append({'evidence_id':status_ids[k],'evidence_kind':'DECLARED_FIXTURE','subject_root':subject,'evidence_root':root({'fixture_domain':k,'status':status}),'source_mode':'LOCAL','verification_status':status,'observed_epoch':epoch,'valid_until_epoch':epoch,'admissibility_status_claim':{'domain':k,'observed_status':claim}})
    ev=ccp.build_evidence_snapshot(snapshot_id='CGRE.fixture',subject_root=subject,state_identity_root=cp['state_root'],semantic_identity_root=b['model_root'],jurisdiction_profile_root=profile['jurisdiction_profile_root'],enforcement_perimeter_root=per['enforcement_perimeter_root'],active_policy_root=policy,active_schema_registry_root=schema,active_trust_root=trust,checkpoint_root=cp['checkpoint_root'],checkpoint_sequence=1,persistent_maximum_sequence=1,authenticated_epoch=epoch,evidence=evidence_rows,status_evidence_ids=status_ids,unresolved_requirements=['AUTHENTICATED_CURRENT_USE_REQUIRED']);use=ccp.build_current_use_snapshot(request_id='CGRE.fixture',operation='checkpoint-resume',subject_root=subject,target_root=cp['checkpoint_root'],handler_root=handler,runtime_root=env,dependency_closure_root=root('DECLARED_ONLY'),state_identity_root=cp['state_root'],semantic_identity_root=b['model_root'],jurisdiction_profile_root=profile['jurisdiction_profile_root'],enforcement_perimeter_root=per['enforcement_perimeter_root'],correspondence_root=cor['correspondence_root'],evidence_snapshot_root=ev['evidence_snapshot_root'],active_policy_root=policy,active_schema_registry_root=schema,active_trust_root=trust,checkpoint_root=cp['checkpoint_root'],authenticated_epoch=epoch,requested_effect_classes=['PURE_COMPUTATION'],max_steps=500,max_evidence_rows=16);decision=ccp.evaluate_current_admissibility(current_use_snapshot=use,evidence_snapshot=ev,jurisdiction_profile=profile,enforcement_perimeter=per,correspondence=cor,expected_subject_root=subject,expected_jurisdiction_profile_root=profile['jurisdiction_profile_root'],expected_enforcement_perimeter_root=per['enforcement_perimeter_root'],expected_correspondence_root=cor['correspondence_root'],expected_policy_root=policy,expected_schema_registry_root=schema,expected_trust_root=trust,expected_checkpoint_root=cp['checkpoint_root']);need(decision['decision']=='UNRESOLVED' and not decision['effect_authorized'],'CCP_FIXTURE_MUST_HOLD')
    ctx=pippi.build_pippi_context(session_root=root('CGRE_F_QUALIFICATION'),subject_root=subject,policy_roots=[policy],capability_registry_root=caproot,profile_root=profile['jurisdiction_profile_root'],jurisdiction_root=j,retained_context_roots=[cp['checkpoint_root']],mediated_channels=[]);draft=pippi.build_model_draft(turn_id='CGRE.F',context=ctx,text='Propose native checkpoint continuation; current use is unresolved.',proposals=[{'proposal_id':'CGRE.RESUME','kind':'TOOL_CALL','payload_root':use['current_use_snapshot_root'],'effect_class':'PURE_COMPUTATION'}]);pd=pippi.build_pippi_decision(draft=draft,policy_evaluation_roots=[decision['decision_root']],proposal_dispositions=[{'proposal_id':'CGRE.RESUME','declared':True,'effectful':False,'decision':'HELD','reason_codes':['CURRENT_USE_UNRESOLVED'],'contract_root':am['contract_root']}],semantic_resolution_root=None,semantic_status='NOT_REQUIRED');hp=pippi.build_human_projection(draft=draft,decision=pd,view='READING');turn=pippi.build_turn_envelope(sequence=1,previous_turn_root=None,context=ctx,draft=draft,decision=pd,projection=hp,tool_proposal_roots=[use['current_use_snapshot_root']],dispatch_receipt_roots=[],tool_result_roots=[]);need(turn['status']=='HELD','PIPPI_HELD')
    return {'schema':'mosaic.cgre.f.ucm-qualification.v1','source_manifest':m,'rsc':a,'amcas':{'contract':am,'lint':lint,'doctor':doctor,'ir':ir},'dependency':dep(x),'evidence':{'custom_tool_refusal':custom,'envelope':envelope,'issuer':'DECLARED_UNAUTHENTICATED','native_current_use':'NOT_ESTABLISHED'},'thr':{'manifest':tr,'verification':tc},'dkn':dkn,'ccp':{'profile':profile,'perimeter':per,'correspondence':cor,'evidence_snapshot':ev,'use':use,'decision':decision,'fixture':'DECLARED_UNAUTHENTICATED_STATUS_INPUTS'},'pippi':{'context':ctx,'draft':draft,'decision':pd,'projection':hp,'turn':turn,'standing':'NATIVE_ENVELOPE_ONLY_NO_RATIFICATION'},'native_execution':'HELD','authority_effect':'NONE'}

if __name__=='__main__':
    print(json.dumps(main(json.load(sys.stdin)),sort_keys=True))
