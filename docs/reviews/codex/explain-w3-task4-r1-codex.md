<!-- codex-review: model=gpt-6.1-sol effort=high -->

**Four findings.**

**CX-1 — MAJOR — [gen-features-page.py:3194](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3-t4/scripts/gen-features-page.py:3194), `main` — Claims A, C.**

`is_file()` accepts a page symlink whose target is outside the served root. In an isolated build, `pages/goals.html → ../outside.html` produced exit 0, `/goals#…` links, and an absent-page line naming only `backlog-table, goal-tree`. The server’s production resolver returned `None` for `/goals`; its retirement classifier returned `('refused', 'its symlink chain leaves the served root')`.

**Fix:** determine presence using the server’s serving rules, including symlink confinement. Preserve support for a symlinked root. Add cases for both contained and escaping page symlinks.

**CX-2 — MAJOR — [check-explain-waves.py:3782](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3-t4/scripts/check-explain-waves.py:3782), `fetch_w3_mutations` — Claim G.**

The repair handles strings and lists, but an omitted `expect` remains a crash. I passed a structurally valid mutation without `expect` through `check-plan-code.load_manifests`: it returned the entry with no problems. The wave fetch instead raised `KeyError: 'expect'`. An explicit null raised `TypeError` during flattening.

Thus a later, otherwise valid manifest addition can make this target NOT RUN.

**Fix:** normalize optional expectations consistently with the mutation runner. An omitted expectation contributes no case names and cannot satisfy a cut’s required mutation. Test this alongside strings, lists and missing-cut rejection.

**CX-3 — MINOR — [check-explain-waves.py:2818](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3-t4/scripts/check-explain-waves.py:2818), `WAVE3_HELD_WORDS`; `gen-features-page.render` — Claim F.**

“Two of the six sources are keyword matches, and are lower bounds” is generic, but its lower-bound guarantee is false. Matching permits false positives as well as omissions.

An isolated build attached both an unrelated `welcome-screenprinting.md` review and the commit `Repair screenwriter and welcomes-helper (#1)` to `welcome-screen`. The matching result can therefore overstate relevant material.

**Fix:** describe these as heuristic matches that can miss or misattribute material, and update the held text.

**CX-4 — MINOR — [sweep-growth.jsonl:433](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3-t4/scripts/sweep-growth.jsonl:433), Task-4 allowance — Claim I.**

The 24-second row is insufficient. Running:

```text
python3 scripts/check-sweep-growth.py --base 257bbccf0
```

exited 1: growth was 24.3 seconds against 24 seconds allowed. The exact added cost is `2 × 12 + 0.256 = 24.256` seconds.

**Fix:** allow 25 seconds, or retire sufficient priced cost.

## Held

- **A:** Ordinary empty/one/two/three-page builds behaved correctly. Directories and dangling symlinks were omitted; contained page symlinks and a symlinked root worked. Relative and unset roots worked. CX-1 refutes the unrestricted claim.
- **B:** Heading words and row text remained. An existing row with an absent page stayed unmarked; a nonexistent row retained its missing-row mark.
- **C:** Ordinary absence lists were exact, disappeared when complete, and were absent on the refused build tested. CX-1 supplies the exception.
- **D:** Builds using this repository’s real inputs before and after the change produced equal pages after timestamp normalization, with equal href sets. Explicit output and fragment cases retained all three destinations.
- **E:** Normal, nested and exceptional exits restored the page filter. Same-process representative calls regained their links. Only `only_pages` assigns the filter after initialization.
- **F:** Read all 45 entries. Apart from CX-3, found no repository-specific assertion in them. Removing either direction of the held-word comparison made its new case red.
- **G:** All 18 target IDs are required and pinned in CI. String/list flattening worked; reverting it made the new case red. Removing each cut’s named mutations made the rule red.
- **H:** The three new manifest mutations and the rebound mutation triggered their named failures. Heading-word, diagnostic, `None`-href and unset-root mutations also triggered the relevant cases. M6 survived the plan’s blanket mutation because its three stand-ins exist; the targeted unset-root mutation made it red. The changed Task-2 case still checks its destination and page-equivalence claim.
- **I:** Manifest pins agree. Suites passed `340/340` and `126/126`; the 37 directly invoked wave-3 cases passed. The rebound mutation produced `/backlog-table#i5a` and failed its named case. The growth allowance fails as CX-4 describes.

## Not checked

- **A:** No HTTP requests or browser execution. Server rejection was established through production resolver/classifier calls. Composer and script link paths were inspected.
- **B:** Not every possible author-written Markdown form was exercised.
- **C:** No filesystem changes raced against a build.
- **D:** No comparison against an independently saved deployed page.
- **E:** Did not render all four other callers end to end; checked restoration, their call sites and representative calls.
- **F:** Script-created text and states absent from both worlds remain outside the held-word check, as the spec explicitly permits.
- **G:** Cached passed-case names were used for the production mutation observation; this was not evidence that every older mutation was killed.
- **H:** Did not establish historical red-first execution or run every older mutation.
- **I:** Did not run the full sweep or remeasure CI duration.

No network was reached, no server was started, and no repository file changed. The scratch folder was deleted.

The composer-path loosening answers below describe the P8-authorized cut-K fallback already present at the review base; they are not additional Task-4 defects.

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
