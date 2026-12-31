"""Private isolated worker, only called with byte-pinned CMBA wheel.
Uses real CMBA structural primitives and its agent inspection ABI.
"""
import json,sys
sys.path.insert(0,sys.argv[1])
from cmba_core.bindings import dimension,bind,relation,profile_reference
from cmba_agent.protocol import dispatch,distribution_version

def main():
    p=json.load(sys.stdin);v=p['values'];prof=p['profile'];ds=[dimension(k,'cgre.'+k,'cgre.binding-value.v1',x) for k,x in v.items()];rs=[relation(k,'cgre.depends-on',x) for k,x in p['relations'].items()]
    b=bind(profile_reference(prof),ds,relations=rs)
    i=dispatch('core',{'schema':'cmba.request.v0.1-i1','operation':'inspect','arguments':{'binding':b,'values':v,'expected_root':b['binding_root']}})
    # Agent dispatch wraps the core result; do not assert native evaluation of custom profiles.
    if 'dimensions' not in i:i=i['result']
    if not (i['status']=='BINDING_STRUCTURE_VALID' and all(x['commitment']=='MATCH' for x in i['dimensions']) and i['authority_effect']=='NONE'):
        raise ValueError('CMBA_INSPECTION_REFUSED')
    print(json.dumps({'version':distribution_version(),'binding':b,'inspection':i},sort_keys=True,separators=(',',':'),ensure_ascii=True))
if __name__=='__main__':main()
