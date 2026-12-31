"""One front door for the consolidated source tree."""
import argparse,json,sys
from pathlib import Path
from mcct_common import ROOT,read,dump,need
from mcct_d.hlir import parse
from mcct.model import evaluate
from . import api
from .dependencies import bind

def main(argv=None):
    p=argparse.ArgumentParser(prog='mcct');sp=p.add_subparsers(dest='op',required=True)
    for name in ('discover','workloads','status','atlas','ecosystem'):sp.add_parser(name)
    def sub(name,source=True):
        s=sp.add_parser(name)
        if source:s.add_argument('--source',required=True,type=Path)
        return s
    sub('parse');s=sub('evaluate');s.add_argument('--values',type=Path,required=True)
    sub('hlir2-parse');s=sub('hlir2-run');s.add_argument('--values',type=Path,required=True)
    s=sub('hlir2-compose');s.add_argument('--private',type=Path);s.add_argument('--work',type=Path)
    s=sub('hlir2-emit-llvm');s.add_argument('--out',type=Path,required=True)
    s=sub('hlir2-compile-ucl');s.add_argument('--private',type=Path,required=True);s.add_argument('--work',type=Path,required=True);s.add_argument('--out',type=Path,required=True);s.add_argument('--values',type=Path)
    s=sub('emit');s.add_argument('--format',required=True,choices=('llvm','gimple','mlir','ucl'));s.add_argument('--private',type=Path);s.add_argument('--work',type=Path);s.add_argument('--out',type=Path)
    def target(s):s.add_argument('--target',required=True,choices=api.PROFILES)
    def selection(s):target(s);s.add_argument('--training',type=Path,required=True);s.add_argument('--policy',choices=api.POLICIES,required=True);s.add_argument('--private',type=Path,required=True);s.add_argument('--work',type=Path,required=True);s.add_argument('--out',type=Path,required=True)
    s=sub('hlir2-compile-direct');target(s);s.add_argument('--values',type=Path);s.add_argument('--out',type=Path,required=True)
    s=sub('hlir2-emit-executable');target(s);s.add_argument('--values',type=Path,required=True);s.add_argument('--out',type=Path,required=True)
    s=sub('hlir2-compile-portable');s.add_argument('--target',choices=('x86_64_sysv','aarch64_aapcs64'),required=True);s.add_argument('--out',type=Path,required=True);s.add_argument('--values',type=Path)
    s=sub('hlir2-emit-upper-app',False);s.add_argument('--out',type=Path,required=True)
    sub('sh1-parse');s=sub('sh1-run');s.add_argument('--input',type=Path,required=True)
    s=sub('sh1-emit');s.add_argument('--out',type=Path,required=True)
    s=sub('sh2-seed',False);s.add_argument('--out',required=True,type=Path)
    s=sub('substrate1-pack',False);s.add_argument('--projection',type=Path,required=True);s.add_argument('--expected-sha256',required=True);s.add_argument('--out',type=Path,required=True)
    s=sub('substrate1-decode',False);s.add_argument('--result',type=Path,required=True);s.add_argument('--expected-sha256',required=True);s.add_argument('--expected-result',type=int,required=True)
    sub('substrate1-inventory',False)
    sub('substrate2-inventory',False)
    for name in ('substrate3-inventory','substrate3-plan','substrate3-preflight'):sub(name,False)
    s=sub('substrate3-replay',False)
    for name in ('private','parent-history','work','out'):s.add_argument('--'+name,type=Path,required=True)
    s.add_argument('--authorize-fixture-execution',action='store_true',required=True)
    s=sub('substrate2-pack',False);s.add_argument('--kind',choices=('canonical','ucl_lower','rsc','graph'),required=True);s.add_argument('--request',type=Path,required=True);s.add_argument('--out',type=Path,required=True);s.add_argument('--private',type=Path);s.add_argument('--work',type=Path)
    s=sub('substrate2-decode',False);s.add_argument('--kind',choices=('rsc','graph'),required=True);s.add_argument('--binding',type=Path,required=True);s.add_argument('--result',type=Path,required=True)
    s=sub('sh3-seed',False);s.add_argument('--variant',choices=('baseline','compact','prefix_eager','prefix_scan'),required=True);s.add_argument('--out',required=True,type=Path)
    s=sub('sh2-reference-trace');s.add_argument('--out',required=True,type=Path)
    s=sub('sh1-compose');s.add_argument('--private',type=Path,required=True);s.add_argument('--work',type=Path,required=True)
    s=sub('bootstrap-emit',False);s.add_argument('--kind',required=True,choices=('encoder','chain'));s.add_argument('--out',type=Path,required=True)
    s=sub('bootstrap-plan');s.add_argument('--out',type=Path,required=True)
    s=sub('bootstrap-pack',False);s.add_argument('--kind',required=True,choices=('encoder','chain'));s.add_argument('--records',type=Path,required=True);s.add_argument('--out',type=Path,required=True)
    s=sub('hlir2-effect-plan',False);s.add_argument('--data-hex',required=True);s.add_argument('--byte-limit',type=int,required=True);s.add_argument('--output-limit',type=int,required=True);s.add_argument('--capability',action='append',default=[])
    s=sub('compile');target(s);s.add_argument('--variant',choices=api.VARIANTS,default='BASELINE');s.add_argument('--values',type=Path);s.add_argument('--out',type=Path,required=True)
    s=sub('select');selection(s)
    s=sub('optimize');selection(s);s.add_argument('--z3',type=Path,required=True)
    s=sub('optimize-gcc');s.add_argument('--training',type=Path,required=True);s.add_argument('--private',type=Path,required=True);s.add_argument('--z3',type=Path,required=True);s.add_argument('--work',type=Path,required=True);s.add_argument('--out',type=Path,required=True);s.add_argument('--profile',default='O2',choices=('O0','O2','O3','Os'))
    s=sub('prove');s.add_argument('--candidate',type=Path,required=True);s.add_argument('--z3',type=Path,required=True)
    s=sub('lift',False);target(s);s.add_argument('--arity',required=True,type=int);s.add_argument('--region',required=True,type=Path);s.add_argument('--source',type=Path);s.add_argument('--z3',type=Path)
    s=sub('compile-conventional');s.add_argument('--format',required=True,choices=('gimple','llvm','wasm'));s.add_argument('--out',required=True,type=Path);s.add_argument('--profile',default='O2',choices=('O0','O2','O3','Os'))
    a=p.parse_args(argv);op=a.op;raw=a.source.read_bytes() if getattr(a,'source',None) else None
    def save(o,d):
        d.mkdir(parents=True,exist_ok=False);(d/'entry.o').write_bytes(o['object']);(d/'entry.text.bin').write_bytes(o['code']);dump(d/'receipt.json',o['receipt']);return o['receipt']
    if op=='discover':
        r=api.discover();r['operations']+=['status','atlas','ecosystem','optimize','compile-conventional','optimize-gcc'];r['maturity_turn1']={'witness_cli':'tools/hlir-witness.py','spec':'spec/witness-abi.json','semantics':'docs/HLIR-SEMANTICS.md','standing':'INFORMATION_ONLY'}
    elif op=='status':r=read(ROOT/'spec/status.json')
    elif op=='workloads':from .workloads import rows;r=rows()
    elif op=='atlas':
        from mcct.atlas import SEEDS
        r={'standing':'INFORMATION_ONLY','authority_effect':'NONE','seeds':[{'id':i,'title':t,'inputs':a,'source':x,'candidate':y,'guard':g} for i,t,a,x,y,g in SEEDS],'history':'Historical transfer observations reside in the separate evidence/history archive.'}
    elif op=='ecosystem':r=read(ROOT/'atlas/ecosystem.json')
    elif op in ('substrate3-inventory','substrate3-plan','substrate3-preflight'):
        from .substrate3.handoff import inventory,receiver_plan,host_preflight
        r={'substrate3-inventory':inventory,'substrate3-plan':receiver_plan,'substrate3-preflight':host_preflight}[op]()
    elif op=='substrate3-replay':
        from .substrate3.campaign import campaign
        need(a.authorize_fixture_execution,'SS3_OPERATOR_OPT_IN');r=campaign(a.private,a.parent_history,a.work,a.out)
    elif op=='substrate2-inventory':r=read(ROOT/'spec/substrate2-abi.json')
    elif op=='substrate2-pack':
        from .substrate2.api import pack_request,load_request
        from mcct_common import digest
        if a.kind in ('ucl_lower','rsc'):
            need(a.private and a.work,'PINNED_UCM_REQUIRED');bind(a.private,a.work,('UCM',))
        raw=a.request.read_bytes();wire,binding=pack_request(a.kind,load_request(raw));d=a.out.resolve();need(ROOT!=d and ROOT not in d.parents,'OUTPUT_OUTSIDE_SOURCE');d.mkdir(parents=True,exist_ok=False);(d/'request.bin').write_bytes(wire);dump(d/'binding.json',binding);r={'schema':'mosaic.mcct.substrate2.request.v1','kind':a.kind,'source_request_sha256':digest(raw),'request_sha256':digest(wire),'binding_sha256':digest((d/'binding.json').read_bytes()),'standing':'INFORMATION_ONLY','authority_effect':'NONE'};dump(d/'receipt.json',r)
    elif op=='substrate2-decode':
        from .substrate2.api import decode_rsc,decode_graph
        b=read(a.binding);data=a.result.read_bytes();r=decode_rsc(data,b['contract'],b['candidates']) if a.kind=='rsc' else decode_graph(data,b);r.update(standing='INFORMATION_ONLY',authority_effect='NONE')
    elif op=='substrate1-inventory':r=read(ROOT/'spec/substrate1-source-surfaces.json')
    elif op=='substrate1-pack':
        from .substrate1.api import pack_projection
        from mcct_common import digest
        b=pack_projection(a.projection.read_bytes(),a.expected_sha256);d=a.out.resolve();need(ROOT not in d.parents and ROOT!=d,'OUTPUT_OUTSIDE_SOURCE');d.mkdir(parents=True,exist_ok=False);(d/'request.bin').write_bytes(b);r={'schema':'mosaic.mcct.substrate1.request.v1','projection_sha256':a.expected_sha256,'request_sha256':digest(b),'authority_effect':'NONE','standing':'INFORMATION_ONLY'};dump(d/'receipt.json',r)
    elif op=='substrate1-decode':
        from .substrate1.api import decode_result
        r=decode_result(a.result.read_bytes(),a.expected_sha256,a.expected_result)
    elif op=='sh3-seed':
        o=api.selfhost3_seed(a.variant);d=a.out.resolve();need(d!=ROOT and ROOT not in d.parents,'OUTPUT_OUTSIDE_SOURCE');d.mkdir(parents=True,exist_ok=False)
        (d/'compiler.elf').write_bytes(o['elf']);(d/'compiler.hlir').write_bytes(o['source']);(d/'compiler.text.bin').write_bytes(o['code']);r=o['receipt'];dump(d/'receipt.json',r)
    elif op in ('sh2-seed','sh2-reference-trace'):
        o=api.selfhost2_seed() if op=='sh2-seed' else api.selfhost2_inspect_reference(raw);d=a.out.resolve();need(d!=ROOT and ROOT not in d.parents,'OUTPUT_OUTSIDE_SOURCE');d.mkdir(parents=True,exist_ok=False)
        if op=='sh2-seed':(d/'compiler.elf').write_bytes(o['elf']);(d/'compiler.hlir').write_bytes(o['source']);(d/'compiler.text.bin').write_bytes(o['code'])
        else:(d/'typed.bin').write_bytes(o['typed'])
        r=o['receipt'];dump(d/'receipt.json',r)
    elif op=='sh1-parse':r=api.selfhost_parse(raw)
    elif op=='sh1-run':
        from .selfhost.model import STATUSES
        r=api.selfhost_run(raw,a.input.read_bytes());r={**r,'output':r['output'].hex(),'output_encoding':'hex','reason':STATUSES[r['status']],'standing':'INFORMATION_ONLY','authority_effect':'NONE'}
    elif op=='sh1-emit':
        o=api.selfhost_emit(raw);d=a.out.resolve();need(d!=ROOT and ROOT not in d.parents,'OUTPUT_OUTSIDE_SOURCE');d.mkdir(parents=True,exist_ok=False);(d/'entry.elf').write_bytes(o['elf']);(d/'entry.text.bin').write_bytes(o['code']);r=o['receipt'];dump(d/'receipt.json',r)
    elif op=='sh1-compose':r=api.selfhost_compose(raw,a.private,a.work)
    elif op=='hlir2-parse':
        from .hlir2.model import parse as parse2
        r=parse2(raw)
    elif op=='hlir2-run':
        from .hlir2.model import execute as execute2
        r=execute2(raw,read(a.values))
    elif op=='hlir2-compose':
        if a.private or a.work:
            need(a.private and a.work,'PINNED_UCM_REQUIRED');bind(a.private,a.work,('UCM',))
            from .hlir2.governance import compile_obligations
            r=compile_obligations(raw)
        else:
            from .hlir2.model import composition
            r=composition(raw)
    elif op=='hlir2-emit-llvm':
        from .hlir2.llvm import emit as emit2
        from llvmlite import binding
        llvm,r=emit2(raw);binding.parse_assembly(llvm).verify();a.out.mkdir(parents=True,exist_ok=False);(a.out/'entry.ll').write_text(llvm);dump(a.out/'abi.json',r)
    elif op=='hlir2-compile-ucl':
        from .hlir2.ucl import compile_bound,run_bound
        from .hlir2.model import parse as parse2
        u=bind(a.private,a.work,('UCM',))[0]['UCM'];b,c=compile_bound(raw,u)
        from uclsh.canonical import canonical_bytes
        from uclsh.vm import Machine
        from mcct_common import digest
        a.out.mkdir(parents=True,exist_ok=False);(a.out/'module.ucl.json').write_bytes(b);ab=canonical_bytes(c);(a.out/'compiled.json').write_bytes(ab);r={'ir_root':parse2(raw)['ir_root'],'artifact_sha256':digest(ab),'diverse_compiler_equal':True,'standing':'INFORMATION_ONLY','authority_effect':'NONE'}
        if a.values:r['outcome']=run_bound(raw,read(a.values),Machine(c))
        dump(a.out/'receipt.json',r)
    elif op=='hlir2-compile-direct':
        from .hlir2.native.lower import compile_hlir2
        from .hlir2.native.machine import Machine,flatten,outcome
        from .hlir2.model import evaluate as reference
        o=compile_hlir2(raw,a.target);r=o['receipt'];abi=o['abi'];d=a.out.resolve();need(ROOT not in d.parents and d!=ROOT,'OUTPUT_OUTSIDE_SOURCE');d.mkdir(parents=True,exist_ok=False)
        if a.values:
            v=read(a.values);w=Machine(o['code'],a.target,stack_bytes=r['stack_bytes']).run(flatten(abi,v),abi['input_words'],abi['output_words']);expected=reference(raw,v);need(outcome(abi,w['status_code'],w['words'])==expected,'DIRECT_WITNESS_DIVERGENCE');r['witness']=w;r['expected']=expected
        (d/'entry.o').write_bytes(o['object']);(d/'entry.text.bin').write_bytes(o['code']);dump(d/'abi.json',abi);dump(d/'execution-ir.json',o['execution_ir']);dump(d/'receipt.json',r)
    elif op=='hlir2-emit-executable':
        from .hlir2.native.executable import build_fixture,execute_fixture
        from .hlir2.model import evaluate as reference
        v=read(a.values);o=build_fixture(raw,a.target,v);w=execute_fixture(o);need(w['outcome']==reference(raw,v),'FIXTURE_WITNESS_DIVERGENCE');d=a.out.resolve();need(ROOT not in d.parents and d!=ROOT,'OUTPUT_OUTSIDE_SOURCE');d.mkdir(parents=True,exist_ok=False);(d/'fixture.elf').write_bytes(o['elf']);dump(d/'abi.json',o['abi']);r={**o['receipt'],'witness':w};dump(d/'receipt.json',r)
    elif op=='hlir2-compile-portable':
        from .hlir2.portable.lower import compile_portable
        from .hlir2.native.machine import flatten,outcome
        from .hlir2.model import evaluate as reference
        from mcct_common import env
        import subprocess
        o=compile_portable(raw,a.target);abi=o['abi'];r=dict(o['receipt']);d=a.out.resolve();need(ROOT not in d.parents and d!=ROOT,'OUTPUT_OUTSIDE_SOURCE');d.mkdir(parents=True,exist_ok=False)
        (d/'entry.o').write_bytes(o['object']);(d/'entry.text.bin').write_bytes(o['code']);dump(d/'abi.json',abi);dump(d/'execution-ir.json',o['execution_ir'])
        if a.values:
            v=read(a.values);words=flatten(abi,v);expected=reference(raw,v)
            if a.target=='aarch64_aapcs64':
                from .hlir2.portable.arm_machine import ArmMachine
                w=ArmMachine(o['code'],r['stack_bytes']).run(words,len(words),abi['output_words']);kind='LOCAL_ARM_BYTE_MODEL'
            else:
                # --values is explicit opt-in to one native fixture invocation on Linux x86-64.
                dump(d/'witness-input.json',[v]);p0=subprocess.run([sys.executable,'-B',str(ROOT/'tools/portable-host-worker.py'),str(a.source.resolve()),str(d/'witness-input.json'),str(d/'host-witness.json')],env=env(),capture_output=True,timeout=15);need(p0.returncode==0,'HOST_WITNESS_PROCESS');obs=read(d/'host-witness.json');need(obs['code_sha256']==r['code_sha256'],'HOST_CODE_PIN');w=obs['observations'][0];kind='ACTUAL_NATIVE_X86_64_LOCAL_PROCESS'
            need(outcome(abi,w['status_code'],w['words'])==expected,'PORTABLE_WITNESS_DIVERGENCE');r['witness']={'kind':kind,'observation':w,'expected':expected}
        dump(d/'receipt.json',r)
    elif op=='hlir2-emit-upper-app':
        from .hlir2.portable.application import build_upper
        o=build_upper();d=a.out.resolve();need(ROOT not in d.parents and d!=ROOT,'OUTPUT_OUTSIDE_SOURCE');d.mkdir(parents=True,exist_ok=False);(d/'upper.elf').write_bytes(o['elf']);(d/'upper.text.bin').write_bytes(o['code']);r=o['receipt'];dump(d/'receipt.json',r)
    elif op=='bootstrap-emit':
        from .bootstrap.application import build_encoder_app,build_chain_app
        o=(build_encoder_app if a.kind=='encoder' else build_chain_app)();d=a.out.resolve();need(d!=ROOT and ROOT not in d.parents,'OUTPUT_OUTSIDE_SOURCE');d.mkdir(parents=True,exist_ok=False);(d/'compiler.elf').write_bytes(o['elf']);(d/'compiler.text.bin').write_bytes(o['code']);r=o['receipt'];dump(d/'receipt.json',r)
    elif op=='bootstrap-plan':
        from .bootstrap.encoder import records_for,pack,reference,TARGET
        from .hlir2.native.lower import compile_hlir2
        from mcct_common import digest
        o=compile_hlir2(raw,TARGET);rs=records_for(o['receipt']['instruction_plan']);data=pack(rs);d=a.out.resolve();need(d!=ROOT and ROOT not in d.parents,'OUTPUT_OUTSIDE_SOURCE');d.mkdir(parents=True,exist_ok=False);(d/'records.bin').write_bytes(data);dump(d/'records.json',rs);r={'schema':'mosaic.mcct.bootstrap.plan.v1','source_sha256':digest(raw),'ir_root':o['abi']['ir_root'],'records':len(rs),'record_sha256':digest(data),'expected_code_sha256':digest(o['code']),'standing':'INFORMATION_ONLY','authority_effect':'NONE','planning_dependency':'PYTHON_BOOTSTRAP'};dump(d/'receipt.json',r)
    elif op=='bootstrap-pack':
        from .bootstrap.encoder import pack,reference,LIMIT
        from .bootstrap.chain import valid
        from mcct_common import digest
        rs=read(a.records);need(type(rs) is list and len(rs)<=LIMIT and all(type(v) is list and len(v)==5 and all(type(x) is int and 0<=x<2**32 for x in v) and (reference(v) is not None if a.kind=='encoder' else valid(v)) for v in rs),'BOOTSTRAP_RECORD');data=pack(rs);d=a.out.resolve();need(d!=ROOT and ROOT not in d.parents,'OUTPUT_OUTSIDE_SOURCE');d.mkdir(parents=True,exist_ok=False);(d/'records.bin').write_bytes(data);r={'kind':a.kind,'records':len(rs),'record_sha256':digest(data),'standing':'INFORMATION_ONLY','authority_effect':'NONE'};dump(d/'receipt.json',r)
    elif op=='hlir2-effect-plan':
        from .hlir2.native.effects import request_plan,live_effect_plan
        r={'request':request_plan(bytes.fromhex(a.data_hex),a.byte_limit,a.output_limit,a.capability),'live':live_effect_plan()}
    elif op=='parse':r=parse(raw)
    elif op=='evaluate':r=evaluate(parse(raw)['graph'],read(a.values))
    elif op=='emit':
        u=None
        if a.format=='ucl':need(a.private and a.work,'PINNED_UCM_REQUIRED');u=bind(a.private,a.work,('UCM',))[0]['UCM']
        r=api.emit(raw,a.format,u)
        if a.out:
            need(not a.out.exists(),'NEW_OUTPUT');a.out.write_text(r if isinstance(r,str) else json.dumps(r,sort_keys=True,indent=2)+'\n')
        if isinstance(r,str):print(r,end='');return 0
    elif op=='compile':r=save(api.compile_hlir(raw,a.target,a.variant,read(a.values) if a.values else None),a.out)
    elif op=='select':bind(a.private,a.work,('UCM',));r=save(api.select_hlir(raw,a.target,read(a.training),a.policy),a.out)
    elif op=='optimize':from .optimizer import optimize;r=optimize(raw,a.target,a.policy,read(a.training),a.private,a.z3,a.work,a.out)
    elif op=='optimize-gcc':
        from .optimizer import optimize_gcc
        r=optimize_gcc(raw,read(a.training),a.private,a.z3,a.work,a.out,a.profile)
    elif op=='prove':
        from mcct_e.proof import Z3
        q,pr=Z3(a.z3).verify(parse(raw)['graph'],parse(a.candidate.read_bytes())['graph']);r={'query':q,'proof':pr}
    elif op=='lift':
        from mcct_i.lift import lift
        r=lift(a.region.read_bytes(),a.target,a.arity)
        if raw is not None:
            from mcct_i.proof import prove
            from mcct_e.proof import Z3
            need(a.z3,'SOLVER_REQUIRED');q,pr=prove(r,parse(raw)['graph'],Z3(a.z3));r={'lift':r,'query':q,'proof':pr}
    elif op=='compile-conventional':
        from .conventional import compile_module
        d=parse(raw);r=compile_module(api.emit(raw,'llvm' if a.format=='wasm' else a.format),a.format,a.out,symbols=['mcct_'+d['computation']],profile=a.profile)
    else:raise ValueError('UNKNOWN_OP')
    print(json.dumps(r,sort_keys=True,indent=2,allow_nan=False));return 0

if __name__=='__main__':raise SystemExit(main())
