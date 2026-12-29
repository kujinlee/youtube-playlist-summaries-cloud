# The compaction hook reads the model's real window: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: elastic-window-1118
halves:
  codex: ran
  claude: ran
findings:
  - id: CL-1
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: compaction boundary hook
    disposition: fixed
    summary: "After a /model switch to a 200k model the hook still reads the old 1M model and holds past the new one's limit."
  - id: CX-1
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: compaction boundary hook
    disposition: fixed
    summary: "The same as CL-1, found by the other half; its second part, a synthetic row with no usage, is declined below."
  - id: CL-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: compaction boundary hook
    disposition: fixed
    summary: "The docstring says early, never late; a known 200k model at a setting above 200k is held up to 450k."
  - id: CX-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: compaction boundary hook
    disposition: fixed
    summary: "No case notices when the [1m] suffix rule is narrowed to one id."
  - id: CL-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: compaction boundary hook
    disposition: fixed
    summary: "A synthetic last row lets a compaction through in the middle of work; row 1118 does not name that exception."
  - id: CL-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: compaction boundary hook
    disposition: fixed
    summary: "The first 1M version of Sonnet and of Fable is pinned by no case."
  - id: CL-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: compaction boundary hook
    disposition: fixed
    summary: "The list of settings with no headroom leaves out those above 200k under a 200k limit."
  - id: CL-6
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: compaction boundary hook
    disposition: fixed
    summary: "Three small clauses can be lost with no case red."
```

Both halves read `b1bd203c3`, both ran the suite (115 of 115) and both say NOT CONVERGED. All 15 new mutations went red through their named cases in both halves.

**CL-1 and CX-1 hold, and they are one defect.** The transcript records a switch before the first call on the new model. I read such a pair in a real transcript
(2026-12-24T02:50:54): a user row whose content begins `<command-name>/model</command-name>`, then one that begins `<local-command-stdout>Set model to`. Ruling:
`scan` notes either row when it comes after the last assistant usage, and a later assistant usage clears the note. While it stands, the limit is 200,000. A `/model` that was opened
and cancelled is then judged early too, which is the safe side. A switch that the transcript does not record is a bound, and the docstring states it.

CX-1 asks for more: hold only when the active model can be proven. No hook input names the active model, so that would hold nothing again, which is the defect this branch repairs.
Its second part is declined: an assistant row with no usage does not say that the model changed. The 94 synthetic rows on disk that CL-1 counted all carry a usage of zero, and with one of
those the hook allows.

**CL-2 holds, and the code is closed, not only the sentence.** An id that parses as a Claude model and is not on the 1M list gets 200,000. Only an id that cannot be parsed, an absent one, and a
subagent's offer keep the older guess from the setting. At the owner's setting of 200,000 nothing changes. A model run at 1M through the older beta without a `[1m]` in its id is compacted early.

**CX-2, CL-4, CL-6** get cases. **CL-3:** the row names the exception, the code stays: that row is what ends a hold after a failed call. **CL-5:** the docstring's list is corrected.

The loosening is the purpose: on a 1M model an offer below 300,000 is held where master allowed it, by the owner's decision of 2026-11-06 (backlog #537).

The fold goes to a fresh subagent. The next round is one half. The round cap: from the 4th bug hunt findings are filed unless a Blocker.
