<!-- codex-review: model=gpt-6.1-terra -->

CX-1 — **BLOCKER, §5 cut M.** “The rule lives in the one function that builds every link … the generator tells it which pages exist.” Returning `None` from `key_link` does not preserve the required plain text in both callers. `xview_html` drops the entire label when the href is false; `fragment_parts` converts a backlog href of `None` to the string `"None"`, which is then rendered as a link. Evidence: `sed -n '1189,1196p;160,171p;1139,1147p' scripts/gen-features-page.py` shows the filter, `str(...)`, and link rendering. A cut confined to `key_link` therefore cannot meet item 5. **Correction:** require the features renderer’s callers to preserve labels and handle a missing href as plain text.

CX-2 — **MAJOR, §5 cut J.** “variable names a file, or a symlink: refused” conflicts with using `served_root` as the one rule. That function follows a symlink for a root outside the project’s own `docs/explainers`; its documented symlink refusal is narrower. Evidence: `sed -n '90,130p' scripts/brief-compose.py` states that bound. **Correction:** adopt the existing bound, or explicitly ask and price a change to the shared rule and its readers.

CX-3 — **MAJOR, §2 items 3 and 8.** “Each … states the exit code and text it requires.” The failure predicates still permit wrong results. Item 3 does not fail when the first run writes a page, or when the required refusal text is absent but a copy command is printed. Item 8 permits exit 0 while silently skipping an allowed case, and permits exit 4 without requiring a nonempty, exact list of skipped cases. This only partly answers round-1 CX-2 and CX-3. Evidence: the item 3 and 8 `FAILS IF` clauses in the folded spec; wave-1 Q8-A requires exit 0 to mean every case ran. **Correction:** assert every stated observation, the expected case population and actual skipped names, and require exit 4 exactly when that list is nonempty.

CX-4 — **MAJOR, §2 item 5 and §5 cut M.** “No link is dead” and “After each build, every `href` … that starts with `/` answers 200” leave same-page `#fragment` links unchecked. A wrong implementation can emit a broken index link and pass all ten items. Evidence: `rg -n 'href="#' scripts/gen-features-page.py` finds index links at lines 490, 506 and 517; item 5 selects only hrefs beginning `/`. **Correction:** resolve and check same-page fragments as well.

CX-5 — **MAJOR, §5 cut K and §7 risk 4.** “the page and the printed warning both say the tray is missing, as the backlog page does.” The backlog fallback writes the fragment and prints the warning; it does not add that warning to the page. Evidence: `sed -n '5696,5718p' scripts/gen-backlog-page.py` shows `out.write_text(fragment)` followed by `print("⚠  WITHOUT the Ask tray …")`. The owner is being offered an ending described as already shared when the page warning is an additional requirement. **Correction:** state whether the page itself must warn and price that behavior, or correct risk 4 to describe the printed warning.

CX-6 — **MINOR, §5 cut J.** “`SERVED_ROOT_PAGES`: the server’s list of pages written under the page root.” It also controls regeneration and failure-marker placement. Evidence: `rg -n 'SERVED_ROOT_PAGES' scripts/regen-pages.py` finds its use at lines 501 and 625. Adding `features` changes those paths as well as server routing. **Correction:** name `regen-pages.py` as a production reader of the list, in addition to its suite case.

## Held

The simulated fourteen-component subset reported `0 gaps`, with unresolved loads also listed. The three component closures reported 11, 10 and 10 components and the stated hours; the hook closure reported 27. The repository suites reported 80/80, 132/132 and 38/38.

In a scratch world containing the mapped files, the first features build exited 1; after the backlog build, features exited 0 under scratch `HOME`. The three-node page had three links each to `/goals` and `/goal-tree`, and four to `/backlog-table`. Both repository-specific sentences appeared. The fresh-world suites reproduced the two crashes and 37/38 anchors result. The checker refused missing goal files and passed with both valid files. The anchors command reproduced the missing-data refusal, missing-directory failures and floor failure.

The stated totals of 16.5 h, 11.5 h, 15.0 h and 14.5 h add up. The scratch copy was removed.

## Not checked

I did not run acceptance, mutation, a browser, or contact port 7391. I did not exhaustively trace every reader or every owner-option interaction. The merge-gate answers below concern the flagged paths, not a full implementation review.

## Loosening answers
LOOSENING-CHECK e7bedd3b40e9: not a loosening
LOOSENING-CHECK 9200db5c42d0: not a loosening
LOOSENING-CHECK acc94faed2fb: not a loosening
LOOSENING-CHECK 1fee8bd65d34: not a loosening
LOOSENING-CHECK b4ccdffbcd58: not a loosening
LOOSENING-CHECK 8b7ae6ef3b55: not a loosening
LOOSENING-CHECK b5625f6d6a8f: not a loosening
LOOSENING-CHECK 9d22ff349489: not a loosening
LOOSENING-CHECK d51e44a3b949: not a loosening
LOOSENING-CHECK 7de58335b2b5: not a loosening
LOOSENING-CHECK 5c33609f8ab0: not a loosening
LOOSENING-CHECK c1b73e671309: not a loosening
LOOSENING-CHECK 157366719da6: not a loosening
LOOSENING-CHECK 10591c5e5d89: not a loosening
LOOSENING-CHECK 5b3a385b8621: not a loosening
LOOSENING-CHECK 89b5db0a2827: not a loosening
LOOSENING-CHECK 143410033ada: not a loosening
LOOSENING-CHECK 3f8f2cba3a70: not a loosening
LOOSENING-CHECK b001f9e0a566: not a loosening
LOOSENING-CHECK 1eb4a0d5b358: not a loosening
LOOSENING-CHECK 286927f071e0: not a loosening
LOOSENING-CHECK c288fadbf002: not a loosening
LOOSENING-CHECK 2bfa0140c60a: not a loosening
LOOSENING-CHECK 4140c14830f9: not a loosening
LOOSENING-CHECK 9f2ab16fe162: not a loosening
VERDICT: NOT CONVERGED
