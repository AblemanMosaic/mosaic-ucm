"""Independent typed-tree projection from the stage-zero semantic frontend.
This is a local deterministic representation, not admitted MCIR or CEIR.
"""
import struct
from mcct_common import need
from ..selfhost.model import parse,sexpr
MAGIC=b'MCCSH2T1'
ROW=struct.Struct('<BHHBBHB')
TYPES={'u8':1,'u32':2,'u64':3,'bool':4}

def reference_trace(raw):
    p=parse(raw);ir=p['ir'];tree=sexpr(raw);rows=[None]
    def flatten(x):
        n=len(rows);r={'kind':1 if isinstance(x,list) else 2,'atom':b'' if isinstance(x,list) else x.encode('ascii'),'children':[],'next':0,'type':0,'binding':0,'ref':0};rows.append(r)
        if isinstance(x,list):
            for child in x:
                c=flatten(child)
                if r['children']:rows[r['children'][-1]]['next']=c
                r['children'].append(c)
        return n
    flatten(tree)
    regions={n:i+1 for i,n in enumerate(ir['region_order'])};fields={};functions={n:i+1 for i,n in enumerate(ir['function_order'])}
    for r in ir['region_order']:
        for f,t in ir['regions'][r]['fields']:fields[(r,f)]=len(fields)+1
    def text(n):return rows[n]['atom'].decode('ascii')
    def mark(n,t,b=0,ref=0):rows[n].update(type=TYPES[t],binding=b,ref=ref)
    def E(n,e,vars):
        op=e['op'];t=e['t'];cs=rows[n]['children'];args=e.get('args',[]);mark(n,t)
        if op=='lit':return
        if op=='var':mark(n,t,1,vars[e['v']]);return
        if op in ('len','cap'):mark(n,t,2,regions[e['region']]);return
        if op=='get':mark(n,t,3,fields[(e['region'],e['field'])]);actual=cs[3:]
        elif op=='call':mark(n,t,4,functions[e['function']]);actual=cs[2:]
        elif op=='cast':actual=cs[2:]
        else:actual=cs[1:]
        need(len(actual)==len(args),'TRACE_EXPR_SHAPE')
        for c,a in zip(actual,args):E(c,a,vars)
    def B(n,body,vars,env):
        cs=rows[n]['children'][1:];need(len(cs)==len(body),'TRACE_BLOCK_SHAPE')
        for q,s in zip(cs,body):
            a=rows[q]['children'];op=s['op']
            if op=='assign':mark(q,env[s['var']],1,vars[s['var']]);E(a[2],s['e'],vars)
            elif op=='put':mark(q,dict(ir['regions'][s['region']]['fields'])[s['field']],3,fields[(s['region'],s['field'])]);E(a[3],s['index'],vars);E(a[4],s['e'],vars)
            elif op=='if':E(a[1],s['e'],vars);B(a[2],s['yes'],vars,env);B(a[3],s['no'],vars,env)
            elif op=='while':E(a[2],s['e'],vars);B(a[3],s['body'],vars,env)
            elif op in ('return','require'):E(a[1],s['e'],vars)
            else:raise ValueError('TRACE_STMT')
    for n in rows[1]['children']:
        cs=rows[n]['children']
        if cs and text(cs[0])=='fn':
            f=ir['functions'][text(cs[1])];env=dict(f['params']+f['locals']);vs={v:i+1 for i,(v,t) in enumerate(f['params']+f['locals'])};B(cs[5],f['body'],vs,env)
    out=bytearray(MAGIC+struct.pack('<I',len(rows)-1))
    for r in rows[1:]:
        out.extend(ROW.pack(r['kind'],r['children'][0] if r['children'] else 0,r['next'],r['type'],r['binding'],r['ref'],len(r['atom'])));out.extend(r['atom'])
    return bytes(out)

def decode_trace(data):
    need(len(data)>=12 and data[:8]==MAGIC,'TRACE_HEADER');n,=struct.unpack_from('<I',data,8);need(0<n<24000,'TRACE_COUNT');at=12;rows=[]
    for i in range(1,n+1):
        need(at+ROW.size<=len(data),'TRACE_RECORD');k,c,s,t,b,r,z=ROW.unpack_from(data,at);at+=ROW.size;need(at+z<=len(data),'TRACE_ATOM');a=data[at:at+z];at+=z
        need(k in (1,2) and t in range(5) and b in range(5) and (b==0)==(r==0) and (c==0 or i<c<=n) and (s==0 or i<s<=n),'TRACE_FIELDS')
        need((k==1 and z==0) or (k==2 and c==0 and 0<z<=48),'TRACE_KIND');rows.append({'id':i,'kind':k,'child':c,'next':s,'type':t,'binding':b,'reference':r,'atom':a.decode('ascii')})
    need(at==len(data),'TRACE_TRAILING');need(rows[0]['kind']==1 and rows[0]['next']==0,'TRACE_ROOT');return rows
