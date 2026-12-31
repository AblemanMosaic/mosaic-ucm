# UCM v0.2 · Turn 9 R001

Start with [the Turn 9 guide](federation/docs/TURN9.md). This private review candidate integrates the scheduler and composition kernels behind a single bootstrap entry point. Both the Python-hosted and Linux x86-64 native-control profiles run the recorded lifecycle with hosted providers.

From the directory containing this file, check the distribution and discover the interface.

```sh
python -I -S -B VERIFY-DISTRIBUTION.py
python -I -S -B federation/federation_bootstrap.py discover
```

The small linker workload runs with the files in this archive. The recorded lifecycle also uses the three files from the unchanged Turn 6 hosted-inputs pack. Extract it separately and point `--inputs` at its `inputs` directory. Put builds and occurrences in new directories outside this distribution. The included federation Git bundle is also available separately. It preserves the integration repository's history. This full source archive includes the constituent and reference trees and can be used without a Git checkout.

Qualification evidence and its replay instructions are packaged separately. All 14 external acceptance gates retain their inherited standing. This edition gives no release or live-effect authority.
