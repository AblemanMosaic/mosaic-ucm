#!/usr/bin/env python3
"""Turn 4: exact-input integration release and non-authorizing review pin plans."""
import argparse, json, os, platform, shutil, subprocess, sys, tempfile
from pathlib import Path
import ucm02 as u
import orchestrate as o

ROOT=u.ROOT
BOUND=o.BOUND
PROFILE='UCM02.T4.R001'

def pins():
    # Preserve every source-qualified alias while counting physical inputs once.
    groups={'turn1':u.spec('source-lock.json')['inputs'], 'turn2':u.spec('orchestration-registry.json')['additional_inputs'], 'turn3':u.spec('lifecycle-inputs.json'), 'turn4':u.spec('release-inputs.json')['inputs']}
    merged={}
    for group,rows in groups.items():
        for key,pin in rows.items():
            name=u.safe_name(pin['filename']);u.require('/' not in name and '\\' not in name,'INPUT_BASENAME')
            value={k:pin[k] for k in ('bytes','sha256')}
            row=merged.setdefault(name,{**value,'aliases':[]})
            u.require({k:row[k] for k in value}==value,'CONFLICTING_INPUT_PIN '+name)
            row['aliases'].append(group+'/'+key)
    return dict(sorted(merged.items()))

def inventory(directory, expected):
    """Content check; filenames are transport coordinates, not authority."""
    for name,pin in expected.items():
        p=directory/name
        u.require(p.is_file(),'MISSING_INPUT '+name)
        u.require(u.identity(p.read_bytes())=={k:pin[k] for k in ('bytes','sha256')},'INPUT_IDENTITY '+name)
    return expected

def locate(roots,expected):
    # Search only explicitly selected immediate directories; no network/downloads.
    bysize={}
    for name,pin in expected.items():bysize.setdefault(pin['bytes'],set()).add(pin['sha256'])
    found={}
    for directory in roots:
        u.require(directory.is_dir(),'INPUT_DIRECTORY '+str(directory))
        for p in sorted(directory.iterdir()):
            if p.is_file() and p.stat().st_size in bysize:
                h=u.digest(p.read_bytes())
                if h in bysize[p.stat().st_size]:found.setdefault(h,p)
    missing=[n for n,r in expected.items() if r['sha256'] not in found]
    u.require(not missing,'MISSING_EXACT_INPUTS '+', '.join(missing))
    return {n:found[r['sha256']] for n,r in expected.items()}

def stage(roots,out,expected):
    u.require(not out.exists(),'OUTPUT_EXISTS')
    src=locate(roots,expected);out.parent.mkdir(parents=True,exist_ok=True)
    # New output only; originals untouched. No partial directory published.
    with tempfile.TemporaryDirectory(prefix='.ucm02-stage-',dir=out.parent) as t:
        tree=Path(t)/'inputs';tree.mkdir()
        for name,p in src.items():shutil.copyfile(p,tree/name)
        inventory(tree,expected)
        u.require(not out.exists(),'OUTPUT_EXISTS');tree.rename(out)
    return {'status':'EXACT_INPUTS_STAGED','count':len(expected),**BOUND}

def source_identity(root=ROOT):
    files={}
    for p in root.rglob('*'):
        rel=p.relative_to(root)
        if rel.parts[0]=='.git':continue
        u.require(not p.is_symlink(),'SOURCE_SYMLINK '+str(rel))
        if p.is_file():files[rel.as_posix()]=p.read_bytes()
    raw=files.pop('SOURCE-SHA256SUMS')
    return {'manifest':u.identity(raw),'entries':u.verify_manifest({**files,'SHA256SUMS':raw})}

def safe_files(data):
    fs=u.unzip(data);u.verify_manifest(fs);return fs

def extract_predecessor(directory,work):
    lock=u.spec('release-inputs.json');paths={k:directory/v['filename'] for k,v in lock['inputs'].items()}
    repo=work/'git';u.run(['git','clone','-q','--no-checkout','--branch',lock['predecessor_branch'],str(paths['predecessor-source']),str(repo)])
    u.run(['git','-C',str(repo),'fsck','--full']);u.require(u.run(['git','-C',str(repo),'rev-parse','HEAD']).decode().strip()==lock['predecessor_commit'],'PREDECESSOR_COMMIT')
    tree=u.git_files(repo,lock['predecessor_commit']);source=work/'source';o.emit_tree(tree,source);source_id=source_identity(source)
    fs=safe_files(paths['predecessor-evidence'].read_bytes());evidence=work/'evidence';o.emit_tree(fs,evidence)
    u.require(paths['predecessor-plan'].read_bytes()==fs['plan.json'],'PLAN_PIN')
    plan=u.decode(fs['plan.json']);ev=u.decode(fs['lifecycle.json']);ad=u.decode(fs['rehearsal/adoption-plan.json']);summary=u.decode(fs['rehearsal/summary.json'])
    u.require(plan['source_manifest']==source_id['manifest'],'PREDECESSOR_SOURCE_BINDING')
    u.require(ev['correspondence_root']==o.root('UCM02.T3.CORRESPONDENCE.V1',ev['correspondence']),'CORRESPONDENCE_ROOT')
    u.require(ev['occurrence_root']==o.root('UCM02.T3.OCCURRENCE.V1',ev['occurrence']),'OCCURRENCE_ROOT')
    u.require(ev['correspondence']['plan_root']==plan['plan_root'],'PLAN_EVIDENCE_BINDING')
    rows=ev['correspondence']['rows'];statuses={r['id']:r['status'] for r in rows}
    u.require(len(statuses)==len(rows)==25 and statuses['authority/current-use']=='HELD' and statuses['activation/live']=='DEPENDENCY_HELD' and list(statuses.values()).count('MATCHED')==23,'LIFECYCLE_ROSTER')
    gates=u.spec('release-gates.json')['gates'];holds=[g['id'] for g in gates]
    u.require(holds==ad['required_holds']==summary['holds']==plan['external_holds']==ev['correspondence']['external_holds'],'HOLD_CLOSURE')
    u.require(ad['baseline']==ad['final_selector']==u.decode(fs['rehearsal/selector.json']) and ad['original_ucm_validation_required'] and not ad['live_switch_allowed'] and not ad['public_release_allowed'] and ad['independent_acceptance']=='HELD' and summary['historical_held_outputs']==1,'ADOPTION_BOUNDARY')
    u.require(summary['new_fixture']['rollback_exact'] and summary['new_fixture']['new_orphans']==0 and summary['new_fixture']['receipt_count']==27,'ROLLBACK_EVIDENCE')
    expected=u.decode(paths['predecessor-verification'].read_bytes())
    u.require(expected['passive_replay'] and expected['status']=='PASS_INTEGRATED_FIXTURE_WITH_HOLDS' and expected['plan_root']==plan['plan_root'] and expected['correspondence_root']==ev['correspondence_root'] and expected['matched']==23 and expected['nodes']==25 and all(expected[k]==v for k,v in BOUND.items()),'PREDECESSOR_VERIFICATION_BINDING')
    return source,evidence,{'git_commit':lock['predecessor_commit'],'source':source_id,'evidence_manifest':u.identity(fs['SHA256SUMS']),'plan_root':plan['plan_root'],'correspondence_root':ev['correspondence_root'],'occurrence_root':ev['occurrence_root'],'verification':expected,'operations':statuses,'adoption':ad,'summary':summary}

def passive(source,evidence,inputs,expected):
    # Runs the original verifier, not the archived executable and not the effect dispatcher.
    argv=[sys.executable,'-B',str(source/'lifecycle.py'),'verify','--inputs',str(inputs),'--plan',str(evidence/'plan.json'),'--out',str(evidence)]
    p=subprocess.run(argv,cwd=source,capture_output=True,timeout=900,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONHASHSEED':'0','LC_ALL':'C'})
    u.require(p.returncode==0,'PREDECESSOR_REPLAY '+p.stderr.decode(errors='replace')[-3000:])
    actual=u.decode(p.stdout);u.require(o.exact(actual,expected),'PASSIVE_REPLAY_MISMATCH');return actual

def candidate_record(src,expected,prior):
    registry=o.registry();gates=u.spec('release-gates.json')['gates']
    body={'schema':'ucm02.release-candidate.v1','edition':PROFILE,'status':'CANDIDATE_WITH_EXTERNAL_HOLDS','source':src,'external_inputs':expected,'constituent_pins':u.spec('source-lock.json'),'projections':u.spec('jurisdictions.json')['projections'],'operation_routes':registry['providers'],'goorrt':registry['goorrt'],'unbound_jurisdictions':registry['unbound_jurisdictions'],'lifecycle_predecessor':prior,'external_gates':gates,'release_policy':{'version_selection':'EXPLICIT_EXACT_ROOT_REVIEW_PLAN_ONLY','auto_update':False,'live_activation':False,'public_release':False,'original_validator_required':True,'independent_acceptance':'HELD','historical_unresolved_output':'IN_DOUBT_HELD','custody':'PRIVATE_LOCAL_REVIEW','runtime_closure':'HOSTED_FEDERATION_AND_PINNED_NATIVE_FIXTURE_PROVIDERS','host_profile':'Linux x86-64 or separately qualified equivalent; Python, Git, POSIX shell/utilities; pinned donor implementations. Optional broader witness/target tools remain separate.'},**BOUND}
    return {**body,'candidate_root':o.root('UCM02.T4.CANDIDATE.V1',body)}

def construct(inputs,full=True):
    src=source_identity()
    u.require(src["manifest"]["sha256"] == "68758bfa64dfd0811cdcd4faccf2198d9a925645d2207e36a31c7e8737b0124b",
              "Use the exact Turn 4 source for this historical release operation; use workloads.py for Turn 5.")
    expected=pins()
    with tempfile.TemporaryDirectory(prefix='ucm02-release-') as t:
        work=Path(t);staged=work/'inputs';stage([inputs],staged,expected)
        source,evidence,prior=extract_predecessor(staged,work)
        if full:passive(source,evidence,staged,prior['verification'])
        candidate=candidate_record(src,expected,prior)
    return candidate

def check_candidate(c):
    body=dict(c);h=body.pop('candidate_root');u.require(h==o.root('UCM02.T4.CANDIDATE.V1',body),'CANDIDATE_ROOT');u.require(c['release_policy']['live_activation'] is False and c['release_policy']['auto_update'] is False and c['release_policy']['public_release'] is False and c['authority_effect']=='NONE','RELEASE_POLICY');return h

def review_plan(c,expected_parent,selected):
    h=check_candidate(c);prior=c['lifecycle_predecessor'];parent=prior['correspondence_root'];u.require(expected_parent==parent and selected==h,'EXPLICIT_PIN_SELECTION_REQUIRED')
    before={'review_subject':parent,'edition':'T3-R001','deployment_effect':'NONE'};after={'review_subject':h,'edition':c['edition'],'deployment_effect':'NONE'}
    b={'schema':'ucm02.review-pin-plan.v1','before':before,'selected':after,'rollback':before,'before_sha256':u.digest(u.canonical(before)),'selected_sha256':u.digest(u.canonical(after)),'rollback_sha256':u.digest(u.canonical(before)),'external_holds':[g['id'] for g in c['external_gates']],'status':'PROPOSAL_ONLY_NO_DISPATCH',**BOUND}
    return {**b,'plan_root':o.root('UCM02.T4.REVIEW.PIN.V1',b)}

def reviewer_template(c):
    h=check_candidate(c);return {'schema':'ucm02.independent-review-template.v1','candidate_root':h,'reviewer':None,'environment':None,'disposition':'NOT_RUN','gates':[{'id':g['id'],'disposition':'HELD','evidence':[]} for g in c['external_gates']],**BOUND}

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='op',required=True)
    sub.add_parser('discover');sub.add_parser('inputs')
    s=sub.add_parser('stage-inputs');s.add_argument('--from',dest='roots',action='append',type=Path,required=True);s.add_argument('--out',type=Path,required=True)
    for op in ('qualify','verify'):
        s=sub.add_parser(op);s.add_argument('--inputs',type=Path,required=True);s.add_argument('--candidate',type=Path,required=True)
        if op=='verify':s.add_argument('--inventory-only',action='store_true')
    s=sub.add_parser('review-plan');s.add_argument('--candidate',type=Path,required=True);s.add_argument('--expected-parent',required=True);s.add_argument('--select',required=True);s.add_argument('--out',type=Path,required=True)
    s=sub.add_parser('review-template');s.add_argument('--candidate',type=Path,required=True);s.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    if a.op=='discover':r=u.spec('release-abi.json')
    elif a.op=='inputs':r={'inputs':pins(),**BOUND}
    elif a.op=='stage-inputs':r=stage(a.roots,a.out,pins())
    elif a.op in ('qualify','verify'):
        full=not getattr(a,'inventory_only',False);c=construct(a.inputs,full)
        if a.op=='qualify':o.write_new(a.candidate,c)
        else:u.require(a.candidate.read_bytes()==u.canonical(c),'CANDIDATE_RECONSTRUCTION')
        r={'status':'PASS_CANDIDATE_WITH_EXTERNAL_HOLDS' if full else 'PASS_INVENTORY_ONLY','candidate_root':c['candidate_root'],'source_entries':c['source']['entries'],'inputs':len(c['external_inputs']),'external_holds':len(c['external_gates']),'predecessor_passive_replayed':full,'independent_acceptance':'HELD',**BOUND}
    else:
        c=u.decode(a.candidate.read_bytes());r=review_plan(c,a.expected_parent,a.select) if a.op=='review-plan' else reviewer_template(c);o.write_new(a.out,r)
    print(u.canonical(r).decode(),end='')
    return 0

if __name__=='__main__':
    try:sys.exit(main())
    except (ValueError,OSError,KeyError,IndexError,TypeError,subprocess.TimeoutExpired) as e:print('HELD:',str(e),file=sys.stderr);sys.exit(2)
