Reviewed head: 55a496feae493315b43e83a6e7dcc61b765e01b5

# titles-s2 — round 3 — Claude half (backlog #967 S2, plan Tasks 4–5)

Round 3 alternates, so this is the only half. I reviewed the whole slice (`git diff 1961b5b2b..HEAD`) and the
round-2 fold alone (`git diff effd20f11..HEAD`). The mandate was to REFUTE that the branch is correct. I traced
the code, not its comments.

**What I ran.** EXECUTED marks a result that was run. Everything else is reasoning.

- `python3 scripts/transcript_browser.py --self-test`: **142/142 passed, rc 0**. EXECUTED (fake model only).
- A property probe in the scratchpad, outside the repository. It imports the script, runs `title_sections` 400
  times with seeded random inputs, and passes each report through `report_ok` in the shape `pass_main` prints,
  after a JSON round trip. The random inputs were 0–25 sections, duplicate keys, 0–3 pre-cached keys, a 40%
  failing fake call, 1–6 workers, a call limit of 0–12 and a deadline of 0–15 on a stepping fake clock.
  **0 of 400 real reports were rejected.** EXECUTED.
- I read the manifest entries 134 and 138–144 against the cases they name. I ran no mutants and no sweep. I called
  no real model, read nothing under `~/.claude/projects` or `.cache/transcripts`, and touched nothing on port 7391.

## Findings

| # | Severity | Where | Fold-caused |
|---|---|---|---|
| L1 | Low | `scripts/transcript_browser.py:753` | yes (r2) |
| L2 | Low | `scripts/transcript_browser.py:715-716` | yes (r1 text, left standing by r2) |
| L3 | Low | `docs/superpowers/plans/2026-12-15-transcript-titles.md:148-149` | yes (r1/r2: the mechanism was never written into the plan) |
| I1 | Info | `scripts/transcript_browser.py:2819-2822` (case 4.24) | yes (r2) |
| I2 | Info | `scripts/mutations/transcript_browser.json` entry 138 | yes (r2) |
| I3 | Info | `scripts/transcript_browser.py:756-757` | no |

- **L1 — the declined bound cites the wrong finding.** The `pass_main` docstring heads the bound
  `BOUND (S2 r2 Codex H1, declined)`. Round 2's H1 (relative `--out`) was FIXED. The declined finding is **H2**,
  the forged token, as `titles-s2-r2-coordinator.md` records.
  - *Failure scenario:* a reader who follows the id to the r2 Codex review finds the relative-path defect. That
    one was fixed, so the bound appears to excuse a fixed defect, and the declined one is cited nowhere in code.
  - *Fix:* relabel it `S2 r2 Codex H2, declined`.
- **L2 — `_claim_token` overclaims what the token proves.** Its BOUND reads "this proves a `start_pass` made the
  token, not WHICH one". It proves nothing of the kind. Any same-user process can write a `.title-pass.*` file into
  the cache directory and put the same text on stdin. The pass_main bound and case 4.25 both do exactly that, and
  4.25 uses forged tokens on purpose. Its next clause concedes this, so the docstring contradicts itself.
  - *Fix:* "this proves the caller could write the cache directory and the child's stdin. That stops an
    accidental run by hand, not a deliberate one. See `pass_main`'s BOUND."
- **L3 — the bound is not where a reader of the acceptance criteria looks.** The plan's pass-child bullet
  (lines 148–149) still says only that the child refuses unless it leads its group (case 4.19). The plan never
  mentions the token or its bound. The branch does not touch the plan. So the H2 decision lives only in two
  docstrings and a coordinator doc.
  - *Is the bound honest?* Yes. A deliberate local actor with write access to the cache directory can run the
    model binary directly, so no in-process handoff raises that bar. The plan's acceptance criterion (4.19) is met.
    The coordinator's "harmless stale token" reasoning also holds: each token is a fresh `mkstemp` name (O_EXCL,
    random), and a child reads only the one on its own argv.
  - *Fix:* one sentence under the plan's pass-child bullet: the token, case 4.23, and the deliberate-actor bound.
    Alternatively, a one-line backlog note.
- **I1 — case 4.24 would also pass on a `{"busy": true}` report.** It asserts `report_ok(r24)` and that the result
  is not `broken`, and a busy report satisfies both. In its fresh `t4rel` directory nothing holds the lock, so it is
  not ambient today, and mutant 138 still dies through a `broken` result.
  - *Fix:* also assert `r24.get("calls") == 1`, so the case proves that a call actually ran.
- **I2 — on macOS, mutant 138 dies across the suite, not by 4.24 alone.** The suite's temporary directory is under
  `/var` → `/private/var`, so every pass refuses its token. The coordinator says so. On Linux, where the temporary
  directory is not behind a symlink, 4.24 is the case that isolates the relative-path property. This is sound, just
  host-dependent.
- **I3 — stale tokens accumulate without a bound.** Each parent that dies before `end_pass` leaves one 43-byte file
  that nothing ever removes. This is harmless, as stated. Nothing in the module lists the cache directory.

## The round-2 fold, checked against the hunt list

- **Token handoff.**
  - A direct invocation without a token, or with a token file outside the resolved cache directory, is CannotRun
    before any call (4.23).
  - `token_dir` resolves the directory on both sides. `mkstemp` in that directory returns an absolute name, and
    the child's `abspath(token).parent.resolve()` equals it, whether `--out` is relative or not. The child inherits
    the parent's cwd through `Popen`.
  - The comparison uses `secrets.compare_digest` on bytes. The file is unlinked before stdin is read, so a token
    is used once.
  - Concurrent Refreshes each make their own token. The second pass claims its token, then reads `busy` at the
    `flock`. No legitimate pass refuses.
  - The write sits inside the cleanup scope (P27). The only path that leaves a token is the parent dying, which is
    I3.
- **report_ok.** I checked each relation against `title_sections`:
  - `new` is `started - len(failed)`, so `new + failed == calls` holds.
  - `why` IS the `failed` dict, so `len(why) == failed` holds.
  - A stop reason is set only with the queue non-empty. Its condition persists, because `started`, `failed` and the
    clock only grow, so no later pop happens. That gives pending > 0 exactly when there is a stop reason.
  - `failures` is set only once `len(failed) >= TITLE_FAIL_STOP`.

  The property probe confirms all of this: 0 of 400 real reports were rejected. P26's five bad reports each break
  exactly one relation, given `ok13` (1 new, 1 call, no failure), so mutants 140–143 each die for their own reason.
- **`_read_call`.** Stderr goes to DEVNULL, so the call cannot deadlock on it. The `select` loop keeps
  `give_up`. The final `wait` is bounded by the time that remains. Every exception is caught in `call_model`, which
  kills the call and reaps it within KILL_DRAIN.
- **`--title-end`.**
  - nan, inf or a missing end is CannotRun, rc 2, before any call (4.25; mutant 139).
  - A finite end in the past clamps the deadline to 0 (`max(0.0, …)`), so no call starts.
  - A future or skewed end is clamped by `min` to the child's own deadline, so at worst the pre-r1 behaviour
    returns. That case is bounded by `read_pass`'s monotonic limit, which reports `{"limit": true}`.
  - The time from `began` to the clamp is subtracted twice. That only shortens the window, in the safe direction.
- **SIGCHLD and a later busy round.** Unchanged by the r2 fold, and both are still correct: `pass_main` restores
  SIG_DFL first, `start_pass` refuses an ignoring parent, and a later busy round keeps the earlier totals and
  says so.

No BLOCKER, High or Medium. The three Lows are wording and placement of a bound that is itself honest.

VERDICT: CONVERGED
