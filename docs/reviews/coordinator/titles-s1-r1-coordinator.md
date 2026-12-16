# Round 1 — `titles-s1` (backlog #967 slice S1, plan Tasks 1–3) — coordinator

```yaml
round: 1
fixes_nontrivial: true
subject: titles-s1
halves:
  claude: ran
  codex: ran
findings:
  - {id: R1-CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: titles-key, disposition: fixed}
  - {id: R1-CX-M2, severity: Medium, aim: deliverable, fix_induced: false, component: titles-call, disposition: fixed}
  - {id: R1-CX-L1, severity: Low, aim: deliverable, fix_induced: false, component: titles-pass, disposition: fixed}
  - {id: R1-CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: titles-call, disposition: fixed}
  - {id: R1-CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: titles-pass, disposition: fixed}
  - {id: R1-CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: titles-parse, disposition: fixed}
  - {id: R1-CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: titles-call, disposition: fixed}
  - {id: R1-CL-I3, severity: Info, aim: deliverable, fix_induced: false, component: titles-pass, disposition: fixed}
```

Codex (reviewed `b038123bb`): NOT CONVERGED, 2 Medium and 1 Low. Claude (`24f8c6c39..b038123bb`): NOT CONVERGED,
1 Medium and 3 Low. No finding was caused by an earlier fold, because this is round 1 (`fix_induced: false`
throughout). Every fix is in `scripts/transcript_browser.py`. Each new case was run before its fix and seen RED:
78/84, with the six reds named below. Each mutation is in `scripts/mutations/transcript_browser.json` and is killed
by the case it names.

**How the mutations were run.** `check-plan-code.py --mutate . --only scripts/transcript_browser.py` refused to
run locally: 78 mutations at 11 s each is over the 10-minute local budget. `--allow-long-local` was not used. The
11 entries this fold added or re-bound (8 new, plus 49, 54 and 69) were instead run through the same harness on a
scratch copy of the tree, with its manifest cut to those 11 and its pin to match. All 11 were killed, each by the
case it names. The other 67 entries are unchanged and their anchors resolve (`--anchors`). The full sweep is CI's.

One line per finding. Where the two halves overlap, the fix is folded once.

- **CX-M1 / CL-M1, one root: a lone surrogate (`\ud800`) in transcript JSON.**
  - *Key (CX-M1):* `section_key` now encodes with `surrogatepass`, which is lossless. Text that holds no lone
    surrogate encodes byte-for-byte as before, so every ordinary key is unchanged. Case **1.11** pins the key of an
    ordinary fixture section as a literal hash, taken before the change. Before the fix it was red: `\ud800` and
    `?` gave the same key. Mutation: `surrogatepass` → `replace`.
  - *Call (CL-M1):* the call's `Popen` now uses `encoding="utf-8", errors="replace"` instead of `text=True`. The
    exception handler around `communicate` is now `except BaseException`: it kills the child and reaps it, then
    raises the exception again. Only a timeout becomes `TitleFailed`.
    - Case **2.8**: a section holding `\ud83d` goes through the recording fake, gets the reply, and the child is
      reaped. Before the fix it was red: `UnicodeEncodeError`, child returncode `None`.
    - Case **2.9**: a replaced `communicate` raises a fixture exception. That same exception comes out, and the
      child is `-SIGKILL`. Before the fix it was red: returncode `None`.
    - Three mutations: the strict encoding (killed by 2.8); `except subprocess.TimeoutExpired` (2.9); the re-raise
      removed (2.9).
- **CX-M2:** a run that exits non-zero is now a failure even when it printed a success-shaped result. The reason
  is a fixed sentence, "the call answered but exited N", and the specific reasons for error results are unchanged.
  Case **2.10** uses a fake binary that prints a success and then exits 2. Before the fix it was red: the reply was
  accepted. Mutation: the check is replaced by `if False:`.
- **CX-L1 / CL-L1:** case 3.19 now gives one section an explicit `-05:00` start and expects the independent literal
  `"2026-01-02T17:02:00+00:00"`. The new mutation changes `_utc`'s own body to
  `t.isoformat(timespec="seconds")` and is killed by 3.19 in any timezone. Mutation 69, at the call site, still
  binds and is still killed.
- **CL-L2:** `parse_title_reply` refuses a title or gist that has no letter or digit, giving "the reply's title or
  gist was blank". Case **1.7** gains three replies:
  - the echoed template, `{"title": "...", "gist": "..."}`;
  - a gist of `—`;
  - a title of `...` with a valid gist.

  Before the fix the first two were red: both were accepted. The third was added after the scoped mutation run: the
  mutation that brings back the old `not title` check SURVIVED on the first two, because their gist half caught it.
  It is killed now. Mutation 49 (a blank title accepted) was re-bound to the new line.
- **CL-L3:** fixed rather than stated as a bound, because the change is small. The code checks `p.poll()` when the
  timeout fires and before the kill. A call that had already exited is reported as "the call exited but its output
  stayed open for N s", not as "no answer in N s".
  - Case **2.11**: a fake prints a success and exits, while a grandchild holds its stdout open. The case kills the
    grandchild by its recorded pid. Before the fix it was red: "no answer in 2 s".
  - Mutation: `exited = False`.
- **CL-I3:** the comments that named `run_pass` and `end_pass`, which do not exist in S1, now say what is true in
  S1: the plan's parent is to do this in slice S2, and no code in S1 does it yet. These are the `call_model` and
  `title_sections` docstrings and the `TITLE_PASS_LIMIT` comment.
- **Not acted on, and no finding:**
  - CL-I1: the four divergences were accepted by the reviewer.
  - CL-I2: `pending` counts keys in the report and sections in `title_states`. This is a note for S2, which must
    show `title_states`' count.
  - CL-I4: the checks found sound.

**Ledgers.**
- The mutation pin in `scripts/mutations/expected_mutations.py` goes from 70 to 78.
- The `transcript_browser.py:title_prompt.sec` exemption is removed from `check-fixture-variation.py`. Case 2.8 now
  calls `title_prompt` with a second section, so the exemption was DEAD, and the guard said so.
- The suite now has 84 cases and is re-priced:
  - It ran in 8.07, 7.83 and 7.35 s locally; median 7.83 s × 1.44 = 11.28, rounded up to 12 s.
  - `sweep-costs.json` is updated to match.
  - The `titles-s1-core` growth row is re-stated: (2+78)×12 − (2+44)×3 = 822 s.

**Round 2: Codex** (alternation: Claude authored this fold, so the half that did not author it reviews the delta).
REVIEW GAP: claude — alternation.
