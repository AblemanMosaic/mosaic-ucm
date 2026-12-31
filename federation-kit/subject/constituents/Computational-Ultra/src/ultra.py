"""Candidate computational legend, with no execution or admission authority."""
import base64, hashlib, json, lzma, re, tempfile, zipfile, zlib, sys
from pathlib import Path
from contextlib import contextmanager
ROOT=Path(__file__).resolve().parents[1]
NS='mosaic.computational-ultra.candidate.v1'
KINDS=('BLOB','OCCURRENCE','MOTIF','RECIPE','REALIZATION','SITUATION','CLAIM','COST','RELATION','ANTIPATTERN','ADMISSION_REF')
PINS={'semcrys':'5e809e7ccad168e70a6466ea08645a2fa65e4f93624f80431d6e0565d1581ccc','batch_b':'63c310c0e64f946fd622f60a71c396cac263668c43628b5b7248744b6bc7c30a','m4':'694c1a6668191c6e82f78452a86ea69bac1aac9ef60a958226035b9c0b724532','mcg_transcript':'8dd04442e802972752cce169fcf33c4309b32206162b77c19d79177bec7dbe37'}
def need(ok,code):
    if not ok: raise ValueError(code)
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(x):return sha(canon(x))
def read(p):return json.loads(Path(p).read_bytes())
def write(p,x):Path(p).write_bytes(canon(x)+b'\n')
def sealed(x):return {**x,'root':digest(x)}
def checked(x):
    need(type(x) is dict and x.get('root')==digest({k:v for k,v in x.items() if k!='root'}),'ROOT_MISMATCH');return x
def pin(p,kind):
    p=Path(p);need(sha(p.read_bytes())==PINS[kind],'INPUT_PIN:'+kind);return p
@contextmanager
def semcrys_source(archive):
    p=pin(archive,'semcrys')
    with tempfile.TemporaryDirectory(prefix='cul-semcrys-') as d:
        with zipfile.ZipFile(p) as z:
            need(len(z.namelist())==len(set(z.namelist())),'ZIP_DUPLICATE')
            for i in z.infolist():
                q=Path(i.filename);need(not q.is_absolute() and '..' not in q.parts and '\\' not in i.filename and ':' not in i.filename,'ZIP_PATH');need((i.external_attr>>16)&0o170000!=0o120000,'ZIP_SYMLINK')
            z.extractall(d)
        src=str(Path(d)/'semcrys-core-main/src');sys.path.insert(0,src)
        try:yield src
        finally:sys.path.remove(src)
def record(kind,key,title,payload,standing,refs=(),tags=()):
    need(kind in KINDS and type(key) is str and key and type(title) is str,'RECORD_ID')
    return sealed({'kind':kind,'key':key,'title':title,'payload':payload,'standing':standing,'refs':list(refs),'tags':sorted(set(tags)),'authority_effect':'NONE','execution_authorized':False})
def termset(text):return set(re.findall(r'[a-z0-9]+',text.lower()))
def row_terms(r):return termset(' '.join([r['kind'],r['key'],r['title'],*r['tags'],*r['refs']]))
def address(m,row):return {'legend_namespace':NS,'legend_version_root':m['root'],'kind':row['kind'],'local_integer':row['local_integer']}
def make_meta(rows,registry,leg_bytes,parent):
    directory=[];postings={};keys=set()
    for i,r in enumerate(rows,1):
        checked(r);k=(r['kind'],r['key']);need(k not in keys,'DUPLICATE_KEY');keys.add(k)
        terms=sorted(row_terms(r));directory.append({'local_integer':i,'kind':r['kind'],'key':r['key'],'title':r['title'],'record_root':r['root'],'terms':terms,'standing':r['standing']})
        for t in terms:postings.setdefault(t,[]).append(i)
    return sealed({'schema':'mosaic.cul.snapshot.v1','namespace':NS,'parent_root':parent,'registry_root':registry['registry_root'],'leg_sha256':sha(leg_bytes),'record_count':len(rows),'counts':{k:sum(x['kind']==k for x in rows) for k in KINDS},'directory':directory,'postings':postings,'search_scope':'kind/key/title/tags/refs case-folded alphanumeric terms AND; not semantic similarity','admission_ref_absence':'HELD_NO_EXTERNAL_CURRENT_USE_RECORD','standing':'CANDIDATE_ONLY','authority_effect':'NONE'})
def verify_meta(meta,registry):
    from semcrys_core.semantic import validate_registry
    checked(meta);need(meta['namespace']==NS and validate_registry(registry)==meta['registry_root'],'REGISTRY_BINDING')
    d=meta['directory'];need(meta['record_count']==len(d)==registry['entry_count'],'DENOMINATOR');need(len({(x['kind'],x['key']) for x in d})==len(d),'DUPLICATE_ADDRESS')
    need(meta['counts']=={k:sum(x['kind']==k for x in d) for k in KINDS},'KIND_COUNTS');expected={}
    for i,(r,s) in enumerate(zip(d,registry['entries']),1):
        need(r['local_integer']==s['integer_id']==i and r['kind'] in KINDS and s['semantic_key']==r['kind']+':'+r['key'] and s['surface']==f'CUL{i:06d}','DIRECTORY_REGISTRY')
        for t in r['terms']:expected.setdefault(t,[]).append(i)
    need(expected==meta['postings'],'POSTINGS_BINDING');return meta
MODES={'seekable':'records.mleg','leg':'records.leg','whole':'whole.mleg','xz':'records.json.xz','zlib':'records.json.zlib','json':'records.json'}
class Store:
    def __init__(self,directory,mode='seekable'):
        from streaming_legend.core import LegendReader
        from semcrys.seekable_metalegend import SeekableMetalegendReader
        p=Path(directory);self.meta=verify_meta(read(p/'snapshot.json'),read(p/'registry.json'));self.directory=self.meta['directory'];self.by_key={(x['kind'],x['key']):x for x in self.directory};self.tmp=None;self.mode=mode
        files=checked(read(p/'payloads.json'));need(files['snapshot_root']==self.meta['root'],'PAYLOAD_SNAPSHOT');need(mode in MODES,'UNKNOWN_MODE');name=MODES[mode];f=p/name;data=f.read_bytes();need(sha(data)==files['files'][name]['sha256'] and len(data)==files['files'][name]['bytes'],'PAYLOAD_BYTES')
        if mode=='seekable':
            self.reader=SeekableMetalegendReader(f,auto_promote=False);need(self.reader.header['source_legend_sha256']==self.meta['leg_sha256'],'METALEGEND_BINDING')
        elif mode=='leg':
            need(sha(data)==self.meta['leg_sha256'],'LEG_BINDING');self.reader=LegendReader(f);self.reader.verify(check_duplicates=False)
        elif mode=='whole':
            from semcrys.recursive_metalegend import restore
            self.tmp=tempfile.TemporaryDirectory(prefix='cul-hydrate-');q=Path(self.tmp.name)/'restored.leg';restore(f,q);need(sha(q.read_bytes())==self.meta['leg_sha256'],'WHOLE_RESTORE');self.reader=LegendReader(q)
        else:
            body=lzma.decompress(data) if mode=='xz' else zlib.decompress(data) if mode=='zlib' else data
            self.rows=json.loads(body);need(len(self.rows)==len(self.directory),'ROW_COUNT');self.reader=None
        if self.reader is not None:need(self.reader.count==len(self.directory),'READER_COUNT')
    def close(self):
        if self.tmp:self.tmp.cleanup();self.tmp=None
    def get(self,addr):
        need(type(addr) is dict and set(addr)=={'legend_namespace','legend_version_root','kind','local_integer'},'ADDRESS_SCHEMA');i=addr['local_integer'];need(type(i) is int and 1<=i<=len(self.directory) and addr['legend_namespace']==NS and addr['legend_version_root']==self.meta['root'],'ADDRESS_SCOPE');entry=self.directory[i-1];need(addr['kind']==entry['kind'],'ADDRESS_KIND')
        r=json.loads(self.reader.get(i)) if self.reader is not None else self.rows[i-1];checked(r);need(r['root']==entry['record_root'] and r['key']==entry['key'] and r['kind']==entry['kind'] and r['title']==entry['title'] and sorted(row_terms(r))==entry['terms'],'RECORD_BINDING');return r
    def by_id(self,kind,key):
        need((kind,key) in self.by_key,'UNKNOWN_KEY');return self.get(address(self.meta,self.by_key[kind,key]))
    def search(self,q,kind=None):
        need(kind is None or kind in KINDS,'UNKNOWN_KIND');terms=termset(q);need(bool(terms),'EMPTY_QUERY');ids=set.intersection(*(set(self.meta['postings'].get(t,[])) for t in sorted(terms)))
        return [address(self.meta,self.directory[i-1]) for i in sorted(ids) if kind is None or self.directory[i-1]['kind']==kind]
    def all(self):return [self.get(address(self.meta,row)) for row in self.directory]
    def __enter__(self):return self
    def __exit__(self,*args):self.close()
def translation(old,new):
    need(new['parent_root']==old['root'],'NOT_SUCCESSOR');n={(r['kind'],r['key']):r for r in new['directory']};out=[]
    for r in old['directory']:
        x=n.get((r['kind'],r['key']));state='UNCHANGED' if x and x['record_root']==r['record_root'] else 'REVISED' if x else 'REMOVED'
        out.append({'from':address(old,r),'to':address(new,x) if x else None,'state':state,'old_record_root':r['record_root'],'new_record_root':x['record_root'] if x else None,'reuse_authorized':False})
    return sealed({'from_root':old['root'],'to_root':new['root'],'rows':out,'authority_effect':'NONE'})
def translate(mapping,old,new,addr):
    checked(mapping);need(mapping==translation(old,new),'TRANSLATION_MISMATCH');result=next((r for r in mapping['rows'] if r['from']==addr),None);need(result is not None,'ADDRESS_NOT_IN_PREDECESSOR');return result
