"""Actual pinned UGK mediation of a disposable selector, not a deployed provider."""
import json,os,sys,sqlite3,tempfile,shutil
from dataclasses import asdict
from contextlib import closing
from pathlib import Path
from . import model as m
from mcct_substrate6r4.fixture import setup
from mcct_general3 import direct
from mcct_general5 import journal as j

def read(p):return json.loads(p.read_bytes())
def save(p,x):p.write_bytes(m.canonical(x)+b'\n')
def raw_selector(x):return m.canonical(x)+b'\n'

def run(d,supp):
    from ugk import GovernanceKernel,UGKReceiptStore,WarrantStore
    from ugk.kernel import EffectAtomicity,GateRefusal
    from ugk.joint_admission.types import AuthorityGrant
    from ugk.joint_admission.ops import record_authority_grant
    from ugk.joint_admission.authority import reconstruct_authority
    from ugk.integrity.external_reversible import detect_orphan_prepares
    b=read(d/'bindings.json');m.need(b['workload']==m.expected(supp),'WORKLOAD');state=d/'selector.json';initial=m.selector(m.BASELINE,b);save(state,initial);db=d/'ugk.sqlite';store=UGKReceiptStore(str(db));k=GovernanceKernel(store=store,authority=m.ISSUER);k._ceremony();k.open_session();k.set_warrant_store(WarrantStore(':memory:'))
    rows=[];shadow=None;previous=None
    def observe(provider,recorded_only=False):
        results=[]
        for (name,raw),ex in zip(m.workload(supp),b['workload']):
            if recorded_only and name!='recorded-s4b':continue
            outcomes={};calls={}
            for lane,h in b['images'][provider].items():
                path=d/'build'/provider/(lane+'.elf');m.need(m.blob(path.read_bytes())==h,'IMAGE_IDENTITY')
                if provider==m.BASELINE:v,n=j.split_observe(path,raw)
                else:v=direct.run(path,raw,'rec_ru');n=1
                expected=j.expected(raw,'observe');m.need(v==expected,'COMPUTATIONAL_DISAGREEMENT:'+name+':'+lane);outcomes[lane]=m.reduced(v);calls[lane]=n
            results.append({'id':name,'input':ex['input'],'outcomes':outcomes,'native_calls':calls})
        return results
    for stage in m.STAGES:
        before,after=m.stage_plan(stage,b);m.need(read(state)==before,'SELECTOR_PRECONDITION');g=m.grant_spec(stage,b)
        if g is not None:record_authority_grant(k,authority=m.ISSUER,grant=AuthorityGrant(**g))
        pos=reconstruct_authority(store.all_receipts(),subject_commitment=m.subject(stage,b),grantee=m.GRANTEE,jurisdiction=m.JURISDICTION,op=m.OP,current_epoch=m.EPOCH,requested_effect_class=m.effect(stage));par=m.params(stage,b,pos,before,after,previous);start=store.receipt_count();visible=[];callbacks=[]
        eligible=stage not in ('fixture-select','fixture-rollback') or shadow is not None
        def cb():
            nonlocal shadow
            last=store.all_receipts()[-1];external=stage in m.EFFECTS;m.need(last.op==(m.OP if external else 'gate_admit'),'PRECALL');roots=[last.effect_gate_admit_ref,last.h_r] if external else [last.h_r];callbacks.append(last.h_r)
            with closing(sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)) as c:
                for h in roots:m.need(c.execute('SELECT COUNT(*) FROM receipts WHERE h_r=?',(h,)).fetchone()[0]==1,'RECEIPT_NOT_VISIBLE');visible.append(h)
            if stage=='shadow':
                shadow={p:observe(p) for p in (m.BASELINE,m.CANDIDATE)};return shadow
            if stage in ('selected-readback','rollback-readback'):return observe(before['provider'],True)
            m.need(stage in ('fixture-select','fixture-rollback') and read(state)==before,'FIXTURE_ONLY')
            tmp=d/'selector.next';f=tmp.open('xb')
            with f:f.write(raw_selector(after));f.flush();os.fsync(f.fileno())
            os.replace(tmp,state);fd=os.open(d,os.O_RDONLY|os.O_DIRECTORY)
            try:os.fsync(fd)
            finally:os.close(fd)
            m.need(state.read_bytes()==raw_selector(after),'SELECTOR_READBACK');return m.blob(state.read_bytes())
        try:
            kwargs={'idempotency_key':m.subject(stage,b)} if stage in m.EFFECTS else {}
            result=k.execute(m.OP,authority=m.GRANTEE,parameters=par,gate=lambda:pos.authorized and eligible,effect=cb,effect_atomicity=EffectAtomicity.EXTERNAL_REVERSIBLE if stage in m.EFFECTS else EffectAtomicity.PURE,jurisdiction=m.JURISDICTION,required_locality=m.JURISDICTION,**kwargs);status='COMPLETED'
        except GateRefusal:result=None;status='REFUSED'
        roots=[r.h_r for r in store.all_receipts()[start:]];m.need((status=='COMPLETED')==(stage in m.GRANTED),'STAGE_STATUS');m.need(read(state)==(after if status=='COMPLETED' else before),'POSTCONDITION');rows.append({'stage':stage,'parameters':par,'authorized':pos.authorized,'eligible':eligible,'status':status,'callbacks':callbacks,'visible_before_callback':visible,'receipts':roots,'result':result,'selector_readback':m.blob(state.read_bytes())});previous=roots[-1]
        print(stage,status,flush=True)
    k.close_session();m.need(store.verify_stream_hash() and store.verify_receipt_bodies() and not detect_orphan_prepares(store.all_receipts()),'UGK_INTEGRITY');save(d/'receipts.json',[asdict(r) for r in store.all_receipts()]);store.close();save(d/'stages.json',rows)
    # All readers are explicitly closed before the WAL checkpoint. Never copy an active WAL database.
    with closing(sqlite3.connect(db)) as checkpoint:
        m.need(checkpoint.execute('PRAGMA wal_checkpoint(TRUNCATE)').fetchone()==(0,0,0),'CHECKPOINT_BUSY')
    m.need(not Path(str(db)+'-wal').exists() or Path(str(db)+'-wal').stat().st_size==0,'WAL_NOT_CHECKPOINTED')
    m.need(state.read_bytes()==raw_selector(initial),'ROLLBACK_NOT_EXACT')

def expected_results(stage,b):
    def observations(provider,recorded_only=False):
        rows=[]
        for x in b['workload']:
            if recorded_only and x['id']!='recorded-s4b':continue
            n=2*len(x['trace']['rows']) if x['trace'] is not None else 0
            rows.append({'id':x['id'],'input':x['input'],'outcomes':{k:x['expected'] for k in b['images'][provider]},'native_calls':{k:n if provider==m.BASELINE else 1 for k in b['images'][provider]}})
        return rows
    if stage=='shadow':return {p:observations(p) for p in (m.BASELINE,m.CANDIDATE)}
    if stage=='selected-readback':return observations(m.CANDIDATE,True)
    if stage=='rollback-readback':return observations(m.BASELINE,True)
    if stage in ('fixture-select','fixture-rollback'):return m.blob(raw_selector(m.stage_plan(stage,b)[1]))
    return None

def verify(d):
    from ugk import UGKReceiptStore
    from ugk.joint_admission.types import AuthorityGrant
    from ugk.joint_admission.authority import reconstruct_authority
    from ugk.integrity.external_reversible import detect_orphan_prepares
    b=read(d/'bindings.json');rows=read(d/'stages.json');m.need([r['stage'] for r in rows]==list(m.STAGES),'STAGES')
    db=d/'ugk.sqlite';m.need(not Path(str(db)+'-wal').exists() or Path(str(db)+'-wal').stat().st_size==0,'WAL')
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/'ugk.sqlite';shutil.copyfile(db,p);store=UGKReceiptStore(str(p),read_only=True);m.need(store.verify_stream_hash() and store.verify_receipt_bodies(),'RECEIPTS');rs=store.all_receipts();store.close()
    m.need(read(d/'receipts.json')==json.loads(m.canonical([asdict(r) for r in rs])) and not detect_orphan_prepares(rs),'RECEIPT_EXPORT');ix={r.h_r:i for i,r in enumerate(rs)};m.need(len(ix)==len(rs),'RECEIPT_IDENTITIES');used=set();prev=None;grants=[]
    for row in rows:
        stage=row['stage'];roots=row['receipts'];m.need(roots and all(h in ix and h not in used for h in roots),'ROOTS');start=ix[roots[0]];seq=rs[start:start+len(roots)];m.need([r.h_r for r in seq]==roots,'ORDER');used.update(roots)
        pos=reconstruct_authority(rs[:start],subject_commitment=m.subject(stage,b),grantee=m.GRANTEE,jurisdiction=m.JURISDICTION,op=m.OP,current_epoch=m.EPOCH,requested_effect_class=m.effect(stage));g=m.grant_spec(stage,b)
        if g is not None:grants.append(json.loads(m.canonical(asdict(AuthorityGrant(**g)))))
        before,after=m.stage_plan(stage,b);par=m.params(stage,b,pos,before,after,prev);ok=stage in m.GRANTED;external=stage in m.EFFECTS;gate=seq[0]
        m.need(row['parameters']==par and row['authorized']==pos.authorized==ok and row['eligible'] is True and row['status']==('COMPLETED' if ok else 'REFUSED'),'AUTHORITY_REPLAY')
        m.need(gate.op==('gate_admit' if ok else 'gate_refuse') and gate.authority==m.GRANTEE and gate.parameters.get('op')==m.OP and gate.parameters.get('parameters')==par and gate.failed!=ok,'GATE')
        if ok:
            terminal=seq[-1];m.need(len(seq)==(3 if external else 2) and row['callbacks']==[roots[1] if external else roots[0]] and row['visible_before_callback']==roots[:2 if external else 1] and terminal.op==m.OP and not terminal.failed and terminal.parameters==par,'TERMINAL')
            if external:
                prep=seq[1];m.need(prep.effect_phase=='prepare' and prep.effect_atomicity=='external_reversible' and prep.effect_gate_admit_ref==gate.h_r and prep.parameters==par and terminal.effect_phase=='commit' and terminal.effect_prepare_ref==prep.h_r and prep.effect_idempotency_key==terminal.effect_idempotency_key==par['subject_commitment'],'EFFECT_PHASES')
            else:m.need(terminal.effect_atomicity=='pure','PURE_PHASE')
        else:m.need(len(seq)==1 and not row['callbacks'] and not row['visible_before_callback'],'REFUSAL')
        m.need(row['result']==expected_results(stage,b) and row['selector_readback']==m.blob(raw_selector(after if ok else before)),'OBSERVATION_REPLAY');prev=roots[-1]
    actual=[r.parameters['joint_record'] for r in rs if r.op=='authority_grant_record' and not r.failed];m.need(actual==grants,'GRANT_ROSTER')
    m.need(all(r.h_r in used for r in rs if r.op==m.OP or (r.op in ('gate_admit','gate_refuse') and r.parameters.get('op')==m.OP)),'EXTRA_CHECKPOINT');m.need((d/'selector.json').read_bytes()==raw_selector(m.selector(m.BASELINE,b)) and not (d/'selector.next').exists(),'FINAL_SELECTOR')
    return {'receipt_count':len(rs),'checkpoint_count':len(rows),'fixture_grants':len(grants),'refused':2,'committed_selector_effects':2,'new_orphans':0,'rollback_exact':True,'receipt_bodies_and_linkage_verified':True,'separate_connection_receipt_observations':sum(len(r['visible_before_callback']) for r in rows),'fixture_only':True,'authority_effect':'NONE'}

if __name__=='__main__':
    op=sys.argv[1];d=Path(sys.argv[2]);
    if op=='setup':setup(d)
    elif op=='run':run(d,Path(sys.argv[3]))
    elif op=='verify':print(json.dumps(verify(d),sort_keys=True))
    else:raise ValueError('OP')
