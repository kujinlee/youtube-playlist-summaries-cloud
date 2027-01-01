Reviewed head: bf2bd3b2921d4834e37a2b33f89000b8cc9aa6af

Backlog #1144, round 1, Claude half. Real gits used: 2.39.5 and 2.43.0 (both built from the released source for this
review), 2.49.0 and 2.56.1. Trials call `refs_problem` and `ask_copies` of the reviewed file over scratch clones.

## Findings

### CL1-1 — MINOR — an old git passes over more than the one thing the docstring and the row state

**Place:** `scripts/goal-tree.py`, the `⚠ BOUND` of `refs_problem`; the row of backlog #1144 in `docs/backlog.md` ("One thing
an old git does not name").

**Claim:** below 2.47 the only damaged ref passed over is a symbolic ref that points to a name git refuses.

**What is true:** three more are silent. Each was planted in a clone with a linked worktree `wt`, and asked from the main
checkout:

| Planted | 2.39.5 and 2.43.0, `refs_problem` | 2.49.0 | 2.56.1 |
|---|---|---|---|
| `refs/heads/.hid` (a name that begins with a dot), garbage in it or a real commit that holds an ask | `None` | refused, `badRefName` | refused, `badRefName` |
| `.git/worktrees/wt/refs/worktree/bad`, garbage | `None` | refused, `badRefContent` | refused |
| `.git/worktrees/wt/HEAD`, garbage | `None` (but see below) | `None` | refused |

- First line: the whole pass is silent. With a commit that adds `docs/asks/x.md` behind `refs/heads/.hid`, `ask_copies` returned
  `[]` problems with 2.43.0, and `refs/heads/.hid: badRefName: invalid refname format` with 2.49.0. So the docstring's closing
  words, that a ref that exists under a refused name "is warned of", are false for this name; they hold for `bad..name`.
  `refs/heads/x.lock` is silent too, but there 2.56.1 is silent as well.
- Second line: silent in the whole pass from the main checkout, named when the same build runs in that worktree. Such a ref is
  never a source of asks, so nothing is hidden by it.
- Third line: another line of the pass names it (`in worktree wt: docs/asks/ NOT READ (git status exited 128 …)`), so it is not
  lost, only not by `refs_problem`.

**Why not higher:** git itself refuses to create the first, and nobody meets it; the second and third hide no ask. What
master refused here was the old git, whatever its refs held, not these refs.

**Smallest fix:** in the docstring and the row, say that an old git is also silent on a ref file whose name begins with a dot or
ends in `.lock`, and on the private refs and the HEAD of another worktree; and limit "is warned of" to the names it is true of.

### CL1-2 — MINOR — one new case is red when git speaks German or French

**Place:** `scripts/goal-tree.py`, `_cases_1144`, the case "a git before 2.47 that cannot list the refs at all says so, with its
exit code".

**Claim (E):** the new cases hold in another language.

**What is true:** the case looks for `exited 128: fatal: `, and git translates `fatal:`. The whole suite with
`LANG=de_DE.UTF-8 LC_ALL=de_DE.UTF-8 LANGUAGE=de` and git 2.49.0:

```
[FAIL] backlog #1144: a git before 2.47 that cannot list the refs at all says so, with its exit code: got [False], want [True]
1242/1243 self-test cases passed
```

It is the only red of the suite, so before this change the suite was whole in German. The cases of `_cases_1144` alone give the
same one red in `fr_FR.UTF-8`, and none in `zh_CN.UTF-8`. CI runs in English. The page itself is built rightly in any language.

**Smallest fix:** end the expected text at `exited 128: `.

### CL1-3 — MINOR — with an old git, any word on stderr is called a ref git cannot parse

**Place:** `scripts/goal-tree.py`, `LIST_REFS_WARNINGS` and the last `if` of `refs_problem`.

**What is true:** in a clean clone, with git 2.43.0 and `GIT_TRACE=1` in the environment:

```
a ref git cannot parse is NOT READ (git for-each-ref exited 0: 00:05:21.563228 git.c:463 trace: built-in: git for-each-ref); asked of git version 2.43.0, which has no `git refs verify`
```

With 2.49.0 the same gives `None`. Three of the seven new cases are red under `GIT_TRACE=1` for the same reason. An unreadable
`~/.config/git` and an unknown locale gave no such words (`None` both). No page is then built, as with
master, and the message shows git's own words. It errs to the safe side. Likewise a tag whose object is missing (`fatal: missing object … for
refs/tags/gone`) is a problem with an old git and none from 2.47 on; its words are right, "cannot parse" is not.

**Smallest fix:** none needed in code; the docstring can say that whatever this command writes on stderr counts, and that a
missing object behind any ref counts too.

### CL1-4 — MINOR — from 2.47 on, the words do change when `git refs verify` runs out of the budget

**Place:** `scripts/goal-tree.py`, `refs_problem`; the row ("From 2.47 on the answer and its words are what they were").

**What is true:** git 2.49.0 behind a stand-in whose `refs` sleeps, 2 s of budget:

```
a ref git cannot parse is NOT READ (git refs verify exited 124: timed out after 1.99999s); the version of git could not be read either: git version exited 124
```

The part after the semicolon is new. The problem itself stays, so nothing passes that was refused.

**Smallest fix:** say "unless the time is used up" in the row, or leave it.

## Held

- **A.** Held for garbage, a short id, an id of zeros, an unreadable ref file, a symbolic link to a file outside, a bad name such
  as `bad..name`, loose or packed; a damaged, cut or unreadable `packed-refs`; a ref to a missing object; a broken HEAD of the
  checkout that is asked; refs under tags, `refs/stash`, `refs/bisect`, `refs/worktree`. Each is named with 2.39.5 or 2.43.0, or
  with a stand-in over 2.49.0. A symbolic ref to a refused name is silent, as stated. A dangling `origin/HEAD`, which people do
  meet, gives no warning with 2.39.5, 2.43.0 or the later two, so it costs nobody the page. An unreadable folder of refs is silent
  in every git tried, from 2.47 on too. A damaged reftable is silent in `refs_problem` but the pass refuses at
  `origin/master`'s asks. Except: CL1-1.
- **B.** Every result other than 0 of `git refs verify` stays a problem from 2.47 on. Except for the words: CL1-4.
- **C.** Read as old: `2.39.5 (Apple Git-154)`, `2.46.0.windows.1`, `2.43.5.GIT`, `2.43.0-1ubuntu7`, `1.8.3.1`. Not old:
  `2.50.1 (Apple Git-155)`, `2.47.0.windows.2`, `2.47.0-rc1`, `2.100.0`. Not read, so still refused: a line before it, `2`,
  `v2.43`, an empty answer, other spellings.
- **D.** With each of the three commands sleeping in turn and 3 s given, the calls ended after 3.04, 3.01 and 3.01 s, and each was
  a problem naming exit code 124. The `sh` command runs in the folder given and finds the `git` that is first on PATH.
- **E.** The suite: 1243 of 1243 with git 2.49.0, and 1243 of 1243 with the real 2.43.0 first on PATH. The seven new cases alone:
  none red with 2.39.5, 2.43.0, 2.49.0 and 2.56.1, and with a TMPDIR that holds a space. `check-plan-code.py --anchors .`: every
  anchor resolves once, 11836 entries, counts equal to the pins. The nine new mutations and the re-bound one
  were run in private clones against the whole suite: 10 measured, each red through the whole name its `expect` gives.
  Except: CL1-2.
- **F.** The setup page is true: the page case passes with real 2.39.5 and 2.43.0 doing all the other work. 1243 cases, 1254
  mutations (1245 and nine) and 126 s (nine at 14 s, the price in `scripts/sweep-costs.json`) are right;
  `check-sweep-growth.py`: covered. `check-docs.py`: OK. The row: except CL1-1 and CL1-4.
- **G.** By place:
  - `refs_problem`, `if rc == 0: return None` after `git refs verify`: not a loosening, as before.
  - `refs_problem`, `version is None`: not a loosening, the refusal stays.
  - `refs_problem`, `>= REFS_VERIFY_SINCE: return told`: not a loosening, the refusal stays.
  - `refs_problem`, `if rc == 0 and not out.strip(): return None`: a loosening, the one that the row asks for. It is reached only
    with a git below 2.47, which master refused whatever its refs held.
  - `ask_copies`, `if broken: problems.append(broken)`: not a loosening in itself.
  - `_cases_1144`, the re-bound mutation, the nine new ones, the pin raised to 1254: not a loosening.
  - the row in `scripts/sweep-growth.jsonl`: not a loosening, it is how that gate is told of a cost.

## Not checked

- **A, E:** a git older than 2.39, a real 2.46 or 2.47; a partial clone.
- **E:** Linux, and the suite as root. Neither was run; the new cases change no permissions, and the loaded machine was this Mac.
- **F:** a whole build by the setup page with a real `gh`, from a shell, with an old git; the page case stands in for `gh`.
- `check-plan-code.py --mutate` was not run, as the brief says.

VERDICT: CONVERGED
