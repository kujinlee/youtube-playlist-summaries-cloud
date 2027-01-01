Reviewed head: 11a5011f984bd978dc07987a54e13691ab4ddee8

Claude half of round 1, backlog #1142. Subject: `git diff small-defects-joint...HEAD`. All runs were in private clones
with a scratch HOME and TMPDIR, Python `/usr/local/bin/python3`. "Base" is the script of `small-defects-joint`.

## Findings

### CL1-1 — MINOR — the docstring of `_self_test_whole` and the row say more than the suite checks

- **Place:** `scripts/check-explain-waves.py`, `_self_test_whole`: "a path that is cut at one is a red case on every
  machine"; the row: "so every whole run checks this".
- **True instead:** no case of the suite runs `fetch_under_root` or `fetch_nine`; each name occurs only at its definition
  and in the target list. `fetch_under_root` is the fetch of `w2-page-under-project-root`, the target the row is about.
- **Evidence:** in a clone of this head I changed only the line `at = wrote_path(out)` in `fetch_under_root` back to a
  reader that stops at the first space (`re.search(r"^wrote (\S+)", out, re.M)`). The whole suite, in its folder with
  spaces, gives `518/518 self-test cases passed`. In the run with the base reader and the new folder (claim E), none of the
  eight red cases is about this target either.
- **Bound:** the shared reader itself is guarded (its case and two mutations). Only a cut at these two call sites is not.
- **Smallest fix:** say what is checked ("a path that a case cuts at a space is red on every machine"), or add one case
  that calls `fetch_under_root` with a stand-in for `world_child` in a folder with a space.

### CL1-2 — MINOR — the row's list of what still fails with a space in TMPDIR leaves out one script and two targets

- **Place:** `docs/backlog.md`, row 1142: "Not fixed here, since they are other scripts: … `gen-backlog-page.py` … and
  `explainer-serve.py` …; `w2-suites-fresh` and `server-suite-wave1-only` run those suites, so they are still NOT MET there."
- **True instead:** `scripts/regen-pages.py --self-test` fails there too: it crashes. `w3-suites-fresh` and
  `w3-mutations-grew` are NOT MET there too. The row closes as `done`, so nothing else would record these.
- **Evidence:** `TMPDIR="<scratch>/with space" python3 scripts/regen-pages.py --self-test` ends in
  `ValueError: invalid literal for int() with base 10: 'MISSING'` (`regen-pages.py:2033`); with a plain TMPDIR it is
  `176/176 self-test cases passed`. `--wave 3 --run --require all` with the space: `25 met, 2 not met`:
  `NOT MET: w3-suites-fresh — regen-pages.py: rc 1 — ValueError…; explainer-serve.py: … 575/577; gen-backlog-page.py: …
  344/356`, and `NOT MET: w3-mutations-grew — cut K, brief-compose.py + gen-backlog-page.py: not printed as passed`.
- **Smallest fix:** name the third script and the two targets in the row.

### CL1-3 — MINOR — a wave 3 check that the base passed is NOT MET now, in a folder whose name holds two spaces and a bracket

- **Place:** `wrote_path`, called by `first_page`. The base compared the line with the whole path asked for.
- **Evidence:** TMPDIR `<scratch>/two  (b) x`. Base: `MET: w3-page-under-project-root`. This head: `NOT MET:
  w3-page-under-project-root — the `wrote` line names <scratch>/two, not <scratch>/two  (b) x/…/features.html`. The same
  TMPDIR gives `w2-page-under-project-root` NOT MET before and after.
- **Weight:** the BOUND of the docstring says the cut, and it fails loudly, naming the cut path. Nobody will meet such a
  folder. What neither the docstring nor the row says is that wave 3 was right there before.
- **Smallest fix:** none in the code is needed; one clause in the row.

## Held

- **A.** The reader serves two writers: `gen-backlog-page.py` (`wrote <path>  (N rows, N open)` and `…, Ask tray lifted)`)
  and `gen-features-page.py` (`wrote <path>  (N nodes, …)`). Every form puts two spaces and a bracket after the path. The
  third form, `wrote fragment <path>`, goes with `--fragment-only`, and no reader of a page is given it. Real runs with
  TMPDIR plain, `with space` and `é ü [b]`: `w2-page-under-project-root`, `w3-page-under-project-root` and
  `w3-root-settings` all MET. With synthetic output a right page is also read at a path with two spaces, a single space and
  a bracket, a leading or trailing space, and a tab.
- **B.** 13 folder names x 20 outputs x exit codes 0 and 1, base reader against new reader, through `under_root_rule`. The
  only changes from refused to accepted are a right page, named first, at a path with a space. Still refused: exit code 1
  in every form, a file that is not there, a page elsewhere, elsewhere first and the right page second, an indented line,
  `wrote fragment …`, no line, an empty line, a note alone, a folder. The new reader is stricter in four forms that no
  generator prints: one space before the note, other text after the path, a trailing space, CRLF.
- **C.** Two spaces and a bracket: NOT MET, naming the cut path (CL1-3). The one other limit found is a line break in the
  path; it is refused too, as it was before. A cut path cannot be accepted by mistake: it must be a file inside the page
  root.
- **D.** The folder is the TMPDIR of all four parts. It is removed after a full run, after a part that ends early (the
  case), and after Ctrl-C (my run: nothing left). After SIGTERM it stays, since Python ends without the `finally`; this is
  the same code as the base, and its docstring names only SIGKILL. The two cases that split their child's output now compare
  whole lines, and both were red with the old split.
- **E.** Base reader and base splits with the new folder: `510/518`, and the eight red cases are six acceptance cases, the
  program compiled once, and the new project of wave 4: one cause for six, and two that split their own child's output, as
  the row says. All six mutations, 3 new and 3 bound again, die through the case they name (`selected 6, measured 6, not
  ok 0`).
- **F.** Both targets are MET with and without a space. On the base, `w2-page-under-project-root` is NOT MET with one.
- **G.** True as written: 344 of 356 and 575 of 577, and `gen-backlog-page.py` whole (356) without the space; items 2 and 7
  were the acceptance items affected; the two targets named are NOT MET. `check-plan-code.py --anchors .`: every anchor
  resolves once and every count equals its pin. `check-sweep-growth.py`: growth 81.0 s, allowance 81 s. `check-docs.py`: OK.
  Exceptions: CL1-1, CL1-2.

### Claim H: changed lines near a failure path, by place

wrote_path: not a loosening
fetch_under_root: not a loosening
accept_wave2, the page of items 2, 3 and 7: not a loosening
fetch_nine: not a loosening
first_page: not a loosening
_self_test_whole, the name of the folder: not a loosening
_self_test_w4_world_cases, the lines of the child: not a loosening
left_behind, the name of the folder: not a loosening
the program compiled once, the lines of the child: not a loosening
scripts/mutations/check-explain-waves.json: not a loosening
scripts/mutations/expected_mutations.py: not a loosening
scripts/sweep-growth.jsonl: not a loosening

## Not checked

- **The suite of this head, unchanged and whole:** left to the coordinator.
- **Wave 4's targets with a space in TMPDIR:** stopped after the first two (both MET), for time.
- **D:** a stop by SIGTERM was run on this head only; that the base does the same is read from its code.
- **E:** the other 426 mutations.
- **G:** the two times in the row (132 s and 133 s), and `explainer-serve.py --self-test` without the space.
- `check-test-counts.py` could not run: there is no jest result file in the clone.

VERDICT: CONVERGED
