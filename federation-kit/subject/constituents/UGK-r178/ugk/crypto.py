"""Deployment-bound Ed25519 provider facade.

Turn 5 adversarial-grade realization surface.

UGK's historical default remains the bundled pure-Python reference provider.  A
DeploymentManifest may opt into the optional ``cryptography.ed25519`` hardened
provider by committing an exact provider version + implementation fingerprint in
``crypto_profile``.  Provider selection is fail-closed: an unavailable, mismatched,
or unsupported hardened/external declaration raises ``CryptoProviderUnavailable``;
there is never an implicit fallback to the reference signer.

The optional hardened provider does not make key-custody or OS/process-isolation
claims.  Those remain separate environment-evidence requirements.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping, Optional

REFERENCE_BACKEND = "ugk.vendor.ed25519"
HARDENED_BACKEND = "cryptography.ed25519"
ALGORITHM = "ed25519"
PROVIDER_API = "ugk.crypto-provider.v1"


class CryptoProviderUnavailable(RuntimeError):
    """Declared provider cannot be established exactly; never silently fallback."""


def _canon(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _active_profile() -> Optional[dict]:
    """Load the active deployment profile lazily; absent/unfounded => reference."""
    try:
        from ugk.charter import DeploymentManifest
        manifest = DeploymentManifest.load()
        return dict(manifest.crypto_profile) if manifest and manifest.crypto_profile is not None else None
    except Exception:
        return None


def _reference_observation() -> dict[str, Any]:
    try:
        import ugk.vendor.ed25519 as mod
        src = Path(mod.__file__).resolve() if getattr(mod, "__file__", None) else None
        digest = _sha256_file(src) if src and src.is_file() else None
        api_complete = all(callable(getattr(mod, n, None)) for n in ("sign", "verify", "generate_keypair"))
        return {
            "provider_api": PROVIDER_API,
            "algorithm": ALGORITHM,
            "backend": REFERENCE_BACKEND,
            "capability_class": "reference",
            "provider_version": "vendored-r173-lineage",
            "provider_fingerprint": digest,
            "implementation_hash": digest,
            "api_complete": api_complete,
            "integrity_state": "OBSERVED" if digest and api_complete else "UNAVAILABLE",
        }
    except Exception as exc:
        return {
            "provider_api": PROVIDER_API,
            "algorithm": ALGORITHM,
            "backend": REFERENCE_BACKEND,
            "capability_class": "reference",
            "provider_version": None,
            "provider_fingerprint": None,
            "implementation_hash": None,
            "api_complete": False,
            "integrity_state": "UNAVAILABLE",
            "error_type": type(exc).__name__,
        }


def _hardened_observation() -> dict[str, Any]:
    """Observe exact optional cryptography/OpenSSL provider identity.

    The fingerprint intentionally binds both the Python provider wrapper and the
    compiled Rust binding used by modern ``cryptography`` distributions, plus the
    OpenSSL version text.  It is deployment-specific evidence, not a portable release
    identity; deployments commit their exact observed tuple in crypto_profile.
    """
    try:
        import cryptography
        from cryptography.hazmat.primitives.asymmetric import ed25519 as edmod
        from cryptography.hazmat.bindings import _rust
        try:
            from cryptography.hazmat.backends.openssl.backend import backend as openssl_backend
            openssl_version = openssl_backend.openssl_version_text()
        except Exception:
            import ssl
            openssl_version = ssl.OPENSSL_VERSION
        ed_path = Path(edmod.__file__).resolve()
        rust_path = Path(_rust.__file__).resolve()
        details = {
            "provider_api": PROVIDER_API,
            "algorithm": ALGORITHM,
            "backend": HARDENED_BACKEND,
            "capability_class": "hardened",
            "provider_version": str(cryptography.__version__),
            "openssl_version": str(openssl_version),
            "ed25519_wrapper_sha256": _sha256_file(ed_path),
            "native_binding_sha256": _sha256_file(rust_path),
        }
        fingerprint = hashlib.sha256(_canon(details)).hexdigest()
        return {
            **details,
            "provider_fingerprint": fingerprint,
            "implementation_hash": fingerprint,
            "api_complete": True,
            "integrity_state": "OBSERVED",
        }
    except Exception as exc:
        return {
            "provider_api": PROVIDER_API,
            "algorithm": ALGORITHM,
            "backend": HARDENED_BACKEND,
            "capability_class": "hardened",
            "provider_version": None,
            "provider_fingerprint": None,
            "implementation_hash": None,
            "api_complete": False,
            "integrity_state": "UNAVAILABLE",
            "error_type": type(exc).__name__,
        }


def observe_provider(profile: Optional[Mapping[str, Any]] = None) -> dict[str, Any]:
    cp = dict(profile) if profile is not None else {
        "algorithm": ALGORITHM,
        "backend": REFERENCE_BACKEND,
        "capability_class": "reference",
    }
    backend = cp.get("backend")
    cc = cp.get("capability_class")
    if cp.get("algorithm") != ALGORITHM:
        return {"integrity_state": "UNSUPPORTED", "algorithm": cp.get("algorithm"), "backend": backend,
                "capability_class": cc, "api_complete": False}
    if cc == "reference" and backend == REFERENCE_BACKEND:
        return _reference_observation()
    if cc == "hardened" and backend == HARDENED_BACKEND:
        obs = _hardened_observation()
        if obs.get("integrity_state") != "OBSERVED":
            return obs
        declared_version = cp.get("provider_version")
        declared_fingerprint = cp.get("provider_fingerprint")
        if not declared_version or not declared_fingerprint:
            return {**obs, "integrity_state": "UNBOUND", "binding_error": "provider_version_or_fingerprint_missing"}
        if declared_version != obs.get("provider_version"):
            return {**obs, "integrity_state": "SUBSTITUTED", "binding_error": "provider_version_mismatch",
                    "declared_provider_version": declared_version}
        if declared_fingerprint != obs.get("provider_fingerprint"):
            return {**obs, "integrity_state": "SUBSTITUTED", "binding_error": "provider_fingerprint_mismatch",
                    "declared_provider_fingerprint": declared_fingerprint}
        return {**obs, "integrity_state": "MATCH"}
    if cc == "external":
        return {
            "provider_api": PROVIDER_API,
            "algorithm": cp.get("algorithm"),
            "backend": backend,
            "capability_class": cc,
            "api_complete": False,
            "integrity_state": "UNAVAILABLE",
            "binding_error": "external_provider_protocol_not_realized_in_turn5",
        }
    return {
        "provider_api": PROVIDER_API,
        "algorithm": cp.get("algorithm"),
        "backend": backend,
        "capability_class": cc,
        "api_complete": False,
        "integrity_state": "UNSUPPORTED",
    }


def build_hardened_crypto_profile(*, key_id: str | None = None) -> dict[str, Any]:
    """Build an exact deployment profile for the currently observed hardened provider."""
    obs = _hardened_observation()
    if obs.get("integrity_state") != "OBSERVED" or not obs.get("api_complete"):
        raise CryptoProviderUnavailable("cryptography.ed25519 hardened provider unavailable")
    profile = {
        "algorithm": ALGORITHM,
        "backend": HARDENED_BACKEND,
        "capability_class": "hardened",
        "provider_version": obs["provider_version"],
        "provider_fingerprint": obs["provider_fingerprint"],
    }
    if key_id is not None:
        profile["key_id"] = str(key_id)
    return profile


def _bound_profile(profile: Optional[Mapping[str, Any]]) -> dict[str, Any]:
    cp = dict(profile) if profile is not None else {
        "algorithm": ALGORITHM,
        "backend": REFERENCE_BACKEND,
        "capability_class": "reference",
    }
    obs = observe_provider(cp)
    cc = cp.get("capability_class")
    if cc == "reference":
        if cp.get("backend") != REFERENCE_BACKEND or obs.get("integrity_state") not in ("OBSERVED", "MATCH") or not obs.get("api_complete"):
            raise CryptoProviderUnavailable("reference provider identity/API not established")
        return cp
    if cc == "hardened":
        if cp.get("backend") != HARDENED_BACKEND or obs.get("integrity_state") != "MATCH" or not obs.get("api_complete"):
            raise CryptoProviderUnavailable("hardened provider binding not established: %s" % obs.get("binding_error", obs.get("integrity_state")))
        return cp
    raise CryptoProviderUnavailable("unsupported or unrealized crypto provider capability_class")


def _profile_or_active(profile: Optional[Mapping[str, Any]]) -> dict[str, Any]:
    return _bound_profile(_active_profile() if profile is None else profile)


def generate_keypair(profile: Optional[Mapping[str, Any]] = None) -> tuple[str, str]:
    cp = _profile_or_active(profile)
    if cp["capability_class"] == "reference":
        from ugk.vendor.ed25519 import generate_keypair as f
        return f()
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    priv = Ed25519PrivateKey.generate()
    seed = priv.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption())
    pub = priv.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return seed.hex(), pub.hex()


def sign(message: bytes, privkey_hex: str, profile: Optional[Mapping[str, Any]] = None) -> str:
    cp = _profile_or_active(profile)
    if cp["capability_class"] == "reference":
        from ugk.vendor.ed25519 import sign as f
        return f(message, privkey_hex)
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    seed = bytes.fromhex(privkey_hex)
    if len(seed) != 32:
        raise ValueError("Ed25519 private key must be a 32-byte seed")
    return Ed25519PrivateKey.from_private_bytes(seed).sign(message).hex()


def verify(message: bytes, sig_hex: str, pubkey_hex: str, profile: Optional[Mapping[str, Any]] = None) -> bool:
    try:
        cp = _profile_or_active(profile)
    except CryptoProviderUnavailable:
        return False
    if cp["capability_class"] == "reference":
        from ugk.vendor.ed25519 import verify as f
        return f(message, sig_hex, pubkey_hex)
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        sig = bytes.fromhex(sig_hex); pub = bytes.fromhex(pubkey_hex)
        if len(sig) != 64 or len(pub) != 32:
            return False
        Ed25519PublicKey.from_public_bytes(pub).verify(sig, message)
        return True
    except Exception:
        return False


__all__ = [
    "ALGORITHM", "REFERENCE_BACKEND", "HARDENED_BACKEND", "PROVIDER_API",
    "CryptoProviderUnavailable", "observe_provider", "build_hardened_crypto_profile",
    "generate_keypair", "sign", "verify",
]
