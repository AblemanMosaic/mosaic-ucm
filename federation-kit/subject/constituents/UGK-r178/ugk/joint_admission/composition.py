from __future__ import annotations
from .types import EffectPlan, ClassifiedEffectPlan, EFFECT_RANK
from .verification import _seal_classified_effect

class CompositionRefusal(Exception):
    def __init__(self, code, detail=''): self.code=code; self.detail=detail; super().__init__(f'{code}:{detail}')

def classify_effect_plan(plan: EffectPlan) -> ClassifiedEffectPlan:
    """Run the Turn-3 reference EFFECT_COMPOSITION_COURT.

    Caller-supplied court result objects have zero standing in Turn 3. Composite
    plans are conservatively joined and structurally scanned for emergent hazards;
    downclassification exceptions remain a Turn-4 attack/modeling surface.
    """
    if not plan.steps: raise CompositionRefusal('EFFECT_COMPOSITION_UNADJUDICATED_REFUSED','empty-plan')
    if plan.composition_court is not None:
        raise CompositionRefusal('EFFECT_COMPOSITION_UNADJUDICATED_REFUSED','caller-supplied-court-result')
    for step in plan.steps:
        if step.effect_atomicity not in EFFECT_RANK: raise CompositionRefusal('EFFECT_CLASS_DOWNGRADE_REFUSED',step.effect_atomicity)
    join=max((s.effect_atomicity for s in plan.steps), key=lambda x:EFFECT_RANK[x])
    hazards=[]
    effective=join
    if len(plan.steps)>1:
        channels={c for s in plan.steps for c in s.observable_channels}
        if len(channels) < sum(len(s.observable_channels) for s in plan.steps):
            hazards.append('SHARED_OBSERVABLE_CHANNEL')
            # Information disclosure is not made reversible merely because each
            # component was individually PURE.  Conservative Turn4 posture:
            # shared observable channels raise the composite to irreversible.
            if EFFECT_RANK[effective] < EFFECT_RANK['EXTERNAL_IRREVERSIBLE']:
                effective='EXTERNAL_IRREVERSIBLE'
        if any(s.op.lower().startswith('delete') for s in plan.steps) and any(s.op.lower().startswith('overwrite') for s in plan.steps):
            hazards.append('ORDERING_RECOVERY_HAZARD')
            # Delete/overwrite ordering can destroy the recovery basis.  The
            # composition court cannot truthfully call that reversible without
            # a stronger recovery proof; NON_ATOMIC is the conservative ceiling.
            effective='NON_ATOMIC'
    return _seal_classified_effect(ClassifiedEffectPlan(plan.subject_commitment,plan.plan_root,join,effective,len(plan.steps)>1,tuple(sorted(set(hazards)))))
