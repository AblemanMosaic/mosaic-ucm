# Byte Tally reference producer

Byte Tally generates three invented byte-budget records for receiver qualification. Each record carries the measurements and ceiling needed to check its native outcome. The program uses only the Python standard library and targets Python 3.9 or later.

## Run and inspect

From the repository root, run the following commands with an existing destination directory.

```sh
python qualification/reference_producer.py --output packet.zip --seed 0
python -m zipfile -l packet.zip
python -c "import zipfile; print(zipfile.ZipFile('packet.zip').read('cases.json').decode())"
```

`--output PATH` is required. The writer replaces the named file after the complete archive has been built. The optional `--seed N` accepts a nonnegative integer and defaults to zero. The optional `--subject TEXT` supplies a batch label and defaults to `reference-batch`. Supply at least one non-whitespace character. The program preserves the label verbatim. Use a newly issued seed or subject to bind a packet to a particular run.

Call `build_packet(seed)` or `build_packet(seed, subject="...")` for the same ZIP as a Python `bytes` value. The function raises `ValueError` for invalid inputs. The CLI exits with code 0 on success, 2 for invalid arguments and 1 for a destination write error.

## Input generation and native outcomes

For seed `s`, set `base = 12 + (s % 23)` and `extra = 1 + (s % 7)`. The three records use these inputs in the order shown.

| Record ID | Ceiling in bytes | Component sizes in bytes |
| --- | --- | --- |
| `carry` | `base + extra + (s % 2)` | `[base, extra]` |
| `spill` | `base` | `[base, extra]` |
| `await` | `base + extra` | `[base, null]` |

The same calculation evaluates all three records. If any component size is unknown, the total is `null` and the assessment is `size_unknown`, an unresolved outcome. Otherwise the producer sums the components and compares the total to the inclusive ceiling. A total at or below the ceiling yields `within_budget`, a success. A larger total yields `budget_exceeded`, a legitimate refusal. The subject labels the batch and has no role in the calculation.

At the public example seed 0, the first record uses 13 bytes against a 13-byte ceiling, the second uses 13 against 12, and the third has one measured 12-byte component and one missing measurement. Seed 1 moves the first total to 15 against 16, exercising the strictly under-budget branch of the inclusive comparison.

## Archive contract

The ZIP contains these members, in this order. Each holds compact UTF-8 JSON, sorted by object key, with ASCII escaping and a final LF.

| Member | Contents |
| --- | --- |
| `summary.json` | `schema` is `urn:cco:qualification:byte-tally:v1`. `producer` is `synthetic byte tally`. `seed` is the integer input and `subject` is the batch label. |
| `git-lineage.json` | `new_commit` is a 40-character lowercase hexadecimal revision identifier. `identity_method` is `sha1-utf8-semantic-spec`. `semantic_spec` contains the exact text whose UTF-8 encoding is hashed, including the final LF. |
| `cases.json` | `records` is an ordered array of three objects, each with `id`, `ceiling_bytes`, `part_bytes`, `total_bytes`, and `assessment`. Sizes and ceilings are in whole bytes. JSON `null` marks a missing size or an unresolved total. |

The revision identifier for this specification is `b368c2ba94d29a1653d4bb52a9487bad87904f4c`. It names the supplied semantic specification across all seeds. Anyone with the packet can recompute it. The field name `new_commit` serves the qualification envelope convention. The value is synthetic and carries no claim of a Git commit, source authentication, compiler provenance, or upstream support for this schema. Trust decisions belong to the receiver.

Every ZIP entry uses `ZIP_STORED`, the DOS timestamp 1980-01-01 00:00:00, and Unix regular-file mode 0644. Archive construction uses no clock, random generator, network, Git metadata or filesystem input. For the default subject and public seed 0, the SHA-256 of the whole ZIP is `1d9fcf34d24860353dd38a223032287e7c0debaa9c0687e3dfdf826a5d4e2254`.
