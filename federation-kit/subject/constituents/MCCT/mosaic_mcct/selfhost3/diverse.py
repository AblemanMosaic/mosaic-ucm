"""Independent typed-IR to C witness backend, NOT the native compilation path.
Shares the Python reference parser, not its x86 emitter. All expressions emit
sequenced temporaries, with unsigned operations and explicit definedness checks.
Only locally reviewed, bounded HLIR fixtures are intended for execution.
"""
from ..selfhost.model import parse, WIDTH


def emit(raw):
    ir=parse(raw)['ir']; regs=ir['regions']; out=[]; seq=0
    def line(s):out.append(s)
    def temp(expr):
        nonlocal seq
        seq+=1;n=f't{seq}';line(f'uint64_t {n} = {expr};');return n
    def mask(t):return f'UINT64_C({(1<<WIDTH[t])-1})'
    def v(n):return 'v_'+n
    def fn(n):return 'f_'+n
    def addr(r,f,i):
        limit='input_len' if r=='input' else str(regs[r]['cap'])
        line(f'if ({i} >= {limit}) stop(4);')
        return f'R_{r}[{i}][{list(dict(regs[r]["fields"])).index(f)}]'
    def expr(x):
        op=x['op'];t=x['t'];a=x.get('args',[])
        if op=='lit':return temp(f'UINT64_C({x["v"]})')
        if op=='var':return temp(v(x['v']))
        if op=='len':return temp('input_len')
        if op=='cap':return temp(str(regs[x['region']]['cap']))
        args=[expr(y) for y in a]
        if op=='get':return temp(addr(x['region'],x['field'],args[0]))
        if op=='call':return temp(fn(x['function'])+'('+','.join(args)+')')
        l=args[0]
        if op=='cast':return temp(f'{l} & {mask(t)}')
        if op=='not':return temp(f'!{l}')
        if op=='bnot':return temp(f'(~{l}) & {mask(t)}')
        r=args[1]
        if op in ('udiv','urem'):line(f'if ({r} == 0) stop(6);')
        if op in ('shl','lshr'):line(f'if ({r} >= {WIDTH[t]}) stop(7);')
        sym={'add':'+','sub':'-','mul':'*','udiv':'/','urem':'%','band':'&','bor':'|','bxor':'^','shl':'<<','lshr':'>>','eq':'==','lt':'<','and':'&','or':'|'}[op]
        return temp(f'({l} {sym} {r}) & {mask(t)}')
    def body(stmts):
        for s in stmts:
            line('tick();');op=s['op']
            if op=='assign':line(f'{v(s["var"])} = {expr(s["e"])};')
            elif op=='put':
                i=expr(s['index']);a=addr(s['region'],s['field'],i);q=expr(s['e']);line(f'{a} = {q};')
            elif op=='if':
                c=expr(s['e']);line(f'if ({c}) {{');body(s['yes']);line('} else {');body(s['no']);line('}')
            elif op=='while':
                k=temp('0');line('for (;;) {');line('tick();');c=expr(s['e']);line(f'if (!{c}) break;');line(f'if ({k} == UINT64_C({s["limit"]})) stop(9);');line(f'++{k};');body(s['body']);line('}')
            elif op=='require':c=expr(s['e']);line(f'if (!{c}) stop(10);')
            elif op=='return':line(f'return {expr(s["e"])};')
            else:raise ValueError(op)
    line('/* MCCT SH3 diverse qualification seed; generated from checked HLIR. */')
    line('#include <stdint.h>\n#include <unistd.h>\n#include <stdlib.h>\n#include <errno.h>')
    line('static uint64_t input_len;')
    line(f'static uint64_t fuel = UINT64_C({ir["fuel"]});')
    line('static void stop(int status) { _exit(status); }\nstatic void tick(void) { if (!fuel) stop(8); --fuel; }')
    for n,r in regs.items():line(f'static uint64_t R_{n}[{r["cap"]}][{len(r["fields"])}];')
    for n in ir['function_order']:
        f=ir['functions'][n];line('static uint64_t '+fn(n)+'('+(', '.join('uint64_t '+v(a) for a,_ in f['params']) or 'void')+') {')
        for a,_ in f['locals']:line(f'uint64_t {v(a)} = 0;')
        body(f['body']);line('stop(10); return 0;\n}')
    ni=regs['input']['cap'];no=regs['output']['cap']
    line('int main(void) {')
    line(f'unsigned char buf[{max(ni+1,no)}]; ssize_t n;')
    line(f'while (input_len <= {ni}) {{ n=read(0,buf+input_len,{ni+1}-input_len); if(n<0){{if(errno==EINTR)continue;stop(3);}} if(!n)break; input_len+=(uint64_t)n; if(input_len>{ni})stop(2); }}')
    line('for(uint64_t i=0;i<input_len;++i) R_input[i][0]=buf[i];')
    line(f'uint64_t result={fn(ir["entry"])}(); if(result>{no})stop(11);')
    line('for(uint64_t i=0;i<result;++i)buf[i]=(unsigned char)R_output[i][0];')
    line('uint64_t sent=0; while(sent<result){n=write(1,buf+sent,result-sent);if(n<0&&errno==EINTR)continue;if(n<=0)stop(3);sent+=(uint64_t)n;} return 0; }')
    return ('\n'.join(out)+'\n').encode('ascii')
