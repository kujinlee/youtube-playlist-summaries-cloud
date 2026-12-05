# Round 1 — `build-811-t3` — coordinator

```yaml
round: 1
fixes_nontrivial: true
subject: build-811-t3
halves:
  claude: ran
  codex: ran
findings:
  - {id: R1-CX-B1, severity: BLOCKER, aim: deliverable, fix_induced: false, component: push-resolution, disposition: fix}
  - {id: R1-CX-B2, severity: BLOCKER, aim: deliverable, fix_induced: false, component: command-reader, disposition: fix}
  - {id: R1-CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: mutations, disposition: fix}
  - {id: R1-CL-B1, severity: BLOCKER, aim: deliverable, fix_induced: false, component: push-resolution, disposition: fix}
  - {id: R1-CL-B2, severity: BLOCKER, aim: deliverable, fix_induced: false, component: push-resolution, disposition: fix}
  - {id: R1-CL-B3, severity: BLOCKER, aim: deliverable, fix_induced: false, component: push-resolution, disposition: fix}
  - {id: R1-CL-B4, severity: BLOCKER, aim: deliverable, fix_induced: false, component: command-reader, disposition: fix}
  - {id: R1-CL-H1, severity: High, aim: deliverable, fix_induced: false, component: decide, disposition: fix}
  - {id: R1-CL-H2, severity: High, aim: deliverable, fix_induced: false, component: push-resolution, disposition: fix}
  - {id: R1-CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: command-reader, disposition: fix}
  - {id: R1-CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: push-resolution, disposition: fix}
  - {id: R1-CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: decide, disposition: fix}
  - {id: R1-CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: mutations, disposition: fix}
```

**Root cause shared by the six BLOCKERs:** the update reader tries to MODEL git's semantics (refspec DWIM, `@`,
the configured default, per-remote refspecs, cwd/GIT_DIR changes, xargs word order) and admits whatever its model
resolves. Every gap in the model is a fail-open.

**Fold direction:** invert it. The replacement exception applies only to an ALLOW-LISTED shape the reader resolves
exactly: explicit remote `origin`; exactly one explicit refspec of the form `<name>`, `HEAD:<name>`,
`<name>:<name>` or `refs/heads/<name>` (optional leading `+`); no `-c`; no git-affecting environment (GIT_* prefix
or export); no directory change the reader does not model; nothing that depends on configuration. Every other
update, and any `git` invocation the reader cannot place (xargs and the like), is a COUNTING start with empty
`replaces`. CX-M1 and CL-L3 are the same manifest entry.
