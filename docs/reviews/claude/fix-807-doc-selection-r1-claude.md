Reviewed head: fa5407aba54910a0c078197a0c05024f54e4379c

# fix-807-doc-selection — round 1, Claude half (adversarial)

Subject: backlog #807. The mutation sweep's rule-7 namer test and import closure now read `_code_text(src)`, which is the
source with its comments and docstrings blanked, instead of the raw text (`scripts/check-plan-code.py:775`, `:868`, `:902`).

Method: every experiment ran on `git archive` copies of head and of `origin/master`, never in the worktree. The copies
are in `/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/scratchpad/review-807-cl/{head,base}`. The edge-case inputs
ran on Python 3.14.4 (local) and Python 3.12.9 (`/usr/local/bin/python3.12`, the CI pin).

## Findings

### R1-CL-M1 — MEDIUM — the "20→3" counts FULL runs, not cost; #807's own falsifier still fires

- **Where:** `scripts/check-plan-code.py:902` (the `named` set), and the threshold at `:619` (`SHARED_FULL_FRACTION = 0.5`).
- **Reproduced:** on the last 20 `origin/master` commits that touched `docs/backlog.md`, with `sample_key` set to the
  commit, base returns FULL 20/20 and head returns FULL 3/20. All 3 remaining FULLs come from
  `docs/marketplace/components.json`, which is named by 111 of 111 targets. So the claim (f) is **reproducible as
  stated**.
- **But the 17 non-FULL selections are still 79–98 of 111 manifests.** Take a diff that touches only `docs/backlog.md`
  (commits `17267682` and `0c68872e`). It selects **79 of 111**. The breakdown:
  - raw namers: 24
  - namers after blanking: 18
  - named after the import closure: **53**, against a threshold of 55.5
  - targets the directory clause selects for quoting `docs`: 67, all read from the raw text
  - union: 79
- **Failing input:** a PR whose only change is a Status cell in `docs/backlog.md`.
- **Observed:** 79 of 111 manifests selected. Backlog #807's falsifier reads *"a PR that changes only a backlog row's
  Status cell still selects every reader"*, so it still essentially fires.
- **Two risks follow.**
  - The FULL cut-off is knife-edge: two more transitive importers of a backlog namer would push this back to FULL
    (53 → 56 > 55.5).
  - The dominant cost is now the directory clause (`_quotes_dir(s, "docs")`, 67 quoters), and this change does not touch
    it.
- **Ask:** do not let this PR close #807 or call it fixed. Record 79/111 beside 20→3, and record the directory clause as
  the next lever. (The commit message does not claim closure, and `docs/backlog.md` is not in the diff, so this concerns
  what gets written next. It does not block the code.)

### R1-CL-L1 — LOW — a bare-`\r` source escapes the guard, or blanks code (toward FEWER)

- **Where:** `scripts/check-plan-code.py:790` (`ch()`) and `:808` (`except IndexError`, commented *"a row `ast` and the
  split disagree on: toward MORE"*).
- **Cause:** `ch()` and the span computation for a docstring run partly outside the `try/except IndexError`. `ast`
  counts a lone `\r` as a line break, but the row split used for the column arithmetic disagrees with it.
- **Failing input 1:** `'def f():\r    """doc"""\r    return "docs/b.md"\n'`
  - Observed: `_code_text` raises an uncaught `IndexError`, so `select_manifests` raises (on both 3.12 and 3.14).
- **Failing input 2:** `'X = 1\rY = 2\ndef f():\n    """a long docstring here."""\n    return "data-807.md"\n'`
  - Observed: the rows are off by one, so the code line `return "data-807.md"` is **blanked**.
  - Observed: `select_manifests(..., ["docs/data-807.md"], ...)` with that source as `scripts/check-q.py`, beside
    `scripts/check-k.py` (`P = DOCS / 'data-807.md'`), returns only check-k. The real namer is **dropped**, which is the
    FEWER direction. The comment's "toward MORE" is false for this input.
- **Why only LOW:** it cannot be reached from the IO entry points. `sweep_sources` and `module_sources` read with
  `read_text(...)`, whose universal newlines turn `\r` and `\r\n` into `\n`. A scan of every `scripts/**/*.py` and
  `.claude/hooks/*.py` file found 0 bare-CR files and 0 files whose layout changes. It is reachable only through the pure
  function, which the self-test drives directly.
- **Fix:** return `src` unchanged when `"\r" in src` (toward MORE), or move the whole span computation inside the `try`.
  Then add the first input as a case.

### R1-CL-L2 — LOW — a genuine dependency that base covered only by prose coincidence is now dropped

- **Where:** `scripts/check-review-recorded.py:666-675` (`_gate_sources`).
- **The dependency:** check-review-recorded's self-test reads every gate script that `scripts/check-schema-gates.sh`
  names. It runs `bound_docs_paths` over them and asserts the derived directories (`:1714-1724`, *"the derivation FINDS
  every directory"*, *"every one of them is exempt"*). So its result depends on what those gate scripts bind. The paths
  are assembled by a regex over **another file's** text, which is shape (a) in the brief: a path assembled from a
  constant defined in another module.
- **Failing input:** a PR that changes only `scripts/check-live-schema.py`.
- **Observed:**
  - base selects `check-review-recorded.py` (37 manifests);
  - head does not (25 manifests).
  - Base's only reason was the docstring at `check-review-recorded.py:372` and `:380`, which names `check-live-schema.py`
    as a prose example.
- **Why only LOW:** base's coverage was accidental. For the gate that actually binds a `docs/` path today,
  `scripts/check-anon-exposure.py:148-149`, neither base nor head selects check-review-recorded; the same holds for
  `verify-exclusion-reasons.py` and `gen-m4-manifest.py`. So the dependency through the runner is unmodelled either way.
  This change removes one coincidental hit, and it introduces no new class.
- **Ask:** file the runner-derived dependency (`check-schema-gates.sh` → gate scripts → check-review-recorded) as a
  rule-7 gap. Do not restore the prose hit.

### Considered, not a finding

- **The start column has no case.** `ch(d.lineno, d.col_offset)` is not pinned by any case. Its mutant can only blank
  less, which is toward MORE, so it is not a safety issue.

## Claims (a)–(f)

| Claim | Result |
|---|---|
| (a) No genuine dependency is dropped | **Refuted narrowly** (R1-CL-L2, a prose coincidence). |
| (b) Blanking never shifts a column or line | **Holds through the IO path.** Breaks only on a bare `\r` through the pure function (R1-CL-L1). |
| (c) A tokenize/ast disagreement falls back to MORE | **Holds for parse failures.** Fails for the bare-CR row disagreement (R1-CL-L1). |
| (d) The import closure still finds every importer | **Holds.** |
| (e) 612/612, case (a) red on base, 7 mutations each killed by its named case | **Holds.** |
| (f) "20→3" is reproducible | **Reproducible**, but it counts FULLs, not cost (R1-CL-M1). |

**(a) — the detail.**
- `__doc__` and argparse: every use is self-referential (argparse `description=`, or a module's case count read from its
  own docstring).
- Cross-file docstring readers: check-selftest-counts, check-explain-wave1, check-ratchet-contract and
  check-publishability read other files' docstrings. They reach those files through code, globs or directory walks,
  which are the raw-text clauses, so they stay selected.
- No `exec`/`eval` of a path that appears only in a comment or docstring was found.
- Differential over every `scripts/*.py` path and every top-level `docs/*` path, base vs head:
  - 87 paths lose at least one target, 1467 (path, target) pairs in total;
  - 154 pairs are direct (the target names the path in its raw text). Every one I read was prose: comments and
    docstrings citing other scripts and docs;
  - 1313 pairs are closure-only, or a FULL on base that head scopes. None of these was traced individually.
  - The one functional dependency found is R1-CL-L2.
  - Lines 6865–6974 of `check-plan-code.py` hold code-string lists, but check-plan-code is the harness and never a reader.

**(b) — inputs tried, all correct on 3.12 and 3.14:** CRLF, a formfeed, a tab plus non-ASCII, nested f-strings, a 3.12
f-string containing `#`, line continuations, a docstring followed by `;` and code on the same line, a parenthesised
docstring, U+2028/VT/FF inside a comment, and a BOM (which falls back to unchanged, toward MORE).

**(c) — parse failures:** `SyntaxError`, `ValueError`, `TokenError` and `IndentationError` return `src` unchanged (the
case at `:9378`; mutation M5 is killed).

**(d)** `_importers(..., code)` still finds every importer. Comment-spelled imports no longer import, which is pinned by
the comment-spells-import case and mutation M2. The re-bound C5 mutation (*"imports are not followed transitively"*) is
killed 1/1.

**(e) — the numbers.**
- Head self-test: **612/612**.
- M1 plus M2 restores the base reads, and under it case (a) is red.
- M1–M7 and the re-bound C5 are each killed by their named expect case: `expected-red=1/1` for all 8, harness-style
  `[FAIL] <expect>` match.

VERDICT: CONVERGED
