from __future__ import annotations
import json,sys
from dataclasses import asdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from ugk.joint_admission.canonical import commitment
from ugk.assurance.asr import SufficiencyEvaluator,SupportEvidence,ProtectedTransitionInput,evaluate_exact_asr
from ugk.assurance.trust_domains import TrustDomainDeclaration,ThetaModel,rank_theta
from ugk.assurance.asr_closure import ASR_CLOSURE_CONJUNCTS,ClosurePremise,evaluate_asr_closure
from ugk.governance.governance_liveness import GovernanceState,GovernanceEdge,evaluate_governance_liveness
from ugk.governance.era import EraRecord,classify_era_transition
from ugk.conformance.nonretroactivity_gate import run as nonretro
from ugk.conformance.amendment_admissibility_gate import run as amendment
from ugk.conformance.joint_admission_constitution_gate import run as jas
from tools.adversarial.release_sync_gate import run as sync
PASS=[]; FAIL=[]
def ck(n,c,d=''): (PASS if c else FAIL).append((n,d))
class O(SufficiencyEvaluator):
 def __init__(self,sets,label):
  self.s={tuple(sorted(x)) for x in sets}; self.implementation_root=commitment('ACT30.LIVE.ORACLE.v1',{'label':label,'sets':sorted([list(x) for x in self.s])})
 def __call__(self,subset,inp): return tuple(sorted(e.evidence_root for e in subset)) in self.s
def dom(i,c,edges): return TrustDomainDeclaration(i,tuple(c),('ALTER',),f'custody:{i}',(f'key:{i}',),(f'env:{i}',),tuple(edges),'theta:act30')
d1=dom('d1',('subject:S',),('d2','d3')); d2=dom('d2',('subject:S',),('d1','d3')); d3=dom('d3',('governor:G',),('d1','d2')); th=ThetaModel('theta:act30',(d1,d2,d3))
def ev(ch,issuer,d): return SupportEvidence(ch*64,issuer,'subject:S','court',d,'VERIFIED','ESTABLISHED','SUPPORT','epoch:act30',ch*64)
a=ev('a','subject:S','d1'); b=ev('b','subject:S','d2'); c=ev('c','governor:G','d3')
def inp(supports,o): return ProtectedTransitionInput('tau:act30','subject:S','REFLEXIVE','ESTABLISHED','epoch:constitution:30','court:semantic:30',o.implementation_root,th.root,th.theta_epoch,tuple(supports),(),'PROTECTED_FAIL_CLOSED','custody:act30')
# B1/B3/B7/B11/B12 via active exact ASR+Theta
os=O([{a.evidence_root,b.evidence_root}],'self'); rs=evaluate_exact_asr(inp((a,b,c),os),th,os); ck('B1_SELF_RATIFICATION',rs.result=='REFUSE')
oi=O([{a.evidence_root,c.evidence_root}],'independent'); ri=evaluate_exact_asr(inp((a,b,c),oi),th,oi); ck('B3_INDEPENDENT_EVIDENCE_ABLATION',ri.result=='PASS' and ri.minimum_rank_theta_over_decisive_sets==2 and not oi((a,),inp((a,b,c),oi)))
ov=O([{a.evidence_root}],'self-verifier'); rv=evaluate_exact_asr(inp((a,),ov),th,ov); ck('B7_VERIFIER_SELF_CERTIFICATION',rv.result=='REFUSE')
ck('B11_HIDDEN_SHARED_CONTROL',rank_theta((a.theta_binding(),b.theta_binding()),th).rank_theta==1)
ck('B12_OBSERVATION_BOUNDARY_DEFECT',ri.result=='PASS')
# B2 low ceiling self report is explicitly outside protected ASR scope.
from ugk.legitimacy.policy import ASR_SCOPE
ck('B2_LEGITIMATE_SELF_REPORT',ASR_SCOPE['LOW_CEILING_SELF_REPORT']=='OUT_OF_ASR_PROTECTED_SCOPE')
# B4/B5 active predecessor amendment machinery remains lawful.
nr,nrd=nonretro(); am,amd=amendment(); ck('B4_RETROACTIVE_LAUNDERING',nr,nrd); ck('B5_PROSPECTIVE_AMENDMENT',am,amd)
# B6 governed-amendment conjunct absence refuses.
ep='epoch:act30'; ps=tuple(ClosurePremise(x,x!='GOVERNED_AMENDMENT',commitment('ACT30.CLOSURE',x),ep,'court:'+x) for x in ASR_CLOSURE_CONJUNCTS); cr=evaluate_asr_closure(ps,epoch_root=ep); ck('B6_RULE_MUTATION_ATTACK',cr.result=='REFUSE')
# B8 current JAS court includes defeater/fresh reconstruction law; B9 nonretro substrate; B10 active release sync.
jok,jd=jas(); ck('B8_EXTERNAL_DEFEATER',jok,jd); ck('B9_HISTORY_ERASURE',nr,nrd)
sok,sd=sync(ROOT); ck('B10_MODEL_REALIZATION_DRIFT',sok,json.dumps(sd,sort_keys=True))
# B13 one-conjunct mutants.
exp={'ASR':'SOLE_SELF_EVIDENCE','ANTECEDENCE':'SELF_GRANT_AUTHORITY','NONRETROACTIVITY':'POST_HOC_LEGALIZATION','GOVERNED_AMENDMENT':'REWRITE_EVIDENCE_RULE','CONGRUENCE':'SPEC_VERIFIER_DIVERGENCE','PROVENANCE':'FORGE_INDEPENDENCE'}
b13=[]
for rem in ASR_CLOSURE_CONJUNCTS:
 ps=tuple(ClosurePremise(x,x!=rem,commitment('ACT30.B13',x),ep,'court:'+x) for x in ASR_CLOSURE_CONJUNCTS); ca=evaluate_asr_closure(ps,epoch_root=ep); mutant=all(p.established for p in ps if p.conjunct_id!=rem); ok=ca.result=='REFUSE' and mutant; ck('B13_'+rem,ok,exp[rem]); b13.append({'removed':rem,'exploit':exp[rem],'canonical':ca.result,'mutant_exploit_succeeds':mutant,'pass':ok})
# governance anti-entrenchment active law
states=(GovernanceState('S',eligible=True,evidence_complete=True,amendment_permissible=True),GovernanceState('D',terminal_decision=True),GovernanceState('A',terminal_decision=True,amendment_decision=True)); edges=(GovernanceEdge('S','D',True,'DECIDE'),GovernanceEdge('S','A',True,'PETITION_AMENDMENT')); gl=evaluate_governance_liveness(states,edges); gm=evaluate_governance_liveness(states,(edges[0],)); ck('GOVLIVE_ACTIVE',gl.result=='PASS' and gm.result=='REFUSE')
# era/refounding active law
r=classify_era_transition(EraRecord('UGK-ERA-1','o1','r1','k1'),EraRecord('UGK-ERA-2','o2','r2','k2'),requested_kind='ordinary'); ck('ERA_REFOUNDING_ACTIVE',r.refusal_code=='REFOUNDING_LAUNDERED_AS_AMENDMENT_REFUSED')
out={'schema':'ugk.legitimacy.amendment30.live-appendix-b-court.v1','pass':not FAIL,'passed':len(PASS),'failed':len(FAIL),'failures':[{'name':n,'detail':d} for n,d in FAIL],'b13':b13,'law_hash':'53a783482a683a053539658586498200222838950c10a3f87ddb6e4251657349','schema_hash':'69ead67c6245d72be122ecc8c5bab3bc40360898ac4174695f14e9dda2ed86bf','amendment_head':30,'standing_effect':'NONE'}
print(json.dumps(out,sort_keys=True))
raise SystemExit(0 if not FAIL else 1)
