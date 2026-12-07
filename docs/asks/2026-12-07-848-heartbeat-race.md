# Backlog #848: the Stop hook's watchdog check has had two rare races in a row. Fold the second fix, or stop?
The architecture review set a rule in advance: two behaviour defects in the redesigned heartbeat code means stop fixing and ask you. Rounds 4 and 5 each found one, both needing a crashed watchdog's process ID to be reused by a new watchdog within 3 minutes. Round 4's is fixed; round 5's has a two-line fix (check the lock before reading the file) that a reviewer already tried on a copy. The branch is unpushed, so nothing in use is affected while this waits.

**Decide:** what to do with backlog #848's branch
- Apply round 5's lock-before-read fix with a test and a mutation, one more review half, then merge [recommended]
- Merge as it is and file the race as a backlog row (it needs a reused process ID within 3 minutes plus a microsecond window)
- Stop: park the branch and re-design how the hook learns that a watchdog is alive

## Answer
The owner chose the recommended option: apply round 5's lock-before-read fix with a test and a mutation, one more review half, then merge (selection card, 2026-12-07 07:13).
