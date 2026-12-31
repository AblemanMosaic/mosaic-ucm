"""Explicit structural counterexamples to changed-origin count as a cost feature."""
from .core import SCHEMA, validate
HELPER_SOURCE='''unsigned char review_mask(unsigned char a, unsigned char b) {
    unsigned char x = a & 1;
    unsigned char y = b & 1;
    return (unsigned char)(x & y);
}
'''
# Direct textual fixture for the Python-only demo; actual court compiles C.
HELPER_IR='''define dso_local zeroext i8 @review_mask(i8 noundef zeroext %a, i8 noundef zeroext %b) {
entry:
  %x = and i8 %a, 1
  %y = and i8 %b, 1
  %r = and i8 %x, %y
  ret i8 %r
}
'''

def exposure_pair(n=96):
    out=[]
    for style,edges in [('chain',[(i,i+1) for i in range(n-2)]),('isolated',[(i,i+1) for i in range(0,n-3,2)])]:
        # Both add exactly one outgoing edge at the same origin n-2;
        # in chain all preceding vertices can reach that origin, while
        # in isolated it has no predecessor. Reverse patch removes it.
        base=[list(e) for e in edges];edit=sorted(base+[[n-2,n-1]])
        out.append(validate({'schema':SCHEMA,'id':'exposure-'+style,'domain':'system-dependencies','vertices':[f'v{i:03}' for i in range(n)],'revisions':[base,edit,base],'scope':'EXACT_DECLARED_FINITE_GRAPH'}))
    return out
