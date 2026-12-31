"""Direct LLVM IR projection. Not CEIR or direct ISA code generation.
No C frontend. i64 outcome envelope: u32 value or -1/-2 error.
"""
from .hlir import check_profile

def emit_function(decl):
    g=decl['graph'];name=decl['computation'];check_profile(name,g)
    params=', '.join('i32 %arg_'+i for i in g['inputs']);lines=[f'define i64 @mcct_{name}({params}) {{','entry:'];env={}
    for i,n in enumerate(g['nodes']):
        op=n['op'];v='%v_'+n['id'];args=[env[x] for x in n.get('args',[])];
        if op=='input':env[n['id']]='%arg_'+n['name'];continue
        if op=='const':env[n['id']]=str(n['value']);continue
        a=args[0];b=args[1] if len(args)>1 else None
        if op in ('shl','lshr','udiv','urem'):
            test=f'icmp ult i32 {b}, 32' if op in ('shl','lshr') else f'icmp ne i32 {b}, 0';code=-1 if op in ('shl','lshr') else -2
            lines.extend([f'  %guard{i} = {test}',f'  br i1 %guard{i}, label %ok{i}, label %bad{i}',f'bad{i}:',f'  ret i64 {code}',f'ok{i}:'])
        lines.append(f'  {v} = '+(f'xor i32 {a}, -1' if op=='not' else f'{op} i32 {a}, {b}'));env[n['id']]=v
    lines.extend([f'  %result = zext i32 {env[g["output"]]} to i64','  ret i64 %result','}']);return '\n'.join(lines)

def emit(decls):
    return '; MCCT D: u32 typed outcome projection, no C frontend.\nsource_filename = "mcct-hlir"\n\n'+'\n\n'.join(emit_function(d) for d in decls)+'\n'
