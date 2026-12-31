"""Exact whole-DAG structural rewrite receiver. CGRE receives explicit finite rule catalogue.
Type bindings carry node fields and order; relation edges carry arguments and return.
This is a standalone candidate, not admitted UCM CEIR and not generic e-graph matching.
"""
from mcct.model import root,validate

def projection(g,namespace):
    validate(g);tag='g'+root(g);names={n['id']:(f'input{i}' if n['op']=='input' else f'{namespace}n{i}') for i,n in enumerate(g['nodes'])};head=namespace+'head';ns={head:tag};bindings={tag:{'schema':g['schema'],'width':g['width'],'inputs':g['inputs'],'effects':g['effects'],'output':g['output'],'root':root(g)}};edges=[]
    for i,n in enumerate(g['nodes']):
        k=names[n['id']];typ=('i'+root({'width':g['width'],'signature':g['inputs'],'ordinal':i,'node':n})) if n['op']=='input' else tag+'.n'+str(i);ns[k]=typ;bindings[typ]={'ordinal':i,'node':n};edges.append([head,'member',k]);
        for j,arg in enumerate(n.get('args',[])):edges.append([k,'arg'+str(j),names[arg]])
        if n['id']==g['output']:edges.append([head,'return',k])
    return {'nodes':ns,'edges':sorted(edges)},bindings

def recover(actual,bindings):
    hs=[k for k,t in actual['nodes'].items() if 'root' in bindings[t]];assert len(hs)==1
    meta=bindings[actual['nodes'][hs[0]]];entries=sorted((bindings[t] for k,t in actual['nodes'].items() if k!=hs[0]),key=lambda x:x['ordinal']);g={k:v for k,v in meta.items() if k!='root'};g['nodes']=[e['node'] for e in entries];validate(g);assert root(g)==meta['root'];expected,_=projection(g,'k');
    # Node names are runtime occurrence identity. Compare all typed edges and multiplicities.
    def normalized(x):return (sorted(x['nodes'].values()),sorted([x['nodes'][a],r,x['nodes'][b]] for a,r,b in x['edges']))
    assert normalized(expected)==normalized(actual);return g

def model(name,p):
    bindings={};types=set();rel={};rules={}
    for g in p['graphs']:
        a,b=projection(g,'n');bindings.update(b);types.update(a['nodes'].values());assert recover(a,bindings)==g
        for s,r,t in a['edges']:rel.setdefault(r,set()).add((a['nodes'][s],a['nodes'][t]))
    for e in p['edges']:
        a,_=projection(p['graphs'][e['source']],'l');b,_=projection(p['graphs'][e['target']],'r');rules[e['id']]={'lhs':a,'rhs':b}
    initial,_=projection(p['graphs'][0],'n')
    m={'schema':'mosaic.cgre.semantic-ir.v0.1','model_id':name,'model_version':'0.1','authority_mode':'STANDALONE_CANDIDATE','profile':'graph','initial':initial,'types':sorted(types),'relations':{k:[list(x) for x in sorted(v)] for k,v in rel.items()},'rules':rules,'active':sorted(rules),'ceiling':sorted(rules),'edits':{},'expressions':{},'initial_epoch':0,'pc_labels':[],'halt_labels':[],'invariants':['ACTIVE_SUBSET_CEILING','ATOMIC_REWRITE','TYPED_GRAPH'],'evidence_policy':{'approval_mode':'EXTERNAL_ONLY','external_effects':False,'numeric_standings':['EXACT','ENCLOSURE','DIAGNOSTIC_ONLY','HELD'],'transition_receipts':True},'observation':{'identity':'EXACT_LABELS','topology':'REACHABILITY_UPPER_SETS'},'limits':{'match_candidates':90000,'precision_bits':128,'states':32,'steps':5}}
    assert len(types)<=128 and len(rules)<=16;return m,bindings
