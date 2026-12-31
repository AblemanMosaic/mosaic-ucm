"""Structural custody only. Does not grant native current-use or effect authority."""
from pathlib import Path
import hashlib, tempfile, zipfile, platform
from core import ROOT,Session,need,read,write,sha,digest
KIT_SHA='ba0404aee089cb15ad91610d6f0cb36870af9066737bb70645d148b1e6ab343a'
FILES={name:ROOT/'evidence'/name for name in ('inputs.json','discovery.json','transfer.json','native-rsc.json','native-impact.json','feedback.json','parsimony.json')}
FILES.update({'snapshot.json':ROOT/'legend/v4/snapshot.json','records.mleg':ROOT/'legend/v4/records.mleg','translation.json':ROOT/'legend/translation-v3-v4.json'})

def bind(inputs,output,kit=None):
    output=Path(output);need(not output.exists(),'OUTPUT_EXISTS')
    with Session(inputs,full=True) as s:
        from ucm import thr_cas
        with s.store() as store:
            need(len(store.all())==store.meta['record_count'],'ACTIVE_LEGEND');legend_root=store.meta['root']
        payload={k:p.read_bytes() for k,p in FILES.items()}
        m=thr_cas.build_thr_manifest(application_id='ATLAS.E',payloads=payload,meaning={'scope':'BOUNDED_COMPUTATIONAL_OPTIMIZATION','legend_root':legend_root},admissibility={'current_use':'NOT_ESTABLISHED'},locality={'environment':digest(platform.platform()),'jurisdiction':'LOCAL_UNBOUND'},receipts={'observations_root':digest({k:hashlib.sha256(v).hexdigest() for k,v in payload.items()})})
        v=thr_cas.verify_thr_manifest(m,payloads=payload)
        cmba={'standing':'HELD_NO_OPERATOR_KIT','authority_effect':'NONE'}
        if kit:
            from mosaic_cgre.infrastructure import native_call,CMBA_PIN,ref
            need(sha(kit)==KIT_SHA,'KIT_PIN')
            with zipfile.ZipFile(kit) as z:
                names=[n for n in z.namelist() if n.endswith('/cmba/cmba_core-0.1.0a7-py3-none-any.whl')];need(len(names)==1,'CMBA_WHEEL_ROSTER');wheel=z.read(names[0]);need(hashlib.sha256(wheel).hexdigest()==CMBA_PIN,'CMBA_WHEEL')
            # Native CGRE ref names its canonical JSON profile, not an exact-byte hash.
            from mosaic_cgre.model import digest as cgre_digest
            vals={k:ref(cgre_digest(read(p))) for k,p in FILES.items() if k.endswith('.json')}
            profile={'profile_id':'atlas.e.optimization.v1','profile_version':'v1','value_scope':'CGRE_CANONICAL_JSON_SHA256','dimensions':sorted(vals),'relation_ids':[],'claim':'EXACT_REPRESENTATION_BINDING_ONLY','authority_effect':'NONE'};plan={'values':vals,'profile':profile,'relations':{}}
            with tempfile.TemporaryDirectory() as td:
                w=Path(td)/'cmba_core-0.1.0a7-py3-none-any.whl';w.write_bytes(wheel);result=native_call(plan,w);need(native_call(plan,w)==result,'CMBA_RECONSTRUCTION')
            cmba={'plan':plan,'native':result,'standing':'NATIVE_STRUCTURAL_RECONSTRUCTION_PASS','profile_admission':'UNREGISTERED_LOCAL_PROFILE','authority_effect':'NONE'}
        write(output,{'thr':{'manifest':m,'verification':v},'cmba':cmba,'current_use':'NOT_ESTABLISHED','authority_effect':'NONE'});s.recheck()
