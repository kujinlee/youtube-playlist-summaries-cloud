# subject-s1-declare — r4 coordinator (re-check of code changed after r3)

REVIEW GAP: claude — alternation (r3 was the Claude half; this re-check is Codex only)

**Why a round 4 exists.** r3 CONVERGED on d201c152. PR #745's CI then failed `check-fixture-variation`: five
`brief-compose.py` parameters (`compose_page` generated_at/src_text/title, `with_subject_line` content/line) were
called with one value only. Commits c771f9800 and 84cf3fcd7 added self-test case 2b.11 (test-only) and the docstring
count 339. Per the owner's 12-10 ruling, a re-check of changed code is not a longer bug hunt; it reviewed only that
diff.

| id | severity | ruling | fold |
|---|---|---|---|
| R4-CX-M1 | MEDIUM | accepted — the fixture held one `</style>`, so "the FIRST" was unasserted | fixture now holds two `</style>`; exact result asserted. Control: `partition` → `rpartition` turns 2b.11 red (checked by hand) |
| R4-CX-M2 | MEDIUM | accepted — `src_text` and `generated_at` were never shown to change the page | four composes, each varying ONE of title / src_text / generated_at against a base; all four pages distinct, and the varied title and stamp appear. Control: a constant `generated_at` in `compose_page` turns 2b.11 red (checked by hand) |

Both findings were in a test case written after r3; neither touches production code (Codex confirmed the post-r3
commits are test-only). Self-test 339/339; fixture variation OK.

## Machine-readable

```yaml
round: 4
fixes_nontrivial: false
subject: subject-s1-declare
halves:
  codex: ran
  claude: gap
findings:
  - {id: R4-CX-M1, severity: Medium, aim: instrument, fix_induced: true, component: brief-compose-selftest, disposition: fixed}
  - {id: R4-CX-M2, severity: Medium, aim: instrument, fix_induced: true, component: brief-compose-selftest, disposition: fixed}
```
