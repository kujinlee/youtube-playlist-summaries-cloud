---
name: needs-you
description: Write an ask — a decision that is waiting on the human — as a file in docs/asks/, or record the human's answer to one. Use when work cannot continue until the human decides or does something, when an open ask has been answered, or when the user types /needs-you. Not for recording what changed (git log and the goal tree show that), and not for explaining a topic, a code change or where work stands (use explain-topic).
---

# Needs you

Write one ask as one file, or append its answer. The goal tree's NEEDS YOU list reads these files.

**Announce at start:** "Using the needs-you skill to write an ask." (or "…to record an answer.")

## Why this exists

The goal (node `status-visibility` of `docs/features.md`): *a person who was away can see what needs
them without reading the chat transcript.*

The chat transcript is not that. It is gone after a `/compact`, and the one thing the reader needs —
*a decision is waiting on them* — sits in paragraph four of the fifth message. An ask file is the
durable answer: `scripts/goal-tree.py` reads every open one into NEEDS YOU, and the compaction snapshot
counts them.

⟳ 2026-11-25 (dashboard-retire S2): this skill was `dashboard`. It no longer records what changed, and
it does not regenerate the dashboard page (that page and its generator are retired in a later slice,
S3). `docs/dashboard-entries.md` is a **frozen** record.

## Writing an ask — a new file

`docs/asks/YYYY-MM-DD-<slug>.md` — the date you write it, then a **specific** lowercase-kebab slug
(`2026-11-26-archive-form`, not `2026-11-26-question`). The name must match
`^\d{4}-\d{2}-\d{2}-[a-z0-9]+(-[a-z0-9]+)*\.md$`; anything else is refused.
**An ask for a gate's stop takes the slug the gate prints**, never one you choose: `check-inventory.py` matches the file
name, and only the name. When that day's name is already taken (an answered ask is never reopened), add a number:
`YYYY-MM-DD-<slug>-2.md`, then `-3`.

**An ask for `check-inventory.py`'s stop lists both id sets the gate prints** on its `This checkpoint is` line, the
phase-1 rows and the rows at >= 3x, so its answer can be matched to what it was given over. If the gate stops again after
its ask was answered, compare that line with the two sets in the ask: an answer over the SAME two sets that made the
choice it asks for is recorded as given; anything else (a set that has CHANGED, an ask that lists no sets, an answer that
chose neither) needs a new ask. The gate's record is never edited to fit an old answer.

```md
# Which archive form do we keep?
One plain sentence a non-engineer can read, saying what is being asked and why now.

**Decide:** which archive form to keep
- A small record page [recommended]
- A full frozen render
```

- **The first line is `# <question>`.** It is what NEEDS YOU shows.
- **Then the `**Decide:**` block:** the question after the opener, at least two `- ` options, at most
  one marked `[recommended]`. The same grammar the old store used, read by `decisions()` in
  `scripts/check-ask-store.py`.
- Write an ask **only when the human has to decide or do something before work can continue**. Not for
  progress, not to draw attention: NEEDS YOU being non-empty must mean something.

## Recording an answer — append to the SAME file

An ask is open until its file has a line that is exactly `## Answer` — outside any code fence, not
indented, nothing after it on the line (`## Answer — A` does not count). Append it, then what was decided:

```md
## Answer
The owner chose the record page (selection card, 2026-11-26).
```

A later change of mind is another note appended below the answer, never a rewrite of it.

**An ask answered over several visits** (one listing many rows) collects partial answers under `## Answers so far`,
which leaves it OPEN; append `## Answer` only once the last row is answered. Its own "How to answer" gives the lines.
To change an answer before `--apply` has written its row, append a new line: the later line wins. Once `--apply` has
written the row, it is decided and the ask no longer writes it: edit the row in `docs/backlog.md`. To correct an
answer before the apply that wrote it has merged, follow the gate's red sentence (`backlog_status.py`
`RECOVERY_TEXT`, performed by its `recover`): for each row the gate names, and only those rows, put back that row's
line in `docs/backlog.md` and its `pending` entry in `scripts/backlog-status-migration.json` from the PR's merge base
(`git merge-base HEAD origin/master`), delete its `decided` entry, leave `asks` and every other entry untouched, and run
`--apply --ask <its ask>` again. The restore replaces the row's WHOLE line: before it, copy any change to that line
other than its answer (`git diff $(git merge-base HEAD origin/master) -- docs/backlog.md` shows it) and make each
copied change again after the `--apply`. Never restore either whole file: that loses every other decision and edit in the PR.
If `## Answer` went in with rows still not decided, do not edit it — `--apply` reports `CLOSED EARLY`, and
`scripts/backlog_status.py --ask --followup <ask>` writes a new ask over the rows left.

**If the ask declares `decision: backlog #N` or `action: backlog #N`, write both in the SAME commit:**
the answer here, and on that row of `docs/backlog.md` its status word changed from `needs-you` to the answer's
state (`open`, `parked` or `done`; the four values are defined in `scripts/backlog_status.py`). Otherwise the row
still reads as waiting on the owner. A row still pending under backlog #471 (it has no status word yet) is
answered as before: `NEEDS-OWNER answered`, or the row closed. The goal tree marks such
a row `⚠ answered in <ask> — if so, write NEEDS-OWNER answered`, but only for answers in this checkout's
`docs/asks/`.

## The rules a gate enforces

`scripts/check-ask-store.py` runs on every pull request (the `ask store` CI step):

> ⛔ **An ask only grows.** Never edit, rename or delete an ask file — not its question, not its
> options, not an earlier answer. Every byte at the merge base must still be there, at the start of the
> file (F1). A wrong ask is answered ("withdrawn: …"), not removed.
>
> ⛔ **Never write `docs/dashboard-entries.md`.** It is frozen to pinned bytes (L1); any change to it
> fails the step on that pull request and on master. A new ask goes in `docs/asks/`, nowhere else.

- Every file in `docs/asks/` must read as an ask (A1): a well-formed name, `# ` first, UTF-8, at most
  64 KiB, no merge-conflict marker. `.gitkeep` is allowed only while it is empty.
- No bare `#N`: name the namespace (`backlog #N`, `PR #N`) — `docs/asks/` is in the reference check's scope.
- A problem in any ask file makes NEEDS YOU **NOT READ**, never "nothing waits on you".

## Seeing it

`python3 scripts/goal-tree.py` prints NEEDS YOU at the top; the served `/goal-tree` page shows it too,
and rebuilds when a file under `docs/asks/` changes. An ask shows by its file stem, with its question.
