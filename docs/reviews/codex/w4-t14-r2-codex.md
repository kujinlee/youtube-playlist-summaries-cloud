<!-- codex-review: model=gpt-6.1-terra effort=high -->

### CX2-1 · MAJOR · [docs/backlog.md, row 1115](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/w4-t14/docs/backlog.md:1088)

**Claim.** Once a new project has the three documents, `docs/asks/`, `origin` and a logged-in `gh`, one command builds its page.

**What is true.** Those inputs are not sufficient in every new project. The shipped conventions also require Python 3.12 or later. They say a build is refused if another project already owns the default home-folder page, unless the project uses another page root.

```text
$ sed -n '8,20p' scripts/goal-tree-conventions.md
- **Python 3.12 or later.** `python3 --version` shows yours. The `python3` that comes with macOS is older, and with it the
  command ends in a traceback.
- **A folder for the pages of this project.** Without one, the page goes to the folder `explainers` in your home folder,
  which all your projects share: once one project has its page there, the build of another is refused. Name a folder in
  the project, from its top folder, in each terminal where you build the page:
```

**Smallest fix.** Qualify the result with the Python requirement and a usable project page root, referring to the shipped conventions for setup.

### CX2-2 · MINOR · [docs/marketplace/wave-4-acceptance.md](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/w4-t14/docs/marketplace/wave-4-acceptance.md:20)

**Claim.** Each of R1–R13 is an input a new project does not have yet.

**What is true.** R10 and R11 describe malformed content that the project *has*; R12 and R13 describe unreadable content. R7–R9 are inputs that may be absent without preventing a new page.

```text
$ sed -n '249,255p' docs/superpowers/specs/2026-12-29-explain-plugin-wave-4-design.md
| R7 | a branch named `master` | 0 (cut 5) | none | new (cut 5) | new (cut 5) |
| R8 | the ledger `.claude/inflight.jsonl` | 0 [F22] | none | new [F30] | new [F22] |
| R9 | `docs/goal-tree-answers.json` | 0 [F22] | none | new [F30] | new [F22] |
| R10 | a goal heading that is no node of the features file | 1 [F12] | `names no node of docs/features.md` [F12] | none [F30] | none [F30] |
| R11 | a line in the threads file that is not a thread | 1 [F12] | `MALFORMED — line` [F12] | none [F30] | none [F30] |
| R12 | a readable ledger line | 2 [F23] | `unreadable` and `NOT READ` [F23] | earlier [F23] | none [F23] |
| R13 | a readable `docs/goal-tree-answers.json` (it is not JSON, or JSON of another shape) | 0 [F32] | `answers NOT shown` [F32] | new [F32] | new [F32] |
```

**Smallest fix.** Say that each R tests a row of the spec’s input and malformed-data table.

### CX2-3 · MINOR · [docs/roadmap-to-launch.md](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/w4-t14/docs/roadmap-to-launch.md:2498)

**Claim.** The roadmap’s 1.69 ratio is described by recorded run times that leave work out.

**What is true.** The record and spend log also identify an error in the other direction: approximately 255 minutes of sleep are included. The roadmap omits that material qualification while presenting the unadjusted ratio.

```text
$ rg -n 'asleep|1,696.9' docs/marketplace/spend-log.md
554:⚠ The Mac was asleep from 09:33 to 10:58 on 2026-12-30 (`pmset -g log`), except for one minute. The measured minutes of a run that
555:spans that time (Task 3 build, Task 6 r1 fold, Task 11 r1 fold) each include about 85 minutes in which nothing ran, about 255 in all.
662:without it the sum is 1,696.9 minutes, 28.3 hours, 1.47 times the plan's hours. And they leave work out. What the rows leave out:
```

**Smallest fix.** Add that the recorded times also include approximately 255 minutes of sleep, or give the adjusted ratio alongside 1.69.

## Held

- **A.** The six inputs in R1–R6 are named, and the row’s interpretation of shipped files excludes other files of this repository. R7–R9 are not required. The sufficiency claim has the exception in CX2-1.
- **B.** The three listed runs span the stated sleep interval. Arithmetic from the log gives `1951.9 - 255 = 1696.9`, `1696.9 / 60 = 28.2817`, and `1696.9 / 1152 = 1.4730`. The wave 4 record and spend log no longer call the sum a lower bound. The roadmap qualification has the omission in CX2-3.
- **C.** `git diff --name-only origin/master...HEAD -- scripts .github .claude .agents` and the same comparison from the round 1 head returned no paths. The branch changes documents only; no script, mutation list, or pin changed.

## Not checked

- **A.** I did not run a fresh project or independently exercise GitHub authentication. The prerequisite finding relies on the shipped conventions.
- **B.** I did not independently inspect the Mac’s sleep log or session transcripts; the sleep interval is taken from the spend log.
- **C.** The requested `git diff 51741279a...HEAD` is empty because `51741279a` is HEAD. I inspected the fold against its parent as well as the whole branch against `origin/master`. I did not rerun CI or its mutation sweep.

VERDICT: NOT CONVERGED
