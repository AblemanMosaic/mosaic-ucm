"""ugk/conformance/crypto_vectors_gate.py — adversarial vectors over the signing backend + canonicalization.
GATE_GROUP = "integration"

A positive/negative battery against the ACTUAL vendored Ed25519 backend (ugk.vendor.ed25519) and the
canonical-payload path (ugk.storage.binding.canonical_json). It is the regression anchor for any future
crypto-provider work: a hardened/external backend must pass these same vectors before it can be claimed.

Every vector computes a real signature with the real backend and asserts an admit/reject outcome — no
value is trusted, no path is mocked. NOT_ESTABLISHED only if the backend/canonical API is absent.
"""
from ugk.conformance import NOT_ESTABLISHED


def run():
    try:
        from ugk.vendor.ed25519 import sign, verify, generate_keypair
        from ugk.storage.binding import canonical_json
        from ugk.conformance._fixture import DEV_FIXTURE_PRIVKEY, fixture_pubkey
    except Exception as e:
        return NOT_ESTABLISHED, f"signing/canonical API not present: {e}"

    f = []  # failures
    def check(name, cond):
        if not cond:
            f.append(name)

    # --- canonicalization determinism (the bytes a signature commits to) ---
    a = canonical_json({"b": 1, "a": 2, "c": [3, 2, 1]})
    b = canonical_json({"c": [3, 2, 1], "a": 2, "b": 1})
    check("canon_key_order_stable", a == b)                       # reordered keys -> identical bytes
    check("canon_idempotent", canonical_json({"a": 2, "b": 1}) == canonical_json({"a": 2, "b": 1}))
    check("canon_is_bytes", isinstance(a, bytes) and len(a) > 0)
    check("canon_distinguishes", canonical_json({"a": 1}) != canonical_json({"a": 2}))

    # --- real keypairs ---
    priv1, pub1 = generate_keypair()
    priv2, pub2 = generate_keypair()
    check("keypairs_distinct", priv1 != priv2 and pub1 != pub2)

    msg = canonical_json({"op": "test_checkpoint", "n": 1})
    msg2 = canonical_json({"op": "test_checkpoint", "n": 2})
    sig1 = sign(msg, priv1)

    # --- POSITIVE controls (must verify) ---
    check("valid_signature_verifies", verify(msg, sig1, pub1) is True)
    fsig = sign(msg, DEV_FIXTURE_PRIVKEY)
    check("fixture_governor_key_verifies", verify(msg, fsig, fixture_pubkey()) is True)

    # --- NEGATIVE controls (must reject, must not raise) ---
    def safe_verify(m, s, p):
        try:
            return verify(m, s, p)
        except Exception:
            return "RAISED"
    check("wrong_key_rejected", safe_verify(msg, sig1, pub2) is False)                 # other pubkey
    check("altered_message_rejected", safe_verify(msg2, sig1, pub1) is False)          # replay onto other msg
    check("appended_message_rejected", safe_verify(msg + b"x", sig1, pub1) is False)   # tampered payload
    bitflip = ("%0128x" % (int(sig1, 16) ^ 1))                                         # flip one bit of sig
    check("bitflipped_sig_rejected", safe_verify(msg, bitflip, pub1) is False)
    check("truncated_sig_rejected", safe_verify(msg, sig1[:-2], pub1) in (False, "RAISED"))
    check("garbage_sig_rejected", safe_verify(msg, "zz" * 64, pub1) in (False, "RAISED"))
    check("empty_sig_rejected", safe_verify(msg, "", pub1) in (False, "RAISED"))
    check("wrong_len_pubkey_rejected", safe_verify(msg, sig1, pub1[:-2]) in (False, "RAISED"))
    # cross-key forgery: sign with priv2, present pub1
    check("cross_key_forgery_rejected", safe_verify(msg, sign(msg, priv2), pub1) is False)

    if f:
        return False, "crypto vectors FAIL: " + ", ".join(f)
    return True, "crypto vectors PASS: 4 canonicalization + 2 positive + 9 negative, real Ed25519 backend (reference)."


if __name__ == "__main__":
    ok, detail = run()
    tag = "PASS" if ok is True else ("N/EST" if ok is NOT_ESTABLISHED else "FAIL")
    print(f"crypto_vectors_gate: {tag}  {detail}")
