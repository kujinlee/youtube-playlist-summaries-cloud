# Round 2 — `explain-w1-task3` — coordinator — five findings, all fixed

Subject: plan Task 3 of `docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md` (the page-runner
registration, backlog #762), PR #668, branch `explain-w1-s3-registration`.

- Codex: `docs/reviews/codex/explain-w1-task3-r2-codex.md`. 2 High, 1 Medium, 2 Low (F1..F5 in file order). NOT CONVERGED.

REVIEW GAP: claude — alternation

Round 2 runs ONE half by the round topology (`docs/review-method.md` → *Round topology*); Codex ran.

```yaml
round: 2
fixes_nontrivial: true
subject: explain-w1-task3
halves:
  codex: ran
  claude: gap
findings:
  - {id: F1, severity: High, aim: instrument, fix_induced: true, component: server-mutations, disposition: fixed}
  - {id: F2, severity: High, aim: deliverable, fix_induced: false, component: trust-rule-resolve, disposition: fixed}
  - {id: F3, severity: Medium, aim: instrument, fix_induced: true, component: sweep-costs, disposition: fixed}
  - {id: F4, severity: Low, aim: deliverable, fix_induced: true, component: trust-rule-tables, disposition: fixed}
  - {id: F5, severity: Low, aim: instrument, fix_induced: true, component: server-mutations, disposition: fixed}
```

**F1 (High): two server mutations shared one anchor, so the manifest would not load.** Round 1's generator-symlink
mutation repeated the anchor of the behaviour-3 404 mutation. `load_manifests` refuses duplicate anchors, so
`check-sweep-growth.py` said CANNOT RUN. Commit 34cb8130 gave the C1 mutation its own two-line anchor. This round's F2
moves the generator check, so five anchors were re-bound onto the new text: the rooted argv, backlog #408, the body
fields, the behaviour-3 404 (`if not _resolves_inside(here / script, here):`), and the C1 generator (the same line plus
its comment line, so the two stay distinct). Afterwards the all-manifest anchor resolve gave 7,013 entries, 0 load
problems, 0 anchor problems and 0 pin drift, and `check-sweep-growth.py --base origin/master` printed a number, not
CANNOT RUN. Each of the five re-bound mutations was killed by hand on a `git archive` copy by the case it names.

**F2 (High): containment was checked apart from use.** At start the registered runner was checked to resolve inside
`scripts/`. Refresh then ran it by name and never checked it again, so a runner swapped afterwards for a link to an
outside file was run. Now `_regenerate`, under the page's lock and immediately before the exec, re-resolves the runner
with `_resolved_inside` and runs the RESOLVED path. If the runner no longer resolves to a file in `scripts/`, that
Refresh answers 500 `the registered runner <name> no longer resolves to a file in scripts/ — NOT REBUILT.` and nothing
runs. The generator's containment check moved to the same place.

⚠ **Accepted residual:** a swap between that re-check and the exec, or at start between the check and the read, is
still possible. Whoever can write `scripts/` can already rewrite the server itself, so closing that window would protect
nothing. A code comment in `_regenerate` says this.

Cases (behaviour 19): "review r2 F2: a runner swapped AFTER registration for a symlink to a runner OUTSIDE scripts/ is
refused at Refresh" and "review r2 F2: Refresh runs the runner's RESOLVED path". Both were red before the fix and green
after. Behaviour 6 and the C1-inside case now expect the resolved path. Two mutations ("not re-checked at Refresh",
"runs the registered NAME") were each killed by their case.

**F3 (Medium): the sweep-growth row was stale.** The row from round 1 priced 9 mutations at the old 55 s and left out
the re-price. Commit 28db4394 added the 5,951 s re-price row. With this round's code committed (565b305f),
`check-sweep-growth.py --base origin/master` refused 6,699.7 s against 6,360 s of rows, which is 340 s past. That equals
the 4 new server mutations at the 85 s row (4 × 85 = 340). Commit e5da8e5c appends that row, and the check now passes.

**F4 (Low): `setattr(sys.modules[__name__], "REGENERABLE", …)` slipped past the table-write scan.** `_table_writes`
now counts any string constant or keyword argument equal to a table name outside its literal. That covers `setattr`,
`globals()[…]`, `vars()[…]` and `globals().update(REGENERABLE=…)`. The real runner's own AST check had spelled
`top["REGENERABLE"]` as a string, so it now derives the name (`regenerable.__name__.upper()`). Its two behaviour-13
mutations were killed by hand again. Cases (behaviour 18): "REGENERABLE rebound through setattr" and "… through
globals().update(REGENERABLE=...)". Both were red before the fix and green after, and one mutation each (the constant
branch, the keyword branch) was killed.

⚠ Bound: a write through an alias, or through a name built at run time, is still not seen. The source is never
executed.

**F5 (Low): the bare-name mutation's case did not witness the bare-name rule.** Its `a/b.py` fixture is also refused
by the later containment check. The mutation now names a new behaviour-7 case, "a runner named ./x.py, which resolves
inside scripts/", in which `x.py` is a valid runner present in `scripts/`. Only the bare-name clause refuses that case.
It passed with the check in place and went red with the check mutated away; it was killed by hand.

Counts: the server suite went from 413 to 418 cases, 418/418. The runner suite is 128/128. Server mutations went from
180 to 184 (the pin changed in `scripts/mutations/expected_mutations.py`). The plan's Task 3 behaviours 7 and 18 were
extended, and behaviour 19 was added.
