# Round 1 — `fix-966` (backlog #966, the Standing pages block on the explainer index) — coordinator — folded

Both halves ran on head `1aa6f185a`. Codex: NOT CONVERGED (1 High, 1 Medium, 1 Low). Claude: CONVERGED (3 Lows, 2
Infos). Every finding is folded below; the round-2 review reads the fold.

```yaml
round: 1
fixes_nontrivial: true
subject: fix-966
halves:
  claude: ran
  codex: ran
findings:
  - {id: R1-CX-H1, severity: High, aim: deliverable, fix_induced: false, component: explainer-index, disposition: fixed}
  - {id: R1-CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: runner-registration, disposition: fixed}
  - {id: R1-CX-L1, severity: Low, aim: instrument, fix_induced: false, component: explainer-index, disposition: fixed}
  - {id: R1-CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: explainer-index, disposition: fixed}
  - {id: R1-CL-L2, severity: Low, aim: instrument, fix_induced: false, component: explainer-index, disposition: fixed}
  - {id: R1-CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: explainer-index, disposition: fixed}
  - {id: R1-CL-I4, severity: Info, aim: deliverable, fix_induced: false, component: runner-registration, disposition: fixed}
  - {id: R1-CL-I5, severity: Info, aim: deliverable, fix_induced: false, component: explainer-index, disposition: declined}
```

## The findings

- **R1-CX-H1 (High) — FIXED.** A transcripts module that is registered but not installed (absent from scripts/, or
  resolving outside it) was dropped from the Standing block, against row 966's FAILS IF. It is now listed as
  `Transcripts · registered, not installed: no usable module in scripts/`, **without a link**. Why no link: both
  routes answer 404/500 there, and the r5 rule "the index does not link a module resolving outside scripts/" (two
  existing cases) stays true — a link plus a note would have broken it. Installed, the row is the link as before.
  Case `966 r1 (Codex High): …` (red before the fix); the transcripts-index case still asserts no `href` when not
  installed.
- **R1-CX-M1 (Medium) = R1-CL-I4 (Info) — FIXED.** A dated `REGENERABLE` key would sit in the block and the dated
  list. `_runner_tables` now refuses it (`… is a dated name (YYYY-MM-DD-…)`), so "no page in both lists" holds at
  registration, the one place the table is read. Cases: a new `plan Task 3 behaviour 10` trigger (refused, the runner
  never runs, `start` rc 2), a message case naming the key, and a control that `report-2026-01-01` (a date not at
  the start) still registers.
- **R1-CX-L1 (Low) = R1-CL-L2 (Low) — FIXED.** The "dated list says so" case now asserts the placeholder INSIDE
  `<ul id="dated">`, and that it is absent when dated pages exist.
- **R1-CL-L1 (Low) — FIXED.** The placeholder reads `No dated pages yet.`; the `index says so when empty` case is
  updated to the new text.
- **R1-CL-L3 (Low) — FIXED.** Docstring example is `dashboard-archive` (not the retired `dashboard`); the heading
  reads "archives and one-off pages". The fixture stray keeps its name (`pages=` bypasses `classify`; harmless).
- **R1-CL-I5 (Info) — DECLINED, stated as a bound in `index_html`'s docstring.** Under an `EXPLAINER_SERVE_ROOT`
  other than the generated directory, registered pages read "not built yet" and their links 404 there. Fixing it
  means reading `GENERATED_DIR` into the served index, a wider change than this row.

## Mutations

319 -> 323: four added (the not-installed row dropped; that row given a link; the dated-key refusal removed; the
dated placeholder dropped); two re-anchored to the new `installed = …` line, same intent. Each killed by hand on a
staged copy beside a green control.

## Next

Round 2 (one half, alternation) reads the fold.
