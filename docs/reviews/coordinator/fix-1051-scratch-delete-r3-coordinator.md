# Delete hook and the session's scratch folder (backlog #1051): round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: fix-1051-scratch-delete
halves:
  codex: ran
  claude: gap
findings:
  - id: CX-1
    severity: MAJOR
    aim: deliverable
    fix_induced: true
    component: find-exemption
    disposition: declined
    summary: "a scratch find whose output file is in the same scratch folder is refused, though every path is exempt"
```

REVIEW GAP: claude — alternation

**Declined, on the architecture review's evidence** (`docs/reviews/coordinator/architecture-review-2026-12-25-scratch-delete.md`). This was the second
round running with a fold-caused finding in `find-exemption`, so Phase 6 ran. The obvious repair, asking "is it in the scratch folder?" of the
output file too, lets the command empty a file OUTSIDE the folder through a link, a hard link or a glob, with the suite green. The refusal stays:
it costs one rewritten command, and the owner's yes covers deletes, not writes.

**The claim, the right way round.** At the live folder (`…/s/<number>/scratchpad`) nothing the base allowed is refused. At the older form
(`…/<project>/<session>/scratchpad`) a `find` that is not plain is now refused, on purpose. Round 2's sentence "no command in it goes from
allowed to refused" was wrong for the older form; this replaces it.

**What changed: no product line.** One case and one mutation make that repair go red; one case varies the session and the temp folder that
name the scratch folder (the fixture-variation gate was red on it); the docstring states the claim above. Self-test 163/163.

**Filed:** backlog #1074, the bounds the architecture review lists. **Round cap:** round 4 is the 4th bug hunt, so from it on a finding is filed
unless it is a BLOCKER.

FOLD: coordinator — the review names the change exactly, no product line moves, anchors were resolved again, and round 4 is Codex's.
