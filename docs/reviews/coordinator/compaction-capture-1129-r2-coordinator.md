# Backlog #1129 and #1130, the capture before a compaction: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: compaction-capture-1129
halves:
  claude: alternation
  codex: ran
findings:
  - id: CX2-1
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: the owner's words
    disposition: fixed
    summary: "A human turn whose text comes out empty makes the warning say that no turn is human. Called Major by the reviewer."
  - id: CX2-2
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: the owner's words
    disposition: fixed
    summary: "The comment and the case name say that a prompt without a time stays where it was; it stays beside the one before it. The words are changed, the order is kept. Called Major by the reviewer."
  - id: CX2-3
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: the shared wait
    disposition: declined
    summary: "Releasing the lists of prompts after the wait grows with the transcript: 0.004 s for 100,000 prompts. Called Major by the reviewer."
  - id: CX2-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the shared wait
    disposition: fixed
    summary: "Splitting the whole transcript into lines also holds the interpreter lock and the bound does not name it. The bound now does. Called Major by the reviewer."
  - id: CX2-5
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the shared wait
    disposition: fixed
    summary: "A source that raises SystemExit is reported as late, not with its own reason."
  - id: CX2-6
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: the owner's words
    disposition: fixed
    summary: "The answer loses its own trailing space even when the harness added no words after it."
  - id: CX2-7
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the self-test
    disposition: declined
    summary: "A held source is let go after 4 s of real time, and one expected value is built from the list of sources."
```

REVIEW GAP: claude — alternation

Codex alone. No Blocker, and no other person's text shown as the owner's.

**CX2-2.** A prompt with no time was sent right after the one before it in the file, so it moves with that one. Keeping its index among prompts that are sorted by time would put it between two messages it has nothing to do with. No record of that kind was found in a real transcript. The behaviour is kept; the words were wrong.

**CX2-3, declined.** The window that is read is at most 256 MB. The owner's prompts in the largest real one are counted in tens, and 100,000 of them cost 0.004 s to release. The wait keeps WRITE_MARGIN for what comes after it.

**CX2-4.** True as a missing cause, harmless in size: one split of the largest transcript on this machine, 223 MB in 83,189 lines, takes 0.39 s, against 11 s for the whole capture. Reading in pieces is not needed; the bound names the cause with this number.

**CX2-7, declined.** The hold has a limit so that a capture which waits for every source fails its case and does not hang the run. The passing path does not use the clock: the held source is let go when the snapshot is there. It could go wrong if the three quick sources, which read nothing slow, needed more than 4 s; a longer hold is paid by every mutation that removes the shared wait, and the sweep has no room. The expected value names the one source that was held, which is what the case claims.

**Thrashing: NO.** Round 1 was the first hunt and had no repair before it, so there are not two rounds in a row with a finding that a repair caused.

**Loosening.** The reviewer calls the queued message, now accepted as a prompt, a loosening. It is what backlog #1130 asks for: such a message is the owner's by the same `origin` rule as before, and it only enters a text headed RECORDED, never a gate. The other two: not a loosening, agreed.

**FOLD: coordinator** — four small changes. Round 3 goes to Codex.
