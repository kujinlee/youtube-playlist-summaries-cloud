# Round 3 — `explain-w2-t11` — coordinator — NOT CONVERGED (Claude half); folded

Subject: explain-plugin wave 2, Task 11 (plan `docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md`). The
Claude half (`docs/reviews/claude/explain-w2-t11-r3-claude.md`) reviewed head `b69f02ce1` and reported NOT CONVERGED:
1 MEDIUM, 2 LOW. The Codex half sat this round out.

REVIEW GAP: codex — alternation (round 1 ran both halves; rounds 2+ alternate)

```yaml
round: 3
fixes_nontrivial: true
subject: explain-w2-t11
halves:
  claude: ran
  codex: gap
findings:
  - {id: CL3-M1, severity: Medium, aim: deliverable, fix_induced: false, component: regen-pages, disposition: fixed}
  - {id: CL3-L1, severity: Low, aim: deliverable, fix_induced: false, component: regen-pages, disposition: fixed}
  - {id: CL3-L2, severity: Low, aim: instrument, fix_induced: false, component: review-docs, disposition: fixed}
```

## Rulings

Every code fix was written test-first, and every new case was seen red on the head's code. Every case that runs the
hook or reads HOME uses a temporary HOME. The owner's `~/explainers` and the real repository were not written.

| Ruling | Findings | What was done, and what was MEASURED |
|---|---|---|
| R1 | CL3-M1 (the project's own missing `docs/explainers` is refused through the runner; the hook's marker cannot be written and every tool call rebuilds) | **FIXED, in two parts.** **Reproduced first** in the reviewer's e2e world (`scratchpad/r3/e2e`, temp HOME, `W/docs/explainers` moved aside, `EXPLAINER_SERVE_ROOT=docs/explainers`): the hook on `docs/backlog.md` gave rc 2 in 46 s, then on `README.md` rc 2 in 51 s, each with `line 210: …/W/docs/explainers/backlog-table.html.failed-for: No such file or directory` and `brief-compose: EXPLAINER_SERVE_ROOT names no directory: …/W/docs/explainers`. **(a) Behaviour 4b through the runner.** New `regen-pages.make_own_root`, called by `launch` when the caller set the variable: it loads brief-compose and asks `served_root` itself (the one rule, not a copy) in the CALLER's cwd. When it returns a root that does not exist, which only its `<cwd>/docs/explainers` exception can do, the root is made before the run, and only for a generator that writes under the served root (`SERVED_ROOT_PAGES`). A root `served_root` refuses is left alone, and the generator refuses it with the same message. **Order:** "only after the page has built" cannot hold through the runner. The generator in the clone refuses a missing root, so the root must exist before the run. A failed run needs it too, because its `.regen-failed` and the hook's `.failed-for` are written there. A failed run therefore leaves an empty project root. A typo is still refused and nothing is made. **Red first:** the new launch case got `[(1, []), (1, []), [], []]` and wanted `[(0, ['docs/explainers', 'docs/explainers/backlog-table.html']), (1, ['docs/explainers']), [], []]`. **(b) A marker with no directory.** The hook can still fail to write its marker when the publish fails before `launch` ran (offline: CANNOT_CHECK, exit 75). `note_failed` now writes `$PAGE.failed-for`. If that fails, it writes `.claude/backlog-table.failed-for` (ALT, which holds the page path and then the signature), which always exists because the hook lives in that directory, and says so on stderr. `stale()` short-circuits on either marker. Success removes both. `.gitignore` names ALT. **Why this route:** it is the smallest one that is correct when nothing can make the root, because state has to live somewhere that exists. A `mkdir` in the hook would be a second place that creates the root. Moving the marker to ALT permanently would change the r1 behaviour-6 case for no gain. **Red first:** the hook case (three calls: backlog edit with publish 75, unrelated edit, backlog edit with publish 0) got `[(2, 1, False, False), (2, 2, False, False), (0, 3, False, False)]` and wanted `[(2, 1, True, True), (0, 1, True, False), (0, 2, False, False)]`: the unrelated edit re-ran the publisher. **Re-measured end to end** with the fix copied into `W` (master unchanged): master good, the hook on `docs/backlog.md` gave rc 0 in 81 s, the page built in `W/docs/explainers`, then `README.md` gave rc 0 in 1 s. Master broken (a `{not json` commit on `B.git`, later reset): rc 2 in 42 s, `docs/explainers` made and holding `backlog-table.html.failed-for` and `.regen-failed`, then two `README.md` calls each gave rc 0 in 0-1 s. |
| R2 | CL3-L1 (T1's "unset stays unset" half cannot fail) | **FIXED.** The probe now prints `UNSET` for an unset variable and `True`/`False` for a set one, and T1 wants `(0, "UNSET")`. The case passes on the head's `launch`, which behaves correctly. Its red is the mutant: `if True:` in place of the guard (now a regen-pages manifest entry) is killed by T1. |
| R3 | CL3-L2 (the r1 doc says `/_stale` goes through `generated_page`) | **CORRECTED HERE; the r1 doc is not edited.** The r1 doc's R2 row says "`mark_pages` and `/_stale` both go through it". That is wrong. `/_stale` reads `target = resolve_page(p, ROOT)` and `rebuild_failed(target)` (`explainer-serve.py`, the `/_stale` handler). `generated_page` is called only by `mark_pages` and by the Refresh timeout. The writer and the reader agree because both land on `abspath(ROOT)/backlog-table.html`. The r3 e2e table shows this for both spellings of the root. A grep of Task 11's added comments (`git diff 12cf07b32..HEAD`) found none that repeat the claim. The comment above `GENERATED_DIR` already says "the READER looks beside the file it serves". |

**Correction to the r1 doc's "Transitional" note.** It called the refusal of a missing `<cwd>/docs/explainers`
transitional. That is false (CL3-M1). The runner's clone is never the caller's cwd, so plan behaviour 4b could not
happen through the runner for any spelling of the root, before or after merge. R1 above fixes it.

## Mutations

| Where | Count | Run (each alone in a `git archive HEAD` copy with this fold's files on top; the named case read off the red lines) |
|---|---|---|
| regen-pages manifest | 86 → 90 | The 4 new entries: `launch` always sets the variable (L1); `make_own_root` never makes the root; makes it for every generator; makes it without asking `served_root`. **All 4 killed, each 165/166 with only its named case red:** always-set → T1 got `((0, 'True'), True, False, (0, 'True'))`; never makes → the M1 launch case got `[(1, []), (1, []), [], []]`; every generator → it got the goals-page probe making `docs/explainers`; without `served_root` → it got the typo `docs/explaners` made and the page built there. |
| hook (by hand; no manifest can host a `.sh`) | 3 | `stale` ignores ALT → got `[(2, 1, True, True), (2, 2, True, True), …]` (the unrelated edit re-ran the publisher); `note_failed` never writes ALT → got `[(2, 1, False, True), (2, 2, False, True), …]`; success keeps ALT → got `[…, (0, 2, True, False)]`. **All 3 killed by the new hook case alone** (165/166). |

## Pins moved

- `check-shipping-sets.py` Phase 6 edge pin: `(458, "fa96baf576e4da67")` → `(459, "f4bbe3d0c54e575b")`. Gained:
  `regen-pages.py` -> `brief-compose.py`, because `make_own_root` loads `served_root` rather than copying it. Lost: 0.
  The case went red in the gate sweep with exactly that one gained edge, and was re-pinned and re-run green (241/241).
- `regen-pages.py` docstring 165 → 167 cases. Manifest count in `expected_mutations.py`: 86 → 90. The
  `check-explain-waves` counts did not move: wave 1 is 18 met, and wave 2 is 10 met with 3 not met. Those 3 belong to
  Tasks 12-14, as at r2.

## Route and bet

**ACCRETE.** The changes are one helper (`make_own_root`) and its call in `launch`, the hook's ALT fallback (one
function, one read, one removal), a probe line, and a `.gitignore` line. None came from an earlier fold: M1 and L1 were
already in the Task 11 build. The decision-log row carrying round 4's bet was appended to
`docs/reviews/decision-scheme/decision-log.jsonl` before round 4.
