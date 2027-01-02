# Explain plugin wave 5, the plan: round 3 ruling (coordinator)

REVIEW GAP: codex — alternation

```yaml
round: 3
fixes_nontrivial: true
subject: explain-w5-plan
halves:
  claude: ran
  codex: gap
findings:
  - id: CL3-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: Task 5
    disposition: fixed
    summary: "The link rule, built as the plan says, turns every 'Explained by' topic link into plain text, and no named case is sure to fail."
  - id: CL3-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: Task 5
    disposition: fixed
    summary: "With no backlog page in the page root, a card says 'no such backlog row' of a row that exists."
  - id: CL3-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: Task 3
    disposition: fixed
    summary: "The words of W2 stand in three places, not two, and the card cuts them to eight characters."
  - id: CL3-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: Task 3
    disposition: fixed
    summary: "A document listed under 'Header not read' is also counted among those that declare no anchor."
  - id: CL3-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: Task 3
    disposition: fixed
    summary: "parse_status does not return the line's text that W5 prints, and the plan does not say where it is read."
  - id: CL3-6
    severity: Minor
    aim: harness
    fix_induced: true
    component: Task 3
    disposition: fixed
    summary: "The commit time is in whole seconds, so two commits of one second have no newest."
  - id: CL3-7
    severity: Minor
    aim: harness
    fix_induced: true
    component: Task 3
    disposition: fixed
    summary: "'Armed' is a word of another check; a claim is well formed or not."
  - id: CL3-8
    severity: Minor
    aim: harness
    fix_induced: true
    component: Task 6
    disposition: fixed
    summary: "The plan does not say which helper scripts run beside the generator of WAVE5_BASE."
  - id: CL3-9
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: Task 4
    disposition: fixed
    summary: "The example format leaves commit order, grouping and what is committed to guess."
```

Claude says NOT CONVERGED. All nine findings are accepted; "fixed" means that the fold which follows makes the change.

**What I read myself.** In `scripts/page_markup.py`, `page_absent` is true for every name that is not in the `only_pages` list,
and `key_link` asks it before it links a page. `pages_here` of `scripts/goal-tree.py` gives that list the names of generated
pages only. So CL3-1 follows from the code. `key_html` of the same file already asks `missing_row` first, which is the model
for CL3-2. The other findings I take from the review's trials and quotations.

**How each is settled**

- **CL3-1.** The list also holds the topic pages that are in the page root. The topic field of `w5_cards` is the link's address,
  and a topic page named without its link is NOT MET.
- **CL3-2.** "No such backlog row" is said only of a row that `missing_row` finds missing; else the number is plain text.
- **CL3-3.** All three places say the whole words, and the case reads the visible text.
- **CL3-4.** A document under "Header not read" is not in the count of documents that declare no anchor.
- **CL3-5.** The line's text comes from `page_markup.py`, from the same read of the line that `parse_status` uses. There is no
  second reader.
- **CL3-6.** The worlds set their commit times at least one second apart.
- **CL3-7.** "Well formed" and "not well formed".
- **CL3-8.** The old page is built by the whole `scripts/` folder of `WAVE5_BASE` over today's documents.
- **CL3-9.** The plan says the order, the grouping by subject, and what is committed.
- From the review's table: `w5-served-alone` counts links to pages, not the `/src/` links, which the server answers.

**The bet is lost.** It allowed one Major, but it also said "lost if a wrong build is found that every target accepts", and
CL3-1 is a build that no target is sure to refuse. The whole look at the clauses, owed since round 2, is done: every other clause
has a case that breaks it. That table was made mostly by reading, since no target exists yet.

**Thrashing or prose floor?** Neither is armed. No finding is in a line of round 2's fold. Three Minors are in lines of round 1's
fold; the one Major and the other five Minors are in the plan's first text. Majors by round: ten, four, one. Round 4 is the last
bug hunt under the cap: Codex alone, on the tree after this fold. From it, a finding that is not a Blocker is filed, not folded.
