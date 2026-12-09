<!-- codex-review: model=gpt-6.1-terra -->

No blocker found in the round-4 redesign. Both Python self-tests passed 336/336; the other requested gates passed, and all 222 mutation edit anchors occurred exactly once. In an external scratch copy, the reworked mutation made only its intended case fail.

The scratchpad resolution and note attribution follow the stated redesign, and the documented `pick_scratch` bound matches the selection code. The loosening answers below also cover changes already present in the stated base but different from `master`.

## Loosening answers
LOOSENING-CHECK aaf31c45917d: finding: a foreign checkout without the requested hook can now run the project hook where master reported NOT RUN
LOOSENING-CHECK 310f0d015957: not a loosening
LOOSENING-CHECK 086521c531df: not a loosening
LOOSENING-CHECK c07b04ed90c7: finding: an exported project can run a usage-pace or ci-capacity hook where master refused when git could not read a repository
LOOSENING-CHECK 41f5df146e3d: not a loosening
LOOSENING-CHECK 0f42de057223: not a loosening
LOOSENING-CHECK 37c10fd441c2: not a loosening
LOOSENING-CHECK 91efcf007363: not a loosening
LOOSENING-CHECK b64b7c1c6f0a: not a loosening
LOOSENING-CHECK 1b0ee63dc27e: not a loosening
LOOSENING-CHECK c699425e03de: not a loosening
LOOSENING-CHECK 0fb250c27424: not a loosening
LOOSENING-CHECK 33dc264f2c90: not a loosening
LOOSENING-CHECK dc1aae130f8d: not a loosening
LOOSENING-CHECK 817c64551d3b: not a loosening
LOOSENING-CHECK 8215ba5b60e7: not a loosening
LOOSENING-CHECK b1d917b48070: finding: row 19 accepts the variable-based alarm spelling that master's literal-alarm check refused
LOOSENING-CHECK a5a8bd115fd1: not a loosening
LOOSENING-CHECK 8121e685925e: finding: row 19 accepts a launcher without master's single literal alarm match when the observed alarms satisfy the new check
VERDICT: CONVERGED
