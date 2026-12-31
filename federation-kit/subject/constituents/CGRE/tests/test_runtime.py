import copy,json,unittest
from pathlib import Path
from mosaic_cgre.model import compile_model,digest,shape,Refusal
from mosaic_cgre.runtime import lower,inspect,match,search,topology,evaluate,execute,explain,Held
from mosaic_cgre.verification import replay,verify_numeric,propose,evidence
from test_contracts import cli
ROOT=Path(__file__).resolve().parents[1]
def model(name='reflection'):
    m=json.loads((ROOT/'examples'/f'{name}.model.json').read_text());m['authority_mode']='STANDALONE_CANDIDATE';return m
def subject(m=None,guards=None):
    e=lower({'projection':compile_model(model() if m is None else m),'guards':guards or {}})
    return {'executable':e,'expected_root':e['executable_root']}
def plan_req(s,goal):
    p=search(dict(s,goal_type=goal),True);assert p['standing']=='GOAL_FOUND',p['standing'];return dict(s,plan=p['plan'],actions=p['actions'])
def explicit(s,goal,actions):
    return dict(s,plan={'schema':'mosaic.cgre.planning-ir.v0.1','model_root':s['executable']['projection']['model_root'],'goal_type':goal,'candidate_rules':[a['rule'] for a in actions],'status':'PROPOSED','authority_effect':'NONE'},actions=actions)
def pins(req,o):
    return {'request':req,'occurrence':o,'expected_root':req['expected_root'],'expected_request_root':digest(req),'expected_head':o['head'],'expected_occurrence_root':o['occurrence_root']}
def guards(bits=8,budget=8,sign=1,strategy='interval'):
    return {'adapt':{'expression':'near_zero','request':{'kind':'sign','strategy':strategy,'bits':bits,'budget':budget},'sign':sign}}
class Runtime(unittest.TestCase):
    def test_b01_lower(self):
        s=subject();e=s['executable'];shape('executable-ir',e);self.assertEqual(e['instructions']['adapt']['delete'],['x']);self.assertEqual(e['instructions']['adapt']['allocate'],[['y','B']]);self.assertEqual(e,subject()['executable'])
    def test_b02_receiver_held(self):
        m=model();m['authority_mode']='UCM_UNBOUND';s=subject(m);self.assertEqual(s['executable']['standing'],'HELD_RECEIVER_BINDING')
        with self.assertRaisesRegex(Held,'RECEIVER_UNBOUND'):inspect(s)
    def test_b03_pins(self):
        s=subject();s['expected_root']='a'*64
        with self.assertRaisesRegex(Refusal,'EXECUTABLE_PIN'):inspect(s)
    def test_b04_lower_correspondence(self):
        s=subject();s['executable']['instructions']['adapt']['allocate']=[['y','D']]
        with self.assertRaisesRegex(Refusal,'EXECUTABLE_CORRESPONDENCE'):inspect(s)
    def test_b05_graph_execution(self):
        s=subject();q=plan_req(s,'C');o=execute(q);shape('occurrence',o);self.assertEqual(o['termination'],'GOAL_REACHED');self.assertEqual([a['rule'] for a in q['actions']],['adapt','back','finish']);self.assertEqual(o['final']['graph']['nodes'],{'n0':'C'});self.assertEqual(len(o['events']),3);self.assertEqual(replay(pins(q,o))['events'],3)
    def test_b06_reflection_ceiling(self):
        q=plan_req(subject(),'C');q['actions'].append({'rule':'unlock','match':{'x':'n0'}});q['plan']['candidate_rules'].append('unlock');o=execute(q);self.assertEqual(o['termination'],'EDIT_EXCEEDS_CEILING');self.assertEqual(o['events'][-1]['before'],o['events'][-1]['after']);self.assertEqual(o['events'][-1]['fresh'],{});self.assertEqual(replay(pins(q,o))['events'],4)
    def test_b07_counter_oracle(self):
        s=subject(model('counter'));q=plan_req(s,'pc:halt');o=execute(q);n=list(o['final']['graph']['nodes'].values());self.assertEqual((n.count('cell:A'),n.count('cell:B'),len(o['events'])),(0,11,13));self.assertEqual(replay(pins(q,o))['termination'],'GOAL_REACHED')
    def test_b08_inactive(self):
        q=explicit(subject(),'C',[{'rule':'finish','match':{'x':'start'}}]);o=execute(q);self.assertEqual(o['termination'],'INACTIVE_RULE');self.assertEqual(o['initial_root'],o['final_root']);replay(pins(q,o))
    def test_b09_dangling(self):
        m=model();m['relations']={'link':[['A','A']]};m['initial']['nodes']['other']='A';m['initial']['edges']=[['start','link','other']];q=explicit(subject(m),'B',[{'rule':'adapt','match':{'x':'start'}}]);o=execute(q);self.assertEqual(o['termination'],'DELETE_DANGLING');self.assertEqual(o['initial_root'],o['final_root']);replay(pins(q,o))
    def test_b10_bad_match(self):
        q=explicit(subject(),'B',[{'rule':'adapt','match':{'x':'missing'}}]);o=execute(q);self.assertEqual(o['termination'],'MATCH_TYPE');replay(pins(q,o))
    def test_b11_post_invariant(self):
        m=model('counter');m['rules']['loop|dec+']['rhs']['nodes']['orphan']='cell:A';q=explicit(subject(m),'pc:add1',[{'rule':'loop|dec+','match':{'p':'pc','r':'rootA','t':'A3','u':'A2'}}]);o=execute(q);self.assertEqual(o['termination'],'COUNTER_ORPHAN');self.assertEqual(o['initial_root'],o['final_root']);replay(pins(q,o))
    def test_b12_plan_mismatch(self):
        q=plan_req(subject(),'C');q['actions'].pop()
        with self.assertRaisesRegex(Refusal,'PLAN_ACTIONS_MISMATCH'):execute(q)
    def test_b13_step_cutoff(self):
        m=model();m['limits']['steps']=1;p=search(dict(subject(m),goal_type='D'),True);self.assertEqual(p['standing'],'INCOMPLETE');self.assertIn('STEP_BUDGET',p['cutoffs'])
    def test_b14_state_cutoff(self):
        m=model();m['limits']['states']=1;p=search(dict(subject(m),goal_type='C'),True);self.assertFalse(p['complete']);self.assertIn('STATE_BUDGET',p['cutoffs'])
    def test_b15_match_cutoff(self):
        m=model();m['limits']['match_candidates']=1;s=subject(m);p=search(dict(s,goal_type='C'),True);self.assertFalse(p['complete']);self.assertEqual(p['match_work'],1);q=explicit(s,'B',[{'rule':'adapt','match':{'x':'start'}}]);o=execute(q);self.assertEqual(o['termination'],'MATCH_BUDGET');self.assertEqual(o['events'],[]);replay(pins(q,o))
    def test_b16_zero_step(self):
        m=model();m['limits']['steps']=0;q=plan_req(subject(m),'A');o=execute(q);self.assertEqual(o['termination'],'GOAL_REACHED');self.assertEqual(o['head'],'0'*64);replay(pins(q,o))
    def test_b17_topology(self):
        t=topology(dict(subject(),goal_type='D'));shape('topology-result',t);self.assertTrue(t['complete']);self.assertEqual(t['standing'],'NO_PATH_IN_DECLARED_GRAPH');self.assertEqual(len(t['states']),4);self.assertEqual(t['minimal_open_sets'],[[0,1,2,3],[1,2,3],[2,3],[3]]);self.assertEqual(t['held_candidates'],{'EDIT_EXCEEDS_CEILING':1})
    def test_b18_exact(self):
        s=subject();q={'kind':'exact','strategy':'field','bits':8,'budget':8};r=evaluate(dict(s,expression='sqrt2',request=q));shape('numeric-result',r);self.assertEqual(r['numeric_receipt']['result']['pair'],['0','1']);v=verify_numeric(dict(s,expression='sqrt2',request=q,receipt=r['numeric_receipt'],expected_receipt_root=r['numeric_receipt']['receipt']));self.assertEqual(v['standing'],'EXACT')
    def test_b19_guard_budget(self):
        s=subject(guards=guards());t=topology(dict(s,goal_type='C'));self.assertEqual(len(t['states']),1);self.assertEqual(t['held_candidates'],{'GUARD_UNRESOLVED':1});q=explicit(s,'B',[{'rule':'adapt','match':{'x':'start'}}]);o=execute(q);self.assertEqual(o['termination'],'GUARD_UNRESOLVED');self.assertEqual(o['initial_root'],o['final_root']);replay(pins(q,o))
    def test_b20_guard_refinement(self):
        q=plan_req(subject(guards=guards(8,128)),'C');o=execute(q);self.assertEqual(o['guard_records']['adapt']['result']['sign'],1);self.assertEqual(o['termination'],'GOAL_REACHED');replay(pins(q,o))
    def test_b21_guard_excluded(self):
        q=explicit(subject(guards=guards(8,8,-1,'field')),'B',[{'rule':'adapt','match':{'x':'start'}}]);o=execute(q);self.assertEqual(o['termination'],'GUARD_EXCLUDED');replay(pins(q,o))
    def test_b22_guard_policy(self):
        with self.assertRaisesRegex(Refusal,'GUARD_STRATEGY'):subject(guards=guards(strategy='binary64'))
    def test_b23_precision_limit(self):
        m=model();m['limits']['precision_bits']=8
        with self.assertRaisesRegex(Refusal,'PRECISION_LIMIT'):evaluate(dict(subject(m),expression='sqrt2',request={'kind':'sign','strategy':'interval','bits':8,'budget':16}))
    def test_b24_diagnostic(self):
        r=evaluate(dict(subject(),expression='sqrt2',request={'kind':'diagnostic','strategy':'binary64','bits':8,'budget':8}));self.assertEqual(r['numeric_receipt']['result']['standing'],'DIAGNOSTIC_ONLY')
    def test_b25_physical_hold(self):
        r=evaluate(dict(subject(),expression='sqrt2',request={'kind':'physical','strategy':'physical','bits':8,'budget':8}));self.assertEqual(r['numeric_receipt']['result']['reason'],'NO_PHYSICAL_EVIDENCE')
    def test_b26_replay_correspondence(self):
        q=plan_req(subject(),'C');o=execute(q);p=pins(q,o);p['expected_request_root']='a'*64
        with self.assertRaisesRegex(Refusal,'REPLAY_EXTERNAL_PINS'):replay(p)
    def test_b27_proposal(self):
        q=plan_req(subject(),'C');o=execute(q);p=propose({'verified':pins(q,o),'proposed_ceiling':sorted(q['executable']['instructions'])});shape('revision-proposal',p);self.assertEqual(p['standing'],'HELD_EXTERNAL_APPROVAL');self.assertEqual(p['parent_state'],o['final_root']);self.assertEqual(o['final']['epoch'],0)
    def test_b28_evidence(self):
        q=plan_req(subject(),'C');o=execute(q);v=evidence(pins(q,o));shape('evidence-ir',v);self.assertEqual(v['output_root'],o['occurrence_root']);self.assertEqual(v['record_root'],digest({k:x for k,x in v.items() if k!='record_root'}))
    def test_b29_match_inspect_explain(self):
        s=subject();a=inspect(s);shape('inspect-result',a);self.assertEqual(a['state']['graph']['nodes'],{'start':'A'});x=match(s);shape('match-result',x);self.assertEqual(len(x['matches']),1);r=explain(dict(s,action=x['matches'][0]['action']));shape('explain-result',r);self.assertEqual(r['standing'],'PREVIEW_ONLY');self.assertEqual(inspect(s),a)
    def test_b30_cli_pipeline(self):
        c,p=cli('compile','--input','-',input=json.dumps(model()));self.assertEqual(c,0);c,e=cli('lower','--input','-',input=json.dumps({'projection':p['result'],'guards':{}}));self.assertEqual(c,0);s={'executable':e['result'],'expected_root':e['result']['executable_root']};c,p=cli('plan','--input','-',input=json.dumps(dict(s,goal_type='C')));self.assertEqual(c,0);q=dict(s,plan=p['result']['plan'],actions=p['result']['actions']);c,o=cli('execute','--input','-',input=json.dumps(q));self.assertEqual(c,0);c,v=cli('verify','--input','-',input=json.dumps(pins(q,o['result'])));self.assertEqual(c,0);self.assertEqual(v['result']['events'],3)
    def test_b31_host_limit(self):
        m=model();m['limits']['states']=513
        with self.assertRaisesRegex(Held,'HOST_PROFILE_LIMIT'):subject(m)
    def test_b32_terminal(self):
        m=model('counter');m['initial']['nodes']['pc']='pc:halt';t=topology(dict(subject(m),goal_type='pc:halt'));self.assertTrue(t['complete']);self.assertEqual(t['edges'],[])
    def test_b33_renaming(self):
        m=model();a=plan_req(subject(m),'C');m['initial']['nodes']={'renamed':'A'};b=plan_req(subject(m),'C');self.assertEqual(a['plan']['candidate_rules'],b['plan']['candidate_rules']);self.assertEqual(list(execute(a)['final']['graph']['nodes'].values()),list(execute(b)['final']['graph']['nodes'].values()))
    def test_b34_model_immutability(self):
        q=plan_req(subject(),'C');b=copy.deepcopy(q);o=execute(q);self.assertEqual(q,b);self.assertEqual(o,execute(q))
if __name__=='__main__':unittest.main()
