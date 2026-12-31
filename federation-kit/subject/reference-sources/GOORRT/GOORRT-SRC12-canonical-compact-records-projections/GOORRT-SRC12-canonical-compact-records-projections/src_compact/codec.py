from __future__ import annotations
import hashlib, json, re, zipfile
from io import BytesIO
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parents[1]

def canonical_bytes(obj):
    return json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode('utf-8')

def sha_bytes(data): return hashlib.sha256(data).hexdigest()

def load_subset(): return json.loads((PACKAGE_ROOT/'data/CSIL_BINDING_SUBSET.json').read_text(encoding='utf-8'))

def validate_record(record):
    from .registry import COMMON_REQUIRED, FAMILY_SPECS
    errors=[]
    for k in COMMON_REQUIRED:
        if k not in record: errors.append('missing:'+k)
    fam=record.get('record_family')
    if fam not in FAMILY_SPECS: errors.append('unknown_family')
    else:
        for k in FAMILY_SPECS[fam]:
            if k not in record.get('payload',{}): errors.append('payload_missing:'+k)
    if record.get('activation_authorized') is not False: errors.append('activation')
    if record.get('execution_capability')!='NONE': errors.append('execution')
    if record.get('standing_delta')!=0: errors.append('standing')
    return errors

def decode_normalized(proj):
    if 'k' not in proj: raise ValueError('MISSING_DEPENDENCY:key_table')
    if 's' not in proj: raise ValueError('MISSING_DEPENDENCY:string_table')
    keys,strings=proj['k'],proj['s']
    def dec(x):
        tag=x[0]
        if tag=='o': return {keys[k]:dec(v) for k,v in x[1]}
        if tag=='a': return [dec(v) for v in x[1]]
        if tag=='s': return strings[x[1]]
        if tag=='n': return None
        if tag=='b': return bool(x[1])
        if tag=='i': return x[1]
        if tag=='f': return float(x[1])
        raise ValueError('UNKNOWN_TAG:'+tag)
    out=dec(proj['r'])
    if sha_bytes(canonical_bytes(out))!=proj['h']: raise ValueError('SOURCE_HASH_MISMATCH')
    return out

def _apply_case(term,code):
    return term.upper() if code=='U' else term.title() if code=='T' else term.lower() if code=='L' else term

def decode_bound(proj,subset=None,mode='csil'):
    subset=subset or load_subset()
    if sha_bytes(canonical_bytes(subset))!=proj.get('q'): raise ValueError('LEGEND_OR_BINDING_HASH_MISMATCH')
    keys=proj.get('k'); strings=proj.get('s')
    if keys is None: raise ValueError('MISSING_DEPENDENCY:key_table')
    if strings is None: raise ValueError('MISSING_DEPENDENCY:fallback_string_table')
    by_id={x['csil_id']:x for x in subset['entries']}; by_symbol={x['symbol']:x for x in subset['entries']}
    def join(parts,sep):
        vals=[]
        for ref,cc in parts:
            ent=by_id.get(ref) if mode=='csil' else by_symbol.get(ref)
            if ent is None: raise ValueError('MISSING_DEPENDENCY:binding')
            vals.append(_apply_case(ent['term'],cc))
        return ''.join(vals) if sep=='CAMEL' else ('_' if sep=='UNDERSCORE' else '-').join(vals)
    def dec(x):
        tag=x[0]
        if tag=='o': return {keys[k]:dec(v) for k,v in x[1]}
        if tag=='a': return [dec(v) for v in x[1]]
        if tag=='s': return strings[x[1]]
        if tag in {'c','y'}:
            ent=by_id.get(x[1]) if tag=='c' else by_symbol.get(x[1])
            if ent is None: raise ValueError('MISSING_DEPENDENCY:binding')
            return _apply_case(ent['term'],x[2])
        if tag in {'m','z'}: return join(x[1],x[2])
        if tag=='n': return None
        if tag=='b': return bool(x[1])
        if tag=='i': return x[1]
        if tag=='f': return float(x[1])
        raise ValueError('UNKNOWN_TAG:'+tag)
    out=dec(proj['r'])
    if sha_bytes(canonical_bytes(out))!=proj['h']: raise ValueError('SOURCE_HASH_MISMATCH')
    return out

def reconstruct_archive_bytes(data):
    with zipfile.ZipFile(BytesIO(data),'r') as z:
        names=set(z.namelist())
        if 'manifest.json' not in names: raise ValueError('MISSING_DEPENDENCY:archive_manifest')
        if 'canonical.json' not in names: raise ValueError('MISSING_DEPENDENCY:canonical_record')
        manifest=json.loads(z.read('manifest.json'))
        for e in manifest['entries']:
            if e['path'] not in names: raise ValueError('MISSING_DEPENDENCY:'+e['path'])
            b=z.read(e['path'])
            if sha_bytes(b)!=e['sha256'] or len(b)!=e['size_bytes']: raise ValueError('ARCHIVE_ENTRY_INTEGRITY_FAILURE')
        out=json.loads(z.read('canonical.json'))
        if sha_bytes(canonical_bytes(out))!=manifest['source_record_hash']: raise ValueError('SOURCE_HASH_MISMATCH')
        return out

def reconstruct_file(path):
    path=Path(path)
    if path.suffix=='.zip': return reconstruct_archive_bytes(path.read_bytes())
    if path.suffix=='.txt': raise ValueError('REFUSED_DISPLAY_ONLY_PROJECTION_NOT_RECONSTRUCTIBLE')
    obj=json.loads(path.read_text(encoding='utf-8'))
    p=obj.get('p')
    if p=='N': return decode_normalized(obj)
    if p=='C': return decode_bound(obj,mode='csil')
    if p=='S': return decode_bound(obj,mode='semcrys')
    if obj.get('schema')=='goorrt.src.reactor_record.v0.1': return obj
    raise ValueError('REFUSED_DISPLAY_ONLY_OR_UNKNOWN_PROJECTION')
