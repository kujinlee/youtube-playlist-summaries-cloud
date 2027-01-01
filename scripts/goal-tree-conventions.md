# What a project needs for the goal tree page

`python3 scripts/goal-tree.py` builds one page, `goal-tree.html`: the goals of your project, and under each goal the work
that serves it. The command prints where it wrote the page. It reads some files of your project, its remote repository and
GitHub. The sections below say what must be there, what you see when something is missing, and how you write down a piece
of work.

## Before the first run

- **Python 3.12 or later.** `python3 --version` shows yours. The `python3` that comes with macOS is older, and with it the
  command ends in a traceback.
- **Git.** `git --version` shows yours. The page looks for broken branches and tags with `git refs verify`, which git has
  from 2.47. With an older one (tried with 2.43) the page is built too, and what `git for-each-ref` warns of is named instead.
- **A folder for the pages of this project.** Without one, the page goes to the folder `explainers` in your home folder,
  which all your projects share: once one project has its page there, the build of another is refused. Name a folder in
  the project, from its top folder, in each terminal where you build the page:

```bash
export EXPLAINER_SERVE_ROOT="$PWD/docs/explainers"
```

## What must be there

Without any one of these, the command stops with exit code 2 and says what it could not read.

| What | What it is for | Without it |
|---|---|---|
| `docs/goal-threads.md` | Your goals and the work under each. Start from `scripts/goal-threads-template.md`. | No page is built. The message names the template and gives the copy command. |
| `docs/features.md` | The names that a goal can have. Start from `scripts/features-template.md`. | No page is built. |
| `docs/backlog.md` | The list of work, one numbered row each. Start from `scripts/backlog-template.md`. | You get an old page or none (see below). |
| `docs/asks/` | A folder with one file for each question that waits for a person to decide (their form is below). It may have no questions in it. | You get an old page or none. |
| a git remote named `origin` | Shows which work is merged. It must be a repository on GitHub, and your default branch must have been pushed to it. | You get an old page or none. |
| `gh`, the GitHub command, logged in | Shows the state of each pull request. Log in with `gh auth login`. | You get an old page or none. |

**An old page or none.** If an earlier run read everything, the page is built again from what that run read, and it says
that the new read could not run. If no run has ever read everything, there is no page.

**Keep the folder of questions in git.** Git does not store an empty folder. While you have no questions, `docs/asks/` must
hold an empty file named `.gitkeep`, or the folder is missing in every new clone of your project.

## What may be missing

Without any one of these, the page is built as usual and the exit code is 0.

| What | What it is for | Without it |
|---|---|---|
| a branch named `master` | Nothing. Your default branch can have any name, such as `main`. | You see no difference. |
| `.claude/inflight.jsonl` | The ledger: the work that is going on now. The command below makes this file. | The page shows no work from the ledger. |
| `docs/goal-tree-answers.json` | Answers to questions that were asked on the page. | The page shows no answers. |

The name of the default branch is read from your clone's own record of `origin`, or else from `origin` itself; if neither
gives a name, the command stops, says so, and tells you how to repair it. If you change the default branch later, write the
new name into that record in each clone, here for `trunk`:
`git symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/trunk`.

## When a file is there but cannot be read

| What is wrong | Exit code | What you see |
|---|---|---|
| A goal heading in the threads file whose name is not in the features file | 1 | The message gives the line number and the name. The page is not touched. |
| A line under a goal that is not a thread and not a request | 1 | The message gives the line number and the line. The page is not touched. |
| A file in `docs/asks/` whose name is of another kind, or whose first line does not begin with `# ` | 2 | The message names the file. You get an old page or none. |
| A question without a `**Decide:**` line that has at least two choices under it | 0 | The page is built, and a warning on it says what is missing. |
| A ledger line that is damaged | 2 | The message gives the line number. You get an old page or none. |
| `docs/goal-tree-answers.json` is not JSON, or has another shape | 0 | The page is built without the answers, and a warning says why. |

The answers file is a list, `{"answers": [...]}`. Each answer in it has three texts: `key` (what the question is about),
`q` (the question) and `a` (the answer). It may have a fourth, `asked` (when). With no answers yet the file is `{"answers": []}`.

## How to write down a piece of work

A piece of work under a goal is called a thread. You can write it in two places. The examples use the names and the backlog
rows of the three templates. Put your own in their place.

**Work that goes on now: add it to the ledger.** Run this in your project:

```bash
python3 scripts/session-state.py --add setup-note 'write the setup note' 'show it to a new reader' \
  --goal welcome-screen --thread 'fix · backlog #2 · the setup note has its three steps' \
  --after none --done-when 'backlog #2'
```

- `setup-note` is a short name that you choose. The two texts after it say what is being done, and what to do when it is
  finished.
- `--goal` is the name of a goal, and `--thread` is the thread, written as in the threads file but with no `- ` before it.
- `--after` names the pull request or backlog row that this work waits for, or `none`.
- `--done-when` names the pull request or backlog row that ends this work when it is done, or `none`.

The next build of the page shows the thread under its goal, marked *declared in the ledger*. When the work is finished, run
`python3 scripts/session-state.py --done setup-note`. With the next build the thread leaves the tree, unless it is in the
threads file too; the page still shows it in its earlier trees. If the thread is not in the threads file on `origin`,
`--done` warns you and prints the line to add. In this example you can ignore that.

The ledger belongs to one computer. Keep it out of git: add `.claude/inflight.jsonl`, `.claude/inflight.jsonl.lock` and
`.claude/goal-tree-log.jsonl` (the record of earlier builds) to `.gitignore`.

**Work that should stay on the page: add a line to `docs/goal-threads.md`.** Put it under the heading of its goal, here
`## GOAL welcome-screen`:

```markdown
- blocker · backlog #3 · the search box on the welcome screen loses accented letters
```

`scripts/goal-threads-template.md` explains each part of the line. Do not write whether the work is open or merged: the
command finds that out each time.

To see both threads in the terminal, run `python3 scripts/goal-tree.py --snapshot --print`.

## How to write down a question that waits for a person

Make one file in `docs/asks/` for each question. Its name is the date and a few words in small letters, joined by `-`:
`2027-01-15-search-box.md`. A file with another kind of name stops the build. The text has this form, with at least two
choices, directly under the `**Decide:**` line with no empty line between:

```markdown
# Which letters does the search box accept?
The box loses accented letters. We can fix it now or leave it for the next release.

**Decide:** when to fix the search box
- Fix it now [recommended]
- Leave it for the next release
```

The page shows the question under NEEDS YOU until the file has an answer. To answer, add this at the end of the same file. The
first line must be exactly `## Answer`:

```markdown
## Answer
Fix it now, because two readers asked for it.
```

## Two things that can surprise you

- `python3 scripts/check-ask-store.py`, run with no options, expects an old record that only the repository these scripts
  come from has. In your project it ends with exit code 1. It is not part of building the page.
- `python3 scripts/session-state.py`, run with no options, reports the work that is going on. Some projects also run a full
  set of slow tests every night, and there the report says how old the last good run is. If your project has no such run,
  the report says nothing about it.
