<!-- codex-review: model=gpt-6.1-terra effort=high -->

## CX1-1 — BLOCKER: many local assignments exhaust the hook deadline

**Place:** [scripts/ci-capacity.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ci-capacity-948/scripts/ci-capacity.py:2611), `_known`; the hook is configured for 60 seconds.

**Claim:** E says a 200 kB command with many variables stays within the gate’s time budget, and a timeout ends in a refusal.

**What is true:** `_known` scans the entire command twice for each eligible assignment. A 123,061-byte command consisting of all three-letter lowercase assignments followed by `bash -c 'gh pr create --fill'` exceeded 60 seconds. The base classified the same text as `unread` in 1.06 seconds, which counts against capacity.

I fed that text to scratch copies of both classifiers, without executing it:

```text
old bytes 123061
old 1.06 ['unread'] exit 0
new bytes 123061 TIMED OUT after 60.0 seconds
```

I also fed the text as hook JSON to both scripts, with a 60-second subprocess deadline:

```text
old seconds 3.37 exit 0 stdout {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", ...}}
new TIMED OUT after 60.0 seconds stdout None
```

The base’s hook denial in this scratch test was because GitHub could not be read; independently, its classifier returned a counting `unread` start. The changed hook produced **no deny decision** before its configured deadline. I did not observe the host application’s behavior after that timeout, so this establishes a broken gate deadline, not an observed subsequent execution of the command.

**Smallest fix:** Bound the work in `_known`, or collect assignment occurrences in one pass. Ensure exceeding the parser’s budget produces a deny before the hook deadline. Add this start-bearing input as a regression case.

## Held

- **A:** In 99 combinations of eleven newly allowed read shapes with nine spelled start shapes, neither version newly passed a start. Separate probes retained counting classifications for the tested loop, variable reassignment, substitution, `read`, `case`, function, alias, `trap`, `eval`, `bash -c`, `xargs`, `find -exec`, `sed`, `sort`, `awk`, process substitution, heredoc, line-continuation and scratch-file execution examples. This is evidence for those examples, not proof for every spelling. `gh pr merge 7` passed in both versions; the stated bound excludes merges.
- **B:** The tested file written and then run or sourced in the same command was `unread` in both versions. A tested write to `.git/hooks/pre-push` beside a push counted in both.
- **C:** Local `gh 2.88.1` help confirms that fields default the API method to POST and that explicit `--method GET` sends them as a query. The tested GET-with-fields, cancel, checks `--watch`, PR view and run-log reads passed. `gh -R o/r pr view 7` passed; `gh pr view 7 -R o/r` remained `unread` in both versions.
- **D:** The tested `git commit` followed by `gh run cancel` passed in both versions. The tested GET-with-fields example changed from `unread` to pass.
- **F:** `python3 scripts/check-sweep-growth.py --base 0049b1342` reported growth **1,380.0 s**, allowance **1,380 s**, and `OK`. The manifest grew from 494 to 506 entries. I applied the renamed `--input` mutation to a scratch copy: its anchor occurred once and its named command changed to pass, killing that case.
- **G:** The tested loosenings include local assignments, GET with fields, read operands, `seq`, `mkdir`, `sort`, `uniq`, `sed`, scratch-file output and harmless commands whose adjacent text spells a start. In the tested prefix/start matrix, none let a spelled start through.

## Not checked

- **A:** The matrix and individual probes do not exhaust every requested combination, particularly every start type hidden in every shell construct. No newly passed start was observed.
- **B:** Shell-profile targets and all hook path variants were not independently tested.
- **C:** All placements of `--repo`, `--hostname`, and joined short flags were not tested.
- **D:** I did not run every row example or every item in the docstring’s “refused without need” list.
- **E:** Deep nesting and crash behavior were not independently tested. The timeout result is CX1-1.
- **F:** I did not execute the other eleven new mutations or the nine other re-bound entries through their named cases.
- **G:** The loosening matrix is finite; it does not establish that no other command admitted by a new rule can start a run.

The scratch directory was deleted, and no repository file was changed.

VERDICT: NOT CONVERGED
