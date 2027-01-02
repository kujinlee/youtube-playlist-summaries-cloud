# Git's own maintenance in a built tree (backlog #1154): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: false
subject: small-defects-1154
halves:
  claude: ran
  codex: ran
findings:
  - id: CX1-1
    severity: Minor
    aim: instrument
    fix_induced: true
    component: the repository that _commit makes of a built tree
    disposition: declined
    summary: "Given a tree whose .git is a file, _commit raises NotADirectoryError. No caller gives it one."
  - id: CX1-2
    severity: Minor
    aim: instrument
    fix_induced: true
    component: the case that git starts no maintenance in a built tree
    disposition: declined
    summary: "The case is red where git never starts `maintenance run` in an ordinary repository."
```

Both halves on c5e1e46b8. Claude: CONVERGED, no finding. Codex: NOT CONVERGED, two findings it calls Major. **Ruled: both Minor, both declined; no code changes, and the loop ends here.**

**CX1-1.** True of the helper, and both halves found no caller. I read the calls too: each gives `_commit` a folder that the checker has just filled, or a repository that `git init` made there. The old code would have committed into the repository that a linked worktree belongs to, so a loud stop is no loss.

**CX1-2.** True, and wanted. The case reads git's trace and asks that two words are not there. Without a repository where they are there, it would pass on a git that words its trace in another way, or that leaves no trace. Codex made it red with a wrapper that gives `maintenance.auto=false` to each command; the suite already keeps the caller's git settings out (`fixture_git.env`). A git that starts `gc` itself is older than about 2.29 (Claude half, from memory; Codex read the source of 2.27), and the oldest git that this project was measured with is 2.43.

**Filed from Codex's claim B:** two other repositories that the self-test makes, in `shipped_fixture` and `src_tree`, still start maintenance. No list of files reads them, so they cannot give the red of PR #836; backlog #1155.

**One sentence of Codex is not right:** under claim D it says that the file lists leave `.git` out. `_files_now` does; `suite_seen` does not, and that is how the lock file was seen.

**The bet is held:** no Blocker, and nothing that is a Major after the ruling.

**Flagged lines.** All 40 "not a loosening", in both halves.

**The first line of the Claude half** (`Reviewed head:`) was added by me: my brief did not ask for it. The worktree stood at that commit from before the reviewer started until now.

**Not checked by anyone:** git 2.56, which CI runs. That the two settings hold there is inferred from 2.49 and from the source that Codex read.

**Thrashing or prose floor?** Neither: a first round.
