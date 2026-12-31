"""Check the prefix comparison primitive (not the complete compiler or scanner)."""
def query(n):
    if type(n)!=int or not 1<=n<=48:raise ValueError('PREFIX_LENGTH')
    lines=['(set-logic QF_BV)','(set-option :timeout 2500)']
    for side in 'ab':
        for i in range(n):lines.append(f'(declare-fun {side}{i} () (_ BitVec 8))')
    def packed(side):
        v='(_ bv0 64)'
        for i in range(min(8,n)):v=f'(bvor {v} (bvshl ((_ zero_extend 56) {side}{i}) (_ bv{i*8} 64)))'
        return v
    def all_eq(start):return '(and true '+ ' '.join(f'(= a{i} b{i})' for i in range(start,n))+')' if start<n else 'true'
    lines.append(f'(assert (distinct {all_eq(0)} (and (= {packed("a")} {packed("b")}) {all_eq(8)})))')
    return '\n'.join(lines+['(check-sat)'])+'\n'

def immediate_query():
    return '''(set-logic QF_BV)
(set-option :timeout 2500)
(declare-fun v () (_ BitVec 64))
(assert (bvule v (_ bv4294967295 64)))
(assert (distinct v ((_ zero_extend 32) ((_ extract 31 0) v))))
(check-sat)
'''
