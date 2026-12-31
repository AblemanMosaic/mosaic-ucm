"""Bounded research screening. No executable recipe or authority grant."""
from __future__ import annotations
import json,hashlib,itertools,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def read(name):return json.loads((ROOT/'data'/name).read_text(encoding='utf-8'))
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def digest(x):return hashlib.sha256(canon(x)).hexdigest()
def need(ok,code):
    if not ok:raise ValueError(code)
FIELDS=read('fields.json')['fields']; CONTRACTS={x['id']:x for x in read('contracts.json')}; DOSSIERS={x['id']:x for x in read('dossiers.json')}
BASES={'DECLARED','DERIVED','OBSERVED','PROVED_IN_MODEL','UNKNOWN','CONFLICTING'}
UNITS={'bytes':{'B':1,'KiB':1024,'MiB':1048576,'GiB':1073741824},'time':{'ns':1,'us':1000,'ms':1000000,'s':1000000000},'count':{'count':1},'rate':{'items/s':1},'energy':{'J':1}}
STATUSES={'TRUE','FALSE','UNKNOWN','CONFLICTING'}
def typed(field,value,unit=None):
    need(field in FIELDS,'UNKNOWN_FIELD'); f=FIELDS[field]; k=f['kind']
    if k=='boolean':need(type(value) is bool and unit is None,'BOOLEAN_REQUIRED')
    elif k=='string':need(type(value) is str and bool(value) and unit is None,'STRING_REQUIRED')
    elif k=='enum':need(type(value) is str and value in f['values'] and unit is None,'ENUM_REQUIRED')
    elif k=='quantity':
        need(type(value) is int and value>=0,'NONNEGATIVE_INTEGER_QUANTITY_REQUIRED'); table=UNITS[f['unit_dimension']];need(unit in table,'UNIT_MISMATCH');value*=table[unit];need(value>=f.get('minimum',0),'QUANTITY_MINIMUM')
    else:raise ValueError('FIELD_KIND_UNSUPPORTED')
    return value

def normalize(ctx):
    need(type(ctx) is dict and set(ctx)=={'id','subject_root','facts'},'CONTEXT_SCHEMA')
    need(type(ctx['id']) is str and bool(ctx['id']) and type(ctx['subject_root']) is str and re.fullmatch('[0-9a-f]{64}',ctx['subject_root']) is not None,'CONTEXT_ID')
    need(type(ctx['facts']) is list and len(ctx['facts'])<=10000,'FACT_ROSTER')
    groups={}; ids=set()
    for a in ctx['facts']:
        need(type(a) is dict and set(a)=={'id','scope','field','basis','value','unit','evidence_refs'},'FACT_SCHEMA')
        need(type(a['id']) is str and bool(a['id']) and a['id'] not in ids,'FACT_ID');ids.add(a['id'])
        need(type(a['scope']) is str and bool(a['scope']) and a['field'] in FIELDS and a['basis'] in BASES,'FACT_SCOPE_FIELD_BASIS')
        need(type(a['evidence_refs']) is list and all(type(e) is str and e for e in a['evidence_refs']) and bool(a['evidence_refs']),'FACT_PROVENANCE')
        if a['basis'] in {'UNKNOWN','CONFLICTING'}:need(a['value'] is None and a['unit'] is None,'UNRESOLVED_VALUE');v=None
        else:v=typed(a['field'],a['value'],a['unit'])
        groups.setdefault((a['scope'],a['field']),[]).append((a,v))
    return groups

def resolve(groups,scope,field):
    r=groups.get((scope,field),[]); vals={canon(v):v for a,v in r if a['basis'] not in {'UNKNOWN','CONFLICTING'}}
    state='CONFLICTING' if len(vals)>1 or any(a['basis']=='CONFLICTING' for a,v in r) else 'KNOWN' if vals else 'UNKNOWN'
    return {'state':state,'value':next(iter(vals.values())) if state=='KNOWN' else None,'assertion_ids':sorted(a['id'] for a,v in r),'basis':sorted({a['basis'] for a,v in r})}

def logic(op,states):
    # Conservative conflict is never silently short-circuited; false for conjunction and true for disjunction only when no conflict.
    need(bool(states) and set(states)<=STATUSES,'EMPTY_OR_INVALID_LOGIC')
    if 'CONFLICTING' in states:return 'CONFLICTING'
    if op=='all':return 'FALSE' if 'FALSE' in states else 'UNKNOWN' if 'UNKNOWN' in states else 'TRUE'
    if op=='any':return 'TRUE' if 'TRUE' in states else 'UNKNOWN' if 'UNKNOWN' in states else 'FALSE'
    raise ValueError('LOGIC_OP')

def evaluate(node,groups,scope,depth=0):
    need(depth<=16 and type(node) is dict,'PREDICATE_DEPTH');op=node['op']
    if op in {'all','any'}:
        need(set(node)=={'op','args'} and type(node['args']) is list and 1<=len(node['args'])<=64,'LOGIC_SCHEMA'); children=[evaluate(x,groups,scope,depth+1) for x in node['args']];return {'op':op,'state':logic(op,[x['state'] for x in children]),'children':children}
    if op=='not':
        need(set(node)=={'op','arg'},'NOT_SCHEMA');x=evaluate(node['arg'],groups,scope,depth+1);return {'op':op,'state':{'TRUE':'FALSE','FALSE':'TRUE'}.get(x['state'],x['state']),'children':[x]}
    field=node['field'];need(field in FIELDS,'UNKNOWN_FIELD');a=resolve(groups,scope,field); refs={field:a}
    if op=='eq':
        need(set(node)=={'op','field','value'},'EQ_SCHEMA');target=typed(field,node['value']); b={'state':'KNOWN','value':target}
    elif op=='le_field':
        need(set(node)=={'op','field','other'},'LE_SCHEMA');other=node['other'];need(other in FIELDS and FIELDS[field]['kind']==FIELDS[other]['kind']=='quantity' and FIELDS[field]['unit_dimension']==FIELDS[other]['unit_dimension'],'INCOMMENSURABLE_QUANTITIES');b=resolve(groups,scope,other);refs[other]=b
    else:raise ValueError('PREDICATE_OPERATOR')
    states=[a['state'],b['state']]
    s='CONFLICTING' if 'CONFLICTING' in states else 'UNKNOWN' if 'UNKNOWN' in states else ('TRUE' if (a['value']==b['value'] if op=='eq' else a['value']<=b['value']) else 'FALSE')
    return {'op':op,'state':s,'fields':refs,'scope':scope,'expected':node.get('value',node.get('other'))}

def unresolved(tree):
    out=[]
    for field,a in tree.get('fields',{}).items():
        if a['state'] in {'UNKNOWN','CONFLICTING'}:out.append({'scope':tree['scope'],'field':field,'state':a['state'],'assertion_ids':a['assertion_ids']})
    for c in tree.get('children',[]):out+=unresolved(c)
    return out

def seal(body):return {**body,'root':digest(body)}
def screen(id,ctx,scope='whole'):
    need(id in CONTRACTS,'UNKNOWN_DOSSIER'); c=CONTRACTS[id]; groups=normalize(ctx)
    checks=[{**{k:v for k,v in g.items() if k!='predicate'},'evaluation':evaluate(g['predicate'],groups,scope)} for g in c['condition_groups']];state=logic('all',[g['evaluation']['state'] for g in checks])
    qs=[q for g in checks for q in unresolved(g['evaluation'])];qs=list({canon(q):q for q in qs}.values())
    return seal({'dossier':id,'contract_root':digest(c),'context_root':digest(ctx),'scope':scope,'truth':state,'disposition':{'TRUE':'DECLARATIONS_CONSISTENT_OPEN_OBLIGATIONS','FALSE':'SCREEN_EXCLUDED_FOR_DECLARED_CONTEXT','UNKNOWN':'HELD_MISSING_INFORMATION','CONFLICTING':'HELD_CONFLICT'}[state],'checks':checks,'next_questions':qs,'S_obligations':c['obligations'],'CM1_admission':'NOT_ESTABLISHED','CM2_hypotheses':c['anti_hypotheses'],'IC':None,'IR':None,'execution_authorized':False})

RECIPES={r['id']:r for r in read('recipes.json')} if (ROOT/'data/recipes.json').exists() else {}
PORT_FIELDS={'schema','meaning','order','equality','ownership'}
def check_port(p):
    need(type(p) is dict and set(p)==PORT_FIELDS and all(type(v) is str and v for v in p.values()),'PORT_SCHEMA')
    for field,key in [('order','value.order'),('equality','value.equality'),('ownership','value.ownership')]:typed(key,p[field])
    return p

def compose(recipe_id,ctx):
    need(recipe_id in RECIPES,'UNKNOWN_RECIPE');return compose_record(RECIPES[recipe_id],ctx)

def compose_record(r,ctx):
    # Bounded linear proposal; not an arbitrary executable program. Validate exact port type, order and scope.
    recipe_id=r['id'];normalize(ctx);stages=r['stages'];need(type(stages) is list and 1<=len(stages)<=16,'STAGE_ROSTER');check_port(r['input']);check_port(r['output']);seen={}; checks=[]; obligations={}; all_states=[];last='SOURCE'
    for st in stages:
        sid=st['id'];need(type(sid) is str and bool(sid) and sid!='SOURCE' and sid not in seen,'STAGE_ID'); prev=st['input_from'];need(prev==last,'LINEAR_DEPENDENCY_REQUIRED');provided=r['input'] if prev=='SOURCE' else seen.get(prev);check_port(st['input']);check_port(st['output']);last=sid
        # strict ordered DAG subset: dependency must already exist and match all port dimensions exactly.
        need(provided is not None,'DEPENDENCY_ORDER'); required=st['input']; differences=[k for k in sorted(set(provided)|set(required)) if provided.get(k)!=required.get(k)]; interface='TRUE' if not differences else 'FALSE';all_states.append(interface)
        s=screen(st['motif'],ctx,sid);all_states.append(s['truth']); seen[sid]=st['output'];
        for o in s['S_obligations']:
            # Preserve occurrence-specific obligations; never deduplicate solely by semantic label.
            oid=f"{sid}/{o['id']}";obligations[oid]={'id':oid,'origin':o['id'],'text':o['text'],'carriage':'PRESERVED','claim_scope':'ARTIFACT_ONLY','runtime_carriage':'GAP','discharge':'OPEN_REQUIRED','downstream_mechanism':st['witness'],'evidence':None}
        checks.append({'stage':sid,'input_from':prev,'interface':interface,'differences':differences,'screen':s,'output_contract':st['output']})
    need(r['output_from']==last,'FINAL_STAGE_REQUIRED');final=seen[r['output_from']]; diffs=[k for k in sorted(set(final)|set(r['output'])) if final.get(k)!=r['output'].get(k)];all_states.append('FALSE' if diffs else 'TRUE')
    for o in r['S']:
        need(o['id'] not in obligations,'OBLIGATION_DUPLICATE');obligations[o['id']]={**o,'carriage':'PRESERVED','claim_scope':'ARTIFACT_ONLY','runtime_carriage':'GAP','discharge':'OPEN_REQUIRED','evidence':None}
    state=logic('all',all_states)
    return seal({'recipe':recipe_id,'recipe_root':digest(r),'context_root':digest(ctx),'truth':state,'disposition':{'TRUE':'COMPOSITION_PROPOSAL_READY_FOR_REVIEW','FALSE':'COMPOSITION_EXCLUDED','UNKNOWN':'HELD_MISSING_INFORMATION','CONFLICTING':'HELD_CONFLICT'}[state],'checks':checks,'final_port_differences':diffs,'obligation_handoffs':list(obligations.values()),'open_obligations':len(obligations),'remainder':['Unverified actual target implementation','No native semantic admission','No verified witness discharge','No effect grant'],'CM1_admission':'NOT_ESTABLISHED','IC':None,'IR':None,'execution_authorized':False,'execution_species':'CEIR','umbrella':'PEIR'})

def antipattern(id,context_id):
    row=next((x for x in read('antipatterns.json') if x['id']==id),None);need(row is not None,'UNKNOWN_ANTIPATTERN');return {**row,'comparison_applicability':'HISTORICAL_LOCATOR_MATCH_ONLY_NOT_CURRENT_CONTEXT_BINDING' if context_id==row['context_id'] else 'HYPOTHESIS_ONLY_CONTEXT_NOT_BOUND','CM1_effect':'NONE','execution_authorized':False}

def total_cost(setup_ns,per_use_ns,repetitions):
    need(all(type(v) is int and v>=0 for v in (setup_ns,per_use_ns,repetitions)) and repetitions>0,'COST_INPUT');return setup_ns+per_use_ns*repetitions

def pareto(rows):
    """Equal service only; no missing values or cross-context costs. Returns non-dominated ids."""
    need(type(rows) is list and bool(rows),'EMPTY_COST_ROWS'); anchor=rows[0]; axes={'total_ns','peak_bytes'}
    for x in rows:
        need(type(x) is dict and set(x)=={'id','context_root','service_root','basis','metrics'},'COST_ROW_SCHEMA');need(type(x['id']) is str and bool(x['id']) and all(type(x[k]) is str and re.fullmatch('[0-9a-f]{64}',x[k]) for k in ('context_root','service_root')),'COST_IDENTITY');need(all(x[k]==anchor[k] for k in ('context_root','service_root','basis')),'COST_CONTEXT_OR_SERVICE_MISMATCH');need(set(x['metrics'])==axes and all(type(v) is int and v>=0 for v in x['metrics'].values()),'COST_METRICS');need(x['basis']=='SYNTHETIC_MODEL','COST_BASIS_UNSUPPORTED')
    need(len({x['id'] for x in rows})==len(rows),'DUPLICATE_COST_ROW')
    return sorted(x['id'] for x in rows if not any(all(y['metrics'][a]<=x['metrics'][a] for a in axes) and any(y['metrics'][a]<x['metrics'][a] for a in axes) for y in rows if y is not x))

def relation_screen(id,ctx,scope='whole'):
    row=next((r for r in read('relation-contracts.json') if r['id']==id),None);need(row is not None,'UNKNOWN_RELATION');groups=normalize(ctx)
    ev=evaluate(row['guard'],groups,scope) if row['guard'] is not None else None
    return seal({'relation':id,'relation_root':digest(row),'context_root':digest(ctx),'evaluation':ev,'disposition':'INVESTIGATION_CANDIDATE_ONLY' if ev and ev['state']=='TRUE' else 'NO_GUARD_HISTORICAL_ONLY' if ev is None else 'UNRESOLVED_OR_EXCLUDED_INVESTIGATION','from_obligations':CONTRACTS[row['from_id']]['obligations'],'to_obligations':CONTRACTS[row['to_id']]['obligations'],'next_questions':unresolved(ev) if ev else [],'joint_experiment_required':True,'automatic_composition':False,'CM1_effect':'NONE','execution_authorized':False})
