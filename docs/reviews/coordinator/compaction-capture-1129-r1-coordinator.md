# Backlog #1129 and #1130, the capture before a compaction: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: compaction-capture-1129
halves:
  claude: ran
  codex: ran
findings:
  - id: CL-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the shared wait
    disposition: fixed
    summary: "The owner's words are picked out after the shared wait, on the main thread. A slow pass still costs the whole snapshot."
  - id: CX-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the shared wait
    disposition: fixed
    summary: "The same as CL-1. What is left for one record of 165 MB is a stated bound."
  - id: CL-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the NOT EXTRACTED warning
    disposition: fixed
    summary: "One queued message silences the warning that the typed prompts are no longer recognised. A loosening."
  - id: CX-6
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the NOT EXTRACTED warning
    disposition: fixed
    summary: "The same as CL-2."
  - id: CX-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: which queued records are the owner's
    disposition: fixed
    summary: "isSidechain and isCompactSummary inside the attachment are not looked at. Called a Blocker by the reviewer; no such record is known."
  - id: CX-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: which queued records are the owner's
    disposition: fixed
    summary: "A queued prompt with a text block beside a tool_result block is taken as the owner's. Called a Blocker by the reviewer; no such record is known."
  - id: CL-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the order of the prompts
    disposition: fixed
    summary: "Prompts are sorted by the text of the time stamp, so a stamp that is no time, or has another format, is misplaced."
  - id: CX-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the order of the prompts
    disposition: fixed
    summary: "The same as CL-4, with UTC offsets. Called Major by the reviewer; every stamp in the real transcript has one format."
  - id: CL-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the shared wait
    disposition: fixed
    summary: "One very large record holds the interpreter lock past the wait, and the docstring does not say so. The bound is stated."
  - id: CX-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the shared wait
    disposition: declined
    summary: "The same cause as CL-3. Called Major by the reviewer. Parsing in a process of its own is declined; the bound is stated instead."
```

Both halves read `28be7870f`: NOT CONVERGED. The design holds in both readings: a hung `gh`, a hung `git` and both together each cost only their own section, and no process is left behind. What is wrong is one step left outside the wait, one warning made weaker, and three small rules about records.

**Measured by the coordinator for this ruling** (counts only, one real transcript, 55,859 lines): 30,402 time stamps, all of the one form `9999-99-99T99:99:99.999Z`, and the other lines have none; the largest line has 761,558 characters; 11 queued messages with `origin.kind == human`, their prompt a text (10) or a list of text blocks only (1), none with `isMeta`, `isSidechain` or `isCompactSummary` inside the attachment. All 11 carry a `source_uuid`, and none of those ids is the `uuid` of a `user` record in the file. So the rule that counts one id once never had to act there, and its assumption about the id is NOT confirmed by this file. It stays, because a message shown twice would be the only harm without it.

**Fixed, CL-1 and CX-3.** `owner_items` belongs inside the `transcript` source, so that the wait covers it. The regular expressions of `_prompt_text` are quadratic over many openers without a closer (20 s for 200 kB, older than this change) and hold the interpreter lock: plain `find` calls give the same answer in linear time.

**Fixed, CL-2 and CX-6.** Text turns and prompts are counted for each form. A form that has text turns and no recognised prompt is named NOT EXTRACTED, beside the prompts that were read from the other. The line says `may`, since a window that holds only teammates' turns looks the same.

**Fixed, CX-1 and CX-2.** The attachment's own three flags are checked as the outer record's are, and a queued prompt holding any `tool_result` block is not the owner's. The severity is lowered: no such record was found, and the section's heading already says recorded, not proven.

**Fixed, CL-4 and CX-5.** Sorted by the parsed time; a stamp that does not parse is treated like a missing one and stays where it was.

**Stated as a bound, CL-3; CX-4 declined.** One record of a hundred megabytes or more holds the interpreter lock in a single call, and the wait then ends late (0.35 s for 165 MB of one string; over the whole limit for a 229 MB record). The largest real record is under 1 MB. A process of its own for the parse would repeat the capture's structure one level down for a record nobody has seen. The docstring names the bound with these numbers.

**Loosening.** `efd402e621ef`, queued attachments with a human origin are now accepted: this is backlog #1130 itself, intended; what is admitted is narrowed by CX-1 and CX-2. `3f8bc8969376`, the warning: real, repaired by CL-2. `9e0e8b2207ac`: not a loosening.
