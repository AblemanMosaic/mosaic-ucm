"""Actual UCM AMCAS and RSC projection for a bounded structured-HLIR module.
The resulting obligation inventory is not a discharge or execution grant.
"""
from copy import deepcopy
from mcct_common import ROOT,read
from mcct.model import root,need
from .model import composition,parse

def compile_obligations(raw):
    from ucm.amcas import compile_contract,make_contract
    from ucm.realization import validate_contract,validate_configuration,project_to_ucl_tessera
    d=parse(raw);c=composition(raw);s=d['ir_root'];parent=read(ROOT/'contracts/amcas-contract.json');parent_ir=compile_contract(parent);need(parent_ir==read(ROOT/'contracts/amcas-compiled-ir.json'),'AMCAS_PARENT_DRIFT')
    def ax(k,vs,default,mut='FROZEN'):
        return {'id':k,'label':k,'value_type':'ENUM','domain':{'values':vs},'default':default,'ownership':'AUTHORIAL','mutability':mut,'continuity':'DISCRETE','authority_effect':'NONE'}
    def rule(k,v):return {'id':'KEEP_'+k,'kind':'INVARIANT','severity':'HARD','operator':'EQUALS','terms':{'axis':k,'value':v},'explanation':'The candidate must retain the declared '+k.lower()+' profile. Configuration does not prove implementation.','refusal_code':'REFUSE_'+k}
    axes=[ax('BACKEND',['LOCAL','UCL_SH','LLVM'],'UCL_SH','INSTANCE'),ax('EFFECTS',['NONE','HOST'],'NONE'),ax('MEMORY',['VALUE','ALIAS'],'VALUE'),ax('CONTRACTS',['CHECKED','OMITTED'],'CHECKED'),ax('GUARDS',['CHECKED','OMITTED'],'CHECKED'),ax('AUTHORITY',['NONE','ADMIT'],'NONE')]
    rs={'schema':'mosaic.realization-space-contract.v0.1','contract_id':'MCCT.STRUCTURED.'+d['ir']['module'].upper(),'contract_version':'0.2.0a1','subject':{'subject_id':d['ir']['module'].upper(),'subject_schema':d['ir']['schema'],'authority_owner':'UNBOUND','source_roots':['sha256:'+s],'preserved_identity':['IR','TYPES','PRE_POST','DEFINEDNESS','MEMORY_VALUES','EFFECTS'],'forbidden_overrides':['AUTHORITY','EFFECTS','SEMANTIC_SUBJECT']},'possibility':{'intended_variation':['Backend'],'excluded_claims':['CANONICAL_MCIR','CEIR_ADMISSION','UNIVERSAL_BACKEND_PROOF']},'axes':axes,'constraints':[rule(a['id'],a['default']) for a in axes[1:]],'capabilities':['VALIDATE','PROJECT'],'selection':{'default_policy':'EXACT_DEFAULTS','seed_required_for_non_unique':False},'lowering':{'targets':[{'target_id':v,'adapter_version':'0.2.0a1','required_capabilities':[],'preservation_criteria':['VALUE','REFUSAL','EFFECTS'],'known_losses':['GENERAL_PROOF_HELD'],'fallbacks':[]} for v in axes[0]['domain']['values']],'allowed_results':['BOUNDED','REFUSED']},'evidence':{'required_roots':['SUBJECT','OUTPUT','WITNESS'],'required_fields':['standing','authority_effect'],'non_claims':['NOT_EXECUTION_AUTHORITY','NOT_PROOF']},'authority':{'standing':'INFORMATION_ONLY','authority_effect':'NONE','self_admission':False,'release_gate':False,'track_a_dependency':'NONE'}}
    rs=validate_contract(rs);project=project_to_ucl_tessera(rs)
    configurations=[validate_configuration(rs,{**{a['id']:a['default'] for a in axes},'BACKEND':v}) for v in axes[0]['domain']['values']]
    need(all(x['status']=='PASS_ADMISSIBLE' for x in configurations),'CONFIGURATION_DRIFT')
    control=validate_configuration(rs,{**{a['id']:a['default'] for a in axes},'CONTRACTS':'OMITTED'});need(control['status']=='REFUSED_INADMISSIBLE','MISSING_CONTRACT_GATE')
    # Compose distinct semantic obligations, not only config flags. The local
    # expression hashes remain evidence references in the requirement statement.
    specs=[]
    for f in c['functions']:
        specs.extend([('SEMANTIC',f"{f['function']}: preserve signature {root(f['signature'])}"),('SEMANTIC',f"{f['function']}: enforce precondition {f['requires_root']}"),('SEMANTIC',f"{f['function']}: enforce postcondition {f['ensures_root']}"),('SEMANTIC',f"{f['function']}: preserve body {f['body_root']} and local cost bound {f['static_cost_ceiling']}")])
    specs.extend(('SEMANTIC',f"Call boundary {a['caller']} -> {a['callee']} at {a['path']}: preserve typed arguments and callee contract refusal") for a in c['calls'])
    specs.extend(('SEMANTIC',f"{g['function']} {g['path']}: retain guard {g['obligation']}") for g in c['dynamic_guards'])
    specs.extend([('EFFECT','No ambient effects; fixed-size values only'),('EVIDENCE','Bind exact local IR, backend artifacts, input and outcome records; do not claim equivalence from fixtures')])
    requirements=[{'id':'T1_%03d'%i,'kind':k,'statement':v,'subject_root':s,'verifier':'MCCT_STRUCTURED_PROPOSED','evidence_required':True,'applicability':'REQUIRED'} for i,(k,v) in enumerate(specs,1)]
    fields=deepcopy(parent)
    for k in ('schema','contract_root','authority_ceiling'):fields.pop(k)
    fields.update(integration_id='MCCT.STRUCTURED.'+d['ir']['module'].upper(),application={'id':'MCCT.STRUCTURED','name':'MCCT structured HLIR candidate','version':'0.2.0a1'},subject={'source_root':s,'manifest_root':root(c),'path_policy':'PORTABLE_POSIX_RELATIVE_V1'},cm1={'requirements':requirements,'membership_policy':'ALL_APPLICABLE_REQUIREMENTS_PASS'},cm2={'preferences':[],'selection_policy':'CM1_THEN_CM2_LEXICOGRAPHIC'},acceptance=[{'id':r['id']+'_EVIDENCE','obligation':'CM1:'+r['id'],'evidence_schema':'mosaic.mcct.hlir2.witness.v1','required':True} for r in requirements],realization_contract=rs)
    ac=make_contract(**fields);a=compile_contract(ac)
    return {'composition':c,'rsc_contract':rs,'tessera_projection':project,'configurations':configurations,'omitted_contract_control':control,'amcas_contract':ac,'amcas_ir':a,'parent_amcas_ir_root':parent_ir['ir_root'],'requirement_count':len(requirements),'obligations_discharged':0,'standing':'INFORMATION_ONLY','authority_effect':'NONE'}
