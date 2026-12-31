# Computational Ultra Core 0.1.0a1

Read-only source release of the exact Atlas E R001 active v4 legend. All 803 records, integer addresses, root commitments and translation metadata are unchanged. Original C reader, B screening engine, E metadata ranker, D O054 contract and pinned Apache-2.0 SemCrys source (license/notice retained) are carried as ordinary source files. `contracts/source-pins.json` records exact source paths and hashes. The predecessor ZIPs, historical courts, measured logs, experimental execution and feedback/rebuild tooling remain in the evidence archive. The active legend itself contains historical *knowledge records* (including claims and costs); these are not new evidence or current-use authority.

```
python -B VERIFY.py
python -B ultra_cli.py discover
python -B ultra_cli.py verify
python -B ultra_cli.py rank --args examples/rank.json
python -B ultra_cli.py investigate --args examples/investigate.json
```

The CLI is deliberately process-isolated from consumers. No external runtime, model server or private runtime dependency; Python stdlib for the exercised path. OVERLAP and BM25_BINARY are the original metadata ranking methods, not semantic entailment. The graph hybrid ranking and evidence rebuild remain in the preserved Atlas E historical workbench. A screen's TRUE is only consistency with the supplied declarations, with all S obligations open. No automatic registry promotion, execution authorization or runtime selection. A consumer must pin the manifest externally before invoking this code. In-process callers must not introduce untrusted modules or mutate the tree while running. See `docs/PARENT_CONTRACT.md` and the current agent skill.

`investigate` interleaves authored hints and lexical-ranked results under one screen budget; it retains both original rosters and each row's origin. No graph expansion is used in this profile. The `reuse_horizon` supplied by MUI is an explicit investigation declaration only; it cannot imply a measured break-even.

The upstream Atlas release does not specify a top-level redistribution license. This local source delivery is intended for the owner/reviewer; public redistribution is held pending rights review. Vendored SemCrys source retains its Apache-2.0 license and NOTICE; its prebuilt Windows DLL is deliberately excluded.
