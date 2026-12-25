# Architecture review (Phase 6, on thrashing) — the explain wave 3 spec

**Date:** 2026-12-24. **Convened by:** the round 3 ruling
(`docs/reviews/coordinator/spec-explain-wave-3-r3-coordinator.md`): rounds 2 and 3 both carry findings caused by the
previous fold, in `cuts` and in `done-items`. **Subject:** one document,
`docs/superpowers/specs/2026-12-24-explain-plugin-wave-3-design.md` at head `82b44c32c`. Nothing but this file was
written. No ADR is reopened; ADR-0015 is used as precedent (§2.4).

The one test (`docs/review-method.md` → *The stop condition*): **can a redesign remove it?**

## 1. Verdict: REDESIGN

REDESIGN the **form of the document**. What wave 3 delivers, its five cuts, its hours and every recorded owner
decision stay as they are.

| Question | Answer |
|---|---|
| Why does each fold write new untrue sentences about the code? | The spec states, in prose, how existing functions behave, and those sentences are written by **reading** the code. The reviewer then **runs** it. Every fold answers a finding with more sentences of the same kind. |
| Is the candidate cause right? | For `cuts`, yes: 9 of the 13 findings. For `done-items`, no: 4 of the 13 are checks that were written and never run. One cause covers both: **read, not run**. |
| What form stops it? | Present behaviour appears in one table of facts, each row a command with its output. A cut says only what a person observes afterwards. Detail a plan needs is left to the plan, by pointer. Each owner question is an outcome table with no empty cell. |
| Does Q3's recommendation A survive CL-2? | No. Recommend the third form, stated as one sentence: **a build never replaces a page that has the Ask tray with one that does not.** (§4) |
| What happens next | The redesigned spec is new material: its next round is a design review at round 1, both halves, under the id `spec-explain-wave-3-redesign-r1-*` (`review-method.md` → *A redesign restarts the count*). |

**The falsifier for this verdict.** The redesign has failed if its first review round finds either (a) a sentence
outside the facts table that says how the code behaves today and is untrue, or (b) a facts row whose command does not
give the pasted output. One of those, in the new `cuts` or `done-items`, escalates to SPLIT: the goal, the done items
and the owner questions go to the owner as the spec, and the cuts become the plan's first section.

## 2. Reasons

### 2.1 Where the 13 findings sit

| Section of the spec | How its sentences were made | Findings in rounds 2 and 3 |
|---|---|---|
| §4 What measuring found, §9 | run in a scratch world | **0** |
| §5 The cuts | read (§9 says so: "Read, not run") | 8, and part of CL-2 and CL-4 |
| §2 Done items | written as prose; §9 lists item 9 and item 10's comparison as not run | 4, and part of CL-4 |
| §8 Questions, §7 Risks | carried from §5 | CL-2 |

Both reviews reproduced §4 ("Held" in round 2, "Checked and found sound" in round 3). Nothing that was run has been
found false. Everything found false was read or was a check nobody ran.

### 2.2 The folds are not converging

| Version | Lines | Findings in the next round |
|---|---|---|
| first draft, `37213922f` | 301 | 22 |
| round 1 folded, `ef570299a` (+380 −195) | 486 | 6 |
| round 2 folded, `82b44c32c` (+167 −96) | 557 | 7 |

Counted with `git show <sha>:<spec> | wc -l` and `git diff --stat`. Three points only, so this is a direction and
not a rate: the second fold added less than half the text of the first and drew more findings. The document has
nearly doubled, and the growth is the kind of sentence the findings land in.

### 2.3 The next fold would do it again — measured on round 3's own fix text

Round 3 CL-3 proposes: "one retry, made only when the composer says no page has a tray to lift; every other failure,
or a missing seed page, goes straight to the tray-less ending". `scripts/gen-backlog-page.py`, `main`, has four
branches there, not three:

```python
seed_names = _seed_names() if composed.returncode != 0 else None
if isinstance(seed_names, str):
    seed_note = f"   (no first-page retry: {seed_names})"
elif seed_names is not None and seed_names[0] in composed.stderr + composed.stdout:
    seed = REPO / seed_names[1]
    if seed.is_file():
        composed = _compose(frag_path, out, "--source", str(seed))
```

The proposed sentence leaves out the first branch (a composer that will not load, which `_seed_names` returns as a
one-line reason) and the tree with no composer at all (`None`). Folding it as ruled puts a fourth account of the
retry into the spec, already incomplete. This is the mechanism in one example: the correction is one more restatement.

### 2.4 Mechanism or branch coverage?

`review-method.md` warns that findings about branches the design "governs but does not own" survive any redesign,
because a redesign "can only fail to mention them". That holds for a document that is the last word. A spec is not:
the plan follows, and a plan's sentences about `key_link`'s callers are tested when the task is built and item 5 goes
green or stays red. So for a spec there is a third outcome besides *state it* and *fail to mention it*: **leave it to
the document whose errors are caught by building**. Eight of the 13 findings dissolve that way (§3).

ADR-0015 decided the same thing for pages: two prose copies of one canon drift, so the copy cites the canon's symbols
and does not reprint them. Here the canon is the code and the spec's §5 is the second copy.

### 2.5 The candidate cause, tested

The candidate: the spec restates present behaviour at plan depth, so each correction is one more unverified
restatement. Tried against each finding (§3):

- It **holds** for CX-1, CX-2, CX-5, CX-6, CL-2, CL-3, CL-6, CL-7 and the first half of CL-4.
- It **does not hold** for CX-3, CX-4, CL-1 and CL-5. These are done items. A done item is the spec's own content and
  no form removes it. Their cause is different in kind and the same in root: CL-1 (item 9 forbids a word item 5
  requires) is found in one minute by running item 9's search on a page built today, and §9 lists that test as not
  run. CX-3 has a second cause, a duplicate: each item states its observations and then restates them as a `FAILS IF`
  list, and round 2 found the two copies disagreeing.

So the form the brief proposes is right and is not enough alone. It needs one more rule: a done item's check is run
against today's tree before the spec is reviewed, or the item says NOT RUN in its own text.

### 2.6 KEEP, compared

Folding round 3 as ruled costs one fold and one more round. It would add: the retry's branches (already incomplete,
§2.3), the top-folder condition on behaviour 5, a manifest in cut L's readers, a longer item 10, a longer Q3. All of
it is read-derived prose in the two components that have thrashed twice. The ladder in `review-method.md` (*Redesign
or accretion*) says the same without judgment: ACCRETE was the bet in round 2, the observation that says it failed is
"the unit carried findings in the round after the patch", and a route is never retried on the same unit.

## 3. The 13 findings under the new form

**Removed**: the sentence is not in the document. **Plan**: it is the plan's to state, and building tests it.
**Facts**: it stays, as a row with a command and its output. **Exposed**: the form does not help; the named rule does.

| # | Finding | Component | Under the new form | Why |
|---|---|---|---|---|
| r2 CX-1 | cut M confined to `key_link`; two callers lose a refused link | cuts | **Plan** | The cut says: the words stay as plain text. Item 5 already fails a build that drops them or draws `None`. Which function carries it is the plan's. |
| r2 CX-2 | cut J refuses every symlink; `served_root` follows some | cuts | **Removed** | The seven behaviours go. One observation replaces them: the features generator lands where the backlog generator lands, for a written list of settings (W4). |
| r2 CX-3 | items 3 and 8 pass on wrong results | done-items | **Exposed**, helped by W3 | The duplicate `FAILS IF` list goes, so the two copies cannot disagree. Item 8's exit-4 rule was a real gap and is the spec's own content. |
| r2 CX-4 | item 5 checks only links that start with `/` | done-items | **Exposed** | A gap in what done means. No form writes a missing check. It was first-draft text getting its first review. |
| r2 CX-5 | "the page itself warns, as the backlog page does" | cuts | **Facts** | The owner needs this for Q3, so it stays, as a run: build with a failing composer, search the page for the warning. |
| r2 CX-6 | `SERVED_ROOT_PAGES` has a reader the cut does not name | cuts | **Plan** | The cut lists shipped files by a search command's output. What each reader does with the name is the plan's. |
| r3 CL-1 | item 9 forbids `goal-tree`, item 5 requires it | done-items | **Exposed**, caught by W3 | Running item 9's search on today's page shows the six hits before any reviewer does. |
| r3 CL-2 | Q3 omits that a good page is replaced and its banner cleared | cuts | **Facts**, caught by W5 | The outcome table has a column "a page with the tray already exists". Its cell cannot be filled without the run. |
| r3 CL-3 | the retry is described as unconditional | cuts | **Removed** | The cut says the first page has the tray (item 2). When the retry fires is not stated. |
| r3 CL-4 | more than one hook sentence is false; "installed" undefined | cuts, done-items | **Facts** for the first half, **Exposed** for the second | The paragraph is pasted from a built page, so its length is seen. "Installed" needs one test in any form. |
| r3 CL-5 | "the whole provenance line" is two elements | done-items | **Facts** | Two builds of today's generator over one input are compared; the pasted difference is the list of what varies. |
| r3 CL-6 | behaviour 5 holds only from the top folder | cuts | **Removed** | Same as CX-2. A run from a subfolder is one of the written settings. |
| r3 CL-7 | cut L does not list its mutation manifest | cuts | **Plan** | Manifests are plan detail in every cut. |

Tally: 3 removed, 3 to the plan, 3 to facts, 3 exposed, 1 split between facts and exposed. Of the four with an exposed
part, two (CL-1, CX-3) are caught or narrowed by a rule in §5. CX-4 and the definition in CL-4 would have been findings
in any form.

## 4. Q3: recommendation A does not survive

Verified in the code, by symbol.

- `scripts/gen-features-page.py`, `main`: on a composer failure it prints and returns before anything writes the
  output file, so an existing page stays.

  ```python
  if r.returncode != 0 or not args.out.is_file():
      print(f"FAILED — brief-compose did not write {args.out}:\n{r.stdout}{r.stderr}", file=sys.stderr)
      return 1
  ```
- `scripts/gen-backlog-page.py`, `main`, the `if composed.returncode != 0:` branch: `out.write_text(fragment)`, the
  `⚠  WITHOUT the Ask tray` lines, then `return 0`. The existing page is overwritten.
- `scripts/regen-pages.py`, `mark_pages`: `if r["rc"] == 0: mark.unlink(missing_ok=True)`, otherwise
  `srv.mark_failed(page, …)`. Exit 0 removes the banner; any other exit raises it.
- `scripts/brief-compose.py`, `find_source`: the tray is lifted from the newest page in the page root that has one,
  the output page excluded. So where another page with a tray exists, "nothing to lift from" cannot be the failure.

The tray-less ending was written for a fresh clone (the comment in that branch: "A fresh clone has no explainer to
lift a tray from … a page that cannot be written at all is not [worth having]"). Its reason does not apply to a page
that already has its tray. In this repository the features page always exists and is rebuilt on every edit, so under
A any composer fault removes the Ask tray from `/features`, clears the banner and reports success. A's stated benefit
is that the two generators end alike, which is the builder's convenience and nothing the owner sees.

What the owner gets, as the redesigned Q3 should show it:

| Situation | A: the backlog page's ending | A′: exit 1 always | **A″ (recommended): never take a tray away** |
|---|---|---|---|
| no page yet, the seed retry works | page with the tray, exit 0 | the same | the same |
| no page yet, the composer still fails | page without the tray, printed warning, exit 0 | no page, exit 1 | page without the tray, printed warning, exit 0 |
| a page **with** the tray exists, the composer fails | replaced by a page without the tray; exit 0; an earlier failure banner is removed | old page kept; exit 1; banner when the build ran through `regen-pages.py` | old page kept; exit 1; banner likewise |
| a page **without** the tray exists, the composer fails | replaced, still no tray, exit 0 | old page kept, exit 1 | replaced, still no tray, printed warning, exit 0 |
| this repository | changes: a failed compose here now costs the tray | unchanged | **unchanged** |

A″ is the third form from CL-2 with its fourth row filled in: without that row a new project whose composer keeps
failing would get a first page and never a newer one. Under A″ risk 4 goes away and item 10 needs no exception for
the ending. The retry is still one shared function; only the ending differs, as risk 4 already allows. The cost stays
argued; the writer re-argues cut K's 3.0 h with one more branch and its cases.

Two things the redesigned Q3 must say and the present one does not. The banner exists only where the build runs
through `regen-pages.py`; a person who runs the command by hand sees exit 1 and the message. And the backlog page in
this repository has A's behaviour today: whether it should follow A″ is not wave 3's to change and should be filed as
its own question.

## 5. Instructions for the writer

Rewrite the document; do not patch it. Use the reviews of rounds 1 to 3 as the source of verified detail.

### 5.1 Sections

| Present section | Disposition |
|---|---|
| Header, Status, "what the figures rest on" | stays |
| In plain words, with the J–N table | stays; the "Today" column cites a facts row in each cell |
| §1 Why a spec | stays |
| §2 Goal and done | stays, reshaped by W3 |
| §3 Scope and hours | stays; the sentence about "two places that lose or break a refused link" goes (plan detail) |
| §4 What measuring found, and §9 | **merged into one section, Facts** (W2). §4's prose paragraphs go |
| §5 The cuts | **rewritten** to W4. The seven behaviours of cut J, the retry account in cut K, the four-row caller table in cut M and every "Readers" paragraph go |
| "One concern, one mechanism" | stays (required by `process-checklists.md` → *Spec contents*); each "what already does this" cell is a file and symbol plus a facts row |
| §6 Staging | stays |
| §7 Risks | stays; risk 4 follows the Q3 answer |
| §8 Questions | stays; Q1 to Q6 and their recorded reasoning kept, each reshaped by W5 |
| new: Carried to the plan | a list of pointers, W6 |

### 5.2 The rules

**W1 — one place for the present.** Outside Facts, a sentence that says how the code behaves today ends with a
facts reference, `[F7]`. A sentence that cannot get one is deleted or moved to W6.

**W2 — the facts table.** One table, columns: id, what is true today, the exact command, the output pasted with its
exit code. The section's first line names the commit and the scratch world. One command per row; "the same scripts,
adding or removing one file at a time" is not a row. A fact known only by reading is marked READ and may not be cited
by a done item, an owner question or a risk. Page text is pasted, never counted or paraphrased ("two sentences").

**W3 — done items.**
- Each item is a list of lettered observations. `FAILS IF` is said once for the section: an item fails if any
  lettered observation is false. No item restates its observations as a second list.
- Each item names one wrong build it catches (a generator that built nothing; one that dropped the words).
- Each item's present state is a facts row: the check was run on today's tree and the red output is pasted. Where the
  check cannot be run yet, the item says NOT RUN and why, in the item, and "In plain words" counts them for the owner.
- All observations about the text of one page (items 5, 9, 10) are run on the same built page.

**W4 — a cut says five things and no others.**
1. What a person in a new project observes afterwards, in two to four lines.
2. Which done items are red before it.
3. The shipped files it touches, as file names from a search command that is a facts row. No account of what each
   file does with the name.
4. Its hours.
5. Its bounds: what is not claimed, as something a person could observe (`--out` can still give a dead link).

A cut does **not** say: how an existing function behaves; which function, caller, suite case or mutation manifest
carries the change; that a function is "used as it stands" together with a description of it. Where a cut adopts
existing behaviour, the done item compares against the running thing. Cut J's item: for each written setting of the
variable and the working folder, the features generator's `--print-out`, exit code and created folders equal the
backlog generator's, with the file name exchanged. The settings are listed (unset; blank; the project's own folder,
present; the same, missing, from the top folder; the same from a subfolder; a file; a missing folder elsewhere; the
project's `docs` a symlink; a symlink elsewhere). Expected values are not written out.

**W5 — an owner question is an outcome table.** Rows are the situations a person can be in, columns the options, as
in §4 above. Every cell says what is on disk, the exit code and what the reader of the page sees. A cell about today
cites a facts row. No cell is empty, and no option is described by naming another ("as the backlog page ends").
Recommendation, cost and structural-or-transitional follow the table.

**W6 — carried to the plan.** A list of pointers to review findings, by round and id, with five words each and no
restatement: r2 CX-1 (callers of the link function), r2 CX-6 (readers of the server's list), r3 CL-3 (when the retry
fires; the generator must load the composer), r3 CL-4 (the wave-1 check that runs the suite without the hook file),
r3 CL-7 (cut L's manifest), and the reader lists of rounds 1 to 3. The spec's reviewers do not review this list's
targets; the plan must confirm each by building.

### 5.3 The mechanical check

Run both before asking for review; each must print nothing. `SPEC` is the file, Facts and W6 excluded by line range.

1. Present-tense markers without a facts reference:
   `grep -nEi '\btoday\b|\balready\b|as it stands|currently|at present|present state|\bstill\b|as the backlog (page|generator)' | grep -v '\[F[0-9]+\]'`
   The present text has 41 such lines outside §4 and §9. A line quoting an owner decision is rewritten so the marker
   is not in it.
2. Code symbols outside Facts:
   ``grep -nE '`[A-Za-z]*_[A-Za-z_]*`|`:[0-9]+`' | grep -v 'EXPLAINER_SERVE_ROOT'``
   The present §5 has 26 hits over 14 names (`key_link`, `served_root`, `generated_page`, …). File names, commands a
   person runs and component names pass, since they hold a `.`, `/` or `-`.

These are proxies: they catch the sentence shape that carried 9 of 13 findings, and they cannot tell whether a facts
row is true. The reviewer's run of the table does that.

### 5.4 Round 3's seven findings under this form

| Finding | Disposition |
|---|---|
| CL-1 | Fix in item 9: the slug search excludes the page's own link words by name, and its present state is a facts row (the search run on today's page; round 3 found `goal-tree` six times and no other slug). |
| CL-2 | Q3 becomes the outcome table of §4, each "today" cell a facts row. Recommendation A″. Cut K and risk 4 follow the answer. |
| CL-3 | The retry sentences and "both generators already load" are deleted. Pointer in W6. |
| CL-4 | A facts row pastes `<p class="built">` from a built page. Item 9's observation: in the world that paragraph gives the build time and the rebuild command and says nothing of a hook or of which section can lag. "Installed" gets one test, stated in the item: the project's `.claude/settings.json` names the hook script and that file exists. Pointer in W6 for the wave-1 check. |
| CL-5 | A facts row: two builds of today's generator over one fixed input, the difference pasted. Item 10 sets aside the values that row shows (the bar's date, commit and dirty mark; the `Built` time; the PR count) and says the rest of that paragraph is compared. |
| CL-6 | Dissolved by W4's cut J item; "from a subfolder" is one of its settings. |
| CL-7 | Pointer in W6. |

## 6. Not checked

- Nothing was run for this review. The three code facts of §4 were read at the symbols quoted; the behaviour with an
  existing page rests on round 3's run (CL-2), which agrees with the reading.
- Whether a features page that exists can still meet "no page has a tray" (it is excluded as a source by
  `find_source`'s `exclude`, so a root holding only that page would). Not traced through the features generator.
- How the wave-1 server's Refresh reaches `mark_failed` for a build that exits 1; only `mark_pages` was read.
- The two grep lines of §5.3 were run on the present text for their counts (41 and 26). They were not tried on a
  rewritten spec, so their false-positive rate there is unknown.
- The hours. A″'s extra branch is not priced.
- `CONTEXT.md` was not read in full; ADRs were searched by title only, and 0015 read.
- `scripts/check-review-decision.py` was not run; the thrashing call rests on the three rulings' `fix_induced` fields.
- Round 1's 22 findings were not classified by section, so "nothing in §4 was found false" is a claim about rounds 2
  and 3 only.
