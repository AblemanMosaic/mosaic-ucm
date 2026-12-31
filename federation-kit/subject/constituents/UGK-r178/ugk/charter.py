"""ugk/charter.py — DeploymentManifest: deployment identity declaration (444).

CHARTER-S-01: DeploymentManifest is content-addressed. governor_pubkey and
              phase_code are runtime-loaded from genesis/ — not hardcoded in source.
              Kernel fails closed without genesis/GENESIS_KEY.pub.
CHARTER-S-02: ugk charter is the founding constitutional act. --pubkey required.
              manifest_hash carried on every session_open receipt.

The charter is the act that makes an anonymous UGK binary into a specific governed
deployment. Before charter: no identity, fail-closed. After charter: governed.
"""
from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from ugk.storage.binding import canonical_json as _cj, mosaic_id as _mosaic_id, canonical_dkn as _cdkn


def _genesis_dir():
    """Lazy resolver — picks up UGK_GENESIS_DIR set after module import."""
    from ugk._paths import genesis_dir
    return genesis_dir()

_PRESET_DESCRIPTIONS = {
    "alt_prevention": "All three ALT disjuncts enforced (trace + causal necessity + will). φ=0 target.",
    "alt_trace":      "Gate and warrant required. Will vacuous. Disjuncts (a) and (b) enforced.",
    "trace_only":     "Receipt chain only. Conservative default for new deployments.",
    "custom":         "Caller-declared compliance flags.",
}


CAPABILITY_CLASSES = ("reference", "hardened", "external")  # CRYPTO-S-01 closed set
REFERENCE_CRYPTO_PROFILE = {"algorithm": "ed25519", "backend": "ugk.vendor.ed25519", "capability_class": "reference"}


def _validate_crypto_profile(cp):
    """CRYPTO-S-01: a present crypto_profile must be a dict whose capability_class is in the closed set."""
    if cp is None:
        return None
    if not isinstance(cp, dict):
        raise ValueError("crypto_profile must be a dict or None")
    cc = cp.get("capability_class")
    if cc not in CAPABILITY_CLASSES:
        raise ValueError("crypto_profile.capability_class %r not in closed set %r" % (cc, CAPABILITY_CLASSES))
    return cp


def _validate_environment_verifier_admissions(records):
    """Turn 5: normalize manifest-bound environment-verifier admission records."""
    from ugk.assurance.verifier_admission import normalize_environment_verifier_admissions
    return normalize_environment_verifier_admissions(records)


@dataclass(frozen=True)
class DeploymentManifest:
    """Content-addressed deployment identity declaration.

    governor_pubkey: Ed25519 public key hex (64 chars). Source of mosaic_root.
    phase_code:      Deployment type identifier. Scopes the governance namespace.
    jurisdiction:    Governance domain. Carried on receipts.
    authority_model: Compliance posture preset.
    mosaic_root:     Derived from governor_pubkey (stored for convenience).
    dimension_id:    Derived compound anchor (governor + phase; for CSH/genesis).
    manifest_hash:   SHA-256(canonical_json(body fields)).
    """
    manifest_hash:   str
    governor_pubkey: str
    phase_code:      str
    jurisdiction:    str
    authority_model: str
    amendment_model: str   # higher_root | self — declared amendment model (AMD-S-02)
    mosaic_root:     str   # SHA-256(governor_pubkey) — derived, stored for convenience
    dimension_id:    str   # SHA-256(phase_code ‖ governor_pubkey), ‖=U+2016 — compound anchor
    timestamp:       str
    crypto_profile:  Optional[dict] = None   # CRYPTO-S-01: {algorithm,backend,key_id,capability_class}; absent => reference (2B). Omitted from the manifest_hash body when None, preserving pre-CRYPTO-S-01 manifest hashes.
    environment_verifier_admissions: Optional[tuple] = None  # Turn 5 AG-AUTH-02: content-addressed verifier admissions committed only when present; absent preserves historical manifest hashes.

    @staticmethod
    def create(
        governor_pubkey: str,
        phase_code:      str = "ugk-substrate",
        jurisdiction:    str = "kernel",
        authority_model: str = "trace_only",
        amendment_model: str = "higher_root",
        timestamp:       Optional[str] = None,
        crypto_profile:  Optional[dict] = None,
        environment_verifier_admissions: Optional[list] = None,
    ) -> "DeploymentManifest":
        ts   = timestamp or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        root = _mosaic_id(governor_pubkey)
        dim  = _cdkn(phase_code, governor_pubkey)
        body = {
            "amendment_model": amendment_model,
            "authority_model": authority_model,
            "dimension_id":    dim,
            "governor_pubkey": governor_pubkey,
            "jurisdiction":    jurisdiction,
            "mosaic_root":     root,
            "phase_code":      phase_code,
            "timestamp":       ts,
        }
        cp = _validate_crypto_profile(crypto_profile)
        if cp is not None:                       # omitted when absent -> pre-CRYPTO-S-01 hashes preserved
            body["crypto_profile"] = cp
        admissions = _validate_environment_verifier_admissions(environment_verifier_admissions)
        if admissions is not None:               # omitted when absent -> historical manifest hashes preserved
            body["environment_verifier_admissions"] = list(admissions)
        mh = hashlib.sha256(_cj(body)).hexdigest()
        return DeploymentManifest(
            manifest_hash=mh, governor_pubkey=governor_pubkey,
            phase_code=phase_code, jurisdiction=jurisdiction,
            authority_model=authority_model, amendment_model=amendment_model, mosaic_root=root,
            dimension_id=dim, timestamp=ts, crypto_profile=cp,
            environment_verifier_admissions=admissions,
        )

    def verify_hash(self) -> bool:
        body = {
            "amendment_model": self.amendment_model,
            "authority_model": self.authority_model,
            "dimension_id":    self.dimension_id,
            "governor_pubkey": self.governor_pubkey,
            "jurisdiction":    self.jurisdiction,
            "mosaic_root":     self.mosaic_root,
            "phase_code":      self.phase_code,
            "timestamp":       self.timestamp,
        }
        if self.crypto_profile is not None:
            body["crypto_profile"] = self.crypto_profile
        if self.environment_verifier_admissions is not None:
            body["environment_verifier_admissions"] = list(self.environment_verifier_admissions)
        return hashlib.sha256(_cj(body)).hexdigest() == self.manifest_hash

    def effective_crypto_profile(self) -> dict:
        """CRYPTO-S-01 2B default: a manifest without a declared crypto_profile resolves to the
        reference profile (the bundled pure-Python ugk.vendor.ed25519 backend; NOT adversarial-grade)."""
        return dict(self.crypto_profile) if self.crypto_profile is not None else dict(REFERENCE_CRYPTO_PROFILE)

    def verify_derived_fields(self) -> bool:
        """Verify mosaic_root and dimension_id match governor_pubkey + phase_code."""
        return (
            _mosaic_id(self.governor_pubkey) == self.mosaic_root and
            _cdkn(self.phase_code, self.governor_pubkey) == self.dimension_id
        )

    def to_dict(self) -> dict:
        body = {
            "amendment_model": self.amendment_model,
            "authority_model": self.authority_model,
            "dimension_id":    self.dimension_id,
            "governor_pubkey": self.governor_pubkey,
            "jurisdiction":    self.jurisdiction,
            "manifest_hash":   self.manifest_hash,
            "mosaic_root":     self.mosaic_root,
            "phase_code":      self.phase_code,
            "timestamp":       self.timestamp,
        }
        # CRYPTO-S-01 persistence closure (Turn 1): if the field participates in
        # manifest_hash it must survive the deployment-artifact round trip. Preserve
        # pre-r173 file shape by omitting it only when it was absent/defaulted.
        if self.crypto_profile is not None:
            body["crypto_profile"] = dict(self.crypto_profile)
        if self.environment_verifier_admissions is not None:
            body["environment_verifier_admissions"] = [dict(x) for x in self.environment_verifier_admissions]
        return body

    def assess_crypto_capability(self) -> dict:
        """Compare the declared/defaulted crypto profile with the observed runtime signer.

        A committed profile is evidence of declaration, not proof of implementation.
        The assurance boundary therefore refuses a stronger label when the current
        signing paths still resolve to the bundled reference backend.
        """
        from ugk.assurance.crypto_provider import assess_crypto_profile
        return assess_crypto_profile(self.crypto_profile)

    @staticmethod
    def load(genesis_dir: Optional[str] = None) -> Optional["DeploymentManifest"]:
        """Load from genesis/DEPLOYMENT_MANIFEST.json if present."""
        path = Path(genesis_dir or _genesis_dir()) / "DEPLOYMENT_MANIFEST.json"
        if not path.exists():
            return None
        try:
            data = json.loads(path.read_text())
            if data.get("environment_verifier_admissions") is not None:
                data["environment_verifier_admissions"] = _validate_environment_verifier_admissions(data["environment_verifier_admissions"])
            return DeploymentManifest(**data)
        except Exception:
            return None


def write_charter_artifacts(
    manifest: DeploymentManifest,
    genesis_dir: Optional[str] = None,
    force: bool = False,
) -> tuple[Path, Path]:
    """Write genesis/GENESIS_KEY.pub and genesis/DEPLOYMENT_MANIFEST.json.

    Returns (pub_path, manifest_path). Raises FileExistsError if artifacts
    already exist and force=False.
    """
    gdir = Path(genesis_dir or _genesis_dir())
    gdir.mkdir(parents=True, exist_ok=True)
    pub_path  = gdir / "GENESIS_KEY.pub"
    mani_path = gdir / "DEPLOYMENT_MANIFEST.json"
    if not force:
        existing = [p for p in (pub_path, mani_path) if p.exists()]
        if existing:
            raise FileExistsError(
                f"Charter artifacts already exist: {[str(p) for p in existing]}. "
                f"Use --force to overwrite."
            )
    pub_path.write_text(manifest.governor_pubkey + "\n")
    mani_path.write_text(json.dumps(manifest.to_dict(), indent=2, sort_keys=True) + "\n")
    return pub_path, mani_path


__all__ = ["DeploymentManifest", "write_charter_artifacts"]
