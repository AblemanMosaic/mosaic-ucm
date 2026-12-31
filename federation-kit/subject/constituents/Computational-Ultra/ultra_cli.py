"""Standalone read-only Ultra service. Use -B, in a fresh process, with a pinned source tree."""
import argparse,json,sys,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'vendor/semcrys/src'),str(ROOT)]
import ultra,atlas_b,retrieval
from VERIFY import verify
atlas_b.CONTRACTS['O054']=ultra.read(ROOT/'data/extension.json')
PINS=ultra.read(ROOT/'contracts/source-pins.json')
OPS=['discover','verify','show','get','search','rank','screen','compose','investigate']
def exact(x,ks):ultra.need(type(x) is dict and set(x)==set(ks),'ARGUMENTS')
def item(st,kind,key):
    r=st.by_id(kind,key);return {'address':ultra.address(st.meta,st.by_key[kind,key]),'record':r}
def screen(st,key,ctx):
    r=st.by_id('MOTIF',key);c=atlas_b.CONTRACTS[key]
    ultra.need((key=='O054' and c==ultra.read(ROOT/'data/extension.json')) or (key!='O054' and r['payload']['contract']==c),'CONTRACT_BINDING')
    return atlas_b.screen(key,ctx)
def invoke(st,op,a):
    if op=='discover':exact(a,[]);return {'version':'0.1.0a1','operations':OPS,'namespace':st.meta['namespace'],'snapshot_root':st.meta['root'],'registry_root':st.meta['registry_root'],'counts':st.meta['counts'],'rank_methods':['OVERLAP','BM25_BINARY'],'authority_effect':'NONE'}
    if op=='verify':exact(a,[]);return {'verified_records':len(st.all()),'counts':st.meta['counts'],'snapshot_root':st.meta['root'],'registry_root':st.meta['registry_root']}
    if op=='show':exact(a,['kind','key']);return item(st,a['kind'],a['key'])
    if op=='get':exact(a,['address']);return {'address':a['address'],'record':st.get(a['address'])}
    if op=='search':exact(a,['query','kind']);return [{'address':x,'record':st.get(x)} for x in st.search(a['query'],a['kind'])]
    if op in ('rank','investigate'):
        exact(a,['query','method','budget']+(['context','hints'] if op=='investigate' else []));ultra.need(a['method'] in ('OVERLAP','BM25_BINARY'),'RANK_METHOD_HELD');ultra.need(type(a['query']) is str and 0<len(a['query'])<=4096,'QUERY');ix=retrieval.Index(st.directory);ix.verify();order=retrieval.rank(ix,{},a['query'],a['method'],a['budget']);ultra.need(ix.rank(a['query'],a['method'])==ix.reference(a['query'],a['method'])==ix.list_rank(a['query'],a['method']),'RANK_ORACLE')
        if op=='rank':return [item(st,'MOTIF',k) for k in order]
        hints=a['hints'];ultra.need(type(hints) is list and len(hints)<=54 and len(set(hints))==len(hints) and all(k in ix.keys for k in hints),'HINT_ROSTER');atlas_b.normalize(a['context']);keys=list(dict.fromkeys(k for i in range(max(len(hints),len(order))) for k in (hints[i:i+1]+order[i:i+1])))[:a['budget']]
        return {'query':a['query'],'method':a['method'],'budget':a['budget'],'lexical_order':order,'authored_hints':hints,'rows':[{**item(st,'MOTIF',k),'origin':(['AUTHORED_LINK'] if k in hints else [])+(['LEXICAL_RANK'] if k in order else []),'screen':screen(st,k,a['context'])} for k in keys],'context_root':atlas_b.digest(a['context']),'CM1_admission':'NOT_ESTABLISHED','execution_authorized':False}
    if op=='screen':exact(a,['key','context']);return screen(st,a['key'],a['context'])
    if op=='compose':
        exact(a,['key','context']);r=st.by_id('RECIPE',a['key']);rec=r['payload'].get('recipe',r['payload']);atlas_b.normalize(a['context'])
        if 'id' not in rec: return {'recipe':a['key'],'disposition':'HELD_NONEXECUTABLE_RECIPE_RECORD','record_root':r['root'],'open_obligations':len(rec.get('obligations',[])),'obligations':rec.get('obligations',[]),'CM1_admission':'NOT_ESTABLISHED','execution_authorized':False}
        ultra.need(rec['id']==a['key'],'RECIPE_ID')
        for k in dict.fromkeys(s['motif'] for s in rec['stages']):screen(st,k,a['context'])
        return atlas_b.compose_record(rec,a['context'])
    raise ValueError('UNKNOWN_OPERATION')
def main():
    p=argparse.ArgumentParser();p.add_argument('operation',choices=OPS);p.add_argument('--args');p.add_argument('--manifest-sha256');a=p.parse_args();x=json.loads(Path(a.args).read_bytes()) if a.args else {};verify(expected_manifest=a.manifest_sha256)
    with ultra.Store(ROOT/'legend/v4','seekable') as st:
        ultra.need(st.meta['root']==PINS['snapshot_root'] and st.meta['registry_root']==PINS['registry_root'],'PARENT_ROOT_PIN');out=invoke(st,a.operation,x)
    print(json.dumps({'result':out,'legend_root':PINS['snapshot_root'],'standing':'INFORMATION_ONLY','authority_effect':'NONE','execution_authorized':False},sort_keys=True,allow_nan=False))
if __name__=='__main__':
    try:main()
    except (ValueError,KeyError,OSError,TypeError) as e:print(json.dumps({'standing':'REFUSED','authority_effect':'NONE','execution_authorized':False,'error':str(e)}),file=sys.stderr);raise SystemExit(2)
