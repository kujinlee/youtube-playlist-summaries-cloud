---
description: Print the goal tree — every work thread in this session, hung under the request it serves, with live PR state
---

Print the **goal tree** for this session: the work-line view of *why* each thread exists, not just a list.
Asked for by the owner 2026-10-26: *"how i will be able to understand your goal if you do not show the
relationship of work threads (or lack there of)?"*

**Run the logger FIRST, and print what it printed** (backlog #363), so the chat and the page agree:

```bash
python3 scripts/regen-pages.py --page goal-tree; python3 scripts/goal-tree.py --print
```

The first command snapshots and renders from a FRESH `origin/master` tree (backlog #408), never from this checkout;
the second prints the snapshot it just logged. ⛔ If the first says `CANNOT RUN — pages NOT rebuilt`, nothing was
snapshotted and the printed tree is the LAST snapshot replayed: say so above it.
The second command's first line, `⚠ distance from origin/master NOT READ (… add --snapshot)`, is expected here and its
advice does not apply: the snapshot was just taken from a fresh `origin/master` clone, and `--snapshot` would read this checkout instead.

It reads the RELATIONS from `docs/goal-threads.md` and DERIVES every leaf's state from `git log origin/master`,
`gh pr list` and `.claude/inflight.jsonl`; it logs the snapshot to the main checkout's git-ignored `.claude/goal-tree-log.jsonl` only when the tree
changed, and rebuilds http://127.0.0.1:7391/goal-tree (NEEDS YOU on top, then the current tree, then the timeline).
It prints the NEEDS YOU block first: decisions only the owner can make, open now — lead the reply with it.

1. **The tree is the script's output, not mine.** Copy its tree into a fenced block unchanged. ⛔ If it exits 2
   (CANNOT RUN), say so above the tree — its leaves then read CANNOT RUN and nothing was logged. If it exits 1,
   `docs/goal-threads.md` is malformed: fix the line it names and run it again.
2. **A thread the file does not declare is the one thing to add by hand.** Check this session's threads
   against `docs/goal-threads.md` (`gh pr list --state open`, PRs merged this session, background tasks,
   backlog rows filed) and add any missing one under its goal — the root is the owner's request, quoted with its
   time; each thread gets ONE relation — then run the command again (the edit itself also triggers a snapshot):
   - **fix**: directly serves the root (name the backlog row it fixes);
   - **blocker**: found while doing a fix and stopping it (say WHAT it blocked);
   - **bookkeeping**: records findings, no new behaviour;
   - **side**: the owner's aside.

   An open PR no goal names is printed under **UNDECLARED** by the script, never folded in.

   ⤳ **Work still in flight is declared in the LEDGER, not the file** (backlog #505): the page reads the file from
   master, so a line added on a PR branch is invisible until the merge. Declare it when the work starts —
   `python3 scripts/session-state.py --add <id> "<what>" "<on done>" --goal <slug> --thread "<relation> · <refs> · <what>" --after 'PR #N' --done-when 'PR #M'`
   (`--after none` when it waits on no PR or backlog row; `--set-after <id> 'PR #N'` adds one later) — and the page
   hangs it under the goal at once, marked *declared in the ledger*. `--after` is what the Owed row's `waits for:` and
   its `blocker done` alarm are derived from; prose is never read for it (backlog #650). `--done-when` is the finish
   line — the PRs and backlog rows whose landing means the work is done (`none` when nothing checkable marks it;
   `--set-done-when <id> 'PR #M'` changes it): the tree checks it on every build and marks a met entry `DONE?` beside
   its in-flight claim, and an entry with none reads NOT VERIFIED (backlog #996). Put the same line in the file in
   the PR; once master has it, the file's line wins and the ledger's is not drawn twice.
3. **Name each thread by its backlog row or PR, never `T1`/`T2`**: those numbers were reused across maps and
   confused the reader. The file's grammar refuses a thread that names neither.
4. **States are the script's:** ✅ merged (SHA) · ⏳ open or in flight · ⬜ next · ❌ waits (declared) · ✖ closed ·
   ✖ superseded (→ backlog #M, where the goal went) or withdrawn, read from the backlog row's Status cell and
   beating the merge · ⚠ CANNOT RUN. Never print a state the script did not just read.

Format: a fenced box-drawing tree (`├─ │ └─`), the root on top, one line per leaf. Then a one-line
**"What changed since the last tree"** (the page's newest timeline entry), and close with the CHECK/RESULT table.

Step banners carry the same branch tag, so the transcript reads as this tree's history:
`[mm-dd hh:mm] ▶ [fix] backlog #223 · what`.
