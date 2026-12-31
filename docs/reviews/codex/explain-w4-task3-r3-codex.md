<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX3-1 — Major** — [scripts/check-explain-waves.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t3/scripts/check-explain-waves.py:5437) — Claims A, C and E.

The rule counts complete regex matches, rather than checking that each page has exactly one intact Built stamp in its footer. A valid stamp plus a broken second stamp is accepted. It also accepts an impossible date, and can treat stamp-shaped row content as the stamp. Consequently, two pages whose row content differs can be called MET when neither has a proper footer stamp.

Evidence:

```bash
python3 - <<'PY'
import runpy
m = runpy.run_path('scripts/check-explain-waves.py')
rule = m['w4_backlog_rule']
g = '<span class="chrome-when">generated <time>2026-01-01 12:00 · abcdef0</time></span>'
b = '<b>Built</b> 2026-01-01 12:00 PST\n</div>'
def judge(a, c):
    return rule({'before': a, 'after': c, 'before_run': (0, ''), 'after_run': (0, '')})
p = '<div id="i1">' + g + b
print('broken second:', judge(p + '<b>Built</b> broken\n</div>', p + '<b>Built</b> broken\n</div>'))
print('broken date:', judge(p.replace('2026-01-01', '9999-99-99'), p.replace('2026-01-01', '9999-99-99')))
print('row content differs:', judge(p, p.replace('PST', 'ChST')))
PY
```

```text
broken second: (True, 'the backlog page equals the one of 3523d2c35')
broken date: (True, 'the backlog page equals the one of 3523d2c35')
row content differs: (True, 'the backlog page equals the one of 3523d2c35')
```

The last example refutes the plan’s `w4-backlog-page-unchanged` comparison: the differing text is in the row, while the cited specification sets aside the **build stamps** and age words. The smallest fix is to identify and count Built stamp markers in the expected footer, validate the stamp, and set aside only that validated stamp; add cases for a broken second marker and stamp-shaped row content.

## Held

- **A, zone enumeration only:** Python’s system zone database reports 598 zones and these 86 distinct short names on January 15 and July 15; none failed the revised expression:

  ```text
  +00 +01 +02 +03 +0330 +04 +0430 +05 +0530 +0545 +06 +0630
  +07 +08 +0845 +09 +10 +1030 +11 +12 +1245 +13 +1345 +14
  -00 -01 -02 -03 -04 -05 -06 -07 -08 -09 -0930 -10 -11 -12
  ACDT ACST ADT AEDT AEST AKDT AKST AST AWST BST CAT CDT CEST CET
  CST ChST EAT EDT EEST EET EST GMT HDT HKT HST IDT IST JST KST
  MDT MSK MST NDT NST NZDT NZST PDT PKT PST SAST SST UTC WAT WEST
  WET WIB WIT WITA
  ```

  The complete claim does not hold; see CX3-1.

- **B:** The changed case uses fixed in-memory observations. Testing its seven names against the old and new expressions produced respectively:

  ```text
  old: [True, True, False, True, True, False, False]
  new: [True, True, True, True, True, False, False]
  ```

  The full self-test completed with `464/464 self-test cases passed`.
- **C:** Refuted by CX3-1.
- **D:** `python3 scripts/check-plan-code.py --anchors .` reported all anchors resolving and all manifest counts matching pins: `126 manifests, 11401 entries`. The manifest has 395 entries, none containing the old `[A-Z]{3,5}` pattern. The growth row records eight entries at 27 seconds each, or 216 seconds.
- **E:** Refuted by the differing row-content product in CX3-1.
- **F:** **not a loosening** of a master gate on the flagged paths. The wave-3 callers retain their defaults; the goal-tree and regen-pages flagged lines have no change in this task’s diff.

## Not checked

- **A:** Zone names from operating systems or time-zone databases other than this machine’s were not enumerated.
- **B:** The entire historical self-test was not run against the old commit; the old expression was evaluated directly against the changed case’s inputs.
- **D:** The mutation sweep was not run, as instructed.
- **E:** The eight required targets were not exhaustively tested against every possible product. CX3-1 supplies a counterexample.
- **F:** No workflow was started.

## Loosening answers
LOOSENING-CHECK b0c03c175500: not a loosening
LOOSENING-CHECK d747dc7c1b47: not a loosening
LOOSENING-CHECK ddb5bdef08c1: not a loosening
LOOSENING-CHECK 42beb9bcb97c: not a loosening
LOOSENING-CHECK f97d37d4ed9c: not a loosening
LOOSENING-CHECK a75c4d23ed82: not a loosening
LOOSENING-CHECK 34618ab169c1: not a loosening
LOOSENING-CHECK 8be5b0ef258a: not a loosening
LOOSENING-CHECK f06a69b6dd0c: not a loosening
LOOSENING-CHECK 184c4765f15f: not a loosening
LOOSENING-CHECK d64149c7f733: not a loosening
LOOSENING-CHECK aca89ba668aa: not a loosening
LOOSENING-CHECK c31cebe3d0a6: not a loosening
LOOSENING-CHECK 10e4d3fc6018: not a loosening
LOOSENING-CHECK 2ee3a62ea535: not a loosening
LOOSENING-CHECK ba6e3033008f: not a loosening
LOOSENING-CHECK e625d61f4336: not a loosening
LOOSENING-CHECK 10f1d57f7a89: not a loosening
LOOSENING-CHECK 0a3436a58749: not a loosening
LOOSENING-CHECK cdf05f5af45b: not a loosening
VERDICT: NOT CONVERGED
