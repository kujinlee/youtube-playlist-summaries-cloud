Reviewed head: dab7545fdc8c479487bea3620ede58f18312c6a6

Subject: `git diff w4-t13-and-defects...HEAD` (base 65b9d1635), backlog #1042. Trials ran in clones in one scratch folder, on transcripts written for this review.

## Findings

### CL1-1 — MINOR — an `Agent` call whose input is no object ends the whole report in a traceback; origin/master printed the report

- Place: `scripts/session-skill-report.py:217-218`.
- Claim refuted: A ("an input that is no object"), and B for such a transcript.
- Evidence: one record holding a `Skill` call (`tdd`) and an `Agent` call with `"input": "x"`.
  - origin/master's script: prints the report, `1x  tdd`.
  - this head: `File ".../session-skill-report.py", line 218 ... AttributeError: 'str' object has no attribute 'get'`, and no report. A non-empty list as input does the same. `null`, `{}`, `[]` and a missing input are counted under `subagent`.
- The fault was there for `Task` and `Skill`; the change extends it to the name current sessions use. Minor, because Claude Code records an object here, so no person is known to meet it.
- Smallest fix: `task_input = block.get("input")`, then `{}` when it is not a `dict`; one case with a string input.

### CL1-2 — MINOR — the growth row states 69.2 s; the gate charges 69.1 s

- Place: the last row of `scripts/sweep-growth.jsonl`, "69.2 s in all".
- Evidence: `python3 scripts/check-sweep-growth.py --base w4-t13-and-defects` prints `growth 69.1 s`, `allowance 70 s from 1 row(s)`, OK. The defaults of `scripts/sweep-costs.json` give the same: 23.313 + 4 x 11.454 = 69.129.
- The allowance itself (70) is enough and is not too wide.
- Smallest fix: write 69.1.

## Held

- **A**, apart from CL1-1. Counted once each: no type, empty, null and missing input, and three starts of different types in one message (`Agent` and `Task` mixed). Not counted: `TaskStop`, `TaskCreate`, `TaskOutput`, `AgentOutput`, `agent`, `"Agent "`, a name that is a number, null, a list or an object, and a `tool_result` or `server_tool_use` block named `Agent`.
- **B**, apart from CL1-1. 4000 generated transcripts without `Agent` (skills, slash commands, hook records, torn lines, bad timestamps; 2232 held events): text and Markdown equal to origin/master's in all. 4000 more with `Agent` (in 2437 of them): equal to origin/master's output on the same transcript with `Agent` renamed `Task`. These generated inputs were all objects or null.
- **C.** Each registration taken away alone, in a clone:
  - `POPULATION`: `check-selftest-counts.py --only session-skill-report.py` is rc 2, not in POPULATION.
  - `EXAMINED_KEYS`: `check-fixture-variation.py` is rc 1, "newly discovered and not pinned".
  - `EXPECTED_MUTATIONS`: `check-plan-code.py --anchors .` is rc 1, no declared count.
  - the shipping set's file, or its count of 128: `check-shipping-sets.py --closure` is rc 1.
  - `DOCS_HOLDERS`: `check-plan-code.py --self-test` has 7 more red cases, all on the real tree's DATA declarations.
  - the manifest inventory list of `check-plan-code.py`: 1 more red case, "the declared counts name every manifest that ships".
  - the step in `ci.yml`: none of the three gates I ran goes red (`check-ratchet-contract.py`, `check-selftest-counts.py --only`, `--anchors`). The suite would still run in CI through the unscoped `check-selftest-counts.py` step, so nothing is lost silently.
  - `DOCS_HOLDERS` is true: an audit hook on the suite saw it open no file under `docs/` and start no process. In the tree it opened only its own source and `fixture_git.py`.
  - The edge pin is true: 497 edges, digest `6c80142d15cfcb1a`, and the two that name this script are the two the comment gives. In the worktree, `--map` and `--closure` both say `0 gaps`.
- **D.** All four mutations die through the whole name in `expect`; `--anchors .` resolves every anchor. Of eleven more mutants I wrote, nine go red in the case that names the behaviour (prefix match, Skill branch gone, slash rule, description, type, both summaries, both empty texts). Adding `Skill` to the tuple stays green because the `Skill` branch comes first, so it changes nothing. The eleventh removes `dedupe_events`, the known item. The suite passes 8/8 in a folder without `.git`, with another HOME, with `LC_ALL=C` and TZ Asia/Tokyo, and on Python 3.9 and 3.14. It has no clock, permission or process in any case.
- **E**, apart from CL1-2. 8 cases declared and run (declaring 9 makes the count gate red), 4 mutations pinned and present. The row's "one before the change and both after it" reproduces on a two-call session. The growth gate is OK against the base branch and against origin/master.
- **F.** No ids were given; by place:
  - `session-skill-report.py:216`, the wider tool test: not a loosening. It is a report, and no gate reads it.
  - `session-skill-report.py:323-326`, `self_test` under `fixture_git.isolated`: not a loosening. A raise outside a case is named and raised again.
  - `session-skill-report.py:386-392`, the count of failures and the exit code: not a loosening. Every red mutant above ended rc 1.
  - `session-skill-report.py:409-411`, the early return for `--self-test`: not a loosening. Without the flag the path is master's.
  - `check-plan-code.py:718`, `DOCS_HOLDERS`: not a loosening. It keeps a docs-only diff from selecting this target, and its suite reads nothing there.
  - `check-plan-code.py:8140`, the inventory list: not a loosening. It adds a manifest that must ship.
  - `check-selftest-counts.py`, `POPULATION`: not a loosening. One more suite is checked.
  - `check-fixture-variation.py`, `EXAMINED_KEYS`: not a loosening. Three more parameters are examined and none is exempted.
  - `check-shipping-sets.py`, the edge pin: not a loosening. It is exact, and both new edges are real.
  - `expected_mutations.py`: not a loosening. A new pin, equal to the manifest.

## Not checked

- Linux and root: the Docker daemon was not running, and I did not start it. D for these two rests on reading the cases, not on a run.
- A loaded machine: load was 8 to 10 during the runs; no heavier load was made.
- The whole self-tests of `check-plan-code.py` and `check-shipping-sets.py` are not green evidence. They ran in clones without `node_modules`, and gave 785/788 and 201/241. The 3 reds of the first name missing `node_modules` entries. Those of the second that print a cause name the missing renderer, and the others print only rc 2, an empty result or an IndexError, which I did not trace one by one; the edge-pin case is not among them.
- The whole `check-selftest-counts.py`, the self-tests of the other registries, and CI's mutation sweep were not run.

VERDICT: CONVERGED
