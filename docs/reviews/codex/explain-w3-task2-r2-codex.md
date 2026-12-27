<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX-4 — MAJOR** — [gen-features-page.py, `main`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3-t2/scripts/gen-features-page.py:2577)

**Claims A and C:** Moving the composer to the caller’s directory preserves builds that previously succeeded.

**What is true:** The composer’s `served_root()` also uses its current directory to decide whether to refuse a symlink. In a temporary fixture, I set `EXPLAINER_SERVE_ROOT` to the caller’s `docs/explainers` symlink, provided a tray there, and used an absolute `--out` elsewhere. The generator at `9f64d4db2` returned 0 and wrote the page; the current generator returned 1 and wrote no page, reporting the symlink refusal. The reverse also occurs: when the symlink is the generator checkout’s `docs/explainers` and the caller is elsewhere, the old generator refused and the current one wrote the page.

**Round 1 fix caused it:** Yes. Removing `cwd=ROOT` changes which directory the composer considers its own project.

**Fix:** Preserve the intended caller-relative output behavior while explicitly resolving the composer’s root-validation context. Add regression cases for both symlink arrangements and decide how compatibility with the existing `served_root` rule should be maintained.

## Held

- **A:** In a small isolated fixture with the root unset, builds from the generator tree and a different Git project both succeeded and produced identical pages. The generated fragment is untyped, so the composer’s cwd-dependent `walk_repo` fallback does not affect its `kind`, `walks`, or topic-subject handling. The symlink case above refutes the broader claim.
- **B:** `regen-pages.py` launches generators from the fresh tree but converts a set served root to an absolute path first; its marker lookup uses the server’s root for features. Refresh delegates to the runner.
- **C:** The wiring assertion is now a single call before either fragment write and before the default output directory is created. CX-4 refutes the claim that no previously building input is refused.
- **D:** The two new cases target the changed cwd and the wiring refusal respectively. Existing `_ROOT_SETTINGS` values do not begin with `./`, so the helper’s changed interpretation does not alter those settings.
- **E:** I found no newline-bearing case name in the examined dynamic name constructions. CX-3’s stated distinction is accurate: the standing case compares two current builds, while the coordinator records the separate historical comparison.
- **F:** The pricing note identifies the local comparison and labels the resulting cost an estimate. The growth rows describe the added mutations and repricing; the bootstrap header correctly qualifies the home-root statement with the root being unset.

## Not checked

- **A:** I did not run the full cross-product of roots, output paths, and caller directories, or verify every tray and link against an old build.
- **B:** I did not run the server, hooks, CI, or a full regeneration.
- **D:** I did not execute the two mutations or independently demonstrate their named cases going red.
- **E:** I did not exhaustively execute both suites to enumerate every runtime case name.
- **F:** I did not independently reproduce the owner’s timing measurements. As instructed, the older mutation sweep and wave run were not run.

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
LOOSENING-CHECK 8e848fca6f4d: not a loosening
LOOSENING-CHECK 4ab5416b2f92: finding: a symlink at the generator checkout's docs/explainers is accepted when the caller is elsewhere, although the old composer refused it
LOOSENING-CHECK b66219c58705: not a loosening
LOOSENING-CHECK 96613b592f68: not a loosening
LOOSENING-CHECK f2f0cfbe5168: not a loosening
LOOSENING-CHECK 745c369921b3: not a loosening
LOOSENING-CHECK 76be454c645b: not a loosening
LOOSENING-CHECK f7860de9e033: not a loosening
VERDICT: NOT CONVERGED
