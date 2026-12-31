"""Exact pinned source closure and profile-aware root preimages, not authority transfer."""
import zipfile,sys
from pathlib import Path
from mcct_common import ROOT,sha,digest,read,need
from ..dependencies import bind,_zip

def bind_sources(private,work):
    d,rows=bind(private,work,('UCM','CGRE_CORE','JNANA_STAGE_D','UGK'))
    for r in rows:
        if r['id']=='UGK':r['archive_regular_files']=r.pop('members_verified');r['verification_scope']='EXACT_ARCHIVE_PIN_AND_INVARIANTS_PIN_NOT_FULL_CONFORMANCE'
    pin=read(d['CGRE_CORE']/'integrations/EXTERNAL_RUNTIME_PINS.json')['semcrys'];need(pin['archive']=='semcrys-core-main.zip','SEMCRYS_PIN_NAME')
    with zipfile.ZipFile(private) as z:raw=z.read('MCCT-A-R001-inputs/'+pin['archive'])
    need(digest(raw)==pin['sha256'],'SEMCRYS_ARCHIVE_PIN');s=_zip(raw,Path(work)/'SEMCRYS','semcrys-core-main');sys.path.insert(0,str(s/'src'))
    from semcrys.integrity import verify_self
    v=verify_self();need(v['status']=='PASS' and v['inventory_complete'],'SEMCRYS_PAYLOAD');d['SEMCRYS']=s;rows.append({'id':'SEMCRYS','archive_sha256':digest(raw),'members_verified':v['files'],'payload_root':v['payload_root'],'standing':'SOURCE_BYTE_BOUND_NOT_AUTHORITY'})
    return d,rows

def inventory(d):
    choices={
        'UCM': [('src/ucm/native_core.py','I64 program authoring, validation, reference execution and projection','NATIVE_CANDIDATE_SS1'),('native/ucm_native_core.c','C17 checked projection execution and SHA256','NATIVE_CANDIDATE_SS1'),('src/uclsh/canonical.py','UCL-SH UTF8 canonicalization and roots','RAW_SHA_ONLY_SS1'),('src/uclop/canonical.py','UCL-OP UTF8 canonicalization and roots, different depth policy','RAW_SHA_ONLY_SS1'),('src/uclsh/compiler.py','UCL-SH compiler','TURN2_RESEARCH'),('src/uclsh/diverse_seed.py','Diverse compiler','TURN2_REFERENCE'),('src/uclsh/vm.py','General UCL-SH VM','TURN2_RESEARCH'),('src/ucm/realization.py','RSC predicates and selection, Tessera projection and preservation','TURN2_RESEARCH'),('src/ucm/amcas.py','AMCAS contract and obligation compilation','TURN2_RESEARCH'),('src/uclop/obligations.py','Obligation structures','TURN2_RESEARCH'),('src/ucm/operation_proofs.py','Proof subjects and obligations','TURN2_RESEARCH'),('src/ucm/pippi_turn_workflow.py','Pippi coordination','RETAIN_EXTERNAL'),('spec/PUBLIC-VOCABULARY-REGISTRY.json','Public terminology and standing','SOURCE_REFERENCE'),('docs/LANGUAGES-AND-PROOF.md','UCL/Tessera/Native Core distinctions','SOURCE_REFERENCE')],
        'CGRE_CORE': [('src/mosaic_cgre/model.py','ASCII JSON canonicalization and governed graph validation','RAW_SHA_ONLY_SS1'),('src/mosaic_cgre/runtime.py','Reference graph runtime','TURN2_RESEARCH'),('src/mosaic_cgre/receiver.py','Bounded receivers and authority','TURN2_RESEARCH'),('src/mosaic_cgre/native_rel.py','Native relational realization','TURN2_REFERENCE')],
        'UGK': [('ugk/orchestration/canonical.py','Domain-separated commitments','RAW_SHA_ONLY_SS1'),('ugk/storage/binding.py','Canonical storage bindings','TURN3_RESEARCH'),('ugk/invariants.py','Governance invariants','RETAIN_EXTERNAL'),('ugk/kernel.py','Actual kernel','RETAIN_EXTERNAL')],
        'SEMCRYS': [('src/streaming_legend/core.py','Legend canonical bytes and file digest','RAW_SHA_ONLY_SS1'),('src/semcrys/integrity.py','Payload integrity','REFERENCE'),('src/semcrys_core/semantic.py','Semantic binding routes','TURN2_RESEARCH')],
        'JNANA_STAGE_D': [('src/jnana_mcir_admission_readiness.py','MCIR readiness evaluator','HELD_AUTHORITY'),('src/jnana_local_mcir_admission_court.py','MCIR gap and local court','HELD_AUTHORITY'),('src/mcrm/comparator.py','MCRM bounded comparison','RETAIN_EXTERNAL')]
    }
    rows=[]
    for id,items in choices.items():
        for rel,role,standing in items:
            p=d[id]/rel;need(p.is_file(),'SOURCE_SURFACE_MISSING:'+id+':'+rel);rows.append({'dependency':id,'path':rel,'sha256':sha(p),'bytes':p.stat().st_size,'role':role,'migration_status':standing})
    # Pin observed vocabulary rather than invent acronym expansions or admit local representation.
    v=read(d['UCM']/'spec/PUBLIC-VOCABULARY-REGISTRY.json');names={'MCIR','CEIR','TESSERA','UCL','MCRM','GOORRT'}
    terms=[r for r in v['entries'] if any(type(x) is str and x.upper() in names for x in r.values())]
    return {'schema':'mosaic.mcct.substrate1.source-inventory.v1','surfaces':rows,'source_terms':terms,'mcir_ceir':'HELD_FULL_AUTHORITATIVE_SOURCE_CLOSURE_AND_ADMISSION','standing':'INFORMATION_ONLY','authority_effect':'NONE'}

def hash_preimages():
    from uclsh.canonical import canonical_bytes as sh_bytes,root as sh_root
    from uclop.canonical import canonical_bytes as op_bytes,root as op_root
    from mosaic_cgre.model import canonical as cg_bytes,digest as cg_root
    from ugk.orchestration.canonical import canonical_json,commitment
    from streaming_legend.core import canonical as sc_bytes
    from mcct_common import digest
    values=[{},[],{'number':-9223372036854775808,'truth':True,'none':None}, {'z':'Mosaic','a':'a\n\t"\\'}, {'text':'café — λ 😀','nested':{'é':4,'a':[True,False,None]}}, {'graph':{'nodes':[1,2],'edges':[[1,2]]},'source':'λ'}]
    for i,v in enumerate(values):
        for n,cb,rb in [('UCL_SH',sh_bytes,sh_root),('UCL_OP',op_bytes,op_root),('CGRE',cg_bytes,cg_root),('SEMCRYS_LEGEND',sc_bytes,lambda v:digest(sc_bytes(v)))]:
            yield f'{n}_{i}',n,cb(v),rb(v)
        for domain in ('mcct.fixture.v1','mcct.alternate.v1'):
            yield f'UGK_{domain}_{i}','UGK_ORCHESTRATION_DOMAIN_PREFIX',domain.encode()+b'\0'+canonical_json(v),commitment(domain,v)
