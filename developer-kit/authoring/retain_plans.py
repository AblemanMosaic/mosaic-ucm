"""Retain the exact MMC025 authored plans for native Win64 replay."""

from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
from types import ModuleType


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT.parent / "mss-native-storage-substrate-r002"
OWNER = ROOT / "bringup/owner"
TOOLS = ROOT / "bringup"


def identity(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def native(executable, data):
    result = subprocess.run([executable.resolve()], input=data, capture_output=True, timeout=40)
    if result.returncode or result.stderr:
        raise ValueError((executable.name, result.returncode, result.stderr))
    return result.stdout


def owner_api():
    # Preserve the official hashed-edition comparisons while running the same
    # BLAKE3 source as Win64 PE for this one-time recipe capture.
    blake = (ROOT.parent / "mss-native-substrate-r003/leaves-win64-r001/cogk/blake3-stream.exe").resolve()
    expected = ROOT.parent / "mss-native-substrate-r003/leaves-win64-r001/BUILD.json"
    record = json.loads(expected.read_bytes())
    pin, = [row["product"]["sha256"] for row in record["outputs"] if row["unit"] == "cogk/blake3-stream.hlir"]
    if identity(blake.read_bytes())["sha256"] != pin:
        raise ValueError("BLAKE3 profile differs")
    adapter = ModuleType("hashverify")

    def digest(data):
        state = b"KIRB3S01" + bytes(1032)
        for start in range(0, max(len(data), 1), 65536):
            chunk = data[start:start + 65536]
            final = start + len(chunk) == len(data)
            state = native(blake, struct.pack("<Q", final) + state + chunk)
        if not re.fullmatch(b"[0-9a-f]{64}\n", state):
            raise ValueError("BLAKE3 output differs")
        return state.strip().decode("ascii")

    adapter.digest = digest
    sys.modules["hashverify"] = adapter
    sys.path.insert(0, str(OWNER))


def identity_recipe(value):
    if isinstance(value, str):
        return ["const", value]
    children = [identity_recipe(child) for child in value]
    if len(children) <= 64:
        return ["node", *children]
    return ["node", *(
        ["splice", ["node", *children[start:start + 64]]]
        for start in range(0, len(children), 64)
    )]


def trivia(data):
    return not re.sub(rb";[^\r\n]*(?=\r|\n)", b"", data).strip()


def retain(output):
    owner_api()
    from run_corpus import Edition, Plans, PlanLower, canon, edition_plans, parse, result
    from reflexive import RecipeConstructor

    edition = Edition()
    decoder = TOOLS / "PackedDecoder.exe"
    evaluator = TOOLS / "RewriteVM.exe"
    original = SRC / "momecom-original-r001/generation-2/rewrite-vm.hlir"
    compiler = SRC / "mocom-linux-r001/mocom-reconstructed.hlir"
    storage = SRC / "momecom-storage-r001/mfs-head-decision.generated.hlir"
    win64 = ROOT.parent / "mss-native-substrate-r003/kernel-win64-r001/toolchain/win64-growable-compiler-v1.hlir"
    author = json.loads((OWNER / "corpus/compiler-architecture-v10.json").read_bytes())
    reflexive = RecipeConstructor(edition).build()
    old_compiler = {}
    for family, spec in edition.calculus["families"].items():
        document = json.loads((OWNER / "corpus" / (family + ".json")).read_bytes())
        if document["rule_order"] != spec["outputs"]:
            raise ValueError("Compiler family roster changed")
        key = {"relations": "relation", "types": "type", "statements": "statement"}.get(family, family)
        env = {"laws": author[key + "_laws"], "style": "historical"}
        if family == "scanner":
            env["grammar"] = author["grammar_laws"]
        for row in document["rules"]:
            old_compiler[row["name"]] = (row["recipe"], env)

    base_plan = Plans(edition)
    compiler_plan, _ = edition_plans(edition)
    scopes = [
        ("evaluator", original, base_plan),
        ("mocom", compiler, compiler_plan),
        ("win64", win64, base_plan),
        ("storage", storage, base_plan),
    ]
    output.mkdir()
    rows = {}
    for name, source_path, plan in scopes:
        source = source_path.read_bytes()
        matches = [
            m for m in re.finditer(rb";[^\r\n]*|\(|\)|[^()\s;]+", source)
            if not m.group().startswith(b";")
        ]
        tokens = [m.group() for m in matches]
        tree = parse(b" ".join(tokens))
        if [token.decode("ascii") for token in tokens] != list(edition.seed.token_stream(tree)):
            raise ValueError(f"Lexical source changed: {name}")
        gaps = [source[matches[i - 1].end() if i else 0:m.start()] for i, m in enumerate(matches)]
        dest = output / name
        dest.mkdir()
        (dest / "open.bin").write_bytes(gaps[0] + tokens[0])
        (dest / "close.bin").write_bytes(gaps[-1] + tokens[-1] + source[matches[-1].end():])
        next_token = 1
        routes = []
        for index, value in enumerate(tree):
            recipe, env = identity_recipe(value), {}
            if name == "evaluator" and index >= 2:
                recipe = reflexive["main" if index == len(tree) - 1 else f"entry_{index - 2}"]
            if name == "mocom" and isinstance(value, list) and value[0] == "fn":
                recipe, env = old_compiler[value[1]]
            low = PlanLower(edition, env, plan).build(recipe, 0)
            packed, _ = edition.pack(low)
            decoded = native(decoder, packed)
            observed = native(evaluator, decoded)
            if decoded != low or result(decoded, observed, edition)["value"] != value:
                raise ValueError(f"Projection differs: {name}/{index}")
            span = list(edition.seed.token_stream(value))
            widths = gaps[next_token:next_token + len(span)]
            if len(widths) != len(span) or any(not trivia(raw) for raw in widths):
                raise ValueError("Lexical complement differs")
            complement = b"".join(struct.pack("<H", len(raw)) + raw for raw in widths)
            prefix = f"{index:03}"
            (dest / (prefix + ".plan")).write_bytes(packed)
            (dest / (prefix + ".gaps")).write_bytes(complement)
            next_token += len(span)
            routes.append({
                "part": prefix, "recipe": identity(canon(recipe)), "plan": identity(packed),
                "decoded": identity(decoded), "result": identity(observed),
                "gaps": identity(complement),
            })
        if next_token != len(tokens) - 1:
            raise ValueError("Lexical coverage differs")
        (dest / "ORDER.txt").write_bytes("".join(row["part"] + "\r\n" for row in routes).encode("ascii"))
        rows[name] = {"source": identity(source), "parts": routes}
    (output / "CONSTRUCTION.json").write_text(json.dumps({
        "authority_effect": "NONE", "scopes": rows,
        "established": "Win64 decoder and evaluator reproduced owner values for the retained profile",
        "residual": "The exact recipe selection and lowering were used once to produce the carried packed plans",
    }, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    retain(Path(sys.argv[1]))
