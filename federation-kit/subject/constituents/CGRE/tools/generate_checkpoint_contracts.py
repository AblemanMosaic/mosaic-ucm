"""Deterministic F contracts; embedded schemas preserve previous versioned IRs."""
import json
from pathlib import Path
R=Path(__file__).resolve().parents[1]/'src/mosaic_cgre/contracts'
def load(n):return json.loads((R/(n+'.json')).read_text())
def write(n,v):(R/(n+'.json')).write_text(json.dumps(v,sort_keys=True,indent=2)+'\n',encoding='utf-8')
def obj(**p):return {'type':'object','properties':p,'required':list(p),'additionalProperties':False}
def schema(n,v):write(n,dict(v,**{'$schema':'https://json-schema.org/draft/2020-12/schema','$id':'urn:mosaic:cgre:'+n+':v0.1'}))
H={'type':'string','pattern':'^[0-9a-f]{64}$'};O={'type':'object'};N={'const':'NONE'};I={'type':'integer','minimum':0};C={'const':'NOT_ESTABLISHED'}
# A full verified request is checked by the existing replay contract, avoiding foreign schema refs.
cp=obj(schema={'const':'mosaic.cgre.checkpoint.v0.1'},verified=O,executable_root=H,state_root=H,receipt_head=H,occurrence_root=H,steps_used=I,match_work_used=I,standing={'const':'LOCAL_REPLAY_CHECKED'},authority_effect=N,current_use=C,checkpoint_root=H)
schema('checkpoint',cp)
schema('checkpoint-check-request',obj(checkpoint=cp,expected_checkpoint_root=H));schema('checkpoint-check-result',obj(checkpoint_root=H,state_root=H,receipt_head=H,standing={'const':'LOCAL_CHECKPOINT_CORRESPONDENCE'},authority_effect=N,current_use=C))
schema('checkpoint-resume-request',obj(checkpoint=cp,expected_checkpoint_root=H,goal_type={'type':'string','minLength':1,'maxLength':96},actions={'type':'array','maxItems':512,'items':obj(rule={'type':'string','minLength':1,'maxLength':96},match={'type':'object','maxProperties':128,'additionalProperties':{'type':'string'}})}));schema('checkpoint-resume-result',obj(checkpoint_root=H,prefix_events=I,suffix_events=I,verified=O,replay=O,standing={'const':'LOCAL_RESUME_CORRESPONDENCE'},authority_effect=N,current_use=C))
ops=[('checkpoint-prepare','verify-request','checkpoint','Replay and build a bounded portable checkpoint. Not authority.'),('checkpoint-check','checkpoint-check-request','checkpoint-check-result','Check an externally pinned checkpoint and replay its exact prefix.'),('checkpoint-resume','checkpoint-resume-request','checkpoint-resume-result','Continue from verified state and remaining budget; replay the complete combined occurrence. No effects.')]
c=[v for v in load('catalog') if v['operation'] not in {o[0] for o in ops}]
for op,inp,out,desc in ops:c.append(dict(schema='mosaic.cgre.capability.v0.1',operation=op,version='0.1',status='IMPLEMENTED',input_schema=inp,output_schema='response',result_schema=out,arguments=[],preconditions=['Standalone pure computation only','Caller supplies expected checkpoint root for check/resume'],obligations=['NO_AUTHORITY_PROMOTION','PRESERVE_REFERENCE_SEMANTICS','PRESERVE_PREFIX_AND_BUDGET'],external_effects=[],authority_effect='NONE',deterministic=True,description=desc))
write('catalog',c)
