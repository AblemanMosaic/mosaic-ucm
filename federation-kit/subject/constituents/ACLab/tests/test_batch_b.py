import copy, unittest
from mosaic_aclab.core import root,features
from mosaic_aclab.fixtures import training,transfer
from mosaic_aclab.applicability import prepare_problem,prepare_policy,select_prepared,features_v2,key,PROFILE
from mosaic_aclab.batch_b import target_graphs,fit_v2
from mosaic_aclab.realizations import ARMS
from mosaic_aclab.llvm_subset import cfg,project,rewrite,verify_translation
from mosaic_aclab.cli import invoke

MODULE='''target triple = "x86_64-unknown-linux-gnu"
define dso_local zeroext i8 @f(i8 noundef zeroext %x) #0 {
entry:
  %a = alloca i8, align 1
  store i8 %x, ptr %a, align 1
  %b = load i8, ptr %a, align 1
  %z = zext i8 %b to i32
  %c = xor i32 %z, 17
  %d = xor i32 %c, 17
  %e = trunc i32 %d to i8
  ret i8 %e
}
attributes #0 = { nounwind }
'''
CFG='''define i32 @subject(i32 %x) {
entry:
  br i1 true, label %a, label %b
a:
  br label %b
b:
  ret i32 %x
}
'''

def policy():
    records=[dict(domain='compiler-cfg',feature_key_v2=key(features_v2(q)),median_ns={a:10+i for i,a in enumerate(ARMS)},problem_root=root(q)) for q in training()]
    return fit_v2(records,[])

class BatchB(unittest.TestCase):
    def test_features(self):
        for q in training()+target_graphs():
            a,b=features(q),features_v2(q)
            self.assertEqual([a[x] for x in ('vertices','updates','max_changed_sources')],[b[x] for x in ('vertices','updates','max_changed_sources')])
        self.assertEqual([features_v2(q)['edit_band'] for q in target_graphs()[6:8]],['none','intermediate'])
    def test_prepared_snapshot(self):
        q=transfer()[0];p=policy();qp=prepare_problem(q,root(q));pp=prepare_policy(p,root(p));s=select_prepared(qp,pp);q['id']='changed';p['feature_table'].clear();self.assertEqual(select_prepared(qp,pp),s);self.assertNotEqual(root(q),qp.problem_root);self.assertEqual(root(qp.problem()),qp.problem_root)
    def test_prepared_holds(self):
        p=policy();pp=prepare_policy(p,root(p));self.assertTrue(all(select_prepared(prepare_problem(q),pp)['selected'] is None for q in target_graphs()[6:]))
    def test_repeat_sdk(self):
        q=transfer()[0];p=policy();r=invoke('select-repeat',{'problem':q,'expected_problem_root':root(q),'policy':p,'expected_policy_root':root(p),'count':4});self.assertEqual(len(r['selections']),4);self.assertTrue(all(x==r['selections'][0] for x in r['selections']))
    def test_cfg(self):
        p=project({'id':'cfg-test','function':'subject','modules':[CFG,CFG.replace('br label %b','br label %a')]});self.assertEqual(p['problem']['vertices'],['entry','a','b']);self.assertEqual(p['problem']['revisions'],[[[0,1],[0,2],[1,2]],[[0,1],[0,2],[1,1]]])
    def test_rewrite(self):
        r=rewrite(MODULE);self.assertIn('ret i8 %x',r['candidate']);v=verify_translation(MODULE,r['candidate']);self.assertEqual(v['functions'][0]['input_tuples'],256);self.assertEqual(r['standing'],'UNVERIFIED_CANDIDATE')
    def test_poison_hold(self):
        # Ordinary unsupported definedness condition: unsigned byte arithmetic
        # with a signed no-overflow flag cannot cover the full input domain.
        m=MODULE.replace('  %a = alloca i8, align 1\n  store i8 %x, ptr %a, align 1\n  %b = load i8, ptr %a, align 1\n  %z = zext i8 %b to i32\n  %c = xor i32 %z, 17\n  %d = xor i32 %c, 17\n  %e = trunc i32 %d to i8\n  ret i8 %e','  %b = add nsw i8 %x, 1\n  ret i8 %b')
        with self.assertRaisesRegex(ValueError,'BYTE_POISON_NSW'):verify_translation(m,rewrite(m)['candidate'])
    def test_discovery(self):
        self.assertTrue({'inspect-v2','select-repeat','cfg-project','llvm-rewrite','llvm-verify'}<=set(invoke('discover')['operations']))
