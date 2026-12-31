#ifndef CGRK_GRAPH_H
#define CGRK_GRAPH_H
#include <stddef.h>
#include <stdint.h>
#ifdef _WIN32
# ifdef CG2_BUILD
#  define CG2_API __declspec(dllexport)
# else
#  define CG2_API __declspec(dllimport)
# endif
#else
# define CG2_API
#endif
#define CG2_MAX_NODES 512u
#define CG2_MAX_EDGES 4096u
#define CG2_MAX_VARS 16u
#define CG2_MAX_TYPES 128u
#define CG2_MAX_RULES 64u
#define CG2_MAX_NAMES 1024u
#define CG2_MAX_STATES 512u
#define CG2_MAX_WORK 100000u
#define CG2_NONE UINT32_MAX
typedef enum {CG2_OK=0,CG2_INVALID=1,CG2_LIMIT=2,CG2_OOM=3,CG2_MATCH_DOMAIN=4,CG2_MATCH_TYPE=5,CG2_MATCH_EDGE=6,CG2_DELETE_DANGLING=7,CG2_INACTIVE_RULE=8,CG2_EDIT_EXCEEDS_CEILING=9,CG2_BUDGET=10} cg2_status;
typedef struct {uint32_t id,type;} cg2_node;
typedef struct {uint32_t a,l,b;} cg2_edge;
typedef struct {uint32_t l,from,to;} cg2_signature;
/* Rule variables are numbered in lexical LHS order, then lexical allocation order.
 * required/add are slot-indexed edges; delete_mask indexes LHS slots. */
typedef struct {uint32_t nv,nt,delete_mask;const uint32_t *types;size_t nreq,nadd;const cg2_edge *req,*add;uint32_t has_edit;uint64_t edit;} cg2_rule_spec;
typedef struct {uint32_t names,types,relations;size_t nfresh,nsig,nrules;const uint32_t *fresh;const cg2_signature *sig;const cg2_rule_spec *rules;uint64_t active,ceiling;} cg2_spec;
typedef struct cg2_context cg2_context;
typedef struct cg2_graph cg2_graph;
typedef struct cg2_search cg2_search;
typedef struct {uint32_t used,limit,complete,count;} cg2_match_report;
typedef struct {uint32_t rule,nv,ids[CG2_MAX_VARS];} cg2_action;
typedef struct {uint32_t from,to;cg2_action action;} cg2_transition;
typedef struct {uint32_t nstates,nedges,work,cutoffs,goal;uint32_t holds[11],identity_shortcuts;uint64_t graph_payload_bytes;} cg2_search_report;
/* Search mode 2 adds an exact structural identity shortcut to CSR.
 * cutoffs: 1=match, 2=steps, 4=states, 8=goal early stop. Native resource failure returns a status, not a reference cutoff. */
CG2_API uint32_t cg2_version(void);
CG2_API cg2_status cg2_prepare(const cg2_spec *,cg2_context **);
CG2_API void cg2_context_free(cg2_context *);
CG2_API cg2_status cg2_graph_make(const cg2_context *,const cg2_node *,size_t,const cg2_edge *,size_t,cg2_graph **);
CG2_API void cg2_graph_free(cg2_graph *);
CG2_API cg2_status cg2_graph_view(const cg2_graph *,const cg2_node **,size_t *,const cg2_edge **,size_t *);
/* mode 0: prepared type roster + sorted sparse edge lookup. mode 1: prepared CSR source rows + lookup. */
CG2_API cg2_status cg2_match(const cg2_context *,const cg2_graph *,uint32_t,uint32_t,uint32_t,cg2_action *,size_t,cg2_match_report *);
CG2_API cg2_status cg2_rewrite(cg2_context *,const cg2_graph *,const cg2_action *,cg2_graph **,uint32_t *,size_t);
CG2_API cg2_status cg2_step(cg2_context *,const cg2_graph *,uint64_t,const cg2_action *,cg2_graph **,uint64_t *,uint32_t *,size_t);
CG2_API cg2_status cg2_search_run(cg2_context *,const cg2_graph *,uint32_t,uint32_t,uint32_t,uint32_t,uint32_t,uint32_t,cg2_search **);
CG2_API void cg2_search_free(cg2_search *);
CG2_API cg2_status cg2_search_info(const cg2_search *,cg2_search_report *);
CG2_API cg2_status cg2_search_state(const cg2_search *,uint32_t,const cg2_graph **,uint64_t *,uint32_t *,cg2_action *);
CG2_API cg2_status cg2_search_edges(const cg2_search *,const cg2_transition **,size_t *);
#endif
