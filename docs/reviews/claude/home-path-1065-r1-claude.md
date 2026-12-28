Reviewed head: 3726ee05aa26a5d453ca74379c1d1f27ca65dedd

# Backlog #1065, round 1, Claude half

Scope: `git diff 83b28716e 3726ee05a`. Old and new trees were exported outside the repository and run with HOME inside
that folder. The Codex half of this round was not read.

## Findings

No Blocking or Major finding. Four Minor ones.

### CL-1 (Minor) The push hook gives a false reason when the refusal is a home path

`.githooks/pre-push:70`. The hook's comment was updated; the sentence it prints was not.

- Input: a one-script world whose only anchor resolves, with a line in the target that assigns a hardcoded home path; the hook run in it.
- Seen: the checker's correct line (`scripts/am.py: a hardcoded absolute home path ...`), then, as the last line,
  `pre-push: REFUSED — the mutation anchors in <top> did not all resolve exactly once (backlog #790); re-bind them, or see the CANNOT RUN above.` rc 1.
- Wrong: every anchor did resolve, and re-binding is not the remedy. The true reason is above it, so the reader can still find it.
- Fix: name both causes. The suite asserts the words "did not all resolve" at `scripts/check-plan-code.py:11618`, so keep them or change both.

### CL-2 (Minor) Two descriptions of `--anchors` still state the old rule

- `scripts/check-plan-code.py:11687-11688`, the `--help` text: "Resolve every mutation anchor ... rc 0 all resolve once, 1 any does not". Seen in the new tree's `--help`. rc 1 now also means a home path.
- `docs/process-checklists.md:164-167`: "in about a second ... exits 1 naming the manifest and entry of any anchor that matches 0 or 2+ times". It took 8 s here, and it has a second reason to exit 1.

### CL-3 (Minor) A malformed replacement text crashes `--anchors` with a traceback, and hides the other problems

`scripts/check-plan-code.py:2838`, reached from `:2893`. `bad` is printed only after the scan, so an exception loses every problem already found. It still blocks (rc 1), so nothing passes wrongly.

| Input | Old `--anchors` | New `--anchors` |
|---|---|---|
| replacement is the number 5, find-text not in the target | rc 1, "anchor NOT FOUND", naming the mutation | rc 1, no output but `TypeError: initial_value must be str or None, not int` |
| replacement holds a lone surrogate (`\ud800`) | rc 0 | rc 1, `UnicodeEncodeError`, no mutation named |
| target holds a NUL and a home path, Python 3.12 (CI's version) | rc 0 | rc 1, `SystemError` from the tokenizer, no target named (Python 3.14 refuses it properly) |

`--mutate` raises on the first two in both trees, so this is not a difference between the two modes. No manifest or target today does any of this: the real tree passes on 3.12 and 3.14.

### CL-4 (Minor) No case shows that `--anchors` scans beyond the first entry

`scripts/check-plan-code.py:2893`, cases at `:11220-11246`. In every new world the home path sits in `am`, the first manifest.

- Input: `home_escape_problems(muts, _read)` changed to `home_escape_problems(muts[:1], _read)` in `anchors_main`.
- Seen: 741/744, the same three failures as the unmutated copy (they need `node_modules`, which the copy lacks). The mutant survives.
- The code is right today: a home path in the second manifest's target, and one in its replacement text, are both refused. "No entry skipped" is only not pinned by a test.
- Fix: put one of the two home paths in `an`.
- Same kind, for information: deleting `--mutate`'s own "CANNOT RUN — unreadable ... NOT CHECKED" line also survives the suite. That line is unchanged by this diff; whether the old suite caught it was NOT RUN.

## The seven claims

1. **`--mutate` refuses what it did before: holds.** 22 built worlds were run through old and new `mutate_delivered`: home paths in either target, in a replacement, in a second edit; an f-string and a triple-quoted string; CRLF; BOM; NUL; an unterminated string; mode 000; not UTF-8. The report lists were identical, in order. The mode-000 line survives, and a non-UTF-8 target raises the same `UnicodeDecodeError`. By reading: the order of lines can differ only when an earlier target has a home path and a later one is unreadable or has an unreadable opt-in; the set does not. An edit is a [find, replacement] pair on the entry's one `file`; all 10,963 entries were read and none names a second file.
2. **`--anchors` refuses all that `--mutate` refuses: holds.** In each of those worlds every home-path line of `--mutate` also appeared in `--anchors`. Both use the list `load_manifests` returns, and whatever that function drops it also reports, which makes both modes refuse.
3. **Unreadable or undecodable never passes: holds.** Both give rc 1 and "NOT CHECKED". The crash half of the claim is refuted by CL-3, on malformed input only, and it fails closed.
4. **Old wording: CL-1 and CL-2.** No program parses the all-clear line. `scripts/batch-ci.py:1660` holds the old line as a test text; with the new, longer line and 600 more characters the plan file's name still survives `_both_ends`. The whole `batch-ci.py` suite with the new wording was NOT RUN to the end (stopped at the time limit).
5. **Cases and mutations: hold, with the gap in CL-4.** Each mutation was applied by hand to a copy and the whole suite run. All six are killed by the case each names:

| Mutation | Named case red | Other cases red |
|---|---|---|
| route in the TARGET ignored | yes | 3 |
| route in the MUTATION text ignored | yes | 1 |
| only the FIRST target (re-bound) | yes | 0 |
| #1065 `--anchors` without targets | yes | 1 (the exemption case) |
| #1065 `--anchors` without replacement texts | yes | 0 |
| #1065 `--mutate` without the call | yes | 2 |

   Dropping the unreadable-target line of `--anchors` turns the "NOT CHECKED" case red, with two older ones.
6. **Time: holds.** 8.4 s against 4.0 s before (8.3 s on 3.12). The hook has no limit. The CI step has none of its own inside a 30-minute job. `pre-ci-gates.py` allows 240 s a step. The suite's hook pushes allow 60 s and use one-script worlds. Time on a CI runner: NOT RUN.
7. **Row 1065: true of the code.** Its CI history (PR #802, PR #812, the 120 shards) was not checked, since GitHub was out of bounds.

## Also run

Unmutated suite: 741/744, the three failures all from the missing `node_modules`. Exit 0: `check-fixture-variation.py`, `check-docs.py`, `check-guard-coverage.py`, `check-ratchet-contract.py`, `gen-backlog-page.py --self-test`. `check-python-pin.py` also exits 0. NOT RUN: the mutation sweep, `check-sweep-growth.py`, `pre-ci-gates.py`.

The verdict is CONVERGED because all four findings are Minor and none lets a home path through or changes what the sweep refuses. CL-1 is worth fixing before the merge.

VERDICT: CONVERGED
