<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX-1 — BLOCKER** — [scripts/check-explain-waves.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3-t5/scripts/check-explain-waves.py:4007), `accept_wave3` / `links_seen`

- **Claim A:** The acceptance cannot return 0 when the first page breaks P5, and no earlier step changes its folder in a way that hides a fault.
- **What is true:** The links step follows the cached first-page HTML only *after* the tray and Refresh steps. Their side effects can change the files the server will find. In an isolated offline run, a stand-in first page linked to `/foo` while `foo.html` was absent. The tray driver then created `foo.html` before posting its marker. All five steps reported MET and acceptance returned **rc 0**. The link was dead when the first page was built, contrary to P5(d).
- **Fix induced:** Yes. The round 1 fix moved the links step after the tray and Refresh steps.
- **Fix:** Follow and record the first page’s links against the page root as it stood immediately after that build, before running steps that can change the root. Use those recorded answers when judging P5.

## Held

- **A:** Refuted by CX-1. The first page’s HTML is carried forward, but its link destinations are observed later.
- **B:** The ordinary tray, Refresh and links targets still build their own first page and pass it to the corresponding helper. I found no loss in their rules from the round 1 changes.
- **C:** The round 1 cleanup covers the tested partial-world failure path; I found no caller-owned removal in the reviewed paths.
- **D:** A started server that gives no response is treated as NOT MET on the examined request paths.
- **E:** The three new mutation edits target the named rebuild or cleanup behavior; the re-anchored edit still bypasses `world_refusal`.

## Not checked

- **A:** I did not exhaust every possible P2, P4, P5 or P6 fault.
- **B:** I did not run the three ordinary targets.
- **C:** I did not prove cleanup for every exception or interruption point.
- **D:** I did not exercise every server failure mode.
- **E:** I did not rerun the mutations or independently time the growth rows. As stated in the request, the older mutations and the wave 3 `--run` were not run.

## Loosening answers
LOOSENING-CHECK 08b189886428: not a loosening
LOOSENING-CHECK 185a044528c4: not a loosening
LOOSENING-CHECK ad436a24ec02: not a loosening
LOOSENING-CHECK baa69b4c7a3a: not a loosening
LOOSENING-CHECK 3feb3da29a36: not a loosening
LOOSENING-CHECK 2a9333afb5e1: not a loosening
LOOSENING-CHECK 44e70b3973e0: not a loosening
LOOSENING-CHECK afb3cbbd2361: not a loosening
LOOSENING-CHECK 1341662a562e: not a loosening
LOOSENING-CHECK 0e7d89764938: not a loosening
LOOSENING-CHECK 61b56fe3b641: not a loosening
LOOSENING-CHECK 19efb041721d: not a loosening
LOOSENING-CHECK 06627db15ea6: not a loosening
LOOSENING-CHECK c456985faff0: not a loosening
LOOSENING-CHECK aff564c769bf: not a loosening
LOOSENING-CHECK be92a3e27dba: not a loosening
LOOSENING-CHECK 95401cfe3864: not a loosening
LOOSENING-CHECK 315b11ea24c0: finding: a wave 2 injected finder can hand out a busy or live port first and a free port next, and the branch proceeds where master refused the first port
LOOSENING-CHECK f58123870c5f: not a loosening
LOOSENING-CHECK b0f5d92ebeeb: not a loosening
LOOSENING-CHECK 304fa38901ee: not a loosening
LOOSENING-CHECK 41554507c53e: not a loosening
LOOSENING-CHECK 0572680478a8: not a loosening
LOOSENING-CHECK 72a5a8bd08dc: not a loosening
LOOSENING-CHECK fda55157a069: not a loosening
LOOSENING-CHECK c37a9dc5ef4c: not a loosening
LOOSENING-CHECK 82ae5fee872c: not a loosening
LOOSENING-CHECK f0c89946aa74: not a loosening
LOOSENING-CHECK f4c06d219336: not a loosening
LOOSENING-CHECK 8bbb8461385c: not a loosening
LOOSENING-CHECK 0bfe361f1a83: not a loosening
LOOSENING-CHECK 8d4ef76948fe: not a loosening
LOOSENING-CHECK 6173ce8611ea: not a loosening
LOOSENING-CHECK 171db387e22d: not a loosening
LOOSENING-CHECK dadc22d91520: not a loosening
LOOSENING-CHECK 15f67f109fc0: not a loosening
LOOSENING-CHECK 8e848fca6f4d: not a loosening
LOOSENING-CHECK 2fe84b13c761: not a loosening
LOOSENING-CHECK 4ab5416b2f92: not a loosening
LOOSENING-CHECK b66219c58705: not a loosening
LOOSENING-CHECK 96613b592f68: not a loosening
LOOSENING-CHECK 437bb6c3b8aa: not a loosening
LOOSENING-CHECK f2f0cfbe5168: not a loosening
LOOSENING-CHECK 32657f49a577: not a loosening
LOOSENING-CHECK bdd03ed89616: not a loosening
LOOSENING-CHECK 745c369921b3: not a loosening
LOOSENING-CHECK 76be454c645b: not a loosening
LOOSENING-CHECK f7860de9e033: not a loosening
VERDICT: NOT CONVERGED
