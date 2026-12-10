<!-- codex-review: model=gpt-6.1-terra -->

No findings established in the scoped round 4 fix. The direct `bin/python3` replacement is refused, and all six new mutation entries made their named cases fail.

The adversarial exercise was **not exhaustive**: I did not run a custom multi-suite attempt for every writable world location or startup input. The symlink-path exercise covered a symlinked PATH entry, a chained `python3` link, and a world below a symlinked directory; it ran successfully. A missing command was refused at world construction, and a replacement with a relative link was refused by `boundary`.

**Commands run**

- `python3 scripts/mkt_isolate.py --self-test` — passed, 102/102.
- `python3 scripts/check-explain-wave1.py --self-test` — passed, 176/176.
- `python3.12 scripts/mkt_isolate.py --self-test` — passed, 102/102.
- `python3.12 scripts/check-explain-wave1.py --self-test` — 175/176: the parent was Python 3.12 while `python3` on PATH was 3.14, so the foreign-path premise saw 3.14 standard-library files.
- The same Python 3.12 acceptance self-test with `python3` on PATH pointing to Python 3.12 — passed, 176/176.
- Applied each of the six new `scripts/mutations/mkt_isolate.json` entries independently to one external scratch copy and ran its self-test — all six returned failure and made their named case red. The scratch copy was deleted.
- Ran a `build_world` / `run_isolated` path-layout probe — intact symlinked layout returned `0` and printed `123`; replacing the world’s link with a relative link was refused. A separate probe with an absent command was refused by `build_world`.
- `git status --short` — clean.

## Loosening answers
LOOSENING-CHECK 2c6140bd11ed: not a loosening
LOOSENING-CHECK 710153e6d071: not a loosening
LOOSENING-CHECK 4edff20cde59: not a loosening
LOOSENING-CHECK 8b9a269aec8f: not a loosening
LOOSENING-CHECK c05abe7c5fd1: not a loosening
LOOSENING-CHECK 4530c4de920a: not a loosening
LOOSENING-CHECK aab544d46eff: not a loosening
LOOSENING-CHECK b25ac3356b45: not a loosening
LOOSENING-CHECK 6aceefee1ffc: not a loosening
LOOSENING-CHECK e3a500d3caf8: not a loosening
LOOSENING-CHECK e08221a77eb7: not a loosening
LOOSENING-CHECK 720aff601057: not a loosening
LOOSENING-CHECK f5ec88cd3b25: not a loosening
LOOSENING-CHECK ca35bba72531: not a loosening
LOOSENING-CHECK 681cce7bebdd: not a loosening
LOOSENING-CHECK 05901d760727: not a loosening
LOOSENING-CHECK aeaf002f9311: not a loosening
LOOSENING-CHECK b656c159019c: not a loosening
LOOSENING-CHECK b6e291fe7751: not a loosening
LOOSENING-CHECK 34ac488aa891: not a loosening
LOOSENING-CHECK b7a5e5f3e167: not a loosening
LOOSENING-CHECK cd5fc684658e: not a loosening
LOOSENING-CHECK bff4bb2e719a: not a loosening
LOOSENING-CHECK 2e105314c1ac: not a loosening
LOOSENING-CHECK b84f461b0ce6: not a loosening
LOOSENING-CHECK 9eed7ee6ee3d: not a loosening
LOOSENING-CHECK 674a7ce78708: not a loosening
LOOSENING-CHECK edc3c79675c3: not a loosening
LOOSENING-CHECK f8e6bf87b21a: not a loosening
LOOSENING-CHECK c30c45a5cd2a: not a loosening
LOOSENING-CHECK 75cb24487c5b: not a loosening
LOOSENING-CHECK b828a7d37a57: not a loosening
LOOSENING-CHECK 886f4e5efc85: not a loosening
LOOSENING-CHECK ac58c1c933d1: not a loosening
LOOSENING-CHECK d79a9d257dbd: not a loosening
LOOSENING-CHECK ed4b27352e99: not a loosening
LOOSENING-CHECK 1799fddf7180: not a loosening
LOOSENING-CHECK 40fbd120dfd2: not a loosening
LOOSENING-CHECK 3b063e4fa910: not a loosening
VERDICT: CONVERGED
