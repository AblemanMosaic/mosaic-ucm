"""Generate Batch D contracts; preserve existing schemas and declarations."""
import json,copy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]/'src/mosaic_cgre/contracts'
def load(n):return json.loads((ROOT/(n+'.json')).read_text())
def write(n,x):(ROOT/(n+'.json')).write_text(json.dumps(x,sort_keys=True,indent=2)+'\n',encoding='utf-8')
def obj(**p):return {'type':'object','properties':p,'required':list(p),'additionalProperties':False}
def arr(x,maxn):return {'type':'array','items':x,'maxItems':maxn}
def integer(n):return {'type':'integer','minimum':0,'maximum':n}
def schema(n,p):write(n,dict(p,**{'$schema':'https://json-schema.org/draft/2020-12/schema','$id':'urn:mosaic:cgre:'+n+':v0.1'}))
H={'type':'string','pattern':'^[0-9a-f]{64}$'};NONE={'const':'NONE'};V=integer(511);E=arr(V,2);E['minItems']=2
schema('reachability-patch-request',obj(vertices=integer(512),before=arr(E,16384),after=arr(E,16384)))
schema('reachability-patch-result',obj(before_root=H,after_root=H,before_open_sets=arr(arr(V,512),512),after_open_sets=arr(arr(V,512),512),recomputed=arr(V,512),reused=arr(V,512),scope={'const':'EXPLICIT_FIXED_VERTEX_GRAPH'},authority_effect=NONE))
p=load('explain-request');action=copy.deepcopy(p['properties']['action']);p['properties'].pop('action');p['required'].remove('action');p['properties']['actions']=arr(action,32);p['properties']['workers']={'type':'integer','minimum':1,'maximum':8};p['required']+=['actions','workers'];schema('preview-batch-request',p)
schema('preview-batch-result',obj(source_root=H,rows=arr(obj(action=action,standing={'enum':['PREVIEW_ONLY','HELD']},reason={'type':'string'},candidate_root=H),32),scope={'const':'INDEPENDENT_SNAPSHOT_PREVIEWS_NOT_COMMITS'},authority_effect=NONE))
ops=[('opt-plan','search-request','search-result','Indexed bounded planning preserving reference candidate order and logical work.'),('opt-topology','search-request','topology-result','Indexed witnessed topology preserving reference result.'),('reachability-patch','reachability-patch-request','reachability-patch-result','Derive fixed-roster reachability and patch affected rows; not authority or actual state discovery.'),('preview-batch','preview-batch-request','preview-batch-result','Evaluate ordered independent snapshot alternatives concurrently; never commit.')]
c=[v for v in load('catalog') if v['operation'] not in {o[0] for o in ops}]
for op,inp,out,desc in ops:c.append(dict(schema='mosaic.cgre.capability.v0.1',operation=op,version='0.1',status='IMPLEMENTED',input_schema=inp,output_schema='response',result_schema=out,arguments=[],preconditions=['Bounded local profile'],obligations=['NO_AUTHORITY_PROMOTION','PRESERVE_REFERENCE_SEMANTICS'],external_effects=[],authority_effect='NONE',deterministic=True,description=desc))
write('catalog',c)
