Reviewed head: 62c9708d11b3e477fc4c9f821a28dae928dea715

# explain-w2-t9 — round 2 — Claude half (adversarial)

Scope: `git diff explain-w2-t8...HEAD`, focus on the round-1 fold `62c9708d1` (rulings R1-R5). Codex sits out this round
(alternation).

## What I ran

| Check | Result |
|---|---|
| `check-anchors.py --self-test` | 37/37, rc 0 |
| `check-group-claims.py --self-test` | 46/46, rc 0 |
| `gen-goals-page.py --self-test` | 115/115, rc 0 |
| `check-explain-waves.py --self-test` | 244/244, rc 0 |
| `check-explain-waves.py --wave 2 --run` | 8 met, 5 not met, rc 1 (no `--require`: the ratchet on MET targets outside it, as expected). The three data guards and `w2-goals-refuses-missing` MET |
| Real-data verdicts, HEAD against `explain-w2-t8` (`git archive` copies) | check-anchors output identical (rc 0); check-group-claims identical (rc 0, 6 groups); gen-goals-page's `backlog #N` band entries identical (7 = 7) |
| `check-plan-code.py --mutate . --only <reader>` in a scratch copy | check-anchors 16/16 killed, 16 attributed; check-group-claims 14/14, 14; gen-goals-page 49/49, 49. `--anchors .`: every anchor resolves |
| The three R5 mutants applied together in the copy, then `--wave 2 --run --only` the three data guards | all three NOT MET, each naming its DECOY (`w2-decoy-root`, `backlog #987655`, `W2 decoy group`) |
| `check-sweep-growth.py --base explain-w2-t8` / `--base origin/master` | OK 30.6 s vs 31; OK 341.5 s vs 343 |
| 23 malformed-data probes through each reader's `main` (missing, a directory, not JSON, a top-level list or string, each key missing alone, roots a list, groups a dict, groups empty, depends of arity 2 or a string, 7-digit and 999999 keys, a wrong-type title, members `[NaN]`, `[10**400]`, `[0, -1]`, duplicate keys) | no traceback anywhere; every missing or wrong-typed key the reader owns is rc 2; a key the reader does not own is ignored (rc 0) |

## Findings

### M1 — MEDIUM (CAUSED by the round-1 fold, R5): two of the retargeted "old location" mutations will turn the mutation sweep red when Task 10 deletes the literals, and Task 10's anchor listing will not name them

- `scripts/mutations/check-anchors.json:81` and `scripts/mutations/gen-goals-page.json:542`: R5 rewrote each mutant to
  read `_m.ROOTS` / `_m.DEPENDS` from the generator. Task 10 behaviour 6 deletes `ROOTS =` and `DEPENDS =`. After that,
  each mutant raises `AttributeError` inside `read_data` / `load_roots_data`.
- The cases they name do not catch that raise. check-anchors `reflects` (`scripts/check-anchors.py:614`) calls
  `run_main` bare. gen-goals-page `_loads` (`scripts/gen-goals-page.py:1651`, catch at `:1658`) catches only
  `RootsDataUnreadable` and `ValueError`. So the whole suite dies with a traceback before the named case prints
  `[FAIL]`.
- **Measured.** In a scratch copy, I simulated the post-Task-10 state by rewriting the check-anchors entry's
  `_m.ROOTS` to `_m.ROOTS_GONE`, then ran `check-plan-code.py --mutate . --only scripts/check-anchors.py`. The result:
  `FAILED — … 16 killed, 15 attributed …`, with `expect "r1 CL-L3: G3 judges the roots …" matched 0 red case(s) — it
  was caught by something else: ['the suite ended early: a raise outside any cas…`. Running the gen-goals-page mutant
  the same way gave a traceback (`AttributeError: module '_m' has no attribute 'ROOTS_GONE'`) and no `[FAIL]` line.
  The check-group-claims entry is not affected: `_reflects_file` goes through `_audit`, which turns the raise into
  `got "RAISED AttributeError…"`, and its case still goes red. The literal is `_gen_rows().GROUPS`, but Task 10
  deletes `GROUPS =` too.
- **Why Task 10 will not see it coming.** Task 10's step re-anchors "every mutation whose anchor sat in the moved
  range (`check-plan-code.py --anchors` lists them)". These two anchors are in the readers and still resolve, so
  nothing lists them. Task 10's diff touches `gen-backlog-page.py` and not these two readers, so a PR sweep that runs
  only the manifests the diff selects probably skips them (UNVERIFIED which manifests the selector picks). That leaves
  the nightly full sweep to find it, up to about 38 h later, as a `sweep-red` issue spread across that night's merges.
- Before the fold, the Task 9 mutants moved the `DATA` path. Pointing a reader at the generator file gives a clean
  "not readable JSON" refusal, which outlives Task 10. So the forward hazard is new in this fold. The brief's
  constraint "nothing here may block the literals leaving next" is not met in substance.
- **Fix, either way round:**
  - (a) Make each named case turn a raise into its `got`, as `key_refused` / `_key_refusal` / `_audit` already do.
    The kill then stays attributed after Task 10, but the mutant becomes a crash-mutant that models nothing once the
    literal is gone.
  - (b) Better: write a Task 10 amendment that names these three mutation entries, to be deleted or re-pointed
    when the literals leave. (a) is cheap and should be done regardless.

### L1 — LOW (not caused by the fold; R4 widened the scan around it): gen-goals-page's behaviour-9 scan misses the plainest read, `gbp.ROOTS` / `gbp.DEPENDS`, through the module it already loads

- `scripts/gen-goals-page.py:1676-1683`. The scan checks `ROOTS_KEY`, `DEPENDS_ROW`, `gen.read_text()`, and R4's
  getattr/vars/`__dict__` forms. `main` already holds the generator as `gbp` (for `publish_rows`), so a regression
  `roots = gbp.ROOTS` is the most likely shape.
- **Measured** by planting lines into the scan's body:

| Planted line | Scan result |
|---|---|
| `x = gbp.ROOTS` | `(False, False, False, False)` |
| `x = gbp.DEPENDS` | `(False, False, False, False)` |
| `x = gen.read_text(encoding='utf-8')` | `(False, False, False, False)`: the text-read test is an exact substring |
| `getattr(gbp, 'DE' 'PENDS')` or `k='ROOTS'; getattr(gbp, k)` | `(False, False, False, False)` |

- check-group-claims has the `\.\s*GROUPS\b` attribute test, which catches `_gen_rows().GROUPS`. gen-goals-page has
  no `\.\s*(ROOTS|DEPENDS)\b` equivalent.
- **Why only LOW.** The behaviour-level guard `w2-goals-still-reads` does catch such a read: I measured the decoy
  being named when the reader reads the literal. And after Task 10 the attribute no longer exists. The gap is that
  the behaviour-9 case claims more than it checks.
- **Fix:** add `re.search(r"\.\s*(?:ROOTS|DEPENDS)\b", body)` to gen-goals-page's `_reads_generator`.

### L2 — LOW (CAUSED by the fold's record): R4 says "in all three readers", but check-anchors' behaviour-9 scan was not changed

- The claim is in `docs/reviews/coordinator/explain-w2-t9-r1-coordinator.md:34` and in the commit message ("behaviour
  9 in all three readers also catches getattr/vars/__dict__").
- check-anchors' scan (`scripts/check-anchors.py:632`) is still `("gen-backlog-page" in _body, "ROOTS_KEY" …,
  "DEPENDS_ROOT" …)`. The code is not weaker for it: G3 must name the generator's path to load it at all, so the
  `gen-backlog-page` substring test is stricter than any getattr pattern. The record is what is wrong.
- **Fix:** correct the sentence to "two readers; check-anchors' scan already refuses any mention of the generator".

## Rulings R1-R5: do they hold?

- **R1 holds.** I probed every wrong type through `main`: members `null`, `21`, `"21 22"`, `[21,"22"]`, `[21,true]`,
  `[NaN]`, a title `5`, a falsifier `7`, a framing `["x"]`. Each gave rc 2 with ONE `CANNOT RUN` line naming the file,
  the group and the field, and no traceback. `[10**400, 2]` and `[0, -1]` are ints, so they reach the rules and give
  rc 1 findings, not a crash (row numbers outside 1-999999 are accepted as ints and simply never match an open row).
  This is acceptable. A group missing `members` still gives the documented rc 1 shape finding.
- **R2 holds.** Both readers use ASCII `fullmatch` with `[1-9][0-9]{0,5}`, the same pattern as
  `gen-backlog-page.py:676`. No valid key is refused: the real file is rc 0 through both readers, and `999999` is
  accepted. `1234567` is refused with rc 2 by both, consistent with the generator. A depends ROOT of `²`/`٣` is now
  judged as a slug (measured counts `[0, 1, 1]`).
- **R3 holds.**
  - 30 + (0.140 + 0.092 + 0.041) = 30.273.
  - The fold's four new mutations add 0.041 + 0.140 + 2 × 0.092 = 0.365, for 30.638 in all, which is under 31.
  - The prices match `scripts/sweep-costs.json` targets. Both bases are OK.
  - Suite wall time rose slightly (check-anchors from 0.15 s to 0.20 s, gen-goals-page from 0.40 s to 0.59 s, local),
    which is negligible against the priced 0.09-0.14 s per mutant times its seeds.
- **R4 holds for the forms it lists, with no false positive.** The base scan is all-False on the kept uses
  (`publish_rows`, `_index_words`, `_gen_rows().parse`). See L1 for the direct-attribute miss and L2 for the record.
- **R5 holds today.** Each retargeted mutant is killed and attributed by its new case over a temp file that differs
  from the literal (measured). See M1 for what happens after Task 10.

## Hunt items with no finding

1. **Real data is judged the same as before.** Outputs are identical for G3 and group claims, and the band entries
   are identical for goals. `json.load` gives str keys for depends and lists, not tuples. `parse_roots` still
   returns `int` items. No order dependence changed a verdict.
2. **Malformed data never gives a vacuous pass on the reader's own key.** An empty `groups` is refused. Empty
   `roots`/`depends` give rc 0, which is legitimate: a project with no dependencies, and Task 10 behaviour 3. A
   directory at the path is reported as "missing". That wording is accurate enough, and it is rc 2.
3. **Behaviour 9.** No read of ROOTS, DEPENDS or GROUPS from the generator exists in any of the three readers today.
   The kept uses are `publish_rows`, `_index_words` and the third, `_gen_rows().parse`, which the coordinator doc
   documents.
4. **The data guards are MET for the right reason.** With the reader-reads-literal mutants applied, all three guards
   go NOT MET on the decoy. `w2-goals-refuses-missing` reports "each key missing alone is refused" for two inputs,
   per R15.
5. **W-5 gains `w2-goals-refuses-missing`.** This is correct per the ratchet: rc 1 on a MET target outside
   `--require` was observed. It loosens nothing. The new mutation and the re-bound one are killed by the behaviour-1
   wave case, which pins the eight-entry list (by inspection). `sys.argv[:1]` in check-anchors' `run_main` only stops
   `main` from re-entering the self-test, and it removes a literal filename that was not a load. It hides no real
   self-load.
6. **The coordinator's loosening ruling is sound.** The guards that carry each moved refusal are MET, and they go NOT
   MET under the mutants (measured above).

VERDICT: NOT CONVERGED
