"""Ordinary composition and byte-accounting tests (no native dispatch)."""
import unittest
import composition as c
import composition_federation as f
import bootstrap as b
import scheduler as s
import ucm02 as u

def node(**kwargs):
    n=b.make_node('link/frame','mcct.link-with-byte-ceiling',{'frame':{'bytes':1413,'sha256':'0'*64},'framed_input_bytes_max':1413},0,projections=('M-RES','M-CMP','M-EVI','M-AUT'));n.update(kwargs);return n
class CompositionTests(unittest.TestCase):
    def test_route(self):self.assertEqual(s.decoded(c.reference(c.route_request(node()))),(1,0,0))
    def test_external(self):
        n=b.make_node('a','journal.current-use',{}, {'external':'REQUIRED'},projections=('M-AUT','M-GOV'),effect='EXTERNAL_AUTHORITY');self.assertEqual(s.decoded(c.reference(c.route_request(n)))[0],2)
    def test_bad_effect(self):self.assertEqual(s.decoded(c.reference(c.route_request(node(effect='READ_ONLY'))))[0],3)
    def test_bad_projection_mask(self):
        n=node();del n['projections']['M-RES'];self.assertEqual(s.decoded(c.reference(c.route_request(n)))[0],3)
    def test_bad_projection_address(self):
        n=node();n['projections']['M-RES']='wrong';self.assertRaises(ValueError,c.route_request,n)
    def test_subject(self):
        n=node();n['request']['framed_input_bytes_max']=1412;self.assertRaises(ValueError,c.route_request,n)
    def test_unknown_route(self):self.assertEqual(s.decoded(c.reference(c.route_request(node(operation='other'))))[0],3)
    def test_unknown_criterion(self):self.assertEqual(s.decoded(c.reference(c.route_request(node(obligation={'criterion':'OTHER','expected':0}))))[0],3)
    def test_input_preflight(self):self.assertEqual(s.decoded(c.reference(c.route_request(node(budget=b.budget(input_max=0)))))[0],4)
    def test_preflight_no_dispatch(self):
        n=node(effect='READ_ONLY');p={'nodes':[n],'external_holds':b.HOLDS,**f.BOUND};self.assertRaises(ValueError,f.preflight,p,c.reference)
    def test_ledger(self):
        l=c.Ledger(b.budget(5,6),c.reference);self.assertEqual(l.charge(0,3,'a'),(2,6));self.assertRaises(ValueError,l.charge,0,3,'b');self.assertEqual(l.left,(2,6));self.assertEqual(l.charge(1,6,'c'),(2,0));self.assertRaises(ValueError,l.charge,1,1,'d');self.assertEqual(l.left,(2,0))
    def test_large_uint(self):self.assertEqual(s.decoded(c.reference(c.frame(1,2**64-1,0,0,2**64-1))),(1,0,0))
    def test_typed_equality(self):self.assertEqual(s.decoded(c.reference(c.match_request(True,1)))[0],5);self.assertEqual(s.decoded(c.reference(c.match_request({'a':1},{'a':1})))[0],1)
    def test_boundary(self):self.assertEqual(s.decoded(c.reference(c.frame(3,1413,1412)))[0],4);self.assertEqual(s.decoded(c.reference(c.frame(3,1413,1413)))[0],1)
    def test_malformed(self):self.assertEqual(c.reference(c.frame(1,2,3,4,1))['status'],'REFUSED')
    def test_budget_type(self):self.assertRaises(ValueError,c.Ledger,b.budget(True,2),c.reference)
