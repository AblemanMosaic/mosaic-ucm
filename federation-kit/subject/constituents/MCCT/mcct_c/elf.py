"""Independent bounded little-endian ELF ET_REL symbol-to-region byte witness.
Not a general ELF loader, relocation applicator, ISA decoder, or semantic proof.
"""
from __future__ import annotations
import hashlib,struct
from mcct_common import Refused,sha,BOUNDARY

def inspect(path, expected):
    raw=path.read_bytes()
    def need(c,r):
        if not c:raise Refused('ELF_'+r)
    need(len(raw)>=52 and raw[:4]==b'\x7fELF' and raw[5:7]==b'\x01\x01' and raw[4] in (1,2),'FORMAT')
    is64=raw[4]==2
    hfmt='<HHIQQQIHHHHHH' if is64 else '<HHIIIIIHHHHHH'
    h=struct.unpack_from(hfmt,raw,16);typ,machine,version,entry,phoff,shoff,flags,ehsize,phentsize,phnum,shentsize,shnum,shstrndx=h
    need(typ==1 and version==1 and 0<shnum<=4096 and shstrndx<shnum,'ET_REL_PROFILE')
    sfmt='<IIQQQQIIQQ' if is64 else '<IIIIIIIIII';need(shentsize==struct.calcsize(sfmt) and shoff+shnum*shentsize<=len(raw),'SECTIONS')
    sections=[struct.unpack_from(sfmt,raw,shoff+i*shentsize) for i in range(shnum)]
    def data(i):
        need(0<=i<shnum,'SECTION_INDEX');n,t,f,a,o,s,l,inf,al,es=sections[i];need(t!=8 and o+s<=len(raw),'SECTION_BOUNDS');return raw[o:o+s]
    def string(buf,o):
        need(0<=o<len(buf),'STRING_OFFSET');end=buf.find(b'\0',o);need(end>=0,'STRING_END');return buf[o:end].decode('ascii',errors='strict')
    names=data(shstrndx);tab=[i for i,s in enumerate(sections) if s[1]==2];need(len(tab)==1,'SYMTAB');si=tab[0];sym=sections[si];strings=data(sym[6]);syms=data(si);fmt='<IBBHQQ' if is64 else '<IIIBBH';sz=struct.calcsize(fmt);need(sym[9]==sz and len(syms)%sz==0,'SYMBOL_SIZE');found={}
    for pos in range(0,len(syms),sz):
        x=struct.unpack_from(fmt,syms,pos)
        if is64:no,info,other,idx,value,size=x
        else:no,value,size,info,other,idx=x
        if info&15!=2 or idx==0:continue
        name=string(strings,no)
        if name not in expected:continue
        need(name not in found and 0<idx<shnum and size>0,'FUNCTION_REGION')
        s=sections[idx];need(s[2]&4 and value+size<=s[5],'EXEC_SECTION_BOUNDS');section_bytes=data(idx);region=section_bytes[value:value+size]
        rd=[{'section_index':j,'name':string(names,t[0]),'sha256':hashlib.sha256(data(j)).hexdigest(),'bytes':len(data(j))} for j,t in enumerate(sections) if t[1] in (4,9) and t[7]==idx]
        ext=expected[name];need(ext['size_bytes']==size and int(ext['value_hex'],16)==value and int(ext['section_index'])==idx,'READELF_CROSSCHECK')
        found[name]={'section_index':idx,'section':string(names,s[0]),'section_offset':value,'file_offset':s[4]+value,'size_bytes':size,'region_sha256':hashlib.sha256(region).hexdigest(),'section_sha256':hashlib.sha256(section_bytes).hexdigest(),'section_relocation_tables':rd,'relocation_state':'UNAPPLIED_ET_REL'}
    need(set(found)==set(expected),'FUNCTION_COVERAGE')
    return {'schema':'mosaic.mcct.c.elf-region-witness.v1','object_sha256':sha(path),'elf_class':64 if is64 else 32,'e_machine':machine,'e_flags':flags,'regions':found,'nonclaims':['NO_RELOCATION_APPLIED','NO_SEMANTIC_IDENTITY','NO_ISA_DECODING','NO_LINKED_OR_RUNTIME_REGION_CORRESPONDENCE'],**BOUNDARY}
