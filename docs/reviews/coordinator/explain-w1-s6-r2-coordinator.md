# Round 2 — `explain-w1-s6` — coordinator — the seed checked as whole-page bytes, a symlinked page root refused

Subject: slice S6 of `docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md` (plan Tasks 8, 9 and 10 — backlog
#762), PR #674, branch `explain-w1-s6-fresh-repo`. Reviewed head f637bca2.

- Codex: `docs/reviews/codex/explain-w1-s6-r2-codex.md`. 1 High, 1 Medium (H1, M1). NOT CONVERGED.
- Claude: not run this round.

REVIEW GAP: claude — alternation

Both findings were caused by the round-1 fold, each in the component that fold changed.

```yaml
round: 2
fixes_nontrivial: true
subject: explain-w1-s6
halves:
  codex: ran
  claude: alternation
findings:
  - {id: H1, severity: High, aim: instrument, fix_induced: true, component: brief-compose-seed-current, disposition: fixed}
  - {id: M1, severity: Medium, aim: deliverable, fix_induced: true, component: page-root-first-compose, disposition: fixed}
```

**H1 (High): the seed-freshness check applied `extract_tray` to both operands.** Because both sides went through the
same function, a change to the extractor moved both together and the case could not see it. Codex showed this with
`#qbox` at width 99%. The round-3 bet was a redesign, so no transform is now shared by the two operands:

- One operand is the shipped seed's bytes, with nothing applied.
- The other is `seed_now()`: the whole page the current composer emits for the seed's source. That source is the
  fragment in `scripts/fixtures/seed-page.fragment.html`, a fixed title and a constant stamp, with the tray of this
  repository's newest tray-bearing page.

`main` and `seed_now` both call `compose_page`, so any change on the composer's path reaches the check. Whole-page
identity is possible because the stamp is a constant: the provenance timestamp is the only thing that varies, and
`main` adds it.

The new check found the shipped seed already stale. It predated SHIM's `--mono` line, which the r1 tray-only
comparison could not see. The seed was re-shipped with the new `--reship-seed` flag; its diff is that line and the
stamp only.

Three cases:
- "the seed is current": red at 278/279 before the re-ship, green after.
- "an extractor change the seed was not re-shipped for goes red": `extract_tray` is patched to emit `#qbox` at 99%.
- "--reship-seed writes exactly the page seed_now emits".

The mutation that restores the r1 design (`extract_tray(seed) == extract_tray(now)`) is killed by the extractor
case. That is the red the r1 design shows for Codex's own change.

**M1 (Medium): `served_root` resolved both paths before comparing them.** If `project/docs` linked to `outside`,
compose created `outside/explainers`. The fix has three parts:

- The project test is lexical. It uses `os.path.abspath`, and only the project directory is resolved.
- `docs` and `docs/explainers` are each lstat-checked. A symlink or a file is refused with a message naming
  `EXPLAINER_SERVE_ROOT`.
- `served_root` creates nothing. `main`'s existing `mkdir` makes the root, and only after the source is found and the
  page composes.

Four cases, red at 273/277 before the fix and green after:
- a symlinked `docs/`, with a valid fragment and an invalid one: refused, and nothing created outside;
- a symlinked `docs/explainers`, both existing and dangling: refused;
- `docs` that is a file: refused, never a traceback;
- an invalid fragment, or a missing `--source`, in a fresh project: nothing created.

The plain fresh-project case, kept from r1, still creates the root.

**Mutations.** Four entries were re-anchored and nine are new, so the brief-compose pin goes from 140 to 149. Each of
the 13 was killed by the case it names in a `git archive HEAD` copy, run at 3fecc4c9. Every anchor in every manifest
resolves exactly once (7131 anchors), and no manifest repeats an edit-anchor tuple. The brief-compose self-test count
goes from 273 to 279. One `sweep-growth.jsonl` row prices the new mutations at 55 s.

**`--require`.** CI runs `check-explain-wave1 --run --require <list>`. Three targets are NOT MET, and none of them
is on that list:
- `closure-generator`
- `closure-runner`
- `generator-suite-without-hook`

All three belong to slices S4 and S5 (PRs #671 and #673), which are not merged into this branch.

Next: round 3, one half by alternation (Claude), with `REVIEW GAP: codex — alternation`.
