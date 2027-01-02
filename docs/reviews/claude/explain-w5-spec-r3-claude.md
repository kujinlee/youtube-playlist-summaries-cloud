Reviewed head: cd5201a46d06e78d8f75e45f0104392e03097da9

Claude half, round 3. Trials ran in scratch worlds built from the 30 files of subset `explain-wave-4` plus
`scripts/gen-goals-page.py`, with the three templates, a scratch home and the stand-in `gh` of `check-explain-waves.py`.
"World C2" is rebuilt from the appendix's words: two nodes with documents, and a data file with two roots.

## Findings

### CL3-1 — MAJOR — §3 G7, §2 (no cut for it), appendix T17

**Claim.** G7 is observed "in the world with no data file or with the smallest one". Its "today" sentence says that with
a data file the suite "fails one or two cases that read our data file".

**What is true instead. (a) The world that a used project has is not observed, and it is red today.** T17's own run of
C2 says so, and it repeats: exit 1, `[FAIL] band: the ROOTS relation still renders`, `117/118 self-test cases passed`.
The case reads the project's data file and wants our node `stable-blob-addressing` in it (`gen-goals-page.py:1568-1575`).
A wrong build that runs the two named cases only when the data file names a root does not help that project. I made it
in a scratch copy. In C2 it still prints the same failure, 117/118, exit 1. With the smallest data file
(and documents on disk) it prints 116/116, exit 0: the two cases are skipped, so G7's two worlds never see the fault. A new project meets it with its first `depends` row that names a node of its own.

**(b) The sentence about today is false in the world G7 names.** With the templates only and the smallest data file, the
suite has three failures, not one or two:

```
[FAIL] band: the ROOTS relation still renders
[FAIL] parse_roots reads the shipped data file at docs/backlog-page.json, and it names at least one root
[FAIL] the suite ended early: a raise outside any case: got RAISED ValueError: shown (1) exceeds total (0) —
       populations disagree at gen-goals-page.py:1894 in _self_test_body
```

The third does not read the data file. A case builds a page from a made-up card with one document, and `build` compares
it with the number of files on disk (`excluded_count`, line 781). With no spec or plan on disk it raises, and the cases
after it do not run. T17's "116/118" for empty roots comes out only where the project holds documents: in C2 with its
data file replaced by the smallest one I get exactly 116/118. G7 as written does catch (b), since a case fails; the plan
would size the task from a wrong cause.

**Smallest fix.** G7: "in the world with no data file, with the smallest one, and in a world of G3 (documents, and a data
file with roots of its own)". Correct the "today" sentence, and add the templates-only run to T17.

### CL3-2 — MINOR — §3 G8

**Claim.** The page root "holds the features page and the goal tree, so that no link is left out".
**What is true instead.** A goals card also links to the backlog page (`/backlog-table#i2`), and G5's rule leaves out
a link to any page that is not in the page root. The features page, whose rule this is, went from 5 backlog links to 0
when I removed the backlog page, and printed "not linked, no such page in …: backlog-table". Here one `depends` row
exists, so in the page root as described a right build loses that link, and G8 calls it a difference.
**Smallest fix.** "holds the backlog page, the features page and the goal tree". Also allow a style rule that a new note
of R7, R10 or R11 needs: the page carries its own styles.

### CL3-3 — MINOR — §2 cut I, §3 G5 (first-page world)

**Claim.** The links that do not follow what is built are those to `/features` and `/goal-tree`.
**What is true instead.** In C2 with only the goals page in the page root, the page also links `/backlog-table#i2` and
`/backlog-table#i3`. G5's opening rule covers them, but its failure list names two pages, and the smallest data file has
no `depends` row, so a build that leaves the backlog links dead passes.
**Smallest fix.** Name `/backlog-table` in cut I and in the first-page clause, in a world whose data file has one `depends` row.

### CL3-4 — MINOR — §1, the table and "Four lines are its own"

**What is missing.** The goals card also shows the owner's recorded decision that a node is done, and its old names.
With `done: 2026-12-31 09:00 "it is finished"` and `was: old-welcome` on a node, the goals card says "old-welcome Done
2026-12-31 09:00 it is finished"; the features page and the goal tree show neither. So a fifth line is its own, and G3
observes it nowhere. The list of pair states also leaves out "needs-you" (`gen-goals-page.py:122`), and a milestone
with no mark has the state `todo`, which the table calls "none". The omission understates the page, so the
recommendation of question 1 stands.
**Smallest fix.** One table row for `done:` and `was:`, and the two words.

### CL3-5 — MINOR — §3 G3

**Claim.** The item fails if "a listed value … is on the other node's card".
**What is true instead.** §1 says, rightly, that one commit on documents of two nodes shows on both cards (my C2:
"PR #6 · on 3 documents" on both). If the conventions page's examples hold such a commit, a right build fails. If they
do not, a build whose N counts only the card's own node passes, though the conventions page must say what N counts.
**Smallest fix.** Except a pull request that touches documents of both nodes, and have one in the example worlds.

### CL3-6 — MINOR — §3 G4, §7 question 2 option B

The footer says "Enforced by `scripts/check-anchors.py`". Under the recommended answer B that check is "not claimed to
work" in a new project, and it exits 1 there. G4 lists counts, decision records and standard places, and is silent on
this name, so the page could go on promising a check that is red.
**Smallest fix.** Add the sentence to G4's list, for answer B.

### CL3-7 — MINOR — §6, "Read 14 hours as a floor"

The rate of 163 minutes includes about 255 minutes in which the Mac slept (`wave-4-acceptance.md:97`: 28.3 hours without
them, against 32.5). Without the sleep the rate is about 141 minutes and five tasks are about 12 hours. The left-out
work pushes the figure up and the sleep pushes it down; the text names only the first, so "floor" is not shown.
**Smallest fix.** Say that the rate includes the sleep, and "a rough figure" in place of "a floor" (§6 and question 1).

### CL3-8 — MINOR — two small records

Row 1147 of `docs/backlog.md` says "reviewed once (round 1 …)"; the spec's status line says twice. Question 1, option B
cites [T7] for the source view's header link to `/goals`; T7 is only the 404. The link is real
(`explainer-serve.py:1262`), but no row shows it.

## Held

- **A.** Round 1's findings were read against the folded text with their rulings. The answers I could run are true, and
  the defects the folds left are CL3-1 (G7), CL3-2 (G8), CL3-4 (§1) and CL3-5 (G3).
- **B.** All four pages built for two nodes with documents. Every cell of the table agrees with the pages. What is
  missing from the table is CL3-4.
- **C.** G1: the right subset (25) gives "0 gaps", exit 0; with the hook added, or without `page-markup`, "1 gaps", exit 1;
  the 24 alone are caught by the member list. G2: its four worlds tell a skipped seed, a wrong place and a skipped absent
  file apart; the cards are equal only if the data file is not committed, since a card names its commit. G5's third
  clause is real: the server's `generated_page` gives the home folder for `goals` today. G7's exit 4 with the named cases
  fits wave 3's rule.
- **D.** All thirteen rows ran; each "Today" cell is what came out, R10 in both forms. Rows R1 to R6, R9 and R13 left both
  files unchanged after a good build, and absent where there was none. No "after" cell is unreachable: R13 and G2 agree
  with `served_root`.
- **E.** Cuts A to I each reach a done item, and the map names no item that does not observe its cut, but for the gaps
  above. §5 and §7 agree on what is out.
- **F.** The wave 3 checkers spec, Q1, says what is quoted: A is "Not claimed to work", B moves the floor, cut-off and
  folders to the data file at about 3 hours, "revisit when a second project wants to audit its own document headers"; it
  never names `check-goal-status.py`. Row F26 of wave 4 supports option C. 5 × 163 minutes is 13.6 hours. No owner decision
  is taken in silence.
- **G.** Rerun with the stated result: T1, T3, T5's smallest file, T6, T9, T10, T11, T12's run, T14, T15, T16, T17 in
  C2 and with no data file, T18's links, T19's line, T20, T21, T22. In T20 the two-node world also served: four pages 200,
  45 links, none dead, `/regenerate` 400. T17's empty-roots part holds only as CL3-1 says.
- **H.** G3's whole sets, G7's two exits and R13 can be met by a right build and do not clash. G8's page root is CL3-2.
- **The last claim.** The change touches no line under `scripts/`, so there is no failure path to answer for.

## Not checked

- T2, T4's message, T5's first half, T7's 404, T8's words, T13 and T23, and `--component-closure` in T1: not rerun.
- The suite of 118 cases in this repository, and a goals page built here (G8): not run, a page build here was not allowed.
- T12's READ part: `--follow` taking one example document for another.
- A branch named `main`, git older than 2.47, Linux, the real `gh`. The spec lists these as not checked too.
- Each of round 1's 26 findings was read, not run one by one.

VERDICT: NOT CONVERGED
