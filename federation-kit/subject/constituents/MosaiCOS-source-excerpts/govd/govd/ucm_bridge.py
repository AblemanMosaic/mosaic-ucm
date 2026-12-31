"""UCM r049 bridge (S4b): wrap each app launch in UCM's G1 -> external effect -> G2 -> G3 chain.

Decisions (user, 2026-11-19):
  * UCM r049 is used live although its independent review is pending: every record carries the claim
    ceiling GATED_BY_UNREVIEWED_UCM_R049_CANDIDATE.
  * UCM has no process-execution effect class: a launch is declared WRITE_WORKSPACE (the executor creates the
    per-launch workspace) and every contract's rollback/plan record carries the typed hold
    UCM_NO_PROCESS_EFFECT_CLASS.
  * Permits are issued with the UGK genesis key (decision S4); the executor signs dispatch/terminal receipts
    with its own key (decision S4b).
UGK remains the receipt authority: UCM prepare (G1) is evaluated inside the UGK gate; the executor's signed
receipts are recorded into UCM (G2/G3) inside the UGK effect, before COMMIT.
"""
import json
import os
import pathlib
import sys
import time
import uuid

HOST = pathlib.Path(__file__).resolve().parents[2]
UCM_SRC = HOST / "vendor" / "ucm-r049" / "kit" / "src"
if str(UCM_SRC) not in sys.path:
    sys.path.insert(0, str(UCM_SRC))

from uclop.canonical import canonical_bytes, root  # noqa: E402
from ucm.amcas import BOUNDARY  # noqa: E402
from ucm.application_capsule import build_application_capsule  # noqa: E402
from ucm.constitutional_runtime import ConstitutionalIntegrationRuntime, build_adapter_result  # noqa: E402
from ucm.operation_gateway import PERMIT_SCHEMA, REVOCATION_SCHEMA, build_operation_contract  # noqa: E402

CLAIM = "GATED_BY_UNREVIEWED_UCM_R049_CANDIDATE"
TYPED_HOLD = "UCM_NO_PROCESS_EFFECT_CLASS"
UGK_RELEASE_SHA256 = "2e073fa279986c3f6018064230bb85e37896a989c397f8dd5785e95e1d803810"
LAUNCH_EFFECTS = ["WRITE_WORKSPACE"]
BUDGET = {"max_cases": 1, "max_duration_ms": 30000, "max_output_bytes": 65536}
PERMIT_TTL_S = 300


def jurisdiction_root(genesis_pub):
    return root({"schema": "mhp.ucm-jurisdiction.v1", "host_profile": "MHP-ROG-G513QC-R1",
                 "governor_pubkey": genesis_pub, "scope": "LOCAL_HOST_ONLY"})


def integration_policy():
    body = {"schema": "mosaic.ucm.integration-policy-pack.v0.1", "policy_id": "MHP-R1-HOST-INTEGRATION-POLICY",
            "required_protocols": ["UGK"], "required_gates": ["G1_SENTINEL", "G2_WITNESS", "G3_DIAGNOSTIC"],
            "forbidden_adapter_effect_claims": [], "native_executor_selection": "EXTERNAL_ONLY",
            "progress_semantics": "NONE", "uncertain_policy": "RECONCILE_WITHOUT_REDISPATCH",
            "capability_grant_effect_class": "AUTHORITY_CHANGE", **BOUNDARY}
    return {**body, "policy_pack_root": root(body)}


def _sign(seed, unsigned):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    return Ed25519PrivateKey.from_private_bytes(seed).sign(canonical_bytes(unsigned)).hex()


class UcmBridge:
    def __init__(self, state_dir, executor_pub_file):
        self.state = pathlib.Path(state_dir)
        self.genesis_pub = (self.state / "GENESIS_KEY.pub").read_text(encoding="ascii").strip()
        self.executor_pub = pathlib.Path(executor_pub_file).read_text(encoding="ascii").strip()
        self.jurisdiction = jurisdiction_root(self.genesis_pub)
        self.policy = integration_policy()
        self.runtime = ConstitutionalIntegrationRuntime(self.state / "ucm")
        self.registry = self._revocation_registry()

    def _seed(self):
        return bytes.fromhex((self.state / "GENESIS_PRIVKEY.hex").read_text(encoding="ascii").strip())

    def _revocation_registry(self):
        """Generation-1 registry, signed by the issuer, persisted so its root is stable across restarts."""
        path = self.state / "ucm" / "REVOCATION-REGISTRY-G1.json"
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
        unsigned = {"schema": REVOCATION_SCHEMA, "issuer_public_key_hex": self.genesis_pub,
                    "jurisdiction_root": self.jurisdiction, "generation": 1, "sequence": 0,
                    "valid_at": int(time.time()) - 5, "revoked_permit_roots": [],
                    "predecessor_root": root({"genesis": "MHP-R1-REVOCATION"}), **BOUNDARY}
        sig = _sign(self._seed(), unsigned)
        reg = {**unsigned, "signature_hex": sig, "revocation_registry_root": root({**unsigned, "signature_hex": sig})}
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(canonical_bytes(reg) + b"\n")
        return reg

    def ugk_adapter(self, *, subject_root, input_root, evidence_roots):
        return build_adapter_result(adapter_id="MHP.UGK.R178.PLAN", protocol_id="UGK",
                                    provider_root=UGK_RELEASE_SHA256, version="r178",
                                    subject_root=subject_root, policy_root=self.policy["policy_pack_root"],
                                    input_root=input_root, decision="PASS", reason_codes=["UGK_MHP_PLAN_RECEIPTED"],
                                    evidence_roots=sorted(set(evidence_roots)), disposition="RETAIN")

    def build(self, *, app_id, plan, application_root, runtime_entry, ugk_plan_receipt_root, session_id):
        """Capsule + signed UCM permit + operation contract for one launch. Returns everything needed later."""
        adapter = self.ugk_adapter(subject_root=plan["work_unit_root"], input_root=plan["assembly_root"],
                                   evidence_roots=[ugk_plan_receipt_root])
        capsule = build_application_capsule(
            application_id=app_id, source_root=application_root,
            amcas_plan={"plan_root": plan["assembly_root"], "schema": "mosaicos.constitutionalizer.assembly_record.v1"},
            runtime_contract_root=root(runtime_entry), policy_pack_roots=[self.policy["policy_pack_root"]],
            adapter_results=[adapter], active_surfaces=["MHP.SHELL.APPROVAL_DIALOG", "MHP.SHELL.MOSAIC_MENU"],
            integration_commands=["govd:approve"])
        now = int(time.time())
        unsigned = {"schema": PERMIT_SCHEMA, "permit_id": "UCM-" + uuid.uuid4().hex,
                    "issuer_public_key_hex": self.genesis_pub,
                    "subject_identity_root": root({"subject": "MHP-R1-HOST-OPERATOR", "governor_pubkey": self.genesis_pub}),
                    "session_root": root({"govd_session": session_id}), "jurisdiction_root": self.jurisdiction,
                    "application_id": app_id, "action_id": "launch", "request_root": capsule["capsule_root"],
                    "executor_public_key_hex": self.executor_pub, "allowed_effect_classes": list(LAUNCH_EFFECTS),
                    "budget": dict(BUDGET),
                    "rollback_root": root({"rollback": "TerminateJobObject; no host state outside the occurrence workspace",
                                           "typed_hold": TYPED_HOLD}),
                    "generation": 1, "nonce": root({"nonce": os.urandom(16).hex()}), "issued_at": now - 1,
                    "not_before": now - 1, "expires_at": now + PERMIT_TTL_S,
                    "revocation_registry_root": self.registry["revocation_registry_root"], **BOUNDARY}
        sig = _sign(self._seed(), unsigned)
        permit = {**unsigned, "signature_hex": sig, "permit_root": root({**unsigned, "signature_hex": sig})}
        contract = build_operation_contract(
            operation_id="MHP-OP-" + uuid.uuid4().hex, permit=permit, revocation_registry=self.registry,
            expected_issuer_public_key_hex=self.genesis_pub, expected_jurisdiction_root=self.jurisdiction,
            expected_revocation_registry_root=self.registry["revocation_registry_root"],
            requested_effect_classes=list(LAUNCH_EFFECTS), idempotency_key=root({"permit": permit["permit_root"]}),
            expected_result_root=None, now=now)
        return {"adapter": adapter, "capsule": capsule, "permit": permit, "contract": contract}

    def prepare(self, bundle):
        """G1_SENTINEL + dispatch authorization (UCM). Raises on any refusal."""
        return self.runtime.prepare(bundle["contract"], application_capsule=bundle["capsule"],
                                    adapter_results=[bundle["adapter"]], integration_policy=self.policy,
                                    expected_integration_policy_root=self.policy["policy_pack_root"],
                                    expected_issuer_public_key_hex=self.genesis_pub,
                                    expected_jurisdiction_root=self.jurisdiction,
                                    expected_revocation_registry_root=self.registry["revocation_registry_root"])

    def record(self, bundle, dispatch_receipt, terminal_receipt):
        """Executor-signed receipts -> UCM journal -> G2_WITNESS + G3_DIAGNOSTIC."""
        op = bundle["contract"]["operation_id"]
        self.runtime.record_dispatch(op, dispatch_receipt)
        return self.runtime.record_terminal(op, terminal_receipt, adapter_results=[bundle["adapter"]],
                                            integration_policy=self.policy,
                                            expected_integration_policy_root=self.policy["policy_pack_root"])

    def ucm_context(self, bundle, prepared):
        return {"contract": bundle["contract"], "g1_root": prepared["gateway_g1_root"],
                "dispatch_authorization_root": prepared["dispatch_authorization_root"],
                "dispatch_nonce": prepared["dispatch_nonce"]}
