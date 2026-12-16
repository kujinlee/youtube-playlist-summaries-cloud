Reviewed head: 9710b7d5af691ba2f421251a13db370f2e78a4aa

# titles-s1 — round 3 — Claude half (backlog #967 S1, plan Tasks 1–3)

Reviewed: first the round-2 fold (`git show 9710b7d5a`), then the whole slice (`24f8c6c39..9710b7d5a`, branch
`titles-s1-core`, 8 commits). I read it against the plan
(`docs/superpowers/plans/2026-12-15-transcript-titles.md`), the round-1 halves, the round-2 Codex half and both
coordinator documents.

**What I ran.** EXECUTED marks a result that was run. Everything else is reasoning.

- `transcript_browser.py --self-test`, alone: 86/86 three times, 8.58 / 8.18 / 8.01 s real (load average 5–12).
  EXECUTED.
- The same suite, SIX copies at once beside 40 busy loops (load average about 130 on 12 cores): **6 of 6 runs red,
  85/86 each, every one on case 2.11**, "got 'no answer in 2 s'". 2.12 and 2.13 were green in all six. EXECUTED.
- `check-sweep-growth.py --base origin/master`: growth 1107.0 s, allowance 1107 s, "OK — covered by the
  allowance". The fork point is `24f8c6c39`. EXECUTED.
- `sweep-costs.py --fit`: FITS, 7428 s against 7980 s, 7% to spare. EXECUTED.
- `check-plan-code.py --self-test`: 658/658. EXECUTED.
- `check-plan-code.py --anchors`: every anchor resolves exactly once, 118 manifests, 9130 entries. EXECUTED.
- The manifest has 81 entries and the pin in `expected_mutations.py` is 81. EXECUTED.
- `check-selftest-counts.py --changed`: one red. It was not this branch's. EXECUTED.
  - `check-stalled-work.py --self-test exited 1`. The run overlapped my loaded runs and a second copy of the same
    check started by another agent (load average about 40).
  - Re-run alone, `check-stalled-work.py --self-test` passes, 346/346. This branch does not touch that script.
  - `check-selftest-counts.py --only transcript_browser.py`: verified (86).
  - I count the `--changed` run as clean for this slice, with that one red recorded as load-induced.

All probes ran on a scratch copy of the tree under the scratchpad (symlinks, with `transcript_browser.py` copied).
No tracked file was edited. No real model was called. No full mutation sweep was run, and `--allow-long-local` was
not used. One git operation changed refs: a `git fetch origin master`, which updated the remote-tracking ref only.

---

## Did the round-2 fold fix R2-CX-L1 and R2-CX-L2?

- **R2-CX-L1: fixed.** After the kill and the reap, `exited = exited or (p.returncode is not None and
  p.returncode >= 0)` (`scripts/transcript_browser.py:473`). Case 2.12 makes the race deterministic. Its seam
  reaps the child inside the first `poll()` and then returns `None`. `send_signal`'s own `poll()` then sees the
  stored code 0 and sends nothing. The result is 0, which counts as an exit. Case 2.13 waits for the fake's own
  SIGTERM before it raises. Neither case depends on timing. Both were green in all six loaded runs.
- **R2-CX-L2: fixed.** `_blank` (`:390-393`) refuses text made only of P/Z/C characters, so `🚀` is kept. See ask 2
  below.

The fold caused one new defect: L1 below.

---

## M1 — Medium — case 2.11 races its own 2 s timeout, and under load it fails every time

**Where:** `scripts/transcript_browser.py:1566-1581` (case 2.11). It predates the round-2 fold: the case came
from the round-1 fold.

**Scenario.** The fake `held` has to start an interpreter, start a grandchild interpreter, write a pid file, print
and exit, all within the real `communicate(timeout=2)`. If it has not exited when the timeout's `poll()` looks,
`call_model` kills it. The kill gives `-SIGKILL`, so the reason is "no answer in 2 s" and the case is red. The
round-2 fold narrowed the window: an exit between the `poll()` and the kill now counts. It did not close the
race, because the fake can still be running at the kill. EXECUTED: six copies at load average about 130 were red
6 of 6. The coordinator saw one red at load average 42. Alone, the case passes.

**Why it matters.** The mutation sweep runs this suite once per mutant, plus a control and a re-control, and runs
shards side by side on small runners. A red control makes the target's sweep red, which here means the nightly
`sweep-red` issue. A red mutant run is counted as a kill that the named case did not make. Nothing in the suite
waits for the state 2.11 asserts. It only hopes the state arrives within 2 s.

**Fix (minimal, deterministic, measured).** Do what 2.12 and 2.13 already do: let a `communicate` seam wait for
the run to EXIT before the real `communicate` starts its timeout. Only the held pipe is then left to time out:

```python
def exited_first(self, input=None, timeout=None):
    self.wait()          # the run has EXITED before the timeout starts; only the held pipe is left
    return real_popen.communicate(self, input, timeout=timeout)
try:
    why11, codes11 = recorded(lambda: title_failed(lambda: call_model("p", binary=held, timeout=1)),
                              communicate=exited_first)
finally:
    ...  # the grandchild kill, unchanged
case("2.11 ...", (why11, codes11), ("the call exited but its output stayed open for 1 s", [0]))
```

The real `communicate`, the real held pipe and the real timeout still run. Only the order is fixed. The timeout
also drops from 2 s to 1 s, which takes about 1 s off every run of the suite (83 runs a sweep). EXECUTED on the
scratch copy:

- alone: 86/86;
- six copies beside 40 busy loops (load average about 104): **6 of 6 green**, where the unfixed suite was 6 of 6
  red;
- with BOTH exit checks removed (`exited = False` and the r2 line deleted): 2.11, 2.12 and 2.13 all go red, so the
  case still guards what it says it guards.

No manifest entry names 2.11 today (`exited = False` was re-pointed to 2.13 in round 2), so no mutation needs
re-binding.

**The other timing cases.** I checked each one. None of them can flake this way:

- **2.3** and **2.9** (a fake that sleeps 600 s, or `communicate` raising at once). The expected outcome is "killed".
  A slow start only makes the fake later, and it is killed whatever it is doing.
- **2.12** and **2.13**: ordered by `wait()` inside the seam.
- The pass cases (3.x): ordered by events, with 10 s and 5 s caps (`gate13`'s `Barrier(timeout=5)`) on in-process
  threads.
- The cases that use the default 45 s timeout: a margin of minutes under any load I produced.

**Caused by the round-2 fold: no** (it narrowed the window).

---

## L1 — Low — when SIGCHLD is ignored, the reap reports a killed run as having exited, so "no answer" is reported as "output stayed open"

**Where:** `scripts/transcript_browser.py:471-473`, the r2 line `exited = exited or (p.returncode is not None and
p.returncode >= 0)`.

**Scenario.** If the process runs with SIGCHLD set to `SIG_IGN` (inherited across `exec`, and not reset by Python),
the kernel reaps the child itself. Then `waitpid` raises `ChildProcessError`, and CPython's
`Popen._try_wait` / `_internal_poll` record **0** for any child they can no longer wait for. EXECUTED (Python
3.14.4): with `signal.signal(SIGCHLD, SIG_IGN)`, `Popen(['sleep','30'])` has `poll()` None, and after `kill()` and
`wait()` its returncode is **0**. So every run killed at its timeout passes the new `>= 0` test and is reported as
"the call exited but its output stayed open for 45 s". That is the false diagnosis the r1 L3 fold set out to
remove, reached from the other side. The pre-fold `poll()` is not affected, because WNOHANG on a running child
still gives None.

This repository already treats an inherited `SIG_IGN` as a real condition: `scripts/explainer-serve.py:9884`
(backlog #861 r1, R1-3) tests for it. S2's parent, the long-lived page server, is the kind of process that would
pass it down.

**Effect.** Only the reason sentence is wrong. The call is still TitleFailed and is not cached. The same condition
also makes `p.returncode` 0 on the success path, so the r1 rule that refuses a non-zero exit (case 2.10) cannot
see an exit code there. That part is pre-existing.

**Fix.** Do not add more machinery. The reason sentence cannot be made exact without one, and it is only a
sentence. Write the bound into the comment at `:471`: "Under an inherited SIGCHLD = SIG_IGN, CPython reports 0 for
a child it could not wait for, so a killed run reads as exited, and a non-zero exit reads as 0. The call is
TitleFailed either way." Optionally, the S2 parent can restore `SIG_DFL` for SIGCHLD before it starts a pass
child.

**Caused by the round-2 fold: yes.** For the coordinator: round 2's findings were also fix-induced, and this one
is in the same component (`titles-call`). The arming condition in `docs/dev-process.md` is two consecutive rounds
whose findings came from the previous round's fix, so it may now be met. It is a Low about a diagnostic sentence,
and its fix is one comment line. Your answer in the round document should weigh that against redesigning the
reason classifier.

---

## Ask 2: is refusing P/Z/C-only text right?

Yes. I found no real title that it wrongly refuses. What it refuses: `...`, `…`, `—`, `-`, `?`, `!!!`, `**`, `##`,
`。` and the empty string. None of these is a title. Letters and digits of any script are kept (Nd, Lo).
Everything in S is kept: emoji (So), `$` (Sc), `+ = | ~ → <>` (Sm) and `^ \`` (Sk).

**I1 (Info) — junk made only of symbols passes.** `→`, `+` and `|` are accepted as titles. That is the price of
keeping `🚀`, and it is Low-value junk rather than misleading text. I propose no change.

**I2 (Info) — pre-existing, `_one_line`.** U+200D ZERO WIDTH JOINER is Cf, so it is not printable and is dropped.
A joined emoji such as `👨‍💻` then shows as two separate emoji. This is cosmetic and not part of this fold.

The coordinator stated that Z and C "cannot change a verdict today", because `_one_line` strips them first. I
checked this and it is correct. Non-ASCII spaces such as NBSP pass `isspace`, become a space under `\s+`, and are
then stripped.

## Ask 3: after SIGKILL, can the code be >= 0 on any path?

There is one path: L1 (SIGCHLD ignored, so CPython substitutes 0). Every other path stays negative or `None`:

- SIGKILL cannot be caught.
- `argv[0]` is the binary itself, with no shell wrapper, so the kill reaches the run.
- A child already dead before the kill keeps its own code. `send_signal` polls first and sends nothing.
- A child in uninterruptible sleep outlasts `KILL_DRAIN`, so its code stays `None` and `exited` stays false. That is
  correct: it did not exit.

**I3 (Info).** In 2.12's race, the run ends just after the timeout and nothing holds its output. The sentence "its
output stayed open" is then true only in the sense that the run was alive until the timeout. This is acceptable,
and I do not want a third reason.

## The whole slice

I re-read `title_sections`, `title_states`, `call_model` and the parser against round 1's I4 list. I found nothing
new beyond the above. The pass's single loop on the calling thread, the cache filed under the key, and the
fail-stop and deadline accounting are unchanged since round 1 and still hold.

## Ledgers (ask 4)

They agree with each other:

- The pin is 81, and the manifest has 81 entries.
- `sweep-costs.json` has 15/15/15 and 81 mutations.
- The growth row is (2+81)×15 − (2+44)×3 = 1107. This matches what `check-sweep-growth` computes.
- `--fit` FITS.

If M1's fix is taken, the suite gets about 1 s faster, so the 15 s price stays a safe over-estimate and needs no
change.

---

## Verdict

One Medium (M1: case 2.11 races its own timeout, reproduced red 6 of 6 under load). It has a measured
deterministic fix that turned those six runs green. M1 was not caused by the round-2 fold.

One Low (L1: an inherited SIGCHLD = SIG_IGN makes a killed run read as exited). It was caused by the round-2 fold.
The fix is a bound comment.

Three Infos.

VERDICT: NOT CONVERGED
