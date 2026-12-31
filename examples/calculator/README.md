# Calculator from receipt to recovery

## Receive the r030-fix1 Hosted edition

Run python -B examples/calculator/check.py from the root. The MARLS-01 parser validates the offer. The MARLS-02 payload checker verifies the PE format and compares all three packaged files with their individual bytes. Every role is checked against the pinned offer. The bundled files are local substitutes for the owner's custody paths.

Read [the operation](offer.json) and [the state projection](lifecycle.py). The test supplies hypothetical host facts to the projection. A claim without a terminal observation leaves the result uncertain. Matching a window requires a current descriptor and process birth identity. Duplicate observations preserve the result. Changing the intent holds the request. The fixture deliberately separates byte equality from class assessment and authorization.

## Rebuild OPT003 on Windows x64

This second exercise uses a distinct Calculator edition with a recorded compiler and executable hash. From the checkout root in Windows Command Prompt run

~~~bat
python -B examples/calculator/build_windows.py
~~~

The driver checks the pinned bootstrap, rebuilds the app compiler and verifies its output before compiling the Calculator. It copies the two sidecars and requests the headless self-test in a fresh temporary directory. Expect OPT003_SELF_TEST_PASS 6/6. The six checks cover rational and scientific arithmetic, symbolic equivalence, graph sampling, glyphs and the icon. The temporary build is discarded afterwards.

Compare the [OPT003 source](../../developer-kit/source/calculator.hlir) and [build record](../../developer-kit/reference/Mosaic-Calculator-OPT003-SOURCE-BUILD-PROVENANCE.json) with the [r030-fix1 source](source/calculator.hlir). Each has its own evidence. The compiler and application execute natively. Python coordinates this short exercise.

See [Class 1 evidence](classification/CLASS.json) and the [native rebuild](native/rebuild.py).
