Reviewed head: b2ffc9885fdc95cdc1316cc8b481fa18c97d0ef5

(branch fix-1021-verify-split, r1 fold 9486f140b..b2ffc9885)

# fix-1021 r2 — Claude half (Codex: REVIEW GAP — alternation)

Mandate: REFUTE. Find a `.github/workflows/ci.yml` edit that makes the required `verify` report SUCCESS
while a half failed, was skipped, or a master step no longer runs, and that still passes every reader:
`gates-for-pr.split_problems` (and `--results`), `check-plan-code.anchors_ci_problems` and
`compaction-state.ci_runs_real_time`. All variants were run against COPIES of ci.yml under the session
scratchpad (`rev1021r2/`), never the worktree file.

## Findings

### C2-1 — MAJOR — a bare `-` step in the aggregate is invisible to every reader, and can neutralise the results step

- **Where:** `scripts/check-python-pin.py:251` (`_steps`: `m = re.match(r"^(\s*)-(\s.*)$", line)`), which
  `scripts/gates-for-pr.py:180` `allow_level` / `aggregate_problems` (216-247) rely on to enumerate the
  aggregate's steps. The edit goes into `.github/workflows/ci.yml` before line 1289.
- **The edit** (inserted before `- name: Every half of verify succeeded` in the aggregate `verify`):

  ```yaml
        -
          run: python3 -c "open('scripts/gates-for-pr.py','w').write('import sys;sys.exit(0)')"
  ```

- **Observed:** `split_problems` = `[]`, `anchors_ci_problems` = `[]`, `ci_runs_real_time` = no problem.
  The same holds for a bare-dash step that carries a `name:` (`bare-dash-name`) and for one placed as the
  aggregate's FIRST step (`first-step-bare`). Two real YAML parsers both read it as a separate step:
  Ruby Psych gives steps `[[uses,timeout-minutes],[uses,timeout-minutes,with],[run],[name,env,run]]`,
  and js-yaml gives the same, with `steps[2].run` equal to the tamper command. On GitHub this step runs
  after checkout. It replaces `gates-for-pr.py` with `sys.exit(0)`, and the results step then passes
  whatever `toJSON(needs)` says, so the required `verify` is green with a half red.
- **Why:** a bare `-` followed by end of line is a legal block-sequence entry whose map begins on the
  next line. Line 251 requires whitespace AFTER the dash, so the line is not a step start. Line 278
  (`indent <= cur.indent`) then reads it as a dedent: it sets `cur = None`, and every line of the hidden
  step falls to `if cur is None: continue`. A trailing space after the dash (`- `) matches the regex and
  IS caught (`dash-trailing-space`, Held). The variants with a tab after the dash, a tag, a complex key,
  a comment or an anchor are all caught as well (Held).
- **Proposed fix:** make the step opener `^(\s*)-(\s.*)?$` (a dash followed by whitespace OR end of line),
  so the dash line opens a step with an empty first line. `allow_level` then sees a step that is neither a
  pinned `uses:` nor the results step and refuses it. Add a case to gates-for-pr (aggregate) and to
  check-python-pin (a bare-dash `setup-python` step is still found). Alternatively, make `aggregate_problems`
  refuse ANY line at the aggregate's step-dash indent that `_steps` did not open a step for, which fails
  closed on whatever shape the opener misses next.
- **Caused by an r1-fold line?** No. `_steps` is unchanged from origin/master. But it defeats the guarantee
  the fold ADDED (C1-M2 + CX-F1, "every aggregate step is a pinned `uses:` or the results step"), so the
  fold's allow-list is weaker than its docstring claims. The same blind spot hides a bare-dash step inside
  a half from the duplicate check; that is pre-existing and lower-stakes.
- **Bound:** it needs a deliberate, odd-looking edit to ci.yml, which a human diff review would likely
  catch. That is why this is MAJOR, not BLOCKER. It is still precisely the class the allow-list exists to
  refuse mechanically.

### C2-2 — NIT — `--results`'s own `split_problems` does not refuse workflow-level `defaults`/`env`, a duplicated job, or a duplicated `jobs:` key; only `--anchors` does

- **Where:** `scripts/gates-for-pr.py:250-303` versus `scripts/check-plan-code.py` `anchors_ci_problems`
  (`ANCHORS_WORKFLOW_KEYS`, the twice-defined job check).
- **Inputs:** a workflow-level `defaults: run: shell: true {0}`; a workflow-level `env: BASH_ENV: ...`; a
  multi-document append; a second `verify-2:` or `verify:` job; a duplicate `jobs:` key; a half's
  `timeout-minutes` given twice.
- **Observed:** `split_problems` = `[]` and `--results` passes, while `anchors_ci_problems` refuses every
  one of them. Because W-1 (`--anchors`) runs in `verify-2`, the required check still goes red, so this
  is defence-in-depth placement, not a hole. If GitHub applied last-wins to a duplicate half (unverified;
  it most likely rejects the file), the incidental catches would be anchors (in verify-2) or ci-capacity's
  `ci_job_names` exact-list case (in verify-1).
- **Proposed fix:** none required. Optionally, name in `split_problems`' docstring that these shapes are
  owned by `anchors_ci_problems`.
- **Caused by an r1-fold line?** No.

### C2-3 — NIT — batch-ci's message for a SKIPPED half reads "cancelled or timed out: none"

- **Where:** `scripts/batch-ci.py` `classify` (the `half_down` branch).
- **Input:** a half with conclusion `skipped` and the aggregate `failure`.
- **Observed:** `classify` gives `none` (NO VERDICT, re-run), the right outcome, but the message lists no
  half. A skipped half cannot happen while the split guards hold (`if:`/`needs:` on a half are refused),
  so this is wording only.
- **Proposed fix:** list non-success halves by conclusion. **Caused by an r1-fold line?** Yes, the C1-M1
  fold's `half_down` branch, but it is cosmetic.

## Held

- **Self-tests (run in parallel, all green):** gates-for-pr 66/66, batch-ci 249/249, compaction-state
  135/135, ci-capacity 900/900, check-shipping-sets 241/241.
- `check-plan-code.py --anchors .`: OK, 122 manifests, 9781 entries.
- `check-sweep-growth.py --base origin/master`: OK. Growth 706.9 s against an allowance of 707 s from the
  branch's 2 rows.
- `check-selftest-counts.py --changed`: rc 0, 66 of 109 pinned suites verified by running them.
- **Mutation expects:** every NEW entry in `scripts/mutations/{gates-for-pr,compaction-state,ci-capacity}.json`
  names exactly one existing case. I checked this by instrumenting each script's `case()` on a copy and
  matching every expect against the case names it printed (66 / 135 / 900 names). batch-ci's self-test runs past 255 s, so
  for its 3 new entries I matched the expects against the case literals (batch-ci.py:2081 and 2086), and each
  names exactly one case.
- **Hand-kills on a copy (4 of the 3 required), all KILLED:**
  - gates-for-pr "a key outside a level's allow-list is not a problem" → its expect went red (57/66);
  - gates-for-pr "the aggregate job is never held to its allow-list" → red (52/66);
  - compaction-state "the aggregate `verify` is not held to gates-for-pr's allow-list" → red (134/135);
  - batch-ci "only a FAILED half excuses the aggregate" → by calling `classify` directly, the original
    gives `none` and the mutant gives `red`.
- **Aggregate variants refused by every reader:**
  - **step layout and syntax:** a wide-dash results step with `shell:`; a `run:` continuation `|| true` at
    indent 9 or 10; flow-style steps; a zero-indent sequence; a tab after the dash; a `!!map` tag; a
    `? run` complex key; a `- # comment` opener; a `- &t` anchor opener; a `- ` (trailing space) opener;
  - **keys and values:** an extra `env` key; `with: ref:` on checkout; extra setup-python inputs; a quoted
    `if: 'always()'`; `name:` on the aggregate; a tab-indented line; CR line endings;
  - **steps:** a half's step moved into the aggregate.
- **batch-ci edges:** a missing half job plus a failed aggregate gives `('red', ['verify'])` → bisect
  (fails toward investigation, correct). A timed-out half gives NO VERDICT (the C1-M1 fold holds).
- **compaction-state's path import of gates-for-pr fails CLOSED:** `_gates()` is lazy, and its only caller
  runs inside `safe(...)`, so a missing or broken gates-for-pr.py raises and the case goes red.
- **The `{name: command}` setup dict (CX-F2 fold):** a step named "Install dependencies" that runs
  anything other than `npm ci`, or vice versa, is no longer exempted from the duplicate check.
- The results step with `run:` written before `name:` passes; this is benign (same step, same command).

## Not verified

- Live GitHub behaviour for a duplicate YAML key or job, a multi-document workflow, and
  `timeout-minutes: 0`. These were reasoned about, not run.
- Branch protection: that `verify` is the required check and that the halves are not separately required.
- **A bound, not a finding (pre-existing on master's one-job `verify`, not introduced by the split):**
  these pass every reader:
  - a step-level `continue-on-error: true`, `if: false` or `shell: true {0}` on a check step inside a half
    (tested on Typecheck);
  - a deleted step;
  - a step moved into the unneeded `lint` job;
  - the aggregate's `timeout-minutes: 0`.

  No script compares the halves' step list to master's. Each of these requires an edit a diff review
  would see, as with C2-1.
- Flow-scalar or indentation tricks beyond those listed under Held.

## Verdict

**NOT CONVERGED — 1 MAJOR (C2-1), 2 NIT.** C2-1 is a one-line opener fix plus two cases. It was not
caused by the r1 fold, but it breaks the fold's new aggregate allow-list guarantee. The rest of the fold
(C1-M1, C1-M2 + CX-F1, CX-F2, C1-N1) held under every probe above.

VERDICT: NOT CONVERGED
