# Round 1 — `explain-w1-task1` — coordinator — NOT CONVERGED (both halves); folded

Subject: plan Task 1 of `docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md` (backlog #762). It covers
`scripts/check-explain-wave1.py` and the `file_edges` closure added to `scripts/check-shipping-sets.py`. The reviewed
head is `9cc227ad`, and the fold is on branch `explain-w1-s1-instruments` (draft PR #664). The approved spec is
`docs/superpowers/specs/2026-11-29-explain-plugin-wave-1-design.md`.

The two halves:
- Codex: `docs/reviews/codex/explain-w1-task1-r1-codex.md`. 0 BLOCKER, 3 MAJOR (C1, C2, and the loosening check on
  `38216d77a072`, numbered C3 here). NOT CONVERGED.
- Claude: `docs/reviews/claude/explain-w1-task1-r1-claude.md`. 2 MAJOR, 1 MINOR, 3 NIT. NOT CONVERGED.

Round 1 runs both halves. The coordinator adds one finding, CI1: PR #664's CI red at `9cc227ad`, which neither half
reported. **One finding is refuted (C3) and one is declined (N4), each with its evidence below. Every other finding
held and is fixed.**

The brief uses its own ids for the Claude half. In this doc the Claude half keeps its own ids, and the brief's ids map
to them like this:
- the brief's m1 is N1;
- the brief's n1 is N2;
- the brief's n2 is N3;
- the brief's n3 is N4.

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w1-task1
halves:
  codex: ran
  claude: ran
findings:
  - {id: C1, severity: High, aim: instrument, fix_induced: false, component: server-suite-target, disposition: fixed}
  - {id: C2, severity: High, aim: instrument, fix_induced: false, component: get-root-target, disposition: fixed}
  - {id: C3, severity: High, aim: instrument, fix_induced: false, component: closure-edge-pin, disposition: refuted}
  - {id: M1, severity: High, aim: instrument, fix_induced: false, component: stop-under-bad-target, disposition: fixed}
  - {id: M2, severity: High, aim: instrument, fix_induced: false, component: refresh-target, disposition: fixed}
  - {id: N1, severity: Medium, aim: instrument, fix_induced: false, component: closure, disposition: fixed}
  - {id: N2, severity: Low, aim: instrument, fix_induced: false, component: harness, disposition: fixed}
  - {id: N3, severity: Low, aim: instrument, fix_induced: false, component: stop-under-bad-target, disposition: fixed}
  - {id: N4, severity: Low, aim: instrument, fix_induced: false, component: closure-skill-target, disposition: declined}
  - {id: CI1, severity: High, aim: instrument, fix_induced: false, component: sweep-cost-table, disposition: fixed}
```

**Counts.** 10 findings: **6 MAJOR (C1, C2, C3, M1, M2, and CI1, the CI red), 1 MINOR, 3 NIT.** 8 are fixed, 1 is
refuted, 1 is declined and 0 are filed.

## Findings

| Id | Sev | Finding | Verified at | Disposition |
|---|---|---|---|---|
| C1 | MAJOR | `server-suite-wave1-only` read rc 0 with no output as every case run | At `9cc227ad`, the rule at `:294` tested only rc and the absence of `NOT RUN:` / `[FAIL]` / `Traceback`. The real server prints `self-test: {ok}/{len(cases)} passed` (`explainer-serve.py:6168`). The stand-in printed nothing that was required | **Fixed.** `wave1_suite_rule` (`check-explain-wave1.py:308`) now also requires the last non-blank line to be a tally `N/N … passed` with N > 0 (`PASS_LINE_RE`, `:305`). Case: `""`, `3/4`, `0/0`, a tally followed by more output → NOT MET; the real server's own form → MET. Fetch + rule case: a stand-in whose `--self-test` exits 0 silently is NOT MET. Mutation "r1 Codex C1: …" is killed |
| C2 | MAJOR | `get-root` accepted a 200 with the heading and no page list. The fetch seeded no page | `:244` at `9cc227ad`: `status == 200 and "<h1>Explainers</h1>" in text` | **Fixed.** `fetch_get_root` (`:327`) seeds `explainers/2026-01-01-brief-wave1-seed.html` (`:330`). `get_root_rule` (`:251`) also requires `href="/<seed>"`. The planned stand-in lists the root's `*.html`. Cases: a 200 with the heading and no list is NOT MET, and the text says so; the planned fetch sees the seed listed. Two mutations (the rule's `listed`, the seed write) are each killed |
| C3 | MAJOR | Codex LOOSENING-CHECK `38216d77a072`: the closure edge pin moved from 368 to 372, so a graph master refused now passes | I diffed the sorted edge sets (scratchpad `w1t1-fold-edges.py`). Today: 372 edges / `5cc6cc9b6333c021`. The 4 new edges are `check-explain-wave1.py → brief-compose.py`, `→ check-shipping-sets.py`, `→ fixture_git.py`, and `check-selftest-counts.py → check-explain-wave1.py`. The other 368 hash to `d0c8e0dcbcb86c9b`, the same as base `0c059222` (368 / `d0c8e0dcbcb86c9b`). Re-run after this fold: unchanged | **Refuted: a REAL edge change, not a loosening.** All 4 new edges come from the new script, or from the suite counter that names it. No old edge changed. The pin is still an exact `(count, hash)` equality (`check-shipping-sets.py:2880`), so no other graph passes it. Nothing was widened |
| M1 | MAJOR | Target 10's fetch could stop writing the bad registration, and nothing went red. The stand-in's `--stop` never read the registration | `:347` at `9cc227ad`. The fetch wrote `REGISTRATION` and ran `--stop`, but no `--stop` in any variant read it | **Fixed.** A stand-in variant, `STOP_READS_REGISTRATION` (`:526`), makes `--stop` call `registration()` and refuse with rc 2 on a bad one (`:599`). The case runs the fetch against it: both runs refuse, and target 10 is NOT MET. Deleting the write at `:370` turns the case red. Mutation "r1 M1: …" is killed |
| M2 | MAJOR | Target 7's "runner was started" could not be true in any case | `:323` at `9cc227ad`. No stand-in ever ran a runner, so `runner_started` was always False | **Fixed.** A stand-in variant, `RUNS_RUNNER` (`:525`), starts the registered runner on a Refresh before the 404 (`:571`). Case (`:884`): status 404, `runner_started` True, and target 7 NOT MET. Hard-coding `runner_started` False (`:346`) turns it red. Mutation "r1 M2: …" is killed |
| N1 | MINOR | `file_edges` copied the reach code's Markdown-read loop, and the copies differed (`dirname(rel)` against `dirname(source_path(rel))`) | `check-shipping-sets.py:953` and `:1071` at `9cc227ad` | **Fixed.** One rule, `read_paths(rel, text)` (`check-shipping-sets.py:953`), is now used by both `file_edges` (`:967`) and the reach code (`:1078`). `source_path(rel) == rel` for a repo path, so `file_edges` gives the same result (the edge pin is unchanged). Two manifest anchors were re-bound. On a copy, each of the three Markdown-read mutations turns its named case red, and that case is not red in the unmutated copy. Self-test 202/202. All-manifest anchor resolve: 0 unbound |
| N2 | NIT | The `free_port` case could not fail | `:94` at `9cc227ad`. The case asserted that a random port is not 7391 | **Fixed.** `free_port(bind=ephemeral_port)` (`:96`) takes an injected binder. Cases: a binder that returns 7391 first gets the next port, and a binder that always returns 7391 raises NotRun. Mutation "r1 N2: …" (`if True:`) is killed |
| N3 | NIT | `bool(obs) and` in the two bad-registration rules was unreachable | `:270` at `9cc227ad`. `BAD_RUNNERS` is a constant of two | **Fixed (made reachable).** A case drives `refuses_start_rule([])` and `stop_rule([])`, and both are NOT MET. Removing `bool(obs) and` from either rule turns that case red (checked by hand on a copy, 1 red each) |
| N4 | NIT | `closure-skill` alone pins public hours (19.75 h) | Plan row 1 (plan line 340) prints `skill-explain-topic: 8 components, 4.25 h next-project, 19.75 h public`. The reviewer agrees that it "follows the plan" | **Declined.** The plan fixes the target's text, and changing it would move the plan. If an inventory re-price turns target 1 NOT MET, that is visible, not silent |
| CI1 | MAJOR | PR #664's CI was red at `9cc227ad`. `scripts/check-explain-wave1.py` shipped a manifest with no row in `scripts/sweep-costs.json`, and `check-plan-code.py --self-test` failed | `check-plan-code.py --self-test` rc 1. Besides the missing cost row, its own literal list at the case "the declared counts name every manifest that ships" left out the new manifest | **Fixed.** A hand-timed row: the 70-case self-test ran 22.69 / 22.78 / 22.91 s, median 22.78 × 1.44 = 32.8, so the row is 33 s for control, re-control and each of 10 mutations. It has a `sources` entry. The script is added to the self-test's literal list. `check-plan-code.py --self-test` now gives 506/506, rc 0 |

## Mutations added

`scripts/mutations/check-explain-wave1.json` goes from 4 to 10 entries, and `expected_mutations.py` is pinned to match.
`check-plan-code.py --mutate . --only scripts/check-explain-wave1.py` reports 10 killed, 10 attributed, 0 survivors.
The self-test goes from 62 to 70 cases. It now takes about 22.8 s locally (it was about 10 s), mostly because the M1
variant's 5-second waits run twice.
