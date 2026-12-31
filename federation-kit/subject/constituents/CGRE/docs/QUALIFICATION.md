# Qualification and reproduction

Run on a clean, trusted extraction. Source identity is a hash manifest, not signature or acceptance. `python -B VERIFY.py` checks the exact archive inventory; `--git-checkout` excludes only `.git` metadata in a pristine checkout. Build outputs and new records must be outside the source snapshot. Use `PYTHONPATH=/absolute/path/to/mosaic-cgre/src` or install in a separate environment; use `-B` or `PYTHONDONTWRITEBYTECODE=1` to avoid transient bytecode in the source. Do not run qualification with Python `-O`.

## Standalone core (no lineage or receiver inputs)

```sh
python -B tools/regenerate_contracts.py --check
python -B -m unittest discover -s tests -v
python -B examples/agent_demo.py
python -B examples/checkpoint_demo.py
python -B examples/run_reference.py --output ../reference-results
python -B examples/application_lab.py --output ../application-results
python -B tools/math_court.py --output ../math-court.json
cmake -S . -B ../cgre-build -DCMAKE_BUILD_TYPE=Release
cmake --build ../cgre-build --parallel
ctest --test-dir ../cgre-build --output-on-failure
python -B examples/native_demo.py --binary ../cgre-build/native/engine/cg4 --checker ../cgre-build/native/engine/cg5_numeric_check
```

Compare generated deterministic expected outputs against `tests/fixtures/reference` and `tests/fixtures/applications`; these are synthetic test data, not production evidence. Use a fresh compiler build directory for Clang. For the legacy ABI, `python -B tools/qualify_native.py --library ../cgre-build/native/libcgrk_rel.so --sha256 <operator-pin>` on Linux. Benchmark scripts in `benchmarks/` are optional observations, not acceptance gates.

## Frozen native regression and optional stage reproduction

Extract the separately supplied lineage archive outside the source. It contains exact frozen reference and stage ZIPs. No auto-fetch or unpack into the core. Set the paths explicitly:

```sh
export CGRE_LINEAGE_DIR=/approved/CGRE_0.3.0a1_lineage/archives
export CGRE_STAGE_DIR=/approved/CGRE_0.3.0a1_lineage/research-stages
ENGINE=../cgre-build/native/engine/cg4
CHECKER=../cgre-build/native/engine/cg5_numeric_check
python -B native/engine/tools/qualify.py --binary "$ENGINE" --numeric-checker "$CHECKER" --durable-checkpoints --out ../native-regression.json
python -B native/engine/tools/qualify_search.py --binary "$ENGINE" --out ../native-search.json
python -B native/engine/tools/qualify_composite.py --binary "$ENGINE" --checker "$CHECKER" --search-evidence ../native-search.json --out ../native-composite.json
python -B -m unittest discover -s tests -p test_optimization_integration.py -v
```

Stage execution is slower than simple core tests. The frozen native courts explicitly verify and unpack the original reference archive, including the M2 historical corpus. The stage commands require the exact stage bytes and for some operations additional pinned external inputs. Missing inputs remain held. To reproduce the historical UCM C17 evaluation, use the exact R5 archive and its original instructions; that retrospective evaluator is not a fresh pass for this source. Current native source assurance still requires independent evaluation. `native/engine/tools/integrate.py`, `qualify_selection.py`, `lower_receiver.py`, `custody.py` accept explicit paths; `--help` specifies arguments. For custody collector use separate standalone `native/engine` build directories with binaries at their roots. See [integration profiles](INTEGRATION_PROFILES.md). No private runtime kit is redistributed.

Fresh consolidation results are in the companion report, not in the core. Keep exact tested source/binary identities, denominators, refusals, held results and environment in new evidence. Rebuild the source manifest only after reviewing the source changes (`python -B tools/seal_source.py`); manifest generation is not release approval. No adversarial or fuzz campaign is part of ordinary qualification.
