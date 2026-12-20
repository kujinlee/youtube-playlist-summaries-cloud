Reviewed head: 1b111202df0d4bf4e376eda6d160afc137f424f3

# explain-w2-t9 — round 4 (round cap) — Claude half (adversarial)

Scope: `git diff explain-w2-t8...HEAD`, the whole branch as it will merge. HEAD differs from round 3's head `0fa813123`
only in review documents (`git diff --stat 0fa813123 HEAD`: three files under `docs/reviews/`), so the code reviewed
here is the code round 3 reviewed. Codex sits this round out by alternation.

I read the round 1-3 Claude, Codex and coordinator documents first. The findings already answered there (CX-M1, CX-M2,
CL-M1, CL-L1..L3, CL2-M1, CL2-L1, CL2-L2, CX3-L1) are not reported again.

## What I ran

- `git rev-parse HEAD` gave `1b111202df0d4bf4e376eda6d160afc137f424f3`.
- Self-tests: check-anchors 38/38, gen-goals-page 117/117, check-group-claims 47/47, check-explain-waves 244/244. All
  rc 0.
- `check-explain-waves.py --wave 2 --run` (no `--require`): rc 1, 8 MET and 5 NOT MET. The five NOT MET are the later
  cuts' targets. The exact W-5 command from `ci.yml` (`--require` with the eight ids): **rc 0**.
- Real data, old reading against new:
  - The generator's `ROOTS` keys equal `roots`, in order.
  - `DEPENDS` equals `depends`, in order and as `[str key, list]`.
  - gen-goals-page's old `DEPENDS_ROW` and `ROOTS_KEY` regexes, run over the generator text, give exactly what
    `parse_roots(data)` gives: 6 rows, the same order, int items.
  - `load_groups(DATA)` equals `GROUPS` field by field.
  - `claim_errors` and `duplicate_errors` agree between the two.
  - `check-anchors.py` rc 0, and `check-group-claims.py` reports `OK — 6 group(s)`.
  - No type or order difference changes a verdict.
- **Post-Task-10 simulation (hunt b).** I made two `git archive HEAD` copies (node_modules symlinked in). In the
  `post` copy I appended `del ROOTS, DEPENDS, GROUPS` to the end of `scripts/gen-backlog-page.py`. Then I ran
  `check-plan-code.py --mutate . --only scripts/<reader>.py` for each reader in each copy:

  | Reader | HEAD copy | post-Task-10 copy |
  |---|---|---|
  | check-anchors | OK 17/17/17 | OK 17/17/17 |
  | gen-goals-page | OK 51/51/51 | OK 51/51/51 |
  | check-group-claims | OK 14/14/14 | OK 14/14/14 |

- **Decoy guards (hunt 4), re-run by me.** For each reader I made a `git clone` of the worktree at HEAD, so the full
  history and 1b995b75 are present. I applied only that reader's "old location" mutation from its manifest, then ran
  `--wave 2 --run`:
  - The check-anchors mutant: `NOT MET: w2-g3-still-reads — reader still reads the generator's literal: the planted
    run names the decoy w2-decoy-root`. The other two guards stayed MET.
  - The gen-goals-page mutant: `NOT MET: w2-goals-still-reads — … shows the decoy backlog #987655 · survives`. The
    other two stayed MET.
  - The check-group-claims mutant: `NOT MET: w2-group-claims-still-reads — … names the decoy W2 decoy group`. The
    other two stayed MET.
  - Unmutated, all three are MET with the plant named. G3 names both plants, `w2-stale-root` and
    `w2-stale-dep-root`, so a reader that took `depends` from the literal and `roots` from the file would leave
    G3's guard NOT MET.
- **The W-5 mutations (hunt 5/6), in a clean clone.** I emptied `W2_CUT_F_PRIME`, and separately applied the re-bound
  Task 7 entry (`W2_GUARDS + W2_CUT_F_PRIME)`). Each gave 242/244. The case each one names failed, `behaviour 1's
  wave …`, and so did the W-5 pin case.
- Other checks:
  - `check-plan-code.py --anchors .`: every anchor resolves once (121 manifests, 9643 entries).
  - The manifest lengths equal `expected_mutations.py`: 17, 51, 14 and 166.
  - `check-sweep-growth.py --base explain-w2-t8`: OK, 32 s allowance. Arithmetic: 30 + 0.273 + 0.365 + 0.372 =
    31.010 ≤ 32.
- **Malformed inputs through each reader's `main`/`check` (hunt 2).** A temp file, with `DATA` pointed at it:
  - These each gave rc 2 and a one-line CANNOT RUN naming the file, in all three readers: deep nesting (10^5 `[`),
    non-UTF-8 bytes, `roots: null`, `depends: []`, a top-level list, and `groups: NaN`/absent.
  - No reader gave a traceback.
  - Empty `roots`/`depends` are accepted by check-anchors and gen-goals-page (rc 0). Empty `groups` is refused. That
    matches the old behaviour over an empty literal, and the plan asks only that a MISSING key be refused, so I
    report no finding.
- **CX3-L1's NOT VERIFIED (hunt c).** I closed it by running the lone-surrogate file
  (`roots {"\ud800":{}}`, `depends {"5":[…,"\ud800",…]}`, a group titled `"\ud800"`) through the other two readers:
  - gen-goals-page gives rc 0, with the stray-roots warning printed as `\ud800`. stderr uses backslashreplace, and
    a stray key was only a warning before as well.
  - check-group-claims gives rc 1, with the title printed by `repr`.
  - Neither tracebacks, so the defect is check-anchors' alone. The DECLINED ruling's three reasons hold: it fails
    closed, no producer writes it, and fixing it means new code at the round cap.

## Hunt (a): the round-2 catch-all captures

I traced every case that reaches `run_main`, `_loads`, the `read_data` malformed loop and the two `_shipped`
functions, to see whether a recorded `RAISED …` string could equal a passing `want`:

- **check-anchors.**
  - `g3_named`, `cannot_run`, `key_refused` and `raise_in_main` compare against an int rc, so a string rc fails
    them.
  - `reflects` returns the string itself, which never equals `[]` or a list of lines.
  - In the malformed loop a string never equals `True` or `["depends", "roots"]`.
  - `_shipped` returns a string, which never equals the tuple it is compared with.
  - The one weak spot is `g3_reached`. It ignores rc on purpose, because the one-document tree sits below R6's
    floor. If `main` raised before printing, `g3_reached("alpha")` would give `(True, False)`, which is that
    input's `want`. The same case also runs `g3_reached("w2-x")`, whose `want` `(True, True)` a raise cannot meet.
    A mutant that raised only when no G3 finding exists would get past, but no such mutant exists and none is
    plausible. **No finding.**
- **gen-goals-page.**
  - `_loads` turns `RootsDataUnreadable` and `ValueError` into a class name, and any other exception into a
    `RAISED` string. Both of its cases want tuples.
  - `_key_refusal` wants `(2, True)`, and `_shipped` wants a tuple.
  - `_main_over`, `_refusal` and `_planted_band` have no catch.
  - **No case passes while it records an error.**

## Findings

### L1 — LOW (CAUSED by round 3's coordinator record): the r3 coordinator says Codex re-ran the decoy guards; Codex's own Checked section says it did not

- `docs/reviews/coordinator/explain-w2-t9-r3-coordinator.md`, the paragraph under "Codex's LOOSENING-CHECK lines",
  says: "When a reader is mutated back to the literal, the guard goes NOT MET and names the decoy. **Codex re-ran it
  this round, and it holds.**"
- `docs/reviews/codex/explain-w2-t9-r3-codex.md`, the last bullet of `## Checked`, says: "**I did not independently
  rerun the three decoy mutants** or a shipping-sets self-load mutation in this round."
- **The scenario.** The loosening table's thirteen "not a loosening" rulings rest on that sentence. A reader of
  round 3 alone would believe the evidence was fresh, when the last run of it was round 1's.
- **The substance holds.** I re-ran all three decoy mutants this round (see What I ran), and each guard goes NOT MET
  naming its decoy. So this is a record error and nothing more.
- **Fix:** a one-line correction in the next coordinator document, saying that round 4 (Claude) re-ran the decoys,
  not round 3 (Codex). Do not edit the round-3 document, as round 2's R3 did for the earlier record error.

### L2 — LOW (not caused by round 2 or 3; from the reader migration, 6a35e6d4d): all three readers let a repeated JSON key shadow the first one, which Task 8's loader refuses

- **Where:** `scripts/check-anchors.py` `read_data`, `scripts/gen-goals-page.py` `load_roots_data`, and
  `scripts/check-group-claims.py` `load_groups`. Each calls `json.load` with no `object_pairs_hook`, so the last
  occurrence of a key wins without any message.
- **Measured.** I wrote two files:
  - `{"roots": {"w2-stale": {}}, "depends": {}, "roots": {"stable-blob-addressing": {}}, …}`
  - a `depends` with `"19"` twice, the first entry onto `w2-stale`
- Both gave `check-anchors.py` **rc 0**, so G3 passed with a stale slug sitting in the file. gen-goals-page also
  gave rc 0.
- **The scenario.** A hand edit leaves a stale duplicate of a key. G3, the one gate on vocabulary drift, does not
  see the first copy. Meanwhile `load_page_data`, Task 8's r1 fold, refuses repeated keys, so the two readings of
  one file disagree.
- **Why only LOW.** The shipped file is still checked today. gen-backlog-page's Task 8 behaviour-1 case reads `DATA`
  through `load_page_data`, which refuses the duplicate, so the generator's suite goes red. After Task 10 the
  generator's `main` loads `DATA` once and refuses too. Nothing ships with the duplicate in place. The readers simply
  do not refuse it themselves.
- **Fix (if wanted):** an `object_pairs_hook` that raises the reader's own refusal on a repeated key. The plan forbids
  calling `load_page_data`, so the hook would be restated in each reader, or in one shared helper that is not the
  generator.

## Hunt items with no finding

1. **Same verdict on real data.** It holds, measured above: the keys and order of `roots` and `depends`, int items in
   `parse_roots`, and int members in groups.
2. **Refusal paths.**
   - Every missing-key, wrong-type, non-JSON and directory-at-path case I probed gives rc 2 with one line. A
     directory reads as "is missing" or "not found", because `is_file()` is false.
   - The only traceback is CX3-L1, which is declined, and its scope is now verified as check-anchors only.
   - `groups: []` is refused. Empty `roots`/`depends` are accepted, which is the old behaviour and outside what the
     plan requires.
3. **Behaviour 9.**
   - check-anchors refuses any mention of `gen-backlog-page` outside the suite.
   - gen-goals-page's five tests and check-group-claims' three tests are all False on the real bodies.
   - The kept uses are exactly the table's: `publish_rows` through `_gbp_rows`, `_index_words` through `_gbp_idx`,
     and check-group-claims' `_gen_rows().parse`, which round 1 recorded as the third kept use.
   - No other script calls the old signatures. A grep for `roots_text`, `parse_roots`, `load_groups`,
     `_depends_roots`, `ROOTS_KEY`, `DEPENDS_ROW` and `DEPENDS_ROOT` outside the three readers and the manifests
     finds nothing.
4. **The data guards are MET for the right reason.** See the decoy runs above. `w2-goals-refuses-missing` is MET
   with two inputs, each giving rc 2 `CANNOT RUN — …/docs/backlog-page.json lacks <key>`.
5. **W-5.**
   - It tightens: a target that is MET but not required would make CI's run rc 1. The `ci.yml` command and the `W5`
     constant are pinned to each other by the pin case.
   - The `sys.argv[:1]` change only removes a string literal. `main` would otherwise recurse into `self_test`, as
     round 1 found. It does not hide a load from check-shipping-sets' reader, because no load was there.
6. **Mutations.** All are killed and attributed, in both the HEAD and post-Task-10 copies. The anchors resolve. The
   counts are consistent. The sweep-growth arithmetic is correct.

**Task 10.** Nothing here blocks the literals leaving. The post-Task-10 copy keeps all three suites killing and
attributing. The coordinator's Task 10 amendment names the three "old location" entries, which must go when the
literals go.

**Thrashing check.** Round 4 has one finding caused by the previous round (L1, a record error in round 3's own
document, not in a fix). Round 3 had none. That is not two consecutive fix-caused rounds in `wave2-data-readers`.

VERDICT: CONVERGED
