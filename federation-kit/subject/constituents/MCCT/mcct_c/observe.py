"""ELF symbol observation; historical compilation campaign lives in history."""
import re
from mcct.model import Refused
def parse_symbols(text):
    # readelf -sW: only function records from the symbol table, with exact names.
    rows={};undefined=[]
    for line in text.splitlines():
        parts=line.split()
        if len(parts)<8 or not re.fullmatch(r'\d+:',parts[0]):continue
        if parts[6]=='UND' and parts[7]:undefined.append(parts[7])
        if parts[3]=='FUNC' and parts[6]!='UND' and parts[7].startswith('mcct_'):
            name=parts[7];row={'value_hex':parts[1],'size_bytes':int(parts[2]),'type':parts[3],'binding':parts[4],'visibility':parts[5],'section_index':parts[6]}
            if name in rows and rows[name]!=row:raise Refused('AMBIGUOUS_SYMBOL:'+name)
            rows[name]=row
    return rows,sorted(set(undefined))

