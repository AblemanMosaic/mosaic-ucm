"""Check the complete Hosted binding without native execution."""
from pathlib import Path
from fractions import Fraction
import json,hashlib,struct,zipfile
def verify(A):
    from ucm import amcas
    from uclop.canonical import root
    def require(ok,msg):
        if not ok:raise ValueError(msg)
    def read(x):return json.loads(x.read_bytes())
    def pin(x):return hashlib.sha256(x.read_bytes()).hexdigest()
    D=A/'classification'
    manifest=read(D/'MANIFEST.json')
    docs={}
    for n,h in manifest['files'].items():
        require(Path(n).name==n and pin(D/n)==h,'MEMBER')
        docs[n[:-5]]=read(D/n)
    i=docs['identity'];c=docs['AMCAS-CONTRACT'];ir=docs['INTEGRATION-IR'];cco=docs['CCO']
    require(i['edition']==manifest['edition']=='R030-FIX1' and not manifest['admission'] and not i['live'],'SCOPE')
    for n,h in docs['inputs'].items():
        path=(A/n).resolve()
        require(path.is_relative_to(A.resolve()) and pin(path)==h,'INPUT')
    require(all(docs['inputs'][k]==v for k,v in docs['sources'].items()),'SOURCE')
    require(root(docs['sources'])==i['source_root']==c['subject']['source_root']==cco['subject'] and
            root(docs['inputs'])==c['subject']['manifest_root'] and
            root(i)==c['integration_boundary']['control_plane_root'] and
            c['realization_contract']['subject']['source_roots']==[i['source_root'],root(i)],'ROOTS')
    require(amcas.compile_contract(c)==ir and c['contract_root']==cco['contract'] and ir['ir_root']==cco['ir'],'AMCAS')
    ids={r['id'] for r in cco['edges']}
    require(ids=={r['id'] for r in c['cm1']['requirements']} and len(ids)==len(cco['edges'])==10,'EDGE_SET')
    require(set(cco['joins'])=={r['id'] for r in ir['obligations']} and len(cco['joins'])==13 and
            all(v and set(v)<=ids for v in cco['joins'].values()),'JOINS')
    for edge in cco['edges']:
        require(edge['evidence'] and all(manifest['files'][k]==v for k,v in edge['evidence'].items()),'WITNESS')
    prod=pin(A/i['artifact'])
    require(prod==i['product']==cco['product']=='e7734869f41ab22171cc9bb6594418b76fafbab88e38f108845fb0f85e1d9fef','IMAGE')
    require(pin(A/i['container'])==i['container_sha256'],'ZIP')
    with zipfile.ZipFile(A/i['container']) as z:
        require(len(z.namelist())==3 and {n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}==i['required_files'],'PAYLOAD')
    require(pin(A/'source/calculator.hlir')==docs['core']['source'] and len(docs['core']['symbols'])==286,'MAPPING')
    outputs=read(A/'native/outputs.json')
    require(outputs['build']==outputs['restored'] and outputs['build']['hosted/MosaicCalculator.exe']==prod and outputs['changed']['hosted/MosaicCalculator.exe']!=prod,'RESTORATION')
    pairs=list(struct.iter_unpack('<QQ',(A/'native/pairs.bin').read_bytes()))
    require(len(pairs)==1544,'INPUTS')
    def val(x):return Fraction((x&1073741823)*(-1 if x>>63 else 1),(x>>30)&1073741823) if x else None
    for phase,k in [('build','original'),('changed','changed'),('restored','restored')]:
        cap=536870911 if phase=='changed' else 1073741823
        results=[]
        for a,b in pairs:
            x,y=val(a),val(b);z=x/y if x is not None and y else None
            results.append(0 if z is None or max(abs(z.numerator),z.denominator)>cap else abs(z.numerator)|(z.denominator<<30)|(int(z<0)<<63))
        if phase=='build':original=results
        different=sum(x!=y for x,y in zip(original,results))
        actual=A/'native'/(phase+'.bin')
        row=docs['recovery']['chain'][k]
        require(actual.read_bytes()==struct.pack('<1544Q',*results) and row['results']==pin(actual)
            and row['outputs']==outputs[phase] and row['product']==outputs[phase]['hosted/MosaicCalculator.exe']
            and row['limit']==cap and different==row['different']==(78 if phase=='changed' else 0),'ORACLE')
    pr,=read(D/'CLASS.json')['projections'];a=read(D/'ASSESSMENT.json')
    refs=dict(AMCAS=c['contract_root'],CCO=pin(D/'CCO.json'),REALIZATION=pin(D/'recovery.json'),RECONSTRUCTION=pin(A/'native/outputs.json'),CORRESPONDENCE=pin(D/'core.json'))
    require(pr['authority_effect']=='NONE' and pr['execution_permission']=='NONE_FROM_CLASSIFICATION' and
            pr['artifact_sha256']==prod and pr['edition']=='r030-fix1' and pr['class_number']==1 and
            pr['manifest']==pin(D/'MANIFEST.json') and pr['required_files']==i['required_files'] and
            pr['evidence_revision']==root([pr['manifest'],refs]) and {x['kind']:x['ref'] for x in pr['evidence']}==refs and
            a['status']=='CONFORMS' and a['scope']=='BUILDER_LOCAL' and
            all(pr[k]==a['finding'][k]==v for k,v in a['selected'].items()),'CLASS_BINDING')
    return dict(classification=pin(D/'CLASS.json'),assessment='BUILDER_LOCAL',edges=len(ids),joins=len(cco['joins']),oracle_cases=4632 ,authority_effect='NONE')
