---
description: Print the goal tree — every work thread in this session, hung under the request it serves, with live PR state
---

Print the **goal tree** for this session: the work-line view of *why* each thread exists, not just a list.

**Build the page FIRST, then print what it logged**, so the chat and the page agree:

```bash
python3 scripts/goal-tree.py
python3 scripts/goal-tree.py --print
```

If the first command is refused (exit 2) and the refusal names a command, run that command, in the tree it names, then
go on. A project whose page has its own runner answers this way, and the runner builds the page.

One refusal is different: `docs/goal-threads.md` does not exist. Do not run its copy command yet: if the project keeps its
threads under another name, move that file to `docs/goal-threads.md`; only if there is none, run the copy command. Say
which you did, and run the first command again. A refusal that says the file is not on origin's branch is not repaired by
a copy: add the file, and it takes effect when it is merged. If it says that what stands there is not a file, or that
`docs` is not a folder, stop and say what it is (`ls -l`).

⛔ The tree is fresh only if the LAST build you ran printed `goal tree: snapshot logged` or `goal tree: unchanged since the
newest snapshot, not logged`. Then the second command's first line, `⚠ distance from origin/<branch> NOT READ (… add
--snapshot)`, is expected and its advice does not apply. Without that line nothing is known to have been logged, whatever
the exit code or the words were: show the build's message as it is, and if the second command still prints a tree, say
above it that it is an OLD one. If the second command is refused, show its refusal: there is no tree.

The build reads the RELATIONS from `docs/goal-threads.md` and DERIVES every leaf's state from the log of origin's default
branch, `gh pr list` and `.claude/inflight.jsonl`. It logs the snapshot to the main checkout's
`.claude/goal-tree-log.jsonl` only when the tree changed, and rebuilds the page `/goal-tree` of the project's page server
(NEEDS YOU on top, then the current tree, then the timeline).
The NEEDS YOU block is printed first: decisions only the owner can make, open now. Lead the reply with it.

1. **The tree is the script's output, not mine.** Copy its tree into a fenced block unchanged. If the
   build names a malformed line of `docs/goal-threads.md`, fix that line and build again.
2. **A thread the file does not declare is the one thing to add by hand.** Check this session's threads
   against `docs/goal-threads.md` (`gh pr list --state open`, PRs merged this session, background tasks,
   backlog rows filed) and add any missing one under its goal — the root is the owner's request, quoted with its
   time; each thread gets ONE relation — then run the commands again:
   - **fix**: directly serves the root (name the backlog row it fixes);
   - **blocker**: found while doing a fix and stopping it (say WHAT it blocked);
   - **bookkeeping**: records findings, no new behaviour;
   - **side**: the owner's aside.

   An open PR no goal names is printed under **UNDECLARED** by the script, never folded in.

   ⤳ **Work still in flight is declared in the LEDGER, not the file.** Where the page is built from origin's copy of the
   file, a line added on a branch is invisible until the merge. Declare the work when it starts —
   `python3 scripts/session-state.py --add <id> "<what>" "<on done>" --goal <slug> --thread "<relation> · <refs> · <what>" --after 'PR #N' --done-when 'PR #M'`
   (`--after none` when it waits on no PR or backlog row; `--set-after <id> 'PR #N'` adds one later) — and the page
   hangs it under the goal at once, marked *declared in the ledger*. `--after` is what the Owed row's `waits for:` and
   its `blocker done` alarm are derived from; prose is never read for it. `--done-when` is the finish
   line — the PRs and backlog rows whose landing means the work is done (`none` when nothing checkable marks it;
   `--set-done-when <id> 'PR #M'` changes it): the tree checks it on every build and marks a met entry `DONE?` beside
   its in-flight claim, and an entry with none reads NOT VERIFIED. Put the same line in the file in
   the PR; once the default branch has it, the file's line wins and the ledger's is not drawn twice.
3. **Name each thread by its backlog row or PR, never `T1`/`T2`**: such a number means another thing in the next
   session, and confuses the reader. The file's grammar refuses a thread that names neither.
4. **States are the script's:** ✅ merged (SHA) · ⏳ open or in flight · ⬜ next · ❌ waits (declared) · ✖ closed ·
   ✖ superseded (→ backlog #M, where the goal went) or withdrawn, read from the backlog row's Status cell and
   beating the merge · ⚠ CANNOT RUN. Never print a state the script did not just read.

Format: a fenced box-drawing tree (`├─ │ └─`), the root on top, one line per leaf. Then a one-line
**"What changed since the last tree"** (the page's newest timeline entry), and close with the CHECK/RESULT table.

Step banners carry the same branch tag, so the transcript reads as this tree's history:
`[mm-dd hh:mm] ▶ [fix] backlog #N · what`.
