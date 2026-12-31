"""Stable in-process operation dispatch for trusted Python callers.

JSON contract and result semantics match the CLI. No ambient admission or I/O
except the explicitly configured optional native binding worker.
"""
from .model import (Refusal, need, load_contract, shape, validate, compile_model,
                    verify_projection, check_plan)
from .receiver import draft
from . import runtime, integration, optimized, infrastructure, checkpoint, applications
from .verification import replay, verify_numeric, propose, evidence

HANDLERS = {
    'validate': validate, 'compile': compile_model, 'verify-projection': verify_projection,
    'ucm-draft': draft, 'lower': runtime.lower, 'inspect': runtime.inspect,
    'match': runtime.match, 'plan': lambda q: runtime.search(q, True),
    'topology': runtime.topology, 'evaluate': runtime.evaluate, 'execute': runtime.execute,
    'replay': replay, 'verify': replay, 'verify-numeric': verify_numeric,
    'explain': runtime.explain, 'propose': propose, 'evidence': evidence,
    'receiver-prepare': integration.prepare, 'receiver-check': integration.verify_exchange,
    'receiver-impact': integration.impact, 'receiver-export': integration.export_occurrence,
    'receiver-verify-export': integration.verify_export, 'receiver-realize': integration.realize_config,
    'opt-plan': optimized.plan, 'opt-topology': optimized.topology,
    'reachability-patch': optimized.reachability_patch, 'preview-batch': optimized.preview_batch,
    'binding-prepare': infrastructure.prepare_binding, 'binding-seal': infrastructure.seal_binding,
    'binding-verify': infrastructure.verify_binding, 'semantic-project': infrastructure.semantic_projection,
    'semantic-check': infrastructure.verify_semantic_projection,
    'checkpoint-prepare': checkpoint.prepare, 'checkpoint-check': checkpoint.check,
    'checkpoint-resume': checkpoint.resume, 'net-compile': applications.net_compile,
    'net-analyze': applications.net_analyze, 'net-witness': applications.net_witness,
    'app-run': applications.app_run,
}
DISCOVERY = {'discover', 'describe', 'schema'}
EXIT_CODES = {'PASS': 0, 'REFUSED': 2, 'HELD': 3}


def catalogue():
    return {c['operation']: c for c in load_contract('catalog')}


def response(operation, standing, code, result=None):
    return {'schema': 'mosaic.cgre.response.v0.1', 'operation': operation,
            'standing': standing, 'code': code, 'result': result, 'authority_effect': 'NONE'}


def error_response(operation, exc):
    if isinstance(exc, runtime.Held):
        return response(operation, 'HELD', str(exc))
    if isinstance(exc, Refusal):
        valid = (isinstance(operation, str) and operation.isascii() and
                 operation.replace('-', '').isalnum() and operation[0].isalpha() and len(operation) <= 96)
        return response(operation if valid else 'cli', 'REFUSED', str(exc))
    return response('cli', 'REFUSED', 'INPUT_ERROR')


def classify(op, result):
    """The envelope reports operation standing, not truth or authority."""
    if op in ('ucm-draft', 'receiver-prepare', 'receiver-export'):
        return response(op, 'HELD', 'RECEIVER_UNBOUND', result)
    held = (
        (op in ('net-analyze', 'net-witness') and result['standing'] == 'HELD')
        or (op == 'app-run' and result['result']['standing'] in ('HELD', 'HELD_EXTERNAL_APPROVAL'))
        or (op == 'checkpoint-resume' and result['replay']['termination'] != 'GOAL_REACHED')
        or op == 'propose'
        or (op == 'explain' and result['standing'] == 'HELD')
        or (op == 'lower' and result['standing'] == 'HELD_RECEIVER_BINDING')
        or (op == 'execute' and result['termination'] != 'GOAL_REACHED')
        or (op == 'evaluate' and result['numeric_receipt']['result']['standing'] == 'HELD')
        or (op == 'verify-numeric' and result['standing'] == 'HELD')
        or (op == 'receiver-realize' and result['certificate_check']['standing'] == 'HELD')
        or (op in ('plan', 'opt-plan') and result['standing'] == 'INCOMPLETE')
        or (op in ('topology', 'opt-topology', 'match') and not result['complete'])
    )
    return response(op, 'HELD' if held else 'PASS', 'BOUNDED_OR_UNBOUND' if held else 'OK', result)


def invoke(operation, payload=None, *, name=None, model=None):
    """Return one v0.1 response envelope. Caller supplies trusted JSON values.

    Discovery uses name for describe/schema; check-plan uses model. No effect
    grants; inspect the inner result as well as the envelope. For hostile input,
    this is not a sandbox. Unexpected implementation exceptions propagate.
    """
    op = operation
    try:
        cat = catalogue()
        need(isinstance(op, str) and op in cat, 'UNKNOWN_OPERATION')
        if cat[op]['status'] == 'RESERVED':
            return response(op, 'HELD', 'NOT_IMPLEMENTED')
        if op in DISCOVERY:
            need(payload is None and model is None, 'CLI_USAGE')
            if op == 'discover':
                need(name is None, 'CLI_USAGE'); result = list(cat.values())
            elif op == 'describe':
                need(isinstance(name, str) and name in cat, 'UNKNOWN_OPERATION'); result = cat[name]
            else:
                need(name != 'catalog', 'UNKNOWN_SCHEMA'); result = load_contract(name)
        else:
            need(name is None and (op == 'check-plan' or model is None), 'CLI_USAGE')
            if op == 'check-plan':
                need(model is not None, 'MODEL_REQUIRED'); result = check_plan(payload, model)
            else:
                result = HANDLERS[op](payload)
        target = cat[op]['result_schema']
        if target and target != 'json-schema':
            shape(target, result)
        return classify(op, result)
    except (runtime.Held, Refusal, ValueError, TypeError, KeyError, OSError, UnicodeError, RecursionError) as exc:
        return error_response(op, exc)
