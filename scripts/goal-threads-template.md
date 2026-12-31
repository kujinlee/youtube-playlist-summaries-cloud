# Goal threads

Copy this file to `docs/goal-threads.md` in your project, replace the example goal, and add your own.
`scripts/goal-tree.py` draws it as one page, `goal-tree.html`: each goal, why it was asked for, and the
work that serves it with the state of that work.

**How a goal is written**

- **The heading** is `## GOAL`, then the name of a node in `docs/features.md`. Another name is refused.
- **A request** is one line under the heading: `> YYYY-MM-DD HH:MM "the words, as they were said"`. The first
  one is why the goal exists. Later ones widen it.
- **A thread** is one line, `- <relation> · <refs> · <what>`. The relation is `fix` (serves the goal),
  `blocker` (stops a fix), `bookkeeping` or `side`. The refs are backlog rows and pull requests, joined by a
  comma, as in `backlog #1, PR #2`.
- **Never write a state here.** Whether a thread is open, in flight or merged is read when the page is built.
- Any other line inside a goal is refused. Notes go above the first goal.

The example names a node of the features template and a row of the backlog template, so the goal tree page
works with the three files as they are. `scripts/check-features.py` wants one more once this file is there:
`docs/goal-tree-answers.json`, the answers to questions asked on the page. With no answers yet it is
`{"answers": []}`.

## GOAL welcome-screen

> 2026-12-29 09:00 "A new reader should see what this project is for."

- fix · backlog #1 · the welcome screen says what the project is for
