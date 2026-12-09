# Architecture review (Phase 6) — where "this page has a type" is enforced (comprehensibility suite plan, backlog #384)

Convened 2026-12-09 by round 3 of `comp-suite-plan` (`docs/reviews/claude/comp-suite-plan-r3-claude.md`, *Thrashing
statement*). Subject: `docs/superpowers/plans/2026-12-09-comprehensibility-suite.md` at
`0efa560ef823e2fc1a3f5abc49955676750d3cff`, component **composer** — Task 8's rule for which compose may run on a
fragment that declares no page type. The plan implements the APPROVED spec
`docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md`; the spec, the owner's answers and the ADRs
are not reopened here.

What was RUN: the code reads quoted below (`scripts/` at that head), and two composes into a scratch folder
(*Measured*). Nothing is built: the subject is a plan, so the redesign is a change to the plan's Task 8, and its
cases are the plan's, not yet code.

## Verdict — REDESIGN: no caller declares anything about typing; the composer reads three facts that already exist

The round-2 design asked the CALLER to say "this fragment is untyped, and I am a generator / a recompose"
(`--untyped generator|recompose`). That is a second statement of something the fragment already says, made by a
party that does not hold the fragment's text, and every round-3 composer finding is that second statement
disagreeing with the first or going unchecked.

**The redesign: every compose resolves to exactly one of three facts, each read where it already lives, or is
refused.**

| # | Fact | Read from | Who is this |
|---|---|---|---|
| 1 | the fragment declares `page-type` | the fragment (`page_markup.page_type`) | a hand-written page, new OR recomposed — the type travels with the fragment |
| 2 | `--slug` is one of the four generated page types, and `--out` is given | the argv every generator passes TODAY | `goal-tree.py`, `gen-backlog-page.py`, `gen-features-page.py`, `gen-goals-page.py` |
| 3 | a page already exists at `--replaces` (default: `--out`) and declares no type | the file system | a recompose of a LEGACY page — not a new page |

Anything else is refused, exit 2, naming the meta line to add. Rule 1 is tried first and never refuses on account
of 2 or 3: **no option can make a typed fragment fail**, which is the property R3-CL-H1 lacked.

What it removes: the `--untyped` flag and its two values; the edits to the four generators (they are not touched
at all); the three-way refusal matrix of case 8.14; the sentence "a caller missing the flag is red at once"
(R3-CL-M1 — there is no flag to miss); and the branch r3 proposed inside `ask_answerer` (read the fragment's type,
then decide which flag to pass).

What it adds: one option, `--replaces PAGE`, passed by ONE caller (`ask_answerer.compose_with_brief_compose`),
unconditionally, with a fact that caller already holds (the page it is about to replace).

**It does not change the spec.** §5's Q4-A clause is a property (*"FAILS IF a new page is composed with no type,
or the composer's own suite or any generator's composed page changes otherwise"*) and the spec's Status line
leaves each mechanism to the plan. All three rules are mechanism.

## The arming evidence

`python3 scripts/check-review-decision.py --subject comp-suite-plan` could NOT confirm the arming:

```
CANNOT RUN — a round document for 'comp-suite-plan' cannot be read: finding 'R1-CL-M3' has disposition='rejected', not one of ['declined', 'filed', 'fixed', 'refuted']
```

Treat the script's answer as NOT RUN at `0efa560e`. (The round-1 header is corrected in the round-3 fold; see the
coordinator document.) The arming below is read by hand from the round documents.

| Round | Finding | Caused by | Checked how |
|---|---|---|---|
| 1 | R1-CL-M3: an untyped fragment composes with `--out` | the first draft (not fix-caused) | round-1 coordinator: rejected as a BOUND |
| 2 | R2-CX-H1: the `--out` exemption leaves the spec's compose-time clause unenforced | the round-1 fold, which wrote the "BOUND traced to Q4-A" text | spec §5: the clause is under *DECIDED*, and the BOUND list does not name it |
| 3 | R3-CL-H1: `ask_answerer` passes `--untyped recompose` always; 8.14 refuses `--untyped` on a typed fragment | the round-2 fold, which added the flag, the refusal and the call | `ask_answerer.write_into_page` recomposes the page's own fragment; a fragment typed by Task 8 is refused |
| 3 | R3-CL-M1: three of four generators would not go red on a missing flag | the round-2 fold (the claim came with the flag) | `regen-pages._self_test`: *"No generator runs: every launch is a fake"* |
| 3 | R3-CL-L1: 8.13's green half and 9.16 cannot exit 0 with no tray source | the round-2 fold (8.13 is new in it) | measured below |

Rounds 2 and 3 both carry findings caused by the previous round's fix, in one component. That is the arming
condition (`docs/review-method.md` → *The arming condition — full account*). It is thrashing, not the prose floor:
R3-CL-H1 is a behaviour the built code would have had, not an under-specified sentence.

## Why each patch was locally correct and the class stayed

Each fold answered one question — *who may compose an untyped fragment?* — with a new exemption keyed on something
that is not the page:

- round 0: `--out` exempts. `--out` says where the file goes, not what the page is.
- round 2: `--untyped <who>` exempts. The caller says what the fragment is; the fragment also says it. Two
  sources, so a rule was needed for when they disagree (8.14 refuses), and the one caller that recomposes
  hand-written pages disagrees for every page typed after Task 8.
- round 3's proposed fix: the caller reads the fragment's type first and passes the flag only if it is `None`.
  Locally correct, and it moves the composer's read into a second program — the shape
  `scripts/check-vocabulary-collisions.py` exists to refuse (*"A duplicated mechanism is never locally incorrect"*).

The same seam was already redesigned once, one day earlier, for the same reason. `brief-compose.main`:

```
# ⛔ backlog #847 (Phase 6): the page to skip is its OWN option. `--out` used to mean it too, and a caller that
# pointed `--out` at a private file (goal-tree, to replace its served page by one rename) silently lost the skip.
exclude = pathlib.Path(a.exclude).expanduser() if a.exclude else out
```

`--replaces` is that lesson applied to the second thing `--out` cannot mean for a caller that composes into a
private file: *which page is this compose replacing*.

## The facts the redesign rests on, each read in code

**Rule 2 — every generator already names its page type.** The four call sites, at `0efa560e`:

| Caller | Its composer argv (quoted) |
|---|---|
| `goal-tree.write_page` | `"--slug", "goal-tree", "--title", PAGE_TITLE, "--out", str(composed), "--exclude", str(out)` |
| `goal-tree.py`'s suite (the whole-compose reference) | `"--slug", "goal-tree", "--title", PAGE_TITLE, "--out", str(_full_out), "--source", str(tray_src)` |
| `gen-backlog-page.main` | `"--slug", "backlog-table", "--title", "Backlog — every item, in plain sight", "--out", str(args.out)` |
| `gen-features-page.main` | `"--content", str(frag), "--slug", "features", "--out", str(args.out)` |
| `gen-goals-page.main` | `"--content", str(frag), "--slug", "goals", "--out", str(args.out)` |

`regen-pages.REGENERABLE`'s keys are `backlog-table`, `goals`, `features`, `goal-tree`, and spec §5 defines the
four generated types as *"the four `REGENERABLE` keys"*. So for a generated page the type is ALREADY on the
command line, in `--slug`, and Task 7's `PAGE_TYPES` holds the same four names. No generator changes; its argv is
byte-for-byte today's, so *"any generator's composed page changes"* cannot be observed.

**Rule 2 changes no byte.** With `--out`, `main` uses `--slug` only for the default name (`root /
f"{date}-brief-{a.slug}.html"`, taken only when `--out` is absent). Measured below.

**Rule 3 — the recompose has the page.** `ask_answerer.write_into_page` gets `page, frag, why = page_files(root,
doc)`, writes the edited fragment to `<root>/.ask/tmp/<id>/`, calls `composer(tfrag, title, tpage)` and then
`os.replace(tpage, root / tpage.name)`. The page it replaces is `page` — in hand, and not passed today.
`regenerated_by(before)` returns early for a generated page, so this path's population is hand-written pages only
(r3's reading, confirmed).

**Rule 1 — the hand compose with no `--out`.** `check-explain-wave1.py` composes `first-fragment.html` twice with
no `--out` (Target 16's `run_child`, and the acceptance script's `run(...)`). Round 2's R2-CO-1 fix (the fixture
gains the `topic` declaration) is rule 1 and stays.

**The composer's own suite.** Three `main([...])` calls compose an untyped fragment with `--out`:

| Case (by its name) | `--out` | Under the redesign |
|---|---|---|
| *main lifts from the OTHER page, not the one it is overwriting* | a page that exists, untyped | rule 3, argv unchanged |
| the `--exclude` case (backlog #847) | a fresh private file | goal-tree's shape: its `--slug` becomes `goal-tree` (rule 2) |
| *following the remedy — the same empty root, --source the seed page* | a fresh file | a new hand-written page: its fragment gains the `topic` declaration (rule 1) |

## Measured (2026-12-09, at `0efa560e`, scratch folder outside the repository)

| Claim | Result | How |
|---|---|---|
| `--slug` changes no composed byte when `--out` is given | equal: both hash `577f197e2003` once the build time is cut | one untyped fragment composed twice, `--slug goals` and `--slug zzz`, same `--source`, `HOME` and `EXPLAINER_SERVE_ROOT` isolated; `sed` removes `YYYY-MM-DD HH:MM`; `shasum` |
| an untyped `--out` compose with no tray source fails for a reason unrelated to typing (R3-CL-L1) | exit 1, `no page in … contains an Ask tray. Refusing to write a brief without it` | the same fragment, no `--source`, isolated root |

Not measured: no generator was run; the redesign's cases are not written, so none was seen red or green.

## Alternatives, and why not

| Alternative | Verdict |
|---|---|
| Keep `--untyped`; the answerer passes it only when the fragment is untyped (r3's fix) | patches the instance; two readers of one declaration; the generators' four flags stay unproven by any suite |
| The type travels with EVERY fragment — generators write a `page-type` meta too | cleanest rule, and it changes all four generated pages, which the spec's FAILS IF names. It would MOVE THE GOAL; not taken, and not proposed here |
| Enforce only at the gate over tracked pages (Task 11) | the spec has two DECIDED clauses; the compose-time one would be unenforced, and a page in `~/explainers` is outside every gate. Changes the spec |
| Infer "not new" from the output path (the reviewer's round-1 rule) with no `--replaces` | right for a recompose in place; wrong for the answerer, which composes into a private folder — the backlog #847 lesson |

## What the redesign does NOT remove (stated, each with its observation)

1. **A hand-written compose that names a generated type** (`--slug goals --out x.html`) composes untyped. A wrong
   statement visible in the command, as `--untyped generator` was; a page committed under `docs/explainers/` this
   way is failed by Task 11 (11.3).
2. **A file already at the output path** makes any untyped compose a recompose. Replacing an existing untyped page
   is not composing a new one; a page whose CONTENT is swapped under a legacy name is not seen by any check here.
3. **A legacy fragment whose page is gone** is no longer recomposed by the answerer: nothing is replaced, so it is
   a new page with no type, and the refusal is the spec's. The answer stays in the ledger panel with the reason
   `brief-compose exit 2`. The plan carries a case for it.
4. **A generator that renames its `--slug`** would be refused in production. No generator is edited by this plan;
   the plan's Step 3 runs each real generator once so rule 2 is observed against the real call sites, and that
   is a one-time observation, not a standing guard.

## Stop condition

The redesign has failed if a later round finds, in Task 8's admission rule, a compose that is correct today and
refused, or a new hand-written page that composes untyped by a route other than residues 1–2. Round 4 is past the
round cap (`docs/review-method.md` §0 Q4c): such a finding is FILED unless it is a BLOCKER, and a second
restructuring is not convened on a plan — the next evidence is the build's own suites.

## What was decided here that was not written down

- *"New page"* now has a definition the composer can read: **no page exists at the path this compose replaces.**
  The spec uses the phrase and never defines it; the plan's Task 8 states it.
- A generated page's type is its `--slug`. It was true before this review and written nowhere.
