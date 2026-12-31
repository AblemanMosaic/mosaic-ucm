"""Generate Batch E CLI contracts; no runtime receiver imports."""
import json
from pathlib import Path
R=Path(__file__).resolve().parents[1]/'src/mosaic_cgre/contracts'
def load(n):return json.loads((R/(n+'.json')).read_text())
def write(n,v):(R/(n+'.json')).write_text(json.dumps(v,sort_keys=True,indent=2)+'\n',encoding='utf-8')
def obj(**p):return {'type':'object','properties':p,'required':list(p),'additionalProperties':False}
def schema(n,p):write(n,dict(p,**{'$schema':'https://json-schema.org/draft/2020-12/schema','$id':'urn:mosaic:cgre:'+n+':v0.1'}))
H={'type':'string','pattern':'^[0-9a-f]{64}$'};O={'type':'object'};N={'const':'NONE'};K={'enum':['model','compilation','occurrence','mathematical-evidence','constitutional-revision']}
req=obj(kind=K,subject=O);schema('binding-prepare-request',req)
plan=obj(schema={'const':'mosaic.cgre.binding-plan.v0.1'},kind=K,profile=O,values=O,relations=O,authority_effect=N,plan_root=H);schema('binding-plan',plan)
sealed=obj(schema={'const':'mosaic.cgre.custody-binding.v0.1'},plan=plan,native=O,runtime_sha256=H,standing={'const':'NATIVE_CMBA_STRUCTURE_BOUND'},authority_effect=N,profile_admission={'const':'UNREGISTERED_LOCAL_PROFILE'},semantic_truth={'const':'NOT_ESTABLISHED'},current_use={'const':'NOT_ESTABLISHED'},custody_root=H);schema('custody-binding',sealed)
schema('binding-verify-request',obj(source=req,sealed=sealed,expected_binding_root=H,expected_custody_root=H));schema('binding-verify-result',obj(binding_root=H,custody_root=H,standing={'const':'NATIVE_CMBA_RECONSTRUCTION_PASS'},authority_effect=N,current_use={'const':'NOT_ESTABLISHED'}))
L={'type':'array'};proj=obj(schema={'const':'mosaic.cgre.semantic-projection.v0.1'},model_root=H,legend=L,legend_root=H,nodes=L,edges=L,program=L,ceiling=L,expressions=L,standing={'const':'LOCAL_TYPED_PROJECTION'},native_semcrys={'const':'HELD'},authority_effect=N,projection_root=H);schema('semantic-projection',proj)
schema('semantic-projection-check-request',obj(model=O,projection=proj,expected_root=H));schema('semantic-projection-check-result',obj(projection_root=H,standing={'const':'LOCAL_TYPED_ROUNDTRIP'},native_semcrys={'const':'HELD'},authority_effect=N))
ops=[('binding-prepare','binding-prepare-request','binding-plan','Prepare source-validated typed CMBA commitment descriptors.'),('binding-seal','binding-prepare-request','custody-binding','Create structural bindings using operator-selected exact CMBA wheel; HELD if absent.'),('binding-verify','binding-verify-request','binding-verify-result','Reconstruct native binding and validate independently supplied expected roots.'),('semantic-project','semantic-ir','semantic-projection','Local typed integer roster, not a native SemCrys legend.'),('semantic-check','semantic-projection-check-request','semantic-projection-check-result','Reconstruct local typed projection and check graph and active rule roundtrip.')]
c=[v for v in load('catalog') if v['operation'] not in {o[0] for o in ops}]
for op,inp,out,desc in ops:c.append(dict(schema='mosaic.cgre.capability.v0.1',operation=op,version='0.1',status='IMPLEMENTED',input_schema=inp,output_schema='response',result_schema=out,arguments=[],preconditions=['Bounded local profile','For binding-seal and binding-verify: explicit CGRE_CMBA_WHEEL operator configuration, Python 3.12+'],obligations=['NO_AUTHORITY_PROMOTION','PRESERVE_REFERENCE_SEMANTICS'],external_effects=[],authority_effect='NONE',deterministic=True,description=desc))
write('catalog',c)
