"""F pure continuation court. No private runtime dependency required."""
import copy,unittest,json
from mosaic_cgre.checkpoint import prepare,check,resume,MAX_CHECKPOINT_BYTES
from mosaic_cgre.model import canonical,digest,shape,Refusal
from mosaic_cgre.runtime import execute
from mosaic_cgre.verification import replay
from test_runtime import model,subject,plan_req,explicit,pins,guards
from test_contracts import cli

def fixture(s=None):
    s=s or subject();q=plan_req(s,'B');c=prepare(pins(q,execute(q)));full=plan_req(s,'C');return c,full

def rr(c,full):return {'checkpoint':c,'expected_checkpoint_root':c['checkpoint_root'],'goal_type':full['plan']['goal_type'],'actions':full['actions'][c['steps_used']:]}

class Checkpoint(unittest.TestCase):
    def test_f01_prepare(self):
        c,_=fixture();shape('checkpoint',c);self.assertEqual(c['steps_used'],1);self.assertEqual(c['authority_effect'],'NONE');self.assertEqual(c['current_use'],'NOT_ESTABLISHED');self.assertLessEqual(len(canonical(c)),MAX_CHECKPOINT_BYTES)
    def test_f02_check(self):
        c,_=fixture();r=check({'checkpoint':c,'expected_checkpoint_root':c['checkpoint_root']});self.assertEqual(r['state_root'],c['state_root']);self.assertEqual(r['receipt_head'],c['receipt_head'])
    def test_f03_resume(self):
        c,f=fixture();r=resume(rr(c,f));shape('checkpoint-resume-result',r);self.assertEqual(r['verified']['occurrence'],execute(f));self.assertEqual((r['prefix_events'],r['suffix_events']),(1,2));self.assertEqual(r['verified']['occurrence']['events'][:1],c['verified']['occurrence']['events']);self.assertEqual(r['replay']['termination'],'GOAL_REACHED')
    def test_f04_guard(self):
        c,f=fixture(subject(guards=guards(budget=128)));r=resume(rr(c,f));self.assertEqual(r['verified']['occurrence'],execute(f));self.assertEqual(r['verified']['occurrence']['guard_records'],c['verified']['occurrence']['guard_records'])
    def test_f05_external_pin(self):
        c,f=fixture();q=rr(c,f);q['expected_checkpoint_root']='0'*64
        with self.assertRaisesRegex(Refusal,'CHECKPOINT_PIN'):resume(q)
    def test_f06_reconstructed_pin_not_enough(self):
        c,f=fixture();c['state_root']='0'*64;c['checkpoint_root']=digest({k:v for k,v in c.items() if k!='checkpoint_root'})
        with self.assertRaisesRegex(Refusal,'CHECKPOINT_CORRESPONDENCE'):resume(rr(c,f))
    def test_f07_held_prefix(self):
        s=subject();q=explicit(s,'C',[{'rule':'finish','match':{'x':'start'}}]);c=prepare(pins(q,execute(q)))
        with self.assertRaisesRegex(Refusal,'CHECKPOINT_NOT_CONTINUABLE'):resume({'checkpoint':c,'expected_checkpoint_root':c['checkpoint_root'],'goal_type':'C','actions':[]})
    def test_f08_step_budget(self):
        m=model();m['limits']['steps']=2;s=subject(m);q=plan_req(s,'B');c=prepare(pins(q,execute(q)))
        with self.assertRaisesRegex(Refusal,'STEP_BUDGET'):resume({'checkpoint':c,'expected_checkpoint_root':c['checkpoint_root'],'goal_type':'C','actions':[{'rule':'back','match':{'x':'n0'}},{'rule':'finish','match':{'x':'n1'}}]})
    def test_f09_work_budget(self):
        m=model();m['limits']['match_candidates']=3;s=subject(m);q=explicit(s,'B',[{'rule':'adapt','match':{'x':'start'}}]);c=prepare(pins(q,execute(q)));f=explicit(s,'C',q['actions']+[{'rule':'back','match':{'x':'n0'}}]);r=resume(rr(c,f));self.assertEqual(r['replay']['termination'],'MATCH_BUDGET');self.assertEqual(r['verified']['occurrence'],execute(f));self.assertEqual(r['suffix_events'],0)
    def test_f10_ceiling(self):
        c,f=fixture();f['actions'].append({'rule':'unlock','match':{'x':'n0'}});f['plan']['candidate_rules'].append('unlock');r=resume(rr(c,f));self.assertEqual(r['replay']['termination'],'EDIT_EXCEEDS_CEILING');self.assertEqual(r['verified']['occurrence'],execute(f));self.assertEqual(r['verified']['occurrence']['events'][-1]['before'],r['verified']['occurrence']['events'][-1]['after'])
    def test_f11_cli(self):
        c,f=fixture();code,r=cli('checkpoint-prepare','--input','-',input=json.dumps(c['verified']));self.assertEqual(code,0);self.assertEqual(r['result'],c);code,r=cli('checkpoint-resume','--input','-',input=json.dumps(rr(c,f)));self.assertEqual(code,0);self.assertEqual(r['result']['verified']['occurrence'],execute(f))
    def test_f12_empty_suffix(self):
        c,f=fixture();r=resume({'checkpoint':c,'expected_checkpoint_root':c['checkpoint_root'],'goal_type':'B','actions':[]});self.assertEqual(r['verified'],c['verified'])
    def test_f13_counter_splits(self):
        s=subject(model('counter'));f=plan_req(s,'pc:halt');whole=execute(f)
        for cut in (0,1,4,8,12,13):
            q=explicit(s,'pc:halt',f['actions'][:cut]);c=prepare(pins(q,execute(q)));self.assertEqual(resume(rr(c,f))['verified']['occurrence'],whole)
if __name__=='__main__':unittest.main()
