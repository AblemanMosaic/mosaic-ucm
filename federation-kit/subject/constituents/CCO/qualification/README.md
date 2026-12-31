# Turn E · Reviewer handoff

**Engineering qualification passed for Turn D receiver `5798d0a4f27d9812ca0df5d98e2592c55095f02a`.** A separate AI reviewer read the native archives before seeing the receiver's judgments. The first pass reproduced the standing of all twelve questions, including the four holds. A source-only follow-up verified the specific T2 permit population. The review took place inside the same engineering session. External acceptance and release admission remain with the relevant authorities.

## Run the complete review

Extract the reviewer kit. From the directory containing `qualification` and `originals`, run one command with Python 3.9 or later.

```sh
python -B qualification/review.py
```

On Windows, `py -3 -B qualification/review.py` works with a suitable Python installation. The program uses the standard library. It prints one JSON receipt with `abi: cco.reviewer.v1` and exits 0 on a full pass. Redirect stdout to a file to keep the receipt. The default kit contains the exact candidate source ZIP, all four original compiler evidence ZIPs, the reference producer and its reserved evidence ZIP, the expected interpretations and the committed source-only review. The kit is for the holder of those original packets. The source distribution and Git bundle include the harness and reference fixture. Original compiler packets are delivered separately in the reviewer kit.

From the source distribution, supply the originals directory explicitly. The frozen candidate is already included. A different local checkout of the same candidate can be passed with `--receiver PATH`. The runner checks all 68 Turn D files against the pinned manifest, stages just those files in an empty directory and invokes the public CLI and JSON ABI. It executes no compiler workloads and performs no provider mutations.

```sh
python -B qualification/review.py --originals /path/to/compiler-packets
```

To read this as an independent reviewer, begin with the questions in `protocol.json` and the three supported native packets. Retain a precise source reference for every claim or hold and record a digest of your own readback before opening the expected interpretations. The shipped `source-review.json` and `ledger-supplement.json` are the answers produced during this engineering turn.

## What was qualified

| Exercise | Result and scope |
|---|---|
| Pinned candidate and archive intake | Eight black-box cases passed 140 recorded assertions. They cover candidate identity, the three supported originals, the T6 R001 predecessor, a changed copy of a known original, a missing source and the reserved producer. |
| Blind source reading | The first-pass reviewer recorded 83 native coordinates. The comparison pairs all twelve findings and states where the two readings distributed details differently. The supplemental T2 check cites nine observations for the 23 contract permits and 41 consumed-permit rows. |
| Lawful native refusal | The reviewer recovered the T4 input refusal and T6 control refusal from native lanes and established that each matched the producer's expectation. |
| Ordinary computational agreement | A separate recount compared all 4,948 archived native lane results across 1,237 T6 cases with their expected outcomes. For computed cases it checked output length and SHA-256 against decoded expected bytes. |
| Reserved producer | The byte-tally revision and packet were created after Turn D was sealed. The candidate returned `HELD_UNSUPPORTED_REVISION` and issued zero findings for this packet. The earlier T6 R001 original was a known comparison case. |
| Explicit resource interpretation | An independent calculation checked observed parts and totals. A separate public resource request, under an explicitly modeled grant, admitted 38 bytes at a ceiling of 38, refused 38 at a ceiling of 33, and held the missing total. |

The frozen review and its comparison have separate identities. The reviewer originally found 23 preparations and 23 operations as well as 41 consumed rows. The editor asked a targeted follow-up about the contract-permit population without supplying a number. The reviewer located the collector's own labels, the permit-role count and the distinct permit-labeled rows. Both readings are preserved. The same integer appears in three roles. Their counts supply no row-by-row join.

The historical review was blind to receiver outputs. The reserved reference fixture tests a different question. It was unseen by the frozen receiver, while its author knew the intended case classes. It tests revision handling and the established byte contract. Qualifying arbitrary unregistered native meanings would require additional adapters and evidence.

## Files and authority

| File | Purpose |
|---|---|
| `protocol.json`, `challenge.json` | Qualification protocol, selected seed, producer digest, archive digest and synthetic schema/revision. |
| `candidate.json`, `fixtures/receiver-turn-d.zip` | Authenticated candidate file inventory and complete frozen Turn D source, including its ABI schemas and ordinary fixtures. |
| `run.py` | Black-box candidate runner. Specify `--receiver DIR --originals DIR`. A substituted challenge or changed candidate file fails its pin. |
| `reference_producer.py`, `producer-contract.md`, `fixtures/byte-tally-reserved.zip` | Reference revision and repeatable reserved packet. |
| `source-review.json`, `ledger-supplement.json`, `crosswalk.json` | Frozen source-only reconstruction, follow-up and editorial comparison of scope and missing premises. |
| `review.py`, `../receipts/turn-e.json` | One-command qualification and expected full result. Automated checks compare literal source data, candidate identity, status, rule outputs and digests. The comparison of the prose warrants is an explicit reviewer judgment. |
| `outstanding.json`, `compiler-handoff.md` | Six named obligations and what their owners must supply for subsequent claims or integration. |

The receipt's engineering standing is `INFORMATION_ONLY` and its authority effect is `NONE`. The four holds remain open for permit correspondence, physical memory pressure, live mediation or physical target execution, and independent acceptance or release admission.
