Reviewed head: 40b7ea8132d3fd8c01c54ad6b9645b827800f624

Claude half, round 1. All edits were made on copies outside the repository. "Base" is an archive of 1f0071abc.

## Findings

### CL-1 — MAJOR — `scripts/check-features.py`, `_real_cases`, the case "no node of the feature tree carries `done:`, so its threads file is not read for one (this repository)"

- **Claim (F):** a real-tree case turns red only when something is wrong.
- **What is true:** `done:` is a legal field. The owner's word that a goal is finished is recorded with it, and `main` checks it (G9). The first correct `done:` line turns this case red, and it stays red.
- **Evidence:** on a copy I added `done: <when> "<words>"` to a node, quoting a request really recorded under that node's `## GOAL` heading. `check-features.py --goal-tree` exits 0. The suite exits 1 with this one case: `got 'RAISED AssertionError: the threads file was read although no node carries `done:`'`. That message is false for the edited tree (a node does carry it), and it names neither `docs/features.md` nor the node.
- **Not new:** at base the same edit turns two cases red ("G9: no done line needs no threads file", "main: G2 reads the threads file"). The change fixes the second and rewrites the first as a stated fact of this repository. `docs/features.md` has never held a `done:` line, so nothing has shown it yet.
- **Fix:** drop this real case. The rule keeps its fixture half, "G9: no done line needs no threads file", and nothing about this repository has to hold here. The NOT-RUN list becomes six and the written number 154: update `_REAL`, the index numbers in N-F2, `W3_SUITE_LISTS` and the docstring count. The plan's table asks for a real half for each of the five split cases, so say in the ruling that this one is declined.

### CL-2 — MAJOR — `scripts/check-features.py`, `_slugless`, and the real case "without its trunks' `slug:` lines the feature tree has no level-2 node (this repository)"

- **Claim (F):** as above.
- **What is true:** `_slugless` removes `slug:` only when `for:` is the very next line. Any legal line between them leaves the trunk whole, and the case goes red.
- **Evidence:** on a copy I renamed a trunk: `slug: hosted-platform`, then `was: platform`, then `for:`. `was:` before `for:` is the order the file already uses at `### dev-speed`. The checker exits 0, plain and with `--goal-tree`. The suite exits 1 with `got (False, ['hosted-platform'], ['job-queue-and-worker-lifecycle', ...]) want (True, [], [])`, which names no file, line or cause. An `adrs:` line or a blank line between the two does the same.
- **Not new:** at base the same edit turns "grammar: a slugless trunk yields no node" red, through the same expression.
- **Fix:** remove everything a trunk owns: `re.sub(r"(?m)^(## .*\n)(?:(?!#).*\n)*", r"\1", text)`. Run on the copy with the renamed trunk: 155/155, exit 0. Add a fixture trunk with a line between `slug:` and `for:` to the fixture half.

### CL-3 — MINOR — `scripts/check-features.py`, `_real_cases`, the case "no name in the threads file is refused, though its requests quote retired slugs (this repository)"

- **Claim (E):** a case claims no more than it checks.
- **What is true:** nothing checks that a request quotes a retired slug.
- **Evidence:** with every `dev-speed-first` and `token-usage-first` taken out of `docs/goal-threads.md` on a copy, the case is still green, 155/155.
- **Fix:** end the name at "is refused (this repository)", or have the case also report that at least one request line holds a `was:` slug. The name is also in `_REAL` and `W3_SUITE_LISTS`.

### CL-4 — MINOR — `scripts/check-features.py`, `_drive_world`

- **Claim (C, E):** a converted case reads only what it built; N-F3 shows it for one drive.
- **What is true:** true today, but not held for `ADR_DIR`. Leaving any other of the six paths unreplaced turns at least two cases red. Leaving `ADR_DIR` unreplaced turns none red: 155/155 here, and exit 4 with 148 passed in another project.
- **Effect:** a later edit could make every driven case read this repository's `docs/adr` and nothing would say so. N-F3 cannot see it, because its tree has no `adrs:` line, so `main` ignores an empty ADR folder.
- **Fix:** give one driven tree an `adrs:` number that exists only in the folder it builds, and one mutation that leaves `ADR_DIR` out.

## Held

- **A.** Here: exit 0, 155/155, no `NOT RUN: `, nothing on stderr. In four other projects (no docs; own tree; own tree with git; faulty docs): exit 4, 148 passed, the seven names whole. A failing case gives 1 in both. A raise in the suite body gives 1 in both. `sys.exit(0)` inside `main` gives 1 (`the suite ended early`), and Ctrl-C ends it by signal: neither gives 0 or 4.
- **B.** I recorded every file open. Here only the seven listed cases open anything under `docs/`; in another project none does. L8 belongs on the list: its point is this repository's tree. Seven of 155 is under one in ten.
- **C.** Paths, `goal_tree_kept` and `sys.argv` are put back in `finally`, after a raise too. `tags()` and `anchors_module()` are loaded once, and no recorded open went through them to a real file.
- **D.** No case name of the base is gone; nine are new. With a repository file at fault (bad slug, `f-` collision, `goal-` collision, a retired heading) the real half goes red alone or with L8, and its text names the file, line and slug. With the slug rule off, only the fixture half goes red.
- **E.** N-F2, N-F3 and N-F4 go red when what they state is removed. N-F3 says "a case", and it drives one: no more than the plan asks.
- **F, the other edits.** Green in both: a node with no area, a file with no final newline, a proposed node, a trunk with no slug, a `goal-` slug with no partner, a backlog row placed by `epic:`, `adrs:` or `was:` after a trunk's `for:`.
- **G.** All 103 entries, run one at a time in a staged copy, are killed by the case each names. `check-plan-code.py --anchors .` is green.
- **H.** `must_run` (148) plus `not_run` (7) equals the printed names, and all 146 base names are in it. Both targets are MET with `--only`. If the suite stops passing on its NOT RUN count it exits 0 in another project and no case of its own notices; the world target's demand for exit 4 is what covers that, and it is now required.
- **I.** Plain and `--goal-tree` runs print the same line and exit code as the base. The suite wrote nothing inside the tree under test, and `git status` was unchanged by it.
- **J.** 155 declared and printed (`check-selftest-counts.py --only check-features.py`), 103 entries pinned and present, growth 7 x 5.055 = 36 s. Fixture-variation, main-drivable, fixture-git-isolation, ratchet-contract, docs and sweep-growth all exit 0.
- **K.** Choices the plan did not settle:
  - `beside`, so that L8's copy reads the real documents and ADRs: sound, since some nodes rest on a document alone. It has its own mutation.
  - `_no_done` in L8: sound, a copied `done:` line would be refused for another reason. It shows the author knew such a line is legal, which is CL-1's point.
  - L8 as a seventh NOT-RUN name where the plan expected six: right.
  - N-F2 as two cases: sound.
  - `except Exception` around `main`: sound, an exit is still named by `isolated()`.

## Not checked

- `check-explain-waves.py --self-test`: did not finish in 80 s, so its case count, and the instrument case changed from 4 to 2, were not run.
- The full `check-selftest-counts.py`: stopped after seven minutes.
- The other required wave 3 targets, and CI's own sweep.
- `check-plan-code.py --self-test`: fails here for want of `node_modules`, as the brief says.
- The Codex half was not read.

VERDICT: NOT CONVERGED
