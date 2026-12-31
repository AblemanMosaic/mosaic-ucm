from __future__ import annotations
import hashlib
from typing import Any
from ugk.storage.binding import canonical_json


def _reject_float(value: Any, path: str = '$') -> None:
    if isinstance(value, bool): return
    if isinstance(value, float): raise ValueError(f'CANONICAL_FLOAT_REFUSED:{path}')
    if isinstance(value, dict):
        for k,v in value.items(): _reject_float(v, f'{path}.{k}')
    elif isinstance(value, (list,tuple)):
        for i,v in enumerate(value): _reject_float(v, f'{path}[{i}]')


def commitment(domain: str, body: Any) -> str:
    _reject_float(body)
    return hashlib.sha256(domain.encode('utf-8') + b'\x00' + canonical_json(body)).hexdigest()
