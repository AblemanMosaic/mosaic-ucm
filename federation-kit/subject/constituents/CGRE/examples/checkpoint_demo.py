"""Machine-only example of pure checkpoint/resume; no storage permission implied."""
import json,sys,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def op(name,value):
    r=subprocess.run([sys.executable,'-B','-m','mosaic_cgre',name,'--input','-'],input=json.dumps(value),text=True,capture_output=True,check=True);return json.loads(r.stdout)['result']
def main():
    m=json.loads((ROOT/'examples/reflection.standalone.json').read_text());p=op('compile',m);e=op('lower',{'projection':p,'guards':{}});s={'executable':e,'expected_root':e['executable_root']};a=op('plan',dict(s,goal_type='B'));b=op('plan',dict(s,goal_type='C'));q=dict(s,plan=a['plan'],actions=a['actions']);o=op('execute',q)
    # Digest rule is the declared canonical JSON contract, not a trusted signature.
    import hashlib
    rq=hashlib.sha256(json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')).hexdigest()
    v={'request':q,'occurrence':o,'expected_root':s['expected_root'],'expected_request_root':rq,'expected_head':o['head'],'expected_occurrence_root':o['occurrence_root']};cp=op('checkpoint-prepare',v);op('checkpoint-check',{'checkpoint':cp,'expected_checkpoint_root':cp['checkpoint_root']});r=op('checkpoint-resume',{'checkpoint':cp,'expected_checkpoint_root':cp['checkpoint_root'],'goal_type':'C','actions':b['actions'][len(a['actions']):]});whole=op('execute',dict(s,plan=b['plan'],actions=b['actions']));assert whole==r['verified']['occurrence'];print(json.dumps({'prefix':r['prefix_events'],'suffix':r['suffix_events'],'one_shot_identical':True,'authority_effect':'NONE','current_use':r['current_use']},sort_keys=True))
if __name__=='__main__':main()
