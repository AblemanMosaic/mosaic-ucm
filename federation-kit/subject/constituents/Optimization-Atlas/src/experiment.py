"""One pure occurrence-comparison pipeline, separate witness profiles, no persistent reuse."""
from copy import deepcopy
from statistics import median
from core import canonical,digest,need,now,read
ARMS=('FULL_FRESH','FILTERED_FRESH','FILTERED_LOCAL_EXPECTED')

def run_trace(states,arm,project,candidate,reference,inverse=lambda s,x:None):
    need(arm in ARMS,'ARM');prior=None;out=None;cache={};records=[];compute=witness=0;calls=refs=0
    for s in states:
        start=now();p=project(s);key=canonical(p);hit=arm!='FULL_FRESH' and key==prior
        if not hit:out=candidate(s);calls+=1
        prior=key;compute+=now()-start;start=now()
        local_hit=arm=='FILTERED_LOCAL_EXPECTED' and key in cache
        if local_hit:expected=cache[key]
        else:
            expected=reference(s);refs+=1
            if arm=='FILTERED_LOCAL_EXPECTED':cache[key]=deepcopy(expected)
        need(out==expected,'REFERENCE_CORRESPONDENCE');inverse(s,out)
        records.append({'subject_root':digest(s),'projection_root':digest(p),'output_root':digest(out),'candidate_hit':hit,'local_expected_hit':local_hit});witness+=now()-start
    return {'compute_ns':compute,'witness_ns':witness,'total_ns':compute+witness,'candidate_calls':calls,'reference_calls':refs,'cache_entries':len(cache),'cache_serialized_payload_bytes':sum(len(k)+len(canonical(v)) for k,v in cache.items()),'trace':records}

def identities(rows):return [(r['subject_root'],r['projection_root'],r['output_root']) for r in rows]
def benchmark(states,project,candidate,reference,inverse):
    # Complete fresh qualification outside timing; every timed occurrence is checked against this fixed trace.
    qualification=run_trace(states,'FULL_FRESH',project,candidate,reference,inverse);arms={k:{'trials':[],'trace':None} for k in ARMS};base=identities(qualification['trace'])
    for i in range(5):
        for k in ARMS[i%3:]+ARMS[:i%3]:
            r=run_trace(states,k,project,candidate,reference,inverse);trace=r.pop('trace');need(identities(trace)==base,'TRACE_CORRESPONDENCE');a=arms[k];need(a['trace'] is None or a['trace']==trace,'TRACE_DETERMINISM');a['trace']=trace;a['trials'].append(r)
    for a in arms.values():a['median']={k:int(median([r[k] for r in a['trials']])) for k in a['trials'][0]}
    return {'fixture':states,'input_root':digest(states),'updates':len(states),'qualification':qualification,'arms':arms,'service':'exact pure output and full-subject occurrence identity; local expected comparison not fresh reference execution','scope':'new authored local fixtures; no persistent verified reuse'}

def qualify(s):
    from mosaic_cgre.optimized import Reachability
    from semcrys.second_pass import fractionate
    from cgre_m5.fractionation import incremental,inverse
    t=s.t;rows=[]
    for domain in ('graph','fractionation'):
        for case,period,seed in [('dense',1,3301),('mixed',4,3302),('metadata',12,3303)]:
            if domain=='graph':
                states=t.graph_fixtures(48,24,period,seed);proj=t.graph_projection;candidate=lambda x:Reachability(x['vertices'],x['visible_edges']).opens();ref=lambda x:t.oracle(x['vertices'],x['visible_edges']);inv=lambda x,y:None;meta='annotations'
            else:
                states=t.event_fixtures(1000,16,period,seed);proj=t.event_projection;candidate=lambda x:t.event_compute(x,incremental);ref=lambda x:t.event_compute(x,fractionate);inv=lambda x,y:inverse(*y,len(x['sizes']),x['events']);meta='metadata'
            # Revisit a nonadjacent state, then change the consumer version. Retain distinct full occurrence identities.
            x=deepcopy(states[0]);x[meta]['sequence']=len(states);states.append(x);x=deepcopy(x);x[meta]['sequence']=len(states);x['consumer_version']+=':successor';states.append(x)
            r=benchmark(states,proj,candidate,ref,inv);r.update(domain=domain,case=case);rows.append(r);print('transfer',domain,case,flush=True)
    return rows

def select_native(s,rows,legend_root):
    """Reuse D's native-validated contract shape; explicitly revise the witness meaning and scope."""
    from ucm import realization as rsc
    template=read(s.paths['D']/'evidence/native-rsc.json')[0]['contract'];out=[]
    for b in rows:
        for profile in ('FRESH_REQUIRED','LOCAL_EXPECTED_PERMITTED'):
            keys=list(ARMS[:2] if profile=='FRESH_REQUIRED' else ARMS);cid='ATLAS.E.'+b['domain'].upper()+'.'+b['case'].upper()+'.'+profile
            c=deepcopy(template);c.pop('root');c['contract_id']=cid;c['subject'].update(subject_id=cid,subject_schema='mosaic.atlas.e.transfer.v1',source_roots=['sha256:'+b['input_root'],'sha256:'+legend_root],preserved_identity=['FULL_STATE','OUTPUT_CORRESPONDENCE','OCCURRENCE_COMPARISON']);c['possibility']['excluded_claims']=['production authority','general equivalence','persistent reuse','fresh witness on cached occurrence']
            c['axes'][0].update(label='Completed local compute and witness profile',domain={'values':keys},default=keys[0]);c['constraints'][0].update(terms={'axis':'ENGINE','values':keys},explanation='Declared local witness scope; fresh or local expected; no persistent reuse.');c['objectives'][0]['measurement']='Observed local median including declared per-occurrence comparison'
            target=c['lowering']['targets'][0];target.update(target_id='ATLAS.E.CEIR',preservation_criteria=c['subject']['preserved_identity'],known_losses=['No general equivalence, canonical admission or persistent reuse. Local expected is not a fresh witness.'])
            c=rsc.validate_contract(c);items=[{'configuration':{'ENGINE':k},'metrics':{'TOTAL_NS':b['arms'][k]['median']['total_ns']}} for k in keys];r=rsc.select_configuration(c,items);win=r['selected_configuration']['ENGINE'];need(win in keys and b['arms'][win]['median']['total_ns']==min(x['metrics']['TOTAL_NS'] for x in items),'NATIVE_SELECTION');out.append({'domain':b['domain'],'case':b['case'],'profile':profile,'contract':c,'selection':r,'projection':rsc.project_to_ucl_tessera(c)})
    return out
