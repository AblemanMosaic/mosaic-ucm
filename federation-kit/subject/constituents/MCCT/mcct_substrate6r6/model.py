"""Bounded journal adoption rehearsal; no live deployment or release authority."""
from pathlib import Path
from mcct_substrate6r5.model import canonical, root, need, blob, sha, BOUND
from mcct_general4 import journal as old
from mcct_general5 import journal as j
ROOT=Path(__file__).resolve().parents[1]
PARENT_COMMIT='755a4b81e9511f16138abb7765cb050f36c9f4ce'
PARENT_BUNDLE='a1a457aa6f95ad1d2446b05b942fe55cf0188373a233e7281eaae80da0effbe1'
PARENT_EVIDENCE='ae69b568b4a6bfb85a72096bb3d6696b8920496a9abb62ba2b5e4ec371e1308e'
PORTABLE_EVIDENCE='c9951b074a434781f41185855068e0b37976f094886cfa19f668435d14ae387d'
GRANTEE='mcct-r6-fixture-runner';ISSUER='mcct-r6-public-fixture-authority';JURISDICTION='mcct-r6-disposable-selector';OP='test_checkpoint';EPOCH=2
# These are distinct from the full UCM journal/operation validator.
BASELINE='retained-split-observation';CANDIDATE='reusable-fused-observation'
STAGES=('deny-ungranted-switch','shadow','fixture-select','selected-readback','fixture-rollback','rollback-readback','deny-production')
EFFECTS={'deny-ungranted-switch','fixture-select','fixture-rollback','deny-production'}
GRANTED=set(STAGES)-{'deny-ungranted-switch','deny-production'}
HOLDS=('INDEPENDENT_TRUST_ROOT','INDEPENDENT_LOCAL_ACCEPTANCE','PHYSICAL_ARM_RISCV_ACCEPTANCE','FULL_WINDOWS_RUNTIME','FULL_LEGACY_LIFTING','LIVE_MOSAICOS_SOURCE_BINDING','MCIR_CEIR_ADMISSION','PIPPI_CCP_CURRENT_USE','LIVE_UGK_GRANTS','FULL_UCL_TESSERA_AMCAS_CGRE_UGK_MIGRATION','PERMIT_NAMESPACE_JOIN','NATIVE_GENERAL_UNICODE','UNRESOLVED_R004_PUBLICATION','LICENSE_AND_REDISTRIBUTION_REVIEW')

def reduced(v):
    return {'status':'COMPUTED',**blob(bytes.fromhex(v['output_hex']))} if v['status']=='COMPUTED' else dict(v)

def workload(supp):
    return [('recorded-s4b',old.recorded(supp)),('ordinary-two-row',old.chain([{'value':42},None])),('missing-final-lf',old.chain([None])[:-1])]

def expected(supp):
    rows=[]
    for name,raw in workload(supp):
        v=j.expected(raw,'observe'); trace=j.trace_info(raw,v) if v['status']=='COMPUTED' else None
        rows.append({'id':name,'input':blob(raw),'expected':reduced(v),'trace':trace})
    return rows

def selector(provider,bindings):
    need(provider in (BASELINE,CANDIDATE),'PROVIDER');return {'schema':'mcct.t6r6.disposable-selector.v1','provider':provider,'provider_images':bindings['images'][provider],'scope':'JOURNAL_COMPUTATIONAL_OBSERVATION_ONLY','original_ucm_validator_retained':True,'production_authority':'NONE','fixture_only':True}

def effect(stage):return 'EXTERNAL_REVERSIBLE' if stage in EFFECTS else 'PURE'
def subject(stage,bindings):
    need(stage in STAGES,'STAGE');return root('MCCT.T6R6.FIXTURE.SUBJECT.V1',{'stage':stage,'binding_root':root('MCCT.T6R6.BINDINGS.V1',bindings),**BOUND})
def grant_spec(stage,bindings):
    if stage not in GRANTED:return None
    return dict(grant_id=stage,subject_commitment=subject(stage,bindings),grantee=GRANTEE,jurisdiction=JURISDICTION,allowed_ops=(OP,),effect_ceiling=effect(stage),issued_epoch=1,expires_epoch=EPOCH,revocation_predicate_commitment=root('MCCT.T6R6.REVOCATION.V1',{'stage':stage}),revocation_observable=True)
def params(stage,bindings,pos,before,after,antecedent):
    return {'profile':'mcct.t6r6.rehearsal.v1','stage':stage,'subject_commitment':subject(stage,bindings),'authority_position_root':pos.root,'qualifying_grant_roots':list(pos.qualifying_grant_roots),'binding_root':root('MCCT.T6R6.BINDINGS.V1',bindings),'before':before,'after':after,'antecedent':antecedent,**BOUND}

def stage_plan(stage,bindings):
    a=selector(BASELINE,bindings);b=selector(CANDIDATE,bindings)
    return {'deny-ungranted-switch':(a,b),'shadow':(a,a),'fixture-select':(a,b),'selected-readback':(b,b),'fixture-rollback':(b,a),'rollback-readback':(a,a),'deny-production':(a,b)}[stage]
