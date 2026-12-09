Reviewed head: c4ffcb7b50c7a23f5d28c03ca7e311b7cd8eb8ed

# Backlog #868 — review round 5, Claude half (adversarial)

Subject: `c4ffcb7b` (the fold of round 4: `edges_at` runs read-tree / checkout-index in a throwaway bare git dir that
reaches the real objects through `objects/info/alternates`, with a scrubbed env). Whole branch: `git diff origin/master...HEAD`.
Mandate: refute the claim that the fold is correct. Round 5 is past the cap: findings are FILED unless a BLOCKER.

**Result: no BLOCKER, no MAJOR.** Every route I built that should run a configured program or write the real repository
was refused, and a CONTROL with plain git ran the same marker each time, so the probes could have failed. Every git
failure I built gives NOT RUN, never `[]` or a partial set. Three LOW findings, none making the branch worse than master
(`edges_at` does not exist on master).

## Findings

### R5-CL-L1 (LOW) — the `core.attributesFile=/dev/null` clause has no case and no mutation; dropping it survives the suite and leaks the user's attributes

`scripts/check-shipping-sets.py:333-334`. With the clause, the default attributes file (`$XDG_CONFIG_HOME/git/attributes`,
or `$HOME/.config/git/attributes`) is shut off. `GIT_CONFIG_GLOBAL=/dev/null` does **not** shut it off, because that
default does not come from any config file. So this clause alone does the work.

- Fixture `r868r5/fxattr`: `$HOME/.config/git/attributes` = `*.py working-tree-encoding=UTF-16LE`. The current code gives
  `[('a.py', 'b.py')]`. Control: plain `git checkout-index --temp a.py` writes `b'i\x00m\x00p\x00o\x00r\x00t\x00'`.
- Mutant m3 (clause deleted, hand-applied in a scratch copy) on the same fixture raises
  `CannotRun: cannot parse a.py: source code string cannot contain null bytes`. The user's attributes reached the checkout.
- The m3 suite run gives only the 3 FAILs that a copy without `.git` always gives (the same 3 as m4 and m1's extras). So the
  mutant **survives**.
- Fix: add a case that sets `HOME` / `XDG_CONFIG_HOME` to an attributes file with `working-tree-encoding` or `eol=crlf`,
  and add a manifest entry that deletes the clause.

### R5-CL-L2 (LOW) — `GIT_CONFIG_NOSYSTEM=1` is unguarded too (mutant survives); it may be untestable as written

`scripts/check-shipping-sets.py:329`. Mutant m4 (drop `GIT_CONFIG_NOSYSTEM="1"`) also gives only the 3 copy-environment
FAILs, so it **survives**. A case cannot easily reach it: `_scrubbed_env` strips `GIT_CONFIG_SYSTEM`, so a test cannot point
system config at a fixture. Writing the real `$(prefix)/etc/gitconfig` needs privilege. Either inject a seam (an env
override argument) or record it as `NO-CASE:` with this reason. As it stands, the docstring's "no config ... of the system
applies" has no witness.

### R5-CL-L3 (LOW) — `refs/replace` is honoured when the merge base is found, but not when it is read; the BOUND does not say so

`scripts/check-shipping-sets.py:322` (and `merge-base` at :361) runs in the real repository, where replace refs apply.
`read-tree` at :335 runs in the throwaway, which has no `refs/replace`, so it reads the RAW commit.
- Fixture `r868r5/fx/p3b`: `git replace <old> <new>`, where `<new>`'s `b.py` runs `a.py`. The real repository shows
  `HEAD:b.py` = `subprocess.run(['python3','a.py'])`. `edges_at` gives `[('a.py','b.py')]`, the raw tree's edges.
- This is rare and arguably the right reading. But the result differs from what `git show <mb>:<path>` prints in the
  same repository, and BOUND (1)–(4) do not name it. Fix: one clause in the BOUND, or strip replacement consistently
  (`--no-replace-objects` on the real calls).

### Noted, not a finding

A repository path that contains a newline (`r868r5/fx/p2b\nnl`) gives NOT RUN. The alternates line splits, and
`read-tree` cannot find the objects. That fails closed. Git accepts a C-quoted alternates line, so quoting it would let
such a path work. Optional.

## Probes (question 1: can a configured program run, or the real repo be written?)

A marker program appends to `<name>.ran` and then `cat`s. Every fixture is under
`/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/scratchpad/r868r5/` (probe: `probe.py`, `probe_pc.py`, `probe_attr.py`).

| # | Route | Under `edges_at` / `branch_edges` | Control (plain git) |
|---|---|---|---|
| 1a | `include.path` in repo config → `filter.evil.smudge` + `required`, committed `*.py filter=evil` | no marker; edges `[a.py->b.py]` | marker ran |
| 1b | `includeIf.gitdir:/` + `includeIf.onbranch:**` → `smudge` + `process` | no marker | marker ran |
| 1c | `core.fsmonitor` in repo config (real-repo `rev-parse` / `merge-base` too) | no marker | marker ran (`git status`) |
| 1d | `GIT_CONFIG_COUNT/KEY/VALUE` + `GIT_CONFIG_PARAMETERS` (smudge, fsmonitor) in the caller's env | no marker (stripped) | — |
| 1e | `XDG_CONFIG_HOME/git/config` (smudge, fsmonitor) + `XDG/git/attributes`, `HOME` empty | no marker | marker ran |
| 1f | committed `filter=nodef` with no definition | blob copied as is, edges read | — |
| 1g | committed `filter=lfs`, repo-defined `filter.lfs.process` + `required` | no marker | marker ran |
| 1h | partial clone (`blob:none`), base blob missing, `remote.origin.uploadpack` = marker | `CannotRun: ... checkout-index -a exited 1: unable to read sha1 file of c.py`; blob still absent; no marker | `git cat-file` lazily fetched: marker ran, blob present |
| attr | `$HOME/.config/git/attributes` `working-tree-encoding=UTF-16LE` | edges read unchanged (see L1 for the mutant) | UTF-16 bytes |

`core.sshCommand` was not exercised directly: a `file://` remote does not use it. The `uploadpack` marker in 1h stands for
"any promisor fetch". None happened.

## Probes (question 2: does the alternates path hold?)

| # | Layout | Result |
|---|---|---|
| 2a | repository path with spaces | edges read |
| 2b | repository path with a newline | NOT RUN (fails closed; see the note) |
| 2c | path component starting with `"` | edges read (an absolute alternates line never starts with `"`) |
| 2d | `clone --shared` whose own alternates line is RELATIVE | edges read |
| 2e | `clone --shared` of 2d (two hops, the inner one relative) | edges read |
| 2f | linked worktree of 2e | edges read (common dir's objects) |
| 2g | `--object-format=sha256` repository | edges read |

## Question 3: does a failure ever give `[]` or a partial set? Are NOTEs kept?

- 3a, the commit's tree object deleted: `CannotRun: git read-tree ... failed to unpack tree object`. `branch_edges` gives
  `NOT RUN: ...`.
- 1h, a missing blob: CannotRun, as above. 2b: CannotRun.
- NOTEs: the R4-CX-L1 case passes on HEAD, and the manifest mutant that moves link enumeration after the checkout (m2
  below) is killed by it. I found no path that returns `[]` on a git failure. `_git` raises on any non-zero exit,
  OSError or timeout, and `branch_edges` catches CannotRun into `NOT RUN:` plus the notes.

## Question 4: the self-test and mutations

Baseline: `python3 scripts/check-shipping-sets.py --self-test` in the worktree printed `240/240 self-test cases passed`
(real 3m37s).

I hand-applied mutants in scratch copies (rsync without `.git`, with `node_modules` symlinked). A copy without `.git` always
gives 3 FAILs (`CLI: the real declaration...`, `CLI: the live map...`, `the real repo map has zero gaps`). Those are the
environment, and I exclude them below.

| Mutant | Source | Named / expected case | Result |
|---|---|---|---|
| m1 | manifest: "edges_at lets the user's global config apply (no GIT_CONFIG_GLOBAL)" | `R4-CX-B1 ... smudge filter defined in HOME config never runs` | **KILLED** — got `({'gained': ['a.py -> b.py'], 'lost': []}, True, False)` |
| m2 | manifest: "edges_at enumerates the links only after the checkout (R4-CX-L1)" | `R4-CX-L1 ... still carries the link's NOTE` | **KILLED** — got `(True, True, False)`; 20 more reds besides |
| m3 | not in manifest: drop `core.attributesFile={os.devnull}` | — | **SURVIVED** (R5-CL-L1) |
| m4 | not in manifest: drop `GIT_CONFIG_NOSYSTEM="1"` | — | **SURVIVED** (R5-CL-L2) |

## Commands run (abridged output)

```
$ git log --oneline -3                       # c4ffcb7b at HEAD
$ python3 scripts/check-shipping-sets.py --self-test
240/240 self-test cases passed     real 3m37.234s
$ python3 r868r5/probe.py <wt> r868r5/fx      # rows 1a–1g, 2a–2g, 3a, 3b above
[1a include.path smudge] ran=[] | edges_at: edges=[('a.py', 'b.py')] | branch_edges: {'gained': [], 'lost': ['a.py -> b.py']}
... (1b–1g identical, ran=[])
[2b path with newline] edges_at: CannotRun: git read-tree ... exited 128: error: object directory .../p2b does not exist ... fatal: failed to unpack tree object
[3a missing tree object] edges_at: CannotRun: git read-tree ... failed to unpack tree object | branch_edges: NOT RUN: ...
[3b replace ref] edges_at: edges=[('a.py', 'b.py')]   --- real repo view: subprocess.run(['python3','a.py'])
$ (controls, plain git, GIT_* unset) checkout-index --temp / status in p1a p1b p1c p1e p1g
p1a.ran p1b.ran p1c.ran p1e.ran p1g.ran
$ python3 r868r5/probe_pc.py <wt> r868r5/fxpc
c.py blob present before: False
edges_at: CannotRun: git --work-tree=.../tree checkout-index -a exited 1: error: unable to read sha1 file of c.py (02fc2276...)
c.py blob present after: False | uploadpack ran: False
control (git cat-file in real repo): present after: True | uploadpack ran: True
$ python3 r868r5/probe_attr.py <wt> r868r5/fxattr
edges_at with $HOME/.config/git/attributes UTF-16LE: [('a.py', 'b.py')]
control temp file bytes: b'i\x00m\x00p\x00o\x00r\x00t\x00'
$ python3 r868r5/probe_attr.py r868r5/m3 r868r5/fxattr3
css.CannotRun: cannot parse a.py: source code string cannot contain null bytes
$ (m1..m4) python3 -u scripts/check-shipping-sets.py --self-test ; grep '^\[FAIL\]'
m1: 4 FAIL (the named R4-CX-B1 HOME case + 3 environment)   m2: 24 FAIL (named R4-CX-L1 case among them)
m3: 3 FAIL (environment only)                               m4: 3 FAIL (environment only)
```

git version 2.49.0, macOS.

VERDICT: CONVERGED
