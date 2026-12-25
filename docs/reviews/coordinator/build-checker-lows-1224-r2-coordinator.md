# Six small checker fixes (backlog #995, #990, #965, #945, #946, #955): round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: build-checker-lows-1224
halves:
  codex: ran
  claude: "GAP: alternation"
findings:
  - id: CX-1
    severity: Low
    aim: deliverable
    fix_induced: true
    component: row-number
    disposition: fixed
    summary: "a table row whose number is 4,301 zeros and a digit passes the row check and crashes the parser with an integer conversion error"
```

REVIEW GAP: claude — alternation

Codex gave MAJOR; it is Low here. No row in docs/backlog.md is padded, and what happens is a loud crash, not a wrong value.
It is real, and it is a loosening: the check refused that row by name before round 1's fold.

**The cause is my round 1 instruction.** Point 3 asked for leading zeros to be ignored in the two answer patterns AND in
`_row_number`. Only the answers needed it: an answer line is what a person types. A row is written by us.

**What the fold must do.**

1. `_row_number` counts the digits AS WRITTEN again, so a row number of more than `MAX_DIGITS` digits, zeros included, is
   refused by name and never reaches the parser. The two answer patterns stay as they are: an answer for `#0000001` is
   still an answer for row 1.
2. The case for padded numbers keeps its answer half. Its row half now says that a row padded past six digits is refused
   by name by each reader that meets it, and one row of 4,301 zeros and a digit is among the inputs.
3. The mutation entry "a row number's leading zeros count as digits" is turned round (the row's zeros are stripped before
   the count) or dropped if an existing entry already covers it.
4. The comment on `MAX_DIGITS` and the docstring of `_row_number` say which of the two ignores leading zeros.

**Loosening.** Three answers are this finding, and point 1 removes it. The fourth, `_now` on a row with too few cells, was
answered in round 1: backlog #990 asks for it, and `--apply` still says CANNOT RUN and writes nothing.

**Not verified by this half:** the mutations, the three readers over the whole repository, the malformed-row matrix, the
shallow and partial Git scenarios, and the pruning before and after. Round 1's Claude half ran them, on the code before
the round 1 fold. Round 3's Claude half is asked for the ones the fold touched.
