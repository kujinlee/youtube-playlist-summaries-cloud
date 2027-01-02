# Explain wave 5 Task 3 (backlog #1147): round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: false
subject: explain-w5-task3
halves:
  claude: gap
  codex: ran
findings:
  - id: CX2-1
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: the commit words of gen-goals-page.py
    disposition: declined
    summary: "A git that needs more than 20 seconds to name its newest commit is now told as 'unknown'; main had no time limit."
  - id: CX2-2
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: the commit words of gen-goals-page.py
    disposition: fixed
    summary: "With a damaged commit the page names the commit and says 'unknown' of its day, where the plan said that all three places agree."
  - id: CX2-3
    severity: Minor
    aim: instrument
    fix_induced: true
    component: w5_words_rule of check-explain-waves.py
    disposition: declined
    summary: "A page with no footer whose pull request line held the footer's own words would be MET."
```

REVIEW GAP: claude — alternation

Codex alone, on 261347c5f: NOT CONVERGED, two Majors and one Minor. As ruled: no Blocker, no Major, three Minors. I lowered both Majors, so the reasons are given in full.

**CX2-1, lowered and declined.** The evidence is a runner that sleeps 21 seconds. `git rev-parse` reads one or two small files and `git log -1` one commit; no repository was shown where either takes 20 seconds. The third lookup, the one for the cards, had this same limit on origin/master, and so has every other git call of the page. Where it does occur, "unknown" is true: git gave no answer. With no limit, a git that hangs would hang the page's build.

**CX2-2, lowered; the plan's sentence is fixed, the code is not changed.** I ran it: with the newest commit's object gone, `git rev-parse` exits 0 and names the commit, and `git log -1` exits 128. So the page says `unknown · 19b0c8f`. Both halves are true: git knows the commit's name and not its day. The Major of round 1 was a page that said a false thing ("no commit yet"); this page says none. What was wrong is row W2 of the plan, which promised that the three places say the same; it now says that each place answers for its own question, and names the limit of 20 seconds.

**CX2-3 declined.** The generator writes `on N documents` in a pull request line and ends the element there; no line of it can be followed by `, N with a milestone spine`. The page that would be MET has to be written by hand.

**The loosening answers.** The ones about the data file of the roots and `docs/backlog-page.json` are Task 2's approved behaviour (spec G1 to G3), reviewed in its three rounds. The ones about a git that cannot be started are right today: origin/master ended in a traceback, and this head writes a page that says `unknown`. Row W3 (exit 2, nothing written) is Task 4's, and the pull request says so.

**The bet is won.** No state was shown in which the page says a false thing, and no fix of round 1 made a Major as ruled.

**Thrashing or prose floor?** Not asked by the count (two rounds). For the record: this round's three findings are in lines that round 1's fix wrote; round 1's were not in lines of a fix. One such round is not two in a row.

The round's only change is one sentence of the plan. The loop ends after two rounds in a row without a substantial fix, and this is the first, so round 3 is owed: the Claude half, which is also given the two lowered Majors to refute.
