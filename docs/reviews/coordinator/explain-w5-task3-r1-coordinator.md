# Explain wave 5 Task 3 (backlog #1147): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w5-task3
halves:
  claude: ran
  codex: ran
findings:
  - id: CX1-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the commit words of gen-goals-page.py
    disposition: fixed
    summary: "Any error of git is told as 'no commit yet', also in a repository that has commits (the same as CL1-1)."
  - id: CL1-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the commit words of gen-goals-page.py
    disposition: fixed
    summary: "The page says 'no commit yet' of a repository with commits when git refuses the folder or HEAD is damaged."
  - id: CX1-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: render_threads of gen-goals-page.py
    disposition: fixed
    summary: "'no commit subject ends in (#N)' says more than git was asked: a merge commit or a cut history is not read (with CL1-4)."
  - id: CL1-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: render_threads of gen-goals-page.py
    disposition: fixed
    summary: "In a shallow clone the same words stand although a commit outside the clone has the number."
  - id: CX1-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: unread_headers of gen-goals-page.py
    disposition: declined
    summary: "A document that only quotes a header is listed as 'Header not read' (the same as CL1-3)."
  - id: CL1-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: unread_headers of gen-goals-page.py
    disposition: declined
    summary: "A document that only quotes a header is listed as 'Header not read'."
  - id: CL1-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: ANCHOR_CLAIM of check-anchors.py
    disposition: declined
    summary: "A header with neither backticks nor an ADR part is in no list and is counted as declaring none."
  - id: CX1-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: render_threads of gen-goals-page.py
    disposition: declined
    summary: "An unreadable status line of a spec is not shown when its plan has a readable one."
  - id: CX1-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: prs_from_log of gen-goals-page.py
    disposition: declined
    summary: "In one document's history with a merge, git can list the older of two commits of one second and one number first."
  - id: CX1-6
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: unread_html of gen-goals-page.py
    disposition: declined
    summary: "The link to a document whose file name holds # or ? does not open."
  - id: CX1-7
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: write_page of gen-goals-page.py
    disposition: declined
    summary: "An error injected on leaving the folder lock, after the page's rename, prints that no page was put there."
  - id: CX1-8
    severity: Minor
    aim: instrument
    fix_induced: false
    component: scripts/sweep-growth.jsonl
    disposition: fixed
    summary: "Task 3's growth row is 412 s and its growth 412.1 s."
  - id: CL1-5
    severity: Minor
    aim: instrument
    fix_induced: false
    component: w5-page-words of check-explain-waves.py
    disposition: fixed
    summary: "The stated bound does not name three pages the target passes: a listed document with no header, a listed path that does not exist, '716 review files'."
  - id: CL1-6
    severity: Minor
    aim: instrument
    fix_induced: false
    component: w5-page-words of check-explain-waves.py
    disposition: fixed
    summary: "The pattern for the number of documents also matches 'on N documents' of a pull request line."
  - id: CL1-7
    severity: Minor
    aim: instrument
    fix_induced: false
    component: docs/marketplace/spend-log.md
    disposition: fixed
    summary: "No rows for round 3 of Task 2, the architecture review and the build of the page writer's sentence."
```

Both halves ran on 1b9168533: NOT CONVERGED twice. As ruled: no Blocker, one Major that both halves found, twelve Minors. The bet is won: it allowed one Major, in a sentence that is false in a state nobody tried, and that is what was found. Its two losing conditions did not occur: no check passes what origin/master refused, and CX1-7, the one finding against the writer's new sentence, needs an injected error and was declined. (This line first said that the bet was lost; corrected 2027-01-02.)

**CX1-2 and CL1-1, fixed.** The words stand only where git itself says that the branch has no commit; for every other answer, the
words are `unknown`, as they were. I ran `git rev-parse -q --verify HEAD` in six states: a branch with no commit gives 1; a folder git calls
unsafe, a damaged `.git/HEAD` and no repository give 128. A branch file that holds junk gives 1 as well: that one state keeps the
wrong words, and is a bound to write down.

**CX1-5 and CL1-4, fixed in the words, a Minor.** The sentence is to say what git showed, so it is true in a cut history and where a merge
commit holds the number. The plan's row W7 changes first. Nothing looks for a shallow clone.

**CX1-4 and CL1-3, declined, a Minor.** Row W6 defines the list by `anchor_claims`, and the code does that. No document here is such a one, and
the fault shows itself: the page names the document. To ask for the header at the start of a line would hide a header that stands later in its
line, which is the silent loss this row is there to end. The bound is written in the docstring.

**CL1-2, declined.** The spec's row R10 names each of the two mistakes alone. The form with both is the form of the prose line `**Anchor:** none`.
The bound is written in the same docstring.

**CX1-3, declined, a Minor.** The card shows one status: the plan's where there is a plan, else the spec's. That is the page's rule from before
this wave, and a readable status of the spec is not shown either. Row W5 stands "in place of 'no status declared'", and here that is not said.

**CX1-1, declined, a Minor.** It needs two numbered commits for one pull request, in one second, and on two sides of a merge. In a history
without a merge git lists the later commit first. Backlog #1158 was about two documents, and that case is held. The bound is written in its row.

**CX1-6, declined.** Every document link of the page is written so, and the change adds no new rule. No spec or plan has such a name.

**CX1-7, declined.** It needs an injected failure of closing a lock file. Both halves read it, and neither saw it happen.

**CX1-8, fixed with the fold:** the whole branch passes now, with 0.9 s to spare, and the fold adds mutations.

**CL1-5, fixed in the stated bound.** The generator's own suite holds the first of the three.

**Flagged lines.** The absent data file is what the spec asks for (G2), as in the rounds of Task 2. The line on a missing `docs/explainers`
folder was answered "not a loosening" by Codex in both of its rounds of Task 2, on the same lines: the generator makes its page root, and no check relied on the refusal.

**Thrashing or prose floor?** Neither: this is the first round of this subject.
