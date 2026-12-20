# explain-w2-t9 — round 4 coordinator disposition

Reviewed head: 1b111202df0d4bf4e376eda6d160afc137f424f3 (the round-3 record; no code changed since round 3's head).

REVIEW GAP: codex — alternation (round 1 ran both halves; rounds 2+ alternate, and round 3 was Codex's)

This is the fourth bug hunt, which is the round cap: a finding below BLOCKER is filed, not folded. Claude's verdict is
**CONVERGED**, with two LOWs and nothing at BLOCKER, HIGH or MEDIUM. It traced each of the three focus items:

- **The round-2 catch-all.** No recorded raise equals a passing expected value. The one input that would pass on a raise
  shares its case with one that fails on a raise.
- **The post-Task-10 copy.** All three readers' mutations were killed by their named cases: 17/17, 51/51 and 14/14.
- **The CX3-L1 ruling.** The other two readers, left unprobed in round 3, give no traceback for the same input:
  gen-goals-page rc 0 with the key escaped, check-group-claims rc 1. The defect is check-anchors' alone, and the
  DECLINED ruling's reasons hold.

**Is this round thrashing?** No. CL4-L1 is an error in round 3's record, not a defect a fix introduced. CL4-L2 comes from
the reader migration (6a35e6d4d). Round 3 had no fix-caused finding, so there are no two consecutive fix-caused rounds
in one component.

## CL4-L1 — LOW — round 3's record overstated what Codex re-ran — FIXED (corrected here)

The round-3 coordinator doc says of the three decoy guards: "Codex re-ran it this round, and it holds." Codex's own
`## Checked` section says it did **not** re-run the three decoy mutants this round. **Correction:** in round 3 the
decoy result rested on round 1's evidence. Round 4's Claude half re-ran all three, and each guard goes NOT MET naming
its decoy. The round-3 doc is left as written; this paragraph is its correction.

## CL4-L2 — LOW — a repeated JSON key in the data file silently wins — FILED (backlog #1013)

All three readers read `docs/backlog-page.json` with a plain `json.load`, so a repeated key keeps only its last copy.
Measured: a stale first `roots` key, or a repeated depends `"19"`, gives check-anchors rc 0. Task 8's `load_page_data`
refuses repeated keys. It stays LOW because gen-backlog-page's Task 8 self-test reads the same file through
`load_page_data` and goes red, and after Task 10 the generator's `main` refuses the file too. Filed at the cap as backlog
#1013, which also records the declined CX3-L1 so the two reader-input gaps sit in one row.

```yaml
round: 4
fixes_nontrivial: false
subject: explain-w2-t9
halves:
  codex: gap
  claude: ran
findings:
  - {id: CL4-L1, severity: Low, aim: instrument, fix_induced: false, component: review-record, disposition: fixed}
  - {id: CL4-L2, severity: Low, aim: deliverable, fix_induced: false, component: wave2-data-readers, disposition: filed}
```
