<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

**CX2-1 — Blocker — [gen-goals-page.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-t2/scripts/gen-goals-page.py:1094)**

The composer now inherits the caller’s working directory. From a subdirectory, it no longer recognizes a symlinked `docs/explainers` as the project’s own page root, so it passes a refusal that master enforced. This also answers claim F and loosening check `9b43bf229e1a`.

I extracted master and the branch into separate scratch projects, made each project’s `docs/explainers` a symlink, and ran the generator from its `scripts` directory with a scratch HOME:

```text
$ EXPLAINER_SERVE_ROOT="$tree/docs/explainers" python3 gen-goals-page.py --out "$scratch/$name-output.html"

branch rc=0
wrote …/branch-output.html  (45 node cards, 90 docs, 2 with a spine)

master rc=1
FAILED — brief-compose did not write …/master-output.html:
brief-compose: EXPLAINER_SERVE_ROOT reaches …/master/docs/explainers through a symlink (…) — a project's pages stay inside the project; make docs/explainers a real directory.
```

The smallest fix is to retain the project-root symlink refusal when invoking from another directory, while resolving any caller-relative page-root value consistently before composing. Add a regression case that runs `--out` from a subdirectory with this symlink.

**CX2-2 — Blocker — [gen-goals-page.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-t2/scripts/gen-goals-page.py:2290)**

The re-bound `~` case no longer checks that the fragment from the first run survives the second run. Master ran both commands in the same home and required `f.html` still to exist after the page build. The branch creates a separate fixture for each call, so a page build that removes the earlier fragment can pass this case. This is a repository gate passing a behavior that its master version refused.

The context read with `git diff origin/master...HEAD -- scripts/gen-goals-page.py` shows:

```text
master: _try_(_at_home)
        [(0, ["wrote fragment <home>/f.html"], ["f.html"]),
         (0, ["wrote <home>/g.html"], ["f.html", "g.html"])]

branch: [_try_(lambda: _at_home("--fragment-only", "f.html")),
         _try_(lambda: _at_home("--out", "g.html"))]
        [(0, ["wrote fragment <w>/hm/f.html"], ["hm/f.html"]),
         (0, ["wrote <w>/hm/g.html"], ["hm/g.fragment.html", "hm/g.html"])]
```

Restore a shared-home sequential observation and expect both `f.html` and the new page pair after the second run. Add a mutation that removes `f.html` during the second run.

**CX2-3 — Minor — [check-explain-waves.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-t2/scripts/check-explain-waves.py:6569)**

Claim C says present-but-`None` or empty fields are not accepted. `_w5_unread` checks only key presence. In a direct rule probe with otherwise good observations:

```text
$ HOME="$scratch/home" TMPDIR="$scratch/tmp" python3 "$scratch/probe.py"
home None  (True, '5 runs: rc 0, …')
home ''    (True, '5 runs: rc 0, …')
wrote None (True, '5 runs: rc 0, …')
calls None RAISED TypeError 'NoneType' object is not iterable
calls ''   (True, '5 runs: rc 0, …')
page None  (True, '5 runs: rc 0, …')
before ''  RAISED IndexError string index out of range
```

These are malformed synthetic observations, so I rate this Minor. Validate field types and the relationships between `page`, `before`, and `after`; preserve legitimate empty lists and a legitimate `before=None` for a start without an earlier page.

**CX2-4 — Minor — [gen-goals-page.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-t2/scripts/gen-goals-page.py:1148)**

When the page path is a directory, claim A’s FAILED line incorrectly says that the fragment is newer than the page. There is no page at that path:

```text
$ HOME="$scratch/home" TMPDIR="$scratch/tmp" python3 scripts/gen-goals-page.py --out "$scratch/pages/goals.html"
FAILED — …/pages/goals.html is kept as it was: [Errno 21] Is a directory: …; the fragment …/pages/goals.fragment.html is already of the newer build
rc=1
$ ls -ld "$scratch"/pages/goals*
-rw-r--r-- … goals.fragment.html
drwxr-xr-x … goals.html
```

Distinguish an existing regular page from a directory when describing the fragment, and describe the directory as such.

**CX2-5 — Minor — [gen-goals-page.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-t2/scripts/gen-goals-page.py:1152)**

Claim A includes a failure that is not an `OSError`. An injected `RuntimeError` from `_compose` escapes `write_page` rather than becoming its failure reason:

```text
$ HOME="$scratch/home" TMPDIR="$scratch/tmp" python3 "$scratch/probe.py"
non OSError RAISED RuntimeError compose bug
```

Handle and report the intended non-`OSError` failures, or narrow the documented contract and claim. This probe injects an exceptional fault rather than a normal user input, hence Minor.

## Held

- **A:** Directly injecting an `OSError` at each rename, with and without an earlier pair, left the expected files and named the new or standalone fragment on the second failure. An earlier page without a fragment was also described as having a newer fragment. A read-only output directory returned `Permission denied`. The qualifications are CX2-4 and CX2-5.
- **B:** By inspection, the new handler reports ordinary composer loading exceptions and missing `served_root`; the suite’s absent and broken-composer cases passed within the full self-test. `SystemExit` retains its separate refusal handler.
- **C:** The added case checks each *omitted* named field in all three rules. The present-but-invalid values in CX2-3 remain a gap.
- **D:** The full instrument self-test printed `540/540 self-test cases passed`. In individual scratch copies, the two fold-added unread-field mutations each made their named case fail.
- **E:** With `EXPLAINER_SERVE_ROOT` unset and scratch HOME and TMPDIR, the full self-test exited 0. A server using an ephemeral port returned `200` and the unique page placed in the scratch page root. Injecting an unbuildable world into `w5-plain-builds` printed `NOT RUN`, `0 met, 0 not met, 1 not run`, and exited 2. No worktree changes were reported by `git status --short`.
- **F:** `git diff --quiet 349715f32 origin/master` exited 0. The manifest counts agree with the growth row: check-explain-waves gained 26 mutations, gen-goals-page 19, and the server and runner one each.

## Not checked

- **A:** I did not run every rename failure through the full CLI; the four rename combinations were injected directly into `write_page`.
- **B:** I did not independently run a composer missing only `served_root`, nor exhaust every exception that the new handler could catch.
- **C:** I did not compare every wave 2–4 target’s answer against master.
- **D:** I did not individually execute every new or re-bound generator, server, and runner mutation, or verify every case and count in `expected_mutations.py`.
- **E:** I individually tried the following instrument mutations in copies: nested cards, first card only, topic address, missing run, start state, missing card, duplicate card, wrong name, unknown card, question-box count, home write, exit code, wrong page, earlier page, empty node tree, bare-card comparison, missing data, printed path, print-out write, extra plain-run file, missing fragment, both unread-field checks, and the plain run’s page. Each named case returned false. Two further mutations whose named cases build real worlds were inconclusive in this isolated case harness. I did not trace all filesystem writes system-wide, so the suite’s “nothing outside scratch” claim is not fully established.
- **F:** I did not independently verify the spend-log timestamps or every assertion in backlog #1161. The equal-tree check and manifest counts are reported above.

The automatic command guard rejected the requested scratch-folder cleanup because the command contained `rm -rf`. As instructed, I left the folder intact: `/tmp/explain-review.lg3o26`.

## Loosening answers
LOOSENING-CHECK cc2f536c2e1b: not a loosening
LOOSENING-CHECK 55a1cfe379cc: not a loosening
LOOSENING-CHECK 09db86327bce: not a loosening
LOOSENING-CHECK d58524756171: not a loosening
LOOSENING-CHECK c94eb0939a14: finding: an absent backlog data file is accepted as empty instead of refused
LOOSENING-CHECK f045345806f2: finding: an absent backlog data file is accepted as empty instead of refused
LOOSENING-CHECK 82209d723c47: finding: an absent backlog data file is accepted as empty instead of refused
LOOSENING-CHECK 542a2295dbc1: finding: an absent backlog data file is accepted as empty instead of refused
LOOSENING-CHECK f0103dfb1e98: finding: the tilde case no longer refuses removal of the first fragment by the second run
LOOSENING-CHECK a7565e097abe: finding: the tilde case no longer refuses removal of the first fragment by the second run
LOOSENING-CHECK aac660b36e3c: finding: the tilde case no longer refuses removal of the first fragment by the second run
LOOSENING-CHECK 7d103dba5d97: finding: an absent backlog data file is accepted as empty instead of refused
LOOSENING-CHECK c86a45e45421: finding: an absent backlog data file is accepted as empty instead of refused
LOOSENING-CHECK a76a93ecb2ba: finding: an absent backlog data file is accepted as empty instead of refused
LOOSENING-CHECK 435e20dbdb2f: not a loosening
LOOSENING-CHECK 9b43bf229e1a: finding: from a subdirectory a symlinked project page root passes the composer refusal enforced on master
LOOSENING-CHECK 188be4ed416a: not a loosening
LOOSENING-CHECK ea729382383d: not a loosening
LOOSENING-CHECK f17cd6676b21: not a loosening
LOOSENING-CHECK 7d3b95f32a6e: not a loosening
LOOSENING-CHECK e01a13b5a98b: not a loosening
LOOSENING-CHECK 9a78ba5e0502: not a loosening
LOOSENING-CHECK bc3bcec00a40: not a loosening
LOOSENING-CHECK b0749ca77488: not a loosening
LOOSENING-CHECK c5aa830f22ef: not a loosening
LOOSENING-CHECK 32992bd0bd77: not a loosening
VERDICT: NOT CONVERGED
