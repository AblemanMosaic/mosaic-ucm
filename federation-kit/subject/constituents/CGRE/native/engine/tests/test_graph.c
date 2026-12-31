#include "cgrk_graph.h"
#include <stdio.h>
#define CHECK(x) do{if(!(x)){fprintf(stderr,"line %d\n",__LINE__);return 1;}}while(0)
int main(void){
    uint32_t t[]={0,0,1},fresh[]={2,0,1,3};cg2_signature sig={0,0,0};cg2_edge e={0,0,1};
    cg2_rule_spec rules[]={{2,3,3,t,1,0,&e,NULL,0,0}};
    cg2_spec spec={4,2,1,4,1,1,fresh,&sig,rules,1,1};
    cg2_node ns[]={{0,0},{1,0}};cg2_context *c=NULL;cg2_graph *g=NULL,*o=NULL;cg2_search *s=NULL;
    CHECK(cg2_prepare(&spec,&c)==CG2_OK);CHECK(cg2_graph_make(c,ns,2,&e,1,&g)==CG2_OK);
    cg2_action a[5];cg2_match_report r;CHECK(cg2_match(c,g,0,2,1,a,5,&r)==CG2_OK&&r.complete==0&&r.used==2&&r.count==0);
    CHECK(cg2_match(c,g,0,6,0,a,5,&r)==CG2_OK&&r.complete==1&&r.used==6&&r.count==1);
    uint32_t f=99;CHECK(cg2_rewrite(c,g,&a[0],&o,&f,1)==CG2_OK&&f==2);
    const cg2_node *n;const cg2_edge *edges;size_t nn,ne;CHECK(cg2_graph_view(o,&n,&nn,&edges,&ne)==CG2_OK&&nn==1&&ne==0&&n[0].id==2&&n[0].type==1);
    cg2_graph_free(o);o=NULL;
    CHECK(cg2_search_run(c,g,1,5,10,100,1,0,&s)==CG2_OK);cg2_search_report sr;CHECK(cg2_search_info(s,&sr)==CG2_OK&&sr.nstates==2&&sr.nedges==1&&sr.goal==1&&sr.work==8&&sr.cutoffs==0);
    cg2_search_free(s);cg2_graph_free(g);cg2_context_free(c);
    /* Identical graph, different active program: share graph bytes, retain two states. */
    uint32_t tt[]={0};cg2_rule_spec edit_rules[]={{1,1,0,tt,0,0,NULL,NULL,1,2},{1,1,0,tt,0,0,NULL,NULL,0,0}};
    cg2_spec es={4,2,0,4,0,2,fresh,NULL,edit_rules,1,3};c=NULL;g=NULL;s=NULL;
    CHECK(cg2_prepare(&es,&c)==CG2_OK);CHECK(cg2_graph_make(c,ns,2,NULL,0,&g)==CG2_OK);
    CHECK(cg2_search_run(c,g,1,5,10,100,2,0,&s)==CG2_OK);CHECK(cg2_search_info(s,&sr)==CG2_OK&&sr.nstates==2&&sr.nedges==4&&sr.identity_shortcuts==4);
    const cg2_graph *g0,*g1;uint64_t active;uint32_t parent;cg2_action action;
    CHECK(cg2_search_state(s,0,&g0,&active,&parent,&action)==CG2_OK&&active==1);
    CHECK(cg2_search_state(s,1,&g1,&active,&parent,&action)==CG2_OK&&active==2&&parent==0&&g0==g1);
    cg2_search_free(s);cg2_graph_free(g);cg2_context_free(c);
    puts("native graph contract PASS");return 0;
}
