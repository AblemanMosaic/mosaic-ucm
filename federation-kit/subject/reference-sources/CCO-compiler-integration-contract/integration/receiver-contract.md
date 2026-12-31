# CCO compiler exchange receiver v1

This receiver asks whether two fresh invocations of the pinned MCCT T4 R003 linker met a CCO obligation fixed before either invocation. It reads evidence using Python's standard library. The compiler, its hosted reference function, and the ELF execute on the producer side. The receiver consumes their retained evidence without executing them.

## Replay

From the workbench root, run the following command with Python 3.9 or later. Standard output contains one JSON result.

```sh
python -B integration/receiver.py \
  --exchange integration/exchange \
  --obligation-sha256 66f4814a114327aa9dd87967f5c801459c6e57c7ae8f3c2ea6accf973e1b0563 \
  --occurrence-sha256 2ee5882a0d38ec22621ad8fe6f7cb8cebb271a90e47033a51906fad73f23b350
```

The Python entry point is `receive(exchange, obligation_sha256, occurrence_sha256)`. Both interfaces return the verdict for `cco.compiler-exchange.v1`. Supply digest pins from the pre-run obligation record and reviewed occurrence record. Computing both pins from an untrusted copy would establish internal consistency alone. The receiver uses the exact file bytes, including any final newline.

## Evidence chain

| Evidence | Use |
| --- | --- |
| `obligation.json`, format `cco.compiler-obligation.v1` | Selects the frozen workbench closure, producer, two requested attempts, exact stdin byte counts and digests, ceiling and expected native results. Requires distinct case IDs, attempt IDs and subject digests. |
| Producer ABI, ELF, image and build | The receiver recognizes source commit `a024f14fc08f195d978d163ae5e06cbdb8d9b957`, the exact T4 R003 ABI file, and the exact x86-64 ELF identified in the obligation. File hashes, profile, direct execution ABI, entry point, image-root link, ELF length and ELF digest tie the retained build to the requested invocation. |
| `occurrence.json`, format `cco.compiler-occurrence.v1` | Binds the compiler commit, ABI hash, ELF hash, obligation hash, and each invocation to its declared attempt and subject. Each capture records the native linker role, one-element argument vector, UTC start/end, monotonic duration, process exit status, and separate raw stdout and stderr files. |
| Aggregate producer readback and per-case reference | Distinct files carry the producer's native decoding, hosted result from `mcct_boot4r3.model.link_reference`, and its full-result equality report. The receiver reads the underlying captured streams independently and compares all three readings with the obligation. |

Each file reference carries an exchange-relative path and a lowercase SHA-256 digest. The receiver rejects a reused evidence path across roles or attempts. Identical bytes in different files are expected for the three zero-length streams in this packet. JSON metadata must parse as UTF-8 with unique field names. Native stdout is binary.

## Interpretation

The ABI fixes the linked-output frame and a 524,288-byte input ceiling. The receiver decodes the recorded exit and raw streams according to the byte-returning lane in the pinned `mcct_general3/direct.py`.

| Native observation | CCO readback |
| --- | --- |
| Exit 0, empty stderr | Compute the length and SHA-256 of the entire stdout. Check the expected linked-frame magic, little-endian header values, canonical request marker and declared byte lengths. Compare the descriptor with the producer and the predicted value. |
| Exit 1, both streams empty | Interpret the documented native stop as `INPUT_REFUSED / INPUT_LIMIT`. Check the actual request length against the limit in both fields of the pinned ABI. |
| Other defined stop, unknown return code, stderr, or partial output on nonzero exit | Preserve the ABI's observed stop or environment failure. An intact capture with a different outcome yields a disagreement. |

For `one`, the ordinary 1,413-byte request yields a 1,453-byte `MCCTLNK1` frame. Its header identifies entry module ordinal 1, function token 17, zero import rows and a 1,413-byte canonical request. For `aggregate_input_boundary`, the 621,214-byte request yields exit 1 and two empty streams. The same native executable serves both attempts.

## Verdict

| JSON status | CLI exit | Meaning |
| --- | ---: | --- |
| `MATCHED` | 0 | Both requested attempts satisfy their expected outcome, size relation and producer readbacks. |
| `DISAGREED` | 1 | At least one intact capture contradicts an expected result, a producer reading or a tested ABI property. |
| `HELD` | 2 | A required record, native stream, producer reading, or readable file is absent. The result names the missing premise. |
| `REJECTED_INTEGRITY` | 2 | A supplied digest, identity, manifest encoding, file reference, or structural binding is inconsistent. The result identifies the error. |

A per-case row includes the subject and stream references, requested and observed outcomes, recorded command, timing, producer reference, and comparison flags. Across intact case records, a demonstrated disagreement takes precedence over another case awaiting evidence. Packet integrity errors prevent an acceptance verdict.

The result carries `standing=INFORMATION_ONLY` and `authority_effect=NONE`. The two cases establish agreement for the retained process observations. The resource property in scope is the size of framed linker input. Physical memory pressure, repeatability of timings, external attestation, UGK grants and release admission require separate evidence or decisions.
