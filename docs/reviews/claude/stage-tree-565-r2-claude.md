Reviewed head: 366bbef785b04c59a58dd5ba7dd062f24533669b

# stage-tree-565: adversarial review, round 2 (Claude half)

Backlog #565. Round 2 reviews the round-1 FOLD: `git diff dc5ca1b4..HEAD -- scripts/` (`a9a4d6f3` code, `366bbef7`
pin, sweep-growth row, backlog tick and coordinator doc). Codex is skipped this round (`REVIEW GAP: codex — alternation`).
Every attack ran on a COPY (`git worktree add --detach` into a scratchpad `mktemp -d`, with `node_modules` linked in
so the `HARNESS_TREE` entries exist). Mutants and planted entries were applied there and reverted. Nothing in this
worktree was edited except this file and its verdict. Suite wall times (~28 s) were **measured under load** (other
agents shared the machine).

## Findings

### L1 (Low, fix_induced: yes): the counting case's "independent" figure does not follow symlinked directories, but `sampled_root` and `copytree` do

`scripts/check-plan-code.py:8515-8518`:

```python
_want = 0
for _d, _ds, _fs in os.walk(_repo / STAGE_SAMPLED):
    _ds[:] = [x for x in _ds if x != "__pycache__"]
    _want += min(2, len([x for x in _fs if x != "__pycache__"]))
```

`os.walk` defaults to `followlinks=False`, so it lists a symlink to a directory in `_ds` and does not descend into it.
`sampled_root.mirror` decides with `DirEntry.is_dir()`, which follows links, so it mirrors the linked directory and
keeps 2 of its files. `copytree(symlinks=False)` also descends into it and copies them. **Measured on the copy:** I
added `docs/reviews/zz-linkdir` as a link to a directory of 3 files. Result: rc 1, 513/514, and the counting case went
red with `got (False, 16, True) want (False, 14, True)`. The stage was correct, and the whole-tree `stage_tree` would
have copied the same files, so this is a FALSE red. Today `find docs/reviews -type l` returns nothing, so the case
cannot be reached by accident. Fix: `os.walk(_repo / STAGE_SAMPLED, followlinks=True)`. That keeps the figure
independent of `sampled_root` and matches `copytree`'s traversal.

### L2 (Low, fix_induced: yes): the XM2 fix (`STAGE_IGNORE` filtering in `mirror`) has no manifest mutation

The fold added one mutation (`per_dir` 2 → 0). The new filter at `:1049-1050` has none. The coordinator doc says
"Hand-mutant: the old directory-only rule turns it red", and **I re-measured that:** I replaced the filter with
`not (k.name in ignored and k.is_dir())`. Result: rc 1, 513/514, and the `#565 r1: a regular FILE and a FIFO named
__pycache__ …` case went red (it reported both entries as left out, and the FIFO as unstageable). So the case does
detect the change. But nothing in the sweep keeps it detecting it. If the filter were deleted or narrowed again, only
that one fixture case would notice, and no mutant would prove the case still could. This is optional. One entry would do it
(`kids = [k for k in kids if k.name not in ignored]` → `kids = [k for k in kids if not (k.name in ignored and
k.is_dir())]`, expect the case above), with its pin and sweep-growth row.

### L3 (Low, fix_induced: yes): the backlog tick says the case "compares bytes"; it compares two files

Row 565's ✅ text says "a case counts the staged files and compares bytes". The case checks
`_kept[:2]` (`:8520`), which is two of the 14 kept files. Its own name is accurate: "with the source's bytes", for
the files it reads. The row should say "compares two files' bytes". This is prose and does not change any code.

## The refutation questions, answered

1. **Did each fold fix its finding?** Yes. All checks below were run on the copy:
   - `per_dir: int = 0`: rc 1, 512/514. The counting case went red with `got (False, 0, False) want (False, 14, True)`.
     `parse_fail_names` on that output returns the manifest's `expect` string exactly (checked in-process). The FIFO
     case also goes red under this mutant, because with 0 kept files its fixture's `0.md`/`1.md` are left out. That is
     harmless: attribution needs only that the named case is in the list.
   - A regular file and a FIFO named `__pycache__` in left-out spots: covered by the new fixture case, which passes on
     HEAD. Under the old directory-only rule it fails (L2 above).
   - A dangling link (`docs/reviews/zz-dangling`) and a FIFO (`docs/reviews/zz-fifo`), neither named `__pycache__`, both
     sorted into left-out spots: rc 1, 513/514. The `unstageable_files` case went red and named both files.
2. **Is the count independent of `sampled_root`?** Mostly. `_want` comes from its own `os.walk` over the real tree and
   never reads `sampled_root`'s return or its `per_dir`. It shares two things with the code. The first is the literal
   `2`, an independent copy of the default, which is what makes `per_dir` 0/1/3 go red. The second is the
   `__pycache__` name. Both could be wrong together only if someone changed the default AND the case's literal in the
   same edit, and that is an intended change. Where the two do diverge is link traversal (L1), and there the case errs
   toward a false red, never toward a pass. `_kept` is counted from the stage (`rglob`, regular non-link files). So a
   stage that left behind links (a `symlinks=True` regression, r1 L2) would count 0 and go red.
3. **Does `STAGE_IGNORE` match `copytree` for every entry type at every depth?** Yes, for names. `ignore_patterns`
   matches names with `fnmatch`, whatever the entry type, and `copytree` calls it in every directory it visits.
   `mirror` now calls the same object in every directory it mirrors (`docs/`, `docs/reviews/`, and every directory
   under it). Siblings that are linked whole are staged by `copytree` itself, so its own filter applies to them.
   Files, directories, links and FIFOs are all filtered by name before the `is_dir`/files split. The one difference
   between `mirror` and `copytree` that I found is not in the filter. It is in the TEST's `os.walk` (L1). `mirror`
   and `copytree` agree on following links to directories. A symlink loop would recurse forever in both, which is
   the same behavior as before #565.
4. **Fix-induced defects.**
   - No case name or manifest `expect` contains `": got "` (checked over all 7,169 manifest entries).
   - The new fixture block builds its world inside its own `with tempfile.TemporaryDirectory()`. Its only calls that
     can raise are `mkdir`, `write_text` and `os.mkfifo`, and a raise there propagates as a traceback. That is the
     same pattern as the neighbouring #565 blocks, not a new unattributable shape.
   - The new mutation is killed (point 1).
   - The moved #217 r2 anchor resolves. All-manifest anchor resolve: `anchor_problems(muts, read)` → **0 problems over
     7,169 entries**.
   - Prose: L3. The narrowed `unstageable_files` docstring now claims only what is checked, and lists the residue.
5. **Pin and sweep-growth row.** The manifest has 374 entries for `scripts/check-plan-code.py` at HEAD, against 373 at
   `dc5ca1b4`, so the pin of 374 is consistent. `check-selftest-counts --only` rc 0 (514). `check-sweep-growth.py`
   reports growth of 15.3 s against a 16 s allowance from the one row this branch adds: "OK — covered by the allowance".

## rc table

| command | rc | result |
|---|---|---|
| `python3 scripts/check-plan-code.py --self-test` (worktree) | 0 | 514/514 |
| copy, mutant `per_dir: int = 0` | 1 | 512/514; counting case red, `parse_fail_names` returns its `expect` |
| copy + dangling link + FIFO (not `__pycache__`) left out | 1 | 513/514; `unstageable_files` case red, both named |
| copy, hand-mutant: old directory-only `__pycache__` rule | 1 | 513/514; the FILE+FIFO `__pycache__` case red |
| copy + symlinked dir of 3 files under `docs/reviews` | 1 | 513/514; counting case FALSE red, 16 vs 14 (L1) |
| all-manifest anchor resolve (`anchor_problems`) | — | 0 problems / 7,169 entries |
| `python3 scripts/check-selftest-counts.py --only scripts/check-plan-code.py` | 0 | 1 of 99 verified |
| `python3 scripts/check-fixture-variation.py` | 0 | OK |
| `python3 scripts/check-ratchet-contract.py` | 0 | OK |
| `python3 scripts/check-docs.py` | 0 | OK |
| `python3 scripts/check-sweep-growth.py` | 0 | 15.3 s growth, 16 s allowance |
| `python3 scripts/check-decision-scheme.py` | 0 | OK (pre-existing WARNs only) |
| `python3 scripts/check-review-rounds.py` | 0 | 0 silent gaps |

## NOT RUN

- The mutation sweep for `check-plan-code.py` (~3 h; the brief forbids it). Only hand-applied mutants, listed above.
- The suite on Linux/CI. The FIFO fixture (`os.mkfifo`) was exercised on macOS only.
- A symlink loop under `docs/reviews`. I reasoned about it from `mirror` and `copytree` and did not measure it.

VERDICT: CONVERGED
