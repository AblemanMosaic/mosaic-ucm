import unittest, tempfile, subprocess, sys, platform, struct
from pathlib import Path
from mcct_common import ROOT,env
from mosaic_mcct.selfhost.model import parse,evaluate,sexpr
from mosaic_mcct.selfhost.native import build
from mosaic_mcct.selfhost.campaign import expected_tree,expected_symbols,expected_labels,pack_records,verify_elf
P=ROOT/'fixtures/selfhost'
def src(n):return (P/(n+'.hlir')).read_bytes()
class Selfhost(unittest.TestCase):
    def test_layout_and_identity(self):
        for p in P.glob('*.hlir'):
            raw=p.read_bytes();a=parse(raw);b=parse(b'; comment\n'+raw);self.assertEqual(a['ir_root'],b['ir_root']);self.assertNotEqual(a['source_sha256'],b['source_sha256']);o=build(raw);self.assertEqual(o,build(raw));self.assertFalse(verify_elf(o['elf'],o['code'])['dynamic_loader'])
    def test_types_and_call_order(self):
        raw=src('byte_mix');self.assertRaises(ValueError,parse,raw.replace(b'(get input byte i)',b'(get input byte (u8 0))'));self.assertRaises(ValueError,parse,raw.replace(b'(call mix (get input byte i) i)',b'(call main)'));self.assertRaises(ValueError,parse,raw.replace(b'(put output byte',b'(put input byte'));self.assertRaises(ValueError,parse,raw.replace(b'(returns u8)',b'(returns bool)',1))
    def test_reference_order_and_refusal(self):
        for n,status in enumerate((0,4,6,7,8,9,10,11)):
            r=evaluate(src('semantic_controls'),bytes([n]));self.assertEqual((r['status'],r['output']),(status,b'\xa5\x40' if n==0 else b''))
    def test_syntax_tree_and_symbols(self):
        raw=b'(a a (b a))';q=expected_tree(raw);self.assertEqual(q,expected_tree(b' ; annotation\n (a\ta ( b a ))'));self.assertEqual(evaluate(src('syntax_scan'),raw)['output'],q);r=expected_symbols(q);self.assertEqual(evaluate(src('intern_atoms'),q)['output'],r);self.assertEqual(list(struct.unpack('<'+'I'*(len(r)//4),r)),[6,0,1,1,0,2,1,2])
    def test_label_resolution(self):
        records=[(0,3),(2,4),(1,144),(0,4),(2,3)];code=expected_labels(records);self.assertEqual(code.hex(),'e90100000090e9f5ffffff');self.assertEqual(evaluate(src('resolve_labels'),pack_records(records))['output'],code)
    @unittest.skipUnless(sys.platform=='linux' and platform.machine()=='x86_64','native Linux x86-64 only')
    def test_direct_native(self):
        with tempfile.TemporaryDirectory() as d:
            exe=Path(d)/'program';tree=expected_tree(b'(a a (b a))');rs=[(0,1),(1,144),(2,1)];tests=[('syntax_scan',b'(a a (b a))',0,tree),('intern_atoms',tree,0,expected_symbols(tree)),('resolve_labels',pack_records(rs),0,expected_labels(rs)),('semantic_controls',b'\x00',0,b'\xa5\x40'),('semantic_controls',b'\x01',4,b''),('byte_mix',b'a'*513,2,b'')]
            for n,data,st,expected in tests:
                exe.write_bytes(build(src(n))['elf']);exe.chmod(0o700);r=subprocess.run([str(exe)],input=data,capture_output=True,env={**env(),'PATH':'/nonexistent'},timeout=5);self.assertEqual((r.returncode,r.stdout,r.stderr),(st,expected,b''))
