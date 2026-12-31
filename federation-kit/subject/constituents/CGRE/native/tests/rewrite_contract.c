/* Ordinary ABI regression: same valid graph on a small-stack worker,
 * plus the documented unique-edge and unchanged-output contract. */
#include "cgrk_rel.h"
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#ifdef CGRK_POSIX_THREAD
#include <pthread.h>
#endif

typedef struct {
    cgrk_graph input, output, before;
    cgrk_rule rule;
    cgrk_match match;
    cgrk_fresh fresh, prior;
    int passed;
} fixture;

static void *check(void *arg) {
    fixture *f = arg;
    cgrk_graph *g = &f->input;
    cgrk_rule *r = &f->rule;
    cgrk_match *m = &f->match;
    g->nn = 2; g->ne = 1;
    g->nodes[0] = (cgrk_node){0, 1};
    g->nodes[1] = (cgrk_node){1, 1};
    g->edges[0] = (cgrk_edge){0, 1, 1};
    r->nv = 2; r->types[0] = r->types[1] = 1;
    r->nr = 1; r->req[0] = (cgrk_edge){0, 1, 1};
    r->nb = 1; r->add[0] = (cgrk_edge){1, 1, 0};
    m->n = 2; m->ids[0] = 0; m->ids[1] = 1;
    int32_t status = cgrk_rel_rewrite(g, r, m, &f->output, &f->fresh);
    if (status != CGRK_OK || f->output.nn != 2 || f->output.ne != 1 ||
        f->output.edges[0].src != 1 || f->output.edges[0].dst != 0 || f->fresh.n)
        return NULL;
    f->before = f->output; f->prior = f->fresh;
    r->nr = 2; r->req[1] = r->req[0];
    status = cgrk_rel_rewrite(g, r, m, &f->output, &f->fresh);
    if (status != CGRK_INVALID || memcmp(&f->output, &f->before, sizeof(f->before)) ||
        memcmp(&f->fresh, &f->prior, sizeof(f->prior))) return NULL;
    f->passed = 1;
    return NULL;
}

int main(void) {
    fixture *f = calloc(1, sizeof(*f));
    if (!f) return 1;
#ifdef CGRK_POSIX_THREAD
    pthread_attr_t attr;
    pthread_t thread;
    if (pthread_attr_init(&attr)) { free(f); return 1; }
    const size_t stack_size = 128u * 1024u;
    if (pthread_attr_setstacksize(&attr, stack_size)) {
        pthread_attr_destroy(&attr); free(f); return 1;
    }
    int rc = pthread_create(&thread, &attr, check, f);
    pthread_attr_destroy(&attr);
    if (rc) { free(f); return 1; }
    if (pthread_join(thread, NULL)) return 1;
    printf("128 KiB requested pthread stack; ");
#else
    check(f);
#endif
    int passed = f->passed;
    free(f);
    puts(passed ? "rewrite and duplicate-required-edge atomicity PASS" : "rewrite contract FAIL");
    return passed ? 0 : 1;
}
