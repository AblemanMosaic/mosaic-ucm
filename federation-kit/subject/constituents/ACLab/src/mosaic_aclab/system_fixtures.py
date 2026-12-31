"""Synthetic construction scenario, cost units are not estimates or dollars."""
from copy import deepcopy
from .systems import PROFILE
from .reasoning import PROFILE as REASON

def fixtures():
    h=9
    p={'schema':PROFILE,'id':'base','horizon':h,'resources':{'crew':{'capacity':[2]*h,'rate':[10,10,12,12,15,15,20,20,20]},'machine':{'capacity':[1]*h,'rate':[8]*h}},'tasks':[
        {'id':'excavate','duration':2,'release':0,'deadline':h,'demand':{'crew':1,'machine':1},'fixed_cost':20},
        {'id':'form','duration':2,'release':0,'deadline':h,'demand':{'crew':1},'fixed_cost':25},
        {'id':'inspect','duration':1,'release':0,'deadline':h,'demand':{'crew':1},'fixed_cost':15},
        {'id':'stage','duration':2,'release':0,'deadline':h,'demand':{'crew':1},'fixed_cost':5}],
       'dependencies':[['excavate','form'],['form','inspect'],['stage','form']],
       'gate':{'schema':REASON,'id':'construction_gate','atoms':['clearance','materials','proceed','stop'],'facts':['clearance','materials'],'rules':[{'id':'r1','if':['clearance','materials'],'then':'proceed'},{'id':'r2','if':['stop'],'then':'!proceed'}],'queries':['proceed'],'max_scans':16,'scope':'DECLARED_SIGNED_HORN_ONLY'},'max_probes':100000,'scope':'HYPOTHETICAL_FINITE_NO_EFFECTS'}
    out=[p]
    def add(id,fn):
        q=deepcopy(p);q['id']=id;fn(q);out.append(q)
    add('permit_conflict',lambda q:q['gate']['facts'].append('stop'))
    add('permit_missing',lambda q:q['gate'].update(facts=['materials']))
    add('stop_order',lambda q:q['gate'].update(facts=['materials','stop']))
    add('material_delay',lambda q:q['tasks'][3].update(release=3))
    add('crew_shortage',lambda q:q['resources']['crew'].update(capacity=[1]*h))
    add('machine_outage',lambda q:q['resources']['machine'].update(capacity=[0]*h))
    add('inspect_deadline',lambda q:q['tasks'][2].update(deadline=4))
    add('cycle',lambda q:q['dependencies'].append(['inspect','excavate']))
    add('hypothetical_dependency_removal',lambda q:q['dependencies'].remove(['stage','form']))
    def delayed_removal(q):
        q['tasks'][3].update(release=3);q['dependencies'].remove(['stage','form'])
    add('delayed_dependency_removal',delayed_removal)
    add('search_hold',lambda q:q.update(max_probes=1))
    add('search_incumbent_hold',lambda q:q.update(max_probes=6))
    add('gate_budget',lambda q:q['gate'].update(max_scans=1))
    add('cost_window',lambda q:q['resources']['crew'].update(rate=[50,50,10,10,10,10,10,10,10]))
    def cost_tie(q):
        q['tasks'][3].update(duration=1);q['resources']['crew'].update(rate=[50,10,10,10,10,10,10,10,10])
    add('cost_tie_break',cost_tie)
    for q in out:q['dependencies'].sort()
    return out
