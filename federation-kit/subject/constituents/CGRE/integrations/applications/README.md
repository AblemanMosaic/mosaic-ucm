# Native application qualification

Run on a locally authorized host, with exact source archives retained separately and the approved CMBA a7 wheel from the supplied kit. Do not redistribute the kit. Build the native library from the included C17 source. The source archive and wheel are checked against F/E pins; the library SHA-256 is explicitly operator-supplied.

```sh
python -B tools/qualify_applications.py --records tests/fixtures/applications/occurrences.json --library /path/to/libcgrk_rel.so --sha256 YOUR_PIN --wheel /path/to/cmba_core-0.1.0a7-py3-none-any.whl --output /path/to/new-evidence
python -B tools/qualify_application_receivers.py --ucm /path/to/mosaic-ucm-main.zip --semcrys /path/to/semcrys-core-main.zip --records tests/fixtures/applications/occurrences.json --output /path/to/new-evidence
```

These run bounded native C17 rewriting with reference Python admission, CMBA structural binding and reinspection, AMCAS/RSC authoring, and SemCrys representation/transport. They do not modify a production environment, grant authority or qualify native UCM execution. Exact CBMD, MMC, CSoftA and Ableman Corpus source-level integration remains unexecuted.
