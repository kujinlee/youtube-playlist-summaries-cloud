# Round 1 — `explain-w1-task3` — coordinator — thirteen findings, twelve fixed, one deferred to Task 4

Subject: plan Task 3 of `docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md` (the page-runner
registration, backlog #762), PR #668, branch `explain-w1-s3-registration`.

- Codex: `docs/reviews/codex/explain-w1-task3-r1-codex.md`. 1 High, 2 Medium (C1..C3 in file order). NOT CONVERGED.
- Claude: `docs/reviews/claude/explain-w1-task3-r1-claude.md`. 1 Medium, 9 Low (M1, L1..L9). NOT CONVERGED.

C1 and L2 are one defect, as are C2 and M1, and C3 and L1; each pair is recorded once per half, with the same fix.

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w1-task3
halves:
  codex: ran
  claude: ran
findings:
  - {id: C1, severity: High, aim: deliverable, fix_induced: false, component: trust-rule-resolve, disposition: fixed}
  - {id: C2, severity: Medium, aim: deliverable, fix_induced: false, component: trust-rule-parse, disposition: fixed}
  - {id: C3, severity: Medium, aim: deliverable, fix_induced: false, component: trust-rule-timeouts, disposition: fixed}
  - {id: M1, severity: Medium, aim: deliverable, fix_induced: false, component: trust-rule-parse, disposition: fixed}
  - {id: L1, severity: Low, aim: deliverable, fix_induced: false, component: trust-rule-timeouts, disposition: fixed}
  - {id: L2, severity: Low, aim: deliverable, fix_induced: false, component: trust-rule-resolve, disposition: fixed}
  - {id: L3, severity: Low, aim: deliverable, fix_induced: false, component: trust-rule-sources, disposition: fixed}
  - {id: L4, severity: Low, aim: deliverable, fix_induced: false, component: trust-rule-tables, disposition: fixed}
  - {id: L5, severity: Low, aim: instrument, fix_induced: false, component: shipping-sets-pin, disposition: fixed}
  - {id: L6, severity: Low, aim: instrument, fix_induced: false, component: features-hook, disposition: fixed}
  - {id: L7, severity: Low, aim: instrument, fix_induced: false, component: sweep-costs, disposition: fixed}
  - {id: L8, severity: Low, aim: instrument, fix_induced: false, component: server-mutations, disposition: fixed}
  - {id: L9, severity: Low, aim: instrument, fix_induced: false, component: server-suite, disposition: filed}
```

**C1 = L2 (High): a name that resolves out of `scripts/` registered and ran.** `is_file()` follows a symlink, so a
`scripts/runner.py` linking to an outside file passed. New `_resolves_inside(path, scripts)` resolves strictly and
requires a regular file whose parent IS `scripts/`. `register_pages` uses it for the runner (a BadRegistration) and
`_regenerate` for a generator (the not-installed 404, the runner not started). The spec §5 says the name "must resolve
to a file in the server's own `scripts/` directory", so a symlink that resolves INSIDE is that file and is accepted;
two cases state that scope and passed before and after. Cases: behaviour 8's "a runner that is a symlink to a valid
runner OUTSIDE scripts/" and "a generator that is a symlink to a file OUTSIDE scripts/ is not installed", red before
the fix, green after. Two mutations (each reverts to `is_file()`) are each killed by their case.

**C2 = M1 (Medium): nesting past the decoder or the parser escaped as a traceback.** `json.loads` and `ast.parse` now
also catch `RecursionError` and `MemoryError` and raise the BadRegistration: rc 2, one `FAIL:` line. Cases "a JSON
registration nested too deeply to decode" (200,000 `[`) and "a runner nested too deeply to parse" (200,000 unary
minus), in process and through `start`, red before (a traceback), green after; one mutation each, killed.

**C3 = L1 (Medium): a page's bound had no ceiling.** `1e999`, `1e12` and a 400-digit int registered, then a Refresh
raised `OverflowError` at the lock's deadline. A value must now lie in `(0, REGEN_TIMEOUT_MAX]`; `REGEN_TIMEOUT_MAX`
is 3600 s, at least the server's default `REGEN_TIMEOUT` (300 s) and the real runner's largest (60 s), and far below
`threading.TIMEOUT_MAX`. Three trigger cases, red before, green after; the boundary case "exactly REGEN_TIMEOUT_MAX
registers" was red before (the name did not exist). One mutation (`secs > 0`) is killed by the three triggers.

**L3 (Low): `PAGE_SOURCES` outside the table or the repository.** Keys must be `REGENERABLE` keys; each path
non-empty, not absolute, no backslash, no `..` component. Three trigger cases, red before, green after; two mutations,
each killed.

**L4 (Low): a runner could hold a different table at run time than the one registered.** `_table_writes` walks the
runner's tree and refuses any write to a table other than its one module-level literal: a subscript, augmented,
repeated or in-function assignment, `del`, an in-place method call, an import alias. Five trigger cases, red before,
green after; two mutations (the refusal and the method-call branch), each killed. ⚠ Bound: a write through an alias
or `globals()` is not seen; the source is never executed.

**L5 (Low): the 369 pin's comment named the wrong edge.** `check-shipping-sets.py` now says the gained edge comes
from `name_tables` reading the runner's `REGENERABLE` literal. Comment only.

**L6 (Low): a stale pointer.** `.claude/hooks/regen-features-page.sh` now points at `PAGE_SOURCES["features"]` in
`scripts/regen-pages.py`, copied at start by `register_pages`; the stale count claim is removed. Comment only.

**L7 (Low): the server manifest's sweep price was stale.** The suite (413 cases) ran 122.1 / 123.3 s locally. At the
last CI timing's ratio (55 s a mutation, 52 s control when local was 80 s): 123 × 55 / 80 = 84.6 → 85 s a mutation,
123 × 52 / 80 = 80 s control and re-control, an estimate by ratio, noted in `scripts/sweep-costs.json`'s sources.

**L8 (Low): behaviour 5's case was named by no mutation.** The allow-list mutation's `expect` now also names it;
killed by hand (both named cases red).

**L9 (Low): DEFERRED to plan Task 4, filed against it, not fixed here.** The suite's top-level `register_pages()`
reports a refused real registration as a traceback; Task 4 replaces that call, so a fix here would be deleted by the
next task.
