# Constitutional Computing Ontology · Receiver reviewer kit

Target receiver: Turn D, Git commit `5798d0a4f27d9812ca0df5d98e2592c55095f02a`. This kit includes four byte-identical original compiler archives, the complete frozen receiver snapshot and a synthetic reference producer. It runs offline using Python 3.9 or later and the standard library.

**For a fresh independent reading**, start with the twelve questions under `source_readback.topics` in `qualification/protocol.json`. Inspect the Turn 2 R001, Turn 4 R003 and Turn 6 R002 ZIPs in `originals` as data. For each question, identify the scope, record the disposition, cite native members and field coordinates, and name any missing premise. Freeze the result and record its SHA-256 before consulting `qualification/source-review.json`, the expected receipt or the receiver output. Disclose what you were able to inspect independently and the authority under which you are reporting.

**To replay the completed engineering review**, from the extracted directory containing `originals` and `qualification`, run:

```sh
python -B qualification/review.py
```

The program prints one JSON result. Exit 0 indicates that the bounded checks passed. The original compiler archives stay zipped. The runner performs passive data inspection and stages the pinned receiver in a temporary directory. For details after your reading, open `qualification/README.md`. The exact stored result is `receipts/turn-e.json`. The next joint exchange is described in `qualification/compiler-handoff.md`.
