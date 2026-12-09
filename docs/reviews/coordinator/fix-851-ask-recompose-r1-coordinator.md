# Round 1 — `fix-851-ask-recompose` — coordinator — both halves; NOT CONVERGED (one MEDIUM to fix, two LOWs filed)

```yaml
round: 1
fixes_nontrivial: true
subject: fix-851-ask-recompose
component: ask_answerer
fix_induced: false
halves:
  codex: ran
  claude: ran
findings:
  - id: R1-CX-M1
    severity: MEDIUM
    disposition: fix
  - id: R1-CL-L1
    severity: LOW
    disposition: file
  - id: R1-CL-L2
    severity: LOW
    disposition: fix
  - id: R1-CL-L3
    severity: LOW
    disposition: fix
  - id: R1-CL-L4
    severity: LOW
    disposition: file
```

The subject is `4a1dbdcf`. The reviews are `docs/reviews/codex/fix-851-ask-recompose-r1-codex.md` and `docs/reviews/claude/fix-851-ask-recompose-r1-claude.md`.

The Claude half drove the real served path end to end on the real 28.9 MB goal-tree files, with a stubbed model:
- **with the mark:** the answer took 1.1 s, was not written into the page, and showed in the panel both before and after a stood-in Refresh;
- **control, without the mark:** the recompose took 112.1 s against the 120 s bound.

**To fix in the round-1 fold:**
- **R1-CX-M1 and R1-CL-L2 are the same defect:** `regenerated_by` searches the whole fragment. A brief, log line or code block that quotes the mark makes an ordinary page refuse write-into, with a false "rebuilt by goal-tree.py" reason. Fix: match the mark only where `page_fragment` writes it, right after `</title>`. Add the repro as a case: quoted in a `<pre>`, the mark is not honoured, and placed after the title it is.
- **R1-CL-L3:** the backlog #851 row overstates the loss before the fix. Before the fix, the panel still showed the answer after a Refresh; the real defect was the recompose cost (measured at 112 s, not 75 s) and a misleading reason. Also, the suite case's panel clause passes on the base code: say so in the case, or keep only the clauses that tell the fix apart.

**Filed, not fixed here** (other pages and other paths, both older than this branch):
- **R1-CL-L1:** the backlog-table, goals and features pages have the same defect and carry no mark. The backlog-table recompose measured 23.6 s. Filed as backlog #886.
- **R1-CL-L4:** an answer the main session writes into goal-tree.html through `--claim` is lost on Refresh, and no copy is kept. Filed as backlog #887.
