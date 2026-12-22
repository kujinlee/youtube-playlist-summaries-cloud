# Round 1 — `explain-w2-t11` — coordinator — CONVERGED (Claude), NOT CONVERGED (Codex); folded

Subject: explain-plugin wave 2, Task 11 (plan `docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md`). The
generator's default page path became `served_root(env) / backlog-table.html`, and the backlog regen hook asks the
generator for it (`--print-out`). Both halves reviewed head `12cf07b32`. Claude
(`docs/reviews/claude/explain-w2-t11-r1-claude.md`) reported CONVERGED with 4 LOW. Codex
(`docs/reviews/codex/explain-w2-t11-r1-codex.md`) reported NOT CONVERGED with 2 MEDIUM.

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w2-t11
halves:
  codex: ran
  claude: ran
findings:
  - {id: CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: regen-pages, disposition: fixed}
  - {id: CX-M2, severity: Medium, aim: deliverable, fix_induced: false, component: explainer-serve, disposition: fixed}
  - {id: CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: regen-pages, disposition: fixed}
  - {id: CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: regen-backlog-hook, disposition: fixed}
  - {id: CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: regen-backlog-hook, disposition: fixed}
  - {id: CL-L4, severity: Low, aim: deliverable, fix_induced: false, component: explainer-serve, disposition: fixed}
```

## Rulings

Every code fix was written test-first, and every case was seen red on the head's code. Every case that runs the hook
or reads HOME uses a temporary HOME. The owner's `~/explainers` was not written.

| Ruling | Findings | What was done, and what was MEASURED |
|---|---|---|
| R1 | CX-M1 = CL-L1 (a relative `EXPLAINER_SERVE_ROOT` is resolved inside the regen clone) | **FIXED.** `regen-pages.launch` runs each generator with cwd = the fresh clone. When the variable is set, `launch` now passes it on as `os.path.abspath(_server().ROOT)`, which is the server's own root, made absolute in the server's cwd. It uses the env route, not `--out`, so `served_root`'s refusal of a root that names no directory stays in force. **Red first** (head code plus the new suite): T1 got `((0,'False'), False, True, (0,'True'))` and wanted `((0,'True'), True, False, (0,'True'))`. A probe generator in the clone saw a relative root that did not exist there, and the page was written inside the clone. **Mutation:** with `str(_server().ROOT)` in place of the abspath, T1 goes red (see Mutations). |
| R2 | CX-M2 (the markers and `/_stale` are tied to HOME/explainers) | **FIXED. Traced at t10 first.** In a `git archive` of `786d7f4a4` (explain-w2-t10), with `HOME=<tmp>/home EXPLAINER_SERVE_ROOT=<tmp>/root`, the generator wrote `<tmp>/home/explainers/backlog-table.html` and left `<tmp>/root` empty. The server reads `/backlog-table` from ROOT, so before Task 11 the served page was **never rebuilt at all**. The markers then sat beside the page the generator wrote. **Answer: Task 11 created the page/marker split** (Codex is right on causation), by moving the page while the markers stayed. New `explainer-serve.generated_page(name)`: a page in `SERVED_ROOT_PAGES` (`backlog-table`) is `abspath(ROOT)/<name>.html`, and any other page stays at `GENERATED_DIR`. `mark_pages` and `/_stale` both go through it. **Red first:** T3 (explainer-serve) gave 572/573 on the head, with the marker at `…/gen/backlog-table.html.regen-failed` and `rebuild_failed(ROOT page): False`. T2 (regen-pages) got `(False, ['backlog-table.html.regen-failed'])` and wanted `(True, [])`. The premise case had the generator write `…/tmpim30omuy/backlog-table.html` while the marker page was `…/fixture-home-…/explainers/backlog-table.html`. A new premise case pins `generated_page("backlog-table")` == `gen-backlog-page --print-out` with the variable set. The suite's refusal to mark a real page now also refuses the import-time ROOT (`_IMPORT_ROOT`), so a suite run cannot mark the served root. |
| R3 | CL-L2 (the hook captures `--print-out` with `2>&1`) | **FIXED.** The hook now captures stdout only, and stderr passes through. **Red first:** T4 makes a shim generator print a warning on stderr next to a good path. On the head hook it got `(0, True, [], 1)` and wanted `(0, False, [], 1)`: the warning was glued into `$PAGE`. |
| R4 | CL-L3 (`--print-out` runs before the trigger check) | **FIXED.** `ask_page` runs inside the two named `case` arms, and in `stale()` only after `[ -f "$SRC" ]`. A Write to an unrelated file no longer starts python. **Red first:** T5 (an unrelated file, no backlog) counted `--print-out` calls. On the head hook it got `(0, False, [], 1)` and wanted `(0, False, [], 0)`. **Re-measured cost** of the call it saves: 0.20-0.21 s per Edit/Write unloaded, against 0.03 s for a bare `python3 -c pass`. Claude measured 0.40-0.45 s under load. |
| R5 | CL-L4 (stale comments) | **FIXED.** The comment block above `GENERATED_DIR`, the index docstring's BOUND, and `mark_pages`'s docstring now say where the backlog page and its markers live. |

**Hook mutations cannot live in a manifest.** A manifest `file` must be `scripts/<stem>.py` (`check-plan-code.py`, the
manifest loader). So the two hook behaviours were proved by hand mutation in a copy: putting back `2>&1` kills T4, and
calling `ask_page` before the `case` kills T5 (see Mutations).

## Codex's LOOSENING-CHECK lines

Codex answered all 68 flagged ids with **not a loosening**, and this round agrees with each one. The ids are listed
in `docs/reviews/codex/explain-w2-t11-r1-codex.md` under *Loosening answers*:

`ed3db0bc824f` `3a5c92246fc9` `5715213ac100` `ba4cc6db6381` `6df4cf4d41d6` `d3cf08eda2ef` `ed2197b34ac3` `029f1cb20b95`
`b794b648ab30` `c00fab252e3d` `95f57d638914` `6e3784e9f7da` `029715cb7912` `8651d3e0b47d` `4d43d6ce2373` `3c94523e2e60`
`e60231dc4b5f` `8632682e6fcc` `352db7112988` `0b831788de95` `5d21ec0a80a1` `32a708bcc6d8` `611c928472e9` `690467360d57`
`3ea5ffe2e258` `8d8ed4130108` `53ff4d812729` `2b2db24fd3bd` `2ebbadedd350` `1e14aeb76b0d` `00601de61451` `5b44b0c6412d`
`4eebde43e199` `f2ec69452553` `dbc7d98a966a` `6c09bcc0cbb0` `91aa557fc1b6` `f1831576e421` `90def6e58990` `9ce3ad305472`
`386b38e7339c` `184f829dfb68` `b829857d7833` `6c924eba2c61` `4e053f3e9039` `c5b5da3516fa` `53763efe134c` `201c4cf3d5ad`
`3b954ae862de` `2299f01d0be2` `edc42864913f` `18502b0cb46c` `285dcb39a991` `bbd6b5997523` `775350e6e9dd` `db90bfda0feb`
`af36e0e9e679` `3e70045dceef` `fa15df2a88a1` `3912e39310c5` `d64f5b8ac91d` `cc58ecfff4a9` `bdb5ef1c16c8` `5ef4a7079957`
`f945b7a9b7fd` `09a3680cb4be` `05b4bdd71cd3` `ecdb1d582daa`

These lines come from a diff against origin/master, and the stack under this branch (explain-w2-t9, t10) is not
merged. They are the stack's reader and hook changes, which this round's fold does not loosen. The fold's own gate
lines (the hook's exit-2 paths, and the suite refusal) only gain conditions. The refusal tuple grows from one directory
to two, and a mutation pins the second one.

## Mutations

| Manifest | Count | Run (diagnostic slice in a copy: each mutation alone, the named cases read off the red lines) |
|---|---|---|
| explainer-serve | 323 → 326 | the 3 new `generated_page` entries (backlog-table to GENERATED_DIR again; EVERY page to ROOT; abspath dropped): 3 killed, each by its named case (572/573, 570/573, 572/573) |
| regen-pages | 84 → 86 | the 2 new entries (`launch` hands ROOT as written; the refusal forgets `_IMPORT_ROOT`): 2 killed by their named case (164/165 each). The 2 entries re-anchored onto the new refusal line (fix-493 r1 L4, fix-493 r2 lexical): 2 killed by their named case (162/165, 164/165) |
| hook (by hand, no manifest can host a `.sh`) | — | `2>&1` put back: killed by T4 (163/165). `ask_page` before the `case`: killed by T5 (163/165) |

`expected_mutations.py` now matches, and `check-plan-code.py --anchors .` resolves every anchor exactly once
(121 manifests, 9665 entries). The full sweep was not run.

## Route and bet

**ACCRETE.** These changes are one helper (`generated_page`), one env rewrite in `launch`, the hook's `ask_page`
moved behind the trigger, and comments. None came from an earlier fold. This subject's decision-log row, carrying the
bet for round 2, was appended to `docs/reviews/decision-scheme/decision-log.jsonl` before round 2.

**Transitional (not a defect of this fold):** until explain-w2-t11 merges, master's generator ignores
`EXPLAINER_SERVE_ROOT`. Also, a relative root that names the caller's missing `docs/explainers` is now refused loudly
(rc 2 from `served_root`), where before it was silently lost in the clone.
