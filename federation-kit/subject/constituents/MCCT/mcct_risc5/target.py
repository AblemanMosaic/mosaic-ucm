"""Fresh target-only fixed-roster receiver. No archived executables are run."""
import platform,shutil,struct,sys
from pathlib import Path
from mcct_lift5 import campaign as old
from . import campaign as c,emit,model

def execution_route(target,runner):
    c.need(target in emit.TARGETS and sys.platform=='linux','LINUX_TARGET_REQUIRED')
    if runner=='native':
        aliases={'aarch64':{'aarch64','arm64'},'riscv64':{'riscv64'}}
        c.need(platform.machine().lower() in aliases[target],'TARGET_HARDWARE_UNAVAILABLE:'+platform.machine());return [],'NATIVE_TARGET_LINUX'
    c.need(runner=='qemu','RUNNER');p=shutil.which('qemu-'+target);c.need(p,'TARGET_EMULATOR_UNAVAILABLE:'+target);return [p],'QEMU_USER_MODE'

def qualify(d,target,runner,authorized):
    c.need(authorized,'FIXTURE_AUTHORIZATION_REQUIRED');prefix,route=execution_route(target,runner);d.mkdir(parents=True,exist_ok=False)
    c.save(d/'environment.json',{'platform':platform.platform(),'machine':platform.machine(),'execution_route':route,'runner':prefix,'target':target,'source_manifest':c.blob((c.ROOT/'SHA256SUMS').read_bytes()),**c.BOUND});rows=[];programs={}
    for n in c.names():
        td=d/n;art,meta=c.artifacts(n,target,td);c.build_receiver(target,td);src,a,_=c.subject(n);programs[n]=c.program_record(n,target,td,art,meta)
        for case in c.cases(n,src,a):
            args=case['args']+[0]*(4-len(case['args']));raw=struct.pack('<6Q',case['count'],case['nulls'],*args);p,r=old.run([*prefix,td/'receiver.elf'],raw,30)
            observed=None
            if p.returncode==0 and not p.stderr and len(p.stdout)==24:
                status,value,guards=struct.unpack('<3Q',p.stdout);observed={'status':status,'output':value,'guards_intact':guards==1}
            expected={k:v for k,v in case['expected'].items() if k!='register_mask'};row={'program':n,**case,'raw_input_hex':raw.hex(),'process':r,'observed':observed,'match':observed==expected};rows.append(row)
            if not row['match']:c.save(d/'cases.json',rows);c.save(d/'summary.json',{'status':'HELD','execution_route':route,'cases_completed':len(rows),**c.BOUND});old.seal(d);raise ValueError('TARGET_WITNESS_DISAGREEMENT_OR_ENVIRONMENT_FAILURE:'+n+':'+case['id'])
        c.save(d/'cases.json',rows);c.save(d/'programs.json',programs)
    result={'status':'PASS_BOUNDED_TARGET_OCCURRENCE','execution_route':route,'target':target,'cases':len(rows),'matching_cases':len(rows),'native_target_executions':len(rows) if runner=='native' else 0,'emulated_executions':len(rows) if runner=='qemu' else 0,'register_canary_execution':'NOT_RUN','independent_acceptance':'NOT_ESTABLISHED',**c.BOUND};c.save(d/'summary.json',result);old.seal(d);return result
