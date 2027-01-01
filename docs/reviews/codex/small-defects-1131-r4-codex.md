<!-- codex-review: model=gpt-6.1-terra effort=high -->

### CX4-1 — Major: a hard-linked preview is refused

**Place:** `scripts/goal-tree.py`, `_same_page` and the registered-runner guard.  
**Claim:** C.

On a scratch project with a registered runner, I made `pages-b/preview.html` a hard link to the served page and ran `--snapshot --page --out` against the preview. The build writes through a temporary file and renames it over the preview, so the served directory entry remains unchanged.

The scratch `_c1_main` trial produced:

```text
old rc 0 ... served unchanged True preview changed True
new rc 2 ... served unchanged True preview changed False
```

The new `samefile` comparison treats the hard links as the same destination even though the write replaces only the preview’s directory entry.

**Smallest fix:** Compare the resolved destination directory entry for the write, while retaining filesystem identity handling for case-insensitive spellings and symlinks. Add a hard-link preview case.

### CX4-2 — Major: a disappearing path raises past the command

**Place:** `scripts/goal-tree.py`, `_same_folder` and its callers.  
**Claim:** D.

In a scratch Git project, I invoked `main(["--page"], root=root)` with `os.path.samefile` patched to raise `FileNotFoundError("vanished")`, representing a file disappearing after the existence checks:

```text
CANNOT RUN — .claude/goal-tree-log.jsonl holds no complete snapshot, so no page was rendered.
old main rc 2
new main raised FileNotFoundError vanished
```

The new comparison can raise `OSError`; the guard catches `ValueError`, and `main` catches only `PageRefused`.

**Smallest fix:** Handle filesystem errors from the identity comparison at both call sites and return a clear refusal without writing.

### CX4-3 — Minor: a flagged compaction parser check is looser than master

**Place:** `scripts/compaction-state.py`, `merges_since`.  
**Claim:** F; flagged IDs `b104a1ab0c82`, `b49c0478aa76`, and `ecb79877c548`.

I ran `merges_since` from scratch copies of master and HEAD with a non-whitespace prefix after 1,000 spaces, followed by a NUL and a record:

```text
master ValueError
head (1, 1, 'subject', 'id')
LOG_CUT 1000
```

I also tried a timestamp consisting of 1,000 digits followed by `x`:

```text
master ValueError
head accepted, records: 1
```

HEAD checks only the first 1,000 characters before the first NUL and truncates each record before parsing it. Master rejected both malformed inputs.

**Smallest fix:** Validate the complete prefix and timestamp while keeping subject handling bounded.

### CX4-4 — Minor: a flagged session status failure can be hidden

**Place:** `scripts/session-state.py`, `collect`.  
**Claim:** F; flagged ID `16ecf4461e7a`.

In a scratch project with no workflow directory, I injected a failing `gh issue list` response. The scratch `collect` trial produced:

```text
master issue called True CANNOT READ True sweep red line True
head issue called False CANNOT READ False sweep red line False
```

HEAD suppresses the sweep query and its failure status when neither checkout shows the marker. This is a change from the flagged master failure path, including for a checkout whose workflows are absent.

**Smallest fix:** Preserve an explicit unread or unknown status when absence of the local workflow does not establish that the remote sweep status is irrelevant.

## Held

- **A:** The new spelling case passed on this macOS host. Its two new mutations failed that named case.
- **B:** I found no demonstrated path that overwrites a page previously protected by the registered-runner check.
- **C:** In a scratch trial, an ordinary preview built and a `..` spelling of the served path was refused. The two re-bound mutations changed those respective results.
- **D:** The injected disappearance produced CX4-2.
- **E:** The new case and both new mutations were exercised on macOS. The two re-bound mutations were exercised against their corresponding behaviors.
- **F:** The four flagged paths identified above were compared with master.

## Not checked

- **A:** I did not exhaust all combinations of inaccessible folders, links, missing paths, and case behavior.
- **B:** I did not establish the universal no-loosening claim for both guards.
- **C:** I did not complete trials of every page-root and runner configuration.
- **D:** I did not complete separate trials for every listed error, including odd-byte names.
- **E:** I did not run the cases on Linux, or establish that the re-bound mutations fail through the exact named self-test cases rather than equivalent scratch trials.
- **F:** I did not verify every flagged ID. Unverified IDs are deliberately left unanswered below; they remain on HOLD.

The scratch directory was deleted. The worktree has no tracked-file changes.

## Loosening answers
LOOSENING-CHECK b104a1ab0c82: finding: malformed non-whitespace before the first NUL can be ignored after the first 1000 characters
LOOSENING-CHECK b49c0478aa76: finding: malformed non-whitespace before the first NUL can be ignored after the first 1000 characters
LOOSENING-CHECK ecb79877c548: finding: a malformed timestamp can be accepted when its invalid suffix falls beyond the record cut
LOOSENING-CHECK 16ecf4461e7a: finding: an unavailable sweep-red query is not made or reported when both local checkouts lack the workflow marker
LOOSENING-CHECK a78785b06da8: not a loosening
VERDICT: NOT CONVERGED
