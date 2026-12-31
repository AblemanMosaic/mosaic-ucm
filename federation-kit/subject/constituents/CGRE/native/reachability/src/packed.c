#include "cgrk_packed.h"
#include <stdlib.h>
#include <string.h>
#include <limits.h>
_Static_assert(CHAR_BIT == 8, "eight-bit byte required");
_Static_assert(sizeof(uint64_t) == 8, "64-bit word required");
_Static_assert(CGPK_MAX_VERTICES <= UINT16_MAX, "stack index fits");
_Static_assert(CGPK_MAX_VERTICES == 64u * CGPK_WORDS, "bitset width");
struct cgpk_context {
    uint32_t n, w;
    size_t cells;
    uint64_t *storage;
    uint64_t *adj, *closure, *scratch;
};
static uint64_t bit(uint32_t i) { return UINT64_C(1) << (i % 64u); }
static void mark(uint64_t *a, uint32_t i) { a[i / 64u] |= bit(i); }
static int has(const uint64_t *a, uint32_t i) { return (a[i / 64u] & bit(i)) != 0u; }
static uint32_t lowest(uint64_t v) {
    /* Called only on nonzero words. Portable, bounded, unsigned shifts. */
    uint32_t k = 0u;
    if ((v & UINT64_C(0xffffffff)) == 0u) { k += 32u; v >>= 32u; }
    if ((v & UINT64_C(0xffff)) == 0u) { k += 16u; v >>= 16u; }
    if ((v & UINT64_C(0xff)) == 0u) { k += 8u; v >>= 8u; }
    if ((v & UINT64_C(0xf)) == 0u) { k += 4u; v >>= 4u; }
    if ((v & UINT64_C(3)) == 0u) { k += 2u; v >>= 2u; }
    if ((v & UINT64_C(1)) == 0u) { k += 1u; }
    return k;
}
static uint64_t *row(uint64_t *a, uint32_t w, uint32_t i) { return a + (size_t)w * i; }
static const uint64_t *crow(const uint64_t *a, uint32_t w, uint32_t i) { return a + (size_t)w * i; }
static int load_edges(cgpk_context *c, const cgpk_edge *edges, size_t count) {
    if (count > CGPK_MAX_EDGES) return CGPK_LIMIT;
    if (count != 0u && edges == NULL) return CGPK_INVALID;
    memset(c->scratch, 0, c->cells * sizeof(uint64_t));
    for (size_t i = 0; i < count; ++i) {
        if (edges[i].src >= c->n || edges[i].dst >= c->n) return CGPK_INVALID;
        mark(row(c->scratch, c->w, edges[i].src), edges[i].dst);
    }
    return CGPK_OK;
}
static void full(cgpk_context *c) {
    memcpy(c->closure, c->adj, c->cells * sizeof(uint64_t));
    for (uint32_t i = 0; i < c->n; ++i) mark(row(c->closure,c->w,i),i);
    /* Bitset Warshall; in-place pivot row stable because closure is reflexive. */
    for (uint32_t k = 0; k < c->n; ++k) {
        const uint64_t *pivot = crow(c->closure,c->w,k);
        for (uint32_t i = 0; i < c->n; ++i) {
            uint64_t *r = row(c->closure,c->w,i);
            if (i != k && has(r,k)) for (uint32_t j=0; j<c->w; ++j) r[j] |= pivot[j];
        }
    }
}
static void traverse(cgpk_context *c,uint32_t origin) {
    uint64_t *seen = row(c->closure,c->w,origin);
    uint16_t todo[CGPK_MAX_VERTICES];
    size_t top=0u;
    memset(seen,0,(size_t)c->w*sizeof(uint64_t));
    mark(seen,origin); todo[top++]=(uint16_t)origin;
    while(top!=0u) {
        const uint64_t *a=crow(c->adj,c->w,todo[--top]);
        for(uint32_t j=0;j<c->w;++j) {
            uint64_t add=a[j]&~seen[j];
            seen[j]|=add;
            /* Each vertex is marked and enqueued at most once, so top <= n. */
            while(add!=0u) {
                uint32_t v=64u*j+lowest(add);
                todo[top++]=(uint16_t)v;
                add &= add-UINT64_C(1);
            }
        }
    }
}
uint32_t cgpk_version(void) { return CGPK_VERSION; }
void cgpk_destroy(cgpk_context *c) { if(c!=NULL){free(c->storage); free(c);} }
int cgpk_create(uint32_t n,const cgpk_edge *edges,size_t count,cgpk_context **out) {
    if(out==NULL) return CGPK_INVALID;
    if(n>CGPK_MAX_VERTICES || count>CGPK_MAX_EDGES) return CGPK_LIMIT;
    cgpk_context *c=calloc(1u,sizeof(*c)); if(c==NULL)return CGPK_LIMIT;
    c->n=n; c->w=(n+63u)/64u;
    /* n<=512,w<=8, cells<=4096; three regions; zero-roster sentinel. */
    c->cells=(size_t)n*c->w;
    if(c->cells>(SIZE_MAX/sizeof(uint64_t)-1u)/3u){free(c);return CGPK_LIMIT;}
    c->storage=calloc(3u*c->cells+1u,sizeof(uint64_t));
    if(c->storage==NULL){free(c);return CGPK_LIMIT;}
    c->adj=c->storage;c->closure=c->storage+c->cells;c->scratch=c->storage+2u*c->cells;
    int code=load_edges(c,edges,count);
    if(code!=CGPK_OK){cgpk_destroy(c);return code;}
    memcpy(c->adj,c->scratch,c->cells*sizeof(uint64_t));full(c);*out=c;return CGPK_OK;
}
int cgpk_patch(cgpk_context *c,const cgpk_edge *edges,size_t count,uint32_t strategy,cgpk_report *out) {
    if(c==NULL || out==NULL || (strategy!=CGPK_FULL && strategy!=CGPK_SELECTIVE))return CGPK_INVALID;
    int code=load_edges(c,edges,count);if(code!=CGPK_OK)return code;
    cgpk_report r={0}; uint64_t sources[CGPK_WORDS]={0};
    for(uint32_t i=0;i<c->n;++i){
        if(memcmp(crow(c->adj,c->w,i),crow(c->scratch,c->w,i),(size_t)c->w*sizeof(uint64_t))!=0){mark(sources,i);++r.changed_source_count;}
    }
    /* Compute complete old-ancestor roster before modifying any closure row. */
    for(uint32_t i=0;i<c->n;++i){
        const uint64_t *old=crow(c->closure,c->w,i);
        for(uint32_t j=0;j<c->w;++j)if((old[j]&sources[j])!=0u){mark(r.affected,i);++r.affected_count;break;}
    }
    memcpy(c->adj,c->scratch,c->cells*sizeof(uint64_t));
    if(strategy==CGPK_FULL){full(c);r.physical_rows=c->n;}
    else {for(uint32_t i=0;i<c->n;++i)if(has(r.affected,i))traverse(c,i);r.physical_rows=r.affected_count;}
    *out=r;return CGPK_OK;
}
int cgpk_get_info(const cgpk_context *c,cgpk_info *out){
    if(c==NULL||out==NULL)return CGPK_INVALID;
    cgpk_info x={c->n,c->w,(uint64_t)sizeof(*c)+(uint64_t)(3u*c->cells+1u)*sizeof(uint64_t)};*out=x;return CGPK_OK;
}
int cgpk_read_rows(const cgpk_context *c,uint64_t *out,size_t cap){
    if(c==NULL || (c->cells!=0u&&out==NULL))return CGPK_INVALID;
    if(cap<c->cells)return CGPK_LIMIT;
    if(c->cells!=0u)memcpy(out,c->closure,c->cells*sizeof(uint64_t));
    return CGPK_OK;
}
