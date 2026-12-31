#!/usr/bin/env python3
"""Machine-operable bounded commitment reference, packing and passive verification."""
import argparse, collections, hashlib, json, struct, sys, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from mcct_semantics.receipt_shadow import *
from mcct_semantics.evidence import compare,commitment,digest
from mosaic_mcct.substrate2.api import load_request
from mcct_semantics.reference import parse,run
ABI=ROOT/'spec/maturity2-abi.json'
NATIVE={'canonical':'fixtures/substrate2/canonical.hlir','sha256':'fixtures/substrate1/sha256.hlir','rsc':'fixtures/substrate2/rsc.hlir',**{n:'fixtures/maturity2/'+n+'.hlir' for n in ('receipt_commit','sha_blocks','linkage')}}

def read(p):return json.loads(Path(p).read_bytes())

def verify(directory,supplementary=None):
    d=Path(directory);s=read(d/'summary.json');oc=read(d/'occurrence.json');cs=read(d/'comparisons.json');inv=read(d/'invocations.json');tim=read(d/'timing.json');bindings=read(d/'source-bindings.json');fixtures=read(d/'fixtures.json');states=read(d/'stream-states.json');legend=read(d/'knowledge/legend.json');ac=read(d/'knowledge/aclab.json');post=read(d/'knowledge/post-screen.json');feedback=read(d/'atlas-feedback.json');sel=read(d/'selection.json');donors=read(d/'upstream-replay.json')
    need(s['authority_effect']==oc['authority_effect']=='NONE' and s['live_effect_grants']==0,'BOUNDARY')
    need(oc['subject_root']==commitment('MCCT.T2.SUBJECT.V1',s) and oc['source_manifest_sha256']==digest((ROOT/'SHA256SUMS').read_bytes()),'SUBJECT_SOURCE')
    for name,value,domain,anchor in [('comparisons',cs,'COMPARISONS',s['recorded_comparisons_root']),('bindings',bindings,'SOURCES',s['source_bindings_root']),('invocations',inv,'INVOCATIONS',s['invocation_roster_root']),('timing',tim,'TIMING',oc['timing_root']),('states',states,'STREAM_STATES',oc['stream_states_root']),('knowledge',{'legend':legend,'aclab':ac,'post_screen':post,'feedback':feedback},'KNOWLEDGE',oc['knowledge_root'])]:need(commitment('MCCT.T2.'+domain+'.V1',value)==anchor,'ROOT:'+name)
    need(len(inv)==len(tim)==s['native_calls'] and [x['ordinal'] for x in inv]==[x['ordinal'] for x in tim]==list(range(1,len(inv)+1)),'CALL_DENOMINATOR')
    need(all(type(x['elapsed_ns']) is int and x['elapsed_ns']>=0 for x in tim),'TIMING')
    calls=collections.defaultdict(list)
    for x in inv:need(x['component'] in NATIVE,'COMPONENT');calls[x['label']].append(x)
    need(len(cs)==s['recorded_commitment_cases']+s['document_fixture_cases'] and len({x['label'] for x in cs})==len(cs),'COMPARISON_DENOMINATOR')
    need(sum(x['recorded_root_checked'] for x in cs)==s['recorded_root_checks'],'ROOT_DENOMINATOR')
    for x in cs:
        c=x['comparison'];need(compare(c['reference'],c['witnesses'])==c and c['disposition']=='MATCH_BOUNDED','COMPARISON_REPLAY');r=c['reference'];a=calls[x['label']];need([z['component'] for z in a]==['canonical','sha256','receipt_commit'] and all(z['exit']==0 for z in a),'COMPARISON_CALLS');need(a[1]['input_sha256']==r['preimage_sha256'] and a[1]['output_sha256']==digest(bytes.fromhex(r['root'])) and a[2]['output_bytes']==r['preimage_bytes']+32,'OUTPUT_BINDING')
        if x['profile']==PROFILES[0]:need(a[0]['output_sha256']==r['preimage_sha256'],'CANONICAL_OUTPUT_BINDING')
    need(len(fixtures)==s['interpreter_fixtures'],'FIXTURE_DENOMINATOR')
    for x in fixtures:
        p=parse((ROOT/NATIVE[x['component']]).read_bytes());b=bytes.fromhex(x['input_hex']);r=run(p,b);expected=bytes.fromhex(x['expected_hex']);need(r['status']==x['reference_status'] and r['output']==expected and ((r['status']==0)==x['ok_expected']),'REFERENCE_FIXTURE_REPLAY');a=calls[x['case']];need(len(a)==1 and a[0]['input_sha256']==digest(b) and a[0]['output_sha256']==digest(expected) and a[0]['exit']==x['native_status'],'FIXTURE_CALL_BINDING')
    need(read(d/'components.json')==s['native_components'] and set(x['component'] for x in s['native_components'])==set(NATIVE),'COMPONENT_ROSTER')
    for x in s['native_components']:
        n=x['component'];p=d/'native'/n;need(digest((ROOT/NATIVE[n]).read_bytes())==x['source_sha256'] and digest((p/'entry.elf').read_bytes())==x['elf_sha256'] and (p/'entry.elf').stat().st_size==x['bytes'] and digest((p/'typed.bin').read_bytes())==x['typed_sha256'],'ARTIFACT_BINDING')
    fixed='2d293af420c5c153a46b0c653f9fa7b4addb94e565aa95fa510abdf09072037f';need(digest((d/'native/stage2.elf').read_bytes())==digest((d/'native/stage3.elf').read_bytes())==fixed,'FIXED_POINT_RECORD')
    need(donors['r036']==donors['r049'] and donors['r049']['operation_count']==s['operations'] and donors['r049']['events']==s['recorded_events'],'DONOR_RECORDS')
    need(sel['native']['selected_index']==1 and sel['candidates'][1]['metrics']['INVOCATIONS']==s['fused_calls'] and sel['candidates'][0]['metrics']['INVOCATIONS']==s['split_calls'],'PREFERENCE_RECORD')
    need(legend['records_verified']==803 and feedback['record_root']==legend['motifs']['O024']['root'] and feedback['post_screen_root']==post['screens']['O024']['root'] and post['screens']['O024']['CM1_admission']=='NOT_ESTABLISHED','LEGEND_BINDING')
    need(ac['rows_checked']==s['recorded_events'] and feedback['aclab_graph_observation_root']==ac['observation_root'],'ACLAB_BINDING')
    replayed=0
    if supplementary:
        path=Path(supplementary);need(digest(path.read_bytes())==read(ABI)['supplementary_sha256'],'PRIVATE_INPUT_PIN')
        with zipfile.ZipFile(path) as z:
            prefix='supplementary-r001/receipts/state/ucm/';raw=z.read(prefix+'journal/EVENTS.jsonl');ev=[json.loads(b) for b in raw.splitlines()];head=json.loads(z.read(prefix+'journal/HEAD.json'));reg=json.loads(z.read(prefix+'REVOCATION-REGISTRY-G1.json'));pre=[json.loads(z.read(n)) for n in sorted(z.namelist()) if n.startswith(prefix+'integration/') and n.endswith('.json')]
        roots=[];full=[];index={x['label']:x for x in cs}
        for role,i,value,expected in objects(ev,pre,reg,head):
            label=role+':'+str(i);b=reference_bytes(value,PROFILES[0]);h=hashlib.sha256(b).digest();row=index[label]['comparison']['reference'];a=calls[label];wire=project(value,PROFILES[0]);need(row==observation(b,h) and (expected is None or h.hex()==expected) and a[0]['input_sha256']==a[2]['input_sha256']==digest(wire) and a[2]['output_sha256']==digest(b+h),'PRIVATE_PREIMAGE_REPLAY')
            if role=='event_body':roots.append(h)
            if role=='event_wire':full.append(b+b'\n')
            replayed+=1
        need(replayed==s['recorded_commitment_cases'] and b''.join(full)==raw and dependency_graph(ev)==read(d/'dependency-graph.json'),'JOURNAL_BYTE_REPLAY')
        wire=linkage_wire(ev,roots);a=calls['journal_linkage'];need(len(a)==1 and a[0]['input_sha256']==digest(wire) and a[0]['output_sha256']==digest(struct.pack('<Q',len(ev))),'LINKAGE_WIRE_REPLAY')
        chunks=calls['journal_file_sha256'];data=padded(raw);blocks=[data[i:i+65536] for i in range(0,len(data),65536)];need(len(chunks)==len(states)==len(blocks),'STREAM_DENOMINATOR');state=IV
        for block,a,h in zip(blocks,chunks,states):
            new=bytes.fromhex(h);need(len(new)==32 and a['input_sha256']==digest(state+block) and a['output_sha256']==digest(new),'STREAM_STATE_BINDING');state=new
        need(state.hex()==head['events_sha256']==digest(raw),'STREAM_FINAL_REFERENCE')
    return {'status':'PASS_PASSIVE_RECORD_REPLAY','recorded_cases':len(cs),'invocations':len(inv),'interpreter_fixtures':len(fixtures),'private_preimages_recomputed':replayed,'executed_archived_artifacts':False,'authority_effect':'NONE','standing':'INFORMATION_ONLY'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('operation',choices=('discover','pack','reference','verify'));p.add_argument('--profile',choices=PROFILES);p.add_argument('--input',type=Path);p.add_argument('--evidence',type=Path);p.add_argument('--supplementary',type=Path);a=p.parse_args()
    if a.operation=='discover':r=read(ABI)
    elif a.operation=='verify':need(a.evidence is not None,'EVIDENCE_REQUIRED');r=verify(a.evidence,a.supplementary)
    else:
        need(a.input is not None and a.profile is not None,'INPUT_AND_PROFILE_REQUIRED');v=load_request(a.input.read_bytes());w=project(v,a.profile);b=reference_bytes(v,a.profile);r={'profile':a.profile,'wire_hex':w.hex()} if a.operation=='pack' else {'profile':a.profile,'preimage_hex':b.hex(),'sha256':digest(b)}
    print(json.dumps(r,sort_keys=True,indent=2))
if __name__=='__main__':main()
