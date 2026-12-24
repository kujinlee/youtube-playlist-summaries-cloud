# Backlog #958 and #959 (the composer keeps a page's own head): round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: build-958-compose-head
halves:
  codex: ran
  claude: ran
findings:
  - id: CL-1
    severity: Low
    aim: deliverable
    fix_induced: true
    component: bound-text
    disposition: filed
    summary: "two docstrings state the hidden-declaration bound too narrowly: other raw markup in a title hides one too, and Python 3.13.3 is affected"
  - id: CL-2
    severity: Low
    aim: deliverable
    fix_induced: true
    component: bound-text
    disposition: filed
    summary: "a docstring's list of when a fragment is not asked leaves out a page that html.parser cannot read"
```

Both halves CONVERGED. This is the fourth bug hunt, so the round cap applies: what is found is filed unless it is a
BLOCKER, and neither is. Both go to backlog #1055.

The Codex half passed the five suites and found nothing, but left much untested, so the Claude half was run as well. It
passed the five suites (336, 347, 138, 89, 45) and compared the old and new code on 68,400 enumerated documents on Python
3.14.4 and 6,000 random ones on 3.12.12: nothing that was refused before is accepted now. On 3.12.9 it found 47 of 6,000,
all with raw markup inside the title, which is the class round 3 ruled. No real page of 134 is newly refused.

- CL-1 and CL-2: the code is right and the words are too narrow. The composer escapes the title it is given, so it writes
  no page of that class, and the value that is read is the right one.

Which 3.12 patch CI uses was not established. CI runs the five suites on it.

**Thrashing or prose floor?** Prose floor: both findings are sentences that round 3's fold wrote about bounds, and no
finding is about what the code does.
