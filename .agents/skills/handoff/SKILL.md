---
name: handoff
description: Compact the current conversation into a handoff document for another agent to pick up.
argument-hint: "What will the next session be used for?"
---

Write a handoff document summarising the current conversation so a fresh agent can continue the work.

**Save it to `.remember/remember.md` in the project root** (read the file before you write to it — you are replacing the previous session's note).

⚠ **LOCAL MODIFICATION — do not "restore" this to `mktemp`.** Upstream saves to `mktemp -t handoff-XXXXXX.md`. That path is unreachable on resume: the suffix is random, it lives outside the repo, and nothing indexes it, so no resuming session ever reads it.

`.remember/remember.md` is not an arbitrary choice — it is the path the `remember` plugin's SessionStart hook already reads. ⛔ **WHY that path is the one that gets read is described ONCE and this file does not restate it: [`../shared/handoff-path.md`](../shared/handoff-path.md)** — the symbol, the emission banner, the injection order and the delivery fingerprint, each with the bound it actually has.

⛔ **Why no line number is quoted here, how to discover the installed hook, and how to inventory where a string appears in this repo — all in ONE place: [`../shared/corpus-search.md`](../shared/corpus-search.md).** A line number in a VENDORED file has no owner in this repo: no guard can watch it and a plugin bump invalidates it silently, so name the SYMBOL (`REMEMBER_HANDOFF`, two assignments) and the path. Do not restate the search instruction here; it is not a bare `grep -rl` or a bare `rg`.

If a session-start block *does* print `Write next handoff to: <path>`, **use that path** — it is always the right one. What prints it is described only in [`../shared/handoff-path.md`](../shared/handoff-path.md). Do not restate it here.

**Exception — a mid-task subagent handoff** (passing context to an agent inside the *current* session, not to the next session): use `mktemp` there, so it cannot clobber the session-continuity slot.

Suggest the skills to be used, if any, by the next session.

Do not duplicate content already captured in other artifacts (PRDs, plans, ADRs, issues, commits, diffs). Reference them by path or URL instead.

If the user passed arguments, treat them as a description of what the next session will focus on and tailor the doc accordingly.
