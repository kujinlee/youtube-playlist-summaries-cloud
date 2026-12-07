Reviewed head: 1b4d1a749ee0ceeec30ab9a594a987b35c5412d1

# fix-847-goal-tree-tray — round 1, Claude half

Subject: `git diff fdcffab1..1b4d1a74` (4 commits): `scripts/goal-tree.py` (`split_timeline`, `page_fragment`,
`write_page`, the self-test), `scripts/mutations/goal-tree.json`, `scripts/mutations/expected_mutations.py`,
`scripts/sweep-growth.jsonl`, `docs/backlog.md` rows 847 and 850.

Bottom line: the splice is correct. On the real 27 MB page it gives the same bytes as a whole compose (time stamp
aside). Marker text in user content is escaped, so it cannot break the split. Every tray-less path I drove shows
`#tray-missing`. One HIGH finding remains, and it is the size dependence the fix was meant to remove. The compose is
no longer the slow step, but the page build still runs `page_chrome.assert_wired` over the WHOLE 26.5 MB fragment.
That one call takes 24-26 s, two thirds of the `--page` run. One `--page` run here took 62.9 s against the Refresh's
60 s bound.

## Findings

### F1 — HIGH — the page build still grows with the log: `assert_wired` over the whole fragment is 2/3 of the run, and one run measured over the Refresh's 60 s bound

- **Where:** `scripts/goal-tree.py:page_fragment`, the `page_chrome.assert_wired(fragment, "goal-tree.py")` line. It
  runs on the WHOLE fragment, timeline included, BEFORE `write_page` splits it.
- **Measured (phase timing; wrapper `p847/phase.py`, load 10.8):**
  `{'render_page': 3.5, 'link_html': 6.1, 'assert_wired': 26.2, 'compose': 0.9, 'total': 38.9}`.
  On the same real fragment, run separately at load 5.1: `assert_wired(whole)` took **24.49 s** and
  `assert_wired(shell)` took **0.18 s**. The verdict is the same, because the cut holds no chrome: 0 ids, 0 scripts,
  0 `ex-body`, 0 `data-decision`, and no schemer or theme control.
- **Measured:** one plain `goal-tree.py --page --out <tmp>` took **62.9 s wall** (load 24). `REGEN_TIMEOUTS =
  {"goal-tree": 60}` (`scripts/regen-pages.py`), and the COMPOSE_TIMEOUT comment counts ~16 s of fresh-clone setup
  inside that same bound. At normal load (38.9 s + ~16 s setup ≈ 55 s), the margin is about 5 s. It shrinks with
  every snapshot the log gains, because `assert_wired` does ~10 full HTML parses (cProfile: `page_chrome._scan` × 10,
  `parser.goahead` × 24).
- **Why it matters for the spec:** if the Refresh kills the run, nothing is written. The owner keeps whatever page was
  there before, which today is the tray-less one, so backlog #847's FAILS IF ("the served page has no Ask control")
  stays true. The cause is the one the fix named, brief-compose's ~29 parses, moved into goal-tree's own process.
- **Fix:** run `assert_wired` on the shell, not the whole fragment. Split first, or assert on the
  `split_timeline(...)[0]` text. The finished document is already re-asserted by brief-compose's own `assert_wired`
  on the composed shell. Add a case that asks the same question #847's first case asks: the time or input of
  `assert_wired` does not grow with the log. `link_html` (6.1 s) and `render_page` (3.5 s) still scale with the log.
  Say that in the row; this finding is not about them.

### F2 — MEDIUM (lead; traced to the code, not driven end to end) — an Ask from `/goal-tree` reaches the answerer, which recomposes the WHOLE 27 MB side fragment under a 120 s bound and writes an answer the next Refresh erases

- **Where:** `scripts/ask_answerer.py:write_into_page` and `compose_with_brief_compose` (`timeout=120`).
  `page_name("goal-tree")` → `goal-tree.html`. `page_files` finds `goal-tree.fragment.html` beside it. The fix
  deliberately writes the WHOLE fragment there (`write_page`: `side.write_text(fragment)`).
- **Measured:** a whole compose of the real fragment took **75.4 s** here (the builder measured 83.2 s). That is
  under the answerer's 120 s, but linear in the log, so it overruns at roughly 1.5× today's page.
- **Also:** `write_into_page`'s own message assumes a generated page has no fragment beside it. goal-tree is a
  generated page that does have one. So an answer written into `goal-tree.html` by the answerer is overwritten by
  the next Refresh, which rebuilds from the log and `docs/goal-tree-answers.json`, not from the fragment.
- **Why this is in scope:** before this fix the tray was absent, so the answerer path was unreachable from this page.
  The fix makes it reachable. Either the answerer should refuse or route goal-tree asks, or the side fragment should
  be one the answerer can recompose in time. **Not driven end to end:** I did not post a question to a live server.

### F3 — LOW — on every tray-less path the side fragment is left stale (or as the SHELL), beside a page that has the timeline

- **Measured (`p847/fail.py`; a planted `STALE-SIDE` file before each run):** after rc 1, a missing composer, or a
  timeout, the side file is left as `STALE`. After a seam count of 0 or 2, it is left as `shell` (brief-compose wrote
  it, and the splice branch never replaced it).
- **Today:** the served `~/explainers/goal-tree.fragment.html` is dated **Nov 17** and is 13.5 MB, next to a 27 MB
  page dated Dec 6. Since the compose began timing out, every build left a stale side file. The first green build
  after this fix repairs it. The next failure brings it back, and F2's answerer would recompose an old or
  timeline-less page over the current one.
- **Fix:** on the `why` path, write the whole `fragment` to the side file too (or remove it).

### F4 — LOW — the seam-count branch has no case and no mutation

- **Where:** `write_page`, `if written.count(seam) != 1:`. My probes show it is correct: a composer that strips the
  comments, or one that duplicates the seam, gives `#tray-missing` with the right reason, and all 9 snapshots are
  kept. No self-test case drives it, though. A mutant `!= 1` → `> 1` would ship a page with a tray, NO timeline and
  no warning (`str.replace` on an absent seam does nothing), and nothing would go red.
- **Fix:** add a case with a composer that drops the seam, and a mutation on the comparison.

### F5 — LOW — the splice is a second, non-atomic write of the served file

- **Where:** `write_page`. brief-compose writes `out` (the shell page: tray, no timeline), then goal-tree rewrites it
  with `out.write_text(...)`. A reader in that window gets a page with no timeline and no warning. So does a kill
  there, from the 60 s Refresh bound, which F1 brings close. The window is small, because the splice is a string
  replace.
- **Fix:** compose into the temp dir (`--out` inside `td`), splice, then `os.replace` onto `out`. Copy the side
  fragment the same way.

## What I checked and found sound

- **Byte identity on the REAL page:** `--page --out` on this head, then `brief-compose` on its whole side fragment.
  Normalised equal: **True**, 26,564,150 = 26,564,150 chars. One marker of each kind, 527 snapshots, `qbox` present,
  no `#tray-missing`.
- **Adversarial content (`p847/adv.py`):** I appended `TIMELINE_BEGIN+TIMELINE_END+" --> <!-- x"` to every prose
  string of every snapshot, in the live tree and the past trees. The raw markers still occur exactly once each, and
  the escaped form is present. The split succeeds, the split write equals a whole compose, all 9 snapshots are kept,
  and `why == ""`.
- **`split_timeline` edges:** markers reversed, markers twice, and no markers each give `None` (fall back to a whole
  compose). Adjacent markers give an empty cut.
- **Does compose decide anything from the cut?** Every input brief-compose reads is outside the cut: `chrome_for`,
  `has_text_consumer`, `render_decisions` (`data-decision`), `css_of`, and `decision_warnings`. The real cut contains
  none of them (0 ids, 0 `<script`, 0 comments besides the markers).
- **Tray on the timeline:** the tray's ask path works on selection and headings at runtime, and no element in the
  cut needs a compose-time id or annotation. The real page equals the whole compose, so whatever the whole compose
  would wire, the split one wires too.
- **Tray-less paths (`p847/fail.py`):** rc 1, a missing composer, a timeout, seam count 0, and seam count 2 each
  write `#tray-missing` with the reason and keep all 9 snapshots. `.warn` is styled (`CSS`, `.warn{...}`).
- **Cases that cannot fail:** the byte-identity case CAN fail. Without the splice, the whole compose of the side
  fragment has the timeline and the split page does not. With the shell left as the side file, the snapshot count
  check fails. Case 1 fails if `split=None`, because the recorded input then holds `<details class="snap">`.

## Probe table

| # | Probe | Command | Result |
|---|---|---|---|
| 1 | Self-test | `python3 scripts/goal-tree.py --self-test` | rc 0, 689/689, 8.8 s |
| 2 | Real `--page` run | `goal-tree.py --page --out p847/gt.html` | tray lifted; **62.9 s wall** at load 24 |
| 3 | Phase timing | `p847/phase.py` | assert_wired 26.2 / total 38.9 s (load 10.8) |
| 4 | assert_wired whole vs shell | inline python on `gt.fragment.html` | 24.49 s vs 0.18 s |
| 5 | Whole compose of the real fragment | `brief-compose.py --content gt.fragment.html` | 75.4 s |
| 6 | Split == whole, real page | normalised compare | True; 527 snaps; 1+1 markers |
| 7 | Marker text in every snapshot | `p847/adv.py` | split ok, equal True, `why` "" |
| 8 | `split_timeline` edges | `p847/adv.py` | reversed, twice, none → None |
| 9 | Tray-less paths × 5 | `p847/fail.py` | all `#tray-missing`; side STALE ×3, shell ×2 |
| 10 | Cut content scan | inline python | 0 ids / scripts / comments / ex-body / data-decision |

(The `p847/` paths are under `/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/scratchpad/`.)

Counts: BLOCKER 0, HIGH 1, MEDIUM 1, LOW 3.

VERDICT: NOT CONVERGED
