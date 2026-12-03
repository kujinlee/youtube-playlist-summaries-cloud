<!-- codex-review: model=gpt-6.1-terra -->

**VERDICT: NOT CONVERGED**

The requested gates pass, and the sampled stage is faster in my measurements. The review found two gaps in the new checks and an unverified backlog closure criterion.

### Findings

1. **Medium — The new pair does not establish that every omitted file can be copied.** [scripts/check-plan-code.py:1067](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/stage-tree-565/scripts/check-plan-code.py:1067), [scripts/check-plan-code.py:8496](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/stage-tree-565/scripts/check-plan-code.py:8496)

   `unstageable_files` reads only the first byte and does not perform the metadata operations in `copy2`. An omitted, very large regular file can pass that check while exhausting destination space during the old full copy. That is reachable in practice. Destination failure is not the only residue: a source I/O error after the first byte, or a source metadata error encountered by `copystat`, can also make the old case fail while the new checks pass. I did not induce those source errors.

   The sweep does stage the whole tree separately, so it can catch a failure when that sweep is run. The self-test pair itself no longer proves the old case’s full-copy claim.

2. **Medium — The preflight can reject a file that `copytree` intentionally ignores.** [scripts/check-plan-code.py:1047](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/stage-tree-565/scripts/check-plan-code.py:1047), [scripts/check-plan-code.py:1053](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/stage-tree-565/scripts/check-plan-code.py:1053)

   The sampler excludes a directory named `__pycache__`, but not a non-directory with that name. In an external fixture containing two lexically earlier regular files and a FIFO named `__pycache__`, the old `stage_tree` succeeded because `ignore_patterns` ignored the FIFO. The new `unstageable_files` reported it as unstageable. This is a false red, although the particular filename and type combination is unusual.

3. **Low — The test does not verify the claimed directory shape or that a kept file exists.** [scripts/check-plan-code.py:8498](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/stage-tree-565/scripts/check-plan-code.py:8498), [scripts/check-plan-code.py:8524](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/stage-tree-565/scripts/check-plan-code.py:8524)

   `any((_dest / STAGE_SAMPLED).iterdir())` can be satisfied by a directory, despite the case saying a kept **file** is present. The fixture asserts omitted filenames but does not assert that empty directories survive. Thus “no problems” plus the current shape assertions can accept a near-empty sample. A mutant that samples zero files did fail the fixture cases, but that does not establish the stronger shape claim.

4. **Low — The backlog row is closed without measuring its stated falsifier.** [docs/backlog.md](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/stage-tree-565/docs/backlog.md)

   Origin/master row 565 says the falsifier is that this remains the suite’s largest single cost. The updated row explicitly says that was not measured. The reduction is real in my probes, but neither those probes nor the submitted evidence establish whether the falsifier is now false.

### Copy behavior and coverage

The complete executable part of `stage_tree` that selects and copies entries is:

```python
problems = []
for rel in HARNESS_TREE:
    src = root / rel
    if not src.exists():
        problems.append(f"CANNOT RUN — {rel} is missing under {root}, so the mutation "
                        f"tree would be incomplete and every verdict below it an "
                        f"artefact. TREAT THIS AS NOT CHECKED")
        continue
    dst = dest / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.is_file():
        shutil.copy2(src, dst)
        continue
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__"))
return problems
```

For `docs/`, there is no additional application-level per-file selection. The called `shutil` routines nevertheless make type and path decisions: `copytree` applies the name filter, follows symlinks by default, recurses into directories and aggregates copy errors; `copy2` copies file data and metadata. There is no application-level size limit, count limit, ordering rule or deduplication. Filesystem capacity and read or metadata errors remain relevant.

I verified that a sampled symlink to a regular file stages as a **regular file containing the real bytes**. That is consistent with `copytree`’s default symlink following. Mirrored sampled directories, however, are newly created directories, so the old copy’s source-directory metadata path is also not reproduced exactly.

In an external fixture, an omitted dangling symlink and FIFO were both reported by `unstageable_files`; the old full stage raised a copy error. A hand-applied zero-file sampling mutant returned rc 1 and failed both sampler fixture cases. Its copied harness also lacked `.claude/hooks`, causing three unrelated failures, so the two named sampler failures are the relevant evidence.

### Timing and cleanup

Three paired runs measured **whole-tree stage: 4.115, 3.214, 3.475 s** and **sample construction + omitted-file checks + sampled stage: 2.126, 1.472, 1.129 s**, respectively. The omitted-file preflight alone took **1.095, 0.481, 0.412 s** for 4,690 paths. These runs support a roughly **2.0–2.3 s** saving in the paired operation; load averages at the start were **12.09, 6.77, 4.62**.

Two full suite runs took **36.01 s** and **63.19 s**, both 513/513; the latter ended under load averages **47.89, 19.34, 9.64**, so they do not independently substantiate the builder’s suite-level timing comparison.

A suite run with an isolated `TMPDIR` left it empty. A separate simulated exception inside a `TemporaryDirectory` also left no directory behind. I did not induce every possible failure mode.

### Return codes

| Check | rc |
|---|---:|
| `check-plan-code.py --self-test` | 0 |
| `check-selftest-counts.py --only scripts/check-plan-code.py` | 0 |
| `check-fixture-variation.py` | 0 |
| `check-ratchet-contract.py` | 0 |
| `check-docs.py` | 0 |
| External zero-file sampling mutant suite | 1 |

**NOT RUN:** the full mutation slice, as requested; a per-case profile to establish the suite’s largest case; and an induced late source-read or metadata failure. No files were changed in the worktree; `git status --short` was clean.

VERDICT: NOT CONVERGED
