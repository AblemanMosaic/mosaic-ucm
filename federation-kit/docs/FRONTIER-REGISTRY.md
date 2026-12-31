# ClaudeWork frontier registry

The registry records the frontier currently controlled by each named system
session while those sessions retain development authority. Each row uses one
typed identity: an owner-session subject root, an independently recomputed
tree root, or an exact artifact SHA-256. Filesystem locations are navigation
only and are never identity.

Backend profiles are observations, not qualification. Seeing C, Python, HLIR,
web source, or a native binary does not prove correspondence, maturity, or
admission. Relations such as `NEW_PROVIDER`, `PINNED_CONSTITUENT`, and
`OWNER_FRONTIER_BEHIND_V02_PINNED_MATURITY_LINE` guide later integration; they
do not merge versions or authorize changes in another session's frontier.
