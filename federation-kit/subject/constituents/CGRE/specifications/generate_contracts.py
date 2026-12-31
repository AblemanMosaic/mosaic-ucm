from pathlib import Path
import json
R=Path(__file__).resolve().parents[1]/'src/mosaic_cgre/contracts'
def save(name,v): (R/(name+'.json')).write_text(json.dumps(v,indent=2,sort_keys=True)+'\n')
S={'type':'string','pattern':r'^[A-Za-z_][A-Za-z0-9_.:@|+-]{0,95}$(?![\s\S])'}
H={'type':'string','pattern':'^[0-9a-f]{64}$'}
def obj(props): return {'type':'object','additionalProperties':False,'required':list(props),'properties':props}
def arr(item,maxn=4096,unique=False,minn=0): return {'type':'array','items':item,'maxItems':maxn,'minItems':minn,'uniqueItems':unique}
def enum(*x): return {'enum':list(x)}
def const(x): return {'const':x}
def integer(lo,hi):return {'type':'integer','minimum':lo,'maximum':hi}
def mapping(v,maxn=4096,key=S):return {'type':'object','maxProperties':maxn,'propertyNames':key,'additionalProperties':v}
def ref(x):return {'$ref':'#/$defs/'+x}
def schema(name,props,defs=None):
 d={'$schema':'https://json-schema.org/draft/2020-12/schema','$id':'urn:mosaic:cgre:'+name+':v0.1',**obj(props)}
 if defs:d['$defs']=defs
 save(name,d)
 return d
edge={'type':'array','prefixItems':[S,S,S],'items':False,'minItems':3,'maxItems':3}
pair={'type':'array','prefixItems':[S,S],'items':False,'minItems':2,'maxItems':2}
graph=obj({'nodes':mapping(S,4096),'edges':arr(edge,16384,True)})
rule=obj({'lhs':ref('graph'),'rhs':ref('graph')})
exprnode={'oneOf':[obj({'op':enum('rat','sqrt','exp'),'args':arr(H,0),'value':{'type':'string','maxLength':1000,'pattern':r'^-?(0|[1-9][0-9]*)(/[1-9][0-9]*)?$'}}),obj({'op':const('pi'),'args':arr(H,0)}),obj({'op':enum('add','sub','mul','div'),'args':arr(H,2,False,2)})]}
expr=obj({'root':H,'nodes':mapping(exprnode,96,H)})
sem=schema('semantic-ir',{'schema':const('mosaic.cgre.semantic-ir.v0.1'),'model_id':S,'model_version':const('0.1'),'authority_mode':enum('STANDALONE_CANDIDATE','UCM_UNBOUND'),'profile':enum('graph','counter'),'types':arr(S,1024,True),'relations':mapping(arr(pair,4096,True),1024),'rules':mapping(ref('rule'),1024),'initial':ref('graph'),'initial_epoch':const(0),'active':arr(S,1024,True),'ceiling':arr(S,1024,True),'edits':mapping(arr(S,1024,True),1024),'pc_labels':arr(S,1024,True),'halt_labels':arr(S,1024,True),'invariants':arr(enum('TYPED_GRAPH','COUNTER_CHAIN','ACTIVE_SUBSET_CEILING','ATOMIC_REWRITE'),4,True,3),'observation':obj({'identity':enum('EXACT_LABELS','TYPED_ISOMORPHISM'),'topology':const('REACHABILITY_UPPER_SETS')}),'expressions':mapping(ref('expression'),96),'evidence_policy':obj({'transition_receipts':const(True),'external_effects':const(False),'approval_mode':const('EXTERNAL_ONLY'),'numeric_standings':const(['EXACT','ENCLOSURE','DIAGNOSTIC_ONLY','HELD'])}),'limits':obj({'steps':integer(0,100000),'states':integer(1,100000),'precision_bits':integer(1,128),'match_candidates':integer(1,1000000)})},{'graph':graph,'rule':rule,'expression':expr})
schema('planning-ir',{'schema':const('mosaic.cgre.planning-ir.v0.1'),'model_root':H,'goal_type':S,'candidate_rules':arr(S,100000),'status':const('PROPOSED'),'authority_effect':const('NONE')})
schema('execution-ir',{'schema':const('mosaic.cgre.execution-ir.v0.1'),'model_root':H,'model':{k:v for k,v in sem.items() if k not in ('$schema','$id','$defs')},'domains':obj({k:H for k in ['state','program','ceiling','rules','expressions','policy','observation','limits','revision']}),'obligations':arr(S,32,True,1),'standing':const('LOWERED_NOT_EXECUTABLE'),'authority_effect':const('NONE'),'projection_root':H},sem['$defs'])
schema('evidence-ir',{'schema':const('mosaic.cgre.evidence-ir.v0.1'),'subject_root':H,'policy_root':H,'operation':S,'input_root':H,'output_root':H,'standing':enum('OBSERVED','HELD','REFUSED'),'authority_effect':const('NONE'),'claim_boundary':const('LOCAL_CONSTRUCTION_ONLY'),'record_root':H})
schema('response',{'schema':const('mosaic.cgre.response.v0.1'),'operation':S,'standing':enum('PASS','HELD','REFUSED'),'code':S,'result':{},'authority_effect':const('NONE')})
schema('capability',{'schema':const('mosaic.cgre.capability.v0.1'),'operation':S,'version':const('0.1'),'status':enum('IMPLEMENTED','RESERVED'),'input_schema':{'type':['string','null']},'output_schema':const('response'),'result_schema':{'type':['string','null']},'arguments':arr({'type':'string'},8),'preconditions':arr({'type':'string'},32),'obligations':arr(S,32,True),'external_effects':const([]),'authority_effect':const('NONE'),'deterministic':const(True),'description':{'type':'string'}})
ops={
'discover':(None,'Enumerate operations and implementation status.'), 'describe':(None,'Return the exact cognitive ABI declaration for an operation.'), 'schema':(None,'Retrieve a versioned JSON Schema.'), 'validate':('semantic-ir','Validate syntax and cross-reference invariants; does not grant authority.'), 'compile':('semantic-ir','Produce a lossless, non-executable execution projection.'), 'verify-projection':('execution-ir','Recompute the projection and compare every field.'), 'check-plan':('planning-ir','Check a proposed plan against a separately supplied model; no search or execution.'), 'ucm-draft':('semantic-ir','Generate an unbound RSC receiver draft from a validated model.'),
'inspect':(None,'Inspect runtime state.'),'match':(None,'Enumerate structural matches.'),'plan':('planning-ir','Search admitted pathways.'),'evaluate':(None,'Evaluate exact and interval quantities.'),'execute':('execution-ir','Execute an admitted projection.'),'topology':(None,'Derive bounded reachability topology.'),'explain':(None,'Explain admission or hold.'),'propose':(None,'Propose program or constitutional revision.'),'replay':('evidence-ir','Replay recorded occurrences.'),'verify':('evidence-ir','Verify computation evidence.'),'export':(None,'Export an admitted portable artifact.')}
active=set(list(ops)[:8]); caps=[]
for k,(i,desc) in ops.items():
 caps.append({'schema':'mosaic.cgre.capability.v0.1','operation':k,'version':'0.1','status':'IMPLEMENTED' if k in active else 'RESERVED','input_schema':i,'output_schema':'response','result_schema':{'compile':'execution-ir','ucm-draft':'receiver-draft','schema':'json-schema','describe':'capability','discover':'capability-array','validate':'validation-result','verify-projection':'projection-result','check-plan':'plan-result'}.get(k),'arguments':({'describe':['name'],'schema':['name'],'check-plan':['--input','--model']}.get(k,['--input'] if i else [])) if k in active else [],'preconditions':{'check-plan':['Separate semantic model required; root must match'],'describe':['Operation name required'],'schema':['Schema name required']}.get(k,[]),'obligations':['NO_AUTHORITY_PROMOTION'],'external_effects':[],'authority_effect':'NONE','deterministic':True,'description':desc})
schema('validation-result',{'model_root':H,'profile':enum('graph','counter'),'standing':const('MODEL_WELL_FORMED'),'authority_mode':enum('STANDALONE_CANDIDATE','UCM_UNBOUND'),'rules':integer(0,1024),'expressions':integer(0,96)})
schema('projection-result',{'projection_root':H,'standing':const('PROJECTION_CORRESPONDENCE_ONLY')})
schema('plan-result',{'plan_root':H,'standing':const('CANDIDATE_WELL_FORMED'),'unresolved':arr(S,32,True,1)})
schema('receiver-draft',{'schema':const('mosaic.cgre.ucm-receiver-draft.v0.1'),'model_root':H,'target':const('UCM_RSC_V0.1'),'standing':const('HELD_RECEIVER_BINDING'),'native_validation':const('NOT_RUN'),'authority_effect':const('NONE'),'contract':{'type':'object'},'missing':arr(S,32,True,1),'draft_root':H})
save('capability-array',{'$schema':'https://json-schema.org/draft/2020-12/schema','type':'array','items':json.loads((R/'capability.json').read_text())})
save('catalog',caps)

# Batch B: additive executable and occurrence interfaces; A wire formats unchanged.
def inner(name):
    d=json.loads((R/(name+'.json')).read_text());return {k:v for k,v in d.items() if k not in ('$schema','$id','$defs')}
num=obj({'kind':enum('exact','enclose','sign','diagnostic','physical'),'strategy':enum('field','interval','binary64','physical'),'bits':integer(1,128),'budget':integer(1,128)})
save('numeric-request',{'$schema':'https://json-schema.org/draft/2020-12/schema',**num})
guard=obj({'expression':S,'request':num,'sign':integer(-1,1)})
guards=mapping(guard,32)
ins=obj({'variables':arr(pair,128),'require_edges':arr(edge,16384),'delete':arr(S,128,True),'allocate':arr(pair,128),'add_edges':arr(edge,16384)})
proj=inner('execution-ir');pplan=inner('planning-ir');defs=sem['$defs']
schema('lower-request',{'projection':proj,'guards':guards},defs)
exe=schema('executable-ir',{'schema':const('mosaic.cgre.executable-ir.v0.1'),'projection':proj,'guards':guards,'instructions':mapping(ins,1024),'standing':enum('STANDALONE_REFERENCE','HELD_RECEIVER_BINDING'),'authority_effect':const('NONE'),'executable_root':H},defs)
base={'executable':inner('executable-ir'),'expected_root':H}
action=obj({'rule':S,'match':mapping(S,128)})
state=obj({'graph':graph,'active':arr(S,1024,True),'ceiling':arr(S,1024,True),'epoch':const(0)})
schema('runtime-subject',base,defs)
schema('search-request',dict(base,goal_type=S),defs)
schema('evaluate-request',dict(base,expression=S,request=num),defs)
schema('execute-request',dict(base,plan=pplan,actions=arr(action,512)),defs)
# Numerical receipt validated semantically by separate checker; its result has distinct variants.
rat={'type':'string','maxLength':8000,'pattern':r'^-?(0|[1-9][0-9]*)(/[1-9][0-9]*)?$'}
pairrat=arr(rat,2,False,2)
numresult={'oneOf':[obj({'standing':const('EXACT'),'pair':pairrat}),obj({'standing':const('EXACT'),'pair':pairrat,'sign':integer(-1,1)}),obj({'standing':const('ENCLOSURE'),'precision':integer(1,128),'witness':mapping(pairrat,96,H)}),obj({'standing':const('ENCLOSURE'),'precision':integer(1,128),'witness':mapping(pairrat,96,H),'sign':integer(-1,1)}),obj({'standing':const('HELD'),'reason':S}),obj({'standing':const('DIAGNOSTIC_ONLY'),'hex':{'type':'string','maxLength':64}})]}
nreceipt=obj({'policy':H,'document':H,'request':num,'result':numresult,'receipt':H})
schema('numeric-result',{'executable_root':H,'expression':S,'numeric_receipt':nreceipt,'authority_effect':const('NONE')})
schema('verify-numeric-request',dict(base,expression=S,request=num,receipt=nreceipt,expected_receipt_root=H),defs)
schema('verify-numeric-result',{'standing':enum('EXACT','ENCLOSURE','DIAGNOSTIC_ONLY','HELD'),'receipt_root':H,'authority_effect':const('NONE'),'claim_boundary':const('CERTIFICATE_ONLY_NO_AUTHORITY')})
event=obj({'seq':integer(0,511),'prev':H,'executable_root':H,'before':H,'after':H,'action':action,'standing':enum('APPLIED','HELD'),'reason':S,'fresh':mapping(S,128),'guard_root':{'anyOf':[H,{'type':'null'}]},'receipt':H})
occ=schema('occurrence',{'schema':const('mosaic.cgre.occurrence.v0.1'),'executable_root':H,'request_root':H,'initial_root':H,'events':arr(event,512),'guard_records':mapping(nreceipt,32),'final':state,'final_root':H,'head':H,'match_work':integer(0,100000),'termination':S,'authority_effect':const('NONE'),'occurrence_root':H})
schema('verify-request',{'request':inner('execute-request'),'occurrence':inner('occurrence'),'expected_root':H,'expected_request_root':H,'expected_head':H,'expected_occurrence_root':H},defs)
schema('replay-result',{'standing':const('LOCAL_REPLAY_CORRESPONDENCE'),'events':integer(0,512),'final_root':H,'head':H,'occurrence_root':H,'termination':S,'authority_effect':const('NONE')})
schema('inspect-result',{'executable_root':H,'state':state,'state_root':H,'terminal':{'type':'boolean'},'authority_effect':const('NONE')})
schema('match-result',{'executable_root':H,'matches':arr(obj({'action':action,'standing':enum('APPLIED','HELD'),'reason':S}),100000),'match_work':integer(0,100000),'complete':{'type':'boolean'},'authority_effect':const('NONE')})
idx=integer(0,511)
summary=obj({'root':H,'types':arr(S,1024,True),'active':arr(S,1024,True),'ceiling':arr(S,1024,True),'epoch':const(0)})
link={'type':'array','prefixItems':[idx,idx,action],'items':False,'minItems':3,'maxItems':3}
searchprops={'executable_root':H,'complete':{'type':'boolean'},'cutoffs':arr(S,8,True),'match_work':integer(0,100000),'held_candidates':mapping(integer(0,100000),32),'states':arr(summary,512),'edges':arr(link,100000),'goal_index':{'anyOf':[idx,{'type':'null'}]},'actions':{'anyOf':[arr(action,512),{'type':'null'}]},'standing':enum('GOAL_FOUND','NO_PATH_IN_DECLARED_GRAPH','INCOMPLETE'),'authority_effect':const('NONE'),'plan':{'anyOf':[pplan,{'type':'null'}]}}
schema('search-result',searchprops)
schema('topology-result',dict(searchprops,minimal_open_sets=arr(arr(idx,512,True),512),topology_scope=const('WITNESSED_AUGMENTED_GRAPH')))
new={'lower':('lower-request','executable-ir','Lower a pinned authoring projection into explicit graph instructions and a bound guard overlay.'),'inspect':('runtime-subject','inspect-result','Inspect the initial augmented state.'),'match':('runtime-subject','match-result','Enumerate initial matching candidates and admission outcomes within the work budget.'),'plan':('search-request','search-result','Bounded BFS over exact augmented states; return a proposed rule and match path.'),'evaluate':('evaluate-request','numeric-result','Evaluate a pinned expression with a restricted field, interval or diagnostic realization.'),'execute':('execute-request','occurrence','Execute an explicit Planning IR and matching actions in the standalone profile.'),'topology':('search-request','topology-result','Derive principal upward sets of the witnessed augmented graph.'),'replay':('verify-request','replay-result','Separate rule replay using caller-supplied executable, request, head and occurrence pins.'),'verify':('verify-request','replay-result','Verify the same bounded replay correspondence; not external authority.'),'verify-numeric':('verify-numeric-request','verify-numeric-result','Check an independent numerical certificate and exact request pin.')}
for k,(i,o,desc) in new.items():
    d={'schema':'mosaic.cgre.capability.v0.1','operation':k,'version':'0.1','status':'IMPLEMENTED','input_schema':i,'output_schema':'response','result_schema':o,'arguments':['--input'],'preconditions':['Explicit standalone model, or held receiver; caller pins executable root'] if k!='lower' else ['Valid A projection; guard overlay separately declared'],'obligations':['NO_AUTHORITY_PROMOTION'],'external_effects':[],'authority_effect':'NONE','deterministic':True,'description':desc}
    caps=[v for v in caps if v['operation']!=k]+[d]
save('catalog',caps)
schema('explain-request',dict(base,action=action),defs)
schema('explain-result',{'standing':enum('PREVIEW_ONLY','HELD'),'reason':S,'source_root':H,'candidate_root':H,'authority_effect':const('NONE')})
schema('revision-request',{'verified':inner('verify-request'),'proposed_ceiling':arr(S,1024,True)},defs)
schema('revision-proposal',{'schema':const('mosaic.cgre.revision-proposal.v0.1'),'executable_root':H,'parent_state':H,'parent_head':H,'parent_occurrence':H,'from_epoch':const(0),'to_epoch':const(1),'proposed_ceiling':arr(S,1024,True),'standing':const('HELD_EXTERNAL_APPROVAL'),'authority_effect':const('NONE'),'proposal_root':H})
for k,i,o,desc in [('explain','explain-request','explain-result','Preview one initial-state action without granting authority.'),('propose','revision-request','revision-proposal','Bind a ceiling revision proposal to a replayed occurrence; always held for external approval.'),('evidence','verify-request','evidence-ir','Emit a local evidence IR record after separately pinned replay.')]:
    d={'schema':'mosaic.cgre.capability.v0.1','operation':k,'version':'0.1','status':'IMPLEMENTED','input_schema':i,'output_schema':'response','result_schema':o,'arguments':['--input'],'preconditions':['Explicit standalone model; caller pins executable root'],'obligations':['NO_AUTHORITY_PROMOTION'],'external_effects':[],'authority_effect':'NONE','deterministic':True,'description':desc}
    caps=[v for v in caps if v['operation']!=k]+[d]
save('catalog',caps)
