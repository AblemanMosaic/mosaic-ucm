"""Strict adversarial JSON ingress checks for canonical-identity construction.

Turn-1 realization support for AG-CANON-01 / AG-CANON-02. This is intentionally a
boundary helper, not a replacement for CK-CANON-0.1. It rejects input classes that
ordinary ``json.loads`` can otherwise accept or collapse before the CK value model
is canonicalized: duplicate object keys, NFC-colliding keys, non-UTF-8/BOM input,
floats/NaN/Infinity, over-safe-range JSON integers, and invalid Unicode strings.
"""
from __future__ import annotations

import json
import unicodedata
from typing import Any

MAX_SAFE_JSON_INTEGER = (1 << 53) - 1


class CanonicalInputError(ValueError):
    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


def _parse_int(text: str) -> int:
    value = int(text, 10)
    if abs(value) > MAX_SAFE_JSON_INTEGER:
        raise CanonicalInputError("oversized_integer_as_number")
    return value


def _reject_number(_text: str):
    raise CanonicalInputError("float_present")


def _reject_constant(_text: str):
    raise CanonicalInputError("nonfinite_number")


def _object_pairs(pairs):
    result = {}
    seen_raw = set()
    seen_nfc = set()
    for key, value in pairs:
        if not isinstance(key, str):
            raise CanonicalInputError("invalid_object_key")
        try:
            key.encode("utf-8")
        except UnicodeError:
            raise CanonicalInputError("invalid_string_encoding")
        if key in seen_raw:
            raise CanonicalInputError("duplicate_object_key")
        nfc = unicodedata.normalize("NFC", key)
        if nfc in seen_nfc:
            raise CanonicalInputError("unicode_normalization_key_collision")
        seen_raw.add(key)
        seen_nfc.add(nfc)
        result[key] = value
    return result


def _validate_strings(value: Any) -> None:
    if isinstance(value, str):
        try:
            value.encode("utf-8")
        except UnicodeError:
            raise CanonicalInputError("invalid_string_encoding")
    elif isinstance(value, dict):
        for k, v in value.items():
            _validate_strings(k)
            _validate_strings(v)
    elif isinstance(value, list):
        for v in value:
            _validate_strings(v)


def strict_json_loads(data: bytes | bytearray | str) -> Any:
    """Parse a JSON value into the CK-compatible restricted value model.

    Bytes must be UTF-8 without BOM. Strings are accepted for programmatic callers,
    but are still checked for invalid Unicode. The function does not canonicalize;
    it establishes an unambiguous value model for the existing CK canonicalizer.
    """
    if isinstance(data, (bytes, bytearray)):
        raw = bytes(data)
        if raw.startswith(b"\xef\xbb\xbf"):
            raise CanonicalInputError("utf8_bom_forbidden")
        try:
            text = raw.decode("utf-8", "strict")
        except UnicodeDecodeError:
            raise CanonicalInputError("non_utf8_input")
    elif isinstance(data, str):
        text = data
    else:
        raise CanonicalInputError("input_must_be_utf8_bytes_or_string")

    try:
        value = json.loads(
            text,
            object_pairs_hook=_object_pairs,
            parse_int=_parse_int,
            parse_float=_reject_number,
            parse_constant=_reject_constant,
        )
    except CanonicalInputError:
        raise
    except json.JSONDecodeError as exc:
        raise CanonicalInputError("malformed_json") from exc
    _validate_strings(value)
    return value


__all__ = ["CanonicalInputError", "MAX_SAFE_JSON_INTEGER", "strict_json_loads"]
