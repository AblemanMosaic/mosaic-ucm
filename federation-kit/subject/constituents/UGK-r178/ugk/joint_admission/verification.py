from __future__ import annotations
from dataclasses import replace

_EPISTEMIC_TOKEN = object()
_EPISTEMIC_CHAIN_TOKEN = object()
_AUTHORITY_TOKEN = object()
_FRONTIER_TOKEN = object()
_CLASSIFIED_EFFECT_TOKEN = object()
_DECISION_TOKEN = object()
_PROJECTION_TOKEN = object()


def _seal_epistemic(position):
    """Return an API-conformance-sealed epistemic position bound to its public root.

    This is an in-process construction boundary, not an OS/process security claim.
    Same-process introspection remains within UGK CR-02/CR-04.
    """
    return replace(position, _verification_seal=(_EPISTEMIC_TOKEN, position.root))


def verify_epistemic(position) -> bool:
    seal = getattr(position, "_verification_seal", None)
    return bool(isinstance(seal, tuple) and len(seal) == 2 and seal[0] is _EPISTEMIC_TOKEN and seal[1] == position.root)



def _seal_epistemic_chain(position):
    return replace(position, _verification_seal=(_EPISTEMIC_CHAIN_TOKEN, position.root))

def verify_epistemic_chain(position) -> bool:
    seal=getattr(position, "_verification_seal", None)
    return bool(isinstance(seal, tuple) and len(seal)==2 and seal[0] is _EPISTEMIC_CHAIN_TOKEN and seal[1] == position.root)

def _seal_authority(position):
    return replace(position, _verification_seal=(_AUTHORITY_TOKEN, position.root))


def verify_authority(position) -> bool:
    seal = getattr(position, "_verification_seal", None)
    return bool(isinstance(seal, tuple) and len(seal) == 2 and seal[0] is _AUTHORITY_TOKEN and seal[1] == position.root)


def _seal_frontier(frontier):
    return replace(frontier, _verification_seal=(_FRONTIER_TOKEN, frontier.root))

def verify_frontier(frontier) -> bool:
    seal=getattr(frontier, "_verification_seal", None)
    return bool(isinstance(seal, tuple) and len(seal)==2 and seal[0] is _FRONTIER_TOKEN and seal[1] == frontier.root)


def _seal_classified_effect(value):
    return replace(value, _verification_seal=(_CLASSIFIED_EFFECT_TOKEN, value.root))

def verify_classified_effect(value) -> bool:
    seal=getattr(value, "_verification_seal", None)
    return bool(isinstance(seal, tuple) and len(seal)==2 and seal[0] is _CLASSIFIED_EFFECT_TOKEN and seal[1] == value.root)

def _seal_decision(value):
    return replace(value, _verification_seal=(_DECISION_TOKEN, value.admission_commitment))

def verify_decision(value) -> bool:
    seal=getattr(value, "_verification_seal", None)
    return bool(isinstance(seal, tuple) and len(seal)==2 and seal[0] is _DECISION_TOKEN and seal[1] == value.admission_commitment)


def _seal_projection(value):
    return replace(value, _verification_seal=(_PROJECTION_TOKEN, value.projection_root))

def verify_projection(value) -> bool:
    seal=getattr(value, "_verification_seal", None)
    return bool(isinstance(seal, tuple) and len(seal)==2 and seal[0] is _PROJECTION_TOKEN and seal[1] == value.projection_root)
