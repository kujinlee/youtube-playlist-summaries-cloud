# The Ask answerer and secret files: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: false
subject: ask-scope
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: repo_facts
    disposition: declined
    summary: "On Linux a tracked name that is not UTF-8, replaced by a folder: the untracked file inside it is readable."
  - id: CX-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: repo_facts
    disposition: declined
    summary: "core.ignoreCase set on a disk that keeps letter case apart hides an untracked file whose name differs in case."
  - id: CX-3
    severity: Major
    aim: deliverable
    fix_induced: true
    component: repo_facts
    disposition: declined
    summary: "A submodule replaced by an ordinary file: the refusal names what is below it, not the file."
  - id: CX-4
    severity: Major
    aim: deliverable
    fix_induced: false
    component: repo_facts
    disposition: declined
    summary: "An inherited GIT_INDEX_FILE makes both lists describe another index, so an untracked file is not refused."
  - id: CX-5
    severity: Major
    aim: deliverable
    fix_induced: false
    component: texts
    disposition: declined
    summary: "The delivery text says untracked files are refused and does not name the served folder's exception or that the list is HEAD's top."
```

REVIEW GAP: claude — alternation

REDESIGNED → ask-scope-redesign-r1

Codex alone read `d5f2d3ce9`. NOT CONVERGED: no Blocker, five Majors. It ran CX-1 and CX-2 in a Linux container and CX-4 in a throwaway repository.
CX-3 is read from the rules it prints; no real run confirmed it. The coordinator read the code for each finding, took the cause of
each line from `git blame`, and repeated none of the runs.

**The answer is REDESIGN, as settled before this round.** The decision log of round 2 says: one more way an untracked file is readable past the list, and
the list is not patched a third time; the run reads a clean copy of the commit instead. This round found three (CX-1, CX-2, CX-4), and CX-3 is likely a fourth.

**Can a redesign remove it? Yes, all four at once.** They share one cause: the run is let into the working folder, and git is asked to name everything there
that it must not see. Such a list fails open: whatever git does not mention stays readable. A folder that holds only what the commit holds has
nothing to forget.

"Declined" above means: not repaired in the list, because the list goes away. Each input becomes a case of the new design. CX-5 is answered by the
text that describes the new design.

Thrashing or prose floor? **Thrashing.** Round 2 (CL2-1) and round 3 (CX-1, CX-3) each hold a finding in `repo_facts` that the fold before caused. So a
narrow architecture review reads the new design before it is built, then round 1 of the redesign has both halves.
