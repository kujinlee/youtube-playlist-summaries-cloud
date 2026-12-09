<!-- codex-review: model=gpt-6.1-terra -->

Reviewed head: 4033d1a9d508548927b423b505c39b635c73545a

Findings: none

The requested checks completed:

- `sweep-costs.py --fit`: “FITS — schedule: … 7958 s against a 7980 s budget”; “FITS — other: … 4009 s against a 4080 s budget.”
- `sweep-costs.py --self-test`: “66/66 passed”
- `ci-capacity.py --self-test`: “899/899 self-test cases passed”
- `check-sweep-growth.py --base origin/master`: “OK — covered by the allowance.” It calculated 7,941.8 s of growth against 7,942 s of allowance.
- `check-review-recorded.py --self-test`: “365/365 passed”
- `check-fixture-git-isolation.py`: “ok — 119 --self-test script(s) run inside fixture_git.isolated(), 0 exempt; 125 file(s) each imported once under the audit hook with no launch observed and no direct launcher call at module level, in 3.3s”

## Loosening answers
LOOSENING-CHECK aaf31c45917d: finding: in a foreign checkout the project hook can allow a command that the foreign checkout's hook refused
LOOSENING-CHECK 310f0d015957: not a loosening
LOOSENING-CHECK 086521c531df: not a loosening
LOOSENING-CHECK c07b04ed90c7: not a loosening
LOOSENING-CHECK 8b576bac2ab2: not a loosening
LOOSENING-CHECK f128ce9f17be: not a loosening
LOOSENING-CHECK d0aabb5c01b7: not a loosening
LOOSENING-CHECK ed66651ee1c8: not a loosening
LOOSENING-CHECK bf03d82db5f0: not a loosening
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
LOOSENING-CHECK b1d917b48070: not a loosening
LOOSENING-CHECK a5a8bd115fd1: not a loosening
LOOSENING-CHECK 8121e685925e: not a loosening
LOOSENING-CHECK e9579a5a5886: not a loosening
LOOSENING-CHECK f589f2b6c062: not a loosening
LOOSENING-CHECK 333656c1a03b: not a loosening
LOOSENING-CHECK 349059a19e8f: not a loosening
VERDICT: CONVERGED
