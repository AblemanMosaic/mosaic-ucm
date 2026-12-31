#include "cgrk_graph.h"
#include <stdlib.h>
#include <string.h>

/* All allocations have fixed profile bounds; no pointer arithmetic on null. */
typedef struct {
    uint32_t nv,nt,del,types[CG2_MAX_VARS],has_edit,identity;
    uint64_t edit;
    size_t nr,na;
    cg2_edge *req,*add;
} rule;
struct cg2_context {
    uint32_t names,types,relations,nrules;
    uint64_t active,ceiling;
    size_t nf,ns;
    uint32_t fresh[CG2_MAX_NAMES];
    cg2_signature *sig;
    rule rules[CG2_MAX_RULES];
    cg2_node nodes[CG2_MAX_NODES+CG2_MAX_VARS];
    cg2_edge edges[2u*CG2_MAX_EDGES],removed[CG2_MAX_EDGES];
};
struct cg2_graph {
    const cg2_context *owner;
    size_t nn,ne;
    cg2_node *nodes;
    cg2_edge *edges;
    uint32_t *by,*rows;
    uint32_t offsets[CG2_MAX_TYPES+1u];
    uint64_t hash;
};
typedef struct {cg2_graph *g;uint64_t active;uint32_t parent,depth;cg2_action action;} state;
struct cg2_search {
    state *states;
    cg2_transition *edges;
    size_t edgecap;
    cg2_search_report report;
};
static int cmpu(uint32_t a,uint32_t b){return a<b?-1:a>b?1:0;}
static int cmpn(const void *a,const void *b){const cg2_node *x=a,*y=b;return cmpu(x->id,y->id);}
static int cmpe(const void *a,const void *b){const cg2_edge *x=a,*y=b;int c=cmpu(x->a,y->a);if(c)return c;c=cmpu(x->l,y->l);return c?c:cmpu(x->b,y->b);}
static int eqe(cg2_edge x,cg2_edge y){return cmpe(&x,&y)==0;}
static void *array(size_t n,size_t z){if(!n)return NULL;if(z>SIZE_MAX/n)return NULL;return malloc(n*z);}
static int signature(const cg2_context *c,uint32_t l,uint32_t a,uint32_t b){for(size_t i=0;i<c->ns;i++)if(c->sig[i].l==l&&c->sig[i].from==a&&c->sig[i].to==b)return 1;return 0;}
static uint32_t type_of(const cg2_graph *g,uint32_t id){size_t lo=0,hi=g->nn;while(lo<hi){size_t m=lo+(hi-lo)/2u;if(g->nodes[m].id<id)lo=m+1u;else hi=m;}return lo<g->nn&&g->nodes[lo].id==id?g->nodes[lo].type:CG2_NONE;}
static int edge_has(const cg2_edge *es,size_t lo,size_t hi,cg2_edge key){while(lo<hi){size_t m=lo+(hi-lo)/2u;int c=cmpe(&es[m],&key);if(c==0)return 1;if(c<0)lo=m+1u;else hi=m;}return 0;}
static int has(const cg2_graph *g,cg2_edge e,uint32_t mode){if(mode==0u)return edge_has(g->edges,0,g->ne,e);return edge_has(g->edges,g->rows[e.a],g->rows[e.a+1u],e);}
static uint64_t hashword(uint64_t h,uint32_t x){return (h^(uint64_t)x)*UINT64_C(1099511628211);/* deliberate unsigned modular hash, not custody */}
static int equal(const cg2_graph *a,const cg2_graph *b){if(a->hash!=b->hash||a->nn!=b->nn||a->ne!=b->ne)return 0;for(size_t i=0;i<a->nn;i++)if(a->nodes[i].id!=b->nodes[i].id||a->nodes[i].type!=b->nodes[i].type)return 0;for(size_t i=0;i<a->ne;i++)if(!eqe(a->edges[i],b->edges[i]))return 0;return 1;}
uint32_t cg2_version(void){return 1u;}
void cg2_context_free(cg2_context *c){if(c){for(uint32_t i=0;i<c->nrules;i++){free(c->rules[i].req);free(c->rules[i].add);}free(c->sig);free(c);}}
static cg2_status copy_edges(const cg2_context *c,const rule *r,const cg2_edge *es,size_t n,int rhs,cg2_edge **out){
    if(n>CG2_MAX_EDGES)return CG2_LIMIT;
    if(n&&!es)return CG2_INVALID;
    cg2_edge *p=array(n,sizeof *p);if(n&&!p)return CG2_OOM;
    uint32_t lim=rhs?r->nt:r->nv;
    for(size_t i=0;i<n;i++){
        cg2_edge e=es[i];
        if(e.a>=lim||e.b>=lim||e.l>=c->relations||!signature(c,e.l,r->types[e.a],r->types[e.b])||(rhs&&((r->del>>e.a&1u)||(r->del>>e.b&1u)))){free(p);return CG2_INVALID;}
        p[i]=e;
    }
    if(n)qsort(p,n,sizeof *p,cmpe);
    for(size_t i=1;i<n;i++)if(eqe(p[i-1u],p[i])){free(p);return CG2_INVALID;}
    *out=p;return CG2_OK;
}
cg2_status cg2_prepare(const cg2_spec *s,cg2_context **out){
    if(!s||!out)return CG2_INVALID;
    if(s->names>CG2_MAX_NAMES||s->types>CG2_MAX_TYPES||s->relations>CG2_MAX_TYPES||s->nrules>CG2_MAX_RULES||s->nfresh>CG2_MAX_NAMES||s->nsig>CG2_MAX_EDGES)return CG2_LIMIT;
    if((s->nfresh&&!s->fresh)||(s->nsig&&!s->sig)||(s->nrules&&!s->rules))return CG2_INVALID;
    uint64_t all=s->nrules==64u?UINT64_MAX:(UINT64_C(1)<<s->nrules)-1u;
    if((s->ceiling&~all)||(s->active&~s->ceiling))return CG2_INVALID;
    cg2_context *c=calloc(1,sizeof *c);if(!c)return CG2_OOM;
    c->names=s->names;c->types=s->types;c->relations=s->relations;c->nrules=(uint32_t)s->nrules;c->active=s->active;c->ceiling=s->ceiling;c->nf=s->nfresh;c->ns=s->nsig;
    cg2_status st=CG2_INVALID;
    for(size_t i=0;i<c->nf;i++){if(s->fresh[i]>=c->names)goto fail;for(size_t j=0;j<i;j++)if(s->fresh[i]==s->fresh[j])goto fail;c->fresh[i]=s->fresh[i];}
    c->sig=array(c->ns,sizeof *c->sig);if(c->ns&&!c->sig){st=CG2_OOM;goto fail;}
    for(size_t i=0;i<c->ns;i++){cg2_signature x=s->sig[i];if(x.l>=c->relations||x.from>=c->types||x.to>=c->types)goto fail;c->sig[i]=x;}
    for(uint32_t i=0;i<c->nrules;i++){
        const cg2_rule_spec *a=&s->rules[i];rule *r=&c->rules[i];st=CG2_INVALID;
        if(a->nv>a->nt||a->nt>CG2_MAX_VARS||(a->nt&&!a->types)||a->has_edit>1u||(a->edit&~all)||(!a->has_edit&&a->edit)||(a->delete_mask>>a->nv))goto fail;
        r->nv=a->nv;r->nt=a->nt;r->del=a->delete_mask;r->nr=a->nreq;r->na=a->nadd;r->has_edit=a->has_edit;r->edit=a->edit;
        for(uint32_t j=0;j<r->nt;j++){if(a->types[j]>=c->types)goto fail;r->types[j]=a->types[j];}
        st=copy_edges(c,r,a->req,r->nr,0,&r->req);if(st!=CG2_OK)goto fail;
        st=copy_edges(c,r,a->add,r->na,1,&r->add);if(st!=CG2_OK)goto fail;
        r->identity=(r->nv==r->nt&&!r->del&&r->nr==r->na)?1u:0u;
        for(size_t j=0;r->identity&&j<r->nr;j++)if(!eqe(r->req[j],r->add[j]))r->identity=0u;
    }
    *out=c;return CG2_OK;
fail:cg2_context_free(c);return st;
}
void cg2_graph_free(cg2_graph *g){if(g){free(g->nodes);free(g->edges);free(g->by);free(g->rows);free(g);}}
cg2_status cg2_graph_make(const cg2_context *c,const cg2_node *ns,size_t nn,const cg2_edge *es,size_t ne,cg2_graph **out){
    if(!c||!out||(nn&&!ns)||(ne&&!es))return CG2_INVALID;
    if(nn>CG2_MAX_NODES||ne>CG2_MAX_EDGES)return CG2_LIMIT;
    cg2_graph *g=calloc(1,sizeof *g);if(!g)return CG2_OOM;
    g->owner=c;g->nn=nn;g->ne=ne;g->nodes=array(nn,sizeof *ns);g->edges=array(ne,sizeof *es);g->by=array(nn,sizeof *g->by);g->rows=array((size_t)c->names+1u,sizeof *g->rows);
    cg2_status st=CG2_OOM;if((nn&&(!g->nodes||!g->by))||(ne&&!g->edges)||!g->rows)goto fail;
    st=CG2_INVALID;g->hash=UINT64_C(14695981039346656037);
    for(size_t i=0;i<nn;i++){
        if(ns[i].id>=c->names||ns[i].type>=c->types||(i&&ns[i-1u].id>=ns[i].id))goto fail;
        g->nodes[i]=ns[i];g->offsets[ns[i].type+1u]++;g->hash=hashword(hashword(g->hash,ns[i].id),ns[i].type);
    }
    for(uint32_t i=1;i<=c->types;i++)g->offsets[i]+=g->offsets[i-1u];
    uint32_t cur[CG2_MAX_TYPES];for(uint32_t i=0;i<c->types;i++)cur[i]=g->offsets[i];
    for(size_t i=0;i<nn;i++)g->by[cur[ns[i].type]++]=ns[i].id;
    g->hash=hashword(g->hash,(uint32_t)nn);
    for(size_t i=0;i<ne;i++){
        cg2_edge e=es[i];if(e.a>=c->names||e.b>=c->names||e.l>=c->relations||(i&&cmpe(&es[i-1u],&e)>=0))goto fail;
        if(!signature(c,e.l,type_of(g,e.a),type_of(g,e.b)))goto fail;
        g->edges[i]=e;g->hash=hashword(hashword(hashword(g->hash,e.a),e.l),e.b);
    }
    size_t k=0;for(uint32_t i=0;i<=c->names;i++){while(k<ne&&es[k].a<i)k++;g->rows[i]=(uint32_t)k;}
    *out=g;return CG2_OK;
fail:cg2_graph_free(g);return st;
}
cg2_status cg2_graph_view(const cg2_graph *g,const cg2_node **n,size_t *nn,const cg2_edge **e,size_t *ne){if(!g||!n||!nn||!e||!ne)return CG2_INVALID;*n=g->nodes;*nn=g->nn;*e=g->edges;*ne=g->ne;return CG2_OK;}
/* Prefix DFS. Charge every candidate including occupied and failed matches.
 * Prepared type roster and CSR avoid repeated graph parsing. */
typedef cg2_status (*visit_fn)(void *,const cg2_action *);
typedef struct {const cg2_graph *g;const rule *r;uint32_t mode,limit,*used;cg2_action a;visit_fn visit;void *arg;} match_ctx;
static cg2_status dfs(match_ctx *m,uint32_t i){
    if(i==m->r->nv)return m->visit(m->arg,&m->a);
    uint32_t t=m->r->types[i];
    for(uint32_t j=m->g->offsets[t];j<m->g->offsets[t+1u];j++){
        if(*m->used==m->limit)return CG2_BUDGET;
        ++*m->used;uint32_t n=m->g->by[j];int ok=1;
        for(uint32_t k=0;k<i;k++)if(m->a.ids[k]==n){ok=0;break;}
        if(!ok)continue;
        m->a.ids[i]=n;
        for(size_t k=0;k<m->r->nr;k++){
            cg2_edge e=m->r->req[k];
            /* Previous levels already checked edges not incident to this level. */
            if(e.a<=i&&e.b<=i&&(e.a==i||e.b==i)&&!has(m->g,(cg2_edge){m->a.ids[e.a],e.l,m->a.ids[e.b]},m->mode)){ok=0;break;}
        }
        if(ok){cg2_status s=dfs(m,i+1u);if(s!=CG2_OK)return s;}
    }
    return CG2_OK;
}
static cg2_status matches(const cg2_context *c,const cg2_graph *g,uint32_t r,uint32_t limit,uint32_t mode,uint32_t *used,visit_fn v,void *arg){match_ctx m={0};m.g=g;m.r=&c->rules[r];m.mode=mode;m.limit=limit;m.used=used;m.a.rule=r;m.a.nv=m.r->nv;m.visit=v;m.arg=arg;return dfs(&m,0);}
typedef struct {cg2_action *out;size_t cap,n;} match_out;
static cg2_status emit_match(void *arg,const cg2_action *a){match_out *o=arg;if(o->n==o->cap)return CG2_LIMIT;o->out[o->n++]=*a;return CG2_OK;}
cg2_status cg2_match(const cg2_context *c,const cg2_graph *g,uint32_t r,uint32_t limit,uint32_t mode,cg2_action *out,size_t cap,cg2_match_report *report){
    if(!c||!g||g->owner!=c||r>=c->nrules||mode>1u||!report||(cap&&!out))return CG2_INVALID;
    if(limit>CG2_MAX_WORK||cap>CG2_MAX_WORK+1u)return CG2_LIMIT;
    match_out o={out,cap,0};uint32_t used=0;cg2_status st=matches(c,g,r,limit,mode,&used,emit_match,&o);
    if(st!=CG2_OK&&st!=CG2_BUDGET)return st;
    *report=(cg2_match_report){used,limit,st==CG2_OK?1u:0u,(uint32_t)o.n};return CG2_OK;
}
cg2_status cg2_rewrite(cg2_context *c,const cg2_graph *g,const cg2_action *a,cg2_graph **out,uint32_t *fresh,size_t cap){
    if(!c||!g||g->owner!=c||!a||!out||a->rule>=c->nrules)return CG2_INVALID;
    const rule *r=&c->rules[a->rule];if(a->nv!=r->nv)return CG2_MATCH_DOMAIN;
    if(cap<(size_t)(r->nt-r->nv)||((r->nt>r->nv)&&!fresh))return CG2_LIMIT;
    uint32_t ids[CG2_MAX_VARS]={0};uint8_t deleted[CG2_MAX_NAMES]={0},occupied[CG2_MAX_NAMES]={0};
    for(uint32_t i=0;i<r->nv;i++){for(uint32_t j=0;j<i;j++)if(a->ids[i]==a->ids[j])return CG2_MATCH_DOMAIN;}
    for(uint32_t i=0;i<r->nv;i++){uint32_t x=a->ids[i];if(x>=c->names||type_of(g,x)!=r->types[i])return CG2_MATCH_TYPE;ids[i]=x;if(r->del>>i&1u)deleted[x]=1;}
    for(size_t i=0;i<r->nr;i++){cg2_edge e=r->req[i];e.a=ids[e.a];e.b=ids[e.b];if(!has(g,e,1u))return CG2_MATCH_EDGE;c->removed[i]=e;}
    if(r->nr)qsort(c->removed,r->nr,sizeof *c->removed,cmpe);
    size_t ne=0,nn=0;
    for(size_t i=0;i<g->ne;i++){cg2_edge e=g->edges[i];if(edge_has(c->removed,0,r->nr,e))continue;if(deleted[e.a]||deleted[e.b])return CG2_DELETE_DANGLING;c->edges[ne++]=e;}
    for(size_t i=0;i<g->nn;i++){cg2_node n=g->nodes[i];occupied[n.id]=1;if(!deleted[n.id])c->nodes[nn++]=n;}
    size_t f=0;
    for(uint32_t i=r->nv;i<r->nt;i++){while(f<c->nf&&occupied[c->fresh[f]])f++;if(f==c->nf)return CG2_LIMIT;uint32_t id=c->fresh[f++];occupied[id]=1;ids[i]=id;c->nodes[nn++]=(cg2_node){id,r->types[i]};}
    for(size_t i=0;i<r->na;i++){cg2_edge e=r->add[i];c->edges[ne++]=(cg2_edge){ids[e.a],e.l,ids[e.b]};}
    if(nn)qsort(c->nodes,nn,sizeof *c->nodes,cmpn);
    if(ne)qsort(c->edges,ne,sizeof *c->edges,cmpe);
    size_t unique=0;for(size_t i=0;i<ne;i++)if(!unique||!eqe(c->edges[i],c->edges[unique-1u]))c->edges[unique++]=c->edges[i];
    cg2_graph *candidate=NULL;cg2_status s=cg2_graph_make(c,c->nodes,nn,c->edges,unique,&candidate);if(s!=CG2_OK)return s;
    for(uint32_t i=r->nv;i<r->nt;i++)fresh[i-r->nv]=ids[i];
    *out=candidate;return CG2_OK;
}
cg2_status cg2_step(cg2_context *c,const cg2_graph *g,uint64_t active,const cg2_action *a,cg2_graph **out,uint64_t *next,uint32_t *fresh,size_t cap){
    if(!c||!g||g->owner!=c||!a||!out||!next||a->rule>=c->nrules||(active&~c->ceiling))return CG2_INVALID;
    if(!(active&(UINT64_C(1)<<a->rule)))return CG2_INACTIVE_RULE;
    const rule *r=&c->rules[a->rule];if(cap<(size_t)(r->nt-r->nv)||((r->nt>r->nv)&&!fresh))return CG2_LIMIT;
    cg2_graph *candidate_graph=NULL;uint32_t f[CG2_MAX_VARS];cg2_status st=cg2_rewrite(c,g,a,&candidate_graph,f,CG2_MAX_VARS);if(st!=CG2_OK)return st;
    uint64_t target=r->has_edit?r->edit:active;
    if(target&~c->ceiling){cg2_graph_free(candidate_graph);return CG2_EDIT_EXCEEDS_CEILING;}
    for(uint32_t i=0;i<r->nt-r->nv;i++)fresh[i]=f[i];
    *out=candidate_graph;*next=target;return CG2_OK;
}
static uint64_t payload(const cg2_graph *g){return (uint64_t)sizeof *g+(uint64_t)g->nn*(sizeof(cg2_node)+sizeof(uint32_t))+(uint64_t)g->ne*sizeof(cg2_edge)+((uint64_t)g->owner->names+1u)*sizeof(uint32_t);}
void cg2_search_free(cg2_search *s){if(s){for(uint32_t i=0;i<s->report.nstates;i++){cg2_graph *g=s->states[i].g;if(g){for(uint32_t j=i+1u;j<s->report.nstates;j++)if(s->states[j].g==g)s->states[j].g=NULL;cg2_graph_free(g);s->states[i].g=NULL;}}free(s->states);free(s->edges);free(s);}}
static cg2_status append(cg2_search *s,cg2_transition e){size_t n=s->report.nedges;if(n>=CG2_MAX_WORK+CG2_MAX_STATES)return CG2_LIMIT;if(n==s->edgecap){size_t cap=s->edgecap?2u*s->edgecap:64u;if(cap>CG2_MAX_WORK+CG2_MAX_STATES)cap=CG2_MAX_WORK+CG2_MAX_STATES;cg2_transition *p=realloc(s->edges,cap*sizeof *p);if(!p)return CG2_OOM;s->edges=p;s->edgecap=cap;}s->edges[n]=e;s->report.nedges++;return CG2_OK;}
typedef struct {cg2_context *c;cg2_search *s;uint32_t i,lim,mode;} search_visit;
static cg2_status candidate(void *arg,const cg2_action *a){
    search_visit *v=arg;cg2_search *s=v->s;state *p=&s->states[v->i];cg2_graph *g=NULL;uint32_t fresh[CG2_MAX_VARS];
    uint64_t active=0;int borrowed=0;const rule *r=&v->c->rules[a->rule];cg2_status st=CG2_OK;
    if(v->mode==2u&&r->identity){
        /* DFS supplied a complete injective typed match. The rewrite is exactly
         * (E \ required) union required, with unchanged vertices. */
        active=r->has_edit?r->edit:p->active;
        if(active&~v->c->ceiling)st=CG2_EDIT_EXCEEDS_CEILING;
        else{g=p->g;borrowed=1;s->report.identity_shortcuts++;}
    }else st=cg2_step(v->c,p->g,p->active,a,&g,&active,fresh,CG2_MAX_VARS);
    if(st==CG2_DELETE_DANGLING||st==CG2_EDIT_EXCEEDS_CEILING){s->report.holds[st]++;return CG2_OK;}if(st!=CG2_OK)return st;
    uint32_t j=0,share=CG2_NONE;
    for(;j<s->report.nstates;j++)if(equal(s->states[j].g,g)){if(share==CG2_NONE)share=j;if(s->states[j].active==active)break;}
    if(j==s->report.nstates){
        if(j==v->lim){s->report.cutoffs|=4u;if(!borrowed)cg2_graph_free(g);return CG2_OK;}
        if(share!=CG2_NONE){if(!borrowed)cg2_graph_free(g);g=s->states[share].g;}else s->report.graph_payload_bytes+=payload(g);
        s->states[j]=(state){g,active,v->i,p->depth+1u,*a};s->report.nstates++;
    }else if(!borrowed)cg2_graph_free(g);
    return append(s,(cg2_transition){v->i,j,*a});
}
cg2_status cg2_search_run(cg2_context *c,const cg2_graph *g,uint32_t goal,uint32_t steps,uint32_t states,uint32_t work,uint32_t mode,uint32_t early,cg2_search **out){
    if(!c||!g||g->owner!=c||!out||goal>=c->types||!states||mode>2u||early>1u)return CG2_INVALID;
    if(states>CG2_MAX_STATES||steps>512u||work>CG2_MAX_WORK)return CG2_LIMIT;
    cg2_search *s=calloc(1,sizeof *s);if(!s)return CG2_OOM;
    s->states=array(states,sizeof *s->states);if(!s->states){cg2_search_free(s);return CG2_OOM;}
    cg2_graph *start=NULL;cg2_status st=cg2_graph_make(c,g->nodes,g->nn,g->edges,g->ne,&start);if(st!=CG2_OK){cg2_search_free(s);return st;}
    s->states[0]=(state){start,c->active,CG2_NONE,0,{0}};s->report.nstates=1;s->report.goal=CG2_NONE;s->report.graph_payload_bytes=payload(start);
    for(uint32_t i=0;i<s->report.nstates;i++){
        state *p=&s->states[i];
        if(s->report.goal==CG2_NONE&&p->g->offsets[goal]<p->g->offsets[goal+1u]){s->report.goal=i;if(early){s->report.cutoffs|=8u;break;}}
        if(p->depth>=steps){s->report.cutoffs|=2u;continue;}
        search_visit v={c,s,i,states,mode};
        for(uint32_t r=0;r<c->nrules;r++)if(p->active&(UINT64_C(1)<<r)){
            if(s->report.work==work){s->report.cutoffs|=1u;goto done;}
            s->report.work++;st=matches(c,p->g,r,work,mode,&s->report.work,candidate,&v);
            if(st==CG2_BUDGET){s->report.cutoffs|=1u;goto done;}if(st!=CG2_OK){cg2_search_free(s);return st;}
        }
    }
done:*out=s;return CG2_OK;
}
cg2_status cg2_search_info(const cg2_search *s,cg2_search_report *r){if(!s||!r)return CG2_INVALID;*r=s->report;return CG2_OK;}
cg2_status cg2_search_state(const cg2_search *s,uint32_t i,const cg2_graph **g,uint64_t *active,uint32_t *parent,cg2_action *a){if(!s||i>=s->report.nstates||!g||!active||!parent||!a)return CG2_INVALID;const state *p=&s->states[i];*g=p->g;*active=p->active;*parent=p->parent;*a=p->action;return CG2_OK;}
cg2_status cg2_search_edges(const cg2_search *s,const cg2_transition **e,size_t *n){if(!s||!e||!n)return CG2_INVALID;*e=s->edges;*n=s->report.nedges;return CG2_OK;}
