#ifndef MOSAIC_CGRK_REL_H
#define MOSAIC_CGRK_REL_H
#include <stdint.h>
#if defined(_WIN32) && defined(CGRK_BUILD)
#define CGRK_API __declspec(dllexport)
#elif defined(_WIN32)
#define CGRK_API __declspec(dllimport)
#else
#define CGRK_API __attribute__((visibility("default")))
#endif
#ifdef __cplusplus
extern "C" {
#endif
/* Typed candidate rewrite ABI v1. No authority, guards, model invariants or I/O.
 * All pointers must point to valid, disjoint objects for the duration of call.
 * Caller owns all ABI buffers. Output and fresh are unchanged on nonzero status.
 * Per-call heap workspace (about 474 KiB with this ABI) is freed before return;
 * allocation failure returns CGRK_LIMIT. Input graph and required-edge roster
 * must contain unique edges; RHS edges are set-unioned.
 * IDs 0..8191 denote canonical n0..n8191; other IDs >= 0x80000000.
 * Types/labels nonzero. Variables numbered 0..nv+na-1. Retained variables
 * keep their type. Allocation chooses lowest unused n-ID in original graph.
 * Reentrant, no mutable globals; concurrent calls require disjoint buffers. */
#define CGRK_REL_VERSION 1u
#define CGRK_NODES 4096u
#define CGRK_EDGES 16384u
#define CGRK_VARS 128u
#define CGRK_FRESH 128u
#define CGRK_ID_LIMIT 8192u
#define CGRK_OK 0
#define CGRK_INVALID 1
#define CGRK_MATCH_TYPE 2
#define CGRK_MATCH_DOMAIN 3
#define CGRK_MATCH_EDGE 4
#define CGRK_DANGLING 5
#define CGRK_LIMIT 6
typedef struct {uint32_t id,type;} cgrk_node;
typedef struct {uint32_t src,label,dst;} cgrk_edge;
typedef struct {uint32_t nn,ne; cgrk_node nodes[CGRK_NODES]; cgrk_edge edges[CGRK_EDGES];} cgrk_graph;
typedef struct {uint32_t nv,na,nr,nd,nb; uint32_t types[CGRK_VARS], add_types[CGRK_FRESH], del[CGRK_VARS]; cgrk_edge req[CGRK_EDGES],add[CGRK_EDGES];} cgrk_rule;
typedef struct {uint32_t n; uint32_t ids[CGRK_VARS];} cgrk_match;
typedef struct {uint32_t n; uint32_t ids[CGRK_FRESH];} cgrk_fresh;
CGRK_API uint32_t cgrk_rel_version(void);
CGRK_API int32_t cgrk_rel_rewrite(const cgrk_graph*,const cgrk_rule*,const cgrk_match*,cgrk_graph*,cgrk_fresh*);
#ifdef __cplusplus
}
#endif
#endif
