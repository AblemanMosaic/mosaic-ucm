"""Ordinary local correspondence and reconstruction tests; no external effects."""
import json,sys,unittest,statistics,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from core import read,sha,digest,D_NAME,D_SHA
from retrieval import Index,rank,METHODS
from experiment import run_trace,identities,ARMS
class Atlas(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
    cls.meta=read(ROOT/'legend/v4/snapshot.json');cls.old=read(ROOT/'legend/translation-v3-v4.json');cls.d=read(ROOT/'evidence/discovery.json');cls.t=read(ROOT/'evidence/transfer.json');cls.f=read(ROOT/'evidence/feedback.json');cls.p=read(ROOT/'evidence/parsimony.json');cls.n=read(ROOT/'evidence/native-rsc.json');cls.i=Index(cls.meta['directory'])
 def test_predecessor(self):self.assertEqual(sha(ROOT/'predecessor'/D_NAME),D_SHA)
 def test_frozen_evidence(self):
    for name,h in read(ROOT/'evidence/frozen-pins.json').items():self.assertEqual(sha(ROOT/'evidence'/name),h);self.assertEqual(self.f['evidence_pins'][name],h)
 def test_legend_root(self):
    self.assertEqual(self.meta['root'],digest({k:v for k,v in self.meta.items() if k!='root'}));self.assertEqual(self.meta['root'],self.f['successor_root']);self.assertEqual(len(self.meta['directory']),803);self.assertEqual(self.meta['counts']['ADMISSION_REF'],0)
 def test_ancestry(self):
    self.assertEqual(len(self.old['rows']),766);self.assertTrue(all(x['state']=='UNCHANGED' and not x['reuse_authorized'] for x in self.old['rows']));self.assertEqual(self.old['from_root'],self.meta['parent_root']);self.assertEqual(self.old['to_root'],self.meta['root'])
 def test_payloads(self):
    for k in self.p['retained']:self.assertEqual(sha(ROOT/'legend/v4'/k),self.p['files'][k]['sha256'])
    self.assertEqual({p.name for p in (ROOT/'legend/v4').iterdir()},set(self.p['retained']));self.assertEqual(self.p['active_files_bytes'],sum(p.stat().st_size for p in (ROOT/'legend/v4').iterdir()))
 def test_index(self):self.i.verify();self.assertEqual(len(self.i.keys),54);self.assertEqual(len(self.i.masks),314)
 def test_rank_oracle(self):
    for q in self.d['fixtures']:
      for m in METHODS[:2]:self.assertEqual(self.i.rank(q['query'],m),self.i.reference(q['query'],m));self.assertEqual(self.i.rank(q['query'],m),self.i.list_rank(q['query'],m))
 def test_retrieval_roster(self):
    self.assertEqual(len(self.d['rows']),84);self.assertEqual(sum(len(x['trials']) for x in self.d['rows']),420)
    for x in self.d['rows']:
      r=x['result'];self.assertLessEqual(len(r['order']),x['budget']);self.assertEqual(len(r['order']),len(set(r['order'])));self.assertEqual(r['hits'],len(set(r['order'])&set(x['relevant'])));self.assertEqual(len(r['checked']),r['screens'])
 def test_matched_prefix(self):
    for p in self.d['matched_prefix']:
      rows=[r for r in self.d['rows'] if r['id']==p['id'] and r['budget']==p['budget']];self.assertEqual(p['matched_screens'],min(x['result']['screens'] for x in rows));self.assertEqual(p['hits'],{r['method']:len(set(r['result']['order'][:p['matched_screens']])&set(r['relevant'])) for r in rows})
 def test_occurrence_correspondence(self):
    self.assertEqual(sum(x['updates'] for x in self.t),132)
    for r in self.t:
      self.assertEqual(r['input_root'],digest(r['fixture']));base=identities(r['qualification']['trace']);self.assertEqual(len(base),r['updates']);self.assertEqual(len(set(x[0] for x in base)),r['updates'])
      for arm,a in r['arms'].items():self.assertEqual(identities(a['trace']),base);self.assertEqual(len(a['trials']),5);self.assertEqual(a['median']['reference_calls'],sum(not x['local_expected_hit'] for x in a['trace']))
 def test_witness_roster(self):
    self.assertEqual(len(self.n),12)
    for r in self.n:
      b=next(x for x in self.t if (x['domain'],x['case'])==(r['domain'],r['case']));keys=r['contract']['axes'][0]['domain']['values'];w=r['selection']['selected_configuration']['ENGINE'];self.assertEqual(keys,list(ARMS[:2] if r['profile']=='FRESH_REQUIRED' else ARMS));self.assertIn(w,keys);self.assertEqual(b['arms'][w]['median']['total_ns'],min(b['arms'][k]['median']['total_ns'] for k in keys))
 def test_local_expected_nonadjacent_and_version(self):
    states=[{'x':1,'v':'a','meta':1},{'x':2,'v':'a','meta':2},{'x':1,'v':'a','meta':3},{'x':1,'v':'b','meta':4}];p=lambda x:(x['x'],x['v']);fn=lambda x:x['x']*2;r=run_trace(states,ARMS[2],p,fn,fn);self.assertEqual(r['candidate_calls'],4);self.assertEqual(r['reference_calls'],3);self.assertEqual([x['local_expected_hit'] for x in r['trace']],[False,False,True,False]);self.assertEqual(identities(r['trace']),identities(run_trace(states,ARMS[0],p,fn,fn)['trace']))
 def test_custody(self):
    c=read(ROOT/'evidence/custody.json');self.assertEqual(c['current_use'],'NOT_ESTABLISHED');self.assertEqual(c['cmba']['standing'],'NATIVE_STRUCTURAL_RECONSTRUCTION_PASS');self.assertEqual(c['thr']['verification']['standing'],'INFORMATION_ONLY')
    for m in c['thr']['verification']['state']['members']:
      name=m['path'];p=(ROOT/'legend/v4'/name if name in ('records.mleg','snapshot.json') else ROOT/'legend/translation-v3-v4.json' if name=='translation.json' else ROOT/'evidence'/name);self.assertEqual(sha(p),m['sha256']);self.assertEqual(p.stat().st_size,m['bytes'])
if __name__=='__main__':unittest.main()
