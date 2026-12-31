"""Native x86 Linux instruction-record encoder; closed stream envelope.
Input/output separated, no output until all records validate. Not a UGK grant.
"""
from mcct_common import digest
from ..hlir2.portable.application import Entry,executable
from ..hlir2.portable.lower import compile_portable
from .encoder import SOURCE,LIMIT,RECORD_BYTES

def build_app(source,kind):
    p=compile_portable(source.read_bytes(),'x86_64_sysv');ni=p['abi']['input_words'];no=p['abi']['output_words'];assert ni==5 and no in (1,7);maxin=LIMIT*RECORD_BYTES;outbase=(maxin+16)//16*16;frame=outbase+LIMIT*4*no
    e=Entry();e.imm(5,4,frame);e.mov(12,4);e.zero(13)
    e.label('read');e.zero(7);e.mov(6,12);e.add(6,13);e.const(2,maxin+1);e.sub(2,13);e.syscall(0);e.test(0);e.jcc(0x88,'iofail');e.jcc(0x84,'read_done');e.add(13,0);e.imm(7,13,maxin+1);e.jcc(0x84,'budget');e.j('read')
    e.label('read_done');e.zero(14);e.zero(15)
    e.label('record');e.cmp(14,13);e.jcc(0x84,'write_start');e.mov(0,13);e.sub(0,14);e.imm(7,0,RECORD_BYTES);e.jcc(0x82,'malformed')
    e.mov(7,12);e.add(7,14);e.const(6,5);e.addr(2,12,outbase);e.add(2,15);e.const(1,no);e.branch(b'\xe8','kernel');e.test(0);e.jcc(0x85,'invalid');e.imm(0,14,RECORD_BYTES);e.imm(0,15,4*no);e.j('record')
    e.label('write_start');e.zero(14)
    e.label('write');e.cmp(14,15);e.jcc(0x83,'success');e.const(7,1);e.addr(6,12,outbase);e.add(6,14);e.mov(2,15);e.sub(2,14);e.syscall(1);e.test(0);e.jcc(0x8e,'iofail');e.add(14,0);e.j('write')
    for label,status in [('success',0),('budget',2),('iofail',3),('invalid',4),('malformed',5)]:
        e.label(label);e.const(7,status);e.syscall(60);e.raw(0x0f,0x0b)
    e.label('kernel');e.b.extend(p['code']);code=e.finish();image=executable(code)
    return {'elf':image,'code':code,'receipt':{'schema':'mosaic.mcct.bootstrap.native-encoder.v1','source_sha256':digest(source.read_bytes()),'semantic_root':p['abi']['ir_root'],'kernel_sha256':digest(p['code']),'kernel_offset':e.labels['kernel'],'kernel_size':len(p['code']),'code_sha256':digest(code),'elf_sha256':digest(image),'kind':kind,'record_bytes':RECORD_BYTES,'output_words_per_record':no,'record_limit':LIMIT,'output':'RAW_RV64IM_WORDS_NOT_ADMITTED_EXECUTABLE','effect_profile':{'read_fd':0,'write_fd':1,'exit':True,'other_effects':'NOT_IMPLEMENTED'},'exit_codes':{'0':'OK','2':'INPUT_LIMIT','3':'IO_ERROR','4':'INVALID_RECORD','5':'TRUNCATED_RECORD'},'standing':'INFORMATION_ONLY','authority_effect':'NONE','live_ugk_grant':'HELD','external_tools_on_emission':False}}


def build_encoder_app():return build_app(SOURCE,'RV64_INSTRUCTION_ENCODER')
def build_chain_app():return build_app(SOURCE.with_name('chain_compiler.hlir'),'RV64_U32_CHAIN_COMPILER')
