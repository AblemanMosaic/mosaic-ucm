"""Independent solver execution through explicit libz3 C API. Not a proof-certificate checker."""
import ctypes as c,hashlib,re
from pathlib import Path
from mcct.model import validate,root,evaluate
OP={'add':'bvadd','sub':'bvsub','mul':'bvmul','and':'bvand','or':'bvor','xor':'bvxor','not':'bvnot','shl':'bvshl','lshr':'bvlshr','udiv':'bvudiv','urem':'bvurem'}
def bv(n,w):return f'(_ bv{n} {w})'
def query(a,b,timeout=2500):
    validate(a);validate(b);assert (a['width'],a['inputs'],a['effects'])==(b['width'],b['inputs'],b['effects'])
    w=a['width'];t=f'(_ BitVec {w})';names={n:f'i{i}' for i,n in enumerate(a['inputs'])};lines=['(set-logic QF_BV)',f'(set-option :timeout {timeout})','(set-option :produce-models true)']+[f'(declare-fun {v} () {t})' for v in names.values()]
    def enc(g,p):
        env={};reason=bv(0,2)
        for i,n in enumerate(g['nodes']):
            op=n['op'];v=f'{p}v{i}';args=[env[x] for x in n.get('args',[])];val=names[n['name']] if op=='input' else bv(n['value'],w) if op=='const' else '('+OP[op]+' '+' '.join(args)+')'
            lines.append(f'(define-fun {v} () {t} {val})');env[n['id']]=v
            if op in ('shl','lshr','udiv','urem'):
                cond=f'(bvult {args[1]} {bv(w,w)})' if op in ('shl','lshr') else f'(distinct {args[1]} {bv(0,w)})';r=f'{p}r{i}';code=1 if op in ('shl','lshr') else 2
                lines.append(f'(define-fun {r} () (_ BitVec 2) (ite (distinct {reason} {bv(0,2)}) {reason} (ite {cond} {bv(0,2)} {bv(code,2)})))');reason=r
        return env[g['output']],reason
    x,r=enc(a,'a');y,s=enc(b,'b');lines.extend([f'(assert (or (distinct {r} {s}) (and (= {r} {bv(0,2)}) (distinct {x} {y}))))','(check-sat)'])
    return '\n'.join(lines)+'\n',names
class Z3:
    def __init__(self,path):
        self.path=Path(path).resolve();self.z=c.CDLL(str(self.path));z=self.z
        for name,args,res in [('Z3_mk_config',[],c.c_void_p),('Z3_del_config',[c.c_void_p],None),('Z3_mk_context',[c.c_void_p],c.c_void_p),('Z3_del_context',[c.c_void_p],None),('Z3_eval_smtlib2_string',[c.c_void_p,c.c_char_p],c.c_char_p),('Z3_get_full_version',[],c.c_char_p)]:
            f=getattr(z,name);f.argtypes=args;f.restype=res
        self.identity={'version':z.Z3_get_full_version().decode(),'library_sha256':hashlib.sha256(self.path.read_bytes()).hexdigest(),'path':str(self.path),'interface':'Z3_eval_smtlib2_string'}
    def run(self,text):
        z=self.z;cfg=z.Z3_mk_config();ctx=z.Z3_mk_context(cfg);z.Z3_del_config(cfg)
        try:return z.Z3_eval_smtlib2_string(ctx,text.encode('ascii')).decode('ascii')
        finally:z.Z3_del_context(ctx)
    def verify(self,a,b):
        q,names=query(a,b);raw=self.run(q);status=raw.strip();r={'source_root':root(a),'candidate_root':root(b),'width':a['width'],'query_sha256':hashlib.sha256(q.encode()).hexdigest(),'solver':self.identity,'raw':raw,'status':'HELD','standing':'INFORMATION_ONLY','authority_effect':'NONE','nonclaims':['NO_PROOF_CERTIFICATE_CHECK','NO_TRANSLATION_QUALIFICATION','NO_COMPILER_PROOF','NO_ADMISSION']}
        if status=='unsat':r['status']='UNSAT_NO_DIVERGENCE_IN_ENCODED_DOMAIN'
        elif status=='sat':
            # Query again in fresh context with model values, check actual independent evaluators.
            raw2=self.run(q+('(get-value ('+' '.join(names.values())+'))\n' if names else ''));r['model_raw']=raw2
            pairs=re.findall(r'\(\s*(i\d+)\s+(#x[0-9a-fA-F]+|#b[01]+|\(_ bv\d+ \d+\))\s*\)',raw2)
            def val(s):return int(s[2:],16) if s.startswith('#x') else int(s[2:],2) if s.startswith('#b') else int(re.search(r'bv(\d+)',s)[1])
            d={k:val(v) for k,v in pairs};assert set(d)==set(names.values()),raw2
            inp={k:d[v] for k,v in names.items()};x=evaluate(a,inp);y=evaluate(b,inp);assert x!=y,(inp,x,y,raw2);r.update(status='SAT_COUNTEREXAMPLE_REPRODUCED',counterexample={'inputs':inp,'source':x,'candidate':y})
        return q,r
