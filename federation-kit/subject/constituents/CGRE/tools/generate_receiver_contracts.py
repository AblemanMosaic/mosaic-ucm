import json,copy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]/'src/mosaic_cgre/contracts'
def load(n):return json.loads((ROOT/(n+'.json')).read_text())
def write(n,x): (ROOT/(n+'.json')).write_text(json.dumps(x,sort_keys=True,indent=2)+'\n',encoding='utf-8')
D='https://json-schema.org/draft/2020-12/schema';H={'type':'string','pattern':'^[0-9a-f]{64}$'};S={'type':'string'};N={'type':'integer','minimum':0};B={'type':'boolean'};NONE={'const':'NONE'};HELD={'const':'HELD_RECEIVER_BINDING'}
def const(v):return {'const':v}
def obj(**p):return {'type':'object','properties':p,'required':list(p),'additionalProperties':False}
def arr(x):return {'type':'array','items':x}
def embedded(n):
    # Rebase local definitions to a private namespace when embedding, keeping $ref roots exact.
    a=copy.deepcopy(load(n));a.pop('$schema',None);a.pop('$id',None)
    if '$defs' in a:
        a['$id']='urn:mosaic:cgre:embedded:'+n
    return a
# Nested schemas use an explicit resource id for local refs, not network fetches.
# jsonschema can resolve these embedded resources from within the compound document.
def schema(n,p):write(n,dict(p,**{'$schema':D,'$id':'urn:mosaic:cgre:'+n+':v0.1'}))
prep=obj(executable=embedded('executable-ir'),expected_root=H,software_root=H)
schema('receiver-prepare-request',prep)
row=obj(id=S,configuration=obj(STRATEGY={'enum':['FIELD','INTERVAL','BINARY64']},CLAIM={'enum':['EXACT','ENCLOSURE','SIGN','DIAGNOSTIC']},PRECISION_BITS={'type':'integer'}),expected_admissible=B)
roots={k:H for k in ['state','program','ceiling','rules','expressions','policy','observation','limits','revision','model','projection','executable','guards','instructions','software']}
exchange=obj(schema=const('mosaic.cgre.receiver-exchange.v0.1'),request=prep,roots=obj(**roots),root_scheme=const('CGRE_CANONICAL_JSON_SHA256'),rsc={'type':'object'},rsc_cases=arr(row),obligations=arr(obj(id=S,owner=S,boundary=S,native_standing=const('NOT_RUN'))),dependency_projection={'type':'object','additionalProperties':arr(S)},dependency_closure=const('UNESTABLISHED'),receivers=arr(obj(receiver=S,surfaces=arr(S),standing=const('HELD'),authority_effect=NONE)),amcas_initializer=obj(integration_id=S,application_id=S,application_name=S,subject_root=S,manifest_root=const(None),realization_contract={'type':'object'}),standing=HELD,authority_effect=NONE,nonclaims=arr(S),exchange_root=H)
schema('receiver-exchange',exchange)
schema('receiver-check-request',obj(exchange=exchange,expected_exchange_root=H))
schema('receiver-check-result',obj(exchange_root=H,standing=const('LOCAL_EXCHANGE_CORRESPONDENCE'),native_standing=HELD,authority_effect=NONE))
schema('receiver-impact-request',obj(before=exchange,expected_before_root=H,after=exchange,expected_after_root=H,receiver_trust_changed=B))
schema('receiver-impact-result',obj(changed_roots=arr(S),affected_projections=arr(S),before_root=H,after_root=H,standing=const('CONSERVATIVE_IMPACT_ONLY'),closure=const('UNESTABLISHED'),reuse=const('FULL_RECOMPUTE_REQUIRED'),authority_effect=NONE))
meta=obj(environment_root=H,verifier_root=H,issuer_root=H,issued_at=N,now=N,not_after=N)
expreq=obj(exchange=exchange,expected_exchange_root=H,verified=embedded('verify-request'),metadata=meta)
schema('receiver-export-request',expreq)
export=obj(schema=const('mosaic.cgre.receiver-evidence.v0.1'),request=expreq,exchange_root=H,replay=embedded('replay-result'),evidence=embedded('evidence-ir'),external_tool_payload={'type':'object'},native_standing=HELD,standing=const('LOCAL_REPLAY_EXPORT'),authority_effect=NONE,nonclaims=arr(S),export_root=H)
schema('receiver-evidence',export)
schema('receiver-verify-export-request',obj(export=export,expected_export_root=H))
schema('receiver-verify-export-result',obj(export_root=H,standing=const('LOCAL_EXPORT_CORRESPONDENCE'),native_standing=HELD,authority_effect=NONE))
schema('receiver-realize-request',obj(exchange=exchange,expected_exchange_root=H,configuration=row['properties']['configuration'],bits={'type':'integer','minimum':1,'maximum':128},expression=S))
schema('receiver-realization',obj(schema=const('mosaic.cgre.receiver-realization.v0.1'),exchange_root=H,configuration=row['properties']['configuration'],numeric_request=embedded('numeric-request'),expression=S,numeric_result=embedded('numeric-result'),certificate_check=embedded('verify-numeric-result'),standing=const('LOCAL_CONFIGURATION_CORRESPONDENCE'),native_standing=HELD,authority_effect=NONE,realization_root=H))
c=load('catalog');c=[v for v in c if v['operation'] not in ('receiver-prepare','receiver-check','receiver-impact','receiver-export','receiver-verify-export','receiver-realize')]
for op,in_,out,desc in [ ('receiver-prepare','receiver-prepare-request','receiver-exchange','Prepare an exact receiver exchange and RSC qualification roster; native admission held.'),('receiver-check','receiver-check-request','receiver-check-result','Verify the exchange from its exact preimage.'),('receiver-impact','receiver-impact-request','receiver-impact-result','Compute conservative dependency impact; no reuse admission.'),('receiver-export','receiver-export-request','receiver-evidence','Replay and construct native evidence candidate; issuer and native acceptance held.'),('receiver-verify-export','receiver-verify-export-request','receiver-verify-export-result','Verify local replay export correspondence; not native evidence admission.'),('receiver-realize','receiver-realize-request','receiver-realization','Run a locally admissible RSC configuration on a standalone model and check the certificate.')]:
    c.append(dict(schema='mosaic.cgre.capability.v0.1',operation=op,version='0.1',status='IMPLEMENTED',input_schema=in_,output_schema='response',result_schema=out,arguments=[],preconditions=['Exact caller pins required'],obligations=['NO_AUTHORITY_PROMOTION','REPLAY_AND_PIN_BINDING'],external_effects=[],authority_effect='NONE',deterministic=True,description=desc))
write('catalog',c)
