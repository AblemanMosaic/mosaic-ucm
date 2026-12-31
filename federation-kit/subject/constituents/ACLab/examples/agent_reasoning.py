"""Finite what-if example: locally derived pins, no real-world authority."""
import json
from mosaic_aclab.cli import invoke
from mosaic_aclab.core import root,SCHEMA
p={'schema':SCHEMA,'id':'workflow-example','domain':'system-dependencies','vertices':['permit','excavation','foundation','inspection','independent-task'],'revisions':[[[0,1],[1,2],[2,3]],[[0,1],[2,3]]],'scope':'EXACT_DECLARED_FINITE_GRAPH'}
results=[]
for revision in (0,1):
    w=invoke('query',{'problem':p,'revision':revision,'source':0,'target':3})
    r=invoke('verify-query',{'problem':p,'witness':w,'expected_problem_root':root(p),'expected_witness_root':root(w)})
    results.append({'witness':w,'check':r})
print(json.dumps({'problem':p,'results':results,'authority_effect':'NONE'},indent=2))
