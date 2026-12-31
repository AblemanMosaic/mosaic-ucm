# Applied lab

The historical `CGRE_Applied_Lab.html` is in the separate lineage archive. Open it in a browser, or regenerate a fresh viewer outside the core with `python -B tools/build_application_viewer.py --records tests/fixtures/applications/occurrences.json --output ../CGRE_Applied_Lab.html`. It displays sixteen recorded scenarios and can export each complete case JSON. No server or package installation is required for the viewer. The viewer does not compute new scenarios; use the CLI to do that.

```sh
cgre describe net-analyze --json
cgre net-compile --input examples/chip-relaxed.net.json
cgre net-analyze --input examples/chip-relaxed.net.json
cgre net-witness --input examples/chip-relaxed.witness.json
cgre app-run --input examples/geometry-positive-high.application.json
```

Use `cgre schema net-request` and the other declared schemas for machine clients. The application result includes a typed model, executable and replay request through the relevant result contracts. Deterministic scenario test vectors are `tests/fixtures/applications/occurrences.json`; concise observations are `summary.json`. A held outcome is still replayable. A reached goal marker is not a domain firing. See `specifications/APPLICATIONS.md` for the interpretation boundaries.
