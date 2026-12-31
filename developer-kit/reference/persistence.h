#ifndef MSS_R065_PERSISTENCE_H
#define MSS_R065_PERSISTENCE_H
#include "../r064/platform.h"
#define R065_MAX_EVENTS 128u
#define R065_HEADER 64u
#define R065_ROW 320u
#define R065_CAP (R065_HEADER+R065_ROW*R065_MAX_EVENTS)
/* Evidence-only; no operation dispatch or authority minting is exposed. */
enum {R065_OK=0,R065_MISSING=1,R065_FORMAT=2,R065_STATE=3,R065_CONSUMED=4,R065_FULL=5,R065_IO=6,R065_UNKNOWN_IO=7,R065_EXISTS=8};
enum {R065_COORD=1,R065_CUSTODY=2};
enum {R065_CHECKPOINT=1,R065_CLAIM=2,R065_INTENT=3,R065_REFUSED=4,R065_RECEIPT=5,R065_TERMINAL=6};
/* Integers encoded LE64, explicit byte roots. Root values are public commitments,
 * not credentials. R065 does not verify signatures or authorize execution. */
typedef struct {u64 kind,source_seq,tick,reserved;u8 claim[32],permit[32],scope[32],source[32],evidence[32],intent[32],receipt[32];} R065Event;
typedef struct {u64 coord_count,custody_count,claimed,unknown,refused,terminal,source_seq,tick;u8 source[32],coord_head[32],custody_head[32];} R065Summary;
typedef struct {u8 coord[R065_CAP],custody[R065_CAP];} R065Workspace;
/* open locks one store and copies a coherent snapshot; create=1 requires absence.
 * commit replaces exactly that locked store durably, or reports UNKNOWN_IO if the
 * durability outcome cannot be determined. close releases lock. No retry implied.
 * Caller supplies enrolled workspace independently; native checks exact role/root.
 * Every successful open is closed once. Always acquire coordinator first. */
u32 mss_r065_open(u32 role,u32 create,u8 *buf,u64 cap,u64 *len,u64 *handle);
u32 mss_r065_commit(u64 handle,const u8 *buf,u64 len);
u32 mss_r065_close(u64 handle);
u32 mss_r065_init(const u8 workspace[32],R065Workspace*);
u32 mss_r065_append(const u8 workspace[32],const R065Event*,R065Workspace*);
u32 mss_r065_inspect(const u8 workspace[32],R065Workspace*,R065Summary*);
/* Convert an already verified R064 observation into evidence-only checkpoint.
 * Enrollment and coherence of the actual observation must be established by caller. */
u32 mss_r065_checkpoint_from_r064(const R064Observation*,R065Event*);
u64 mss_r051_r065_monotone(u64 seq,u64 tick,u64 prior_seq,u64 prior_tick);
u64 mss_r051_r065_transition(u64 state,u64 kind);
#endif
