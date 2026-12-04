Reviewed head: feeef9c164f9cd84e699d1beb206943b2b26a043

# Comprehensibility suite spec — round 3, Claude half

Subject: `docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md` at `feeef9c1`. Codex does not run
this round (alternation). M5 (the needs-you node name) is with the owner and is not re-raised.

## Round-2 folds: closed or not

| R2 finding | Fold | Closed? |
|---|---|---|
| R2-1 composer type (gate-composer) | two modes split by `--out` | Mostly. The five `--out` callers are listed correctly (verified at the five call sites). The no-`--out` list is incomplete and `--reship-seed` was missed: F2 |
| R2-2 Q2 reference (q2-identity) | reference = what `consolidate` merges | **Closed.** Matches `identity` (set of pairs), `_item` (kind conflict drops identity, records `conflict`), `needs_from_ledger` (`ACTION:` prefix), `needs_from_backlog` (`NEEDS-OWNER-ACTION`), `consolidate` (`scripts/goal-tree.py:1557-1672`) |
| R2-3 owned count (gate-q3) | rendered-value check + stated BOUND | The bound is honest. The zero-row condition contradicts built, decided behaviour: F3 |
| R2-4 legacy ratchet (gate-coverage) | merge-base ratchet modelled on `check-ask-store.f1_problems` | Closed for the case it names. Small fail-open on a moved gate script: F7 |
| R2-5 coverage / negatives (gate-coverage) | exact §2 sentence match, CANNOT RUN, one negative per condition | **Closed.** The two section classes exist (`goal-tree.py:3087`, `:3226-3238`), and no other generator draws them |
| R2-6 legacy pages read by the review (page-questions) | the review reads linked legacy pages | Not closed. The population is wrong: F4 |
| R2-7 freshness (freshness) | the hook is an attempted rebuild, and pages it did not rebuild are named | Not closed. The fold adds a false claim about today: F1 |
| R2-8 Q1 note | the path and `current design` on one line in the 18 head lines | **Closed.** `HEAD_LINES = 18` and `⛔ obsolete` exist (`scripts/check-goal-status.py:139-152`) |

## Findings

### F1 — High — fix_induced (freshness) — §3, the freshness FAILS IF and its premise
**Evidence.** §3 exempts a stale page "the hook named as not rebuilt", because it "is stale and said so,
once, in a channel the session reads". The hook prints that line on stdout and exits 0
(`.claude/hooks/regen-pages.sh:13-25`; `scripts/regen-pages.py:31`, `:568`). The repository has measured that
channel as reaching nobody. Backlog #493 is open (`docs/backlog.md:482`): *"hook stdout on exit 0 is the
channel measured on 2026-09-11 … to reach nobody"*, and its own FAILS IF is *"a generator that raises
leaves the served page stale with no message the model or the owner sees"*. So the exemption rests on a
false statement about today, and the honest bound R2-7 asked for has become a dishonest one. A failed
rebuild is silent today, and the FAILS IF calls that "the hook working as built".
**Fix.** Rewrite the exemption as a BOUND. Say that a page not rebuilt is named only on hook stdout, which no
reader sees (backlog #493, open), so a failed rebuild is stale **silently** today. Cite backlog #493 as the row
whose build closes this, and name the lagging observation: a served page older than the merge, with no
`/_stale` banner when the change was not in `PAGE_SOURCES`. Drop "in a channel the session reads".
**CHANGES OWNER ANSWER Q1: no.**

### F2 — Medium — fix_induced (gate-composer) — §5 *How a hand-written page declares its type*, §6.2 Q4-A
**Evidence.** The spec says the plan lists invocations with `grep -rn 'brief-compose.py' scripts .claude .agents`,
and at `bda42b5c` finds exactly two without `--out`. Three more exist:
- **`--reship-seed`** (`scripts/brief-compose.py:1990-2003`). With no `--out` it writes `SEED_PAGE` and takes
  neither `--content` nor `--type`. The spec's own FAILS IF, *"the composer writes a page when neither `--type`
  nor `--out` is given"*, is therefore true of a built, required mode. The plan must either break the seed
  re-ship or invent an exemption.
- **Two `main` self-test cases** in `brief-compose.py`, both without `--out`: `--slug rootcase`
  (`:4188-4192`, which asserts `*-brief-rootcase.html`) and `--slug first` (`:4218-4222`, which asserts
  `*-brief-first.html`). They must gain `--type`, and their expected names change to `-<type>-`.

These are invocations through `sys.argv` and `subprocess`. A grep for the literal `brief-compose.py`
does not find the `main([...])` calls in the script's own suite, so the method the spec prescribes misses them.

Also unstated: what `--type X` does to a fragment that already carries a `page-type` meta. A recompose with
`--type` would add a second meta, which the gate refuses ("has two"). And a `--type walkthrough` over a
`topic` meta has no stated winner.

**Fix.** Name `--reship-seed` as a third mode, exempt from `--type`, and scope the FAILS IF to "a content
composition (`--content`)". Add the two self-test cases to the call-site list. State that `--type` REPLACES
an existing meta and never adds a second. Add the negative case: a recompose with `--type` of a typed
fragment, which must end with exactly one meta.
**CHANGES OWNER ANSWER Q4: no.**

### F3 — Medium — fix_induced (gate-q3) — §5 *Owned numbers*, the zero-row FAILS IF
**Evidence.** The spec says *"a 0-row node's line is missing (a goal with nothing open must read as 0)"*
FAILS. The built code DECIDES the opposite for a quiet node. `open_rows_line` returns `None` when
`zero=False` (`scripts/goal-tree.py:2764-2772`, *"a node on the QUIET line with 0 gets no line"*). Quiet
nodes are those with no thread (`:2846`, called with `zero=False` at `:2851`). A fixture whose 0-row node has
no thread therefore reds the gate against correct code. A fixture that gives it a thread exercises only the
section path.

Second, the zero line's wording differs: `"0 open backlog rows on /features"` (`:2770`). The spec
specifies the borrowed text as *"M open on /features"* (`:2777`). A reader keyed to that text finds no number
on the zero line.
**Fix.** Scope the condition to a goal SECTION (a node with at least one thread). State that a quiet node with 0
draws no line, by decision (backlog #768). Name both renderings of the borrowed number: `· M open on
/features`, and `0 open backlog rows on /features`.
**CHANGES OWNER ANSWER Q3: no.**

### F4 — Medium — fix_induced (page-questions) — §1 row 9, §2 *Legacy pages are still readable*
**Evidence.** The fold has the review read "every legacy page a live page links to (an `href` … naming a
`LEGACY_UNTYPED` file)". Two problems follow.
- `LEGACY_UNTYPED` lists `*.fragment.html` names, and an href names the composed `.html`, never the
  fragment. A literal match never fires.
- **44 of the 84 tracked composed pages in `docs/explainers/` have no fragment** (counted at HEAD; for
  example `2026-08-30-brief-phase6-architecture-review.html`, `2026-09-05-brief-pr225-reviews.html`,
  `frag-plan-mode-question.html`). These are mostly pages from before backlog #88. They are legacy
  hand-written pages that are readable and linkable, but they are in no list. §1 row 9 defines the legacy
  pages as "the fragments `LEGACY_UNTYPED` lists", so these are outside both the review rule and the gate.

Related: the gate inspects fragments only. A new hand-written page committed as a `.html` without its
fragment escapes the type check entirely. The spec also does not say whether "a fragment in
`docs/explainers/`" means HEAD's tree or the working tree. `check-ask-store` reads HEAD on purpose
(`scripts/check-ask-store.py:604-608`).
**Fix.** Define the legacy population as every tracked dated `.html` in `docs/explainers/` at the gate's PR,
fragment or not. Key `LEGACY_UNTYPED` by page stem, or match an href by stem. State that the gate reads HEAD's
tree through git. Add the condition: a tracked composed page that is not legacy and has no fragment, which
the gate refuses.
**CHANGES OWNER ANSWER Q4: no.**

### F5 — Medium — §6.1 *Transitions*, the same-commit answer rule (from the round-1 fold, not induced by round 2)
**Evidence.** The rule *"an answer to an ask that references a row is written to that row … in the same
commit"* names no producer and no detector. The `needs-you` skill's answer path appends to the ask file only
(`.agents/skills/needs-you/SKILL.md:48-66`). The page's in-page answer goes through `ask_answerer`, and the
spec does not say it writes the row. The matching FAILS IF line, *"an ask whose answer is recorded leaves
its row in waiting until picked"*, has no named mechanism to observe it.
**Fix.** Name the writer: the `needs-you` skill's *Recording an answer* step, and the in-page answer path if
it records ask answers. Either gate it (in the ask-store gate's F1 diff, an ask that gains an answer and
carries `decision|action: backlog #N` requires that row's Status to change in the same diff) or state it as a
BOUND with its lagging observation.
**CHANGES OWNER ANSWER Q2: no.**

### F6 — Low — fix_induced (gate-q3) — §6 Q3's stated rationale versus §5's bound
**Evidence.** The owner chose Q3-A on the recommendation *"'same function, drawn as a link' is checkable, so it
can join §5's gate"*. After the R2-3 fold, the *same function* half is explicitly NOT checked (§5 BOUND). The
answer stands, but its premise is now half true. The owner was not told.
**Fix.** Add one line under §6's answers saying the *same function* clause is read in review, not gated (§5),
so the owner can see the premise changed.
**CHANGES OWNER ANSWER Q3: no (informs the owner; does not reopen).**

### F7 — Low — fix_induced (gate-coverage) — §5 ratchet, *No gate script at the merge base*
**Evidence.** "No gate script at the merge base … says so", and the ratchet is skipped. A PR that renames or
moves the gate script can add names to `LEGACY_UNTYPED` with only an output line. That is a fail-open, by the
house rule *"cannot run" is a failure*.
**Fix.** Skip only when no file under `scripts/` at the merge base defines `LEGACY_UNTYPED` (read through
`git grep` at the base). Otherwise compare against that definition, wherever it lives.
**CHANGES OWNER ANSWER Q4: no.**

### F8 — Low — FAILS IF lines with no detector
- §6.1 *"a page other than `/goal-tree` shows the NEEDS YOU count"*: §5 makes only the NEEDS YOU **section**
  observable. A bare count is one of the *Must NOT show* cells that §5 calls a BOUND. Make the line point to
  the section check, or to the bound.
- §6.2 Q4-A *"a fragment added … after the plan's merge carries `-brief-`"*: no §5 condition implements it.
  Add it to the gate's list (a fragment not in `LEGACY_UNTYPED` whose name contains `-brief-`), or state it as
  a review item.
- §5 names the runner as `scripts/regen-pages.py` and says the gate reads it "as `register_pages` reads the
  runner". `register_pages` resolves the runner through `scripts/explainer-pages.json`
  (`scripts/explainer-serve.py:413-448`). Say which one the gate does. It matters once a project ships its own
  runner.

**CHANGES OWNER ANSWER: no.**

## Facts verified as true
§1 table: `REGENERABLE` holds 4 keys (`scripts/regen-pages.py:141-147`); `RETIRED_FILES` (`explainer-serve.py:492`);
`PAGE_SKILLS = ["explain-topic"]`. Backlog #474 cites PR #644. Backlog #478 cites PR #627 (e14c4174, 2026-11-23).
Backlog #768 is closed via PR #683 (2e9a4988). Backlogs #389, #392, #471, #473, #475, #476 and #479 are in the
states the spec gives. The fragment counts (42 / 24 / 18 / 21 / 10) are the same at 09b913d6, bda42b5c, HEAD
and origin/master. `PAGE_SOURCES["goals"]` is `docs/roadmap-to-launch.md` (`regen-pages.py:161`).
`DIR_SOURCES = {"docs/asks"}`. The NEEDS and agenda section classes are unique to `goal-tree.py`.
`key_link("node", …, view="features")` gives `/features#<node_id>`. The CI `--base` pattern is PR-only, with
fetch-depth 0 (`ci.yml:1180-1187`, `:85`).

## rc table
| Command | rc |
|---|---|
| `git rev-parse HEAD` / status / log | 0 |
| `sed -n` over the spec, in two ranges | 0 |
| grep over the `brief-compose` callers, `goal-tree`, `gen-features-page`, `regen-pages`, `explainer-serve`, `check-ask-store`, `check-goal-status`, `ci.yml`, backlog rows | 0 |
| first fragment-count attempt (bash 3.2 refused the loop) | 126, not run; redone as a script |
| `python3 scratchpad/cnt.py` (fragment counts at 4 commits, pages without a fragment) | 0 |
| `python3 scripts/record-review-verdict.py --help` | 0 |

## NOT RUN
No generator, server, browser or self-test. No Docker and no GitHub/network calls. The claim that hook stdout
reaches nobody is taken from backlog #493's recorded measurement, not re-measured here. Whether
`compose_page` keeps a `<meta>` in a fragment's body was not traced. `.claude/plans/` was not read.

VERDICT: NOT CONVERGED
