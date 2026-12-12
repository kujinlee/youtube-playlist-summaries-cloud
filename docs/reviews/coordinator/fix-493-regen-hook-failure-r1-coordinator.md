# Round 1 — `fix-493-regen-hook-failure` — coordinator — both halves NOT CONVERGED; markers moved under the lock and beside the generator's page

```yaml
round: 1
fixes_nontrivial: true
subject: fix-493-regen-hook-failure
halves:
  claude: ran
  codex: ran
findings:
  - {id: CX1-H1, severity: High, aim: deliverable, fix_induced: false, component: marker-writes, disposition: fixed}
  - {id: CX1-H2, severity: High, aim: deliverable, fix_induced: false, component: refresh-timeout, disposition: fixed}
  - {id: CX1-M1, severity: Medium, aim: deliverable, fix_induced: false, component: marker-writes, disposition: fixed}
  - {id: CX1-M2, severity: Medium, aim: deliverable, fix_induced: false, component: rebuild-failed-read, disposition: fixed}
  - {id: CL1-M1, severity: Medium, aim: deliverable, fix_induced: false, component: due-pages, disposition: fixed}
  - {id: CL1-L1, severity: Low, aim: deliverable, fix_induced: false, component: hook-message, disposition: fixed}
  - {id: CL1-L2, severity: Low, aim: deliverable, fix_induced: false, component: after-edit-exit, disposition: fixed}
  - {id: CL1-L3, severity: Low, aim: deliverable, fix_induced: false, component: marker-writes, disposition: fixed}
  - {id: CL1-L4, severity: Low, aim: deliverable, fix_induced: false, component: self-test-isolation, disposition: fixed}
  - {id: CL1-L5, severity: Low, aim: deliverable, fix_induced: false, component: mtime-compare, disposition: fixed}
  - {id: CL1-L6, severity: Low, aim: deliverable, fix_induced: false, component: marker-writes, disposition: fixed}
```

**Subject:** `ca670b7b1`. Reviews: `docs/reviews/codex/fix-493-regen-hook-failure-r1-codex.md`,
`docs/reviews/claude/fix-493-regen-hook-failure-r1-claude.md`.
**Fold:** `8bbeecc8d` (+ sweep-growth row `055496cc4`, 425 s).

One writer, one rule. `explainer-serve.py` now holds the marker's ONLY writer, `mark_failed(page, note, since_ns)`, and
the rule for where it goes: **beside the file the generator writes** (`generated_page` = `GENERATED_DIR / <page>.html`,
the directory every generator's `DEFAULT_OUT` names). The reader, `/_stale`, reads beside the served target. A writer
that holds the tree lock dates its marker now. A writer that does not hold it (a CANNOT RUN, a crash, a Refresh
timeout) back-dates it to when its attempt began, so any rebuild that finished after that outranks it.

- **CX1-H1 (High) = CL1-L3 → FIXED.** `mark_pages` runs inside `with tree_for()`, so a run's markers are written and
  removed while it still holds the lock. The CANNOT RUN and crash paths hold no lock, so their markers are back-dated
  to `began_ns`. Two cases cover this. "a run's markers are written and removed BEFORE it lets go of the tree lock"
  uses a fake tree that snapshots the markers in its `finally`. "a CANNOT RUN's marker is back-dated to the run's
  start" has another run rebuild `goals` while this one waits; that page then reads not-failed and the other two read
  failed. Both went red with the fix reverted (mutations below).
- **CX1-H2 (High) → FIXED.** On a Refresh timeout the server calls `mark_failed(generated_page(want), …,
  since_ns=began_ns)` itself, because the runner was SIGTERMed before it could mark anything. If that write fails,
  the 504 body says so. Case "a Refresh TIMEOUT marks the page it asked to rebuild FAILED — and a page the runner did
  rewrite before the deadline outranks that marker". **BOUND:** a hook run that Claude Code itself kills (its hook
  timeout) is a SIGKILL, so it leaves no marker. No code path survives that signal.
- **CX1-M1 (Medium) = CL1-L6 → FIXED.** Writers mark beside `generated_page`, never in the served `ROOT`. With
  `EXPLAINER_SERVE_ROOT` pointing elsewhere, a Refresh's successful run removes the marker beside the page it
  actually rebuilt, and a custom root shows no stale banner for a page it does not serve as a generator output. The
  `mark_pages` docstring now says this; the false "served root is where every generator writes" is gone. Two cases.
  "a marker is written beside the generator's page (GENERATED_DIR), not in the server's ROOT" redirects both
  directories to scratch. "every generator writes its page into the directory the markers go to" checks the
  premise, by AST, from an independent literal: each `DEFAULT_OUT` and the server's `GENERATED_DIR` spell
  `pathlib.Path.home() / 'explainers'`.
- **CX1-M2 (Medium) → FIXED.** `rebuild_failed` now fails closed. Only `FileNotFoundError` on the marker reads as
  "no failure". Any other `OSError`, or a page whose stat fails beside a marker, reads as failed. Case "a
  failed-rebuild marker that exists but cannot be read reads as FAILED (fails closed); one exactly as old as its
  page is a failure too; an absent one is not" uses a self-loop symlink marker, an equal-mtime marker and an absent
  one.
- **CL1-M1 (Medium) → FIXED.** `main` decides which pages are due (the table, `pages_for`) BEFORE it loads the
  server, and returns 0 when none are due. A broken `explainer-serve.py` therefore no longer turns every Edit/Write
  into exit 2. When a page is due, the CANNOT RUN also says no FAILED banner was raised. Case "a server that RAISES
  on load leaves an edit that is due no page silent at rc 0; a merge exits 2 …". The SIGTERM-during-load case's
  harness now writes the payload up front, because `--hook` reads stdin before it loads the server.
- **CL1-L1 → FIXED.** `regen-pages.sh` no longer says "(each carries a banner)". `mark_pages` reports the pages it
  actually marked ("FAILED banner raised on: …"). The crash path (`except Exception` after the pages are named) now
  marks them too, and a server that did not load says no banner was raised. Case "a run that crashes after naming
  its pages marks every one of them, and says so".
- **CL1-L2 → FIXED.** `--page X --after-edit` that CANNOT RUN exits `CANNOT_CHECK` (75), writes no marker, and says
  the page was NOT checked and is unchanged. A generator that itself exits 75 there is reported as 1, so the code
  stays unambiguous. All three edit hooks (`regen-goals-page.sh`, `regen-features-page.sh`, `regen-backlog-page.sh`)
  turn 75 into exit 2 with "could NOT be checked … unchanged (no FAILED banner)" and never say "now STALE". Cases:
  the runner-side one, and one that runs each real edit hook against a fake runner exiting 75.
- **CL1-L4 → FIXED.** Both `main(["--all"], …)` self-test calls pass a scratch `pages_dir`. `mark_pages` refuses
  the real generated directory inside the suite and says so. Its case points the "real" directory at scratch too,
  so a mutant that drops the refusal cannot touch `~/explainers`.
- **CL1-L5 → FIXED for `>=`, DECLINED for the shell hooks.** `>=` is pinned two ways: the equal-mtime element of
  the M2 case, and a `marked > page` mutation that it kills. The shell hooks cannot be mutation targets: the harness
  requires an entry's `file` to equal `scripts/<manifest stem>.py`, so a `.claude/hooks/*.sh` has no manifest. As a
  stand-in, each hook's `exit 2` was reverted to `exit 0` by hand in a scratch copy, and the hook cases went red
  (5 of 5 red: `regen-pages.sh` and `regen-goals-page.sh` exit 0 on a failure, and each of the three edit hooks with its 75 branch removed).

Mutations (12 new, 9 re-anchored, each run by hand against a scratch copy of the tree): 21 of 21 KILLED by the case they name (regen-pages.py 8 new + 7 re-anchored; explainer-serve.py 4 new + 2 re-anchored). Manifests: regen-pages.json 72 -> 80, explainer-serve.json 294 -> 298.
Round 2 alternates: Codex half; Claude half is the gap.
