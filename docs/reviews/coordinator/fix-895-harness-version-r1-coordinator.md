# Round 1 — `fix-895-harness-version` — coordinator — both halves; one BLOCKER, two version headers can read as current

```yaml
round: 1
fixes_nontrivial: true
subject: fix-895-harness-version
halves:
  claude: ran
  codex: ran
findings:
  - {id: X1-H1, severity: High, aim: deliverable, fix_induced: false, component: header-read, disposition: fixed}
  - {id: CL1-L1, severity: Low, aim: deliverable, fix_induced: false, component: header-read, disposition: fixed}
  - {id: X1-M1, severity: Medium, aim: deliverable, fix_induced: false, component: inventory-reader, disposition: filed}
  - {id: X1-L1, severity: Low, aim: deliverable, fix_induced: false, component: ask-claude, disposition: declined}
  - {id: CL1-L2, severity: Low, aim: deliverable, fix_induced: false, component: ask-claude, disposition: fixed}
  - {id: CL1-L3, severity: Low, aim: deliverable, fix_induced: false, component: ask-claude, disposition: fixed}
```

**Q0:** one local addition to the publishability scan (backlog #895): the tool list's version header is compared with the
installed `claude`. Instrument: the self-test, its mutations, and a fake `claude`.

**Subject:** the code at `035bf2b1`. Reviews: `docs/reviews/codex/fix-895-harness-version-r1-codex.md` (NOT CONVERGED) and
`docs/reviews/claude/fix-895-harness-version-r1-claude.md` (CONVERGED).

**`disposition: fixed` records what the fold is briefed to do, and `filed` what the landing is; each is true once that lands.**

- **X1-H1 and CL1-L1** are one defect, graded High and Low. The higher grade stands. **Decided:** the version counts only when
  the file has exactly one `claude --version` header and it stands before the first tool name. Anything else is `not checked`.
- **X1-M1.** `check-inventory.py` reads the scan report and ignores the new `tool_list` status. The Claude half ran it with each
  status and got the base's result. The inventory has never known the list's age, so nothing gets worse here, and the change
  belongs to another script. It becomes a backlog row at landing.
- **CL1-L3.** The version suffix gets a length limit, so a warning cannot be megabytes long. **X1-L1**, and CL1-L3's other part,
  a size limit on the read, are declined: the program asked is the user's own `claude`, and the time limit stays. The bound is
  stated in the docstring.
- **CL1-L2.** The reason no longer denies that a file exists when its interpreter is the missing part.

**The departure from the row** (NOT CHECKED, rc 0, where it asks for CANNOT RUN): the Claude half judged it honest; Codex judged
it honest for a person and inadequate for a program that drops the status, which is X1-M1. It stays, and the closing note says so.

**Not covered by either half:** Linux, and the manifest's other 233 mutations.

**Next:** round 2, one half (Codex), on the fold.
