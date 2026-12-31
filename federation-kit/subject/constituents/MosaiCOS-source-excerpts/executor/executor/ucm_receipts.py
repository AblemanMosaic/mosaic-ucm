"""Executor side of the UCM r049 chain (S4b): validate the operation contract independently, then sign the
dispatch receipt (before the effect) and the terminal receipt (after it) with the executor's own key.
The executor never trusts govd's word: the contract must verify against the genesis issuer key, name this
executor's public key, and authorize exactly the declared effect class for the permitted app.
"""
import os
import pathlib
import sys
import time

HOST = pathlib.Path(__file__).resolve().parents[2]
UCM_SRC = HOST / "vendor" / "ucm-r049" / "kit" / "src"
if str(UCM_SRC) not in sys.path:
    sys.path.insert(0, str(UCM_SRC))

from uclop.canonical import canonical_bytes, root  # noqa: E402
from ucm.amcas import BOUNDARY  # noqa: E402
from ucm.operation_gateway import DISPATCH_SCHEMA, TERMINAL_SCHEMA, validate_operation_contract  # noqa: E402

from .permits import PermitRefused  # noqa: E402

LAUNCH_EFFECTS = ["WRITE_WORKSPACE"]


def jurisdiction_root(genesis_pub):
    # identical formula to govd/ucm_bridge.py (both bind the same host jurisdiction)
    return root({"schema": "mhp.ucm-jurisdiction.v1", "host_profile": "MHP-ROG-G513QC-R1",
                 "governor_pubkey": genesis_pub, "scope": "LOCAL_HOST_ONLY"})


class UcmSigner:
    def __init__(self, key_dir, genesis_pub):
        d = pathlib.Path(key_dir)
        self.pub = (d / "EXECUTOR_KEY.pub").read_text(encoding="ascii").strip()
        self._seed_path = d / "EXECUTOR_PRIVKEY.hex"
        self.genesis_pub = genesis_pub
        self.jurisdiction = jurisdiction_root(genesis_pub)

    def _sign(self, unsigned):
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        seed = bytes.fromhex(self._seed_path.read_text(encoding="ascii").strip())
        sig = Ed25519PrivateKey.from_private_bytes(seed).sign(canonical_bytes(unsigned)).hex()
        return {**unsigned, "signature_hex": sig, "receipt_root": root({**unsigned, "signature_hex": sig})}

    def check(self, ctx, app_id):
        if not isinstance(ctx, dict) or set(ctx) != {"contract", "g1_root", "dispatch_authorization_root", "dispatch_nonce"}:
            raise PermitRefused("EXEC_UCM_CONTEXT_SHAPE_REFUSED")
        c = ctx["contract"]
        try:
            reg_root = c["revocation_registry"]["revocation_registry_root"]
            contract = validate_operation_contract(c, expected_issuer_public_key_hex=self.genesis_pub,
                                                   expected_jurisdiction_root=self.jurisdiction,
                                                   expected_revocation_registry_root=reg_root)
        except Exception as exc:
            raise PermitRefused("EXEC_UCM_CONTRACT_REFUSED", str(exc)[:160])
        if contract["executor_public_key_hex"] != self.pub:
            raise PermitRefused("EXEC_UCM_WRONG_EXECUTOR_KEY")
        if contract["application_id"] != app_id or contract["action_id"] != "launch":
            raise PermitRefused("EXEC_UCM_APP_MISMATCH")
        if contract["requested_effect_classes"] != LAUNCH_EFFECTS:
            raise PermitRefused("EXEC_UCM_EFFECT_CLASS_REFUSED")
        if int(time.time()) >= contract["permit"]["expires_at"]:
            raise PermitRefused("EXEC_UCM_PERMIT_EXPIRED")
        return contract

    def dispatch(self, contract, ctx):
        return self._sign({"schema": DISPATCH_SCHEMA, "operation_id": contract["operation_id"],
                           "contract_root": contract["contract_root"], "g1_root": ctx["g1_root"],
                           "dispatch_authorization_root": ctx["dispatch_authorization_root"],
                           "idempotency_key": contract["idempotency_key"], "dispatch_nonce": ctx["dispatch_nonce"],
                           "started_at": int(time.time()), "status": "DISPATCHED", **BOUNDARY})

    def terminal(self, contract, dispatch_receipt, status, result):
        return self._sign({"schema": TERMINAL_SCHEMA, "operation_id": contract["operation_id"],
                           "contract_root": contract["contract_root"], "dispatch_root": dispatch_receipt["receipt_root"],
                           "terminal_status": status, "result_root": root(result), "output_bytes": 0,
                           "completed_cases": 1 if status == "COMPLETED" else 0,
                           # the per-launch workspace is created before CreateProcess in both outcomes, so
                           # WRITE_WORKSPACE is observed even when the launch itself fails
                           "observed_effect_classes": list(LAUNCH_EFFECTS),
                           "ended_at": int(time.time()), "receipt_nonce": root({"nonce": os.urandom(16).hex()}),
                           **BOUNDARY})
