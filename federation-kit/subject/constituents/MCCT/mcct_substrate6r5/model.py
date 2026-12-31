"""Receipt-derived learning subjects and immutable, non-authorizing lineage."""
from pathlib import Path, PurePosixPath
import hashlib,json,re,zipfile,stat
from mcct_substrate6r4.model import BOUND, canonical, root, need, blob, sha
from mcct_boot4.campaign import load,save
ROOT=Path(__file__).resolve().parents[1]
PARENT_COMMIT='309062ef9f4bba6299168a9f79e3925f851ca4d5'
PARENT_BUNDLE='7cf5b2a644a98115f42cbd2121cc818f00b0cc76fea8f8c701d4d9895dee4955'
PARENT_EVIDENCE='0c675478ec77514ee0bb7ea1332aa8081531ccd00e3dca6fa91b1f6eb30b2a7d'
PARENT_MANIFEST='3b1251b2e2241cac2cec6b307b4efb0db29641cc0ef3892497445854ba527695'
RECEIPT_FIELDS=('parent_h_r','effect_gate_admit_ref','effect_prepare_ref','effect_compensate_ref')
MOTIFS=('O024','O039','O049')

def path_ok(n):
    p=PurePosixPath(n);need(type(n) is str and bool(p.parts) and n==p.as_posix() and not p.is_absolute() and '..' not in p.parts and '\\' not in n and ':' not in n,'PATH');return p

def unpack(p):
    result={}
    with zipfile.ZipFile(p) as z:
        for i in z.infolist():
            n=i.filename;path_ok(n);need(not i.is_dir() and not stat.S_ISLNK(i.external_attr>>16) and n not in result,'MEMBER');result[n]=z.read(i)
    return result

def exact_tree(p):
    p=Path(p);need(not any(x.is_symlink() for x in p.rglob('*')),'SYMLINK');return {x.relative_to(p).as_posix():x.read_bytes() for x in sorted(p.rglob('*')) if x.is_file()}

def parent_payload(p):
    need(sha(Path(p).read_bytes())==PARENT_EVIDENCE,'R004_ARCHIVE_PIN');files=unpack(p);need(sha(files['SHA256SUMS'])==PARENT_MANIFEST,'R004_MANIFEST_PIN');expected={}
    for line in files['SHA256SUMS'].decode('ascii').splitlines():
        h,n=line.split('  ',1);path_ok(n);need(n not in expected,'DUPLICATE');expected[n]=h
    need(expected=={n:sha(b) for n,b in files.items() if n!='SHA256SUMS'},'R004_MANIFEST');return files

def materialize(files,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    for n,b in sorted(files.items()):
        dest=out.joinpath(*path_ok(n).parts);dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)

def readj(files,n):return json.loads(files[n])

def project(files):
    rs=readj(files,'receipts.json');cs=readj(files,'cases.json');outputs=readj(files,'output-register.json');ids=readj(files,'identity.json');before=readj(files,'orphans-before.json');after=readj(files,'orphans-after.json');summary=readj(files,'summary.json');by={r['h_r']:i for i,r in enumerate(rs)};need(len(rs)==len(by)==126 and len(outputs)==6,'ROSTER')
    need(summary['receipt_bodies_verified'] and summary['receipt_linkage_verified'],'UNVERIFIED');need(len(before)==2 and len(after)==1,'ORPHAN_ROSTER');need(sum(x['fixture_consumable'] for x in outputs)==5,'CONSUMPTION_ROSTER')
    cases={r['id']:r for r in cs};cut=min(by[r['stages'][-1]['receipts'][0]] for r in cs if 'recovery' in r)
    vertices=[f'receipt-{r["receipt_id"]}' for r in rs]+[f'output-{x["case"]}' for x in outputs]+[f'consume-{x["case"]}' for x in outputs];n=len(rs);k=len(outputs)
    def edges(prefix):
        es=set()
        for i,r in enumerate(rs[:prefix]):
            for f in RECEIPT_FIELDS:
                h=r.get(f)
                if h and h!='0'*64:
                    need(h in by and by[h]<i,'RECEIPT_BACK_REFERENCE');es.add((i,by[h]))
            p=r.get('parameters') or {};a=p.get('antecedent_receipt')
            if a:
                need(a in by and by[a]<i,'ANTECEDENT');es.add((i,by[a]))
        for j,x in enumerate(outputs):
            c=cases[x['case']];prep=c['stages'][1]['callbacks'][0];term=x['terminal_receipt'];need(by[prep]<prefix,'PREPARE_NOT_YET_PRESENT');raw=files['published/'+x['file']];need(blob(raw)==x['bytes'],'OUTPUT_BYTES')
            if term is not None and by[term]<prefix:
                need(x['fixture_consumable'] and rs[by[term]]['effect_phase']=='commit','TERMINAL');es.add((n+j,by[term]));es.add((n+k+j,n+j))
            else:es.add((n+j,by[prep]))
        return [list(e) for e in sorted(es)]
    graph={'schema':'mosaic.aclab.graph-revisions.v1','id':'mcct-t6r4-receipt-dependencies','domain':'system-dependencies','scope':'EXACT_DECLARED_FINITE_GRAPH','vertices':vertices,'revisions':[edges(cut),edges(n)]}
    queries=[{'case':x['case'],'revision':r,'source':n+k+j,'target':n+j,'expected':'PATH' if (x['terminal_receipt'] and by[x['terminal_receipt']]<(cut if r==0 else n)) else 'CLOSED_CUT'} for r in (0,1) for j,x in enumerate(outputs)]
    facts={'schema':'mcct.t6r5.receipt-projection.v1','receipt_count':n,'pre_recovery_prefix':cut,'output_register':outputs,'case_dispositions':[{ 'id':c['id'],'disposition':c['disposition'],'stages':[{'stage':s['stage'],'status':s['status'],'authorized':s['authorized'],'eligible':s['eligible'],'receipts':s['receipts']} for s in c['stages']]} for c in cs],'orphan_prepares_before':before,'orphan_prepares_after':after,'parent_roots':{k:ids[k] for k in ('subject_root','correspondence_root','occurrence_root')},'parent_receipt_stream':{'count':n,'terminal_h_r':rs[-1]['h_r'],'database':blob(files['ugk.sqlite']),'receipt_export':blob(files['receipts.json'])},'queries':queries,**BOUND}
    return graph,facts

def context(facts):
    # Deliberately do not assert whole-pipeline completeness or fusion safety.
    roots=facts['parent_roots'];refs=[roots['subject_root'],roots['correspondence_root'],roots['occurrence_root']]
    fields=[('governance.cm1_before_cm2','DECLARED'),('governance.spec_fixed','DECLARED'),('search.roster_scope_defined','DECLARED'),('verification.candidate_evidence_roster_complete','OBSERVED'),('identity.situation_bound','OBSERVED'),('governance.negative_result_contextual','DECLARED'),('identity.measurement_context_bound','OBSERVED')]
    return {'id':'MCCT.T6R5.GOVERNED_FIXTURES','subject_root':roots['subject_root'],'facts':[{'id':'R5:'+field,'scope':'whole','field':field,'basis':basis,'value':True,'unit':None,'evidence_refs':refs} for field,basis in fields]}

def feedback(facts,aclab,ultra,cmba,thr):
    screens=ultra['screens'];need(all(x['CM1_admission']=='NOT_ESTABLISHED' and x['execution_authorized'] is False for x in screens.values()),'ULTRA_BOUNDARY');need(screens['O024']['truth']=='UNKNOWN','FUSION_UNKNOWN')
    negatives=[c for c in facts['case_dispositions'] if c['disposition']!='PUBLISHED' and c['disposition']!='RECONCILED_RECORDED'];need(len(negatives)==11,'NEGATIVE_ROSTER')
    return {'schema':'mcct.t6r5.feedback.v1','standing':'FEEDBACK_PROPOSAL_NOT_ADMITTED','authority_effect':'NONE','g0':'CLOSED','parent_roots':facts['parent_roots'],'receipt_stream':facts['parent_receipt_stream'],'motifs':[{ 'id':k,'record_root':ultra['motifs'][k]['record']['root'],'screen_truth':screens[k]['truth'],'screen_root':screens[k]['root'],'open_obligations':screens[k]['S_obligations']} for k in MOTIFS],'aclab_problem_root':aclab['problem_root'],'aclab_observation_root':aclab['observation_root'],'aclab_physical_rows':aclab['physical_rows'],'negative_findings':negatives,'held_output':[x for x in facts['output_register'] if not x['fixture_consumable']],'parent_cmba_binding':cmba['binding']['binding_root'],'parent_thr_body':thr['h_body'],'holds':['NO_MOTIF_ADMISSION','NO_TRANSFER_POLICY','NO_INFERRED_AUTHORITY_FROM_REACHABILITY','NO_RECOVERY_OR_REEXECUTION','NO_LIVE_EFFECTS','NO_INDEPENDENT_ACCEPTANCE'],'learning_scope':'FIXED_RECEIPT_DEPENDENCY_PROJECTION_AND_DECLARED_FIXTURE_ROSTER_ONLY'}

class CAS:
    def __init__(self,store):self.store=Path(store)
    def put(self,raw):
        h=sha(raw);p=self.store/h[:2]/h;p.parent.mkdir(parents=True,exist_ok=True)
        if p.exists():need(p.read_bytes()==raw,'CAS_COLLISION')
        else:
            with p.open('xb') as f:f.write(raw)
        return blob(raw)
    def get(self,ref):
        h=ref['sha256'];need(type(h) is str and re.fullmatch('[a-f0-9]{64}',h) is not None,'CAS_HASH');p=self.store/h[:2]/h;need(not p.is_symlink() and not p.parent.is_symlink(),'CAS_SYMLINK');b=p.read_bytes();need(blob(b)==ref,'CAS_CONTENT');return b
    def snapshot(self,files):return {n:self.put(b) for n,b in sorted(files.items()) if path_ok(n)}
    def restore(self,index):return {n:self.get(v) for n,v in sorted(index.items()) if path_ok(n)}

def revision(name,parent,index,thr,cmba):
    body={'schema':'mcct.t6r5.lineage-revision.v1','id':name,'parent_revision_root':parent,'state_index':index,'thr_h_body':thr['h_body'],'thr_commitments':thr['commitments'],'cmba_binding_root':cmba['binding']['binding_root'],'cmba_receipt_hash':cmba['receipt']['receipt_hash'],**BOUND}
    return {**body,'revision_root':root('MCCT.T6R5.LINEAGE.V1',body)}

def open_lineage(evidence):
    """Check the sealed inventory and internal roots; this is not an admission check."""
    from mcct_boot4.campaign import check_manifest
    evidence=Path(evidence);check_manifest(evidence);l=load(evidence/'lineage.json');rows=l['revisions'];need(l['schema']=='mcct.t6r5.lineage.v1' and l['parent_archive_sha256']==PARENT_EVIDENCE and l['authority_effect']=='NONE','LINEAGE_SCHEMA');need([r['id'] for r in rows]==['R004','R005'],'REVISION_ROSTER');parent=None
    for r in rows:
        need(r['schema']=='mcct.t6r5.lineage-revision.v1' and r['parent_revision_root']==parent and all(r.get(k)==v for k,v in BOUND.items()),'LINEAGE_LINK');need(root('MCCT.T6R5.LINEAGE.V1',{k:v for k,v in r.items() if k!='revision_root'})==r['revision_root'],'REVISION_ROOT');parent=r['revision_root']
    need(l['head']==parent,'LINEAGE_HEAD');need(all(rows[1]['state_index'].get(n)==v for n,v in rows[0]['state_index'].items()),'PREDECESSOR_STATE');return l
