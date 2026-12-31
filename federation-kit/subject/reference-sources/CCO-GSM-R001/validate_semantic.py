"""Check the declared semantic structure of this edition. No network or writes."""
from collections import Counter
from pathlib import Path
import json
import sys
sys.dont_write_bytecode = True
from validate import ROOT, check, load

SINGLE_FIELDS = {'domain','range','projection','class','case','relation','subject','object'}


def verify(root=ROOT):
    reg = load(root/'schema/REFERENCE_FIELDS.json')['types']
    objects = {}
    for path in sorted((root/'objects').rglob('*.json')):
        env = load(path)
        check(env['local_key'] not in objects, 'duplicate current key')
        objects[env['local_key']] = env
    buckets = {}
    refs = 0
    for key, env in objects.items():
        typ = env['object_type']
        buckets.setdefault(typ, set()).add(key)
        check(typ in reg, 'unregistered object type: '+typ)
        registration = reg[typ]
        check(env['standing'] in registration['allowed_standing'], 'standing: '+key)
        fields = env['content']['data']
        check(fields and env['content']['title'].strip(), 'empty record: '+key)
        source_keys = env['provenance']['source_refs']
        check(isinstance(source_keys,list) and len(set(source_keys))==len(source_keys), 'source array: '+key)
        check(bool(source_keys) == (typ!='source'), 'source coverage: '+key)
        for s in source_keys:
            check(objects[s]['object_type']=='source','invalid source: '+key)
            refs+=1
        links = env['content']['links']
        check(set(links)==set(registration['links']), 'reference fields: '+key)
        for field, targets in links.items():
            check(isinstance(targets,list) and targets and len(set(targets))==len(targets), 'empty or repeated reference: '+key)
            if field in SINGLE_FIELDS:
                check(len(targets)==1,'singleton field: '+key)
            for t in targets:
                check(objects[t]['object_type']==registration['links'][field], 'type mismatch: '+key+'/'+field)
                refs+=1
    check(set(buckets)==set(reg),'uninstantiated or unregistered type')
    def links(key):
        return objects[key]['content']['links']
    def data(key):
        return objects[key]['content']['data']
    for k in buckets['case_edge']:
        e = links(k)
        sig = links(e['relation'][0])
        for arg,role in [('subject','domain'),('object','range')]:
            node = links(e[arg][0])
            check(node['class']==sig[role], 'edge endpoint class: '+k)
            check(node['case']==e['case'],'edge case scope: '+k)
    for k in buckets['non_implication']:
        check(all(data(k).get(f) for f in ['premise','unsupported_conclusion','counterexample','additional_warrant']), 'missing counterexample or warrant: '+k)
    for k in buckets['counterfactual_case']:
        check(all(data(k).get(f) for f in ['assumptions','observations','warranted_reading','changed_fact','distinction']), 'incomplete case: '+k)
    for k in buckets['claim']:
        check(data(k).get('scope') and data(k).get('defeater_or_limit'), 'claim ceiling: '+k)
    coverage = Counter(links(k)['projection'][0] for k in buckets['coverage_row'])
    check(coverage == Counter({k:1 for k in buckets['projection']}),'coverage must bind each projection once')
    roles = Counter(data(k)['scope'] for k in buckets['projection'])
    check(roles=={'domain projection':12,'cross-cutting governance':1},'candidate scope composition')
    for f,t in [('projections','projection'),('axes','dimension'),('bridges','crosswalk'),('cases','counterfactual_case'),('open_questions','open_question')]:
        check(set(links('TOPIC-CCO')[f])==buckets[t], 'topic map branch: '+f)
    check(buckets['resource_judgment']=={'J-DEC','J-EST','J-CMT','J-OBS'}, 'resource distinctions')
    check(buckets['native_home_case']=={'H-MODEL','H-REAL','H-CO'}, 'native-home coverage')
    check(buckets['correspondence_obligation']=={'O-MS','O-SB','O-ME'}, 'three correspondence boundaries')
    check(objects['C-GOML']['provenance']['source_refs'] != objects['C-GOML-JULY']['provenance']['source_refs'], 'GOML source scopes collapsed')
    return {'status':'PASS','reference_values_checked':refs,'typed_case_edges_checked':len(buckets['case_edge']),'coverage_rows':len(coverage),'object_types':len(buckets),'known_unresolved_local_references':0}


if __name__ == '__main__':
    try:
        print(json.dumps(verify(), indent=2))
    except (KeyError, TypeError, ValueError, OSError) as err:
        raise SystemExit('FAIL: '+str(err))
