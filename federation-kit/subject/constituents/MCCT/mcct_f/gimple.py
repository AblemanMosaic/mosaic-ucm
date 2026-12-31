"""Deterministic projection of the Batch D u32 DAG into GCC's experimental GIMPLE input.
C declaration/tokenizer envelope, GIMPLE SSA bodies, u64 result/outcome ABI.
No arbitrary C parser or MCIR/CEIR admission claim.
"""
from mcct.model import validate,need,ident
from mcct_d.hlir import check_profile
OPS={'add':'+','sub':'-','mul':'*','and':'&','or':'|','xor':'^','shl':'<<','lshr':'>>','udiv':'/','urem':'%'}
SHIFT=2**64-1; DIV=2**64-2
HEADER='''/* MCCT Batch F experimental GCC GIMPLE input, not ordinary C bodies. */
_Static_assert(sizeof(unsigned int)==4 && (unsigned int)-1==4294967295u,"u32");
_Static_assert(sizeof(unsigned long long)==8 && (unsigned long long)-1==18446744073709551615ull,"u64");
'''
def emit_function(name,g):
    validate(g);check_profile(name,g);need(ident(name),'SYMBOL')
    names={n:f'p{i}' for i,n in enumerate(g['inputs'])}; v={}; decl=[]; body=['  __BB(2):']; version=len(names)+1; bb=3; stopped=False
    for n in g['nodes']:
        op=n['op']; i=n['id']
        if op=='input':
            p=names[n['name']];v[i]=(f'{p}_{g["inputs"].index(n["name"])+1}(D)',None);continue
        if op=='const':v[i]=(f'{n["value"]}u',n['value']);continue
        a=[v[k] for k in n['args']]; args=[x[0] for x in a]
        if op in ('shl','lshr','udiv','urem'):
            shift=op in ('shl','lshr'); bad=SHIFT if shift else DIV; const=a[1][1]
            if const is not None:
                if (const>=32 if shift else const==0):body.append(f'  return {bad}ull;');stopped=True;break
            else:
                cmp='>= 32u' if shift else '== 0u'
                body += [f'  if ({args[1]} {cmp}) goto __BB{bb}; else goto __BB{bb+1};',f'  __BB({bb}):',f'  return {bad}ull;',f'  __BB({bb+1}):'];bb+=2
        t=f'v{version}';ref=f'{t}_{version}';version+=1;decl.append(f'  unsigned int {t};');body.append(f'  {ref} = '+(f'~{args[0]}' if op=='not' else f'{args[0]} {OPS[op]} {args[1]}')+';');v[i]=(ref,None)
    if not stopped:
        a,c=v[g['output']]
        if c is not None:body.append(f'  return {c}ull;')
        else:
            decl.append('  unsigned long long result;');body += [f'  result_{version} = (unsigned long long) {a};',f'  return result_{version};']
    signature=', '.join('unsigned int '+p for p in names.values()) or 'void'
    return '\n'.join([f'unsigned long long __GIMPLE (ssa) {name} ({signature})','{',*decl,*body,'}',''])
def emit(functions):
    need(len({name for name,g in functions})==len(functions),'DUPLICATE_SYMBOL');return HEADER+'\n'.join(emit_function(n,g) for n,g in functions)
def decode(v):
    if v==SHIFT:return {'status':'UNDEFINED','reason':'SHIFT_RANGE'}
    if v==DIV:return {'status':'UNDEFINED','reason':'DIVISION_BY_ZERO'}
    need(0<=v<2**32,'INVALID_REALIZATION_OUTCOME');return {'status':'DEFINED','value':v}
