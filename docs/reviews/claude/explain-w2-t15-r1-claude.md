Reviewed head: 635389ba4daa601f88e886b8b8f34d05b9af8a16

# explain wave 2 Task 15 (steps 1 and 4), round 1, Claude half

Diff `3aa99fc3e..HEAD`: `scripts/explain-tray-drive.mjs` (new), `scripts/check-explain-waves.py`, its manifest,
`expected_mutations.py`, `sweep-growth.jsonl`, `.github/workflows/ci.yml` (W-5).

## What I ran

| Check | Result |
|---|---|
| `python3 scripts/check-explain-waves.py --self-test` at HEAD | `264/264 self-test cases passed`, rc 0, 61 s |
| `python3 scripts/check-plan-code.py --anchors .` | `every mutation anchor resolves exactly once — 122 manifests, 9720 entries` |
| Manifest length / `EXPECTED_MUTATIONS` | 192 / 192 (171 at base, +21 new, entries 171-191) |
| Re-anchored wave-1 entries 36, 37, 63, 92 | each anchor occurs exactly once at HEAD |
| Kills: all 21 new mutations, on a `git archive HEAD` copy in the scratchpad, each applied alone and the case group (`_tray_accept_cases`, or `_wave2_cases` for #191) run in-process | **21/21 KILLED by the case their `expect` names.** Control: the same harness on the unmutated tray group gives 0 reds |
| Probe mutations of my own (not in the manifest) | outlived line dropped from rc: SURVIVED; item 2's `home_page` forced False: SURVIVED; item 3's `gen` dropped: SURVIVED (CL-1, CL-2, CL-4) |
| `check-sweep-growth.py --base origin/master` | `OK — covered by the allowance` (growth 1,183.7 s, allowance 1184 s) |
| `check-sweep-growth.py --base 3aa99fc3e` | REFUSED by 1 s: this commit's delta is 630.0 s, the row says 629 (CL-5) |

Not run, per the brief: `--wave 1 --run`, `--wave 2 --run`, `--wave 2 --acceptance`. So the REAL driver against the
REAL page in jsdom is not exercised by anything I ran; only W-5's `--run` does that (step 2's CI-shape run is the
coordinator's).

Harness note: the kill of #187 (refusals skipped) in my archive copy created `<copy>/scripts/never-made-by-wave-2/`
(world, tree, items) and left it, turning behaviour 10 red for later kills in that copy until removed. This is what
the mutation is supposed to do and the sweep stages a fresh copy per mutation, so it is not a finding — noted so a
second reviewer reproducing kills in one copy does not misread it.

## Findings

### CL-1 MEDIUM — item 2's "nothing at `<HOME>/explainers/backlog-table.html`" is not witnessed in `accept_wave2`

`scripts/check-explain-waves.py` `accept_wave2`, the `item(2, …)` call: `"home_page": (world.home / "explainers" /
f"{PAGE_SLUG}.html").exists()`. Probe: replacing that expression with `False` leaves every tray/acceptance case
green (0 reds). Behaviour 9's case uses `gen_at("home")`, which writes ONLY to HOME, so item 2 goes NOT MET through
`under_root_rule`'s `inside` clause (the WROTE path is not under the root) and never through `home_page`. A generator
that writes the page under the root AND still writes the old `<HOME>/explainers` copy reads item 2 MET with that
expression broken (or a typo in the path). Plan behaviour 9 names exactly this clause, and the task's FAILS IF is
"reports MET for an item it did not observe".

Fix: a `gen` stand-in that writes both destinations and prints the root path; expect item 2 `NOT MET` with
`<HOME>/explainers/backlog-table.html EXISTS` in its line; add the mutation (`home_page` → `False`) naming it.

### CL-2 LOW — the port-still-answering line is a real but small gap (declared deviation)

`accept_wave2`: `outlived = socket_answers(port)` and `rc = 2 if outlived or …`. Probe: `rc = 2 if "NOT RUN" in
words` survives. Safety itself does not depend on the line — `served()`'s `finally` sends `--stop` then SIGTERMs the
pid from the start output — so the line only REPORTS a server that outlived both. Losing it turns a leaked server
into rc 0 silently, which is the "cannot run reads as a pass" shape. It is coverable without port 7391 and without
leaking: pass `find_port=lambda: p` for a free `p`, and a `gen` stand-in that (after `world_refusal`'s socket check
has passed) starts an in-thread listener on `p` that the case shuts down in its own `finally`; the real server then
cannot bind, and the run must end `CANNOT RUN: the teardown — port p still answers…`, rc 2. Judgement on the
deviation: acceptable to file rather than fix in this task, but it is a gap, not a non-issue.

### CL-3 LOW — non-`NotRun` failures in `accept_wave2` exit 1 (the NOT MET rc) with a traceback

`accept_wave2` catches `NotRun` and `iso.CannotRun` around setup, and `item()` catches only `NotRun`. Wave 1's
`acceptance` also catches `OSError` (`except (NotRun, iso.CannotRun, OSError)`, ~line 1325) and runs `_iso_faults(iso)`
before its `try` (r1 CL1-L3). In wave 2 an `OSError` from `build_world`, `wave_tree`, `scratch.mkdir()` or an
`others` fetch is an uncaught traceback, rc 1 — the rc the docstring reserves for "an item is NOT MET". Not a false
MET, but a cannot-run that reads as a verdict. Also `getattr(iso, "CannotRun", NotRun)` is evaluated with `iso`
still `None` when `load()` itself raises a CannotRun (moot today: `_mkt_isolate` raises NotRun). Fix: add `OSError`
to the setup except and to `item()`'s, reported as NOT RUN / CANNOT RUN; call `_iso_faults` as wave 1 does.

### CL-4 LOW — item 3's dependence on the generator's rc is not witnessed in `accept_wave2`

`item(3, … tray_rule({**obs, "gen": (rc, out)}))`. Probe: `"gen": None` survives. Today a failed generator also
yields a 404 (no file), so item 3 still reads NOT MET via `status`; the pass-through only matters if the server ever
regenerates the page on GET. Fix optional: a case with `gen` returning rc 1 after writing a page, expecting item 3
NOT MET naming the generator.

### CL-5 LOW — the sweep-growth row is 1 s under this commit's own delta

`scripts/sweep-growth.jsonl` last row: `"seconds": 629`. `check-sweep-growth.py --base 3aa99fc3e` computes 630.0 s
for this commit and refuses by 1 s. Against `origin/master` (CI's base) the branch's four rows cover 1184 s against
1,183.7 s growth — a 0.3 s margin, so any `scripts/sweep-costs.json` re-price on master before the merge flips the
PR-only gate red. Fix: the row should say 630 (or the guard's figure rounded up).

### CL-6 LOW — W-5's timing comment predates the target it now requires

`.github/workflows/ci.yml` W-5 comment: "Measured locally 2026-12-19: 81 s for all thirteen". On 12-19
`w2-tray-on-first-page` was NOT RUN (no driver); it now runs a generator, a server start/stop and a jsdom drive
(up to 15 s settle, 60 s bound). The 8-minute cap is probably still ample, but the stated measurement is no longer
of this command. Fix: re-measure on step 2's CI run, or qualify "(before the tray target ran)".

### CL-7 LOW — jsdom is reached transitively, not declared

`package.json` declares `jest-environment-jsdom`, not `jsdom`; the driver's `import("jsdom")` resolves to the hoisted
`node_modules/jsdom` (26.1.0 via the lock). A dependency bump that stops hoisting it makes the driver exit 2 →
NotRun → W-5 rc 2 (loud, not a false pass). Note in the driver header or declare the dependency.

### CL-8 LOW — item 7 is vacuous on an empty built file

`serve_and_drive`: `text.startswith(body)` with `body == ""` is True, so a 0-byte `backlog-table.html` served with the
server's appended chrome reads item 7 MET. Item 3 would still be NOT MET (no qbox). Fix: require `body` non-empty.

## Questions from the brief

1. **Can an item read MET when the tray did not work?** Item 3 needs all of: `id="qbox"` in the served body (the
   server's appended chrome holds no `id="qbox"` — `RELOAD_JS` only *reads* `getElementById('qbox')`; checked
   `explainer-serve.py`, `page_chrome.py`, `page_markup.py`), a POST whose path is `/questions` recorded by the
   driver's `window.fetch` wrapper (the driver builds no request but the page GET), `#sentnote` starting `✓ Sent`,
   and a fresh random marker present in `<served root>/questions.md` — the server's `QUESTIONS = ROOT /
   "questions.md"`, and `ROOT` is `EXPLAINER_SERVE_ROOT` = the tree's page root, which is what is read. A non-200
   GET, a missing qbox, a driver NotRun each yield NOT MET / NOT RUN. Adjacent negatives exist for each clause
   (behaviours 2, 3, 4-5, 7 and the prefix case's three neighbours). Gaps: CL-1 (item 2), CL-8 (item 7, vacuous edge).
   NOT RUN paths: driver rc 2, other rc, timeout, no node, bad shape (all named, case-covered); no server file, no
   port, refusals → rc 2; any item NOT RUN → rc 2. The driver's own `error` (e.g. "did not settle") is ignored by
   `tray_rule` — with a live-reload long-poll keeping `inflight` above 0 every drive takes the full 15 s, and the
   verdict rests on `sentnote` + marker, which is sound.
2. **Kills:** 21/21 by the named case (table above).
3. **Wave 1 unchanged:** `world_refusal`'s body is the removed block verbatim, called at the same point inside the
   same `try`, so its `NotRun`s land in the same handler; `served()`'s default child is `run_child(tree, argv, p,
   timeout=timeout, root=root)` with 120 s start (= `run_child`'s default) and 30 s stop — identical. Entry 36's
   re-anchor (adding the `ACCEPT_ALLOW` line) is needed because `accept_wave2` repeats `reasons =
   iso.preflight(world, port)`; 37/63/92 now mutate the shared function, still killed by their wave-1 cases
   (self-test green, anchors unique).
4. **Safety:** port 7391 is refused in `world_refusal` for `--acceptance`; the server always gets
   `EXPLAINER_SERVE_PORT` and `EXPLAINER_SERVE_ROOT` (the tree's page root), `HOME` the world's (stand-in `Iso`: a temp
   dir under `d`, removed in `finally`); the server copy lives in the temp tree, so its pidfile, log and serve-copy
   default under the temp `HOME`; `explainer-serve.py` writes no `.claude/inflight.jsonl`. The driver runs with the
   real env but only fetches the served URL. The `--run` path uses `port_finder` (an OS ephemeral port, never 7391)
   without an explicit 7391 refusal — acceptable. Every `served()` exit runs `--stop` then SIGTERM; one shared,
   pre-existing hole: a start that raises NotRun (120 s timeout) raises before `yield`, so no teardown runs for a
   server that hung while listening — then `outlived` reports it (CL-2 is why that line matters).
5. **Counts:** 264 cases (measured), 192 mutations = manifest length = `EXPECTED_MUTATIONS`, 21 new, 13 W-5 targets
   = `W5` and ci.yml agree (pin case green). Sweep-growth row: CL-5.

**Builder-declared deviations:** 13 targets not 12 — correct (the plan's "twelve" miscounts; WAVES[2] has 13).
Item 7 as a prefix — correct, the server appends its panel/footer/reload script. Re-indented/re-anchored wave-1
entries — verified. Injectable keyword args — fine. Self-test never drives real jsdom — acceptable, W-5 `--run` and
step 2 own that. No mutation drops `world_child`'s port — correct call (it would fall back to 7391). Port-still-
answering uncovered — CL-2.

## Verdict

No BLOCKER or HIGH. One MEDIUM (CL-1: an item-2 observation the acceptance run computes but no case witnesses,
squarely the task's FAILS IF), seven LOW. The tray judgement itself is sound and every new mutation dies by its
named case. CL-1 should be folded (one case + one mutation); CL-2 and CL-5 are cheap and worth folding too; the rest
may be filed.

VERDICT: NOT CONVERGED
