"""Fixed policy admission and evidence; no self-amendment API, no physical effects."""
from fractions import Fraction as F
from .core import digest
from .precision import validate,field,intervals,binary64,sign_pair,Hold
def policy(): return {'version':'CRC-R1-C1','max_nodes':96,'max_coefficient_bits':12000,'max_precision':128,'strategies':['field','interval','binary64','physical'],'physical':'NOT_ESTABLISHED'}

def execute(doc,request):
    validate(doc)
    if not isinstance(request,dict) or set(request)!={'kind','strategy','bits','budget'}: raise ValueError('REQUEST_SCHEMA')
    kind,s,bits,budget=(request[k] for k in ('kind','strategy','bits','budget'))
    if kind not in ('exact','enclose','sign','diagnostic','physical') or s not in policy()['strategies'] or type(bits) is not int or type(budget) is not int or not 1<=bits<=budget<=128: raise ValueError('REQUEST_DOMAIN')
    def held(reason): return {'standing':'HELD','reason':reason}
    result=held('STRATEGY_NOT_AUTHORIZED_FOR_CLAIM')
    try:
        if s=='field' and kind in ('exact','sign'):
            pair=field(doc); result={'standing':'EXACT','pair':list(map(str,pair))}
            if kind=='sign': result['sign']=sign_pair(pair)
        elif s=='interval' and kind in ('enclose','sign'):
            p=bits
            while True:
                try:
                    v=intervals(doc,p); lo,hi=v[doc['root']]
                    ok=(hi-lo<=F(1,1<<bits)) if kind=='enclose' else (lo>0 or hi<0 or lo==hi==0)
                    if ok:
                        result={'standing':'ENCLOSURE','precision':p,'witness':{k:list(map(str,x)) for k,x in v.items()}}
                        if kind=='sign': result['sign']=1 if lo>0 else -1 if hi<0 else 0
                        break
                    result=held('PRECISION_BUDGET')
                except Hold as e:
                    if str(e)!='DENOMINATOR_UNRESOLVED': raise
                    result=held(str(e))
                if p==budget: break
                p=min(budget,2*p)
        elif s=='binary64' and kind=='diagnostic': result={'standing':'DIAGNOSTIC_ONLY','hex':binary64(doc).hex()}
        elif s=='physical' and kind=='physical': result=held('NO_PHYSICAL_EVIDENCE')
    except Hold as e: result=held(str(e))
    body={'policy':digest(policy()),'document':digest(doc),'request':request,'result':result}
    return dict(body,receipt=digest(body))
