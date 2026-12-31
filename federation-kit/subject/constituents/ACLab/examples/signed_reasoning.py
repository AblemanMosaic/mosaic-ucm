"""No CGRE or LLM required; hypothetical construction start decision."""
from mosaic_aclab.cli import invoke
from mosaic_aclab.core import root,canonical
from mosaic_aclab.reason_fixtures import make
p=make('start_example',['permit','materials','ready','start','delay'],['permit','materials','delay'],[('r1',['permit','materials'],'ready'),('r2',['ready'],'start'),('r3',['delay'],'!start')],['start','ready'])
q={'problem':p,'expected_problem_root':root(p)};c=invoke('reason-solve',q);v=invoke('reason-verify',dict(q,certificate=c,expected_certificate_root=root(c)))
print(canonical({'proof':c['proof'],'check':v,'authority_effect':'NONE'}).decode())
