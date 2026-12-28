Reviewed head: 54e7315522629fa41921fdfcd9ba2f0bc198ea1d

# Backlog #1065, round 3, Claude half

Change read: `git diff 83b28716e 54e731552` without `docs/reviews`, and hardest the round 1 fold,
`git diff 8786aa060 2962893ac`. Everything ran in clones outside the repository, with HOME and TMPDIR inside
that folder, on Python 3.14.4 and on 3.12 (the version CI pins). "Old" is 83b28716e, "new" is 54e731552.

## Findings

No Blocking finding. No Major finding. One Minor finding.

### CL3-1 — Minor, from the fold: a replacement that cannot be written as UTF-8 now stops the sweep in the middle

- **Where:** `scripts/check-plan-code.py:1562` (the widened `except` in `home_escapes`), and
  `scripts/check-plan-code.py:4222` (`(d / fname).write_text(src)` in `run_mutations`), where it now crashes.
- **Input:** a manifest of four entries, three valid and one whose replacement text holds a lone surrogate and no
  home path: `return '\ud800'` in the JSON. The same with the surrogate in a comment.
- **Seen, new tree:** `--anchors` exits 0 and prints "every mutation anchor resolves exactly once, and no home path
  is hardcoded". `--mutate` then runs its controls, hands all four mutations over, and dies with an uncaught
  `UnicodeEncodeError` in `write_text`, so the results of the valid mutations are lost.
- **Seen, old tree:** `--mutate` crashed too, but in the load step, inside `home_escapes`, with 0 mutations run.
- **Why Minor:** it fails closed. A traceback exits 1 and no mutation is counted as killed. None of the 11071
  replacement texts in the manifests today holds a surrogate. The cost is a later and less readable answer.
- **Also:** the case at `scripts/check-plan-code.py:11311-11313` asserts that `--anchors` passes this text (its third
  value, 0). A later fix that refuses it by name has to change that case.
- **Suggested fix:** refuse, by name, a text that cannot be encoded as UTF-8. It fits the shape check that backlog
  #1098 already asks of `load_manifests`; that row's list of shapes does not include this one.

## The seven claims

1. **An entry with `"edits": []` is red in `--mutate`: HOLDS.** Run in a small built world with matching pins:
   `--anchors` rc 0, `--mutate` rc 1 with "mutation SURVIVED" naming the entry. The same for an entry with no `edits`
   key and for a manifest holding only an empty entry, in both trees. The ruling's reason, marked NOT RUN, is true.
2. **Valid mutations unchanged, odd shapes refused: HOLDS.** Three valid mutations (one with several edits, one with
   non-ASCII text) and an exempted target: rc 0, all killed and attributed, in both trees. A replacement that is a
   number, null or a list, a find-text that is a number or null, and a second edit holding a number: rc 1, named, 0
   mutations run (the old tree crashed on these). A home path in a target or a replacement: rc 1, 0 run, both trees.
3. **`home_escapes` answers as before for text that tokenises: HOLDS on what was run.** Old and new were compared
   over the 137 scripts, the 11071 replacement texts and 60000 random texts built from odd pieces (NUL, surrogates,
   form feeds, open strings, exemption comments). 0 differences wherever the text tokenises. Wherever the tokeniser
   raised, `UnicodeEncodeError`, `UnicodeDecodeError` and 3.12's `SystemError` included, the new answer equalled the
   raw scan, and nothing escaped the function. A random comparison bounds the claim; it does not prove it.
4. **The hook's last line: HOLDS.** The real `.githooks/pre-push`, run directly in built repositories with no push:
   bad anchor, home path only, empty manifests folder, unreadable target and a manifest that is not JSON each exit 1,
   and each has a named problem or a CANNOT RUN above the last line. If the loader crashes (an entry that is a bare
   number, or an edit with three members) a traceback stands above it instead. That is backlog #1098, not new.
5. **The cases: HOLDS.** The eight #1065 mutations and the two re-bound ones each turned red the case they name on
   3.14; the five from the fold did so on 3.12 too. Seven more mutants of my own also went red: the hook's old last
   line, exemptions ignored, any comment exempting, the all-clear line without the home-path words, the unreadable
   line without NOT CHECKED, the `except` returning nothing, and the "not text" line reworded. The unmodified suite
   gave 753/753 on 3.14 and 3.12, and on 3.12 with `LC_ALL=C`. The `SystemError` case goes red on 3.14 as well,
   because it uses the stand-in. The stand-in is put back in a `finally`: read, not mutated.
6. **The documents: HOLD.** Each shape row 1098 lists gave what the row says in both trees: `[]` exits 0; one member,
   three members, null, a number and a list as find-text each crash in `load_manifests`. Its "NOT RUN" clause about
   the empty entry is now confirmed by claim 1. Row 1065, `--help`, the usage line and `docs/process-checklists.md`
   match the code. The sweep-growth row is right (8 x 35.0 s = 280 s); the gate reads 342.0 s of growth against 343 s
   allowed over the branch's two rows. `check-docs.py`, `check-sweep-growth.py`, `check-fixture-variation.py` and
   `gen-backlog-page.py --self-test` (354/354) pass.
7. **The shard ceiling: HOLDS.** `sweep-costs.py --fit` exits 0: 10968 mutations in 132 shards, worst shard 1817 s,
   schedule 7693 s of 8280 s.

`--anchors` over the real tree: rc 0, 126 manifests, 10968 entries, 7.3 s on 3.14 and 8.1 s on 3.12.

## How the built worlds differ from a real sweep

The driver for claims 1 and 2 calls the real functions, but replaces `own_pin_problems` with a stand-in that returns
nothing: the built world's pins are not the ones the file declares. Nothing here tests that function.

## NOT RUN

- A whole mutation sweep, and CI itself.
- The three first #1065 mutations, the two re-bound ones and my own seven on Python 3.12 (run on 3.14 only).
- `check-selftest-counts.py`: stopped by my 60 s limit before it finished, so it gave no result.
- `check-review-recorded` and the other PR-only gates.
- A mutant that removes the `finally` putting the tokeniser back.
- An actual `git push` through the hook. The hook script was run directly instead.

VERDICT: CONVERGED
