"""Deterministic, separately named reference-crypto projection of the exact r049 gateway.
The original donor remains unchanged. Only the historical read-only receiver may use
this derivative. It does not provide hardened cryptography, signing, or authority.
"""
from pathlib import Path
import hashlib
import re

PARENT = 'constituents/UCM-r049/src/ucm/operation_gateway.py'
TARGET = Path(__file__).resolve().parent / 'hosted_gateway_reference.py'


def derive(raw):
    s = raw.decode('utf-8')
    # This is a source-qualified projection, not an import hook or impersonation of cryptography.
    s = re.sub(r'(?m)^(\s*)from \.(\w+) import ', r'\1from ucm.\2 import ', s)
    old = 'from ucm.identity import validate_signing_key'
    if s.count(old) != 1:
        raise ValueError('GATEWAY_KEY_IMPORT_DRIFT')
    s = s.replace(old, 'from ucm.identity import _native_ed25519_is_valid_point')
    old = '        validate_signing_key(value)'
    if s.count(old) != 1:
        raise ValueError('GATEWAY_KEY_VALIDATOR_DRIFT')
    s = s.replace(old, '        require(_native_ed25519_is_valid_point(bytes.fromhex(value)), code)')
    start = s.index('    try:\n        from cryptography.exceptions import InvalidSignature')
    end = s.index('\n\ndef _budget', start)
    block = s[start:end]
    if 'OPERATION_DEPENDENCY_MISSING_CRYPTOGRAPHY' not in block or 'Ed25519PublicKey.from_public_bytes' not in block:
        raise ValueError('GATEWAY_SIGNATURE_PROVIDER_DRIFT')
    s = s[:start] + '''    # Reference-only provider selected explicitly for historical public signatures.
    # No signing or hardened/production security claim. Preserve shape/key checks.
    from ugk.vendor.ed25519 import verify
    require(verify(message, signature_hex, public_key_hex), code)
''' + s[end:]
    return ('# Generated reference-only derivative of pinned UCM r049 operation_gateway.py.\n'
            '# See hosted_derivation.py. NOT an admitted production gateway.\n' + s).encode('utf-8')


def verify(distribution):
    raw = (Path(distribution)/PARENT).read_bytes()
    generated = derive(raw)
    if TARGET.read_bytes() != generated:
        raise ValueError('HOSTED_GATEWAY_DERIVATION_MISMATCH')
    return {'parent_sha256': hashlib.sha256(raw).hexdigest(),
            'derivative_sha256': hashlib.sha256(generated).hexdigest(),
            'signature_provider': 'ugk.vendor.ed25519',
            'capability_class': 'reference', 'authority_effect': 'NONE'}

CGRE_PARENT = 'constituents/CGRE/src/mosaic_cgre/optimized.py'
CGRE_TARGET = Path(__file__).resolve().parent / 'hosted_reachability_reference.py'


def derive_reachability(raw):
    """Extract the exact self-contained class; ACLab core validates the graph.
    No substitute general CGRE schema validator is installed.
    """
    s=raw.decode('utf-8');start=s.index('class Reachability:');end=s.index('\ndef reachability_patch(',start)
    return ('# Generated from pinned CGRE optimized.py Reachability class.\n'
            '# Only the fixed graph receiver is exposed; full CGRE is not migrated.\n'
            'def need(ok, code):\n    if not ok: raise ValueError(code)\n\n' + s[start:end]).encode('utf-8')


def verify_reachability(distribution):
    raw=(Path(distribution)/CGRE_PARENT).read_bytes();generated=derive_reachability(raw)
    if CGRE_TARGET.read_bytes()!=generated:raise ValueError('HOSTED_REACHABILITY_DERIVATION_MISMATCH')
    return {'parent_sha256':hashlib.sha256(raw).hexdigest(),'derivative_sha256':hashlib.sha256(generated).hexdigest(),
            'validation':'PINNED_ACLAB_CORE_GRAPH_PROFILE','authority_effect':'NONE'}

SEMANTIC_PARENT='constituents/Computational-Ultra/vendor/semcrys/src/semcrys_core/semantic.py'
ULTRA_PARENT='constituents/Computational-Ultra/src/ultra.py'
LEGEND_TARGET=Path(__file__).resolve().parent/'hosted_legend_reference.py'


def derive_legend(semantic_raw, ultra_raw):
    # The registry validator is self-contained. Integerization is not in this route.
    s=semantic_raw.decode('utf-8');s=s[s.index('class SemanticRefusal'):s.index('\ndef integerize(')]
    v=ultra_raw.decode('utf-8');v=v[v.index('def verify_meta('):v.index('\nMODES=')];old='    from semcrys_core.semantic import validate_registry\n'
    if v.count(old)!=1:raise ValueError('LEGEND_VALIDATOR_IMPORT_DRIFT')
    v=v.replace(old,'')
    return ('# Exact registry-validation subset of pinned SemCrys and Ultra.\n'
            'import hashlib,json\nfrom typing import Any\nfrom ultra import checked,need,NS,KINDS\n\n'+s+'\n'+v+'\n').encode('utf-8')


def verify_legend(distribution):
    p=Path(distribution);s=(p/SEMANTIC_PARENT).read_bytes();u=(p/ULTRA_PARENT).read_bytes();g=derive_legend(s,u)
    if LEGEND_TARGET.read_bytes()!=g:raise ValueError('HOSTED_LEGEND_DERIVATION_MISMATCH')
    return {'semantic_parent_sha256':hashlib.sha256(s).hexdigest(),'ultra_parent_sha256':hashlib.sha256(u).hexdigest(),'derivative_sha256':hashlib.sha256(g).hexdigest(),'scope':'REGISTRY_VALIDATION_ONLY','authority_effect':'NONE'}
