Reviewed head: 2bda4fd8dafd21ca93c0e652bd7f154e4cb8c9df

# Round 5 — `explain-w2-t10` — Claude half (adversarial, final-tree round past the cap)

Scope: `git diff bafc4d64e..HEAD`. That covers three commits: 322936bd0 (the regen-backlog-page hook probes the stat flavour once), 786d7f4a4 (check-explain-waves
closure-runner pin 25 -> 26) and 2bda4fd8d (nightly sweep limit 135 -> 140 in ci.yml and check-merge-ready.py). Past the round cap, so only a BLOCKER is fixed and everything else is filed.

## Checked

| Command | Line it printed |
|---|---|
| `git rev-parse HEAD` | `2bda4fd8dafd21ca93c0e652bd7f154e4cb8c9df` |
| hook lines 92-121 (probe + `sources_sig` + `stale`) extracted verbatim into a fixture script, run on macOS (BSD stat) | `flavour: stat -f %m`; page newer -> fresh; data newer -> STALE; gen mtime == page -> STALE (`-ge`); data absent + page newer -> fresh; data absent + src newer -> STALE; page missing -> STALE; mark stale -> STALE; mark matches -> fresh |
| same fixture in `docker run --rm python:3.12 bash t.sh` (Debian, GNU coreutils) | `flavour: stat -c %Y`, then exactly the same 8 verdicts; `sig=[1000000000 1000000000 1000000000 ] page=[1000000100]` |
| control: master's `stat -f %m … \|\| stat -c %Y …` in the same Linux container | first line `  File: "/tmp/…/a"`: GNU `stat -f` succeeds and prints filesystem words, so the GNU arm is never reached. This confirms the defect the commit fixes |
| fixture with a `stat` shim that always exits 1 (both forms fail) | `sig=[] page=[]`; every mtime case -> fresh (rc 1); page missing -> STALE. See finding L1 |
| `grep -rn "stat -f\|stat -c" .claude/hooks scripts .githooks` | only regen-backlog-page.sh lines 88-95. No other hook carries the old chain |
| `python3 scripts/regen-pages.py --self-test` (temp HOME) | `156/156 self-test cases passed`, rc 0 |
| `python3 scripts/check-explain-waves.py --self-test` (temp HOME) | `244/244 self-test cases passed`, rc 0 |
| `python3 scripts/check-explain-waves.py --wave 1 --run` (temp HOME) | `MET: closure-runner — rc 0, 0 outside, 0 missing — regen-pages: 26 components, 16.75 h next-project, 79 h public`; `18 met, 0 not met, 0 not run`; rc 1 (the ratchet over MET targets with no `--require`. CI's wave-1 `--require` list names exactly these 18) |
| `python3 scripts/check-merge-ready.py --self-test` | `474/474 self-test cases passed`, rc 0 |
| `python3 scripts/sweep-costs.py --fit` (offline) | `FITS — schedule: … = 8004 s against a 8280 s budget (140 min less 120 s headroom), 3% to spare`; `FITS — other: … = 4032 s against a 4080 s budget (70 min less 120 s headroom), 1% to spare`; rc 0 |
| `grep -n "sweep-limit \${{" ci.yml check-merge-ready.py` | both read `… 'schedule' && 140 \|\| 70 }}` (ci.yml:1423, check-merge-ready.py:349); sweep-costs.py parses the line by regex, and check-plan-code.py anchors by name |
| master gen-backlog-page.py (`git archive origin/master scripts`) imported; `SUMMARIES`/`GROUPS` compared with docs/backlog-page.json | `summaries equal: True 70 70`, `groups equal: True 6 6` |

## Findings

**L1 — LOW (pre-existing, unchanged by this round) — `.claude/hooks/regen-backlog-page.sh:92-96,117-120`.** If neither `stat -c %Y`
nor `stat -f %m` works (no stat on PATH, or an unknown flavour), `mtimes` prints nothing. Then `page_m` is empty, `stale` returns 1, and the
hook exits 0 silently. A stale page reads as fresh, and nothing reports that the mtime arm could not run. The explicit file-path arm still fires.
Master behaves identically: both chained forms fail and print nothing. So this is not a regression and not a loosening, but it breaks the
"cannot run is a failure" rule. Verified with an always-failing `stat` shim (table above). A suggested shape for the filed row: warn on stderr and exit 2
when the probe finds neither flavour.

**L2 — LOW (informational) — `.github/workflows/ci.yml:1423`.** `sweep-costs.py --fit` reports the non-schedule limit (70 min) at
**1% to spare** (4032 s against 4080 s). This round correctly moved only the schedule limit, which `--fit` had named. But the next PR that
adds roughly 25 s of worst-shard mutation cost will need 70 -> 75. Not a defect in this diff; noted so the next red is not a surprise.
Verified by running `--fit`.

There is no BLOCKER, HIGH or MEDIUM finding. Hunt answers:
1. The probe picks GNU when `stat -c %Y /` succeeds and BSD otherwise. I ran it on both macOS and Linux (Docker), and the verdicts are identical. It cannot loop because it is a single test
at source time. It cannot pick GNU on BSD, because BSD stat rejects `-c`. A macOS machine with GNU coreutils' `stat` first on PATH now
correctly takes GNU, where master fed filesystem words. Both-fail is L1.
2. 26 is the measured count (`--wave 1 --run` MET at 26 components). The self-test's independent set adds `hook-regen-goals-page`, and both pass.
3. ci.yml and check-merge-ready.py agree on 140. `--fit` FITS at 140 (8004 s against 8280 s).
4. `regen-pages --self-test` passes 156/156.

Flagged lines, read in context:
- The hook's two master `stat -f … || stat -c …` lines are replaced by the probe. On BSD the behaviour is identical, on GNU it is strictly more correct, and with no stat the behaviour is identical (L1).
- check-anchors.py:625 and gen-goals-page.py:1666: only the case NAME is reworded. The asserted value and the expected value are unchanged.
- gen-backlog-page.py:174-488: the SUMMARIES and GROUPS literals moved to docs/backlog-page.json, and they are byte-equal to master's (comparison above).
- gen-backlog-page.py:3387: `card(...)` is now wrapped in `_from_real`. With a data file present it is the same call. With none, `_NoRealData` raises inside the case, so the case FAILS and does not pass.
- regen-pages.py:1164: `rel or _HOOKS_493[name]`. `rel` defaults to None, so every existing caller gets master's path.

## Loosening answers
LOOSENING-CHECK ed3db0bc824f: not a loosening
LOOSENING-CHECK 3a5c92246fc9: not a loosening
LOOSENING-CHECK 5715213ac100: not a loosening
LOOSENING-CHECK ba4cc6db6381: not a loosening
LOOSENING-CHECK 6df4cf4d41d6: not a loosening
LOOSENING-CHECK d3cf08eda2ef: not a loosening
LOOSENING-CHECK ed2197b34ac3: not a loosening
LOOSENING-CHECK 029f1cb20b95: not a loosening
LOOSENING-CHECK b794b648ab30: not a loosening
LOOSENING-CHECK c00fab252e3d: not a loosening
LOOSENING-CHECK 95f57d638914: not a loosening
LOOSENING-CHECK 6e3784e9f7da: not a loosening
LOOSENING-CHECK 029715cb7912: not a loosening
LOOSENING-CHECK 8651d3e0b47d: not a loosening
LOOSENING-CHECK 4d43d6ce2373: not a loosening
LOOSENING-CHECK 3c94523e2e60: not a loosening
LOOSENING-CHECK e60231dc4b5f: not a loosening
LOOSENING-CHECK 8632682e6fcc: not a loosening
LOOSENING-CHECK 352db7112988: not a loosening
LOOSENING-CHECK 0b831788de95: not a loosening
LOOSENING-CHECK 5d21ec0a80a1: not a loosening
LOOSENING-CHECK 32a708bcc6d8: not a loosening
LOOSENING-CHECK 611c928472e9: not a loosening
LOOSENING-CHECK 690467360d57: not a loosening
LOOSENING-CHECK 3ea5ffe2e258: not a loosening
LOOSENING-CHECK 8d8ed4130108: not a loosening
LOOSENING-CHECK 53ff4d812729: not a loosening
LOOSENING-CHECK 2b2db24fd3bd: not a loosening
LOOSENING-CHECK 2ebbadedd350: not a loosening
LOOSENING-CHECK 1e14aeb76b0d: not a loosening
LOOSENING-CHECK 00601de61451: not a loosening
LOOSENING-CHECK 5b44b0c6412d: not a loosening
LOOSENING-CHECK 4eebde43e199: not a loosening
LOOSENING-CHECK f2ec69452553: not a loosening
LOOSENING-CHECK dbc7d98a966a: not a loosening
LOOSENING-CHECK 6c09bcc0cbb0: not a loosening
LOOSENING-CHECK 91aa557fc1b6: not a loosening
LOOSENING-CHECK f1831576e421: not a loosening
LOOSENING-CHECK 90def6e58990: not a loosening
LOOSENING-CHECK 9ce3ad305472: not a loosening
LOOSENING-CHECK 386b38e7339c: not a loosening
LOOSENING-CHECK 184f829dfb68: not a loosening
LOOSENING-CHECK b829857d7833: not a loosening
LOOSENING-CHECK 6c924eba2c61: not a loosening
LOOSENING-CHECK 4e053f3e9039: not a loosening
LOOSENING-CHECK c5b5da3516fa: not a loosening
LOOSENING-CHECK 53763efe134c: not a loosening
LOOSENING-CHECK 201c4cf3d5ad: not a loosening
LOOSENING-CHECK 3b954ae862de: not a loosening
LOOSENING-CHECK 2299f01d0be2: not a loosening
LOOSENING-CHECK edc42864913f: not a loosening
LOOSENING-CHECK 18502b0cb46c: not a loosening
LOOSENING-CHECK 285dcb39a991: not a loosening
LOOSENING-CHECK bbd6b5997523: not a loosening
LOOSENING-CHECK 775350e6e9dd: not a loosening
LOOSENING-CHECK db90bfda0feb: not a loosening
LOOSENING-CHECK af36e0e9e679: not a loosening
LOOSENING-CHECK 3e70045dceef: not a loosening
LOOSENING-CHECK fa15df2a88a1: not a loosening
LOOSENING-CHECK 3912e39310c5: not a loosening
LOOSENING-CHECK d64f5b8ac91d: not a loosening
LOOSENING-CHECK cc58ecfff4a9: not a loosening
LOOSENING-CHECK bdb5ef1c16c8: not a loosening
LOOSENING-CHECK 5ef4a7079957: not a loosening
LOOSENING-CHECK 09a3680cb4be: not a loosening
LOOSENING-CHECK ecdb1d582daa: not a loosening

VERDICT: CONVERGED
