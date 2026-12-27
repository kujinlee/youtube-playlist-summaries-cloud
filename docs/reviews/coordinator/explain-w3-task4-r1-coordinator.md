# Explain wave 3 Task 4: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w3-task4
halves:
  codex: ran
  claude: ran
findings:
  - id: CX-1
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: gen-features-page.py
    disposition: fixed
    summary: "a page that is a symlink out of the page root is linked, and the server refuses it"
  - id: CX-2
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: check-explain-waves.py
    disposition: fixed
    summary: "w3-mutations-grew crashes on an added mutation whose expect is missing or null"
  - id: CX-3
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: gen-features-page.py
    disposition: fixed
    summary: "the legend calls the keyword matches lower bounds, but they can also attach the wrong work"
  - id: CX-4
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: sweep-growth.jsonl
    disposition: fixed
    summary: "the growth row allows 24 s for a measured 24.3 s"
  - id: CL-1
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: gen-features-page.py
    disposition: fixed
    summary: "same subject as CX-1"
  - id: CL-2
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: gen-features-page.py
    disposition: fixed
    summary: "no case limits the links with EXPLAINER_SERVE_ROOT unset"
  - id: CL-3
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: gen-features-page.py
    disposition: fixed
    summary: "a check that accepts a folder with a page's name passes the suite"
  - id: CL-4
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: sweep-growth.jsonl
    disposition: fixed
    summary: "same subject as CX-4"
  - id: CL-5
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: gen-features-page.py
    disposition: fixed
    summary: "the legend does not say that only a commit whose subject ends in a pull request number can attach"
```

FOLD: coordinator — every finding names its own fix; the change is one small function, two legend sentences, one default in the checker, and their cases, mutations and counts

**CX-1 and CL-1.** `pages_beside` follows every symlink and takes a page as there only when it is a file inside the page root, the rule the server applies in
`safe_path`. The root itself may be a symlink, which is the owner's own setting.

**CL-2 and CL-3** cost no extra build: two builds the suite already made now carry these states. One root holds a symlink that stays inside, one that leaves,
and a folder named `goals.html`; the other is the owner's folder with `EXPLAINER_SERVE_ROOT` unset, reached through a symlink.

**CX-2.** An added mutation that names no case adds no name. With the old line the extended case fails with `KeyError: 'expect'` (run by the coordinator).

**CX-3 and CL-5.** Both sentences are held word for word by the checker, so page and checker changed together.

**CX-4 and CL-4.** A second row of 25 s covers the 0.3 s and the two new mutations; the check reports 49 s allowed and passes on the committed tree.

**Run by the coordinator at the fold:** both suites pass (126 and 355); the task's four mutations are killed; the three page targets for links, held words and own
words pass on real builds. Not run: the older mutations, `--wave 3 --run`, the full gates before a push.

**The four loosening findings of Codex's half** all name one thing, a page written without its tray when the composer fails and no page there has one. That is Task 3's
approved behaviour, ruled there.

**The next round goes to Codex**, since the coordinator wrote this fold.
