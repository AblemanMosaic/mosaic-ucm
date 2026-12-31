"""Synthetic, explicitly authored evaluation problems. No external factual claims."""
from .reasoning import PROFILE, validate

def make(id,atoms,facts,rules,queries,budget=256):
    return validate({'schema':PROFILE,'id':id,'atoms':sorted(atoms),'facts':sorted(facts),'rules':sorted([{'id':r,'if':sorted(a),'then':b} for r,a,b in rules],key=lambda r:r['id']),'queries':sorted(queries),'max_scans':budget,'scope':'DECLARED_SIGNED_HORN_ONLY'})


def fixtures():
    cases=[]
    # Domain labels change but semantics are the explicit signed Horn clauses.
    domains=[('compiler',['pure','bounded','verified','eligible','changed','approved']),
             ('system',['permit','material','ready','start','delay','authorize']),
             ('agent',['source','relevant','corroborated','claim','contradiction','release']),
             ('optimization',['match','preserves','measured','prefer','stale','admitted'])]
    for d,(a,b,c,g,x,y) in domains:
        def add(s,f,r,q=None,budget=256):cases.append(make(d+'_'+s,[a,b,c,g,x,y],f,r,q or [g],budget))
        add('conjunctive',[a,b],[('r1',[a,b],c),('r2',[c],g)],[g,y])
        add('missing',[a],[('r1',[a,b],c),('r2',[c],g)],[g,b])
        add('explicit_negative',[x],[('r1',[x],'!'+g),('r2',[a,b],g)],[g])
        add('conflict',[a,b,x],[('r1',[a,b],g),('r2',[x],'!'+g),('r3',[g,'!'+g],c)],[g,c,y])
        add('cycle',[],[('r1',[a],b),('r2',[b],a),('r3',[b],g),('r4',[g],g)],[a,g])
        add('negative_premise',['!'+x,a],[('r1',['!'+x,a],g),('r2',[g],c),('r3',[x],'!'+g)],[g,x])
        add('reverse_chain',[a],[('r1',[c],g),('r2',[b],c),('r3',[a],b)],[g],4)
        add('unconditional',[],[('r1',[],b),('r2',[b],g),('r3',[g],g)],[g,y])
    cases.append(make('empty_rules',['p','q'],['!p'],[],['p','q'],1))
    cases.append(make('both_given',['p','q'],['p','!p'],[],['p','q'],1))
    cases.append(make('budget_boundary',['a','b'],['a'],[('r1',['a'],'b')],['b'],1))
    cases.append(make('budget_exact',['a','b'],['a'],[('r1',['a'],'b')],['b'],2))
    return cases
