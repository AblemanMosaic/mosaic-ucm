"""Reproducible hosted dependency inventory, with explicit bootstrap decomposition."""
import ast,hashlib
from mcct_boot4.parser import ROOT,BOUND
PATHS=('mcct_general2/frontend.py','mcct_general2/source_oracle.py','mcct_general2/reference.py','mcct_general2/native.py','mcct_general3/direct.py','mosaic_mcct/selfhost/native.py','mosaic_mcct/hlir2/portable/application.py','mosaic_mcct/hlir2/portable/lower.py','tools/hlir-general-direct.py')
def inventory():
    entries=[]
    for name in PATHS:
        raw=(ROOT/name).read_bytes();tree=ast.parse(raw);imports=[]
        for n in ast.walk(tree):
            if isinstance(n,ast.Import):imports.extend(a.name for a in n.names)
            if isinstance(n,ast.ImportFrom):imports.append('.'*n.level+(n.module or ''))
        entries.append({'path':name,'sha256':hashlib.sha256(raw).hexdigest(),'lines':len(raw.splitlines()),'functions':sum(isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) for n in ast.walk(tree)),'classes':sum(isinstance(n,ast.ClassDef) for n in ast.walk(tree)),'syntactic_imports':sorted(set(imports))})
    stages=[
      {'id':'B1','responsibility':'Byte-span lexical and balanced structural source tape','standing':'BUILDER_QUALIFIED_CANDIDATE','receiver':'fixtures/maturity4r1/scan.hlir'},
      {'id':'B2','responsibility':'Module header and declaration index','standing':'BUILDER_QUALIFIED_CANDIDATE','receiver':'fixtures/maturity4r1/decl.hlir'},
      {'id':'B3','responsibility':'Identifier, type and signature judgments; scope and effects','standing':'NOT_IMPLEMENTED','depends':['B1','B2']},
      {'id':'B4','responsibility':'Typed local object and link contract; exact source correspondence','standing':'NOT_IMPLEMENTED','depends':['B3']},
      {'id':'B5','responsibility':'Native expression lowering, frame layout, runtime and instruction encoding','standing':'NOT_IMPLEMENTED_IN_GENERAL_HLIR','depends':['B4']},
      {'id':'B6','responsibility':'Native fragments, relocation, executable construction, deterministic multi-module packaging','standing':'NOT_IMPLEMENTED_IN_GENERAL_HLIR','depends':['B5']},
      {'id':'B7','responsibility':'Self-compile compiler from source, regenerate seed, compare stage 2/3; fresh diverse parent routes and independent acceptance','standing':'HELD','depends':['B6']}]
    return {'schema':'mcct.bootstrap4.inventory.v1','scope':'Static direct imports and definitions of selected compiler/witness entry files; not a transitive dynamic dependency closure','files':entries,'stages':stages,'ordinary_build_dependency':'Python-hosted v2 frontend and direct emitter plus imported modules; Linux x86-64 runtime','qualification_only':['GCC','Clang','separate Python HLIR source oracle','checked IR evaluator','regex/tree structural reference'],'nonclaims':['canonical MCIR or CEIR admission','independent trusted parent','general self-hosting','stream provider integration','production effect authority'],**BOUND}
