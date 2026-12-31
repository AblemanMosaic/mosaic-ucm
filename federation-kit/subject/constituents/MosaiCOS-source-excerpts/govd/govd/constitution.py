"""Constitution access for govd: pointer verification (GOVD-OB-02), effect gate (GOVD-OB-01), compile.

Pure Python stdlib. Loads the pinned reference compiler from the R2-HOST pack by path. Grants nothing.
"""
import hashlib
import importlib.util
import json
import pathlib


class Refusal(Exception):
    """Typed refusal: code + source layer (registry, constitution, effect_gate, compiler, ugk, executor, protocol)."""

    def __init__(self, code, source, detail=""):
        super().__init__(f"{code}:{detail}" if detail else code)
        self.code, self.source, self.detail = code, source, detail


def canonical(v):
    return json.dumps(v, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _sha_file(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def _root_ok(doc, field):
    body = {k: v for k, v in doc.items() if k != field}
    return hashlib.sha256(canonical(body) + b"\n").hexdigest() == doc.get(field)


class Constitution:
    def __init__(self, constitution_dir):
        self.dir = pathlib.Path(constitution_dir).resolve()
        self.pointer = self._verify_pointer()
        self.successor = self.dir / self.pointer["registries"]["path"]
        cross = json.loads((self.successor / "EFFECT-CROSSWALK.json").read_text(encoding="utf-8"))
        if not _root_ok(cross, "crosswalk_root"):
            raise Refusal("GOVD_CONSTITUTION_POINTER_REFUSED", "constitution", "crosswalk root")
        self.forbidden = set(cross["forbidden_host_effects"])
        self.alias = {}
        for row in cross["rows"]:
            for col, name in row.items():
                if name != cross["hold_marker"]:
                    self.alias[name] = row["host_effect"]
        self.compiler = self._load_compiler()

    # GOVD-OB-02 ---------------------------------------------------------------------------------
    def _verify_pointer(self):
        p = json.loads((self.dir / "HOST-CONSTITUTION-POINTER.json").read_text(encoding="utf-8"))
        checks = [("pointer_root", _root_ok(p, "pointer_root"))]
        dec = json.loads((self.dir / p.get("decision_path", "ADOPTION-DECISION.json")).read_text(encoding="utf-8"))
        checks.append(("decision", _root_ok(dec, "decision_root") and dec["decision_root"] == p["decision_root"]))
        reg = p["registries"]
        receipt_path = self.dir / reg["path"] / "SUCCESSOR-RECEIPT.json"
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        checks.append(("receipt", _root_ok(receipt, "receipt_root") and receipt["receipt_root"] == reg["receipt_root"]
                       and _sha_file(receipt_path) == reg["receipt_file_sha256"]))
        files_ok = all(_sha_file(self.dir / reg["path"] / rel) == h for rel, h in receipt["successor"]["file_sha256"].items())
        checks.append(("successor_files", files_ok))
        con = p["constitutionalizer"]
        checks.append(("pack_archive", _sha_file(self.dir / con["path"]) == con["archive_sha256"]))
        app = p["application_constitution"]
        app_doc = json.loads((self.dir / app["path"]).read_text(encoding="utf-8"))
        checks.append(("application", _root_ok(app_doc, "application_root") and app_doc["application_root"] == app["application_root"]))
        checks.extend(self._verify_core(p, reg))   # r40 (MHP-T54-001)
        bad = [name for name, ok in checks if not ok]
        if bad:
            raise Refusal("GOVD_CONSTITUTION_POINTER_REFUSED", "constitution", ",".join(bad))
        return p

    CORE_FILES = ("source-custody/CRU-REGISTRY.json", "source-custody/BCR-REGISTRY.json",
                  "source-custody/CAPABILITY_LATTICE.json", "TERM-DECISIONS.json")

    def _verify_core(self, p, reg):
        """r40 (MHP-T54-001; user "Yes, start the re-root"): a pointer may name a platform-free core
        ({"core": {"path", "core_id", "core_root", "receipt_root", "receipt_file_sha256"}}). Then the core receipt and files
        must verify, the realization's CORE-BINDING.json must name the same core_root, and the realization's copies of
        the core registries must be byte-identical to the core's. A realization that carries a CORE-BINDING.json under a
        pointer with no core is refused. A pointer with no core over a realization with no binding (r39 and earlier,
        and so a rollback to them) is checked exactly as before."""
        succ = self.dir / reg["path"]
        has_binding = (succ / "CORE-BINDING.json").exists()
        core = p.get("core")
        if core is None:
            return [("core_binding_without_core", not has_binding)]
        out = []
        try:
            cdir = self.dir / core["path"]
            rpath = cdir / "CORE-RECEIPT.json"
            cr = json.loads(rpath.read_text(encoding="utf-8"))
            out.append(("core_receipt", _root_ok(cr, "receipt_root") and cr["receipt_root"] == core["receipt_root"]
                        and _sha_file(rpath) == core["receipt_file_sha256"] and cr["core_root"] == core["core_root"]
                        and cr["core_id"] == core["core_id"]))
            v2 = cr.get("schema") == "mhp.core_receipt.v2"   # r41: a meaning-only core names its own file set
            out.append(("core_files", (bool(cr["file_sha256"]) if v2 else set(cr["file_sha256"]) == set(self.CORE_FILES))
                        and all(_sha_file(cdir / rel) == h for rel, h in cr["file_sha256"].items())))
            cb = json.loads((succ / "CORE-BINDING.json").read_text(encoding="utf-8")) if has_binding else {}
            out.append(("core_binding", has_binding and _root_ok(cb, "binding_root") and cb["core_root"] == core["core_root"]
                        and cb["core_receipt_root"] == cr["receipt_root"]))
            if cb.get("schema") == "mhp.core_binding.v2":   # r41 (MHP-T61-001): projection, not byte copies
                from . import core_projection
                checks, refines = core_projection.project(succ, cdir)
                out.extend((name, ok) for name, ok, _detail in checks)
                out.append(("core_binding_refines", v2 and cb.get("rule") == "PROJECTION_V1" and cb.get("refines") == dict(sorted(refines.items()))))
            else:
                out.append(("core_copies", has_binding and not v2
                            and all(_sha_file(succ / rel) == cr["file_sha256"][rel] for rel in self.CORE_FILES)))
        except (OSError, KeyError, ValueError) as exc:
            out.append((f"core_unreadable:{type(exc).__name__}", False))
        return out

    def _load_compiler(self):
        # the staged pack sits next to its archive: "<pack name>-<manifest root>.zip" -> "<pack name>/"
        archive = self.dir / self.pointer["constitutionalizer"]["path"]
        root = self.pointer["constitutionalizer"]["manifest_root"]
        if not archive.name.endswith(f"-{root}.zip"):
            raise Refusal("GOVD_CONSTITUTION_POINTER_REFUSED", "constitution", "pack archive name")
        stage = archive.parent / archive.name[: -len(f"-{root}.zip")]
        manifest = json.loads((stage / "MANIFEST.json").read_text(encoding="utf-8"))
        if manifest["manifest_root"] != self.pointer["constitutionalizer"]["manifest_root"]:
            raise Refusal("GOVD_CONSTITUTION_POINTER_REFUSED", "constitution", "pack manifest root")
        row = next(r for r in manifest["members"] if r["path"] == "CONSTITUTIONALIZE.py")
        if _sha_file(stage / "CONSTITUTIONALIZE.py") != row["sha256"]:
            raise Refusal("GOVD_CONSTITUTION_POINTER_REFUSED", "constitution", "compiler identity")
        spec = importlib.util.spec_from_file_location("mhp_pinned_constitutionalize", stage / "CONSTITUTIONALIZE.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    # GOVD-OB-01 ---------------------------------------------------------------------------------
    def effect_gate(self, work_unit, binding_set):
        names = list(work_unit.get("requested_effects", []))
        for b in binding_set.get("bindings", []):
            names += list(b.get("effect_classes", []))
        for name in names:
            host = self.alias.get(name)
            if host is None:
                raise Refusal("GOVD_UNKNOWN_EFFECT_REFUSED", "effect_gate", name)
            if host in self.forbidden:
                raise Refusal("GOVD_FORBIDDEN_HOST_EFFECT_REFUSED", "effect_gate", f"{name}->{host}")

    def compile(self, work_unit, binding_set, scratch_dir):
        """Effect gate first, then the pinned compiler against the successor registries. Data only."""
        self.effect_gate(work_unit, binding_set)
        scratch = pathlib.Path(scratch_dir)
        scratch.mkdir(parents=True, exist_ok=True)
        wp, bp = scratch / "work-unit.json", scratch / "bindings.json"
        wp.write_bytes(canonical(work_unit))
        bp.write_bytes(canonical(binding_set))
        try:
            return self.compiler.compile_record(self.successor, wp, bp)
        except RuntimeError as exc:
            raise Refusal(str(exc).split(":", 1)[0], "compiler", str(exc))
        finally:
            for p in (wp, bp):
                p.unlink(missing_ok=True)

    def executor_table_pin(self):
        """sha256 of the executor policy table pinned by the adopted successor (r4+), or None (r3 and earlier).
        HOST-SOURCE-PINS.json is already verified against the successor receipt in _verify_pointer."""
        pins = json.loads((self.successor / "HOST-SOURCE-PINS.json").read_text(encoding="utf-8"))
        rows = [s for s in pins["sources"] if s.get("role") == "EXECUTOR_POLICY_TABLE"]
        if len(rows) > 1:
            raise Refusal("GOVD_CONSTITUTION_POINTER_REFUSED", "constitution", "more than one executor table pin")
        return rows[0]["sha256"] if rows else None

    def shell_binary_pin(self):
        """sha256 of the shell binary pinned by the adopted successor (PD-6, r8+), or None."""
        pins = json.loads((self.successor / "HOST-SOURCE-PINS.json").read_text(encoding="utf-8"))
        rows = [s for s in pins["sources"] if s.get("role") == "SHELL_BINARY"]
        if len(rows) > 1:
            raise Refusal("GOVD_CONSTITUTION_POINTER_REFUSED", "constitution", "more than one shell binary pin")
        return rows[0]["sha256"] if rows else None

    def known_capabilities(self):
        """Capability node ids of the adopted successor's lattice (the one the pinned compiler reads)."""
        lat = json.loads((self.successor / "source-custody" / "CAPABILITY_LATTICE.json").read_text(encoding="utf-8"))
        return {n["node_id"] for n in lat["nodes"]}

    def cru_root(self, cru_id):
        cru = json.loads((self.successor / "source-custody" / "CRU-REGISTRY.json").read_text(encoding="utf-8"))
        for u in cru["units"]:
            if u["cru_id"] == cru_id:
                return u["cru_root"]
        raise Refusal("UNKNOWN_PROVIDER_REFUSED", "registry", cru_id)
