# Explain wave 3 Task 4: round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: true
subject: explain-w3-task4
halves:
  codex: alternation
  claude: ran
findings:
  - id: CL-1
    severity: Blocking
    aim: deliverable
    fix_induced: true
    component: the legend of the features page
    disposition: fixed
    summary: "w3-home-page-unchanged reads NOT MET because rounds 1 to 3 reworded a legend paragraph that the approved spec holds fixed"
```

REVIEW GAP: codex — alternation

FOLD: coordinator — the finding names its fix: one paragraph and its two held pieces go back to the text of the base, word for word; one backlog row

**CL-1 is right, and CI would have failed on it.** Rounds 1 to 3 corrected the legend's account of the keyword matches. The approved spec's P7 (c) lists what may
differ on this repository's page, and that paragraph is not in the list. Setting it aside would change an approved spec, so the old words are back and the better
ones are filed as backlog #1089, which needs the owner's agreement to one more exception. This takes back the wording part of r1 CX-3 and CL-5, r2 CX-2,
and r3 CX-2 and CX-3; those findings are true of the page and now live in that row.

**Why three rounds missed it:** the self-test cannot see this repository's page, and nobody ran the target itself after the rewording.

**Thrashing or prose floor?** The rounds kept correcting one sentence, and this finding comes from round 1's fold, not from round 3's. The fold removes the
sentence from the task, so there is nothing left there to correct.

**Run by the coordinator after the fold:** `w3-home-page-unchanged` MET, 45 nodes; `w3-held-words` MET, 45 pieces; self-test 358 of 358; every anchor resolves once.
Not run: the older mutations and the whole wave step, which CI runs.
