<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX-1 — BLOCKER — [gen-features-page.py:188](</Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3-t4/scripts/gen-features-page.py:188>), `pages_beside` — Claim A.** The generator can link to the wrong page. In an isolated folder containing `goals.html` with `GOALS`, `other.html` with `OTHER`, and `goals -> other.html`, `pages_beside` returned `['goals']`, but the server’s `resolve_page('/goals', folder)` returned `other.html`, containing `OTHER`. The server tries the bare name first; `pages_beside` only examines `goals.html`. This is new evidence beyond the declined extensionless-symlink case: the expected `.html` page exists, but the link goes elsewhere. The round 2 fix did not cause it. Resolve the same candidate the server will serve, and link only when it is the intended page; add this shadowing case.

**CX-2 — MINOR — [gen-features-page.py:1373](</Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3-t4/scripts/gen-features-page.py:1373>), `render` and `git_subjects` — Claim B.** The new legend says “the five newest” commits are shown, but selection takes the first five matching subjects in `git log` order, which is constrained by history, not sorted by commit date. In a temporary repository, a 2020 child appeared before its 2025 parent in the exact `git log --format=%s -n400` order used here. The round 2 wording caused this inaccurate claim. Say “the first five in git log order,” or explicitly sort by a defined timestamp before selecting.

**CX-3 — MINOR — [gen-features-page.py:1376](</Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3-t4/scripts/gen-features-page.py:1376>), `render` and `render_fragments` — Claim B.** The legend says matches are shown as links, but commits are plain text when the project has no recognized GitHub remote. With `page_markup.use_repo(None)`, rendering the matching subject `feature map (#42)` produced a `div` containing plain text and no anchor. This was introduced by the earlier legend rewrite, not the round 2 fix. Qualify the legend for projects without a recognized remote, or provide a working link in that case.

## Held

- **A:** For the tested ordinary `.html` fallback, containment and file-type cases, the checks agree with the server. CX-1 identifies a different, shadowed-name path.
- **B:** The review stem match, PR-tail requirement, slug and identifying-word rules, and five-entry cap match the code. `WAVE3_HELD_WORDS` contains the revised legend sentence word for word.
- **C:** In three isolated copies, removing `is_file`, containment, or the suffix check individually made the named changed case fail. The containment and suffix mutations exercise their named conditions. The generator mutation manifest contains 129 entries. The growth check reports 60.3 seconds against 62 seconds across the three added rows and passes.

## Not checked

- **A:** I did not exhaust every server source-selection mode or filesystem condition.
- **B:** I did not build both new-project worlds for this review.
- **C:** I did not run the older mutations, `check-explain-waves.py --wave 3 --run`, or the full sweep. The “other” schedule’s limited room is the stated known issue.

## Loosening answers
LOOSENING-CHECK ad436a24ec02: not a loosening
LOOSENING-CHECK baa69b4c7a3a: not a loosening
LOOSENING-CHECK 3feb3da29a36: not a loosening
LOOSENING-CHECK 2a9333afb5e1: not a loosening
LOOSENING-CHECK 44e70b3973e0: not a loosening
LOOSENING-CHECK afb3cbbd2361: not a loosening
LOOSENING-CHECK 1341662a562e: not a loosening
LOOSENING-CHECK 0e7d89764938: not a loosening
LOOSENING-CHECK a5885f8c50fb: not a loosening
LOOSENING-CHECK 61b56fe3b641: not a loosening
LOOSENING-CHECK 19efb041721d: not a loosening
LOOSENING-CHECK 06627db15ea6: not a loosening
LOOSENING-CHECK c456985faff0: not a loosening
LOOSENING-CHECK aff564c769bf: not a loosening
LOOSENING-CHECK be92a3e27dba: not a loosening
LOOSENING-CHECK 95401cfe3864: not a loosening
LOOSENING-CHECK 6173ce8611ea: not a loosening
LOOSENING-CHECK 171db387e22d: not a loosening
LOOSENING-CHECK dadc22d91520: not a loosening
LOOSENING-CHECK 15f67f109fc0: not a loosening
LOOSENING-CHECK 8e848fca6f4d: not a loosening
LOOSENING-CHECK 2fe84b13c761: not a loosening
LOOSENING-CHECK 4ab5416b2f92: not a loosening
LOOSENING-CHECK b66219c58705: finding: a failed composer can now lead to exit 0 after a trayless fallback page is written when no existing tray must be preserved
LOOSENING-CHECK 96613b592f68: finding: a failed composer can now produce a warning and successful trayless fallback instead of the former failure
LOOSENING-CHECK 437bb6c3b8aa: finding: a failed composer can now produce a warning and successful trayless fallback instead of the former failure
LOOSENING-CHECK f2f0cfbe5168: finding: the success line can now follow a failed composer when a permitted trayless fallback page was written
LOOSENING-CHECK 32657f49a577: not a loosening
LOOSENING-CHECK bdd03ed89616: not a loosening
LOOSENING-CHECK 745c369921b3: not a loosening
LOOSENING-CHECK 76be454c645b: not a loosening
LOOSENING-CHECK f7860de9e033: not a loosening
VERDICT: NOT CONVERGED
