# Round 1 — `explain-w1-s6` — coordinator — seed checked against the composer, fresh-project root created, real half keyed on this repository

Subject: slice S6 of `docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md` (plan Tasks 8, 9 and 10: rc 4 means
NOT RUN; the repo-reading cases split into a fixture half and a real half; a project's pages live in its own
`docs/explainers`, its first page composed from a shipped seed — backlog #762), PR #674, branch
`explain-w1-s6-fresh-repo`. Reviewed head 7c7c0fd2.

- Codex: `docs/reviews/codex/explain-w1-s6-r1-codex.md`. 2 High, 3 Medium (C1–C5, numbered in the order written). NOT CONVERGED.
- Claude: `docs/reviews/claude/explain-w1-s6-r1-claude.md`. 2 High, 1 Medium, 3 Low (F1–F6). NOT CONVERGED.

The halves agree on four defects (C1 = F3, C2 = F2, C3 = F1, C4 = F4); each pair is one finding below, at the higher
severity of the two.

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w1-s6
halves:
  codex: ran
  claude: ran
findings:
  - {id: C1+F3, severity: High, aim: instrument, fix_induced: false, component: brief-compose-seed-current, disposition: fixed}
  - {id: C2+F2, severity: High, aim: deliverable, fix_induced: false, component: page-root-first-compose, disposition: fixed}
  - {id: C3+F1, severity: High, aim: instrument, fix_induced: false, component: real-half-detection, disposition: fixed}
  - {id: C4+F4, severity: Medium, aim: instrument, fix_induced: false, component: reference-namespace-not-prose, disposition: fixed}
  - {id: F4b, severity: Low, aim: deliverable, fix_induced: false, component: seed-internal-references, disposition: filed}
  - {id: C5, severity: Medium, aim: instrument, fix_induced: false, component: check-explain-wave1-run, disposition: refuted}
  - {id: F5, severity: Low, aim: instrument, fix_induced: false, component: mutation-harness-rc4, disposition: fixed}
  - {id: F6, severity: Low, aim: instrument, fix_induced: false, component: expected-mutations-pin-comment, disposition: refuted}
```

**C1+F3 (High): "the seed is current" was an identity.** It composed a page FROM the seed and compared that page's
tray back to the seed, so a seed left behind by a tray change in this repository passed. Now the other operand is
independent of the seed: the tray this composer emits from this repository's newest tray-bearing page (newest by
NAME, since a fresh checkout gives every file one mtime). Outside this repository the case is NOT RUN; inside it a
missing page set fails. Measured in a `git archive` copy with the seed's `#qbox{width:100%` edited to `99%`:
- at 7c7c0fd2 the suite passes 272/272, because the identity cannot see the drift;
- at the fold it fails 271/272, on this case alone.

The mutation harness mutates scripts only, never the `.html`, so the manifest witnesses drift by altering the seed's
text where the suite reads it (`_seed_text`). The existing "the composer changes the tray script it emits" mutation is
re-bound to the new case.

**C2+F2 (High): a fresh project could not follow the first-page contract.** `served_root` refused a missing
`docs/explainers`, the contract never said to create it, and target 16's `_env` created it. Two options were weighed:
- **The composer creates the directory. Chosen.** It is the smaller surface: one guarded `mkdir` in one function.
- A `mkdir -p` step in the contract plus a remedy in the refusal. Every reader of the contract, human or agent, would
  have to remember that step.

The composer creates exactly `<cwd>/docs/explainers` and nothing else. Any other missing root, a typo one letter off
included, is still refused with the sentence naming `EXPLAINER_SERVE_ROOT`. The contract (`explainer-delivery.md` §1)
now says so.

Target 16 changes in two places:
- `_env` no longer creates a root given without a port. A port still creates the root, because the server needs it.
- `fetch_page_root` builds the child's environment first, then records `root_before`. `page_root_rule` requires it
  absent.

Red first:
- three `check-explain-wave1` cases fail 83/86 before the fix and pass 86/86 after;
- the brief-compose fresh-project case fails 272/273 before and passes 273/273 after.

`--run --require <CI list>` is rc 0, and `page-root-per-project` is MET with the root absent before the compose.

**C3+F1 (High): the real half decided "this repository" by whether `docs/explainers` exists.** Task 10 gives every
consumer project that directory. The new rule is `fixture_git.is_source_repository`: the tree holds
`docs/marketplace/components.json` as a FILE. That shipping map is never in a shipped set (it does not list itself,
and `wave1_tree` does not copy it). In both `brief-compose` and `ask_answerer`, the real half now takes the project
root and gives:
- in this repository, with an empty or absent page set: `("ran", False)`, a failure, never NOT RUN;
- in a consumer project, whatever pages it holds: NOT RUN.

Each fixture case builds four projects (ours, ours-empty, ours-absent, foreign). The ask_answerer fixture case was red
before the fix (126/128) and green after (128/128); fixture_git's new case was red at 65/66 and green at 66/66.

**C4+F4 (Medium): `NOT_PROSE` exempted every `.html`.** It now names
`.agents/skills/explain-topic/seed-page.html` by exact path. A new case shows another `.html` under `.agents/skills/`
carrying `<p>See #762</p>` is still judged: red at 53/54, green at 54/54. The seed stays exempt.

**F4b (Low), filed as backlog #782.** The seed's internal references (`backlog #105`, `backlog #102`, `PR #283`) come
from the composer's `SHIM` comment, which every composed page embeds, not from the tray. Removing them from the seed
alone breaks its byte-identity with a composed page. Rewording `SHIM` changes every page this repository composes,
which is wider than this fold.

**C5 (Medium): REFUTED.** The three NOT MET targets belong to slices S4 and S5 (PRs #671 and #673, not merged):
- `closure-generator`
- `closure-runner`
- `generator-suite-without-hook`

CI runs `--run --require <list>`, and that is rc 0 here, measured at the fold.

**F5 (Low): a mutant whose suite exits 4 was reported SURVIVED.** `run_mutations` now handles `rc == NOT_RUN_RC` the
way it handles rc 2. The mutant is NOT CHECKED, red, `measured: False`, and the report names the count. It is never
re-run and never called SURVIVED. The new case, modelled on "exits three", was red at 507/508 and is green at 508/508.

**F6 (Low): REFUTED.** The pin comment already carries both steps, `133 -> 137 (… Task 10 …); 130 -> 133 (… Task 9 …)`.
The finding read a truncated line. The pins move again in this fold, each with its reason.

Mutations: 10 new entries, plus re-bound anchors and expects renamed to the cases they now name. Every anchor in every
manifest resolves exactly once, and no manifest repeats an edit-anchor tuple. Each of the 19 new or re-bound entries
was run in a `git archive` copy and KILLED by the case it names. One finding came out of that run: the ask_answerer
fixture copied a hard-coded page name, so "the fixture half reads the repository's page" crashed the suite with no
`[FAIL]` line. The fixture now copies the page beside the chosen fragment, and the kill is visible (5f768fd4). Four
entries repeated an earlier entry's anchors, and `check-plan-code` refused them. They were re-anchored and re-killed.
Pins: brief-compose 137 → 140, ask_answerer 60 → 61, fixture_git 28 → 30, check-explain-wave1 22 → 24,
check-reference-namespace 24 → 25, check-plan-code 372 → 373. One `sweep-growth.jsonl` row prices them.

Next: round 2, one half by alternation (Claude), the other `REVIEW GAP: codex — alternation`.
