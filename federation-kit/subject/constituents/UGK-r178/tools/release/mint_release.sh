#!/usr/bin/env bash
# =============================================================================
# mint_release.sh — canonical deterministic UGK release packager (r175 corrective).
# =============================================================================
# Packaging is a governed effect boundary, not an authority source. This tool:
#   1. fail-closes on grundnorm posture, dirty-tree hygiene, CODEX drift, and any
#      unexpected top-level release entry;
#   2. constructs deterministic GNU-tar + gzip bytes using ONE declared recipe;
#   3. validates the sealed temporary archive against archive hygiene/admissibility;
#   4. emits an EXTERNAL deterministic mint-provenance receipt over those exact bytes;
#   5. only then atomically publishes the final archive + receipt filenames.
#
# The receipt is external by design (embedding the archive hash would self-reference).
# No final output archive exists if any pre-publication check or receipt step fails.
#
# Usage:
#   R177_PROOF_B_RECEIPT=/path/to/receipt.json tools/release/mint_release.sh <output.tar.gz> [worktree]
#   R178_PROOF_B_RECEIPT=/path/to/receipt.json tools/release/mint_release.sh <output.tar.gz> [worktree]
#   tools/release/mint_release.sh --check [worktree]
#   tools/release/mint_release.sh --verify-deterministic [worktree]
# =============================================================================
set -euo pipefail
# Canonical mint tooling must be observational over the worktree: helper Python
# processes may read release surfaces but must not create __pycache__/pyc residue.
export PYTHONDONTWRITEBYTECODE=1
MODE="mint"
case "${1:-}" in
  --check) MODE="check"; shift ;;
  --verify-deterministic) MODE="verify"; shift ;;
  "") echo "usage: mint_release.sh <output.tar.gz> [worktree] | --check [wt] | --verify-deterministic [wt]" >&2; exit 2 ;;
esac
if [ "$MODE" = mint ]; then
  OUT="${1:?output required}"; WT="$(cd "${2:-$(dirname "$0")/../..}" && pwd)"
  OUT="$(cd "$(dirname "$OUT")" && pwd)/$(basename "$OUT")"
else
  WT="$(cd "${1:-$(dirname "$0")/../..}" && pwd)"
fi
fail(){ echo "mint_release: FAIL-CLOSED: $*" >&2; exit 3; }

GRUNDNORM=(
  ugk/invariants.py ugk/adr.py ugk/amendment_ledger.json ugk/storage/store.py
  RELEASE.txt ugk/codex/CODEX.md ugk/codex/CODEX_HASH.txt ugk/codex/sci_typing.json
  ugk/kernel.py tools/grbsa/CONTINUITY_ATTESTATION.json
)
for f in "${GRUNDNORM[@]}"; do
  [ -f "$WT/$f" ] || fail "grundnorm file missing: $f"
  perm="$(stat -c '%a' "$WT/$f")"
  [ "$perm" = 444 ] || fail "grundnorm file not locked 444 (is $perm): $f"
done

hyg(){ local label="$1"; shift; local hits; hits="$(find "$WT" -path "$WT/.git" -prune -o \( "$@" \) -print 2>/dev/null | head -5 || true)"; [ -z "$hits" ] || fail "hygiene: found $label:"$'\n'"$hits"; }
hyg "__pycache__ dirs" -name __pycache__ -type d
hyg "*.pyc" -name '*.pyc' -type f
hyg "*.pyo" -name '*.pyo' -type f
hyg "genesis/ dir" -path "$WT/genesis" -type d
hyg "PRIVKEY material" -iname '*PRIVKEY*' -type f
hyg "G6 proof cache" -name 'g6_proof_cache.json' -type f
hyg "scratch backups" \( -name '*~' -o -name '*.bak' -o -name '*.orig' -o -name '*.swp' -o -name '*.rej' \) -type f
hyg "_archives/ staging dir" -path "$WT/_archives" -type d
hyg "nested release archive(s)" -name 'ugk-r*.tar.gz' -type f
python3 "$WT/tools/release/release_tree_admissibility.py" --tree "$WT" >/dev/null || fail "release-tree closed-world admissibility failed"
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$WT${PYTHONPATH:+:$PYTHONPATH}" python3 "$WT/codex_gen.py" --check >/dev/null || fail "CODEX source/projection check failed"

mint_to(){
  tar --sort=name --owner=0 --group=0 --numeric-owner --mtime='2026-01-01 00:00:00' \
      --exclude='./__pycache__' --exclude='*/__pycache__' --exclude='*.pyc' --exclude='*.pyo' \
      --exclude='*PRIVKEY*' --exclude='./genesis' --exclude='./.git' --exclude='./dist' \
      --exclude='*g6_proof_cache.json' --exclude='./_archives' --exclude='./ugk-r*.tar.gz' \
      --exclude='./test_dispatch_focused.py' -C "$WT" -cf - . | gzip -n > "$1"
}

case "$MODE" in
  check)
    echo "mint_release: PREFLIGHT OK (grundnorm 444 x${#GRUNDNORM[@]}; closed-world tree + hygiene + CODEX clean). No archive written."
    ;;
  verify)
    a="$(mktemp -t ugk-mint-a.XXXXXX.tar.gz)"; b="$(mktemp -t ugk-mint-b.XXXXXX.tar.gz)"
    ra="$(mktemp -t ugk-mint-a.XXXXXX.json)"; rb="$(mktemp -t ugk-mint-b.XXXXXX.json)"
    trap 'rm -f "$a" "$b" "$ra" "$rb"' EXIT
    mint_to "$a"; mint_to "$b"
    python3 "$WT/tools/archive_hygiene_check.py" "$a" >/dev/null || fail "first deterministic probe archive failed hygiene"
    python3 "$WT/tools/archive_hygiene_check.py" "$b" >/dev/null || fail "second deterministic probe archive failed hygiene"
    sa="$(sha256sum "$a"|cut -d' ' -f1)"; sb="$(sha256sum "$b"|cut -d' ' -f1)"
    [ "$sa" = "$sb" ] || fail "non-deterministic archive bytes: $sa != $sb"
    python3 "$WT/tools/release/mint_provenance.py" "$a" "$WT" "$ra" --archive-label deterministic-probe.tar.gz >/dev/null
    python3 "$WT/tools/release/mint_provenance.py" "$b" "$WT" "$rb" --archive-label deterministic-probe.tar.gz >/dev/null
    cmp -s "$ra" "$rb" || fail "deterministic archive matched but provenance receipts differed"
    echo "mint_release: DETERMINISTIC OK (archive + provenance receipt): $sa"
    ;;
  mint)
    case "$OUT" in "$WT"/*) fail "output must be OUTSIDE worktree: $OUT";; esac
    RECEIPT="${OUT%.tar.gz}.mint-provenance.json"
    case "$RECEIPT" in "$WT"/*) fail "receipt must be OUTSIDE worktree: $RECEIPT";; esac
    [ ! -e "$OUT" ] || fail "refusing to overwrite existing archive: $OUT"
    [ ! -e "$RECEIPT" ] || fail "refusing to overwrite existing mint receipt: $RECEIPT"
    tmp="$(mktemp "${OUT}.sealed.XXXXXX")"; tmpr="$(mktemp "${RECEIPT}.sealed.XXXXXX")"
    trap 'rm -f "$tmp" "$tmpr"' EXIT
    mint_to "$tmp"
    python3 "$WT/tools/archive_hygiene_check.py" "$tmp" >/dev/null || fail "sealed archive hygiene/admissibility failed"
    release_identity="$(sed -n 's/^release:[[:space:]]*\([^[:space:]]*\).*/\1/p' "$WT/RELEASE.txt" | head -1)"
    if [ "$release_identity" = "r177" ]; then
      [ -n "${R177_PROOF_B_RECEIPT:-}" ] || fail "r177 mint requires R177_PROOF_B_RECEIPT external exact-byte Proof Model B PASS receipt"
      [ -f "$R177_PROOF_B_RECEIPT" ] || fail "r177 Proof B receipt not found: $R177_PROOF_B_RECEIPT"
      python3 "$WT/tools/grbsa/external_proof_b_receipt_gate.py" --receipt "$R177_PROOF_B_RECEIPT" --candidate "$tmp" >/dev/null || fail "r177 external exact-byte Proof Model B receipt refused"
    elif [ "$release_identity" = "r178" ]; then
      [ -n "${R178_PROOF_B_RECEIPT:-}" ] || fail "r178 mint requires R178_PROOF_B_RECEIPT exact-byte r177->r178 Proof Model B PASS receipt"
      [ -f "$R178_PROOF_B_RECEIPT" ] || fail "r178 Proof B receipt not found: $R178_PROOF_B_RECEIPT"
      PYTHONDONTWRITEBYTECODE=1 python3 "$WT/tools/grbsa/r178_proof_b_receipt_gate.py" --receipt "$R178_PROOF_B_RECEIPT" --candidate "$tmp" >/dev/null || fail "r178 exact-byte Proof Model B receipt refused"
    fi
    python3 "$WT/tools/release/mint_provenance.py" "$tmp" "$WT" "$tmpr" --archive-label "$(basename "$OUT")" >/dev/null || fail "mint provenance emission failed"
    # publication effect only after both the archive and its external provenance receipt exist.
    mv "$tmp" "$OUT"; mv "$tmpr" "$RECEIPT"; trap - EXIT
    echo "mint_release: PUBLISHED $OUT"
    sha256sum "$OUT"
    echo "mint_release: PROVENANCE $RECEIPT"
    if [ "${SMH_EMIT:-1}" = 1 ] && command -v python3 >/dev/null 2>&1 && [ -f "$WT/tools/smh/emit_release_receipt.py" ]; then
      SMH_LEDGER="${SMH_LEDGER_PATH:-${OUT%.tar.gz}.smh-ledger.json}"
      case "$SMH_LEDGER" in "$WT"/*) fail "SMH ledger must be OUTSIDE worktree: $SMH_LEDGER";; esac
      if python3 "$WT/tools/smh/emit_release_receipt.py" "$OUT" "$SMH_LEDGER"; then
        echo "mint_release: SMH deep_export receipt recorded (external ledger: $SMH_LEDGER)"
      else
        echo "mint_release: WARNING SMH emission did not record (archive/provenance already sealed)" >&2
      fi
    fi
    ;;
esac
