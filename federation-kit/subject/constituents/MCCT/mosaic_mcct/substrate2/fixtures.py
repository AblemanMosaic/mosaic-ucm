"""Ordinary deterministic transfer cases; not an adversarial campaign."""
import random,copy,zipfile,json
from mcct_common import ROOT,read,sha,need
from .api import I64_MIN,I64_MAX

def canonical_values():
    vals=[None,True,False,0,1,-1,I64_MIN,I64_MAX,[],{},'', '"\\/\b\t\n\f\r', ''.join(chr(i) for i in range(128)), 'café — λ 😀', {'é':1,'e\u0301':2,'😀':3,'a':4,'\x00':5,'\u007f':6,'\u0080':7,'\u0800':8,'\U0010ffff':9}, {'z':[None,False,True,{'γ':-2,'a':I64_MIN}],'a':{}}]
    vals.extend([{'k'+str(i):i} for i in range(8)])
    vals.append({f'k{i:03}':i for i in reversed(range(128))})
    nested=0
    for _ in range(60):nested=[nested]
    vals.append(nested)
    rng=random.Random(100021)
    for i in range(40):
        keys=['z','a','λ','é','😀','k'+str(i)];rng.shuffle(keys);vals.append({k:[rng.randint(I64_MIN,I64_MAX),rng.choice(vals[10:15]),bool(rng.randrange(2))] for k in keys})
    for i,v in enumerate(vals):yield f'value-{i:03}',v

def rsc_contract(base,policy,seed_required=False,seed=None):
    from ucm.realization import validate_contract
    c=copy.deepcopy(base);c.pop('root',None);c['contract_id']='MCCT.SS2.PREDICATES';c['contract_version']='0.10.0a1'
    def a(id,kind,dom,default,mut='INSTANCE'):
        return {'id':id,'label':id,'value_type':kind,'domain':dom,'default':default,'ownership':'AUTHORIAL','mutability':mut,'continuity':'DISCRETE','authority_effect':'NONE'}
    c['axes']=[a('MODE','ENUM',{'values':['BASE','FAST','COMPACT','OTHER']},'BASE'),a('FLAG','BOOLEAN',{},False,'FROZEN'),a('COUNT','INTEGER',{'minimum':-10,'maximum':10,'exclusive_minimum':True,'exclusive_maximum':True,'step':2},0)]
    def r(op,t,sev='HARD'):
        return {'id':'TEST_'+op,'kind':'INVARIANT','severity':sev,'operator':op,'terms':t,'explanation':'Bounded configuration fixture, not a semantic theorem.','refusal_code':'REFUSE_'+op}
    c['constraints']=[r('EQUALS',{'axis':'FLAG','value':False},'ADVISORY'),r('NOT_EQUALS',{'axis':'MODE','value':'COMPACT'}),r('IN',{'axis':'MODE','values':['BASE','FAST','COMPACT']}),r('RANGE',{'axis':'COUNT','minimum':-4,'maximum':4}),r('REQUIRES',{'if':{'axis':'MODE','equals':'FAST'},'then':{'axis':'FLAG','equals':True}}),r('FORBIDS_COMBINATION',{'assignments':{'MODE':'BASE','COUNT':2}})]
    c['selection']={'default_policy':policy,'seed_required_for_non_unique':seed_required}
    if seed is not None:c['selection']['seed']=seed
    c['objectives']=[{'metric_id':'SIZE','direction':'MINIMIZE','priority':10,'measurement':'synthetic signed cost fixture','scope':'PORTABLE'},{'metric_id':'GAIN','direction':'MAXIMIZE','priority':10,'measurement':'synthetic signed benefit fixture','scope':'PORTABLE'}] if policy=='OBJECTIVE_PRIORITY' else []
    c['capabilities']=['VALIDATE','SELECT','PROJECT','TRACE'];return validate_contract(c)

def rsc_cases(base):
    modes=['BASE','FAST','COMPACT','OTHER'];configs=[{'MODE':m,'FLAG':f,'COUNT':v} for m in modes for f in (False,True) for v in range(-8,9,2)]
    default={'MODE':'BASE','FLAG':False,'COUNT':0};configs.remove(default);rng=random.Random(100022)
    for policy in ('EXACT_DEFAULTS','LEXICOGRAPHIC_CONFIGURATION_ROOT','OBJECTIVE_PRIORITY'):
        c=rsc_contract(base,policy)
        for i in range(3):
            xs=[default]+configs[24*i:24*(i+1)]
            if policy=='OBJECTIVE_PRIORITY':xs=[{'configuration':x,'metrics':{'SIZE':rng.choice([I64_MIN,-1,0,2,I64_MAX]),'GAIN':rng.choice([I64_MIN,-1,0,2,I64_MAX])}} for x in xs]
            yield f'{policy}-{i}',c,xs
    admissible=[default,{'MODE':'BASE','FLAG':True,'COUNT':0},{'MODE':'FAST','FLAG':True,'COUNT':0},{'MODE':'FAST','FLAG':True,'COUNT':4}]
    tied=[{'configuration':x,'metrics':{'SIZE':5,'GAIN':-1}} for x in admissible]
    for seed in (None,0,1,2,3,17):yield 'tie-'+str(seed),rsc_contract(base,'OBJECTIVE_PRIORITY',True,seed),list(reversed(tied))
    yield 'same-config-distinct-metrics',rsc_contract(base,'OBJECTIVE_PRIORITY'),[{'configuration':default,'metrics':{'SIZE':1,'GAIN':-2}},{'configuration':default,'metrics':{'SIZE':1,'GAIN':5}}]
    yield 'no-admissible',rsc_contract(base,'LEXICOGRAPHIC_CONFIGURATION_ROOT'),[{'MODE':'OTHER','FLAG':False,'COUNT':0},{'MODE':'COMPACT','FLAG':True,'COUNT':0}]
    yield 'default-not-offered',rsc_contract(base,'EXACT_DEFAULTS'),[{'MODE':'FAST','FLAG':True,'COUNT':0}]

def graph_history(path):
    pin=next(x for x in read(ROOT/'spec/history-lock.json') if x['file']=='MCCT-BATCH-E-R001-STAGED-REPLAY.zip');need(sha(path)==pin['sha256'],'SS2_GRAPH_HISTORY_PIN')
    with zipfile.ZipFile(path) as z:
        for n in sorted(z.namelist()):
            if n.endswith('/replay-request.json') and '/models/' in n:
                q=json.loads(z.read(n));yield n,q['request'],q['occurrence']

def graph_cases():
    for i in range(48):
        g={'nodes':{'n0':'A','n2':'B','other':'C','n5':'A'},'edges':[['n0','e','n2'],['n2','keep','other'],['n5','self','n5']]}
        ins={'variables':[['a','A'],['b','B']],'require_edges':[['a','e','b']],'delete':['a'] if i%2==0 else [],'allocate':[['c','A']]+([['d','D']] if i%3==0 else []),'add_edges':[['c','e','b']]+([['c','new','d']] if i%3==0 else [])}
        if i%2:ins['add_edges'].append(['a','e','b'])
        if i%4==0:g['nodes']['n1']='C'
        if i%5==0:g['nodes']['n3']='C'
        if i%2:g['edges'].reverse()
        yield f'fresh-{i:02}',g,ins,{'a':'n0','b':'n2'}
    g={'nodes':{'n0':'A','n1':'A','b':'B'},'edges':[['n0','e','b'],['n1','e','b']]}
    base={'variables':[['a','A'],['b','B']],'require_edges':[['a','e','b']],'delete':['a'],'allocate':[['c','A']],'add_edges':[['c','e','b']]}
    yield 'wrong-type',g,base,{'a':'b','b':'n0'}
    yield 'missing-match-node',g,base,{'a':'missing','b':'b'}
    yield 'duplicate-match',g,base,{'a':'n0','b':'n0'}
    wrong=copy.deepcopy(base);wrong['require_edges']=[['a','absent','b']];yield 'missing-edge',g,wrong,{'a':'n0','b':'b'}
    dangling=copy.deepcopy(base);dangling['require_edges']=[];yield 'dangling',g,dangling,{'a':'n0','b':'b'}
