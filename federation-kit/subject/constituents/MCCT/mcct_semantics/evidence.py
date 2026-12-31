"""Versioned evidence identity and conservative comparison. No execution or authority."""
import hashlib
import json
from copy import deepcopy

BOUNDARY={'standing':'INFORMATION_ONLY','authority_effect':'NONE'}
def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def commitment(domain,x):
    return hashlib.sha256(domain.encode('ascii')+b'\0'+canonical(x)).hexdigest()
def digest(b):return hashlib.sha256(b).hexdigest()

def _require(v,reason):
    if not v:raise ValueError(reason)

def _fields(row,keys):
    _require(type(row) is dict and set(keys)<=set(row),'MISSING_FIELDS')
    return {k:deepcopy(row[k]) for k in keys}

BOOT_KEYS=('variant','source_sha256','source_bytes','typed_sha256','typed_nodes','python_seed_sha256','fixed_sha256','fixed_bytes','generations_equal')
MODULE_KEYS=('name','group','source_sha256','typed_sha256','typed_nodes')
SEED_KEYS=('tool','output_sha256','typed_sha256')
VARIANTS=('baseline','compact','prefix_eager','prefix_scan')

def sh3_subject(boots,modules,proofs):
    """Explicit projection of existing SH3 fields. Excludes C artifact identity,
    disassembler counts, tools and measurements from the portable comparison subject.
    Native fixed-point identities and source identities MUST remain bound.
    """
    b=[];m=[]
    for r in boots:
        x=_fields(r,BOOT_KEYS);x['diverse_convergence']=[_fields(s,SEED_KEYS) for s in r['diverse_seeds']];b.append(x)
    for r in modules:
        x=_fields(r,MODULE_KEYS);x['artifacts']={n:_fields(r['artifacts'][n],('elf_sha256','bytes')) for n in VARIANTS};m.append(x)
    _require(len({r['variant'] for r in b})==len(b) and len({r['name'] for r in m})==len(m),'DUPLICATE_SUBJECT')
    return {'schema':'mcct.sh3.portable-subject.v2','bootstrap':b,'modules':m,'primitive_proofs':deepcopy(proofs),**BOUNDARY}

def sh3_partition(boots,modules,proofs,observations,refusals,migration,tools,timing,governance,summary,cross=None,dependencies=None,mcrm=None):
    """Bind full supplied records separately from stable comparison. No wildcard
    removal of hashes. A new field is retained by the raw-record commitment, but
    not silently promoted to the stable schema. This is a passive binding only.
    """
    subject=sh3_subject(boots,modules,proofs)
    sid=commitment('MCCT.SH3.SUBJECT.V2',subject)
    conclusion={'schema':'mcct.sh3.computational-correspondence.v2','subject_root':sid,
        'observations':deepcopy(observations),'refusals':deepcopy(refusals),'migration':deepcopy(migration),
        'cross_bootstrap':deepcopy(cross),'mcrm':deepcopy(mcrm),'dependencies':deepcopy(dependencies),
        'proof_scope':'ENCODED_PRIMITIVES_AND_BOUNDED_EXECUTIONS',**BOUNDARY}
    cr=commitment('MCCT.SH3.CORRESPONDENCE.V2',conclusion)
    raw={'bootstrap':boots,'modules':modules,'proofs':proofs,'observations':observations,'refusals':refusals,'migration':migration,'tools':tools,'timing':timing,'governance':governance,'summary':summary,'cross_bootstrap':cross,'dependencies':dependencies,'mcrm':mcrm}
    occurrence={'schema':'mcct.sh3.recorded-witness-occurrence.v2','subject_root':sid,'correspondence_root':cr,'record_roots':{k:commitment('MCCT.SH3.RAW.'+k,v) for k,v in raw.items()},**BOUNDARY}
    return {'schema':'mcct.sh3.evidence-identities.v2','subject_root':sid,'correspondence_root':cr,'occurrence_root':commitment('MCCT.SH3.OCCURRENCE.V2',occurrence),'subject':subject,'occurrence':occurrence,'legacy_summary_scope':'ENVIRONMENT_BOUND_V1_NOT_PORTABLE_IDENTITY','nonclaims':['NO_UNIVERSAL_CORRECTNESS','NO_AUTHORITY','NO_AUTHENTICITY_FROM_HASH','NO_NEW_EXECUTION'],**BOUNDARY}

def from_directory(directory):
    from pathlib import Path
    d=Path(directory)
    names=('bootstrap','modules','proofs','observations','refusals','migration','tools','timing','governance','summary','cross-bootstrap','dependencies','mcrm')
    return sh3_partition(*(json.loads((d/(n+'.json')).read_bytes()) for n in names))

# Every witness observes a typed, common outcome. A local oracle is required but
# cannot self-authorize a compiler result. Neither majority nor faster result
# arbitrates contradictory observations.
CLASSES=('MATCH_BOUNDED','SOURCE_REFUSAL','LEGACY_UNDEFINED','LEGACY_UNSPECIFIED','LEGACY_IMPLEMENTATION_DEFINED','ENVIRONMENT_FAILURE','RESOURCE_HELD','UNSUPPORTED','WITNESS_DISAGREEMENT')

def compare(reference,witnesses,*,language_domain='HLIR_DEFINED',classification_basis=None):
    """Compare one exact source/input/profile case; never select by majority.

    Witness inputs are already normalized typed outcomes by declared adapters.
    C-specific classifications require separate evidence: this is not a C UB analyzer.
    """
    _require(isinstance(reference,dict) and 'status' in reference,'REFERENCE_OUTCOME')
    _require(type(witnesses) is list and all(type(w) is dict and {'id','outcome','state'}<=set(w) and isinstance(w['id'],str) for w in witnesses),'WITNESS_ROWS')
    _require(len(set(w['id'] for w in witnesses))==len(witnesses),'DUPLICATE_WITNESS_ID')
    _require(all(w['state'] in ('OBSERVED','ENVIRONMENT_FAILURE','RESOURCE_HELD','UNSUPPORTED') for w in witnesses),'WITNESS_STATE')
    observed=[w for w in witnesses if w['state']=='OBSERVED']
    _require(all(type(w['outcome']) is dict and 'status' in w['outcome'] for w in observed),'OBSERVED_OUTCOME')
    differences=[w['id'] for w in observed if canonical(w['outcome'])!=canonical(reference)]
    missing=[w['id'] for w in witnesses if w['state']!='OBSERVED']
    legacy=language_domain in ('LEGACY_UNDEFINED','LEGACY_UNSPECIFIED','LEGACY_IMPLEMENTATION_DEFINED')
    _require(language_domain=='HLIR_DEFINED' or legacy,'LANGUAGE_DOMAIN')
    if legacy:
        _require(isinstance(classification_basis,str) and classification_basis.strip(),'LEGACY_CLASSIFICATION_EVIDENCE_REQUIRED')
        disposition=language_domain
    elif differences:disposition='WITNESS_DISAGREEMENT'
    elif missing or not observed:
        states={w['state'] for w in witnesses}
        disposition='ENVIRONMENT_FAILURE' if 'ENVIRONMENT_FAILURE' in states else 'RESOURCE_HELD' if 'RESOURCE_HELD' in states else 'UNSUPPORTED'
    else:disposition='SOURCE_REFUSAL' if reference['status']=='SOURCE_REFUSED' else 'MATCH_BOUNDED'
    result={'schema':'mcct.witness.comparison.v1','reference':deepcopy(reference),'witnesses':deepcopy(witnesses),'language_domain':language_domain,'classification_basis':classification_basis,'disposition':disposition,'differing_witnesses':differences,'missing_witnesses':missing,'selection_eligible':False,'next_action':'REVIEW_BOUNDED_CORRESPONDENCE' if disposition in ('MATCH_BOUNDED','SOURCE_REFUSAL') else 'HOLD_AND_INVESTIGATE','nonclaims':['NO_MAJORITY_ADJUDICATION','NO_GENERAL_EQUIVALENCE','NO_SELF_ADMISSION'],**BOUNDARY}
    return {**result,'comparison_root':commitment('MCCT.WITNESS.COMPARISON.V1',result)}
