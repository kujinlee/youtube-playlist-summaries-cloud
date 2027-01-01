<!-- codex-review: model=gpt-6.1-terra effort=high -->

### CX1-1 — BLOCKER: a compaction gate allows a case that master held

**Place:** [check-compaction-boundary.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1123/scripts/check-compaction-boundary.py:217)  
**Claims:** E, H

**A loosening:** after a reply from a 200k model, a model notice naming `<synthetic>` at a 300k setting now permits compaction; master’s behavior held it. This is the intended effect of row 1124, but it meets the review’s definition of a Blocker: a gate passes a case master refused.

I restored the old return in a scratch copy and ran its self-test:

```text
$ HOME=<scratch> TMPDIR=<scratch> PYTHONPATH="$PWD/scripts" python3 <scratch>/scripts/check-compaction-boundary.py --self-test
[FAIL] #1124 main --hook: W 300k — a model notice naming `<synthetic>` after a 200k model's reply names nothing; one naming a 1M model is read: got [(0, 'block', 'block-agent', 450000, '1.5W'), ...] want [(0, 'SNAPPED\n', 'allow-ceiling', 180000, 'no-headroom'), ...]

121/122 self-test cases passed
```

The unmodified branch returned `122/122 self-test cases passed`. The smallest fix, if the gate must retain master’s refusal, is to preserve the hold for this notice while reporting that its model is unknown. The owner must reconcile that requirement with row 1124’s requested behavior.

### CX1-2 — MAJOR: an agenda FIFO hangs the hook

**Place:** [check-stalled-work.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1123/scripts/check-stalled-work.py:863), calling [goal-tree.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1123/scripts/goal-tree.py:4272)  
**Claim:** C

The agenda reader opens a FIFO with a blocking `read_bytes()`. A scratch probe created a valid snapshot and a FIFO at the agenda-log path, called `agenda_facts` in a child process, waited one second, then terminated that child:

```text
$ HOME=<scratch> PYTHONDONTWRITEBYTECODE=1 python3 <scratch>/probe.py "$PWD"
fifo still blocked after 1 second: True
```

No NOTE or old verdict was returned. Open the agenda log nonblocking, require a regular file, and turn refusal or read failure into the existing NOTE.

### CX1-3 — MAJOR: snapshot merge evidence is discarded after a clock change

**Place:** [check-stalled-work.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1123/scripts/check-stalled-work.py:867)  
**Claim:** B

A snapshot can contain a merge after the newly recorded plan’s timestamp when the clock moves backward. `newest_plan` replaces the snapshot’s merge rows with an empty list, so it silently clears staleness that the snapshot already had enough evidence to report. In a scratch fixture, the snapshot was at 12:00, the newer log record’s plan was at 10:00, and its merge row was at 11:00:

```text
$ HOME=<scratch> PYTHONDONTWRITEBYTECODE=1 python3 <scratch>/late.py "$PWD"
snapshot merge rows: [[62, '2026-11-04 11:00', []]]
new plan merge rows: []
verdict with discarded rows: {}
verdict using snapshot rows: {'subject': 'PR #62 (merged 11-04 11:00)'}
```

Preserve applicable snapshot merge evidence, or emit a NOT CHECKED note when it cannot safely be applied. The stated bound says a merge appears at the next snapshot; here it was already in the snapshot being judged.

### CX1-4 — MAJOR: unread step status can produce a false stale verdict

**Place:** [check-stalled-work.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1123/scripts/check-stalled-work.py:868)  
**Claim:** B

The synthetic source marks a referenced step `cannot`. `plan_overage` consequently treats the plan as unfinished, even when its step was already merged. The docstring mentions the `cannot` state but does not state that it can cause a false age warning.

```text
$ HOME=<scratch> PYTHONDONTWRITEBYTECODE=1 python3 <scratch>/compare.py "$PWD"
unread new plan: ([{'kind': 'agenda', 'age': '25 h 00 m'}], [])
derived: cannot
stale with unread status: {'age': '25 h 00 m'}
stale if step was already merged: {}
```

Read the step’s status before applying the age rule, or report that the age verdict cannot be determined when completion is unread. The trial establishes the false verdict for an older completed plan; it does not establish one for a fresh plan.

## Held

- **D — measured on this repository’s real agenda log, read-only.** It was 110,244 bytes. Fifteen calls with the new read had a median of 14.872 ms, versus 6.713 ms with `newest_plan` replaced by an identity function: about 8.2 ms added. This is a small absolute increase, though more than twice the measured portion.
- **F — one mutation checked by hand.** The synthetic-notice mutation failed its named case, as shown in CX1-1. Reading the remaining entries did not establish a failure in them.
- **G — teardown and count are present in the current source.** `suite_servers()` has a `finally` teardown and the suite has a leak verdict. The descriptions inspected for rows 863, 888, 890 and 1023 are consistent with the Result sentence’s characterization of those rows.

## Not checked

- **A:** I did not exhaustively compare the page’s chosen plan and the hook’s plan across every requested identity, replacement, withdrawal and clock scenario.
- **B:** Beyond CX1-3 and CX1-4, I did not establish behavior for every source failure or whether every hidden merge is recovered by the next logged snapshot.
- **C:** The FIFO failed as shown. I did not individually execute every listed missing, empty, unreadable, invalid UTF-8, directory and partial-line case.
- **D:** The measurement covers the agenda-check portion with a loaded module, not full end-to-end hook latency.
- **E:** I did not inspect real transcript contents or establish that every previously known session model remains known.
- **F:** I did not sever every new case’s production line or run every new mutation through CI’s sweep. Only the one mutation above was tried by hand.
- **G:** I did not rerun the six server-producing suites or repeat the parent-kill experiment; their reported zero counts remain unverified.
- **H:** CX1-1 establishes a loosening. I did not establish that it is the only gate or check affected.

The scratch directory was deleted. `git status --short` produced no output.

VERDICT: NOT CONVERGED
