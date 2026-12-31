"""Minimal ELF32/64 little-endian ET_REL, no relocations, no external symbols.
ISA attributes describe the minimum required extension set; target selection is separately bound.
"""
import struct,re

def build(functions,xlen,m=False):
    assert xlen in (32,64) and functions
    p64=xlen==64;ehsize=64 if p64 else 52;shsize=64 if p64 else 40;ssize=24 if p64 else 16
    shnames=b'\0.text\0.symtab\0.strtab\0.shstrtab\0.riscv.attributes\0';strtab=bytearray(b'\0');text=bytearray();sym=bytearray(ssize);regions={}
    for name,code in functions:
        if not re.fullmatch('[a-z][a-z0-9_]{0,95}',name) or name in regions or not code or len(code)%4:raise ValueError('FUNCTION_SHAPE')
        no=len(strtab);strtab.extend(name.encode()+b'\0');offset=len(text);text.extend(code);regions[name]=(offset,len(code));sym.extend(struct.pack('<IBBHQQ',no,0x12,0,1,offset,len(code)) if p64 else struct.pack('<IIIBBH',no,offset,len(code),0x12,0,1))
    out=bytearray(ehsize);sections=[(0,0,0,0,0,0,0,0,0,0)]
    def sec(name,kind,flags,data,align,link=0,info=0,entsize=0):
        out.extend(b'\0'*(-len(out)%align));offset=len(out);out.extend(data);sections.append((shnames.index(name.encode()+b'\0'),kind,flags,0,offset,len(data),link,info,align,entsize))
    sec('.text',1,6,text,4);sec('.symtab',2,0,sym,8 if p64 else 4,3,1,ssize);sec('.strtab',3,0,strtab,1);sec('.shstrtab',3,0,shnames,1)
    # Format A vendor subsection, file tag 1, stack alignment tag 4, arch tag 5.
    arch=f'rv{xlen}i2p1'+('_m2p0' if m else '')
    attrs=bytes([4,16,5])+arch.encode()+b'\0';fileattrs=bytes([1])+struct.pack('<I',5+len(attrs))+attrs;vendor=b'riscv\0'+fileattrs
    sec('.riscv.attributes',0x70000003,0,b'A'+struct.pack('<I',4+len(vendor))+vendor,1)
    out.extend(b'\0'*(-len(out)%(8 if p64 else 4)));shoff=len(out)
    for s in sections:out.extend(struct.pack('<IIQQQQIIQQ' if p64 else '<IIIIIIIIII',*s))
    ident=b'\x7fELF'+bytes([2 if p64 else 1,1,1,0])+b'\0'*8
    out[:ehsize]=ident+struct.pack('<HHIQQQIHHHHHH' if p64 else '<HHIIIIIHHHHHH',1,243,1,0,0,shoff,0,ehsize,0,0,shsize,len(sections),4)
    return bytes(out),regions,bytes(text)
