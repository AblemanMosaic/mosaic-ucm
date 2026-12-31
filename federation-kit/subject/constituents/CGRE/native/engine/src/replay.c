#include "replay.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static int has_edge(J *edges,J *edge){for(size_t i=0;i<len(edges);i++)if(eq(at(edges,i),edge))return 1;return 0;}
static J *inst(J *e,J *mapping){J *out=ary();add(out,ref(get(mapping,s(at(e,0)))));add(out,ref(at(e,1)));add(out,ref(get(mapping,s(at(e,2)))));return out;}
static int edge_cmp(const void *a,const void *b){J *x=*(J *const *)a,*y=*(J *const *)b;for(size_t j=0;j<3;j++){int c=strcmp(s(at(x,j)),s(at(y,j)));if(c)return c;}return 0;}
const char *raw_rewrite(J *graph,J *rule,J *match,J **candidate,J **fresh){
    J *lhs=get(rule,"lhs"),*rhs=get(rule,"rhs"),*ln=get(lhs,"nodes"),*rn=get(rhs,"nodes"),*ns=get(graph,"nodes"),*es=get(graph,"edges");
    size_t nl,nr;char **lk=keys(ln,&nl),**rk=keys(rn,&nr);
    const char *reason="OK";J *mapping=NULL,*nodes=NULL,*removed=NULL,*deleted=NULL,*edges=NULL,*f=NULL;
    if(len(match)!=nl){reason="MATCH_DOMAIN";goto done;}
    for(size_t i=0;i<nl;i++){J *v=opt(match,lk[i]);if(!v){reason="MATCH_DOMAIN";goto done;}for(size_t j=0;j<i;j++)if(eq(v,get(match,lk[j]))){reason="MATCH_DOMAIN";goto done;}}
    for(size_t i=0;i<nl;i++){J *t=opt(ns,s(get(match,lk[i])));if(!t||!eq(t,get(ln,lk[i]))){reason="MATCH_TYPE";goto done;}}
    mapping=copy(match);nodes=copy(ns);removed=ary();deleted=obj();edges=ary();f=obj();
    for(size_t i=0;i<len(get(lhs,"edges"));i++){J *e=inst(at(get(lhs,"edges"),i),mapping);if(!has_edge(es,e)){json_object_put(e);reason="MATCH_EDGE";goto done;}add(removed,e);}
    for(size_t i=0;i<nl;i++)if(!opt(rn,lk[i]))set(deleted,s(get(mapping,lk[i])),num(1));
    for(size_t i=0;i<len(es);i++){J *e=at(es,i);if(has_edge(removed,e))continue;if(opt(deleted,s(at(e,0)))||opt(deleted,s(at(e,2)))){reason="DELETE_DANGLING";goto done;}add(edges,ref(e));}
    size_t serial=0;
    for(size_t i=0;i<nr;i++)if(!opt(ln,rk[i])){char name[32];do{need(serial<=1024,"FRESH_PROFILE_LIMIT");(void)snprintf(name,sizeof name,"n%zu",serial++);}while(opt(nodes,name));set(nodes,name,ref(get(rn,rk[i])));set(mapping,rk[i],str(name));set(f,rk[i],str(name));}
    for(size_t i=0;i<nl;i++)if(!opt(rn,lk[i]))json_object_object_del(nodes,s(get(mapping,lk[i])));
    for(size_t i=0;i<len(get(rhs,"edges"));i++){J *e=inst(at(get(rhs,"edges"),i),mapping);if(!has_edge(edges,e))add(edges,e);else json_object_put(e);}
    size_t ne=len(edges);need(ne<=8192,"REPLAY_EDGE_LIMIT");J **sorted=calloc(ne?ne:1,sizeof *sorted);need(sorted!=NULL,"ALLOC");for(size_t i=0;i<ne;i++)sorted[i]=at(edges,i);qsort(sorted,ne,sizeof *sorted,edge_cmp);J *out=obj(),*sorted_edges=ary();for(size_t i=0;i<ne;i++)add(sorted_edges,ref(sorted[i]));free(sorted);set(out,"nodes",nodes);nodes=NULL;set(out,"edges",sorted_edges);*candidate=out;*fresh=f;f=NULL;
 done:free_keys(lk);free_keys(rk);json_object_put(mapping);json_object_put(nodes);json_object_put(removed);json_object_put(deleted);json_object_put(edges);json_object_put(f);return reason;
}
