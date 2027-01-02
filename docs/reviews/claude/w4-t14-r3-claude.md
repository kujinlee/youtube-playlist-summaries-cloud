Reviewed head: 64b023fb6acdd3846094eae05b18f9e373d18abe

Subject: `git diff 51741279a...HEAD`, and with it `git diff origin/master...HEAD`: explain wave 4 Task 14, documents only.

## Findings

### CL3-1 · MAJOR · `docs/backlog.md` row 1115, the **Result** and the status cell; the cause is in `scripts/goal-tree-conventions.md`, *Before the first run*

**Claim.** "one command builds the `/goal-tree` page once the project is set up as the shipped page
`scripts/goal-tree-conventions.md` says; that page is the full list."

**What is true.** The list leaves out the version of git. `ask_copies` in `scripts/goal-tree.py` runs `git refs verify` in
every build, and any exit code but 0 makes the reading incomplete:

```python
    rc, out = run(["git", "refs", "verify"], cwd, max(left(), 0.01))
    if rc != 0:
        problems.append(f"a ref git cannot parse is NOT READ (git refs verify exited {rc}: {_SS.clean(out, 200)})")
```

That command came with git 2.47. In git's own source, `builtin/refs.c` does not exist at v2.45.0, has no `cmd_refs_verify` at
v2.46.0, and has it at v2.47.0. With an older git a new project gets no page, however well it follows the conventions.

I made new projects from the 30 shipped files of `explain-wave-4`, set up as the page says: three templates,
`docs/asks/.gitkeep`, branch `main` pushed to `origin`, a stand-in `gh`, a scratch HOME, `EXPLAINER_SERVE_ROOT`. The second
differs in one thing: a `git` first on `PATH` that answers `refs` as an unknown command and hands all else to git 2.49.0.

```text
== set up as the page says: rc 0 pages ['plain/proj/docs/explainers/goal-tree.html']
== a git without `git refs`: rc 2 pages []
CANNOT RUN — the snapshot was NOT logged: asks: a ref git cannot parse is NOT READ (git refs verify exited 1: git: 'refs' is not a git command. See 'git --help'.) — NOT READ
CANNOT RUN — .claude/goal-tree-log.jsonl holds no complete snapshot, so no page was rendered.
```

People will meet this. Ubuntu 24.04 ships Python 3.12.3, which passes the page's Python line, and git 2.43.0 (Launchpad's
published sources for `noble`). CI could not show it: the log of job 164370460736 says `git version 2.56.1`. The message also
blames a ref, not the version of git. No page of the wave's spec, plan, conventions or backlog names a needed git version.

The command is older than this wave (`da0639781`, PR #718), and the program fails loudly. What is new here is the sentence
that calls the page the full list, and a `done` that rests on it.

**Smallest fix.** One bullet in *Before the first run*: "**Git 2.47 or later.** `git --version` shows yours. With an older one
no page is built, and the message says `git refs verify exited`." If this change must stay out of `scripts/`, say "and git is
2.47 or later" in row 1115, drop "that page is the full list", and file a row for the conventions page. Making the program
work with an older git is a separate change.

## Held

- **A, the rest.** The project set up as the page says built its page with rc 0, on `main`, with no page folder made before.
  It also built from a subfolder, and with no page folder named (the page then goes to the home folder, as the page says).
  R1 to R6 of the spec's table are the six rows of *What must be there*; R7 to R9 are *What may be missing*; R10 to R13 are in
  *When a file is there but cannot be read*. The exit codes agree with the spec's.
- **B.** The record's block of 38 lines is identical to the lines of CI's log for job 164370460736, read again from GitHub.
  The new sentence on R1 to R13 agrees with the spec's table: R1 to R9 are missing, R10 to R13 are there and wrong or
  cannot be read. `check-spend-log.py` for the wave: 0 refusals, rc 0; the section has 86 run lines.
  1,951.9 min is 32.5 h, 1.69 and 2.17; less 255 it is 1,696.9 min, 28.3 h, 1.47. The record, the spend log and the roadmap
  now name both errors, the work left out and the sleep, with the same 255 minutes. None says "lower bound" of wave 4.
  Row 1115, the roadmap and the record all say 37 targets MET on PR #834.
- **C.** The fold changed row 1115, one sentence of the record, one of the roadmap, the round 2 review files and one line of
  the decision log. `git diff --name-only origin/master...HEAD -- scripts .github .claude .agents tests` is empty.
- **Gates, each rc 0:** `check-docs.py`, `check-anchors.py`, `check-backlog-closure.py` (it warns only),
  `gen-backlog-page.py --self-test` (356/356).

## Not checked

- **A.** No real git older than 2.47 was run; a stand-in refused the one command. Whether an older git fails at another
  call too is not known. A real GitHub remote and a real `gh` login were not used. Windows was not considered.
- **B.** The table of pull requests and the table of mutation lists were not checked again: round 1 held them, and the fold
  did not touch them. The sleep is taken from the spend log's note.
- **C.** Nothing is left.

## Loosening answers

No id is flagged in the brief, and no line of a script is changed.

VERDICT: NOT CONVERGED
