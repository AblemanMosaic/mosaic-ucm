"""Reference replay of recorded bytes; never invokes an archived executable."""
import json,zipfile,re,shutil
from pathlib import Path
from dataclasses import asdict
from mcct_common import ROOT,read,sha,digest,need
from mcct.model import root
from ..substrate1.sources import bind_sources,inventory
from ..selfhost3.api import seed
from ..selfhost2.trace import reference_trace
from ..selfhost.campaign import verify_elf
from .campaign import parent_contract,source,chain_cases,summarize,compile_contracts,PARENT_PREFIX
from .pipeline import compose,chain_reference,event_digest,COMPONENTS,STANDING
from .fixtures import cases

def verify_evidence(out,private,parent_history,work):
    out=Path(out).resolve();work=Path(work).resolve();need(ROOT!=work and ROOT not in work.parents and out!=work and out not in work.parents,'SS3_PASSIVE_WORK');deps,b=bind_sources(private,work);need(b==read(out/'dependencies.json') and inventory(deps)==read(ROOT/'spec/substrate1-source-surfaces.json'),'SS3_PASSIVE_SOURCE');parent=parent_contract(parent_history)
    comps=read(out/'components.json');need([c['name'] for c in comps]==list(COMPONENTS),'SS3_COMPONENT_DENOMINATOR');hs={}
    s=seed('compact');boot=out/'bootstrap';need((boot/'compiler.hlir').read_bytes()==s['source'] and (boot/'seed.elf').read_bytes()==s['elf'],'SS3_SEED_IDENTITY')
    with zipfile.ZipFile(parent_history) as z:
        a=z.read(PARENT_PREFIX+'bootstrap/stage2.elf');need(a==(boot/'stage2.elf').read_bytes()==(boot/'stage3.elf').read_bytes(),'SS3_BOOTSTRAP_IDENTITY');need(read(out/'bootstrap.json')=={'source_sha256':digest(s['source']),'stage2_sha256':digest(a),'stage3_sha256':digest(a),'bytes':len(a),'exact_parent':True},'SS3_BOOTSTRAP_RECORD')
        for c in comps:
            n=c['name'];d=out/n;raw=source(n);elf=(d/'entry.elf').read_bytes();code=(d/'entry.text.bin').read_bytes();tr=reference_trace(raw);need(raw==(d/'source.hlir').read_bytes() and tr==(d/'typed.bin').read_bytes() and elf[4096:]==code and verify_elf(elf,code)==read(d/'elf-check.json'),'SS3_COMPONENT_BINDING');hs[n]=digest(elf)
            pos=0;cnt=0
            for l in (d/'disassembly.txt').read_text().splitlines():
                m=re.match(r'^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+)+)(.*)$',l)
                if m:
                    bs=bytes.fromhex(m[2]);need(int(m[1],16)==pos and code[pos:pos+len(bs)]==bs and '(bad)' not in m[3] and '.byte' not in m[3],'SS3_DECODE_RECORD');pos+=len(bs);cnt+=1
            need(pos==len(code),'SS3_DECODE_COVERAGE');same=None if n=='receipt_fold' else elf==z.read(PARENT_PREFIX+n+'/entry.elf');need(same is not False and c=={'name':n,'source_sha256':digest(raw),'typed_sha256':digest(tr),'elf_sha256':hs[n],'bytes':len(elf),'code_sha256':digest(code),'decoded_instruction_records':cnt,'exact_parent':same},'SS3_COMPONENT_RECORD')
    cc=read(out/'chain-cases.json');need(len(cc)==len(list(chain_cases())),'SS3_CHAIN_DENOMINATOR')
    for r,(n,raw,valid) in zip(cc,chain_cases()):
        need(r['id']==n and bytes.fromhex(r['request_hex'])==raw and r['valid']==valid,'SS3_CHAIN_INPUT');b=bytes.fromhex(r['output_hex']);need((r['exit']==0 and b==chain_reference([raw[i:i+32] for i in range(0,len(raw),32)])) if valid else (r['exit']!=0 and not b),'SS3_CHAIN_REFERENCE')
    rows=read(out/'fixture/cases.json');gates=read(out/'fixture/gate-bindings.json');expected=list(cases());need(len(rows)==len(expected),'SS3_CASE_DENOMINATOR');expected_gates=[];eventcount=0
    for r,c in zip(rows,expected):
        need(r['case']==c and r['standing']=='INFORMATION_ONLY' and r['authority_effect']=='NONE','SS3_CASE_BINDING');pr={'profile':'mcct.ss3.fixture.v1','case':c['id'],'stage':'COMPUTE_FIXTURE','request_root':root(c)};expected_gates.append((c['id'],'COMPUTE_FIXTURE',c['compute'],pr));pos=0
        if not c['compute']:
            need(r['status']=='REFUSED_COMPUTE_FIXTURE' and r['pipeline'] is None and r['fold'] is None and r['published'] is None and not r['events'],'SS3_DENIED_CASE');continue
        events=r['events']
        def invoke(n,stage,raw):
            nonlocal pos,eventcount
            need(pos<len(events),'SS3_EVENT_MISSING');e=events[pos];output=bytes.fromhex(e['output_hex']);ev={'case':c['id'],'seq':pos,'component':n,'stage':stage,'elf_sha256':hs[n],'request_sha256':digest(raw),'output_sha256':digest(output),'exit':0};need(e['event']==ev and e['request_hex']==raw.hex() and e['event_sha256']==event_digest(ev).hex(),'SS3_EVENT_BINDING');pos+=1;eventcount+=1;return output
        v=compose(c,parent['rsc_contract'],invoke);need(v==r['pipeline'] and pos==len(events),'SS3_REFERENCE_REPLAY');raw=b''.join(bytes.fromhex(e['event_sha256']) for e in events);fold=chain_reference([raw[i:i+32] for i in range(0,len(raw),32)]);need(r['fold']=={'event_count':len(events),'request_sha256':digest(raw),'output_hex':fold.hex(),'chain_root':fold[-32:].hex(),'elf_sha256':hs['receipt_fold']},'SS3_FOLD_BINDING');pending=v['staged_publication'];allowed=c['publish'] and pending is not None;status='PUBLISHED_FIXTURE' if allowed else 'REFUSED_SELECTION' if pending is None else 'REFUSED_PUBLICATION_FIXTURE';need(r['status']==status and r['published']==(pending if allowed else None),'SS3_PUBLICATION_BINDING')
        pr={**pr,'stage':'PUBLISH_FIXTURE','evidence_chain_root':fold[-32:].hex(),'publication_commitment':pending['commitment'] if pending else None};expected_gates.append((c['id'],'PUBLISH_FIXTURE',allowed,pr))
    # Use the donor's actual read-only SQLite verifier, not only link strings.
    from ugk import UGKReceiptStore
    db=out/'fixture/ugk.sqlite';wal=Path(str(db)+'-wal');need(not wal.exists() or wal.stat().st_size==0,'SS3_DB_UNCHECKPOINTED');db_copy=work/'ugk-verify.sqlite';shutil.copyfile(db,db_copy);store=UGKReceiptStore(str(db_copy),read_only=True)
    try:
        need(store.verify_stream_hash() and store.verify_receipt_bodies(),'SS3_UGK_INTEGRITY');receipts=[asdict(r) for r in store.all_receipts()];need(receipts==read(out/'fixture/ugk-receipts.json'),'SS3_UGK_DB_BINDING')
    finally:store.close()
    need(len(gates)==len(expected_gates),'SS3_GATE_DENOMINATOR');index={r['h_r']:i for i,r in enumerate(receipts)};need(len(index)==len(receipts),'SS3_DUPLICATE_RECEIPT');seen=[]
    for g,(cid,stage,allowed,pr) in zip(gates,expected_gates):
        need(g['case']==cid and g['stage']==stage and g['allowed']==allowed and g['parameters']==pr and g['callback_count']==int(allowed),'SS3_GATE_BINDING');ids=[index[h] for h in g['receipt_roots']];need(len(ids)==(2 if allowed else 1) and ids==list(range(ids[0],ids[0]+len(ids))) and (not seen or ids[0]>seen[-1]),'SS3_GATE_ORDER');seen+=ids;decision=receipts[ids[0]];need(decision['op']==('gate_admit' if allowed else 'gate_refuse') and decision['parameters']=={'op':'test_checkpoint','parameters':pr} and decision['failed']==(not allowed),'SS3_DECISION_RECEIPT')
        if allowed:need(g['prior_admission']==decision['h_r'] and receipts[ids[1]]['op']=='test_checkpoint' and receipts[ids[1]]['parameters']==pr and not receipts[ids[1]]['failed'],'SS3_SUCCESS_RECEIPT')
        else:need(g['prior_admission'] is None,'SS3_REFUSED_CALLBACK')
    relevant=[i for i,r in enumerate(receipts) if (r['op']=='test_checkpoint' and r['parameters'].get('profile')=='mcct.ss3.fixture.v1') or (r['op'] in ('gate_admit','gate_refuse') and r['parameters'].get('parameters',{}).get('profile')=='mcct.ss3.fixture.v1')];need(seen==relevant,'SS3_GATE_RECEIPT_COVERAGE')
    need(read(out/'fixture/counts.json')=={'receipts':len(receipts),'checkpoints':len(gates),'admitted_callbacks':sum(g['callback_count'] for g in gates),'refused_checkpoints':sum(not g['allowed'] for g in gates),'linkage_verified':True,'bodies_verified':True,'live_effect_grants':0,'fixture_only':True},'SS3_UGK_COUNTS');need(read(out/'fixture/unfounded.json')=={'status':'UNINITIALIZED','callback_calls':0,'result':'GovernanceNotFounded',**STANDING},'SS3_UNFOUNDED')
    need(read(out/'governance.json')==compile_contracts(comps,parent),'SS3_GOVERNANCE_REPLAY');from jnana_mcir_admission_readiness import evaluate
    h=read(out/'mcir-hold.json');need(evaluate(h['inputs'])==h['result'] and not h['result']['mcir_admission_granted'],'SS3_MCir_HOLD');need(summarize(out)==read(out/'summary.json'),'SS3_SUMMARY_REPLAY')
    return {'status':'PASS','components':len(comps),'historical_components':6,'case_count':len(rows),'native_invocation_records':eventcount,'native_folds':sum(r['fold'] is not None for r in rows),'ugk_receipts':len(receipts),'ugk_linkage_and_body_verified':True,'gate_bindings':len(gates),'archived_executables_run':0,'authority_effect':'NONE','scope':'RECORDED_OUTPUT_REFERENCE_REPLAY_NOT_FRESH_NATIVE_EXECUTION'}
