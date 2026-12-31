#!/usr/bin/env python3
from __future__ import annotations
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(rel):
    return json.loads((ROOT / rel).read_text(encoding='utf-8'))


def fail(findings, code, detail):
    findings.append({'code': code, 'detail': detail})


def main():
    findings = []
    components = load('data/SRC0_COMPONENT_REGISTRY.json')
    standing = load('data/SRC0_SOURCE_STANDING_LEDGER.json')
    namespaces = load('data/SRC0_NAMESPACE_REGISTRY.json')
    nonclaims = load('data/SRC0_NONCLAIM_REGISTRY.json')
    interfaces = load('interfaces/SRC0_INTERFACE_REGISTRY.json')
    vectors = load('vectors/SRC0_CONFORMANCE_VECTORS.json')
    custody = load('data/SRC0_INPUT_CUSTODY.json')
    compat = load('data/SRC0_HISTORICAL_FORWARD_COMPATIBILITY_MAP.json')

    ids = [x['component_id'] for x in components['components']]
    if len(ids) != len(set(ids)):
        fail(findings, 'DUPLICATE_COMPONENT_ID', 'component ids must be unique')
    if any(x['activation_authorized'] for x in components['components']):
        fail(findings, 'ACTIVATION_AUTHORIZED', 'SRC0 may not activate components')
    if any(x['standing_delta'] != 0 for x in components['components']):
        fail(findings, 'STANDING_DELTA', 'all standing deltas must be zero')
    if standing.get('standing_increase') != 0:
        fail(findings, 'LEDGER_STANDING_INCREASE', standing.get('standing_increase'))

    ns = {x['token']: x['canonical_expansion'] for x in namespaces['entries']}
    if ns.get('SMT') != 'Semantic Manifold Topology':
        fail(findings, 'SMT_NAMESPACE_DRIFT', ns.get('SMT'))
    if any(x.get('canonical_expansion') == 'Semantic Memory Theory' for x in namespaces['entries']):
        fail(findings, 'HALLUCINATED_NAMESPACE_ADMITTED', 'Semantic Memory Theory')

    gmb = next(x for x in standing['records'] if x['source_id'] == 'gmb_v0_1_0_m2_3_aligned')
    rs = gmb['reported_state']
    if rs.get('contract_status') == rs.get('manifest_release_status'):
        fail(findings, 'GMB_SCOPED_STANDING_COLLAPSED', rs)
    if rs.get('manifest_repin_status') != 'MOVED_MUST_BE_RECOMPUTED_BY_ORIGINAL_BUILD_TOOLING':
        fail(findings, 'GMB_REPIN_STATUS_LOST', rs.get('manifest_repin_status'))
    if rs.get('original_unit_hash_generator_in_tree') is not False:
        fail(findings, 'GMB_HASH_METHOD_OVERCLAIM', rs.get('original_unit_hash_generator_in_tree'))

    aok = next(x for x in standing['records'] if x['source_id'] == 'aok_goml_r261_r272')
    ar = aok['reported_state']
    if ar.get('recognized_state_advanced') is not False or ar.get('standing_increase') != 0:
        fail(findings, 'AOK_STANDING_DRIFT', ar)
    if ar.get('goorrt_g3_archive') != 'ABSENT_NOT_INVOKED':
        fail(findings, 'G3_GAP_ERASED', ar.get('goorrt_g3_archive'))
    if ar.get('mcir_pack') != 'PROPOSAL_ONLY':
        fail(findings, 'MCIR_PREMATURE_ADMISSION', ar.get('mcir_pack'))

    if interfaces.get('implementation_authorized') or interfaces.get('activation_authorized'):
        fail(findings, 'INTERFACE_FREEZE_SCOPE_EXPANSION', 'implementation/activation must remain false')
    iface_ids = [x['interface_id'] for x in interfaces['interfaces']]
    if len(iface_ids) != len(set(iface_ids)) or len(iface_ids) < 14:
        fail(findings, 'INTERFACE_REGISTRY_INVALID', len(iface_ids))
    for iface in interfaces['interfaces']:
        if not iface.get('required_invariants') or not iface.get('forbidden_collapses'):
            fail(findings, 'INTERFACE_BOUNDARY_INCOMPLETE', iface['interface_id'])

    required_nonclaims = {
        'SMT_IS_NOT_SEMANTIC_MEMORY_THEORY',
        'MCIR_COMPATIBLE_OR_PREVIEW_RECORDS_ARE_NOT_NATIVE_MCIR_ADMISSION',
        'AOK_SR4_AND_AOK_R272_DO_NOT_TRANSFER_STANDING_TO_ONE_ANOTHER',
        'GMB_STALE_UNIT_HASH_IS_NOT_REPLACED_OR_RECOMPUTED',
    }
    if not required_nonclaims.issubset(set(nonclaims['nonclaims'])):
        fail(findings, 'REQUIRED_NONCLAIM_MISSING', sorted(required_nonclaims - set(nonclaims['nonclaims'])))

    # Vector expectation evaluator. Each class is intentionally explicit; unknown classes fail closed.
    def decide(case):
        c, i = case['class'], case['input']
        if c == 'canonical_namespace': return 'ADMIT' if i == {'token': 'SMT', 'expansion': 'Semantic Manifold Topology'} else 'REFUSE'
        if c == 'forbidden_namespace': return 'REFUSE'
        if c == 'distinct_chain': return 'ADMIT' if len(set(i['components'])) == 3 else 'REFUSE'
        if c in {'architecture_application_collapse','gmb_standing_collapse','gmb_hash_fabrication','local_thr_canonicalization','csil_continuity_overclaim','projection_identity_collapse','decode_continuity_collapse','smh_equivalence_overclaim','steward_full_smh_overclaim','index_only_custody_overclaim','aok_gie_collapse','sr4_r272_identity_collapse','mcir_preview_overclaim','g3_substitution','installation_activation_collapse','full_effect_premature_activation','reported_hash_overclaim','hidden_implementation'}: return 'REFUSE'
        if c in {'gmb_scoped_standing','gmb_hash_preservation','local_thr_correspondence','csil_identity_only','projection_noncanonical','decode_not_continuity','smh_scope','steward_partial_profile','index_only_nonarchive','aok_gie_separation','sr4_r272_complementary','mcir_candidate','g3_gap_preserved','installation_inactive','full_effect_deferred','reported_hash_scoped','interface_freeze_only'}: return 'ADMIT'
        return 'REFUSE_UNKNOWN_CASE_CLASS'

    for case in vectors['cases']:
        got = decide(case)
        if got != case['expected']:
            fail(findings, 'VECTOR_MISMATCH', {'case_id': case['case_id'], 'expected': case['expected'], 'got': got})

    if len(custody['inputs']) != 9 or custody.get('source_mutation') is not False:
        fail(findings, 'INPUT_CUSTODY_INVALID', {'count': len(custody['inputs']), 'source_mutation': custody.get('source_mutation')})
    if len(compat['mappings']) < 10:
        fail(findings, 'COMPATIBILITY_MAP_INCOMPLETE', len(compat['mappings']))

    result = {
        'schema': 'goorrt.src0.gate_result.v0.1',
        'status': 'PASS' if not findings else 'FAIL',
        'computed_verdict': 'PASS_SRC0_SEMANTIC_SOURCE_RECONCILIATION_INTERFACE_FREEZE_NO_ADMISSION_NO_EXECUTION_NO_STANDING' if not findings else 'REFUSED_SRC0_GATE_FINDINGS',
        'component_count': len(ids),
        'interface_count': len(iface_ids),
        'vector_count': len(vectors['cases']),
        'vector_pass_count': len(vectors['cases']) if not any(f['code'] == 'VECTOR_MISMATCH' for f in findings) else None,
        'source_count': len(custody['inputs']),
        'activation_authorized': False,
        'execution_capability': 'NONE',
        'standing_increase': 0,
        'findings': findings,
    }
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if not findings else 1

if __name__ == '__main__':
    raise SystemExit(main())
