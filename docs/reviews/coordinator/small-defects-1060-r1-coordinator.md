# The transcript page names why its title cache was not saved (backlog #1060): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: small-defects-1060
halves:
  claude: ran
  codex: ran
findings:
  - id: CX1-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: what the parent believes
    disposition: fixed
    summary: "Any single word that a failed child prints as the error's name is shown on the page, a title of one word too."
  - id: CL1-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: which cause is named
    disposition: fixed
    summary: "A full disk, a read-only volume and a quota all read OSError, which names no cause."
  - id: CL1-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the words
    disposition: fixed
    summary: "The docstring of pass_main says that every save that raises prints the line; a refused one prints nothing and exits 2."
```

Both halves on fc1993335: Codex NOT CONVERGED, Claude CONVERGED.

**CX1-1, fixed.** The child is this same script and prints only an exception's name, so no title reaches the page today. But the parent's rule is there for a child that does something else, and its comment says "an error's name, never a path": a word that is no error's name must not pass. The parent accepts a name from a list that it makes itself: the classes of the built-in OSError family and the names of `errno`.

**CL1-1, fixed with it.** The same list admits ENOSPC, EROFS and EDQUOT, so the child sends the `errno` name when the class is plain OSError and there is one. A full disk is the likeliest cause of all, and it was the one not named.

**Flagged lines.** Codex answers four with a finding; they belong to the branch under this one (PR #835), ruled there. This branch loosens nothing, by both halves.

**Seen by the coordinator:** on Linux with Python 3.12.16, 149 of 159 cases pass; the ten others are the page's render cases, which say that the container has no node.

**Thrashing or prose floor?** Neither: this is the first round.
