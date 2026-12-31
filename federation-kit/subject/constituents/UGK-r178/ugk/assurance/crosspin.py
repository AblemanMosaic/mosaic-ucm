from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from ugk.joint_admission.canonical import commitment

_SHA256 = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True)
class DigestCrossPinProposal:
    local_artifact_root: str
    external_artifact_root: str
    relation: str
    local_claim_ceiling: str
    external_claim_ceiling: str
    standing_effect: str = "NONE"
    cross_standing_transfer: bool = False

    @property
    def proposal_root(self) -> str:
        return commitment("UGK.LEGITIMACY.CROSS_PIN.v1", asdict(self))


def propose_cross_pin(*, local_artifact_root: str, external_artifact_root: str, relation: str, local_claim_ceiling: str, external_claim_ceiling: str) -> DigestCrossPinProposal:
    for label, value in (("local", local_artifact_root), ("external", external_artifact_root)):
        if not _SHA256.fullmatch(value):
            raise ValueError(f"PAPER_RESULT_SELF_RATIFICATION_REFUSED:{label}-digest")
    return DigestCrossPinProposal(
        local_artifact_root=local_artifact_root,
        external_artifact_root=external_artifact_root,
        relation=relation,
        local_claim_ceiling=local_claim_ceiling,
        external_claim_ceiling=external_claim_ceiling,
    )
