from __future__ import annotations
from dataclasses import dataclass, asdict
from typing import Iterable, Mapping, Any
from .canonical import commitment

class CalibrationRefusal(Exception):
    def __init__(self, code:str, detail:str=''):
        self.code=code; self.detail=detail
        super().__init__(f'{code}:{detail}')

@dataclass(frozen=True)
class CalibrationCase:
    case_id: str
    subject_domain: str
    actual_positive: bool
    adjudicated_disposition: str
    court_version: str
    evidence_root: str
    def adjudicated_positive(self) -> bool | None:
        if self.adjudicated_disposition == 'ADMIT': return True
        if self.adjudicated_disposition == 'REFUSE': return False
        if self.adjudicated_disposition in {'SUSPEND','DEFER'}: return None
        raise CalibrationRefusal('COURT_REQUIRED_REFUSED',f'unsupported-disposition:{self.adjudicated_disposition}')
    @property
    def root(self): return commitment('UGK.T4.CALIBRATION_CASE.v1',asdict(self))

@dataclass(frozen=True)
class CalibrationAuditReport:
    subject_domain: str
    corpus_root: str
    court_versions: tuple[str,...]
    true_positive: int
    true_negative: int
    false_positive: int
    false_negative: int
    suspend_count: int
    coverage: str
    sensitivity: str
    specificity: str
    standing: str
    defeaters: tuple[str,...]
    standing_effect: str = 'NONE'
    authority_effect: str = 'NONE'
    @property
    def report_root(self): return commitment('UGK.T4.CALIBRATION_AUDIT_REPORT.v1',asdict(self))

def _ratio(num:int, den:int) -> str:
    return 'UNDEFINED' if den == 0 else f'{num}/{den}'

def audit_calibration(cases:Iterable[CalibrationCase], *, subject_domain:str) -> CalibrationAuditReport:
    rows=tuple(cases)
    if not rows:
        raise CalibrationRefusal('COURT_REQUIRED_REFUSED','empty-calibration-corpus')
    if any(c.subject_domain != subject_domain for c in rows):
        raise CalibrationRefusal('SUBJECT_FIBER_MISMATCH_REFUSED','calibration-domain')
    ids=[c.case_id for c in rows]
    if len(ids) != len(set(ids)):
        raise CalibrationRefusal('GRAMMAR_DRIFT_REFUSED','duplicate-case-id')
    tp=tn=fp=fn=susp=0
    decided=0
    for c in rows:
        pred=c.adjudicated_positive()
        if pred is None:
            susp+=1; continue
        decided+=1
        if c.actual_positive and pred: tp+=1
        elif c.actual_positive and not pred: fn+=1
        elif not c.actual_positive and pred: fp+=1
        else: tn+=1
    corpus_root=commitment('UGK.T4.CALIBRATION_CORPUS.v1',[c.root for c in rows])
    return CalibrationAuditReport(
        subject_domain=subject_domain,
        corpus_root=corpus_root,
        court_versions=tuple(sorted(set(c.court_version for c in rows))),
        true_positive=tp,true_negative=tn,false_positive=fp,false_negative=fn,
        suspend_count=susp,
        coverage=_ratio(decided,len(rows)),
        sensitivity=_ratio(tp,tp+fn),
        specificity=_ratio(tn,tn+fp),
        standing='MEASUREMENT_ONLY_REQUIRES_EXTERNAL_INTERPRETATION',
        defeaters=('CORPUS_ROOT_CHANGED','COURT_VERSION_CHANGED','GROUND_TRUTH_REVISED'),
    )
