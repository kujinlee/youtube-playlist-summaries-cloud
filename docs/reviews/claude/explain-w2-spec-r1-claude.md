Reviewed head: 725f7bd4f89fcb75b2bba170d2c812ebe2b3fca9

# Explain-plugin wave 2 design spec — adversarial review, round 1 (Claude half)

Subject: `docs/superpowers/specs/2026-12-02-explain-plugin-wave-2-design.md` (the spec) at `725f7bd4`. The only
change against `1b995b75` is the spec itself, so every code claim was checked against `1b995b75`'s tree.

Method: every code claim was reproduced in scratch copies (`git archive HEAD | tar -x` under fresh `mktemp -d`
directories). The fresh-repository world (W) held the wave-1 set's files (`.agents/skills/explain-topic/`,
`.agents/skills/shared/explainer-delivery.md`, `brief-compose.py`, `explainer-serve.py`, `ask_answerer.py`,
`page_chrome.py`, `page_markup.py`, `fixture_git.py`) plus `gen-backlog-page.py` and `check-docs.py`, with
`check-features.py`, `check-anchors.py` and this repository's `docs/features.md` added in later steps. It was
re-initialised as a git repository, with `HOME=$W/home` and `EXPLAINER_SERVE_ROOT=$W/pages`.

## What held (reproduced)

| Claim | Result |
|---|---|
| §4.1 no `docs/backlog.md` → `FileNotFoundError` rc 1 at `:4443` | TRUE (traceback frame `line 4443, in main`, rc 1) |
| §4.1 backlog present, no `docs/features.md` → traceback from `node_slugs` at `:4395` | TRUE (frame `line 4395`). Also: with no `check-features.py` at all the traceback is at `:4394` (the `exec_module`). That is the wave-2-only install under Q1-A's absence, and §4.1 does not name it |
| §4.2 closure 8 components, 5.25 h / 24.75 h, these eight | TRUE |
| §4.2 four of the eight are wave-1 (`brief-compose`, `fixture-git`, `page-chrome`, `page-markup`) | TRUE |
| §9 `check-docs` 2 components 0.75 h; hook 20 components 14.75 h | TRUE |
| §5 cut E simulated: 6 components, 4.25 h / 18.75 h | TRUE (one occurrence of `check-features.py` in the generator, at `:4392`) |
| Q1-C simulated: 5 components, 3.75 h | TRUE as a deletion, but see L2 |
| §4.3 rows 1 and 3 show this repository's `SUMMARIES` text; "GROUPS still names 38"; six `DEPENDS` lines | TRUE. Also: `ANSWERS[1]` is rendered on foreign row 1, which §4.3 does not say |
| §4.4 page written to `$HOME/explainers/backlog-table.html` with `EXPLAINER_SERVE_ROOT` set | TRUE (`$W/home/explainers/backlog-table.html`; nothing under `$W/pages`) |
| §4.5 no tray, remedy named, `id="qbox"` absent | TRUE (0 matches) |
| §4.6 generator suite 234/253 in the staged world; `check-features` crash at `:916`; `check-anchors` 27/27; `check-docs` 22/22 | TRUE (the number); the breakdown is wrong, see M3 |
| §4.7 `check-anchors` rc 1 "below the floor of 22"; `check-docs` rc 1 | TRUE |
| §4.8 G3 reads the generator's text, CANNOT RUN without it (`check-anchors.py:514-518`, `:221-227`, `:275-279`) | TRUE |
| §2 item 8 baseline: 253/253 here | TRUE (rc 0, 25 s) |
| §3 argued figures (2.0/8.0, 0.5/2.0, 0.5/3.0, 0.5/3.0, 0.5/2.0); steering wave 2 = 3 components, 3 h, 13 h | TRUE (`inventory.json`; steering page table row 2) |
| §7 / Q11 871, 579, 525, 3.06, 1.66 | TRUE (`docs/marketplace/spend-log.md:103-104`, `:128-129`) |
| Q8 `check-explain-wave1.py` 2093 lines, 133 cases | TRUE (133/133 self-test) |
| §9 "unverified" Q4: the composer accepts the seed remedy with `--content` | NOW VERIFIED, and it holds: `brief-compose.py --content <the generator's own trayless page> --slug backlog-table --out $W/pages/backlog-table.html --source .agents/skills/explain-topic/seed-page.html` → rc 0, "tray lifted from seed-page.html", 1 `id="qbox"`. The spec can drop that caveat from Q4-A's cost |

## Findings

### H1 — High — Q2-A's cost omits two more readers of the literals, and one of them goes silently empty
Spec `:265-266` (Q2-A cost names only G3) and `:372-373` (§9 lists "no script other than `check-anchors` reads
the generator's literals" as unverified). It is cheap to check, and it is false:

- `scripts/gen-goals-page.py:188-193` `parse_roots` runs `ROOTS_KEY.findall` / `DEPENDS_ROW.findall` over the
  generator's TEXT (`:28` "backlog rows <- ROOTS/DEPENDS in gen-backlog-page.py"; `:1456` its self-test reads the
  real file). When the literals leave the script, both `findall`s return empty and nothing refuses. The goals page
  loses its backlog bands without any message. This is the fail-open the owner's "cannot run is a failure" rule
  forbids, and no `w2-*` guard covers it (`w2-g3-still-reads` covers only `check-anchors`).
- `scripts/check-group-claims.py:190-197` `load_groups` imports the generator and reads `mod.GROUPS`. CI runs it
  (`.github/workflows/ci.yml:851`, `:853-854`).
- `check-anchors`' own `_depends_roots` (`:221-227`) also returns `[]` when `"\nDEPENDS"` is absent, so G3
  goes vacuous the same way. The spec's `w2-g3-still-reads` does catch that one.

Fix: name both readers in Q2-A's cost and in §4.8. Add a regression guard per reader, in the shape of
`w2-g3-still-reads` (a planted stale root/group in the data file must still reach the goals page and
`check-group-claims`). Delete the §9 "unverified" line.

### H2 — High — done item 9 / §7 FAILS IF names an observation the record cannot supply, and Q10-A may measure worse than Q10-B
Spec `:73-74`, `:211-212`, `:220-223`, `:343-346`; backlog #788's FAILS IF (`docs/backlog.md:733`) has the same
wording. "A run line's Start or End was written after that run ended" is a fact about WHEN a line of a Markdown
file was typed. Neither the spend log nor git records it: the coordinator writes the line in a working tree and
commits later. A line typed live and the same line typed an hour afterwards are byte-identical. So the clause
cannot fail on evidence. It is self-attestation, and wave 2 would grade itself `measured` on that attestation
alone (brief question 5: the design does NOT, as written, produce a cost that can be checked as `measured`).

Worse, the live End is the time the coordinator *learns* of the return, which is not when the run ended.
Background agents notify the coordinator, and it may be mid-turn, waiting on CI, or asleep until a usage-limit
wake (`a-usage-limit-stop-needs-a-wake-at-reset`). Under Q10-A every one of those delays adds minutes to the run.
The transcript's last record, Q10-B's source, does not have that error. Q10-B's stated cost ("a lost transcript
loses the row") is real but is the only cost listed. Q10-A's bias is not listed at all.

A real option is missing: **C — both, cross-checked.** Take the live `date` lines and, at the wave's end, compare
each line with its transcript's first and last records. The FAILS IF then becomes observable: a live Start later
than the transcript's first record, or a live End earlier than its last record. Minutes come from the transcript,
and the live line proves the record was kept as the work happened. Alternatively, make the clock independent of
the coordinator, for example a script that appends the line and commits it at dispatch.

### M1 — Medium — done item 1 and `w2-closure` use the wrong command's vocabulary; `w2-closure` can pass vacuously
Spec `:52-54` and `:162-163`. `--closure <sets> <map> --subset NAME` never prints `outside:` or `missing:`
(`subset_closure_main`, `scripts/check-shipping-sets.py:1449-1486`). It prints `<name>: gap: …` lines, a
`N gaps` tally and rc 1. `outside:`/`missing:` belong to `--component-closure` (`:1046-1052`). Done item 1 is
saved by its "or exits non-zero" clause. `w2-closure` has no such clause: its FAILS IF ("prints an `outside:` or
`missing:` line") cannot fire on the command done item 1 names, and its mutation would leave it green. Fix: state
the target as "rc 1 or any `gap:` line from `--closure … --subset`", or name the `--component-closure … --subset`
form explicitly. Wave 1 had two separate targets for the two modes (`check-explain-wave1.py:571-582` and `:520-524`).

### M2 — Medium — Q5's "cumulative subset" sub-question is forced by the code, not a choice
Spec `:295-297`. `subset_closure_main` refuses a subset whose files hold no `SKILL.md`
(`check-shipping-sets.py:1470-1474`, "carries no skill … it has no root"). Wave 2 adds no skill. A
wave-2-only subset (`gen-backlog-page`, `check-docs`) is therefore REFUSED (rc 1) by the gate done item 1 names.
The subset has to include `skill-explain-topic`, which in practice means cumulative. State it as a consequence
of the code with that citation, rather than a sub-question for the plan to settle. Relatedly, Q4-A's wave-1
decision text ("`~/explainers` is per project") is not wave-scoped, and §4.4 already calls the generator's path
"ignoring the per-project page root that wave 1 decided". So at least Q4-A's "carry" is a recorded decision being
re-asked, which the brief asked reviewers to flag.

### M3 — Medium — the 19 failures' breakdown is wrong, and two hook cases pass vacuously today
Spec `:27-28`, `:125-127`, `:303-306`. In W the hook-related failures are THREE, not four: the presence case
(`gen-backlog-page.py:3539-3540`), "keeps every ⚠ line" (`:3563`) and "keeps the indented detail" (`:3565`).
The other two awk cases, "drops the ordinary output lines" (`:3568-3570`) and "an indented line after ordinary
prose … is dropped" (`:3571-3572`), PASS in a tree without the hook. Both are negative assertions over the
`CANNOT RUN: …` string that `_hook_awk` returns (`:3543-3546`). Measured list of the 19: 4 `main RUN end to end`
cases (`:3470-3480`), 3 hook, 1 `layout: the card renders its body through layout_body` (`:4323`, StopIteration),
and 11 real-backlog/`DEPENDS`/`GROUPS` cases. Consequences for Q6:

- Q6-A ("they report NOT RUN") must also stop two vacuous passes. Its cost should say so.
- Q6-A reverses a recorded red control: "a tree staged without .claude is a RED CONTROL"
  (`gen-backlog-page.py:3536-3537`). Wave 1 named exactly that cost for the same alternative (wave-1 spec,
  Q1 last bullet). Q6-A lists no cost at all.
- Q6-B follows from wave-1 Q1-A1, which the spec says it relies on and "does not re-ask" (`:227-228`). Q1-A1's
  text includes "the hook's four cases ship with the hook". Q6 is that rule applied again. It looks decided, so
  it should be marked as the rule's consequence, with A and C as exceptions to it.

### M4 — Medium — Q11-B mislabels the ratio; the steering page's wave-1 price is 5.25 h, not 4.75 h
Spec `:355-356`. "The steering-page ratio (wave 1: 3.06)": 3.06 is 871 / 285, the wave-1 SPEC's §3 price of
4.75 h (`spend-log.md:128`). The steering page prices wave 1 at **5.25 h** argued (steering fragment, the waves
table row 1), which gives 871 / 315 = 2.77. Either relabel B as "the spec-priced ratio without the plan's
additions" or give it the steering page's figure. §7 item 3 ("records the steering-page figure beside it") needs
the same care. Q11 is also missing an option: **D — wave 2 alone**, the first live-timed and fully priced data
point. Under Q11-A the pool mixes a `reconstructed` wave 1, whose numerator excludes its cuts, with a
`measured` wave 2, whose numerator includes them. The pooled ratio then carries a grade that neither part has.
A's cost should say that.

### M5 — Medium — done item 4 is not observable as written
Spec `:59-60`. "Any text that is not in that backlog or in that world's own data file": every rendered row
carries generator text (size and status labels, relation phrases, headings, the epic/part-of markup), so read
literally the item fails on every page. Read loosely, it has no test. The §5 case `w2-no-foreign-content`
(planted marker, two backlogs) is a narrower and observable test. Make the done item point at that case's
observation rather than "any text".

### M6 — Medium — Q9-A's condition contradicts Q8-B's own cost
Spec `:333-335` vs `:325-326`. Q9-A makes backlog #789 a prerequisite "only under Q8-A, where wave 2 runs that
code". Q8-B is "a second file … copying the staging and acceptance code", and its stated cost is "backlog #789's
five tracebacks exist twice". Under B, #789 matters just as much: fixing it before the copy is made is the only
way to avoid fixing it twice. Either make #789 a prerequisite under both, or give the reason it is not under B.

### L1 — Low — §9's reproduction command does not run
Spec `:361-362`. `check-shipping-sets.py --component-closure docs/marketplace/components.json <component>` is a
usage error, rc 2: one of `--subset` or `--expect` is required (`check-shipping-sets.py:1013-1014`). The figures
are reproducible with `--expect x` (rc 1, the tally line is printed). Give the full command.

### L2 — Low — Q1-C's 5 components omits the library it creates
Spec `:255-256`. The simulation deleted the `check-docs.py` edge. C instead *moves* `CELL_SPLIT` to a shared
library, which becomes a new component, unpriced, inside the closure. C's real closure is therefore 6 components,
one of them with no argued figure. Also Q1-A's reason "it is the only option under which the backlog page works
without a second grammar file" (`:258`) is false: C, which is A plus a cut, has the same property.

### L3 — Low — the `SAMPLE` is not a clean template (Q3-A)
Spec `:276-277`. A backlog made from `SAMPLE` builds, but the run warns "row N declares no kind" four times and
"rows whose Bundle cell is not a run of `(tag)` groups: [1, 2]". The template Q3-A ships has to be written in the
current grammar (a `⟦kind: …⟧` marker and `(tag)` bundles), not lifted as is. The cost line should say the
template is new text.

### L4 — Low — the `inventory.json` row the spec relies on is now contradicted by §4.3
`inventory.json`, row `gen-backlog-page`, notes: "portable-core does not apply: there is no project-specific
part to leave behind". §4.3 measures five literals of project content. The spec re-prices from that row (§3)
without saying the row's reasoning is refuted. Name it, so the re-pricing after wave 2 does not inherit it.

### L5 — Low — §9's other two "unverified" items can be answered by reading
How the server resolves its root is `explainer-serve.py:149-150` (`EXPLAINER_SERVE_ROOT`, else `~/explainers`).
`brief-compose.served_root` (`:89-131`) uses the same rule. Answer it in the spec rather than leaving it open.

### L6 — Low — `w2-suites-fresh` names no mutation, and the coordinator row has no attribution rule
Spec `:173`: every other red-before target names its mutation; this one does not. Spec `:214-215`: the
coordinator works several threads at once (goal tree), so "a `date` line when the coordinator starts and stops
work on the wave" needs a rule for interleaved threads, or the third row is unattributable.

## Brief question 5 — can wave 2 produce a cost graded `measured`?

As written: no, not in any way a reader could check (H2). The times would come from the clock, but nothing in the
record distinguishes a line written live from one reconstructed later, so the grade would rest on the
coordinator's word. The End times are also biased upward by notification latency. Recording the live lines and
cross-checking them against transcripts (H2's option C) makes the clause falsifiable and keeps transcript
accuracy.

## Commands run

| Command (abbreviated) | rc | Note |
|---|---|---|
| `check-shipping-sets.py --component-closure MAP gen-backlog-page` (as §9 writes it) | 2 | usage — L1 |
| `… --component-closure MAP {gen-backlog-page,check-features,check-anchors} --expect x` | 1 | 8 comps, 5.25 / 24.75 |
| `… --component-closure MAP check-docs --expect x` | 1 | 2 comps, 0.75 |
| `… --component-closure MAP hook-regen-backlog-page --expect x` | 1 | 20 comps, 14.75 |
| `… --component-closure MAP gen-goals-page --expect x` | 1 | 10 comps, 6.75 (context for H1) |
| same, copy with `check-features.py` renamed in the generator | 1 | 6 comps, 4.25 / 18.75 |
| same, copy with `check-docs.py` load also renamed | 1 | 5 comps, 3.75 / 16.75 |
| `check-shipping-sets.py --closure SETS MAP --subset explain-wave-1` | 0 | `0 gaps`, no outside/missing vocabulary — M1 |
| W: `gen-backlog-page.py` (no docs/) | 1 | FileNotFoundError at `:4443` |
| W: backlog=SAMPLE, no check-features.py | 1 | traceback at `:4394` |
| W: + check-features.py, no features.md | 1 | traceback at `:4395` |
| W: + features.md | 0 | page in `$HOME/explainers`, no tray, foreign summaries 1 and 3, ANSWERS[1] |
| W: `brief-compose.py --content <page> --source seed-page.html --out $W/pages/…` | 0 | tray lifted, 1 `qbox` |
| W: `gen-backlog-page.py --self-test` | 1 | 234/253 |
| W: `check-features.py --self-test` | 1 | StopIteration at `:916` |
| W: `check-anchors.py --self-test` / `check-docs.py --self-test` | 0 / 0 | 27/27, 22/22 |
| W: `check-anchors.py` / `check-docs.py` | 1 / 1 | below floor of 22; skills trees / roadmap |
| here: `gen-backlog-page.py --self-test` | 0 | 253/253 |
| here: `check-explain-wave1.py --self-test` | 0 | 133/133 |

## NOT RUN

- Done item 7 (the wave-1 server answering `/backlog-table` in a staged world): not started. No server was run.
- The hook's own behaviour in a fresh repository (the spec also lists this as not run).
- Q8/Q9 options (the rename, backlog #789/#790): not exercised. Judged from text only.
- No mutation sweep, and no run of the plan-code anchors. The spec changes no code.
- `check-docs.py` and the other document guards over the spec itself. This review edits no tracked file except
  this one.
- The Codex half of round 1: not this reviewer's.

VERDICT: NOT CONVERGED
