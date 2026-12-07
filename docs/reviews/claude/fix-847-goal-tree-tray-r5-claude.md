Reviewed head: c3fde3657db8fe70d4579721220ec4ce235e113c

# PR #715 (backlog #847) review round 5, Claude half: memoised dead_exemptions and the renamed goal-tree expects

Head: c3fde365
Verdict: CONVERGED

Subject: `git diff 050d4d19..c3fde365`. My mandate was to refute claims C1 to C4. None of them was refuted. There are no BLOCKERs, and one Low finding is filed.

## Findings

### R5-L1 (Low): the memo's correctness rests on an invariant that no case pins

- **Where:** `scripts/check-fixture-variation.py:1980-1984` (the local `analyse`), which depends on the single read of `exempt` at `scripts/check-fixture-variation.py:1933`.
- **What is true today:** the memo is correct. In the module-level `analyse` body (lines 1771-1943), `exempt` is read in only one place, `f"{path}:{fn}.{param}" in (EXEMPT if exempt is None else exempt)` at line 1933. That read uses keys only, never values, and nothing passes `exempt` on to a helper. Every key that read can test starts with `f"{path}:"`, so the memo key's filter `kk.startswith(f"{name}:")` keeps a SUPERSET of the relevant keys. Two calls with equal memo keys therefore have equal relevant exemptions. A path containing `:` can only make the key more specific, never wrongly shared.
- **Mutable return value:** a memo hit returns the same findings list each time. The only caller iterates `[0]` and mutates nothing.
- **Duplicate file names:** `src` is part of the key, so two sources with the same name but different contents get separate entries.
- **The risk:** if `analyse` ever starts reading `exempt` another way (its values, another key shape, or passing it to a helper), the memo returns stale results with no warning. No case compares memoised and unmemoised `dead_exemptions` over a population.
- **Proposed fix (file it, do not do it now):**
  - Add one self-test case that runs `dead_exemptions` on a two-file population, once as it is and once with the memo bypassed, and asserts the two outputs are equal.
  - Or add a comment at line 1933 pointing back to the memo, so the two-file dependency can be seen from the read site.

## C1: the memo changes no result

Not refuted. The evidence is the code reading in R5-L1, plus the gates:

- `check-fixture-variation.py` run on the real population: rc 0, "2956 parameter(s) examined across 119 file(s)", no dead exemption reported.
- Self-test: 67/67.
- In unmutated code every memo key misses, as the code comment says: each `k` analyses only `kfile`, with `k` removed. So the memo has no effect in production apart from holding the results in memory.

## C2: anchors still bound once, and mutations killed by their named cases

Not refuted.

- **Anchors:** I resolved every edit anchor in every manifest that targets `check-fixture-variation.py`, `goal-tree.py` or `brief-compose.py`. That is 860 anchors, and all 860 occur exactly once at c3fde365. The five mutations on `dead_exemptions` (anchors on `needed`, `trimmed`, `kfile` and `dead_exemptions(sources)`) all resolve.
- **The "trimmed = dict(EXEMPT)" mutant:** the memo key includes the file's own key `k`, so every `k` in that file maps to the same key. The results equal the unmemoised ones.
- **"Deadness is judged over every file" mutant**, run on a copy: 66/67, red only on `an exemption is judged only against the file it names`. Wall time 76.7 s while a second self-test ran on the same machine, against 57.5 s for the unmutated self-test. That is consistent with the coordinator's 84 s and well under the 600 s ceiling.
- **"Deadness is judged one file at a time" (`all`) mutant**, run on a copy: 66/67, red only on `...and an exemption needed by only ONE file in the population survives`.

## C3: the 10 renamed expects

Not refuted.

- **How I tested:** for each of goal-tree.json entries 646, 647, 649, 650, 651, 653, 654, 655, 656 and 658, I applied the edits to a copy and ran `goal-tree.py --self-test`. I parsed the red cases with the harness's own rule (`parse_fail_names`: strip the line, slice `[7:]`, cut at the last `": got "`), then counted exact matches of the `expect` string.
- **Result:** all 10 went red (rc 1), and each `expect` matched exactly 1 red case. The numbers of red cases per mutation were 5, 1, 3, 1, 3, 2, 1, 6, 1 and 1, so the exact-name rule matters here: substring matching could have credited a different red case.
- **Docstring counts:** goal-tree self-test is 696/696 and brief-compose self-test is 281/281, both matching the updated docstrings.

## C4: nothing else in check-fixture-variation's own rules is violated

Not refuted: the full check and the self-test both pass, as listed below.

## What I ran (all on a `git archive c3fde365` copy under the scratchpad)

| Command | rc | Result |
|---|---|---|
| `check-fixture-variation.py --self-test` | 0 | 67/67, 57.5 s |
| `check-fixture-variation.py` (full population) | 0 | OK, 119 files |
| the "judged over every file" mutant, self-test | 1 | 66/67, named case red, 76.7 s |
| the `all(...)` mutant, self-test | 1 | 66/67, named case red |
| `goal-tree.py --self-test` | 0 | 696/696 |
| `brief-compose.py --self-test` | 0 | 281/281 |
| the 10 goal-tree mutations (my own runner, using the harness's parse rule) | 1 each | exact-name match count 1 for each |
| anchor resolution over the three manifests' files | — | 860/860 bound exactly once |

VERDICT: CONVERGED
