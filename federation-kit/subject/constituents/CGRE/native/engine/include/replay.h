#ifndef CG3_REPLAY_H
#define CG3_REPLAY_H
#include "local.h"
/* Independent symbolic source rewrite. Does not use R2 matching or rewrite.
 * Returns a reason and (only on success) the raw graph and fresh labels. */
const char *raw_rewrite(J *graph,J *rule,J *match,J **candidate,J **fresh);
#endif
