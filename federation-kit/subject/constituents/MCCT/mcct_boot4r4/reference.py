"""Independent hosted correspondence witness for the token-slot backend.

Consumes the hosted checked expression tree and independently reconstructed
source token coordinates. It never reads the native backend's emitted bytes,
its runtime template file, or its relocation/slot decisions. It deliberately
shares the historical direct x86 encoding primitives and runtime contract.
This is a byte-level witness, not a second independently trusted toolchain.
"""
from mcct_general3 import direct as d
from mcct_general2 import frontend as f
from mcct_boot4 import parser as scan
from mcct_boot4r2 import semantic as sem
from mosaic_mcct.hlir2.portable.application import executable


def stack_size(lim):
    # At most 16000 token slots per function (8 bytes each), aligned to 16;
    # 16 arguments, return address, saved frame pointer, and margin.
    return d.align(lim['call_depth'] * 128160 + 4096, 4096)


class SlotLowerer:
    def __init__(self, emitter, limits, layout, base):
        self.e, self.lim, self.layout, self.base = emitter, limits, layout, base

    def slot(self, node):
        index = node.index if hasattr(node, 'index') else node
        return -8 * (index - self.base + 1)

    def save(self, node):
        self.e.put(0, 5, self.slot(node))

    def load(self, node, register=0):
        self.e.get(register, 5, self.slot(node))

    def expr(self, node, ir, env):
        e = self.e
        op = ir['op']
        e.fuel()
        if op == 'const':
            e.const(0, ir['value']); return
        if op == 'var':
            self.load(env[ir['name']]); return
        a = node.children[1:] if node.children is not None else []
        def ev(n, value, scope=env): self.expr(n, value, scope)
        if op == 'let':
            binder, value, body = a
            ev(value, ir['value']); self.save(binder)
            ev(body, ir['body'], {**env, ir['name']: binder}); return
        if op == 'if':
            no, end = e.fresh(), e.fresh()
            ev(a[0], ir['condition']); e.test(0); e.jcc(0x84, no)
            ev(a[1], ir['yes']); e.j(end); e.label(no)
            ev(a[2], ir['no']); e.label(end); return
        if op == 'require':
            ev(a[0], ir['condition']); e.test(0); e.stopif(0x84, 'REQUIRE')
            ev(a[1], ir['body']); return
        if op in ('and', 'or'):
            end = e.fresh(); ev(a[0], ir['args'][0]); e.test(0)
            e.jcc(0x84 if op == 'and' else 0x85, end)
            ev(a[1], ir['args'][1]); e.label(end); return
        if op == 'fold':
            idx, acc, count, initial, body = a
            ev(count, ir['count']); e.imm(7, 0, self.lim['loop_limit']); e.stopif(0x87, 'LOOP_LIMIT'); self.save(count)
            ev(initial, ir['initial']); self.save(acc); e.zero(0); self.save(idx)
            start, end = e.fresh(), e.fresh(); e.label(start)
            self.load(idx); self.load(count, 1); e.cmp(0, 1); e.jcc(0x83, end)
            ev(body, ir['body'], {**env, ir['index']: idx, ir['acc']: acc}); self.save(acc)
            self.load(idx); e.imm(0, 0, 1); self.save(idx); e.j(start); e.label(end); self.load(acc); return
        if op == 'while':
            acc, initial, condition, body = a
            ev(initial, ir['initial']); self.save(acc); e.zero(0); self.save(node)
            scope = {**env, ir['name']: acc}; start, end = e.fresh(), e.fresh(); e.label(start)
            ev(condition, ir['condition'], scope); e.test(0); e.jcc(0x84, end)
            self.load(node); e.imm(7, 0, self.lim['loop_limit']); e.stopif(0x83, 'LOOP_LIMIT')
            ev(body, ir['body'], scope); self.save(acc); self.load(node); e.imm(0, 0, 1); self.save(node)
            e.j(start); e.label(end); self.load(acc); return
        if op == 'field':
            ev(a[1], ir['args'][0]); e.const(1, ir['index']); e.call('rt:load'); return
        args = a[2:] if op == 'call' else a[1:] if op == 'record' else a
        d.need(len(args) == len(ir['args']), 'WITNESS_ARGUMENT_COORDINATES')
        for n, value in zip(args, ir['args']):
            ev(n, value); self.save(n)
        if op == 'call':
            for n in args: self.load(n); e.push(0)
            e.call(d.symbol(ir['module'], ir['function']))
            if args: e.imm(0, 4, 8 * len(args))
            return
        if op == 'record':
            e.const(0, len(args)); e.call('rt:alloc'); self.save(node)
            for i, n in enumerate(args):
                self.load(node); e.const(1, i); self.load(n, 2); e.call('rt:store')
            self.load(node); return
        for i, n in enumerate(args): self.load(n, i)
        if op in ('alloc', 'length', 'load', 'store'): e.call('rt:' + op); return
        if op == 'input_len': e.mov(0, 13); return
        if op == 'input_byte':
            e.cmp(0, 13); e.stopif(0x83, 'INPUT_BOUNDS'); e.add(0, 12); e.load8(0, 0, self.layout['input']); return
        if op == 'not': e.test(0); e.setcc(0x94); return
        if op in ('lt', 'eq'): e.cmp(0, 1); e.setcc(0x92 if op == 'lt' else 0x94); return
        if op in ('shl', 'lshr'):
            e.imm(7, 1, 64); e.stopif(0x83, 'SHIFT_RANGE'); e.raw(0x48, 0xd3, 0xe0 if op == 'shl' else 0xe8); return
        if op == 'mul': e.raw(0x48, 0x0f, 0xaf, 0xc1); return
        e.rr({'add': 1, 'sub': 0x29, 'band': 0x21, 'bor': 9, 'bxor': 0x31}[op], 0, 1)


def module_fragment(obj, lim, layout):
    raw = obj['source'].encode('ascii')
    tape = bytes.fromhex(scan.reference(raw)['output_hex'])
    tokens = list(scan.TOKEN.iter_unpack(tape[8:]))
    tree = sem.tree(raw, tape)
    e = d.E('slot:' + obj['module']); frames = {}
    # The native wire orders local definitions by source occurrence, not by name.
    for node in tree.children[5:]:
        _, name, ps, _, body = node.children
        fn = obj['functions'][name.atom]; sym = d.symbol(obj['module'], name.atom)
        end = tokens[node.index - 1][3]
        frame = d.align((end - node.index + 1) * 8, 16)
        e.label(sym); e.imm(7, 15, lim['call_depth']); e.stopif(0x83, 'CALL_DEPTH'); e.imm(0, 15, 1)
        e.push(5); e.mov(5, 4); e.imm(5, 4, frame)
        lower = SlotLowerer(e, lim, layout, node.index); env = {}
        for i, (p, (n, t)) in enumerate(zip(ps.children[1:], fn['params'])):
            binder = p.children[0]; env[n] = binder
            e.get(0, 5, 16 + 8 * (len(fn['params']) - i - 1)); lower.save(binder)
        lower.expr(body.children[1], fn['body'], env)
        e.imm(5, 15, 1); e.mov(4, 5); e.pop(5); e.raw(0xc3); frames[sym] = frame
    return d.fragment(e, 'slot-' + obj['module'], frames)


def build(image):
    image = f.validate_image(image); lim = image['config']['limits']; layout = d.layout(lim)
    fragments = [d.runtime_fragment(image, layout, stack_size(lim))]
    fragments += [module_fragment(o, lim, layout) for o in image['objects']]
    code, regions, relocs = d.link_fragments(fragments)
    return executable(code), {'stack_bytes': stack_size(lim), 'regions': regions, 'relocations': relocs, 'layout': layout}
