"""Unified research CLI: explicit local qualification; no recipe dispatch or admission."""
import argparse,sys,platform,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from core import ROOT,Session,need,read,write,sha,now,envelope,D_NAME,D_SHA
import retrieval,experiment,custody
OPERATIONS=('discover','search','show','screen','compose','related','rank','verify','qualify','feedback','custody')

def qualify(inputs,output):
    out=Path(output);out.mkdir(parents=True,exist_ok=False)
    with Session(inputs,full=True) as s:
        start=now()
        with s.store('v3') as st:
            reader_ns=now()-start;d=retrieval.qualify(s,st);d['reader_setup_ns']=reader_ns;write(out/'discovery.json',d);print('discovery complete',flush=True)
            b=experiment.qualify(s);write(out/'transfer.json',b);write(out/'native-rsc.json',experiment.select_native(s,b,st.meta['root']));write(out/'native-impact.json',s.t.native_graph_impact())
        write(out/'inputs.json',{'pins':{**s.d.PIN,'D':[D_NAME,D_SHA]},'checks':s.checks,'source_preparation_ns':s.setup_ns,'host':{'python':sys.version,'platform':platform.platform()},'authority_effect':'NONE'});s.recheck();print('native selection and impact complete',flush=True)

def feedback(inputs,evidence,output):
    e=Path(evidence);out=Path(output);out.mkdir(parents=True,exist_ok=False)
    with Session(inputs) as s:
        u=s.u
        with s.store('v3') as st:old=st.all();parent=st.meta
        new=[];pins={name:sha(e/name) for name in ['discovery.json','transfer.json','native-rsc.json','native-impact.json','inputs.json']};need(pins==read(ROOT/'evidence/frozen-pins.json'),'FROZEN_EVIDENCE_REQUIRED');standing='HOST_BOUNDED_LOCAL_OBSERVATION_INFORMATION_ONLY'
        def add(kind,key,title,payload,refs=(),tags=(),status=standing):new.append(u.record(kind,key,title,payload,status,refs,tags))
        for source in read(ROOT/'data/research.json'):add('CLAIM','E/source/'+source['id'],source['title'],source,(),['research','retrieval'],source['standing'])
        d=read(e/'discovery.json');add('CLAIM','E/discovery','Matched-count lexical and graph discovery',{'evidence_file_sha256':pins['discovery.json'],'scope':'authored queries, not blind','index':d['index']},['D/discovery'],['retrieval','BM25','hybrid'])
        add('CLAIM','E/index','Rebuildable motif posting index',{'evidence_file_sha256':pins['discovery.json'],'metrics':d['index'],'nonclaim':'not general compressed bitmap superiority'},['O010','O008'])
        for b in read(e/'transfer.json'):
            key='E/'+b['domain']+'/'+b['case'];base={'input_root':b['input_root'],'updates':b['updates'],'evidence_file_sha256':pins['transfer.json'],'scope':b['scope']};add('SITUATION',key,key+' local fixture',base,['O054','O037']);add('CLAIM',key,'Exact local occurrence correspondence '+key,{**base,'qualification_ns':b['qualification']['total_ns'],'nonclaim':'no persistent reuse or current-use admission'},['O054','O037'])
            for k,a in b['arms'].items():add('COST',key+'/'+k,'Measured '+k+' '+key,{**base,'median':a['median'],'measurement_kind':'LOCAL_PERF_COUNTER_NS','witness_profile':k},[key,'O037','O054'])
        add('ANTIPATTERN','E/AP01','Graph discovery incurs additional preparation and screening costs',{'evidence_file_sha256':pins['discovery.json'],'universal_exclusion':False,'scope':'authored relevance; use matched prefix'},['D/discovery','E/discovery'])
        add('ANTIPATTERN','E/AP02','Local expected witnesses do not substitute for fresh independent observation',{'evidence_file_sha256':pins['transfer.json'],'universal_exclusion':False,'scope':'local pure projection; no persistent verification reuse'},['O037','O054'])
        add('CLAIM','E/native-selection','Native UCM local witness profile selection',{'evidence_file_sha256':pins['native-rsc.json'],'scope':'separate fresh and local-expected rosters, no admission'},['O039','O037'])
        m,build=s.builder().build_version(out/'v4',old+new,parent['root'],parent['leg_sha256']);mapping=u.translation(parent,m);need(len(mapping['rows'])==len(old) and all(x['state']=='UNCHANGED' and not x['reuse_authorized'] for x in mapping['rows']),'TRANSLATION');u.write(out/'translation-v3-v4.json',mapping);write(out/'feedback.json',{'parent_root':parent['root'],'successor_root':m['root'],'prior_count':len(old),'appended_count':len(new),'count':len(old)+len(new),'counts':m['counts'],'build':build,'evidence_pins':pins,'authority_effect':'NONE'});s.recheck();print('legend',len(old),len(new),len(old)+len(new),flush=True)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('operation',choices=OPERATIONS);p.add_argument('--inputs');p.add_argument('--query');p.add_argument('--kind');p.add_argument('--key');p.add_argument('--context');p.add_argument('--output');p.add_argument('--evidence');p.add_argument('--kit');p.add_argument('--method',choices=retrieval.METHODS,default='BM25_BINARY');p.add_argument('--budget',type=int,default=8);p.add_argument('--version',choices=['v3','v4'],default='v4');a=p.parse_args(argv)
    if a.operation=='discover':result={'operations':OPERATIONS,'active_legend':'v4','execution_species':'CEIR','umbrella':'PEIR','physical_execution':'PhysEIR','native_dispatch':False};print(json.dumps(envelope(result),indent=2));return
    need(a.inputs,'INPUTS_REQUIRED')
    if a.operation=='qualify':need(a.output,'OUTPUT_REQUIRED');qualify(a.inputs,a.output);return
    if a.operation=='feedback':need(a.output,'OUTPUT_REQUIRED');feedback(a.inputs,a.evidence or ROOT/'evidence',a.output);return
    if a.operation=='custody':need(a.output,'OUTPUT_REQUIRED');custody.bind(a.inputs,a.output,a.kit);return
    with Session(a.inputs,full=a.operation=='rank' and a.method=='HYBRID') as s,s.store(a.version) as st:
        if a.operation=='search':need(a.query,'QUERY_REQUIRED');result=[{'address':x,'record':st.get(x)} for x in st.search(a.query,a.kind)]
        elif a.operation=='rank':
            need(a.query,'QUERY_REQUIRED');ix=retrieval.Index(st.directory);nav=retrieval.navigation(s.d.projection(st)[0]) if a.method=='HYBRID' else {};keys=retrieval.rank(ix,nav,a.query,a.method,a.budget);result=[{'address':s.u.address(st.meta,st.by_key['MOTIF',k]),'record':st.by_id('MOTIF',k)} for k in keys]
        elif a.operation=='verify':result={'verified_records':len(st.all()),'legend_root':st.meta['root'],'mode':'seekable','source_checks':s.checks}
        else:
            need(a.key,'KEY_REQUIRED')
            if a.operation=='screen':need(a.context,'CONTEXT_REQUIRED');result=s.screen(st,a.key,read(a.context))
            elif a.operation=='compose':need(a.context,'CONTEXT_REQUIRED');result=s.compose(st,a.key,read(a.context))
            else:
                need(a.kind,'KIND_REQUIRED');r=st.by_id(a.kind,a.key);result={'record':r,'address':s.u.address(st.meta,st.by_key[a.kind,a.key])}
                if a.operation=='related':result['hints']=[s.u.address(st.meta,x) for x in st.directory if x['key'] in r['refs']];result['hint_standing']='LOCATOR_HINTS_NOT_ENTAILMENT'
        print(json.dumps(envelope(result),ensure_ascii=False,indent=2))
if __name__=='__main__':
    try:main()
    except (ValueError,KeyError,OSError) as exc:
        print(json.dumps({'standing':'REFUSED','authority_effect':'NONE','execution_authorized':False,'error':str(exc)}),file=sys.stderr);raise SystemExit(2)
