"""MARLS-01 local intake. No product imports, authority requests or dispatch."""
import hashlib, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PIN = "26bc5ca062484f6f310d2e046e920721af6044a217bc1fc9496e24c1496987ca"
PROFILES = {"win64.process","win64.plugin","android.package","wasm.module"}
IDS = "application edition component profile abi operation".split()

def check(ok, reason):
    if not ok:
        raise ValueError(reason)

def unique(pairs):
    check(len(dict(pairs)) == len(pairs), "DUPLICATE_KEY")
    return dict(pairs)

def digest(b):
    return hashlib.sha256(b).hexdigest()

def ident(s):
    return isinstance(s,str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}",s)

def parse(b):
    check(len(b)<=65536,"SIZE")
    x=json.loads(b.decode("utf8"),object_pairs_hook=unique)
    check(type(x)==dict and set(x)==set(IDS+["schema","requested","dependencies","artifacts"]),"FIELDS")
    check(x["schema"]=="mosaic.receiving.offer.v1","VERSION")
    check(all(ident(x[k]) for k in IDS),"IDENTITY")
    check(x["profile"] in PROFILES,"PROFILE")
    for k in ("requested","dependencies"):
        a=x[k]
        check(type(a)==list and len(a)<=64 and all(map(ident,a)) and len(a)==len(set(a)),"LIST")
    a=x["artifacts"]
    check(type(a)==dict and "product" in a and len(a)<=64,"ROLES")
    for k,v in a.items():
        check(ident(k) and isinstance(v,str) and re.fullmatch("[0-9a-f]{64}",v),"DIGEST")
    return x

