#!/usr/bin/env python3
"""Screen the exact bounded receipt context with the actual Atlas contracts."""
import json,sys
from pathlib import Path
atlas,inputs,context,out=map(Path,sys.argv[1:]);sys.path.insert(0,str(atlas/'src'))
from core import Session,read,write
ctx=read(context)
with Session(inputs,full=False) as s,s.store('v4') as st:
    write(out,{'context':ctx,'legend_root':st.meta['root'],'screens':{k:s.screen(st,k,ctx) for k in ('O024','O039','O049')},'authority_effect':'NONE','standing':'CONTEXT_SCREEN_ONLY_OPEN_OBLIGATIONS'})
