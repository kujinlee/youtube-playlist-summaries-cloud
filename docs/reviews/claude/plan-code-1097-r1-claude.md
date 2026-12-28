Reviewed head: 107108e49067b7dc2836d90793c1c50e592ed586

# plan-code-1097, round 1, Claude half

## Findings

### CL-1 — MAJOR — `scripts/check-plan-code.py`, `load_manifests`: a manifest that cannot be decoded is still a traceback
- **Claim (C, and row 1098's closing text):** a malformed manifest is refused by name, never a traceback, in every mode.
- **True instead:** the read catches only `json.JSONDecodeError`. Three shapes escape it. Run on a one-entry fixture tree:
  - bytes that are not UTF-8 (one latin-1 `0xe9`): `UnicodeDecodeError` out of `load_manifests`, the shard plan and `mutate_delivered`. `--anchors` does answer `CANNOT RUN`, rc 2, but names only the folder, not the manifest.
  - an integer of more than 4300 digits: `ValueError` out of all of them, `--anchors` included.
  - very deep nesting (200000 `[`): `RecursionError` out of all of them.
- The gap is older than this change (the same three tracebacks occur on origin/master), but the change claims to close it. No failure becomes a pass: the run stops.
- **Fix:** catch `(ValueError, RecursionError)` around the read and parse (`ValueError` covers the decode error, the JSON error and the integer limit), and report by manifest name. One case for the bytes shape, one for the integer.

### CL-2 — MAJOR — `scripts/check-plan-code.py`, `entry_shape_problem`: a malformed `expect` passes `--anchors` and the shard plan, and one shape is a traceback in `--mutate`
- **Claim (C):** the shape of an entry is checked in every mode, other fields included.
- **True instead:** the docstring leaves `expect` "only at its run". Measured:
  - `"expect": 3`: `load_manifests` gives no problem, `--anchors` rc 0, plan rc 0, then `mutate_delivered` dies with `TypeError: 'int' object is not iterable` in `run_mutations`, after the control run has been paid for.
  - `[]`, `[3]`, `[["a"]]`, an object, `""`: `--anchors` and the plan pass them. `--mutate` refuses them cleanly.
- Also older than this change. All 11001 real entries have a text or a list of texts, so nothing breaks today.
- **Fix:** in `entry_shape_problem`, accept `expect` only when absent, null, non-empty text, or a non-empty list of non-empty texts. All real manifests would still load.

### CL-3 — MAJOR — `scripts/batch-ci.py`, `failures`: a printed failure line that quotes a harness report line is read as a second failure
- **Claim (F):** programs reading this output still read it correctly when a printed failure line looks like one of their own lines.
- **True instead:** `failures` searches the whole red log for `control run of <file> did not`, `CANNOT RUN — <file> is no longer green AFTER`, `mutation '<name>'` and `— <name>: `, anywhere in a line. The new `> ` prefix does not stop a substring search. A red control of `scripts/check-plan-code.py` whose failing line was `[FAIL] the report: got "CANNOT RUN — control run of scripts/batch-ci.py did not pass"`, followed by passing lines, was run through the real functions:
  - new output: `failures` names `scripts/check-plan-code.py` and `scripts/batch-ci.py`; `attribute` answers `('eject', [901, 902])`.
  - tail only, as before the change: `failures` names only `scripts/check-plan-code.py`; `attribute` answers `('eject', [901])`.
  - So an innocent pull request is ejected from the batch. The other two forms tried (`mutation '<name>'`, `no longer green AFTER`) also add a false target.
- **How likely today:** constructed input. I found no real line that does it: for all 126 targets, the 9151 named cases printed as `[FAIL]` lines add no false target, and no string literal in the `batch-ci` or `check-plan-code` suites names a real target in these forms. Text built at run time in a `got` value was not covered. The risk existed for text inside the tail; the change widens it from a few hundred characters to 40 lines.
- **Fix:** in `failures`, drop lines whose log text begins with the indent and `> ` before matching, as is already done for `mutation FLAKY — `. Add one case built from the real `failing_cases`.

### CL-4 — MINOR — `scripts/check-plan-code.py`, `FAILURE_LINE`, and row 1090: "names every failing case it printed" is slightly too strong
- Every one of the 126 targets has at least one recognised form in its source. These real forms are not recognised:
  - `[DRIFT] the docstring declares N cases; the suite ran M`: the only failure line when a declared count is wrong (`check-group-claims.py`, `check-main-drivable.py`, `check-fixture-variation.py`, `backlog_status.py`, `backlog_vocab.py`). It is printed last, so the tail still shows it.
  - a suite's own `CANNOT RUN` line, and `RATCHET FAILED: ...`.
  - `gen-goals-page.py` prints `got ... want ...` on the next line, which is left out.
- Wrongly taken: over the green output of the audited suites, only `check-goal-status.py` prints matching lines (2 fixture lines), so a red control there would count 2 lines that are not failures.
- **Fix:** add `\[DRIFT\]` to `FAILURE_LINE`, and say "every failure line in a known form" in row 1090.

### CL-5 — MINOR — `scripts/check-plan-code.py`, the "#1097 on the real tree" settings case: its name claims more files than it checks
- The name says "a settings, inventory or shipped file there". The list has 7 names (6 real files and one invented new one). It has no `shipped-corpus/` text and no `scan-*.json`; declaring one of those as a record would leave this case green. My own selection run shows they are right today.
- **Fix:** add one of each to the list.

## Held
- **A.** Audited every open, folder listing, stat and git argument of the manifested suites, run as the sweep runs them, in a copied tree. 125 of 126 finished. Only `check-canonical-source.py` touches any of the 11 declared files: it opens the 8 `.md` files and sees the 3 spend-log texts in a folder listing. Nine suites touch the folder at all; the other eight touch only components, inventory, shipping, decision-5 or shipped-corpus files, or the folder itself. No git command names a declared file.
- **B.** With the real selection function, `wave-3-acceptance.md` alone selects 1 manifest now and 77 of 126 on origin/master. The 25 documents of 3c9ac043d select 18 now, 77 before. Unknown new files stay wide: a new `.json` 88, a new `.md` or `.txt` 77, the same as before.
- **C, in part.** Every shape row 1098 lists is refused by manifest and entry in load, anchors, plan and mutate. So are a bad `file`, a list as name, a manifest that is null, a number, text or an object, a byte order mark and an empty file. All 126 real manifests (11001 entries) load; `--anchors` rc 0. The exceptions are CL-1 and CL-2.
- **D.** The only callers of `anchor_problems` and `home_escape_problems` are `anchors_main` and `mutate_delivered`, both on `load_manifests` output, plus self-test cases with well-formed entries. The removed lines were unreachable.
- **E.** Both streams are read, the limit of 40 and the left-out line work, and both the control and the re-control use it. Bounds: CL-4.
- **F, in part.** `sweep-costs.py` matches verdict and progress lines at the start of the line, so an indented `> ` line cannot match. The CI join job reads job results and saved records, not printed text. The exception is CL-3.
- **G.** The selection functions are identical to origin/master; `DATA_PATHS` differs by exactly the 11 new keys, and every other marketplace file selects what it did. No exit code changes in the diff except that a malformed manifest is now refused.
- **H.** The unmutated suite passes 769/769. I applied all 35 new mutations by hand to a copy, one at a time: each turned the suite red, with the case it names among the red ones. The manifest has 552 entries, equal to the pin; 35 added and 2 retired is 33, and 33 x 35.0 = 1155 s. Both retired mutations aimed at the removed "not text" lines. The exception is CL-5.
- **I.** Only the status cells of rows 1090, 1097 and 1098 changed. Row 1097 is true. Row 1098 is not true as written until CL-1 and CL-2 are fixed; row 1090 is slightly too strong (CL-4).

### Choices the builder did not report
1. `expect` is left out of the shape check. Wrong: CL-2.
2. One key per file, not a folder rule, so each new record file must be added by hand and is swept widely until then. Good: it fails safe.
3. The 3 spend-log texts keep `check-canonical-source.py` though it only lists them. Good: safe.
4. A refused entry is skipped and the rest still load, so other problems are also printed. Good: every mode still fails.
5. A blank name is refused, and an entry with a bad name is named by its number. Good.
6. Limit 40 lines, width 300, standard output before standard error. Reasonable.
7. The list of recognised failure forms, and the `> ` prefix. See CL-4 and CL-3.
8. The naming is not applied when a control exits 4 (cases not run). Acceptable: that line has its own count, but a suite with both failures and unrun cases will not name the failures.
9. The real-tree cases type out 15 file keys and use "more than 20 selected" as "wide". Acceptable: a new file key makes the case red, not silent.

## Not checked
- **A.** `batch-ci.py` did not finish under the audit within 262 s; its partial log shows no marketplace path. `regen-pages.py` and `check-rm-backup.py` were red in my copied tree, for a cause I did not trace, so their audit is partial. The audit sees Python processes only, on macOS only; `with-db.py` recorded no path at all.
- **E.** Failure forms were read from the suites' source and green output, not by making every suite fail.
- **F.** Failure text built at run time was not searched for a real collision (CL-3).
- **G.** Exit codes were compared by reading the diff and by the fixture runs, not by a full sweep.
- **H.** The 69 mutations already listed as not run were not run here, except where they are among the 35 new ones. The 3 re-bound mutations were only checked by `--anchors`.
- `check-plan-code.py --mutate` was not run, as ordered. The Codex half was not read.

VERDICT: NOT CONVERGED
