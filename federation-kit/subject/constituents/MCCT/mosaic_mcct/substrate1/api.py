"""Typed receiver boundary. No execution or authority in the public pack/decode operations."""
from pathlib import Path
import struct,re
from mcct_common import ROOT,digest,need
NAMES=('sha256','ucl_native_i64')
STATUS={1:'NATIVE_PC_INVALID',2:'NATIVE_STEP_BOUND_EXHAUSTED',3:'NATIVE_STACK_UNDERFLOW',4:'NATIVE_STACK_BOUND_EXHAUSTED',5:'NATIVE_BOOL_REQUIRED',6:'NATIVE_I64_OVERFLOW',7:'NATIVE_TERMINAL_STACK_INVALID',8:'NATIVE_DIVISION_BY_ZERO'}

def source(name):
    need(name in NAMES,'SUBSTRATE_COMPONENT');return (ROOT/'fixtures/substrate1'/f'{name}.hlir').read_bytes()

def pack_projection(projection,expected_sha256):
    need(type(projection) is bytes and 0<len(projection)<=131072-32,'UCLN_PROJECTION_SIZE')
    need(type(expected_sha256) is str and re.fullmatch('[0-9a-f]{64}',expected_sha256) is not None,'UCLN_EXPECTED_DIGEST')
    need(digest(projection)==expected_sha256,'UCLN_EXPECTED_DIGEST_MISMATCH')
    return bytes.fromhex(expected_sha256)+projection

def decode_result(raw,expected_sha256,expected_result_i64=None):
    need(type(expected_sha256) is str and re.fullmatch('[0-9a-f]{64}',expected_sha256) is not None,'UCLN_EXPECTED_DIGEST')
    need(type(raw) is bytes and len(raw) in (1,49),'UCLN_RESULT_SHAPE')
    if len(raw)==1:
        need(raw[0] in STATUS,'UCLN_RESULT_STATUS');return {'status':'REFUSED','reason':STATUS[raw[0]],'authority_effect':'NONE'}
    need(raw[0]==0 and raw[17:].hex()==expected_sha256,'UCLN_RESULT_BINDING')
    value,steps=struct.unpack('<qQ',raw[1:17]);need(1<=steps<=1000000,'UCLN_RESULT_STEPS')
    if expected_result_i64 is not None:
        need(type(expected_result_i64) is int and -(1<<63)<=expected_result_i64<(1<<63),'UCLN_EXPECTED_RESULT_INVALID')
        need(value==expected_result_i64,'NATIVE_EXPECTED_RESULT_MISMATCH')
    return {'program_sha256':expected_sha256,'result_i64':value,'status':'PASS','steps':steps}
