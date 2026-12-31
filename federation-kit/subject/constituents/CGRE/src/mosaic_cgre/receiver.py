"""Concrete RSC-shaped draft. Never submits to or authorizes through UCM."""
from .model import validate,digest

def draft(m):
    v=validate(m)
    def axis(id,label,t,domain,default):
        return dict(id=id,label=label,value_type=t,domain=domain,default=default,ownership='AUTHORIAL',mutability='INSTANCE',continuity='DISCRETE',authority_effect='NONE')
    def require(id,when,then):
        return dict(id=id,kind='DEPENDENCY',operator='REQUIRES',severity='HARD',terms={'if':when,'then':then},refusal_code=id+'_REFUSED',explanation='Separate realization strategy from claim entitlement.')
    c={'schema':'mosaic.realization-space-contract.v0.1','contract_id':'CGRE.COMPUTATION','contract_version':'0.1.0','description':'Unbound CGRE numerical realization selection; execution and verification external.',
       'subject':{'subject_id':'CGRE.MODEL','subject_schema':m['schema'],'authority_owner':'UNBOUND','source_roots':['sha256:'+v['model_root']],'preserved_identity':['MODEL_ROOT','EXPRESSION_IDENTITY','AUTHORITY_CEILING'],'forbidden_overrides':['IDENTITY','EFFECT_AUTHORITY','REVISION_AUTHORITY']},
       'possibility':{'intended_variation':['arithmetic strategy','claim kind','precision ceiling'],'excluded_claims':['physical realization','native execution','effect authority']},
       'axes':[axis('STRATEGY','Numerical strategy','ENUM',{'values':['FIELD','INTERVAL','BINARY64']},'FIELD'),axis('CLAIM','Claim kind','ENUM',{'values':['EXACT','ENCLOSURE','SIGN','DIAGNOSTIC']},'EXACT'),axis('PRECISION_BITS','Precision budget','INTEGER',{'minimum':1,'maximum':m['limits']['precision_bits']},m['limits']['precision_bits'])],
       'constraints':[require('EXACT_FIELD',{'axis':'CLAIM','equals':'EXACT'},{'axis':'STRATEGY','equals':'FIELD'}),require('ENCLOSURE_INTERVAL',{'axis':'CLAIM','equals':'ENCLOSURE'},{'axis':'STRATEGY','equals':'INTERVAL'}),require('DIAGNOSTIC_BINARY64',{'axis':'CLAIM','equals':'DIAGNOSTIC'},{'axis':'STRATEGY','equals':'BINARY64'}),require('BINARY64_DIAGNOSTIC',{'axis':'STRATEGY','equals':'BINARY64'},{'axis':'CLAIM','equals':'DIAGNOSTIC'})],
       'capabilities':['VALIDATE','SELECT','EXPLAIN','RECEIPT'], 'selection':{'default_policy':'EXACT_DEFAULTS','fallback_policy':'REFUSE','policies':['EXACT_DEFAULTS'],'seed_required_for_non_unique':False},
       'lowering':{'allowed_results':['EXACT','BOUNDED','REFUSED'],'targets':[{'adapter_version':'0.1.0','fallbacks':[],'known_losses':[],'optional_capabilities':[],'preservation_criteria':['MODEL_ROOT','AUTHORITY_CEILING','EXPRESSION_IDENTITY'],'required_capabilities':[],'runtime_family':'UNBOUND','target_id':'CGRE.REFERENCE'}]},
       'evidence':{'non_claims':['NO_NATIVE_ADMISSION','NO_SEMANTIC_PROOF','NO_EFFECT_AUTHORITY'],'required_fields':['standing','authority_effect'],'required_roots':['CONTRACT','SUBJECT','CONFIGURATION','IMPLEMENTATION','OUTPUT']},
       'authority':{'authority_effect':'NONE','claim_boundary':'UNBOUND_CONFIGURATION_ONLY','release_gate':False,'self_admission':False,'standing':'INFORMATION_ONLY','track_a_dependency':'NONE'}}
    b={'schema':'mosaic.cgre.ucm-receiver-draft.v0.1','model_root':v['model_root'],'target':'UCM_RSC_V0.1','standing':'HELD_RECEIVER_BINDING','native_validation':'NOT_RUN','authority_effect':'NONE','contract':c,'missing':['PINNED_UCM_RUNTIME','NATIVE_SCHEMA_VALIDATION','RECEIVER_AUTHORITY_BINDING','LOWERING_CORRESPONDENCE','CERTIFICATE_ADAPTER']}
    return dict(b,draft_root=digest(b))
