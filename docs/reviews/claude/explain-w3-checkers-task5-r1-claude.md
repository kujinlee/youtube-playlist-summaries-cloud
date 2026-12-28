Reviewed head: c8cd3d62b116416f3ab051e17f08baebfeb8a2c0

Claude half, round 1, of `git diff d5527a7af..c8cd3d62b` (wave 3 checkers, Task 5). Every run below was made on a scratch copy with `HOME` in scratch, unless it says "in the worktree".

## Findings

### CL-1 — MINOR — no case renders this repository's own page any more

- **File and symbol:** `scripts/gen-features-page.py`, the case "every card's heading and index line count exactly the open rows its rendered band lists" (`_self_test_body`), and `counts` in `_real_tree_cases`.
- **Claim refuted (D):** nothing a case checked before is lost.
- **What is true instead:** at `d5527a7af` this case ran `gap_disagreements(render(_real_nodes, _rfrag), _order)`: it rendered every real card and read back the heading, the index line and the listed rows. It now renders `tagged` with the four-row fixture backlog. The real-tree cases took over only part of that: `bands` compares `collect`'s fragments with `match_rows`, and `counts` compares the index lines with `open_gaps`. Neither calls `render`, so nothing reads the heading or the listed rows of a real card.
- **Evidence:** one mutant, applied to both versions: in `render_fragments`, a backlog row whose label is longer than 150 characters is not written (`if not (key == "backlog" and isinstance(e, dict) and len(e["label"]) > 150): parts.append(...)`).
  - Base suite: 126/127, exit 1, red by this very case, naming `goal-access-control`, `goal-prod-smoke` and others.
  - Head suite: **132/132, exit 0**.
  - The class is a rendering fault that only real row text sets off. A fault the fixtures reach is still caught: dropping, or shortening by one, the rows past `GAP_CAP` reddens this case and "every card's rendered band lists exactly the rows…" at head.
- **Weight:** the plan's table orders the conversion ("converted to a fixture tree"), so the builder followed it. The loss is in what the plan did not give back, and it does not change an exit code or an answer in a new project.
- **Fix, run:** in `counts`, return `bad + gap_disagreements(render(nodes, frag), order)` in place of `bad`. The case is already on the NOT-RUN list, so no name, count or list changes. With it the head suite is 132/132, exit 0, and the mutant above is red by "over the REAL tree, every index line's count is the card's own open-row count, by severity". A mutation entry for it is optional.

## Held

- **A.** In the worktree: exit 0, 132 `ok` lines, no line opening `NOT RUN: `, last line `132/132 self-test cases passed`. In four hand-built foreign projects (the shipped template tree; no tree; no `.git` and no docs; an own tree with an own ADR 0010, a backlog title holding `: got ` and an own `.claude/settings.json` hook): exit 4 each, 128/128, exactly the four names NOT RUN, whole. A planted failing case in a foreign project: exit 1, 127/128, 4 NOT RUN. A planted `raise SystemExit(0)` there: exit 1 with the "suite ended early" line. An exception inside a real-tree case's own body, here: exit 1 by the same line. That line names the call site and not the case; the bare code at `d5527a7af` did no better, and I found no ordinary edit that sets it off.
- **B.** An audit hook recorded every open and listing under the project's root with the function that asked for it. Real `docs/` files were opened only through `read` in `_real_tree_cases`. The rest are shipped files (the seed page, scripts) and `.claude/settings.json`, whose absence, and whose presence with other content, the foreign runs cover. (That run was 131/132: the one red is the hook's own closed file descriptor in a child process.)
- **C.** The same record shows no converted case reading this repository through a path `_project` does not replace. `backlog_page()` is one cached module, `anchored_slugs` takes the folder as an argument, and `git_subjects` and the reviews listing read `ROOT` and `DOCS` when called. The pending record is bound to `{}` in the converted cases.
- **D, the rest.** The band case's fixture half still dies for its older mutation. The guards of more than 300 rows and more than 30 nodes are kept, and `bands` gains one. The three `collect:` cases check the same three facts over written files. The `key_link` half of the chrome-id case is a rule over a slug, and the real slugs add no new shape.
- **E, F.** The eight new entries (129 to 136) were applied one at a time: each dies by exactly the case it names. So do the older five: 14 (raw cell), 25 (severity glyph), 34 (first open row), 59 (TRUNK), 60 (`adrs:` line). Entries 133 and 134 redden the put-back case, so it can fail, though it was not seen red before its code existed. The severity case can print a real backlog title, so a title holding `: got ` could break the attribution of entry 25. That was so before this change, and the entry attributes today.
- **G.** Printed names at `d5527a7af` (127) against those at head (132): the difference is the four cut N cases and the split case's real half. No name is lost or changed. The list equals what is printed, so drafting it from the output hid nothing. `--only w3-page-suite-world,w3-page-suite-here`: both MET (128 ran, 4 NOT RUN; 132 cases, 4 of them on the NOT-RUN list). A suite whose case has lost its substance but kept its name meets both targets. Only the mutations can see that, and CL-1 is an instance. The two targets are in the same order in `WAVE3_REQUIRED` and in ci.yml.
- **H.** File lists of tree and `HOME` were equal before and after the foreign runs, Python caches aside; the worktree was clean after the run here. `--only w3-home-page-unchanged`: MET, 45 nodes.
- **I.** `check-selftest-counts.py --only` for this script OK; `check-plan-code.py --anchors .` OK; `check-fixture-variation.py` OK; 137 entries in the manifest, as pinned; `check-sweep-growth.py --base d5527a7af`: growth 96.0 s, allowance 96 s. Four ids in `W3_NOT_YET_REQUIRED`, as the case text says.
- **J.** Departures from the plan, each judged sound:
  - two cases more than N-P1 and N-P2 (the put-back case and the exit-code case): both hold new code that has mutations;
  - all three `collect:` cases moved to a written project, where the plan named one: they share one world, and the backlog and features file it linked to were real too;
  - the suite list drafted from the output, against the comment above it: checked under G;
  - `_caught` and `_found` moved to module level, `_caught` unchanged in what it returns;
  - the four real-tree cases share one read, so an unreadable file fails all four with its message.

## Not checked

- **A, G.** Only macOS and this Python. The whole wave 3 run and its other targets were not run (not allowed locally).
- **B.** The audit hook does not follow child processes. For those the evidence is the foreign runs alone.
- **E, F.** The other 124 entries of the manifest were not run; CI's sweep runs them.
- **I.** `check-explain-waves.py --self-test` was not run whole, so its own case count and the 27/27/4 case were read, not run. The CI step's time was not measured.
- One of my scratch runs passed the foreground limit and finished in the background; its results are used above and it left nothing running.
- The Codex half was not read.

VERDICT: CONVERGED
