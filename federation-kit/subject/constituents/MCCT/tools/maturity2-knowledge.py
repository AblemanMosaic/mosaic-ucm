#!/usr/bin/env python3
"""Pinned Atlas and ACLab receiver, isolated from UCM imports. No recipe dispatch."""
import sys,json,subprocess,os
from pathlib import Path
atlas,aclab,cgre,inputs,graph,out=map(Path,sys.argv[1:]);out.mkdir();sys.path.insert(0,str(atlas/'src'))
from core import Session,read,write
import retrieval
with Session(inputs,full=False) as s,s.store('v4') as st:
    records=st.all();assert len(records)==803
    # The ranking is a research hint. Explicit authored motif bindings are retained
    # independently of whether ranking retrieves them in the first eight.
    ix=retrieval.Index(st.directory);keys=retrieval.rank(ix,{},'pipeline fusion receipt canonical serialization hash', 'BM25_BINARY',8)
    chosen={}
    for k in ('O024','O033','O035','O039','O049'):
        v=st.by_id('MOTIF',k);chosen[k]=v
    # Screen the actual fusion motif against an empty context first, then a
    # narrowly declared context. No asserted obligations without observed basis.
    c=chosen['O024']['payload']['contract'];print('fusion contract fields',list(c),flush=True)
    ctx={'facts':[]};example=read(atlas/'data/screen-example.json')
    # preserve required envelope metadata from the authored example, remove facts
    ctx={'id':'MCCT.T2.PRE_SCREEN','subject_root':__import__('hashlib').sha256(graph.read_bytes()).hexdigest(),'facts':[]}
    screens={k:s.screen(st,k,ctx) for k in ('O024','O039','O049')}
    result={'legend_root':st.meta['root'],'records_verified':len(records),'ranked_hints':keys,'motifs':chosen,'screens':screens,'standing':'RESEARCH_HINTS_NOT_ADMITTED','authority_effect':'NONE'}
write(out/'legend.json',result)
sys.path[:0]=[str(aclab/'src'),str(cgre/'src')]
from mosaic_aclab.core import root,independent,check,query,verify_query
from mosaic_aclab.applicability import features_v2,prepare_problem
from mosaic_aclab.realizations import run
q=json.loads(graph.read_bytes());p=prepare_problem(q,root(q));a=independent(q);b,w=run(q,'CGRE_PYTHON_SELECTIVE');assert a==b
ck=check(q,b,p.problem_root);r=query(q,0,0,len(q['vertices'])-1);vr=verify_query(q,r,p.problem_root,root(r))
write(out/'aclab.json',{'problem_root':p.problem_root,'features':features_v2(q),'feature_key':p.feature_key,'vertices':len(q['vertices']),'edges':len(q['revisions'][0]),'rows_checked':len(q['vertices']),'physical_rows':w,'observation_root':root(a),'correspondence':ck,'query':r,'query_verification':vr,'optimization_selection':'HELD_NO_MATCHED_RECEIPT_TRAINING_POLICY','authority_effect':'NONE'})
