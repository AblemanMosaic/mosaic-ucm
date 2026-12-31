#!/usr/bin/env python3
"""UCM v0.2 Turn 1: exact-edition, read-only CCO/MCCT composition receiver."""
import argparse
import hashlib
import io
import json
import re
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent

def require(condition, message):
    if not condition:
        raise ValueError(message)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def identity(data):
    return {'bytes': len(data), 'sha256': digest(data)}

def canonical(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(',', ':'))+'\n').encode('ascii')

def no_duplicates(pairs):
    result = {}
    for k,v in pairs:
        require(k not in result, 'duplicate JSON key: '+k)
        result[k] = v
    return result

def decode(data):
    return json.loads(data, object_pairs_hook=no_duplicates, parse_constant=lambda s: (_ for _ in ()).throw(ValueError(s)))

def spec(name):
    return decode((ROOT/'spec'/name).read_bytes())

def safe_name(name):
    q = PurePosixPath(name)
    require(name and not q.is_absolute() and '..' not in q.parts and '\\' not in name and ':' not in name and str(q)==name, 'invalid member name '+name)
    return name

def unzip(data, prefix=''):
    with ZipFile(io.BytesIO(data)) as z:
        result = {}
        names = set()
        for member in z.infolist():
            name = member.filename
            require(name not in names, 'duplicate archive entry '+name)
            names.add(name)
            if member.is_dir():
                continue
            require(name.startswith(prefix), 'outside expected archive root '+name)
            name = safe_name(name[len(prefix):])
            require(name not in result, 'duplicate file '+name)
            result[name] = z.read(member)
        return result

def verify_manifest(files):
    entries = {}
    for line in files['SHA256SUMS'].decode('utf8').splitlines():
        h, name = line.split('  ',1)
        safe_name(name)
        require(re.fullmatch('[0-9a-f]{64}', h) is not None and name not in entries, 'bad manifest entry '+name)
        entries[name] = h
    require(set(entries)==set(files)-{'SHA256SUMS'}, 'manifest inventory mismatch')
    for name,h in entries.items():
        require(digest(files[name])==h, 'manifest digest mismatch '+name)
    return len(entries)

def run(args, cwd=None):
    p = subprocess.run(args, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False, timeout=120)
    require(p.returncode==0, 'command failed: '+str(args[0:3])+' '+p.stderr.decode(errors='replace')[-2000:])
    return p.stdout

def git_files(repo, commit):
    raw = run(['git','-C',str(repo),'archive',commit])
    with tarfile.open(fileobj=io.BytesIO(raw)) as t:
        result = {}
        for member in t:
            if member.isdir():
                continue
            require(member.isfile(), 'unexpected git archive member type')
            name=safe_name(member.name)
            require(name not in result, 'duplicate git archive member')
            result[name]=t.extractfile(member).read()
        return result

def ptr(value, coordinate):
    if coordinate=='': return value
    require(coordinate.startswith('/'), 'JSON pointer required')
    for field in coordinate[1:].split('/'):
        field=field.replace('~1','/').replace('~0','~')
        value=value[int(field)] if isinstance(value,list) else value[field]
    return value

def bind(files, archive, member, coordinate):
    raw=files[archive][member]
    value=ptr(decode(raw),coordinate)
    return {'archive':archive,'member':member,'member_sha256':digest(raw),'coordinate':coordinate,'value':value}

def read_inputs(directory, lock):
    result={}
    for key,pin in lock['inputs'].items():
        raw=(directory/pin['filename']).read_bytes()
        require(identity(raw)=={k:pin[k] for k in ('bytes','sha256')}, 'source identity mismatch '+key)
        result[key]=raw
    return result

def qualify(directory):
    lock=spec('source-lock.json'); cross=spec('jurisdictions.json')
    raw=read_inputs(directory,lock)
    kit=unzip(raw['CCO_KIT'],'CCO_Compiler_Integration_Kit_Turn_F_r001/')
    wb=unzip(raw['CCO_WORKBENCH'],'cco-workbench/')
    files={k:unzip(v) for k,v in raw.items() if k.startswith('T6R')}
    inventory={k:verify_manifest(v) for k,v in files.items()}
    with tempfile.TemporaryDirectory(prefix='ucm02-') as tmp:
        tmp=Path(tmp)
        (tmp/'cco.bundle').write_bytes(kit['bundles/CCO_Workbench_Turn_F_r001.bundle'])
        (tmp/'mcct.bundle').write_bytes(raw['MCCT_BUNDLE'])
        repos={}
        for name,rev in [('cco',lock['cco_commit']),('mcct',lock['mcct_commit'])]:
            repo=tmp/name
            run(['git','clone','-q','--no-checkout','--branch', 'main' if name=='cco' else 'maturity/turn6-r006',str(tmp/(name+'.bundle')),str(repo)])
            run(['git','-C',str(repo),'fsck','--full'])
            require(run(['git','-C',str(repo),'rev-parse','HEAD']).decode().strip()==rev,'unexpected git head '+name)
            repos[name]=repo
        require(git_files(repos['cco'],lock['cco_commit'])==wb,'CCO ZIP does not match Git revision')
        mcct={}; source_manifests={}
        last=None
        for key,rev in lock['revisions'].items():
            if last:
                require(run(['git','-C',str(repos['mcct']),'rev-parse',rev+'^']).decode().strip()==last,'MCCT parent mismatch')
            tree=git_files(repos['mcct'],rev)
            source_manifests[key]=identity(tree['SHA256SUMS'])
            mcct[key]={'commit':rev,'files_verified':verify_manifest(tree),'source_manifest':source_manifests[key]}
            last=rev
        require(last==lock['mcct_commit'],'MCCT head mismatch')
        # Re-run the actual, unchanged CCO readers from the verified workbench tree.
        cco=tmp/'cco-export'; cco.mkdir()
        for n,data in wb.items():
            p=cco/n; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(data)
        cco_checks={}
        for name,script in [('baseline','baseline/check.py'),('archival','verify.py'),('turn_f','integration/verify.py')]:
            d=decode(run([sys.executable,'-B',script],cwd=cco))
            require(d['status'] in ('PASS','MATCHED'),'CCO validator did not pass '+name)
            cco_checks[name]=d
        # Verify the old receiver's exact-edition behavior without rewriting it.
        cco_ingest={}
        for key in ['T6R001','T6R002']:
            d=decode(run([sys.executable,'-B','cco.py','ingest',str(directory/lock['inputs'][key]['filename'])],cwd=cco))
            cco_ingest[key]=d['status']
        require(cco_ingest=={'T6R001':'HELD_UNSUPPORTED_REVISION','T6R002':'INGESTED'},'unexpected legacy receiver classification')
    model=unzip(wb['baseline/CCO_Governed_Semantic_Model_r001.zip'])
    projections=decode(model['indexes/PROJECTION_INDEX.json'])
    require(cross['closure_sha256']==lock['gsm_closure']==cco_checks['baseline']['baseline_checks']['validate.py']['closure_sha256'],'GSM closure mismatch')
    require({r['key']:r['address'] for r in cross['projections']}==projections,'projection address mismatch')
    objects={o['local_key']:o for n,b in model.items() if n.startswith('objects/projection/') for o in [decode(b)]}
    for row in cross['projections']:
        o=objects[row['key']]; d=o['content']['data']
        require(row['title']==o['content']['title'] and row['jurisdiction']==d['jurisdiction'] and row['evidence_boundary']==d['evidence_boundary'],'projection text mismatch')
    for key in ('T6R001','T6R002','T6R003','T6R004'):
        ident=decode(files[key]['identity.json'])
        require(ident['subject']['source_manifest']==source_manifests[key],'producer source identity mismatch '+key)
    j=lambda k,n:decode(files[k][n])
    r4,r5,r6='T6R004','T6R005','T6R006'
    lineage=j(r5,'lineage.json'); revisions=lineage['revisions']; require([v['id'] for v in revisions]==['R004','R005'],'lineage revision roster')
    require(lineage['parent_archive_sha256']==digest(raw[r4]),'R005 parent archive mismatch')
    require(lineage['head']==revisions[-1]['revision_root'] and revisions[1]['parent_revision_root']==revisions[0]['revision_root'],'lineage parent linkage')
    restored=[]
    for rev in revisions:
        state={}
        for path,pin in rev['state_index'].items():
            name=safe_name(path); h=pin['sha256']; blob=files[r5]['cas/'+h[:2]+'/'+h]
            require(identity(blob)==pin,'CAS byte binding mismatch '+name)
            state[name]=blob
        restored.append(state)
    require(restored[0]=={'r004/'+k:v for k,v in files[r4].items()},'R004 restoration mismatch')
    require(all(restored[1][k]==v for k,v in restored[0].items()),'R005 changed predecessor bytes')
    source_binding=decode(restored[1]['r005/source-binding.json'])
    require(source_binding['source_manifest']==source_manifests[r5],'R005 source manifest mismatch')
    require(source_binding['parent_commit']==lock['revisions'][r4],'R005 parent commit mismatch')
    plan=j(r6,'adoption-plan.json'); summary=j(r6,'summary.json'); bindings=j(r6,'bindings.json'); link=j(r6,'lineage-link.json'); stages=j(r6,'stages.json'); feedback=j(r6,'feedback.json'); corr=j(r6,'correspondence.json')
    require(summary['source_manifest']==bindings['source_manifest']==source_manifests[r6],'R006 source manifest mismatch')
    require(plan['parent_lineage_head']==link['parent_lineage_root']==lineage['head'],'R006 lineage parent mismatch')
    require(link['revision_root']==summary['lineage_root'],'R006 lineage head mismatch')
    for n,pin in link['payload_index'].items(): require(identity(files[r6][n])==pin,'R006 lineage payload mismatch '+n)
    require(plan['required_holds']==summary['holds']==j(r6,'thr.json')['admissibility']['required_holds'],'R006 holds differ')
    require(plan['baseline']==plan['final_selector']==j(r6,'selector.json'),'rollback byte meaning mismatch')
    require(identity(files[r6]['selector.json'])==stages[0]['selector_readback']==stages[-1]['selector_readback'],'selector readback identity mismatch')
    require([s['stage'] for s in stages]==['deny-ungranted-switch','shadow','fixture-select','selected-readback','fixture-rollback','rollback-readback','deny-production'],'fixture stage roster mismatch')
    require([s['status'] for s in stages]==['REFUSED']+['COMPLETED']*5+['REFUSED'],'fixture status roster mismatch')
    receipts=j(r6,'receipts.json'); require(len(receipts)==27,'new receipt count')
    roots={r['h_r'] for r in receipts}
    require(len(roots)==len(receipts) and all(h in roots for s in stages for h in s['receipts']),'stage receipt references mismatch')
    require(len(j(r4,'receipts.json'))==126,'parent receipt count')
    outputs=j(r4,'output-register.json'); held=[(i,o) for i,o in enumerate(outputs) if o['disposition']=='IN_DOUBT_HELD']; require(len(held)==1,'held fixture count')
    held_i,hold=held[0]
    require(hold['fixture_consumable'] is False and hold['terminal_receipt'] is None,'held fixture disposition')
    require(identity(files[r4]['published/'+hold['file']])==hold['bytes'],'held file identity')
    require(hold==corr['historical_hold']==bindings['historical_hold']==feedback['historical_hold']==j(r6,'predecessor.json')['held_output'],'historical hold changed')
    for provider,images in bindings['images'].items():
        for lane,pin in images.items(): require(identity(files[r6]['build/'+provider+'/'+lane+'.elf'])==pin,'observer image identity mismatch')
    for provider,cases in stages[1]['result'].items():
        require(len(cases)==len(bindings['workload']),'case count mismatch')
        for observed,expected in zip(cases,bindings['workload']):
            require(observed['id']==expected['id'] and observed['input']==expected['input'],'case identity mismatch')
            require(all(outcome==expected['expected'] for outcome in observed['outcomes'].values()) and set(observed['outcomes'])=={'direct','reconstructed'},'recorded comparison mismatch')
    require(all(plan[k] is False for k in ('live_switch_allowed','public_release_allowed')) and plan['independent_acceptance']=='HELD','unauthorized production disposition')
    require(j(r6,'cmba.json')['replay']['status']=='MATCH_EXACT_EVALUATION_REPLAY' and j(r6,'cmba.json')['inspection']['semantic_truth']=='NOT_ESTABLISHED','CMBA boundary mismatch')
    require(feedback['journal_screen']=='TRUE' and feedback['governed_effect_fusion_screen']=='UNKNOWN' and feedback['admission']=='NOT_ESTABLISHED','motif scope mismatch')
    # Local proposed finding rules; native source values are never converted to grants.
    findings={}
    def finding(id,disposition,claim,support,missing=None,scope='CAMPAIGN'):
        observations=[bind(files,*p) for p in support]
        result={'id':id,'scope':scope,'disposition':disposition,'claim':claim,'observations':observations,'standing':'INFORMATION_ONLY','authority_effect':'NONE'}
        if missing: result['missing_premise']=missing
        require(disposition!='HELD' or missing,'held finding needs premise')
        findings[id]=result
    s=lambda k,p:(k,'summary.json',p)
    for key in ('T6R001','T6R002','T6R003'):
        d=j(key,'summary.json'); require(d['cases']==d['matched'],'recorded case totals mismatch')
    finding('r001-vm','SUPPORTED','Producer reports bounded native VM/coordinator correspondence; no UGK occurrence.',[s('T6R001','/matched'),s('T6R001','/cases'),s('T6R001','/ugk_occurrences')])
    finding('r002-source','SUPPORTED','Producer records source/projection correspondence and no target-native executions.',[s('T6R002','/donor_source_and_projection_checks'),s('T6R002','/target_native_executions')])
    finding('r002-rewrite','SUPPORTED','Bounded matched graph candidates were investigated with original CGRE and RSC witnesses.',[s('T6R002','/donor_cgre_occurrences'),s('T6R002','/donor_rsc_checks'),s('T6R002','/candidate_selected'),s('T6R002','/baseline_retained'),s('T6R002','/no_selection')])
    finding('r003-constraints','SUPPORTED','Producer records constraint investigations and frozen-axis violations.',[s('T6R003','/constraint_cases'),s('T6R003','/frozen_axis_violation_cases'),s('T6R003','/preserved')])
    finding('r003-obligations','SUPPORTED','Obligation compilation was observed; no obligations discharged.',[s('T6R003','/compiled_amcas_obligations'),s('T6R003','/complete_ir_compositions'),s('T6R003','/obligations_discharged')])
    finding('r004-grants','SUPPORTED','Actual UGK fixture grant and revocation counts are recorded, with zero live effect grants.',[s(r4,'/fixture_grants'),s(r4,'/fixture_revocations'),s(r4,'/live_effect_grants')])
    finding('r004-receipts','SUPPORTED','Recorded receipt count matches archive; producer reports body and linkage verification.',[s(r4,'/receipt_count'),s(r4,'/receipt_bodies_verified'),s(r4,'/receipt_linkage_verified')],scope='LEDGER')
    finding('r004-consumption','SUPPORTED','One physical output retains IN_DOUBT_HELD and is not fixture-consumable.',[(r4,'output-register.json',f'/{held_i}/disposition'),(r4,'output-register.json',f'/{held_i}/fixture_consumable'),(r4,'output-register.json',f'/{held_i}/terminal_receipt')],scope='CASE')
    finding('r005-learning','SUPPORTED','Producer reports graph correspondence, selective reevaluation and retained negative findings.',[s(r5,'/aclab_rows_compared'),s(r5,'/aclab_physical_rows'),s(r5,'/negative_findings')])
    finding('r005-lineage','SUPPORTED','Both local CAS snapshots were reconstructed, with R004 exact member equality.',[(r5,'lineage.json','/head'),s(r5,'/parent_files_restored'),s(r5,'/successor_files_restored')],scope='LEDGER')
    finding('r006-shadow','SUPPORTED','Recorded split and fused outputs match the bound expected digests and refusal in every declared lane.',[(r6,'bindings.json','/workload'),(r6,'stages.json','/1/result'),s(r6,'/shadow_provider_case_observations')])
    finding('r006-denials','SUPPORTED','Both ungranted and production selector requests were refused in the fixture.',[(r6,'stages.json','/0/status'),(r6,'stages.json','/6/status'),(r6,'adoption-plan.json','/live_switch_allowed')])
    finding('r006-rollback','SUPPORTED','Recorded fixture selector was restored exactly; original validator retained.',[(r6,'adoption-plan.json','/baseline'),(r6,'adoption-plan.json','/final_selector'),(r6,'fixture-verification.json','/rollback_exact')],scope='CASE')
    finding('r006-motif','SUPPORTED','Journal fusion screen is TRUE, governed-effect fusion UNKNOWN, motif admission not established.',[(r6,'feedback.json','/journal_screen'),(r6,'feedback.json','/governed_effect_fusion_screen'),(r6,'feedback.json','/admission')])
    finding('r006-lineage','SUPPORTED','Lineage payload identity and exact parent are verified; CMBA reports exact evaluation replay rather than semantic truth.',[(r6,'lineage-link.json','/parent_lineage_root'),(r6,'lineage-link.json','/revision_root'),(r6,'cmba.json','/inspection/semantic_truth'),(r6,'cmba.json','/replay/status')],scope='LEDGER')
    finding('r006-flow-hold','HELD','General information disclosure authorization is not established.',[(r6,'adoption-plan.json','/fixture_only'),(r6,'adoption-plan.json','/public_release_allowed')],'Destination-specific policy and actual competent release decision.')
    finding('r006-external-holds','HELD','Independent acceptance, current deployment and release remain held.',[(r6,'adoption-plan.json','/required_holds'),(r6,'adoption-plan.json','/independent_review')],'Separate competent review and actual live bindings.')
    finding('r006-portability','HELD','Alternative target execution is not established by modeled reconstruction.',[(r6,'predecessor.json','/portable_archive/summary/target_selfhosting'),s(r6,'/actual_target_executions')],'Actual target executions under identified platform and seed.')
    finding('r006-resource-hold','HELD','Recorded input byte count does not establish physical memory pressure or exclusive custody.',[s(r6,'/recorded_journal_bytes'),(r6,'adoption-plan.json','/fixture_only')],'Provider-specific memory and custody observations for the same occurrence.')
    finding('r006-semantic-hold','HELD','Local typed representations do not establish canonical MCIR/CEIR admission.',[(r6,'adoption-plan.json','/required_holds')],'Source-qualified representation correspondence and competent admission.')
    finding('r006-structure','SUPPORTED','Recorded observer boundary keeps the original UCM validator mandatory and current live checkout uninspected.',[(r6,'adoption-plan.json','/original_ucm_validation_required'),(r6,'adoption-plan.json','/current_live_checkout'),(r6,'adoption-plan.json','/candidate/provider')])
    require(set(findings)=={id for row in cross['projections'] for id in row['finding_ids']},'crosswalk finding coverage mismatch')
    return {'schema':'ucm02.integration.t1.report.v1','standing':'INFORMATION_ONLY','authority_effect':'NONE','status':'PASS_BOUNDED_ARCHIVAL_BINDING','source_lock_sha256':digest((ROOT/'spec/source-lock.json').read_bytes()),'crosswalk_sha256':digest((ROOT/'spec/jurisdictions.json').read_bytes()),'cco':{'commit':lock['cco_commit'],'tracked_files':len(wb),'closure':lock['gsm_closure'],'projections':len(projections),'baseline_status':cco_checks['baseline']['status'],'archival_status':cco_checks['archival']['status'],'turn_f_status':cco_checks['turn_f']['status'],'legacy_receiver':cco_ingest},'mcct':mcct,'archive_manifest_entries':inventory,'cas_restored_files':[len(v) for v in restored],'findings':findings,'external_holds':plan['required_holds'],'native_campaigns_reexecuted':0,'live_effect_grants':0,'obligations_discharged':0}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='op',required=True)
    sub.add_parser('discover')
    for op in ('qualify','verify'):
        s=sub.add_parser(op); s.add_argument('--inputs',type=Path,required=True); s.add_argument('--report',type=Path,required=True)
    for op in ('explain','project','trace'):
        s=sub.add_parser(op); s.add_argument('--report',type=Path,required=True); s.add_argument('target')
        if op=='trace': s.add_argument('member'); s.add_argument('coordinate')
    a=p.parse_args(argv)
    if a.op=='discover': result={'abi':spec('abi.json'),'crosswalk':spec('jurisdictions.json'),'source_lock':spec('source-lock.json')}
    elif a.op in ('qualify','verify'):
        result=qualify(a.inputs.resolve()); b=canonical(result)
        if a.op=='qualify':
            a.report.parent.mkdir(parents=True,exist_ok=True)
            with a.report.open('xb') as f:f.write(b)
        else:require(a.report.read_bytes()==b,'report correspondence mismatch')
        result={'status':result['status'],'report_sha256':digest(b),'findings':len(result['findings']),'projections':result['cco']['projections'],'archive_members':sum(result['archive_manifest_entries'].values()),'external_holds':len(result['external_holds']),'standing':'INFORMATION_ONLY','authority_effect':'NONE'}
    else:
        r=decode(a.report.read_bytes()); f=r['findings']
        # Inspection is a readback only; callers must use verify for source correspondence.
        if a.op=='explain': result={'readback_only':True,'finding':f[a.target]}
        elif a.op=='project':
            row=next(x for x in spec('jurisdictions.json')['projections'] if x['key']==a.target);result={'readback_only':True,'projection':row,'findings':[f[k] for k in row['finding_ids']]}
        else:result={'readback_only':True,'finding_ids':[k for k,v in f.items() if any(o['archive']==a.target and o['member']==a.member and o['coordinate']==a.coordinate for o in v['observations'])]}
    print(canonical(result).decode(),end='')
    return 0

if __name__=='__main__':
    try: sys.exit(main())
    except (ValueError,KeyError,IndexError,OSError,StopIteration,subprocess.TimeoutExpired) as exc:
        print(json.dumps({'status':'HELD_OR_REJECTED','reason':str(exc),'authority_effect':'NONE'}),file=sys.stderr);sys.exit(2)
