"""Integrated bounded fixture. Original source validators/runtime are authoritative
for donor contracts. The coordinator is Python, not a native UGK or full substrate.
No arbitrary code, path, live effect or activation may enter this interface.
"""
import copy,hashlib,json
from mcct_common import digest,need
from mcct.model import root
from ..substrate2.api import pack_canonical,pack_ucl,pack_graph,decode_graph,pack_rsc,decode_rsc
from ..substrate2.campaign import expected_rsc,projected_tessera
from ..substrate1.api import decode_result,pack_projection
from ..substrate1.fixtures import row,MIN,MAX
from mcct_i.mcrm_bridge import actual_stdout,text
DOMAIN=b'MCCT-SS3-CHAIN-V1\0'
STANDING={'standing':'INFORMATION_ONLY','authority_effect':'NONE'}
COMPONENTS=('sha256','canonical','ucl_lower','ucl_native_i64','graph','rsc','receipt_fold')

def chain_reference(events):
    previous=bytes(32);out=b''
    for b in events:
        need(type(b) is bytes and len(b)==32,'SS3_EVENT_DIGEST');previous=hashlib.sha256(DOMAIN+previous+b).digest();out+=previous
    return out

def event_digest(e):
    # Private project evidence commitment; never represented as a UGK or MCIR root.
    return bytes.fromhex(root(e))

def validate_case(c):
    need(type(c) is dict and set(c)=={'id','value','op','operand','max_steps','expected','compute','publish','policy'},'SS3_CASE_SHAPE')
    need(type(c['id']) is str and c['id'].isascii() and c['id'].replace('_','').isalnum() and c['id'][0].isalpha() and len(c['id'])<=40,'SS3_CASE_ID')
    need(c['op'] in ('ADD','SUB','MUL','DIV','DUP_DROP') and c['policy'] in ('WORK','SIZE'),'SS3_CASE_PROFILE')
    need(all(type(c[k]) is int and MIN<=c[k]<=MAX for k in ('value','operand','expected')) and type(c['max_steps']) is int and 1<=c['max_steps']<=4 and type(c['compute']) is bool and type(c['publish']) is bool,'SS3_CASE_RANGE')
    need(c['op']!='DUP_DROP' or c['operand']==0,'SS3_DUP_ARG')
    return c

def build_program(c,ins=None,variant='baseline'):
    from ucm.native_core import build_native_program
    if ins is None:ins=[row('LOAD',0),row('DUP'),row('DROP'),row('HALT')] if c['op']=='DUP_DROP' else [row('LOAD',0),row('PUSH',c['operand']),row(c['op']),row('HALT')]
    return build_native_program(program_id=c['id']+'_'+variant,registers=[c['value']],max_steps=c['max_steps'],instructions=ins,expected_result_i64=c['expected'])

def graph_request(program):
    from mosaic_cgre.model import compile_model,digest as cgroot
    from mosaic_cgre.runtime import lower
    # Node types bind exact instruction records (including PUSH argument).
    # Values live in the separate UCM source program, not inferred from a graph.
    ins=program['instructions'];need(len(ins)==4 and ins[0]==row('LOAD',0) and ins[-1]==row('HALT'),'SS3_GRAPH_SLICE');types={};nodes={}
    for i,r in enumerate(ins):
        t='i'+cgroot(r);types[t]=r;nodes['n'+str(i)]=t
    g={'nodes':nodes,'edges':[['n'+str(i),'next','n'+str(i+1)] for i in range(3)]}
    rhs={'nodes':{n:nodes[n] for n in ('n0','n3')},'edges':[['n0','next','n3']]}
    rel=sorted({(q['nodes'][a],q['nodes'][b]) for q in (g,rhs) for a,_,b in q['edges']})
    m={'schema':'mosaic.cgre.semantic-ir.v0.1','model_id':'ss3_'+program['program_id'],'model_version':'0.1','profile':'graph','authority_mode':'STANDALONE_CANDIDATE','types':sorted(types),'relations':{'next':[list(p) for p in rel]},'initial':g,'rules':{'reduce':{'lhs':g,'rhs':rhs}},'active':['reduce'],'ceiling':['reduce'],'edits':{},'initial_epoch':0,'pc_labels':[],'halt_labels':[],'expressions':{},'invariants':['ACTIVE_SUBSET_CEILING','ATOMIC_REWRITE','TYPED_GRAPH'],'limits':{'match_candidates':64,'precision_bits':128,'states':4,'steps':1},'observation':{'identity':'EXACT_LABELS','topology':'REACHABILITY_UPPER_SETS'},'evidence_policy':{'approval_mode':'EXTERNAL_ONLY','external_effects':False,'numeric_standings':['EXACT','ENCLOSURE','DIAGNOSTIC_ONLY','HELD'],'transition_receipts':True}}
    p=compile_model(m);e=lower({'projection':p,'guards':{}});plan={'schema':'mosaic.cgre.planning-ir.v0.1','model_root':p['model_root'],'goal_type':nodes['n3'],'candidate_rules':['reduce'],'status':'PROPOSED','authority_effect':'NONE'}
    return {'executable':e,'expected_root':e['executable_root'],'plan':plan,'actions':[{'rule':'reduce','match':{n:n for n in nodes}}]},types

def graph_to_program(graph,types,c):
    # A complete chain, no missing nodes, branches or inferred instruction data.
    ns=graph['nodes'];es=graph['edges'];need('n0' in ns and len(es)==len(ns)-1,'SS3_CHAIN_SHAPE');current='n0';visited=[];ins=[]
    while True:
        need(current in ns and current not in visited and ns[current] in types,'SS3_CHAIN_NODE');visited.append(current);ins.append(types[ns[current]])
        nxt=[y for x,l,y in es if x==current and l=='next'];need(len(nxt)<=1,'SS3_CHAIN_BRANCH')
        if not nxt:break
        current=nxt[0]
    need(set(visited)==set(ns) and all(l=='next' for _,l,_ in es) and ins[-1]==row('HALT'),'SS3_CHAIN_CLOSURE')
    return build_program(c,ins,'candidate')

def make_rsc(base,program,policy):
    from ucm.realization import validate_contract
    c=copy.deepcopy(base);c.pop('root',None);c['contract_id']='MCCT.SS3.FIXTURE';c['contract_version']='0.11.0a1'
    c['subject']['subject_id']='MCCT.SS3.FIXTURE';c['subject']['source_roots']=['sha256:'+program['program_root']];c['subject']['preserved_identity']=['EXPECTED_RESULT','BASELINE_SUCCESS','RESOURCE_CEILING'];c['subject']['forbidden_overrides']=['AUTHORITY','SOURCE_EXPECTATION','MAX_STEPS','EFFECTS'];c['possibility']['intended_variation']=['Concrete straight-line I64 instruction sequence; steps and projection identity may vary.'];c['possibility']['excluded_claims']=['GENERAL_EQUIVALENCE','LIVE_UGK','CANONICAL_MCIR_CEIR','PRODUCTION_ADMISSION']
    def axis(id,kind,domain,default,mut):return {'id':id,'label':id,'value_type':kind,'domain':domain,'default':default,'ownership':'AUTHORIAL','mutability':mut,'continuity':'DISCRETE','authority_effect':'NONE'}
    c['axes']=[axis('VARIANT','ENUM',{'values':['BASELINE','CANDIDATE']},'BASELINE','INSTANCE'),axis('CORRESPONDS','BOOLEAN',{},True,'INSTANCE'),axis('PINNED','BOOLEAN',{},True,'FROZEN'),axis('LOCAL_ONLY','BOOLEAN',{},True,'FROZEN')]
    c['constraints']=[{'id':'KEEP_'+k,'kind':'INVARIANT','severity':'HARD','operator':'EQUALS','terms':{'axis':k,'value':True},'explanation':'Bounded observed eligibility; no universal theorem or grant.','refusal_code':'REFUSE_'+k} for k in ('CORRESPONDS','PINNED','LOCAL_ONLY')]
    c['objectives']=[{'metric_id':'STEPS' if policy=='WORK' else 'BYTES','direction':'MINIMIZE','priority':2,'measurement':'Observed VM steps' if policy=='WORK' else 'Measured UCLN projection bytes','scope':'HOST'},{'metric_id':'BASELINE_TIE','direction':'MINIMIZE','priority':1,'measurement':'Retain baseline on equal measured objective','scope':'PORTABLE'}]
    c['capabilities']=['VALIDATE','SELECT','PROJECT','TRACE'];c['selection']={'default_policy':'OBJECTIVE_PRIORITY','seed_required_for_non_unique':False};c['lowering']['targets']=[{'target_id':'HLIR_NATIVE','adapter_version':'0.11.0a1','required_capabilities':[],'preservation_criteria':['EXPECTED_RESULT','BASELINE_SUCCESS','RESOURCE_CEILING'],'known_losses':['GENERAL_EQUIVALENCE_HELD','HOST_ADAPTER_REQUIRED'],'fallbacks':[]}]
    return validate_contract(c)

def compose(c,base,invoke):
    """invoke(component, stage, bytes) -> stdout bytes. The caller records each call.
    Original CGRE runtime, UCM source/selection and MCRM check every boundary.
    """
    from ucm.native_core import lower_native_program,execute_native_reference
    from uclop.canonical import Refusal,canonical_bytes
    from mosaic_cgre.runtime import execute,rewrite
    from mosaic_cgre.model import canonical as graph_canonical
    from ugk.orchestration.canonical import canonical_json,commitment
    c=validate_case(c);original=build_program(c);req,types=graph_request(original)
    ref_occ=execute(req)
    def native_rewriter(g,ins,match):
        wire,binding=pack_graph(g,ins,match);raw=invoke('graph','MATCHED_REWRITE',wire);res=decode_graph(raw,binding);need(res['status']=='APPLIED','SS3_NATIVE_GRAPH');expected,fresh=rewrite(g,ins,match);need(res=={'status':'APPLIED','graph':expected,'fresh':fresh},'SS3_GRAPH_CORRESPONDENCE');return res['graph'],res['fresh']
    occurrence=execute(req,rewriter=native_rewriter);need(occurrence==ref_occ and len(occurrence['events'])==1 and occurrence['events'][0]['standing']=='APPLIED','SS3_OCCURRENCE')
    graph_bytes=invoke('canonical','CGRE_OCCURRENCE_CANONICAL',pack_canonical(occurrence,'CGRE'));need(graph_bytes==graph_canonical(occurrence),'SS3_CGRE_CANONICAL');need(invoke('sha256','CGRE_OCCURRENCE_HASH',graph_bytes).hex()==digest(graph_bytes),'SS3_CGRE_HASH')
    candidate=graph_to_program(occurrence['final']['graph'],types,c)
    observations=[]
    for label,p in [('BASELINE',original),('CANDIDATE',candidate)]:
        body={k:v for k,v in p.items() if k!='program_root'};b=invoke('canonical',label+'_SOURCE_CANONICAL',pack_canonical(body,'UCL_OP'));need(b==canonical_bytes(body),'SS3_SOURCE_CANONICAL');h=invoke('sha256',label+'_SOURCE_ROOT',b).hex();need(h==p['program_root'],'SS3_SOURCE_ROOT');projection=invoke('ucl_lower',label+'_LOWER',pack_ucl(p));need(projection==lower_native_program(p),'SS3_LOWER');h=invoke('sha256',label+'_PROJECTION_HASH',projection).hex();need(h==digest(projection),'SS3_PROJECTION_HASH');r=invoke('ucl_native_i64',label+'_EXECUTE',pack_projection(projection,h));v=decode_result(r,h);v.pop('authority_effect',None)
        # Projection does not carry expected result. Preserve observed value before
        # mapping the caller-level expectation failure, not a fake VM refusal.
        act=copy.deepcopy(v)
        if v['status']=='PASS' and v['result_i64']!=p['expected_result_i64']:act={'status':'REFUSED','reason':'NATIVE_EXPECTED_RESULT_MISMATCH'}
        try:exp=execute_native_reference(p)
        except Refusal as e:exp={'status':'REFUSED','reason':e.code}
        need(act==exp,'SS3_VM_CORRESPONDENCE');m=actual_stdout(exp,text(act),0,'NATIVE_VM_TYPED_OUTCOME_SERIALIZED_BY_RECEIVER');need(m['verdict']['mcrm']=='behavior_match','SS3_MCRM')
        observations.append({'variant':label,'program':p,'projection_sha256':h,'projection_bytes':len(projection),'observed_wire_outcome':v,'checked_outcome':act,'reference':exp,'mcrm':m})
    first=observations[0]['checked_outcome'];contract=make_rsc(base,original,c['policy']);rows=[]
    for i,r in enumerate(observations):
        v=r['checked_outcome'];ok=first['status']=='PASS' and v['status']=='PASS' and v['result_i64']==first['result_i64']==c['expected'];metrics={'STEPS' if c['policy']=='WORK' else 'BYTES':v.get('steps',1000001) if c['policy']=='WORK' else r['projection_bytes'],'BASELINE_TIE':i};rows.append({'configuration':{'VARIANT':r['variant'],'CORRESPONDS':ok,'PINNED':True,'LOCAL_ONLY':True},'metrics':metrics})
    b=invoke('rsc','SELECT',pack_rsc(contract,rows));selected=decode_rsc(b,contract,rows);ex,upstream,proj=expected_rsc(contract,rows);need(selected==ex,'SS3_RSC_DIVERGENCE');t=projected_tessera(contract,selected);need(t==proj,'SS3_TESSERA');b=invoke('canonical','TESSERA_CANONICAL',pack_canonical(t,'UCL_OP'));need(b==canonical_bytes(t),'SS3_TESSERA_CANONICAL');need(invoke('sha256','TESSERA_HASH',b).hex()==digest(b),'SS3_TESSERA_HASH')
    i=selected['selected_index'];publication=None
    if i is not None:
        need(rows[i]['configuration']['CORRESPONDS'],'SS3_INADMISSIBLE_SELECTION');v=observations[i];publication={'case':c['id'],'source_root':original['program_root'],'selected_program_root':v['program']['program_root'],'projection_sha256':v['projection_sha256'],'result_i64':v['checked_outcome']['result_i64'],'steps':v['checked_outcome']['steps'],'occurrence_root':occurrence['occurrence_root'],'tessera_root':t['root'],'authority_effect':'NONE','standing':'INFORMATION_ONLY'}
        b=invoke('canonical','PUBLICATION_CANONICAL',pack_canonical(publication,'UGK_ORCHESTRATION'));need(b==canonical_json(publication),'SS3_PUBLICATION_CANONICAL');pre=b'mcct.ss3.fixture.publication.v1\0'+b;publication={'body':publication,'commitment':invoke('sha256','PUBLICATION_COMMITMENT',pre).hex()};need(publication['commitment']==commitment('mcct.ss3.fixture.publication.v1',publication['body']),'SS3_PUBLICATION_COMMITMENT')
    return {'case':c,'occurrence':occurrence,'observations':observations,'rsc_contract':contract,'rsc_rows':rows,'selection':selected,'upstream_selection':upstream,'tessera_projection':t,'staged_publication':publication,**STANDING}
