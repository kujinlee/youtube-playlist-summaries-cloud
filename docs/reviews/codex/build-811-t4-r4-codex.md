<!-- codex-review: model=gpt-6.1-terra -->

No findings in the flagged changes. The self-test reports failures through the new reporter, the row-15 assertions are preserved, and the usage-error path still returns nonzero.

`python3 scripts/ci-capacity.py --self-test` passed: 606/606 cases, rc 0.

## Loosening answers
LOOSENING-CHECK dbb83d14a742: not a loosening
LOOSENING-CHECK da5adc394ce3: not a loosening
LOOSENING-CHECK 14004497619a: not a loosening
LOOSENING-CHECK d932c4a8d3af: not a loosening
LOOSENING-CHECK 42d137f987cc: not a loosening
LOOSENING-CHECK 670d1a52a551: not a loosening
LOOSENING-CHECK 882b1cd1a561: not a loosening
LOOSENING-CHECK 25d42173d589: not a loosening
LOOSENING-CHECK 4d4eb3d840e6: not a loosening
LOOSENING-CHECK d4b90557e033: not a loosening
LOOSENING-CHECK df8fec0daae7: not a loosening
LOOSENING-CHECK f96d2df8722a: not a loosening
LOOSENING-CHECK 007ab7e68816: not a loosening
LOOSENING-CHECK c7f9e84f9272: not a loosening
LOOSENING-CHECK 810275758ee2: not a loosening
VERDICT: CONVERGED
