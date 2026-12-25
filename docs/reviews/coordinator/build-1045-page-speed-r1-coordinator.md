# Backlog #1045 page speed: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: build-1045-page-speed
halves:
  codex: ran
  claude: ran
findings:
  - id: CX-1
    severity: Low
    aim: deliverable
    fix_induced: false
    component: batch-reader
    disposition: fixed
    summary: "the reader does not check that the byte after the stated size is the newline git adds"
  - id: CX-2
    severity: Low
    aim: deliverable
    fix_induced: false
    component: batch-reader
    disposition: declined
    summary: "no deadline of its own when git stays alive and silent"
  - id: CX-3
    severity: Low
    aim: deliverable
    fix_induced: false
    component: batch-reader
    disposition: declined
    summary: "a failing git show whose stderr is not UTF-8 is skipped, where the old text mode raised"
  - id: CX-4
    severity: Low
    aim: deliverable
    fix_induced: false
    component: suite-coverage
    disposition: fixed
    summary: "the truncated-batch case passes when the version is dropped whole"
  - id: CL-1
    severity: Low
    aim: deliverable
    fix_induced: false
    component: suite-coverage
    disposition: fixed
    summary: "the case for a working copy equal to the last commit cannot fail for what its name says"
  - id: CL-2
    severity: Low
    aim: deliverable
    fix_induced: false
    component: suite-coverage
    disposition: fixed
    summary: "no case asks that a batch answer be a blob"
  - id: CL-3
    severity: Low
    aim: deliverable
    fix_induced: false
    component: prose
    disposition: fixed
    summary: "a comment still says attach_history runs git show once per version"
  - id: CL-4
    severity: Low
    aim: deliverable
    fix_induced: false
    component: prose
    disposition: fixed
    summary: "the row says each text is parsed once, which is true of page_chrome only (also CX-5)"
```

Codex: NOT CONVERGED (it rated CX-1 and CX-2 BLOCKER). Claude: CONVERGED, four MINOR. Both ran both suites: 348 of 348 and
243 of 243. The Claude half built the page with the old and the new code: the same bytes, and the same history on 24
fixture states.

- CX-1: fixed, and ruled Low, not a blocker. The reproduction is a hand-written stream; Codex says it did not establish that
  a healthy git writes one. The check is one comparison, so the reader makes it and falls back to `git show`.
- CX-2: declined. Codex says itself that this wait is not new: the 525 `git show` calls before it had no deadline either. The
  served rebuild has the server's own process-group deadline. A person who runs the build by hand sees it stand still.
- CX-3: declined. What decides is git's exit code, now as before. The old exception came from decoding an error message
  nobody reads; it reported nothing about the version.
- CX-4, CL-1, CL-2: fixed. Each case asserts the history it is about, and each gets the mutant that survived.
- CL-3, CL-4 (and CX-5): fixed in the text. The composer's own second parse, about 1.8 s of 46, is left as it is and the row
  says so.
