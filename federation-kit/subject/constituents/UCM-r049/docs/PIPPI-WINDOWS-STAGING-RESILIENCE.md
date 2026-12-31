# P/PPI Windows staging resilience

This optional application-adapter skill distinguishes Windows host restrictions
from product failures without weakening UCM or P/PPI rules. It reuses the
existing execution-context, no-replay, effect-recovery, and process-custody
machinery. It is not a new authority surface and is not selected by default.

Use it after a Windows test, campaign, verifier, or staging step reports either
a sandbox temporary-directory access failure or loopback `WinError 10013`.
The adapter first probes a task-specific workspace-local temporary root. A
localhost denial may justify one narrowly scoped replay of the exact failed
stage only after the original failure and terminal process custody are
preserved. Assertion, schema, root, and application failures remain product or
unknown failures until direct evidence says otherwise.

The probe is read-only with respect to product state. It creates and removes a
disposable file under the selected workspace and attempts an ephemeral
loopback round trip. Its result is diagnostic information, not qualification,
acceptance, authority, or enforced-host evidence. Raw exception messages are
not emitted; only their type, platform codes, and SHA-256 commitment appear.

Pack ID: `WINDOWS_STAGING_RESILIENCE`

Skill entrypoint: `skill/pippi-windows-staging-resilience/SKILL.md`

Generated adapter contract:
`spec/PIPPI-WINDOWS-STAGING-RESILIENCE-ADAPTER.json`
