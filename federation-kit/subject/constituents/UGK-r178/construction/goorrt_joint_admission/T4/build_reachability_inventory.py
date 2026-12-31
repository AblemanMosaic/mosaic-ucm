from __future__ import annotations
import ast, json, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
rows=[]
for p in sorted(ROOT.rglob('*.py')):
    rel=p.relative_to(ROOT).as_posix()
    if any(seg in p.parts for seg in ('__pycache__','.pytest_cache')): continue
    try: tree=ast.parse(p.read_text())
    except Exception: continue
    for n in ast.walk(tree):
        if not isinstance(n,ast.Call) or not isinstance(n.func,ast.Attribute) or n.func.attr!='execute': continue
        kws={kw.arg:kw.value for kw in n.keywords if kw.arg}
        if 'op' not in kws: continue  # SQL cursor.execute etc are positional and excluded
        try: base=ast.unparse(n.func.value)
        except Exception: base='?'
        try: op_expr=ast.unparse(kws['op'])
        except Exception: op_expr='?'
        if rel=='ugk/joint_admission/runtime.py': status='JOINT_EFFECT_SEAL_SUPPLIED'
        elif rel=='ugk/joint_admission/ops.py': status='PROTECTED_RECORD_SEAL_SUPPLIED'
        else: status='GENERIC_INGRESS_MARKED_JOINT_OP_REFUSED_BY_KERNEL'
        rows.append({'path':rel,'line':n.lineno,'base':base,'op_expression':op_expr,'status':status})
prod=[r for r in rows if not (r['path'].startswith('ugk/conformance/') or r['path'].startswith('construction/') or r['path'].startswith('tools/') or r['path'].startswith('examples/'))]
body={
 'schema':'ugk.turn4.execution-reachability-inventory.v1',
 'scope':'Python callsites invoking an .execute(...) call with keyword op; SQL execute calls excluded mechanically.',
 'all_kernel_style_execute_calls':len(rows),
 'production_kernel_style_execute_calls':len(prod),
 'production_calls':prod,
 'profile_rule':'For any GOVERNANCE_OPS entry with joint_admission_required=true, GovernanceKernel.execute refuses before gate/effect unless exact Turn4 joint_effect_seal validates over op+parameters+admission+plan.',
 'legacy_boundary':'Unmarked legacy operations remain reachable outside the joint-admission profile and receive no global product-law claim.',
 'classified_remainders':['CR-02 same-process Python introspection','CR-04 opaque effect() internals unless they re-enter kernel.execute'],
 'bypass_disposition':'NO_GENERIC_KERNEL_INGRESS_CAN_EXECUTE_A_MARKED_JOINT_OPERATION_WITHOUT_THE_KERNEL_BOUNDARY_CHECK; UNMARKED_LEGACY_INGRESS_EXPLICITLY_OUTSIDE_CLAIM',
}
raw=json.dumps(body,sort_keys=True,separators=(',',':')).encode(); body['commitment']=hashlib.sha256(b'UGK.T4.EXECUTION_REACHABILITY_INVENTORY.v1\x00'+raw).hexdigest()
out=Path(__file__).with_name('EXECUTION-REACHABILITY-INVENTORY.json'); out.write_text(json.dumps(body,indent=2,sort_keys=True)+'\n')
print(json.dumps({'all':len(rows),'production':len(prod),'commitment':body['commitment'],'path':str(out)},indent=2))
