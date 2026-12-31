import copy,json,os,unittest,tempfile
from pathlib import Path
from unittest.mock import patch
from mosaic_cgre.infrastructure import prepare_binding,seal_binding,verify_binding,semantic_projection,verify_semantic_projection
from mosaic_cgre.runtime import Held,execute,evaluate
from mosaic_cgre.model import Refusal,shape
from test_runtime import model,subject,plan_req,pins,guards
from test_contracts import cli
class Infrastructure(unittest.TestCase):
    def test_e01_model_binding(self):
        q={'kind':'model','subject':model()};r=prepare_binding(q);shape('binding-plan',r);self.assertEqual(r,prepare_binding(q));self.assertEqual(r['authority_effect'],'NONE')
    def test_e02_model_program_distinction(self):
        m=model();a=prepare_binding({'kind':'model','subject':m});m['active']=['back'];b=prepare_binding({'kind':'model','subject':m});self.assertEqual({k for k in a['values'] if a['values'][k]!=b['values'][k]},{'model','subject','program'})
    def test_e03_compilation_precision(self):
        a=prepare_binding({'kind':'compilation','subject':subject(guards=guards(8,8))['executable']});b=prepare_binding({'kind':'compilation','subject':subject(guards=guards(8,128))['executable']});self.assertEqual(a['values']['model'],b['values']['model']);self.assertNotEqual(a['values']['guards'],b['values']['guards']);self.assertNotEqual(a['values']['executable'],b['values']['executable'])
    def test_e04_occurrence_replay(self):
        q=plan_req(subject(),'C');o=execute(q);v=pins(q,o);r=prepare_binding({'kind':'occurrence','subject':v});self.assertEqual(r['values']['occurrence']['digest_hex'],o['occurrence_root']);self.assertEqual(r['values']['source-standing'],'GOAL_REACHED')
    def test_e05_held_numeric(self):
        q=dict(subject(),expression='near_zero',request={'kind':'sign','strategy':'interval','bits':8,'budget':8});r=evaluate(q)['numeric_receipt'];b=prepare_binding({'kind':'mathematical-evidence','subject':dict(q,receipt=r,expected_receipt_root=r['receipt'])});self.assertEqual(b['values']['source-standing'],'HELD')
    def test_e06_revision_proposal(self):
        q=plan_req(subject(),'C');o=execute(q);r=prepare_binding({'kind':'constitutional-revision','subject':{'verified':pins(q,o),'proposed_ceiling':sorted(q['executable']['instructions'])}});self.assertEqual(r['values']['source-standing'],'HELD_EXTERNAL_APPROVAL')
    def test_e07_missing_wheel(self):
        with patch.dict(os.environ,{},clear=True):
            with self.assertRaisesRegex(Held,'CMBA_RUNTIME_UNAVAILABLE'):seal_binding({'kind':'model','subject':model()})
            c,r=cli('binding-seal','--input','-',input=json.dumps({'kind':'model','subject':model()}));self.assertEqual((c,r['standing']),(3,'HELD'))
    def test_e08_local_typed_projection(self):
        for m in [model(),model('counter')]:
            p=semantic_projection(m);shape('semantic-projection',p);r=verify_semantic_projection({'model':m,'projection':p,'expected_root':p['projection_root']});self.assertEqual(r['native_semcrys'],'HELD')
    def test_e09_typed_labels(self):
        p=semantic_projection(model());self.assertEqual(list(range(len(p['legend']))),[x['id'] for x in p['legend']]);self.assertEqual(len({(x['kind'],x['label']) for x in p['legend']}),len(p['legend']))
    def test_e10_projection_pin(self):
        m=model();p=semantic_projection(m)
        with self.assertRaisesRegex(Refusal,'SEMANTIC_PROJECTION_CORRESPONDENCE'):verify_semantic_projection({'model':m,'projection':p,'expected_root':'0'*64})
    def test_e11_cli_projection(self):
        m=model();c,r=cli('semantic-project','--input','-',input=json.dumps(m));self.assertEqual(c,0);p=r['result'];c,r=cli('semantic-check','--input','-',input=json.dumps({'model':m,'projection':p,'expected_root':p['projection_root']}));self.assertEqual(c,0)
    def test_e12_cli_binding_plan(self):
        q={'kind':'model','subject':model()};c,r=cli('binding-prepare','--input','-',input=json.dumps(q));self.assertEqual(c,0);self.assertEqual(r['result'],prepare_binding(q))
if __name__=='__main__':unittest.main()
