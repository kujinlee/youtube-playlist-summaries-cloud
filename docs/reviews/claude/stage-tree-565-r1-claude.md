Reviewed head: 70448ad64f2984f5f34f54cd74b717ca481722c7

# stage-tree-565: adversarial review, round 1 (Claude half)

Backlog #565. Range `origin/master..HEAD` (f5bee064..70448ad6, two commits): `scripts/check-plan-code.py`
(`STAGE_SAMPLED`, `sampled_root`, `unstageable_files`, five cases, docstring count 508 -> 513) and the row tick in
`docs/backlog.md`. Every experiment ran on a COPY outside the worktree: the real tree staged by `stage_tree` itself into a
`mktemp -d`, so it is the sweep's own shape. That copy's control run was 513/513, rc 0. Mutants were applied there and
reverted. Nothing in the worktree was edited except this file and its verdict. All timings below were **measured under
load** (the machine was shared with other agents; load averages are given per measurement).

## Findings

### M1 (Medium): the case named "a kept one present" passes when nothing is kept; the `per_dir=0` mutant survives

`scripts/check-plan-code.py:8498-8501`:

```python
case("...and the sample really is the real tree: a left-out file is absent from the stage, a kept one present",
     (any((_dest / r).exists() for r in _left),
      (_dest / STAGE_SAMPLED).is_dir() and any((_dest / STAGE_SAMPLED).iterdir())),
     (False, True))
```

`any((_dest / "docs/reviews").iterdir())` is satisfied by the SUBDIRECTORIES that `sampled_root` always keeps
(`claude/`, `codex/`, `verdicts/` and the rest; 7 directories on the real tree), not by any kept file. **Measured:** with
`sampled_root`'s default changed to `per_dir: int = 0` at `:1017`, so that not one `docs/reviews` file reaches the stage,
the full suite on the copy ran **513/513, rc 0**. That case was written to catch exactly this mutant and it does not. The
fixture case at `:8524` passes `per_dir=1` explicitly, so the default value is not tested anywhere. Since
`unstageable_files` still checks every left-out file, the coverage lost is small. It is still a case whose name claims
something it does not check. Fix: assert on a FILE, e.g. `sum(1 for p in (_dest / STAGE_SAMPLED).rglob("*") if p.is_file()
and not p.is_symlink())` equals the number of kept files (14 on today's tree, and derivable as the files `sampled_root`
linked under `sampled`). That also pins the docstring's "the REAL bytes" claim (see L2).

### L1 (Low): the row tick says its own falsifier was "Not measured", but it can be measured; I measured it, and it passes

`docs/backlog.md` row 565 (the ✅ text): "Not measured: whether it is still the suite's largest case." The row's
**Falsifier** is "the case is still the suite's largest single cost". So the ✅ was written without the one observation
the row says would make it fail. I measured it with an instrumented `case()` (logging the time between successive
`case` calls above 0.4 s) on the staged copy, alternating master and head (load 7-8):

| run | wall | largest gap | "a complete stage reports no problems" |
|---|---|---|---|
| master | 37.2 s / 36.5 s | 5.59 s (`r1 X1 on the real tree: gen-work-lines.py…`) | **3.80 s** (2nd largest) |
| head | 35.0 s / 32.1 s | 5.29 s (same case) | **0.92 s** (not in the top 3) |

So the falsifier is NOT met, and the tick holds. The row text should say that (with the figures), not "Not measured".
⚠ Per the shared-object guard, `docs/backlog.md` is the coordinator's to edit at landing, so this goes to the landing
note, not to a fold on this branch.

### L2 (Low): the docstring's "the REAL bytes" claim is true, but no case asserts it

`sampled_root`'s docstring (`:1021-1022`) relies on `copytree`'s default `symlinks=False`. **Measured:** on the real tree
all 14 kept `docs/reviews` files land in the stage as regular files (0 symlinks), so the claim holds today. But
nothing asserts it. If `stage_tree` ever passed `symlinks=True`, the sampled stage would hold absolute links back into
the repository and every case would stay green (`exists()` follows links). The old whole-tree case had no symlinks to
follow, so it did not cover this either: it is not a regression. The M1 fix (count regular, non-link files) closes it.

### L3 (Low): two shapes the old case covered that the new pair does not, besides the destination-side one the builder names

The brief asks whether the builder's residue is the only one. It is not. `sampled_root` builds **fresh** directories for
`docs/` and for every directory under `docs/reviews/` (`mirror`, `:1035`), so `copytree`'s per-directory
`copystat(src, dst)` now runs on those fresh directories and no longer on the real ones. A real `docs/` or
`docs/reviews/*` directory whose mode, flags or timestamps make `copystat` or the later cleanup fail would turn the OLD
case red and leave the NEW pair green. Example input: `chflags uchg docs/reviews/claude` (macOS immutable flag), which
`copystat` copies onto the destination so that the TemporaryDirectory cleanup cannot remove it. This is reachable only on
purpose (no tool in this repository sets directory flags). The sweep's own whole-tree `stage_tree` (`:2570`, run on every
`--mutate`) still stages the real directories. Note also that a PR run that selects no manifest stages nothing, so on such
a run the residue goes unchecked. Suggest one clause in the docstring at `:8485-8488`: "…a destination-side failure, or a
directory-metadata failure on `docs`/`docs/reviews`…".

## The refutation questions, answered

1. **`stage_tree`'s per-file rules.** Quoted from `:973-1008`: `if not src.exists()` (per `HARNESS_TREE` entry),
   `dst.parent.mkdir(...)`, `if src.is_file(): shutil.copy2(src, dst)`, else
   `shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__"))`. Nothing else under `docs/` is checked by
   name, size, count or order, so the builder's reading is TRUE. `sampled_root` reproduces the one name rule (it never
   mirrors `__pycache__` inside the sample) and, for every other entry, links the whole entry, which `stage_tree` follows
   (`exists()`/`is_file()` follow links; `copytree(symlinks=False)` follows a top-level link because `os.scandir` does).
   The staged copies are regular files with real bytes (L2). The residue: L3 plus the destination side.
2. **An input the old case catches and the new pair does not:** L3's directory flag. A dangling link, a FIFO or an
   unreadable file is caught in either position: as a left-out file by `unstageable_files` (measured below) and as a kept
   file by `stage_tree` itself (measured: `000-dangling.md` gave a `shutil.Error` traceback and rc 1).
3. **Do the new cases fail when their claim is false?** On the copy:
   - A dangling link plus a FIFO in a left-out position (`docs/reviews/claude/zz-*`): rc 1, 512/513, the "#565 left out …
     `copytree` could copy" case red, naming both files.
   - A dangling link in a kept position (`000-dangling.md`): rc 1 (a traceback from `stage_tree`).
   - `sampled_root` changed so that it no longer descends into subdirectories of the sampled directory: rc 1, the fixture
     case red (`docs/reviews/sub/5.md` missing from the left-out list).
   - `per_dir` default changed to 0: **survived** (M1).
4. **Can an empty stage pass?** The "no problems" assertion alone can (`stage_tree` returns problems only for a missing
   entry), but `len(_left) > 0` and "every entry arrives" constrain it. The empty-of-FILES sample is the M1 survivor.
5. **Timing** (all under load). Direct, 3 runs at load ~5: whole `stage_tree` 2.65-3.36 s wall; sampled
   (build 0.02 s + stage 0.69-0.86 s + `unstageable_files` 0.32-0.38 s) 1.03-1.24 s. That is about 1.5-2.1 s saved per
   suite run. The ~4,690-file traversal costs 0.32-0.38 s, against roughly 2 s to copy the same files, so it is about 5×
   cheaper. The docstring says "~0.2 s" for that traversal; I measured 0.3-0.4 s at load 5, which is within noise for a
   comment. At load 44-55 the same traversal took 0.7-3.6 s. Suite: master 37.2/36.5 s against head 35.0/32.1 s
   (load 7-8). The worktree suite alone measured 30.4 s and 30.2 s. The builder's 30.0 -> 28.6 s is plausible but noisy
   at this load.
6. **Clean-up.** The self-test run with `TMPDIR` set to an empty dir left **0 entries** behind. All three new blocks use
   `with tempfile.TemporaryDirectory()`, so they also clean up when a case raises (the `000-dangling` run's traceback
   unwound through it). The `$TMPDIR/fixture-tmp-*` dirs present on this machine (57) are not from this suite.

## Process notes (not findings)

- `docs/backlog.md` was edited on this branch, against the shared-object guard for this batch ("no row ticks"). It is
  already committed (70448ad6), so per the guard it stays, and the coordinator should list it in the landing note.
- **The machine's disk was at 100% (198 MiB free) during this review.** One mutant run failed with `ENOSPC` inside an
  unrelated seed-tree case. I discarded that run and repeated it in place. Any red seen on this machine around
  00:40 should be treated as contaminated.

## rc table

| command | rc | result |
|---|---|---|
| `python3 scripts/check-plan-code.py --self-test` (worktree, 2 runs) | 0 | 513/513 |
| same, on the staged copy (control) | 0 | 513/513 |
| copy + dangling link + FIFO left out | 1 | 512/513, the #565 case red |
| copy + dangling link kept | 1 | `shutil.Error` traceback |
| copy, mutant: no descent into sampled subdirs | 1 | 512/513, fixture case red |
| copy, mutant: `per_dir` default 0 | **0** | 513/513, **survived** (M1) |
| `python3 scripts/check-selftest-counts.py --only scripts/check-plan-code.py` | 0 | 1 of 99 verified |
| `python3 scripts/check-fixture-variation.py` | 0 | OK |
| `python3 scripts/check-ratchet-contract.py` | 0 | OK |
| `python3 scripts/check-docs.py` | 0 | OK |
| `python3 scripts/gen-backlog-page.py --self-test` (backlog.md was edited) | 0 | 253/253 |

## NOT RUN

- The mutation sweep for `check-plan-code.py` (~3 h; the brief forbids it). Only hand-applied mutants, listed above.
- The suite on Linux/CI: `os.mkfifo`, `chmod 0` and the root clause were exercised on macOS only.
- L3's directory-flag input was not built, because `uchg` on a temp dir would need a `chflags` cleanup. It is reasoned
  from `copytree`'s `copystat` call, not measured.

VERDICT: NOT CONVERGED
