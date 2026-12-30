<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX2-1 — Blocker.** [handoff_line](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/handoff-age-1120/scripts/compaction-state.py:677), claims A, B and G. A replace ref can truncate the first-parent history without making Git report a shallow repository. The line then presents the truncated result as a complete reading and omits a newer commit.

I created two scratch commits, `hidden-new` at `1800000100` and its child `old-tip` at `1799999900`, with the handoff at `1800000000`. After `git replace --graft HEAD`, the commands and result were:

```text
$ git rev-parse --is-shallow-repository
false
$ git --no-replace-objects log --first-parent --format='%ct %s' refs/remotes/origin/master
1799999900 old-tip
1800000100 hidden-new
$ python3  # call handoff_line(repo, 1800001000, commits=5)
=== HANDOFF AGE: .remember/remember.md was last written 16 min ago. None of the 1 commits read on origin/master is newer. origin/master here last moved 15 d 20 h ago; a merge after the last fetch is not counted ===
```

The missing commit is newer and is on the unreplaced first-parent chain. A session could act on the false assurance. The smallest fix is to disable replacement objects for the history read and account for grafts as well, or report the history as incomplete when either can alter it. Add cases with a hidden newer commit.

**CX2-2 — Major.** [handoff_line](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/handoff-age-1120/scripts/compaction-state.py:685), claim A. A whole history with exactly the limit is described as partial. In a scratch repository with exactly two commits, using a limit of two:

```text
$ python3  # call handoff_line(repo, 2000000000, commits=2)
=== HANDOFF AGE: .remember/remember.md was last written 1157 d 9 h ago. None of the 2 commits read on origin/master is newer (there may be older ones, not read). origin/master here last moved 2330 d 15 h ago; a merge after the last fetch is not counted ===
```

`read == commits` cannot distinguish exactly the limit from more than the limit. The same error occurs at the production limit of 5,000; with newer commits it says “or more” after a whole read. Read one extra commit to determine whether the limit cut the history, while counting and naming only the intended first 5,000.

**CX2-3 — Major.** [handoff_line](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/handoff-age-1120/scripts/compaction-state.py:687), claims A and H. When a partial read contains no newer commit, the warning says the unread commits “may be older ones.” Their position in the chain does not establish their committer times. In the scratch history from CX2-1, before adding the replace ref:

```text
$ python3  # call handoff_line(repo, 1800001000, commits=1)
=== HANDOFF AGE: .remember/remember.md was last written 16 min ago. None of the 1 commits read on origin/master is newer (there may be older ones, not read). origin/master here last moved 15 d 20 h ago; a merge after the last fetch is not counted ===
```

The unread `hidden-new` had time `1800000100`, newer than the handoff and the read tip. “Older ones” gives the reader the wrong indication about the missing history. Say “there may be more commits, not read; they may be newer.”

## Held

- **B:** For the commits actually read, the implementation selects the maximum committer time and keeps the first in the chain on a tie. CX2-1 limits the conclusion about the actual history.
- **C:** The calls use one deadline, including both `find_main` calls when the checkout is named; the fake-clock case covers each call and restores both `time` and `_run` in `finally`. The runner allows an additional drain second.
- **D:** The direct unread-stdout case preserves the receipt and capture. The automatic chain captures the snapshot subprocess’s stdout before passing it onward.
- **E:** The revised instructions qualify absence as what the conversation shows and distinguish a subagent’s launcher’s words. I found no further wording defect.
- **F:** The suite ran once: `python3 scripts/compaction-state.py --self-test` ended `224/224 self-test cases passed`. `python3 scripts/check-plan-code.py --anchors .` reported `every mutation anchor resolves exactly once` for 126 manifests and 11,421 entries.
- **G:** The accepted fixes are present subject to CX2-1 and CX2-3. Counting a commit in the handoff’s second is a conservative choice when the commit timestamp has only whole-second precision, though it can report a commit that was actually earlier.
- **I:** **Not a loosening**, in the inspected diff: the mutation pin increases from 147 to 193 and the existing checks are not relaxed.

## Not checked

- **A:** I did not independently run an empty-history or legacy graft-file reproduction; CX2-1 demonstrates the replace-ref failure.
- **B:** I did not exhaust every possible ordering of commit times.
- **C:** I did not measure the 5,000-commit case’s memory or time under load, or independently exercise a held pipe through the entire session hook.
- **D:** The closed-reader test calls `main` directly; I did not independently run a closed-reader reproduction through both real hook chains. I cannot conclude that every later output or exit-code case holds.
- **E:** Actual summaries from real compactions were not available for inspection.
- **F:** I did not execute mutations, as instructed, or verify that every new mutation is killed by its named case. Anchor resolution alone does not establish that. The real-time cases remain sensitive to scheduling and load.
- **G–H:** Beyond the findings and checks above, I did not independently reproduce every accepted round-one finding or audit every statement in both backlog rows.

`git status --short` produced no output after the review.

VERDICT: NOT CONVERGED
