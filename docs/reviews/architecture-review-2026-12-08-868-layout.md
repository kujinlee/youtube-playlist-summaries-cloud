# Architecture review (Phase 6) — the merge-base layout in `edges_at` (backlog #868)

Convened 2026-12-08 by `docs/reviews/coordinator/fix-868-shipping-sets-r3-coordinator.md`. Subject: branch
`fix-868-shipping-sets` at `f855a0e726abcf364d955dfcdf52cc619824c406`, component `edges_at` in
`scripts/check-shipping-sets.py`.

Everything below was RUN (git 2.49.0, macOS, a case-folding file system). The scripts and their fixtures are under
`/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/scratchpad/p6-868/` (`opts.py`, `q1.py` to `q5.py`,
`proto_patch.py`). Nothing in the repository was changed except this document. No code was changed, nothing was
pushed, and GitHub was not contacted.

## Verdict — REDESIGN: the hypothesis survives, in ONE of its four forms

**Replace the hand layout with `git read-tree` into a temporary index, then `git checkout-index -a` into a temporary
work tree, with hooks switched off.** This is called option A2 below. On every fixture the three rounds produced, its
edge set equals the live reader's, and it refuses the `..` tree before writing anything.

The hypothesis as the coordinator worded it is **refuted in three places**, and the recommendation is shaped by them:

1. **The form the coordinator named first does NOT refuse the `..` tree.** `git checkout <mb> -- .` (option A1) exits 0
   and silently skips the `..` entries and a `.git` entry. Nothing is written outside, but a partial tree is read as
   if it were whole. Only the plumbing form (`read-tree`) refuses loudly.
2. **A real checkout does not match the live reader for a RELATIVE link that leaves the tree.** The checkout sits in
   another directory, so `../x` names a different file. No option can fix this. One bound and one `NOTE:` stay.
3. **`git worktree add` and `git archive` each fail a measurement.** A killed `worktree add` leaves a LOCKED worktree
   entry in the repository that `git worktree prune` does not remove. `git archive` drops `export-ignore` files, and
   the reader then cannot run.

What the redesign removes: the `ls-tree` parse, the `cat-file --batch` parse, the per-mode writes, the fixpoint loop
and the refusal of links. What it does not remove: one bound (item 2), stated in one `NOTE:`.

## The arming evidence

`python3 scripts/check-review-decision.py --subject fix-868-shipping-sets` could NOT confirm the arming:

```
CANNOT RUN — a round document for 'fix-868-shipping-sets' cannot be read: finding 'R1-CL-M1' has no `aim` — refusing
```

Treat the script's answer as NOT RUN. The arming below is the coordinator's reading, which this review checked by
hand against the three commits. The round-1 document needs its `aim` fields before the script can answer.

| Round | Finding | Caused by | Checked how |
|---|---|---|---|
| 2 | R2-CX-M1: a symlink is laid out as a regular file | the round-1 fold `05954ef6`, which CREATED `edges_at` (`866d136c` has no such function) and wrote every entry with `write_bytes` | `git show 05954ef6:scripts/check-shipping-sets.py`: two `write_bytes` lines, no `symlink` |
| 3 | R3-CL-M1: a `.py` link to a non-`.py` target reads empty | the round-2 fold `f855a0e7`: bytes only for paths ending `.py` | reproduced below |
| 3 | R3-CL-L1: a link to the tree root is refused | the round-2 fold `f855a0e7`: the `startswith(tree + os.sep)` test | reproduced below |
| 3 | R3-CL-L2: the fixpoint loop and the `isabs` clause kill no mutant | the round-2 fold `f855a0e7` added both | the reviewer's two surviving mutants, not re-run here |
| 3 | R3-CL-H1: a `..` entry is written outside the temp dir | the round-1 fold `05954ef6` (its write loop), found two rounds later | reproduced below |

Two consecutive rounds (2 and 3) carry findings caused by the previous round's own fix, in one component. That is the
arming condition. Every finding has the same root: **the hand layout is a second implementation of `git checkout`**,
and each fold copied one more of checkout's rules (modes, then link resolution) and got one more of them wrong.

## The options

| | How | Lines replacing `edges_at`'s 68 |
|---|---|---|
| A1 | `GIT_INDEX_FILE=<tmp>/index git --work-tree=<tmp>/tree checkout <mb> -- .` | not prototyped |
| **A2** | `GIT_INDEX_FILE=<tmp>/index git read-tree <mb>`, then `git --work-tree=<tmp>/tree checkout-index -a` | **33, prototyped** (`proto_patch.py`) |
| B | `git worktree add --detach <tmp>/tree <mb>`, then `git worktree remove --force` | not prototyped |
| C | `git archive <mb> \| tar -x -C <tmp>/tree` | not prototyped |

## Measurement 1 — the reviewers' fixtures (`q1.py`)

The right answer for the `..` tree is a refusal with nothing written outside. For every other row the fixture's working
tree equals its base commit, so the right answer is "the base set equals the live reader's set".

| Fixture | CURRENT `edges_at` | A1 | A2 | B | C |
|---|---|---|---|---|---|
| **R3-CL-H1** `..` tree | writes `ESCAPED.py` outside, truncates `TRUNCATED.txt`, returns `[]` | **exit 0, entries silently skipped** | refused: `invalid path '../ESCAPED.py'` | refused | refused |
| a tree entry named `.git` | laid out | **exit 0, silently skipped** | refused | refused | refused |
| case-fold pair: link `A` + directory `a/` | `FileExistsError` | exit 0, one of the two | refused: `cannot create directory at 'a'` | exit 0 | exit 0 |
| **R2-CX-M1** `b.py -> real.py` | same as live | same | same | same | same |
| **R3-CL-M1** `tool.py -> bin/tool` | **differs** (`[]`), no NOTE | same | same | same | same |
| **R3-CL-L1** `self -> .` | **differs**, false NOTE | same | same | same | same |
| **R3-CL-L1** `sub/up -> ..` | **differs**, false NOTE | same | same | same | same |
| link to a directory inside; a 3-link chain | same | same | same | same | same |
| loop; dangling `.py` link; `.py` link to a directory | CannotRun, as live | as live | as live | as live | as live |
| gitlink, no submodule checked out | `[]` | `[]` | `[]` (an empty directory) | `[]` | `[]` |
| ABSOLUTE link to a file or directory outside | **differs** (refused, NOTE) | same | same | same | same |
| RELATIVE link to a FILE outside (`b.py -> ../outside.py`) | differs (empty file, NOTE) | **differs**: CannotRun, the link dangles | **differs** | **differs** | **differs** |
| RELATIVE link to a DIRECTORY outside (`bin -> ../outdir`) | differs (`[]`, NOTE) | **differs**: `[]`, silent | **differs** | **differs** | **differs** |

No option wrote outside its temp directory on any fixture (`ESCAPED.py outside=False`, `TRUNCATED.txt='precious data\n'`,
`outdir/ESC.py written=False` on every option row).

The prototype (A2 inside `edges_at`, run by `q5.py` through `branch_edges`) gives "stale on base" for R2-CX-M1,
R3-CL-M1, both R3-CL-L1 fixtures, the chain, the directory link and both absolute links, and `CannotRun` for the `..`
tree, the `.git` tree and the case-fold pair.

## Measurement 2 — what is left in the repository (`q2.py`)

Run from a linked worktree that holds one staged and one unstaged change, with four hooks and a smudge filter
configured. "`.git` changed" compares a hash of every file under `.git` except `objects/`, before and after.

| | `.git` changed | worktree status changed | hooks fired | smudge filter ran | honours `export-ignore` |
|---|---|---|---|---|---|
| A1 | none | no | `post-index-change` ×4, **`post-checkout`** | yes | no |
| A2 | none | no | `post-index-change` ×3 | yes | no |
| A2 with `-c core.hooksPath=/dev/null` | none | no | **none** | yes | no |
| B | none after `worktree remove` | no | `reference-transaction` ×12, `post-index-change`, **`post-checkout`** | yes | no |
| C | none | no | none | yes | **yes: `skip.py` is not laid out, and the reader answers CannotRun** |

A `SIGKILL` 20 ms after the first file of a 4,000-file tree appeared:

| | Files out when killed | New in the repository's `.git` | Left on the temp side |
|---|---|---|---|
| A1 | 95 | none | `index.lock` (inside the temp dir) |
| A2 | 103 | none | the temp index |
| B | 29 | **`worktrees/wt/` with `HEAD`, `gitdir`, `index.lock` and `locked`** | nothing |

After B's kill and the removal of the temp directory, `git worktree list` still shows 2 entries and the dead one is
NOT marked prunable, because `worktree add` locks the entry while it initialises. It stays until someone unlocks it
by hand. This repository had 59 worktrees at the time of measuring, and several tools enumerate them.

The smudge filter runs under every option. That matches the live tree, which was also checked out through the filter;
the current hand layout reads raw blobs and does not run it. This repository has no `.gitattributes` and no filter
configured, so the difference is not observable here. LFS was not measured (none is configured).

## Measurement 3 — cost per call on this repository (`q3.py`)

Merge base `b8e2c8253248`: 6,930 entries, 127 `.py` sources, 18 symlinks. Three runs each, wall clock.

| | Layout | Reader (`edge_pairs`) | Remove | Total | Edges |
|---|---|---|---|---|---|
| CURRENT `edges_at` | not timed apart | not timed apart | — | 36.7 s, 23.1 s, 20.0 s | 395 |
| A1 | 1.5–1.8 s | 18.7–19.3 s | 0.8–0.9 s | 21.0–21.9 s | 395, equal |
| A2 | 1.4–1.8 s | 18.4–20.6 s | 0.7–1.0 s | 20.5–23.3 s | 395, equal |
| B | 1.6–1.8 s | 18.4–22.9 s | 0.8–1.0 s | 20.8–25.8 s | 395, equal |
| C | 1.8–2.1 s | 17.7–19.0 s | 0.7 s | 20.4–21.5 s | 395, equal |

The reader is about 19 s of every total, whichever layout feeds it. The layout is under 2 s for every option, so cost
does not choose between them. The first CURRENT run (36.7 s) was the first call in the process and is probably a cold
cache; that cause is an inference, not a measurement. `edges_at` runs only when the pin is red (`pin_verdict` returns
before `branch_edges` when the pin matches), and in the self-test only on fixtures of a few files.

## Measurement 4 — shallow and partial clones (`q4.py`)

- **CI is not shallow.** The `verify` job, which runs `check-shipping-sets.py --self-test`, checks out with
  `fetch-depth: 0` (`.github/workflows/ci.yml`, the checkout step of `verify`). The mutation-sweep job does too.
- **Shallow, the merge base present** (`--depth 1`, then one commit on a branch): every option lays it out and reads
  `[('a.py', 'b.py')]`.
- **Shallow, no shared ancestor fetched:** `git merge-base` exits 1 first, so `branch_edges` answers `NOT RUN:` and no
  layout is reached. This is unchanged by the redesign.
- **Partial clone (`--filter=blob:none`), remote unreachable:** the current code and all four options answer with
  git's own error (`Could not read from remote repository`), which is CannotRun.
- **Partial clone, remote reachable:** A2 FETCHES the missing blobs (4 missing before, 1 after). The current code also
  fetches, but only `.py` blobs and links; a checkout fetches every blob of the tree. CI and local clones are full,
  so this is a bound for a partial clone only.
- **Sparse checkout:** A1, A2 and C lay out the whole tree; B applies the sparse patterns. Not relevant to this
  repository (`core.sparseCheckout` is unset).

## Measurement 5 — reads through a link that leaves the tree

The live reader has NO containment rule. `exec_edges` calls `read_text` and `is_file` on `root / path`, and the
operating system follows any link:

```
ESCAPE absolute: b.py -> <abs>/outside.py     LIVE reader  [('a.py', 'b.py'), ('b.py', 'secret_outside.py')]
ESCAPE relative: b.py -> ../outside.py        LIVE reader  [('a.py', 'b.py'), ('b.py', 'secret_outside.py')]
```

- **An absolute link:** a real checkout matches the live reader exactly, in all four options. The current layout
  refuses it and so differs. The refusal made the base LESS faithful than the live side.
- **A relative link that leaves the tree:** no checkout in another directory can match. A `.py` source behind such a
  link dangles and is CannotRun (loud). A target behind one is absent, which is a silent false GAINED edge:
  `{'gained': ['a.py -> bin/t.sh'], 'lost': []}` on the `bin -> ../outdir` fixture.
- **This repository has no such link.** All 18 symlinks at the merge base are `.claude/skills/<name> ->
  ../../.agents/skills/<name>`, which resolve inside the tree.

So the redesign matches the live reader everywhere except relative links that leave the tree. For those it keeps
one `NOTE:` (the prototype emits it: `NOTE: bin is a relative symlink to '../outdir', which leaves the tree; at the
merge base it names something else than in the working tree`). The NOTE is advisory: it does not change the layout,
so it needs no fixpoint.

## Recommendation — option A2

```
GIT_INDEX_FILE=<tmp>/index  git -C <root> -c core.hooksPath=/dev/null read-tree <mb>
GIT_INDEX_FILE=<tmp>/index  git -C <root> -c core.hooksPath=/dev/null --work-tree=<tmp>/tree checkout-index -a
GIT_INDEX_FILE=<tmp>/index  git -C <root> ls-files -s -z      # modes and paths, from the same temp index
```

Why A2 and not the others:

- **A1** silently skips the paths git refuses (measurement 1) and fires `post-checkout` (measurement 2).
- **B** leaves a locked worktree entry in the repository when killed (measurement 2), and is visible to every tool
  that lists worktrees while it runs.
- **C** drops `export-ignore` files, substitutes `export-subst` text, and adds `tar` as a second program with its own
  path rules.
- **A2** refuses loudly, changes nothing under `.git`, fires no hook with the flag, and leaves only files inside its
  own temp directory when killed.

The temp work tree must be a SUBDIRECTORY of the temp directory (`<tmp>/tree`, with the index at `<tmp>/index`), so
that the index is not inside the tree the reader walks.

### What gets deleted

All 68 lines of the current `edges_at` body except its signature. In particular:

- the `ls-tree -r -z` record parse and the `cat-file --batch` framing parse (and its `answered … for` CannotRun);
- the three write loops (empty files, `.py` bytes, `os.symlink`) and the gitlink `mkdir`;
- the `while refused:` fixpoint and the `isabs` / `realpath … startswith` refusal;
- the docstring's four-line BOUND about refused symlinks.

The prototype is 33 lines, docstring included. In the manifest, three mutations lose their anchors and are
replaced (below): `edges_at reads the working tree, not the merge base's blobs`, `r2 edges_at lays a symlink out as a
regular file…` and `r2 edges_at lays a gitlink out as an empty file`.

### Evidence that the prototype fits the existing cases

The prototype was patched into a scratch copy of `scripts/` and the self-test run there. Of the 11 `backlog #868`
cases, 10 passed and one failed:

```
[FAIL] backlog #868 r2 CX-M1 edges_at: a symlink that is absolute or resolves outside the laid-out tree is an empty
file, and the diagnosis carries a NOTE naming it: got (False, False) want (True, True)
```

That case asserts the refusal the redesign deletes, so it is rewritten, not repaired. **Bound:** the scratch copy has
no `docs/` and no `node_modules`, so 38 other cases were red for that reason and the run stopped at a
`FileNotFoundError` for `docs/marketplace/shipping-sets.json`. Treat the rest of the suite as NOT RUN on the
prototype. The rebuild must run the whole suite in the worktree.

### Cases the rebuild needs

Each fixture below exists in `q1.py` and can be lifted.

1. **The `..` tree (R3-CL-H1):** `branch_edges` is `NOT RUN:` naming `invalid path`, AND a sentinel file beside the
   temp directory keeps its bytes, AND no `ESCAPED.py` appears there. Point `TMPDIR` at a fixture directory to see it.
2. **A tree entry named `.git`:** `NOT RUN:`. This is the adjacent negative to case 1 (a second path git refuses).
3. **R3-CL-M1** `tool.py -> bin/tool`: stale on base.
4. **R3-CL-L1** `self -> .`: stale on base, and no `NOTE:`.
5. **An absolute link to a file outside:** stale on base, and no `NOTE:`. This replaces the first half of the case
   that failed above.
6. **A relative link to a directory outside** (`bin -> ../outdir`, `a.py` runs `bin/t.sh`): the dict carries the
   `NOTE:` naming `bin`. This replaces the second half.
7. **A relative link to a `.py` file outside:** `NOT RUN:`, and the string carries the `NOTE:`. The prototype loses
   the note here, because `branch_edges` returns `f"NOT RUN: {e}"` and drops `notes`. The rebuild must append them.
8. **The real index is untouched:** stage a change in the fixture, call `branch_edges`, and assert
   `git status --porcelain` and `git worktree list` are the same before and after.
9. **No hook runs:** a fixture with `core.hooksPath` pointing at a `post-index-change` hook that writes a marker;
   the marker must not exist after the call.
10. Keep unchanged: R2-CX-M1 `b.py -> real.py`, the gitlink case, and the "removed import (uncommitted)" case, which
    proves the base is read from the commit and not from the working tree.

### Mutations the rebuild needs

| Mutation | Killed by |
|---|---|
| `read-tree <rev>` becomes `read-tree HEAD` | the existing "base's own later edge" case, or the "removed import" case |
| `--work-tree={tree}` becomes `--work-tree={root}` (lays out over the live tree) | case 8 |
| the `GIT_INDEX_FILE` entry dropped from `env` (the REAL index is rewritten) | case 8 |
| `-c core.hooksPath=…` dropped | case 9 |
| a non-zero `read-tree` exit is ignored | case 1 |
| the NOTE's `is_relative_to(tree)` test negated, or the NOTE dropped | cases 4 and 6 |
| `not os.path.isabs(target)` dropped from the NOTE's test | case 5 |
| `branch_edges` drops `notes` on `NOT RUN:` | case 7 |
| `mode != "160000"` dropped from the `.py` source filter | a new fixture: a gitlink NAMED `vendor.py`; without the filter the reader gets `Is a directory` |

The last row has no fixture yet and was not measured. If the rebuild cannot make it go red, the clause is dead and
should be deleted, not kept (R3-CL-L2's lesson: a clause with no witness).

## What did we decide that is not written down?

1. **"The base layout must never read outside its temp directory."** The round-2 fold enforced this, and round 3's
   mandate tested it, but nothing states it and the live reader does not obey it (measurement 5). It was a property of
   the fold, taken for a requirement. The redesign drops it for absolute links. If the owner wants containment, it
   belongs in `exec_edges`, where it would bind both sides equally.
2. **"The base side must be read by the same reader as the live side, from files on disk."** Round 1 chose a layout
   over a second, in-memory reader, and that choice is why a layout exists at all. It is sound (it is *one rule, one
   place* applied to the edge rule), but it is recorded only in `edges_at`'s docstring. The corollary was missed for
   two rounds: the LAYOUT is also a rule with an owner, and the owner is git.
3. **The diagnosis is best effort and may fetch.** On a partial clone the layout downloads blobs. Nobody decided
   whether a diagnostic may use the network. On this repository it never does (full clones).
4. **Which tree is "the base" under a filter or an `export-ignore`.** The live side is a checked-out tree, so the
   base side should be one too. That rules out `git archive` and the raw-blob read, and it was never said.
5. **The arming was made by hand.** `check-review-decision.py` cannot read the round-1 document (no `aim` field).
   The decision to convene is correct by the commits, but the gate that should have made it did not run.

## Not measured

- Whether GitHub's push check rejects a tree with a `..` entry (the reviewer's open question). GitHub was not contacted.
- Linux. Every run was on macOS; the case-fold row will differ on a case-sensitive file system (both entries can exist).
- LFS, `core.symlinks=false`, `core.fsmonitor`, and a caller that exports `GIT_DIR`. The last is the same exposure
  the current code has, since both use `git -C <root>`.
- R3-CL-L2's two mutants were not re-run; the fixpoint they concern is deleted by the recommendation.
- The full self-test on the prototype (see the bound above).
