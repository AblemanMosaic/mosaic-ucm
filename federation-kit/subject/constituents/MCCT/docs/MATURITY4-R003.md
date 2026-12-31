# Turn 4 R003 — native source-complete objects and cross-module linking

Standing `INFORMATION_ONLY`; authority effect `NONE`; `g0 CLOSED`. No canonical MCIR/CEIR admission, self-hosted general compiler, independent trust root, release authorization or live effect. This revision advances B4 in the original six-turn maturity program, not a new maturity turn. `spec/maturity4r3-abi.json` is the machine-readable local wire and resource contract. Existing language semantics, direct emitter, reference interpreters and older sources are unchanged.

## Native frontend pipeline

`fixtures/maturity4r3/obj.hlir` calls the unchanged native scanner, declaration indexer and semantic checker. It emits a source-complete binary object with interface signatures, exact original source bytes, the three native tapes and dense typed-expression records. The R002 tape's local binding and call targets are retained; the dense record adds a stable local opcode and source token identity. Literal bytes, structured control operands and binder names remain in the source and structural tape; they are not yet lowered instructions. The object is not a JSON serialization of the hosted `mcct.general.object.v2`, nor is it canonical MCIR. The new format is a local binary working representation designed to be consumed by the future native lowerer. The independently reconstructed expected bytes use the hosted checked object plus independently reconstructed regex/structural and semantic projections. Separate source-oracle judgments remain part of the compared roster.

`fixtures/maturity4r3/linker.hlir` receives an entry module/function and complete opaque object frames. It validates framing, bounded counts, name padding, interface row shapes and types, and the correspondence of dense records to their semantic tape. It sorts modules by bytewise module name, refuses duplicate modules, resolves all declared imports to exported definitions, checks exact parameter types, return types and donor effect, and verifies the entry signature. It retains exact object bytes and creates an explicit link table from local import declaration name tokens to actual definition name tokens. On accepted source-generated objects, permuting module input order produces exactly the same linked image. No hosted semantic projection is required between native stages: only opaque byte transport and an explicit entry selection. The prior hosted compiler remains a witness, not a mandatory semantic transformation in this execution path.

The ordinary object builder is itself still emitted by the Python-hosted compiler. The linker does not recompile the embedded source, establish the authenticity of externally supplied objects, prove their semantic tape or validate all possible forged object payloads. Its native checks are local structural and linkage checks under the source-generated object trust boundary. For foreign artifacts the hosted `receive` operation independently regenerates the entire object from its embedded source and demands exact correspondence before it may enter the bounded investigation. Neither receipt nor source regeneration is authorization to run a program. There is no untrusted-object security or universal correctness claim. Native revalidation of external objects is a future trust-root obligation, not concealed by the native linking result.

## Wire and resource boundaries

All integers little-endian. Source offsets are zero-based; token and canonical module ordinals are one-based. Object header 88 bytes, interface records 240 bytes, dense expression records 16 bytes, link header 40 bytes and link-resolution rows 32 bytes. Object names are lowercase ASCII identifiers padded to 32 bytes. The source, structural, declaration and semantic tapes are retained exactly. The link result contains the canonical request and the import-resolution table; it does not yet include a resource-specific executable image. See ABI for exact fields and opcode map.

The wire restricts signatures to 16 parameters, matching the existing local-definition ceiling; a locally declared import with more parameters cannot be satisfied by this linked profile, but its rejection by the object wire is not a general source syntax judgment. Native source checker limits and its 42-nested-call resource hold are retained. The link input envelope is 524,288 bytes, 32 modules and 512 local functions. The complete object-builder application and standalone linker separately fit; the aggregate request containing both exceeds this limit and returns `INPUT_REFUSED/INPUT_LIMIT`. A future compiler can use staged components; growing this bounded aggregate requires an explicit resource or transport design. No default language limits changed. True stream I/O, lifetimes and UGK runtime integration remain held.

Development findings: the first native linker had only eight allocation slots; actual multi-module journal linking returned `RESOURCE_HELD/ALLOCATIONS` because each resolved import creates a small result record. The candidate now explicitly selects 8,192 slots and a one-million-cell heap envelope. An initial 32-byte expression row format made the object builder's own four-module frame exceed 524,288 bytes. Compacting to four u32 fields preserves every field and allows that application to link; this is a local wire choice, not a language change. The retained larger combined request remains refused. The final native linker checks dense expression/semantic tape correspondence. These are builder decisions and findings, subject to independent review. No adversarial campaign conducted.

## Qualification and replay

101 fixed cases: 76 source/object cases (37 computed, 39 refused) and 25 link/framing cases (10 computed, 14 refused, one explicit input refusal). All three native realization lanes (direct ELF, fresh GCC, fresh Clang) run every case; the interpreter pair runs 79 explicitly selected smaller cases (158 observations). Larger actual source applications are checked via exact hosted and independent static source judgments and native lanes; the deep-unary case is covered by R002 and native R003 lanes but not R003 interpreter execution. Actual link inputs for source groups are the fresh direct object-builder output bytes, not reference-generated substitutes. The complete R004 and R005 journal source sets, R002 checker and R003 object-builder and linker applications are linked, not compiled by a new native lowerer nor executed as applications by this link test. No private MosaiCOS data needed. The prior R005 journal evidence remains separate.

Source and evidence manifests verify exact inventories. Evidence retains content-addressed raw input/output blobs, observations, separately committed subject/correspondence/occurrence records, direct executable and generated C artifacts, and host metadata. The verifier regenerates direct ELF/fragment and C bytes, reconstructs expected source/object/link correspondence and checks recorded evidence without running archived programs. Exact replay of generated bytes is not independent proof that recorded executions occurred. No release, live host action, independent acceptance or arbitrary untrusted binary execution is asserted.

```sh
# In a clean git export (not a checkout with .git or generated files):
python -B VERIFY.py
python -B -m unittest discover -s tests -v
python -B tools/hlir-object-bootstrap.py discover
python -B tools/hlir-object-bootstrap.py qualify --out ../object-link-evidence --authorize-fixture-execution
python -B tools/hlir-object-bootstrap.py verify --evidence ../object-link-evidence
```

```sh
python -B tools/hlir-object-bootstrap.py build --lane object --out ../object-build
python -B tools/hlir-object-bootstrap.py build --lane link --out ../link-build
# Separately authorized fresh scratch fixture executions:
../object-build/direct/entry.elf < fixtures/maturity3/bytes.hlir > ../bytes.obj
../object-build/direct/entry.elf < fixtures/maturity3/journal.hlir > ../journal.obj
python -B tools/hlir-object-bootstrap.py frame --entry journal main --object ../bytes.obj --object ../journal.obj --out ../link.req
../link-build/direct/entry.elf < ../link.req > ../linked.bin
# Exact source correspondence check (hosted receiver, not part of native link execution):
python -B tools/hlir-object-bootstrap.py receive --object ../bytes.obj
```

## Remaining Turn 4 work

B5: lower the source-complete linked representation to native instructions, including calls, records, references, loops, staged effects and resource/refusal behavior; witness against the unchanged hosted direct emitter and source oracle. B6: native fragment relocation and ELF generation including runtime; preserve exact target and ABI. B7: complete native self-application on all required compiler modules, bounded native convergence, minimally inventoried seed and genuinely diverse independently assessed trusted parent (DDC-style tests with explicit dependencies and limitations). Native frontend linking does not discharge these obligations. Turn 5 portability/lifting and Turn 6 substrate integration remain pending.

## Repository custody

The original Turn 1 bundle was recovered from the prior file library and matches its original published SHA-256 sidecar. The Turn 2 incremental bundle matches its sidecar and both import cleanly into the original licensed repository. The recovered original Turn 2 Git tree is exactly identical to its supplied source archive. The previously delivered Turn 3 and Turn 4 source exports had no supplied corresponding Git commit IDs; each is restored as a new, explicitly labeled recovery commit, verified against its original manifest. They are not represented as historical commits created during those earlier turns. The new R003 commit descends from this reconstructed chain, and the incremental Git bundle uses the genuine Turn 2 revision as prerequisite. Historical archive bytes, private receipt evidence, companion archives and external dependencies stay outside Git. No remote publication.
