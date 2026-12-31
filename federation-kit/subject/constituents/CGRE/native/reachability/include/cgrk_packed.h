#ifndef CGRK_PACKED_H
#define CGRK_PACKED_H
#include <stddef.h>
#include <stdint.h>
#if defined(_WIN32) && defined(CGRK_PACKED_SHARED)
# if defined(CGRK_PACKED_BUILD)
#  define CGPK_API __declspec(dllexport)
# else
#  define CGPK_API __declspec(dllimport)
# endif
#else
# define CGPK_API
#endif
#ifdef __cplusplus
extern "C" {
#endif
#define CGPK_VERSION 1u
#define CGPK_MAX_VERTICES 512u
#define CGPK_MAX_EDGES 16384u
#define CGPK_WORDS 8u
#define CGPK_OK 0
#define CGPK_INVALID 1
#define CGPK_LIMIT 2
#define CGPK_SELECTIVE 0u
#define CGPK_FULL 1u
/* Pure fixed-vertex computational engine. All pointers designate valid disjoint
 * objects of declared size; input is copied. Caller owns output buffers.
 * One exclusive owner per context; no concurrent access to same context.
 * Distinct contexts may run concurrently. Destroy once (NULL accepted).
 * Create/patch failures leave caller outputs and committed context unchanged.
 * No authority grant; no identity quotient, external I/O or dynamic loading. */
typedef struct cgpk_context cgpk_context;
typedef struct { uint32_t src, dst; } cgpk_edge;
typedef struct {
    uint32_t affected_count, physical_rows, changed_source_count;
    uint64_t affected[CGPK_WORDS];
} cgpk_report;
typedef struct { uint32_t vertices, words_per_row; uint64_t owned_payload_bytes; } cgpk_info;
CGPK_API uint32_t cgpk_version(void);
CGPK_API int cgpk_create(uint32_t vertices, const cgpk_edge *edges, size_t count, cgpk_context **out);
CGPK_API void cgpk_destroy(cgpk_context *ctx);
CGPK_API int cgpk_patch(cgpk_context *ctx, const cgpk_edge *edges, size_t count, uint32_t strategy, cgpk_report *report);
CGPK_API int cgpk_get_info(const cgpk_context *ctx, cgpk_info *out);
/* Row-major uint64 words; bit i identifies vertex i. Exactly vertices*words_per_row words are copied. */
CGPK_API int cgpk_read_rows(const cgpk_context *ctx, uint64_t *out, size_t capacity_words);
#ifdef __cplusplus
}
#endif
#endif
