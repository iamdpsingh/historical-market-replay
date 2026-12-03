# Historical Market Replay — local v0.1 contract

REPLAY_ROOT selects state. Load unique events ordered by aware timestamp, source ID, source sequence and event ID. Each source sequence starts at 1 and is contiguous. The tape hash and positive speed are immutable in one state root; use another root for another tape. Next emits bounded events up to count and optional inclusive until timestamp, committing the cursor and cumulative logical delay atomically. Logical delay sums event time gaps/speed and does not sleep a wall-clock process. Retrying a command returns the same batch without advancing again. Snapshot/restart preserves cursor; end-of-tape emits no duplicates. This replays supplied normalized events, not a provider downloader or a physical-time scheduler.

## Common interface

`historical-market-replay run --file request.json` returns component_id, contract=`local-analysis-v1`, input_sha256 and result. SDK: `platform_replay.engine.analyze(request)`. Financial inputs are finite exact decimal strings/integers within the documented helper bounds, not bool/binary floats. External decimals are capped at 34 digits/18 exponent places; internal arithmetic uses a 60-digit context. Statistical/solver functions explicitly use binary64. Unknown fields, duplicate JSON keys, nonfinite constants and requests over 10 MiB fail. Invalid/unavailable CLI operations exit 2 with generic redacted errors; SDK errors raise. State failures are not silently converted into successful execution.


## Durable local state

Mutations have unique command id and optional expected_revision. A single SQLite transaction checks current state, runs a trusted deterministic transition and writes state plus command receipt together. Identical commands return their original response even after later state changes; conflicting ID reuse or stale CAS fails. This is historical idempotency, not a fresh authorization decision. Failed transitions/size checks roll back. Snapshots checksum the state; private roots/files and symlink checks enforce a local filesystem boundary, not remote authentication or encryption. State is capped at 1 MiB, commands at 64 KiB, responses at 128 KiB and retained receipts at 100,000; no automatic pruning is implemented. Owner/venue identities are operator assertions. Use new roots for incompatible configurations.

## Evidence and rights

[Primary design reference](https://docs.python.org/3/library/datetime.html) informs conventions or scope; it is not a claim of complete standard/venue compliance, current rules, data rights or empirical validity. No third-party corpus, personal account or vendor market dataset is redistributed. Source metadata, model assumptions, roles and benchmark/rule choices must be reviewed by the operator. Tests and the executable example define the bounded release contract.
