# Backlog #954 (the plan gate's marker): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: build-954-plan-gate-marker
halves:
  codex: ran
  claude: ran
findings:
  - id: CX-1
    severity: Blocking
    aim: deliverable
    fix_induced: false
    component: evidence-rule
    disposition: fixed
    summary: "a title or fenced line that hedges or quotes CONVERGED is read as a converged verdict"
  - id: CL-3
    severity: Blocking
    aim: deliverable
    fix_induced: false
    component: evidence-rule
    disposition: fixed
    summary: "the same as CX-1, with more phrasings, and a line saying Verdict BLOCKED is ignored"
  - id: CL-1
    severity: Blocking
    aim: deliverable
    fix_induced: false
    component: evidence-rule
    disposition: fixed
    summary: "a plan edited after its converged round passes when both land in one squash commit"
  - id: CL-2
    severity: Blocking
    aim: deliverable
    fix_induced: false
    component: evidence-rule
    disposition: fixed
    summary: "a plan nobody reviewed is tied to the converged review of a sibling plan or of its spec"
  - id: CX-2
    severity: Blocking
    aim: deliverable
    fix_induced: false
    component: marker-format
    disposition: fixed
    summary: "a newline in a plan's file name hides the plan from the check"
  - id: CX-3
    severity: High
    aim: deliverable
    fix_induced: false
    component: row-claim
    disposition: fixed
    summary: "the row's own failure sentence is still true of the plan it was filed about"
  - id: CL-5
    severity: High
    aim: deliverable
    fix_induced: false
    component: row-claim
    disposition: fixed
    summary: "the same as CX-3; 2 of 112 plans are finished, and one refusing plan can only be cleared with all others"
  - id: CL-4
    severity: High
    aim: deliverable
    fix_induced: false
    component: evidence-rule
    disposition: fixed
    summary: "a newer review that did not converge is missed in four naming forms"
  - id: CL-6
    severity: High
    aim: deliverable
    fix_induced: false
    component: suite-coverage
    disposition: fixed
    summary: "15 of 15 rule mutants stay green, so the claim of one mutation per clause is false"
  - id: CX-4
    severity: Low
    aim: deliverable
    fix_induced: false
    component: evidence-rule
    disposition: fixed
    summary: "the comparison reads bytes and not the file's type or mode"
  - id: CL-7
    severity: Low
    aim: deliverable
    fix_induced: false
    component: marker-format
    disposition: fixed
    summary: "the same as CX-2, and the Unicode line separators split a line too"
  - id: CL-8
    severity: Low
    aim: deliverable
    fix_induced: false
    component: marker-format
    disposition: fixed
    summary: "an unknown marker line is skipped silently"
  - id: CL-9
    severity: Low
    aim: deliverable
    fix_induced: false
    component: row-claim
    disposition: fixed
    summary: "three sentences describe the rule more widely than it is"
```

Both halves ran the suite (56/56). Every finding is accepted. None is fix-caused (first round).

**Route: REDESIGN.** Four of the five Blocking findings and CL-4 have one cause: the check INFERS that a plan converged,
from the wording of a title, from which files name each other, and from the order of commits. Each inference has a way to
be wrong, and closing the reported ones leaves the next. The redesign removes the inference. The coordinator round that
converges a plan SAYS so, in its own header, about one exact text.

**The design.**

1. **The record.** A coordinator round may carry one line in its header, at column 0:
   `converged_plan: docs/superpowers/plans/<file>.md <git blob id, 40 or 64 hex digits>`. Closed form: the path and the
   id and nothing else. A malformed line, or two of them, is a refusal that names the file. No other text is read:
   not the title, not a Verdict line, not the prose, not who cites whom.
2. **The rule.** A plan is finished when a coordinator round on origin/master records it, and
   (a) the recorded id is the id of the plan on origin/master, and of the file on disk;
   (b) the round's header reads, and `round_blocker` finds nothing open in it;
   (c) no other coordinator round of that record's subject on origin/master has a higher number.
   A plan edited later has another id, so it refuses whatever commit the edit is in. A plan nobody reviewed has no
   record. The words of a title have no part in it.
3. **Removed:** the tie, the citations, the hedge words, the commit order, the look for unmerged review files, and the
   half-round scan. A half that is newer than the round is a review still running on the same bytes; that is a stated
   bound, since the record is about text that did converge.
4. **What it does not do.** No plan converged before this change has a record, so none is finished retroactively; a slice
   that writes a note into its plan makes it unfinished until a coordinator records the new id. Both are said in the
   row, in the refusal and in the docstring. So the hand route stays, and it becomes narrow: the refusal says to delete
   THAT plan's `plan:` line from the marker, not the marker. The row's `Fails if` is restated by the coordinator when
   the row is ticked: *a marker refuses although every plan it names is recorded as converged in its present bytes.*
5. **The marker.** The writing hook refuses to write a path with a control character or a line or paragraph separator:
   it writes the marker line `unreadable plan path` instead, which the check refuses. The check splits on the newline
   alone, and a line that is not empty, `plan: `, `armed: ` or `clears when: ` is a refusal that prints it.
6. **CX-4** is answered by the ids: a symlink in the plan's place on disk is a refusal, the mode is not compared, and
   the docstring says so.
7. **CL-6.** With the inference gone most of the 15 mutants have no code to change. Every clause left, in the check and
   in both hooks, has a case and a mutation entry, and the reviewer's mutants that still apply are red. No sentence
   claims one entry per clause unless it was counted.
8. `docs/round-header-template.md` gains the key, with the command that prints the id
   (`git hash-object <plan file>`), and `docs/process-checklists.md` says when the coordinator writes it: in the ruling
   that converges the plan, on the plan as merged with it.

**Loosening.** The flagged line (87d62672d29a) is a finding: a dispatch that was refused while a marker existed now
passes when every named plan is finished. It is the change the row asks for.

**Filed, not folded:** the blocking hook lets a dispatch through when its payload cannot be parsed or Python does not
run. It did so before this change.

REDESIGNED → build-954-plan-converged-record
