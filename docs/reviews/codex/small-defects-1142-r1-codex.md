<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX1-1 — BLOCKER — [scripts/check-explain-waves.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1142/scripts/check-explain-waves.py:1980), claims B and C.** A generator can write elsewhere and still be judged MET. When its printed path contains `  (`, `wrote_path` cuts it there; if a file exists at the shortened path, `under_root_rule` accepts that file. The old reader refused this example because it cut at the earlier space in TMPDIR.

In a changed scratch copy, the trial created an old `root/page.html` and wrote a new `root/page.html  (elsewhere`, then passed the actual output and file observations through the branch’s parser and rule:

```text
$ HOME="$scratch/home" TMPDIR="$scratch/tmp space" /usr/local/bin/python3 "$scratch/trial.py"
wrong parsed= '/tmp/wave-review-GEkFpd0i/tmp space/root/page.html' old= '/tmp/wave-review-GEkFpd0i/tmp' verdict= True
```

The smallest fix is an unambiguous generator-to-checker path protocol, with a regression case that creates both the shortened file and the differently named output file. Checking only that the shortened path exists cannot resolve this ambiguity.

## Held

- **A:** The two page generators read here are `gen-backlog-page.py` and `gen-features-page.py`; their ordinary write lines append a two-space parenthesized note. The parser trial preserved single spaces, a single parenthesis, two spaces without a following parenthesis, and non-ASCII letters. It also read a line without a note. It cuts the documented `  (` boundary.
- **B:** In the scratch trial, a nonzero generator exit, a missing named file, a later valid `wrote` line after a missing first path, and a prefixed lookalike line all returned false. CX1-1 is the counterexample.
- **C:** With a real wave 2 target and TMPDIR containing `  (`, the page was written but the check exited 1 and said `NOT MET`, including “no file is at it.” It fails visibly.
- **D:** The changed runner passes its spaced run directory as TMPDIR to the parts and removes it in `finally`. The failure-case mutations that remove the TMPDIR binding or cleanup both made their named case red.
- **E:** The three new mutations and two mutations re-bound to the cleanup case went red through their named cases. The scratch mutation command returned, respectively, `RED` for the space reader, note reader, run-folder name, part TMPDIR binding, and run-folder removal.
- **F:** Both real targets passed in the scratch project with ordinary TMPDIR and with a space in TMPDIR. Each invocation ended `1 met, 0 not met, 0 not run` with exit 0.
- **G:** The changed mutation pin increases by three, matching the three added entries; the growth row charges three mutations. The changed reader docstring states its `  (` cut.
- **H:** The answers below assess this branch against the reviewed `small-defects-joint` base.

## Not checked

- **A:** I did not run each generator with every filename variant. The character variants were exercised directly against the shared parser.
- **B:** I did not exhaust all possible generator output. CX1-1 disproves the claim.
- **C:** The stated delimiter is not the only problematic filename character: a real wave 2 run with a newline in TMPDIR exited 1 with `NOT MET`, cutting the path at the newline. This behavior was also possible with the old reader.
- **D:** A stopped scratch run given SIGTERM left its run folder behind: `parent exit -15 folder remains True`. Cleanup on an uncatchable stop is already bounded in the docstring; I did not establish cleanup for every other stop or failure mode.
- **E:** I did not run the remaining re-bound acceptance mutation or establish that exactly the eight backlog cases go red with the old reader and new folder. The coordinator owns the whole-suite run.
- **F:** No other real wave targets were run.
- **G:** I did not independently verify every historical timing and suite-count statement in the backlog row.
- **H:** IDs for files unchanged by this branch retain the behavior of the reviewed base; their earlier changes were outside this review.

The scratch directory was removed. The repository worktree remained unchanged.

## Loosening answers
LOOSENING-CHECK 7e2a18af52ac: not a loosening
LOOSENING-CHECK c103a75293a5: not a loosening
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
LOOSENING-CHECK 4783d88fb981: not a loosening
LOOSENING-CHECK e06ddb29387d: not a loosening
LOOSENING-CHECK 2d23b98a388e: not a loosening
LOOSENING-CHECK 63894ade3bc9: not a loosening
LOOSENING-CHECK 6e6e6be7d0b2: not a loosening
LOOSENING-CHECK 217a44539ad8: not a loosening
LOOSENING-CHECK ffcd4421c7b7: not a loosening
LOOSENING-CHECK 1b3a1c3b0f62: not a loosening
LOOSENING-CHECK 5c8228e8ab34: not a loosening
LOOSENING-CHECK 14643cf163d1: not a loosening
LOOSENING-CHECK 4af73b922b10: not a loosening
LOOSENING-CHECK 18528eee3a6c: not a loosening
LOOSENING-CHECK f0483b0cc088: not a loosening
LOOSENING-CHECK 4cd40a6d1e7f: not a loosening
LOOSENING-CHECK 54285fe31f17: not a loosening
LOOSENING-CHECK 7fc114051fdb: not a loosening
LOOSENING-CHECK 32f7d32bd41f: not a loosening
LOOSENING-CHECK 2282d0a59056: not a loosening
LOOSENING-CHECK a9e48f41e646: not a loosening
LOOSENING-CHECK c3ce8150506a: not a loosening
LOOSENING-CHECK f7ce2083a59f: not a loosening
LOOSENING-CHECK 2b2328349bd1: not a loosening
LOOSENING-CHECK b5b7eec2b60d: not a loosening
LOOSENING-CHECK 3e5a30bba213: not a loosening
LOOSENING-CHECK f87c6e435367: not a loosening
LOOSENING-CHECK e559b3f3448c: not a loosening
LOOSENING-CHECK 998d005f01fb: not a loosening
LOOSENING-CHECK 2e09a20ae366: not a loosening
LOOSENING-CHECK 580e3de4af87: not a loosening
LOOSENING-CHECK 14d44e4c6dfc: not a loosening
LOOSENING-CHECK 85755010fdd8: not a loosening
LOOSENING-CHECK 7fecaf926958: not a loosening
LOOSENING-CHECK 339cff510ed9: not a loosening
LOOSENING-CHECK c9601067c4d3: not a loosening
LOOSENING-CHECK 1c2aa8119a20: not a loosening
LOOSENING-CHECK 1cedf31d87b5: not a loosening
LOOSENING-CHECK 64c448f538ee: not a loosening
LOOSENING-CHECK 4e9c024e07d4: not a loosening
VERDICT: NOT CONVERGED
