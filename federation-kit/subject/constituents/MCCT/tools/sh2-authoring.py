#!/usr/bin/env python3
"""Optional mechanical authoring shorthand for the authoritative HLIR source.
No native compilation or machine-code generation takes place here. The native
compiler consumes the emitted HLIR text, not this helper or shorthand.
"""
import ast, sys
from pathlib import Path
OPS={ast.Add:'add',ast.Sub:'sub',ast.Mult:'mul',ast.FloorDiv:'udiv',ast.Mod:'urem',ast.BitAnd:'band',ast.BitOr:'bor',ast.BitXor:'bxor',ast.LShift:'shl',ast.RShift:'lshr'}

def emit(src):
    tree=ast.parse(src); out=['(module native_compiler (profile sh2) (entry main) (fuel 150000000) (effects bounded_stream) (input 65536) (output 262144)'];consts={}; funcs=set();regions=set(['input','output'])
    def expr(a):
        if isinstance(a,ast.Constant):
            if type(a.value)==bool:return str(a.value).lower()
            if type(a.value)==int:return f'(u64 {a.value%(1<<64)})'
            if type(a.value)==str:
                b=a.value.encode('ascii');assert len(b)<=8;return f'(u64 {int.from_bytes(b,"little")})'
        if isinstance(a,ast.Name):return str(consts[a.id]) if a.id in consts else a.id
        if isinstance(a,ast.Attribute):return f'(get {a.value.id} {a.attr} (u64 0))'
        if isinstance(a,ast.Subscript):return f'(get {a.value.value.id} {a.value.attr} {expr(a.slice)})'
        if isinstance(a,ast.BinOp):return f'({OPS[type(a.op)]} {expr(a.left)} {expr(a.right)})'
        if isinstance(a,ast.BoolOp):
            op='and' if isinstance(a.op,ast.And) else 'or';r=expr(a.values[0]);
            for v in a.values[1:]:r=f'({op} {r} {expr(v)})'
            return r
        if isinstance(a,ast.UnaryOp):
            if isinstance(a.op,ast.Not):return f'(not {expr(a.operand)})'
            if isinstance(a.op,ast.Invert):return f'(bnot {expr(a.operand)})'
            if isinstance(a.op,ast.USub):return f'(sub (u64 0) {expr(a.operand)})'
        if isinstance(a,ast.Compare):
            assert len(a.ops)==1; x=expr(a.left);y=expr(a.comparators[0]);op=a.ops[0]
            if isinstance(op,ast.Eq):return f'(eq {x} {y})'
            if isinstance(op,ast.NotEq):return f'(not (eq {x} {y}))'
            if isinstance(op,ast.Lt):return f'(lt {x} {y})'
            if isinstance(op,ast.Gt):return f'(lt {y} {x})'
            if isinstance(op,ast.LtE):return f'(not (lt {y} {x}))'
            if isinstance(op,ast.GtE):return f'(not (lt {x} {y}))'
        if isinstance(a,ast.Call):
            n=a.func.id
            if n in ('u8','u32','u64'):
                if isinstance(a.args[0],ast.Constant) and type(a.args[0].value)==int:return f'({n} {a.args[0].value})'
                return f'(cast {n} {expr(a.args[0])})'
            if n=='length':return '(len input)'
            if n=='capacity':return f'(cap {a.args[0].id})'
            assert n in funcs,(n,'unknown function')
            return f'(call {n}'+''.join(' '+expr(v) for v in a.args)+')'
        raise ValueError(ast.dump(a))
    def assign(t,v):
        if isinstance(t,ast.Name):return f'(assign {t.id} {v})'
        if isinstance(t,ast.Attribute):return f'(put {t.value.id} {t.attr} (u64 0) {v})'
        if isinstance(t,ast.Subscript):return f'(put {t.value.value.id} {t.value.attr} {expr(t.slice)} {v})'
        raise ValueError(ast.dump(t))
    def block(ss,depth=2):
        pad=' '*depth;rows=[]
        for s in ss:
            if isinstance(s,ast.AnnAssign):
                if s.value is not None:rows.append(assign(s.target,expr(s.value)))
            elif isinstance(s,ast.Assign):assert len(s.targets)==1;rows.append(assign(s.targets[0],expr(s.value)))
            elif isinstance(s,ast.AugAssign):rows.append(assign(s.target,f'({OPS[type(s.op)]} {expr(s.target)} {expr(s.value)})'))
            elif isinstance(s,ast.Return):rows.append(f'(return {expr(s.value)})')
            elif isinstance(s,ast.Expr):
                a=s.value;assert isinstance(a,ast.Call)
                rows.append(f'(require {expr(a.args[0])})' if a.func.id=='require' else f'(assign discard {expr(a)})')
            elif isinstance(s,ast.If):rows.append(f'(if {expr(s.test)} {block(s.body,depth+1)} {block(s.orelse,depth+1)})')
            elif isinstance(s,ast.While):rows.append(f'(while 150000000 {expr(s.test)} {block(s.body,depth+1)})')
            elif isinstance(s,ast.Pass):pass
            else:raise ValueError(ast.dump(s))
        return '(block'+''.join('\n'+pad+r for r in rows)+')'
    for n in tree.body:
        if isinstance(n,ast.Assign):
            t=n.targets[0].id
            if isinstance(n.value,ast.Call) and n.value.func.id=='arena':
                cap=ast.literal_eval(n.value.args[0]); fs=n.value.args[1:]
                fields=' '.join('('+f.value.replace(':',' ')+(' u64' if ':' not in f.value else '')+')' for f in fs)
                out.append(f' (arena {t} {cap} (record {fields}))'); regions.add(t)
            else:consts[t]=expr(n.value)
        elif isinstance(n,ast.FunctionDef):
            params={a.arg:a.annotation.id if a.annotation else 'u64' for a in n.args.args};ls={}
            for s in ast.walk(n):
                if isinstance(s,ast.AnnAssign) and isinstance(s.target,ast.Name):ls[s.target.id]=s.annotation.id
                elif isinstance(s,ast.Name) and isinstance(s.ctx,ast.Store) and s.id not in params:ls.setdefault(s.id,'u64')
            if any(isinstance(s,ast.Expr) and isinstance(s.value,ast.Call) and s.value.func.id!='require' for s in ast.walk(n)):ls['discard']='u64'
            ls={k:v for k,v in ls.items() if k not in params};f=n.name;ret=n.returns.id if n.returns else 'u64';body=block(n.body);out.append(f' (fn {f} (params '+ ' '.join(f'({k} {v})' for k,v in params.items())+') (locals '+' '.join(f'({k} {v})' for k,v in ls.items())+f') (returns {ret})\n  {body})');funcs.add(f)
        else:raise ValueError(ast.dump(n))
    return '\n'.join(out)+')\n'
if __name__=='__main__':Path(sys.argv[2]).write_text(emit(Path(sys.argv[1]).read_text()),encoding='ascii')
