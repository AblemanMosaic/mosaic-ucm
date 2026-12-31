# Mosaic Calculator OPT003 native build candidate

OPT003 makes the canonical calculator build independent of Python. The release
input is `source/calculator.hlir`; `build-native.cmd` rebuilds the R040 Win64
application compiler from its exact HLIR source with the predecessor Mosaic
compiler, requires byte identity with the pinned R040 compiler, compiles the
calculator, copies its exact Mosaic UI sidecars, and runs the real PE's bounded
headless Windows self-test.

Run from a normal Windows command prompt:

```text
build-native.cmd
```

For a second authorized build in the same source tree, provide a fresh output
directory name such as `build-native.cmd native-out-r002`. Names resolving
outside the project root or into a nested path are refused.

The command refuses to overwrite an existing `native-out` directory. Preserve
prior custody and use a fresh checkout or move the old output before another
authorized build.

The distributable runtime is four files in `native-out`: `Mosaic Calculator.exe`,
`glyph-masks.bin`, `mosaic-rainbow-sun.ico`, and the self-test receipt. The
compiler replay executable is retained as build provenance, not required by the
calculator at runtime.

Set `MOSAIC_CALCULATOR_SELF_TEST=1` before launching the executable to run the
headless six-check path instead of creating a window. It checks exact rational,
scientific, symbolic, graph-sampling, glyph-atlas, and icon-sidecar behavior,
then creates the fresh terminal receipt `OPT003-SELF-TEST.txt` beside the app.

`authoring/generate.py` and `authoring/calculator.logic.py` remain as historical
authoring/bootstrap material. They are not read by `build-native.cmd`. A future
Mosaic-native source frontend can replace that authoring layer without changing
the canonical build contract.

The application is unsigned. Its only runtime libraries are Windows system DLLs.
This candidate is a standalone SH2 port, not direct CAL027 or OPT001 execution.
