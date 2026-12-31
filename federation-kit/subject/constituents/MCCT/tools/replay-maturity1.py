#!/usr/bin/env python3
"""Run the Turn 1 reference and witness corpus; separate reviewed inputs only."""
import argparse,collections,concurrent.futures,hashlib,json,subprocess,sys,zipfile
from pathlib import Path,PurePosixPath
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mcct_semantics import reference
from mcct_semantics.service import qualify,verify,prepare_compilers,write,ROOT,filehash
from mcct_semantics.evidence import BOUNDARY

def need(p,reason):
    if not p:raise ValueError(reason)
def arena_case(k,b,st,v):return {'case':k,'input_hex':b.hex(),'expected':{'status':st,'output_hex':v.hex()}}
def datasets(stage,handoff,work):
    if stage in ('scalar','all'):
        from mcct_d.corpus import generate
        for row in generate()['rows']:
            n=row['declaration']['computation'];yield 'scalar',n,(ROOT/'fixtures/hlir'/(n+'.hlir')).read_bytes(),[{'case':str(i),**v} for i,v in enumerate(row['cases'])]
    if stage in ('structured','all'):
        from mosaic_mcct.hlir2.fixtures import cases,oracle
        from mosaic_mcct.hlir2.portable.campaign import upper_inputs,SOURCE
        for p in sorted((ROOT/'fixtures/hlir2').glob('*.hlir')):
            yield 'structured',p.stem,p.read_bytes(),[{'case':str(i),'inputs':v,'expected':oracle(p.stem,v)} for i,v in enumerate(cases(p.stem))]
        yield 'structured',SOURCE.stem,SOURCE.read_bytes(),[{'case':str(i),'inputs':v,'expected':{'status':'OK','value':list(bytes(v['buf']).upper())}} for i,v in enumerate(upper_inputs())]
    if stage in ('arena','all'):
        from mosaic_mcct.selfhost3.fixtures import sources,cases
        groups=collections.defaultdict(list)
        for n,k,b,st,v in cases():groups[n].append(arena_case(k,b,st,v))
        for n,raw,_ in sources():yield 'arena',n,raw,groups[n]
    if stage in ('reviewer','all'):
        need(handoff is not None,'REVIEWER_HANDOFF_REQUIRED');pins=json.loads((ROOT/'spec/maturity-turn1-inputs.json').read_bytes())['inputs'];need(filehash(handoff)==pins['baseline_handoff_sha256'],'HANDOFF_PIN')
        d=work/'reviewer-input';d.mkdir();c=d/'corpus';c.mkdir()
        with zipfile.ZipFile(handoff) as z:
            for name in z.namelist():
                p=PurePosixPath(name);parts=p.parts
                if name.endswith('/') or 'corpus' not in parts or not any(part=='corpus-r001' for part in parts):continue
                # Only exact reviewer corpus leaf files, not host logs or private dependencies.
                q=PurePosixPath(*parts[parts.index('corpus-r001')+1:]);need(q.parts and '..' not in q.parts and not q.is_absolute(),'CORPUS_PATH');dest=c.joinpath(*q.parts);dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(z.read(name))
            if not (c/'MANIFEST.sha256').exists():
                # Identify the exact manifest by its pinned content, then copy its subtree.
                m=next(n for n in z.namelist() if n.endswith('/MANIFEST.sha256') and hashlib.sha256(z.read(n)).hexdigest()==pins['reviewer_manifest_sha256']);prefix=m.rsplit('/',1)[0]+'/'
                for n in z.namelist():
                    if n.startswith(prefix) and not n.endswith('/'):
                        q=PurePosixPath(n[len(prefix):]);need(q.parts and '..' not in q.parts and not q.is_absolute(),'CORPUS_PATH');f=c.joinpath(*q.parts);f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(z.read(n))
            n=next(n for n in z.namelist() if n.endswith('/t8_oracle.py'));o=d/'oracle.py';o.write_bytes(z.read(n))
        need(filehash(c/'MANIFEST.sha256')==pins['reviewer_manifest_sha256'] and filehash(o)==pins['reviewer_oracle_sha256'],'CORPUS_PINS')
        for line in (c/'MANIFEST.sha256').read_text().splitlines():
            h,n=line.split(maxsplit=1);p=PurePosixPath(n.lstrip('*'));need(not p.is_absolute() and '..' not in p.parts and filehash(c/p)==h,'CORPUS_MEMBER')
        dest=d/'generated';r=subprocess.run([sys.executable,'-B',str(o),str(c),str(dest)],capture_output=True,timeout=60);(d/'oracle.stdout').write_bytes(r.stdout);(d/'oracle.stderr').write_bytes(r.stderr);need(r.returncode==0,'ORACLE')
        rows=collections.defaultdict(list)
        for r in json.loads((dest/'expected.json').read_bytes())['cases']:
            b=(dest/'inputs'/r['program']/(r['case']+'.bin')).read_bytes();need(hashlib.sha256(b).hexdigest()==r['input_sha256'],'REVIEWER_INPUT');rows[r['program']].append(arena_case(r['case'],b,r['status'],bytes.fromhex(r['output_hex'])))
        for n,cs in sorted(rows.items()):yield 'reviewer',n,(c/'programs'/(n+'.hlir')).read_bytes(),cs

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--stage',choices=('all','scalar','structured','arena','reviewer'),default='all');p.add_argument('--reviewer-handoff',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--jobs',type=int,default=4);p.add_argument('--authorize-fixture-execution',action='store_true',required=True);a=p.parse_args();d=a.out.resolve();need(not d.exists() and ROOT not in d.parents and d!=ROOT,'NEW_OUTPUT');need(1<=a.jobs<=8,'JOBS');d.mkdir(parents=True);rows=list(datasets(a.stage,a.reviewer_handoff,d));compilers=prepare_compilers(d/'bootstrap') if any(g in ('arena','reviewer') for g,*_ in rows) else None
    def one(row):
        g,n,raw,cases=row;dest=d/g/n
        try:
            q=qualify(raw,cases,dest,compilers=compilers,authorized=True);v=verify(dest);return {'group':g,'module':n,'cases':len(cases),'summary':q,'passive':v}
        except Exception as e:return {'group':g,'module':n,'cases':len(cases),'error':type(e).__name__+':'+str(e),'status':'HELD'}
    result=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.jobs) as pool:
        for r in pool.map(one,rows):result.append(r);print(json.dumps({'group':r['group'],'module':r['module'],'cases':r['cases'],'status':r.get('summary',{}).get('status',r.get('status')),'error':r.get('error')},sort_keys=True),flush=True)
    controls=[]
    if compilers:
        from mosaic_mcct.selfhost3.fixtures import invalid_sources
        bad=[('inherited-'+n,b) for n,b in invalid_sources()] if a.stage in ('arena','all') else []
        if a.stage in ('reviewer','all'):bad.extend(('reviewer-'+p.stem,p.read_bytes()) for p in sorted((d/'reviewer-input/corpus/refusals').glob('*.hlir')))
        for n,b in bad:
            row={'name':n,'source_hex':b.hex(),'outcomes':{}}
            try:reference.parse(b);row['reference']='ACCEPTED'
            except reference.SourceError as e:row['reference']='REFUSED';row['reason']=str(e)
            for k,r in compilers.items():
                q=subprocess.run([r['path']],input=b,capture_output=True,timeout=30,env={'PATH':'/nonexistent','LC_ALL':'C'},cwd=d);row['outcomes'][k]={'status':q.returncode,'output_hex':q.stdout.hex(),'stderr_hex':q.stderr.hex()}
            row['pass']=row['reference']=='REFUSED' and all(x=={'status':10,'output_hex':'','stderr_hex':''} for x in row['outcomes'].values());controls.append(row)
    counts=collections.Counter();lane_counts=collections.Counter();groups=collections.defaultdict(collections.Counter)
    for r in result:
        group=groups[r['group']];group['modules']+=1;group['cases']+=r['cases'];q=r.get('summary')
        if q is None:counts['MODULE_HELD']+=r['cases'];group['MODULE_HELD']+=r['cases'];continue
        counts.update(q['counts']);group.update(q['counts']);lane_counts[r['group']]+=r['passive']['lanes']*r['cases']
    write(d/'modules.json',result);write(d/'source-controls.json',controls);summary={'schema':'mcct.maturity1.summary.v1','modules':len(result),'cases':sum(r['cases'] for r in result),'counts':dict(counts),'groups':{g:dict(c) for g,c in groups.items()},'recorded_lane_observations':dict(lane_counts),'source_controls':len(controls),'source_controls_pass':sum(r['pass'] for r in controls),'passive_modules':sum('passive' in r for r in result),'status':'PASS_BOUNDED' if set(counts)=={'MATCH_BOUNDED'} and all(r['pass'] for r in controls) else 'HELD_OR_DISAGREEMENT',**BOUNDARY};write(d/'summary.json',summary);print(json.dumps(summary,sort_keys=True),flush=True);return 0 if summary['status']=='PASS_BOUNDED' else 3
if __name__=='__main__':sys.exit(main())
