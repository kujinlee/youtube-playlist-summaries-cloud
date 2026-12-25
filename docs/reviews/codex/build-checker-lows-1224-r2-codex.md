<!-- codex-review: model=gpt-6.1-terra -->

**CX-1 — MAJOR — `scripts/backlog_status.py`, `classify_rows` / `_row_number`**  
**FIX-INDUCED: yes.** Given a valid six-column backlog table containing a row whose number is 4,301 ASCII zeros followed by `1`, `_row_number` strips the zeros and accepts it as row 1. `classify_rows` then passes the original row to `gen-backlog-page.parse`, which raises Python’s integer-conversion `ValueError` because the original number has 4,302 digits. The row should be handled consistently and reported by name rather than reaching that conversion error. I reproduced this with a valid table header and `classify_rows`; the preceding version of the fix rejected the padded row in `_row_number` before it reached the parser.

## Held

All seven required self-tests ran with a temporary HOME and passed: backlog status 106/106, status ask page 28/28, reference namespace 79/79, unlinked keys 50/50, transcript references 29/29, regen pages 170/170, and prune merged worktrees 182/182.

Targeted probes also confirmed that six-digit `999999` is accepted, seven significant digits are refused by name, and padded answers name row 1. URL delimiter probes reported a key after each tested closing mark; query fragments were suppressed, and a roughly one-million-character line of URLs took about 0.34 seconds. Real Git produced the documented `revert:` and `am:` reflog labels. The six changed mutation-manifest counts matched their pins.

## Not checked

This was not an exhaustive review of claims A–I. In particular, I did not run the requested scratch mutations twice per changed case, verify that every mutation dies through its named case, or compare all three readers’ findings across the whole repository. I did not complete the generated malformed-row CLI and page matrix, the shallow and partial Git scenarios, all failure-marker paths and filesystem-clock bounds, or the requested before-and-after pruning mutations. The passing suites and targeted probes do not establish those claims.

## Loosening answers
LOOSENING-CHECK b88869bc1472: finding: row_lines accepts a row number with more than 4300 leading zeros that master rejected during integer conversion
LOOSENING-CHECK c8445c174cc5: finding: row_lines accepts a row number with more than 4300 leading zeros that master rejected during integer conversion
LOOSENING-CHECK ccf4f7ea2a50: finding: row_lines accepts a row number with more than 4300 leading zeros that master rejected during integer conversion
LOOSENING-CHECK 7c0577324d4c: not a loosening
LOOSENING-CHECK 681d4e161f9e: not a loosening
LOOSENING-CHECK 875c8f8ad69f: not a loosening
LOOSENING-CHECK 83a6c7fce9dd: not a loosening
LOOSENING-CHECK bdb0215b2271: not a loosening
LOOSENING-CHECK 69e4f96712d6: not a loosening
LOOSENING-CHECK 256f9f5ca8b4: not a loosening
LOOSENING-CHECK 33984596f11b: finding: _now returns a no-status value for a row with too few cells where master raised
LOOSENING-CHECK cc8522f1e3b5: not a loosening
LOOSENING-CHECK e0efa39c4b5a: not a loosening
LOOSENING-CHECK b13729c63b96: not a loosening
LOOSENING-CHECK 9808e98762bd: not a loosening
LOOSENING-CHECK 53618a5e2a1b: not a loosening
LOOSENING-CHECK 2ca733467fd4: not a loosening
VERDICT: NOT CONVERGED
