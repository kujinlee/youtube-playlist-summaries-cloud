Reviewed head: e5117626cc34ded03bed39fa5060d24121f372bc

# Round 5 — `fix-848-stop-needs-agent-watch` — Claude half

Subject: `git diff 45731d2d..e5117626` (the fold of R4-1: `hold_beat` removes `<pid>.json` before taking `<pid>.lock`).
Mandate: refute C1–C4. Past the round cap, so only BLOCKERs are for folding; the rest are for filing.

## Findings

### R5-BLOCKER1 — BLOCKER — the reader's read-then-probe order reopens R4-1 as a race (refutes C1)

`scripts/agent-watchdog.py:603-612` (`fresh_watches`) reads `<pid>.json` (`_read_beat`) and only afterwards asks
`held(directory, pid)`. The fold makes the DISK invariant true (a held lock never sits beside a predecessor's file),
but the reader does not observe the disk atomically. Interleaving: the reader reads a dead predecessor's fresh
`4242.json` (naming `/w/dead-predecessor`) → a new watchdog under the reused pid 4242 runs `hold_beat` (unlinks the
json, takes the lock) → the reader probes the lock, finds it HELD, and credits the dead predecessor's worktree from a
file that no longer exists. That is a wrong answer from the reader — the same failure R4-1 was, in a shorter window.

Evidence (run, `/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/scratchpad/r848r5/race.py`, the interleaving
driven through `fresh_watches`' own `held=` seam, which calls the real `hold_beat` then the real `beat_held`):

```
reader credits: {'/w/dead-predecessor'} | json on disk now: False | lock held: True
control (lock taken before read): set()
```

Bound, stated honestly: it needs a pid reused within `BEAT_FRESH_S` (180 s) of the predecessor's last write AND the
`hold_beat` landing in the microseconds between one `_read_beat` and its probe. Under the ACCIDENT threat model that is
rare — but it is the same class as R4-1's "window between `hold_beat` and the first write", which round 4 graded a
BLOCKER, and the brief's rule grades any wrong answer from the reader a BLOCKER. The coordinator may grade it down
with that reason written; I do not.

Proposed fix (no identity rule, F2 untouched): probe BEFORE reading — in the loop, `if not held(directory,
int(n.partition(".")[0])): continue` ahead of `_read_beat`, keeping the `pid == stem` check after the read. Once the
probe sees the lock held, `hold_beat` has already removed any predecessor's json, so the read finds the holder's own
file or none; a `hold_beat` between probe and read makes the probe "not held" and the entry is skipped. Verified on a
copy (`.../r848r5/fixcopy`): the race probe returns `set()` and the self-test stays 145/145. A case should drive the
interleaving through `held=` (exactly as `race.py` does) and a mutation should swap the order back.

### R5-Low1 — Low — C4's "exactly the case(s) their expect names" is false for the first new mutation

`scripts/mutations/agent-watchdog.json` row "#848 R4-1: the stale <pid>.json is not removed before the lock is taken"
(`os.unlink(stale)` → `pass`) turns THREE cases red: its two `expect` entries AND "#848 R4-1 hold_beat: a stale
<pid>.json that cannot be removed (EACCES) raises and leaves the lock untaken" (no unlink means no EACCES, so the lock
is taken). The harness (`scripts/check-plan-code.py`, the block at `want = mut.get("expect")`) requires each `expect`
entry to be exactly one red case, not that the reds are exhaustive, so the row is attributed and the gate is not
broken. Not a defect in the code; the claim as worded is wrong. Fix if wanted: add the EACCES case to the row's
`expect`, or leave it and word the claim "each expect entry goes red".

### R5-Low2 — Low — the EACCES case assumes a non-root runner

`scripts/agent-watchdog.py` k12 case relies on `chmod 0o500` on the directory making `unlink` fail. Under root (a
container CI job) the unlink succeeds, `hold_beat` takes the lock, and the case goes red for an ambient reason. Current
CI uses `ubuntu-latest` as the non-root `runner` user, so not live today. Fix if wanted: skip-with-reason (counted as
NOT RUN, never pass) when `os.geteuid() == 0`, or inject the unlink failure instead of relying on permissions.

### Claims that held

- **C1 other paths.** Re-acquire in `run()` after `_holds` fails: `hold_beat` removes the watchdog's OWN json first,
  so there is no cover until the next `write_beat` — conservative, correct. A `<pid>.json` that is a directory, FIFO or
  socket is not unlinked, but `fresh_watches` never reads one (`e.is_file(follow_symlinks=False)`), so it is no
  heartbeat; a later `write_beat` onto a directory raises and is caught (warn, no cover). A symlink entry is unlinked
  and would not have been read anyway. Absent json → the reader covers nothing. A `.<pid>.json.tmp` left by a
  predecessor is not a reader name (stem not digits).
- **C2.** `lstat`/`unlink` errors other than `FileNotFoundError` propagate before `os.open` of the lock; `run()`
  catches `OSError`, warns once (`beat_said`), `lock_fd` stays `None` (on re-acquire it is closed and set `None`
  before the call). Confirmed by the k12 case and by the second mutation going red on it.
- **C3.** A real `python3 scripts/agent-watchdog.py 30 name=<scratch git repo>` covered its realpath after its first
  poll (`fresh_watches` → covers repo: True, json present, lock held); after SIGINT, json gone, lock not held, covers:
  False. The reordered fixtures still test their names: k6 (no lock / unheld lock / lock held under another pid's name
  → only `/w/4365`), `check-idle-stop.py beat()` (lock first, then the heartbeat, the watchdog's own order).
- **C4.** Removing the whole removal block turns all three new cases red (142/145); mutation 1 reds both its expect
  entries; mutation 2 reds exactly its one. The manifest has 133 rows, matching the `expected_mutations` pin.

## Commands run

| Command | rc |
|---|---:|
| `git rev-parse HEAD`; `git diff --stat/-- scripts/ 45731d2d..e5117626`; read r4 coordinator + codex docs | 0 |
| `python3 scripts/agent-watchdog.py --self-test` → 145/145 | 0 |
| `python3 scripts/check-idle-stop.py --self-test` → 113/113 | 0 |
| `python3 .../r848r5/race.py <tree>` (reader TOCTOU probe + control) | 0 (false cover printed) |
| same probe against a copy with probe-before-read | 0 (`set()`) |
| `python3 .../r848r5/fixcopy/scripts/agent-watchdog.py --self-test` (fixed copy) → 145/145 | 0 |
| real watchdog on a scratch git repo, `q.py` reader query before/after SIGINT | 0 (watchdog exits by KeyboardInterrupt, expected) |
| `python3 .../r848r5/mut.py` — both new mutations + whole-fix removal on copies (first run lacked `docs/`, giving a spurious #672 red; re-run with it) | each self-test rc 1, expected |
| manifest row count (133) | 0 |

VERDICT: NOT CONVERGED
