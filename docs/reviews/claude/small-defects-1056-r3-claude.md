Reviewed head: c838a7633a362a725e0b814bd63d12519191e8fd

# Plan gate marker: round 3, Claude half

Subject: `git diff cad1dc50b...HEAD`, and with it `git diff origin/master...HEAD`. `P/` is `docs/superpowers/plans/`.

## Findings

### CL3-1 — MINOR — `names_another` and `PATH_LIKE` in scripts/check-plan-gate-marker.py — a line that also gives the checked plan's name without `.md` is excused

**Claim (A):** every line that origin/master refused and this head passes names another real plan "and nothing else".

**What is true:** a second word counts only when it holds a slash, a backslash or `.md`. The checked plan's name without its
ending is not seen, and neither is a name whose dot is a look-alike (U+FF0E, U+2024) or has a zero-width space after it. In a
scratch repository where `P/2026-01-02-demo.md` is recorded, `P/old/2026-01-02-demo.md` is another regular plan, and round 1
of subject `b` holds

    converged_plan: docs/superpowers/plans/old/2026-01-02-demo.md x # means 2026-01-02-demo at the top

the two scripts answer, over the same marker:

    bare stem comment: master 1 head 0

In the generated set, 613 of the 3,636 opened pairs (line, plan) hold the bare name too, and 2,233 hold a look-alike.

**Why a Minor and not a Blocker, though a line now passes that origin/master refused:** origin/master does not read such a
word as the plan either. The bare name or the look-alike ALONE in a bad line passes there:

    alone '2026-01-02-demo x' master False
    alone '2026-01-02-demo\uff0emd x' master False
    alone '2026-01-02-demo\u2024md x' master False

(False: not refused.) It refused the line above only because the OTHER plan's path holds the file name, which is the match that
the branch sets out to narrow. The plan still needs its own good record of its present bytes, and no later round beside it. So no
unreviewed plan goes through, and origin/master has no bad record line and no plan in a folder below `P/` today. If the
coordinator reads the brief's Blocker rule by its letter, this is the line it is about.

**Smallest fix:** in the docstring, say what a path is here: "a word with a slash, a backslash or `.md` in it; a plan's name
without `.md` is not seen". Or, to close it: in `names_another`, also require that `Path(rel).stem` is not in the line once
`paths[0]` is taken out.

## Held

- **A, apart from CL3-1.** 46,389 generated values under five spellings of the key, each judged for several of the 15 plans
  that can be recorded, by both scripts' own `read_round` and `lacks`: 258,453 pairs. Both refuse 89,229, both pass 165,588, opened
  3,636, newly refused 0. An oracle written apart from the script (one whole word is another listed plan, and the rest of
  the line holds no slash, backslash or `.md` in any case) finds 0 violations among the opened. The set has other letter
  case, `.MD`, doubled folders, `..`, `.`, `//`, quotes, brackets, punctuation and a sha joined on, two paths, one path twice,
  paths with a blank, no-break space, U+2028, zero-width marks, composed and decomposed accents, and names that begin or end
  with another's. In real scratch repositories: a link to the plan, a path through a linked folder, and the plan itself give 1
  on both; two bad lines in one round, the second about the plan, give 1 on both; a really different plan gives 1 on
  origin/master and 0 here. A plan that is itself a link on origin/master, with a good record, gives the same on both (0 with
  the same bytes on disk, 1 with a link on disk).
- **B.** 0 new refusals above, which has the empty value, `none`, `null`, `~`, the unfilled template line and a comment that
  names README.md. Through the command, `none` and the template line give 0 on both. By reading: the new condition is the old
  one on each line with a further `and not`, so it can only refuse less.
- **C.** Without origin/master: 1 on both, "could not determine: git show-ref failed with 128". With no plan listed there: 1 on
  both. With an empty set of plans the two scripts agree on each of the 4,640 pairs tried, so the exception never applied.
- **D.** The refusal names the round file and quotes the line. I corrected that file: still 1 before origin/master moved, 0
  after. The checklist's sentence holds: a marker with an unknown line, with no plan, or empty gives 1.
- **E.** 129/129 in the worktree, in a copy without `.git`, and in that copy with umask 077 and a temporary folder whose path
  holds a blank. All 14 new and the re-bound mutations about a malformed record were run (17 selected, 17 measured, 0 not ok);
  each goes red through every case that it names, by the whole name. `check-plan-code.py --anchors .`: every anchor resolves
  once, 126 manifests. By reading, the new cases set the file mode themselves, use no clock, and build the link and the
  submodule inside the fixture's own git setting. `check-fixture-variation.py`: OK, also for this script alone (15 parameters);
  its list only swaps the removed `lacks.master` for `lacks.ids` and `lacks.files`, and adds no exemption, so it hides nothing.
- **F.** 129 cases, 134 manifest entries and a pin of 134 agree. 120 + 14 = 134, and 1 + 13 as the comment says.
  `check-sweep-growth.py`: growth 448.0 s, allowance 448 s. `check-docs.py` is OK. The backlog row's statements hold: an absolute
  path refuses as before, nothing refuses more, and origin/master's two record lines are both well formed.
- **G.** One loosening, the one that A names, at the call of `lacks` (id 63894ade3bc9); CL3-1 is its edge. The answer below says
  "finding" because the form allows the other answer only where the branch still refuses everything that origin/master refused.
  The three ids on `on_master` change what it returns; each way in which it raises is the same. The clause added to
  `_HOOK_CLAUSES` is test data, no hook is changed, and the pin and the growth row follow from added mutations.

## Not checked

- E on Linux and as root: the Docker daemon was not running and I did not start it on the loaded Mac.
- E: the other 117 mutations were not run; only their anchors were checked.
- A: the generated set is finite. Plan names with a tab or another control character were not tried; `plan_rel` refuses them.

## Loosening answers
LOOSENING-CHECK 4783d88fb981: not a loosening
LOOSENING-CHECK e06ddb29387d: not a loosening
LOOSENING-CHECK 2d23b98a388e: not a loosening
LOOSENING-CHECK 63894ade3bc9: finding: the intended exception of claim A: a bad converged_plan line whose only path is another regular plan on origin/master no longer refuses a recorded plan whose file name it holds, also when the line gives that plan's name without .md (CL3-1, Minor)

VERDICT: CONVERGED
