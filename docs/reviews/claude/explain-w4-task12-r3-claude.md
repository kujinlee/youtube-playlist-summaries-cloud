Reviewed head: d0175080e50c8ae7d861f2e4c760752bc9a59cbd

Every run below was in a scratch project made of the shipped files, on `main`, with a scratch HOME, a local bare `origin` and a
stand-in for `gh`. "Both" means with and without an earlier complete run.

## Findings

### CL3-1 · MINOR · `scripts/goal-tree-conventions.md:61` · a question with one choice is not reported in the words the row gives
- **Claim:** "A question without a `**Decide:**` line that has at least two choices under it | 0 | The page is built, and says
  that the question names no decision."
- **Instead:** the row covers two states, and its words are true of one. Both, exit 0 and the page built each time:

  | The question's file | What the page says |
  |---|---|
  | no `**Decide:**` line | `flagged [needs-you] but names no decision — add a '**Decide:** <question>' line with at least two options` |
  | `**Decide:** when`, then `- A` | `decision 'when' offers 1 option(s); at least two are needed` |
  | `**Decide:** when`, a blank line, then `- A` and `- B` | `decision 'when' offers 0 option(s); at least two are needed` |

  The third is the one that can lose a reader. They have a `**Decide:**` line with two choices under it, as the page asks, and
  are told there are none. Nothing on the page says that the choices must follow with no blank line; only the example shows it.
- **Why not Major:** the exit code and the built page are as stated, and the real message is more exact than the row's.
- **From a fold:** this row was written by `d93f0fd46` (git blame).
- **Smallest fix:** "The page is built, and a warning on it says what is missing", and in line 110 "with at least two choices,
  directly under the `**Decide:**` line".

### CL3-2 · MINOR · `scripts/check-explain-waves.py:5875` (`W4_PASTE`, `w4_paste`) · an example that fails for a zsh reader is accepted
- **Claim:** `w4_paste` runs the block "whole, as a reader pastes it: a shell reads it, so what the shell expands or refuses is seen".
- **Instead:** it is read by `/bin/bash -ec`, not interactive. The default shell of macOS is an interactive zsh. The target's own
  fetch and rule, run over a changed text of the page, and the same block pasted into each shell (entries added to the ledger):

  | First example changed to | `w4-conventions` | `bash -i` | `zsh -f -i` |
  |---|---|---|---|
  | as it is | MET | 1 | 1 |
  | a `#` comment after the last line | MET | 1 | 0: `usage: session-state.py …` |
  | the text `ready?` with no quotes | MET | 1 | 0: `zsh: no matches found: ready?` |

  By the same `bash -ec` command alone, without the full rule: `"write it!now"` in double quotes adds the entry there, and
  neither interactive shell adds it (`event not found`).
- **Bound:** the page as it is now is right in all three shells. P9 (d) asks only that the example "run as written exits 0", so
  no promise of the spec is broken; the words of the docstring are.
- **Smallest fix:** say in the docstring that the shell is a bash that is not interactive, and that zsh is not tried.

## Held

- **A, all three tables.** Exit code, message and page compared for every row, both. As the page says, except CL3-1.
  - *What must be there:* threads, features, backlog, asks, `origin` removed, `origin` empty, `gh` not logged in, `gh` absent: exit 2.
    Threads and features: no page is built, and an old file is not touched. The others: no page, or the page rebuilt from the
    earlier run with "The live read … could NOT run".
  - *What may be missing:* no `master` (every project here), no ledger, no answers file: exit 0.
  - *Cannot be read:* unknown heading and bad line: exit 1, line number given, page file untouched (same mtime). Ask file with a
    capital, no date, `.txt`, `.DS_Store`, a wrong, blank or missing first line: exit 2, the file named. Ledger line that is not
    JSON or is `[]`: exit 2, `ledger line 2`. Answers file that is not JSON, empty, `[]`, without `a`, or with a number as `a`:
    exit 0 and a warning with the reason.
- **Every sentence that a fold touched** (49 lines by git blame):

  | Lines | What I saw |
  |---|---|
  | 10-11, Python | 3.12.9 builds. `/usr/bin/python3` (3.9.6) ends in a TypeError traceback; 3.10.6 in a SyntaxError. |
  | 12-18, page folder | With the export: `docs/explainers/goal-tree.html`. Without: `$HOME/explainers/goal-tree.html`, one fixed name, so a second project's page would replace it (inferred, not run with two). |
  | 29-30, asks and `origin` | No questions: builds. Default branch not pushed: exit 2, "push a branch if it is empty". "On GitHub": see Not checked. |
  | 36-37, `.gitkeep` | It is in a fresh clone and the clone builds. |
  | 49-52, default branch | Default changed to `trunk`, `main` deleted: the clone's build exits 2. After the page's one command, exit 0, before any fetch and after one. No record and `origin` reachable: exit 0. No record and `origin` unreachable: exit 2 with the repair. |
  | 60-61, ask rows | 60 holds. 61 is CL3-1. |
  | 65-66, answers | Three texts, a fourth `asked`, and `{"answers": []}` are each accepted; the answer and its date are on the page. |
  | 88-90, `--done` | Not in the threads file: a warning with the line to add, and the next tree lacks the thread while the page still holds it in earlier trees. In the threads file on `origin`: no warning, and the thread stays. |
  | 107-128, question and answer | From the page's own blocks: under NEEDS YOU with both choices; gone when the answer block is added, with or without a blank line before it. |

- **B.** The blocks, taken from the page by a program and pasted into interactive `/bin/bash` 3.2 and `/bin/zsh`: exit 0, the entry
  *declared in the ledger*, the blocker line under its goal, both in `--snapshot --print`. `--after` and `--done-when` accept a
  backlog row, a pull request and `none`. The three `.gitignore` lines hide the three files.
- **C.** From an empty folder with only the shipped files and the page: `git init`, three templates, `docs/asks/.gitkeep`, `origin`, first
  push. Each refusal names the next missing thing, the last step exits 0 with a page, and no other source was needed.
  Observation, not a finding: `docs/explainers/` then stands untracked in `git status`, and the page does not say whether to commit it.
- **D.** `--wave 4 --run --only w4-subset-holds,w4-conventions`: 2 met. Both are at the end of the required list in `ci.yml`,
  `WAVE4_REQUIRED` and the suite's two literals. Run over a changed page, the rule refuses an unclosed quote and a page without
  `.gitkeep`. A right example that it refuses: `cd . && python3 scripts/session-state.py --add …`, because the command must begin its
  line. It refuses safely, so not a finding. The missing-input and missing-example branches were read, not run.
- **E.** `components.json` gains one line; `shipping-sets.json` lists the page twice and `expected_count` goes from 3 to 4. Nothing else changed.
- **F.** Not a loosening. Two targets became required in `ci.yml` and none left a list. The three retired mutations covered code that the
  fold removed (`w4_paste` replaced it), with one added. `check-plan-code.py --anchors .`: every anchor resolves once, every count equals its pin.
- **Last section of the page.** `check-ask-store.py` exits 1; `session-state.py` says nothing about a nightly run.

## Not checked

- The real `gh`, so "it must be a repository on GitHub" was not run against another host. All `gh` answers came from a stand-in.
- The whole self-test. `--part rules` passed, 144 of 144; the other parts and the 499 total were not run. No mutation was run.
- A PreToolUse hook (CI capacity) refused four of my commands because it could not read their inline scripts. None would have started
  CI. I ran the same steps from script files, without its override.

VERDICT: CONVERGED
