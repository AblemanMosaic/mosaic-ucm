# P/PPI predecessor turn migration

P/PPI v0.1 r038 can close an open turn whose exact opening names a frozen
predecessor mediation library. This is a continuity mechanism, not a rewrite,
effect retry, or claim that later rules governed earlier work.

The flow is:

1. `pippi mediation-library-history` discovers the exact predecessor and
   current library roots.
2. `pippi turn-opening-replay REQUEST.json` validates the original opening
   against its exact predecessor library and compares that library with the
   current library.
3. An additive successor produces a rooted effective context. A removed or
   changed predecessor rule produces a hold for explicit migration review.
4. `pippi turn-report-migrated REQUEST.json` builds a report only when the
   replay passed and its root is carried as evidence. The ordinary
   `pippi turn-report` command may store the same migrated submission when its
   request carries `turn_opening_replay`.
5. After reconciliation, the next turn opens against the current mediation
   library normally.

The replay never rewrites the historical opening, never replays its journal,
never redispatches an operation, and grants no authority. It only validates
the predecessor record and makes newly required current context explicit for
the act of reporting now.

If the predecessor library is unknown, changed, or non-additive, stop. Do not
copy the opening into the current schema or edit its pinned roots. Preserve the
record and route the change through a separately governed migration.
