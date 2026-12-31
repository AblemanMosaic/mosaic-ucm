"""Batch E: explicit bindings, representation projections and held receiver boundaries.
No implicit provider loading, no grants, no revision apply. CMBA is optional.
"""
from copy import deepcopy
from pathlib import Path
import hashlib, os, sys, subprocess, tempfile
from .model import canonical, digest, need, shape, strict_json, compile_model, verify_projection
from .runtime import lower, Held
from .verification import replay, verify_numeric, propose
from .integration import verify_executable

CMBA_PIN='fad457fd7a8fe4598da1280fbca90881cfc5e48a5dd410ab9c784ffcb19c70ca'
CMBA_VERSION='0.1.0a7'
SCOPE='CGRE_CANONICAL_JSON_SHA256'
PROFILES={k:'cgre.'+k+'.v1' for k in ('model','compilation','occurrence','mathematical-evidence','constitutional-revision')}

def ref(root):
    return {'scheme':'cgre.canonical-json.v0.1','algorithm':'SHA-256','digest_hex':root}

def prepare_binding(req):
    shape('binding-prepare-request',req);kind=req['kind'];s=req['subject'];roots={};parents={}
    if kind=='model':
        p=compile_model(s);roots=dict(p['domains'],model=p['model_root']);standing='VALIDATED_MODEL'
    elif kind=='compilation':
        e=s;verify_executable(e,e['executable_root']);p=e['projection'];roots=dict(p['domains'],model=p['model_root'],projection=p['projection_root'],executable=e['executable_root'],guards=digest(e['guards']),instructions=digest(e['instructions']),obligations=digest(p['obligations']));parents={'model':p['model_root']};standing=e['standing']
    elif kind=='occurrence':
        r=replay(s);q=s['request'];e=q['executable'];o=s['occurrence'];p=e['projection'];roots=dict(p['domains'],model=p['model_root'],executable=e['executable_root'],request=digest(q),initial=o['initial_root'],final=o['final_root'],head=o['head'],occurrence=o['occurrence_root'],guards=digest(o['guard_records']),replay=digest(r));parents={'executable':e['executable_root']};standing=r['termination']
    elif kind=='mathematical-evidence':
        r=verify_numeric(s);e=s['executable'];p=e['projection'];roots={'model':p['model_root'],'executable':e['executable_root'],'expression':digest(p['model']['expressions'][s['expression']]),'request':digest(s['request']),'certificate':s['receipt']['receipt'],'verification':digest(r)};parents={'executable':e['executable_root']};standing=r['standing']
    else:
        r=propose(s);roots={'executable':r['executable_root'],'parent-state':r['parent_state'],'parent-head':r['parent_head'],'parent-occurrence':r['parent_occurrence'],'proposal':r['proposal_root'],'proposed-ceiling':digest(r['proposed_ceiling']),'epochs':digest([r['from_epoch'],r['to_epoch']])};parents={'occurrence':r['parent_occurrence']};standing=r['standing']
    # Bind digest descriptors, not arbitrary large CGRE payloads in CMBA's finite codec.
    # All referenced source values are revalidated by the CGRE-side verifier.
    values={k:ref(v) for k,v in roots.items()};values['subject']=ref(digest(s));values['source-standing']=standing
    profile={'profile_id':PROFILES[kind],'profile_version':'v1','value_scope':SCOPE,'dimensions':sorted(values),'relation_ids':sorted(parents),'claim':'EXACT_REPRESENTATION_BINDING_ONLY','authority_effect':'NONE'}
    b={'schema':'mosaic.cgre.binding-plan.v0.1','kind':kind,'profile':profile,'values':values,'relations':{k:ref(v) for k,v in parents.items()},'authority_effect':'NONE'}
    return dict(b,plan_root=digest(b))

def native_call(plan, wheel=None):
    # Operator configuration only, never an input IR path. Exact selected wheel bytes.
    if wheel is None:wheel=os.environ.get('CGRE_CMBA_WHEEL')
    if not wheel or sys.version_info<(3,12):raise Held('CMBA_RUNTIME_UNAVAILABLE')
    try:
        p=Path(wheel)
        if not p.is_file():raise Held('CMBA_RUNTIME_UNAVAILABLE')
        need(p.stat().st_size<=8*1024*1024,'CMBA_WHEEL_LIMIT')
        raw=p.read_bytes();need(hashlib.sha256(raw).hexdigest()==CMBA_PIN,'CMBA_WHEEL_PIN')
        with tempfile.TemporaryDirectory(prefix='cgre-cmba-') as d:
            exact=Path(d)/'cmba_core-0.1.0a7-py3-none-any.whl';exact.write_bytes(raw)
            worker=Path(__file__).with_name('cmba_worker.py')
            cmd=[sys.executable,'-I','-S','-B',str(worker),str(exact)]
            proc=subprocess.run(cmd,input=canonical(plan),stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=d,timeout=20,check=False)
            if proc.returncode!=0:raise Held('CMBA_NATIVE_REFUSAL_OR_FAILURE')
            need(len(proc.stdout)<=1024*1024 and not proc.stderr,'CMBA_RESPONSE_BOUNDARY')
            result=strict_json(proc.stdout.decode('utf-8'))
            need(result['version']==CMBA_VERSION and result['inspection']['binding_root']==result['binding']['binding_root'],'CMBA_RESPONSE_CORRESPONDENCE')
            return result
    except (OSError,subprocess.TimeoutExpired) as exc:raise Held('CMBA_RUNTIME_FAILURE') from exc

def seal_binding(req, wheel=None):
    p=prepare_binding(req);n=native_call(p,wheel)
    b={'schema':'mosaic.cgre.custody-binding.v0.1','plan':p,'native':n,'runtime_sha256':CMBA_PIN,'standing':'NATIVE_CMBA_STRUCTURE_BOUND','authority_effect':'NONE','profile_admission':'UNREGISTERED_LOCAL_PROFILE','semantic_truth':'NOT_ESTABLISHED','current_use':'NOT_ESTABLISHED'}
    return dict(b,custody_root=digest(b))

def verify_binding(req,wheel=None):
    shape('binding-verify-request',req);old=req['sealed'];need(old['native']['binding']['binding_root']==req['expected_binding_root'],'CMBA_EXPECTED_ROOT');need(old['custody_root']==req['expected_custody_root'],'CUSTODY_EXPECTED_ROOT')
    # Recompute the source-derived plan, native binding and native agent inspection.
    # No use of self-supplied roots as an independent authorization.
    new=seal_binding(req['source'],wheel);need(new==old,'CUSTODY_CORRESPONDENCE')
    return {'binding_root':req['expected_binding_root'],'custody_root':req['expected_custody_root'],'standing':'NATIVE_CMBA_RECONSTRUCTION_PASS','authority_effect':'NONE','current_use':'NOT_ESTABLISHED'}

def semantic_projection(m):
    """Portable typed legend, NOT a SemCrys legend or integer identity claim."""
    p=compile_model(m);g=m['initial'];roster=[]
    for k,names in [('entity',g['nodes']),('type',m['types']),('relation',m['relations']),('rule',m['rules']),('expression',m['expressions'])]:
        roster.extend((k,n) for n in names)
    roster=sorted(roster);ids={pair:i for i,pair in enumerate(roster)}
    legend=[{'id':i,'kind':k,'label':n} for i,(k,n) in enumerate(roster)]
    body={'schema':'mosaic.cgre.semantic-projection.v0.1','model_root':p['model_root'],'legend':legend,'legend_root':digest(legend),'nodes':[[ids['entity',n],ids['type',t]] for n,t in sorted(g['nodes'].items())],'edges':[[ids['entity',a],ids['relation',r],ids['entity',b]] for a,r,b in g['edges']],'program':[ids['rule',r] for r in m['active']],'ceiling':[ids['rule',r] for r in m['ceiling']],'expressions':[[ids['expression',n],digest(e)] for n,e in sorted(m['expressions'].items())],'standing':'LOCAL_TYPED_PROJECTION','native_semcrys':'HELD','authority_effect':'NONE'}
    return dict(body,projection_root=digest(body))

def verify_semantic_projection(req):
    shape('semantic-projection-check-request',req);p=semantic_projection(req['model']);need(p==req['projection'] and p['projection_root']==req['expected_root'],'SEMANTIC_PROJECTION_CORRESPONDENCE')
    l=p['legend'];m=req['model'];need({l[i]['label']:l[t]['label'] for i,t in p['nodes']}==m['initial']['nodes'],'NODE_ROUNDTRIP');need([[l[a]['label'],l[r]['label'],l[b]['label']] for a,r,b in p['edges']]==m['initial']['edges'],'EDGE_ROUNDTRIP')
    need([l[i]['label'] for i in p['program']]==m['active'] and [l[i]['label'] for i in p['ceiling']]==m['ceiling'],'PROGRAM_ROUNDTRIP')
    return {'projection_root':p['projection_root'],'standing':'LOCAL_TYPED_ROUNDTRIP','native_semcrys':'HELD','authority_effect':'NONE'}
