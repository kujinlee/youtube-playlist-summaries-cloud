Reviewed head: b4d6e19971cbd9203ebaf98985619661b60d1425

# Explain wave 3, features page, Task 3 (cut K): review round 4, Claude half

Subject: the join of Task 3 (51e273c85) with Task 2's final tree (cf831ccbf). Every edit and every page was made in a scratch folder outside the repository, with HOME inside it. No finding below was made by the join itself: all three are already in 51e273c85.

## Findings

### CL-1 (BLOCKER): the sweep growth ratchet refuses this branch by 0.1 s once Task 2 is on master
- **Where:** `scripts/sweep-growth.jsonl`, Task 3's two rows (995 + 60 = 1055 s); read by `scripts/check-sweep-growth.py` in the CI step "sweep growth ratchet" (job `verify-2`).
- **Claim:** Task 3's rows cover Task 3's growth.
- **True instead:** the growth is 1,055.1 s (gen-features-page 984.0, gen-backlog-page 62.0, brief-compose 9.1). The checker compares without rounding. `python3 scripts/check-sweep-growth.py --base cf831ccbf` prints `REFUSED ... 1,055.1 s, 1 s past its allowance`, rc 1.
- **When it bites:** against today's `origin/master` (4f5dc90c3) it passes, 1,466.5 s against 1467, only because Task 2's rows are still counted with it. In a scratch clone I squashed Task 2 onto master and merged that master into this branch: rc 1. A PR based on Task 2's branch is refused too. With Task 2 squashed and master NOT merged in, it passes.
- **Fix:** append one row, `{"date": "2026-12-26", "subject": "explain-w3-t3", "seconds": 1, "reason": "..."}`. If the fixes for CL-2 and CL-3 add mutations, take the number from the checker after them.

### CL-2 (BLOCKER): the required wave 3 step must exit 2, because `w3-mutations-grew` crashes on this tree
- **Where:** `scripts/check-explain-waves.py`, `w3_mutations_rule` and `fetch_w3_mutations`; the CI step is the `--wave 3 --run --require ...` line of `.github/workflows/ci.yml`.
- **Claim (E):** the step passes with Task 3's targets required.
- **True instead:** a manifest's `expect` may be a string or a list. The fetch puts it unchanged into `obs["new"]` and the rule calls `e.startswith(prefix)` on it. Task 3 edited three old entries of `scripts/mutations/gen-backlog-page.json` whose `expect` is a list (the wave 2 Task 12 entries: "the seed remedy is dropped", "r1 CL-M1", "r3 LOW-1"). They now count as new against `WAVE3_BASE`, so the rule raises `AttributeError: 'list' object has no attribute 'startswith'`.
- `run` turns any crash into NOT RUN, and NOT RUN fails the step whether or not the target is required. I called `run(["--require", "w3-template-shipped"], ...)` with two targets: `MET: w3-template-shipped`, `NOT RUN: w3-mutations-grew — the rule raised AttributeError ...`, rc 2.
- 4f5dc90c3 and cf831ccbf have no such entry, so neither Task 1 nor Task 2 could show it. 51e273c85 has the same three. The checker's own self-test does not see it.
- **Fix:** make `obs["new"][rel]` a flat list of names (a string gives one, a list gives each), and add a self-test case with a list `expect`. With the names flattened, the real tree reads NOT MET for cut M only (`page_markup.py`, `gen-features-page.py`), which is right for a target that is not required yet.

### CL-3 (MINOR): `w3-keeps-tray-page` stays MET when the "page without a tray" check is removed
- **Where:** `scripts/check-explain-waves.py`, `W3_COMPOSER`; the behaviour is in `scripts/gen-features-page.py`, `write_page`, `elif not _has_tray(built.read_text(...))`.
- **Claim (E):** the target goes NOT MET when the behaviour is removed.
- **True instead:** with that line changed to `elif False:` in a copy, the target still reads MET. The stand-in composer writes the page but not the `.fragment.html` that the real composer leaves beside it. So the first rename fails with `[Errno 2] No such file or directory: ... features.fragment.html`, and that unrelated error keeps the old page. The rule accepts any reason.
- The behaviour itself is right, and the generator's own suite has a case and a mutation for this line. Only the target is blind.
- **Fix:** have the stand-in also write `<stem>.fragment.html` beside `--out`. Tried by function call: the unedited copy reads MET, and the copy without the check reads NOT MET ("the page with its tray was replaced").

## Held

- **A.** For the five files both sides changed, the lines of the join equal parent + parent - merge base (5d4979cc3) exactly. Rows 1077 to 1085 occur once each. Every line of `sweep-growth.jsonl` and of the decision log is distinct and parses.
- **B.** The step's `--require` list has the 15 ids of `WAVE3_REQUIRED` (compared by reading). All 126 pinned counts equal their manifests. `check-plan-code.py --anchors .`: every anchor resolves once. The 24 new or changed mutations of the generators and the composer each name a case that ran and passed.
- **C.** `pin_verdict` over the tree's own edges gives `(488, "cebd4237aeca497f")`, no edge moved. Wave 3's closure has 0 gaps.
- **D.** 20 runs: root set, unset, blank, bad; `--out` alone, with a root, relative, with a bad root; `--print-out`; `--fragment-only`; no seed page; composers that refuse, write nothing, or write half a page. No page lost or misplaced, no false success, nothing in home with a root set, no private folder left behind.
- **E.** All 15 required targets read MET on this tree by function call. `w3-links-present-only` and `w3-held-words` read NOT MET, as they should before their tasks. Removed in a copy, each of these turned its target NOT MET: the project's root (`w3-print-out`, `w3-page-under-project-root`), the seed retry (`w3-tray-on-first-page`), the kept page (`w3-keeps-tray-page`), the copy command (`w3-no-tree-refusal`), `--out` (`w3-out-flags`), the no-hook wording (`w3-own-words`), the template's place in the shipping sets (`w3-template-shipped`).
- **F.** `check-selftest-counts.py`: 113 stated counts, each verified by running. `check-docs.py`, `check-features.py`, `check-fixture-variation.py` and `check-review-rounds.py` pass. No comment was found made false by the join. Note, older than the join: the Task 3 comment in `expected_mutations.py` says "108 -> 119" above a value of 124.

## Not checked

- No mutation was run, and the whole wave 3 step was not run, as the brief asks. Its time against the 15 minute cap is unknown.
- **B.** The self-test case that compares the `--require` list with `WAVE3_REQUIRED` was not looked at on its own. The one changed mutation of `check-explain-waves.json` was matched to its case in the source, not to a suite log.
- **E.** No removal was tried for `w3-root-settings`, `w3-no-runner-refresh`, or the six targets required before Task 3.
- **F.** Comments were read only in the files the join touched. The full `check-shipping-sets.py --self-test` result was not read on its own.
- No GitHub, so no CI run was looked at.

VERDICT: NOT CONVERGED
