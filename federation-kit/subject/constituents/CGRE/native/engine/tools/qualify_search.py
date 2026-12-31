#!/usr/bin/env python3
"""Ordinary finite correspondence and repeated whole-process realization trials."""
import argparse,copy,hashlib,json,statistics,subprocess,sys,time,zipfile,tempfile
from pathlib import Path
from lineage_input import frozen_reference
ROOT=Path(__file__).resolve().parents[1]
REF='c828669858a6b3b3e08f1ba9e14de877558d9b5df089b6c57ea424798190e1de'
def main():
 p=argparse.ArgumentParser();p.add_argument('--binary',required=True,type=Path);p.add_argument('--out',required=True,type=Path);p.add_argument('--benchmark',action='store_true');a=p.parse_args();a.binary=a.binary.resolve();assert not a.out.resolve().is_relative_to(ROOT)
 with tempfile.TemporaryDirectory() as td:
  archive=frozen_reference();assert hashlib.sha256(archive.read_bytes()).hexdigest()==REF;zipfile.ZipFile(archive).extractall(td);r=Path(td)/'mosaic-cgre';sys.path[:0]=[str(r/'src'),str(r/'tests')];subprocess.run([sys.executable,'-B',str(r/'VERIFY.py')],check=True,capture_output=True)
  from mosaic_cgre import model as m,runtime as rt,verification as ver
  from test_runtime import model,subject,guards,explicit,pins
  def call(op,q):
   z=subprocess.run([str(a.binary),op,(q.get('request',q))['expected_root'],m.digest(q)],input=m.canonical(q),capture_output=True,timeout=60);assert z.returncode==0,(op,z.stderr);v=json.loads(z.stdout);assert z.stdout==m.canonical(v)+b'\n';return v
  cases=[]
  def case(name,s,t):cases.append((name,dict(s,goal_type=t)))
  case('reflection',subject(),'C');case('unreachable',subject(),'D');case('initial-goal',subject(),'A');case('guard-unresolved',subject(guards=guards()),'C');case('guard-refined',subject(guards=guards(8,128)),'C');case('guard-excluded',subject(guards=guards(8,8,-1,'field')),'C');case('guard-exact',subject(guards=guards(8,8,1,'field')),'C')
  for k,values in [('steps',[0,1,2]),('states',[1,2,3]),('match_candidates',[1,2,3,4,5])]:
   for v in values:
    z=model();z['limits'][k]=v;case(f'reflection-{k}-{v}',subject(z),'C')
  z=model();z['relations']={'link':[['A','A']]};z['initial']['nodes']['other']='A';z['initial']['edges']=[['start','link','other']];case('dangling',subject(z),'C')
  case('counter',subject(model('counter')),'pc:halt');z=model('counter');z['initial']['nodes']['pc']='pc:halt';case('counter-terminal',subject(z),'pc:halt');z=model('counter');z['rules']['loop|dec+']['rhs']['nodes']['orphan']='cell:A';case('counter-orphan',subject(z),'pc:halt')
  for k,values in [('steps',[0,1,4,12]),('states',[1,2,5]),('match_candidates',[1,5,10,100,1000])]:
   for v in values:
    z=model('counter');z['limits'][k]=v;case(f'counter-{k}-{v}',subject(z),'pc:halt')
  for size in (4,12,24):
   z=model();z.update(model_id='r4_identity_'+str(size),types=['A'],relations={'x':[['A','A']]},expressions={},edits={},active=['r'],ceiling=['r']);ns={f'v{i:02}':'A' for i in range(size)};z['initial']={'nodes':ns,'edges':[[x,'x',y] for x in ns for y in ns]};g={'nodes':{'a':'A','b':'A'},'edges':[['a','x','b']]};z['rules']={'r':{'lhs':g,'rhs':copy.deepcopy(g)}};z['limits'].update(steps=4,states=64,match_candidates=100000);case('dense-'+str(size),subject(z),'A')
  rows=[];bench=[];bindings=[];paths=[];series=[];horizon=[]
  for name,q in cases:
   for op in ('plan','search','topology'):
    expected=rt.topology(q) if op=='topology' else rt.search(q,op=='plan');full=call(op,q);special=call(op+'-specialized',q);assert full==expected,(name,op,'full');assert special==expected,(name,op,'special');rows.append({'case':name,'operation':op,'request_root':m.digest(q),'result_root':m.digest(expected),'states':len(expected['states']),'edges':len(expected['edges']),'work':expected['match_work'],'holds':expected['held_candidates'],'cutoffs':expected['cutoffs'],'standing':expected['standing']})
    if op=='plan' and expected['plan'] is not None:
     ex=dict(q);ex.pop('goal_type');ex.update(plan=expected['plan'],actions=expected['actions']);o=call('execute-specialized',ex);assert o==rt.execute(ex);assert ver.replay(pins(ex,o))['termination']==o['termination'];paths.append({'case':name,'occurrence_root':o['occurrence_root'],'termination':o['termination'],'events':len(o['events'])})
     if name in ('reflection','counter','guard-refined','dense-24'):
      local=call('lower-local',ex);bindings.append({'case':name,'request':ex,'local':local,'occurrence':o})
   if name in ('reflection','guard-unresolved','guard-refined','counter','dense-4','dense-12','dense-24'):
    expected=rt.search(q,False)
    for reps in (1,4):
     sq={'request':q,'repetitions':reps};w={'schema':'mosaic.cgre.r4.prepared-search-series.v1','request_root':m.digest(sq),'repetitions':reps,'results':[expected]*reps,'authority_effect':'NONE'}
     for op in ('search-repeat','search-repeat-specialized'):assert call(op,sq)==w,(name,reps,op)
     series.append({'case':name,'repetitions':reps,'request_root':m.digest(sq),'series_root':m.digest(w),'fresh_results':reps,'arms':2})
   if a.benchmark and name in ('reflection','guard-unresolved','guard-refined','counter','dense-4','dense-12','dense-24'):
    expected=rt.search(q,False);arms={'REFERENCE':lambda:rt.search(q,False),'NATIVE_FULL':lambda:call('search',q),'NATIVE_SPECIALIZED':lambda:call('search-specialized',q)};trials={k:[] for k in arms}
    for i in range(5):
     for k in list(arms)[i%3:]+list(arms)[:i%3]:
      start=time.perf_counter_ns();got=arms[k]();assert got==expected;trials[k].append(time.perf_counter_ns()-start)
    bench.append({'case':name,'input_root':m.digest(q),'result_root':m.digest(expected),'states':len(expected['states']),'edges':len(expected['edges']),'work':expected['match_work'],'trials_ns':trials,'median_ns':{k:int(statistics.median(v)) for k,v in trials.items()}})
    sq={'request':q,'repetitions':4};w={'schema':'mosaic.cgre.r4.prepared-search-series.v1','request_root':m.digest(sq),'repetitions':4,'results':[expected]*4,'authority_effect':'NONE'}
    arms={'NATIVE_FULL_COLD4':lambda:[call('search',q) for _ in range(4)],'NATIVE_SPECIALIZED_COLD4':lambda:[call('search-specialized',q) for _ in range(4)],'NATIVE_FULL_PREPARED4':lambda:call('search-repeat',sq)['results'],'NATIVE_SPECIALIZED_PREPARED4':lambda:call('search-repeat-specialized',sq)['results']};trials={k:[] for k in arms}
    for i in range(3):
     for k in list(arms)[i%4:]+list(arms)[:i%4]:
      start=time.perf_counter_ns();got=arms[k]();assert got==w['results'];trials[k].append(time.perf_counter_ns()-start)
    horizon.append({'case':name,'input_root':m.digest(sq),'result_root':m.digest(w),'repetitions':4,'trials_ns':trials,'median_ns':{k:int(statistics.median(v)) for k,v in trials.items()}})
  result={'schema':'mosaic.cgre.r4.search-court.v1','authority_effect':'NONE','binary_sha256':hashlib.sha256(a.binary.read_bytes()).hexdigest(),'cases':rows,'paths':paths,'bindings':bindings,'benchmarks':bench,'prepared_series':series,'reuse_horizon':horizon,'counts':{'models':len(cases),'search_results':len(rows),'native_comparisons':len(rows)*2,'path_occurrences':len(paths),'timing_trials':sum(sum(map(len,x['trials_ns'].values())) for x in bench+horizon),'prepared_series_comparisons':len(series)*2,'prepared_fresh_searches':sum(x['fresh_results']*2 for x in series)}};a.out.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(result['counts'],flush=True)
if __name__=='__main__':main()
