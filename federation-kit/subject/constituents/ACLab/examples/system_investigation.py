"""Run the hypothetical construction scenario set with no external dependencies."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from mosaic_aclab.cli import invoke
from mosaic_aclab.core import root
ps=invoke('system-fixtures');result=invoke('system-investigate',{'scenarios':ps,'expected_roots':[root(p) for p in ps]})
for r in result['results']:
    c=r['certificate'];a=c['candidate'];print(json.dumps({'id':r['id'],'schedule':c['status'],'gate':c['gate_verdict'],'proceed':c['proceed_standing'],'makespan':a and a['makespan'],'cost_units':a and a['cost_units'],'delta':r['delta_from_first_optimal'],'authority_effect':'NONE'},sort_keys=True))
