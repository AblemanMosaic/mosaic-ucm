import unittest,tempfile,sys,platform,subprocess,struct
from pathlib import Path
from mcct_common import ROOT,digest,dump,read,env
from mcct.model import root
from mosaic_mcct.hlir2.portable.lower import compile_portable,TARGETS
from mosaic_mcct.hlir2.portable.arm_machine import ArmMachine
from mosaic_mcct.hlir2.portable.application import build_upper,SOURCE
from mosaic_mcct.hlir2.native.machine import flatten,outcome,SENTINEL
from mosaic_mcct.hlir2.native.lower import abi_for
from mosaic_mcct.hlir2.fixtures import cases,oracle
class Portable(unittest.TestCase):
 def test_exact_repeat_and_machine(self):
  for p in sorted((ROOT/'fixtures/hlir2').glob('*.hlir'))+[SOURCE]:
   for t,m in TARGETS.items():
    q=compile_portable(p.read_bytes(),t);self.assertEqual(q,compile_portable(p.read_bytes(),t));self.assertEqual(struct.unpack_from('<H',q['object'],18)[0],m);self.assertEqual(q['receipt']['execution_ir_root'],root(q['execution_ir']));self.assertEqual(q['abi'],abi_for(p.read_bytes()))
 def test_arm_parent_cases(self):
  for p in sorted((ROOT/'fixtures/hlir2').glob('*.hlir')):
   q=compile_portable(p.read_bytes(),'aarch64_aapcs64');a=q['abi'];m=ArmMachine(q['code'],q['receipt']['stack_bytes']);vs=cases(p.stem)
   for v in (vs[0],vs[-1]):
    r=m.run(flatten(a,v),a['input_words'],a['output_words']);self.assertEqual(outcome(a,r['status_code'],r['words']),oracle(p.stem,v))
 def test_arm_upper_full_byte_domain(self):
  q=compile_portable(SOURCE.read_bytes(),'aarch64_aapcs64');a=q['abi'];m=ArmMachine(q['code'],q['receipt']['stack_bytes'])
  for i in range(0,256,8):
   v=list(range(i,i+8));r=m.run(v,8,8);self.assertEqual(r['words'],list(bytes(v).upper()));self.assertEqual(r['status_code'],0)
 def test_arm_length_and_refusal(self):
  p=ROOT/'fixtures/hlir2/division_contract.hlir';q=compile_portable(p.read_bytes(),'aarch64_aapcs64');a=q['abi'];m=ArmMachine(q['code'],q['receipt']['stack_bytes']);v={'x':1000,'y':1,'enabled':True};r=m.run(flatten(a,v),a['input_words'],a['output_words']);self.assertEqual(r['words'],[SENTINEL]);self.assertEqual(r['output_writes'],0);self.assertEqual(outcome(a,r['status_code'],r['words']),oracle(p.stem,v));r=m.run(flatten(a,v),a['input_words'],a['output_words'],input_length=0);self.assertEqual(r['status_code'],5);self.assertEqual(r['memory_reads'],0)
 @unittest.skipUnless(sys.platform=='linux' and platform.machine()=='x86_64','local Linux x86-64 only')
 def test_host_subprocess(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);v={'buf':[97,122,0,255,64,123,10,90]};dump(p/'values.json',[v]);r=subprocess.run([sys.executable,'-B',str(ROOT/'tools/portable-host-worker.py'),str(SOURCE),str(p/'values.json'),str(p/'out.json')],env=env(),capture_output=True,timeout=15);self.assertEqual(r.returncode,0,r.stderr);o=read(p/'out.json');self.assertEqual(o['observations'][0]['words'],list(bytes(v['buf']).upper()));self.assertEqual(o['observations'][0]['status_code'],0)
 @unittest.skipUnless(sys.platform=='linux' and platform.machine()=='x86_64','local Linux x86-64 only')
 def test_direct_app(self):
  q=build_upper();self.assertEqual(q,build_upper());self.assertEqual(digest(q['elf']),q['receipt']['elf_sha256']);self.assertEqual(q['receipt']['authority_effect'],'NONE')
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'upper';p.write_bytes(q['elf']);p.chmod(0o700)
   for b in (b'',b'abZ\x00\xff',bytes(range(256))*16,b'z'*4097):
    r=subprocess.run([str(p)],input=b,capture_output=True,env=env(),timeout=10);self.assertEqual((r.returncode,r.stdout),(0,b.upper()) if len(b)<=4096 else (2,b''))
