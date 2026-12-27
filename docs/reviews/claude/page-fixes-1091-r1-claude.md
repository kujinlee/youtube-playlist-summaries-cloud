Reviewed head: 54b931cd8e8d9056da69da04d49a131563496caa

# page-fixes-1091 — round 1 — Claude half

One commit, parent `c3a6f9e26`. Every run was made in copies outside the repository (Python 3.14.4, macOS). "Old" is
the parent, "new" is the reviewed head. The Codex half was present in the worktree and was not read.

## Findings

No Blocking finding. No Major finding. Two Minor, neither caused by a wrong claim in the commit.

### Minor 1 — the goals page has the same `~` fault (older than this commit, outside it)

`scripts/gen-goals-page.py:2098-2099` still reads `--out` and `--fragment-only` with `type=pathlib.Path`.

- `gen-goals-page.py --out=~/g.html`, a stand-in HOME and a page to lift the tray from: the page IS written,
  `<HOME>/g.html`, but the command prints `FAILED — brief-compose did not write ~/g.html:` followed by the composer's own
  success lines, and exits 1. The composer expands the tilde; the generator then looks for a file under a folder `~`.
- `gen-goals-page.py --fragment-only=~/g.html`: `FileNotFoundError: ... '~/g.html'`, exit 1.
- `scripts/goal-tree.py:6461` declares `--out` the same way. Its write with a `~` was NOT RUN: the copy holds no goal
  tree log, so it stopped at CANNOT RUN first.

Neither left a folder named `~` in these runs. Backlog #1085 names only the backlog page, so this does not fail the
commit; it is worth a row of its own.

### Minor 2 — `--out=~` now ends in a traceback

`scripts/gen-backlog-page.py:5789`. Input `--out=~` (or `--out=~/`). New: `IsADirectoryError: ... '<HOME>'`, exit 1,
nothing written. Old: a file named `~` where the command ran, exit 0. The new result is the better one, and an empty
`--out=` gives the same traceback at both commits, so an output path that is a folder was never handled. Only the form
of the message is at fault.

## Claims attacked

**1. One trunk, READER SITE — holds.** `gen-features-page.py` on the untouched templates: old trunk ids
`trunk_how-a-node-is-written`, `trunk_reader-site`; new `trunk_reader-site` only. A search of the whole tree for the old
heading and its slug finds only the template itself and three dated records (backlog row 1091, `wave-3-acceptance.md`,
`docs/asks/2026-12-27-wave-3-page-words.md`). No script names it. The instructions no longer appear on the page at all.

**2. `--out` expands `~` — holds.** Each run in a new world with a stand-in HOME:

| `--out=` | Old, no tray | Old, tray | New, no tray | New, tray |
|---|---|---|---|---|
| `~/y.html` | page in `cwd/~/` | page in HOME, empty `cwd/~` | page in HOME | page and fragment in HOME |
| `rel/y.html` | `cwd/rel/` | `cwd/rel/` | same | same |
| empty | traceback, rc 1 | traceback, rc 1 | same | same |
| `~nosuchuser/y.html` | folder `cwd/~nosuchuser` | same | same | same |

No new run with `~/y.html` left a folder named `~`. An unknown user's `~name` stays literal, as a shell leaves it, and
as `gen-features-page.py` does. `--print-out` with `--out=~/x.html` prints the expanded path, and `~root/x.html` gives
`/var/root/x.html`. `--out` is the only option of this script that takes a path.

**3. The cases go red for their named reason — holds.**

- Old template put back: 125/127. The #1091 case fails with `got ['How a node is written', 'READER SITE'] want
  ['READER SITE']`; the cut M links case fails on the one extra link `#trunk_how-a-node-is-written`.
- The new mutation applied: 353/354. The only failure is the #1085 case, which is the case the mutation names. Its
  anchor occurs once.
- Bound: the #1085 case covers the build without a tray only. The expansion is made once, before the two paths part,
  and the table above covers the other by hand.

**4. The edited expectation — right, hides nothing.** The case compares the whole set of links with a literal. The only
difference between old and new is the link to the section that is gone.

**5. The counts agree.** Self-tests at the head: features page 127/127, backlog page 354/354, both as their docstrings
say. The backlog manifest holds 158 entries and `expected_mutations.py` says 158; the features manifest is 129 and 129.
`check-plan-code.py --anchors .`: every anchor resolves once. `check-sweep-growth.py --base c3a6f9e26`: growth 62.0 s,
allowance 63 s, OK.

Also green in a copy: `check-docs.py`, `check-features.py`, `check-ratchet-contract.py`.

Backlog rows 1085 and 1091 still read `open` at this head. That is only a note: the tick belongs in the same PR.

## NOT RUN

- The mutation sweep, any wave of `check-explain-waves.py`, and that script's self-test (the brief forbids the first
  two). From reading: it copies the template and names no trunk of it.
- The generated pages were read as HTML text, not in a browser.

VERDICT: CONVERGED
