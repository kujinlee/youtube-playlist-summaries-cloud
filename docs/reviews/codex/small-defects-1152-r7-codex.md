<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

**CX7-1 — BLOCKER — [scripts/transcript_browser.py:1688](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1152/scripts/transcript_browser.py:1688) — Claim D.** The new intermediate helper hides `_self_test_body` from the isolation checker’s direct-call rule. An additional unisolated route to the body now passes a check that refused it before.

I passed each revision’s source, with `def unisolated(): return _self_test_body()` appended, to the checker’s `check_source`:

```text
ae44dd2ee rc= 1 messages= ['REFUSED scripts/transcript_browser.py:3565: `_self_test_body` is the isolated suite, but it is also reached here, OUTSIDE fixture_git.isolated()']
HEAD rc= 0 messages= []
```

The command used was a Python probe importing `scripts/check-fixture-git-isolation.py`, reading each source with `git show <revision>:scripts/transcript_browser.py`, and calling `check_source` on the augmented source. The actual checker passes on the current file, but its protection against this bypass has weakened.

Smallest fix: make the isolation checker follow calls through the wrapper and refuse an outside reference to the reachable suite body; add this bypass as a checker case.

**CX7-2 — MAJOR — [scripts/transcript_browser.py:1696](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1152/scripts/transcript_browser.py:1696), [scripts/transcript_browser.py:2756](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1152/scripts/transcript_browser.py:2756) — Claim B.** The title-span cases can now pass an implementation that uses the wrong production drain. In a scratch copy I replaced the `KILL_DRAIN` term in `child_span` with the literal `2` and ran the suite:

```text
$ python3 <scratch>/mutant/scripts/transcript_browser.py --self-test
160/160 self-test cases passed
```

A direct probe of that same mutant showed the lost distinction:

```text
drain 5 mutant span 4 expected 1
drain 2 mutant span 4 expected 4
```

The old suite’s P20 assertion expected 1 with the production value; the new suite calculates both sides with 2. Smallest fix: retain an assertion that exercises `child_span` with the production value 5, independently of the shortened drain used for the expensive suite operations.

**CX7-3 — MAJOR — [scripts/transcript_browser.py:1696](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1152/scripts/transcript_browser.py:1696), [scripts/transcript_browser.py:2834](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1152/scripts/transcript_browser.py:2834) — Claim C.** P12 checks immediately whether the killed group is empty. Reducing the drain from five seconds to two gives a slow group less time to disappear before that assertion. A controlled probe of `end_pass`, with a simulated group that remains live until three seconds, gave:

```text
drain 5 P12 sees live: False elapsed: 3.25
drain 2 P12 sees live: True elapsed: 2.0
```

This demonstrates the changed threshold; it is not an observation of a real slow Linux runner. Smallest fix: give this timing-sensitive case the original drain, or wait for group disappearance separately with the original allowance before asserting.

**CX7-4 — MAJOR — [scripts/transcript_browser.py:1692](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1152/scripts/transcript_browser.py:1692) — Claim A.** The entire suite does not use two seconds: P18 deliberately substitutes 0.6 seconds for its synthetic `end_pass` trials. The existing local override is restored afterward.

```text
$ rg -n 'saved = os.killpg|globals\(\)\["_proc_stats"\], globals\(\)\["KILL_DRAIN"\] =|globals\(\)\["KILL_DRAIN"\] = 2' scripts/transcript_browser.py
1696:    globals()["KILL_DRAIN"] = 2
2982:                saved = os.killpg, globals()["_proc_stats"], globals()["KILL_DRAIN"]
2984:                globals()["_proc_stats"], globals()["KILL_DRAIN"] = (lambda: stats(k.pid)), 0.6
2990:                    globals()["_proc_stats"], globals()["KILL_DRAIN"] = saved[1], saved[2]
```

Smallest fix: qualify the wrapper’s description and claim to acknowledge P18’s local override.

## Held

- **A:** A probe confirmed restoration to 5 after both a normal return and an exception from the suite body.
- **B:** The loaded bounds remain 140 and 152; `child_span` reads the current global; a newly started Python child read 5.
- **D:** `python3 scripts/check-fixture-git-isolation.py` passed, and the current suite call remains inside the isolated block. CX7-1 limits what the passing gate proves.
- **E:** Row 1153 correctly identifies the P20 comment’s mismatch: `child_span(19, 10)` is 4 in that case.

## Not checked

- **C:** No slow Linux runner was available; the timing result above is simulated.
- **A–D:** The two original long-running mutations were not rerun, so their completion within 600 seconds was not measured.

## Loosening answers
LOOSENING-CHECK 9b94b56218ba: not a loosening
LOOSENING-CHECK 3df5dc3bd59d: not a loosening
LOOSENING-CHECK dca0a54f2ef5: not a loosening
LOOSENING-CHECK 4cfcb83265e5: not a loosening
LOOSENING-CHECK 803d567fca3c: not a loosening
LOOSENING-CHECK b36a1f0a1355: not a loosening
LOOSENING-CHECK e5ecf4e76db5: not a loosening
LOOSENING-CHECK eede1648282d: not a loosening
LOOSENING-CHECK 398b0b471546: not a loosening
LOOSENING-CHECK 42bf7238ec44: not a loosening
LOOSENING-CHECK ac8f2fd732db: not a loosening
LOOSENING-CHECK 38f18a1ca658: not a loosening
LOOSENING-CHECK a8c57e4037ec: not a loosening
LOOSENING-CHECK 5d0b8067a3b0: not a loosening
LOOSENING-CHECK e8ded4f0afe2: not a loosening
LOOSENING-CHECK aa174ebfd141: not a loosening
LOOSENING-CHECK f147366b062d: not a loosening
LOOSENING-CHECK 9fa50bc4c0f4: not a loosening
LOOSENING-CHECK 5a626b4f26a2: not a loosening
LOOSENING-CHECK d319fb1371c8: not a loosening
LOOSENING-CHECK 97e88d3aecb0: not a loosening
LOOSENING-CHECK 90dff0d38df7: not a loosening
LOOSENING-CHECK e4b4084cbf17: not a loosening
LOOSENING-CHECK ce250dbea0a4: not a loosening
LOOSENING-CHECK 76be1df6416f: not a loosening
LOOSENING-CHECK 2576240752c7: not a loosening
LOOSENING-CHECK 5af7fe68d334: not a loosening
LOOSENING-CHECK 4ed918f278c8: not a loosening
LOOSENING-CHECK 72971964cc68: not a loosening
LOOSENING-CHECK a526bae962be: not a loosening
LOOSENING-CHECK 130a81534a83: not a loosening
LOOSENING-CHECK 172e61c2d356: not a loosening
LOOSENING-CHECK d09c57408835: not a loosening
LOOSENING-CHECK 85ea836f693e: not a loosening
LOOSENING-CHECK 02e2b0e25f77: not a loosening
LOOSENING-CHECK b23c130806ca: not a loosening
LOOSENING-CHECK a948ddf68e3f: not a loosening
LOOSENING-CHECK 87a9bdbf8201: not a loosening
LOOSENING-CHECK e1de25cc33d8: not a loosening
LOOSENING-CHECK df718fc310c1: not a loosening
LOOSENING-CHECK 81c5ecd32323: not a loosening

VERDICT: NOT CONVERGED
