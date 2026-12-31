#!/usr/bin/env python3
"""Pinned, offline research lineage; no authority, replayed external effects or publication."""
import sys,argparse,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mcct_substrate6r5 import model as m,campaign as c

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='op',required=True);s.add_parser('discover')
    for op in ('qualify','verify'):
        q=s.add_parser(op);q.add_argument('--out' if op=='qualify' else '--evidence',type=Path,required=True)
        for a in ('parent-evidence','parent-bundle','supplementary','private','atlas','aclab','ultra'):q.add_argument('--'+a,type=Path,required=True)
    q=s.add_parser('restore');q.add_argument('--evidence',type=Path,required=True);q.add_argument('--revision',choices=['R004','R005'],required=True);q.add_argument('--out',type=Path,required=True)
    q=s.add_parser('history');q.add_argument('--evidence',type=Path,required=True)
    q=s.add_parser('lookup');q.add_argument('--evidence',type=Path,required=True);q.add_argument('--revision',choices=['R004','R005'],required=True);q.add_argument('--path',required=True)
    a=p.parse_args()
    if a.op=='discover':v=json.loads((m.ROOT/'spec/maturity6r5-abi.json').read_bytes())
    elif a.op in ('history','lookup','restore'):
        l=m.open_lineage(a.evidence);boundary={'standing':'EVIDENCE_ONLY_NOT_AUTHORIZED_FOR_CONSUMPTION','authority_effect':'NONE'}
        if a.op=='history':v={'head':l['head'],'revisions':[{k:v for k,v in r.items() if k!='state_index'}|{'member_count':len(r['state_index'])} for r in l['revisions']],**boundary}
        else:
            r=next(x for x in l['revisions'] if x['id']==a.revision);store=m.CAS(a.evidence/'cas')
            if a.op=='lookup':
                m.path_ok(a.path);ref=r['state_index'][a.path];raw=store.get(ref);v={'revision_root':r['revision_root'],'path':a.path,'blob':m.blob(raw),**boundary}
            else:
                files=store.restore(r['state_index']);m.materialize(files,c.external(a.out));v={'restored_files':len(files),'revision_root':r['revision_root'],**boundary}
    else:v=(c.qualify if a.op=='qualify' else c.verify)(a.out if a.op=='qualify' else a.evidence,a.parent_evidence,a.parent_bundle,a.supplementary,a.private,a.atlas,a.aclab,a.ultra)
    print(json.dumps(v,sort_keys=True,indent=2))
if __name__=='__main__':
    try:main()
    except (ValueError,OSError,KeyError,TypeError) as e:print('REFUSED:',str(e),file=sys.stderr);raise SystemExit(2)
