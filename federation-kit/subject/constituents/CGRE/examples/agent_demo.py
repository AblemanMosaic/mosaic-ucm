"""Portable CLI-only client example. Run after installing mosaic-cgre.
All pins in this demo are locally generated; they are not third-party attestations.
"""
import hashlib,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent

def root(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')).hexdigest()
def call(op,x):
    p=subprocess.run([sys.executable,'-B','-m','mosaic_cgre',op,'--input','-','--json'],input=json.dumps(x),text=True,capture_output=True)
    if p.stderr or p.returncode not in (0,3):raise RuntimeError(p.stderr or p.stdout)
    r=json.loads(p.stdout)
    if r['authority_effect']!='NONE' or r['standing'] not in ('PASS','HELD'):raise RuntimeError(r)
    return r['result']
def main():
    m=json.loads((HERE/'reflection.standalone.json').read_text(encoding='utf-8'))
    p=call('compile',m);e=call('lower',{'projection':p,'guards':{}})
    s={'executable':e,'expected_root':e['executable_root']}
    plan=call('plan',dict(s,goal_type='C'));assert plan['standing']=='GOAL_FOUND'
    q=dict(s,plan=plan['plan'],actions=plan['actions']);o=call('execute',q)
    v={'request':q,'occurrence':o,'expected_root':e['executable_root'],'expected_request_root':root(q),'expected_head':o['head'],'expected_occurrence_root':o['occurrence_root']}
    replay=call('replay',v);evidence=call('evidence',v)
    print(json.dumps({'termination':o['termination'],'rules':[a['rule'] for a in q['actions']],'replay':replay,'evidence':evidence,'authority_effect':'NONE'},sort_keys=True,indent=2))
if __name__=='__main__':main()
