"""Proof-gated research optimization from a single declaration.
No production authority, no unverified graph rewrite may be selected.
"""
from pathlib import Path
from mcct_common import ROOT,need,read,dump,digest
from mcct_d.hlir import parse,render
from mcct_e.rewrite import proposals
from mcct_e.proof import Z3
from mcct_g.lower import PROFILES
from mcct_h.lower import VARIANTS
from mcct_h.rsc import select,POLICIES
from mcct.model import canonical,check_inputs
from .api import compile_hlir,measure,LoweringCache
from .cgre import build_engine,investigate
from .workloads import new_proposals
from .dependencies import bind

def optimize(raw,target,policy,training,private,z3,work,out):
    work=Path(work);out=Path(out);need(not work.exists() and not out.exists(),'NEW_WORK_AND_OUT');need(target in PROFILES and policy in POLICIES,'TARGET_POLICY');need(type(training) is list and 0<len(training)<=512 and len({canonical(v) for v in training})==len(training),'TRAINING_BUDGET');d=parse(raw);g=d['graph']
    for v in training:check_inputs(g,v)
    work.mkdir(parents=True);out.mkdir(parents=True);deps,binding=bind(private,work/'dependencies',('UCM','CGRE_CORE'));dump(out/'dependencies.json',binding);engine=build_engine(deps['CGRE_CORE'],work/'cgre-build',out/'engine-build');solver=Z3(z3);ps=proposals(g,depth=1,max_states=5,max_edges=4);direct=[{'graph':ps['graphs'][e['target']],'rule':e['rule'],'site':e['site']} for e in ps['edges'] if e['source']==0]+new_proposals(g);unique={};from mcct.model import root
    for r in direct:unique.setdefault(root(r['graph']),r)
    eligible=[('original',d,None)];proofs=[];pdir=out/'proposals';pdir.mkdir()
    for i,c in enumerate(list(unique.values())[:6]):
        name='candidate_'+str(i);r=investigate(name,g,c,solver,engine,pdir/name);proofs.append(r)
        if r['eligible']:eligible.append((name,parse(render(name,c['graph']).encode()),r))
    cache=LoweringCache(64);choices=[];obj={}
    for gi,(name,alt,proof) in enumerate(eligible):
        for vi,variant in enumerate(VARIANTS):
            key=name+'_'+variant.lower();o=compile_hlir(alt['canonical_hlir'].encode(),target,variant,cache=cache);m=measure(g,o['code'],target,training);obj[key]=o;choices.append({'choice':key,'symbol':'mcct_entry','variant':variant,'graph_root':alt['graph_root'],'semantic_gate':True,'query_sha256':proof['query_sha256'] if proof else None,'local_witness':True,'code_sha256':digest(o['code']),'train':m,'metrics':{'BYTES':len(o['code']),'TRAIN_STEPS':m['steps'],'MAX_TRAIN_STEPS':m['max_steps'],'REVISION_PENALTY':gi*len(VARIANTS)+vi}})
    s=select(read(ROOT/'contracts/realization-space.json'),{'source_root':d['graph_root']},target,policy,choices);o=obj[s['selected']];o['receipt'].update(source_graph_root=d['graph_root'],selection=s,graph_proofs=proofs,policy=policy);(out/'selected.o').write_bytes(o['object']);(out/'selected.text.bin').write_bytes(o['code']);dump(out/'receipt.json',o['receipt']);return o['receipt']

def optimize_gcc(raw,training,private,z3,work,out,profile='O2'):
    """Explicit size-only conventional driver. Native RSC contract is RISC-V-only.
    Select exact measured object only after CGRE + symbolic + fixture gates.
    """
    from mcct_f.gimple import emit
    from mcct.model import evaluate
    from .conventional import compile_module,functions
    from mcct_d.hlir import decode_outcome
    from mcct_common import sha
    work=Path(work);out=Path(out);need(not work.exists() and not out.exists(),'NEW_WORK_AND_OUT');d=parse(raw);g=d['graph'];need(type(training) is list and 0<len(training)<=512 and len({canonical(v) for v in training})==len(training),'TRAINING_BUDGET')
    for v in training:check_inputs(g,v)
    work.mkdir(parents=True);out.mkdir(parents=True);deps,binding=bind(private,work/'dependencies',('CGRE_CORE',));dump(out/'dependencies.json',binding);engine=build_engine(deps['CGRE_CORE'],work/'cgre-build',out/'engine-build');solver=Z3(z3);ps=proposals(g,depth=1,max_states=5,max_edges=4);direct=[{'graph':ps['graphs'][e['target']],'rule':e['rule'],'site':e['site']} for e in ps['edges'] if e['source']==0]+new_proposals(g);unique={};from mcct.model import root
    for r in direct:unique.setdefault(root(r['graph']),r)
    eligible=[('baseline',g,None)];proofs=[];pdir=out/'proposals';pdir.mkdir()
    for i,c in enumerate(list(unique.values())[:6]):
        name='candidate_'+str(i);r=investigate(name,g,c,solver,engine,pdir/name);proofs.append(r)
        if r['eligible']:eligible.append((name,c['graph'],r))
    results=[];symbol='mcct_entry';expected=[evaluate(g,v) for v in training]
    for name,gg,pr in eligible:
        dd=out/name;rec=compile_module(emit([(symbol,gg)]),'gimple',dd,symbols=[symbol],profile=profile);lib,func=functions(dd/'kernels.so',[(symbol,gg)]);observed=[]
        for v in training:
            val=func[symbol](*[v[k] for k in g['inputs']]);observed.append(decode_outcome(val if val<2**63 else val-2**64))
        need(observed==expected,'GCC_DRIVER_WITNESS');results.append({'choice':name,'graph_root':root(gg),'proof':pr,'bytes':rec['regions'][symbol]['size_bytes'],'object_sha256':rec['artifact_sha256'],'fixture_calls':len(training),'transcript_root':root(observed)})
    winner=min(results,key=lambda r:(r['bytes'],0 if r['choice']=='baseline' else 1,r['choice']));(out/'selected.o').write_bytes((out/winner['choice']/'kernels.o').read_bytes());need(sha(out/'selected.o')==winner['object_sha256'],'SELECTED_OBJECT');receipt={'schema':'mosaic.mcct.k.gcc-selection.v1','source_graph_root':d['graph_root'],'objective':'STATIC_SIZE_LOCAL_SELECTION','selected':winner['choice'],'selected_bytes':winner['bytes'],'selected_sha256':winner['object_sha256'],'candidates':results,'graph_proofs':proofs,'standing':'INFORMATION_ONLY','authority_effect':'NONE','g0':'CLOSED','nonclaims':['NOT_NATIVE_GCC_PATCH','NOT_NATIVE_RSC_FOR_X86','NO_RELEASE']};dump(out/'receipt.json',receipt);return receipt
