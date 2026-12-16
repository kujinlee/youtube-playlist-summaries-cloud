# Round 1 — `titles-s2` (backlog #967 slice S2, plan Tasks 4–5) — coordinator — folded

Both halves ran on head `4e4fe77ec`. Codex: NOT CONVERGED (1 High, 2 Medium, 1 Low). Claude: CONVERGED (4 Low,
2 Info). Every finding is dispositioned below. The round-2 review reads the fold.

```yaml
round: 1
fixes_nontrivial: true
subject: titles-s2
halves:
  claude: ran
  codex: ran
findings:
  - {id: R1-CX-H1, severity: High, aim: deliverable, fix_induced: false, component: titles-pass, disposition: fixed}
  - {id: R1-CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: titles-pass, disposition: fixed}
  - {id: R1-CX-M2, severity: Medium, aim: deliverable, fix_induced: false, component: titles-call, disposition: fixed}
  - {id: R1-CX-L1, severity: Low, aim: instrument, fix_induced: false, component: titles-pass, disposition: fixed}
  - {id: R1-CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: titles-pass, disposition: fixed}
  - {id: R1-CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: titles-pass, disposition: fixed}
  - {id: R1-CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: titles-page, disposition: fixed}
  - {id: R1-CL-L4, severity: Low, aim: deliverable, fix_induced: false, component: titles-rounds, disposition: fixed}
  - {id: R1-CL-I1, severity: Info, aim: deliverable, fix_induced: false, component: titles-page, disposition: fixed}
  - {id: R1-CL-I2, severity: Info, aim: deliverable, fix_induced: false, component: titles-pass, disposition: declined}
```

This is round 1, so no finding was caused by an earlier fold (`fix_induced: false` throughout). Every fix is in
`scripts/transcript_browser.py`. The self-test now has 138 cases (it had 130), and all 138 pass.

**How "red without the change" was shown.** Each new case was written after its fix. The evidence that it goes red
without the fix is the case's mutant: a mutant that reverts the fix, run on a scratch copy of `scripts/` outside the
repository, with the full self-test. The fold added or re-bound 22 manifest entries:

- 13 new entries (manifest indices 125–137);
- re-bound or renamed: 51, 54, 71, 72, 73, 80, 97 and 106;
- replaced: 102.

All 22 were KILLED, each by the case it names. `--allow-long-local` was not used, and no full sweep was run. The
manifest has 138 entries, and the pin in `expected_mutations.py` is also 138. Every anchor resolves exactly once.

- **CX-H1 — `--title-pass` could be run by hand.** `start_pass` now writes a one-use random token to
  `.title-pass.*.token` in the cache directory. It passes the file name as `--title-token` and the token text on
  the child's stdin. `_claim_token` reads the file and unlinks it, then compares the two with `compare_digest`.
  A missing, foreign, used or mismatched token is CANNOT RUN (rc 2), and the refusal comes before the lock and
  before any call. The lock was not used here: it would have made a hand-run pass look the same as `busy`.
  - Case **4.23**: a pass started by hand as its own group's leader, with titling on, and with no token or with a
    forged one. Both give rc 2 and start no call. The forged file is consumed. A normal pass leaves no token file.
  - Mutants: the claim removed; the comparison removed. Both are killed by 4.23.
  - BOUND, stated in `_claim_token`: a process of the same user can read the cache directory and forge a token.
    That user can also run the model directly.
- **CX-M1 — the report's shape.** `report_ok` accepts exactly `{"busy": true}`, or exactly the REPORT_KEYS:
  - each value of its type, and never a bool;
  - counts are not negative;
  - `stop` is one of STOPS;
  - `why` maps a string to a string.

  Anything else is `{"broken": rc, "shape": True}`, and the page says "its report was not the shape a pass prints".
  - Case **P21** has 11 bad reports. `{}` is one of them.
  - Mutants: the check removed; a negative count accepted; an extra key accepted. All are killed by P21.
- **CX-M2 — the model call's stdout had no byte cap.** `communicate` is replaced by `_read_call`. It uses select
  and `os.read` up to CALL_OUT_MAX (1 MiB), and feeds stdin from a daemon thread. Past the cap it raises
  TitleFailed "the call printed over N bytes", and the existing `except BaseException` handler kills the child and
  reaps it.
  - Case **2.12**: a fake that prints 3 MiB and then sleeps is TitleFailed in under 10 s, against a timeout of
    20 s, and is `-SIGKILL`.
  - Mutant: the cap check removed. Killed by 2.12. Mutant 72 is now also killed by 2.12.
- **CX-L1 + CL-L2 — the limit had no margin, and its mutant died on a literal.** The parent now computes the
  child's wall-clock end, `child_end = began + limit - call timeout - KILL_DRAIN - TITLE_END_MARGIN (3 s)`, and
  passes it as `--title-end`. The child starts no call after that end.
  - Case **P20**: every call hangs. With a call timeout of 10 s and a limit of 19 s, the pass REPORTS
    `stop: deadline` inside 19 s, never `limit`. `child_end` is checked at two separate inputs.
  - Case **P25**: the end that `start_pass` hands its child is the `child_end` of its OWN limit, at the default and
    at 60 s.
  - Case **4.21** now also shows that a 1 s limit reaches both the read and the child.
  - Mutation 102 is REPLACED. It now drops the timeout from `child_end`. The run showed that the mutated pass goes
    past 19 s, so it dies on the behaviour as well as on the arithmetic. New mutants: the child ignores `end`
    (P20 and 4.21); `start_pass` passes the default limit (P25).
- **CL-L1 — an inherited `SIGCHLD = SIG_IGN`.** There are three parts:
  - `start_pass` refuses to start a pass, with CannotRun, when this process ignores SIGCHLD, so a refresh answers
    500 and says why. The CLI's `--title-rounds` resets the signal to SIG_DFL itself.
  - The pass child resets the signal to SIG_DFL as its first act.
  - `_exited` turns ChildProcessError into UnreadExit, which `read_pass` reports as
    `{"broken": None, "unread": True}`: "its exit could not be read". It is never read as a clean exit.

  Case **P22** has three mutants, one for each part, and all three are killed. MEASURED 12-15 on macOS: an ignored
  SIGCHLD passes across exec, but its auto-reap does not. So on macOS the liar fake's exit 2 is read even without
  the child's reset, and the first run of the reset mutant SURVIVED. P22 now also asserts the handler directly, as
  SIG_DFL after the child entry point runs, and that assertion is red on any platform. Linux auto-reaps, so there
  the liar part of the case is red as well.
- **CL-L3 — "0 new" after a pass that ended without a report.** `new` is now `None` when there is a report but no
  `new` in it. The header says "new: unknown".
  - Case **P23**: after `limit` and after `broken`, `new` is `None` and the header says "new: unknown". With no pass
    at all, it is 0.
  - Mutant: a default of 0. Killed by P23.
- **CL-L4 — a later busy round threw away the earlier rounds.** Only a FIRST busy round is `busy` (rc 2). A later
  one ends the rounds and keeps the earlier totals, and the note says "a later round found a title pass already
  running and stopped". The page is built, and rc is 0.
  - Case **P24**.
  - Mutant: the branch removed. Killed by P24. Mutation 97 is re-bound to the new loop variable.
- **CL-I1 — the setting's scope.** `titles_how` now says that the switch turns titling on for every page in that
  directory, and that those pages share one title cache. This is a text change only; no case asserts the new
  clause.
- **CL-I2 — orphans when the parent dies mid-pass.** Declined, and documented as a BOUND in `pass_main`'s
  docstring. The child does not kill its own group on the way out. If its parent dies before `end_pass`, whatever
  a timed-out call started is left running in the orphaned group. A group kill from the child would kill the child
  itself, before its report and its final save.

**Re-bound for the new code, with the same claim:**

| Entry | Change |
|---|---|
| 51 | the prompt goes to the argv, and stdin is empty through `_read_call` |
| 54 | `start_new_session` added to the call's Popen |
| 71 | the prompt is encoded strictly |
| 72, 73 | their expected case is 2.9, renamed to "the call's read" |
| 80 | a broken pass reads as `{}` |
| 106 | the `None` branch of `pass_note` |

All six rows were run, and every one was killed by the case it names.
