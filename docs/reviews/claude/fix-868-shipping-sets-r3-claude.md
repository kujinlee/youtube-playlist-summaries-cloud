Reviewed head: f855a0e726abcf364d955dfcdf52cc619824c406

# backlog #868 — check-shipping-sets `edges_at` mode-aware layout, round 3, Claude half

Subject: `f855a0e7` (the r2 fold of R2-CX-M1). Mandate: refute the fold's claims. Every fixture below was run against
the worktree's `scripts/check-shipping-sets.py`, imported by path from
`/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/scratchpad/rev868r3/` (scripts `p1.py` to `p4.py`).

## Findings

### R3-CL-H1 — HIGH — a `..` tree entry makes the layout write OUTSIDE the temp directory, with attacker bytes or a truncation

`scripts/check-shipping-sets.py:316-322` (`edges_at`): every path `git ls-tree -r` prints is joined onto `tree` and
written, and nothing checks its components. `git mktree` accepts a tree entry named `..` (git 2.49.0; `fsck` reports
only a `hasDotdot` WARNING), so `ls-tree -r` prints `../ESCAPED.py`. `edges_at` then writes there: blob bytes for a
`.py` path, and `b""` for any other path, which TRUNCATES an existing file. The same applies to `os.symlink` at
`:323`. Nested `..` trees climb further, and ordinary tree names (`Users`, `<name>`) climb back down. The result is a
write anywhere the user can write. A real `git checkout` refuses such a path (`verify_path`), so this is also a
fidelity break. The defect dates from the r1 layout (the r1 loop wrote every path the same way), but `edges_at` is
this subject's code, and the r3 mandate asks this exact question.

Fixture (`p1.py`; `TMPDIR` set to a scratch `tmp/` that holds `TRUNCATED.txt` = "precious data"):

```
root tree = { "..": tree{ESCAPED.py: "print('attacker content')", TRUNCATED.txt: <same blob>}, a.py }
ls-tree: ['../ESCAPED.py', '../TRUNCATED.txt', 'a.py']
edges: [] []
ESCAPED.py exists outside the temp dir: True "print('attacker content')\n"
TRUNCATED.txt exists outside the temp dir: True ''
```

There is no error and no NOTE, and the edge set is "[]". Reachability is limited: the merge base must be an ancestor
of `origin/master`, so the crafted tree has to land on master. Whether GitHub's push fsck rejects `hasDotdot` is
unverified. **Fix:** before the first write, refuse with CannotRun any path that has a component `..`, `.` or empty,
or that git's own `verify_path` would reject. Case: the fixture above must give `NOT RUN:` and write nothing outside.
Mutation: drop the component check, and the case must go red.

### R3-CL-M1 — MEDIUM — a `.py` symlink whose target is not a `.py` file reads EMPTY at the base: a silent false GAINED edge

`scripts/check-shipping-sets.py:301` and `:321`: only regular entries whose own path ends in `.py` get their blob
bytes. Every other regular file is laid out empty, including the file a `.py` symlink points at. The docstring
(`:282-283`) claims fidelity for "tracked `.py` sources (a symlinked one through its target)". That claim is false
when the target has no `.py` suffix, as with a `tool.py -> bin/tool` shim to an extensionless shebang script. This is
the same class as R2-CX-M1, only partly closed, and no NOTE is emitted.

Fixture (`p4.py`, working tree == the base commit, so the right answer is "stale on base"):

```
files: a.py "x=1", bin/tool "import c", c.py "y=1";  link: tool.py -> bin/tool
live : [('tool.py', 'c.py')]
diag : {'gained': ['tool.py -> c.py'], 'lost': []}
```

**Fix:** write the blob bytes of every regular entry that is the in-tree resolution of a `.py` symlink. Resolve
after the links are laid out, or write bytes for all regular blobs. **Case:** the fixture above must be stale on
base. **Mutation:** revert to suffix-only bytes, and the case must go red.

### R3-CL-L1 — LOW — a symlink to the tree ROOT is refused, with a NOTE that says it escapes

`scripts/check-shipping-sets.py:330-331`: `realpath(...).startswith(str(tree) + os.sep)` is false when a link
resolves to `tree` itself (`self -> .`, `sub/up -> ..`). Such a link is inside the tree. It is nonetheless laid out
as an empty file, and the NOTE says it "is absolute or resolves outside the tree", which is untrue.

```
files: a.py runs `bash self/t.sh`, t.sh;  link: self -> .
diag : {'gained': ['a.py -> self/t.sh'], 'lost': [], 'notes': ["NOTE: self is a symlink to '.', which is absolute or resolves outside the tree; ..."]}
```

**Fix:** accept `real == str(tree) or real.startswith(str(tree) + os.sep)`.

### R3-CL-L2 — LOW — the fixpoint loop and the `isabs` clause are unexercised: both hand mutations survive 225/225

`scripts/check-shipping-sets.py:326-334`. See probe 4. The `isabs` mutant is effectively equivalent, because an
absolute target cannot name the random temp dir. The single-pass mutant may be equivalent too, for this reason:
a refused link escaped to a directory outside the tree, so any other link that traverses it already resolved outside
before the refusal. After the refusal, `realpath` walks through the new file lexically, and that only moves
resolution INWARD. No link can go from inside to outside. Either way, the comment's justification for the loop has
no witness. Either drop the loop, or add a case that a single pass fails.

## Probes

1. **Escape (write or read).**
   - **Write: REFUTED, see R3-CL-H1.**
   - **Read: not refuted.** After the loop, every surviving link's non-strict `realpath` is inside the tree. Chains are
     handled: `b.py -> l1 -> l2 -> ../outside.py` refuses all three with NOTEs, and since a link to an empty file
     reads the same as an empty file, the edges are unchanged.
   - A link to a directory outside the tree is refused (a documented bound).
   - `missing/../../outside.py` is refused lexically.
   - After `d -> /etc` is refused, `x.py -> d/../real.py` resolves lexically inside, but the OS answers ENOTDIR, which
     is CannotRun, not a read.
   - Case-folding (`B.py` link plus `b.py` file, built via mktree): `os.symlink` raises FileExistsError before anything
     reads through a link, and `branch_edges` catches it as an OSError, giving NOT RUN (loud).
2. **Edge-set divergence beyond the stated bounds: REFUTED.** See R3-CL-M1 (silent) and R3-CL-L1 (with a false NOTE).
   - Consistent on both sides: a loop, a dangling `.py` link, and a `.py` link to a directory raise CannotRun live and
     at the base alike.
   - Within the stated bounds: an outside link.
3. **Termination: holds.** Each pass that sets `refused` turns at least one symlink into a regular file, and
   `is_symlink()` is then false for good, so there are at most `len(links)+1` passes. Every refusal appends a NOTE
   whenever `notes` is a list, and `branch_edges` always passes one. The NOTEs reach both the dict and the
   stale-on-base string. Not every divergence gets a NOTE, though (R3-CL-M1).
4. **Self-test:** `python3 scripts/check-shipping-sets.py --self-test` gave `225/225 self-test cases passed`, rc=0
   (3m28s).
   - **Setup:** each mutant is a copy of `scripts/` under the scratch dir, with `REPO` pinned to the worktree.
   - **Mutant A:** `os.path.isabs(target) or` became `False or`. It SURVIVED, 225/225. It is near-equivalent.
   - **Mutant B:** `refused = True` became `False` inside the loop, making it a single pass. It SURVIVED, 225/225.
   - Kills: 0 of 2. See R3-CL-L2.
5. **Loosening:** `python3 scripts/check-merge-ready.py --flagged-block` printed nothing, rc=0. No ids are flagged.

## Loosening answers

The flagged-block listed no ids, so none is answered here.

VERDICT: NOT CONVERGED
