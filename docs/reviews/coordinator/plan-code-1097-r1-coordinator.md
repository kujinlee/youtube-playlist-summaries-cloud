# check-plan-code small faults (backlog #1097, #1098, #1090): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: plan-code-1097
halves:
  claude: ran
  codex: ran
findings:
  - id: CL-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: manifest loading
    disposition: fixed
    summary: "A manifest that is not UTF-8, holds a very long integer or is nested very deeply is still a traceback."
  - id: CL-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: manifest loading
    disposition: fixed
    summary: "A malformed expect passes the anchor check and the shard plan, and one shape crashes the run."
  - id: CL-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: batch-ci failure reading
    disposition: fixed
    summary: "batch-ci reads a printed failure line that quotes a harness report line as a second failure, and ejects an innocent pull request."
  - id: CL-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: failure lines of a red control
    disposition: fixed
    summary: "The failure forms leave out DRIFT lines, so row 1090 says slightly too much."
  - id: CL-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: record files as data
    disposition: fixed
    summary: "The real-tree settings case names shipped files and lists none."
  - id: CX-1
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: record files as data
    disposition: declined
    summary: "check-plan-code.py is not declared as a reader of the new record files, although its self-test copies the folder."
  - id: CX-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: failure lines of a red control
    disposition: fixed
    summary: "The failure matcher misses DRIFT lines, takes a sentence opening with FAIL as a failure, and cuts long names."
  - id: CX-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: manifest loading
    disposition: declined
    summary: "Calling anchor_problems or home_escape_problems directly with a non-text edit now raises TypeError."
  - id: CX-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: manifest loading
    disposition: fixed
    summary: "Row 1098 says an entry is refused by name, but a badly named one is given by its number."
```

Both halves read `107108e49`. The Claude half also applied all 35 new mutations by hand; each died through the case it names.

**CX-1, declined; its text point is taken.** The dependency is real: the suite of `check-plan-code.py` copies a sample of the tree, and a dangling link among the files makes the copy fail. The comment in `DATA_PATHS` written for backlog #1087 already states this and why the script is not listed: only the KIND of a file (a dangling link) can change the result, never its text, and `ci.yml` runs that self-test on every pull request, so such a change is red there without a sweep. Listing the script would select its 552 mutations for every edit of a record, which is what row #1097 is about. The Claude half traced the opens and listings of 125 of 126 suites and found one script that reads these files as records. What is wrong is the closing text of row #1097, which says each file has one reader. It will say that one script is declared, and the comment for the new keys will point to the bound.

**CL-1 and CL-2, to be fixed.** Both are older than this change, but row #1098 says malformed entries are refused by name in every mode, so they belong here. Real manifests are not affected: all 11001 entries have a text or a list of texts.

**CL-3, to be fixed.** The reviewer ran the real functions on constructed input. The risk existed for text inside the tail; this change widened it to 40 lines.

**CL-4 and CX-2, one fix.** `[DRIFT]` is added. A sentence that opens with `FAIL` may still be shown: an extra line in a report about a suite that is already red hides nothing, while a narrower pattern could drop a real one. The cut at 300 characters is stated in the function. Row #1090 will say "failure lines in the forms it knows".

**CX-3, declined as a behaviour change.** Both reviewers found that every caller passes what `load_manifests` accepted. The two functions get one line in their docstrings that says so.

**CL-5 and CX-4, to be fixed** as the reviewers propose.
