"""Batch B: immutable prepared recognition; research candidates, never effect grants."""
from dataclasses import dataclass
from .core import validate,canonical,root,need,strict_json
from .realizations import ARMS

PROFILE='mosaic.aclab.applicability.v2'

def features_v2(q):
    validate(q)
    return _features(q)

def _features(q):
    # Each edge roster is already validated as canonical. Merge two sorted lists,
    # retaining only distinct changed origins; no closure or target timing needed.
    def changed(a,b):
        i=j=0; origins=set()
        while i<len(a) and j<len(b):
            if a[i]==b[j]: i+=1;j+=1
            elif a[i]<b[j]: origins.add(a[i][0]);i+=1
            else: origins.add(b[j][0]);j+=1
        origins.update(e[0] for e in a[i:]);origins.update(e[0] for e in b[j:]);return len(origins)
    n=len(q['vertices']);h=len(q['revisions'])-1
    m=max((changed(a,b) for a,b in zip(q['revisions'],q['revisions'][1:])),default=0)
    return {'vertices':n,'updates':h,'max_changed_sources':m,
            'roster_band':'64-128' if 64<=n<=128 else ('1-63' if n<64 else '129-512'),
            'revision_band':'4-8' if 4<=h<=8 else ('0-3' if h<4 else '9-16'),
            'edit_band':'none' if not m else 'local' if m<=2 else 'broad' if 4*m>=n else 'intermediate'}

def key(f): return '/'.join(f[k] for k in ('roster_band','revision_band','edit_band'))

@dataclass(frozen=True,slots=True)
class PreparedProblem:
    problem_root:str
    feature_key:str
    # Canonical immutable input snapshot, not a caller's mutable dictionary.
    snapshot:bytes
    def problem(self):return strict_json(self.snapshot)

@dataclass(frozen=True,slots=True)
class PreparedPolicy:
    policy_root:str
    table:tuple


def prepare_problem(q,expected_root=None):
    validate(q);raw=canonical(q);import hashlib
    h=hashlib.sha256(raw).hexdigest()
    need(expected_root is None or h==expected_root,'PROBLEM_PIN_MISMATCH')
    return PreparedProblem(h,key(_features(q)),raw)


def prepare_policy(p,expected_root):
    need(type(p)is dict and p.get('schema')=='mosaic.aclab.policy-candidate.v2' and p.get('standing')=='RESEARCH_CANDIDATE_NOT_ADMITTED' and p.get('authority_effect')=='NONE' and p.get('applicability_profile')==PROFILE,'POLICY_PROFILE')
    h=root(p);need(h==expected_root,'POLICY_PIN_MISMATCH');t=p['feature_table'];need(type(t)is dict and len(t)<=32,'POLICY_TABLE')
    for k,v in t.items():
        need(type(k)is str and type(v)is dict and v.get('chosen') in ARMS,'POLICY_ARM')
    return PreparedPolicy(h,tuple(sorted((k,v['chosen']) for k,v in t.items())))


def select_prepared(q,p):
    # Prepared objects are trusted SDK-local capabilities; never deserialize them
    # as authority or accept an external descriptor in lieu of preparation.
    a=next((v for k,v in p.table if k==q.feature_key),None)
    return {'schema':'mosaic.aclab.selection.v1','problem_root':q.problem_root,'policy_root':p.policy_root,'feature_key':q.feature_key,'selected':a,'standing':'RESEARCH_SELECTION' if a else 'HELD_NO_MATCHED_SOURCE_CLASS','authority_effect':'NONE'}


def select_repeat(payload):
    need(type(payload)is dict and set(payload)=={'problem','expected_problem_root','policy','expected_policy_root','count'},'REQUEST_SCHEMA')
    n=payload['count'];need(type(n)is int and 1<=n<=256,'REPEAT_LIMIT')
    q=prepare_problem(payload['problem'],payload['expected_problem_root']);p=prepare_policy(payload['policy'],payload['expected_policy_root'])
    return {'schema':'mosaic.aclab.prepared-selection.v1','selections':[select_prepared(q,p) for _ in range(n)],'authority_effect':'NONE'}
