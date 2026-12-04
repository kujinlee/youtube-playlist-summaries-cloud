# Architecture review — the comprehensibility-suite spec, §3, §5 and §6 (backlog #384)

- **Date:** 2026-12-04
- **Convened on:** THRASHING. Round 2 (Codex, 8 findings) and round 3 (Claude, 8 findings) of the `comp-suite-spec`
  review each carried findings caused by the previous round's fold, in the same components: `gate-composer`,
  `gate-q3`, `gate-coverage`, `page-questions`, `freshness` (`docs/reviews/coordinator/comp-suite-spec-r2-coordinator.md`,
  `…-r3-coordinator.md`).
- **Subject:** `docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md` at `da69c7bb`.
- **Reviewer:** Claude, one agent, no second half.
- **Fixed inputs:** the owner's answers Q1–Q5 (each A), the open ask `docs/asks/2026-12-04-needs-you-node-name.md`,
  and the ADRs. None is changed or re-argued here.
- **Legend:** **[M]** = a command run in this review at `da69c7bb`. **[R]** = read from the named symbol. **[I]** =
  inferred, not run.
- **Changed by this review:** this file only. The spec is not edited.
- **NOT RUN:** no generator, server, self-test, Docker, GitHub or network call. `.claude/plans/` was not read. That hook
  stdout reaches nobody is backlog #493's recorded measurement (2026-09-11), not re-measured.

---

## 1. Verdict

**Yes, a redesign removes the class. It is a cut, not a new mechanism: the spec stops designing the gate, and says who
does.** The spec's own opening says it "designs nothing new beyond those five" answers, and its *Out of scope* says
"building any open row". Sections 5 and 6.1 do the opposite: they design backlog #479's gate script and backlog #473's
build, in prose, against code nobody ran.

| Question | Answer |
|---|---|
| Is it one class? | Yes (§2), with three shapes |
| Does direction (a), shrink to what exists and state bounds, remove it? | No. Round 2's fold WAS direction (a), and it produced F1, F3, F4 and F7 (§3) |
| Does direction (b), properties in the spec and mechanisms in the plan, remove it? | It removes 5 of 8 round-3 findings and would have prevented 4 of 8 round-2 findings. It does not touch a false statement about today (F1) or a wrong population (F4) |
| Does direction (c), splitting the spec, remove it? | No finding is removed by a split. The split already exists: backlog #479, #473 and #493 are the rows that own the mechanisms |
| Recommended | (b), plus one rule for every statement about today's code (§4). All eight round-3 findings close; five carry notes to the owning row's plan |
| Does anything change an owner answer? | No. One item touches an answer's stated REASON (Q3, finding F6) and the owner should be told (§6) |
| Anything hard to reverse? | No. The edits delete text from a document |

## 2. The class

**Every sentence in the spec that describes code is a prediction about what that code does, and Phase 1 has no way to
run it.** The spec says so itself: "Nothing here is built", and §7's last row, "The served pages: NOT LOOKED AT". So the
only detector for a wrong prediction is the next review round reading the code more closely than the fold did. Each
fold answered a finding by adding more such sentences. The measurement **[M]** (`git show <commit>:<spec> | awk`, lines
per section):

| Commit | Whole spec | §5 (the gate) | §6 (answers, §6.1, §6.2) |
|---|---|---|---|
| `93635c76` — what the owner approved, 2026-12-03 20:44 | 180 | 19 | 25 |
| `244caf71` — round 1 folded | 345 | 62 | 98 |
| `feeef9c1` — round 2 folded | 460 | 127 | 121 |

Section 5 is 6.7 times the size the owner approved. Everything added is mechanism: a composer flag with two modes, two
literal dicts and an `ast` reader, a merge-base ratchet, a two-fixture count check, a list of negative cases. None of
it was put to the owner, and none of it was executed.

The three shapes, with every round-2 and round-3 finding placed in one:

| Shape | What it is | Round 2 | Round 3 |
|---|---|---|---|
| **S1 — a designed mechanism meets code the fold did not enumerate** | the spec fixes a flag, a mode, a fixture or a reader; the built code has a caller, a branch or a file the fold missed | R2-1, R2-2, R2-3, R2-4 | F2, F3, F7, F8 (third item) |
| **S2 — a FAILS IF or guarantee with nothing that observes it** | the sentence promises more than any named thing can see | R2-5, R2-7, R2-8 | F1, F5, F6, F8 (first two items) |
| **S3 — a population defined by the tool at hand, not by the rule** | "legacy pages" became "the fragments a list holds" | R2-6 | F4 |

Verified here, per the brief:

- **F1's claim holds.** Backlog #493 is open (`docs/backlog.md`, row 493 **[R]**): "hook stdout on exit 0 is the channel
  measured on 2026-09-11 … to reach nobody". `.claude/hooks/regen-pages.sh` ends `… || echo "⚠ … may be STALE"` then
  `exit 0` **[R]**, and its header says "this hook's exit code carries NO information". So §3's "said so, once, in a
  channel the session reads" contradicts an open row of this repository.
- **F4's count holds, and the population is wider than F4 said.** **[M]** (`git ls-tree --name-only HEAD
  docs/explainers/`, counted by a script): 130 tracked entries; 42 fragments; 84 composed pages; **44 composed pages
  have no fragment**. Of the 44, 41 are dated, and 3 are not (`dashboard-archive`, `work-lines-archive`,
  `frag-plan-mode-question`). Not in F4: **2 fragments have no composed page** (`2026-10-15-brief-status-alignment`,
  `2026-10-28-topic-suite-roles-review`), and the dated fragment-less pages include a third name form,
  `<date>-explanation-…`, which §1's count by `-brief-` and `-topic-` does not see.
- **F2 holds.** `--reship-seed` is a mode of `brief-compose.py`'s `main` that writes a page with no `--content`
  **[R]**; the suite's `rootcase` and `first` cases call `main` with no `--out` and assert `*-brief-<slug>.html` **[R]**.
- **F3 holds.** `goal-tree.open_rows_line` returns `None` for an empty list when `zero=False`, and its docstring
  marks that DECIDED; the quiet line calls it with `zero=False` **[R]**.
- **F5 holds.** The `needs-you` skill's *Recording an answer* appends to the ask file only **[R]**.
- **F8's third item holds.** `explainer-serve.register_pages` finds the runner through `scripts/explainer-pages.json`,
  not by a fixed path **[R]**.

## 3. Each direction, tested against every finding

"Removes" means the finding cannot be written against the spec after the change. "Prevents" means the round-1 fold
could not have produced it.

### Round 3 (open)

| Finding | Shape | (a) shrink to existing scripts, state bounds | (b) property in the spec, mechanism in the plan | (c) split |
|---|---|---|---|---|
| F1 freshness: stale page "said so in a channel the session reads" | S2 | **Caused by (a).** The sentence IS a bound about the existing hook, written in round 2's fold, and it is false | No. It is a statement about today, not a mechanism | No |
| F2 composer: `--reship-seed`, two suite cases, a second meta | S1 | No. Q4-A needs new composer behaviour, so nothing existing enforces it | **Yes.** The modes, the flag and the caller list leave the spec | No |
| F3 owned count: the zero-row condition contradicts `open_rows_line` | S1 | **Caused by (a).** Round 2's fold replaced the `ast` idea with a fixture check and wrote the zero case wrong | **Yes.** The fixtures leave the spec; the property says nothing about a node that draws no line | No |
| F4 legacy population: 44 pages in no list, href never matches a fragment name | S3 | **Caused by (a).** "Use the review, and the list we have" picked the fragment list as the population | Partly. The list's key leaves the spec; WHICH pages are legacy is scope and stays | No |
| F5 same-commit answer rule has no writer and no detector | S2 | Yes, as a bound with its lagging observation | Yes, if the spec names the row that owns the writer | No |
| F6 Q3's reason ("checkable") is half true after round 2 | S2 | No | No. Only telling the owner closes it | No |
| F7 ratchet skips when the gate script moved | S1 | **Caused by (a).** The ratchet was modelled on an existing script and its edge case copied badly | **Yes.** The ratchet leaves the spec | No |
| F8 three lines with no detector or the wrong reader | S2, S1 | Partly (first item, as a bound) | Yes for the second and third; the first is a pointer edit | No |

### Round 2 (folded) — would the direction have prevented it?

| Finding | Shape | (a) | (b) | (c) |
|---|---|---|---|---|
| R2-1 `--type` required on every composer call | S1 | No | **Yes** | No |
| R2-2 Q2's reference ignores `(row, kind)` | S1 | Yes: "a reference is what `consolidate` merges" is one cited symbol | No. What "references" means is the owner's answer made exact, so it belongs in the spec | No |
| R2-3 the `ast` check cannot prove "same function" | S1 | Partly: it ends as a bound | **Yes** | No |
| R2-4 `LEGACY_UNTYPED` "only shrinks" with nothing to compare | S1 | No | **Yes** | No |
| R2-5 coverage and negative cases underspecified | S2 | Partly | **Yes**: negative cases are the plan's | No |
| R2-6 legacy pages escape the reader-level test | S3 | No | No | No |
| R2-7 freshness stated as a guarantee | S2 | Yes in intent; in practice its fold produced F1 | No | No |
| R2-8 Q1's note has no test | S2 | No | No. A two-line FAILS IF edit, closed in round 3 | No |

### What the tables refute

- **(a) alone is refuted by the record.** The spec's Status line describes round 2's fold as using "the smallest
  mechanism the repository already has" and stating "a BOUND where a check would need a new one". That is direction (a),
  already tried. Four of round 3's six fix-induced findings came out of it. A bound about existing code is still an
  unrun prediction about code.
- **(c) is refuted as a remedy.** Findings follow sentences, and a split moves sentences without removing any. It is
  also already true of the repository: backlog #479 owns the gate, backlog #473 owns the two NEEDS YOU groups, backlog
  #493 owns the hook's channel. The defect is that the spec designs inside rows it declares out of scope.
- **(b) is not a relocation of the same problem, and here is the difference.** A plan's mechanism is checked by
  running it: R2-1 (three generators lose their Ask tray), F2 (two suite cases assert `-brief-`) and F3 (a quiet node
  draws no line) are each one red self-test on the first task. In the spec, each cost a review round. **[I]** — this is
  the expected detector, not a measured one.
- **(b) alone leaves F1, F4 and F6.** They are not mechanisms. F1 is a false fact, F4 a scope definition, F6 a message
  owed to the owner. The recommendation adds one rule for the first two and one line for the third.

## 4. Recommendation

**Three forms, and no fourth.** After the edit, every requirement sentence in §3, §5 and §6 is one of:

1. **DECIDED** — a property the owner's answer requires, with a FAILS IF written as what a reader or a run would
   observe, and the backlog row whose plan picks the mechanism. No flag, literal, file, fixture or reader is named.
2. **BUILT TODAY** — a statement about existing code, citing a symbol, with a row in §7 marked READ or COUNTED. If the
   statement cannot get such a row, it is deleted.
3. **BOUND** — what nothing observes today, with its lagging observation and the open row that would close it, or the
   words "no row; accepted".

A sentence of the shape "the gate script will hold a literal X and read it with Y" is none of the three and is removed.

### The edits, section by section

**Status line.** Record this review, and say that round 4 reads the spec against the three forms.

**§1.** Row 9 and the count paragraph: define the legacy pages by rule, "every page tracked under `docs/explainers/`
when backlog #479's gate lands that declares no type", and replace the fragment-only count with the full one from §2
above (84 composed pages, 42 with a fragment, 44 without, 2 fragments with no page, the `-explanation-` name form),
with its command. *(Closes F4's population half.)*

**§2, "Legacy pages are still readable".** Keep both rules. Key the review rule on a linked legacy PAGE, not on a
`LEGACY_UNTYPED` file name. *(Closes F4's href half.)*

**§3, the freshness row and its two paragraphs.** Replace the FAILS IF and its exemption with a BOUND: a page the hook
did not rebuild is named only on the hook's stdout, which reaches nobody (backlog #493, open), so a failed rebuild
leaves a stale page silently today; the lagging observation is a served page older than the merge with no `/_stale`
banner. Delete "in a channel the session reads". Keep the `/_stale` BOUND as written. *(Closes F1.)*

**§5.** Cut to roughly its approved size. Keep:
- the six page types, and that §2's question column is the canon for their sentences;
- **DECIDED, owned by backlog #479's plan**, each with its reader-level FAILS IF: no two page types declare one
  question; every page type has a declaration; a new hand-written page cannot enter `docs/explainers/` with no declared
  type; the NEEDS YOU section and the agenda appear on `/goal-tree` only; wherever `/goal-tree` draws the number
  `/features` owns, it equals that page's number for the node and is a link to that page;
- **DECIDED, owned by the plan for Q4-A:** a new hand-written page is given its type when composed, and nothing else
  the composer does today changes (its own suite and each generator's composed page are the observation);
- **BOUND:** "computed by the owner page's own function" is read in review, not gated; the *Must NOT show* cells with no
  marking element; a legacy page carries no banner;
- the whole-row FAILS IF for backlog #384, verbatim.

Remove: `PAGE_QUESTIONS` and `PAGE_TYPES` as named literals and where they live; the `ast` reader and the
`register_pages` comparison; the `<meta>` tag; `--type` and the two `--out` modes; the caller list and its `grep`;
`LEGACY_UNTYPED` and the merge-base ratchet; `OWNED_COUNTS`, the fixtures and the zero-row condition; the list of
negative cases. *(Closes F2, F3, F7 and F8's third item; closes R2-1, R2-3, R2-4 and R2-5's residue.)*

**§6, under the answers table.** One line: after review, the *same function* half of Q3-A is read in review and not
gated; the *drawn as a link, same value* half is. *(Closes F6. See §6 below.)*

**§6.1.** Keep the sources, the reference definition and the groups: they are the owner's answer made exact, and round
3 found them matching `consolidate`. Add one line that `goal-tree.consolidate` is the canon and this text a reading of
it at the cited commit. Change two things:
- *Transitions*, the same-commit answer rule: mark it **BOUND today** (no writer does it: the `needs-you` skill appends
  to the ask only), owned by backlog #473's build, with the lagging observation "an answered ask whose row still shows
  in *waiting until picked*". *(Closes F5.)*
- the last FAILS IF line, "a page other than `/goal-tree` shows the NEEDS YOU count": point it at §5's section
  property, and say a bare count is a *Must NOT show* bound. *(Closes F8's first item.)*

**§6.2, Q4-A.** State the property only: a new walkthrough's default name contains `-walkthrough-`, and no page added
after the gate lands carries `-brief-`. Drop the flag and the mode. *(Closes F8's second item.)*

**§7.** Delete the rows whose claims left the spec (the composer's callers, the ratchet pattern). Add the legacy count.
Correct "the rebuild hook … names pages not rebuilt" to add where it names them.

### Round-3 findings: closed, or filed

| Finding | After the edit | Carried forward as |
|---|---|---|
| F1 | **Closed** by the §3 edit | nothing new; backlog #493 already owns it |
| F2 | **Closed** by removal | a plan note for Q4-A: `--reship-seed` writes a page with no content; the `rootcase` and `first` suite cases assert `-brief-`; a recompose must never leave two type declarations |
| F3 | **Closed** by removal | a plan note for backlog #479: a quiet node with 0 draws no line by decision (backlog #768); the zero line's text differs from the non-zero one |
| F4 | **Closed** by the §1 and §2 edits | **backlog candidate:** the 44 fragment-less pages and 2 page-less fragments have no owner or inventory. **Backlog candidate:** a "historical" banner on legacy pages (the spec already calls it new work) |
| F5 | **Closed** as a BOUND | filed into backlog #473's rewritten text, which §4 of the spec already schedules |
| F6 | **Closed** by one line | the owner is told (§6 below) |
| F7 | **Closed** by removal | a plan note for backlog #479: a moved or renamed gate script must not skip the comparison |
| F8 | **Closed**: two pointer edits, one removal | a plan note for backlog #479: say whether the gate finds the runner through `scripts/explainer-pages.json` |

The five plan notes are recorded here and nowhere else today. When the edit lands, each belongs in its row's text
(backlog #479, or the Q4-A work), so the plan's author meets them. This review does not edit the backlog.

## 5. What would show this recommendation is wrong

- **Round 4 finds a fix-induced finding in a DECIDED property** (a property that contradicts built behaviour or an
  owner answer). Then the class is not "mechanism in the spec" and this review named it wrongly.
- **The plan for backlog #479 thrashes on the same five components.** Then the problem is the gate's design, not its
  place, and the question becomes whether backlog #479 should be built at all against its bound (it catches identical
  declarations; the reader-level failure it exists for stays a review question either way).
- **Not evidence against it:** round 4 reporting "this FAILS IF names no detector". Under the three forms a FAILS IF in
  the spec is an observation; its detector is the owning plan's to name. The Status line should say so, or round 4 will
  re-raise shape S2 by reflex.

Under the round cap, round 4 fixes only a BLOCKER and files the rest. That fits: after the cut there is little left for
a fold to add to.

## 6. Owner answers

- **Q1, Q2, Q4, Q5: untouched.** Every removal is of text added after the approval at `93635c76`. The 19-line §5 the
  owner approved named one declaration table and four FAILS IF conditions; all four survive as DECIDED properties.
- **Q3: the answer stands; its stated reason changed.** The recommendation shown to the owner read "'same function,
  drawn as a link' is checkable, so it can join §5's gate". After round 2 only the link and the equal value are
  checkable; *same function* is a review item. This does not reopen Q3, and the built behaviour (backlog #768) is what
  the owner asked for on 2026-11-30. It is flagged because the owner chose on a reason that is now half true. One line
  in §6 of the spec tells them; whether it also warrants a note on the walkthrough page is the coordinator's call.
- **Q5's open ask** (`docs/asks/2026-12-04-needs-you-node-name.md`): not touched. No edit above depends on the node's
  name.

## 7. What was decided here that is not written down elsewhere

A spec in this repository has no rule for how much mechanism it may hold. `docs/process-checklists.md` → *Spec content
requirements* lists what a spec must contain and nothing it must leave to the plan. The three forms in §4 are proposed
for this spec only. If a second spec thrashes in the same shape, that is the evidence for making them a rule; one case
is not.
