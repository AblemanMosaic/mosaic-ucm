#!/usr/bin/env python3
"""Operator-run UCM RSC observation court. No install, network, gateway or revision.
Requires an already approved, isolated, exact UCM source tree and an external pin.
Records actual native CLI output; unknown verdict encodings are HELD, never PASS.
"""
import argparse, base64, hashlib, json, os, platform, subprocess, sys, tempfile
from pathlib import Path
from mosaic_cgre.model import canonical, digest, strict_json, need
from mosaic_cgre.integration import checked_exchange
from jsonschema import Draft202012Validator

def sha(data):return hashlib.sha256(data).hexdigest()
def inventory(root):
    """Local inventory of full regular-file tree, excluding only .git metadata."""
    files={}
    for p in sorted(root.rglob('*')):
        rel=p.relative_to(root).as_posix()
        if rel=='.git' or rel.startswith('.git/'):continue
        need(not p.is_symlink() and not getattr(p,'is_junction',lambda:False)(),'RECEIVER_LINK')
        if p.is_file(): files[rel]=sha(p.read_bytes())
        elif not p.is_dir():raise ValueError('RECEIVER_SPECIAL_FILE')
    return files

def write(path,value):
    with path.open('xb') as f:f.write(canonical(value)+b'\n')
def capture(argv,cwd,timeout=60):
    """Retain byte output; never execute a command supplied by an exchange."""
    env=os.environ.copy();env.pop('PYTHONPATH',None);env.pop('PYTHONHOME',None);env['PYTHONDONTWRITEBYTECODE']='1'
    try:
        p=subprocess.run(argv,cwd=cwd,env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=timeout,check=False)
        stdout,stderr=p.stdout,p.stderr;code=p.returncode;timed=False
    except subprocess.TimeoutExpired as e:
        stdout,stderr=e.stdout or b'',e.stderr or b'';code=None;timed=True
    try:result=strict_json(stdout.decode('utf-8'))
    except (ValueError,UnicodeError,RecursionError):result=None
    # No arbitrary PASS matching: use exact documented standing only.
    return {'argv':list(argv),'exit_code':code,'timed_out':timed,'stdout_b64':base64.b64encode(stdout).decode('ascii'),'stderr_b64':base64.b64encode(stderr).decode('ascii'),'stdout_sha256':sha(stdout),'stderr_sha256':sha(stderr),'parsed':result}

def observed_admission(record):
    if record['timed_out'] or not isinstance(record['parsed'],dict):return None
    v=record['parsed'];standing=v.get('status')
    if standing=='REFUSED_INADMISSIBLE' and record['exit_code']==2:return False
    # Native may expose a wrapper; do not guess other shapes or refusal labels.
    if standing=='PASS_ADMISSIBLE' and record['exit_code']==0:return True
    # Any other CLI refusal is uninterpreted. The F worker checks typed axis-domain refusals directly.
    return None

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--ucm-root',required=True,type=Path);p.add_argument('--inventory-only',action='store_true');p.add_argument('--expected-tree-root');p.add_argument('--exchange',type=Path);p.add_argument('--expected-exchange-root');p.add_argument('--output',type=Path);p.add_argument('--amcas-contract',type=Path);a=p.parse_args()
    root=a.ucm_root.resolve(strict=True);need(root.is_dir(),'RECEIVER_DIRECTORY');inv=inventory(root);tree=digest(inv)
    if a.inventory_only:
        print(json.dumps({'tree_root':tree,'files':len(inv),'standing':'OBSERVED_LOCAL_INVENTORY_ONLY','authority_effect':'NONE'}));return 0
    need(a.expected_tree_root==tree,'RECEIVER_TREE_PIN');need(a.exchange and a.expected_exchange_root and a.output,'REQUIRED_INPUTS')
    x=checked_exchange(strict_json(a.exchange.read_text(encoding='utf-8')),a.expected_exchange_root)
    script=root/'tools/ucm.py';schema_path=root/'spec/realization-space-contract-v0.1.schema.json'
    need(script.is_file() and schema_path.is_file(),'RECEIVER_SURFACES_ABSENT');out=a.output.resolve();need(not out.is_relative_to(root),'OUTPUT_INSIDE_RECEIVER');out.mkdir(parents=True,exist_ok=False)
    write(out/'receiver-inventory.json',inv);write(out/'exchange.json',x)
    # Schema validation is separate from native semantic validation.
    schema=json.loads(schema_path.read_text(encoding='utf-8'));errs=list(Draft202012Validator(schema).iter_errors(x['rsc']))
    schema_record={'schema_sha256':sha(schema_path.read_bytes()),'errors':[{'path':list(e.absolute_path),'message':e.message} for e in errs]};write(out/'schema-observation.json',schema_record)
    prefix=[sys.executable,'-B',str(script)];calls=[];rows=[]
    def run(label,*args):
        record=capture(prefix+list(args),root);write(out/(label+'.json'),record);calls.append({'id':label,'record_root':digest(record)});return record
    try:
        with tempfile.TemporaryDirectory(prefix='cgre-rsc-') as t:
            tmp=Path(t);contract=tmp/'contract.json';write(contract,x['rsc'])
            run('orient','orient');run('capabilities','capabilities');run('profiles','profiles')
            validate=run('validate-realization','validate-realization',str(contract))
            if not errs and validate['exit_code']==0 and isinstance(validate['parsed'],dict):
                for i,c in enumerate(x['rsc_cases']):
                    config=tmp/(str(i)+'.json');write(config,c['configuration'])
                    rec=run('case-'+str(i),'check-realization',str(contract),str(config));actual=observed_admission(rec)
                    rows.append({'id':c['id'],'expected_admissible':c['expected_admissible'],'observed_admissible':actual,'standing':'HELD_UNINTERPRETED' if actual is None else ('MATCH' if actual==c['expected_admissible'] else 'MISMATCH')})
            if a.amcas_contract:
                # Operator-supplied native AMCAS contract; no subject binding or authority claim.
                amcas=tmp/'amcas.json';amcas.write_bytes(a.amcas_contract.read_bytes());run('validate-amcas','validate-amcas',str(amcas));run('compile-amcas','compile-amcas',str(amcas))
    finally:
        after=digest(inventory(root));report={'schema':'mosaic.cgre.ucm-observation.v0.1','exchange_root':x['exchange_root'],'expected_receiver_tree_root':tree,'after_receiver_tree_root':after,'python':sys.version,'platform':platform.platform(),'calls':calls,'rsc_rows':rows,'schema_error_count':len(errs),'matched':sum(r['standing']=='MATCH' for r in rows),'denominator':len(x['rsc_cases']),'standing':'OBSERVATION_ONLY_RECEIVER_HELD','authority_effect':'NONE','nonclaims':['NO_NATIVE_MODEL_ADMISSION','NO_SIGNATURE_OR_ISSUER_ATTESTATION','NO_NATIVE_PRESERVATION_PROOF','NO_EFFECT_OR_REVISION_GRANT']};write(out/'report.json',dict(report,report_root=digest(report)))
    print(json.dumps(report,sort_keys=True));return 3 # never authorize CGRE native execution
if __name__=='__main__':
    try:sys.exit(main())
    except (ValueError,OSError,KeyError,TypeError) as e:print(str(e),file=sys.stderr);sys.exit(2)
