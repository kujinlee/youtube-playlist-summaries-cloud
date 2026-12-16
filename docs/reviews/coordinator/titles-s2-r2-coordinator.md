# Round 2 — `titles-s2` (backlog #967 slice S2, plan Tasks 4–5) — coordinator — folded

Round 2 alternates, so only the Codex half ran, on head `effd20f11`. Codex: NOT CONVERGED (2 High, 2 Medium,
1 Low). Every finding is dispositioned below. The round-3 review reads the fold.

REVIEW GAP: claude — alternation

```yaml
round: 2
fixes_nontrivial: true
subject: titles-s2
halves:
  claude: gap
  codex: ran
findings:
  - {id: R2-CX-H1, severity: High, aim: deliverable, fix_induced: true, component: titles-pass, disposition: fixed}
  - {id: R2-CX-H2, severity: High, aim: deliverable, fix_induced: false, component: titles-pass, disposition: declined}
  - {id: R2-CX-M1, severity: Medium, aim: deliverable, fix_induced: true, component: titles-pass, disposition: fixed}
  - {id: R2-CX-M2, severity: Medium, aim: deliverable, fix_induced: true, component: titles-pass, disposition: fixed}
  - {id: R2-CX-L1, severity: Low, aim: deliverable, fix_induced: true, component: titles-pass, disposition: fixed}
```

Codex marked H1, M1, M2 and L1 as caused by the round-1 fold. H2 is the round-1 H1 defect restated: the attempted
fix did not cause it, so it is `fix_induced: false`. Every fix is in `scripts/transcript_browser.py`. The
self-test now has 142 cases (it had 138), and all 142 pass.

**How "red without the change" was shown.** As in round 1, each new case's evidence is its mutant. The mutant
reverts the fix and runs on a scratch copy of `scripts/` outside the repository, with the full self-test. A
no-mutation baseline of that copy fails only the 9 node/jsdom render cases, because the copy has no
`node_modules`. Every case named below is green in that baseline. The fold added 7 manifest entries (indices
138–144) and re-bound entry 134. All 8 were KILLED, each by the case it names. `--allow-long-local` was not used,
and no full sweep was run. The manifest has 145 entries, and the pin is 145. Every anchor resolves exactly once.

- **H1 — a relative `--out` refused its own token (caused by the r1 fold).** `mkstemp` returns an absolute name,
  while the claim compared it against the relative cache directory. Now `token_dir(out)` is the one place the
  directory is named, and it is RESOLVED. `start_pass` makes the token there, and `_claim_token` accepts a token
  only if the resolved parent of its absolute path is that directory.
  - Case **4.24**: under a temporary cwd, a pass with a relative `--out` claims its token, and its report is in a
    pass's shape, never broken. It leaves no token. `token_dir` gives the same directory for the relative path
    and its absolute form.
  - Mutant 138 restores the unresolved comparison. It is killed by 4.24, and by many other cases as well, because
    the suite's temporary directory is behind macOS's `/var` symlink.
- **H2 — a deliberate caller can forge the token file and stdin. DECLINED, as a stated bound** (in `pass_main`'s
  docstring). The token exists to stop an ACCIDENTAL direct `--title-pass`: a person or a script running the
  internal flag by hand. It cannot stop a deliberate local actor. Anyone who can write a token file into the
  cache directory and the same text to stdin can just as well run the model binary directly, so no in-process
  check raises that bar. The design was kept as it is, not simplified: it is three checks in one function, and
  4.23 and 4.24 both hold.
- **M1 — `report_ok` accepted impossible counts.** It now requires the relations `title_sections` guarantees:
  - `new + failed == calls`, because `new` is `called - len(failed)`;
  - `len(why) == failed`, because `why` is the dict of failures;
  - a stop reason exactly when `pending > 0`, because the loop stops starting calls only with a non-empty queue
    and never shrinks the queue after that;
  - `stop == "failures"` only when `failed >= TITLE_FAIL_STOP`.

  Case **P26** has 5 bad reports. Each one breaks exactly one relation. It also has 3 real ones: an empty pass, a
  deadline pass and a failures pass. Mutants 140–143 each drop one relation, and all four are killed by P26.
  Every real pass in the suite still passes `report_ok`.
- **M2 — `--title-end nan`, inf or a skewed value.** `pass_main` now raises CannotRun, before any call, when `end`
  is missing or not finite. A finite end later than the child's own deadline is clamped by `min(deadline, ...)`,
  so a skewed value cannot lengthen the pass. The parent's `read_pass` limit still bounds the pass from outside.
  - Case **4.25**: nan, inf and a missing end, each with a token that passes. All three are rc 2, name the flag,
    and start no call. Without the fix, nan kept the default deadline and the pass called the model.
  - Mutant 139 accepts a non-finite end, and it is killed by 4.25.
  - Mutant 134 ("the child ignores the end") is re-bound to the new indentation. Still killed by P20.
  - Not done: the monotonic clock shared across processes that Codex suggested. Python leaves the reference point
    of `time.monotonic` undefined between processes. Wall-clock skew is bounded by the clamp and by the parent's
    limit.
- **L1 — a token was left behind when its write failed.** The creation and the write of the token are now inside
  `start_pass`'s cleanup, which removes the token on any failure up to `Popen`.
  - Case **P27**: an `os.fdopen` that fails leaves no token, and the error is raised. Mutant 144 drops the cleanup,
    and it is killed by P27.
  - A stale token, left when the parent dies before `end_pass`, is harmless. Each pass names its own fresh
    `mkstemp` file (O_EXCL, a random name) and reads only the file on its own argv. A later pass therefore neither
    reuses a stale token nor is blocked by it. Claiming a stale token needs its text, which is the H2 bound.
