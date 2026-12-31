# CMBA selected profile

Use the exact operator-approved CMBA wheel; CGRE distributes neither the wheel nor the external qualification bundle. Required SHA-256 is `fad457fd7a8fe4598da1280fbca90881cfc5e48a5dd410ab9c784ffcb19c70ca`. It is CMBA Core 0.1.0a7 (Apache-2.0 upstream); see its original LICENSE and NOTICE. No license grant is made by this integration.

Python 3.12+:

```sh
export CGRE_CMBA_WHEEL=/approved/path/cmba_core-0.1.0a7-py3-none-any.whl
python -B examples/infrastructure_demo.py --wheel "$CGRE_CMBA_WHEEL" --output /new/external/evidence
```

On PowerShell set `$env:CGRE_CMBA_WHEEL='C:\approved\cmba_core-0.1.0a7-py3-none-any.whl'`. The optional environment setting is controlled by the operator, never a path embedded in an agent request. `cgre describe binding-prepare`, `binding-seal`, `binding-verify` disclose the machine interfaces. For native reconstruction, source and expected roots must be supplied. Local CMBA structural binding is not profile registration, evaluation, CCP admission, authorization or independent ratification.
