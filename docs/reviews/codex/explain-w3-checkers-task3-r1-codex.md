<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX-1 — MAJOR** — [scripts/check-anchors.py, `_shipped_case`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3c-t3/scripts/check-anchors.py:397). Claims A and B say that the shipped-data case is NOT RUN in any other project. Instead, the case runs whenever that project happens to contain `docs/marketplace/components.json`. In a scratch project containing that marker and a valid `docs/backlog-page.json`, the suite exited **0**, printed **40** passed cases, and printed no NOT RUN line. It therefore tested the other project’s data as though it were this repository’s shipped data. The new test also treats marker presence as conclusive, so it does not detect this collision. Use an identity mechanism that distinguishes the source repository or its intended copies from an unrelated project, and add a collision fixture.

## Held

- **A:** In the repository, the suite exited 0 with 40 passed lines and `40/40` last. In a scratch project without the marker, it exited 4 with 39 passed lines and one NOT RUN line. A planted failing case exited 1 both with and without a NOT RUN case. CX-1 refutes the claim for other projects with the marker.
- **B:** Inspection found no other case reading repository data; the final source-inspection case reads the script itself. Marker collision is covered by CX-1.
- **C:** A copy with the marker and no Git metadata passed. A symlink to the script in another directory failed before the suite ran because the sibling `check-features.py` import uses the unresolved script path. That import predates this change, so I do not report it as a finding on this diff.
- **D:** The failure-line format remains unchanged. Inspection did not find a listed reader relying on the old passed-case mark.
- **E:** The new reporter case goes red when the passed mark or `_end_suite`’s NOT RUN argument is changed. Replacing the suite’s actual `report_not_run()` call with `0` leaves its cases green and makes the world run exit 0; the required world target checks that integration outcome in CI.
- **F:** Each of the four added mutations exited 1 in scratch runs, and each produced a failure name exactly matching its `expect`. Their edits exercise the behaviors stated in their names.
- **G:** The written list contains 40 cases, including one NOT RUN name and 39 must-run names. The observed ordinary here and world outputs agree with it.
- **H:** The shipped-data case reads only the two required keys and permits other keys in the JSON; its result is insensitive to ordinary changes to their contents that remain valid.
- **I:** The suite prints 40 cases here, matching its declaration; the mutation manifest has 21 entries, matching the pin. The growth row records four added entries.
- **J:** The added case combines reporter and exit-code checks; the second case tests marker presence and absence using injected recorders. These are consistent with the plan’s stated interfaces and case table, subject to CX-1.

## Not checked

- **A–B:** I did not exhaustively test every possible filesystem state or project layout.
- **C:** The symlink failure above is pre-existing; I did not test every form of symlink or copy.
- **D:** I inspected the named readers but did not run every hook and CI reader.
- **E–F:** I did not run the full mutation sweep.
- **G:** I inspected the target rules but did not execute the two targets or exhaustively construct wrong suites against them.
- **H:** I did not run an actual new-case edit through the instrument to assess its diagnostic.
- **I:** I did not establish the requested plain-output comparison with `57fb8e7e3`; the plain-run code in `check-anchors.py` is unchanged by this diff.
- **J:** I did not independently measure the CI runtime or execute the full acceptance run.

## Loosening answers
LOOSENING-CHECK 3d338578ae83: not a loosening
LOOSENING-CHECK 79fec6ba784c: not a loosening
LOOSENING-CHECK 90c3fda8e456: not a loosening
LOOSENING-CHECK efc269781c29: not a loosening
LOOSENING-CHECK 8eae342e57cd: not a loosening
LOOSENING-CHECK 79e095a997f9: not a loosening
LOOSENING-CHECK 15a158b15b6d: not a loosening
LOOSENING-CHECK af2a3e72d5a5: not a loosening
LOOSENING-CHECK a1abffa19779: not a loosening
LOOSENING-CHECK bf39f0dbc64c: not a loosening
LOOSENING-CHECK 74d196275a97: not a loosening
LOOSENING-CHECK 8ca35b887619: not a loosening
LOOSENING-CHECK e35eeddf9867: not a loosening
LOOSENING-CHECK fdce4453735d: not a loosening
LOOSENING-CHECK d24c6b4aa1cc: not a loosening
LOOSENING-CHECK 20f1035d4c27: not a loosening
LOOSENING-CHECK 35bace0646a3: not a loosening
LOOSENING-CHECK 863a72fa4326: not a loosening
LOOSENING-CHECK 96de42ed1f4b: not a loosening
LOOSENING-CHECK f147366b062d: finding: a project with neither goal-tree file can pass without reading goal-threads.md
LOOSENING-CHECK d1afff47f247: finding: a project with neither goal-tree file can pass without reading goal-tree-answers.json
LOOSENING-CHECK 644986bc2d5a: finding: a sound project with neither goal-tree file now reaches a successful summary where master refused
LOOSENING-CHECK 8e19d84aedca: not a loosening
LOOSENING-CHECK ffb035de8d42: not a loosening
LOOSENING-CHECK b6c18952eba4: not a loosening
LOOSENING-CHECK 67adc62d1d92: not a loosening
LOOSENING-CHECK 4466cfa6e448: not a loosening
LOOSENING-CHECK ab0473a089cf: not a loosening
LOOSENING-CHECK c0c8a2255748: not a loosening
LOOSENING-CHECK d3115f672106: not a loosening

VERDICT: NOT CONVERGED
