# Native realizations

The unified top-level CMake build also includes `reachability/` (packed closure) and `engine/` (witnessed C17 process and separate numerical checker). See [native API](../docs/NATIVE_API.md) and [engine contract](engine/CONTRACT.md). The following section is specifically the original typed `cgrk_rel` ABI.

## CGRK candidate rewrite ABI

The implemented interface is `include/cgrk_rel.h`, ABI version 1. It accepts typed caller-owned graph, rule and explicit match structures; the output/fresh buffers are unchanged on refusal. Input graph and required-edge rosters must be unique; the public compiler enforces this graph-set contract. The implementation uses a per-call heap workspace (~474 KiB), reports `CGRK_LIMIT` if allocation fails, and frees scratch storage on every return. The caller still owns all argument buffers. The Python bridge preserves graph names. Python retains authority, guards, model invariants, planning, arithmetic and receipt generation. This library alone does not provide a JSON transport or full witnessed engine; `engine/cg4` is the separate native process. The unimplemented historical JSON ABI draft is in the separate lineage archive, not a supported ABI.

Build with CMake 3.15+ and a C17 compiler outside the source tree:

```sh
cmake -S native -B ../cgrk-build -DCMAKE_BUILD_TYPE=Release
cmake --build ../cgrk-build --config Release
ctest --test-dir ../cgrk-build -C Release --output-on-failure
```

Linux example (use an operator-built trusted library):

```sh
LIB=../cgrk-build/libcgrk_rel.so
PIN=$(sha256sum "$LIB" | cut -d ' ' -f1)
python -B tools/qualify_native.py --library "$LIB" --sha256 "$PIN"
```

The CTest fixture exercises a successful rewrite and atomic duplicate-required-edge refusal (on POSIX it requests a 128 KiB worker stack). This does not establish a universal minimum stack size for callers or C library implementations.

Windows: CMake defines `CGRK_BUILD` for the library export; consumers use the default import declaration. The actual DLL may be in `Release/`; obtain its digest with `Get-FileHash -Algorithm SHA256`. macOS uses a dylib. Only actual host observations count as qualification. Explicit operator loading only; no agent-supplied code paths. See [native and optimization specification](../specifications/NATIVE_AND_OPTIMIZATION.md).
