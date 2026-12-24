Reviewed head: 4fde201ba2437fbaed6e344da13ffe9042d29470

# Claude review — build-998 redesign, round 3

Subject: the round 1 fold (`git diff 175e1b09b..HEAD`) inside `git diff origin/master...HEAD`.

## What I ran

On `git archive` copies of the head and of master in a new scratch directory, with a temporary `HOME`.

- `check-inventory.py --self-test`: 383/383. Live run: exit 0. `check-plan-code.py --anchors .`, `check-docs.py`,
  `check-ratchet-contract.py`, `check-main-drivable.py`, `check-fixture-variation.py`: exit 0.
  `check-sweep-growth.py --base origin/master` (in the worktree, read only): OK, allowance 55 s.
- The script, and beside it the shell text of `check-inventory (live)` cut from `ci.yml` and run with
  `bash --noprofile --norc -eo pipefail`, over 23 worlds made from the REAL tree: the live inventory, a null answer, and
  an answer over a different checkpoint, with several ask stores each, plus altered hours, records and ask-store scripts.
- All 27 `backlog #998` manifest entries (the 9 new ones included) and 13 mutations of my own, one suite run each,
  beside an unedited control that passed.
- `--render` on master and head for an unreadable root, and on head with the ask-store script missing.

## Findings

### CL3-1 (MINOR) — with no recorded answer, the gate asks for a comparison it prints nothing to make

`scripts/check-inventory.py:900` and `:929-930`; `.agents/skills/needs-you/SKILL.md:33-36`. MEASURED.

- **Input:** the live inventory with `checkpoint_answer: null`, and an answered
  `docs/asks/2026-12-23-marketplace-d1-checkpoint.md` that asked over "34 phase-1 rows, 22 at >= 3x". Then raise eight more
  phase-1 rows over the 3x line (30 of 34), which is a different checkpoint.
- **Observed:** both runs exit 4 with byte-identical output. It gives the phase-1 count (34), not the >= 3x count and no
  row ids. The remedy says "If that ask answers THIS checkpoint … record it", and the skill says "compare what the gate
  prints with the answer". In this state that comparison cannot show the change. Recording the old answer with today's two
  id sets then exits 0: green without the owner having answered this stop.
- **Expected:** enough printed to tell the two apart. The "different checkpoint" line does print what moved, but against
  the RECORDED answer, so it does not describe an answered ask that was never recorded either.
- **Fold-caused:** no. Before the fold this line said to record unconditionally, which was worse. The fold's condition is
  right; it is the evidence for it that is missing.
- **Why only MINOR:** the exit code is right. A person must build `fired_over` by hand to go wrong, and the docstring
  already accepts that the gate cannot verify that edit.
- **Proposed fix:** print the two id sets of the checkpoint now on the unrecorded-answer path (at least the >= 3x count),
  and have the skill say that an ask for this stop lists them. Filing it is enough if the slice is to close.

### CL3-2 (NIT) — two of the three reasons for declining CX2-1 do not hold for the exception path

`scripts/check-inventory.py:853` (the net's `print`), `:914`;
`docs/reviews/coordinator/build-998-redesign-r2-coordinator.md`. MEASURED.

- **Input:** null answer, `scripts/check-ask-store.py` missing, `--render`.
- **Observed:** exit 2. Stdout holds the whole Markdown table and then, as its last line, `INTERNAL ERROR:
  check-inventory.py raised FileNotFoundError …`. The stop line is on stderr.
- **Against the ruling:** it says that on both paths CX2-1 names the checkpoint was not computed, and that "no table is
  printed beside it". Here it was computed and the table was printed. "It is not this branch's" holds for the unreadable
  input (master and head print the same line on stdout, exit 2). It does not hold here: this branch adds the first call
  after the table that reads files and loads another script.
- **Fold-caused:** no; it is in the redesign itself.
- **Should the decline be a fix?** Not required. The exit code is 2, the line says NOT RUN, no workflow or script runs
  `--render`, and it takes a missing or broken ask-store script. **Proposed fix:** correct the reason in the ruling, or
  send the net's line to stderr when `--render` is in the arguments, with one case.

## Held

- **The stop's exit codes, script and CI text together.** No ask, or only answered asks: 4, red. Open ask, also beside an
  answered one: 3, green with the warning. Junk name in the store, or no store: 2, red. Live inventory with no
  `docs/asks/`: 0, so the store is not read there. The one wrong code is CL1-4's (`sys.exit(0)` at the top of
  `check-ask-store.py` gives 0), declined and still not reachable.
- **The remedy, followed literally.** This checkpoint and a bar: recorded, exit 0. Neither bar: a new open ask, exit 3;
  recording "neither" is refused, exit 2. An earlier checkpoint: a new open ask, exit 3. CL3-1 is the one gap.
- **The renamed and extended cases lost nothing.** Every assertion of the old ones is in the new ones: the full remedy
  text covers the old fragments, and "nothing but table lines on stdout" is stronger than "no FAIL on stdout".
- **Mutations.** All 27 manifest entries were killed by the case each names. Of my 13, ten were killed. Three survive:
  `-10` not counting (known, declined with CX1-1); dropping the second reader's problems (equivalent, since both readers
  judge the same files); and an older open ask refused when a newer one is answered. That last state is right today
  (exit 3) and is held by no case; the fold did not cause that, and I do not ask for one.
- **CX1-1's decline stands.** `-9` is still named over `-10`. "Only the name printed" is slightly weak, because the remedy
  acts on that name, but it does take ten asks for one stop in one day.
- **CL1-4's decline stands.** The only module-level `sys.exit` is under the `__main__` guard, and loading the file with odd
  arguments does not exit. One supporting clause is wrong: that script's own self-test does not import it. Other scripts do.
- **Sentences.** The docstring, the note in `inventory.json`, the `ci.yml` comment and the `process-checklists.md` row match
  what I measured. The skill's "compare what the gate prints with the answer" is CL3-1.
- **The bet (decision log, last row).** Two of its failure observations were produced in part: a refuted decline reason
  (CL3-2), and a remedy that a careful reader can follow to a green gate without the owner's answer (CL3-1). Neither is a
  wrong exit code, and no behaviour lost its case.

Not run: the full `--mutate`, `check-shipping-sets.py --self-test`, a real GitHub Actions run.

VERDICT: CONVERGED
