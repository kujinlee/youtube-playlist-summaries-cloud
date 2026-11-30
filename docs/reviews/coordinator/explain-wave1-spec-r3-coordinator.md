# Round 3 — `explain-wave1-spec` — coordinator — NOT CONVERGED (Claude); THRASHING, seam redesigned

Subject: `docs/superpowers/specs/2026-11-29-explain-plugin-wave-1-design.md` (DRAFT) at `20e8de5b`. Claude ran on
that head (`docs/reviews/claude/explain-wave1-spec-r3-claude.md`, 9 findings, NOT CONVERGED; verdict
`docs/reviews/verdicts/explain-wave1-spec-r3-claude.verdict.json`, `gate_ran: true`).

REVIEW GAP: codex — alternation

```yaml
round: 3
fixes_nontrivial: true
subject: explain-wave1-spec
halves:
  codex: gap
  claude: ran
findings:
  - {id: M1, severity: High, aim: deliverable, fix_induced: true, component: q6-serve-copy, disposition: fixed}
  - {id: M2, severity: High, aim: deliverable, fix_induced: false, component: cut-d, disposition: fixed}
  - {id: M3, severity: High, aim: deliverable, fix_induced: true, component: q6-serve-copy, disposition: fixed}
  - {id: M4, severity: High, aim: deliverable, fix_induced: true, component: gate, disposition: fixed}
  - {id: M5, severity: High, aim: deliverable, fix_induced: true, component: fails-if, disposition: fixed}
  - {id: m1, severity: Medium, aim: deliverable, fix_induced: true, component: fails-if, disposition: fixed}
  - {id: m2, severity: Medium, aim: deliverable, fix_induced: true, component: metric, disposition: fixed}
  - {id: m3, severity: Medium, aim: deliverable, fix_induced: true, component: q8-rc, disposition: fixed}
  - {id: n1, severity: Low, aim: deliverable, fix_induced: false, component: prose, disposition: fixed}
```
**YAML values** follow round 1's convention (`check-review-decision.py:610-615`): High/Medium/Low stand for the
review's MAJOR/MINOR/NIT. `fix_induced: true` marks a finding in text an earlier fold wrote. Components keep
round 2's names so the two rounds can be compared: `fails-if` (round 2: X3, X6; round 3: M5, m1), `q6-serve-copy`
(round 2: X4; round 3: M1, M3) and `gate` (round 2: X7; round 3: M4) each carry a fix-induced finding in two
consecutive rounds. **Phase 6's arming condition is met in three components**, and they are one seam (below).

**Counts.** 9 findings: **0 BLOCKER, 5 MAJOR, 3 MINOR, 1 NIT.** Dispositions: **9 ACCEPTED and fixed in the spec,
0 REJECTED.** Five of them (M1, M2, M3, M5, m1) are not patched one by one: the seam they sit in was redesigned and
the redesign was built and measured on a scratch prototype, so the text each one objected to no longer exists.
Each finding was verified against the code before it was acted on.

## Findings

| Id | Sev | Finding (short) | Verified at | Disposition |
|---|---|---|---|---|
| M1 | MAJOR | Old Q6-A (move the serve copy into the server) cannot reach 8 components: the runner's name stays in the server for the Refresh argv | `explainer-serve.py:191` (`REGEN_RUNNER`), used at `:1753` and `:2491` | **Fixed by the redesign.** The server names no runner; it reads `scripts/explainer-pages.json`. Prototype, measured: 8 components, 4.25 h |
| M2 | MAJOR | Cut D's keep-true cannot move the closure: the hook load is already under an existence guard, and the measure counts it anyway | `gen-features-page.py:1671`, `:1676` | **Fixed by the redesign.** The four hook cases move to a script shipped with the hook; the path leaves the generator's text. Prototype, measured: 9 components, 6.25 h |
| M3 | MAJOR | Old Q6-C's figure (9, about 5.25 h) is wrong: 18 components, 12.75 h; 9 only if the runner's load of `session-state.py` is also cut | `regen-pages.py:1586-1589`, `:1619`; re-measured by deletion | **Fixed.** The option is now §8 Q1-C with both figures, labelled simulated |
| M4 | MAJOR | §6's gate cites the `--map` gap line; `--closure` prints a different one, and today's declaration already carries `goal-tree.py`, so the stated mutation cannot produce a gap | `check-shipping-sets.py:885` (map), `:1007` (closure), `:1295`, `:1309-1310` | **Fixed.** §6 names the closure-mode line, says the gate exists only once §8 Q3 is answered and how each answer prints it. Observed through the checker's own functions: 5 gaps on today's wave-1 files, 0 on the prototype, 1 after the mutation |
| M5 | MAJOR | The 404 FAILS IF line could not be observed under old Q1-A: a wave-1-only install has no table entry to be "not installed" | spec §5 at `20e8de5b`; round 1's trust rule against round 2's X6 | **Fixed by the redesign.** Three Refresh states, each observed on the prototype: 400 with no registration, 404 with a registered runner and an absent generator, unchanged with everything present |
| m1 | MINOR | Cut D's NOT RUN count was 3; the presence case makes 4 | `gen-features-page.py:1672-1673` | **Fixed by the redesign**: D needs no NOT RUN. The count 4 is stated where the round-2 design is kept as an alternative (§8 Q1, last bullet) |
| m2 | MINOR | §7 divides by a fixed 4.75 h although an answer to §8 may add priced components | spec §7 at `20e8de5b` | **Fixed.** The denominator is the argued price of the set as the answers leave it, and the row must state it |
| m3 | MINOR | Q8-B's cost omits that it contradicts the standing rule "Cannot run is a FAILURE" | spec §8 Q8 at `20e8de5b` | **Fixed.** Q8-B's cost says choosing it amends that rule. Q8's scope is narrowed: only §8 Q7-A still needs it |
| n1 | NIT | §6 lists three of the four `ALWAYS` bounds; the keychain is missing | `scripts/mkt_isolate.py:56-62` | **Fixed.** The fourth bound is stated, with what it means for the run |

## Thrashing or prose floor?

**Thrashing, in one seam; prose floor outside it.** The seam is how `explainer-serve.py` and
`gen-features-page.py` stop naming parts that are optional. Evidence per finding:

| Finding | Which earlier fix caused it | Kind | Does the redesign remove the cause? |
|---|---|---|---|
| M1 | Round 1's fold wrote Q6 with a target computed by deleting the load edge only; round 2's X4 fix re-costed it and kept the target | mechanism | **Yes.** The cause was a target no mechanism reached. The target is now a measurement of built code |
| M2 | None: latent in the draft (cut D was described as an existence check from the start). Same class as M1 | mechanism | **Yes**, same reason |
| M3 | Round 1's fold wrote Q6-C's figure from the simulated graph; round 2 repeated it | mechanism (a figure, but produced by the same simulation) | **Partly.** Q1-C is still not built, so its figure is still simulated; it is now labelled so and carries the second cut |
| M5 | Round 2's X6 fix wrote an exact 404 line for a state that round 1's trust rule and round 2's X5 marker had made unreachable | mechanism | **Yes.** The states are enumerated from the prototype's behaviour; each FAILS IF line names an outcome that occurred |
| m1 | Round 2's X6 fix counted the NOT RUN cases without the presence case | mechanism (a count over cases the design no longer has) | **Yes.** The design no longer needs the count |
| M4 | Round 2's X7 fix wrote the gate's failing line from the wrong mode | prose (a wrong citation and a missing dependency on Q3) | **No, and it does not need to.** Fixed in place; the corrected line was then observed |
| m2 | Round 2's X8 fix let answers add components without updating §7 | prose | No. Fixed in place |
| m3 | Round 1's fold wrote Q8-B's cost | prose | No. Fixed in place |
| n1 | None | prose | No. Fixed in place |

The test in `docs/review-method.md` is *can a redesign remove it?* For M1, M2, M5 and m1 the answer is yes and the
prototype shows it: three rounds patched three mechanisms (a table, a runner, a hook) whose common defect was that
the file kept a name the measure reads. One rule replaces them: the name lives on the side that owns the optional
part. For M4, m2, m3 and n1 no redesign applies; they are the prose floor of a document that prices options.

**What the redesign does not settle**, recorded so it is not mistaken for convergence. The prototype did not show
the server's self-test passing in a wave-1-only tree (it crashes; the suite needs a fixture registration) and it
refuses `--stop` under a bad registration. Both are written in §5 as *not shown*, and both are new text of this
fold in the same seam.

## Stop condition for round 4

Round 4 is past the round cap (`docs/review-method.md` §0 Q4c): its findings are **filed, not folded, unless one
is a BLOCKER**. It is the Codex half, and it reviews the registration design, not the prose around it.

- **Converged** if round 4 has no BLOCKER and no finding that a §5 or §6 line marked *observed* cannot occur.
- **Stop and go to the owner** if round 4 finds that a measured target or an *observed* line is false, or finds a
  fix-induced defect of this fold in the registration seam. That would be a third consecutive fix-induced round in
  one seam after a redesign, which another fold cannot fix: the fork (§8 Q1-A against Q1-B or Q1-C) goes to the
  owner with the prototype's results, and a Phase 6 architecture review of the seam is convened.
- Every other round-4 finding is filed to the backlog and the spec goes to the owner's walkthrough as it stands.

## §8 after the fold

Q1 (where an only-if-installed name lives; merges the old Q1, Q6 and cut D's mechanism; recommended A,
registration, with the serve copy moved into the server, A1), Q2 (cut C, unchanged, the owner's question), Q3 (how
the set is declared; unchanged, now stated as what the gate depends on), Q4 (unchanged), Q5 (removed in round 1),
Q6 (merged into Q1), Q7 (unchanged), Q8 (scope narrowed to Q7-A; Q8-B's cost corrected). No owner H4 answer changed.

## Not done in this round

- Codex did not run (alternation, above).
- The prototype is scratch and is not committed; §9 of the spec says how to rebuild it.
- `check-shipping-sets.py --closure` was CANNOT RUN (rc 2: `node_modules` absent) in the worktree and in both
  scratch trees. Treat it as NOT RUN. The gate's lines were observed by calling the checker's `closure` and
  `closure_gaps` directly; `closure_main`'s rc and name prefix were read from the code, not run.
- The acceptance run of §6 (`mkt_isolate.py`) was not run. The wave-1-only observations were made with `HOME` and
  the server's root pointed into a scratch tree, which is weaker than the isolated world.
- §8 Q1's options A2, A3, B and C were not built.
