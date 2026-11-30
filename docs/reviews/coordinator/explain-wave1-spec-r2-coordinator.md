# Round 2 — `explain-wave1-spec` — coordinator — NOT CONVERGED (Codex); folded, 0 new owner forks

Subject: `docs/superpowers/specs/2026-11-29-explain-plugin-wave-1-design.md` (DRAFT) at `fc1bae8d`. Codex ran on that
head (`docs/reviews/codex/explain-wave1-spec-r2-codex.md`, 8 findings, NOT CONVERGED; verdict
`docs/reviews/verdicts/explain-wave1-spec-r2-codex.verdict.json`, `gate_ran: true`).

REVIEW GAP: claude — alternation

```yaml
round: 2
fixes_nontrivial: true
subject: explain-wave1-spec
halves:
  codex: ran
  claude: gap
findings:
  - {id: X1, severity: Blocking, aim: deliverable, fix_induced: false, component: q4-explainers, disposition: fixed}
  - {id: X2, severity: High, aim: deliverable, fix_induced: true, component: q8-rc, disposition: fixed}
  - {id: X3, severity: High, aim: deliverable, fix_induced: true, component: fails-if, disposition: fixed}
  - {id: X4, severity: High, aim: deliverable, fix_induced: true, component: q6-serve-copy, disposition: fixed}
  - {id: X5, severity: High, aim: deliverable, fix_induced: true, component: q1-table, disposition: fixed}
  - {id: X6, severity: High, aim: deliverable, fix_induced: true, component: fails-if, disposition: fixed}
  - {id: X7, severity: High, aim: deliverable, fix_induced: true, component: gate, disposition: fixed}
  - {id: X8, severity: Medium, aim: deliverable, fix_induced: true, component: q7-fixtures, disposition: fixed}
```
**YAML values** follow round 1's convention (`check-review-decision.py:610-615`): Blocking/High/Medium stand for the
review's BLOCKER/MAJOR/MINOR. `fix_induced: true` marks a finding in text round 1's fold wrote (Q6, Q7, Q8 and the
split FAILS IF are all new in `fc1bae8d`); X1 is in Q4, rewritten in round 1, but the conflict it names (shared
`~/explainers` against §2's goal) was latent in the draft, so it is marked false. Components with a fix-induced
finding this round: `fails-if` (X3, X6) twice; every other component once. Round 1 had no fix-induced finding, so no
component has two consecutive fix-induced rounds yet: Phase 6 is not armed.

**Counts.** 8 findings: **1 BLOCKER, 6 MAJOR, 1 MINOR, 0 NIT.** Dispositions: **8 ACCEPTED and fixed in the spec,
0 REJECTED, 0 OWNER FORK.** Two accepted fixes (X1, X4) correct the stated cost of an option the owner still
chooses between; they do not choose it. Codex ids X1–X8 are its findings in file order. Each was verified against
the code or the spec before it was acted on.

## Findings

| Id | Sev | Finding (short) | Verified at | Disposition |
|---|---|---|---|---|
| X1 | BLOCKER | Q4-B (shared `~/explainers`) contradicts §2's goal "nothing else from this repository present", and its acceptance world pointed the symlink into the copy, so a pass would not reproduce the real arrangement | spec §2 (goal), §8 Q4-B as of `fc1bae8d`; `explainer-delivery.md:58-60` (the symlink points at this repo's `docs/explainers/`) | **ACCEPTED**: Q4-B's cost now says it **moves the goal** (§2 would read "nothing else except a shared explainers directory"), and its acceptance world points the symlink at a separate directory standing in for this repository, never into the copy. B stays an option: whether to move the goal is the owner's (dev-process: anything that moves the goal pulls the human in). Recommendation A unchanged |
| X2 | MAJOR | Q8-A demanded rc 4 of every self-test in the acceptance run; one with nothing skipped correctly exits 0 and would fail acceptance | spec §6 step 2 ("every wave-1 script's `--self-test` exits with the rc §8 Q8 assigns"), §8 Q8-A ("requires rc 4"); `fixture_git.py:379` prints a plain pass count and has no NOT RUN path | **ACCEPTED**: §6 step 2 lists each wave-1 script's expected NOT RUN list (`page_chrome`, `page_markup`, `fixture_git`: none, rc 0; `explainer-serve`: absent-generator cases, plus real-page cases under Q7-A; `ask_answerer`, `brief-compose`: real-page cases under Q7-A). Q8-A now requires rc 4 only where the list is non-empty |
| X3 | MAJOR | The regression guard "a body with an extra argument gets the 400" is false today: extra fields are ignored, a valid key with extras reaches the runner | `explainer-serve.py:2465` (`want = payload.get("page")`, nothing else read), `:2466-2470` (400 only when `want` is not a key), `:2491` (argv is `[sys.executable, runner, "--page", want]`) | **ACCEPTED**: split into two guards that are true today. (1) a non-key `page`, a path among them, gets the 400; mutation: pass `page` unchecked. (2) a valid key with extra fields starts the runner with exactly `[python, regen-pages.py, --page, <key>]`; mutation: append a body field to the argv. Refusing extra fields is not required (it would be a behaviour change, not a guard) |
| X4 | MAJOR | §5 says "a cut removes no feature", but Q6-B removes the serve copy from an install | spec §5 opening paragraph; §8 Q6-B; `explainer-serve.py:2070-2072` (`serve_state` → `_regen().serve_copy_path()`), backlog #627 | **ACCEPTED**: Q6-B's cost now states it removes a feature from an install and is therefore an exception to §5's rule, with the visible consequence (a tracked page shows working-tree content, not origin/master's). B stays an option; recommendation A unchanged |
| X5 | MAJOR | Q1-A's trust rule (bare name, resolves under `scripts/`) does not make a value an approved generator: the table could name any script there | spec §8 Q1-A; `explainer-serve.py:2453-2464` (the docstring: "THE ALLOW-LIST IS THE WHOLE SECURITY ARGUMENT"); `check-shipping-sets.py:644-656` reads literals only, so the data file is invisible to the gate | **ACCEPTED**: Q1-A's trust rule adds that the named script must **declare itself the generator of that key** (a marker in its own source, read by the server before it runs it); a table naming a script without the matching marker is refused at start-up. The cost line states the residual: whoever can edit `scripts/` can add a marker, the same trust as editing the server's literal today. Kept inside option A: it is how A is built, not a different choice |
| X6 | MAJOR | FAILS IF lines lack exact results: no HTTP status or line for the missing generator, no NOT RUN line or count format, no rc for the closure cases | spec §5 FAILS IF as of `fc1bae8d`; today's statuses `explainer-serve.py:2470` (400), `:2497` (504), `:2502` (500) | **ACCEPTED**: missing generator → **HTTP 404**, first body line exactly `not installed: goals — NOT REBUILT.`, runner not started (404 is distinct from the 400 of an unknown key, the 500 of a failed run and the 504 of a timeout). NOT RUN → one `NOT RUN: <case name> — <absent file>` line per case, then `<N> NOT RUN`; this repository requires `0 NOT RUN`. Closure command → rc 0 only on equality with the declared set, rc 1 with a line per component outside it (today 14 for `skill-explain-topic`) |
| X7 | MAJOR | The gate's FAILS IF has no clean-tree observation: a gate that always reports the gap passes the mutation and rejects every good tree | spec §6 gate; `.github/workflows/ci.yml:958` runs `--closure` on every PR, so master exits 0 today; output format `check-shipping-sets.py:885` (`gap: <f> — in no component and no exclusion`), `:1295` (prefixed with the set's name), `:1309-1310` (`N gaps`, rc 1 if any) | **ACCEPTED**: FAILS IF now requires rc 0 with `0 gaps` on the unmutated tree, and under the mutation rc 1 with the exact line `<wave-1 set name>: gap: scripts/goal-tree.py — in no component and no exclusion` |
| X8 | MINOR | Q7-B ships repository pages with the set, but §3 said only Q6 may add to the 8 components, and done item 1 requires exactly that set | spec §3 ("pending §8 Q6 (which may add a ninth)"), §8 Q7-B; Q4-A also adds a file (the bootstrap) | **ACCEPTED**: §3 now names the three answers that may add files (Q4-A, Q6-C, Q7-B), each joining as a named component that done item 1 measures against; Q7-B's cost says its pages join §3 as an unpriced component |

## §8 after the fold

No question added and none removed: every finding was a defect in text the spec already owns, fixed in place. Q1
(trust rule widened, X5), Q4 (B's cost now states the goal move, X1), Q6 (B's cost now states the feature removal,
X4), Q7 (B's cost now names the set change, X8) and Q8 (A's rc requirement scoped, X2) were edited; recommendations
unchanged. **Q2 (cut C) is untouched**: the owner's H4 answer stands as written, and whether C stays in wave 1
remains the owner's. Round 2 found nothing about C; round 1's two reviews agree on every measured fact in §4.

## Not done in this round

The Claude half sat out for alternation (`REVIEW GAP` above). `check-shipping-sets.py --closure` stays NOT RUN in
this worktree (`node_modules` absent), as §9 says; X7's "master exits 0" rests on CI running it at
`ci.yml:958`, not on a local run.
