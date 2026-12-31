from __future__ import annotations
from dataclasses import dataclass
from typing import Mapping, Any
from .canonical import commitment

_SENTINEL = object()

@dataclass(frozen=True)
class _GovernedExecutionSeal:
    operation: str
    parameters_commitment: str
    _sentinel: object


def _mint_governed_execution_seal(operation: str, parameters: Mapping[str, Any]) -> _GovernedExecutionSeal:
    return _GovernedExecutionSeal(operation, commitment('UGK.T3.PROTECTED_OP_PARAMETERS.v1', dict(parameters)), _SENTINEL)


def _validate_governed_execution_seal(seal: object, operation: str, parameters: Mapping[str, Any]) -> bool:
    return (
        isinstance(seal, _GovernedExecutionSeal)
        and seal._sentinel is _SENTINEL
        and seal.operation == operation
        and seal.parameters_commitment == commitment('UGK.T3.PROTECTED_OP_PARAMETERS.v1', dict(parameters))
    )

@dataclass(frozen=True)
class _JointEffectSeal:
    operation: str
    parameters_commitment: str
    admission_commitment: str
    plan_hash: str
    _sentinel: object

_JOINT_EFFECT_SENTINEL = object()

def _mint_joint_effect_seal(operation: str, parameters: Mapping[str, Any], decision) -> _JointEffectSeal:
    from .verification import verify_decision
    if not verify_decision(decision) or getattr(decision, 'disposition', None) != 'ADMIT':
        raise ValueError('joint effect seal requires a verified ADMIT decision')
    return _JointEffectSeal(
        operation=operation,
        parameters_commitment=commitment('UGK.T4.JOINT_EFFECT_PARAMETERS.v1', dict(parameters)),
        admission_commitment=decision.admission_commitment,
        plan_hash=decision.plan_hash,
        _sentinel=_JOINT_EFFECT_SENTINEL,
    )

def _validate_joint_effect_seal(seal: object, operation: str, parameters: Mapping[str, Any]) -> bool:
    if not isinstance(seal, _JointEffectSeal) or seal._sentinel is not _JOINT_EFFECT_SENTINEL:
        return False
    if seal.operation != operation:
        return False
    if seal.parameters_commitment != commitment('UGK.T4.JOINT_EFFECT_PARAMETERS.v1', dict(parameters)):
        return False
    ja=dict(parameters).get('joint_admission', {})
    return (
        isinstance(ja, dict)
        and ja.get('admission_commitment') == seal.admission_commitment
        and ja.get('plan_hash') == seal.plan_hash
    )
