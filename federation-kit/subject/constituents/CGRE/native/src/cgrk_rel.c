#include "cgrk_rel.h"
#include <stdlib.h>
#include <string.h>

/* All large working storage is per-call and heap-owned. No allocation or
 * pointer crosses the ABI boundary. The only commit is the final copy. */
typedef struct {
    cgrk_graph input, output;
    cgrk_fresh fresh;
    unsigned char occupied[CGRK_ID_LIMIT];
    unsigned char removed[CGRK_EDGES];
    unsigned char deleted[CGRK_VARS];
    uint32_t ids[CGRK_VARS + CGRK_FRESH];
} rewrite_workspace;

static int cmpu(uint32_t a, uint32_t b) {
    return (a > b) - (a < b);
}

static int cn(const void *a, const void *b) {
    return cmpu(((const cgrk_node *)a)->id, ((const cgrk_node *)b)->id);
}

static int ce(const void *a, const void *b) {
    const cgrk_edge *x = a, *y = b;
    int result = cmpu(x->src, y->src);
    if (!result) result = cmpu(x->label, y->label);
    if (!result) result = cmpu(x->dst, y->dst);
    return result;
}

static const cgrk_node *find(const cgrk_graph *g, uint32_t id) {
    cgrk_node key = {id, 0};
    return bsearch(&key, g->nodes, g->nn, sizeof(key), cn);
}

static int valid_id(uint32_t id) {
    return id < CGRK_ID_LIMIT || id >= UINT32_C(0x80000000);
}

uint32_t cgrk_rel_version(void) {
    return CGRK_REL_VERSION;
}

static int32_t rewrite_impl(const cgrk_graph *in, const cgrk_rule *r,
                            const cgrk_match *m, cgrk_graph *out,
                            cgrk_fresh *fresh, rewrite_workspace *w) {
    cgrk_graph *g = &w->input, *o = &w->output;
    uint32_t *ids = w->ids;

    /* Validate and canonicalize the input graph in scratch storage. */
    g->nn = in->nn;
    g->ne = in->ne;
    memcpy(g->nodes, in->nodes, g->nn * sizeof(cgrk_node));
    memcpy(g->edges, in->edges, g->ne * sizeof(cgrk_edge));
    qsort(g->nodes, g->nn, sizeof(cgrk_node), cn);
    qsort(g->edges, g->ne, sizeof(cgrk_edge), ce);
    for (uint32_t i = 0; i < g->nn; i++) {
        cgrk_node n = g->nodes[i];
        if (!valid_id(n.id) || !n.type || (i && n.id == g->nodes[i-1].id))
            return CGRK_INVALID;
        if (n.id < CGRK_ID_LIMIT) w->occupied[n.id] = 1;
    }
    for (uint32_t i = 0; i < g->ne; i++) {
        cgrk_edge e = g->edges[i];
        if (!e.label || !find(g, e.src) || !find(g, e.dst) ||
            (i && !ce(&g->edges[i-1], &e)))
            return CGRK_INVALID;
    }

    /* Check the explicit injective match and deletion domain. */
    if (m->n != r->nv) return CGRK_MATCH_DOMAIN;
    for (uint32_t i = 0; i < r->nv; i++) {
        if (!r->types[i]) return CGRK_INVALID;
        ids[i] = m->ids[i];
        for (uint32_t j = 0; j < i; j++)
            if (ids[i] == ids[j]) return CGRK_MATCH_DOMAIN;
    }
    for (uint32_t i = 0; i < r->nv; i++) {
        const cgrk_node *n = find(g, ids[i]);
        if (!n || n->type != r->types[i]) return CGRK_MATCH_TYPE;
    }
    for (uint32_t i = 0; i < r->nd; i++) {
        uint32_t v = r->del[i];
        if (v >= r->nv || w->deleted[v]) return CGRK_INVALID;
        w->deleted[v] = 1;
    }
    for (uint32_t i = 0; i < r->nr; i++) {
        cgrk_edge e = r->req[i];
        if (e.src >= r->nv || e.dst >= r->nv || !e.label) return CGRK_INVALID;
        e.src = ids[e.src];
        e.dst = ids[e.dst];
        const cgrk_edge *p = bsearch(&e, g->edges, g->ne, sizeof(e), ce);
        if (!p) return CGRK_MATCH_EDGE;
        size_t j = (size_t)(p - g->edges);
        if (w->removed[j]) return CGRK_INVALID;
        w->removed[j] = 1;
    }

    /* Preserve only unmatched edges; enforce the dangling-edge condition. */
    for (uint32_t i = 0; i < g->ne; i++) {
        if (w->removed[i]) continue;
        cgrk_edge e = g->edges[i];
        for (uint32_t j = 0; j < r->nv; j++)
            if (w->deleted[j] && (ids[j] == e.src || ids[j] == e.dst))
                return CGRK_DANGLING;
        o->edges[o->ne++] = e;
    }
    if (g->nn - r->nd + r->na > CGRK_NODES) return CGRK_LIMIT;
    for (uint32_t i = 0; i < g->nn; i++) {
        int keep = 1;
        for (uint32_t j = 0; j < r->nv; j++)
            if (w->deleted[j] && ids[j] == g->nodes[i].id) keep = 0;
        if (keep) o->nodes[o->nn++] = g->nodes[i];
    }

    /* Allocate deterministically against the ORIGINAL graph's occupied IDs. */
    uint32_t next = 0;
    w->fresh.n = r->na;
    for (uint32_t i = 0; i < r->na; i++) {
        if (!r->add_types[i]) return CGRK_INVALID;
        while (next < CGRK_ID_LIMIT && w->occupied[next]) next++;
        if (next == CGRK_ID_LIMIT) return CGRK_LIMIT;
        ids[r->nv+i] = w->fresh.ids[i] = next;
        w->occupied[next] = 1;
        o->nodes[o->nn++] = (cgrk_node){next, r->add_types[i]};
        next++;
    }

    /* Union RHS edges with retained edges. Avoid capacity failure on duplicates. */
    qsort(o->edges, o->ne, sizeof(cgrk_edge), ce);
    uint32_t retained = o->ne;
    for (uint32_t i = 0; i < r->nb; i++) {
        cgrk_edge e = r->add[i];
        if (e.src >= r->nv + r->na || e.dst >= r->nv + r->na || !e.label ||
            (e.src < r->nv && w->deleted[e.src]) ||
            (e.dst < r->nv && w->deleted[e.dst])) return CGRK_INVALID;
        e.src = ids[e.src];
        e.dst = ids[e.dst];
        if (bsearch(&e, o->edges, retained, sizeof(e), ce)) continue;
        int duplicate = 0;
        for (uint32_t j = retained; j < o->ne; j++)
            if (!ce(&e, &o->edges[j])) { duplicate = 1; break; }
        if (duplicate) continue;
        if (o->ne == CGRK_EDGES) return CGRK_LIMIT;
        o->edges[o->ne++] = e;
    }
    qsort(o->nodes, o->nn, sizeof(cgrk_node), cn);
    qsort(o->edges, o->ne, sizeof(cgrk_edge), ce);

    *out = *o;
    *fresh = w->fresh;
    return CGRK_OK;
}

int32_t cgrk_rel_rewrite(const cgrk_graph *in, const cgrk_rule *r,
                         const cgrk_match *m, cgrk_graph *out, cgrk_fresh *fresh) {
    if (!in || !r || !m || !out || !fresh) return CGRK_INVALID;
    if (in->nn > CGRK_NODES || in->ne > CGRK_EDGES || r->nv > CGRK_VARS ||
        r->na > CGRK_FRESH || r->nr > CGRK_EDGES || r->nb > CGRK_EDGES ||
        r->nd > r->nv || m->n > CGRK_VARS) return CGRK_LIMIT;

    rewrite_workspace *w = calloc(1, sizeof(*w));
    if (!w) return CGRK_LIMIT;
    int32_t status = rewrite_impl(in, r, m, out, fresh, w);
    free(w);
    return status;
}
