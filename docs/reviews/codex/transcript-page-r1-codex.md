<!-- codex-review: model=gpt-6.1-terra -->

**Four findings require changes**, including script execution from transcript content.

1. **BLOCKER — transcript Markdown executes active HTML** — [transcript_browser.py:456](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-tp-r1-cx/scripts/transcript_browser.py:456)

   **Evidence:** An assistant text block containing `<img src=x onerror=alert(1)>` is initially escaped in the generated HTML. When its section opens, `render()` passes its text to `marked` and assigns the result to `innerHTML`. The bundled `marked` returned `<img src=x onerror=alert(1)>` for that input, so the image error handler executes. It also returned an active `href="javascript:alert(1)"` for `[click](javascript:alert(1))`. A search that opens a matching section invokes the same renderer.

   On `127.0.0.1:7391`, injected script runs with the server’s origin. It can read the transcript page and make same-origin requests, including POSTs to the server’s other endpoints that pass the Origin check.

   **Fix:** Sanitize rendered Markdown with a maintained HTML sanitizer configured to remove event handlers, unsafe elements and dangerous URL schemes before assigning it to the DOM. Add browser-level tests for raw HTML, URL schemes and search-triggered rendering.

2. **High — an interrupted custom-output build can leave transcript text committable** — [transcript_browser.py:326](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-tp-r1-cx/scripts/transcript_browser.py:326)

   **Evidence:** In a temporary Git repository, I ignored only `private.html`, built to that path, and made `os.replace` raise after the temporary write. `git status --short --untracked-files=all` showed `?? .private.html.<pid>.tmp`; that file contained the synthetic transcript text. The check verifies the final filename, but the temporary filename has a different ignore status. A crash can also leave it behind. I did not observe real transcript text in a tracked file.

   **Fix:** Require both output and temporary paths to be ignored before writing, or restrict output to the protected cache directory. Clean up temporary files on failure and test an interrupted replacement.

3. **Medium — refresh accepts a missing Origin** — [explainer-serve.py:3149](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-tp-r1-cx/scripts/explainer-serve.py:3149)

   **Evidence:** For host `127.0.0.1:7422`, `cross_site(None, host)` returned `False`, so the refresh route proceeds without an Origin. The same predicate refused `null` and `http://127.0.0.1:7423`, and accepted the matching origin. This contradicts the stated requirement that refresh needs a same-origin header; the shared predicate explicitly permits missing headers.

   **Fix:** Require a present, valid, matching Origin specifically for `/transcripts/refresh`, and add route tests for missing, `null`, different-port and matching origins.

4. **Medium — overlapping sessions are merged under the wrong prompt** — [transcript_browser.py:219](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-tp-r1-cx/scripts/transcript_browser.py:219)

   **Evidence:** Given, in timestamp order, user prompt `session A`, user prompt `session B`, then assistant text `reply A` from session A, `sections()` placed `reply A` in B’s section and left A empty. It keeps one `cur` across all sessions after sorting records together.

   **Fix:** Maintain the current section and tool-result association per session, then sort the completed sections for display. Test interleaved sessions.

The self-test’s claim that transcript scripts never run checks the generated HTML source, not the browser after Markdown rendering. Three hand-applied mutations in temporary copies all remained **green, 22/22**: replacing Markdown rendering with plain text, replacing atomic rename with a direct output write, and skipping symlinked transcript files. These demonstrate coverage gaps for rendering behavior, atomicity, and symlink behavior; they do not establish that every one of the 22 cases is ineffective.

The archive comparison reproduced **381 edges** at local `origin/master` and **384** in the worktree, with exactly the three stated additions and no removals. The mutation run killed all 13 registered mutations.

| Requested command | rc | Result |
|---|---:|---|
| `python3 scripts/transcript_browser.py --self-test` | 0 | 22/22 passed |
| `python3 scripts/explainer-serve.py --self-test` | 0 | 444/444 passed |
| `python3 scripts/check-plan-code.py --mutate . --only scripts/transcript_browser.py` | 0 | 13/13 killed |
| `python3 scripts/check-shipping-sets.py --self-test` | 0 | 214/214 passed |

**NOT RUN**

- A live browser execution probe and live server probe on port 7422; the active HTML output was verified with the bundled `marked` parser and the page’s DOM assignment was inspected.
- A complete fault-injection matrix for concurrent builds, unreadable files and process termination. The code uses a lock with `finally` release and an atomic rename for the normal output, but those scenarios were not independently exercised.
- An exhaustive audit of every registration and every self-test claim; the edge pin and the reported mutation results were independently checked.

VERDICT: NOT CONVERGED
