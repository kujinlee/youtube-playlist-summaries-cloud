Reviewed head: ff24b9c86235b5287c2e30b356c1d07c7d6e2a31

# Explain wave 1 S6 (PR #674, plan Tasks 8–10, backlog #762) — round 1, Claude half

Adversarial review of `git diff origin/master...HEAD` (7 commits, base 4d2f76f8). Mandate: refute that the slice is correct.

## What was run (at the head above)

| Command | rc | Result |
|---|---|---|
| `fixture_git.py --self-test` | 0 | 65/65 |
| `check-reference-namespace.py --self-test` | 0 | 53/53 |
| `check-selftest-counts.py --self-test` | 0 | 62/62 |
| `ask_answerer.py --self-test` | 0 | 128/128 |
| `regen-pages.py --self-test` | 0 | 130/130 |
| `brief-compose.py --self-test` | 0 | 272/272 |
| `explainer-serve.py --self-test` | 0 | 416/416 |
| `check-explain-wave1.py --self-test` | 0 | 86/86 |
| `check-explain-wave1.py --run` (no `--require`) | **1** | 12 met, 3 not met (closure-generator, closure-runner, generator-suite-without-hook — none required), 1 not run (hook-suite-without-hook); `page-root-per-project` MET |
| `check-explain-wave1.py --run --require <CI's list, incl. server-suite-wave1-only,page-root-per-project>` | 0 | every required target MET |
| `check-sweep-growth.py --base origin/master` | 0 | growth 493.8 s, allowance 496 s |
| `check-selftest-counts.py --changed --base origin/master` | — | **NOT RUN** — exceeded my 240 s per-command bound; not a pass |
| The 28 new/rebound mutation entries, each applied alone to a `git archive HEAD` copy and its suite run | — | 28/28 red, each via the case(s) its `expect` names |
| Pins: manifest length vs `EXPECTED_MUTATIONS` for the 9 touched targets | — | all 9 agree |

Experiments (scratch `git archive HEAD scripts .agents` copies outside the repo, HOME inside the scratch):

1. Fresh project, `docs/explainers` absent, the contract's own command line (`EXPLAINER_SERVE_ROOT="$PWD/docs/explainers" python3 scripts/brief-compose.py --content frag.html --slug first --title ... --source .agents/skills/explain-topic/seed-page.html`) → **rc 1**, `brief-compose: EXPLAINER_SERVE_ROOT names no directory: .../docs/explainers — point EXPLAINER_SERVE_ROOT at the project's docs/explainers directory, or unset it.`
2. Same copy, `docs/explainers` absent: `brief-compose.py --self-test` → rc 4 (1 NOT RUN), `ask_answerer.py --self-test` → rc 4 (1 NOT RUN). As designed.
3. Same copy after `mkdir docs/explainers` and composing ONE first page from the seed (rc 0): `brief-compose.py --self-test` → **rc 1, 271/272, `[FAIL] every real fragment in docs/explainers/ composes …`**; `ask_answerer.py --self-test` → **rc 0, 128/128** (its "the repository holds a tracked page…" case PASSED over the consumer's own, untracked page).
4. Seed tray vs this repository's pages: of 73 tray-bearing pages in `docs/explainers/`, 35 carry a tray byte-equal to the seed's and 38 differ (older ones); the three newest equal it today.

## Findings

### F1 — High — Task 9 × Task 10: the "real half" keys on `<scripts>/../docs/explainers`, which Task 10 makes every consumer project's page root
`scripts/brief-compose.py` `_real_half` (the `if not d.is_dir(): return "not run"` / `return "ran", n >= 20 and refused == []` pair, ~L3034–3040) and `scripts/ask_answerer.py` `_real_half` (~L2414–2418). Both decide "this repository vs. elsewhere" by whether `SCRIPTS.parent / "docs" / "explainers"` EXISTS. Task 10's contract (`.agents/skills/shared/explainer-delivery.md` §1, the SKILL's `--source .agents/skills/explain-topic/seed-page.html`) lays a consumer out with `scripts/` and `.agents/` at the project top and its pages in `<project>/docs/explainers` — exactly the directory the probe reads. So the moment a consumer composes its first page, the real half stops being NOT RUN and starts judging the consumer's pages as if they were this repository's.
Failure scenario (experiment 3, measured): a project composes one page from the seed; `brief-compose.py --self-test` then exits **1** (the `n >= 20` floor — "26 on 2026-10-27" — is this repository's population), i.e. a shipped suite goes red in every healthy consumer with fewer than 20 fragments. Simultaneously `ask_answerer.py --self-test` exits **0** with its case "the repository holds a **tracked** page with a fragment, a tray and a plain h2" PASSING over an untracked consumer page — the real half silently passes outside this tree, which is the exact outcome the brief asked to rule out. And with an EMPTY `docs/explainers` (the server's own `ROOT.mkdir` at `scripts/explainer-serve.py:2978/2994` makes one when started under the contract's `EXPLAINER_SERVE_ROOT`) both real halves FAIL by the slice's own "an empty directory is a failure, not a NOT RUN" rule. Neither target 16 nor `server-suite-wave1-only` runs these two suites in the wave-1 tree, so nothing in `--run` sees it. The discriminator needs to be "this is the source repository" (e.g. a marker only this repo carries), not "a docs/explainers exists".

### F2 — High — the contract's first-page path is refused in a genuinely fresh project; target 16 pre-creates the directory and so cannot see it
`scripts/brief-compose.py` `served_root` (~L84–100) REFUSES a set `EXPLAINER_SERVE_ROOT` that names no directory. The contract (`explainer-delivery.md` §1) says every command runs with `EXPLAINER_SERVE_ROOT="$PWD/docs/explainers"`, and its compose step (`explainer-delivery.md:176`) precedes its serve step (`:281`); nothing in the contract or SKILL creates `docs/explainers`. Experiment 1: following that literally in a fresh project → rc 1, and the refusal's remedy ("point EXPLAINER_SERVE_ROOT at the project's docs/explainers directory") names the very directory it just said does not exist — it does not say *create it*, and the `SEED_REMEDY` text only appears on `find_source`'s refusals, which this path never reaches.
Why the gate is green anyway: `scripts/check-explain-wave1.py` `_env` (~L191–203) does `(tree / (root or "explainers")).mkdir(parents=True, exist_ok=True)` whenever `root` is given, and `fetch_page_root` passes `root=PAGE_ROOT` to the compose — so target 16 composes into a directory the harness made, never the state a first-time project is in. Target 16's name, "a project's first page composes from a shipped seed", is therefore not what it measures. Either the composer should create a missing root that is `<cwd>/docs/explainers`-shaped (or the contract should `mkdir -p` first), and target 16's compose must run with the root ABSENT.

### F3 — Medium — "the seed is current" cannot detect the seed drifting from the tray this repository actually ships
`scripts/brief-compose.py`, case "⭐ the seed is current: its tray equals the tray lifted from a page this composer just built from it" (~L4131–4135) compares `extract_tray(seed)` with `extract_tray(page composed FROM the seed)`. Because the composer lifts the tray verbatim, that is an idempotence check on the composer (its one mutation, "the composer changes the tray script it emits", is exactly that), not a currency check on the seed. The canonical tray lives in this repository's newest pages (`find_source` lifts from the newest tray-bearing page), and it has changed many times — 38 of 73 pages carry a tray that differs from today's.
Failure scenario: a tray fix lands in this repository (a new page carries a changed `/questions` handler or a new tray rule; every later page here lifts it). `seed-page.html` is not touched; every consumer's first page — and, by lifting, every later page — keeps the old tray; the case still passes because seed → compose → extract is still the identity. Nothing else compares the seed's tray with the newest page's (measured: equal today, so the fix is cheap — assert equality with the tray `find_source(None, root=REPO/docs/explainers)` would lift, in the real half).

### F4 — Low — `NOT_PROSE` drops every `.html` in scope, wider than the one false positive it removes
`scripts/check-reference-namespace.py` `in_scope` (~L170–177). Measured: on the old rule the seed fires only on `#8884` (L149, a CSS colour); its prose `<p>` and its comments' `backlog #105` / `PR #283` are qualified. The seed is today the only tracked `.html` under `.agents/`, `.claude/hooks/` or `docs/asks/`, so nothing currently in scope is lost — but any future shipped skill page (whose visible text IS reader-facing prose, like the seed's own "This page exists so…") is now unjudged by suffix. A narrower rule (skip `<style>`/`<script>` bodies and `&#…;` entities, or exempt the one file) would remove the firing without the blanket. Also note the seed ships this repository's internal references (`backlog #105`, `#102's`, `PR #283` in the SHIM comment, seed-page.html L110–116) to other projects, where they resolve to nothing.

### F5 — Low — a MUTANT that exits 4 is reported "SURVIVED"
`scripts/check-plan-code.py` — Task 8 taught only the CONTROL about rc 4 (`not_run_control_line`, ~L1143–1158). The mutant path still credits a kill only on `rc == 1` (`if rc != 1: … "it SURVIVED"`, ~L2689). A mutation that turns a real-half assertion into a NOT RUN (e.g. `if not d.is_dir()` → `if True`) makes the suite exit 4 — the suite DID refuse it — and the sweep calls it a survivor, inviting a pointless "kill it" case. Conservative (never a false kill), hence Low; it should get its own named outcome.

### F6 — Low — the brief-compose pin's comment omits Task 9's +3
`scripts/mutations/expected_mutations.py`, `"scripts/brief-compose.py": 137,  # 133 -> 137 …`. The base pin and base manifest are both 130; Task 9 added 3 entries (the `sweep-growth.jsonl` row says so) and Task 10 4. The count is right (137 = manifest length); the history comment starts from a 133 that never existed on master.

## Questions in the brief that did NOT produce a finding

- **Task 8:** `fixture_git.suite_rc` (failure → 1 before anything; `ran == 0` → 2 before NOT RUN; then 4; then 0) — a failed case cannot exit 4 or 0, and zero cases run cannot exit 4; all three suites route through it. The count comes from one module-global list printed by `report_not_run` just before the tally; `check-plan-code` and `check-selftest-counts` both read the LAST `<k> cases NOT RUN`. Not miscounted in any run I made.
- **Task 9 inside this tree:** both real halves run (rc 0 here); they are NOT RUN only when `docs/explainers` is absent (experiment 2: rc 4 each). The explainer-serve archive cases moved to regen-pages under their names and its replacement `archive_round_trip` drives `do_GET` over suite-built records; both mutations die.
- **Target 16's bootstrap check:** the second-tree case drives `fetch_page_root` over a tree whose contract runs `bash scripts/bootstrap-explainers.sh`; edge and mention are both seen and the rule is NOT MET. That part is real (F2 is about the directory, not the bootstrap).
- **Mutations / pins / sweep-growth:** 28/28 entries killed by their named case; 9/9 pins equal manifest lengths; sweep growth 493.8 s within the 496 s allowance.

VERDICT: NOT CONVERGED
