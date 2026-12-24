Reviewed head: b90666b8e1b2955190062dcb71a67c07a84ebfc9

# Review, round 4, Claude half: explain-plugin wave 3, the page spec

Subject: `docs/superpowers/specs/2026-12-24-explain-plugin-wave-3-design.md`. Fold under attack: `b90666b8e`.

## Findings

### CL-1 (MINOR) — the owner's Q3 table no longer says what happens when the composer fails in another way and there is no tray to lose

- **Class:** (c) something else. **FIX-INDUCED:** yes, for the trayless-page case; the no-page case was already absent.
- **Place:** §6 Q3, the rows "no page yet; …" and "a page **without** the tray exists; …"; P8 (a), (b), (d); §5.
- **Input:** the world, with the seed page in place and a composer that loads, is reached, and exits 3. Either there
  is no features page at the output, or there is one without the tray.
- **What happens:** no row of Q3 covers either case. Before the fold the trayless row read "the composer fails", which
  covered it; it now reads "the composer finds no tray to lift". The three other failures P8 (d) lists are placed only
  in the row of a page that has its tray. P8 (d) stages them only with such a page. §5 does not carry the question.
  A″'s rule, "replace a page that has its tray only by one that has it", does not choose between writing a trayless
  page (exit 0) and exit 1 here.
- **What should happen:** the two rows should also cover the three failures of P8 (d) and state A″'s outcome, or §5
  should name the case.
- **Evidence run:** with that stand-in, the features generator today exits 1 in both cases: no page is written, and a
  trayless page is left as it was. The backlog generator, with the same stand-in and no page, writes a page without
  the tray and exits 0. So the two existing behaviours differ, and the table does not say which one cut K takes.
- **Why MINOR:** no tray is lost either way, no done item becomes unmeetable, and nothing here or in an earlier wave
  breaks.

## Held

1. **Facts.** All 61 rows of §3 were run at this head and all 61 reproduced, F89 and F90 included. F14, F17, F37 and
   F69 differ only in build time, commit and the `cksum` value, as the spec says they will; within F37 and within F69
   the two sums are equal.
2. **Present behaviour outside §3.** Read sentence by sentence against the cited rows, or against NOT RUN. No false
   or uncited sentence found.
3. **Done items P1 to P8.** Each has an observation that can fail and that a person can make.
   - P5 (d): on a built page in the world, the links are `/backlog-table#i…`, `/goals#…`, `/goal-tree#…`,
     `/features#…` and `#…`. No other form occurs. Every id the page links to on itself, and on the backlog page,
     is there, and each of the four nodes has a `#` link. The server on port 7423 answered 200 for `/features`,
     `/backlog-table` and the stand-in `/goals` and `/goal-tree`; it answered 404 for an absent page, and for `/goals`
     once its file was moved away.
   - P6 (g): the text shown on the built page was listed. What varies between builds is numbers, the date and time, the
     commit and the mark for uncommitted changes, which are the things (g) sets aside. No time zone name is shown.
   - P8 (c): can be staged after cut J. The composer skips the page being written when it looks for a tray, and has an
     `--exclude` option for a caller that writes elsewhere first. P8 (c) and (d) do not conflict.
   - P8 (d): the three failures, with success, cover every pair of exit code and file at the output that F90 says the
     generator can see. Cut K, P8 and Q3 name the same three for a page that has its tray.
4. **Cuts.** Every done item has a cut or the Set. The repository was searched for callers, second copies of the page
   root, readers of the generator's default output, declarations, mutation lists and CI steps, and compared with the
   files wave 2's equivalent commit `1afaec4c3` touched. No unnamed change found.
5. **Subset.** With the three components declared, `check-shipping-sets.py --closure … --subset explain-wave-3` prints
   `0 gaps` without the template, and `0 gaps` with `scripts/features-template.md` declared as the backlog template is
   (the component's files and the package's `installed_files`) and named by the generator.
6. **Owner questions.** The Today cells of Q3, Q4 and Q5a match their rows. The one gap found is CL-1.
7. **The two documents.** Cuts L and N, the cases C1 to C4 and the second acceptance run all wait for this spec, and
   the companion says so. Nothing is claimed twice, and nothing was found falling between them.
8. **Hours.** 2.5 + 8.0 + 1.5 + 2.5 = 14.5; with 9.0, 23.5; and 18.5 + 5.0 = 23.5, the 5.0 being 2.5 here and 2.5 in
   the companion. The option totals agree: Q3 14.0; Q4 12.0 and about 13.0. The companion states the same totals.
9. **Round 3.** CX-1, CX-2 and CX-3 are answered by the fold. CL-1 is a side effect of the rewording of Q3's rows.

## Not checked

- **Rows:** 61 of 61 ran, 61 reproduced; none was left out.
- The mutation sweep, `check-explain-waves.py --run`, and a real browser: the brief rules out the first two, and the
  spec does not claim the third.
- With the template declared, the closure of the wave-3 subset and of the whole shipping set each printed `0 gaps`.
  `check-shipping-sets.py --map` was CANNOT RUN: its quote check needs `node_modules`, absent here. Treat it as NOT RUN.
- P6 (a), (f), (g) and the cuts themselves could not be run: neither the template tree nor the cuts exist yet.
- The companion was read only for its boundary with this document.

VERDICT: CONVERGED
