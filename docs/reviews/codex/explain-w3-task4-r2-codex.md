<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX-1 — MAJOR — [gen-features-page.py:188](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3-t4/scripts/gen-features-page.py:188), `pages_beside` — Claims A and B.**

The function does not apply the server’s complete candidate rule. In a temporary folder, `goals.html → a.txt` made `pages_beside` return `["goals"]`, but `served_candidate("/goals", root)` returned `None`: the server checks the **resolved target’s extension**. Conversely, with no `goals.html` and `goals → real.html`, `pages_beside` returned `[]`, while `served_candidate("/goals", root)` returned the contained `real.html` file. The server considers the extensionless URL before trying `.html`.

A generated page can therefore link to an unservable destination or omit a servable one and name it as missing. The round 1 fix caused the first mismatch by adding containment without the resolved-extension check; the extensionless-candidate omission predates that fix within this task.

**Fix:** share or reproduce the server’s ordered candidate selection, including resolution, containment, resolved suffix and file checks. Add both cases to the generator test.

**CX-2 — MINOR — [gen-features-page.py:1373](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3-t4/scripts/gen-features-page.py:1373), `render`; [check-explain-waves.py:2807](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3-t4/scripts/check-explain-waves.py:2807), `WAVE3_HELD_WORDS` — Claim C.**

The revised sentence says a matching commit attaches on the slug or **two** identifying words. `subject_matches` deliberately requires only one when the slug has one identifying word. A direct call returned `slug_words("the-screen") == ["screen"]` and `subject_matches("screenwriter (#1)", "the-screen", ["screen"]) == True`, even though neither the slug nor two identifying words occurs in the subject. `collect` also caps changes at five, so a match need not appear on the page.

The round 1 fix rewrote this sentence but retained the inaccurate two-word rule. **Fix:** describe the one-word exception and the display cap accurately, and update the held sentence.

**CX-3 — MINOR — [check-explain-waves.py:3587](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3-t4/scripts/check-explain-waves.py:3587), `w3_held_rule` — Claim C.**

The target compares the **union** of the two worlds’ words with the held set. A direct rule probe with held words `{a, b}`, one world showing only `{a}`, and the other showing `{a, b}` returned `(True, "2 pieces of the page's own words, all held")`. Thus losing a sentence on one page need not turn this target red if the other page retains it.

This union is prescribed by the existing wave-3 specification; it was not caused by the round 1 fix. It nevertheless does not establish the stronger claim requested for this review. **Fix:** if each reworded legend sentence must be present on each first page, check those sentences per world in addition to the specified union comparison.

## Held

- **A:** The ordinary containment cases use resolved paths. A contained page symlink is accepted; an escaping page symlink, broken link and directory do not pass `pages_beside`’s file-and-containment test. CX-1 identifies differences from the server’s full selection rule.
- **B:** The code limits default builds whether the root setting is present or absent, prints one line for omitted names, and leaves explicit `--out` and `--fragment-only` builds unrestricted. CX-1 qualifies which names are treated as present.
- **C:** Both revised sentences are present in `WAVE3_HELD_WORDS`. The review filename match is the case-sensitive stem containment described. CX-2 and CX-3 qualify the remaining claims.
- **D:** Missing and null `expect` contribute no names; strings and lists of case names are flattened as the mutation runner treats them. I found no hidden named case among those forms.
- **E:** The two new mutations address the unset-root and escaping-symlink behaviours, and the re-anchored mutation forces output flags to use the default root’s page set. The committed growth check reports **48.3 seconds** growth against **49 seconds** from the two rows and passes.

## Not checked

- **A:** I did not test names differing only in case on a case-insensitive filesystem, filesystem races, or HTTP requests. The probes called the production candidate selector directly.
- **B:** I did not run full generator builds in this round.
- **C:** I did not build both new-project worlds or remove each sentence from a real generated page; CX-3 probes the production comparison rule with controlled word sets.
- **D:** I did not run the mutation sweep. Invalid mixed-type expectations were not treated as accepted case-name lists.
- **E:** I inspected the changed case and mutation anchors but did not rerun each mutation or establish that removing every behaviour named by the case makes it red. I did not run the older mutations, `check-explain-waves.py --wave 3 --run`, or the full sweep. The limited room in the “other” schedule is the stated known issue.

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
