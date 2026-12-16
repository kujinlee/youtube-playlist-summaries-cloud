# Round 3 — `titles-s1` (backlog #967 slice S1, plan Tasks 1–3) — coordinator — NOT CONVERGED; M1 and L1 fixed; THRASHING ARMED

REVIEW GAP: codex — alternation (round 3 runs ONE half; Codex ran round 2).

```yaml
round: 3
fixes_nontrivial: true
subject: titles-s1
halves:
  claude: ran
  codex: gap
findings:
  - {id: R3-CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: titles-call, disposition: fixed}
  - {id: R3-CL-L1, severity: Low, aim: deliverable, fix_induced: true, component: titles-call, disposition: fixed}
```

Claude (reviewed `9710b7d5a`, the round-2 fold, and the whole slice `24f8c6c39..9710b7d5a`): NOT CONVERGED, 1 Medium
and 1 Low, plus three Infos with no change proposed. No BLOCKER. Both fixes are in `scripts/transcript_browser.py`.

## THRASHING — ARMED

The arming condition ([`docs/review-method.md`](../../review-method.md) → *The arming condition — full account*) is
two CONSECUTIVE rounds whose findings were caused by the previous round's own fix, in one component. It is met:

- **Round 2:** R2-CX-L1 (`titles-call`) was caused by the round-1 fold. Its `exited` test came from the r1 L3 fix.
- **Round 3:** R3-CL-L1 (`titles-call`) was caused by the round-2 fold. The `>= 0` line R2-CX-L1 added trusts a
  returncode that CPython sets to 0 when SIGCHLD is ignored.

Both are in `call_model`'s exit/timeout classification: what a call that timed out is SAID to have done. Each fold
narrowed one way that classification can be wrong and opened another. That L1 is a Low about one sentence does not
disarm it. The condition names fix-induced findings, not their severity. Phase 6 is **ARMED**. The coordinator
convenes a Phase 6 architecture review of `call_model`'s exit/timeout classification next. That review asks
whether a redesign removes the class: for example, one reason for a timeout, with no attempt to tell an exit from a
kill.

**The round cap.** A round 4 would be past the cap. From round 4 a finding is FILED, not folded, unless it is a
BLOCKER ([`review-method.md`](../../review-method.md) §0 Q4c).

## The findings

**How the mutations were run.** As in rounds 1 and 2: `--allow-long-local` was not used. The 3 entries this fold
added were run through `check-plan-code.py --mutate . --only scripts/transcript_browser.py` on a scratch copy of the
tree, with its manifest cut to those 3 and its pin to match. Result: 3 killed, 3 attributed to the case each names,
0 survivors. The other 81 entries are unchanged and their anchors resolve (`--anchors`). The full sweep is CI's.

- **R3-CL-M1 — case 2.11 raced its own 2 s timeout under load.** This finding is not fix-induced. The reviewer's
  fix is taken. A `communicate` seam passed through `recorded()` calls `self.wait()` before the REAL
  `communicate(timeout=1)`. The run has then exited before the timeout starts, and only the held pipe is left to
  time out. The real held pipe, the real `communicate` and the real timeout all still run. Only the order is fixed.
  The timeout drops from 2 s to 1 s.
  - **Red first, under load.** The unfixed suite (HEAD `9710b7d5a`, on a scratch copy) was run as six copies at once
    beside 40 busy loops, at load average about 110. All 6 were red, 85/86, each on 2.11.
  - **Green under the same load.** The fixed suite ran the same way, at load average about 121. All 6 were green,
    87/87.
  - **The case still guards what it names.** With both exit checks removed (`exited = False` and the r2 line
    deleted), 2.11, 2.12 and 2.13 all go red (84/87).
  - No manifest entry names 2.11, so no mutation needed re-binding.
- **R3-CL-L1 — under SIGCHLD = SIG_IGN, a killed run read as exited.** This finding is fix-induced. The reviewer
  proposed a bound comment only. The coordinator decided to fix it in code, because the false sentence is the one
  the r1 L3 fold set out to remove.
  - **The fix.** In `call_model`, `blind = signal.getsignal(signal.SIGCHLD) is signal.SIG_IGN`. When `blind`, no
    returncode is trusted, so the timeout reason claims no exit: "no answer in N s, and whether the call exited
    could not be told (SIGCHLD is ignored)". `blind` is checked before `exited`.
  - **A stated bound, in the code comment.** The r1 rule that refuses a non-zero exit (case 2.10) is blind under
    SIG_IGN too. Every run's code reads 0, so a success printed by a run that exited non-zero is taken as a title.
    Nothing in `call_model` can see that exit. S2's parent restoring `SIG_DFL` before it starts a pass child would
    remove both blind spots. That is S2's to decide.
  - **Case 2.14.** It sets the REAL SIGCHLD disposition to SIG_IGN on the main thread, runs the 600 s fake with a 1 s
    timeout, and puts the disposition back in a `finally`. It expects the "could not be told" reason, with the
    returncode reading `[0]`, which shows CPython's substitution. Before the fix it was RED: "the call exited but
    its output stayed open for 1 s", with code 0. That is L1 exactly.
  - **Mutations.** Each is killed by the case it names:
    - `blind = False` (killed by 2.14);
    - `if blind and not exited:`, which lets the untrustworthy returncode decide (killed by 2.14);
    - the test inverted to `is not signal.SIG_IGN` (killed by 2.3, which expects the plain "no answer in 1 s").

**Ledgers.**
- The mutation pin goes from 81 to 84.
- The 87-case suite ran in 8.44, 8.59 and 8.76 s alone. The median is 8.59, and 8.59 × 1.44 = 12.37, which is
  rounded up to 13 s (it was 15). `sweep-costs.json` is updated to match.
- The `titles-s1-core` growth row is re-stated: (2+84)×13 − (2+44)×3 = 980 s (it was 1107).
- The self-test declaration says 87 cases.

**Infos (no change):**
- I1: junk made only of symbols, such as `→`, passes as a title. That is the price of keeping `🚀`.
- I2: `_one_line` drops U+200D, so a joined emoji shows as two separate emoji. This is pre-existing and cosmetic.
- I3: in 2.12's race, "its output stayed open" is true only in the sense that the run was alive until the timeout.
  This is acceptable.
