import json,sys,platform,subprocess,tempfile,unittest
from pathlib import Path
from mcct_common import ROOT,digest
from mosaic_mcct.selfhost.model import parse
from mosaic_mcct.selfhost3.api import seed
from mosaic_mcct.selfhost.campaign import native_run
from mosaic_mcct.selfhost2.campaign import putexe
from mosaic_mcct.substrate2.api import *
from mosaic_mcct.substrate2.fixtures import canonical_values,graph_cases

class Substrate2(unittest.TestCase):
    def test_sources(self):
        for n in NAMES:self.assertEqual(parse(source(n))['source_sha256'],digest(source(n)))
    def test_renderer(self):
        p=subprocess.run([sys.executable,'-B',str(ROOT/'tools/render-substrate2.py'),'--check'],capture_output=True);self.assertEqual(p.returncode,0,p.stderr)
    def test_pack(self):
        self.assertEqual(pack_canonical(None,'UCL_OP'),b'\0'+words([1])+b'\0'+words([0]))
        self.assertEqual(len(list(canonical_values())),66)
        for v in ({'':1},[0]*129,1<<63,1.5):
            with self.assertRaises(ValueError):pack_canonical(v,'UCL_OP')
        for v in (b'{"a":1,"a":2}',b'1.5',b'NaN'):
            with self.assertRaises(ValueError):load_request(v)
    def test_graph_adapter(self):
        _,g,i,m=next(graph_cases());b,bind=pack_graph(g,i,m);self.assertEqual(unwords(b)[:7],[len(g['nodes']),len(g['edges']),2,len(i['allocate']),1,1,len(i['add_edges'])]);self.assertEqual(decode_graph(words([5]),bind),{'status':'REFUSED','reason':'DELETE_DANGLING'})
    @unittest.skipUnless(sys.platform=='linux' and platform.machine()=='x86_64','Linux x86-64 only')
    def test_native(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t);s=seed('compact');p=putexe(d/'seed',s['elf']);status,b=native_run(p,s['source']);self.assertEqual(status,0);c=putexe(d/'compiler',b)
            tools={}
            for n in NAMES:
                status,b=native_run(c,source(n));self.assertEqual(status,0,n);tools[n]=putexe(d/n,b)
            v={'z':'😀','a':[-1,True,None]}
            for profile in ('CGRE','UCL_OP'):
                expected=json.dumps(v,ensure_ascii=profile=='CGRE',sort_keys=True,separators=(',',':')).encode();self.assertEqual(native_run(tools['canonical'],pack_canonical(v,profile)),(0,expected))
            status,b=native_run(tools['ucl_lower'],words([1,0,2,2,1])+b'x'+bytes([0])+words([1])+bytes([17])+words([0]));self.assertEqual(status,0);self.assertIn(b'PUSH\t1\nHALT\n',b)
            _,g,i,m=next(graph_cases());wire,bind=pack_graph(g,i,m);status,b=native_run(tools['graph'],wire);self.assertEqual(status,0);r=decode_graph(b,bind);self.assertEqual(r['status'],'APPLIED');self.assertNotIn('n0',r['fresh'].values());self.assertNotIn('n0',r['graph']['nodes'])
