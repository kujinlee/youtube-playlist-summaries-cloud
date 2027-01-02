# THE MUTATION PINS — DATA. This file is never imported and never executed (backlog #533).
#
# `scripts/check-plan-code.py` reads it with `pin_display`, which parses the ONE module-level
# `EXPECTED_MUTATIONS = {...}` display below with `ast` and accepts only string keys and int values.
# `scripts/check-merge-ready.py` reads it the same way, at the merge base and at the head, and HOLDS
# a pin that falls. Any other statement in this file is ignored, never run. A second assignment to the
# name, a computed value, a duplicate key, or a missing file is refused (CANNOT RUN), never read as {}.
#
# ⟳ 2026-11-06, backlog #533: the pins MOVED HERE from `check-plan-code.py`, each with the history
# comment that stood beside it. Nearly every PR that adds or retires a mutation bumps a pin, and while
# the pins lived inside the sweep harness every bump was a harness change, so CI swept the WHOLE
# manifest (18 shards). Measured 2026-11-06 on PR #516, PR #522, PR #524 and PR #525: four of five PRs went full
# only for a pin bump, about 90 shard-jobs where about 23 were needed. This file is NOT a harness file.
# `select_manifests` treats a change to it like any other path under `scripts/`: it selects the targets
# that name it or read its directory, and the changed manifest beside it selects its own target. A pin
# that disagrees with its manifest is still refused in EVERY shard by `pin_drift`, which reads every
# manifest whatever the selection.

# How many mutations each delivered script is covered by. EXACT, not a floor: adding a
# mutation should also be a visible act, and a floor drifts downward the moment somebody
# adds one without saying so.
#
# ⚠ This lives in the RUNNER, deliberately, not in the manifest. A count stored beside the
# entries it counts gets edited in the same breath as deleting one, which is no guard at all.
# ⟳ 2026-11-06, backlog #533: it no longer lives in the runner, and it is still not in a manifest.
# What the paragraph above guarded against — a pin lowered in the same breath as its entries — is
# now caught at merge by `check-merge-ready.py`, which HOLDS a pin that falls between the merge base
# and the head (backlog #359). This file is separate from every manifest, so the old reason holds.
#
# ⛔ backlog #359: THERE IS NO TYPED TOTAL. `declared_total()` derives it from these pins, so a
# change records the PER-FILE move and its reason, never a "declared sum A -> B" — the sum
# transitions in the comments below are history from when a literal pinned it, and every pair of
# open PRs that added a mutation collided on that one line.
EXPECTED_MUTATIONS = {
    # ⟳ 2026-08-30, backlog #71: gen-dashboard 61 -> 49. TWELVE entries did not disappear, they
    # MOVED to scripts/page_markup.py with the code they guard. The sum below is unchanged at 73,
    # which is the point — a seam that relocates coverage must not be able to look like coverage
    # that was deleted, and only the per-file split can tell those two apart.
    # ⟳ 2026-08-30, backlog #74: this file joins the manifest. It is 1,696 lines, every mutation
    # verdict in the project passes through it, and it was the ONLY member of the stack with
    # cases and no mutations — the layer nothing checked back. Adding it found THREE guards whose
    # deletion left the suite green: the after-sequence control, the duplicate-anchor refusal,
    # and `check()`'s redirected-home mkdir. Not circular — the orchestrating process is this
    # copy, the mutated target is the temp copy, and the nested spawn inherits `child_env`.
    # ⟳ 2026-08-31, ask-choices slice: gen-dashboard 47 -> 56, check-dashboard-entry
    # 12 -> 18. The new entries cover the derived badge, the malformed-ask tray row,
    # the cleared-entry exemption, the Worth-knowing NOT-CHECKED branch, the PR token
    # and its budget, gh shape validation, and — on the gate — the decision grammar
    # including the NESTING rule, whose absence silently dropped every option after a
    # 4-space nest.
    # ⟳ 2026-09-01, the block-start divergence: gen-dashboard 67 -> 68. The ENTRY
    # GATE's count does NOT move in the same change, and the asymmetry is the point.
    # `BLOCK` RELOCATED into check-dashboard-entry.py, so its existing mutation was
    # retargeted there (a retarget, not an addition — same count, 29); what is NEW
    # is a mutation on the seam itself, restoring the page's private copy of the
    # rule. That copy is what the defect WAS, and scanning the manifest to repair
    # the orphaned anchor showed the page's `BLOCK` had never had a mutation at all
    # — the regex at the centre of the bug was the one thing nothing measured.
    # ⟳ 70 -> 73, comprehensibility slice A (backlog #83). THREE entries, one per new
    # behaviour: the settled class, the settled CSS, the resolver back-reference. Each
    # names the case it must go red through, so a mutation caught by a SIBLING case
    # cannot be credited — the round-5 M1 defect where `expect` matched 7 case names.
    # ⟳ 2026-09-06, backlog #96: this guard joins the manifest — one of the 23 R4 debts,
    # paid down here because the slice rewrote its decision path. MANIFEST_BASELINE in
    # check-ratchet-contract.py drops 23 -> 22 in the SAME commit, which R4 requires as an
    # EXACT match: paying a debt down fails the gate until the constant follows.
    # ⟳ 2026-09-06, backlog #97: 7 -> 8. The new entry guards the OBSERVATION LINE'S CONTENT,
    # not whether a line appeared. Found by the Codex half of code review r1: `flush_line`
    # rewritten to a constant string passed 94/94, because the F11 cases counted lines and never
    # read one. The counts ARE the evidence, so a line that has lost them records that something
    # happened while destroying what was measured — the recorded *a guard's own output is a
    # CONTRACT* shape, one layer in from the log-format defect this whole slice is about.
    # ⟳ 2026-10-16: check-claim-propagation.py joins the manifest at 10, raising the declared
    # sum by 10. It is the mechanical half of `one-rule-one-place` for documents, built after
    # two adversarial rounds on `marketplace-inventory` produced 4 then 14 fix-induced findings
    # with ONE mechanism behind thirteen of them: a rule stated in several places, and the fold
    # updating the site the finding named. A convention had already failed at it twice in two
    # rounds, which is why this is a guard and not a checklist.
    # ⟳ 2026-10-17, ADR-0015: 32 -> 15. ⛔ THIS IS A RATCHET FALL, which is permitted ONLY when
    # the entries are RETIRED WITH THEIR SUBJECT, and that is what these are: the prose-matching
    # half of the guard is deleted, so the retired anchors name code that no longer exists.
    # ⟳⟳ 2026-10-17, r5 CODEX Low: the count here said **19** and the arithmetic did not close —
    # 32 - 19 is 13, not 15. The real figure is **17 retired**, and 19 was the INTERMEDIATE value
    # from the first pass, before two entries were restored as retargets. ⭐ It is now DERIVED by
    # diffing the manifest against `8a583f7c^` rather than retyped, which is the only form of this
    # number that cannot drift: 32 before, 15 after, 4 retargeted, 32 - 17 = 15. Precedent and
    # shape are `retire-plan-mode` (44 -> 23, declared sum 392 -> 371), where 20 anchors stopped
    # resolving because the code they named was gone.
    # ⚠ FOUR WERE RETARGETED RATHER THAN RETIRED, and checking that was the point: their anchors
    # broke while the RULES they measure survived — the empty-registry refusal (its condition went
    # from a three-way disjunction to one), the `wanted |= …DERIVED…` line (now the FIRST
    # assignment, so the witness is stronger), the `audited_sites` witness (its token half retired,
    # its DERIVED half kept) and the self-closing-not-pushed rule in `_Carriers`. Retiring those
    # four would have dropped live coverage silently, which is this repo's recorded failure mode
    # for exactly this operation.
    # ⟳⟳ 2026-10-17, r5 CODEX M3: 15 -> 18. Three surviving branches of `_Carriers` that no
    # case pinned — stripped accumulation, the VOID vocabulary beyond `img`, and an unmatched
    # end tag. The reviewer found them by applying each mutation and getting 41/41 GREEN.
    # ⟳⟳⟳ 2026-10-17, r5 CLAUDE H1 — THE VOID VOCABULARY, as opposed to six of its fourteen
    # members. The comment on the previous case asserted it covered the set; the code supplied a
    # hardcoded 6-tuple and dropping all 8 unpinned members was 49/49 GREEN.
    # ⟳ r6 CODEX Low: THIS COMMENT SAID `18 -> 19` AND NO NINETEENTH MUTATION EXISTS. The fix
    # EXTENDED an existing entry's `expect` list, because the harness refused a second entry on
    # the same anchor as measuring nothing new — so the count did not move, and the arithmetic
    # comment below correctly says `18 -> 18`. ⚠ The executable count is right; the audit trail
    # was wrong, in the one number this round was asked to verify. Corrected, not raised.
    "scripts/check-claim-propagation.py": 18,
    # PR #637 r3 F1: +1 — `parse_header`'s lenient mode leaking into the default (strict) reader: 12 -> 13.
    # backlog #731: 13 -> 13. The lenient-mode entry is REBOUND to `parse_header` reading loose claims (the tokenizer).
    # explain wave 2 plan Task 9 (cut F′): 13 -> 14. G3 pointed back at the generator instead of docs/backlog-page.json (+1).
    # explain-w2-t9 r1 fold: 14 -> 16. A depends key judged by isdigit, a depends root read as a row by isdigit (+2,
    # r1 CX-M2); the Task 9 entry RE-BOUND from the DATA path to read_data returning the generator's literals (r1 CL-L3).
    # explain-w2-t9 r2 fold: 16 -> 17. run_main lets a raise inside main escape again (+1, r2 CL2-M1).
    # explain wave 3 checkers Task 3 (cut N): 17 -> 21. The passed line, the exit code, and the one case NOT RUN in a new
    # project: run there as a plain case, or named in part (+4).
    # 2027-01-01, backlog #1147: 21 -> 23. A header without backticks as no claim, and any word after `Anchor:` as one.
    "scripts/check-anchors.py": 23,
    "scripts/check-arch-findings.py": 5,
    # ⟳ 2026-09-22, the third warning class: 8 -> 22. THREE of the eight are not about the new
    # branch's rules at all but about it being WIRED and LABELLED — `run_decide` ceasing to count
    # the turn, the log re-deriving the class from its output, and the class reporting its
    # sibling's reason. That split is deliberate: the two older classes shipped with their rules
    # covered and their wiring not, and the comment on H3 in the suite records three log mutations
    # surviving on exactly that gap. The threshold entry is the fourth of that kind — every other
    # case derives _BIG/_SMALL from LARGE_TURN and so moves with it, leaving the calibrated value
    # unfalsifiable until one case pinned it as a literal.
    # ⟳ 2026-09-23, backlog #166 + #170 — A SANCTIONED RATCHET FALL, and the only kind there is.
    # ⟳⟳ r2 M1 REWROTE THIS ACCOUNT, because it was off by one entry and mislabelled another. It
    # said "THREE anchors stopped resolving" and listed five; **SIX entry names left the three
    # adapters and three arrived**, and the sixth was unaccounted for. The count is now DERIVED
    # rather than recalled — `git show origin/master:scripts/mutations/<f>.json` against the branch
    # copy, names diffed as sets — and every removal is in exactly ONE of the three classes below.
    #
    #   ⑴ RETIRED WITH THEIR SUBJECT — 3. The code they name is GONE, moved into
    #     `scripts/observer_log.py` with the record grammar, and each property is mutation-covered
    #     in its new home. This is the only sanctioned kind of fall:
    #       ci      fields stop being sanitised  -> observer_log "col stops removing the TAB"
    #       ci      sanitiser empties the field  -> observer_log "col strips a TAB" + content
    #       closing empty-session fallback       -> observer_log "the EMPTY sentinel is blanked"
    #
    #   ⑵ RENAMED AND RETARGETED, NOT RETIRED — 2, so they appear in BOTH the removed and the
    #     added set and net to zero. ⛔ THEY WERE BRIEFLY IN CLASS ⑴ AND THAT WAS WRONG (r1 Codex,
    #     round 2 on the folded tree):
    #       banner  flush_line freezes session   -> NOT covered by "record puts `session` third"
    #       banner  flush_line freezes timestamp -> NOT covered by "record puts `when` second"
    #     Those cases prove `record()` PRESERVES arguments it is GIVEN; they say nothing about
    #     whether the ADAPTER passes its own through. Measured with mutant adapters: the
    #     observer_log cases stayed true while the adapter property failed.
    #
    #   ⑶ REPLACED BY A DIFFERENT PROPERTY — 1, and THIS IS THE ONE THE OLD ACCOUNT LOST. ci's
    #     *"the log line drops its SESSION column, so entries stop being attributable"* became
    #     *"the log line drops a PAYLOAD column, so a record loses a field"*. Calling that a
    #     retarget was loose: the old property is *this adapter passes `session` through*, the new
    #     one is *this adapter emits its payload fields*, and they are different claims. The reason
    #     the swap is correct is that `session` is now the shared module's POSITIONAL 3, so what
    #     remains the adapter's own is its payload; the reason it needed saying is that the
    #     passthrough property still exists and still needs an owner — which is ⑵'s whole lesson,
    #     accepted for `flush_line` and then not searched for over its two siblings.
    #
    # ⭐ **SO THE SEARCH WAS RUN, AND IT CLOSES THE CLASS** (r2 M1): neither `check-ci-watched`'s
    # nor `check-closing-table`'s `log_line` had a session- or timestamp-passthrough entry. FOUR
    # were added (ci 27 -> 29, closing 46 -> 48), each MEASURED first by freezing the argument in
    # the delivered adapter and reading which named case went red — 49/57, 56/57, and two clean
    # closing-table failures. The properties were never uncovered; the RATCHET is what proves the
    # cases can fail, and for two of three adapters nothing held it.
    #
    # Net: banner 47->47, ci 29->29, closing 47->48, +16 for the new owner. ⚠ THIS LINE PREVIOUSLY
    # READ `47->45 … +14` — the pre-withdrawal numbers — for three commits after the withdrawal
    # above it. r2 B1: the correction had landed in the COMMIT MESSAGE and not in the file, and a
    # justification that disagrees with its own pins is not a justification.
    # Every surviving anchor was re-verified to resolve exactly once AFTER the code was final.
    # ⟳ r3 M4, 2026-09-23: 47 -> 48. The fold rewired this file's WARN write to
    # `observer_log.append_or_raise` and ratcheted NOTHING at the new call site — it applied *the
    # ratchet is what proves the cases can fail* to the passthrough properties it found missing, and
    # not to the delegation it introduced in the same commit. Measured: neutering the call reds 9
    # named cases, no crash.
    # ⟳ 2026-10-22: 48 -> 64, the THREAD class (`unarmed-thread`). Sixteen entries, one per
    # firing branch and per quiet rule, every `expect` read from a real run of the mutant. ⚠ The
    # seventeenth — deleting the hook's `BANNER_RC == 4 -> exit 2` mapping — is NOT here: a
    # manifest's entries must all target the manifest's own file, and the hook is shell. F6d
    # covers it structurally; nothing mutates it.
    # ⟳ same day, 64 -> 65: BANNER_RE itself now accepts the `[mm-dd hh:mm]` stamp, so the
    # thread class's private copy `STEP_BANNER_RE` is gone and its entry is RETIRED WITH ITS
    # SUBJECT (-1). Two entries pin the one pattern instead (+2): reverting it to the unstamped
    # form (the 2026-10-16 blindness, killed by an ORIGINAL class's stamped case) and making the
    # stamp mandatory (killed by the unstamped cases). The fence-skip entry was RE-ANCHORED from
    # `STEP_BANNER_RE` to `BANNER_RE`, not retired — its subject still exists.
    # ⟳ r1 fold, same day, 65 -> 77: the thread class was REDESIGNED by the coordinator's
    # decision (compare against `.claude/plans/` files, read the real row shapes, rows only under
    # a banner, CommonMark fence closing). The 15 `thread class:` entries were removed and 27
    # added. ⟳ r2 Codex 5 — CORRECTED: that is NOT "all 15 retired with their subject". Only the
    # sentinel comparison and the journalled slug were deleted; BLOCK, last-row selection, fence
    # exclusion and unreadable-is-quiet SURVIVED, and their entries were REWRITTEN against the new
    # code under new names, not retired. Net +12 either way. The two BANNER_RE entries were kept.
    # ⟳ r2 fold, 77 -> 87. Six entries lost their anchors to this round's rewrites: FIVE were
    # RE-ANCHORED to the same property in the new code (`SWITCHED to plan`, guessing between two
    # destinations, the `switched` label, run_decide ignoring THREAD_BLOCK, run_decide dropping the
    # known set), and ONE was RETIRED WITH ITS SUBJECT — the r1 suppression is gone (Codex 3), and
    # its replacement entry asserts the opposite: re-introducing the suppression is killed. Eleven
    # are new: precedence (explicit > `plan` > leading, conflicts unreadable), the `also=` field and
    # its wiring, the every-checkout union, its notes and its CANNOT RUN. Net -6 +16 = +10.
    # ⟳ r3 fold, 87 -> 91. Four entries lost their anchors and were RE-ANCHORED to the same
    # property in the new code (`SWITCHED to plan`, the dropped known set, the r1 suppression —
    # now expressed at the log step, since the thread check runs BEFORE decide() — and the
    # leading-slug arrow). Four are new: an arrow in prose is not a destination (r3 F7, two
    # entries), a turn with no saved record is still judged (F1), and the partial-read notes reach
    # the warning (F6). Net +4.
    # ⟳ 94 -> 100 (backlog #331(a) / #357, PR #440 r1): the CANNOT RUN refusals for a corrupt, undecodable or
    # non-object input. ⟳ 100 -> 97 (PR #440 r2): the payload and transcript READ moved to `bounded_read.py`, so
    # six entries on `transcript_lines` and the stdin read retire with their subject (re-entered in that file's
    # manifest) and three are new — the bounded stdin read, the reader's refusal dropped at the turn rule, and the
    # turn filter's own refusal.
    # ⟳ 97 -> 98 (PR #440 r3 C4): the CANNOT RUN message must carry the reader's reason.
    "scripts/check-banner-armed.py": 98,
    # ⟳ PR #440 r2: THE ONE bounded reader for the five guards' untrusted input, pinned in the commit that creates
    # it. Two of its entries moved here from `check-ci-watched` with the stdin read; the rest are the r1/r2 classes.
    # ⟳ 22 -> 29 (PR #440 r3): the stdin bound's VALUES and exact-cap edge (C3, four), the non-regular refusal's
    # NAME (C4), and the `--stdin` mode the registered Stop hook now reads its payload through (C5, two).
    "scripts/bounded_read.py": 29,
    # ⟳ 2026-09-23, backlog #166 + #170. The ONE owner of the observer-log record. Pinned in
    # the commit that creates it, with its manifest — `check-ratchet-contract` REFUSED the
    # module until both existed (R4W_no_mutation_manifest), which is the contract working on
    # a file minutes old. ⭐ Mutation 2 is the load-bearing one: it swaps `splitlines()` for
    # `split("\n")`, which is the EXACT historical defect one file over — a hand-written line
    # rule that covered 2 of the 11 characters `splitlines()` honours.
    # ⟳ r1 HIGH 4, same day: 14 -> 15. The review measured that the retired R5-646c property
    # (a frozen `when` column) had NO replacement mutation and no case that could fail —
    # `record defaults `when` to now()` asserted `!= ""`, which `col(x) or EMPTY` can never
    # be. A case and a mutation were both added. A RISE needs a reason as much as a fall.
    # ⟳ r3 H1 + M2, same day: 16 -> 19. THREE entries, all on lines this round changed:
    #   * `encoding=` deleted from `append_or_raise` — ⛔ THE DOCSTRING SAID THIS COULD NOT BE
    #     COVERED. r3 H1 refuted that by building the case: the locale default is an INPUT fixed
    #     before interpreter start, so a child under `LC_ALL=C` reports US-ASCII and the missing
    #     argument raises. A self-authored exemption sitting in the one line the whole consolidation
    #     concentrates value into.
    #   * the whitespace-only guard in `col` reverted — r3 M2, the sentinel was DEFEATED for this
    #     grammar's own primary separator (`SEP` becomes a space, and a space is truthy).
    #   * that guard returning `out.strip()` instead of TESTING it — the fix's cheapest wrong form,
    #     which every other case passes.
    # ⟳ r2 H3, same day: 15 -> 16. M9 was fixed as an INSTANCE — one hand-rolled write delegated,
    # `encoding=` hand-added to a second — and TWO hand-rolled writes stayed in the tree, each with
    # its own `mkdir` + `open`. The API forced that: `append` returns a bool and two callers need
    # `{e}`. `append_or_raise` is the class fix, and the new entry is the FAIL-OPEN direction on it
    # (it swallows the error itself, so no caller can report one). ⚠ TWO EXISTING ANCHORS WERE
    # RETARGETED, NOT RETIRED: the write body moved from `append`'s `try:` to module indent, so
    # `append truncates` and `append stops creating missing parents` bound to 8-space text that no
    # longer exists — a silent orphan of exactly the kind this repo has paid for seven times in one
    # session. Both re-verified to resolve exactly once AFTER the code was final.
    "scripts/observer_log.py": 19,
    # ⟳ 2026-09-07, R4 manifest debt 8 -> 7. FIVE of the seven cover rules the 15 shipped cases
    # already asserted; the other two are the gaps writing them found, and both are the same
    # shape — a claim about coverage that nothing executed:
    #   * `_moved_problems_for`'s unreadable-harness branch was driven by NO case, so `return []`
    #     in its place was a fail-open. "Cannot run" reported as clean is the failure this repo
    #     has now paid for four times, and it was sitting inside the script whose entire purpose
    #     is to stop "covered elsewhere" claims going unverified.
    #   * the ACL regex is written TWICE (EXCLUDED and MOVED_COVERAGE) and nothing checked the
    #     two agree. The case that looked like it did — `any("relacl" in pat …)` — is a SUBSTRING
    #     test on the pattern text, so either copy could narrow while it stayed green.
    "scripts/check-catalog-coverage.py": 7,
    # ⟳ 2026-09-20, the closing-table guard. Ten entries, and the one that earned the file is
    # "an unreadable transcript passes quietly" — the fail-open direction, which is the failure
    # this repo has now paid for more than four times. Two others exist only because writing the
    # suite found the defects: `relative_to` raising on a redirected log (a warn-only observer
    # turning into a traceback), and judging the LIVE turn instead of the previous one, which
    # would have made the guard silently unable to see any closing message at all.
    # ⟳ r2 M1, 2026-09-23: 46 -> 48, the same two passthrough entries as its ci sibling, and for
    # the same reason — the search Codex's `flush_line` Blocking implied was never run over the
    # other two adapters. Measured first: freezing session reds *log: the session is the THIRD
    # field, verbatim*, freezing `when` reds *log: the timestamp is the SECOND field*.
    # ⟳ 49 -> 51 (backlog #331(a) / #357, PR #440 r1): the CANNOT RUN refusals for a corrupt, undecodable or
    # non-object input. PR #440 r2: both retargeted onto `bounded_read`, the count unchanged.
    # ⟳ 51 -> 52 (PR #440 r3 C4): the CANNOT RUN message must carry the reader's reason.
    # ⟳ 58 -> 68 (backlog #757 r1, X2/X3/F3/F5): the clock-based dedupe became an identity one;
    # its 6 entries are replaced by 16 — one per case of the rewrite, each killed by the case it names.
    # ⟳ 68 -> 72 (backlog #757 r2, Y2): coverage became a multiset — the count, the reader, the union and
    # the logged column each lose a duplicate id in one entry, killed by the r2 duplicate-id cases.
    "scripts/check-closing-table.py": 72,
    # ⟳ 2026-11-26, dashboard-retire S3 Task 15: `scripts/gen-dashboard.py` (72) DELETED with its manifest —
    # the page retired, and an entry whose subject is gone is deleted, never kept as a pin of nothing.
    # ⟳ 2026-09-12. gen-goals-page.py was the last PAGE-PRODUCING generator with no
    # manifest — gen-dashboard, gen-backlog-page, brief-compose, page_chrome and page_markup
    # all had one. ⚠ IT WAS NOT "the ONE generator with no manifest", which both round-1
    # halves flagged and round 2 repeated: `scripts/gen-m4-manifest.py` has none either and
    # is still outside `scripts/mutations/`. The narrower sentence is the true one; the wider
    # one made a reader sizing manifest debt from this dict believe the class was closed.
    # The gap predates the work-threads branch, but that branch added 532 lines to it (`git
    # show --numstat 58d82658`), making it the largest unmutated surface of its kind here.
    # ⚠ NOT "~540 lines of new rules", which stood here for three rounds: 540 is `--stat`'s
    # CHANGED-line total (532 insertions + 8 deletions), read as if it were insertions.
    # ⟳ 2026-09-12, review rounds 1 and 2: 14 -> 25. ⚠ AN EARLIER VERSION OF THIS PARAGRAPH CITED A
    # MEASUREMENT NO COMMITTED ARTIFACT CONTAINS — "Claude staged the tree, applied 24
    # candidate weakenings and measured 11 SURVIVING" — and used it as the justification for
    # this number. TWO agents wrote to one review path and the later overwrote the earlier;
    # the coordinator committed the survivor without re-reading it and wrote the commit
    # message from the lost one. The surviving `docs/reviews/claude/goal-page-mutations-r1-
    # claude.md` says nothing of the kind, and its High is `parse_adr`, not the seam.
    # WHAT IS ON THE RECORD: the CANNOT-RUN producer being unnamed is CODEX's round-1 High
    # (`docs/reviews/codex/goal-page-mutations-r1-codex.md`), independently reproduced by the
    # coordinator before any code changed. `git_pr_history` and `git_show_files` had no seam, so
    # every rule inside them was unreachable from any case and a mutation on one would have
    # survived. Their absence from the first fourteen was untestability, not completeness —
    # and `git_pr_history` returning None is the ONLY thing in that file that can set
    # `pr_error`, which TWO of those fourteen entries already defended downstream of (a third
    # defends the same None-IS-NOT-False discipline, but through `git_show_files`, not this
    # sentinel — the earlier "three" bound that count to `pr_error` and was wrong under its
    # own grammar).
    # The other two close unfalsifiable fixtures: a `tag` class the case matched but never
    # captured, and a fan-out threshold whose boundary value was absent from the fixture.
    # ⟳ 2026-10-22: 15 -> 16, the Refresh button.
    # ⟳ 2026-10-22 (work-lines backfill): 16 -> 21 — a reconstructed link is read only under a
    # parent, drawn distinctly, explained by the caveat, labelled on a started line, and escaped.
    # ⟳ 2026-10-22, backlog option A for banners: 21 -> 24 — the third link kind (drawn,
    # tooltip, caveat).
    # ⟳ 2026-10-22, banner-thread-armed r2 fold, 16 -> 23: `plan_dirs` (every checkout's plans,
    # owner's decision option A) and the union `read_plans_noted`. Seven entries, one per branch —
    # git's order kept, a missing checkout named, the git fallback named, the union itself,
    # duplicate slugs labelled, a duplicated parent re-pointed at the child's own checkout, and
    # the page showing its notes — every `expect` read from a real `git worktree add` run.
    # ⟳ r3 fold, 23 -> 28. The missing-checkout entry is RETIRED WITH ITS SUBJECT — the rule
    # inverted (r3 F2: a gone folder is skipped SILENTLY), and a new entry re-adds the note and is
    # killed. Two were RE-ANCHORED (differing copies labelled; the parent resolver, now `row_for`).
    # Six are new: byte-identical copies collapse (F4), short labels, the not-listed directory's
    # label (F6), another checkout's unreadable plans named (F6), and inherited GIT_* dropped.
    # Net -1 +6 = +5.
    # ⟳ r4 fold, 28 -> 28: the byte-identical collapse was REMOVED (r4 Codex, Major — it merged
    # children of different parents), and its ONE entry is RETIRED WITH THE CODE. Two entries were
    # RE-ANCHORED to the replacement loop (copies labelled; short labels). ONE is new: it
    # RE-INTRODUCES a collapse and is killed by WT10, Codex's own fixture. Net -1 +1 = 0.
    # ⟳ r6 fold, 28 -> 30: identity is now the KEY `(checkout, slug)` (r6 Codex, Major — the
    # display label was the dict key, so a file NAMED `kid @ main.md` overwrote the generated label
    # and an unfinished plan vanished). Four entries lost their anchors to the re-keying and were
    # RE-ANCHORED to the same property (dangling parent, cycle cut, the asking checkout in
    # `row_for`, the checkout label); two are NEW: `build_forest` re-keyed by label (killed by
    # WT11, Codex's fixture) and `row_for` returning a label. Net +2.
    # ⟳ 2026-10-23, merging master (PR #386) into the backfill: 24 + 14 = 38 — both
    # branches' entries kept, none retired; the render line now prints `label(n)`.
    # ⟳ backlog #389: 38 -> 25 — the PAGE retired, the plan reader stays. Fourteen entries RETIRE with
    # the renderer they pinned (sort order, badge, escaping x3, open-line count, Refresh button, the
    # three link kinds and their caveats, the not-read notes); one new pins the retired main's exit 2.
    "scripts/gen-work-lines.py": 43,  # ⟳ 2026-12-23 backlog #999 r1 fold: 37 -> 43 — a fenced marker, a repeated marker (3), one word, the task-heading pattern moved here; 1 re-bound, same intent # ⟳ 2026-12-23 backlog #999 Task 7: 33 -> 37 — `lands_as` read off `serving:`, each marker's anchors, an empty phrase. # 29 -> 33 (PR #766 CI option B: the archive log reader moved here from prune-merged-worktrees.py with its 4 mutations, same intent; each killed by its named case on a copy) # 28 -> 29 (backlog #982 r4 fold, CL-H1: WORK_STATE_PATHS widening the handoff entry to all of .remember/, so a compaction capture keeps a checkout; killed by the new r4 CL-H1 case on a copy) # 27 -> 28 (backlog #982 r3 fold, CX-H1: plan_dirs skipping a checkout at a recorded archive path whatever its HEAD; killed by WT1b on a copy; 2 re-bound to the new zip/HEAD loop, same intent) # 26 -> 27 (backlog #982 r2 fold, CL2-L1: archived_dests letting an archiver that cannot be loaded raise; killed by WT1c on a copy) # 25 -> 26 (backlog #982 r1 fold: plan_dirs reads a checkout the archiver recorded moving; killed by WT1b on a copy)
    # ⟳ 2026-10-28, backlog #363: the logged goal tree joins at 25 — one entry per refusal in the
    # threads grammar, per derived-state rule (merged first, CANNOT RUN, closed, the subject tail),
    # per log rule (fingerprint, incomplete refused), per exit code, and the page's ordering and links.
    # ⟳ same day, the 03:52 follow-up: 25 -> 36 — NEEDS YOU (the answered/last-marker/closed rule,
    # unreadable entries and lines named, the main checkout's ledger, NOT READ is not an all-clear, the
    # live list over the snapshot's) and the log moved to the main checkout's git-ignored .claude/.
    # One RETIRED with its subject: the hand-rolled `--git-common-dir` read became
    # `session-state.main_checkout`, whose refusal the new no-main-checkout entry now pins; and one
    # for the backlog title escaped twice, found on the real page. Net +11.
    # ⟳ same day, round-1 fold (PR #433): 36 -> 50 — two retired with their subject (unreadable records
    # are no longer items but a NOT READ source, X1), sixteen new: X1 per source, X2 consolidation and its
    # two refusals plus the caller's items untouched, X4 actions, C4 stated-or-several, C2 the flag
    # (and a `PR #N` in the tail is not a row, found on the real backlog).
    # ⟳ round-2 REDESIGN to structure: 51 -> 55 — six RETIRED with the free-text heuristics they pinned
    # (row-mention consolidation x3, the plural/count cues x2, the bare-#N row reading), ten new: the
    # explicit identity (two-token refusal, kind in the key, ledger and dashboard declarations), each
    # source keeping its count, conflicting counts flagged, the `(answers-open: N)` annotation x2,
    # `backlog #N` alone for the flag, and the page saying it replays a snapshot.
    # ⟳ round-3 fold (architecture review SPLIT): 55 -> 59 — the dashboard-identity entry re-anchored on
    # the whole-entry rewrite; four new: a disagreeing identity token is a conflict, not the identity (Z1),
    # and the count is read from the whole entry — display text, dashboard body, ledger text (Z2).
    # ⟳ round-4 (terminal) fold: 59 -> 64 — a declared 0 kept, compared and shown, in text and HTML (W2).
    # ⟳ backlog #389 (work-lines retired into the goal tree): 64 -> 71 — the absorbed plan list (only
    # owing plans, newest first, progress in the timeline), plans NOT READ vs a missing directory, and
    # the link to the frozen archive, and a vanished parent named rather than dropped.
    # ⟳ #389 round-1 fold: 72 -> 75 — a worktree's plans still read when the main checkout has no
    # .claude/plans/ (X3), and plans keyed by (checkout, slug) in the snapshot and timeline (X4, x2); the
    # missing-directory entry re-anchored on the rewrite.
    # ⟳ backlog #484: 75 -> 83 — a SUPERSEDED / WITHDRAWN Status cell beats the merge state: read at all,
    # its own forward pointer, the ✅-only negative, the title is not the Status cell, SUPERSEDED beats
    # WITHDRAWN, and an unread or partly unread backlog is CANNOT RUN, never ✅.
    # ⟳ backlog #484 round-1 fold: 83 -> 102 — the fate is read only from a MARKER (r1 H1/M1: six entries
    # replaced by fourteen on the marker grammar, pointer, code span, `Previously:`, emphasis glyph, bold and
    # the Items table), plus each ref's own state (r1 M2/M3, Codex 4: ten) and a missing row (Codex 3).
    # ⟳ backlog #484 round-2 fold: 102 -> 112 — code spans by matching backtick runs, the cut at the FIRST
    # `Previously:` and its order after the strip (r2 X1/X2: four), a fate beside an unlisted PR (r2 X3),
    # and a later bold REOPENED cancelling a marker (r2 note: five). Five r1 entries were re-anchored.
    # ⟳ 2026-11-03, backlog #470: 112 -> 115. the PR-href mutation moved to page_markup.json (-1); four thread-id mutations (+4).
    # ⟳ 2026-11-04, backlog #497: 115 -> 130 — merge time (blank/unread, zone, latest-of-several, git and gh reads: 5),
    # the buckets (48 h edge, unread age, parked: 3), parked not in flight and landed-parked grouping (2), and the
    # folds (nothing folds, text lists leaves, goal not folded, fold drawn open, page bucketed at snapshot time: 5).
    # ⟳ same day, the owner's 01:14 request (numbered goal blocks): 130 -> 135 — numbering origin, the text's
    # number, anchors on past trees, the folded goal's heading, the heading colour.
    # ⟳ same day, review round 1's fold: 135 -> 150 — in-flight work lifts a landed thread, PR mentions in text,
    # the title-resolved PR (X1: 3), mergedAt first on both paths (X2: 2), numbering by time and slug anchors
    # (X3: 2), queued fix/blocker and the later wording (C2: 2), negation and clause-leading `parked` (C3: 2),
    # --ink-soft on the fold summary and counts (C5: 2), and the closed PR's age (C6: 2).
    # ⟳ same day, review round 2's fold: 150 -> 152 — recency judged across EVERY ref, not the aggregate's time,
    # and an unread ref time never folds (X1: 2).
    # ⟳ 2026-11-06, backlog #504 r3 fold: 312 -> 314 — a lone CR ends a line for reader and writers alike (N1),
    # and the blank repair's blank is the reader's (N2); four blank-repair entries re-anchored onto the rewrite.
    # ⟳ 2026-11-06, merging master (backlog #518, PR #516: 298 -> 300) into backlog #504: 316, the merged manifest's count.
    # ⟳ 2026-11-06, backlog #496: 316 -> 325 — a decision recorded in prose after the NEEDS-OWNER marker is flagged
    # (clause 1 only: own words, after the marker, upper case, both phrases, negation x3, `not yet`, over a
    # cross-reference). The r1-r3 history reader (clause 2) was built, measured, and REMOVED in the r4 fold
    # (Phase 6 review): its 25 entries went with it, so this branch adds 9 net.
    # ⟳ 2026-11-07, backlog #406 (suite cost): 325 -> 327 — the sibling import loses its memo, and its key loses the
    # file stamp (a rewritten sibling served stale).
    # ⟳ 2026-11-08, PR #537 round 1's fold: 327 -> 333, none retired; the two above RE-BOUND to the new key (the memo
    # never consulted; a hit that checks nothing). Six new: the hit skips the sibling's own bytes, never keys the files its
    # import loaded, the audit hook not installed, the hook blind to `open`, the real pycache_prefix kept (a stale
    # .pyc), and the memo keyed on the name instead of the path.
    # ⟳ 2026-11-08, PR #537 round 3 fold (Phase 6, architecture-review-2026-11-08-goal-tree-sibling-cache): 337 -> 336.
    # The cache was REDESIGNED: it lives only inside `_sibling_sweep()` (the self-test), so the audit hook, the
    # read-list stack, the lock and the bytecode-settings swap are gone, and so are their 12 mutations. Eleven replace
    # them, each on the new code: the memo never consulted / never stored; ON by default; keyed on the name; the
    # sibling read through its .pyc; compiled under goal-tree's `from __future__` flags; the sweep restore out of
    # finally / never run; a nested sweep with its own memo; the outside probe taken inside the sweep; the body run
    # outside any sweep. Above master's 325 by eleven.
    # ⟳ 2026-11-11, side job goal-tree-ask: 336 -> 338, none retired. Two new: the Ask tray's lift removed (the tray-less
    # fragment page overwrites the composed one), and the missing-tray reason cut to its headline. Then 338 -> 342
    # (owner 11-11 06:18, answers collapsed): an answer rendered open, an orphaned answer dropped, a thread's
    # answers never attached, and an answers entry missing a field skipped rather than refused. Then 342 -> 354 (PR #558
    # round 1 fold), none retired, two re-bound to `_ledger_refs`: four escapes dropped (answer body, `asked`, Older key,
    # the answers-file error), the tray asked of the exit code, a non-list `answers` and a non-text `asked` let through,
    # a thread marker drawn inside its fold and the two hoisted draws dropped, and the ledger match by bare number twice.
    # Then 354 -> 355 (PR #558 round 2 fold): an unpaired surrogate in an answer no longer refused by name. Then
    # 355 -> 360 (round 3 fold): the UTF-8 check skipping each of its four fields, and an unreadable file raising.
    # Then 360 -> 364 (PR #559, agenda group titles + r1 fold): group labels as plain text, by indentation again,
    # a title unescaped, the title's accent rule removed; one re-bound to `agenda_step_items`.
    # ⟳ 2026-11-14, backlog #514 (d): 368 -> 379, none retired. Eleven new: an entry placed by its own `goal` field —
    # the field unread, read before a ref match, a goal-only entry parsed as a thread, its undeclared goal unreported or
    # unflagged, the placed branch undrawn, a parked one drawn as in flight, the goal folded away, the agenda leaving
    # placed entries out or listing a parked one, and a move to the goal read as "no longer in flight".
    # ⟳ 2026-11-14, backlog #514 r1 fold: 379 -> 388, none retired. Nine new: a declared wait dropped (placed, loose,
    # the field unread), a ref disagreeing with the goal silent or an agreeing one reported, the undeclared goal cleaned
    # before it is quoted, a placed entry now on a thread read as gone (twice), parking a placed entry no change.
    # ⟳ 2026-11-14, backlog #514 r2 fold: 388 -> 395. One retired (the placed entry's `what` lookup: the handoff is
    # matched by id now) and 8 new: a thread's agenda reads only its line's wait, the entries not kept on the thread,
    # the leaf not saying an entry's wait, a join keeping the first wait only, a joined wait said twice, a handoff
    # matched to any entry, a parked handoff read as in flight, the story not counting parking. Three rebound.
    # ⟳ 2026-11-15, backlog #650: 395 -> 417, none retired. 22 new, one per rule of the derived wait: a merged, a
    # closed and an open prerequisite PR each read wrongly, an unread one called open, a closed or fated backlog row
    # still open, the merge day lost, the matcher widened, an item's own ref as its prerequisite, a recorded wait
    # hidden, no-reason silent, an unreadable time as 0 days, the OLDEST entry's time, the year not moved back, the
    # alarm style lost, a placed and a loose entry underived, a `blockers` key on every thread, the session-start
    # block unbounded or listing an item with a reason, the OLDEST snapshot read, an unreadable log as "none".
    # Five rebound (the Owed line and the agenda's NOW entries moved): no behaviour of theirs changed.
    # ⟳ 2026-11-15, PR #592 r1 fold: 417 -> 435. Nineteen new, one or more per r1 rule: a closed-unmerged
    # PR or a fated row read as done; a recorded wait's refs not read (three sites); idle despite a live wait or an open
    # prerequisite; an incomplete snapshot saying none; the year as latest-not-future, a gap under a day ahead not 0;
    # on_done read (two sites); a negated and an until-after form read; idle days to the snapshot, the given clock
    # ignored; an unbounded line; the own-CANNOT exit code; the whole log read. Eight rebound; ONE retired: 'a closed
    # prerequisite PR is not read as done' now has the merged entry's anchor (closed is ABANDONED, r1 Codex 1 guards it).
    # ⟳ 2026-11-15, PR #592 r2 fold: 435 -> 446. Eleven new: a ledger placement note read as CANNOT VERIFY, `cannot` or
    # `needs_not_read` dropped from the unread set; a cited ref read as a recorded wait's prerequisite, a bare-ref wait
    # or an explicit after-form not read, the joining words refused; a time under a day ahead read as last year's,
    # 02-29 looked for in three years; the `no` of `no-op` negating, a colon not ending a clause. Eight rebound — three
    # of them REPLACED in place, because r2 made their mutant the rule or removed their anchor: 'the year is the latest
    # not in the future' is now 'the year is the NEAREST' (N3), 'an until-after form is a prerequisite' is now 'an
    # until-after form is rejected again' (N4), and the own-CANNOT exit code mutates 3 -> 2, not 2 -> 1 (N5).
    # ⟳ 2026-11-15, PR #592 Phase 6 redesign (architecture-review-2026-11-15-goal-wait-derive): 446 -> 438. The prose
    # matcher is DELETED (a prerequisite is the ledger's declared `after`), so the fifteen entries anchored in it retire:
    # the matcher's word boundary and own-ref filter, the recorded wait's refs read (three sites), on_done read (two),
    # the negated and until-after forms, the `no-op` and colon clauses, and r2 N2's four resolver entries. Two rebound
    # (r1 Codex 5's idle rule is now `not pending and not recorded`). Seven new, one or more per new rule: an absent
    # `after` read as a prerequisite, a damaged element dropped, a non-list read as none, an element that merely
    # contains a ref accepted, prose re-read, a thread not reading its entries' declarations, a prose wait expiring.
    # ⟳ 2026-11-20 merge of master (with backlog #647) into PR #606: 467 + 3 = 470, exactly the union — #647 added
    # three entries (438 -> 441) and this branch 29 (438 -> 467); the merged manifest holds 470, no name repeated.
    # ⟳ 2026-11-20, backlog #672 (Running now sees a building worktree): 438 -> 454, none retired. Sixteen new: a
    # building worktree not making its item running; the window compared with <=; every change read as building; a
    # started item keeping `not started`; a missing worktree measured instead of `gone`; a failed measure dropping its
    # reason; a future stamp read as building; the placed, loose and thread sites each carrying no worktree; the fold
    # dropping every reading; the lede saying open PRs only; collect() measuring nothing; a running item not saying it
    # builds; a quiet/gone/unread worktree not said under Owed; the measure not the watchdog's. Not mutated: the
    # `_sibling` sys.modules registration (removing it fails the import of agent-watchdog, loudly, at load).
    # Seven re-bound to the moved text, same intent: the no-goal and placed NOW entries (three), the placed and
    # loose entries' `_ledger_owed`, the lede's removal, and the prose-wait idle rule.
    # ⟳ 2026-11-20, PR #606 round 2 fold: 466 -> 467, none retired. One new: --owed-idle reading its clock outside
    # the CANNOT RUN handler (r2 Codex, fix-induced by the round 1 move of the clock read).
    # ⟳ 2026-11-20, PR #606 round 1 fold: 454 -> 466, none retired. Twelve new: the digest, the session-start block and
    # the page each judging builds at the snapshot's time instead of the reader's (XM1/F1); both stamps truncated to the
    # minute and the measure stamped to the minute (Xm1); the ahead tolerance compared with <= or widened (F3); only
    # a building worktree counting as started (F2); a building item with a declared wait made running (F3); a declared
    # path with no reading given a change time (F3); a running item hiding a non-building worktree (XM3); --snapshot
    # keeping the clock read before collect (XM2/F5). Seven re-bound to the moved text, same intent: the window, the
    # quiet branch and the ahead branch (now in seconds), the building text (now in the busy lambda), the page's agenda
    # call (now passing the judge), the placed entries' `_builds`, and --owed-idle's injected clock (now read_clock).
    # Not mutated: --record-agenda's clock re-read after collect (no case drives that path with a moving clock), and
    # write_page forwarding `judge` (dropping it falls back to `built`, the same minute — no case can tell them apart).
    # ⟳ 2026-11-19, backlog #647 (agenda-stale-wording): 438 -> 440, none retired — the STALE line's who-acts wording,
    # and its `it`/`them`.
    # ⟳ 2026-11-20, agenda-row-state (backlog #515, #611, #612): 470 -> 487, none retired — a step naming rows and no
    # PR is done by the rows' Status cells (8: open rows, all-closed, the hit gate, the context line, CANNOT RUN, the
    # PR-named exemption, the agenda's flag, the leaf's default); a passed declared wait is flagged (9: the leaf's
    # reading, derive's clock, the flagged `waits`, today not expired, the latest date, the year nearest now, the live
    # wait outvoting, the agenda's clock, a `#NN-NN` not a date).
    # ⟳ 2026-11-20, agenda-row-state r1 fold: 487 -> 499, none retired — Codex X1 (any-closed ticks a two-row step);
    # C1 (the context PR names an OPEN row, and says which: 2); C7 (an all-✅ step survives a failed git/gh read, and
    # says so: 2); C8 (a row named twice, once); C4 (a letter or dot before a date: 2); C5 (the ahead-window, its
    # width, the latest year in reach, a written year unmoved: 4). Rebound, not counted: the all-✅ branch (`by_cells`),
    # the `#NN-NN` lookbehind, and the subject-parentheses anchor (now three copies of the regex).
    # ⟳ 2026-11-20, agenda-row-state r2 fold: 499 -> 501. Codex M1 (an open PR outranks an all-✅ step's cells: 1);
    # Codex m2 (the ahead-window is 120 days, not round 1's 92: 1). Rebound, not counted: the ~six-months entry's
    # anchor (`WAIT_AHEAD_DAYS = 120 `), and the four C5 entries' expected case name (03-25 replaces 02-25).
    # ⟳ 2026-11-20, agenda-row-state r3 fold: 501 -> 502. F3 (a date exactly WAIT_AHEAD_DAYS ahead is next year's: 1).
    # ⟳ 2026-12-02, backlog #768: 584 -> 594. The per-goal open-rows line (+10): nothing excluded, the wrong ref kind,
    # the total printed as the hidden count, both zero branches, a second count, the line dropped from the block / page /
    # --print, and the CANNOT RUN line dropped. r1 fold: 594 -> 597 — a no-node goal reading 0, a no-area goal reading 0,
    # a no-node goal's line linked (+3); the second-count entry re-bound to the `fp.gap_counts` call, same intent.
    # ⟳ 2026-12-04, backlog #815/#816 (Running now from `git worktree list`; an open PR runs whatever its worktree's
    # age, with its CI state): 597 -> 617 (+20) — the main checkout excluded, both CANNOT RUN reads (rc, empty), the
    # parse (pruned, full ref), the checkouts measured, the main-unnamed reason, declared joins, quiet/gone dropped,
    # unread recorded, the reader's clock, the UNDECLARED line, the CANNOT RUN line, `nothing running` and the recap
    # under unread, and the #816 regression guard (card A 11-05, already held; #816 itself stays open): the CI phrase, item
    # PRs, stray PR numbers, `open_ci`, and the age rule.
    # ⟳ 2026-12-22 backlog #1000 S2 Task 6: 874 -> 886 — 12 added: each hand kind drops its NOT VERIFIED mark (thread
    # wait, ledger wait, owed wait, free step ticked, free step open, focus text + page, recap, plan ticked count,
    # node done word; row 1), a derived merged line gains the mark (row 2), an unread age prints `0 min` (row 6).
    # ⟳ 2026-12-24 backlog #1030/#1032 review round 2 fold: 1112 -> 1119 — 7 added: the earlier agendas said only beside a
    # current one, in the text or on the page (2), the snapshot's own reason dropped, a torn log recorded as holding none
    # (2); --agenda judged from a list of names, from the parsed values, or its own abbreviation refused (3)
    # ⟳ 2026-12-24 backlog #1030/#1032 review round 3 fold: 1119 -> 1120 — 1 added: a blank reason for the unread earlier
    # agendas taken as the reason, so nothing is said
    "scripts/goal-tree.py": 1248,  # 2027-01-01 backlog #1145: 1254 -> 1248 - seven moved to check-features.py with the thread grammar, one new: a threads file with no goal. 2026-12-31 backlog #1144: 1245 -> 1254 - a git without `git refs verify`: which version is old, what its listing of the refs warns of, a version that cannot be read. 2026-12-31 w4-t13-and-defects and small-defects-1131 joined: 1245. 2026-12-31 backlog #1131 r3 fold: 1242 -> 1244 - what makes a path the home folder's page, by folder and by file. 2026-12-31 backlog #1131 r2 fold: 1243 -> 1242 - 6 retired (the empty owner file, the old page removed, the owner file cut short, the lock on a removed file), 5 added: the lock file, and the order in which owner file and page are written; 4 re-bound. 2026-12-31 backlog #1131 r1 fold: 1221 -> 1243 - 22 added: the file that names the project of the home folder's page, and the lock on it; 6 re-bound. 2026-12-31 backlog #1131: 1215 -> 1221 - 6 added: the refusal, the worktree, the page root, the page runner, the preview and the page that cannot be read. 2026-12-31 backlog #1135: 1214 -> 1215 - 1 added: the composer that will not load, for a second kind of failure. 2026-12-31 backlog #1137 r1 fold: 1213 -> 1214 - 1 added: the printed push names no destination; 3 re-bound. 2026-12-31 backlog #1137: 1212 -> 1213 - 1 added: the printed push gives the short name of the branch; 2 re-bound. 2026-12-31 backlog #1115 cut 5: 1210 -> 1212 — 2 added: the message about a branch origin lacks names the push, and quotes the branch. 2026-12-30 backlog #1115 cut 5: 1197 -> 1210 — 13 entries, one for each condition of the project's branch in goal-tree.py; the 16 whose anchors the edit moved are re-bound. two branches of explain wave 4 joined: 1187 and 1195 from 1185 -> 1197. 2026-12-30 backlog #1115 cut 6: 1185 -> 1187 - 2 added: the refusal for no threads file names no template, and its command copies elsewhere. 2026-12-30 backlog #1115 cut 1 round 1 fold: 1180 -> 1185 - 5 added: each tree whose registration is read (2), one folder named once, the tree a refused one is in, the page root made too early; 2 re-bound to runner_tree. 2026-12-30 backlog #1115 cut 1: 1171 -> 1180 - 9 added: where the page goes, --print-out alone, the first build of the page root, when a direct run is refused and when the registration is read; 4 of backlog #610 re-bound. 2026-12-29 backlog #1044/#1109: 1156 -> 1171 - 15 added: the newer agenda said in the text, on the page and in NEEDS YOU, what is no longer called current, how the two agendas are compared, no advice to record one that was recorded, the log not read or empty (13), and a ~ in --record-agenda and in --landed (2); 5 re-bound. 2026-12-28 backlog #1092: 1155 -> 1156 - a ~ in --out taken as a folder name. 2026-12-28 backlog #1096 round 1 fold: 1144 -> 1155 - 11 added: a subject's list of rows and its ranges (4), the reasons merges are not read (5), the age as time that passed, the timeline's late merges only; 14 re-bound to plan_stale, late_text and _subject_rows. 2026-12-28 backlog #1096: 1120 -> 1144 - 24 added: which merges overtake the plan and what names them (8), the merges not read (7), the age limit, its clock and its exemptions (5), the snapshot check, the page and the timeline (4); 6 re-bound to plan_minutes, plan_done and _h_m. ⟳ 2026-12-24 backlog #1030/#1032 review round 1 fold: 1102 -> 1112 — 10 added: a snapshot older than agendas, silent in the text or in NEEDS YOU (2); the page's agenda numbered by its own reading, a goal its tree lacks numbered, or listed first (3); --agenda with --self-test, the hole named second, earlier agendas not read, no threads file, no PRIORITY line (5); 3 re-bound. ⟳ 2026-12-24 backlog #1032 (--agenda): 1090 -> 1102 — 12 added: the heading losing `end NOT DECLARED`; the earlier agendas listed, or dropped unsaid (2); no agenda recorded, unsaid; the reading logged; the mode let through beside another, or beside --landed alone (2); a hole exiting 0, or unnamed (2); an unreadable agenda log exiting 0; the distance from origin/master unsaid; the declared threads not read. None retired or re-bound. Each run by hand on a copy beside a green control # ⟳ 2026-12-24 backlog #1030: 1084 -> 1090 — 6 added: the page drawing the logged agenda under a NEEDS YOU read from this run; NEEDS YOU silent over an agenda not read, and over an end the clock could not judge; the tree's agenda tags read from the logged agenda, or left on it when the head has none; the page not saying which reading its agenda is; 6 re-bound to `head` / `tree`, same intent, same cases. Each run by hand on a copy beside a green control # ⟳ 2026-12-24 backlog #1036 r1 fold: 1075 -> 1084 — 10 added: a range's high end that cannot be read (3), a combining mark, an accented letter, an underscore and another alphabet's digit at a word's end (4), an em dash as a separator or a range's dash (2), a range one wider (1); 1 retired with its clause (only the low end held to the digit limit: the limit is in the one pattern both ends use); 4 re-bound, same intent (the en dash, the two digit-limit entries, the lettered id) # ⟳ 2026-12-24 backlog #1036: 1060 -> 1075 — 17 added, one per clause of the one-pass task reader (a word's end, `and`'s end, the digit limit, the second dash, the range rules, the singular `Task`); 2 retired with the patterns they anchored in (the singular word's own id pattern, the mark a date left); 8 re-bound to the new reader, same intent, same cases # ⟳ 2026-12-24 backlog #999 r2 fold: 1053 -> 1060 — 7 added: a plan in a subdirectory not asked for a longer phrase, or named without its directory (2); a singular `Task` opening a list, or losing its id's letter (2); a date read as numbers, one with slashes, a date leaving no mark (3); 2 re-bound (ranges not expanded, an unreadable plan file skipped), same intent; 2 expects renamed with the CL-2 case # ⟳ 2026-12-23 backlog #999 r1 fold: 1025 -> 1053 — 28 added: the shallow clone and the depth (7), a phrase nothing carries (2), overlapping phrases (6), fences and repeated markers (5), a `tasks-from:` file with no phrase, one word, the empty log, the undecodable file, reverts (2), list separators (2); 4 re-bound, same intent # ⟳ 2026-12-23 backlog #999 Task 9: 1013 -> 1025, the plan clause, its page twin, its timeline line and --landed; the ticked-count mark re-bound to hand_count # ⟳ 2026-12-23 backlog #999 Task 8: 1000 -> 1013, the matcher and what a plan's merged subjects name # ⟳ 2026-12-23 backlog #997 r1 fold: 991 -> 1000 — 9 added: the clock dropped at each of three call sites (--print's NEEDS YOU, the page's, main --print); a moved declared end unsaid, or said only when both ends exist; recording a past end without a warning; the expired line's warning style; the page's "current as of" unsaid, or naming the snapshot's minute. ⟳ 2026-12-23 backlog #997 Task 2: 979 -> 991 — 12 added: the expiry judged late by a minute, guessed with no readable clock, or claimed with no declared end; judged at the snapshot's time in the text, the page, `--print` and NEEDS YOU; the clause dropped from NEEDS YOU, text or page. The unescaped-window entry re-bound. ⟳ 2026-12-23 backlog #997 Task 1: 972 -> 979 — 7 added: a missing, loosely shaped (any text; strptime alone) or repeated `until:` accepted, the declared end dropped from the snapshot, and a stored bad `until` unchecked in the log and in the snapshot. ⟳ 2026-12-22 backlog #1000 S2 Task 8 r3 fold (CL-1): 967 -> 972 — 5 added: the 4 r2-fold mutations, which that fold appended to the manifest without bumping this pin (a shallow guard dropped, a failed shallow probe read as full history, the remedy chosen from the label, a failed ancestry probe claiming ff), and 1 new: the shallow guard firing at a count of 0 too (r3 CL-1); the 2 shallow-guard mutations re-bound to the count-first code, not retired; each touched one killed by hand by its named case beside an unmutated control. ⟳ 2026-12-22 backlog #1000 S2 Task 8 r1 fold: 964 -> 967 — 3 added: the fetch not naming master (r1 CX-1, a deleted remote master read as a stale origin/master), every checkout told to fast-forward (r1 CL-2), a count that prints no number read as 0 (r1 CL-3); 3 re-bound, not retired (the fetch line gained MASTER_FETCH_REFSPEC: the two #862 Phase 6 fetch mutations and the T8 count-before-fetch one); each killed by hand by its named case beside an unmutated control. ⟳ 2026-12-22 backlog #1000 S2 Task 8 (the behind line): 957 -> 964 — 7 added: the count taken before the fetch, a failed count read as 0, --first-parent dropped, main not printing behind_line, derive copying src["behind"], behind_line(None) returning None, the behind MARK_WORLDS world breaking nothing; each killed by hand by its named case beside an unmutated control (979/979); none retired or re-bound. ⟳ 2026-12-22 backlog #1000 S2 Task 7 Phase 6 item 6 (r3 CL-1, the bucket fix): 951 -> 957 — 6 added: a landed leaf never carrying inflight_unseen, a closed one not carrying it, derive_thread not storing it, the older fold never reading it, the fold's --print line or its page summary dropping the NOT READ; each killed by hand by the differential case; none retired or re-bound. ⟳ 2026-12-22 backlog #1000 S2 Task 7 Phase 6 redesign (docs/reviews/architecture-review-2026-12-22-gtts-unread-audit.md): 933 -> 951 — 6 retired with the AST walk they mutated (row 3 following no indirect holder, accepting any Dict holder, walking no `del` target, accepting a name bound or deleted outside an assignment, accepting src["errors"] rebound, accepting a parameter/except/import/global rebinding: walk_marks is deleted, so their anchors are gone); 24 added: observed_marks ignoring the src kind, the errors kind, or calling every present mark SET (3); each of the 11 MARK_WORLDS worlds breaking nothing (11); a listed mark losing its world, row 3a never naming a world for no mark, never reading the control apart, never naming a key outside the literal (4); the tap never installed, recording nothing, row 3b never naming a key outside the literal (3); the seal not called at collect's return, reading only the errors kind, reading only SET marks (3). 2 re-bound, same intent: the #406 outside-probe and sweep-wiring entries (_self_test_body gained the tap around the cases). Each killed by hand by its named case on a git-archive copy beside a green control. The r2 note below is corrected per r3 CL-4 (it re-bound 1). ⟳ 2026-12-22 backlog #1000 S2 Task 7 r2 fold: 923 -> 933 — 10 added: a row merged by its Status cell reading a silent ✅ with the ledger unread; the warned leaf never marked ledger_unread; a warned leaf folding as `older`, as `later` (r2 CX-1, 4); row 3 following no indirect holder, accepting any Dict holder, walking no `del` target, accepting a name bound or deleted outside an assignment, accepting src["errors"] rebound, accepting a parameter/except/import/global rebinding (r2 CX-2, 6). None retired; 1 re-bound (the r1 CX-1 silent ⬜ queued line, same intent). Each killed by hand by its named case on a git-archive copy beside a green control. ⟳ 2026-12-22 backlog #1000 S2 Task 7 r1 fold: 915 -> 923 — 8 added: a thread line reading a silent ⬜ queued with the ledger unread (r1 CX-1); an agenda log that is a directory, and one that is not UTF-8, raising past main (r1 CX-2, 2); the recap keeping only the last warning (r1 CL-2); the page's Owed list going empty with no NOT READ (r1 CL-3); a done-when PR ref dropping the merge log's or gh's reason, a backlog ref dropping the branches read's (r1 CL-5, 2); the PLANS heading saying `— 0` while unread (r1 CL-7). None retired; 1 re-bound (the done-when fates reason, now read by _ref_unread_why, same intent); 1 expect renamed (the header case says page-only, r1 CX-4). Each killed by hand by its named case on a git-archive copy. ⟳ 2026-12-22 backlog #1000 S2 Task 7 (an unread source is said in every section it feeds): 905 -> 915 — 10 added: one per red (source, section) pair of Step 1, each restoring the silent path -> its row 1 case (the page header saying only `unread`; UNDECLARED, IN FLIGHT UNDER NO GOAL, PARKED / QUEUED and PLANS dropping their NOT READ row; the agenda Now dropping gh, dropping the ledger; a done-when backlog ref dropping the fates read's reason; the --print now: line dropping the checkouts' CANNOT RUN), and NEEDS YOU printing the all-clear with the ledger unread (needs_not_read emptied, so the asks unread beside it is lost) -> row 2. None retired; 5 re-bound to the lines Task 7 rewrote, same intent (the empty Owed list; #815 and #953 `nothing running`; #996 T4 IN FLIGHT and parked done_note). Each of the 15 killed by hand by its named case on a git-archive copy (the local --mutate is refused for length). ⟳ 2026-12-22 backlog #1000 S2 Task 6 r3 fold: 900 -> 905 — 1 retired and replaced (r3 CL-1): "a free step not ticked carries no stored hand stamp" (`hand=None`) was EQUIVALENT, free_step_hand rebuilds the same stamp from state `free` and the same ag["at"], so no observation can kill it; in its place the stored stamp drops the agenda's time (age NOT READ). 5 added: the Timeline's agenda-step line dropping the hand-tick mark, the mark reading only a stored stamp, a newly owing plan's count and plan progress dropping their mark (r3 CL-2, 4); agenda_history ignoring the tick records (r3 CL-3). 1 re-bound to the changed line, same intent ("r1 CL-1: a hand-ticked free step frozen without `ticked`", now via free_step_hand, r3 CL-4). Each killed by hand by its named case. ⟳ 2026-12-22 backlog #1000 S2 Task 6 r2 fold: 899 -> 900 — 1 added: `every step is done` counting only a stored hand stamp, so an old snapshot's hand tick goes uncounted (r2 CX-1). None retired; 2 re-bound ("r1 CX-2: an old snapshot's open / hand-ticked free step") to free_step_hand, the one predicate the mark and the count now share, same intent. Each killed by hand by its named case. ⟳ 2026-12-22 backlog #1000 S2 Task 6 r1 fold (goal-tree true status S2): 886 -> 899 — 13 added: an Owed item's live or unread declared date left out of the tagged hand part (r1 CL-2); a passed declared date unmarked in the Owed alarm and on a leaf (r1 CX-1, 2); an old snapshot's open and hand-ticked free steps rendered without the mark (r1 CX-2, 2); --print and the page ageing the agenda's marks at the snapshot's clock (r1 CX-4, 2); a hand tick not frozen when its agenda is replaced, agenda_history dropping it, the history line dropping its count, the page's expanded step dropping its mark, the page marking EVERY step (adjacent negative), and `every step is done` dropping its count (r1 CL-1, 6). None retired, none re-bound. Each killed by hand by its named case on a git-archive copy (the local --mutate is refused for length). ⟳ 2026-12-21 backlog #996 S1 r1 fold: 872 -> 874 — 2 added: the stray-checkout row dropping its declaring entries' sentences (r1 CX-M1); _blocker dropping `off_master`, so a PR merged into another branch reads met (r1 CL-M1). None retired; 2 re-bound to the changed lines, same intent ("backlog #650: a merged prerequisite PR is not read as done", "R1-CL-B1: the declaring entry not recorded on the checkout"). CORRECTION (r1 CL-H1 = CX-M2): the Task 2 note below said all 7 were killed — 2 of them (`unread` maps to DW_OPEN, `abandoned` maps to DW_MET) crashed the suite with a KeyError before their named case ran; the fold keys eval_done_when's buckets by the four verdicts, and EVERY Task 2 entry, the two new ones and the two re-bound ones were then run through check-plan-code --mutate on a git copy with a cut manifest, each attributed to the case it names. ⟳ 2026-12-21 backlog #996 Task 5 (goal-tree true status S1, the replay): 871 -> 872 — 1 added: eval_done_when returning DW_MET whenever any ref is met -> replay row 2 (replay-3 and replay-6 hold one met and one open ref). None retired or re-bound. Killed by hand by its named case (the local --mutate is refused for length). ⟳ 2026-12-21 backlog #996 Task 4 (goal-tree true status S1): 861 -> 871 — 10 added, the plan's Task 4 Step 4: each of the six sites (a thread's in-flight clause, the placed line, IN FLIGHT UNDER NO GOAL, the parked group, the agenda's items, a NEEDS YOU ledger item) printing without done_note -> row 1; dw_html dropping html.escape, and leaving its span unclosed -> row 4; the look-done count per item, not per id -> row 6; the page legend removed -> row 5. None retired; 4 re-bound (the needs_html live/newest insert, X4's kind, W2 text and HTML) — Task 4 edited the lines they anchor to, same intent. Each killed by hand by its named case (the local --mutate is refused for length). ⟳ 2026-12-21 backlog #996 Task 3 (goal-tree true status S1): 843 -> 861 — 18 added, the plan's Task 3 table: _ledger_dw dropping met, or setting dw for none, or reading a severed src; each builder (thread entries, placed, inflight_loose) dropping _ledger_dw; the (DONE?) word omitted; two placement edits (a met entry skipped by inflight_loose, by the flying list); a parked met goal-declared entry moved to parked_loose; mark_needs not called, skipping also, matching the raw id, tying since to dw; parked_loose dropping since; the age stored in the evidence; done_note calling a met item NOT VERIFIED or dropping its in-flight lead. None retired; 4 re-bound to the changed text (#497 flying, #650 placed/loose waits, #672 placed worktree), same intent. Each killed by hand by its named case (the local --mutate is refused for length); the inflight_loose placement edit expects row 3: by hand it left row 9 green and turned rows 3 and 6b red. ⟳ 2026-12-21 backlog #996 Task 2 (goal-tree true status S1): 836 -> 843 — 7 added on eval_done_when: unread read as open; the verdict order trying open first; abandoned read as met; the first met ref returning early; a row in fates read as met past _blocker; the reader replaced by a bare unpacking; the none guard widened to every falsy value. None retired, none re-bound. ⟳ 2026-12-19 explain wave 2 Task 5b: 836 unchanged — one re-targeted (goal-tree loads the vocabulary by path, a second module object), killed by "a binding through backlog_status reaches the page parser and goal-tree's reader". ⟳ 2026-12-16 backlog #982 r3 fold: 835 -> 836 — 1 added (CX-H1: list_checkouts skipping a checkout at a recorded archive path whatever its HEAD); none retired; 3 re-bound to the identity-matching skip (the main-checkout skip, the recorded-move skip, the archive-directory skip), same intent; each killed by hand by its named case on a copy. ⟳ 2026-12-16 backlog #982 r1 fold: 834 -> 835 — 2 added (r1 CX-H3: every checkout under the archive DIRECTORY skipped, recorded or not; r1 CL-L2: an archiver that cannot be imported raises), 1 retired (the bare-prefix sibling: the skip no longer matches a directory), 1 re-bound (a checkout inside the archive listed -> a checkout the archiver RECORDED moving listed, same intent); each killed by hand by its named case on a copy. ⟳ 2026-12-16 backlog #982: 832 -> 834 — 2 added: a checkout inside the archive listed (and measured); the archive matched as a bare prefix (a sibling named like it dropped). None retired, none re-anchored; each killed by hand by its named case on a copy. ⟳ 2026-12-16 merge: 783 at the merge base + 42 (backlog #970, its folds r1-r2) + 7 (backlog #471 S2 Task 5: needs_owner falling back to the marker and the shared backlog_status module)
    # ⟳ 2026-10-22, the work-lines backfill: one entry per decision branch of the replay (the
    # sentinel rule, the Stop-hook clear, unreadable output, other checkouts, overlap, banners,
    # the birth check, the dry run, mtime, the last-plan fingerprint, CANNOT RUN).
    # ⟳ same day, the owner's option A for banners: 25 -> 33 — both clear sites remember the
    # plan they cleared, a fresh start is no clear, the banner must name EXACTLY that plan, an
    # ARMED parent is never overridden, the `banner` label, the banner's own time, and --write.
    # ⟳ same day, review round 1 fold: 33 -> 48 — loops and reserved words, sentinel writes in
    # command order, checkouts attributed separately, live banners only, an UNKNOWN start, the
    # checkpoints (status, reads, the Clearing message, an inferred --finish), and atomic --write.
    # ⟳ same day, review round 2 (the allow-list): 48 -> 53 — three entries retired with the read
    # checkpoints and the heredoc detector they guarded; three more retired as EQUIVALENT under
    # the allow-list (an unstripped `do` is itself opaque; `/dev/null` and sed's script operand
    # reach no sentinel either way — measured: each survived with the suite green); twelve added.
    # ⟳ same day, round 3 (the reviewed-code line): 53 -> 62 — four allow-list entries rebound
    # onto SAFE / tracked-script code; nine added for the tracked-script rule, a tracked NAME
    # outside scripts/, heredoc-fed interpreters, git clean/stash, sort -o, uniq's output,
    # export, and `$P`. (A tenth, `-c` read as a path, was EQUIVALENT — measured surviving: a
    # flag never resolves to `<checkout>/scripts/<tracked>.py` — and was not kept.)
    # ⟳ same day, round 4 (inline code INSPECTED): 62 -> 76 — two rebound onto the inspected
    # interpreter branch; fourteen added: the token list, an unterminated body, `Path(` writes,
    # computed vs literal `open()` paths, a `$` in `-c`, both clean inline shapes, interpreter
    # flags, heredoc order, `timeout`, `pwd`, `find -delete/-exec`, `mktemp` under `.claude/`.
    # ⟳ same day, round 5 (the premise: an accident NAMES the sentinel, a plan tool, or a
    # whole-tree delete): 76 -> 78 — three entries RETIRED WITH THE CHECKS THEY GUARDED (`Path(`
    # write methods, `open()` to a computed path, `open()` to a literal path); the token-list
    # entry rebound; five added, one per remaining token and one pinning `subprocess` OFF it.
    # ⟳ same day, round-3 (Claude) fold: 78 -> 90 — background and long-running commands
    # hold their windows (the window itself, a background end, completion records, TaskStop, a
    # shell `&` to the session's end, the foreground stream exemption, pipeline-scoped `&`),
    # hookless sessions clear nothing, hook-attachment evidence, comments, `export`, `nohup`.
    # ⟳ 2026-10-23, round-4 (Codex) fold: 90 -> 101 — five entries rebound onto the session-
    # keyed END and Stop-evidence code; twelve added: Stop-hook-only evidence grouped by session,
    # terminal statuses, quoted notices, the queue-operation and queued_command forms, the
    # tool-use-id match, END after START, a failed TaskStop, auto-backgrounded results, and a
    # foreground command with no result.
    # ⟳ 2026-10-23, round-5 (Claude) fold: 101 -> 107 — a task's END found across sessions by
    # its tool-use id, the session-id grouping, the real tick count and "all ticked", and the
    # --backup copy (content and mtimes). The backup's exists-refusal has no entry: removing it
    # still refuses, through copytree's own FileExistsError (measured equivalent).
    # ⟳ 2026-10-23, round-6 (Codex) fold: 107 -> 108 — ONE entry RETIRED WITH THE CODE it
    # guarded (the cross-session tool-use-id END match, removed as thrashing's answer); four
    # rebound onto the simplified lookup and the per-form notice rule; two added for the
    # one-notice user-message rule.
    "scripts/backfill-work-lines.py": 109,  # ⟳ 2026-12-23 backlog #999 Task 7: 108 -> 109 — the replay's copy of begin-plan's flags missing the two new ones.
    # ⟳ 2026-11-03, backlog #470: 25 -> 28. goal-card id, qualified backlog chip, PR link (+3).
    # ⟳ 2026-11-03, backlog #470 review round 1: 28 -> 29. a chip naming a missing row is marked text (+1).
    # ⟳ 2026-11-24, goal node tree Task 8: 29 -> 32. goal_nodes' two terms severed singly, and the
    # refusal of a document anchored to no current node (+3).
    # ⟳ 2026-11-28, goal node tree Task 21 (G8): 36 -> 39. A card heading drops its /features or /goal-tree link,
    # and a bare card's one line loses both (+3).
    # ⟳ 2026-11-29, goal node tree S4 r1 fold (M1): 39 -> 41. `done:` and `was:` each keep a node off the bare line.
    # ⟳ 2026-12-09, backlog #886: 41 -> 42. The fragment opens with a plain <title>, no regenerated mark (+1).
    # explain wave 2 plan Task 9 (cut F′): 47 -> 48. parse_roots pointed back at the generator instead of the data file (+1).
    # explain-w2-t9 r1 fold: 48 -> 49. A depends key judged by isdigit again (+1, r1 CX-M2); the Task 9 entry RE-BOUND
    # from the DATA path to load_roots_data returning the generator's literals (r1 CL-L3).
    # explain-w2-t9 r2 fold: 49 -> 51. _loads lets a non-refusal raise escape again (+1, r2 CL2-M1); behaviour 9's
    # scan stops catching a `.ROOTS` / `.DEPENDS` attribute read (+1, r2 CL2-L1).
    # 2026-12-28, backlog #1092: 51 -> 53. A ~ in --out, and one in --fragment-only, taken as a folder name.
    # 2027-01-01, backlog #1147: 53 -> 69. The page root, --print-out, the absent data file, the private folder and the
    # first-page retry.
    # 2027-01-01, backlog #1147, review round 1: 69 -> 72. The fragment named when the second rename fails (two), and a
    # composer that will not load when it is asked for the page root.
    # 2027-01-01, backlog #1147, review round 2: 72 -> 74. A build that removes another file of its folder, and a folder
    # with the page's name told as a page that was kept.
    # 2027-01-01, backlog #1147, backlog #1158, explain wave 5 Task 3: 74 -> 94. The words for what was not read (a record,
    # a status line, a header, a commit), and which of two commits with one number is shown.
    # 2027-01-02, backlog #1147, backlog #1161, architecture review of the page writer: 94 -> 93. A failed build's line no
    # longer looks at the disk, so the two mutations of that look are gone; one that brings the look back is added.
    # 2027-01-02, backlog #1147, explain wave 5 Task 3, review round 1: 93 -> 95. A git that fails, and one that cannot be
    # started, told as a branch with no commit.
    "scripts/gen-goals-page.py": 95,
    # ⟳ 2026-09-19, the feature hub. TEN. ⚠ The plan assumed this file would need the
    # `NO-MUTATIONS:` escape instead — "it renders; it decides nothing" — and that was wrong on
    # its own terms: seven of the ten revert a DECISION the renderer makes (which band a fragment
    # lands in, whether a `####` node is nested or duplicated, whether the build time is read from
    # the clock), and the tenth guards `sev_glyphs`, which earned a mutation only after review
    # round 1 found its "derived" comment sitting above a hand-written literal. A renderer that
    # decides nothing is a claim worth testing before it is used to skip coverage.
    # ⟳ 2026-10-27, backlog #381 — 10 -> 15. Five on the per-tag match: the raw cell read as one
    # tag, the first tag only, un-normalised `areas:`, a row listed once per tag, and `collect`
    # bypassing `match_rows` at its CALL SITE.
    # ⟳ 2026-11-03, backlog #470 review round 1: 15 -> 16. a linked row's text keeps its keys as text,
    # so no `<a>` nests in the row's `<a>` (+1).
    # ⟳ 2026-11-23, PR #624 (features tree index), rounds 1-2: 16 -> 43. Round 1 +21 (ids, the hash
    # handler RUN, gap counts read back from the markup); round 2 +6: a card id's reserved prefix
    # and the stub's first-wins id rule (R2-1), and the band rows compared by identity (R2-2, four).
    # ⟳ 2026-11-24, node-tree plan Task 4: 43 -> 53. Five index mutations REBOUND to the recursive
    # `group_tree`/`render_index` (none deleted); +10: both recursions' depth bound, the orphan,
    # the trunk's link and card, the stateless badge and note, the no-area sentence, and inheritance
    # (an ancestor's area, and the walk past the parent).
    # ⟳ 2026-11-24, goal node tree S1 review r1: 53 -> 54 — a slugged trunk keyed by its display
    # text (Codex High 1 = Claude F1). Three entries were REBOUND onto the rewritten `group_tree` (the
    # orphan, and the two `####` nesting ones, which had named its deleted `entries` local).
    # ⟳ 2026-11-24, goal node tree S1 review r2: 54 -> 58 — slugless trunks keep file order (Codex
    # Medium): merged by heading text again, a slugless trunk joining a slugged one of the same text,
    # the trunk-text clause dropped, and the control (a group per parentless node). The orphan entry
    # was REBOUND onto the rewritten `here =` line (not in the +4).
    # ⟳ 2026-11-24, goal node tree S1 review r3: 58 -> 59 — the plain `continue` orphan mutant is
    # back (Claude F1): it crashed the suite on a `str.index` before the orphan case ran; read through
    # `index_shape`, the case now FAILS and the mutant is attributed. The narrow r2 entry stays.
    # ⟳ 2026-11-28, goal node tree Task 21 (G8): 68 -> 70. A card heading drops its /goals or /goal-tree link (+2).
    # ⟳ 2026-11-29, goal node tree S4 r1 fold (C1): 70 -> 71. A subtree total reading the shared half (+1); the
    # distinct-row entry re-bound to the primary-only line, same intent.
    # ⟳ 2026-12-02, backlog #768: 93 -> 95. open_rows_by_node counting the whole band, or losing the glyphs (+2).
    # r1 fold: 95 -> 98 — an unread line dropped, an Items-less backlog read as zero, a no-area node read as [] (+3);
    # the whole-band and no-area-index entries re-bound to the moved lines (`claims_no_area`), same intent.
    # ⟳ 2026-12-09, backlog #886: 98 -> 99. The fragment opens with a plain <title>, no regenerated mark (+1).
    # ⟳ 2026-12-15, backlog #471 S2 Task 5: 99 -> 101. two new — a needs-you row counted closed in the band, and the open-gap count reading `state == done` so a pending row that reads closed counts open; each killed by case 5.6's title.
    # 2026-12-26, explain wave 3 Task 2 (cut J): 101 -> 108. The page root ignored, --print-out that builds, the root
    # made too early or never, --fragment-only stopped by a root it does not use; and from review round 1, the composer
    # run from another folder, and an unwired page built anyway.
    # 2026-12-26, explain wave 3 Task 3 (cut K): 108 -> 119. A page with its Ask tray replaced by one without, a
    # half-made page not looked at, the private folder in the wrong place or left behind, the page renamed first, and a
    # first build that does not say what to copy.
    # 2026-12-26, explain wave 3 Task 4 (cut M): 124 -> 126. The page built outside `only_pages`; a page written
    # elsewhere linked by the page root. Then 128, from its review: the links limited only when the root is set; a page
    # whose symlink leaves the root taken as there. Then 129: one whose symlink ends at a file that is no page.
    # 2026-12-27, explain wave 3 checkers Task 5 (cut N): 129 -> 137. The cases about this repository's own tree told apart
    # from the others and named whole, a case's own project, and the suite's exit code.
    # 2026-12-28, backlog #1100: 137 -> 139. A count and the no-area sentence shown together; the band clause of that sentence.
    # 2026-12-28, backlog #1092: 139 -> 140. The entry for a ~ in --out or --fragment-only is now one for each option.
    # 2026-12-30, backlog #1089: 140 -> 141. The number of commits shown, against the number the note gives.
    # 2026-12-30, backlog #1115: 141 -> 144. The copy command is a plain cp; what a copy does not repair: a build in a page
    # runner's clone, and a folder in the file's place.
    "scripts/gen-features-page.py": 148,  # 2026-12-31 explain-w4-t13 and small-defects-1127 joined: 145 and 147 from 144 -> 148. 2026-12-31 144 -> 145 (backlog #1115, explain wave 4 Task 13 round 1: +1, the pages a caller names). 2026-12-31 backlog #1136: 145 -> 147 - a docs folder that cannot be read, or written. 2026-12-31 backlog #1136: 144 -> 145 - a file in the place of the docs folder.
    # ⟳ 2026-09-10, backlog #110 review round 4. A SEED, not a full manifest, and the reason is
    # measured: `gen-backlog-page.py` is 3,000 lines with 160 cases and had ZERO mutations, so
    # `--mutate .` never touched it and no machine had ever asked whether any of those cases could
    # go red. Four review rounds each found a fresh crop of unfalsifiable ones — 1, then 9, then 8,
    # then 15 — every one found by a human reading, none by CI. These five revert THAT BRANCH'S OWN
    # fixes: the report gate narrowing below the read gate (#110's defect verbatim), the unread list
    # being emptied behind two source-shape proxies, half the drift qualification, the ⚠ prefix the
    # Refresh button collects, and the delimiter cell's end anchor. Five that can only rise beats
    # zero; the rest is its own slice.
    # ⟳ 2026-10-27, backlog #381 — 5 -> 15. Ten on the Bundle-cell grammar this file now owns for
    # three readers: a group dropped, the comma separator, normalisation, de-duplication, the
    # malformed cell dropped and its drift note lost, nearest-vs-first claim, a bare prefix taken
    # for a family, the filter's per-tag count and the card's per-tag chips.
    # ⟳ 2026-10-27, backlog #381 r1 — 15 -> 16: a `|` inside a tag group accepted again (Codex M1).
    # The comma entry was RETARGETED onto a substring of the rewritten `TAG_CELL` line, not added.
    # ⟳ 2026-10-27, backlog #381 r2 — 16 -> 18: the table-header SCHEMA check dropped, and loosened to
    # width only (Codex X1, a `Bundel` header that emptied every row's tags).
    # ⟳ 2026-10-27, backlog #381 r4 — 18 -> 20: the block-header check dropped, and any non-`#`
    # header accepted as a legend (Codex X1, a `| No |` table whose row master's gate saw).
    # ⟳ 2026-10-27, backlog #381 DEFER probes — 20 -> 21: an empty tag group dropped in silence.
    # ⟳ 2026-10-28, backlog #394 (one kind per row, explicit parents): 21 -> 33 — the marker's grammar
    # (unknown kind, `kind:` first, parent shape, must END the cell, one marker), missing kinds
    # reported, the three parent refusals, the marker stripped from the text, the card's kind, and
    # parse reading it.
    # ⟳ 2026-11-03, backlog #470: 64 -> 65. the word diff keeps a key whole (+1).
    # ⟳ 2026-11-03, backlog #470 review round 1: 65 -> 67. publish_rows: the rows that exist, and its warning (+2).
    # ⟳ 2026-11-20, agenda-row-state r1 C2: 77 -> 81. `status_closed` — any ✅ closes, the Item-cell ✅ exemption,
    # ⏳ as an open marker, and parse using the rule (+4).
    # ⟳ 2026-11-20, agenda-row-state r2 Codex m1: 81 -> 84. A ✅ before a capitalised closing word closes the row —
    # the clause removed, read in any case, and without its word boundary (+3).
    # ⟳ 2026-11-20, agenda-row-state r3 (Phase 6, backlog-closed-rule): 84 -> 82. The r2 closing-word clause is
    # REVERTED with its three entries (-3); only the FIRST status mark is state — the last mark read instead (+1).
    # PR #637 r3 F3: +1 — `node_slugs` returning proposed nodes again, so an `epic:` may name one: 84 -> 85.
    # ⟳ 2026-12-09, backlog #886: 85 -> 86. The fragment opens with a plain <title>, no regenerated mark (+1).
    # ⟳ 2026-12-12, backlog #475 S2 Task 3: 86 -> 90. attach_explainers kind-blind (3.9); the explained element
    # moved inside <details> (3.8); the unplaced sentence dropped (3.6); EXPLAINED_RULE emitted unconditionally (3.1).
    # ⟳ 2026-12-15, backlog #471 S2 Task 3: 90 -> 91. `parse`'s pending test reads `num in _BS.PENDING` instead of
    # calling `_BS.is_pending`, so EVERY_ROW, where every row is pending, is not honoured (3.25).
    # ⟳ 2026-12-15, backlog #471 S2 Task 5: 91 -> 97. six new — data-state from `closed`, `parked` shown closed, stateShown from a literal list, the page's filter by equality, the counts from `sev`, the undecided badge on a worded row; killed by cases 5.1/5.2/5.3/5.14 on a copy by the worktree procedure (the full manifest does not fit locally). Two re-bound to the moved lines (the Status cell's prose; `parse`'s pending read), same intent.
    # ⟳ 2026-12-15, backlog #471 S2 Task 6: 97 -> 106. nine new — the membership test accepting any word (6.2), the
    # token lower-cased (6.3), an empty token defaulting to open (6.4), parked closed (6.7), a literal tuple for
    # `_BS.STATUSES` (6.8), the pending test removed and moved after the word test (6.10), PENDING captured at import
    # and is_pending reading the number only (6.11); each killed by its named case.
    # ⟳ 2026-12-15, status-s2 r1 fold: 106 -> 107. the page's closed set a literal bound once instead of `_BS.CLOSED`
    # read at call time (Claude L4); killed by "the state filter reads the closed set at call time". Two re-bound to
    # `shown_closed()`, same intent.
    # ⟳ 2026-12-19, explain wave 2 Task 5b: 107 -> 108. the reader imports the old status module again; killed by
    # "the generator's text does not name the old status module".
    # ⟳ 2026-12-19, explain wave 2 Task 5c: 108 -> 109. the generator loads the page-link checker again; killed by
    # "the generator's text does not name the page-link checker".
    # ⟳ 2026-12-20, explain wave 2 Task 7 (cut E): 109 -> 108. The three node_slugs mutants left with node_slugs (two
    # moved to the features checker's manifest, the proposed-node one already held there); +2: the features checker's
    # load restored (spec w2-closure), killed by behaviours 1 and 2; the epic clause run with no anchor set, killed by
    # behaviours 2 and 4.
    # ⟳ 2026-12-20, explain wave 2 Task 8: 108 -> 111. The data file's loader: a parse error read as empty content,
    # killed by behaviour 4; the version check skipped, killed by behaviour 9; an unknown key accepted, killed by
    # behaviour 6. ⟳ 2026-12-20, its r1 fold: 111 -> 116. A repeated JSON key accepted, killed by r1 R1; a row key
    # with a leading zero or row 0 accepted, killed by r1 R2; the row key's length bound dropped, killed by r1 R3; the
    # RecursionError catch dropped, killed by r1 R4; the loader returning a row-keyed field in reversed order, killed
    # by behaviour 1 (now order-aware). ⟳ 2026-12-20, its r3 fold: 116 -> 122. The RecursionError catch widened back
    # over the shape walk, killed by r3 R1; the quoting helper never truncating, killed by r3 R2; a member checked only
    # for being an int, and a repeated member accepted, both killed by r3 R4; a non-UTF-8 key, and a non-UTF-8 string
    # value, accepted, both killed by r3 R5.
    # ⟳ 2026-12-20, explain wave 2 Task 10 (cut F): 122 -> 130. main shipping this repository's data whatever DATA
    # names, and build rendering no rows, both killed by Task 10 behaviour 3; main pointing the loader at an absent
    # file, and build dropping one group, both killed by behaviour 3's control; the module reading the data file at
    # import, killed by behaviour 5; dep_rank, a card's dependency box and the drift notes each reading the data
    # file instead of the content handed to them, all three killed by the "reads the content it is HANDED" case.
    # No entry deleted: three expects follow two renamed Task 8 cases.
    # ⟳ 2026-12-20, its r1 fold: 130 -> 132. main dropping the one line that says the data file was absent, and the
    # loader skipping its dangling-symlink check, each killed by its r1 CL-M2 case.
    # ⟳ 2026-12-20, explain wave 2 Task 11 (cut G): 132 -> 135. DEFAULT_OUT restored at main's one call site, killed
    # by Task 11 behaviour 1; main's mkdir dropped, killed by behaviour 4b; --print-out printing <HOME>/explainers
    # instead of the path a run writes, killed by behaviour 6's generator half. None retired, none re-anchored.
    # ⟳ 2026-12-21, explain wave 2 Task 12 (cut H): 135 -> 139. The no-backlog refusal deleted, killed by Task 12
    # behaviour 1; the refusal naming the path but not the template, killed by behaviour 1; the seed remedy dropped,
    # killed by behaviour 8; the template gaining a warning (on the copy behaviour 6 stages — a mutation edits only
    # this file), killed by behaviour 6. None retired.
    # ⟳ 2026-12-21, its r1 fold: 139 -> 142. The backlog's one reader decoding with errors="replace", killed by the
    # r1 CX-M1 bad-byte-in-a-row case; the reader catching only IsADirectoryError, killed by the r1 CX-M1 mode-000
    # case; the composer load catching only ImportError, killed by both r1 CL-M1 cases. The deleted-refusal mutation
    # was re-anchored onto `read_backlog` (backlog_refusal was renamed). The hook's rc-keyed hint (r1 CL-L3) has its
    # case but no mutation: a manifest here edits only its own script, never `.claude/hooks/`.
    # ⟳ 2026-12-21, its r3 fold: 142 -> 143. The end-to-end harness dropping its `_seed_names` stub (it then takes
    # the tray arm its comments deny), killed by the r3 LOW-1 no-Ask-tray-arm case.
    # ⟳ 2026-12-22, explain-w2-t13 (plan Task 13, cut I): 143 -> 146. The spec's mutation — the main RUN harness
    # reads this repository's backlog again instead of SAMPLE — killed by the own-backlog case; the NOT RUN names
    # (a tuple) reaching suite_rc, killed by behaviour 8; the NOT RUN guard inverted, killed by behaviour 1.
    # ⟳ 2026-12-22, its r1 fold: 146 -> 148. `_main_with_data` not planting SAMPLE as BACKLOG, killed by the r1 CL-M1
    # own-backlog case; the trayless page cut short after its cards, killed by the restored size floor.
    # ⟳ 2026-12-24, backlog #1045: 148 -> 150. A version the batch read does not answer skipped instead of asked of
    # `git show`, and a batch answer cut short taken for the whole file, each killed by its own #1045 case.
    # Its r1 fold: 150 -> 154. The byte after a batch answer unchecked, the batch still read after an answer of the
    # wrong shape, any object type taken for the file, and the working copy added when it equals the last commit.
    # Its r2 fold: 154 -> 156. An answer taken without checking which object it names, and the batch no longer read
    # after a missing answer for the object asked for.
    # 2026-12-26, explain wave 3 Task 3 (cut K): 156 -> 157. The first-page retry made for any failure (+1).
    # 2026-12-27, backlog #1085: 157 -> 158. A ~ in --out left unexpanded (+1).
    "scripts/gen-backlog-page.py": 162,  # 2027-01-01 backlog #1146: 159 -> 162 - the suite's folder with a space; the path read whole, at a space and at a bracket. 2026-12-31 158 -> 159 (backlog #1115, explain wave 4 Task 13 round 1: +1, a refused status word's remedy).
    # ⟳ 2026-09-10, backlog #106. This file had NO manifest while composing every page the
    # reader ever sees, and the cost was measurable rather than theoretical: it grew each page
    # by 1,515 bytes on every recompose until `goals.html` was 95.5% duplicate bytes and
    # `backlog-table.html` stood at composition generation 872. Eight entries, one per clause
    # the fix decides. THREE are on wiring rather than logic — `main` passing `exclude`, the
    # end marker being written, and the begin marker being read with `rfind` — because the
    # extraction rules can each be perfectly correct and never reached.
    # ⟳ r1 Codex Medium: 8 -> 10. A page-specific `#tray …` override was migrating INTO the
    # tray region and freezing there for every page later composed from it; the second entry
    # guards the fix's own failure mode, which is subtracting the tray away entirely.
    # ⟳ 2026-10-18, the r5 fold: 19 -> 20. The composer's resting place for the bar moved
    # from the END of <body> to under the title, which is the line that CAUSED backlog #300
    # (y=6445 of 6475). `place_bar` being unit-correct proves nothing about this path, so
    # the entry severs the CALL SITE — the between-two-tested-pieces gap, measured here
    # three times before.
    # ⟳ 2026-10-19, the r8 fold: 22 -> 25. THREE, all the ambient-assertion SWEEP r7 did
    # not do: `:where(` occurs four times in SHIM (two inside its own comments),
    # `html { --rule:` twice (light and dark), and `chrome-theme` four times across the
    # suite's strings while the subject is the BINDING call.
    # ⟳ 2026-10-19: 25 -> 26. `compose.title` — same shape as above: varied in the source
    # text, unwitnessed by any case, so a caller asking for "Quarterly review" would have
    # got "T" with every gate passing.
    # ⟳ 2026-10-27: 27 -> 35, backlog #376 — the text-style switcher by default: one entry per
    # clause of the wrap (supplied, not nested, only with a switcher), of the decision to add it,
    # and of the `--em` refusal (called, reads @media, ground-keyed, fails closed on zero blocks).
    # ⟳ 2026-10-27, r1 fold: 35 -> 49 — the palette reader became a CLOSED GRAMMAR with a value
    # check; one entry per rule of it (three earlier entries retargeted onto the new code).
    # ⟳ 2026-10-27, r2 REDESIGN. The grammar became a strict FORMAT lint: 6 entries
    # RETIRED WITH THEIR SUBJECT — merging, the root-prefix match, the `:where`/`@layer`/compound
    # branches (one canonical-block rule now), and "@media is skipped", which can no longer fail
    # open because a token declared outside a canonical block is refused as stray. 5 added
    # (whitespace normalisation, !important, the page ground, both tokens per block, the
    # per-state shim pair), then 1 for `themed`; 8 retargeted onto the new code. Net 49 -> 49.
    # ⟳ 2026-10-27, r3 SPLIT (thrashing → architecture-review-2026-10-27-em-guard): 49 -> 45.
    # The per-state model, the var() chain, `!important`-as-its-own-rule and the page-ground
    # rule are REMOVED, so 6 entries are RETIRED WITH THEIR SUBJECT (per-state, `themed`, the
    # var-chain follow, the hex gate before contrast, `!important`, the ground). 2 added for
    # the literal-colour rule (prefix match, a var() admitted); 3 retargeted onto the new code.
    # ⟳ 2026-11-03, backlog #470 review round 2: 45 -> 46 — the tray markup is lifted CLOSED (a composed
    # page left `#tray` open at `</body>`, outside the page subset).
    # ⟳ 2026-11-11, backlog #603: 46 -> 58 — the decision tags (numbering, placement, the answered
    # state and its escaping, the derived counter, its link and colour, its place under the title,
    # the call site, the stylesheet's gating, and both theme halves of the tag colours).
    # ⟳ 2026-11-11, backlog #603 review round 1: 58 -> 77 — the refusals (inside an unrendered
    # element, hidden/inert, ON a table row/option/raw-text/void element, the refusal itself, the
    # ancestor stack's pop), the raw-text list that makes 3.12 parse like 3.14, `<details>` opened,
    # the id collision, the label, `text-transform: none`, and the r1 survivors (first open, the
    # answered count, whitespace-only, the position guard, OS-dark values, answered colour, contrast x2).
    # Three 603 entries retargeted onto the rewritten loop.
    # ⟳ 2026-11-11, backlog #603 review round 2: 77 -> 86 — the <details> auto-open REMOVED (its
    # mutation with it) and replaced by a refusal (on, inside, deeper, the first-summary exemption,
    # a second summary), the implicit </p> (the call, the scope boundary, the formatting guard), and
    # the contrast instrument refusing what it cannot evaluate (alpha, a hex prefix, Codex 4's 00).
    # ⟳ 2026-11-11, backlog #603 review round 3: 86 -> 94 — the r3 Claude survivors pinned (the
    # formatting check's `hidden`, `object` as a p scope stop, `li`/`hr`/`h2` closing a p) and the
    # SVG/MathML refusal (on, inside, and `svg`/`math` as p scope stops).
    # ⟳ 2026-11-24, PR #628 (decision buttons) review round 2: 94 -> 98 — the sent-state key's full-
    # question hash and its occurrence disambiguator, the question excluding the tray's ask button,
    # and a heading decision's box placed AFTER the heading (Codex r2 findings 1-3).
    # ⟳ 2026-11-24, PR #628 review round 3: 98 -> 102 — occurrences counted over done tags too, a done tag's
    # ANSWERED tail stripped from its key, a done decision's key forgotten at load, `change` not forgetting
    # (Claude r3 F1, F2, F4).
    # ⟳ 2026-11-24, PR #628 review round 4: 102 -> 104 — twins are REFUSED at compose time, so the two
    # mutations on the occurrence suffix are retired (-2) and four added: the refusal, a <button>'s text
    # in the question, a suffix put back on the key, the script on an all-done page (Codex r4 BLOCKER, Minor).
    # ⟳ 2026-11-24, PR #628 review round 5: 104 -> 110 — the page checks its own keys for duplicates (the
    # check removed; a duplicate card still given buttons; a done duplicate shown no error) and the scan reads
    # the question as the browser does (U+FEFF, .askbtn/.ex-pick, <template>) (Claude r5 F1 BLOCKER).
    # ⟳ 2026-11-24, backlog #727 (owner 18:39, declared decision choices): 110 -> 117 — the card ignores its
    # choices, the rec is unmarked, the tag never carries the list, the list is not whitespace-folded, and a
    # duplicate / an unlisted rec / a single choice is accepted.
    # 2026-12-26, explain wave 3 Task 3 (cut K): 219 -> 221. `seed_retry` answers any failure, or names a missing seed
    # page (+2).
    "scripts/brief-compose.py": 222,  # 2026-12-31 221 -> 222 (backlog #1115, explain wave 4 Task 13 round 1: +1, the note about a missing seed page). ⟳ backlog #1069: 211 -> 219 (a composed page always gets a text column: its own if it marks one, else the composer's). ⟳ 2026-12-24 209 -> 211 (backlog #959 r2 fold: the replaced page's type outside its head not asked for; any stray declaration of it refused). ⟳ 2026-12-24 207 -> 209 (r1 fold: the whole fragment taken as the head; only the < of a title escaped). ⟳ 2026-12-24 206 -> 207 (backlog #958: the title unescaped). ⟳ 2026-12-13 201 -> 206 (backlog #814 part 2: main never draws the historical banner; draws it into the copied fragment too; draws it only on topic pages; draws it below the subject line; composes a refused mark). ⟳ 2026-12-12 200 -> 201 (backlog #475 S1 review r1, R1-CL-M1: main draws a PR subject with no origin, `origin_repo(repo)` -> None; the "drawn content written to the fragment copy" entry re-anchored from the pre-existing `frag_out.write_text` line onto the slice's own `drawn = (` line, same intent, R1-CX-L2). ⟳ 2026-12-12 196 -> 200 (backlog #475 Task 2b: the backlog arm draws nothing; the node linked to /features; a None href drawn as a link; the drawn content written to the fragment copy). ⟳ 2026-12-12 191 -> 196 (backlog #475 Task 2: a topic with no subject composes; a refused subject composes; a walkthrough's subject accepted; an untyped fragment's subject accepted; the head-placement check removed). ⟳ 2026-12-10 187 -> 191 (backlog #918 review r1: an unreadable newest page blamed on the seed page; a newest page with an incomplete tray blamed on the fragment, or not named; a refusal of page and fragment together that does not name the page). ⟳ 2026-12-10 183 -> 187 (backlog #918: a newest page that is not UTF-8 not named, or blamed on the fragment; a shipped-seed case with no NOT RUN name, or not named, outside this repository). ⟳ 2026-12-10 173 -> 183 (backlog #783 F2, review r1: a broken seed file aborting the suite at each of four reads, or escaping the seed check undecoded; a case's reason dropped by the caller, the recorder, the printer, or not folded; a digit-led name taken as dated; three entries re-anchored, same intent). ⟳ 2026-12-10 165 -> 173 (backlog #787: the seed and its fragment looked up in REPO; backlog #783 F2: an undated page picked, a refusal and a missing fragment escaping, the --reship-seed hint and the detail line dropped; F3: "create it" again; two older entries re-anchored, same intent). ⟳ 2026-12-09 164 -> 165 (comp-suite S3 r2 fold: 1 new — CL2-L4 the send's re-read drops the page's `?source=local`). ⟳ 2026-12-09 160 -> 164 (comp-suite S3 r1 fold: 4 new — X-H2 a failed re-read sends anyway; X-H3 the re-read answer ignored; X-H3/CL-L4 no re-read at the send; CL-L5 never says the server is stale; the open-test-inverted mutation re-bound to the rewritten gate, same intent); 158 -> 160 (comprehensibility suite Task 9: the walkthrough send gate's open test inverted; compose never splices the gate; the r4 "pick script ships only while a decision is open" mutation re-anchored onto the `if decisions:` + `_gate` lines, same intent); 150 -> 158 (comprehensibility suite Task 8, Q4-A: the untyped refusal dropped; the name ignores the type; compose adds its own page-type meta; walks not required; walks checked against the cwd; any --out admits untyped; a generated slug with no --out; the replaced page's type not read); 149 -> 150 (backlog #847 Phase 6 redesign: `--exclude` ignored, `main` skipping only `--out`; the main-passes-exclude mutation re-bound to the new call, same intent); 140 -> 149 (explain wave 1 S6 review r2, backlog #762: the seed compared as whole-page bytes to what the composer emits, so an extractor change goes red; a project page root reached through a symlink refused, lexically, and created only after the page composes; --reship-seed); 137 -> 140 (explain wave 1 S6 review r1, backlog #762: the seed checked against the tray this composer emits, not itself; a fresh project's docs/explainers created and a typo still refused; the real half keyed on the shipping map); 133 -> 137 (explain wave 1 S6 plan Task 10, backlog #762: the page root read from EXPLAINER_SERVE_ROOT, the seed remedy, the seed current, target 16: served_root ignores the variable; either refusal drops the remedy; a tray change the seed is not rebuilt for); 130 -> 133 (explain wave 1 S6 plan Task 9, backlog #762: the repo-reading cases split into a fixture half that always runs and a real half that is NOT RUN outside this tree)
    # ⟳ 2026-09-10. A guard created and manifested in ONE commit — `check-ratchet-contract` flagged
    # it `[R4_no_mutation_manifest]` the moment it hit disk, which is the ratchet doing its job. Six
    # entries, one per clause it decides, plus the fail-open path: a guard whose CANNOT-RUN branch
    # returns empty instead of raising is the failure this repo counts as worse than a red.
    "scripts/check-selection-card.py": 13,
    # ⟳ 2026-09-11: backlog #90's grouping policy gets its guard, and the guard gets its
    # manifest in the SAME commit — a policy guard with no mutations is a rule nothing
    # checks back, which is the shape `check-ratchet-contract` refuses by name (R4).
    "scripts/check-group-claims.py": 14,  # 13 -> 14 (explain-w2-t9 r1 fold: members' type check skipped, r1 CX-M1; the Task 9 entry re-bound to load_groups returning the generator's GROUPS, r1 CL-L3); 12 -> 13 (explain wave 2 Task 9: load_groups pointed back at the generator); 11 -> 12 (backlog #798); 12 -> 12 (backlog #471 Task 4: -1 anchored in the deleted row reader, +1 the raw-split Status read)

    # ⟳ 2026-11-03, backlog #470: 14 -> 23. key_link / link_keys / link_html: nine new decision
    # lines, incl. the PR-without-repo mutation MOVED here from goal-tree.json.
    # ⟳ 2026-11-03, backlog #470 review round 1: 23 -> 36. link_html rebuilt on ONE html.parser tokenizer
    # (stack across comments, exempt set, closing, the marked class, in_a, the open-at-end report,
    # decoding, the raw tail), missing rows (no link, marked, scan's branch), the g- goal id,
    # render_unlinked (+13).
    # ⟳ 2026-11-03, backlog #470 review round 2: 36 -> 72. The SUPPORTED SUBSET (`subset_problems`): one
    # entry per rule — token spans, the strict stack, void and foreign self-closing, every implied end
    # tag modelled, raw text / RCDATA, table and select, comments, declarations, `;`-less references,
    # the 3.12 AssertionError wrap, and link_html's refusal (+34); the real exempt stack (r2 5b) and the
    # `;`-terminated decode piece (r2 7) (+2). Two rules only 3.12's parser reaches are driven on either
    # Python by making the parser behave as 3.12's (the RCDATA set emptied; an AssertionError raised).
    # ⟳ 2026-11-03, backlog #470 review round 3: 72 -> 79. A URL ending in half a reference (F1, +2), no link
    # of any kind inside a link's text (F2 and its property, +2), the whole p-closer set, HTML whitespace
    # and the button-scope list (F3, +3). The table-text anchor rebound to `x.strip(ASCII_WHITESPACE)`.
    # ⟳ 2026-11-23, PR #624 review round 2: 79 -> 80. The `feature` kind of `key_link` targeted the prefixed
    # card id (`feature_id`), so a feature link names the card and never the page chrome (+1).
    # ⟳ 2026-11-28, goal node tree Task 17: 80 -> 85. The `node` kind's view membership, the shared
    # `goal-` id prefix, and `second_ids`' former-slug loop, bare id and chrome-collision filter (+5).
    # ⟳ 2026-11-28, goal node tree Task 21 (G8): 85 -> 87. The retired `goal` and `feature` kinds coming back,
    # each killed by "key_link: goal and feature are gone" (+2); the two entries that drove the retired kinds
    # re-bound to the old ids they test (`goal_id`, `feature_id`, read through `second_ids`), same intent.
    # ⟳ 2026-12-09, comprehensibility suite Task 7 (page types): 87 -> 92. `page_type` accepting two
    # declarations or an unknown type, a commented declaration read, `walks` accepting a `..` segment, and
    # `walk_repo` always returning the fallback (+5).
    # ⟳ 2026-12-09, land-1209b: 92 -> 122. The document-Status grammar moved here from check-goal-status.py, with the
    # 30 entries anchored in it (their history is on that script's pin); each names the same case, which moved too.
    # ⟳ 2026-12-12, backlog #475 Task 1 (explainer subject): 122 -> 131. `subject` accepting two declarations, a
    # commented one, `backlog #05` and `goal:x`; `PR` added to SUBJECT_HOME; `subject_pages` returning every kind,
    # aborting on a refused page, and reading a generated page; `explained_html` writing the title unescaped (+9).
    # ⟳ 2026-12-12, backlog #475 S1 review r1 fold: 131 -> 135. A dangling symlink skipped in silence again; the
    # OSError arm removed; an unreadable page skipped with no note; the subject trimmed with `.strip()` (+4). The
    # generated-name entry re-anchored onto the rewritten skip line, same intent.
    # ⟳ 2026-12-12, backlog #475 S1 review r2 fold (R2-CX-M1): 135 -> 136. The regular-file check dropped, so a FIFO
    # is opened (case 1.17 bounds the read). The generated-name and is_file() entries re-anchored onto the skip line,
    # which no longer carries `path.is_dir()` (the directory test moved after `stat()`), same intent.
    # ⟳ 2026-12-12, backlog #950 + backlog #951 (S2 Task 3 builder): 136 -> 138. The open descriptor's fstat refusal
    # dropped, so a page swapped for a FIFO after the type check is read (case 1.18); the directory skip dropped (case
    # 1.16). The r2 regular-file entry now dies by case 1.17's recorded `_open_page` calls (the FIFO is opened), not
    # by a hang: the fstat refusal would otherwise mask it.
    # ⟳ 2026-12-12, backlog #475 S2 review r1 fold: 138 -> 149. O_NONBLOCK dropped (case 1.18, hangs then released);
    # the descriptor not closed (case 1.19); the fstat refusal reusing the never-opened note (1.18); the page-size cap:
    # its call-site note dropped, raised, lowered (1.20), and `_read_bounded` never refusing, refusing at the limit, or
    # reading unbounded (1.21); no note for a page name key_link will not link (1.22); page_title reading past the
    # head (1.23) (+11). The r2 regular-file entry renamed (it no longer blocks; 1.17 records the open), and the
    # #950 / CL-F4 entries re-pointed at case 1.18's new label, same intent.
    # ⟳ 2026-12-12, backlog #475 S2 review r2 fold: 149 -> 152. page_title not skipping a head <template>'s content,
    # and its template depth never falling (case 1.24); subject_pages reading up to 1 GiB before the cap, Codex r2's
    # mutant (case 1.25, which sees the bytes read through a dup of the page's descriptor) (+3).
    # ⟳ 2026-12-12, page_title Phase 6 redesign (architecture-review-2026-12-12-page-title.md): 152 -> 154. Retired
    # with the head scan they anchored in: the CL-F5 head bound and the two R2-CX-L1 template entries (-3). New: the
    # frame not anchored (`\A` and `match` dropped together, case 1.26), markup in the title (1.27), the <meta>
    # alternative widened to any tag (1.24), references not decoded (1.28), the refused-title note removed (1.30) (+5).
    # ⟳ 2026-12-13, backlog #475 S2 r4 — the pre-committed retreat (*Stop condition* (4)): 154 -> 150. `page_title`
    # and `_TITLE_FRAME` are deleted, so the four frame entries die with them (R3, R4, R2, R5: -4). The R7 note entry
    # is REPLACED by one that reads a `<title>` again in `subject_pages` (case 1.30, rebound: a page is drawn by its
    # file name, never its title); the unescaped entry is rebound onto the file name (case 1.11). Net -4.
    # ⟳ 2026-12-13, backlog #814 part 2: 150 -> 159, the historical mark and banner: two declarations read; the
    # reason untrimmed; the banner unescaped; the banner matched as text; drawn twice; drawn before <body>; drawn
    # before </style>; drawn at the start instead of refused; drawn for a fixed reason. The R1-CL-L3 subject-trim
    # entry re-anchored on its following `_SUBJECT_NUMBERED` line (`historical` now has the same strip line), same intent.
    # ⟳ 2026-12-24, backlog #959: 159 -> 168, the head read token by token: a template let in; an open quote closed;
    # an end tag with attributes missed; a script holding <!-- trusted; --!> and <!--> misread; the last duplicate
    # attribute read; the byte order mark; a declaration outside the head never named.
    # ⟳ 2026-12-24, backlog #959 r1 fold: 168 -> 172: <body> let into the head; a tag spelled by Unicode folding; the
    # last duplicate name read by `unread_declaration`; its kinds asked in the opposite order.
    # 2026-12-26, explain wave 3 Task 4 (cut M): 172 -> 173. `only_pages` does not put back what held before it.
    # 2027-01-01, backlog #1147: 173 -> 174. The Status line given in part.
    "scripts/page_markup.py": 174,
    # ⟳ 2026-11-03, backlog #470: the key-link guard gets its manifest in the commit that creates it.
    # ⟳ 2026-11-03, backlog #470 review round 1: 16 -> 30. rule 2 read from the syntax tree (self-test
    # BODIES only, docstrings, `+` chains, unparseable files); rule 1 through the shared tokenizer; rules
    # 1b (no <a> in an <a>), 4 (unique ids) and 5 (scripts parse, no node = CANNOT RUN). 7 old regex-era
    # entries rebound or replaced; the AST prefilter (+14).
    # ⟳ 2026-11-03, backlog #470 review round 2: 30 -> 39. Rule 0 read and its page excluded from the
    # other rules (+2); rule 2 reads `%`, `.format` (positional, named), `"".join`, f-string constant
    # parts, and a literal's parts are not reported again alone (+7).
    # ⟳ 2026-11-03, backlog #470 review round 3: 39 -> 44. The generators' renderers property: a raise is
    # reported, so is an <a> in an <a>, the corpus is seeded and holds the review's inputs, and every
    # renderer in the table is read (+5).
    # ⟳ 2026-12-19, explain wave 2 Task 5c: 53 -> 54. the moved rules half of the generator's case 3.7 builds no
    # explained row; killed by "the backlog page with one explained row passes the three link rules".
    # ⟳ 2026-12-19, explain wave 2 Task 5c r1 (Claude LOW-1): 54 -> 55. the same case skips the final link pass;
    # killed by the same case, through `PR #34`, the key only that pass links.
    "scripts/check-page-links.py": 55,  # +7 goal node tree Task 21, G8: the id comparison both ways, the per-view loop, the `#goal-` source pattern and its prefilter, main handing the tree to the page rules, an empty tree read as CANNOT RUN  # +2 dashboard-retire S3 r2 G1: `/dashboard#` refused again
    # ⟳ 2026-09-01, backlog #78: 18 -> 23. The entry gate now answers TWO questions
    # instead of one — "does this branch owe an entry?" (unchanged) and "is the entry
    # it added well-formed?" (new, and previously fail-open on the entry-only branch,
    # which is the most common way an entry is written). THREE of the five mutations
    # are on the WIRING, not the predicate: `added_entry_problems` can be perfectly
    # correct and never called, and the pure cases stay green either way.
    # ⟳ 2026-09-01, the block-start divergence: 29 -> 30. The BLOCK mutation was a
    # RETARGET (count unmoved, so a relocation cannot read as new coverage); this +1
    # is a genuinely new guard, added by the Claude review half after the Codex half
    # rated the agreement case Low. It restores a HAND-WRITTEN `ENTRY_ISH`, which the
    # BLOCK mutation provably cannot reach: corrupting the shared rule moves both
    # sides together and leaves the agreement case green. Only breaking the
    # DERIVATION separates them, and that is the regression the seam exists to stop.
    # ⟳ 34 -> 42 and gen-dashboard 73 -> 65, backlog #82: parse_entries RELOCATED into the
    # gate, and its eight mutations moved WITH it. THE SUM IS UNCHANGED AT 107 on purpose —
    # only the per-file split can tell a relocation apart from deleted coverage, which is
    # the same reason #71 held its sum at 73. `run_suite(d, fname)` runs only the mutated
    # file's suite, so the killing cases moved too.
    # ⟳ 2026-09-08, R4 manifest debt 6 -> 5. ⚠ `state in UNRESOLVED` is NOT a target and must not
    # become one: the two state lists are disjoint, so that disjunct always implies the second and
    # NO input can distinguish it. It is defensive (it catches a future edit that wrongly moves a
    # pending state into the resolved list), not decisive — mutating it would be unkillable-by-
    # construction, the `check-storage-grant-pin` case-5 shape.
    # ⟳ r2 M1, 2026-09-23: 27 -> 29. `log_line` had NO entry for either of the two arguments it
    # passes through to the shared record — session and the timestamp — while its banner sibling
    # had both. The gap is the shape of the fall above it: `session` moving into `observer_log`'s
    # positional 3 retired the adapter's SANITISING entries correctly and took the PASSTHROUGH
    # entry with them, which is a different property. Both measured on the delivered adapter
    # before being added: freezing session -> 49/57, freezing `when` -> 56/57.
    # ⚠ **BOTH ANCHOR ON A SUBSTRING, NOT THE WHOLE `return` LINE, AND THE HARNESS IS WHY.** The
    # first draft gave the two NEW entries the same find-string as the PRE-EXISTING entry already on
    # that line, and `--mutate .` REFUSED the manifest with `NOT MEASURED`: `load_manifests` builds
    # `seen_anchors` from the find-strings ALONE, so a differing replacement does not distinguish two
    # entries, and its `EXACT TUPLE EQUALITY` note names the escape — a distinct substring each.
    # ⭐ This is the OTHER HALF of r2 H1, which established that different substrings of one line ARE
    # accepted; identical ones are not, and both halves had to be learned by running it.
    # ⚠ **THE THIRD ENTRY ON EACH LINE KEEPS ITS FULL-LINE ANCHOR, DELIBERATELY** (r3 addendum L1):
    # it is the pre-existing payload-column entry, and the whole line IS its subject. So the count is
    # 3 entries per line, of which 2 per line were retargeted — 4 across the two files, each
    # RE-MEASURED after retargeting, because a moved anchor is a different mutation until something
    # proves otherwise.
    # ⛔ r3 H3 / addendum H1: THE TWO LINE CITATIONS THAT USED TO BE IN THIS PARAGRAPH BROKE THEMSELVES.
    # They were correct when typed and wrong as delivered, because this comment is long enough to push
    # its own targets down — an eight-line insertion moves every citation below it by eight. Symbols
    # now. That is the repo's standing rule and this file cites its own lines nineteen times, so the
    # class is open and nothing guards it.
    # ⟳ r3 M4, 2026-09-23: 29 -> 30, the sibling call site. ⛔ AND IT COULD NOT HAVE HAD AN ENTRY
    # BEFORE ONE CHANGE TO THE SUITE: neutering the write made this suite die by `IndexError`, not
    # by a named case, and the harness requires death VIA THE CASE AN ENTRY NAMES. Two cases indexed
    # `_drive_log`'s result with no `len(...) == 1` guard while their three siblings had one, so
    # `and` short-circuited for the siblings and raised for these. The second instance was found by
    # grepping for the class, not by the first fix. Now 10 named reds, no crash.
    # ⟳ backlog #382 r2: 41 -> 42, the sentinel resolved on first use, not at import.
    # ⟳ 42 -> 50 (backlog #331(a) / #357, PR #440 r1): the CANNOT RUN refusals for a corrupt, undecodable or
    # non-object input. ⟳ 50 -> 52 (PR #440 r2): +7 for a NON-EMPTY KNOWN status (X3) and the parse through
    # `bounded_read` (X2); -5 because the stdin read (closed, TTY, deadline, collect) and the hand-kept exception
    # union moved to `bounded_read.py`, whose manifest carries them now.
    "scripts/check-ci-watched.py": 52,
    "scripts/codex-frontier-model.py": 7,
    # ⟳ 2026-09-08, R4 manifest debt 5 -> 4. Two findings, both about a rule with no single owner:
    #   * `range(a, b + 1)`'s INCLUSIVE bound was unfalsifiable — every range case writes both
    #     endpoints (`B1-B5`), and ident_re matches each on its own, so expansion only ever
    #     supplied the interior. A range written `B1-5` is the only shape where the top member
    #     exists solely by expansion; that case is now present.
    #   * `open_items` did not exist: the "what counts as still open" rule was written TWICE, once
    #     for the verdict and once for the sentence main() prints. Byte-identical with nothing
    #     holding them so — drift would fail the check while printing "every checkbox is ticked".
    "scripts/check-roadmap-consistency.py": 12,
    # ⟳ 2026-09-08, R4 manifest debt 4 -> 3. TWO VACUOUS ABSENCE-ASSERTIONS, same shape: both
    # `both halves pass` and `halves in per-writer subdirectories pair normally` assert
    # `problems == []`, and deleting the scan they depend on produces exactly that empty list.
    # "Nothing went wrong" was satisfied by "nothing happened", so the flat and nested scans were
    # each unguarded. Companion cases now assert stats["rounds"] == 1 — the pair was SEEN.
    # ⟳ 2026-09-12. THE GUARD THAT DEMANDS MANIFESTS HAD NEVER BEEN ASKED FOR ONE. R4's escape is
    # a written `NO-MUTATIONS: <why>`, and its regex matched line 16 of check-ratchet-contract's
    # OWN docstring — "a mutation manifest, or `NO-MUTATIONS:` ENFORCED — R1 asks whether …" —
    # taking "` ENFORCED — …" as the reason. Measured across all 34 guards: it was the only file
    # affected. The regex now requires a space then a LETTER, and this manifest is the answer to
    # the question it had been dodging. ⚠ It ALSO hit the failure-line trap — FIVE printers said
    # `  FAIL {name}`, which `parse_fail_names` cannot see, so every mutation here would have been
    # killed and unattributed. ⛔ AN ORDINAL FOR THAT IS DELIBERATELY NOT WRITTEN: PR #293 retired
    # the count one commit earlier, after three hand-written versions were each wrong, and the
    # first draft of THIS comment resurrected it as "the TENTH file" — the retired number walking
    # straight back in at the next opportunity. Derive it:
    #     git log -S'[FAIL] ' --reverse --format='%h %as %s' -- scripts/<file>
    "scripts/check-ratchet-contract.py": 16,
    # ⟳ 2026-09-23, folding review-identity-176 round 1: 12 -> 17, AND ONE EXISTING ENTRY WAS
    # RETARGETED — its anchor `if rec.get("gate_ran"):` was unbound by the restructure that added
    # the reverse clause, the exact *an anchor is unbound by ANY nearby edit* shape this repo has
    # paid for seven times in one session. Found by sweeping every manifest anchor against the
    # tree, NOT by `--self-test`, which loads the manifests without resolving them. The consumer
    # also gained the
    # three rules r1 found missing from it, and each entry names the case that reds for it:
    # a REFUSAL is not testimony about a gate (B1 — without it a re-dispatch that touched
    # nothing makes CI tell the reader to delete a real review); the ERA BOUNDARY is a
    # number in the record rather than a date in a comment (M2 — the prose caveat had no
    # falsifier and deleting it went green everywhere); the REVERSE direction of the join,
    # `gate_ran: true` naming a review that is not filed (M1 — the shape #176 was convened
    # over, `continue`d until the era gate made it safe to read); and two on the derived
    # era counts (M3 — the figure that stood in prose was wrong at the denominator).
    # ⟳ 2026-09-24, folding round 2: 19 -> 24, AND SIX EXISTING ENTRIES WERE RETARGETED — five of
    # them because the round-2 fix moved the line they named, which is the finding that convened
    # this fold. TWO of the five had already gone silently orphaned on the previous fold and were
    # caught by CI, not by `--self-test`, which loads the manifests without resolving them.
    #   ⑴ RETARGETED — 6. `r1 B1` and `r1 M3 (refusals)` moved when `refused` became `is True` at
    #     both sites; `r1 M2` and `r1 M3 (era counts)` moved when the era gate became `schema_of`;
    #     the two `gate_ran` entries moved when H1's fix made that field `is not True` as well.
    #     ⚠ The re-derivation entry was retargeted to a DIFFERENT text from its neighbour on
    #     purpose: a bare `rec.get("gate_ran")` anchor now survives the fix while measuring
    #     something the case it names cannot see, and identical anchor tuples are refused.
    #   ⑵ ADDED — 5. TWO hold H1 (`gate_ran` read by identity in the join, and refused as a
    #     non-bool on the read side); ONE holds M1, the third site of the same idiom, whose
    #     hardening left the suite at 49/49 until the case beside it existed; TWO hold L1's
    #     `schema_of` in both directions — a field that is not a version is unreadable, and an
    #     ABSENT field is the oldest era rather than unreadable, which is the direction that would
    #     turn the whole 184-record pre-cutover corpus into a CANNOT RUN.
    # ⟳ 2026-09-24, backlog #176 round 3 fold, 25 -> 29. FOUR entries, and none of them is the
    #   fifth patch's own line twice: H1 splits into the TYPE clause (an unhashable `review` raised
    #   out of the check as rc 1 with stdout empty) and the BLANK clause (an empty string is a key
    #   nothing on disk matches), attributed to different cases; L1 restores the `(unnamed)`
    #   sentinel, which made a record CARRYING it indistinguishable from one with no field; M2
    #   collapses the new `unreadable` era bucket back into `pre_cutover`, which is what
    #   `(schema_of(rec) or 0)` did silently. ⚠ The `verdict_problems` arm of M2 carries NO entry
    #   on purpose: both answers skip there, so a mutation of it would survive, and shipping an
    #   unkillable entry to make the count look fuller is the shape this table exists to refuse.
    #   SIX anchors in these two files were RE-TARGETED in the same commit because the fix moved
    #   their text; the sweep is what found them, and it is still in no local suite.
    # ⟳ 2026-10-24, backlog #339: 34 -> 35 — the solo-half failure names the PAIRING rule; r1 fold
    #   35 -> 36 — the hint is neutral between the two readings and skips round 1.
    # ⟳ 2026-12-02, backlog #793: 36 -> 37 — this file OWNS the review-half name shape (HALF_NAME_RE); narrowing it
    #   is killed by its own case (before, only check-stalled-work's twin-equality case saw it, #614 r5 L2).
    "scripts/check-review-rounds.py": 37,
    # ⟳ 2026-09-08, R4 manifest debt 3 -> 2. ⚠ ONE MUTATION SURVIVED FIRST: I removed the words
    # "Produce one with" from the absent-results refusal, but the case asserts that `--outputFile=`
    # appears in the message and that token is on the NEXT fragment. The mutation READ like the one
    # the case names and touched a different string. Retargeted to the fragment carrying the claim.
    "scripts/check-test-counts.py": 12,  # 11 -> 12 (backlog #798: a raise's message keeps the got-delimiter unbroken; killed by the new case)
    # ⟳ 2026-09-08, R4 manifest debt 2 -> 1. Every target is in the PURE half, and the two most
    # valuable pin defects this guard has already paid for: r9 M1 (schema qualification unstripped,
    # so an ordinary READABLE relation derived as OUT OF REACH) and r9 M3 (the grantee side used a
    # different normaliser from the relation side, so `to "anon"` matched nothing). Both are now
    # mutation-covered rather than merely commented.
    "scripts/check-anon-exposure.py": 13,
    # ⟳ 2026-09-08, R4 manifest debt 1 -> 0. THE LAST ONE. Also closed a MEASURED coverage gap:
    # `idx` joined ATTRIBUTABLE_KINDS on 2026-08-28 because `create unique index rev_uq on
    # video_artifacts (video_id)` PASSED — and no case arrived with the fix. Removing "idx" from
    # that tuple survived all 117 cases; the drift table now carries an INDEX row, so it does not.
    "scripts/check-live-schema.py": 12,
    # ⟳ r2 M2, 2026-09-23: 43 -> 44. Backlog #168's remedy — the sentence in this guard's refusal
    # telling the reader that editing the PR body cannot re-arm the gate and they must PUSH — was
    # an UNTESTED SENTENCE: the suite was 148/148 with it present or absent. The entry deletes the
    # clause and the new case reds. ⭐ Worth naming the shape: #168 is *the knowledge lives where
    # the person in trouble is not looking*, and it shipped with its own remedy unmeasured.
    # ⟳ 2026-11-25, dashboard-retire S1 Task 1: 44 -> 55 — `read_asks`, the one reader of docs/asks/:
    # the answer rule (3), the conflict scan, the byte cap, the regular-file test, the MAX_ASKS problem,
    # the name rule, the .gitkeep size test, the readable-asks-beside-problems return, the missing dir.
    # Task 2: 55 -> 62 — F1 (the name filter, the prefix test, the deletion), A1 reads HEAD's names, and
    # main's dispatch on A1 (the refusal, the err) plus ask_store_problems' own failure branch.
    # r1 fold: 62 -> 68 — A1 refuses a HEAD with no docs/asks/, the name rule's fullmatch and ASCII digits (2),
    # F1's no-final-newline clause, A1 reads HEAD's bytes and a tracked symlink's tree mode (2).
    # ⟳ dashboard-retire S2 Task 9: 68 -> 59. R1 (`verdict`, `collect`, `added_entry_problems`,
    # `added_reference_errors`, `_added_entry_line`) is deleted with the per-PR entry ratchet: 9 mutations
    # anchored there go with it; 3 RE-BOUND onto A1's `_ask_git` and the new `main`, 1 onto `NO_REVIEW`.
    # dashboard-retire S2 r1 fold F1: 69 -> 71 — L1's git-failure path: `legacy_store_check` returning no err,
    # and `main` ignoring L1's err.
    # backlog #730: 71 -> 84 — `--post-cutover` (plan Task 13 as one entry point): the fetch, L1 and A1 over
    # the fetched ref (not HEAD, not the working tree), the not-merged and fetch-failure codes, A1's own rc,
    # the running-script comparison, the store-PR list, master's CI step (red, not yet, gh failure), main.
    # backlog #730 r1 fold: 84 -> 96 — F1 (a post-squash run is told by its COMMIT: an L1 step skipped or
    # failed, a self-test absent, a pre-squash commit, an unreadable commit), F6 (the `verify` job only), F2
    # (gh pr list / gh run view / L1 / A1 git errors under --post-cutover, an unreadable ask object), F4, F5.
    # backlog #730 r2 fold: 96 -> 98 — `_master_ci` now judges only the run on the fetched head commit.
    # RETIRED 3 that encoded the marker-per-run rule (a pre-squash commit judged, a skipped-L1 run passed over,
    # an unreadable run commit passed over: no run loop or run-commit read is left). ADDED 5: G1 the head-SHA
    # match, G3 the not-yet-completed check, G2 the `verify` job's conclusion and the run's conclusion, and
    # the NEWEST of several runs on the head commit is the one judged.
    # dashboard-retire S3 (plan Task 16): 98 -> 54. DELETED 14 whose anchors left with the page's grammar
    # and parser (BLOCK, header_error's both-flags and empty-resolved rules, parse_entries' eight) and with the
    # base-blob cutover check (12.8, 12.12), and 31 with `store_edit_prs` (4) and `post_cutover` (27, backlog #730),
    # deleted after Task 13's one run answered rc 0. One of the 31 anchors in `_ask_tree`, which stays: it is
    # KEPT, retargeted to the new case "S3: an ask git cannot read is CANNOT RUN rc 2, never A1 ok" (98-14-31+1=54;
    # the plan's 45 predates backlog #730).
    "scripts/check-ask-store.py": 56,  # 54 -> 56 (comprehensibility-suite Task 6: `want` ignored; `asked` cut ignoring the fence).
    # ⟳ backlog #91: check-plan-code 35 -> 30, and the FIVE did not disappear — they MOVED
    # to scripts/coverage_verdict.py with the clauses they guard. The sum below is unchanged
    # at 359, which is the point: a seam that relocates coverage must not be able to look
    # like coverage that was deleted, and only the per-file split can tell those apart.
    # ⟳ 2026-09-08, the plan-mode retirement: HELD AT 44, and the hold is the point. The
    # refusal made `main()`'s plan-mode tail (L3529-3581) UNREACHABLE — every path there needs
    # `a.plan` truthy and the refusal intercepts exactly that — so the mutation anchored to its
    # `not_measured_line(verdict, f"{mode}: ")` print could no longer be killed by any case.
    # CI's `--mutate .` caught it as 1 survivor of 383; the local suite could not, because the
    # case had been rewritten off the CLI onto `evidence()` and stayed green at 229/229. That is
    # the recorded shape: A SUITE PASSING IS NOT EVIDENCE ITS MUTATION STILL BINDS.
    # RETARGETED, not deleted, onto `evidence()`'s `not_measured_line(v)` — the printer that
    # same case now drives, guarding the identical property (a NOT MEASURED refusal must not
    # leak a survivor count). The count is therefore UNCHANGED: a retarget must not read as
    # lost coverage, and a deletion here would have shrunk the ratchet inside the very PR whose
    # message says it only rises. The retirement of this entry belongs to the deletion slice,
    # with the case it serves.
    # ⛔ ⟳ 2026-09-09, THE DELETION SLICE — THIS NUMBER FALLS, DELIBERATELY, AND A FALL IS
    # NORMALLY A DEFECT. The comment above says the retirement of a plan-mode entry "belongs
    # to the deletion slice, with the case it serves", and this is that slice. 21 of the 44
    # entries were anchored INSIDE the seven plan-mode functions; when the function goes, the
    # anchor cannot resolve, so the entry is retired rather than orphaned. Retired one commit
    # at a time WITH its function, so a reviewer sees which coverage left with which code.
    #   verify_evidence 1 · evidence 5 · check 7 · extract 8   = 21   (44 -> 23)
    # ⚠ HOW THE 21 WAS MEASURED, because the first two attempts both answered 0. The question
    # is NOT "does the anchor text mention a doomed function" — the retargeted `r3 B2` entry
    # reads `not_measured_line(v)` and lives at evidence():1541, invisible to a name match.
    # It is "is the anchor LOCATED INSIDE one": `src.find(anchor)` -> line -> enclosing def.
    # And the anchor is `edits[i][0]`, not a key called `anchor`; reading the wrong key gives
    # `find("") == 0`, which attributes all 44 entries to line 1 and answers 0 a second way.
    # ⟳ 2026-09-09, round 1 F9+F10: 32 -> 33. NOT a new behaviour — a SPLIT of one entry that
    # was silently carrying two. Entry 11's edit was `!=` -> `==`, an INVERSION, so it broke
    # count_drift's mismatch branch AND its match branch at once and reddened FOUR cases under a
    # name claiming one. Retargeted to `!= actual and False` (2 reds, the named case still fires)
    # and the match branch given its own entry. Measured by the reviewer on a staged copy: the
    # two directions are INDEPENDENTLY breakable, and breaking the match branch alone does NOT
    # fire 'count_drift reports a mismatch' — so this was two properties, not one with symptoms.
    # ⟳ 2026-09-09, backlog #98: a NEW guard arrives with its manifest in the SAME commit.
    # The ratchet offered to raise MANIFEST_BASELINE to 1 instead; taking that would be how
    # paid-down debt gets silently re-accrued, which is the thing the baseline exists to stop.
    "scripts/check-backlog-closure.py": 5,  # 6 -> 5 (backlog #471 Task 4: -2 anchored in the deleted row reader, +1 the Item-cell read)
    # ⟳ 2026-09-10, backlog #106: 33 -> 34. The harness always REFUSED a suite whose red could
    # not be attributed to any case; what it did not do was say WHY, and that silence cost two
    # branches in one day — both diagnosed by hand from an empty list at the bottom of a
    # 420-mutation log. The new entry guards the DIAGNOSIS, not the refusal.
    # ⟳ r1 of the progress round: 39 → 48. Nine, for the six new clauses plus the one whose case
    # could not fail (B1) — and ONE RETARGET: bounding the line rewrote `progress_line`'s return,
    # orphaning the anchor that guarded it. An anchor binds by TEXT, so improving code breaks it
    # and the suite stays green; `--mutate .` refuses an unresolved anchor, which is the only
    # reason that was caught here rather than merged.
    # ⟳ r9: 27 → 29. FOUR added for star-args, kwargs keying and the key-set pin;
    # TWO retired with their subject — the per-file COUNT comparison they mutated was
    # replaced by a key-set comparison, so their anchors named code that is gone. That
    # is the one sanctioned kind of fall: recorded here with its count and its reason.
    # ⟳ r10: 43 → 42. One RETIRED WITH ITS SUBJECT — widening the suite's scope made the
    # underscore test unable to decide anything, measured by its mutation surviving a full
    # suite. The clause stays as a defence; the entry cannot fire, so it goes.
    "scripts/check-fixture-variation.py": 52,  # backlog #941: 42 -> 45 (+3, the re-bound ratchet name guard); r1 fold 45 -> 50 (+5: compound-statement walk, def/class skip, unpacking, subscript store, .update); r3 fold 50 -> 52 (+2: match-case walk, finally walk)
    # ⟳ 2026-09-17: `check-python-pin.py` JOINS with 11 entries, in the commit that creates it —
    # `check-ratchet-contract.py` refused the file until it did, which is the manifest half of the
    # contract doing its job. ⭐ Two of the eleven found AMBIENT cases on the first pass: the
    # empty-corpus case asserted only an exit code that the NO-PINS prong returns by another route
    # (backlog #137's `declared_not_derived` defect, recurring), and the jobs-block case used a
    # fixture key the regex rejected anyway. Both repaired rather than exempted.
    # ⟳ r1 (codex) 1 Blocking + 2 High: 11 -> 12. ⭐ The High that mattered was a FALSE GREEN —
    # `declared_pins` matched ANY line shaped like `python-version:`, so one inside a shell
    # heredoc or an unrelated action's `with:` made a job with NO setup-python read as PINNED.
    # The predicate is now "a pin attached to an actions/setup-python step", with the reviewer's
    # two reproduction fixtures as cases. ⚠ A step-boundary clause written alongside it was
    # MEASURED INERT (deleting it left the suite green, the dedent test already covering it) and
    # was DELETED rather than kept with an entry that could not fail.
    # ⟳ r1 (claude) 3 High + 3 Medium + 4 Low: 12 -> 18. ⭐ HIGH 1 was the branch's own central
    # claim: "the pin TOOK EFFECT" compared major.minor, and the runner's AMBIENT python3 is
    # already 3.12.3 — so the comparison was satisfied by the exact pre-branch world the guard
    # exists to end, and `update-environment: false` would have kept it green while 45 guards ran
    # unpinned. It now asserts PROVENANCE via `pythonLocation`, which only setup-python exports.
    # HIGH 2: four legitimate YAML job shapes were INVISIBLE, and an invisible job passes — the
    # guard was calibrated on its own corpus. Tails loosened (measured free), indent kept
    # (measured load-bearing), and a jobless workflow now REFUSES rather than passing.
    # HIGH 3: the single line arming the assertion had no case and no mutation; extracted.
    # ⟳ r2 High (codex): 18 -> 19. The pin must be the input the ACTION READS —
    # `with.python-version`. Scoping it to "inside the setup-python step" was the SECOND version
    # of this predicate and still too loose: a `python-version:` under `env:` in that same step
    # made a job whose setup-python declared nothing report `python pin OK`. Third iteration, and
    # each time the span was narrowed instead of the THING being named.
    # ⟳ r2 (claude) 3 Medium + 5 Low: 19 -> 24. Medium 1: the jobless refusal only fired on an
    # ALL-OR-NOTHING file, so one readable job beside an unreadable one (a QUOTED job key, which
    # GitHub accepts) restored both r1 Highs at once — it now COUNTS unreadable keys. Medium 3:
    # r1's inline-comment fix had no case and no entry, so deleting it left the suite green.
    # Low 2: three clauses of `pin_took_effect` were undriven and the first is FAIL-OPEN — an
    # EMPTY `pythonLocation` makes `startswith("/")` true for every absolute path on earth.
    "scripts/check-python-pin.py": 57,  # 53 -> 57 (backlog #1043: a job is looked for only under `jobs:`, which ends at the next top-level key); ⟳ backlog #1021 r2 fold: 52 -> 53 (C2-1: the step opener accepts a bare dash)
    # ⟳ 2026-10-05, backlog #217: 77 -> 92. FIFTEEN entries, one per clause of `--shard I/N`,
    # ⟳⟳ 2026-10-06, ROUND 5 M2 — AND THE LINE ABOVE WAS LEFT NARRATING 92 WHILE THE VALUE
    # BELOW REACHED 95. Three later entries (the `.pyc` read/write pair and the stale-`expect`
    # retarget) landed without extending this note, so the only record of them was the number
    # itself — which is the one thing a reader cannot attribute. Corrected to 95; thethree 
    # intervening deltas are in their own commits.
    # added in the same commit as the flag. Every `expect` was derived by APPLYING the mutation
    # in a staged tree and reading which case reddened — not written from memory, which is how
    # this file's r2 fold shipped three behaviours with zero entries. Four of the fifteen pin
    # the partition itself (stride, offset, the empty-shard refusal in both of its two callers),
    # because a partition that drops an entry makes N green jobs report success over work
    # nobody did — strictly worse than the slow sweep they replace.
    # ⟳ 2026-10-21 r5: 110 -> 112. `sweep_skipped_hole`, so the CI SKIP message can say
    # WHICH of two different situations produced the same `changed=false` (r5 CLAUDE M1).
    # ⟳ 2026-10-21 r6: 112 -> 114. `changed_from_nul`, both arms — the parse that let a
    # C-quoted path skip the whole gate (r6 CODEX finding 2, a VERDICT defect).
    # ⟳ 2026-10-21: 114 -> 117. `sweep_verdict` — the three-way decision moved OUT of
    # ci.yml's run: block, where it was unmeasurable (ZERO mutation entries target .github/).
    # Three entries: losing the RUN-UNPARSED state, conflating the two causes of a None
    # change-set, and inverting the parsed verdict outright.
    # ⟳ 2026-10-25: 117 -> 128, the LOCAL SWEEP BUDGET, --allow-long-local and --only (backlog #208):
    #   eleven entries added, none retired. ⟳ r1 fold: 128 -> 131 — four anchors this branch orphaned
    #   REBOUND (r1 CLAUDE H2, plus two of its own), three added for main()'s --only wiring and CI=true.
    #   ⟳ r2 fold: 131 -> 133 — a failed control is reported before, and priced out of, a budget refusal.
    # ⟳ 2026-10-31, backlog #407: 137 -> 139 — the harness's own suite runs carry the mutation-run marker
    # (`mutation_env`), and the BORROWED `child_env` does not. ⟳ r1 fold: 139 -> 140 — `child_env` STRIPS an inherited one.
    # ⟳ 2026-10-31, backlog #359: 140 -> 142 — the TOTAL is derived (`declared_total`), and the two
    # entries are the two ways it stops being: a typed literal again, and a manifest dropped from the sum.
    # ⟳ r1 fold: 142 -> 147 — three for the pins' SHAPE that makes PIN_LINE complete (a duplicate key,
    # a write outside the display, a pin line PIN_LINE cannot read), one for the AST total scan, and
    # one for a total line printed over pins that match.
    # ⟳ r2 REDESIGN: 147 -> 147 — the three SHAPE entries are RETIRED WITH THEIR SUBJECT
    # (`pin_shape_problems` is deleted: it proved a runtime value from source text, and Codex r2 walked
    # around it three ways). Three added: `--print-pins` printing a constant, `--print-pins` beside
    # `--mutate` accepted, and the total scan no longer asking whether the total is mentioned. The
    # AST-scan entry is REBOUND to the new comparison test.
    # ⟳ r3 (Claude F1): 147 -> 149 — `--print-pins` is deleted, and its two entries (printing a constant,
    # accepted beside `--mutate`) are RETIRED WITH THEIR SUBJECT. Four added: the pins-are-the-display
    # assertion removed from `--mutate`, the same removed from `--self-test`, a duplicate display key
    # resolved instead of refused, and the display-versus-held comparison inverted to refuse only a RISE.
    # (An inversion that refuses AGREEING pins is stopped by the top-of-suite refusal, which is CANNOT
    # RUN, and the harness rightly does not count a cannot-run as a catch — measured on the first sweep.)
    # ⟳ 2026-11-04, backlog #330: 149 -> 168. The binary skip is RETIRED with its nine entries
    # (`sweep_needed`, `SWEEP_RELEVANT_ROOTS`/`SWEEP_SKIP_ROOTS`, `sweep_skipped_hole`, `sweep_verdict`);
    # 28 added for the per-manifest selector, its log, select-then-shard, the empty-selected-shard
    # pass, and main()'s --event/--changed wiring. Seven anchors REBOUND to the edited lines.
    # ⟳ 2026-11-04, PR #496 r1: 168 -> 174, one per selector fix (X1, C2 twice, C3, C5 twice).
    # ⟳ PR #496 r2 X2: 174 -> 177 — a walker of `scripts/` is selected: the rule, the loop-variable
    # dataflow, and the one-file-path negative.
    # ⟳ 2026-11-06, backlog #533: 178 -> 182, none retired. The pins moved into this file: the pins file
    # as a harness file again (1), an unreadable pins file read as agreement (1), importing the harness
    # needing the pins (1), and the read's reason dropped (1).
    # ⟳ 2026-11-06 backlog #506: 178 -> 199 — the seed-varied sweep (`--seeds`): the seed reaching the
    # child, `seed_outcome`'s four verdicts, `parse_seeds`' three refusals, the control under EVERY seed,
    # and the wiring through `run_mutations`, `mutate_delivered`, `main` and the tally.
    # ⟳ 2026-11-06 #506 r1 fold: 199 -> 205 — the stopped-early seed (Codex M2), the NAMED-case comparison and its
    # no-expect fallback and wiring (Claude M1), the per-seed tree copy and its cannot-copy refusal (Codex M1).
    # ⟳ 2026-11-06 #506 r1 fold, COST: 205 -> 215 — one tree per seed for the WHOLE run: seed_runs using the run's
    # trees, run_mutations / mutate_delivered / both controls sharing them, the mutant applied to every tree, a
    # tree it cannot be written to, a tree that cannot be restored, and the run stopping on it.
    # ⟳ 2026-11-06 backlog #506 r2 Codex M1: 215 -> 224 — the summary LINE rule (`summary_total`): seed completion and
    # control greenness each reverted to the substring `passed`, whole-line -> search, last -> first, and one per
    # SUMMARY_LINE arm (`passed`, `N of M`, `self-test: `, the `cases` words, `N cases, N passed, N failed`).
    # The r4 M1 control entry was re-bound.
    # ⟳ 2026-11-06, merging PR #523 (backlog #506) into backlog #533: 182 + 46 = 228. The two lines above are
    # each PR measured from the common 178; the merged manifest holds both sets (4 + 46 added, none retired).
    # ⟳ 2026-11-07 backlog #231 + #558: 228 -> 254 — seven for `_walks_dir`'s scope index (class body, def
    # scopes, module seed, sibling isolation, the fixpoint, the `ls-files` prefilter, a carried name) and
    # nineteen for the per-target suite limit (`suite_limit`'s three arms and two pins, `run_suite_parts`'
    # two, the message, and every hand-off from the control to the mutant and re-control runs). Eight
    # existing entries were re-bound to the threaded `limit=` text, none retired.
    # ⟳ 2026-11-08 suite-cost-b r1 fold (backlog #558): 254 -> 280 — twenty-five for the shard's time budget
    # (`sweep_budget`'s reading of ci.yml, its headroom pin, `run_suite_parts`' cap, and every stop and its
    # last line in `run_mutations`, `mutate_delivered` and `main`) and one for r1 F2 (the seeded, tree-less
    # call forwards its limits). Three entries were RETARGETED for r1 F3 — the re-control is flat again, so
    # the two that dropped `control_parts`' limit (now removed) and the one that dropped the re-control's
    # became "the control/re-control runs under the CEILING / the mutant's limit" — and seven re-bound to
    # moved text. None retired.
    # ⟳ 2026-11-08 suite-cost-b r2 fold (backlog #558): 280 -> 300 — twenty for the deadline's inputs: the
    # workflow reader that refuses rather than searches (six, r2 F2), the job-start epoch, event and job read
    # from the runner (`ci_deadline`, eleven, r2 F1 + F3), and the report printed before teardown (three).
    # Seven r1 entries re-bound to the rewritten reader and `main`, two of them renamed; none retired.
    # ⟳ 2026-11-08 suite-cost-b r3 fold (architecture review 2026-11-08, sweep-deadline): 300 -> 301. The job's
    # limit now arrives as an integer in the step's env, aliased from the job's own `timeout-minutes` node, so the
    # YAML reader (`_yaml_entries`, `workflow_value`), `sweep_budget` and the GITHUB_JOB lookup are DELETED, and the
    # 14 entries on that code are RETIRED with it (only deleted code): the six r2 F2 reader entries, five r1 F1
    # reader/expression entries, the r2 F3 event-feeds-the-budget entry and both r2 GITHUB_JOB entries. Two r1 F1
    # entries are re-bound to the new limit (headroom; a missing limit guessed). Fifteen added: three for
    # `ci_deadline`'s limit (padding/zero accepted, the limit ignored, the variable renamed) and twelve for
    # `sweep_limit_pin` (its anchor, alias, ONE-timeout-minutes — R3-F1's first-key spelling — epoch, job-end,
    # comment and refusal clauses). Every added or re-bound entry hand-checked by the harness's rule.
    # ⟳ 2026-11-11 backlog #495 (owner 19:25): 301 -> 310 — nine for the SURVIVOR re-run: never re-run, a kill
    # re-run anyway, FLAKY turns red, FLAKY counted as killed, a plain re-run kill or a NONDETERMINISTIC re-run not
    # read as FLAKY, survive-twice read as FLAKY, the report and the tally not naming it. Each verified red on a
    # temp copy via the case it names.
    # ⟳ 2026-11-11 backlog #495 r1 fold: 310 -> 319. Seven of the nine re-bound to the moved re-run (it now runs only
    # for a survivor, in a FRESH tree); two dropped ("a plain re-run kill / a NONDETERMINISTIC re-run not read as
    # FLAKY" — a seed split is now refused). Eleven added: the re-run kill held to the first-run rule (`rerun_kill`:
    # the named case missing, red twice, no summary line, no [FAIL] line, a seed split, a re-run that did not
    # complete, every red case named instead of the expected one), the fresh tree (`rerun_from=d`), the budget
    # before the re-run, the unmutated re-run, the unseeded re-run. Each verified red on a temp copy via its case.
    # ⟳ 2026-11-11 backlog #495 r2 fold (Codex 1): 319 -> 320 — the re-run snapshot preserving symlinks again (an
    # absolute link into the tree shares the first run's count). Verified red via its case on a temp copy.
    # ⟳ 2026-11-13 backlog #619 R1: 320 -> 328 — the shard RECORD: its shard not the one sliced by, a not-measured
    # run recorded complete, a truthy non-True flaky counted, a failed write left green, its directory not made, no
    # record built for --record, and --record accepted without --mutate or with --only.
    # ⟳ 328 -> 329, #619 r1 fold (Claude m2): a not-measured run's record dropping the FLAKY names it reached.
    # ⟳ 2026-11-14 backlog #588: 329 -> 346, none retired; six re-bound to the cost cut (`sweep_shard` at the
    # refusal, the call site, main's refusal and the select-then-shard site; the label without "(round-robin)";
    # the round-robin case renamed the FALLBACK's). Seventeen added, one per new rule: the table's refusals (a
    # bool, a negative, no sources, a JSON error raising), an unknown target's defaults, the 1 ms floor, the
    # fixed cost paid once per target, the bisected cap, the forced split and its best point, a new run paying
    # its target's control, fewer-than-N, the round-robin fallback, the run reading the table and using the
    # cut, main's PARTITION line and its known-target count. Each verified red via its case on a temp copy.
    # ⟳ 346 -> 353, #588 r1 fold: a cost over a day (1e308 overflowing), a table not UTF-8, the coverage rule's
    # share and 95% clauses, sweep_costs_for skipping it, the run reading the table without it, and the
    # GITHUB_ACTIONS annotation. Two re-bound (the NEGATIVE bound, the run's table read). Each red on a temp copy.
    # ⟳ 353 -> 360, #588 r2 fold: unpriced entries dealt not cut, the deal's start and a shard's manifest order,
    # sweep_plan over the selected pool, its two call sites (the run, main) and main's pool target count.
    # Five re-bound (the #330 selection, the run's table read twice, main's PARTITION print, the no-table
    # fallback now substituting `_cost_cut`). Each red on a staged copy outside the repository.
    # ⟳ 2026-11-15, backlog #651: 360 -> 369. Nine for the harness SAMPLE (owner 11-15, option A): the ceil and
    # the fraction, the key in the hash, an EMPTY key, the harness file's own manifest, the `continue` that keeps a
    # sampled harness path out of rules 4-8, the union into the selection, main()'s --sample-key wiring and its
    # refusal without --event. Each red on a staged copy outside the repository.
    # ⟳ 2026-11-15, backlog #651 r1 fold (Codex): 369 -> 370. The sample taking the HIGHEST-ranked targets — every
    # earlier sample case held under either direction; the new one ranks hand-written digests itself.
    # ⟳ 2026-12-01, backlog #754 r2 fold (Codex High): 370 -> 375. The runtime headroom check — main() asks it
    # on CI (1), with the seeds it received (1); it prices the WORST shard (1), in seconds (1); an unloadable rule
    # is CANNOT RUN (1).
    # ⟳ 2026-12-01, backlog #754 r3 fold: 375 -> 370, LOWERED DELIBERATELY (CONTEXT.md -> Ratchet). Those five
    # mutations' code is deleted: the Phase 6 review (docs/reviews/coordinator/architecture-review-2026-12-01-754-
    # ci-sweep-shape.md, prototype A) found the runtime headroom check defends only against a deliberately hidden
    # ci.yml edit, which is out of #754's threat model and not closable in-step; ci_deadline's budget stop owns an overrun.
    "scripts/check-plan-code.py": 618,  # backlog #1143, the joint review: 617 -> 618 (a later way that leaves a part over). backlog #1143 r1 fold: 609 -> 617 (the ways to lay a built text over a name 7, a byte order mark 1). backlog #1143: 572 -> 609 (the case names of `expect` compared with the texts of their script: the names an `expect` gives 2, the texts a script spells or builds 14, how much of a name they account for 10, the nearest text 4, the verdicts and the lines of --anchors 7). backlog #1041: 563 -> 572 (--anchors compares the counts with the pins 7; a pin without a manifest 2). backlog #1098, #1090 r1 fold: 552 -> 563 (a manifest that cannot be decoded or parsed 2; the shape of `expect` 8; the DRIFT form 1). backlog #1097, #1098, #1090: 519 -> 552 (record files of docs/marketplace/ 2; an entry's shape checked at load 18; failing cases named ahead of a control's tail 15; the two "not text" lines of backlog #1065 r1 retired with their code). backlog #1065 r1 fold: 514 -> 519 (the home-path scan stopping at the first entry, a UnicodeError and a SystemError of the tokeniser not caught, an edit that is not text skipped without a line by either pass). backlog #1065: 511 -> 514 (the home-path scan both load steps share: --anchors without its targets, --anchors without its replacement texts, --mutate without the call). backlog #1087: 506 -> 511 (TREE keys for the record files: depth, a look-alike folder, the tree's pin, no namers, one measured reader dropped). backlog #1071 r2 redesign: 508 -> 506 (the ceiling is a constant of the script: a second line in ci.yml, and an upper bound on the flag's value, have no code left). backlog #1071 r1 fold: 507 -> 508 (a digest that does not read the cost table). backlog #1071: 494 -> 507 (the shard plan: its count and 600 s target, its digest, its ceiling, its refusals). ⟳ 493 -> 494 (backlog #1021 r4 fold, C4-1: W-1's reader not refusing a line break other than `\n` itself, so an unsplit verify reads a hidden key's line as one; killed by hand on a copy by its named case). ⟳ 489 -> 493 (backlog #1021: W-1's reader follows the aggregate `verify` into its halves — W-1 in both halves not refused, only the holding half held to the allow-list, the aggregate's split problems not reported, no W-1 in any half falling back to the aggregate; each killed by its named case). ⟳ 481 -> 489 (backlog #980 r3 fold: R3-CX-H1 the pin read over each target's own text, a stale declaration not selecting its new holders, an unresolved load ignored (fail open), the closure walked over non-targets only, `from x import` consuming `import`; R3-CX-M1 the page name matched over the whole source (comments), an f-string's literal parts dropped, untokenizable source naming nothing — each killed alone on a copy by its named case; two #980 entries and the #978 stale-selection entry re-bound to the fold's text, names unchanged). ⟳ 476 -> 481 (backlog #980 r2 fold: R2-CL-M1 the pin's quote of `docs` dropped, or narrowed to a path below `docs`; R2-CL-L1 the namers seeded by an unquoted mention, a page name needing no closing quote; R2-CL-L2 the dated-page log counting the declared readers — each killed alone on a copy by its named case; three #980 entries re-bound to the fold's text and three re-pointed at the renamed holder case / the new parameter case, names unchanged). ⟳ 471 -> 476 (backlog #980 r1 fold: CL-L1 `DATED_PAGE` fullmatch -> match; CL-L2 the importer closure dropped, the namers searched over targets only; CX-H2 a `docs` walker not a holder, the walker test asked about the key's own directory — each killed alone on a copy by its named case; three #980 entries re-bound to the fold's text and three re-pointed at the renamed not-a-dated-page case, names unchanged). ⟳ 461 -> 471 (backlog #980: a DIRECTORY key of DATA_PATHS declares the dated explainer pages — the key never looked up, any file taken as dated, a bare date dated, a subdirectory page declared, a NAMING target dropped, the directory pin counting prose, the directory pin never matching, the #978 log on a dated page, no real-tree declaration, the stale log naming the page — each killed alone on a copy by its named case; two #978 entries re-bound to the `_data_key` text, names unchanged). ⟳ 458 -> 461 (backlog #978 r1 fold: CM1 a stale declaration drops its declared readers, XL1 the harness FULL return drops the stale line, XL2 a sampled run names only the first trigger — each killed alone on a copy by its named case; six #978 entries and the #330 log entry re-bound to the pre-pass text, names unchanged). ⟳ 443 -> 458 (backlog #978: the DATA rule for docs/backlog.md — its staleness pin both ways, the default declaration, the holder test, the stale note — and the SAMPLE of a shared, dependency or unplaceable path under a key, each killed alone on a copy). ⟳ 437 -> 443 (backlog #790 r4 fold, CL4-B1 + its exhaustiveness pass: each level the W-1 reader descends into must OPEN at its `ANCHORS_INDENTS` indent or is UNREADABLE. SIX NEW: the workflow, `jobs:` and verify-job opening indents unchecked (three), a level with no key line passing, the W-1 step's `- ` indent and its key indent unchecked (two) — each killed by hand on a scratch copy by its named case. CL4-M1 (the hook's toplevel check) is in `.githooks/pre-push`, which no manifest can target); 431 -> 437 (backlog #790 r3 fold, Phase 6 short form: the W-1 reader is an allow-list at every level and fails CLOSED. SIX RETIRED WITH THE CODE THEY BOUND: the step-level continue-on-error refusal and the r2 allow-list-to-denylist (both on `if sk not in ANCHORS_STEP_KEYS`), the step and the job skipping a quoted key line (`_yaml_key`, the `^    \S` filter), the job's `ANCHORS_JOB_REFUSED` and the workflow's `_yaml_key(ln) == "defaults"` — all deleted. TWELVE NEW: the workflow allow-list admits `defaults`, admits `env`; the job allow-list admits `needs` (X3-M1); the job's key lines unread; a quoted or escaped key read as text (X3-M2); a value anchor/alias read as plain; an UNREADABLE line skipped in silence; an odd indent passes; a key given twice passes; a second plain `verify` passes; a quoted job name passes; the step allow-list admits `shell`/`continue-on-error` — each killed by hand on a scratch copy by its named case. The hook's rule (X3-H1, X3-M3) is in `.githooks/pre-push`, which no manifest can target); 426 -> 431 (backlog #790 r2 fold, CL2-L3: the W-1 step reader is an allow-list (name, run) and the job/workflow refuse their keys in any quoting — five new: the allow-list back to a denylist, the step and the job skipping a quoted key line, the job's `defaults` and the workflow's `defaults` no longer refused; three re-bound to the new text (step-level if, continue-on-error, the verify-only search), names unchanged — each killed by hand on a scratch copy by its named case. CL2-L1/L2 are in `.githooks/pre-push`, which no manifest can target); 418 -> 426 (backlog #790 r1 fold: an unreadable target recorded (X-H1); load_manifests' problems and an unreadable manifest's rc 2 (CL-L2 x2); --anchors with another mode refused (CL-L3); the W-1 reader's step-level if, continue-on-error, exact run and verify-only search (X-M3 x4) — each killed by hand on a scratch copy by its named case); 416 -> 418 (backlog #790: `--anchors` drops its rc-1 return; treats zero manifests as a pass); 417 -> 416 (land-1208b, CI run 48300100996 shard 12: "backlog #588 r2: the run asks for the whole manifest's plan and cuts the selected pool with it" RETIRED, the r1 fold's sibling — the same #795 fix made it equivalent: `sweep_plan(...)[0]` is the loaded table whatever the selection (105 probes: missing, corrupt, wrong schema, fitting, one row, no rows, stale rows x 5 selections x N 2/38/66: costs differ in 0, `why` in 24). The selection now reaches only `why`, which `main`'s PARTITION line reads — answered by "backlog #588 r2: main judges the table against the whole manifest"; the pool the run cuts is `sweep_pool(muts, select)`, answered by its own entries); 418 -> 417 (backlog #795 r1 fold, R1-CX-B1: "backlog #588 r1: the run reads the table without the coverage rule" RETIRED WITH ITS SUBJECT — the run now uses the loaded table under the floor too, so `sweep_plan(...)[0]` and `load_sweep_costs(...)[0]` are the same value for every input (450 probes: missing, corrupt, non-UTF-8, wrong schema, no targets, fitting, one row, stale rows, under the floor, NaN defaults x 3 manifests x 5 selections x 3 N: 0 differ) and its named case was deleted by the fix); 415 -> 418 (backlog #795: a table under the floor is still cut by, its line, its annotation); 410 + 5 at the merge of master into build-481 (2026-12-04): branch 373 -> 410, master 373 -> 378. Branch: 392 -> 400 (backlog #481 build r3 fold: M1 adopter dispatch x2 + refusal side x2, M2 `_stop_`, L1 aliases x3); 388 -> 392 (backlog #481 build r1 fold: H1 exec/kill names, M2 argv, M1 edit_places, L2 alias refusal); 373 -> 388 (backlog #481 plan Task 2: 15 mutations on the early-stop opt-in, routing, probes and D4 verdicts); 372 -> 373 (explain wave 1 S6 review r1, backlog #762: a mutant whose suite exits 4 is NOT CHECKED, never SURVIVED); 370 -> 372 (explain wave 1 S6 plan Task 8, backlog #762: rc 4 = every case that ran passed and N were NOT RUN); master's 370 -> 375 -> 370 (backlog #754, above) nets 0, so the merge is 370 + 3 = 373;   # ⟳ 2026-10-21 r4: +2, SWEEP_RELEVANT_ROOTS — one
    # Master: 377 + 1 at the merge of master into sweep-partition-p6 (2026-12-03): both sides added to base 373. Branch: 375 -> 377 (backlog #649 r1 fold: the deal goes lightest priced load first and the cut keeps room for it — two mutations, one per half of the fix; two more re-bound, not added); 373 -> 375 (backlog #649, Phase 6: cost_coverage's per-target clause is DELETED — its one mutation retired (-1), and three bound to the rule that remains (+3): the clause coming back, the floor counting targets for entries, the refusal text saying the r1 model); 372 -> 373 (explain wave 1 S6 review r1, backlog #762: a mutant whose suite exits 4 is NOT CHECKED, never SURVIVED); 370 -> 372 (explain wave 1 S6 plan Task 8, backlog #762: rc 4 = every case that ran passed and N were NOT RUN); master's 370 -> 375 -> 370 (backlog #754, above) nets 0, so the merge is 370 + 3 = 373;   # ⟳ 2026-10-21 r4: +2, SWEEP_RELEVANT_ROOTS — one
    # Master: 373 -> 374 (backlog #565 r1, Claude M1: `per_dir: int = 2` -> `0` is killed by the real-tree case that now counts the staged docs/reviews files against min(2, files) per real directory; the #217 r2 anchor moved to `ignore=STAGE_IGNORE`, same mutant); 372 -> 373 (explain wave 1 S6 review r1, backlog #762: a mutant whose suite exits 4 is NOT CHECKED, never SURVIVED); 370 -> 372 (explain wave 1 S6 plan Task 8, backlog #762: rc 4 = every case that ran passed and N were NOT RUN); master's 370 -> 375 -> 370 (backlog #754, above) nets 0, so the merge is 370 + 3 = 373;   # ⟳ 2026-10-21 r4: +2, SWEEP_RELEVANT_ROOTS — one
    # entry for the collapse back to `scripts/` only (the hole Codex PROVED with
    # .agents/skills/shared/handoff-path.md, 25/25 -> 24/25) and one for dropping the `docs`
    # exclusion, which would revert backlog #173's pinned decision and its whole saving.
    # ⟳ 2026-09-08 r2 M1: +3, then r3: +8. The r2 fold
    # added THREE behaviours and ZERO manifest entries — cases guarded them, nothing in CI
    # did, and a case is held only by the self-test COUNT ratchet, which sees the number
    # move rather than the coverage leave.
    # ⟳⟳ 2026-09-08, r3 M1 — AND THE ANCHOR NOTE ABOVE IT WAS TRUE ON THE WRONG AXIS, which
    # the reviewer measured on a copy BEFORE the fix rather than predicting it. r2's anchors
    # avoided the branch expression and landed on `mut_unreadable = any(…)` instead — a
    # PREDICATE ASSIGNMENT, indented 8 spaces inside `if not files:`, and r3 H1's fix deletes
    # that line outright. Two entries were orphaned by this fold (that one, and the honest-zero
    # predicate for the FOURTH time on this branch); both are retargeted here, not adjusted.
    # The lesson that survives: there is no anchor a rewrite of its own subject cannot break,
    # so the ratchet is the instrument — every new entry quotes a problem MESSAGE or a whole
    # statement, and `--mutate .` in CI is what will say if one stops resolving.
    "scripts/coverage_verdict.py": 6,
    # ⟳ 2026-09-10: the zero-round gate joins the manifest in the SAME commit that adds it. Five
    # PRs merged unreviewed on 2026-09-09 because a guard existed and nothing ran it; shipping its
    # replacement as manifest debt would repeat the shape at one remove.
    # ⟳ 2026-09-13, 6 -> 23: the final-tree rule, over FOUR review rounds. TWELVE of the seventeen
    # exist because its own reviews found them, and both rounds' Blockings were the SAME class one
    # layer apart — r1: subtracting dirty PATHS credited a file edited again after the round; r2:
    # comparing CONTENT credited a mode-only change. The entry is now mode+blob. Also here: the
    # `guarded_changes` call that no case could reach, the CANNOT-RUN exit code, and the REVIEW GAP
    # escape in both directions including whose absence it is allowed to explain, and the reviewed
    # DELETION that had no entry to compare against — absence is a tree state, and dropping it
    # failed the careful path for the crime of deleting code.
    # ⟳ 2026-09-14, r11: 23 -> 35. TWELVE entries, and every one of them aims at a rule that used to
    # live inside the git-reading gatherer where no case could reach it — measured, eight decision
    # points all surviving mutation with the suite at 77/77, two of them turning a live refusal into
    # a live pass. The rules are now `classify_verdict`, `reviewed_map`, `tail_candidates`,
    # `second_question`, `readable_docs` and `split_nul`; these entries are the proof they can fail.
    # Two of the twelve are the r11 Blocking and High, which are ONE expression pulling opposite
    # ways: the union (a reverted overlay must still be compared) and the intersection (the base's
    # commits must not be charged to this branch).
    # ⟳ 2026-10-20 — AND THE RUNNING TALLY THAT USED TO BE HERE IS DELETED ON PURPOSE.
    # r1 Claude CM2 found this comment claiming "10 -> 17" and "sum 1580" while the code said 21
    # and 1595. I then changed the pin FOUR MORE TIMES in one session and the narrative drifted
    # again each time — a comment that recites a sequence of edits is a second implementation of
    # the number, and this repository has measured that shape drifting seventeen times.
    # So: no intermediate values, only what is true now and why.
    #
    # check-review-decision.py — the ranker's margin/abstention, its reader, and the two
    # entries that pin `review_scope`'s order as the thing the reader prints (it had no
    # non-test caller at all, while two process docs named it).
    # check-decision-scheme.py — the route-escalation promise. Its bulk is the r1 REDESIGN:
    # `routes_tried` is DERIVED from each unit's earlier rows, so a retry is inexpressible
    # rather than refused, and the derivation, the per-unit triggers, the CANNOT-RUN paths and
    # the re-derived starvation ratchet each carry their own entries.
    # ⛔ THREE candidate mutations were REJECTED rather than counted, reasons in the manifests:
    # one equivalent by construction (n1 is the maximum), one killing by IndexError with zero
    # [FAIL] lines, and one equivalent-in-environment (a shallow-clone branch on a full clone,
    # since replaced by the drivable `shallow_refusal`).
    # ⟳ 2026-10-21 r4: 21 -> 22. ONE added (convergence_unreachable re-deriving the clean-round
    # rule instead of calling `round_blocker`, the drift that made the two readers contradict
    # each other from birth). The r4 extraction also ORPHANED FOUR anchors by moving the rule's
    # indentation out of `converged`; those were RE-POINTED, not retired, so they do not change
    # this count — a re-point must be invisible here, and a fall would mean coverage was lost.
    # ⟳ 2026-10-21 r5: 22 -> 23. The FORBIDDEN half of `unreachable_message_sound`,
    # which is the half r5 CODEX proved was absent — my r4 assertions checked only what
    # a message DOES say and passed over one asserting the opposite.
    # ⟳ 2026-10-21 r5 (2nd): 23 -> 25. The prose-matching apparatus was REPLACED by
    # structured tokens after r5 CLAUDE H1+H2 showed a one-token negation passed it and
    # its own list had no falsifier. Net +2: ONE entry RETIRED WITH ITS SUBJECT
    # (`unreachable_message_sound`, deleted), THREE added on the tokens and the renderer,
    # and one RE-POINTED rather than retired because its rule moved rather than died.
    # ⟳ 2026-10-21 ARCH F1: 25 -> 27. The two SHIPPED renderings, pinned.
    # ⟳ 2026-10-21 r6: 27 -> 28. The OUTPUT pin — r6 edited three unpinned body
    # literals and the suite stayed 111/111 while the reader was told the opposite.
    # ⟳ 2026-10-24, backlog #318: 28 -> 30 — `refuted` is in the vocabulary AND answers a finding;
    #   two #329 anchors re-pointed onto the new `ANSWERED` constant, nothing retired.
    # ⟳ 2026-11-21, backlog #680 (2) r2 X1: 30 -> 32 — `parse_round` COUNTS every `findings:` key (1) and
    #   NAMES a field set twice in one finding (1); nothing retired, nothing re-pointed.
    # ⟳ 2026-11-21, backlog #680 (2) r3 C2: 32 -> 33 — `parse_round` finds the findings key by its NORMALISED
    #   name (1); nothing retired; ONE RE-BOUND — r2 X1's key-count anchor, onto `len(fk)`.
    # ⟳ 2026-12-10, backlog #924: 62 -> 88. Re-checks: what makes one (15), what they do to thrashing, the
    #   convergence window and the cap (10), and main()'s wiring (1). None retired; TWO RE-BOUND (the `disposition`
    #   rendering's new wording, and #318's, whose anchor a new clause split).
    # ⟳ 2026-12-10, backlog #924 again: 88 -> 90. `filed` answers by bug hunts, not by round number: a re-check is not
    #   counted (1), nor is a hunt held after the filing (1). None retired; THREE RE-BOUND onto `round_blockers`' callers
    #   and the new wording.
    # ⟳ 2026-12-10, backlog #924 review round 1: 90 -> 119 (the 119th: a mark a round already carries is dropped). Measured from the last bug hunt (4), evidence that must
    # exist (6), the undecidable kind (8), what `filed` and a last fix mean at the cap (8), a rename and a lost document (2).
    "scripts/check-review-decision.py": 119,  # backlog #661 + #656: +7 (severity scale aliases, --subject resolution); Phase 6 round ownership: +10 (round_owner refusals, suffix exemption, candidate scoping, comment strip, recorded_subjects by owner), -1 (the r1 directory-loop mutation: its loop no longer exists); r4: +1 (an unreadable round file refuses for its own candidates)
    # ⟳ 2026-10-23: check-decision-scheme 86 -> 106. Trigger 3 changed its question (route
    # collapse -> a lost bet whose next route was never logged) and the `missed-escalation`
    # acknowledgment row joined. TWO entries RETIRED WITH THEIR SUBJECT — the collapse floor and
    # the collapse trigger's prospective filter, both in the deleted `t3_routes_collapsed` — and
    # THREE re-pointed (t2's last-BET read, the summary line's acknowledgment clause, and its
    # retroactive count), so they do not move this number. TWENTY-TWO added on `lost_bets`,
    # t3/t10 and their wiring, the acknowledgment's validation, and the readers taught to skip it.
    # ⟳ 2026-10-23 r1 fold: 106 -> 113. The acknowledgment became a CLOSING statement and moved
    # off `kind`: SEVEN added (a continued DEFER left to trigger 2, twice; a bet after an
    # acknowledgment; a second acknowledgment; its round count, twice; the acknowledged/unlogged
    # split). Nine RE-POINTED with the rename, and t10's retroactive WARN branch — unreachable
    # from any valid log — went with no entry of its own to retire.
    # ⟳ 2026-10-23 r2 fold: 113 -> 128. An acknowledgment now counts only while the review
    # corpus ON DISK shows its subject ended, converged, at the round it names. FIFTEEN added
    # (each refutation branch of `acknowledgment_rejection`, the rejected class and its reader,
    # main's corpus read and its CANNOT RUN, `review_rounds`' two refusals, and `half_verdict`'s
    # last-line and bold-line rules). Seven RE-POINTED to the signatures that gained `rounds`.
    # Two candidates REJECTED as equivalent: dropping `w != "coordinator"` (a coordinator entry's
    # verdict is always None, so the `v is not None` clause already excludes it) and reading
    # coordinator documents in `review_rounds` (their verdict is never read).
    # ⟳ 2026-10-23 r3 fold: 128 -> 107 — the ONE permitted kind of fall. Rounds 2 and 3 were
    # consecutive fold-induced rounds in the acknowledgment, THRASHING, and it was REMOVED.
    # THIRTY-FIVE entries RETIRED WITH THEIR SUBJECT: the acknowledgment row and its validation,
    # `acknowledgment_rejection`, `review_rounds`, `half_verdict`, main's corpus read, the
    # acknowledged/rejected classes and their trigger-10 reader, and trigger 2's last-BET read
    # (the only non-bet row it skipped is gone). EIGHT re-pointed — three of them back to the
    # text they had on master. FOURTEEN added on its replacement: the closed pin list in
    # `baseline.json` (`pinned_lost_bets`), trigger 3's exemption, and trigger 10's two halves.
    # ⟳ 2026-10-23 r4 fold: 107 -> 111. A pin names ONE BET, (subject, unit, route), so a later
    # loss on a pinned unit is not excused; and a PRESENT null pin list is refused. FOUR added
    # (the route carried by `lost_bets`, the route check, the three-part key, null-vs-absent);
    # THREE re-pointed to the parser's new presence test.
    # ⟳ 2026-10-23 r5 fold: 111 -> 119, the owner's option A. A `continued` DEFER that records
    # `rounds_at_termination` CLOSES its unit: trigger 2 FAILs only OPEN exhausted units, the new
    # trigger 11 WARNs on closed ones, and `validate_row` refuses a bet after a close. EIGHT added
    # (both triggers' filters, t11's guard and wiring, `closes_unit`, the named closed refusal,
    # and the field's two shape rules). Dropping the `continued` clause of `closes_unit` was first
    # written off here as equivalent; ⟳ r6 Codex measured it is NOT — a stopped DEFER followed by a
    # new unit then warns trigger 12 — and two existing cases already go red on it (269/271).
    # ⟳ 2026-10-23 r5 fold, second containment: 119 -> 125. A NEW unit on a subject after one of
    # its units was CLOSED is trigger 12's WARN (a restarted ladder, seen, not forbidden). SIX
    # added: the closure record, the began-after test, the same-subject test, the first-row
    # rule, t12's guard and its wiring. An `unit == closed` exclusion was DELETED rather than
    # mutated: the closed unit's first row is never after its own closing row, so it was dead.
    # ⟳ 2026-10-25: 125 -> 129 — trigger 4 SUSPENDED to a WARN by the owner pending backlog #327;
    #   four entries: back on the FAIL list, suffix dropped, "NOT a pass" dropped, discarded. None retired.
    # ⟳ 2026-12-10, backlog #924: 129 -> 134. Counted in bug hunts: the corpus (1), the shared rule by default (1),
    #   the log's round numbers (1), triggers 4 and 9 (2). None retired; TWO RE-BOUND (both triggers read `hunted`).
    # ⟳ 2026-12-24, backlog #934: 134 -> 135. rounds_total summed over every subject, not the pinned set.
    "scripts/check-decision-scheme.py": 135,
    # ⟳ 2026-11-24, goal node tree Task 9: 7 -> 10. The armed set is DERIVED: the subtraction of
    # UNARMED, the stale-exemption report, and main deriving rather than naming the set (+3).
    # ⟳ 2026-11-24, PR #637 r1 fold: 10 -> 12. A misnamed anchor fails with naming advice, and
    #   the anchor is read by check-anchors' parser rather than a local regex (+2).
    # PR #637 r3 F1: +1 — arming from the strict headers only; the strict-reader entry was REWRITTEN to its inverse (lenient is now the fix): 12 -> 13.
    # backlog #731: 13 -> 13. Three entries REBOUND to the one tokenizer: the claims kept, the any-claim arming, the armed set.
    # comprehensibility-suite Task 4: 16 -> 18. backlog #496's TWO negation entries (`not yet` dropped; a `not` anywhere before the word) MOVED here from goal-tree.json with `NEGATED` (their anchors moved with the line; both expect the new NEGATED case).
    "scripts/check-goal-status.py": 14,  # ⟳ 2026-12-09 43 -> 14 (land-1209b: the Status grammar moved to page_markup.py, and the 30 entries anchored in it moved to page_markup.json with the cases they name, none retired; 1 new — a second HEAD_LINES defined here beside the imported one). ⟳ 2026-12-09 40 -> 43 (comp-suite S3 r6 fold, CL6-L2: 3 new — head_lines splits by str.splitlines again, and each of its two call sites in this script bypasses it; all pinned by case 9.12). ⟳ 2026-12-09 38 -> 40 (comp-suite S3 r5 fold, X5-L1: 2 new — the 🟠 word and the optional word case-fold by Unicode again, `(?ai:` -> `(?i:`; the two r4 case-sensitivity rows re-anchored on `(?ai:`, same case 9.10). ⟳ 2026-12-09 28 -> 38 (comp-suite S3 r4 fold, CL4-L1..L4, the token's edges made exact: 10 new — `\d` digits, any `.` ends the token, a malformed time dropped, no calendar check, hour unbounded, minute unbounded, the 🟠 word case-sensitive, the optional word case-sensitive, STATUS_LINE `\s*` across the newline, a bare Status line not matched; the date-end row re-anchored on `_TOKEN_END`, same case 9.4a). ⟳ 2026-12-09 31 -> 28 (comp-suite S3 Phase 6 redesign, approval is ONE token at the start of the Status value: 9 removed with the free-prose heuristic they anchored in — paragraph bound, negation, quote, backtick, retraction, bare `was`, closer-after, backtick pairing, strike; 6 new — searched not matched, text between state and token, state optional, 🟠 word optional, date end unchecked, whole document read; the 2 `negated` rows re-pointed at case 9.4f). ⟳ 2026-12-09 25 -> 31 (comp-suite S3 r2 fold, CL2-M2 + CL2-L3: 6 new — a bare `was` read as a retraction; the closer-after test dropped; backticks counted not paired; strikethrough read; `isn't`/`un-` ignored; brackets/dash/colon block the negation; 4 re-anchored to the new _not_an_assertion). ⟳ 2026-12-09 21 -> 25 (comp-suite S3 r1 fold, X-H1 + CL-M2: 4 new — negated() blind to emphasis, a quoted sentence read, a backticked sentence read, a retraction read; "approval() ignores a negation" re-bound to the `_not_an_assertion` line, same intent); 19 -> 21 (comprehensibility suite Task 9: approval() reads past the Status paragraph; approval() ignores a negation before the sentence); 18 -> 19 (comp-suite S2 r1 fold, R1-CX-M1: the alive word matched as a prefix again)
    # ⟳ 2026-09-16, backlog #137: 43 -> 47. The anti-drift falsifier changed AUTHORITY — it used to
    # read `schema-gates.yml`'s `docs/` path filters, and that file no longer has path filters,
    # because a workflow-level filter is what made the `schema-gates` check unrequireable. TWO
    # entries were RETIRED WITH THEIR SUBJECT (both mutated `workflow_docs_globs`, which is deleted)
    # and SIX added for the reader that replaced it. ⚠ The orphans were found by RUNNING the anchor
    # check, not by the keyword grep that preceded it — that grep missed both, which is this repo's
    # recorded "a refactor ORPHANS the mutation guarding it", anchors binding by TEXT.
    # ⚠ One of the six SURVIVED on first measurement and the case it named was the reason: a
    # whole-line shell comment is rejected by the `NAME=` match, not by the comment strip, so the
    # case passed for an AMBIENT reason while the clause it appeared to test was unfalsifiable. A
    # case driving a TRAILING comment on a real assignment was added and kills it.
    # ⟳⟳ 2026-09-16, r1 High (codex): 47 -> 50. The suffix ALLOW-LIST fail-open'd by
    # OMISSION — a new gate reading a `docs/…/rules.json` was invisible while the existing
    # gates kept the result non-empty, so the CANNOT-RUN guard passed and coverage shrank
    # silently. Reproduced by the reviewer, not argued. Fixed as a CLASS: `.md` answers *is
    # it prose* and an INJECTED existence check answers *is it a path*, the job the allow-list
    # had been doing by accident. Plus `_joined_path`, because a `pathlib` join holds no
    # `docs/…` literal at all. ⚠ TWO entries were re-anchored (the fix moved their text) and
    # ONE was DELETED rather than kept: `len(parts) > 1` is INERT — mutating it to `> 0` left
    # the suite green, because a one-constant join returns what the per-constant scan already
    # finds. A clause whose removal changes nothing cannot carry a mutation.
    # ⟳⟳⟳ 2026-09-16, r1 BLOCKING 1 (claude): 50 -> 49, and the count was WRONG IN A WAY
    # NOTHING CHECKED. Three entries mutated three clauses of ONE LINE, so all three shared
    # one anchor; `:1019` keys the duplicate refusal on the `old` half alone, refused two,
    # and `--mutate .` returned BEFORE STAGING — zero of 719 mutations ran, in the required
    # `verify` job. ⚠ Declared 50 while the LOADER ACCEPTED 48: this pin had never been
    # compared against the accepted population, only against the file. One entry is gone
    # for cause — the reviewer measured it strictly WEAKER than the entry it collided with
    # (it removed `suffix and` too, which Low 12 showed is unfalsified) and naming the same
    # case, so it added no coverage even once split. The predicate is now one clause per
    # line (`is_gate_data`) so each mutation has its own anchor.
    # ⟳ r1 High 2 fix: 49 -> 52. THREE entries for the completeness falsifier, and the
    # first of them is the one the reviewer pointed out did not exist at all: NOTHING
    # targeted `_gate_sources`' discovery loop, so deleting it left the suite green at
    # 153/153 while two of three gate directories vanished and the gate reported success.
    # ⟳ 2026-09-16: 52 -> 56. FOUR entries for the path-SHAPE guard, which exists because CI
    # and this machine DISAGREED on the same commit (`99f4da56`): 723 attributed locally,
    # 722 in CI, one mutation "RED but printed no `[FAIL]` line". A gate script DOCSTRING
    # mentioning a `docs/` path yields components up to 1450 bytes, and `Path.is_file()`
    # RAISES ENAMETOOLONG on those — except on Python 3.13+, which swallows that errno.
    # Shape is now decided before the disk is touched, so no python version can crash it.
    # ⟳ r2 (claude) 1 High + 5 Medium + 3 Low: 56 -> 61. FIVE entries — the `review_added`
    # DIRECTORY clause (High 1: dropping `p.startswith(REVIEW_DIR)` left the suite green, so
    # ANY added `.md` would have recorded a review round), the retired extension-less rule
    # (Medium 3), the bare-`docs` skip (Medium 2), the TOTAL path bound (Medium 4), and the
    # anti-drift ORDER — which needed `antidrift_verdict` extracted out of `main` first,
    # because the call site was unfalsifiable and the entry written for it SURVIVED
    # (Medium 6). ⚠ One entry was RENAMED rather than re-anchored: it claimed to re-admit
    # the shape that crashed CI, and measured, whitespace already rejects that (Low 8).
    # ⟳ r3 (claude) 1 High + 4 Medium + 3 Low: 61 -> 64. The empty-derivation CANNOT-RUN guard
    # (Medium 2: its case asserted only the exit code, which the COMPLETENESS prong returns by
    # another route, so deleting the guard left the suite green), `PATH_LIMIT`'s VALUE (Medium 5a:
    # the two bracketing cases left a 4,545-byte window, so 4096 — Linux's PATH_MAX, the wrong
    # value for the platform that raised — survived), and `.gitignore` (Low 6: the two prose
    # branches mutually masked, each surviving alone). ⚠ My first PATH_LIMIT cases built their
    # input FROM the constant, so the input moved with the mutation and could never pin the value:
    # literal lengths now.
    # ⟳ r4 (claude) 7 Low: 64 -> 66. The root-`.md` prose fallback (Low 4 — the OTHER half of a
    # mutual mask this lineage has now visited three rounds running: r2 L7 -> r3 L6 -> r4 L4) and
    # `verdict.pr_body` (Low 1 — the SAME "constant wearing a signature" shape this branch closed
    # for `prose_exceptions_cover.declared`, still live in the same file: closing one instance and
    # leaving the only other one is instance-not-class).
    # ⟳ 2026-09-24, backlog #176 round 3 fold, 66 -> 68. The r3 H2 pair, both on rules this file
    #   already had and read by truthiness or identity: `gate_ran` read with `not`, which credited
    #   `"gate_ran": "false"` with having seen the final tree, and `dirty` tested by `is None`,
    #   which let `[]` — a shape a COMMITTED verdict actually carries — classify as a real head
    #   with an empty overlay. Distinct from the two `if False:` entries already on those lines:
    #   those delete the rule, these weaken it, and the four are attributed to disjoint cases.
    # ⟳ 2026-11-03, backlog #426 + its r1 fold, 68 -> 90: the master-delta clear (+9), then the r1
    #   fold (+13) — a failed HEAD `ls-tree` raising, the merged-tree lookup's failure branch, the
    #   shared `merge_onto`, and every merge-attribute source neutralised for `merge-tree`.
    # ⟳ 2026-11-03, r2 fold, 90 -> 94: the per-source `-c` flags and the `info/attributes` refusal
    #   (-6) give way to running the merge in an ISOLATED repository (+10: its environment, its
    #   GIT_DIR, its borrowed objects, its PATH, and its failure to build).
    # ⟳ 2026-11-03, r3 fold, 94 -> 102: both tree lookups list the WHOLE tree and select exact
    #   names (+7: each lookup as a pathspec again, `-r`, `-t`, the precompose `-c`, the exact
    #   selection, the isolated runner's decoding), and the temp dir removed on a crash (+1).
    # ⟳ 2026-11-03, r4 fold, 102 -> 109: every git read captured as BYTES (+6: the shared reader,
    #   `_git`, the isolated runner, both branch-level diffs, `git_text`'s error handler), and the
    #   absent == absent arm of `master_explains` restored (+1).
    # ⟳ 2026-12-08, backlog #870, 109 -> 117: append-only logs count only the branch's own lines
    #   (+8: the `logs` clear in `round_tail`, both subset arms, both master sides, the path filter,
    #   the overlay read, the base passed through the gatherer).
    # ⟳ 2026-12-08, backlog #870 r1 fold, 117 -> 119: the log becomes a MULTISET against ONE master
    #   side (the merge base). -1 (the base side is gone); the three subset arms re-anchored; +3:
    #   the set-for-multiset read, the mode check, the unreadable merge base.
    # ⟳ 2026-12-08, backlog #870 r2 fold, 119 -> 121: +2 (the extra copy compared against ALL copies
    #   the round saw; `_blob_lines` dropping line endings). The fold added both entries and left this
    #   pin at 119; the land-1208 merge sets it, in the merge commit.
    # ⟳ 2026-12-08, backlog #883, 121 -> 130: +9 for the paths master moved since a round (the
    #   candidate set, the overlay arm, both gatherer hand-offs, the three CANNOT RUN reads, the
    #   `diff_argv` end point, and the master-side diff's start).
    # ⟳ 2026-12-08, backlog #883 folds, 130 -> 145: NOTE WRITTEN LATE (2026-12-24, backlog #885). +15: an unknown
    #   `onto`; the round's history (11: unread, its own diff, ABSENT, held, post-image, `-m`, two failed reads, the
    #   overlay, `since`, never asked); master's moves marked and worded (2); the headline's count (1).
    # ⟳ 2026-12-24, backlog #885, 145 -> 147: +2 (the gatherer forgetting what the history bound cleared; the pass
    #   line not naming it). One entry re-anchored: the gatherer's `held` line replaced its filter.
    "scripts/check-review-recorded.py": 147,
    # ⟳ 2026-09-14, r11: this file JOINS the manifest — R4 widened-debt 8 -> 7, removed from
    # `WIDENED_MANIFEST_DEBT` in this same commit, which that rule requires as an identity and not
    # a ceiling. It is the producer half of the mechanism the file above consumes, and it had gone
    # from zero mutations to zero while gaining `reviewed_state`. r11 found THREE of its new rules
    # surviving mutation — two of them regressions of findings earlier rounds had already paid for
    # (r3's "a deletion is RECORDED, not skipped" and the producer half of r2's mode contract) —
    # plus a case that could not fail at all, because the fixture held no file matching its own
    # subject. Nine entries: the two the earlier rounds bought back, the destination-mode read, the
    # throwaway index, the unchanged-file rule, the null-vs-empty distinction, the recorded prompt,
    # and repository redirection in both directions.
    # ⟳ 2026-09-23, THE VERDICT-PATH COLLISION — 12 -> 16, and it is the THIRD measured
    # instance of one defect: `verdict_path` DERIVES the verdict name from `--out`'s basename,
    # so the namespace has no allocator and two reviews choosing the same output name write the
    # same file. A round-3 run with `--out codex-r3.md` overwrote a COMMITTED
    # `codex-r3.verdict.json` from an earlier session; both records honestly said
    # `"review": "codex-r3.md"`, so the stem cannot tell them apart. ⛔ `check-review-recorded`
    # catches a MISSING verdict and the overwritten file shows as MODIFIED, not ADDED — so
    # nothing in the repo could see it. FOUR entries, because the rule has four directions and
    # three of them are ways to be wrong in the SAFE-LOOKING direction:
    #   * the refusal dropped (the defect itself);
    #   * `tracked is None` read as answerable — the RULE's fail-open;
    #   * ⭐ git's rc=128 read as "not tracked" — the FETCH's fail-open, which SURVIVED 101/101
    #     until a case drove it. git answers three ways and the first two cases drove two of
    #     them. ⟳ r4 M1: the reason first written here — "`--out` lives outside the repo, where
    #     rc=128 is what you get" — is FALSE at the call site, because the query is made on
    #     `vpath`, which is always joined under `REPO_ROOT`. What reaches it is `REPO_ROOT` not
    #     being a git repository: this very harness stages a `copytree` with no `.git`.
    #   * the explicit `--verdict` escape removed — the OVER-refusal direction, which would
    #     break the legitimate replacement and teach callers to route around the guard.
    # ⟳ 2026-09-23, backlog #176: 28 -> 29, AND THE CARDINALITY IS THE LEAST INTERESTING PART OF
    # THIS MOVE — THIRTEEN ENTRIES WERE RETIRED AND FOURTEEN ADDED. A pin that only counted would
    # have read +1 and said nothing about a manifest whose membership changed by 93%.
    #
    #   ⑴ RETIRED WITH THEIR SUBJECT — 13, the only sanctioned kind of fall. Every one of them
    #     mutated the ALLOCATOR for a namespace derived from `--out`'s basename: `run_token` and
    #     its three inputs, `TOKEN_HEX`'s width, `verdict_collision` in three directions,
    #     `path_is_tracked`'s fail-open, `refusal_verdict_path`, and `build_probe_repo`, which
    #     existed only to build the world `path_is_tracked`'s cases needed. That namespace is
    #     GONE — the caller supplies the review's identity — so the code the anchors name does not
    #     exist and the entries are retired with it rather than orphaned. ⚠ The four entries
    #     recorded immediately above (2026-09-23, "THE VERDICT-PATH COLLISION") are among them:
    #     they were correct about the instance in front of them and the architecture review
    #     convened on THRASHING found the root one layer down.
    #
    #   ⑵ ADDED FOR THE NEW BEHAVIOUR — 14, and they are not a translation of the old ones. Three
    #     hold the IMPORTED filing grammar (a private suffix rule, a defaulted writer, the
    #     coordinator counted as a half); two hold the CI JOIN KEY, which is the whole point of
    #     #176 and whose killing case is driven through the shipped `check-review-rounds.
    #     verdict_problems` rather than a copy of it; two hold the PROMOTION's destination; three
    #     hold the one overwrite policy in its three directions; one holds the second call site
    #     asking the filesystem again; one holds the promoted file's CONTENT; and two hold the CLI
    #     — the retired `--verdict` naming its retirement, and `--review-id` staying REQUIRED.
    # Every anchor was verified to resolve exactly once AFTER the code was final, and all 29 were
    # driven against a green control: 29 killed, 29 attributed via the case each names.
    # ⟳ 2026-09-23, folding review-identity-176 round 1: 29 -> 40. ELEVEN added, none retired.
    # FOUR restore r4 M5, whose entry this slice retired under an argument that covered the
    # deleted ALLOCATOR and not the invariant — *a refusal must not write to the path it is
    # protecting* — which the slice then violated with a new refusal: the refusal namespace
    # collapsing onto the protected path, the selection ignoring `refused`, the record
    # dropping the field the consumer reads, and `main`'s refusal branch dropping the flag
    # (that last one killed through a SANDBOXED end-to-end drive, because a call site is
    # exactly what pure cases cannot reach). THREE hold the one-segment rule on --review-id
    # (H1) at the predicate, its two clauses, and the gate that applies it. THREE hold the
    # --out location refusal (M5) in both directions plus its wiring — the condition three
    # texts asserted the quarantine safety on and nothing enforced. ONE holds the exit code
    # that separates "the gate ran and the review is not filed" from CANNOT RUN (M4).
    #   ⚠ THE TWO --out ENTRIES OVERLAP THEIR ANCHORS ON PURPOSE, and they are different
    #     behaviours verified by ATTRIBUTION rather than by assertion: one DROPS the
    #     subdirectory arm (under-refusal — 2 red cases) and one refuses the COMPLEMENT
    #     (over-refusal — 9, including the documented scratch shape, which is the direction
    #     that would teach callers to route around the guard). The r11 `tail_candidates`
    #     split is the precedent for clearing the duplicate-anchor rule this way.
    # ⟳ 2026-09-24, folding round 2: 42 -> 45. FOUR ADDED, ONE RETIRED WITH ITS SUBJECT, AND THREE
    # RETARGETED — one of which had gone orphaned on the previous fold and was caught by CI.
    #   ⑴ RETIRED — 1, A SANCTIONED RATCHET FALL. `r2: reserved device names stop disqualifying an
    #     id` is gone because the RULE is gone (r2 Claude half, M2). It was wrong in both
    #     directions — measured, `aux-tokens-r1-codex`, `com1-migration-r1-codex` and
    #     `prn-cache-r1-claude` were REFUSED while the genuinely reserved `CON.md-r1-codex` and
    #     `NUL.json-r1-codex` were ADMITTED, because `split("-")[0]` is not the Windows rule, which
    #     keys on the base before the first PERIOD — and its stated justification was false: all
    #     three `runs-on` lines in `.github/workflows/` are `ubuntu-latest`. ⚠ The entry was KILLED
    #     THROUGH THE CASE THAT ENCODED THE ERROR, so it was a green guard over a property the code
    #     did not have; repairing the token would have kept a rule protecting nothing measured. The
    #     same reason is written above `MAX_ID_LEN` in `scripts/codex-review.py`, at the code.
    #   ⑵ RETARGETED — 3. `r1 H1: the relative components` and `r2: whitespace` moved when the
    #     predicate became `segment_problem`, which RETURNS THE RULE IT BROKE (M3); `r1 H1:
    #     review_identity stops applying the one-segment rule` moved with its call site.
    #   ⑶ ADDED — 4. TWO hold M4's boundary, which the previous fold stated as VERIFIED and was
    #     not: its "AT the cap" case was 199 against a cap of 200, and the reviewer drove
    #     `> 200 -> >= 200` SURVIVING at 162/162 — one entry mutates the comparison, the other
    #     moves `MAX_ID_LEN` so the two cases cannot silently agree with a cap that shifted. TWO
    #     hold M3: the reason returning the WRONG rule, and the reason being computed and dropped,
    #     which is the state the message was in before this fold.
    # ⟳ 2026-10-29, backlog #121: 45 -> 49 — the head is the REVIEWED tree's, named in the record;
    #   r1 (PR #439) 49 -> 57 — Codex runs there, under the same git environment, and the --out
    #   refusal and the watch cover that tree's docs/reviews. r2 57 -> 60 — `--out` is resolved
    #   through its symlinks before `..` (four added), the lexical-spelling entry retires with the
    #   comparison it mutated, and two M5 entries are rebound. r3 60 -> 64 — the --out refusal
    #   also compares by IDENTITY (`same_dir_or_inside`), for a case-folding volume. r4 64 -> 66 —
    #   the refusal is ONE identity rule over each whole checkout, so the r1 M5 "only the root" and
    #   r2 X5 "trees unresolved" entries retire with the comparisons they mutated; four added for
    #   the exclusive-create-and-rename capture (X2, X3) and the device half of identity (X4).
    #   r6 66 -> 67 — the refusal also compares each checkout's RESOLVED docs/reviews (X1, a
    #   regression against master when docs/reviews is a symlink out of the checkout).
    #   r7 67 -> 71 — master's rule is kept VERBATIM beside the identity rule and either refuses
    #   (X1, a symlink nested in docs/reviews): the OR's master branch, its reviewed-root half, its
    #   lexical reading, and main asking it before --out is resolved.
    #   backlog #508 71 -> 76 — the reviewer's answers to the merge gate's flagged lines: the finding-wins
    #   rule, the whole-line match, the block appended in main(), the answers in the OK verdict, the field.
    #   ⟳ #508 r1 76 -> 84 — the parser: loose dissent (2: the line rule, the id's case), strict assent
    #   outside quotes (fence and comment: 6 — the gate, the comment open, its continuation, its close,
    #   the fence close, the fence character).
    #   ⟳ #508 r2 84 -> 87 — the free-text parser is REPLACED by one answers section: the mention rule and
    #   the six fence/comment entries are deleted with their code (-7); three re-anchored; ten added (a
    #   malformed line skipped, only its ids, the id's case, the FIRST section, no VERDICT: stop, a blank
    #   line, a loose heading, no section read whole, an empty finding, no right-strip).
    #   ⟳ #508 r3 87 -> 91 — ONE heading (r3 m1): a second heading not malformed, an id after VERDICT: not
    #   malformed, the malformed tail judged only in the loop, findings only before VERDICT:. Five re-anchored.
    #   ⟳ backlog #614 (PR #678 redesign): 91 -> 95 — a half-named --prompt-file refused at the source: the call
    #   site, a narrowed private copy of the shape (identity), the rule named in the refusal, the rule accepting all.
    #   ⟳ backlog #793: 95 -> 95 — the narrowed private copy LEFT with the copy (the shape is check-review-rounds'
    #   now, and its narrowing is that file's mutation); one new: the suggested name sliced from the basename again.
    #   ⟳ #793 r1 L-b: 95 -> 96 — an unwritable verdict after a FILED review told to re-run (rc-0 branch dropped).
    #   ⟳ wave 2 P-T (verdict started_at/ended_at): 96 -> 101 — main's call drops both, keys written when not passed,
    #   started_at defaulted to the clock, taken before the refusal checks, re-taken per candidate.
    #   ⟳ P-T r1 (CL-M1, CL-L2): 101 -> 104 — ended_at stamped before each run_codex call, after the first candidate
    #   only; ended_at's value written under started_at.
    #   ⟳ 2026-12-24 backlog #908: 104 -> 105 — the self-test's python stub naming its interpreter unquoted.
    #   ⟳ 2026-12-24 backlog #1052: 105 -> 111 — no reasoning effort passed; the default passed whatever was asked;
    #   the verdict, then the first line, naming the default instead; an effort on a refusal; --effort taking any words.
    #   ⟳ 2026-12-24 build-review-lows r2 fold: 111 -> 112 — a codex not on the PATH counted as started. 5 re-anchored.
    "scripts/codex-review.py": 118,  # 112 -> 119 (backlog #1062) -> 118 (backlog #1053: the stand-in writer and its entry moved to fixture_git.py)
    # ⟳ new (review-round cap, 2026-10-31): a Claude half's verdict — one entry per refusal, plus the
    # three fields a consumer reads (gate_ran, the full head, the clean overlay). ⟳ PR #457 r2: 19 -> 21,
    # the fixed-position reads (the `\n` split, the unstripped first line); seven retargeted.
    # ⟳ backlog #508: 21 -> 23, the filed review's answers into the record (call site and field).
    # ⟳ backlog #614: 23 -> 25, the half-named --prompt refusal (its call site, and the value it is asked of).
    "scripts/record-review-verdict.py": 25,
    # ⟳ 2026-09-07, R4 manifest debt 7 -> 6. Writing these found FIVE of the guard's 16 cases
    # unable to fail via the mechanism they are named after — all one shape: the FIXTURE used an
    # input that a DIFFERENT rule filters first, so the named rule was never reached.
    #   * `lib/…` and `parse.ts:42` are stopped by the lowercase-prose rule, not by the path and
    #     file:line guards those two cases are named for. Both only bite when the first segment is
    #     CAPITALISED (`MyModule/index.ts` -> `MyModule`, `Parse.ts:42` -> `Parse`).
    #   * `epsilon` and `omega` are lowercase, so the mode-reset and prose-termination branches
    #     could both be deleted and the cases stayed green. MEASURED, then capitalised.
    #   * `all(t > num for t in owners)` was unfalsifiable: every fixture symbol had exactly ONE
    #     producer, and with one owner `all`/`any` agree and `>`/`>=` agree.
    # ⟳ 2026-12-19, review explain-wave2-plan-amend1 r1: 9 -> 10 — a lettered heading (`### Task 5b:`)
    # is a task of its own; the digits-only heading folded it into the task above, unchecked.
    # ⟳ 12 -> 10 (review explain-wave2-plan-amend1 r3, redesign retreat after thrashing): the bare-file-name
    # skip (r1) and its tracked-file narrowing (r2) are REMOVED with their two entries — each round's fix to
    # that skip drew the next round's finding (r2 Codex MEDIUM, r3 Claude LOW), and it served one false
    # positive in a done plan that CI does not read.
    # 10 -> 13, backlog #1006: a repeated task key is a fault, a lettered task is no repeat, and a fault stops the run.
    # 13 -> 20, backlog #1007: an unreadable task heading with interfaces under it is a fault (any case, any number), and
    # four bounds: prose, a code fence, a part with no interfaces, and the interfaces of the next task.
    # 20 -> 24, backlog #1006 and backlog #1007: a fenced heading ends no text, fenced interfaces are no interfaces, heading
    # faults come before the stop on a plan with no interfaces, and that stop itself.
    "scripts/check-plan-task-order.py": 24,
    # ⟳ 2026-09-08, the plan-mode retirement. A NEW file, 8 entries. It fences the tag grammar
    # this very script used to parse, and it exists because retiring plan mode removed the only
    # reader those tags ever had — so `no plan embeds code` went from enforced to merely true.
    # ⚠ Three of the eight are on the FENCE RULE, and that is where the defect actually was: the
    # first version had no fence rule at all, on a claim about `extract()` written from reading
    # it. Its first live run flagged a committed review document, and running `extract()` on
    # those exact bytes returned `files=[]` — the parser had never seen the tag. The mutations
    # pin each branch of the rule that replaced the guess (column-0 opens, indented does not,
    # the skip ends at the closing fence), because a rule derived from a measurement is only as
    # durable as the case that re-takes it.
    "scripts/check-plan-file-tags.py": 18,
    # ⟳ 2026-10-29, backlog #393: the plan-leak push gate joins at 32, declared sum 2512 -> 2544,
    # pinned in the commit that creates it. Each entry is killed by the case it names.
    # ⟳ same day, the owner's 8-word window and the LOCAL-only phrase: +6 for the phrase channel, -> 38.
    # ⟳ PR #443 r1, the REDESIGN onto git's pre-push hook: the entries are rebuilt over the new rule and
    # entry points (one per Codex input X1-X11, the installer and --status), -> 54; then +11 for the
    # security review's folds (commit/tag/path metadata, the SessionStart enable-or-warn), -> 65; then the
    # second pass (added paths from --diff-filter=A, tags peeled): -2 header-path entries, +5, -> 68.
    # ⟳ PR #443 r2 (SPLIT): +8 for the folds — forced diff prefixes and the unreadable-path refusal (F1),
    # GIT_NO_REPLACE_OBJECTS (F4), the absolute hooks path and its upgrade (F3), the redacted NAME hit (F5) -> 76.
    "scripts/check-plan-leak.py": 77,  # 76 -> 77 (backlog #798: a raise's message keeps the got-delimiter unbroken; killed by the new case)
    # ⟳ 2026-11-01, backlog #438: the per-PR battery runner joins at 23, pinned in the commit that creates it.
    # Each entry is killed by the case it names: the three FAILS-IF lines of the row, CANNOT RUN, the tracer.
    # ⟳ PR #465 r1 fold: 23 -> 10. The skip ledger, its tracer and its digest are DELETED (both halves reproduced
    # false greens through them; the skip saved ~50 s of 8m39s), so 17 entries are retired with their subject,
    # not orphaned; 6 survive (exit status, NOT_LOCAL, empty set, --base, moved manifest) and 4 are new (the
    # run's exit code twice, the other ci.yml jobs printed OUT OF SET, an untracked manifest counting as moved).
    # backlog #402 (PR #450 r1): 10 -> 12, the count check runs SCOPED locally and a stale SCOPED_LOCALLY name refuses.
    # ⟳ backlog #1021: 12 -> 23. `verify` is split into halves joined by an aggregate `verify`; +11 for the split guard
    # (`split_problems`: always(), unjoined half, half keys, timeout cap, duplicate step, setup exemption, the one results
    # step), `--results` (a skipped half) and the gate set read across the halves (all, deduped, `needs:`).
    "scripts/gates-for-pr.py": 72,  # backlog #1071: 71 -> 72 (a job that publishes `outputs:`). ⟳ backlog #1070: 66 -> 71 (`--results` refuses a manual run off master, and an unset event or ref). ⟳ backlog #1026 r3 fold: 64 -> 66 (CL-5: a comment after a step key's value, after the results step's `NEEDS:` line). ⟳ backlog #1026 r1 fold: 50 -> 64 (CL-1: a value left open on its line, both quote escapes, a key or list item, bracket matching, a block scalar's body and its end, a quote inside a plain entry; CX-1: a value on a job id's line, a comment there; CX-3: a trailing comment; CX-4: why `name:` is refused; CL-3: a half's one-line `strategy:` and its non-number timeout). ⟳ backlog #1026: 43 -> 50 (a half held to a closed key set; no job may carry `name:`; an unplaceable `jobs:` entry; an unbracketed `needs:` list; the aggregate's timeout read, and 0 refused; the `verify-` prefix in any case). ⟳ backlog #1021 r4 fold: 41 -> 43 (C4-1: workflow_problems reading a text whose line breaks are not only `\n`; line_break_problems never comparing splitlines() with split('\n') — each killed by hand on a copy by its named case). r3 fold: 39 -> 41 (R3-1: the top-level allow-list replaces the defaults/env and jobs-count clauses, -2; its allow-list, its unreadable-line refusal, the tab refusal, a key given twice, +4). r2 fold: 34 -> 39 (C2-1 the aggregate fails closed at its step-dash indent; C2-2 workflow-level defaults/env, a second jobs key, a twice-defined job, and the call into split_problems). r1 fold: 23 -> 34 (C1-M2 + CX-F1 allow-list clauses, CX-F2 setup name+command)
    # 2026-12-24, backlog #1024: the before-a-push runner of verify's fast steps, a NEW manifest: what may never run, each
    # NOT RUN reason, a stale hand-written entry, an unreadable plan, the step's isolation (environment, HOME, `gh`, the
    # limit and its group kill), serial steps, and every refusal and exit code of `main`.
    "scripts/pre-ci-gates.py": 111,  # backlog #1110: 110 -> 111 (a step's limit is twice CI's; 2 re-bound). r3 fold: 96 -> 110 (CL3-1 and CL3-4: a line the splitter does not know refuses the plan; CL3-2: the shell's own words; CL3-3, CL3-5, CL3-6: the pin note, non-UTF-8 files, SIGHUP and SIGQUIT)
    # ⟳ 2026-08-31, backlog #76/#77: the shared page chrome. Adding it found TWO
    # vacuous cases of my own — a "dirty tree" assertion compared against a
    # NON-repo, so it differed by the UNKNOWN text and never by the dirty flag,
    # and the git-cannot-launch branch was unreachable from a temp dir.
    # ⟳ 2026-10-18 (backlog #300): 11 -> 20. Nine entries for the reachability guard;
    # one of them — "the has_control gate is dropped from reachability" — exists only
    # because it SURVIVED first, masked by a fixture that tripped the next gate.
    # ⟳ 2026-10-18, r1 fold: 20 -> 31. The r1 redesign ORPHANED 7 of the 20 (the pin
    # moved from sticky to a script-applied fixed class), and SIX new behaviours had no
    # mutation at all — the duplicate-id refusal, the consumer refusal and the
    # comment-stripping all survived deletion with 111/111 green.
    # ⟳ 2026-10-18, the r5 fold: 45 -> 51. SIX entries whose subject is THE DECLARED BOUND
    # rather than a behaviour — five tighten the scan to handle one of r5's out-of-scope
    # shapes, the sixth deletes the subject sentence from `assert_wired`'s docstring. They
    # exist because the bound is the fix: the owner chose "narrow the subject", and a bound
    # nothing can falsify is a sentence. ⚠ Every one was measured as a sever BEFORE being
    # written here, and two of the first five did NOT redden — the nested-<noscript> sever
    # was patching a branch the nesting does not happen in, and the CSS-comment case was
    # asking the REGEX while the fix would land on the GUARD, so it stayed green at 163/163.
    # Both are now pointed at what the code actually sees.
    # ⟳⟳ 2026-10-18, the 2b fold: 51 -> 59. Eight entries for "under the title AND
    # pinned": the top edge, the slot's reservation, the slot wrapper, a DOUBLE bar (rounds
    # 2 and 4's duplicate-id defect, now mutated rather than argued), the conditional pin,
    # the measure-while-unpinned feedback guard, place_bar's insertion point and its shield.
    # ⚠ Three EXISTING entries were re-anchored, not added — `bottom:0`, the <body>
    # reservation and `classList.add` are spellings this fold removed, and an entry whose
    # anchor is gone reports NOT MEASURED rather than failing, which is how two orphans rode
    # this branch unnoticed until the real harness named them.
    # ⟳ 2026-10-19, the r6 fold: 60 -> 64 net. FIVE added (the pin threshold, the tail's
    # source, the re-arm, the comment strip and its space-not-deletion rule) and ONE
    # RETIRED WITH ITS SUBJECT: "CSS comments are stripped AT THE GUARD" described a
    # TIGHTENING, and round 6 applied that tightening, so the behaviour it mutated is now
    # the delivered one. Its inverse carries the coverage. That is the one sanctioned kind
    # of fall — the entry is retired because its subject is gone, not orphaned.
    # ⟳ 2026-10-19, r6 CLAUDE fold: 71 -> 70. ONE entry retired on the reviewer's argument —
    # `ctls=[]` exercised the `m===Infinity?0:` fallback, which is unreachable on the
    # delivered path, and never tested the property its name claimed; it was killed purely
    # by a substring vanishing. The whole tail computation is now covered by an entry that
    # severs it as ONE exact expression, which is what the reviewer's two green severances
    # showed was missing.
    # ⟳⟳ 2026-10-19, the r7 fold: 74 -> 83. NINE, each measured as a sever against the
    # delivered file BEFORE being written here, and five are round 7's own findings: no
    # re-measure on unpin (the bound I had written was FALSE), the pin's state guard, the
    # own-id helper plus its two reported elements, slot selection, interactive ancestors,
    # and the TWO theme-persistence statements the switcher's identical calls were hiding —
    # the reviewer deleted theme persistence entirely with the suite at 201/201 green.
    #
    # ⚠ FOUR OF THE NINE ANCHORS WERE DERIVED, NOT TYPED, and that is a lesson about this
    # file rather than about these entries: every exact-expression CASE added here creates a
    # SECOND occurrence of the emitted text it asserts, which silently breaks any anchor
    # keyed on that text. Hand-anchoring failed four times in one session before the anchor
    # was computed by widening backwards until the block occurs exactly once.
    # ⟳ 2026-10-19, the r8 fold: 83 -> 88. FIVE — the slot-vs-bar question r7's own fix got
    # one `.chrome` wrong, its fallback, the interactive DECREMENT that had no shield while
    # its increment did (the comment demanding exactly that guard is the line after the
    # counter's declaration), the refresh assertion the sibling span was satisfying, and the
    # interactive set itself.
    # ⟳ 2026-10-19, the r8-codex fold: 87 -> 89. The per-slot reserve (r8 High: a
    # document-level reserve consumed by a CLASS selector inflated a slot nested inside the
    # bar being measured — 225 -> 1965px in two seconds) and `assert_wired`'s label, which
    # the reviewer severed while the suite stayed green: dropping it from KNOWN_UNVARIED was
    # lexically correct and the parameter was still indistinguishable from a constant.
    # ⟳ 2026-11-26, dashboard-retire S3 Task 14: 114 -> 117. The WCAG formula moved in from the
    # retired generator, with one mutation per term: the channel weights, the lighter-over-darker
    # ordering, and the 0.05 flare term.
    # ⟳ 2026-12-24, backlog #1045: 118 -> 119. The kept parse dropped, killed by the parsed-once case.
    "scripts/page_chrome.py": 120,  # 119 -> 120 (backlog #1092: home_path leaves a ~ as it is). 117 -> 118 (backlog #798: a raise's message keeps the got-delimiter unbroken; killed by the new case)
    # ⟳ 2026-09-16 — `peer-sites.py` arrives WITH its manifest rather than as debt, which is
    # backlog #122's lesson applied at birth: that file spent months unratcheted and seeding it
    # immediately found two live defects. Probing these seven before shipping found three more in
    # the new script itself, one of them a fail-open (`changed_lines` returned an empty set on a
    # git failure, indistinguishable from "nothing changed").
    "scripts/peer-sites.py": 27,  # 25 -> 27 (backlog #775): a SyntaxError escaping a thunk case is attributed, and the got-delimiter break-up is load-bearing
    # ⟳ 2026-09-16, backlog #122 — `explainer-serve.py` joins the manifest. It was the largest
    # UNRATCHETED file in `scripts/`: 149 real cases, none ever shown able to fail, on a server
    # that emits pasteable shell commands. Seeding it immediately found TWO surviving mutations —
    # `SERVABLE` could be widened to serve `.env.local`, and `SRC_REASONS` could gain a member —
    # both now cased. ⚠ The 17 entries are deliberately NOT one-per-function: an entry is admitted
    # only when its kill is ATTRIBUTABLE, which `check-plan-code` decides by matching `expect`
    # against a parsed case name by EXACT EQUALITY.
    # ⟳ CORRECTED 2026-09-16 by round 1's review, which MEASURED the claim this comment first made
    # — that a raise-dying case "can never be named". **False.** Feeding the real `parse_fail_names`
    # and the real matcher an `expect` carrying the full `{name} — AssertionError: {msg}` string
    # attributes fine, because `_Forbidden`'s message is built from two call-site literals and is
    # deterministic. The honest bound is narrower and survives being checked: naming a raise kill
    # means embedding the exception type AND message, which is unattributable the moment that
    # message carries runtime data — the same sweep produced a `ValueError` naming a machine-
    # specific temp path — and couples the entry to one failure mode of the case even when it does
    # not. That still supports converting the raise to a value (the case `driving /src/ never
    # consults the environment`), which is why the decision stands and only its reason changed.
    # ⟳ 2026-10-22 (work lines, always current): 46 -> 48 — the `work-lines` Refresh allow-list
    # entry, and the STALE_EXEMPT set that makes its empty source list a stated decision.
    # ⟳ backlog #389: 48 -> 48 net — two entries RETIRED with the work-lines page (its Refresh
    # allow-list key and its STALE_EXEMPT entry no longer exist), two NEW for the redirect from its
    # url to the frozen archive (the do_GET branch, the .html url).
    # ⟳ #389 round-1 fold: 48 -> 50 — retirement moves from URL spellings to the CANONICAL page
    # (X2 + C1): the url-map entry retires, three new pin the canonical match, the index filter and the
    # root-only scope; the redirect and the no-extension rule are re-anchored on `page_candidates`.
    # ⟳ #389 round-2 REDESIGN to identity: 50 -> 54 — three round-1 entries retire with the canonical-path
    # rule they pinned (raw url, name-only index, subdirectory); seven new pin `retired_as`: (a) the name,
    # its casefold, its normalisation, its root-only scope; (b) samefile, its symlink exclusion; and the
    # index calling it. The decode-before-extension entry re-anchored (its line is now repeated).
    # ⟳ #389 round-3 (route SPLIT): 54 -> 59 — the symlink chain is walked link by link in ONE classifier.
    # Two r2 entries retire with the name-or-final-file rule (the bare name check, the name-only index);
    # seven new pin every traversed name, the walk itself, the root bound, the hop bound, the 403, the
    # index's call and the no-file name; (b) now pins hard links, and its symlink exclusion is re-anchored.
    # ⟳ #389 round-4 (terminal) fold: 59 -> 61 — classification and serving share ONE selection
    # (`served_candidate`): the named mismatch mutation, and serving a non-file candidate.
    # ⟳ #389, CI red on PR #434 (Python 3.12 raises RuntimeError from resolve() on a loop): 61 -> 62 —
    # every serve/index resolve goes through `resolve_or_none`; one entry pins RuntimeError in it, and the
    # raw-containment entry is re-anchored onto the helper's call.
    # ⟳ backlog #497 (the owner 2026-11-04 01:07, refresh on a click): 62 -> 64 — the goal tree's own
    # 60 s rebuild bound, and the timeout reply naming the bound it actually waited.
    # ⟳ same day, review round 2's fold: 64 -> 65 — the rebuild gets only what is LEFT of the click's bound (X2).
    # ⟳ backlog #408: 68 -> 69 — a Refresh press routes through regen-pages.py `--page <key>`, each key as itself.
    # ⟳ its review round 1 (Codex X3): 69 -> 72 — the runner in a process group of its own, SIGTERM before
    # SIGKILL on a Refresh timeout, and the press wired through `run_in_group`.
    # ⟳ its review round 2 (F4): 72 -> 73 — the post-SIGKILL drain of a Refresh timeout is BOUNDED.
    # ⟳ backlog #627: 73 -> 87 — the serve-source rule (overlay only on master's base, an unedited page is
    # master's), the fetch's rate limit, bound, failure recorded and cleared, the footer, the yellow bar, preview
    # detection, master's bytes for an overlay, the no-copy notice, a merged page served, the suite refusal armed,
    # and (87) no fetcher built inside the suite.
    # ⟳ #627 review round 1: 87 -> 105, none retired (nine re-anchored to the one chooser) — the handler's fetch
    # note, poke, ?source=local, /_rev's resolver, kind and failed flag, the suite whitelist, an unreadable object,
    # / and /latest from master, a local link, the merge-base ancestor, case folding, the bar's quoted href, a poke
    # never waiting on another's fetch, a running fetch said, the port range, the 'committed' label, the base prefix.
    # ⟳ #627 review round 2: 105 -> 112, none retired (four re-anchored: the fetcher guard, the page poke, the
    # index's page list, the port range) — a local retired verdict losing to master's page and the retired name
    # asked first (Codex M1), the fetcher's copy guard (M2), the index's poke and its fetch note (M3), and
    # port_from's ASCII shape and caught int() (m4).
    # ⟳ 2026-11-13, backlog #625: 112 -> 116 — the Ask panel reaching the page, /_rev folding the questions in, and
    # a fault in either SAID (the panel on the page, the revision as `:ask-failed`).
    # ⟳ 2026-12-03, backlog #748 Phase 6 follow-up (d154a848): 197 -> 199 — two mutations pin the both-ends stop case.
    # ⟳ 2026-12-04, transcript-page (PR #699): 199 -> 211 — /transcripts is REGISTERED (an optional "transcripts" key
    # in explainer-pages.json), never imported, so the explain wave-1 install runs without it: 12 added (a registration
    # with no runner; the transcripts name not a bare .py; a present file not checked to resolve inside scripts/; an
    # ABSENT file refusing the registration; the path not recorded; a gone file loaded anyway; a reload per request; a
    # failed load left in sys.modules; not-installed answered 500; GET without its cross-site check; the module's
    # refusal ignored; the index linking an uninstalled module), none retired, 1 re-anchored (the extra-key check).
    # ⟳ 2026-12-04, transcript-page (PR #699) round 5 (R5-CL-B1): 211 -> 214 — the transcripts loader re-checks
    # containment at LOAD time: 3 added (the load checks is_file() again, which follows a symlink out of scripts/;
    # the index links a module resolving outside scripts/; that refusal answered as a 404 not-installed), none
    # retired, 2 re-anchored (a gone file loaded anyway; the index linking an uninstalled module).
    "scripts/explainer-serve.py": 337,  # 2027-01-01 backlog #1147: 336 -> 337 - the goals page looked for in the home folder; 2 re-bound. 2027-01-01 backlog #1146: 332 -> 336 - the suite's folder with a space; the fake git's three files by name. 2026-12-31 backlog #906 r1 fold: 331 -> 332 - the clock guard reads what a value was saved from; 1 re-bound. 2026-12-31 backlog #906: 329 -> 331 - a git that ignores SIGTERM is SIGKILLed; the clock guard sees a fixed sleep. 2026-12-30 backlog #1115 cut 1: 328 -> 329 - the goal tree page looked for in the home folder; 1 re-bound. 2026-12-26 explain wave 3 Task 2 (cut J): 327 -> 328 — the features page looked for in the home folder. ⟳ 2026-12-24 backlog #928 r1 fold: 326 -> 327 — 1 added: request_stop asks a silent listener twice. None retired, none re-anchored. ⟳ 2026-12-20 explain-w2-t11 r1 fold: 323 -> 326 — 3 added: generated_page sends backlog-table to GENERATED_DIR again, away from the served page /_stale reads (Codex CX-M2); generated_page sends every page to the served root (the SERVED_ROOT_PAGES membership ignored); generated_page leaves a relative served root relative (Codex CX-M1). None retired, none re-anchored. Each killed by its named case on a git-archive copy beside a green control. ⟳ 2026-12-15 backlog #966 r1 fold: 319 -> 323 — 4 added: a registered-but-not-installed transcripts module left out of the Standing block (Codex High); that row given a link, so a module resolving outside scripts/ is linked; a dated REGENERABLE key registered (Codex Medium = Claude I4); the dated-list placeholder dropped (Codex Low = Claude L2). None retired; two re-anchored to the `installed = ...` line (the index linking an uninstalled module; linking one resolving outside scripts/), same intent. Each killed by hand by its named case on a staged copy beside a green control. ⟳ 2026-12-15 backlog #966: 314 -> 319 — 5 added: the Standing block not built from the registered table; the dated list keeping undated pages; a registered page also in the other-undated list; /transcripts left out of the block; an unbuilt page shown with a time. None retired; three re-bound to the moved text (the link-text escape, now in `_index_row`; the two /transcripts link guards, now the Standing block's `if`). Each killed by hand by its named case on a staged copy of the tracked tree, beside a green control (the local sweep is CANNOT RUN in a worktree with no node_modules). ⟳ 2026-12-14 backlog #392 r2 fold: 312 -> 314 — 2 added: a request without the page's own header answered (CX-M1); a kind that is not a string reaching the dict lookup (CX-M2). None retired; one re-bound — "392: /goal-tree/since answers another site" now anchors the `or cross_site(...)` line, same intent. Each killed by hand by its named case on a stage_tree copy beside a green control. ⟳ 2026-12-14 backlog #392 r1 fold: 305 -> 312 — 7 added: an unknown kind, an ok against its kind, an exit against its kind, and a missing field each passed on (CX-H2, 4); a second query running while one holds the slot, the slot never given back, and a no-Origin Sec-Fetch-Site cross-site request answered (M2, 3). Two re-bound ("any JSON object … passed through" now anchors since_fault's call; "answers another site" the widened refusal). Each killed by hand by its named case on a staged copy beside a green control. ⟳ 2026-12-13 backlog #392: 301 -> 305 — 4 added: T passed on the child's argv; a timed-out child answered as nothing; any JSON object passed through as an answer; /goal-tree/since answering another site — none retired, none re-anchored (the new route's cross-site test is written `path == GOAL_TREE_SINCE and cross_site(...)` so the #625 r1 anchor stays unique). ⟳ 2026-12-11 fix-493 post-review fold: 300 -> 301 — 1 added: generated_page ignores its name and spells one page (check-fixture-variation: `name` was never varied) — none retired, none re-anchored. ⟳ 2026-12-11 fix-493 r2 fold: 298 -> 300 — 2 added: a back-dated marker write overwrites a NEWER marker (Codex H1); mark_failed's suite refusal compares paths lexically, so a symlink to the real directory is written through — none retired, none re-anchored. ⟳ 2026-12-11 fix-493 r1 fold: 294 -> 298 — 4 added: a marker that exists but cannot be read is no failure (Codex M2); `>` for `>=` (Claude L5); a Refresh timeout writes no marker (Codex H2); mark_failed ignores since_ns (Codex H2/H1) — none retired; 2 re-anchored: the 504 timeout row onto its new body, the older-marker row onto `return marked >= ...`, same intent. ⟳ 2026-12-11 backlog #493: 292 -> 294 — 2 added: /_stale never reads the failed-rebuild marker; a marker older than its page still lights the banner — none retired, none re-anchored. ⟳ 2026-12-10 backlog #878 + #914 r1 fold: 287 -> 292 — 1 for patient_identity (the patience it is given ignored, one try spent), 4 for the suite's ports (any OSError read as a port in use; a case's ports kept past its end; a case run outside case_ports; a forked server keeping the reservations); none retired, 2 re-anchored (the reservation not held; no TCP bind tried) and 2 re-pointed to renamed cases, same intent. ⟳ 2026-12-10 backlog #878 + #914: 282 -> 287 — 2 for patient_identity (a silent try charged the clock's time; asking on after the patience is spent), 3 for suite_port (the reservation not held; no TCP bind tried; its range inside the ephemeral one); none retired, 1 re-anchored and re-pointed (every try read as silent: the line reads `clock()` now, and since a quick try is charged its allowance too, only a case that counts the asks sees it). ⟳ 2026-12-09 land-1209b: 266 -> 282, the merge of comp-suite S3 (+16, counted on its own branch from 257: ⟳ 2026-12-09 272 -> 273 (comp-suite S3 r3 fold, X3-L1: a running git call that times out falls to the broad handler). ⟳ 2026-12-09 267 -> 272 (comp-suite S3 r2 fold: 5 new — CL2-H1 the root read lexically; CL2-L4 the route drops source=local, the page's fetch never sends it; CL2-L5 no shared deadline, a call past it still runs; 2 re-anchored to approval_repo). ⟳ 2026-12-09 265 -> 267 (comp-suite S3 r1 fold: 2 new — X-M4 a non-project root falls back to REPO; CL-H1 master's page walks the working tree's document; the "route reads REPO" mutation re-bound to the `walk_repo(setup.root, None)` call, same intent); 257 -> 265 (comprehensibility suite Task 9: 8 added — an absent/outside walked document answers open; a non-walkthrough read; a Status with no state read as open; the obsolete check dropped; the route reads REPO, not the served project; the client ignores approved; the client closes cards on open; a failed fetch leaves exApproval unset — none retired, none re-anchored)) onto backlog #888's 266. ⟳ 266 -> 266 (backlog #888 Phase 6, the reap_child test seam: none added, none retired; 2 re-anchored onto reap_child's injected calls — the X-L2 cleanup row onto `kill(pid, signal.SIGKILL)` / `waitpid(pid, 0)`, the #863 r3 row onto `unreaped = waitpid(pid, os.WNOHANG)[0] == 0` — both now killed by cases that drive a model child; the seven deferral rows and P6-1 re-run against their changed probes and tuple, anchors unchanged); 264 -> 266 (backlog #888 round-2 fold, X-L2: reap_child's own exception cleanup restored — 2 added: reap_child drops its cleanup, so a non-SIGINT exception in its SIGTERM wait leaves the child alive (killed by the new "#888 r2 X-L2 reap_child" case); and the #863 r3 row, retired at 257 -> 258 with the arm, restored with it (its exception path SIGKILLs an already-reaped pid, killed by the restored "#863 r3 reap_child interrupted just after it reaped" case) — none retired, none re-anchored); 258 -> 264 (backlog #888 round-1 fold: 6 added — a deferral removed at each of five sites, each killed by a case that sends a REAL SIGINT from inside the guarded step: after_fork's failure tail (X-H1), end_run's end_shards (X-H2), the suite's sweep, suite_servers()' block exit and start's tracking (X-M3); and the block exit ending only the registry's servers, killed by E3 (CL-L3) — none retired, none re-anchored; the case "#863 r2 an interrupted suite_servers() end keeps its claim" retired, it had no mutation); 257 -> 258 (backlog #888, the Phase 6 review's O2: 5 added — fork_claimed defers nothing (P6-871-1); interrupts_deferred never delivers the interrupt; end_claims removes a claim whatever its last observation (Root 2); suite_servers() removes its claims directory with its claims in it (P6-871-2); the suite cleanup removes the claims root with its claims in it (P6-871-3) — 4 retired with their subject: reap_child's except-BaseException arm (2: the interrupted-wait reap, the already-reaped pid), fork_claimed's pthread_sigmask hold, suite_servers()' `ended` flag; 3 re-anchored onto end_claims: #748 r1 XH1/CM1 and the block-exit end onto suite_servers()' end_claims call, Codex r1 H1 sweep onto end_claims' end_server call); 256 -> 257 (backlog #863 r3 fold: 1 added — reap_child's interrupt path signals a pid it already reaped — none retired; 1 re-anchored: the r2 interrupted-reap row onto its `if unreaped:` block); 253 -> 256 (backlog #863 Codex r2 fold: 3 added — an interrupt in reap_child's wait leaves the child running; fork_claimed does not hold SIGINT between the fork and the claim; suite_servers removes its claims after an interrupted end — none retired, none re-anchored); 250 -> 253 (backlog #863 Codex r1 fold: 3 added — an interrupt in claim_child skips the reap (H3); sweep_claims never ends a killed shard's servers (H1); suite_servers ignores the claims root (H1) — none retired; 2 re-anchored onto claim_child: R3-3 unstampable claim, r2 G2 claim after after_fork); 247 -> 250 (backlog #863 Phase 6 redesign: 11 added, 8 retired with their subject; 10 re-anchored onto observe/end_group/end_server/leak_reason/signed_stop/the fork-site claim. Added: leak_reason judges `left`, a re-read (R3-1); the stamp taken at the claim read, not the fork (R3-3); an unstampable claimed start writes its claim anyway (R3-3); observe reads an unstampable live pid as alive (G3); shard_leak_reason ignores a shard's reason, skips a shard with no summary, skips one with no field (I8); a shard summary omits its verdict (I8); end_shards kills without interrupting (P6-1); write_claim drops O_EXCL; read_claim accepts an empty token or stamp. Retired: the r1 F2 unstamped-entry rows (2: an unstamped server is now a failed start), the r1 F3 ledger rows (4) and the r2 G3 settle_leaks and r2 G4 ledger rows (2: no ledger, no settle_leaks)); 243 -> 247 (backlog #863 r2 fold: 6 added, 2 retired — added: suite_servers tracks the re-read record instead of the claim (G1); stop_started signs with a re-read instead of the captured token (G1); start writes its claim only after after_fork (G2); tracked_state reads an unstampable live pid as gone (G3); settle_leaks drops the cannot-check report (G3); ledger_entries skips an undecodable line silently (G4); retired: both r1 F1 started_server rows, whose subject was removed when the claim replaced it); 233 -> 243 (backlog #863 r1 fold: 10 added — shard_server_count skips a shard with no summary (F3); started_server claims the record's pid whatever its token (F1); started_server falls back to a listener on the port (F1); stop_started sends no signed stop to an unstamped server (F2); tracked_alive reads an unstamped entry as alive (F2); the shards are started without the ledger path (F3); track_server writes nothing to the ledger (F3); the last check stops comparing the ledger with the registered count (F3); the last check no longer ends a live server (F4); a stand-in whose first read raises is not ended (F5) — none retired, none re-anchored; 1 tried and NOT added: a missing ledger read as no evidence survives, because the count check fails that run too); 228 -> 233 (backlog #863: 5 added — suite_servers() no longer stops what its starts left running; stop_started never ends the group of a server that outlived its signed stop; tracked_alive drops the start-time stamp, so a reused pid counts; the leak check names no server; end_tracked signals the pid, not its group — none retired; 1 re-anchored: #748 r1 XH1/CM1 onto the one stopping finally in suite_servers()); 225 -> 228 (backlog #861 r1 fold: 3 added — listener_verdict asks /__whoami once again (R1-1); patient_identity reads every try as silent, so asks again after a quick failure (R1-1); child_exited reads ECHILD as still running (R1-3) — none retired; the after_fork early-exit entry keeps its edit and follows its case to the 10 s ceiling (R1-4)); 224 -> 225 (backlog #861: 1 added — after_fork no longer ends its wait when its child has already exited, so a failed start waits the whole ceiling — none retired, none re-anchored); 220 -> 224 (backlog #822 r2 fold, R2-CX-B1: 4 added — merge_shards stops checking each shard ran exactly its assigned indices (equal counts hide a swap); stops checking each executed name is the registered name at its index; stops refusing missing or malformed case identities; stops refusing missing or malformed case names — none retired, none re-anchored); 218 -> 220 (backlog #822 r1 fold: 2 added — merge_shards accepts passed above ran, so a forged green shard cancels another's red (R1-CX-B1); --self-test with --suite-shard runs a partial suite (R1-CX-B2) — none retired; 3 re-anchored: the exactly-once check is now per shard against its assigned set, the crash rc keeps a positive rc and turns a signal into 2, and the orphan check is the shard's watchdog thread); 214 -> 218 (backlog #822, the suite runs as six shards: a shard runs another shard's index; merge_shards stops checking every case ran exactly once; a shard with no summary reads as a pass; a shard keeps running after its suite is gone — none retired, none re-anchored); 191 -> 197 (backlog #748 r1 fold: 6 added — the Handler shuts down only when its ack was written (XM1); request_stop reads a lost answer as a refusal (CL3); --stop treats a lost answer as not ours (CL3); forget_own suppresses a removal failure again (XM2); the stopped child exits 0 with no FAIL line though its record was left (XM2); a self-test cleanup signals a bare pid again (XH1/CM1) — none retired; 3 re-anchored). 186 -> 191 (backlog #748, the signed stop: 6 added — macs_equal accepts any MAC; a stop nonce not single-use; the stop MAC not bound to pid/port/root; the Handler stops on any /__stop; the Handler acks but never shuts down; /__whoami serves the token again — 1 retired with its subject (r4 Codex B1, stop() signalling a pid the token proved different: stop sends no signal at all now, and "stop signals the recorded pid again" is re-anchored to cover it), 6 re-anchored onto the new code); 184 -> 186 (explain wave 1 S6 plan Task 9, backlog #762: the repo-reading cases split into a fixture half that always runs and a real half that is NOT RUN outside this tree); 180 -> 184 (plan Task 3 review r2, backlog #762: the runner not re-checked at Refresh, so one swapped for a link out of scripts/ after start runs; Refresh running the registered name rather than the path it resolved to; a table named as a string constant (setattr, globals()[...]) not counted as a write; a table named as a keyword (globals().update(REGENERABLE=...)) not counted — and 5 re-anchored onto the Refresh re-check, the bare-name entry re-pointed to a case only that clause refuses, none retired); 171 -> 180 (plan Task 3 review r1, backlog #762: the runner and a generator checked with is_file() alone, so a symlink out of scripts/ passes (2); a registration and a runner nested past the decoder's / parser's stack escape as a traceback (2); a page's bound has no ceiling; PAGE_SOURCES names a key REGENERABLE lacks; a PAGE_SOURCES path absolute or climbing; a table written outside its literal; an in-place method call not counted as a write — and 1 re-anchored onto _resolves_inside, none retired); 164 -> 171 (plan Task 3, backlog #762: a body field appended to the argv; the runner marker unchecked; the bare-name check dropped; the "exactly one key" check dropped; the 404 branch dropped; start not reading the registration; stop reading it — and 2 re-anchored onto PAGE_RUNNER, none retired); 163 -> 164 (plan Task 2 review r1, backlog #762: _suite_owns drops its containment clause, now witnessed by behaviour 4's really-outside checkout); 146 -> 163 (plan Task 2, backlog #762: the serve copy's 17 mutations move here from regen-pages.json with the code they bind to, none retired); 145 -> 146 (backlog #631: after_fork compares with a fixed token); 144 -> 145 (backlog #631 r4 Codex B1: stop() signals the recorded pid though the token proved a different one); 144 -> 144 (backlog #631 Phase 6: 5 retired with their subject by the Phase 6 redesign — the legacy binding skips lsof, the argv compare is a substring, argv[0] need not be an interpreter, the script may be any argument, the legacy .serve.pid on 7391 only; 5 added: the legacy inference returns, holder_phrase names one of several for kill, --stop offers kill for a non-listener, the FAIL line drops .serve.log, a failed record write leaves its temp file); 138 -> 144 (backlog #631 r2, none retired: argv[0] need not be an interpreter; the script may be any argument, not the program; the legacy .serve.pid is read on 7391 only; the parent writes a record before its child bound; a child whose record write failed keeps serving; the FAIL path removes a record whatever its token); 131 -> 138 (backlog #631 r1: the classifier ignores the token, the port; the legacy binding skips lsof; the argv compare is a substring; a live pid's pidfile is forgotten; after the fork any listener counts; the identity deadline is per read); 127 -> 131 (backlog #631: start returns 0 on a listener that is not this server, stop skips the identity check, the classifier ignores the pid, the classifier ignores the root); 126 -> 127 (dashboard-retire S1 r1 L3: a directory source's own mtime); 123 -> 126 (dashboard-retire S1 Task 5: a directory source reads only its own mtime, any directory is accepted, the stale reply names the directory)
    # ⟳ 2026-11-13, backlog #625: the Ask answerer, pinned in the commit that creates it. One entry per rule a
    # reader relies on: the claim marker, the caps (both directions of each), Read as the only tool, the suite
    # never starting a real binary, escaping, where an answer may land, what may be replaced, an instruction
    # going to the inbox, the start-up skip, dead-claim recovery, and each panel state.
    # ⟳ 2026-11-24, PR #628 review round 3 (Claude F3): 52 -> 57 — a decision card's click kept out of the paid
    # answerer: `pending()`'s filter, the page panel's, the anchored section shape, the `ANSWER: ` prefix, and
    # --status's skipped list.
    "scripts/ask_answerer.py": 131,  # ⟳ 2026-12-29 73 -> 131 (backlog #1116: the run reads a clean copy of the commit: the refused names, git's clean environment, what is copied, the limit, no copy no run, the removal, its path taken out of what the run said, once decoded and before a cut, the stamp; the entry that dropped the served folder from the list is gone with the list). 2026-12-24 70 -> 73 (backlog #958 r1 fold: the title decoded twice; split at Unicode white space; tested for emptiness before decoding). ⟳ 2026-12-24 69 -> 70 (backlog #958: the title not decoded). ⟳ 2026-12-09 land-1209b: 68 -> 69, the merge of comp-suite S3 (+1, counted on its own branch as 66 -> 67: comprehensibility suite Task 8: --replaces not passed, killed by A2) onto backlog #886's 68. 66 -> 68 (backlog #886: `regenerated_head` writing a title the mark cannot follow unrefused, and `composer_calls` never counting the composer; both killed by the new head/probe case); 65 -> 66 (backlog #851 r1 fold, R1-CX-M1: the mark honoured anywhere again, not only right after the head's </title>; killed by the new quoted-mark case); 62 -> 65 (backlog #851: a page its generator rebuilds is never recomposed or written into — the refusal removed, the mark never read, a non-bare generator name unrefused); 61 -> 62 (backlog #798: a raise's message keeps the got-delimiter unbroken; killed by the new case); 60 -> 61 (explain wave 1 S6 review r1, backlog #762: the real half keyed on the shipping map, never on docs/explainers existing); 57 -> 60 (explain wave 1 S6 plan Task 9, backlog #762: the repo-reading cases split into a fixture half that always runs and a real half that is NOT RUN outside this tree)
    # ⟳ 2026-09-01, backlog #79: the theme-token coverage guard joins the manifest in the same
    # commit that adds it, rather than as a follow-up. Its four entries cover both ratchet
    # directions (a token stops being forced OUT of the allowlist; the allowlist may name a
    # token that no longer exists), the cannot-run arm (a missing shim block reading as an
    # empty palette — the fail-open that would make it pass about nothing), and the
    # declaration parser (counting a MENTION as a declaration, which would let a page
    # "cover" a token by talking about it).
    "scripts/check-theme-token-coverage.py": 4,
    # 2026-12-17 (owner: Docker only when needed): the with-db wrapper — marker, live-user count, dead pid, Docker refusal, rc, start.
    # ⟳ 2026-12-17 r1 fold: +11 — marker instance, reused pid, stack-keyed state, start failure, running-container
    # status, pre-start marker, command-ran, signal rc mapping, TERM exit, TERM forward, Ctrl-C wait: 17.
    # ⟳ 2026-12-17 r2 fold: +9 (the pre-start marker became start-time signal deferral, 1:1) — the pid fallback,
    # inspection error at release / before start, missing-container = down, fixed-TZ start time, TOML parse,
    # group forward, own session, signal held before Popen: 26.
    # ⟳ 2026-12-17 r3 fold: +4 — inspection by container type, EPERM from killpg, an inherited SIG_IGN kept,
    # signals ignored only once release holds the lock: 30.
    "scripts/with-db.py": 34,
    # ⟳ 2026-09-01, backlog #69 follow-on (task #203): the external count observer joins the
    # manifest. Its eight entries cover the printed-total parser (first-match vs last-match — the
    # defect it found in ITSELF), the `passed` requirement, the `N of M` arm, BOTH directions of
    # the population ratchet, the borrowed-name refusal, and both arms of `declares`.
    # ⚠ ADDING IT FOUND TWO DEFECTS IN THE SUITE IT WAS MEASURING, both of the same shape as the
    # ones this file already records: (1) `a ratio on a line without the word is ignored` was
    # VACUOUS — the stray ratio sat BEFORE the real summary, so last-match-wins discarded it and
    # deleting the `passed` filter still returned 8; (2) the borrowed-name case re-derived the
    # comprehension instead of calling it, so deleting the real rule left the case green. A
    # second implementation of one rule, tested against itself.
    # backlog #402 (2026-10-30): 8 -> 21, the scoped mode — the dependency rule, the three change
    # sources, the --only refusal, and `only` scoping the runs but never the population ratchet.
    # PR #450 r1 fold: 21 -> 23. +3 (a rename counts both names at two diff sources; propagation reaches a fixed point),
    # -1 ("string references are closed transitively too" is retired with its subject: closure is now the rule).
    # backlog #487: 23 -> 29, the suite pool — pool width, completion-order reporting, a raising
    # worker, a timed-out suite, a shared home, and the core-count cap.
    # PR #487 r1 fold: 29 -> 36, a timeout kills the suite's whole process group (own session,
    # SIGKILL after SIGTERM), a signal-killed suite is CANNOT RUN, a CANNOT RUN hides no red suite,
    # and `main`'s --jobs wiring and its refusal of 0.
    # ⟳ 2026-11-06 backlog #506 r2: 36 -> 34 — its three printed_total/RATIO entries moved to check-plan-code.json
    # with the rule (`summary_total`); one entry pins that printed_total still reads the borrowed rule.
    "scripts/check-selftest-counts.py": 120,  # 117 -> 120 (backlog #1040: the base is resolved to a commit first); 2026-12-27 115 -> 117 (backlog #1095: the helper `once_ready` does not wait; a suite is given three times its limit); 2026-12-24 114 -> 115 (backlog #1033 r3 fold: a new place that prints); 2026-12-24 113 -> 114 (backlog #1033 r2 fold: the line that says there is nothing to check, which quotes `--base`); 2026-12-24 100 -> 113 (backlog #1033 r1 fold: the count is of what the suite printed, on the way in and in the report; the sentence that says what the display changes, each half; and every name or error text the report prints goes through `neutral`, one entry per place; 12 re-anchored, same intent); 2026-12-24 93 -> 100 (backlog #1033: the bar, a carriage return, the `##[` form, a whitespace-only stream, trailing whitespace, and the report's two lines cut at 1,000 characters; 1 re-anchored, same intent); 2026-12-23 78 -> 93 (backlog #1029: every verdict that is not a pass shows both streams, each whole up to a size, else its end; a timeout keeps the output; the printed report; three older entries re-anchored, same intent); 2026-12-10 72 -> 78 (backlog #917 review r1: SIGKILL sent once, sent again after a refusal, or without a wait; probes without a wait; a refused probe forgotten; output that stops inside a character; the older kill_group entries re-anchored, two of them on the new rule that only "no such group" is gone); 2026-12-10 62 -> 72 (backlog #917: what a refused signal to a timed-out suite's group means; the direct-child entry re-anchored, same intent); 40 -> 47 (backlog #869 r1: the node packages, not the directory; NODE_SUITES drift; the agreement line); 47 -> 49 (r2: the drift case's stale half; the probe is a FILE); 49 -> 57 (backlog #802: the heartbeat that names a hung suite before a kill); 57 -> 62 (2026-12-10, #802 r1: it ends with the run, the join is bounded, a name given twice is refused)
    "scripts/check-sentinel-meanings.py": 5,
    # ⟳ 2026-09-07. First of the four guards that PR #247 made stageable: their subjects
    # live outside scripts/, so before HARNESS_TREE their control could never be green.
    # One mutation per case — the suite has exactly six, and each is now killed by one.
    "scripts/check-storage-grant-pin.py": 6,
    # ⟳ 2026-09-13: the CI storage fixture's falsifier, pinned in the commit that creates it.
    # Its predecessor was a grep inside the workflow that survived 3 of 5 mutations, so this
    # manifest exists to prove the replacement does not.
    "scripts/check-storage-independence.py": 16,
    # ⟳ 2026-09-06, backlog #99: the Stop guard and its driver BOTH join the manifest, in the
    # commit that changes their decision paths. Only ONE of them is R4 debt — begin-plan.py is
    # not a `check-*` guard, so `discover_guards` never saw it and it was never counted as owed.
    # MANIFEST_BASELINE therefore drops 22 -> 21, not 20, and the number came from running
    # check-ratchet-contract.py rather than from arithmetic (this file's own recorded lesson:
    # a second implementation of the population rule drifted by one).
    #
    # The ten check-plan-progress entries exist because the defect being fixed was a guard that
    # went QUIET, so the mutations are weighted at what the guard SAYS, not only at what it
    # returns: dropping the count, dropping the human's pause reason, and — the one that matters
    # most — collapsing WARN from 3 onto 1, which would make a Python traceback indistinguishable
    # from a pause warning and turn the fail-closed path in block-idle-stop.sh into a fail-open
    # one. Two more assert the pause escape still cannot BLOCK on either cannot-run arm.
    #
    # The seven begin-plan entries split the same way: three on the refusal happening at all and
    # on the plan staying byte-identical when it does, two on the refusal's TEXT (a refusal that
    # stops naming `--resume` strands the reader in #99's own state with no discoverable exit),
    # and two on `--resume` — one for a write-back that never clears, one for a clear that takes
    # the `plan:` pointer with it.
    # ⟳ 2026-10-22 (work lines, always current): 17 -> 22 — the record at the Stop hook's clear
    # (Option A's first clear site), the page rebuild there, the rebuild never changing the
    # stop's verdict, the fully-ticked rule, and an unknown branch being omitted.
    # ⟳ 2026-10-22, work-lines-always-on r1 fold: 22 -> 29 — the optional-step boundary (its
    # breadth, and the record running inside it), the branch taken from the SENTINEL rather than
    # from git at clear time (asked, ignored, stripped at the clear site), an undecodable branch
    # name, and the lookup answering None. Two r1 anchors re-anchored onto the boundary's call.
    # ⟳ 2026-10-22, owner's option A (the parent holds within ONE session): 29 -> 31 — the
    # session copied into the record, and a failed new record removing the old one.
    # ⟳ 2026-10-22, work-lines-always-on r2 fold: 31 -> 34 — record BEFORE the clear, the
    # rebuild as its own optional step, and the clear never querying the branch. Four entries
    # re-anchored onto the split `run_optional` calls.
    # ⟳ backlog #389: 35 -> 32 — the Stop hook's work-lines rebuild retired with the page: its three
    # entries (the rebuild call, its never-raises boundary, its separation from the recorder) go with
    # it; the mandatory-clear entry is RE-ANCHORED, since the clear it pins remains.
    # ⟳ 2026-12-19, review explain-wave2-plan-amend1 r1: 32 -> 33 — a lettered heading names its own
    # unticked step (Task 5b, not Task 5).
    "scripts/check-plan-progress.py": 40,  # ⟳ 2026-12-23 backlog #999 Task 10: 33 -> 40, the derived line under --status's hand count
    # ⟳ 2026-09-07. Five targets in the PURE rules: the ternary probe's optional-chain
    # exclusion, the alias fullmatch, ALIAS_RHS's repeat quantifier, and the `||` and `??`
    # patterns. Verified through check-plan-code's OWN run_mutations, not a copy of it.
    "scripts/check-producer-enumeration.py": 5,
    # ⟳ 2026-10-22 (work lines, always current): 25 -> 35 — Option A (the last finished plan as
    # parent, merged -> started, cannot-decide -> no marker, the --finish record), the rebuild
    # after a state change, the banner's Line row (printed, rendered, no invented head), and two
    # unanswerable `gh` replies.
    # ⟳ 2026-10-22, coordinator verification of 7fdd335c: 35 -> 41. The merged-only query read
    # "no merged PR" as "still open"; the rule now needs an OPEN PR. Three entries re-anchored
    # with the code they guard, six added — one per decision branch of `gh_pr_line_state` and its
    # caller, plus the old `--state merged` query itself.
    # ⟳ 2026-10-22, work-lines-always-on r1 fold: 41 -> 49 — the branch written at ARM time
    # (omitted, looked up as None, stripped at --finish), both optional steps inside the boundary,
    # the open question asked directly (gh's 30-result default), the 8s timeout, and the escaped
    # Line words. Four anchors re-anchored onto the rewritten `gh_pr_line_state` and `cmd_finish`.
    # ⟳ 2026-10-22, owner's option A: 49 -> 53 — a different session starts a line (no `gh`),
    # an unknown session records no marker, the fingerprint check, and `session:` at arm time.
    # The arm-time `branch:` entry re-anchored onto `render_sentinel`, whose call it shared.
    # ⟳ 2026-10-22, work-lines-always-on r2 fold: 53 -> 56 — OPEN in the second `gh` answer,
    # the full CommonMark escape set, and --finish never querying the branch.
    # ⟳ 2026-10-22, work-lines backfill: 56 -> 58 — a re-arm keeps a reconstructed link's
    # `parent-source:` label (read on re-arm, and written by render_plan).
    # ⟳ 2026-10-22, banner-thread-armed r3 fold, 56 -> 57: the banner `Line:` resolves a slug
    # held in two checkouts through `gen-work-lines.row_for` (r3 Claude F5); the new entry puts the
    # bare-stem lookup back and is killed by the two-checkout case.
    # ⟳ r6 fold, 57 -> 58: `work_line` re-keyed by the display label is killed by F5c.
    # ⟳ 2026-10-23, merging master (PR #386) into the backfill: 58 + 2 = 60, both kept.
    # ⟳ backlog #389: 69 -> 68 — the after-every-command work-lines rebuild retired with the page.
    "scripts/begin-plan.py": 77,  # ⟳ 2026-12-23 backlog #999 r1 fold: 74 -> 77 — a repeated marker on a re-arm (2), a fenced one; 3 re-bound, same intent # ⟳ 2026-12-23 backlog #999 Task 7: 68 -> 74 — a re-arm dropping either line, `..`, a one-word phrase, main dropping both flags, the flags beside --plan.
    # ⟳ 2026-09-06, backlog #78 half (2) follow-on: the FIRST payment against the R4
    # manifest debt (21 -> 20). Its FAIL-line format had to be fixed in the same change —
    # it printed `  ✗ {label}: got …`, which this file's attribution parser cannot see,
    # so every mutation here would have killed the suite UNATTRIBUTABLY.
    "scripts/check-gate-falsifiability.py": 5,
    # ⟳ 2026-09-07. Four targets in `backlog_shape_errors`, the PURE half: CELL_SPLIT's
    # escaped-pipe lookbehind, the column-count comparison, the delimiter-row threshold, and
    # the prev_was_row flag a split table depends on.
    # ⟳ 2026-12-15, backlog #471 S2 Task 5: 5 -> 7. two new — the leading-tick refusal as a contains test, and its exemption sparing every row; each killed by case 5.5 or 5.15's title.
    # ⟳ 2026-12-19, explain wave 2 Task 5b: 7 -> 8. the reader imports the old status module again; killed by
    # "check-docs' text does not name the old status module".
    "scripts/check-docs.py": 8,
    "scripts/check-explainer-delivery.py": 5,
    # ⟳ 2026-10-21: 5 -> 6. EXEMPT reaching the duplication rule.
    # ⟳ 2026-11-11, marketplace-inventory merged with master: 6 -> 11. The branch's five (the `*.html`
    # widening, the citing-site stageability rule and its three predicate arms) join master's EXEMPT one;
    # both sides grew from the same base 5, so the merge is additive. `.githooks/` joined STAGEABLE_PREFIXES
    # because master added it to HARNESS_TREE, and the identity case went red until it did.
    # ⟳ 2026-11-15, backlog #651 (PR #593): 11 -> 12. `.claude/settings.json` joined HARNESS_TREE as a FILE; the
    # identity case keeps a file entry exact, and a new mutation drops that branch. One re-bound (the prefix leaving).
    # ⟳ 2026-11-15, backlog #658: 12 -> 15. The FILE entry left STAGEABLE_PREFIXES for an exact-match
    # STAGEABLE_FILES; three new mutations (equality -> startswith, the exact-file arm dropped, the identity
    # union dropping STAGEABLE_FILES). Two re-bound (#8 and #9).
    # ⟳ 2026-11-15, PR #595 r1 (CODEX 2): 15 -> 16. The identity case compares prefixes and files SEPARATELY;
    # the union mutation lost its anchor and became "the file entry dropped", plus `supabase/` moved between sets.
    "scripts/check-canonical-source.py": 16,   # r6 redesign: the inverted-restatement mutation
    # ⟳ 2026-09-19, the feature hub. SEVENTEEN, one per rule `check_nodes`/`check_cross`/
    # `backlog_areas` decide — the plan's own draft said five, which left both cross-file anchor
    # directions, the claimed-twice rules, the wrapped-line refusal, the `now` exclusion, the area
    # CELL INDEX and the escaped-pipe lookbehind with no falsifier at all. Two of the seventeen red
    # TWO cases apiece — the cell index (`cells[-3]` -> `cells[-4]`) and the trunk carry-down — and
    # both are allowed because `expect` is matched by EQUALITY against one of them, not by the size
    # of the red set.
    # ⟳ 2026-09-20, code review r1 (Codex) — 17 -> 20. The first review to read the CODE rather than
    # the plan found the parser passing input it should refuse, and all three entries restore a way
    # a line could reach no rule at all: the exemption tuple that let `>`, `<!--` and a bare `#322`
    # sit unread inside a node (its Blocking), and the two halves of the duplicate-field refusal —
    # dropping the refusal, and reporting it while still applying last-write-wins. The second half
    # needed its own entry because the first cannot reach it: with the refusal gone BOTH cases red,
    # so a repair that reports a duplicate and overwrites anyway would have been indistinguishable
    # from a correct one. ⚠ The wrapped-continuation entry was RETARGETED in the same commit (its
    # anchor was the line the fix rewrote) — a retarget, not an addition, so it is not in the +3.
    # ⟳ 2026-10-27, backlog #381 — 22 -> 27, and two RETARGETS that are not in the +5: the stale-
    # alias and unclaimed-area lines were rewritten to compare per tag. The five: item rows only,
    # every tag of a cell in use, the malformed cell reported, `areas:` normalised, and a family
    # area over its leaves not called stale.
    # ⟳ 2026-10-27, backlog #381 r1 — 27 stays 27, by one retirement and one addition. RETIRED
    # with its subject: the escaped-pipe entry anchored `check-features`' own `CELL_SPLIT`, which is
    # gone — rows are read through `gen-backlog-page.parse` now (Codex M2). ADDED: a `ShapeError`
    # swallowed into no problems. Five entries were RETARGETED onto the rewritten lines, and the
    # exact-match stale entry was REPLACED by one reverting to any-descendant (Claude M1). Then
    # 27 -> 28: an unreadable backlog treated as an empty one, burying its cause under 22 stale lines.
    # ⟳ 2026-10-27, backlog #381 r3 — 28 -> 30: the parser's unread lines ignored, and `unread=` no
    # longer handed to it (Codex X1 = Claude C1, a decorated row number dropped from the gate).
    # ⟳ 2026-10-28, backlog #394: 30 -> 32 — a bad parent fails the gate; a missing kind is warned.
    # ⟳ 2026-11-24, goal node tree S1 Task 1: 32 -> 37 — the node grammar, one per clause: the
    # four-digit `adrs:` entry, the skipped-level refusal, `slug:` only under a trunk, the `done:`
    # time group, and a node's parent as the NEAREST shallower node.
    # ⟳ 2026-11-24, goal node tree S1 Task 2: 37 -> 47 — G6's was-equals-current and former-twice
    # clauses, the three id-collision pairs and the pair-not-prefix rule, `resolve` returning its
    # input, the anchored-document fragment, `adrs` kept out of the absent count, and the summary's
    # stateless count.
    # ⟳ 2026-11-24, goal node tree S1 Task 3: 47 -> 51 — G9's words comparison, time comparison, the
    # under-that-node restriction, and the lazy read of the threads file.
    # ⟳ 2026-11-24, goal node tree S1 review r1: 51 -> 57 — the current-slug grammar, the stateless
    # `expected-because:` refusal, and four on G9's CANNOT RUN arm: its `return 2`, `main`'s call
    # site, the undecodable read, and the no-`## GOAL` file.
    # ⟳ 2026-11-24, goal node tree S1 review r2: 57 -> 58 — the `expected-because:` refusal back to
    # truthiness, letting an EMPTY field pass (Codex Low). The two per-state refusals were MERGED into
    # one presence rule; the `built` and stateless entries were REBOUND onto it, each exempting only
    # its own state (not in the +1).
    # ⟳ 2026-11-24, goal node tree S1 review r3: 58 -> 59 — the merged rule's message back to a
    # truthiness test of `state`, reporting a bare `state:` as "has no `state:`" (Claude F2).
    # PR #637 r3 F3: +1 — `settled_slugs` keeping proposed nodes: 59 -> 60.
    # ⟳ 2026-11-27, goal node tree S3 Task 13: 60 -> 69 — G2 (a heading, an `also`, a PRIORITY slug and an answer key
    # each a CURRENT node; also not repeating its heading; PRIORITY placed once; a request line read for a former slug;
    # main reading the names; an unreadable answers file CANNOT RUN). Three G9 entries re-bound to the one threads read.
    # ⟳ 2026-11-27, goal node tree S3 r1 fold: 69 -> 73 — Claude F1 (a line is a PRIORITY attempt only by its shape:
    # prose refused, a dated-only shape lets `PRIORITY someday "…"` pass: 2); Claude F4 (a repeat in `also`, in PRIORITY: 2).
    # ⟳ 2026-11-27, goal node tree S3 r2 fold: 73 -> 79 — Codex M1/M2: the attempt test reads the declaration's structure
    # (the ` ·` separator, or a `<date> "` head); six variants of `_PRIORITY_ATTEMPT`, each killed by a named table row.
    # ⟳ 2026-12-20, explain wave 2 Task 7 (cut E): 79 -> 81 — two mutants moved from the generator's manifest with
    # its node_slugs: settled_slugs accepting former slugs, and main's no-node CANNOT RUN removed.
    # ⟳ 2026-12-27, explain wave 3 checkers Task 2 (cut L): 81 -> 96 — fourteen on a run with no goal tree (when one is
    # kept, the two skipped reads, what each run says, `--goal-tree`), one on the line for a passed case; 1 re-anchored.
    # ⟳ 2026-12-28, explain wave 3 checkers Task 4 (cut N): 96 -> 111 — what the suite does with a case NOT RUN (exit code,
    # total, whole name, only outside this repository), a file that is gone, the paths the `main` cases read, what a
    # trunk owns, and where the decorated row goes.
    # ⟳ 2026-12-28, backlog #1101: 111 -> 112 — a new trunk that keeps the parents of the one before.
    # ⟳ 2027-01-01, backlog #1145: 112 -> 126 — the thread grammar lives here: seven moved from goal-tree.py, five on what
    # the quick check makes of the threads file, and two on a text or a `waits on` of spaces alone.
    # ⟳ 2027-01-01, backlog #1145: 126 -> 127 — a reference number too long for int() is read.
    "scripts/check-features.py": 127,
    # ⟳ 2026-09-07. Second of PR #247's four. Its `--self-test` printed `❌ {label}` — no
    # `[FAIL] ` prefix and no `: got ` — so all six mutations first reported CRASH with zero
    # parseable failure lines, indistinguishable from no coverage. Contract (1) was fixed
    # BEFORE these were registered, which is the order the loop requires and I got wrong once.
    "scripts/check-function-revokes.py": 6,
    "scripts/check-guard-coverage.py": 10,
    # ⟳ 6 -> 7 (backlog #331(a) / #357): the CANNOT RUN refusals for a corrupt, undecodable or non-object input.
    # ⟳ 7 -> 8 (PR #440 r2): the SKILL.md is read by `bounded_read`, so a FIFO there cannot hang the hook.
    # ⟳ 8 -> 9 (PR #440 r3 C4): the SKILL.md refusal must carry the reader's reason, so a FIFO is not "empty".
    "scripts/check-handoff-path.py": 9,
    "scripts/check-diff-coverage.py": 37,
    # ⟳ 25 -> 29 (backlog #361's PR): the ledger read AND written in the MAIN checkout through `main_checkout`, its
    # refusal of a non-path answer, and the fallback said aloud.
    # ⟳ 29 -> 30: an owner wait is the explicit `WAITS-ON-OWNER:` marker, and its word-match revert is an entry.
    # ⟳ 30 -> 32 (PR #425 r2 verification): a call runs in its own group, killed when it ends for any reason.
    # ⟳ 32 -> 34 (r3): the bounded post-kill drain (XR3), and `own_group=False` honoured (CR1).
    # ⟳ 34 -> 40 (r4): the `mark` on three failure lines, `fetch` taking the caller's main checkout, and an exited call
    # reported as exited (twice); four anchors retargeted onto the rewritten `render` and `_run` lines.
    # ⟳ 40 -> 46 (context floor): the compact block (off, path, owner entry, titles, one-line PR) and collect()'s call.
    # ⟳ 46 -> 56 (context floor r1): the wider owner matcher (text, bare token, card, OWNER), sort by `at`, hidden ids, the
    # absolute ledger path (render and collect), and the marker normalised by --add (two).
    # ⟳ 56 -> 73 (context floor r2, the REDESIGN): owner relevance is a DECLARED `kind`. Four entries RETIRE with their
    # subject (the text matcher the compact block used: approval text, bare token, OWNER prefix, the title-width cap) and
    # are re-bound on the fallback and on `_line`; the rest are new: the fallback's four readings, the declared kind
    # governing, `--add`'s kind (stored, validated, defaulted), the full shape, and the migration (propose, keep, override,
    # backup, no second apply, bad override).
    # ⟳ 73 -> 85 (context floor r3): `--add` stores what the text looks like; the compact block is CAPPED (owner entries
    # accepted against a reserved notice, waits first, the PR list and the problems bounded, the overflow named and counted,
    # the cap above the real ledger's owner text); and `--override`/`--apply`/`--kind` that cannot be used are refused.
    # ⟳ 2026-11-04, PR #496 r1 C4: 85 -> 94, the open `sweep-red` issues in the block — the CANNOT READ arm, its
    # mark, the names, the cap, collect()'s wiring, and the reader's command, directory, failure and element checks.
    # ⟳ backlog #408 r2: 109 -> 111 — `main_checkout` honours the runner's REGEN_MAIN_CHECKOUT (ignored; trusted as text).
    # ⟳ backlog #408 r3 (R3-F2): 111 -> 114 — the name is honoured only for THIS repository: the same-repository check
    # skipped, any alternates file passing, and a shared common dir not recognised.
    # ⟳ 2026-11-14, backlog #514 (c): 114 -> 117, two re-bound (a thread without its goal; the stored fields), three new:
    # `--add` with no goal accepted, a goal-only entry refused, the refusal not saying to propose a goal.
    # ⟳ 2026-11-14, backlog #514 r1 fold: 117 -> 119. #505's pairing RESTORED (Codex: goal-only was a loosening), so
    # the two re-bound #505 entries are master's again and "a goal-only entry is refused" is retired (it is #505's own
    # mutation now); three new: a declared wait never stored, a blank or padded goal accepted, --waits never passed.
    # ⟳ 2026-11-15, backlog #651 r1 fold (Claude M1): 119 -> 127, one re-bound (collect()'s sweep-red wiring, whose
    # line gained an argument), eight new on the nightly full sweep's liveness line: a stale sweep read as fresh, the
    # limit raised to 48 h, a cancelled run counted as a sweep, a gh failure read as an empty list, collect() not
    # reading the runs, the age taken from the wall clock, an unverified line unmarked, the reader not scoped to
    # the schedule.
    # ⟳ 2026-11-15, backlog #651 r2 fold (Codex M1): 127 -> 145, three re-bound (a cancelled run counted as a sweep, now
    # a run with no shard; collect()'s run-list wiring and its clock, both through `full_sweep_line`), eighteen new on
    # judging a run by its SHARD jobs: all skipped, a cancelled or a failed shard, RED unsaid, the summary job counted,
    # an unread or unreadable run passed over, a short page, no pagination, the wrong directory, the walk not stopping
    # (at a sweep, at an unreadable run, at the cap), the shared deadline ignored twice, the jobs never read, a 10 s budget, the walk in the wrong directory.
    # ⟳ 2026-11-15, backlog #651 Phase 6 redesign (docs/reviews/coordinator/architecture-review-2026-11-15-sweep-liveness.md):
    # 145 -> 140. The run/job/shard reader is DELETED with 25 of its 26 mutations; the unmarked-line one (render) is
    # kept. Twenty new on the `full-sweep-green` marker reader: stale read as fresh, a 48 h limit, the newest not
    # chosen, a branch's / a fork's / a truthy-not-True repository's marker counted, a zoneless time, a missing field
    # skipped, gh's failure swallowed twice (as why, as an empty list), none called fresh, a short page, the GET not
    # name-filtered, the wrong directory, the wrong timeout, collect() not reading it or using the wall clock, and
    # three on the bounds case (a 10 s marker call, a call left out of COLLECT_BOUNDS, the git call's timeout).
    # ⟳ 2026-11-15, PR #592 Phase 6 redesign: 119 -> 127. Eight new for the declared `after` (steps 1-3): never stored,
    # a repeated ref or an own thread ref accepted, a missing --after read as none, prose that merely contains a ref
    # accepted, --set-after re-stamping `at` or reporting an unknown id as success, --after outside --add not stray.
    # Three rebound to the moved text (the stored entry, the --add call, the write before ledger_set_after).
    # ⟳ 2026-11-15, master (PR #592) merged into PR #593: 140 + 8 = 148. The two sets touch disjoint entries; merged by
    # name, three-way, so a re-bound entry keeps the side that changed it.
    # ⟳ 2026-11-20, backlog #672: 148 -> 155, none retired. Seven new for the declared `worktree`: --add never storing
    # it, a missing directory accepted, --set-worktree `none` keeping the key, re-stamping `at`, reporting an unknown id
    # as success, `none` read as a path, --worktree outside --add not stray. (⟳ 2026-11-20, PR #606 r1 Claude F4: this line
    # said `os.path.abspath` could not be witnessed — wrong: a relative --set-worktree, given from a known cwd, is.)
    # Four re-bound to the moved text, same intent: the goal/thread store, --waits and --after at the --add call,
    # and --after's stray check.
    # ⟳ 2026-11-20, PR #606 round 1 fold: 155 -> 157, none retired. Two new: a relative worktree stored as given, the
    # abspath dropped (F4, witnessed by a relative --set-worktree from a known cwd); the main checkout accepted as a
    # worktree (F6).
    # ⟳ 2026-11-26, backlog #652: 157 -> 167, none retired. Ten new, one per clause of the declared dated wait: the
    # `mm-dd` form loosened, the real-date check dropped, the key not stored, stored unchecked, --set-until `none`
    # keeping it, the date never written, a malformed --set-until stored, --until outside --add not stray, main dropping
    # --until, and `none` passed to --set-until as a date.
    # ⟳ 2026-11-26, backlog #652 r1 fold (F1: the year settled at WRITE time): 167 -> 172. Retired 1: the real-date
    # check (`dt.date(2000, …)`), deleted — the year loop refuses an impossible month or day itself. New 6: the year
    # never rolling forward, a leap day sought only four years on, the day itself pushed to next year, a passed date
    # stored as this year's, and --add / --set-until ignoring the day they are given. The rest re-bound, same intent.
    "scripts/session-state.py": 235,  # 2027-01-02 backlog #1153: 233 -> 235 - 2 added (the words that the entry is closed, a list left out of the docstring), 1 re-bound. 2027-01-01 backlog #1151 r3: 230 -> 233 - 3 added (one flag twice, --self-test beside a command, --done without goal-tree.py); backlog #1151 r1: 225 -> 230 - 5 added (goal-tree.py without the guard, the word for --set-after, --done over a closed entry, two commands in one call, a cached function); 221 -> 225 - 4 added (a function of check-features.py that ends the program: let through, not named, not said by main, an interrupt taken for it). 2027-01-01 backlog #1145: 219 -> 221 — 2 added: an exit at the load of goal-tree.py, and the note of --add worked out after the write. 2027-01-01 backlog #1145: 213 -> 219 — 6 added: the note on a goal with no heading (left out, another goal's heading taken, said with no threads file, an unreadable file passed over), an exit at the load of check-features.py, and its cause left out. 2026-12-31 backlog #1145: 206 -> 213 — 7 added: a thread the goal tree cannot read stored, its reason or the right example left out, a dash refused, the thread read through goal-tree.py, its own `also` names not checked, and the parser asked for with no thread; 1 re-bound to the line now after the write, same intent. 2026-12-31 backlog #1057: 204 -> 206 — 2 added (a page longer than its count, a short page called unparseable), 1 re-bound. 2026-12-31 backlog #1115 cut 5: 203 -> 204 — 1 added: the repair asks the remote for its HEAD. 2026-12-30 backlog #1115 cut 5: 202 -> 203 — 1 added: a closed entry's thread is looked for on the project's own branch. 2026-12-30 backlog #1115 cut 5: 197 -> 202 — 5 added: the record held to refs/remotes/origin/, the remote's line held to a branch, no guess, one deadline for both calls, and a name another script uses is not the suite's. 2026-12-30 backlog #1115 (explain wave 4, cut 8): 187 -> 197 — 10 added: each of the two sweep questions asked where the project has no nightly sweep; no workflows folder read as having one; an unreadable one read as none; a folder inside it read as a file; a second copy of the marker's name; this checkout's workflows alone read, and the main one's alone; a workflow that cannot be read taken as none; a main checkout that git cannot name taken as one without the sweep. 3 re-bound to the edited lines of collect(), same intent. ⟳ 2026-12-21 backlog #996 S1 r1 fold: 186 -> 187 — 1 added: the plan-task pattern case-sensitive again (r1 CL-L2); run through check-plan-code --mutate on a cut-manifest copy, attributed. ⟳ 2026-12-21 backlog #996 Task 1 (goal-tree true status S1): 180 -> 186 — 6 added: --add reading a missing --done-when as none; parse_done_when returning [] for prose; the plan-task refusal removed; --set-done-when re-stamping `at`; an empty done_when not stored; _ref_strings's duplicate refusal removed. None retired; 1 re-bound: "backlog #650: a repeated --after ref is accepted" now anchors the duplicate test MOVED into _ref_strings, same intent; "backlog #652: --add drops the declared until" re-bound to its own line (the closing paren moved to the new done_when line), same intent. 179 -> 180 (goal node tree S3 r1 Claude F4: a repeated --also stored twice); 172 -> 179 (goal node tree S3 Task 15: G5 current-slug test, proposed accepted, --also checked, --also repeating --goal, also stored, a node-less tree, --also stray)
    # ⟳ 2026-11-04, PR #496 r2 X1: the sweep-red alert, moved out of shell into a tested helper — an older green
    # closing, ancestry misread, the marker dropped, unreadable ancestry closing, a failed gh swallowed.
    # ⟳ 5 -> 6, PR #496 r3: auto-close REMOVED, and the two ancestry mutations with it — a green closes, comments on
    # only the first issue, or is handled as red; the marker dropped; a second red opens another issue; gh swallowed.
    # ⟳ 6 -> 14, backlog #495 r1 (Codex 4 / Claude M1): a FLAKY mutant FILED — never filed, scanned before the red
    # alert, a missing directory read as none, no comment on the open issue, a name listed twice, one shard read,
    # the names left out of the body, and a write with nothing to file.
    # ⟳ 14 -> 20, backlog #495 r2 fold (Codex 2+3): a missing shard file read as none, the shard count not read from
    # the matrix, two matrix lines or an empty one accepted, a name cut at its first `: `, a line without the tail
    # read at a guess. Four r1 entries re-bound (the call in two, the unset-directory guard, the shard loop).
    # ⟳ 20 -> 23, backlog #495 r3 fold (Claude M1): one missing shard file discards the present files' names, the
    # raise runs before the filing, and "no FLAKY mutation" printed for unread shards. Five entries re-bound to the
    # split read/raise (the filing call, the red-alert order, the unset guard, the missing raise, the shard loop).
    # ⟳ 39 -> 33, backlog #619 R1 (architecture review 2026-11-13, #629): the log grep, the per-job-index shard files
    # and `ci_flaky_contract` RETIRED with their 24 entries (dedupe, one file read, a missing shard file, shard_count
    # x3, flaky_names x2, the contract x16). 18 added for the records: an extra
    # key, another schema, a bool as an int, shard 0, a non-bool `complete`, an empty name, no record, totals that
    # disagree, two records for one shard, an incomplete shard not a problem or its names dropped, a missing shard,
    # a name listed twice, file order, the top level only, an unparseable record skipped, and a pull request that
    # files or is not red. Five entries re-bound: the filing order, the unset guard (now RECORD_DIR), the three M1.
    # ⟳ 33 -> 37, #619 r1 fold: a duplicate JSON key kept at its last value and an unreadable record's reason lost
    # (Codex); a shard above the total and a non-list `flaky` accepted (Claude m1).
    # ⟳ 37 -> 46, backlog #1037 (run outside CI, it wrote to a real issue): each of the four values accepted when empty,
    # an unknown SWEEP filed, a cancelled or a skipped sweep refused, the refusal not stopping, a pull request refused.
    # ⟳ 46 -> 56, #1037 r1 fold: a blank value accepted, the refusal exiting 1, and eight in the reader of the alert
    # step's `env:` and its job's `needs:` (spaces, quotes, nesting, a renamed `env:`, another job's `needs:`, a list,
    # another step, no step).
    # ⟳ 56 -> 60, #1037 r2 fold (Codex CX-1, CX-2): a `needs:` name or an `env:` line read in part, a second step running
    # this script not looked for, and the alert step found by name. Six r1 entries re-bound to the rewritten reader.
    # ⟳ 60 -> 54, #1037 redesign (architecture review 2026-12-24): the reader of the alert step went, and its 12 with it.
    # Six arrive on the literal comparison: a second line naming the script, the step's first three lines, a line after
    # its `run:`, and `needs:` with another value, continued on a deeper line, or followed by a comment.
    # ⟳ 54 -> 48, #1037 retreat (that review, section 4): the comparison went too, and its six with it. Two plain "is this
    # text in ci.yml" cases replace it, and the script has no line of its own behind them to mutate.
    "scripts/sweep-red-alert.py": 52,  # backlog #1071: 48 -> 52 (the records against the PLANNED count)
    "scripts/session-skill-report.py": 9,  # backlog #1042: which tool calls are counted, and from which record and file
    "scripts/start-full-sweep.py": 27,  # backlog #1070: the full sweep's starter, pinned in the series that creates it
    # backlog #588 (2026-11-14): the sweep's cost-table generator, pinned in the commit that creates it — the
    # log parse (the 0-based index, fractional seconds, an unfinished, selected or mismatched shard), the exact
    # attribution (a name, the count, a control's and a re-control's target), and the table (median fixed costs,
    # the mean per-mutation cost, the default fixed cost, nothing to tabulate). Each verified red on a temp copy.
    # ⟳ 13 -> 27, #588 r1 fold: a prefix label, a negative gap, a malformed index or timestamp, an index outside
    # the total, a schedule run and an unnamed event, a run's duplicate / missing shard / two totals / two events,
    # the p90 defaults and their rank, the refused table never written. Four re-bound to the exact compare.
    # ⟳ 27 -> 29, #588 r2 fold: a count's length bound, and the verdict line's counts through the bounded reader.
    # Two re-bound (the verdict/env compare, whose line moved; the digits pattern).
    # ⟳ 29 -> 33, backlog #651 r1 fold (Claude M2): a nightly (seed-varied) run is READ, at one seed's cost — the
    # gap not divided, the divisor a constant 2, a seed list read mid-line, two seed counts in one run. Two
    # re-bound to the renamed refusal case (a schedule verdict that lists no seeds; an unnamed event).
    # ⟳ 33 -> 36, backlog #651 r2 fold (Codex M2): a seed list DECLARED but malformed is refused, not read as none —
    # the declaration ignored, two declarations read as one, the per-mutation `=` form counted as one. One re-bound
    # (a seed list read mid-line) to the r2 case, which replaced the r1 case that accepted it.
    # ⟳ backlog #754 (2026-11-30): 36 -> 57. C1, the cut's headroom checked against ci.yml (`--fit`): the
    # slowdown and setup constants (2), the per-event budget arithmetic (3), the ci.yml shape reader (6),
    # min_shards (2), --fit's exits and its minutes (3). C2, `--keep` carrying hand rows (5).
    # ⟳ 57 -> 74, backlog #754 r1 fold (3 re-bound, 17 new): the seed reading — each seed a literal or one $(( )) (2),
    # no other line naming SEEDS/--seeds (3), one reset (1), one SEEDS_ARG command (1); the matrix is the shard list
    # alone (2); the per-mutant tail — dropped, once per shard, one run, a copied 600, the N cap, no ceiling (6);
    # --keep as a set and against the manifests (2).
    # ⟳ 74 -> 80, backlog #754 r2 fold (2 re-bound to `fits`, 6 new): `fits` at the boundary (1) and wired into
    # fit_verdicts (1); fit_refusal's seed count (1), its refusal (1), no --seeds as one run (1); a step-level
    # timeout-minutes refused (1).
    # ⟳ 80 -> 78, backlog #754 r3 fold (Phase 6, prototype A; LOWERED DELIBERATELY): fit_refusal deleted with the
    # runtime check (-3); the step-level timeout refusal re-bound to `fit` asking check-plan-code.sweep_limit_pin
    # (0), and a check-plan-code without that pin is CANNOT RUN (+1).
    "scripts/sweep-costs.py": 79,  # backlog #1071 r2 redesign: 81 -> 79 (--fit reads check-plan-code.SHARD_CEILING: the reader of the plan job's text and its two mutations are gone). backlog #1071 r1 fold: 80 -> 81 (a plan job that does not size its list from the ceiling). backlog #1071: 79 -> 80 (a matrix that does not read the plan). 78 -> 79 (backlog #795: --fit refuses a table under the floor)
    # backlog #534 (2026-11-06): the batch full sweep — assemble, judge, land — pinned in the commit that creates it.
    # The branch name (1), readiness (6), the union resolver (7), membership (1), attribution and bisection (5),
    # assembly (1), landing (6), the batch/* refusal (1). Not mutated, on purpose: `merge_into`'s outside-UNION_FILES check, which
    # `resolve_text` backs up (a mutation there is masked by design), and `_refresh`'s own tree check, which the
    # per-step tree assertion after each merge backs up.
    # ⟳ 28 -> 68, batch-ci r1 fold, none retired (6 re-bound: four anchors and three expects moved with the code).
    # The 11 survivors R1-F7 named (11); check-merge-ready admission and its re-ask in land (R1-F1, 8); the base
    # re-read (C2, 2); master unmoved and the predicted squash (C1/R1-F3, 2); the latest run and what is a verdict
    # (C3/R1-F4, 5); Schema gates required and the coverage line (R1-F6, 2); whole-block union and its policies
    # (C4/R1-F2, 5); the import closure and its call site (C5/R1-F5, 5). `_refresh`'s pre-push tree check is mutated
    # (Codex r1). Not mutated: `_run`'s timeout, which only a real hung subprocess exercises.
    # ⟳ 68 -> 83, batch-ci r2 fold: 4 RETIRE with their subject (the home-grown import closure's regexes, harness
    # and transitivity — attribution now uses `check-plan-code.select_manifests`), 5 re-bound (the union rewrite
    # moved four anchors; the call site's moved), and 19 added: the union keeps each line in its section (R2-F1, 4),
    # the harness's reach and an unrunnable selector (R2-F2, 3), re-run a red that names nothing (R2-F4, 3),
    # answer-bound members never refreshed (R2-F3, 6), and the UNKNOWN re-read and the plan clean-up (R2-F5, 3).
    # ⟳ 83 -> 95, batch-ci r3 fold (the Phase 6 redesign of the docs union): 2 RETIRE with their subject (`_moved`,
    # the hunk-level section check, deleted), and 14 added: the whole-file postcondition's call site on the clean
    # path and its verdict (2), each clause P1, P2, P3, P4, P6 and P7 deleted (6), P4's re-sectioned base line (1),
    # P6 over the whole result (1), the prefix cut applied to the result (1), the one-side skip (1), several merge
    # bases (1), and the worktree created inside plan's clean-up (R3-F3, 1). Not added: the review's "cut = n",
    # which is EQUIVALENT — dropping the shared heading relabels its section to None in all four lists alike.
    # ⟳ 2026-11-11 backlog #495 r1 Codex 5: 95 -> 96 — a FLAKY line read as a failing mutation (`failures`).
    # ⟳ 2026-12-10 backlog #836 / #837 / #839: 132 -> 143. The refresh's renewal (7): never renewed, refused and pushed
    # anyway, its STOP's words, the new id not released, an ended reservation stops it, a release that cannot run is
    # taken as done, the old id forgotten early. A push that never left and its local branch (4): kept on CannotRun, kept
    # on a crash, deleted on success, every batch branch deleted. 3 re-anchored: the two kept-reservation entries now each
    # cover ONE failure path (#839), and "the refresh asks again" is now "asks while still holding its own reservation".
    # ⟳ 2026-12-10 the same branch's round-1 fold: 143 -> 158. The branch clean-up (X1-H1, 12): deletes wherever it points,
    # compares then deletes in two steps, ignores a checkout, keeps silently, its own error replaces the one reported, says
    # it kept a branch never made, each of the four call sites by name, the tip read back from the branch, the made commit
    # not followed. The renewal (CL1-L4, 3): an ask that cannot run swallowed, a release with no id, the released id kept.
    # 3 re-anchored, same intent: the refused ask's kept branch, every batch branch deleted, R3-F3's early worktree.
    # ⟳ 2026-12-10 the same branch's round-2 redesign: 158 -> 151, a FALL, and no rule is loosened: `plan` makes no local
    # batch branch, so the code 21 entries mutated is gone (master has 132, so the branch as a whole still rises).
    # Removed (21): the branch clean-up and its call sites (R2-F5, R3-F3, T7's refused push, backlog #837, X1-H1: 19), the
    # refusal of a name that exists here (R1-F7), and the did-the-push-leave guard (its flag is gone; "a successful batch
    # push releases its reservation" still covers it). Added (14): a named local branch again, its name refused again, its
    # name deleted, the commit read back from HEAD, HEAD moved without the compare, HEAD moved through a branch, an empty
    # member, sent by name, a GitHub branch fast-forwarded, the dry run's id cut, a push by hand advised, the release's error
    # masks the failure, that error on two lines, a Ctrl-C keeps the reservation. 5 re-anchored, same intent. 2 name a renamed case.
    # ⟳ 2026-12-10 the same branch's LOW fold (redesign r1): 151 -> 165. A failed or interrupted `git worktree add` (X1-L1, 6):
    # nothing cleaned, a Ctrl-C not cleaned, one --force, the folder left to git, the clean-up's error masks the add's, the
    # parent kept. The worktree dropped only on success (CL-L1), the lease with no expected value (CL-L2). MERGE_HEAD (CL-L3,
    # 5): looked up by name, any commit, a second commit, the path read from the cwd, the PR not named. Land's unguarded
    # release (CL-L5). 7 re-anchored, same intent: the release moved into one helper, and the empty member's check.
    "scripts/batch-ci.py": 197,  # 193 -> 197 (backlog #1062); backlog #1090 r1 fold: 188 -> 193 (a line quoted from a red suite is not a second failure, in a job log and bare). ⟳ 2026-12-24 build-review-lows r2 fold: 184 -> 188 (CX-1: a release judged on the shown words; CX-2: a subject cut first, stderr and `main` showing a line as it came; 3 re-anchored). ⟳ 2026-12-24 build-review-lows r1 fold: 181 -> 184 (CX-1: a token-only address kept, the cut made before the user part goes, gh's words shown as they came). ⟳ 2026-12-24 backlog #932: 179 -> 181 (a failed git command's words cut at 300 again; the tail and the cut's notice dropped). backlog #1021 r2 fold: 178 -> 179 (C2-3: a skipped half named by its conclusion). r1 fold: 175 -> 178 (C1-M1: the aggregate `verify` never excluded, excluded even when every half succeeded, excused only by a FAILED half; each killed by its #1021 r1 C1-M1 case). 2026-12-11 174 -> 175 (backlog #940 r3 fold, 1 new: the refresh pushed to and bound to branch pr<N> derived from the PR number instead of the PR's real head branch (CL3-L1); killed by hand on a copy by the middle-member case, PR 17 now on branch feat-17). 172 -> 174 (backlog #940 r1 fold, 2 new: the refresh built for the LAST member and final tree instead of the current one (CL1-M1); the refresh commit without its origin/master parent (CL1-L1); each killed on a copy by the middle-member case). 170 -> 172 (backlog #940, 2 new: the refresh's renewal hard-coded to PR 2, its bind hard-coded to branch pr2; each killed by hand on a copy by its named backlog #940 case). 165 -> 170 (backlog #933, 5 new: git asked before the folder is deleted (CL3-L1); a successful plan, and a landing refresh, keep no worktree (CL3-L2, 2); a clean-up's raise caught and said once, never replacing the first failure (CL3-L3); both reservation ids released (CL3-L4); each killed by its named case. The other changed anchors are re-anchors, no new entry). 129 -> 132 (backlog #811 S1 Task 7 round-3 fold: R3-CL-M1 a release after a successful batch push and the did-the-push-leave guard dropped, each killed by T7 row 12; R3-CL-L1 the release only on CannotRun, killed by its named T7 fold R3-CL-L1 case; 1 re-anchored: the failed batch push's release, now in a finally); 128 -> 129 (backlog #811 S1 Task 7 round-2 fold, R2-CX-B1: a duplicated reservation id is released once; killed by hand by its named T7 fold R2-CX-B1 case); 120 -> 128 (backlog #811 S1 Task 7 round-1 fold: a usage error is CANNOT RUN, the STOP line's one prefix and one full stop, an admit with no id only on the override's no-reservation line, that line's wording bound to the real gate, exactly one id and the extra ids released, the failed batch push's release; each killed by hand by its named T7 fold case; 3 re-anchored: the batch ask keeps its id, the single id returned, the land release); 106 -> 120 (backlog #811 S1 Task 7: batch-ci.py asks the CI capacity gate for itself: the batch ask, its refusal and its branch cleanup, the land ask before the first merge and its refusal, no second ask at the refresh, the bind, the release and its no-refresh condition, the printed id kept, rc 2 never an admit, the bind flag spelled to parse_args, --ask not --status, the root-built gate path; each killed by hand by its named T7 case); 105 -> 106 (backlog #798: a raise's message keeps the got-delimiter unbroken; killed by the new case); 96 -> 105 (goal node tree S3 Task 16: the features.md entry, the tree arm, P8 compare, _merge3 wanted + both-sides, the line exclusion, parser problems, the policy scope, a parser that cannot load)
    # backlog #397 (2026-11-09): the CI-duration tripwire, pinned in the commit that creates it. 25: the 25%
    # threshold in three directions, both sample minimums, the median, the zero baseline, the slowest-shard group
    # row and its derivation, the skipped-job filter, the idempotent append, the run picker, the week step, the
    # fetch's skip / budget / incomplete-run branches, the two CANNOT RUN exits, and the report and CLI wiring.
    # ⟳ 25 -> 44 (r1 fold): 19 added, one or more per finding — the timeout-kill kept, a non-timeout cancel voiding
    # the group row, the annotation test and its fetch wiring (R1-F1); none-recorded and the stale log (R1-F2); the
    # default week (R1-F3); the CLI and record_main crash wrappers, a real ISO week, field types and merged_at
    # (R1-F4); both halves of combine_rc (R1-F6); the truncated percentage (R1-F7); the per-call timeout (R1-F8);
    # and the PR / jobs / runs truncation refusals (R1-F9). Six entries re-anchored to the moved code, none retired.
    # ⟳ 44 -> 61 (r2 fold): 17 added — a PR is a snapshot written whole and checked on read: the unmeasured list,
    # the no-timestamp shard voiding its group (R2-F4), the complete / torn classes and their three torn clauses,
    # the retry-and-replace of an incomplete snapshot and the torn refusal (R2-F2), any unrecorded PR is rc 2 and an
    # unmeasured job is NOT MEASURED (R2-F1), an empty jobs list (R2-F3), the lock (R2-F5), the week checked against
    # the merge date (R2-F6), and the constant --since (R2-F7). One expect renamed with its case, none retired.
    "scripts/ci-durations.py": 62,  # 61 -> 62 (backlog #798: a raise's message keeps the got-delimiter unbroken; killed by the new case)
    # backlog #361 (2026-10-28): the compaction snapshot/audit/print, pinned in the commit that creates it.
    # ⟳ 18 -> 21 (the automated review of a13f0b8f, MEDIUM): the prefix-only answer fallback RETIRES with its subject
    # (the behaviour is now forbidden), and four are added — the fallback restored, pasted content shown, the real
    # transcript's `</pasted_content id=…>` closer unmatched, a tool_result-carrying turn read as a prompt. Four
    # anchors retargeted onto rewritten lines.
    # ⟳ 21 -> 23: the ledger read from the MAIN checkout (a worktree's own is empty), and the fallback said aloud.
    # ⟳ 23 -> 22: the main-checkout rule MOVED to session-state.main_checkout (one copy), so the entry that re-pointed
    # this file's read retires with its subject; session-state's manifest now holds it.
    # ⟳ 22 -> 39, PR #425 round 1 (Codex): +19 for XB1 (question and result provenance, one answer per question, the
    # RECORDED heading), XB2 (fail closed: one block, matching ids, withhold to the end), XM3 (one deadline, no waiting
    # executor), XM4 (the receipt: session, nonce, written first), XM5 (UNAVAILABLE keys) and Xm6 (bounded keys); two
    # retire with their subject (the age-only audit pairing; the closer-id regex, now `withhold_pasted`); four retargeted;
    # and the audit's NOT CHECKED lines placed before the dropped list the cap cuts (found folding Xm6).
    # ⟳ 39 -> 59, PR #425 round 2 REDESIGN: the manifest is REBUILT against the rewritten file. The in-process
    # deadline entries (SNAPSHOT_BUDGET, `bounded`, the waiting executor) RETIRE with their subject, replaced by the
    # capture CHILD killed with its process group; per-session files, XM1 session binding and typed flags, CM1/Cm2
    # name matching, CM3/CM4/XM5 completeness and Xm6's owner-wait and final-size bounds each gain an entry.
    # ⟳ 59 -> 59: the capture child's group is killed after it exits too, for ANY reason (+1); that kill subsumes the
    # timeout path's own group kill, so "only the child is killed" retires as an equivalent mutant (-1).
    # ⟳ 59 -> 69, PR #425 round 3 SPLIT. RETIRED with their subject (the code is DELETED): the backlog-word PR exclusion,
    # "dropped" reporting, the "names everything" sentence, the audit's receipt-epoch check, the COMPACTION HAPPENED
    # heading, and `mentioned` (two entries) — each replaced by an entry on the code that replaced it. RETARGETED onto
    # rewritten lines: the print's checks, `_off`, the bad-session-id guard (now `open_session_dir` alone), the audit's
    # nonce and omitted lines. ADDED: Xr8 null flags, found/not-found, the disclaimer, the fixed bound, `PR` required,
    # `read_in`'s type and size checks, the audit and print children's kills, O_NOFOLLOW, CR1's caller-group calls,
    # and the NOT CAPTURED tagging.
    # ⟳ 69 -> 55, PR #425 round 4 DEFER. RETIRED with their subject (21): the AUDIT is deferred to its own backlog row
    # and its code deleted (14 entries: found/not-found, the disclaimer, `PR` required, the PR and ask boundaries, the
    # bracketed ids, the audit's nonce, its omitted and NOT CAPTURED lines, its compact_summary refusal, its child's
    # kill, the print's audit nonce, the old audit.md deletion), and with it the keys' variable-length lists
    # (`bound_keys` x3, the PR list, the ledger list, `omitted`) and `tag_uncaptured`. ADDED (7): the stdin byte cap on
    # a pipe and on text, the children inside the hook's absolute deadline, NOT CAPTURED placed by `render(mark=)` and
    # never found by search, the main checkout asked once, the snapshot shown at all. RETARGETED: the freshness
    # boundary (age < 0, age >= 30 min), the print child's kill onto the deadline, five expects renamed.
    # 55 -> 54: the snapshot's final `fit` retires as an EQUIVALENT mutant — with the keys line now four fixed fields,
    # every section is capped and the owner section takes only the room left, so no input reaches the backstop.
    # ⟳ 54 -> 58 (context floor): the print's digest (whole snapshot, path, owner section, NOT CAPTURED line).
    # ⟳ 58 -> 63 (context floor r1): the owner's words kept whole, the title block, a cut that keeps NOT CAPTURED, a
    # heading level that must not end the section, and the other sections' bodies left in the file.
    # ⟳ 63 -> 73 (context floor r2): the snapshot selects by the declared kind, owner text is never cut (decisions, what,
    # on_done, /compact instructions, title block), the cap makes room for it, the digest puts it first, and the in-flight
    # block says where the owner entries went.
    # ⟳ 73 -> 75 (context floor r3): the print's cut names the owner decisions it took (the ids, and the reader of the
    # digest's whitespace-cleaned lines). The reserved room for the notice has NO mutation: the case's lines are short
    # enough that the cut's own slack hides it.
    # ⟳ 2026-10-30, backlog #407 (counted on its own branch from 54, merged after the context floor): +4 — the
    # real-time cases' marker (1), CI's real-time step (2), the hook modes never reading it (1); the CR1 own-group
    # entry RETARGETED onto the event-ordered case.
    # ⟳ r1 fold: +6 — the stdin deadline's wiring in `main` and gh's own 8 s, in every run (the two mutants r1
    # proved survived the skip); the CI step's `if:`/`continue-on-error` on the step and the job, and its job (3); no
    # hook mode naming the marker, statically (1).
    # ⟳ r2 fold: +4 — the child adapter's gh and git timeouts (Codex A, B), and the self-test step only directly under
    # `steps:` (matrix data; a nested list item). Merged with the context floor's 75: 75 + 14 = 89.
    # ⟳ backlog #1021: 91 -> 96 — the self-test is looked for in the halves the aggregate `verify` needs; +5 (needs
    # read, aggregate `if:` only always(), a missing half refused, only needed halves searched, the HALF's keys judged).
    "scripts/compaction-state.py": 234,  # 2026-12-31 backlog #1113 r1 fold: 226 -> 234 - 8 added: the lines passed over counted and said (4), half a character written (1), a receipt's session and nonce and a keys line's nonce that are no text (3); 5 re-bound. 2026-12-31 backlog #1113: 218 -> 226 - 8 added: the three readers of JSON nested too deeply, and what is a time (too large, NaN, no number, at the receipt and at the earlier whole capture). 2026-12-31 backlog #1132 r2 fold: 216 -> 218 - 2 added: a text that its record names as typed, or that was queued, is no command. 2026-12-31 backlog #1132 r1 fold: 215 -> 216 - 1 added: a name with no message is no command; 1 re-bound. 2026-12-31 backlog #1132: 212 -> 215 - 3 added: when three elements are one command (one of each kind, a name of one word after a slash, a message that repeats the name). 2026-12-31 backlog #1126 r1 fold: 208 -> 212 - 4 added: what is kept and cleaned of a subject or a failure text is bounded; 3 re-bound. 2026-12-31 backlog #1126: 203 -> 208 - 5 added: what makes a history a part (3), the reading of the log inside the bound (2); 6 re-bound. ⟳ backlog #1129, #1130 r1 fold: 203 kept (retired: two messages with no id are one; new: the words picked out before the wait; the lost-`origin` one now breaks the count by form). ⟳ backlog #1129: 199 -> 203 (one late source does not cost the others). ⟳ backlog #1130: 193 -> 199 (the messages sent while a turn ran). ⟳ backlog #1120, #1119: 147 -> 193 (the start-up line on the handoff's age, 40; the text for the summary, 6). ⟳ backlog #1105, #1106 r3 fold: 145 -> 147 (the newer capture kept, and the dropped one not said to be written, 2; a huge number or deep nesting in a mark, 1; retired with its line, a new mark removing the dead ones: 1). ⟳ backlog #1106 r2 fold: 142 -> 145 (each mark a file of its own: 7 new; retired with the claim and its give-back: 4). ⟳ backlog #1105, #1106 r1 fold: 120 -> 142 (the session's own checkout, 3; the whole capture kept at every step, 6; the marks claimed, given back and swept, 13). ⟳ backlog #1105, #1106: 103 -> 120 (one place, a folder for each agent and the earlier whole capture, 10; the mark and its one warning, 7). ⟳ backlog #1026 r3 fold: 102 -> 103 (CL-5: a comment after the self-test step's `run:`, after its job's `steps:`; retired: any `if:` on the aggregate passes. Its loop was a second copy of a rule the next clause and gates-for-pr's allow-list hold, and is deleted). ⟳ backlog #1026 r2 fold: 101 -> 102 (the aggregate must carry `if: always()`). ⟳ backlog #1026 r1 fold: 100 -> 101 (a comment after the aggregate's `if:`). ⟳ backlog #1026: 98 -> 100 (`needs:` read by gates-for-pr's verify_halves; every half held to its half_problems). ⟳ backlog #1021 r3: 97 -> 98 (the workflow top level held to gates-for-pr's workflow_problems). r1: 96 -> 97 (the aggregate held to gates-for-pr's allow-list). 89 -> 91 (dashboard-retire S1 Task 4: pending_asks stops calling read_asks, an asks problem counts as zero)
    # backlog #440 (2026-11-01): the PreCompact boundary hook — the ceiling, idle and block order, the three
    # mid-work signals' detectors, W's precedence and fail-open, the snapshot chained only on ALLOW, the log path.
    # ⟳ r1 fold: +13 — the sentinel's `paused:`/`session:`, the ceiling's clamp under the model limit, a completed
    # foreground result, the agent lease, activity beyond assistant records, malformed records, a non-string cwd,
    # non-blocking opens, undecodable snapshot output. 28 + 13 = 41.
    # ⟳ r2 fold: +4 — a report quoting the launch phrase, the ceiling's floor at W, its `no-headroom` label, a
    # nested repo's checkout. 41 + 4 = 45.
    # ⟳ backlog #537 (2026-11-06): the explainer question watcher is not a monitor signal — the flag ignored, one
    # watcher silencing a CI monitor, -F, the chaining test, quote stripping, the path's two boundaries, the flag
    # never recorded: +8. 47 + 8 = 55.
    # ⟳ r1 fold (backlog #537): the denylist became an allowlist over shlex tokens — 5 regex entries retired, 18 added,
    # one per clause (-F, one path, the path's two boundaries, the first program, the filter allowlist, a later stage's
    # operator, the newline, the substitution scan and its four clauses, `#`, an unparsable command, each redirect).
    # 55 - 5 + 18 = 68.
    # ⟳ r2 fold: the 18 shlex-clause entries retired, 14 added, one per template clause. 68 - 18 + 14 = 64.
    # ⟳ r3 fold: +3, each widening the path position (a space, `$`, `~user`) and each expecting the r3 F1 case. 64 + 3 = 67.
    "scripts/check-compaction-boundary.py": 91,  # 89 -> 91 (backlog #1124: a notice naming `<synthetic>`, and a row that is no reply). 68 -> 89 (backlog #1118: the limit read from the model, its two call sites, the subagent, the disabling variable, which rows name the model or the size). 67 -> 68 (backlog #798: a raise's message keeps the got-delimiter unbroken; killed by the new case)
    # backlog #455 (2026-11-01): a subagent's foreground Bash call that can block past 270 s is refused. Pinned in the
    # commit that creates it (21). ⟳ r1 fold: the sleep and watch rules removed, the effective timeout read the way
    # the harness reads it — one entry per clause of that reading, the exemptions, the deny JSON and NOT CHECKED: 29.
    "scripts/check-agent-long-call.py": 36,
    # backlog #457 (2026-11-01): a subagent's read of more than 300 lines, or a re-read of an unchanged file, is
    # refused. Pinned in the commit that creates it — one entry per clause of the Read and Bash readers, the
    # exemptions, the re-read record and NOT CHECKED: 51. ⟳ security fix: + the state directory's symlink, owner and
    # mode checks. 51 + 3 = 54. ⟳ r1 fold: the re-read rule and its state removed (-10); the notebook/PDF/image
    # exemption, `sed` as one stream with `q`, globs, a later stage's own files, `-`, `|&`, subshells, `sed -s`,
    # `head -q`, exact `head -n -K` and the cwd check added — one entry per clause: 77. ⟳ r2 fold: Bash narrowed to a
    # SIMPLE command; the pipeline, heredoc, subshell and assignment entries removed (-19), one entry per clause of
    # `simple_command`, `-` as stdin and the 18-digit number bound added (+25): 83. ⟳ backlog #465: a `;`/`&&` list
    # summed — one entry per clause of `split_list` and `list_spans` (+15); the `cd DIR &&` prefix of
    # `simple_command` became a list part (-4, +1 for the list's `cd` test): 95.
    "scripts/check-agent-large-read.py": 107,
    # backlog #685 (2026-11-20): pinned in the commit that creates it — one mutation per rule the hook applies.
    # backlog #1051 (2026-12-25): +14, one per clause of the one rule for "this session's own scratch folder": 109.
    # +17, one per clause of what a `find` in that folder may run: 126.
    "scripts/check-rm-backup.py": 205,  # backlog #1068: 138 -> 205 (deletes that went through with no backup).
    "scripts/check-hook-commands.py": 34,
    # backlog #364 (2026-10-27): the launcher's own test, pinned in the commit that creates it. Its
    # Python rules only — the launcher's shell mutants are killed inside its `--self-test`.
    # backlog #388 (2026-10-30): 12 -> 18, the uncrowded world base (the bound, its ancestors, `top`, the pick) and a timed-out launch as a red world.
    # backlog #513 r1 (2026-11-20): 21 -> 33, the fail-closed worlds (C1, X1, X2), the stderr and stdout comparisons (C4, C3), the real hook names (X3) and C2's git precondition (+13); minus U4's decoy entry (-1), which SURVIVED once C4 made every NOT RUN case compare its own stderr reason: u4 without the decoy reaches a different refusal and still goes red, so the decoy is no longer what kills it.
    # backlog #513 r2 (2026-11-20): 33 -> 39, one entry per r2 world (Codex 1's commondir and its objects/, Codex 2's decoy, the other real repository, the fake common dirs' missing part, the junk gitdir).
    # backlog #513 r3 (2026-11-20, Phase 6: git names the main checkout): 39 -> 47, one entry per r3 world that can be unmade (two GIT_* steering cases, M1's separate git dir, M3's bare clone, B2's objects/, the two fake gits, C1's wB); every r1/r2 world entry is kept (each still turns its case red under git's answer), and the stderr-comparison entry now names g2, since c1d was retired with the hand-parsing.
    # backlog #811 S1 Task 5 r1 fold (2026-12-05): 47 -> 50, the linked worktree whose launcher is main's (unlinked, and row 24 started in main), and the stderr line count (M24, M27 survive each); the never-answering git re-anchored after its warm-up line.
    "scripts/check-run-hook.py": 59,  # land-1208 r4 fold: +4 (R4-CL-L2: a 2–4 s reading passes, killed by mutant p6i and the low-reading row; the charge is the bounds not the readings, killed by the charge row; a low reading is not re-run, killed by the low-reading row; R4-CL-L1: the owner-success route world never built, killed by the route row; each killed by hand on a copy outside the repo); the Phase 6 `worktree list` CLEAN_S entry re-bound (its inline range is gone) and renamed, still killed by mutant n4g; the launcher mutants p6i/p6j are in-self-test mutants; land-1208 Phase 6: +1 = -3 (the alarm recorder deleted: its never-compared, run-without-recorder and recorder-self-check entries) + 4 (the corpus-wide invariant not compared, killed by mutant n4f; the `worktree list` bound taken as CLEAN_S, killed by mutant n4g; the timer fake's own check skipped, killed by its Phase 6 row; a missing call counted, killed by the observe row; each killed by hand on a copy outside the repo); the new launcher mutants p6a-p6h are in-self-test mutants; land-1208 r2 fold: +2 (R2-CL-M1: ALARM829 runs without the alarm recorder, killed by ALARM829; the recorder's own check never reports, killed by the R2-CL-M1 decoy row; the perl-line mutants n4i/n4j are in-self-test launcher mutants); land-1208 r1 fold: +1 (R1-CX-H1: the alarm each git call is handed is never compared, killed by mutant n4f); backlog #811 S1 Task 5 r2 fold: +1 (R2-CX-B1: CI28 sets a relative CLAUDE_PROJECT_DIR)
    # backlog #373 (2026-10-27): the fixture-git guard and the helper it enforces. 17 -> 36 and 6 -> 12 in the
    # round-1 REDESIGN (isolated(), the closed entry shape, the import-time capture rules); 36 -> 45 in round 2's
    # SPLIT (one argument-free item, the subcommand rule, GIT_SUITES). `fixture_git.py` is a LIBRARY, so the literal list below is its outside observer.
    # ⟳ backlog #382 (2026-10-27): 45 -> 32. Every `--self-test` is wrapped, so the BUILDER DETECTOR and GIT_SUITES are
    # deleted and their 19 entries retire with their subject; 6 are added for the population rule (the entries
    # `check-main-drivable.suite_entries` reads, a flag test with no entry, a file with no self-test, the named refusal);
    # 32 -> 35 for rule 5, no process launch at import, which replaces the deleted module-level-build refusal.
    # 35 -> 48 in the r1 fold (Codex XM1-XM4): the literal population, named entries, undecorated sync entries, and
    # rule 5 over every file with class bodies, except types, TryStar, rebinding, __import__, getattr and asyncio.
    # r2 fold: rule 5 EXECUTES each import under an audit hook, so its 10 static spelling entries retire with their
    # subject and 10 are added (the events, the timeout and crash as CANNOT CHECK, the named event, exit-time launches,
    # ctypes, effects reported, EXEMPT files imported) — 48 -> 48.
    # r3 fold (SPLIT): 48 -> 55, the -I -S audit child and rule 5's static direct-launcher half.
    "scripts/check-fixture-git-isolation.py": 55,
    # ⟳ 2026-10-30, backlog #407: 12 -> 13, the mutation harness's run marker passed through isolated().
    # ⟳ 2026-11-07, backlog #512: 13 -> 19, the block's own temp directory (TMPDIR, tempfile.tempdir set and given
    # back, removed on every exit, the fresh HOME inside it). r1 fold: 19 -> 23, the restore of TMPDIR and the
    # cache EXACTLY, from an unset TMPDIR and a None cache, on a refused block too (Codex R1-F1, Claude R1-F1).
    "scripts/fixture_git.py": 56,  # 54 -> 56 (backlog #1053: a stand-in program whose interpreter is not quoted, or is not the one running now); 50 -> 54 (backlog #991, where the raise is placed: an unnamed body not looked for, the block's generators not skipped, a library's line printed, the block's own line dropped); 39 -> 47 (backlog #977 r1: SystemExit reported, KeyboardInterrupt exempt, the report always one line) -> 50 (r2: any BaseException from formatting, GeneratorExit exempt, the stand-in raises on ==, != and hash)
    # backlog #823 (2026-12-25): the one runner of a self-test split into parallel parts, pinned in the branch that
    # creates it.
    # r1 fold, 42 -> 60: +12 for the rules the fold added or bound (a line with no end, a negative number, a red case after
    # the summary, the deadline between records, nothing started without os.waitid or with SIGCHLD ignored, the part known
    # before its process), +6 for cases 6, 8, 13, 14, 24 and 31, which no entry named.
    # r2 fold, 60 -> 63: a number above the limit, the count of a part that is a problem, a leader something else reaped.
    # backlog #1111, 63 -> 67: the cases not run of a green part are named, those lines only, and only when it counts any.
    "scripts/suite_parts.py": 67,
    # backlog #481 (2026-12-03, plan Task 1): the early-stop reporter and exit rule, pinned in the commit that creates it.
    "scripts/suite_stop.py": 22,  # 21 -> 22 (backlog #481 build r1 L3: a stop re-raised to run after a swallow)
    # ⟳ 2026-09-07. Third of PR #247's four, and the money one — backlog #26's trigger. Six
    # targets in the PURE halves: the per-occurrence line scan (the r12 blocking defect), the
    # comment/code bucket, the SQL string blanker, block-comment NESTING, the SQL line-comment
    # blanker, and the ledger's file ordering. TWO first attempts were WRONG and the harness
    # said so: disabling the dollar-quote branch SURVIVED (that case is actually killed by the
    # STRING branch — its fixture puts the create inside quotes), and dropping "scripts" from
    # PRODUCTION_DIRS CRASHED, because the fixture mkdirs from that same tuple.
    # ⟳ 2026-09-27: 12 -> 16. Four mutations for the ESCAPE CROSS-CHECK, which explains why a
    # refusing gate did not see the `NO-ENTRY:`/`NO-REVIEW:` the author believes they wrote. One
    # per distinguishable state (misdirected, invisible, inert-other) plus one that makes it run
    # on gates that did NOT refuse — the shape that would turn an explanation into an accusation.
    # ⟳ 2026-10-25: 16 -> 30 — the house rule's HOLD stage (`hold_reasons`, `final_verdict`, and
    #   main()'s wiring over a fake `_run`): fourteen entries added, none retired.
    # ⟳ 2026-10-25 r1 fold: 30 -> 41 — a deleted gate, old-side distance, the hooks' `deny`/`exit 2`,
    #   gate CALLERS, a removed pin, and main() on NO-ENTRY. Eleven added; one anchor rebound, none retired.
    # ⟳ 2026-10-25 r2 REDESIGN (one parser, `diff_files`): 41 -> 45 — six anchors rebound onto the
    #   new parser with the same mutation each; four added (rename paths, scope exits, comments as
    #   invocations, an in-scope rename as an exit). None retired.
    # ⟳ 2026-10-25 r3 SPLIT (path identity): 45 -> 50 — two anchors rebound, five added (C-quoting,
    #   the tab delimiter, binary deletion, copies, a gate's role across a rename). None retired.
    # ⟳ 2026-10-25 backlog #353 (paths from `git diff --name-status -z -M`): 50 -> 56 — two anchors
    #   rebound, six added (headers as path source, the count join, a gained role, main()'s wiring,
    #   an add's old path, an incomplete entry), then +1 for changed_paths' old path. None retired.
    # ⟳ 2026-10-25 r5 (a positional FALSE READY): 57 -> 59 — the positional join is DELETED, so its
    #   count-mismatch entry is RETIRED WITH ITS SUBJECT (the one permitted kind of fall); three
    #   anchors rebound onto per-file patches; three added (--no-textconv, --no-ext-diff, literal pathspecs).
    # ⟳ 2026-10-25 r6 (two more FALSE READYs, per-path patches): 59 -> 63 — hunks now diff EXACT BLOBS;
    #   the two `patch_cmd` entries RETIRED WITH THEIR SUBJECT; six added (the blob pair, --text, a
    #   gitlink, the gate-root restriction both ways, add/delete signs); then the `--no-textconv` entry
    #   RETIRED WITH ITS FLAG, which a pathless blob diff makes dead (it survived, measured).
    # ⟳ 2026-10-25 r7 (two adversarial FALSE READYs): 62 -> 68 — git read as BYTES (`git_reader`,
    #   `as_text`) and a gate symlink's changed target judged as the gate; six added, none retired.
    # ⟳ 2026-10-25 r8 (three HONEST false READYs): 68 -> 71 — every script is gate code (helpers) and any
    #   non-zero status is a failure path; one anchor rebound, three added. The semantic bound is a CASE.
    # ⟳ 2026-10-25 r9 (two HONEST-SYNTACTIC false READYs): 71 -> 73 — moves keep indentation, and any
    #   non-zero int, `raise` and `assert` are failure statements; six anchors rebound, two added.
    # ⟳ 2026-10-25 r10: 73 -> 75 — sys.exit with any non-zero argument; main() fails closed on ANY error.
    # ⟳ 2026-10-31, backlog #359: 85 -> 84, RETIRED WITH ITS SUBJECT — the entry flipped the proxy for a
    # falling typed mutation TOTAL, and there is no typed total any more; the proxy and its two cases
    # are deleted with it. A falling per-file pin is still held, under its own entry.
    # ⟳ r2 REDESIGN: 84 -> 87 — a falling pin is read from the EFFECTIVE dicts (`pin_pair`), not from
    # `PIN_LINE` over the diff, which is deleted. Its two entries are REBOUND to `pin_falls`; three
    # added: a non-JSON side failing open, the base-only import fallback answering for the head, and
    # main() never reading the pins.
    # ⟳ r3 (Claude F1): 87 -> 87 — the pins are read from each side's DISPLAY by `pin_display`, so the
    # subprocess is deleted. Two entries RETIRED WITH THEIR SUBJECT (a non-JSON `--print-pins` failing
    # open, and the base-only import fallback answering for the head); two added, both fail-open
    # directions of the new read: a display `pin_display` refuses read as `{}`, and a failing
    # `git ls-tree` read as an answer. Three entries are REBOUND to the renamed cases.
    # ⟳ r4 (Codex F2): 87 -> 89 — importing THIS file for its reader fails CLOSED: the import's catch
    # and the reader call's catch, each narrowed to `Exception`, let a `SystemExit` out as rc 0.
    # ⟳ r6 (Codex F1): 91 -> 92 — the error text built from a sibling's exception is sibling code too:
    # `_describe` guards `str(exc)`, and an unguarded one lets a `__str__` that exits leave rc 0.
    # ⟳ r7 (Claude F1-F3): 92 -> 96 — what a sibling RETURNS or RAISES is reduced to exact builtins in
    # `_cross` before it leaves: isinstance in `_exact_pins`, its key/value check dropped, an unchecked
    # exemption value, and an uncoerced class name each go red. Three entries are RE-BOUND to `_cross`.
    # ⚠ Returning the original object instead of the copy is an EQUIVALENT mutant (measured: the exact-
    # type checks already refuse every subclass), so it is not pinned.
    # ⟳ 2026-11-06, backlog #533: 97 -> 99, none retired, two RE-BOUND into `pins_home`. The display moved to
    # this file: a revision read only from it, so a base before the move pins nothing (1), and the harness
    # read before it (1).
    # ⟳ 2026-11-06, sweep-pin-select r1 (Claude F1): 99 -> 102, none retired. HEAD's harness must bind the
    # pins file this script reads: the check skipped (1), a second write allowed (1), a nested binding (1).
    # ⟳ 2026-11-06, sweep-pin-select r2 (Codex F2): 102 -> 104, none retired. The binding scan counts only module
    # bindings: walking the whole tree (1), and ignoring a function's `global` (1).
    # ⟳ 2026-11-06, backlog #536 (the THRASHING architecture review, r4 fold): 104 -> 102. The static binding proof is
    # DELETED with its 5 mutations (3 from r1, 2 from r2); the held-versus-display comparison in `pin_pair` adds 3:
    # skipped (1), inverted (1), and reading only the held side's keys (1).
    # ⟳ backlog #508: 97 -> 112 — the rising-count exemption (4: skipped, any change, the prefix, the
    # suffix) and the reviewer's answers (11: the occurrence in the id, a null overlay, the exact tree,
    # the overlay read, finding-wins, the exact answer, hold_reasons, main's call site, the tree check,
    # a gate that did not run, --flagged-block).
    # ⟳ #508 r1: 112 -> 127 — the unstripped rising count (1); every tree entry compared (2: gitlinks, an
    # added path); the round's own records (3: coordinator, decision log, the baseline NOT exempt); the
    # working-tree block (2: the stash commit, the status head); an earlier tree's finding (2: the rule,
    # the call site); the block's file:line (5: the offset, the row, both hunk parsers, main's call site).
    # ⟳ #508 r2: 127 -> 141 — exact record names (3: the coordinator pattern, fullmatch, the half's own
    # directory); a finding retired only by a later round of the same subject and half on this tree (8);
    # one budget of added lines for the move and rising-count exemptions (3). Twelve re-anchored.
    # ⟳ #508 r3: 141 -> 143 — the budget is ORDER-INDEPENDENT (r3 M1): moves claimed before rises
    # (the greedy order restored), and a claimed move skipped (2). Four re-anchored.
    # ⟳ 2026-11-06, MERGE of backlog #508 with backlog #533/#536 (PR #526): both sides moved this pin from the
    # base's 97 — #508 to 143 (+46, none retired) and #533/#536 to 102 (+5, none retired) — over disjoint
    # entries, so the merged manifest holds 97 + 46 + 5 = 148 (per-entry 3-way merge: 0 missing, 0 extra,
    # 0 duplicate names).
    # ⟳ 2026-11-06, backlog #534: 102 -> 106, none retired. The advisory batch line: a green master run read as a
    # batch (1), a red batch read as green (1), the line moving the verdict (1), a diverged batch read as containing (1).
    # ⟳ 2026-11-06, batch-ci r1 fold (R1-F8): 106 -> 110, none retired. The advisory line's bounds: uncapped compares
    # (1), the run list's timeout (1), a compare's timeout (1), a refused compare read as "does not contain" (1).
    # ⟳ 2026-11-06, MERGE of origin/master (#508, PR #522) into batch-ci (#534): the merge-base pins 102; #508 moved it
    # to 148 (+46) and batch-ci to 110 (+8), over disjoint entries, so the merged manifest holds 102 + 46 + 8 = 156.
    # ⟳ 2026-11-08, backlog #544: 156 -> 163, none retired. An answer bound to its flagged FILE: the deleted-file
    # exact-tree branch (1), a deleted file bound to nothing (1), a symlink target dropped (1), an absent file read
    # as identical (1), a record clearing ids it is not bound for (1), a finding retired by a round bound for
    # another id (1), the call site binding nothing (1). Four entries re-bound to the new text, same subjects.
    # ⟳ 2026-11-08, answer-binds-file r1 CLAUDE F1: 163 -> 164, none retired — `gather`'s `via` key renamed, killed
    # by the real-git case that edits a gate symlink's TARGET after the round.
    # ⟳ 2026-11-08, backlog #538: 156 -> 162, none retired. The held side is HEAD's, materialised: the working-tree
    # harness read again (1), the isolation dropped at the call (1), its sys.path half (1) and its hidden-module half
    # (1), a failing `git archive` read as an archive (1), an archive that does not unpack passed over (1).
    # ⟳ 2026-11-08, backlog #538 r1: 162 -> 176, none retired; the two archive entries are RETARGETED to the raw-blob
    # read that replaced `git archive` (a failing `git ls-tree`, an entry that does not parse). New: the displays
    # parsed by the working-tree harness (C-F1) (1), materialised on every call (1), an empty listing (1), a
    # symlink/submodule (1), a path leaving scripts/ (1), a file written over (1), a failing `git cat-file` (1), an
    # answer that is not the blob (1), bytes not hashed against the id (X-F1) (1), more than asked (1), every
    # fileless module trusted (X-F2) (1), and the restore's three halves (C-F2) (3).
    # ⟳ 2026-11-08, MERGE of origin/master (backlog #544, PR #543) into held-pins-head (backlog #538): the merge-base
    # pins 156; #544 moved it to 164 (+8, none retired) and #538 to 176 (+20, none retired), over disjoint entries,
    # so the merged manifest holds 156 + 8 + 20 = 184 (per-entry 3-way merge: 0 missing, 0 extra, 0 duplicate names).
    # ⟳ 2026-11-08, backlog #538 r2 (a REDESIGN: HEAD's harness is read in a CHILD process): 184 -> 181 = 184 - 8 + 5.
    # RETIRED (8), their code deleted with `_isolated_import`, `_lib_roots`, the lazy `_head_harness` getter and the
    # suite's compile memo — the parent now imports nothing to read the pins, so there is no isolation to weaken:
    # the import WITHOUT isolation, its sys.path filter, its hidden-module filter (their subject, a working-tree module
    # reaching HEAD's harness, is the new `-I` entry); "every FILELESS module trusted" (`own()` is gone); the
    # restore's three halves (nothing to restore: the X-F3 case asserts sys.path and sys.modules UNCHANGED across a
    # pin_pair, killed by the re-bound C-F1 entry); "materialised on EVERY call" (one child per pin_pair; the
    # count case stays). NEW (5): the child without `-I`, committed bytecode skipped not refused, the exit code
    # unchecked, the JSON schema unchecked, no timeout. RE-BOUND (5), same subjects: the working-tree harness read
    # again, the displays parsed by the working-tree harness (C-F1), the held-versus-display comparison (#536,
    # re-indented), a refused display read as nothing (`_child_pins`), and pin_display's SystemExit (the driver's
    # BaseException catch; its case now names SystemExit).
    # ⟳ 2026-11-08, backlog #538 Phase 6 (`docs/reviews/architecture-review-2026-11-08-held-pins-child.md`): 181 -> 187
    # = 181 + 6, none retired, none re-bound. A stdlib-named HEAD `scripts/` name is refused (module, package, not
    # over-broad) (3), the group kill (1), the bounded post-kill wait (1), and the duplicate-key refusal (1). The NaN
    # refusal is deleted: the schema check already refuses every non-int, so its only observable was a message.
    # ⟳ 2026-11-21, backlog #680 part (2): 188 -> 197 = 188 + 9, none retired. The thrashing HOLD: dropped from
    # hold_reasons (1), not passed by main (1), an armed component unreported (1), an architecture review in range
    # ignored (1), an unimportable rule swallowed in thrash_gate (1) and in main (1), an unparseable round skipped (1),
    # an absent `findings:` key read as clean (1), and the first two rounds judged instead of the last two (1).
    # ⟳ r1 fold: 197 -> 203 = 197 + 6, none retired, none re-bound. An inline `findings:` value read as clean (1)
    # and `[] # comment` refused (1) (X1/C1); a coordinator-dir architecture review ignored (1) (C2); a lone
    # unreadable round HOLDing (1) and a readable round with no fix-induced finding not ruling thrashing out (1)
    # (C3); any parse_round exception read as an unreadable doc (1) (C4).
    # ⟳ r2 fold: 203 -> 207 = 203 + 4, none retired; one RE-BOUND (#680 (b)'s anchor, onto the new HEAD clause). A second `findings:` key read as readable (1)
    # and a field set twice in one finding read as readable (1) (X1); an architecture review not required to
    # exist at HEAD (1), and thrash_gate passing the range instead of the HEAD tree as what exists there (1) (X2).
    # ⟳ r3 fold: 207 -> 214 = 207 + 8 - 1. Clean is the POSITIVE form `[]` with nothing under it (1); every `- `
    # line under a bare key must be a parsed item (1), and a bare key with none is unreadable (1) (C1); a near-miss
    # field name (1) and a `<<` merge key (1) are unreadable (C3); a ` #` comment in component/fix_induced (1) (C4);
    # an R/C entry (1) and an empty blob (1) clear nothing (C5). ONE RETIRED WITH ITS SUBJECT: r2 X2's
    # `frozenset(tree)` argument is gone — `counted` replaced it, and a deletion is excluded structurally (no
    # `new` path). THREE RE-BOUND: #680 (b) and r2 X2's first onto `f in counted`, r1 X1's onto `if not clean and
    # inline != ""`.
    # ⟳ dashboard-retire S2 Task 9: 214 -> 212. MISDIRECTED and INERT-OTHER needed a second gate's escape
    # and retired with `NO-ENTRY:` (2 gone); INVISIBLE RE-BOUND onto the loop's new first `if`.
    # dashboard-retire S2 r1 fold F2: 212 -> 213 — the replay of C1 (`gen-dashboard.py --assert-no-open-asks`).
    # ⟳ dashboard-retire S3 Task 15: 213 -> 212 — C1 left with its generator, so its replay entry went too.
    # ⟳ 2026-12-10, backlog #924: 212 -> 214. An empty re-check is not one of the last two rounds (1); the skipped
    #   rounds cross the seam as exact ints (1). None retired.
    # ⟳ 2026-12-10, backlog #924 review round 1: 214 -> 215. A round this gate cannot read is never left out (1).
    "scripts/check-merge-ready.py": 215,
    "scripts/check-paid-caller-arrival.py": 6,
    "scripts/check-vocabulary-collisions.py": 5,
    # ⟳ 2026-09-29, backlog #191: the LLM recall matcher joins the manifest in the commit that
    # creates it, over a file whose CENTRAL mechanism — a model call — cannot be mutated at all.
    # That is why the mutations are dense everywhere else: the answer to an untestable core is to
    # shrink it and cover everything it touches, not to accept the gap. SIX of them mutate the
    # PROMPT TEXT rather than code, deliberately — the prompt is the measured artefact (20/20
    # must-fire, 0/60 false fires, 2026-09-29), so deleting one of its five load-bearing clauses
    # invalidates the measurement exactly as a code defect would.
    # ⛔ M1, round 1: this comment SAID "41 entries" twice, beside the number it sits next to — and
    # it was already 53 when the review read it. A count in prose has no owner and drifts from the
    # literal below it; the only count that cannot is the literal, which the suite pins. So the
    # figure is NOT restated here. The same rule is written at the top of EXPECTED_MUTATIONS and
    # this comment was the counter-example to it.
    # ⟳ 2026-09-30, review rounds 1 and 2 folded. ⛔ NO COUNT HERE — and the previous version of
    # THIS line, added to fix round-1 M1, said "53 → 74" three lines after declaring that the
    # figure is not restated. It was 80 by the time the reviewer read it. A rule stated and
    # broken in the same comment is worse than one never stated: the literal below is the count.
    # ⟳ 2026-09-30, backlog #201/#202: the guard that reconciles the matcher's exit codes with the
    # hook's `case` arms. Five entries, registered in the same commit that creates it — R4 refused
    # the file until they existed, which is the population half of the contract doing its job on a
    # guard added minutes earlier.
    # ⟳ 2026-09-30, round 3 M1: 5 -> 9. The arm reader's indentation, the soundness check over
    # unmodelled arm shapes, the structural-line string tracking, and the `case` block bound.
    # ⟳⟳ 2026-09-30, THE ARMING CONDITION FIRED AND THIS IS THE ONE SANCTIONED RATCHET FALL:
    # 16 -> 9. FOURTEEN entries were RETIRED WITH THEIR SUBJECT — the 114-line hand-rolled bash
    # lexer (`case_block`, `structural_lines`, `unmodelled_quoting`, `arm_soundness`, and the
    # lexical `handled_codes` / `unguarded_detail_arms`) is GONE, replaced by adjudicating the
    # hook with bash itself. Every entry named code that no longer exists, so they are retired
    # rather than orphaned. SEVEN were added against the observer. Reason at the retirement site
    # in that file; the self-test count falls 51 -> 40 in the same commit for the same reason.
    # ⚠ Round 3 B2, round 4 Codex H1 and round 4 B1/M1/M2 were all findings in that one component
    # across two consecutive rounds, every one caused by the previous round's fix — which is
    # `dev-process.md:108`'s condition, met for the first time in this fold.
    # ⟳ 2026-10-15: the reference-namespace guard arrives with a manifest rather than
    # manifest DEBT. `check-ratchet-contract` offered `MANIFEST_BASELINE = 1`, which would
    # have ACCEPTED the debt; six entries take it to 0 instead.
    # ⟳ 2026-10-15, backlog #49. Seven entries rather than manifest debt; the blank-line,
    # out-of-range, ambiguous-suffix, two scope clauses, the CANNOT-RUN code and the
    # injected reader each have a case that names them.
    "scripts/check-doc-citations.py": 38,  # 37 -> 38 (backlog #798: a raise's message keeps the got-delimiter unbroken; killed by the new case)
    # ⟳ 2026-10-29, backlog #394: 9 -> 14 — the marker-only exemption: applied, byte-identical, not for a
    # new row, not for an unmarked line, and only against the SAME file's removed lines.
    # ⟳ 2026-10-29, PR #442 r1: 14 -> 15 — an invalid marker is judged, never raised; 15 -> 16 — removed
    # lines are keyed on `--- a/`, so a deleted file's lines are never credited to another (M1).
    # ⟳ 2026-10-30, PR #442 r2: 16 -> 20 — the exemption reads the BASE FILE of the same path, never
    # removed diff text. Two retired with their subject (the removed-lines dict and its `--- a/` key);
    # six added: every path read, the head read as the base, an absent path holding its own lines, an
    # unconsumed budget, the head's unmarked copies not subtracted, and added lines read outside a hunk.
    # ⟳ 2026-10-30, PR #442 r3: 20 -> 22 — both sides now come from the one-path diff. Three anchors
    # rebound (every path's diff, the sides swapped, the hunk sign), none retired; two added: the head
    # read as raw worktree bytes under `eol=crlf` (F2), and `splitlines()` for `split("\n")` (F3).
    "scripts/check-reference-namespace.py": 52,  # 48 -> 52 (checker-lows r1 fold: the marks that close a URL, the query it must have begun, its scheme (CX-2), the URLs found once per text (CX-3); the four of #945 re-bound, same intent); 44 -> 48 (backlog #945: a URL's fragment after `=`, `?` or `&` -- the refusal, its three characters, the URL it asks for, where that URL ends); 43 -> 44 (explain wave 2 Task 5b: the status module taken from the page parser again, whose `_BS` is now backlog_vocab); 38 -> 43 (status-s2 r1 fold: the exemption not limited to docs/backlog.md, and the wrong file named (Codex Medium, Claude L2); the answered rebuild not tried, tried with no item part, and a refused rebuild ending the search (Claude L1); two re-bound to the gated call and `_rebuilds`, same intent); 30 -> 38 (backlog #471: the status-word-only exemption -- applied, a line equal to its base never matched, consumed, the migration's own forward transform, the four words only, a base word taken off, both markers, the budget for every path); 29 -> 30 (#943 r1 fold: the list is anchored at a key -- the four alternatives and the window give way to `list_head`/`keys`; a `/` after no key heads no list, the head recorded, its own start not, the qualifier before the head, four digits); 25 -> 29 (backlog #943: the slash-list alternative, the `/` it keeps for a path fragment, a list head after `/`, the qualifier read before the list); 24 -> 25 (explain wave 1 S6 review r1, backlog #762: the exemption is the seed page by exact path, never every .html); 23 -> 24 (explain wave 1 S6: an .html file is not prose)
    "scripts/check-retired-references.py": 15,  # dashboard-retire S3: K8, a token scan since r1 F1 (string/text/page-table/link readers, the prose skip, no comment skip since backlog #740, exemptions, route and token bounds, 3 CANNOT RUN)
    # ⟳ 6 -> 9 (backlog #331(a) / #357, PR #440 r1). ⟳ 9 -> 7 (PR #440 r2): #331(a)'s `if not records` moved to
    # `bounded_read.stop_transcript`, and the None-mapping entry is now masked by `judge`'s try, so both retire;
    # r2 X1 / #331(e)'s mutant — the reader's refusal answered QUIET — is the no-transcript entry's, which names
    # that case too.
    # ⟳ 7 -> 8 (PR #440 r3 C4): the CANNOT RUN message must carry the reader's reason.
    "scripts/check-transcript-references.py": 11,  # 10 -> 11 (backlog #945: the reader hides a URL's `=` from the shared rule); 9 -> 10 (#943 r1 fold: the reader takes the shared `keys`, not every candidate); 8 -> 9 (backlog #943: a slash-joined list's qualifier is read before its first key)
    "scripts/check-unlinked-keys.py": 31,  # 30 -> 31 (backlog #945: the reader hides a URL's fragments from the shared rule); backlog #944 28 -> 30: the ends past a tag are tried longest first (R4-L1), and the block's own reading is tried before them (R4-M1); #943 r1 fold 26 -> 28: the look-back window retires (back to one character), and the list rule arrives -- a key recorded as a list end, a non-list `/#` skipped, a tag before the head is a gap; backlog #943 -> 26: the rule sees a whole key before the #, the kind is read before the list; backlog #476 (r1 fold 15 -> 18: the block boundary, the href test, a key partly linked; five re-anchored; r2 -> 19, r3 -> 20: one tag each across a hand-kept block list; Phase 6 2026-12-11 -> 24: that list is replaced, its two mutations go, six arrive -- no glue across a tag before the #, a tag may end the digits, digits past a block end are read, text stays out of INLINE, tspan stays in, an unrendered element is no boundary): the report-only unlinked-key check (an unknown argument is CANNOT RUN, linked/quoted/invisible elements, the namespace rule's bare and linkable kinds, the line, the cross-node qualifier, the unclosed report, 2 CANNOT RUN, the report-only exit, the fragment glob)
    "scripts/check-rc-contract.py": 17,
    # ⟳ 2026-10-01 — THE HOOK'S OWN GUARD, pinned in the commit that creates it. R3 moved here
    # from `check-rc-contract` because its subject is the HOOK'S RENDERED TEXT, not the cross-file
    # contract: every Blocking in rounds 3-7 landed on R3 while R1/R2 produced none, and round 7
    # B2 showed why — the cross-file guard observes the hook by STAGING A MINIMAL TREE, and a
    # staged tree is a proxy for the repo. This guard runs the REAL hook IN THE REAL REPO through
    # the one ARGV seam (`surface-recall.sh:60`), so there is no fabricated world to be unfaithful.
    # Measured: an arm branching on `.claude/settings.json` renders a dangling `Detail:` for a
    # reader — this guard returns [5], the staged observer returned [].
    # ⚠ FOUR OF THE 11 ARE RELOCATED, NOT NEW — they came from `check-rc-contract`'s manifest with
    # the rule, retargeted onto the code that now owns it. Its 20 -> 14 and this 0 -> 11 are ONE
    # move, and the declared sum rises 1158 -> 1163 net of two retirements whose subject is gone.
    # ⟳ 2026-11-28, backlog #755: the sweep-growth ratchet (`check-sweep-growth.py`), pinned in the commit that
    # creates it — the brake on the sweep's own growth, and its own growth is the first row it records.
    # 19 -> 40 in the r1 fold: per-target asymmetric pricing, the merge base and each CANNOT RUN branch get a mutant.
    # 40 -> 44 in the r3 fold: the kept mutations' price rise and fixed-cost rise, each clamp and the count factor.
    # 44 -> 45, 2026-12-28, backlog #1098: a manifest nested too deep to read is named.
    "scripts/check-sweep-growth.py": 45,
    "scripts/check-surface-recall.py": 21,
    # ⟳⟳ 2026-09-30, round 3 H1: 91 -> 94. `unanswerable_if_armed` and its two boundaries —
    # `prepared_prompt` and `do_arm` — because #202 fixed the conjunction on `--fire` and left it
    # alive on `--arm`, which is B1's error a third time.
    "scripts/recall-llm.py": 97,  # 96 -> 97 (backlog #798: a raise's message keeps the got-delimiter unbroken; killed by the new case)
    # ⟳ 2026-10-28, owner decision D3 (backlog #363): every generated page rebuilt on merge — the
    # merge match, the threads path, the per-generator timeout, the advisory exit codes, a crashed
    # generator named, and silence on an unrelated command.
    # ⟳ same day, round-1 fold: 8 -> 12 — the regex entry retired with the regex; five for the
    # executed-command match (X3): quoted text, merge-base, NAME=value, separators, newlines.
    # ⟳ round-2 (Y5): 12 -> 17 — the NAME=value entry re-anchored on the rewrite; six new for the
    # static "may merge" match: compound-syntax words, quoted separators (non-POSIX), here-document
    # bodies and their end, quoted command words.
    # ⟳ round-3 fold (architecture review SPLIT): 17 -> 9 — the shell tokenizer is DELETED, and the ten
    # entries that pinned it (quote-aware split, separators, newlines, NAME=value, compound words, POSIX
    # mode, here-documents x2, quoted command words, the old regex) retire with their subject; two new pin
    # the substring trigger that replaced it, in both directions.
    # ⟳ round-4 (terminal) fold: 9 -> 10 — the registration reader keys on the Bash matcher (W1). The
    # REGISTRATION ITSELF is data in .claude/settings.json, which this harness cannot mutate; its falsifier
    # is the case reading the real file, which goes red if either event loses the runner.
    # ⟳ backlog #408: 10 -> 31 — every page is built from a FRESH origin/master tree: the fetch, the ref, the
    # three own-worktree guards (the one between `checkout --force` and the main checkout's edits), the
    # read-back, the lock, the GIT_* scrub, the generator's script path and cwd, the hook/command exit
    # split on CANNOT RUN, and `--page`'s output, exit code, key check and provenance line.
    # ⟳ review round 1's fold: 31 -> 45. The reuse design is GONE (its `checkout --force` + `clean -fd` destroyed
    # work in four reproduced ways), so its three own-worktree guards and the in-place move were retargeted
    # onto what replaced them — the read-back's git-dir check (main's own, another repository's) and the add's
    # refusal of an existing path (no `--force`) — and 14 are new: the removal (entry, directory, the call), the
    # literal-path match that a swapped-in symlink cannot redirect, the temp root, the process group, its
    # ending, the inherited lock, the stop signal and the live registry, the lock-file hint, `--after-edit`,
    # and the suite's refusal of this repository (safe to mutate now: its cases hand `fresh` a decoy git).
    # ⟳ review round 2's fold: 45 -> 53. Round 1's linked-worktree design is GONE (a swapped `<common>/worktrees`
    # symlink and an edited `gitdir` text each made its cleanup delete somebody else's data), replaced by a
    # private `clone --shared`. Its nine worktree-specific entries are retargeted one for one onto the clone
    # (no origin URL, `--shared`, origin/master in the clone, the git-dir read-back, the descriptor deletion,
    # the private dir's rmdir and identity, deletion by path), and 8 are new: the SIGKILL escalation against a
    # child that ignores SIGTERM (r2 F6), `lstat` not `stat`, the clone -> main-checkout map, its hand-off and its
    # removal, a failed step inside the clone, a failed clone, and origin's URL.
    # ⟳ review round 3's fold: 53 -> 58, none retired (three anchors rebound onto the exact-path read-back and the
    # widened `_env`): the `lstat` before the in-clone verbs and the exact path compare (R3-F1), the inherited
    # REGEN_MAIN_CHECKOUT stripped (R3-F2), and `_git`'s stop-signal SIGTERM grace and bounded drain (R3-F3).
    # ⟳ PR #536's CI sweep: 58 -> 60, none retired — four kills went red with no `[FAIL]` name because the suite
    # RAISED between cases; the crash guard that now names such a red has two: its `[FAIL]` print, and its
    # catching a non-zero sys.exit.
    # ⟳ backlog #627: 60 -> 64 — the serve copy checked out at the built sha, the server's fetch really fetching
    # and refusing this repository inside the suite, and main() printing the serve-copy line.
    # ⟳ #627 review round 1: 64 -> 65 — the fetch's second guard: only a repo inside the suite's own temp dir.
    # ⟳ #627 review round 2 (Codex M2): 65 -> 72 — every WRITER refuses a destination outside the suite's temp dir:
    # the fetch target, the clone, a run's private dir, the tree lock, the serve copy, the shared check itself, and
    # Codex's own mutant (serve_copy_path answering an outside dir), killed by an identity case.
    # ⟳ hse slice C redesign r1 (Xm3/Cm3): 72 -> 73 — the crash guard printing a second, unattributable `[FAIL]` name.
    "scripts/regen-pages.py": 104,  # 2027-01-01 backlog #1147: 103 -> 104 - no page root made for the goals generator. 2027-01-01 backlog #1146: 99 -> 103 - the suite's folder with a space; the fake git's three files by name. 2026-12-31 explain-w4-t13 and small-defects-1127 joined: 97 and 98 from 96 -> 99. 2026-12-31 96 -> 97 (backlog #1115, explain wave 4 Task 13 round 1: +1, the line about links left out). 2026-12-31 backlog #1136: 97 -> 98 - the snapshot line of a failed page. 2026-12-31 backlog #1136: 96 -> 97 - the snapshot line in the report of all pages. 2026-12-30 backlog #1115 cut 5: 95 -> 96 — the private clone's record of its default branch. 2026-12-30 backlog #1115 cut 1 round 1 fold: 94 -> 95 - the goal tree page sent elsewhere by --out. 2026-12-30 backlog #1115 cut 1: 93 -> 94 - the goal tree page written to the home folder. 2026-12-26 explain wave 3 Task 2 (cut J): 92 -> 93 — the features marker left in the home folder. 90 -> 92 (backlog #946: 2 added — the run's start read from the system clock again, a scratch file that cannot be made crashing the run — none retired, none re-anchored). Before: 86 -> 90 (explain-w2-t11 r3 fold: 4 added — launch always sets EXPLAINER_SERVE_ROOT (Claude L1); make_own_root never makes the project's missing docs/explainers, makes it for every generator, or makes a typo without asking served_root (Claude M1) — none retired, none re-anchored; each killed by its named case). Before: 84 -> 86 (explain-w2-t11 r1 fold: 2 added — launch hands the generator the served root as the caller wrote it, so a relative one resolves inside the fresh tree (Codex CX-M1 = Claude L1); mark_pages' suite refusal forgets the served root this process found (the backlog page's marker now goes there) — none retired, none re-anchored; each killed by its named case on a git-archive copy); 82 -> 84 (explain-w2-t10 r2 fold, the class search for Codex CX2-M1: 2 added — /backlog-table and /goals each stop watching docs/backlog-page.json in PAGE_SOURCES — none retired; 4 re-anchored onto the two lines that gained the data file (a page with a missing source, a page with no source, goals watching the roadmap, goals dropping goal-threads.md), same intent); 81 -> 82 (fix-493 post-review fold: 1 added — mark_pages drops the since_ns it is given (check-fixture-variation: `since_ns` was never varied) — none retired, none re-anchored); 80 -> 81 (fix-493 r2 fold: 1 added — mark_pages's suite refusal compares paths lexically, so a symlink to the real directory is not refused — none retired; 1 re-anchored: the Claude L4 refusal-dropped row onto the resolved guard line, same intent); 72 -> 80 (fix-493 r1 fold: 8 added — the server loaded before the due pages are decided (Claude M1); markers written after the lock is let go (Codex H1); a CANNOT RUN marker dated now, not back-dated (Codex H1); a marker in the served ROOT (Codex M1); the suite refusal of the real directory dropped (Claude L4); a crash after naming marks nothing (Claude L1); an edit hook CANNOT RUN exits 2 (Claude L2); a generator 75 under --after-edit passes through (Claude L2) — none retired; 7 re-anchored onto the restructured main/mark_pages, same intent); 70 -> 72 (backlog #493: 4 added — a page not rebuilt gets no marker; a rebuilt page keeps its old marker; main never marks; a CANNOT RUN marks no page. 2 folded away: the hook stopped being the quiet exception, so "a hook that cannot run exits non-zero" and "CANNOT RUN makes the HOOK exit non-zero" now share their anchors with the #408 rows `loud` and `return 2 if loud else 0`, which each expect the --hook case too; "a failed generator makes the HOOK exit non-zero" INVERTED (the hook exits 0 again); 2 re-anchored onto the changed lines, same intent; 1 re-pointed to its renamed case); 69 -> 70 (comp-suite S1 r1 fold: 1 added — PAGE_SOURCES["goals"] drops docs/goal-threads.md; 2 re-anchored onto the two-source line); 68 -> 69 (comp-suite plan Task 3: PAGE_SOURCES["goals"] reads docs/features.md); 67 -> 68 (explain wave 1 S6 plan Task 9, backlog #762: the repo-reading cases split into a fixture half that always runs and a real half that is NOT RUN outside this tree); 63 -> 67 (plan Task 4 review r1, backlog #762: the real tables' coverage moved here from the server suite — a live page dropped from PAGE_SOURCES; a source that does not exist; an empty source list with no STALE_EXEMPT reason; REGEN_TIMEOUTS loses the goal tree's 60 s bound); 61 -> 63 (plan Task 3, backlog #762: the runner marker not a module-level True; regenerable() loads the server for its table); 60 -> 61 (plan Task 2 review r2, backlog #762: a stop signal during the server load is swallowed as "did not load"); 57 -> 60 (plan Task 2 review r1, backlog #762: the suite never arms the moved writers' guard; a failed server load escapes as a traceback; the server loaded before the arguments are parsed); 74 -> 57 (plan Task 2, backlog #762: 17 mutations move to explainer-serve.json with the serve copy's code, none retired); 73 -> 74 (dashboard-retire S1 Task 5: an ask edit rebuilds nothing)
    # ⟳ 2026-10-02, ADR-0014's rule D2: this guard is created and registered in the SAME commit —
    # R4 refuses the file until a manifest exists, which is the contract doing its job on a guard
    # written minutes earlier. ⭐ TWO of the eighteen are the ADR's own argument rather than
    # coverage: one severs the unpinned-guard verdict and one severs `main`'s consumption of the
    # finished list, and NEITHER is reachable by a unit case — they go red only through the case
    # that drives `main()` over a constructed tree. That is the residue #213's per-call-site
    # detector cannot see, measured on the guard that enforces the rule.
    # ⟳ 2026-10-05, ROUND 10's FOLD: 163 -> 183. Nineteen entries, and NINE RETARGETS that are not
    # additions — the Blocking replaced a leaf-level PROXY with a rule that reads what an
    # expression HANDS BACK, which moved or dissolved nine anchors. ⭐ FIVE of the nineteen were
    # SURVIVORS on a first run and are here only because the run said so: the case each one
    # needed did not exist, and two of those six exposed a case of the fold's own that could not
    # fail — a branched binding answered by `_is_restore_value` before the rule under test, and a
    # callee-scope substitution no input distinguished. Every `expect` below was derived by
    # RUNNING its mutation against a green control, never written from the finding.
    # ⟳ 2026-10-30, backlog #401: 183 -> 189. Six entries for the node-identity memo that took
    # the suite from ~68s to ~8s — a key coarser than identity, an entry that stops holding its
    # nodes, a key that drops the name, and each of the three freezes — plus ONE RETARGET: the r9
    # nested-class anchor moved, unchanged, into `_class_methods`.
    # ⟳ 2026-10-30, PR #449 round 1's fold: 189 -> 194. Five entries, no retargets — the memo
    # that never reuses, the case-folded key, the cap that never evicts, eviction by insertion
    # rather than use, and the entry that drops its arguments (asserted on the node, not the
    # allocator).
    # ⟳ 2026-10-30, PR #449 round 2's fold: 194 -> 196, declared sum 2549 -> 2551 (read with
    # `ast`). Two entries, no retargets — the cap that evicts the SECOND entry, and `>=` for `>`.
    # ⟳ 2026-10-31, PR #443 shard 8: 196 -> 197, declared sum 2807 -> 2808 (read with `ast`). One
    # entry, no retargets — the live reconcile's wall-clock deadline never armed.
    # ⟳ 2026-10-31, PR #443 round 7's fold: 197 -> 201, declared sum 2808 -> 2812 (read with `ast`).
    # Four entries, no retargets — the call site's deadline (passed huge; reverted to an undeadlined
    # assess), the alarm escaping the disarm, and the handler never restored.
    # ⟳ 2026-11-07, backlog #231 (suite cost): 201 -> 208. Seven entries, no retargets — each of the
    # five newly memoised tree helpers loses its memo, `classify` loses its memo, and the named
    # real-guard cases classify under a path the live reconcile does not use.
    "scripts/check-main-drivable.py": 208,
    # ⟳ 2026-10-19: check-memory-index-budget joins at 7, declared sum 1545 -> 1552; then
    # 7 -> 12 -> 14 -> 16 and 1552 -> 1561 folding r1 CODEX #2a/#2b/#2c/#6/#7, then r1 CLAUDE
    # H3/L3, then r1 CLAUDE N1's two, then r2 CODEX's six, then r2 CLAUDE's six over the
    # ⟳ 2026-10-20: check-review-decision and the new check-decision-scheme join. ⚠ No
    # delta is quoted here either — see the note at EXPECTED_MUTATIONS for why a recited
    # tally drifts. ⟳ backlog #359: the total is no longer stated at all — `declared_total()`.
    # readable subjects where the counts TIE, chosen by the alphabet, and had no caller outside
    # its own self-test.
    # facts/render REDESIGN (22 -> 28, 1567 -> 1573) —
    # seven mutations the two halves found SURVIVING that I had not written,
    # SURVIVING that I had not written, three of which let the guard measure the WRONG FILE. It guards the
    # one quantity that decides whether an index row ARRIVES, and the index had been over the
    # harness's injection limit — truncated in silence — with every other memory signal green.
    # ⚠ Its 4th entry (bytes -> characters) is the reason the suite has 18 cases and not 16: run
    # against the delivered script it reddened NOTHING, because the live index is under budget on
    # either count. The docstring argued bytes-vs-chars was load-bearing and no case witnessed it.
    "scripts/check-memory-index-budget.py": 28,
    "scripts/check-memory-link.py": 9,  # 8 -> 9 (backlog #798: a raise's message keeps the got-delimiter unbroken; killed by the new case)
    # 2026-11-19 (memory hygiene option B, part 1): the memory-shape guard joins with 36 — one or more
    # per rule, per history marker, per CANNOT RUN arm, and the two-hop reachability bound in both
    # directions (hop 2 dropped; reachability made transitive).
    # ⟳ 2026-11-20, PR #605 review r1 fold: 36 -> 65. Six anchors rebound to the rewritten markers,
    # decoration and link reader; 29 added for the YAML-scalar arms, HTML-comment stripping, link
    # normalisation, ⚠ / `(` / list-marker decoration and the History / Was marker changes.
    # ⟳ 2026-11-20, PR #605 review r2 fold: 65 -> 79. Eight anchors rebound to the rewritten scalar
    # and comment readers; 14 added for YAML escapes, trailing comments and code-span delimiters.
    # ⟳ 2026-11-20, PR #605 Phase 6 fold (the link reader brackets instead of parsing): 79 -> 91.
    # FIVE retired WITH THEIR SUBJECT, the code-span / fence / keep-code arms of the deleted
    # `_COMMENT_RE`; nine rebound to the rewritten reader (wiki scan, MISSING, UNLISTED, hop 2,
    # transitive, the two comment-region entries, title, alias); 17 added, one per region, per
    # region edge, per bound and per CANNOT-READ arm.
    # ⟳ 2026-11-20, PR #605 review r4 fold (Codex BLOCKER, a link in a raw tag's attribute was sure):
    # 91 -> 102. One rebound (the fence-region entry, `uncertain_regions` rewritten); 11 added for the
    # tag-interior region: the region, both quotes, a quote in a name and in an unquoted value, the
    # line end (both arms), `</`, every-tag-to-the-end, first-tag-only, and `=` after a space.
    "scripts/check-memory-shape.py": 102,
    # backlog #410 (2026-10-30): the stalled-work detector joins with 31 entries — 22, plus 9 for the
    # untrusted-gh-text fold (cross-repo PRs dropped, every printed gh string held to a shape).
    # ⟳ r1 fold: 31 → 58. NINE retired WITH THEIR SUBJECT — the no-upstream exclusion, the age window,
    # the checkout-mtime filters (two), the main-checkout skip, `updatedAt` (two) and SAFE_REF_RE (two,
    # now `shape`) are gone, F5/F6/F7 removed them. 36 entered against the r1 code, which re-covers
    # each retired subject's replacement and has at least one per finding F1-F10.
    # ⟳ cap-and-cache: 58 → 79. 21 for the hook block's 8-line cap and its summary, the uncapped
    # CLI, and the 10-minute cache (hit, expiry, malformed, atomic write, age, key, main checkout).
    # ⟳ r2 REDESIGN: 79 → 105. THREE retired WITH THEIR SUBJECT — gh's own budget (one deadline now)
    # and the squash heuristic (two: its match and its empty-diff guard), all gone. 29 entered: the
    # cache's schema (one per refusal), shaping at render, ages recomputed from now, the candidate
    # window, whitespace-exact MERGED, and the one deadline (expired, killed, shared by every call).
    # ⟳ r3: 105 → 112. ONE retired as EQUIVALENT, not with its subject: `--verbatim` → `--stable` now
    # survives (measured, 233/233 green) because `git merge-tree` refuses the whitespace case on its own.
    # 8 entered: the merge-tree requirement and its conflict rule, the orphan merge base, the cache's
    # tip-moved check and its packed-refs read, the hook's catch-all, the bounded drain, a list `kind`.
    # ⟳ SPLIT (r3 decision): 112 → 80. The cache left this file whole (it is preserved on the branch
    # `stalled-work-cache` and filed as its own backlog row), and 32 entries were RETIRED WITH THEIR
    # SUBJECT: the cache's read, expiry, key, atomic write and schema (21), the age line, `_clip`, the
    # candidate window, ages-from-measurement, the tip-moved check, its packed-refs read and the list
    # `kind` (11). Nothing was retargeted; every one that remains is run against the suite below.
    # ⟳ r4 (F1): 80 → 84. `own_prs` REFUSES a malformed gh node instead of dropping it: six entries
    # pin the validation (2 retired: the old drop-based filter's two anchors no longer exist).
    # ⟳ backlog #545 (2026-11-07): 84 -> 103. 19 for DIRTY-NO-CI — a PR conflicting with master whose
    # head has no check run: the query's two fields, the `mergeable` refusal, CONFLICTING vs UNKNOWN,
    # `head_has_run` (inverted, head-oid check), the fact and item plumbing (4), the item's three
    # conditions, the draft precedence, its age and wording, and its stalled state and hook tier.
    # Nothing retired; three existing anchors re-bound to the same edit (a trailing `,` and one
    # extended past a line `head_has_run` now shares).
    # ⟳ resumed build (2026-11-08): 103 -> 106. The DIRTY line carries its age (2: the age, and an
    # unknown date said as unknown), and a fresh DRAFT that conflicts is reported (1, PR #537).
    # ⟳ backlog #545 r1 fold (2026-11-08): 106 -> 122. 16 new: a run is a `pull_request` workflow suite (push
    # event, any suite, truncation, a missing key: 4), DIRTY-NO-CI's own first hook tier (1), UNKNOWN-MERGE (own_prs,
    # the item, its head-run test, its stalled state, pr_fact, items_from: 6), the mergeable enum (1), the master
    # base (test, refusal, query: 3), the future-date floor (1). Nothing retired; 14 existing anchors re-bound to
    # the same edit on the reshaped lines.
    # ⟳ backlog #545 r2 fold (2026-11-08): 122 -> 133. 11 new: an unseen run is DIRTY-UNSEEN, never the no-CI
    # diagnosis (the item, its stalled state, its hook tier: 3), a malformed suite page is unmeasured (2), the
    # UNKNOWN-MERGE grace (gone, given to an undated head, its last second, its width: 4), the base-ref refusal (2).
    # Nothing retired; 12 existing anchors re-bound to the same edit on the reshaped lines.
    # ⟳ backlog #545 Phase 6 fold (2026-11-08, `docs/reviews/architecture-review-2026-11-08-dirty-pr-states.md`):
    # 133 -> 133. 10 RETIRED with the code they named, which the fold deletes: DIRTY-UNSEEN's branch, stalled state
    # and tier (3), UNKNOWN-MERGE's branch, head-run test and stalled state (3), the MERGE_GRACE_S grace (4). 10 new:
    # the one UNMEASURED line (both OK points, the UNKNOWN arm, never hiding a stale or undated draft, never a stalled
    # state, never a hook tier: 7), and r3 Claude R3-F1's well-formed suite node (3). Re-bound to the reshaped lines:
    # 5 (head_has_run inverted, the head-run test, the NOT MEASURED wording, DIRTY-NO-CI's stalled state and tier);
    # 3 expects renamed with their cases, one of them (the missing checkSuites key) stale since r2.
    # ⟳ 2026-11-19, backlog #647 (agenda-stale-wording): 133 -> 141, none retired. Eight new, the STALE AGENDA line: the
    # subject read off goal-tree's own line, a malformed agenda not clear, a stalled state, its tier, `#` kept, a missing
    # log a NOTE, the NEWEST snapshot read, and collect's wiring.
    # ⟳ 2026-11-20, #647 r1 fold: 141 -> 151, none retired. Ten new: the hook prints an agenda NOT CHECKED note alone
    # (and no other note alone), the last line passes goal-tree's `is_snapshot`, no bytecode written and the setting
    # put back, the MAIN checkout's log read, the loader, goal-tree and checkout given are the ones used, and the
    # "every step is done" line is not a late merge.
    # ⟳ 2026-12-02, PR #678 (backlog #614): 151 -> 152, none retired. One new: HALF_RE rewritten equivalently ([0-9]
    # for \d) is killed by the twin case that binds it to codex-review.py's literal HALF_NAME_RE.
    # ⟳ 2026-12-02, backlog #793: 152 -> 152 — the twin mutation is retired with the twin (HALF_RE is loaded from
    # check-review-rounds.py); one new: a private copy widened to .txt in its place is killed by the ⭐ #614 identity case.
    "scripts/ci-capacity.py": 536,  # backlog #1031 r1 fold: 535 -> 536 (of two runs of one second, a success with the lower id speaks for the head). backlog #1139 r1 fold: 527 -> 535 (four on the value of an assignment before the override, three on the last value given to it, one on the words of a refusal; two re-bound). backlog #1139 and backlog #1141: 520 -> 527 (six on the override of a command that cannot be read, one on the hook's last net). backlog #948 CI fold: 519 -> 520 (a home clone that cannot be read let through; the entry on the hook's CannotRun re-bound to its own handler). backlog #1138 r1 fold: 517 -> 519 (whose override counts after the starts are read, and the advice of a refusal); backlog #948 r3 fold: 509 -> 517 (seven on the hook's own time limit, one on `--repo=`); backlog #948 r1 fold: 506 -> 509 (two bounds on known variables, one on `-R`). backlog #948: 494 -> 506 (twelve rules for a read-only command that passes; nine re-bound, and `-X GET`, which is let through now, became `--input`). backlog #1099: 492 -> 494 (the group kill taken out; the child left in the caller's group). backlog #1082 r1 fold: 490 -> 492 (at least one second for every call; a call refused only after its child started). backlog #1071 r2 redesign: 493 -> 490 (the ceiling is handed in: the reader of the plan job's text and its three mutations are gone). backlog #1071 r1 fold: 492 -> 493 (a plan job that does not size its list from the ceiling). backlog #1071: 490 -> 492 (the ceiling written once, and the matrix that reads the plan). backlog #1070 r1: +1 (a dispatch off master); backlog #823 r2 fold: 487 -> 489 (a part's own stop, and its fatal case, not relayed as one more red case); backlog #823 r1 fold: 484 -> 487 (a raise in a part told to the whole run; cases a part did not run counted, and not called [DRIFT]); backlog #823: 480 -> 484 (-2, the cleanup of part groups, now suite_parts.py's; +6, this suite's own use of it); merge of master: 478 + 2 (backlog #1021, a split verify counts its halves) = 480. backlog #1028 open-body r3 fold: 474 -> 478 (+4: a `:` after the `^` or `,` operator read (CL-1); a body two substitutions deep not asked, the override honoured when any held body carries it, the override read from the first held body only (CL-3); 3 re-anchored: the substring offset, the hiding characters after an operator, a positional parameter with an operator); backlog #1028 open-body r1 fold, the names newer bash evaluates: 470 -> 474 (+4: MAILCHECK, RANDOM, SRANDOM, SECONDS each off the list; the HISTCMD entry re-anchored); backlog #1028 open-body r1 fold, the plain assignment: 466 -> 470 (+4: the name not asked, only the first word asked, any upper-case name refused, HISTCMD off the list; the 2 loop-name entries re-anchored to `_name_safe`); backlog #1028 open-body r1 fold: 454 -> 466 (+12, none retired: seven for the one body test, now in `classify`: asked beside a resolved start, of every body, at every depth, first in order, with its own override, no other's, behind three backslashes; two for a quote after a `${...}` operator; a positional parameter; two for a loop name; 3 re-anchored: the body that runs a program, `${!X}`, a special parameter); backlog #1028 open-body redesign: 451 -> 454 = -4 retired with the clauses they severed (the #845 and #1022 heredoc-body clauses, the two r2 backslash-parity ones: one rule in _rule_holds now answers for a body) + 7 (an interpreter's unquoted body not recorded; and the closed list of `${...}` texts, one per clause: the name prefix, the subscript, the operator, a `[` and the other hiding characters after it, a special parameter), 2 re-aimed (a body that runs a program, at that rule; the `${...}` test, reverted to the old deny-list), 4 anchors re-bound; backlog #1028 r2 fold: 449 -> 451 (+2: an escaped substitution in an unquoted heredoc body counted, and any backslash before one taken for an escape; the unsafe `>&` target entry re-bound to its own case, CX-1; each killed by hand on a copy by its named case); backlog #1028 r1 fold: 435 -> 449 (+14, one for a heredoc body whose `$(sh)` runs the data, and one per spelling bash 3.2 reads otherwise: two for the target of `>&` expanded a second time, a quoted `&1`, a quoted and a non-ASCII descriptor number, one of ten or more digits, a heredoc with no command before it, a `${...}` hiding a command, `$[...]`, a backslash-newline after `$`, inside a redirection, inside a separator and in an unquoted heredoc; none retired); backlog #1025: 432 -> 435 (+3: the brace span ending at the first unquoted }, a comma outside the span counted, a brace range not counted; the two #1022 brace mutations re-bound to the span rule); backlog #1028: 431 -> 432 (+1: a quoted ~ in a write target read as the home directory; the safe-word-without-a-literal mutation re-bound to the line that now also passes the tilde flag); backlog #1022 r3 security: 430 -> 431 (+1: a brace fd-variable redirection word taken as an argument, killed by the first fd-variable case); backlog #1022 r3 fold (C3-1): 429 -> 430 (+1: any unquoted brace unsafe again, killed by the {owner}/{repo} placeholder read; the _SAFE-admits-a-brace mutation re-bound to the new brace test, which now judges braces apart from _SAFE); backlog #1022 r2 fold: 428 -> 429 (+1: an existing executable scratch target, R2-1); backlog #1022 r1 security pass (SEC-1/SEC-2): 426 -> 428 (the two retired for cost restored at the lead's ruling — a gh read operand, a safe word without a literal (it guards the root fix); +2: a cd that may fail drops the directory it left, a checkout/package/plugin under a scratch root; the suffix mutation re-bound to SEC-2); backlog #1022 r1 fold: 424 -> 426 (-2 retired with the deny-list: a runnable write target, a relative target under its directory; +4, one per allow-list clause: symlinks resolved, the document suffix, every other segment inert, no loop; the cd-operand mutation re-bound to a case the allow-list still needs); backlog #1022 pass 5: 420 -> 424 (+4: safe implies literal, gh -R value, git/gh read operand); trimmed for sweep cost to ~700 s: 414 -> 420 = +6 new, one per distinct clause (the open heredoc body in the git-data proof; the closed git option list; a runnable write target; a relative target under its directory; the _SAFE set; a cd operand must be safe), the rest re-bound; second draft 424 (+10); first draft: backlog #1022 (a start word held as data refused): 414 -> 439 = +25 (the quoted body marked open, the open-body data test; _git_data: add, -C, the editor refusal, the short-cluster and --edit patterns, the named message; the write target: refused at all, a dotfile, a script suffix, a runnable directory, what Claude Code runs under .claude, every .claude path, a non-literal target, both lexer target records; the writes-reach-nothing walk: a program after the write, a wrapper skipped; _rule_holds: writes_ok, the inert writer, the git-data return; _proven git data; classify writes_ok; the unread-body net), 8 anchors re-bound to the new text (the heredoc split, proof (a), proof (d), the whole-command rule, the depth split, the file-write condition, the parenthesis, the #845 expanding body); none retired; land-1208b merge: 389 + 25 (backlog #845's 380 -> 405) = 414; backlog #845 r1 fold: 403 -> 405 = -10 (the isolated rule retired: round 1 R1-CX-B1 showed a program run before a proof can plant what it runs) + 12 (an assignment ahead of a proof not seen, not reaching the unread-body net, inside a substitution, last in its list, after then/do; the git read: any subcommand, any option, the count pattern, the fetch operand, an expansion, never holding the rule, -- ending options; each killed by hand on a copy by its named case), 4 anchors re-bound (the rule line now reads ahead, the unread-body net, _rule_holds's git read; each re-killed by hand), 2 rows re-aimed (the awk > write at a new r1 negative, the depth-split rule at row 42's eleventh command: their old cases now count for another reason); backlog #845 (read-only commands refused while a heavy run is in flight): +23 (the quoted heredoc delimiter and its three lexer marks, single quote, double quote, backslash; awk inert: system, pipe, > write, the -F/-v option list, awk in _inert; the data proof: an expanding heredoc body, any command word, the whole-command rule, _proven; the isolated rule: a piped-into, parenthesised, triggered or expanding segment, a builtin, batch-ci, a compound command, a substitution, the pipe memory, the rule never consulted; each killed by hand on a copy by its named case), 3 anchors re-bound (the interpreter heredoc test now reads `quoted or` first; each re-killed by hand); land-1208 r4 fold (master's count restored, the team lead's ruling): +1 (row 19 drops master's whole-file git_clean site count, killed by its failclean case); land-1208 r4 fold: +4 (R4-CL-L1: row 19 drops the owner world, killed by T11 row 19 and its owner4 case; charges the first layout not the worst, killed by the owner4 case; R4-CL-L2: charges the bound not the reading, and drops the observed faults, each killed by the clean2 case; each killed by hand on a copy outside the repo), the 4 Phase 6 row-19 entries re-bound into row19_launcher_term; land-1208 Phase 6: +0 = -4 (row 19's text scan deleted: routing_else, launcher_git_term and their two cases, R1-CX-L1 and R2-CL-L1) + 4 (row 19 observes an ordinary checkout, counts calls not their charge, charges the longest call only, drops the observed term; each killed by hand on a copy by T11 row 19), 3 expects re-aimed at row 19's new name; land-1208 r2 fold: +2 (R2-CL-L1: the first column-0 else restored as the routing else; nesting depth not counted; each killed by the T11 row 19 R2-CL-L1 case); land-1208 r1 fold: +2 (R1-CX-L1: a missing launcher marker falls back to the whole file; a `case` marker before the routing if is not refused; each killed by the T11 row 19 R1-CX-L1 case) (merged onto master's 380 -> 382); backlog #811 S1b Task 12 r2 fold: +4 (H1 the structural condition-set check: the cardinality check, the extra-disjunct refusal, the missing-arm refusal, the whole check skipped so only the grid decides; each killed by hand on a copy by its named T12 r2 H1 case), 1 anchor re-bound (the else-branch row, the structural call now follows it), 1 row re-aimed (the unmodeled-event row at the parse's own refusal, asked directly: the structural check would also refuse it); backlog #811 S1b Task 12 r1 fold: +9 (F1 the same-repository guard not read, read inverted, the declared fork difference dropped, a run outside the group given ci-heavy's key; F2 a bare 'ci-heavy' accepted, an unmodeled event accepted, the else-branch key unchecked, a job-level concurrency ignored; F5 the event condition never in the group; each killed by hand on a copy by its named T12 case), 1 anchor re-bound (t12-row1, the cancel test now a separate raise); backlog #811 S1b Task 12 (S1b-2): +6 (the group scan: the shared mode's cancel test, the per-pr mode's cancel test, exactly one concurrency line, a key given twice, the block ending at the next top-level line, the branch-prefix condition; each killed by hand by its named T12 row 1/2 case); backlog #811 S1b Task 11 Phase 6 build: -1 (the two R2-L3 "a run of another head" rows retired with _pr_heads; +1 a run of an older head is not recorded, killed by T11 row 25), t11-record-matched-by-command-text-and-cwd renamed for what it does (R3-L1), 1 anchor re-bound (the _pending_records call loses heads=); the wrapper's three mutants are in-self-test mutants of T11 row 31, not manifest rows (the manifest runs only scripts/*.py --self-test; backlog #856); backlog #811 S1b Task 11 r2 fold: +15 (R2-L3 a run of another head is not recorded, and is named; R2-M1 the skip-checks trailer, with and without its space; R2-L4 skip markers any case, an unreadable message records nothing, the fast path sees another call's stale record, a PostToolUseFailure event; R2-M2 an emptied pending file is deleted; R2-L2 the drop and peek lock failures say what is true, the reap line; R2-L1 the post hook's Home.of git timeout and lock deadline, and _locked honours a shorter deadline); 7 anchors re-bound (R2-H1). Task 11 r1 fold: +12 (R1-B1 a run of the pushed sha is never recorded for cancel; a dry run starts and replaces nothing; R1-H1/M1/M2/M3/L1-L4 the lockless fast path, the bounded stdin, the per-run cancel catch, the record kept until the cancel is known, the post deadline, the PostToolUse unknown outcome, the record shape, the missing cwd, the stale-record line, the skip-CI head; each killed by hand on a copy by its named T11 row 2/13-24 case); backlog #811 S1b Task 11 (push first, cancel after): +6 (the ls-remote comparison removed, inverted; the record names every heavy run in flight; a failed ls-remote cancels; a record matched without its tool_use_id; matched by branch and remote, as command text and cwd would; each killed by its named T11 row case); backlog #811 S1b Task 10 Step 0 round-2 fold: +3 (R2-H1 the sample window is both RUNS' status, not EARLY's in_progress job; R2-M1 a skipped job left out of a sample's jobs; R2-M2 a job status outside the six is CANNOT RUN; each killed by its named T10 r2 case); backlog #811 S1b Task 10 Step 0 round-1 fold: +5 (R1-L1 the sample-RUNNING branch; R1-H1 the final-status guard; R1-H2 a sample shape from job status, never startedAt; R1-H2 a skipped job left out of E_end and L_start; R1-M1 a view without a string status and a jobs list is CANNOT RUN; each killed by its named T10 r1 case); backlog #811 S1b Task 10 Step 0: +6 (the probe's verdict overlap_verdict: the RUNNING timestamp test < not <=, HELD is set equality not membership, NOJOB and QUEUED are two shapes, an empty set is not HELD, the attempt guard, EARLY by createdAt not by argument; each killed by hand by its named T10 row case); backlog #811 S1 Task 6 r1 fold: +5 (R1-CX-B1 a created-time tie goes to the larger run id; R1-CL-M1 only a run of the PR's current head counts; R1-CL-L2 the CannotRun text in the NOT RUN line; R1-CL-L3 a crash costs only its own pair; R1-CL-L4 one push to master's runs are one line; each killed by hand by its named T6 r1 case) and 5 T6 anchors rebound into _queue_pair; backlog #811 S1 Task 6: +7 (light runs in flight printed beside a decision; the queue rule: latest CI run by creation time, success only, merge-tree exit 1 WITH a tree is a conflict, anything else but a clean tree is a NOT RUN line, and the line never turns an admit into a refusal; each killed by hand by its named T6 case), and the r6 fold before it: backlog #811 S1 Task 5 r6 fold: +1 (R6-CX-B1: a linked worktree is home only when its record's commondir resolves to home's common directory; killed by hand by its named row 43 case), and the r5 "record need not name the path back" entry rebound to the gitdir line alone; backlog #811 S1 Task 5 r5 fold: +4 (R5-CL-B1: a listed worktree path is home only when its .git is home's common directory, or a gitdir: file into home's worktrees/ whose record names it back, and a prunable record is dropped; each killed by hand by its named row 43 case); backlog #811 S1 Task 5 r4 fold: +5 (R4-CX-B1: Home.holds stops only at a .git entry, and a git directory needs no HEAD, no objects/, no refs/; R4-CX-L1: an unreadable cwd judged outside home; each killed by hand by its named row, 41 or 42); backlog #811 S1 Task 5 r3 fold (Phase 6 of repo-trust): -6 = -13 (the destination reader is deleted: Home.reaches, _foreign_config, _gitdir_of, _push_remote, the redirect keys, the hook's unknown-destination every=True; 13 entries anchored only there) + 7 (a git and a gh start not positively home is silent / a doubt that reserves in home, a leading git option outside home is a doubt, Home.holds and Home.names lose home, deny-as-unknown re-added; each killed by hand), 7 stale anchors rebound (the leading-option doubt, the hook's nothing-counts line, foreign git and gh are unread, -R confirmed by Home.names, the outside cwd, GH_REPO only ADDS home), 6 re-aimed at the rewritten rows 22, 27, 33 and 37, 1 re-attributed to row 12 (the override cell at the top of the hook is overwritten whenever starts are listed); backlog #811 S1 Task 5 r2 fold: +21 (R2-CX-B3: a push or gh outside home compared with home's remote: its repository word, every remote, the URL normalisation, a .git file, commondir, a bare repository, the redirect keys, an unreadable config, an expansion; R2-CX-B2: GH_REPO prefix, inherited, -R first, the prefix words passed; R2-CX-B4: the override per start, its attachment, the hook's all(), the unknown path's every=True, the refusal line), 9 stale anchors rebound, 2 re-aimed at rows 27 and 35; backlog #811 S1 Task 5 r1 fold: +17 (20 new: the push reader's home check, _gh_place x3, Home.holds, Home.names, the hook's and --fail-hook's start placement, classify's and _reserve's start, the override's assignment-prefix and segment checks, the unread-JSON pattern, hardened() and each of its three -c, child_env and its two callers; minus the 3 retired cwd trust checks, now decided per start; 11 stale anchors rebound); backlog #811 S1 Task 5 Step 6 security fold: +3 (the hook and --fail-hook answer nothing for a cwd in another repository: the hook's check, --fail-hook's, the common-dir comparison); Step 6: +21 (the --hook path: each refusal, CANNOT RUN and override cell, the start reader seen through the hook, --fail-hook, the reservation exemptions; each killed by hand), and Task 3's reading-B and proof-(b) entries now also expect rows 32 and 31, seen through the hook; Task 4 r2 fold: +3 - 1 (R2-CX-B1: the decision under the lock re-classifies from fresh reads, never the pre-lock answer; the shortcut that asked the reservations is deleted with its mutation; R2-CX-M1: the cleanup ends every started part group, a group already gone tolerated); Task 4 r1 fold: +23 (every failure ends as CANNOT RUN: the lock open, deep JSON, a non-finite or huge at, a failed save, an ASCII-only --run-id, the command-mode and hook-path boundaries; --repair keeps a readable file and never reuses an archive name; a future at printed signed; the write under the lock; unread and pr-ready write nothing; the hook path reads pull requests under the lock, claims an uncounted branch update a pr-create holds and fetches nothing there; the lock deadline; the hook-path race), 1 re-anchored (os.rename to os.link); Task 4: +17 (the reservation under one lock: the flock and its LOCK_NB, GitHub read under the lock, live and provisional reservations counted, the TTL boundary, is_own_run's run-id/sha/branch/null-branch clauses with seen and the skew, seen from completed runs too, --bind, --repair keeping the bytes, a corrupt file, the override on REFUSE and on CANNOT RUN); Task 3 CI fold: +6 (bash 5 on Linux reads `$'\Uffffffff'` as empty: the empty reading, its bound, the surrogate range, the U+10FFFF boundary, the whole-text and truncated-run wiring); r4 fold: +2 (R4-CX-B1: only the record-ending newline is dropped from a URL git prints; several records name no repository); r3 fold: +15 (a cd only on an && chain from the line start, behind nothing but command/time/{, to a CDPATH-free path; the strict URL grammar: userinfo, host, port, scheme, path, a local path, the scp trailing slash); r2 fold: +15 (R2-CX-B1: origin's push destination must be the queried repository: the wiring, gh's repository read, the comparison, submodule recursion, the URL forms); r1 fold: 128 - 1 (the self-test workflow glob, not production: R1-CX-M1/R1-CL-L3) + 25 (the allow-listed update shape, its exact flag, the movers, the feeders, R1-CL-M1, H1, H2) + 5 (probes from the independent build: a cd chain broken by ; or ||, an interpreter body bash expands, the separator); before it: 6 (Task 1, pinned here late) + 13 (Task 2: reading GitHub, CANNOT RUN) + 9 (Task 1 round-1 fold: malformed table/shards, flow-map trigger) + 3 (round-2 fold: the pull_request value scan, its quote handling, an empty what); Phase 6 fold 31 -> 54: 3 retired with `_PR_KEY`/`_flow_value` (deleted), 26 new for the closed-line reader (its six rules, each grammar alternative, both scans' unread entries, the workflow glob); Task 2 folds +12: 9 (Task 2 round-1 fold: the shared deadline, the heavy count's source, the list/field/bool/createdAt checks, nested JSON, the recent answer, --state open) + 1 (Task 2 round-2 fold: a crash in --status is CANNOT RUN) + 2 (Task 2 round-3 fold: the CannotRun branch, the narrow catch); Task 3 +62 (66 -> 128): the command reader and decide's replaces exception (merge-tree/fetch counts, replaces, the lexer's separators/heredocs/substitutions, the wrappers, the git/gh readers, the trigger's readings/pre-step/NUL truncation/unescape levels, proofs (a) and (d), the whole-command rule)
    "scripts/check-stalled-work.py": 307,  # 2027-01-01 backlog #1152: 305 -> 307 - 2 added (the temp folder left in the report that is searched; a line for a branch with nothing unpushed). 2026-12-31 join of backlog #1104 (r1 fold: +2, the one deadline doubled and a return long after it; 1 re-bound) with backlog #1123: 303 -> 305. 2026-12-31 backlog #1123 round 1 fold: 295 -> 303 - 8 added (the merges the snapshot lists, those nobody listed, a step that names a pull request, a pipe at the log's path), 2 re-bound. 2026-12-31 backlog #1123: 290 -> 295 - 5 added (a plan recorded after the newest snapshot is the one judged: whether, which, an empty log, its merges). 2026-12-28 backlog #1103: 289 -> 290 - 1 added (only the first late merge named). 2026-12-28 backlog #1096 round 2 fold: 288 -> 289 - 1 added (a finished plan taken for a late merge). 2026-12-28 backlog #1096 round 1 fold: 287 -> 288 - 2 added (the age and the reason are shaped), 1 dropped (any STALE line taken for a late merge: no line is searched now); 3 re-bound to plan_stale. 2026-12-28 backlog #1096: 282 -> 287 (the plan's age, the clock it is judged at in the function and in the run, the merges not read, the item's words; 2 re-bound); 2026-12-24 backlog #1034 r1 fold: 280 -> 282 (the number of different totals is not the number of pages; Ctrl-C or an exit in the job reader is not a reason); 2026-12-24 backlog #1034: 278 -> 280 (the highest of many totals, and an unexpected exception from the job reader); 2026-12-23 backlog #1010 r3 fold: 274 -> 278 (a job listed twice counted twice, and only the first page's total compared: the two halves of the "every job was listed" rule; the command to look by hand shows each run's own status; the line counts different jobs; each killed by hand by its named case on a copy) # 2026-12-23 backlog #1010 r2 fold: 267 -> 274 (a job with no usable id, one that contradicts itself, one with no conclusion field; a skipped job and every waiting word still accepted; the command to look by hand reads every page and prints the conclusion; 1 re-bound to the moved line; each killed by hand by its named case on a copy) # 2026-12-23 backlog #1010 r1 fold: 253 -> 267 (an unknown run status word; a page with no started job is not the whole run, the other pages read and only when needed, up to JOBS_MAX; the small page asked for; three reads made together; the number that must stop; the recent answer waited for in part of the share; 7 re-bound to the moved lines; each killed by hand by its named case on a copy) # 2026-12-23 backlog #1010: 239 -> 253 (which run is doing work is read from its jobs, never its status word; an unreadable, ended or self-contradicting answer names no run; 5 re-bound to the moved lines; each killed by hand by its named case on a copy) # 2026-12-16 backlog #982 r1 fold: 236 -> 239 (a moved checkout still asked, a recorded path that is a directory again called gone, an unreadable archiver record raising; 1 re-bound, R3-CX-L1, to the line moved_notes joins; each killed by hand by its named case on a copy) # 2026-12-10 backlog #840 r3 fold: 233 -> 236 (the five joined before they are compared, their words compared only beside a recent answer, the doubts named in the joined order; 5 entries re-anchored); 2026-12-10 backlog #840 r2 fold: 232 -> 233 (3 entries of the replaced rule out, 4 in: the status word not compared, the id not compared, the five's read not asked, an empty recent answer compared; 2 entries name renamed cases); 2026-12-10 backlog #840 r1 fold: 223 -> 232 (a run the recent answer calls completed, or only it holds in a status the five ask for, is in doubt; never any recent-only run, never a light one; the advice withheld; the count keeps the five's copy and a run that moved between reads; the age is the (limit+1)-th oldest, not the newest; the wait on the killed child at most 1 s; 3 anchors re-bound, the union moved into capacity_facts); 2026-12-10 backlog #840, #841: 219 -> 223 (the 1 s drain of the pipes past the deadline; the recent answer not added to the heavy count, a run in both counted twice, a late one not caught; the F4 unbounded-drain entry re-anchored, and #842 renamed the case one entry names); backlog #881 r3 fold: 219 -> 219 (the r2 entry reworked in place: resolve_scratch drops the unverified-override branch and guesses, R3-CL-M1; killed by hand on a copy by its named r3 case alone); backlog #881 r2 fold: 218 -> 219 (resolve_scratch ignores CLAUDE_CODE_SCRATCHPAD_DIR, R2-CX-M1; killed by hand on a copy by its named r2 case alone); backlog #881 r1 fold: 216 -> 218 (resolve_scratch keyed on the legacy SESSION folder, R1-CL-M1; an unknown note code printed unshaped, R1-CL-L3; each killed by hand by its named case); backlog #881: 210 -> 216 (the short scratchpad id's zero-padding and lower-casing, pick_scratch's order, resolve_scratch reading the short layout, a null/"" worktree is a note (R4-CL-L1), an unknown note code is printed (R4-CL-L2); each killed by its named #881 case; 1 anchor re-bound: the T12 recent-unread note_lines entry, whose filter line #881 removed); land-1208 merge of fix-849-stalled-dirty: 197 + 13 = 210, the union (master's #811 S1b Task 12 entries, 170 -> 183, beside backlog #849's 170 -> 197; ours changed no base entry, theirs re-anchored 12 and retired 1); backlog #849 r3 fold: 194 -> 197 (four added, each killed by hand by its named R3 case: a malformed builder entry is a note, the hook keeps every NOTE when nothing is stalled, its summary names the scratchpad check, the builder reads are ONE note; one retired: "ANY note makes the hook print", now the code; 3 anchors rebound); backlog #849 r2 fold: 190 -> 194 (the ledger read is ONE note, the CANNOT RUN block caps its STRANDED lines, its frame names the builder lines, the absent-ledger note names --add; each killed by hand by its named R2 case; 2 hook_block anchors rebound); backlog #849 r1 fold: 181 -> 190 (ten new clauses, each killed by hand by its named R1 case: STRANDED in HOOK_FIRST, the realpath root, gone only on ENOENT, a file is not a worktree, .next walked, node_modules pruned, the absent-ledger note, the future-stamp note, the builder share, the builders kept across a CANNOT RUN; one retired: the git-directory entries, whose clause the owned walk removed; 5 anchors rebound); backlog #849: 170 -> 181 (the STRANDED line: the quiet edge, the dirty clause, the NOT READ note, the deadline, the relative path, the git-metadata and .git-file exclusions, the hook note, the collect wiring, the tier and the stalled state; each killed by its named #849 case); backlog #811 S1 Task 8 round-1 fold: 159 -> 170 (the hook prints a failed heavy-run count; four production-wiring defaults; the runs query's own deadline share; keep order running-first and the id tiebreak; cancel only the excess; the age clamp; OVER-CAPACITY first in its tier; each killed by hand by its named r1 case, and 4 anchors rebound: two #647 hook filters, the tier sort, the Budget deadline message); backlog #811 S1 Task 8: 153 -> 159 (the OVER-CAPACITY line: the > comparison, heavy-only count, the table limit, the NOT RUN note, the first hook tier, gh_in_flight's five queries; each killed by hand by its named T8 row case; 4 STALLED_STATES/HOOK_TIERS anchors rebound); 152 -> 153 (backlog #798: a raise's message keeps the got-delimiter unbroken; killed by the new case); and, on master: backlog #811 S1b Task 12 r1 fold: 180 -> 183 (F3 a later run of any event silences the line, a run matched to a PR by sha alone, a withheld branch name never matched; each killed by hand on a copy by its named T12 case), 3 anchors re-bound (rows 5 and 6 and the any-workflow row, now per PR); backlog #811 S1b Task 12 (S1b-2): 170 -> 180 (the cancelled-run OVER-CAPACITY line: the plan's three (the head test, the later-run test, the line emitted) plus the conclusion filter, the CI-workflow filter, the createdAt-then-id tiebreak, the age clamp, the recent-unread NOT RUN note and its note_lines prefix, and production's recent read; each killed by hand by its named T12 case)
    # backlog #399 (2026-10-30): the usage pacing hook's rules, its override and its two hook paths.
    # ⟳ PR #446 r1 fold: 27 -> 63. One retired with its subject (the REFUSE text no longer names the
    # override, so "drops the override hint" became its inverse) and 37 new: the timestamp bounds, the
    # regular-file read, the expiring main-checkout override, the two readers, and the SendMessage gate.
    # Then 63 -> 74: the absent-cache notice said once per session, and the stale message's path.
    # ⟳ PR #446 r2 fold: 74 -> 85. Two retired with their subject (the wake gate no longer reads the
    # recipient's name, so "a name CONTAINING main" and "a [ref] suffix" have nothing to mutate) and 13
    # new: the caller's agent_id (5), integers parsed as floats and the parser's RecursionError (3), the
    # read's deadline (3), and stripping every GIT_* variable (2).
    # ⟳ PR #446 r3 fold: 85 -> 94, none retired. The reader thread as a DAEMON, killed only by a case that
    # runs the checker as a child process (1), and the control messages allowed at REFUSE (8).
    # ⟳ PR #446 r4 fold: 94 -> 102, none retired. The stdin read's deadline at both call sites, as a daemon,
    # failing toward the gate (4), its byte bound through real stdin (2), the control type as a string (1), and
    # the missing-cache case's precondition (1).
    # ⟳ backlog #525 r1 fold: 148 -> 153, none retired. The next-stop choice for a tie, a past rise end and the 99% branch (3),
    # seconds on a non-aligned forecast and minutes on an aligned one (2).
    # ⟳ backlog #525 r2 fold: 153 -> 155, none retired. A fractional forecast rounded up (1), and the seconds test on the rounded value (1).
    # ⟳ backlog #501: 155 -> 164, none retired, 7 re-bound to the new signatures. The meter log's TAIL read: the seek
    # (1), the partial-line drop (1), the byte before the window (1), the out-of-window refusal (1), the cut flag itself
    # (1), an earlier window's row reaching midnight (1), main() passing the cut flag to evaluate (1), the tail's
    # non-blocking open (1) and its missing-file answer (1).
    # ⟳ PR #531 r1 fold: 164 -> 171, none retired. A cut part out of time order refused (1), equal times in order (1),
    # the order check advancing (1), a whole log never refused for order (1), an earlier window's row after midnight
    # proving the cut (1), read_meter's 3-tuple failure (1) and the tail's lenient decode (1).
    # ⟳ PR #531 r2 fold: 171 -> 178, none retired, 1 re-bound (the r1 F3 entry, to the new earlier-window line). The
    # order check scoped to the horizon (1), the horizon's boundary (1), the horizon's width (1), a resets_at that goes
    # back refused (1), that check advancing (1), an earlier window's row counted only before this window's first (1),
    # and this window's first row being marked (1).
    # ⟳ PR #531 r3 fold (the Phase 6 redesign, docs/reviews/architecture-review-2026-11-07-meter-log-tail-proof.md):
    # 178 -> 174. 13 retired with the code they mutated: the earlier-window row (2: marking it, and the r1 F3 clause),
    # the old order check (4: removed, equal times, advancing, a whole log refused), and the r2 horizon and resets_at
    # order (7). 1 re-bound (the witness removed, was "a cut read is never refused when it misses midnight"). 9 new:
    # the canary removed, the witness's strict < and its skew, `before[0]` and the window bound's slack, the running
    # maximum, `min_at` over every window, a whole log refused for a breach, and the witness applied to a whole log.
    # ⟳ 2026-11-07, backlog #231 (suite cost): 174 -> 175, none retired, none re-bound. `meter_row` loses its memo.
    # ⟳ 2026-11-10, the owner's elastic DAY BAND (11-09) replaces the 1.5× pace line: 175 -> 188. 3 retired-and-replaced
    # with the line's code (its 97 cap, its front-load factor, its last-day suppression -> the floor cap, DAY_FLOOR,
    # the last-day USE IT ALL branch); 3 re-bound (an unknown band silent, the band moving the stop, the five-hour
    # WARN anchor). 13 new: A/B swapped, a constant base, BAND_LOW, BAND_HIGH, the override ignored and read for any
    # window, both zone boundaries inclusive, the zone WARN dropped and NORMAL warning, TREND_BASE, TREND_PER_DAY, and
    # USE IT ALL said beside a refusal.
    # ⟳ 2026-11-10, pace-band r1 fold: 188 -> 196, none retired. 7 re-bound by the fold's own edits (the zone WARN set
    # gained BAND_UNKNOWN: 3 anchors; the unknown band's return value; the last-day test is now `on_last_day`: 3
    # anchors) and 2 expects renamed (the trend case's tighter edges). 8 new: U1 (UNKNOWN back to OK), C2 (the last
    # day exclusive again), L5 (no age bound; the bound two midnights back), L1 (today's key and the window's key in
    # UTC: Claude r1's surviving mutation and its twin), L2 (the trend line ±0.05: Claude r1's survivor and its twin).
    # ⟳ 2026-11-14, backlog #645 (the 5h block clock): 202 -> 213, none retired. 1 re-bound (the old five-hour 90%
    # WARN anchor `five[0] >= FIVE_HOUR_WARN_AT` is gone: now the block's `used >= FIVE_HOUR_WARN_AT`). 11 new: both
    # zone edges inclusive, both margins moved, the 90% rule dropped, STOP at > 100, the wake at the reset, elapsed from
    # the reset, no clamp at 0, no note at all, and a moving `ahead` figure in the note.
    # ⟳ #645 r2 fold: 219 -> 223, none retired. 4 new: the weekly and 5h keys re-merged, `alone` never set, the
    # weekly-only and 5h-only re-say branches dropped. 7 re-bound (`told_this_session` became `last_notice`: 4; the
    # WARN-for-5h branch now sets `alone`: 2; `parts["five"]` now also sets `alone`: 1).
    # ⟳ backlog #942: 223 -> 224, none retired. 1 new: the 5h AT MOST 2 hook case moved back to the band edge (75.1),
    # killed by the case that runs it at a 300 s lag. ⟳ r1 fold: 224 -> 225, none retired, 4 expects renamed (the two
    # held-open titles now say "+ 0.5 s over its closed-stdin start-up"). 1 new: `read_payload` waits 2.2 s, not 1 s,
    # killed ONLY by the timing conjunct (rc 0 and the decision stay right; r1 CL1-L1). It names the WAKE case
    # alone: under heavy load the prompt case's difference overlaps the fix's, so it is red idle but not always under load.
    # WHAT IS NOT MUTATED: the two load fixes AS FORMS (CPU time for the parse case; subtracting the start-up
    # baseline): their old forms pass on an idle machine, so no case on an idle machine tells old from new.
    "scripts/check-usage-pace.py": 227,  # ⟳ 226 -> 227 (2026-12-24, backlog #938 review r1: +1, the wait after the kill has no limit; 1 re-bound)
    # ⛔ 2026-09-02: `explainer-serve.py` and `gen-backlog-page.py` STILL HAVE NO MUTATION
    # COVERAGE, and this slice tried and failed to give them some. Manifests were written,
    # then removed, because `mutate_delivered` copies ONLY `scripts/` into its temp tree
    # while BOTH suites read repo files outside it — `gen-backlog-page --self-test` opens
    # `docs/backlog.md`, and explainer-serve's new source-coverage case stats `docs/`.
    # MEASURED: `FileNotFoundError: .../tmpw8okpx8z/docs/backlog.md`, 9 files mutated,
    # 0 mutations run.
    #
    # That is a REASON, not an excuse, and it is why neither file was ever in here. Making
    # them mutable means making their suites runnable outside a checkout — a separate piece
    # of work. Recorded rather than papered over: shipping a manifest whose suite cannot
    # execute would report coverage that does not exist, which is the exact failure this
    # harness was built to prevent.
    # ⟳ 2026-11-08 (backlog #428): the push gate's DETECTION, moved out of the shell hook so it can be
    # mutated. EIGHTEEN on arrival: the quote/backslash normalisation (3), the strict and fail-closed
    # layers (3), the word boundaries of `git` and `push` (5), the segment's stop at a separator and a
    # line end (2), the three `GITOPTS` branches (3), and the CLI contract the hook reads (2). Each was
    # hand-checked in a `stage_tree` copy: rc 1, and `parse_fail_names` names its expected case once.
    # ⟳ 2026-11-08, PR #542 round 1 fold: 18 -> 32. FOURTEEN new — the line continuation (C-F1, 1); the
    # non-push exemption (C-F2: stash, commit, never consulted, a later git word, a bare `git` word, 5); strict
    # mode's segment set (C-F2: bare chunks dropped, git chunks kept, 2); redirections (glued, fd digits,
    # separate target, 3); the deadline (X-F1: not armed, SIGALRM ignored, 2); `-c` skipping its value (1).
    # The 18 existing entries were REBOUND to the rewritten code, intent and name unchanged (the regex
    # `GITOPTS` became the token scan `_reach`). Each of the 32 hand-checked in a `stage_tree` copy: rc 1,
    # and `parse_fail_names` names every expected case exactly once.
    # ⟳ 2026-11-08, PR #542 round 2 fold: 32 -> 47. The tokenizer was REPLACED by a quote-aware lexer (`lex`),
    # so 16 entries were REBOUND to it, name and intent unchanged (the quote/backslash removal, the separator
    # and line end, the bare-flag and `-c` skips, the segment's leading word, the line continuation, the
    # exemption, the later-git-word rule — now the `$(` refusal —, the command-word rule, and the three
    # redirection rules). FIFTEEN new: the quote-aware separator (X-F1) and redirection (X-F2), the subcommand
    # position (X-F4), judging every invocation (X-F1), the comment at a word start and only there (2), the
    # unresolved constructs (backtick, subshell, unbalanced quote, ANSI-C, `eval`/`sh -c`, the both-words
    # condition: 6), the assignment and reserved-word skips (2), and the loose reading's quote deletion (1).
    # Each of the 47 hand-checked ONE AT A TIME in a `stage_tree` copy: rc 1, and `parse_fail_names` names
    # every expected case exactly once.
    # ⟳ 2026-11-08, PR #542 round 3 fold (Phase 6 design (b), level 1): 47 -> 79. ALL 47 RETIRED: every anchor was
    # in code the fold DELETES (`normalize` as a reader, the r2 `lex`, `_command_word`, `_subcommand`, `_runs_code`,
    # `_segment`, `_judge`, `segments`, the four modes and the loose layer), so none can bind. Lowering the
    # ratchet to 0 before re-raising it is deliberate and written here, per `CONTEXT.md` -> *Ratchet*. 79 NEW, one
    # per decision branch of `decide`: the trigger (3), rule 3 before the lexer (4), rule 1's switches (3), the
    # lexer's OUTSIDE classes (15), quotes and separators (2), redirections (3), parameters (4), the command word
    # (4), git's global options (5), unknown-valued words in git (4), subcommands (3), push's options (8),
    # destinations (10), code runners and text commands (7), the CLI and the deadline (4).
    # ARITHMETIC: 47 - 47 + 79 = 79. Each of the 79 hand-checked ONE AT A TIME in a `stage_tree` copy: rc 1, and
    # `parse_fail_names` names every expected case exactly once.
    # ⟳ 2026-11-08, PR #542 round 4 fold (Codex X-F1..X-F3): 79 -> 99. TWENTY new, none retired: `&>` never takes a
    # descriptor (X-F1, 1); the branch-change composition rule, its movers (BRANCH_MOVERS, `stash branch`,
    # `branch -m`, `gh … checkout`, an unreadable git option), its rule-1 switches, and the UNKNOWN current branch
    # after `cd`, `-C` and `GIT_DIR=` for `HEAD`/`@` and for no refspec (X-F2, 12); push-option values, separate and
    # `=`, naming the default branch, beginning with `-`, mentioning force, and both escapes (X-F3, 7).
    # ARITHMETIC: 79 + 20 = 99. Each of the 20 hand-checked ONE AT A TIME in a `stage_tree` copy: rc 1, and
    # `parse_fail_names` names its expected case exactly once; 16 existing entries whose code the fold touched
    # re-checked the same way, all still killed and attributed.
    # ⟳ 2026-11-08, PR #542 round 5 fold (Claude C-F1, C-F2, C-F5): 99 -> 107. EIGHT new, none retired: master's
    # hook as a FLOOR (6: `verdict` runs it, `main` prints `verdict`, its bytes checked against master's blob, a
    # missing floor, a stalled floor, master's deny read as `floor`); `NAME+=value` as an assignment prefix and
    # `GIT_DIR+=` as a repository change (C-F5, 2). Three existing entries whose anchors `main` changed ("the
    # deadline is not armed", "decide prints only the verdict…", "decide ignores its has_remote argument") were
    # RE-ANCHORED on the new lines with the same mutation, not retired.
    # ARITHMETIC: 99 + 8 = 107. Each of the 8 new and the 3 re-anchored hand-checked ONE AT A TIME in a
    # `stage_tree` copy: rc 1, and `parse_fail_names` names its expected case exactly once.
    "scripts/push-command.py": 110,  # ⟳ 109 -> 110 (2026-12-24, backlog #938 review r1: +1, the wait after the kill has no limit; 1 re-bound)
    # backlog #589 (2026-11-09): prune-merged-worktrees.py, NEW; REWRITTEN at the r1 fold (archive, never
    # delete). The 18 deletion-era entries are replaced, not re-anchored: their allowlist, ignored-content and
    # .remember rules no longer exist. One mutation per rule a case turns red: open PR, fork, reuse x2, tracked,
    # unpushed, gone remote, locked, cwd, lsof busy, detached, lsof rc, lsof empty, merged < 2 h, mergedAt
    # missing, cross-device, collision suffix, gh rc, truncation, dry-run, unwritable log, log before move,
    # deadline caught in the loop, CANNOT RUN wording after a move, loop stop near the deadline, archive-size
    # line, half-moved message. ARITHMETIC: 27.
    # r2 fold: the gone-remote entry DROPPED with its rule (F2); the half-moved entry re-anchored; 13 ADDED:
    # post-move check, prunable return, zone-less mergedAt, warn boundary, GIT_DIR drop, one-shot stop,
    # hook cap (F5, 7: main's duplicate cap was removed, not tested); placeholder, absolute undo (F1/F10);
    # repair advice (F4); refusal kept + refusal recorded (F6); by-peer (F7). ARITHMETIC: 27 - 1 + 13 = 39.
    # r3 fold (the cap): 4 RE-ANCHORED (post-move check, refusal kept, refusal recorded, by-peer: their code
    # changed), 13 ADDED: F1 old-path absence, F1 verdict, F1 rc, F1/F4 hook line, F6 O_EXCL, F4 write catch,
    # F2 live HEAD x2, F3 registration + its HEAD, F5 expiry, F7 quoting + non-printable withheld.
    # ARITHMETIC: 39 + 13 = 52.
    "scripts/prune-merged-worktrees.py": 85,  # 84 -> 85 (backlog #955 L1: 1 added — a commit pushed straight to origin/master counted as landed in a PR — none retired, one expect re-named, L2) # 88 -> 84 (PR #766 CI option B: 4 archive-log reader mutations moved to gen-work-lines.py with the code) # 86 -> 88 (backlog #982 r3 fold: 2 new — CX-H2 the work-state keep not asked of a branch checkout; CX-H1 archived_at dropping the recorded HEAD; none retired; 1 re-bound (CL2-H1, now in keep_work_state), same intent; each killed by hand by its named case on a copy) # 83 -> 86 (backlog #982 r2 fold: 3 new — CL2-H1 a detached checkout holding git-ignored work-state admitted; CL2-M1 archived_moves counting a malformed archived line; CL2-L1 a failing detached git status read as clean; none retired; 2 re-bound to the edited parser lines (the archiving-line and FAILED-line mutations), same intent; each killed by hand by its named case on a copy) # 76 -> 83 (backlog #982 r1 fold: 8 new — CL-H1 the creation check, the gap check, an incomplete reflog admitting; CX-H1 the subject allow-list back; a merged PR head ignored by D2; CX-H2 an untracked file admitted; CX-H3 archived_moves counting an archiving line, a FAILED line not un-recording; 1 retired — head_reflog counting a checkout as made, the made-here filter is gone; 1 re-bound (D2 rc-only, renamed for the whole-reflog read); each killed by hand by its named case on a copy) # 69 -> 76 (backlog #982: the detached-HEAD rule — D1 dropped, D2 reading only rc, D2 asking local branches, D3 dropped, rule 3 dropped for it, rule 4 dropped for it, head_reflog counting a checkout as made; none retired, none re-anchored; each killed by hand by its named case on a copy) # 65 -> 69 (backlog #952 r2 fold, R2-CX-M1: 5 new — own_commit never asked, made_here counting every entry, made_here dropping a merge that made a commit, a made-here commit outside HEAD admitting, an unreadable reflog failing open; 1 retired — r1 CL-M1's equality keep, which own_commit replaced; each killed by hand by its named case beside a green control) # 59 -> 65 (backlog #952 r1 fold: 6 new — CX-H1 the newest merge per head in merged_heads and in pr_index, CX-H2 an unfetched recent head holds and only a recent one, CL-M1 a HEAD at another branch's merged head kept, CL-L2 the live-HEAD re-check before the move; 1 re-bound to the moved fork filter, same intent; each killed by hand by its named case) # 53 -> 59 (backlog #952: the batch-landed clause — fork batch, origin/master exclusion, 2 h hold over the batch, ancestor walk, live-HEAD re-check, unfetched head; killed by the batch world) # 52 -> 53 (backlog #798: a raise's message keeps the got-delimiter unbroken; killed by the new case)
    # ⟳ 2026-11-12, backlog #586 slice 2: the strace-log path resolver, pinned in the commit that creates it.
    # One entry per refusal and per cwd-model rule, the #602 location rule's allowed roots one each.
    # ⟳ 2026-11-12, backlog #586 slice 3: the default-deny classifier and record assembly. One entry per measured-
    # constant comparison, denied family, ioctl/open/mmap write rule, record field, seed-merge rule, cross-run rule
    # and exempt write path. ARITHMETIC: 85 + 99 = 184.
    # ⟳ 2026-11-12, slice 3 round 1 fold: 22 anchors re-bound in place (the resolver refactor), 19 added for the new
    # branches (SHADOW argument, the cross-run view, `_meets` both directions, `_cross_forms`, bare descriptors).
    # ARITHMETIC: 184 + 19 = 203. ⟳ round 2 fold: 3 added (a SHADOW `..`, a SHADOW /proc link, the `cross` flag) = 206; 1 re-bound (the resolver refusal, now `cross=True`), 1 re-targeted (a socket SHADOW now names the link check). ⟳ round 3 fold: 2 re-bound (the SHADOW `..` and /proc lines moved into the shared branch), 1 added (a SHADOW argument skips the link checks), 1 re-targeted (a socket taken for a SHADOW no longer reddens a link case; it drops the socket from the READ view, now a case) = 207.
    "scripts/strace_reads.py": 208,  # 207 -> 208 (backlog #798: a raise's message keeps the got-delimiter unbroken; killed by the new case)
    # ⟳ 2026-11-15, marketplace-inventory plan Task 2: the stranger-world isolation tool, pinned in the commit that
    # creates it. One entry per build_world refusal and env rule, per preflight reason, per read_audit rule (parse,
    # dedupe, posix_spawn echo, unobservable entries), per run_isolated rule (path, PATH lookup, log reset, env, cwd,
    # timeout), the hook itself and the CLI's three exits: 34.
    # ⟳ PR #594 round 2 fold: 50 + 7 = 57 — `run_isolated` measures the world, the three "inside the repository"
    # sites compare folded (one entry per site), `_reaches` folds, `fold` folds case and Unicode form. 4 re-bound.
    "scripts/mkt_isolate.py": 105,  # 104 -> 105 (backlog #1061: a listed value's type compared with ==; 1 re-bound); ⟳ 104 -> 104 (12-24, backlog #893 redesign, architecture review 2026-12-24: -1, the hook calling itself, whose guard is gone; +1, every exception caught again; 3 re-made on the exact-type rule, 1 of them re-anchored only); ⟳ 102 -> 104 (12-24, backlog #893 review r2: +2 — a listed int resolved by the __index__ its subclass replaced, a listed object asked a second time; none re-bound); 97 -> 102 (12-24, backlog #893 review r1: +5 — a listing recorded as text, a descriptor listing dropped, an unreadable directory that passes, the hook calling itself, its error reaching the program; 1 re-bound); 93 -> 97 (backlog #893: +4, 1 re-bound); 92 -> 93 (12-10, land-1210c review r2 X2-M1: +1, the root not given to the distributions probe); 86 -> 92 (12-10, backlog #789 review r4 CL4-H1: +6 — the links in bin not looked at, a target, no link, an added name, one message, the probe's cwd; none retired, 8 re-bound); 84 -> 86 (backlog #789 review r3, the world's own site-packages closed: +2 — lib, lib64); 81 -> 84 (backlog #789 review r3, the hook directory's contents made exact: +3 — an added name, bytecode beside the hook, a directory that cannot be listed; none retired, 1 re-bound); 70 -> 81 (backlog #789 review r3 X3-H1: -1 retired — preflight's own "not a directory" message, now boundary's — +12 new: the world's directories, its root, a link followed, a link above the root, a placed file's text / link / one message / unreadable by the machine, preflight's gate on boundary and on the audit log x2, a hard-linked log); 57 -> 70 (backlog #789 review r2: +13 — an audit event's fields and pid range, the log replaced / cut / unopenable / a link / no regular file, a WorldFault told from the machine's failure x3, the probe answers x3; none retired, 11 re-bound); 55 -> 57 (backlog #789 review r1: port_reason refuses a bool, a deep-nested audit line is CANNOT RUN; none retired); 54 -> 55 (backlog #789: preflight bounds the port to 1-65535, a reason never a raise; killed by the new case); 53 -> 54 (backlog #798: a raise's message keeps the got-delimiter unbroken; killed by the new case)
    # 2026-11-19, marketplace-inventory plan Task 13: the seeded stranger repository, pinned in the commit that
    # creates it (5): fixed dates, the correctly-empty flag, the non-empty-out refusal, known-facts beside the
    # repository, the full git log. +2 at the r1 fold (Claude CM3): two typed facts drifting from their committed file.
    "scripts/mkt_seed_repo.py": 12,  # 11 -> 12 (backlog #798: a raise's message keeps the got-delimiter unbroken; killed by the new case)
    # 2026-11-22, marketplace-inventory plan Task 18: the shipped-corpus build, pinned in the commit that creates it.
    # One entry per group-table rule (first row, sizes), per build rule (exclusion, paraphrase, index filter, stale
    # source, missing paraphrase, non-empty out), per quote rule (per paragraph, blockquote, ellipsis, six-word runs,
    # emphasis), and per check rule (no quotes, empty output, excluded name, nested output, a hit fails).
    # ⟳ round-1 fold: 20 — punctuation normalised as words (r1 X1/C1) and an excluded file's content under another
    # name (r1 C5); the no-quotes entry now mutates the per-file CANNOT RUN (r1 C2).
    # ⟳ round-2 fold: 25 — a Markdown link reduced to its text and a bare URL dropped (r2 X1), and the canonical
    # excluded-content hash: per-line trailing whitespace, trailing blank lines, the excluded side canonical (r2 X2).
    # ⟳ round-3 fold: 27 — the plain view dropped from the output side, and from the quote side (r3 C1).
    # ⟳ 2026-11-23 backlog #698: 34 — the regex link model's 4 entries removed with it (link reduction, bare URL, the
    # two plain-view ones); 11 added for the CommonMark renderer: each of the three views, block vs inline tags (both
    # directions), image alt, the quote's file env, the quote fragmented as rendered, the output offset in the render
    # batch, and the renderer's two CANNOT RUNs (could not run, no HTML per input).
    # ⟳ PR #620 round-1 fold: 51 — a boundary read both ways (r1 X1/C1/C2: the tight reading's alt join and Cf
    # deletion, the raw Cf view, the loose reading's every-tag break, each reading searched, a source quote in every
    # reading), unshown text dropped (r1 C3: four clauses), the quote's plain view back (r1 X4), the known probe and
    # stderr (r1 X2), and output that is not UTF-8 (r1 X3/C4).
    # ⟳ PR #620 round-2 fold: 61 — the letters-only view (r2 X1: searched, whitespace deleted), master's link-reduced
    # reading (r2 X2: the output's, the regex's reduction, the source quote's), anything on stderr (r2 X3), and a
    # closed <details> (r2 X4: read as closed, its summary shown, an image's alt in it hidden, its close ends it).
    "scripts/build-shipped-corpus.py": 75,  # 74 -> 75 (backlog #798: a raise's message keeps the got-delimiter unbroken; killed by the new case)
    # 2026-11-22, marketplace-inventory plan Task 19: the inventory guard, pinned in the commit that creates it. One
    # entry per load-bearing clause: the checkpoint (population, ratio, majority, the two CANNOT RUNs), every
    # row_errors rule (backlog #696 a, c and f among them), every inventory-level rule, the exit-code ranking,
    # the input loader and render's one verdict-and-grade cell. Each verified red by hand in a full clone.
    # ⟳ r1 fold: 98 — the row shape pass, field by field. ⟳ r2 fold: 124 — the integer past the float range
    # (CODEX X1), every input field a rule reads (CODEX X2's class check), JSON nested too deep, non-UTF-8 text.
    # ⟳ Phase 6 fold (2026-11-22): 136 — the 25 `_check_inputs`/reader entries re-anchored on FILE_SHAPES leaves,
    # plus one per new rule: depth, repeated key, `_one_of` by type, the three vocabularies, two reference rules,
    # the net's rc, backslashreplace, and both readers' UTF-8 decode.
    # ⟳ r4 fold (2026-11-22): 144 — the FILE_SHAPES leaves r4 CODEX found missing: pass_conditions EXACTLY "1".."5"
    # (any keys, the closed check), recall.a and recall.b (each undeclared, each of any type), and scan (undeclared,
    # of any type). Three entries re-anchored on the new declarations. A mutation of the key list itself is NOT
    # attributable: every clean fixture case goes red with it, so it was measured caught and left out.
    "scripts/check-inventory.py": 214,  # 2026-12-24 backlog #1035 r1 fold: 212 -> 214 (an id with a comma in the line that says how the checkpoint moved, and the usage error's stream; 3 re-anchored on `_ids`, same intent); 2026-12-24 backlog #1035: 209 -> 212 (an id with a comma, the stream from the parsed arguments, the arguments read inside the net; 3 re-anchored, same intent); 145 -> 157 (backlog #1001: the recorded H4 answer, its binding, its record and shape; 12 new); 157 -> 169 (fix-1001 r1 fold: the record line, the record path, fired_over consistency, the phase-1 filter; 12 new); 169 -> 171 (fix-1001 r2 fold: the six r1 substring-matcher mutations replaced by eight on the exact record-line grammar); 171 -> 175 (fix-1001 r3 fold: every record line for the step counts, lines split on "\n" only; 4 new, 6 re-anchored); 175 -> 193 (backlog #998: a fired stop needs an OPEN ask named for it: exit 4 without one, the name matched whole, the ask store read only then and refused whole, both answered-ask lines, the real process; 18 new, 1 re-anchored); 193 -> 202 (build-998-redesign r1 fold: the shared answered-ask remedy, the later answered ask over a moved checkpoint, and the stream of the six other lines a stop prints; 9 new); 202 -> 209 (build-998-redesign r3 fold: the checkpoint's two id sets at the stop, and the stream of the load error and of the net under --render; 7 new)
    # ⟳ 2026-11-15, marketplace-inventory plan Task 3: the staging tool, pinned in the commit that creates it. One
    # entry per refusal in `plan` and its helpers (declared-path shape, absent, outside, dangling, cycle, kind, the
    # .agents/skills and .claude-plugin rules, empty, collision), per `stage` refusal and write rule (names, out
    # directory, plan-before-write, bytes, mode, the two manifests), per `read_marketplace` handler, per `install`
    # rule (listed plugin, cwd, timeout, exit codes, the installed path) and the CLI's exits: 47.
    # ⟳ PR #594 round 2 fold: 54 + 13 = 67 — the component walk (a parent link, a link chain, a pass through the
    # private directory, a loop, an absolute target ×2), the folded exclusions (`_under`, and one entry per site:
    # .agents/skills, .claude-plugin, the out directory, two destinations; the whole-component rule) and the index
    # name decoding. 12 re-bound onto the walk.
    # ⟳ PR #594 round 4 fold (Codex r4 #1): 67 + 3 = 70 — a private root that IS the repository, one that HOLDS it,
    # and the walk asking about the root it starts from. None retired; the three anchors on the walk's forbidden
    # check still bind (the line moved to the top of the loop, its text unchanged).
    # 2026-11-16 slice C (plan Task 6): 70 + 25 = 95 — declare (installed tree only), spec_from_map, workflow_entry
    # and the --declare CLI. None retired.
    # ⟳ 2026-11-16 review r1 fold (XM7): 95 + 1 = 96 — a directory declare cannot list is CANNOT RUN (the walk's
    # onerror). One anchor re-bound (declare's walk root); none retired.
    "scripts/mkt_stage.py": 97,  # 96 -> 97 (backlog #798: a raise's message keeps the got-delimiter unbroken; killed by the new case)
    # ⟳ 2026-11-16, marketplace-inventory plan Task 5: the component-map completeness check, pinned in the commit that
    # creates it (58): the candidate derivation (git listing, each seed source, transitivity), the executable edges
    # (each import form, each command word, the prefix strips, the tree bounds), every load_map rule, the exclusion
    # cover (directory, glob, exact), the gap and `hidden:` lines, and the CLI's exits and the root it checks: 59.
    # ⟳ 2026-11-16 plan Task 7 (the closure validator): 59 + 46 = 105 — each closure edge form (an import found in
    # the tree or the repository, exec in Markdown and in non-comment shell, read lines, link targets, coordinates),
    # the seeds, the gap and dangling lines, the declaration's arithmetic, materialize, and the --closure CLI's exits.
    # The import parsing is ONE helper (`import_paths`) shared with Task 5's edges, mutated by Task 5's entries.
    # ⟳ 2026-11-16 PR #598 CI (check-main-drivable D2): 105 + 1 = 106 — --closure reads the root main() is given.
    # ⟳ 2026-11-16 review r1 fold: 106 + 53 = 159 — the Python load reader (path loaders, module loaders, interpreter
    # argv, wrappers, name tables: CB1), interpreter options (XM2), a read instruction carried over lines (XM3), the
    # map-rooted closure (roots from the component map, the declaration/map agreement in both directions: XM1, CM2),
    # every CANNOT RUN input (channel, empty, non-object, unreadable, missing, unwalkable: XM4-XM7, CM1) and the
    # optional edges. 12 anchors re-bound; none retired.
    # ⟳ hse slice C redesign r1 fold: 186 + 9 = 195 — `-c` listed and `-m` read as a module load (XM1), `_unread`
    # listing its line, the call-form module outcome check (record, directory, no file: XM2), the outcome invariant,
    # and a default read in its def's own scope, a class body included (Cm1). 2 anchors re-bound; none retired.
    # ⟳ 2026-11-23 backlog #697 r1 fold: 201 + 8 = 209 — decision 5's CONTENT clause (the builder's own `--check`
    # run over the corpus files a package ships: skipped, every file checked not only the corpus directories', an
    # unreadable run, a traceback, unread hit lines: X2), a builder that cannot be loaded (a missing name, no file:
    # M2), and the canonical hash at the call site (M3).
    # 3 anchors re-bound (the plugin and reusable-workflow skips, the unreadable-table return); none retired.
    # ⟳ 2026-11-23 backlog #697 r2 fold: 209 - 1 + 7 = 215 — every shipped file is quote-checked (the filter coming
    # back; a declared file the repository lacks: X4) and the builder's exact success contract (stderr, the exact PASS
    # line, the count line, its file count, every other line: X5). Retired 1: r1's "not only the corpus directories"
    # mutation, whose anchor (the filter) is gone.
    # ⟳ 2026-11-27 backlog #700: 215 + 2 = 217 — the bool-effort and the unhashable-package type checks; 3 anchors
    # re-bound (effort, package, shared_with lines gained their type checks); none retired.
    # ⟳ 2026-11-27 backlog #700 r1: 217 + 3 = 220 — the shared_with type check (C4), the depth bound (C1) and the
    # measured_at type check (C3); none retired.
    # ⟳ 2026-11-29 backlog #762 (explain wave 1, Task 1): 220 + 4 = 224 — `file_edges`' Markdown exec edges, the
    # whole-component rule of `component_closure`, equality (not subset-of) in `--component-closure`, and the
    # `subsets` package check; three anchors re-bound (the new `file_edges` repeats their text); none retired.
    # ⟳ 2026-12-01 backlog #762 (explain wave 1 S5, Task 6): 224 + 3 = 227 — the subset gate's declaration narrowed to the
    # subset, its gap lines prefixed with the subset name, its rc 0 when closed; two anchors re-bound (the new
    # handler repeats the CANNOT RUN text; the routing line gained `"--subset" not in argv`); none retired.
    # ⟳ 2026-12-01 S5 Task 6 review r1 fold: 227 + 2 = 229 — the subset run dropping its unresolved lines and tally
    # (Codex H1 = Claude L1), and a subset with no skill walked over its scripts alone (Codex M3); the rc-1-at-zero
    # entry re-bound (its print line gained `closure_notes`).
    "scripts/check-shipping-sets.py": 254,  # 251 -> 254 (backlog #868 r4 fold: edges_at runs in a throwaway git dir with every GIT_* scrubbed — 4 added (the real git dir, no GIT_CONFIG_GLOBAL, no scrub, links enumerated after the checkout), 1 deleted with its code (GIT_INDEX_FILE: the throwaway owns its index), 6 re-anchored; each killed by its named case); 244 -> 251 (backlog #868 Phase 6: edges_at rebuilt on read-tree + checkout-index; 3 hand-layout mutations deleted with their code, 10 added — merge base vs HEAD, live work tree, real index, hooks, an ignored read-tree refusal, the NOTE negated/dropped/absolute, notes on NOT RUN, a gitlink named .py — each killed by its named case); 230 -> 244 (backlog #868 r1 + r2 folds: 12 mutations of the moved-pin diagnosis (branch_edges, edges_at, pin_verdict, print_renderer_note), the r1 pin left unbumped; r2 CX-M1: a symlink laid out as a regular file, a gitlink laid out as a file; each killed by its named case); 229 -> 230 (backlog #798: a raise's message keeps the got-delimiter unbroken; killed by the new case)
    # ⟳ 2026-11-30 backlog #762 (explain wave 1, Task 1 Part B): pinned in the commit that creates it (4) — the
    # ratchet dropped, a required NOT RUN read as MET, the 404 rule accepting a 400, the first line read as "contains".
    # ⟳ 2026-11-30 Task 1 review r1 fold: 4 + 6 = 10 — the suite tally (Codex C1), the page list and its seed (Codex
    # C2), the bad registration written (Claude M1), the runner seen to start (Claude M2), the live port passed over
    # (Claude N2); none retired.
    # ⟳ 2026-11-30 Task 1 review r2 fold: 10 + 4 = 14 — the SKIP line refused, the tally compared with the pinned
    # count, a 0/0 tally with no pin, the fetch reading the script's declaration (Codex r2); the C1 entry re-bound.
    # ⟳ 2026-11-30 Task 1 review r3 fold: 14 + 4 = 18 — the [FAIL] and traceback refusals (Claude N1), the refusals
    # matched case-insensitively (N2), the count_drift borrow's missing-name check (N3); the SKIP entry re-bound.
    # ⟳ 2026-12-01 Task 5 review r3 fold (Phase 6 review of the absent-hook control): 18 + 1 = 19 — hook_suite_rule's
    # tally clause (`0/4 self-test cases passed` as the last line) removed (r3 L1).
    # ⟳ 2026-12-01 S5 (Task 6), merged after S4: 19 + 1 = 20 — subset-gate-fires read as rc 1 alone (a refusal would pass).
    # ⟳ 2026-12-01 S5 Task 6 review r1 fold: 20 + 1 = 21 — subset-gate-closed reading the last line alone, so a gap
    # line beside `0 gaps` passes (Codex H1); the subset-gate-fires entry re-bound onto the gap-line rule.
    # ⟳ 2026-12-19 explain-w2-t6 (wave-2 plan Task 6): 121 + 19 = 140 — the thirteen wave-2 targets' rules, each
    # mutant dropping one clause of a FAILS IF (spec §5) or the cut-E naming, killed by the stand-in case it names;
    # the 19th, page_facts' row reader running one row into the next.
    # ⟳ 2026-12-20 explain-w2-t7 (wave-2 plan Task 7, cut E): 163 -> 165 — W-7 naming wave 1's subset (killed by the
    # W-7 pin case) and W-5 dropping the two closure targets (killed by behaviour 1's wave case).
    "scripts/check-explain-waves.py": 488,  # 487 -> 488 (backlog #1147, explain wave 5 Task 3, review round 1: the documents of a pull request line are no count of the page's). 472 -> 487 (backlog #1147, explain wave 5 Task 3: w5-page-words, its counts, names and fields, and how a page's words and a world are read). 470 -> 472 (backlog #1147, explain wave 5 Task 2, review round 1: a field that was not read, of a build and of a run that only prints). 446 -> 470 (backlog #1147, explain wave 5 Task 2: how a goals page is read card by card (three), the clauses on a page that was built (twelve), the smallest data file (three), --print-out and the plain run after it (five), and the count of question boxes). 437 -> 446 (backlog #1147, backlog #1150, explain wave 5 Task 1: an old page taken for the run's own (three), the new project of wave 5 (three), the wave of its copy, w5-closure's two conditions; five re-bound). 435 -> 437 (backlog #1154: the settings against git's own maintenance not written, and written too late). 429 -> 435 (backlog #1142: a path in a `wrote` line cut at a space, the note after it, where it ends (two), the fetch of the page under the project's root, and the space in the name of the run's folder). 426 -> 429 (backlog #1112: the last try at a port after the wait, what it says, and how long the wait is). 409 -> 426 (backlog #1115, explain wave 4 Task 13: +17 — the archive link, the commit and the short history of the clone, the two command files, the suites' counts, and the three questions of the mutation lists). 410 -> 409 (backlog #1115: the first example of the conventions page is pasted whole into a shell; the two entries about splitting it into words went with that code, one on a failing command came). 409 -> 410 (backlog #1115: the note after the page's path is no part of the path). 406 -> 409 (backlog #1115: an unquoted parenthesis; the first example's comment and its open quote). two branches of explain wave 4 joined: 404 and 389 from 387 -> 406. ⟳ 395 -> 404 (backlog #1115, explain wave 4 Task 4: +9 — the missing-input rows, the build on `main`, the command file's text and its commands followed, the thread of the conventions page). ⟳ 387 -> 395 (backlog #1115, explain wave 4 Task 3: +8 — the targets of the new project, pin W4-2). ⟳ 386 -> 387 (backlog #1115, explain wave 4 Task 1: +1 — pin W4-1 naming the subset of wave 3). ⟳ 396 -> 386 (backlog #1107, review round 2: the search for left processes is deleted with its mutations, cases NOT RUN are counted, and the port of a claimed server that is gone gets 5 s). ⟳ 373 -> 396 (backlog #1107, review round 1: +23 — the marker by which a run knows its own processes, a repeated case name, the declared total, free_port's falsy callables, a held port of a block, a part's exit for an unrun case); ⟳ 354 -> 373 (backlog #1107: +19 — the four parts of the self-test: a part not run, its problem, its unrun cases, its total or its raise not told, what it leaves not ended, its ports, and the launcher that holds the server's compiled code; two anchors of the runner re-bound). ⟳ 348 -> 354 (backlog #1088: +6 — one mutation counted for two cuts, one never given back, each case name an entry of its own, and the reason of each of the three stand-in outcomes not wanted). ⟳ 347 -> 348 (backlog #1102: +1 — the port finder of the acceptance cases without its bound). ⟳ 338 -> 347 (explain wave 3 checkers Task 6: +9 — the acceptance's four new steps not judged, the checker in a second world, the suites in another tree, a target not required, a script dropped from cut L and from cut N). ⟳ 335 -> 338 (explain wave 3 checkers Task 1 review r3 fold: +3 — `mkdir` in the wave-3 world, the opening of an exit-0 answer, the longest listed name). ⟳ 334 -> 335 (explain wave 3 checkers Task 1 review r2 fold: +1 — a last line that only ends like a total; 1 re-anchored). ⟳ 303 -> 334 (explain wave 3 checkers Task 1 review r1 fold: +31 — a suite's total, counts, repeats and failure lines, the words on the checker's answer lines, the step's refusal). ⟳ 285 -> 303 (explain wave 3 checkers Task 1: +18 — the rules of C1 to C4, the two lists of a suite, and the second base commit). ⟳ joined with Task 4 after PR #806's fix and Task 3's round 4: 281 + 4; ⟳ 280 -> 281 (explain wave 3 Task 5 review r3 fold: +1 — the guard for a page that was not built). ⟳ 279 -> 280 (explain wave 3 Task 5 review r2 fold: +1 — the first page's links followed late; 2 re-anchored). ⟳ 276 -> 279 (explain wave 3 Task 5 review r1 fold: +3 — the links step and the tray step each building the page again, a part-built world leaving its HOME; 1 re-anchored). ⟳ 270 -> 276 (explain wave 3 Task 5: +6 — one for each of the acceptance's five steps, one for a step that could not run; 3 re-anchored). ⟳ 264 -> 270 (explain wave 3 Task 1 review r1 fold: +6 — "explain wave 3 r1 CL-1: …", "… CL-2: …", "… CX-2: …", "… CL-6: …", "… CL-8: …", "… CL-7: …"; 1 re-anchored — "a required target that is NOT RUN is read as MET", onto the flag that no longer asks whether the target is required); ⟳ 256 -> 264 (explain wave 3 plan Task 1: +8, one for each of P1 to P8, "explain wave 3 P1: …" to "explain wave 3 P8: …"); ⟳ 254 -> 256 (backlog #1023 review r3 fold: +2 — "backlog #1023 r3: the claimer waits for good for a daemon that has ended", "backlog #1023 r3 CL-1: the node listener has no limit, so a killed suite leaves it up for good"); ⟳ 250 -> 254 (backlog #1023 review r2 fold: +4, the four "backlog #1023 r2 CX-1: …" entries; that fold did not raise the pin); ⟳ 249 -> 250 (backlog #1023 review r1 fold: +1 — "backlog #1023 r1 CL-1: a stand-in server holds only its case's own lifeline, never the suite's"; 1 re-anchored — the killed-suite reset entry, onto the shared SUITE_LIFE; 2 re-expected onto the renamed --world cases); ⟳ 244 -> 249 (backlog #1023: +5 — the lifeline cut, still held, never taken, the --stop fallback, a killed suite's reset; the pin was not raised with them); ⟳ 243 -> 244 (PR #795 sweep fix: +1 — "PR #795 CI: the runner prints its got and want with the got-delimiter intact again"); ⟳ 241 -> 243 (backlog #1016 review r3 fold: +2 — "backlog #1016 r3 CL-1: the seam's try sits outside the outermost isolated() again", "backlog #1016 r3 CL-3: a Ctrl-C during the teardown's --stop is not recorded as in flight"; 2 re-anchored — "backlog #1016 CX-2: the outer seam catches only Exception" now mutates both handlers (inner and setup), "backlog #1016 r2 CX-1: the outer seam drops the exception's notes" follows the str() join); ⟳ 240 -> 241 (backlog #1016 review r2 fold: +1 — "backlog #1016 r2 CX-1: the outer seam drops the exception's notes"); ⟳ 235 -> 240 (backlog #1016 review r1 fold: +5 — "backlog #1016 r1 CL-1: the teardown's CannotRun replaces a Ctrl-C in flight", and CL-3's four unmanifested CANNOT RUN sites: "backlog #1016 r1 CL-3: the teardown's leftover is NOT RUN", "… a server that could not claim its child is NOT RUN", "… item() prints every carried failure as NOT RUN", "… the acceptance's last line never names CANNOT RUN"; CX-1's fixture now injects the serve's OSError at its read, the r2 CX-4 serve entry unchanged and re-killed); ⟳ 231 -> 235 (backlog #1016, the three residuals of the explain-w2-t15 Phase 6 redesign: -1 retired — "w2 Task 15: a tray that could not be driven leaves no reason behind", whose obs["not_run"] write CX-1 removed; +5 new — "backlog #1016 CX-1: a tray that could not be driven takes item 7's observation with it", "backlog #1016 CX-2: the outer seam catches only Exception", "… the outer seam drops the items already judged", "backlog #1016 CX-3: attempt carries a CannotRun as NOT RUN", "… the SIGKILL escalation is NOT RUN"; 6 re-anchored — "w2 Task 15: serve_and_drive drives a page that has no tray, or that was not served", "w2 Task 15 (behaviour 11): an item NOT RUN no longer makes the acceptance run rc 2", "w2 Task 15 step 8: need hands …", "… attempt carries no NotRun", "… a tray that could not be driven is judged by item 3's rule" (onto tray_rule's need), "w2 Task 15 step 9: the outer seam returns 1"; 8 re-expected onto the renamed step 4, step 5, step 6 and step 8 cases); ⟳ 230 -> 231 (explain-w2-t15 Phase 6 redesign §3.4 step 10: +1 — "w2 Task 15 step 10: the real-server case reads ps and lsof as missing"; 1 re-anchored — "w2 Task 15 r1 CX-4: a server start that raises skips the teardown" follows Started's new claim field); ⟳ 229 -> 230 (explain-w2-t15 Phase 6 redesign §3.4 step 9: +1 — "w2 Task 15 step 9: the outer seam returns 1"); ⟳ 224 -> 229 (explain-w2-t15 Phase 6 redesign §3.4 step 8, attempt/need: +5 new — "w2 Task 15 step 8: need hands an item the carried failure instead of raising it", "… attempt carries no NotRun", "w2 Task 15 step 8 (r3 CL-2): item 7 is served over a generator that did not finish", "w2 Task 15 step 8: a tray that could not be driven is judged by item 3's rule", "… a scratch that could not be made leaves items 1, 4, 5 and 6 judged"; 8 re-anchored onto attempt/need and their call sites — the three "w2 Task 15 r2 CX-4: …" (each call site's need(attempt(…)) escaping), "w2 Task 15 r1 CL-3: an OSError in an item's fetch escapes as a traceback" (attempt's one OSError catch), "w2 Task 15 r1 CX-5: …", "w2 Task 15 r1 CX-3: accept_wave2's item 2 never looks for the file the generator named", "w2 Task 15 r1 CL-4: item 3 ignores the generator's rc", "w2 Task 15 r2 CX-3: accept_wave2 never hands item 2's page to item 7"; the r1 CX-5 case re-expected and renamed for r3 CL-2); ⟳ 218 -> 224 (explain-w2-t15 Phase 6 redesign, architecture review 2026-12-22 §3.4 steps 4-7: -4 retired with end_owned/owned_pids — the four named "w2 Task 15 r2 CX-2: …"; +10 new — "w2 Task 15 step 5: the start inherits a caller's ignored SIGINT" — "w2 Task 15 step 6: the teardown never ends the claimed server", "… no claim and a silent port is said", "… a claim's pid is signalled without its stamp compared", "… a malformed claim escapes the teardown as a traceback", "w2 Task 15 step 5: the timeout sends SIGKILL", "… a start that ignores SIGINT escapes as a traceback, never NOT RUN", "… the claim env is not passed", "w2 Task 15 step 4: a start that could not claim its child is returned as a served start", "w2 Task 15 step 4 (D1): the start's bin gets no ps"; 3 re-anchored — "w2 Task 15 r1 CX-4: a server start that raises skips the teardown" onto start_owned in served(), "w2 Task 15 (behaviour 11): an item NOT RUN no longer makes the acceptance run rc 2" and the r1 CL-2 entry (renamed "w2 Task 15 r1 CL-2 / step 6: the teardown's port report is dropped, …") onto end_claimed's port report, accept_wave2's second port look having gone); ⟳ 206 -> 218 (explain-w2-t15 review r2 fold: +12 — item 6 judging only w2-suites-fresh's suites, the shipped suites dropping wave 1's, item 6's world refusing wave 1's programs, a failed --stop ending nothing, no process found working in the tree, a pid outliving SIGKILL read as ended, an unaskable OS escaping end_owned, item 7 MET over a file item 2 did not accept, item 2's page never handed to item 7, an OSError running the generator / serving the page / making the items' scratch escaping; 3 re-anchored — the r1 CX-4 teardown entry follows `started`/`tree_id`, two backlog #789 entries gain a following line now that end_owned shares their text); ⟳ 192 -> 206 (explain-w2-t15 review r1 fold: +14 — item 2 with no file at the named page (rule and accept_wave2), item 2 blind to <HOME>/explainers, a raising server start skipping the teardown, a timed-out generator read NOT MET, #sentnote a bare prefix, the driver's extra lines / missing or extra keys / a post with no body, an OSError in an item and in setup, a server outliving the teardown not rc 2, item 3 blind to the generator's rc, an empty built file read as served; 4 re-anchored — the sentnote equality and any-text entries follow `sent_note`, item 2's home-page entry gains `made`, item 7's any-200 entry follows `bool(body)`); ⟳ 171 -> 192 (explain-w2-t15, plan Task 15 step 4: +21 — tray_rule's prefix test, any-text sentnote, its status check, the spec's three tray mutations (qbox, no POST, marker), tray_drive's rc-2 branch, any rc, shape check, qbox bool, timeout, cwd; serve_and_drive driving with no qbox, a body any 200, a drive NotRun dropped; world_served's server-file check; accept_wave2's world_refusal, disjoint check, NOT RUN rc, line order; W-5 dropping W2_TRAY; 3 re-indented — the wave-1 refusals moved into world_refusal; 1 re-anchored — EXPLAINER_SERVE_ROOT; 6 re-expected — the W-5 entries follow the renamed behaviour 1 case, the Task 7 anchor gains W2_TRAY); ⟳ 169 -> 171 (explain-w2-t13, plan Task 13: +2 — W-5 drops w2-suites-fresh, which cut I turned MET; w2-suites-fresh stops asking that gen-backlog-page's main RUN and layout card cases RAN; 5 re-expected and 1 re-anchored — the Task 7, 9, 10, 11 and 12 W-5 entries follow the renamed behaviour 1 case, the Task 7 anchor gains W2_CUT_I); ⟳ 168 -> 169 (explain-w2-t12, plan Task 12: +1 — W-5 drops w2-no-backlog-refusal, which cut H turned MET; 4 re-expected and 1 re-anchored — the Task 7, 9, 10 and 11 W-5 entries follow the renamed behaviour 1 case, the Task 7 anchor gains W2_CUT_H); ⟳ 167 -> 168 (explain-w2-t11, plan Task 11: +1 — W-5 drops w2-page-under-project-root, which cut G turned MET; 3 re-expected and 1 re-anchored — the Task 7, 9 and 10 W-5 entries follow the renamed behaviour 1 case, the Task 7 anchor gains W2_CUT_G); ⟳ 166 -> 167 (explain-w2-t10, plan Task 10: +1 — W-5 drops w2-no-foreign-content, which cut F turned MET; 2 re-expected and 1 re-anchored — the Task 7 and Task 9 W-5 entries follow the renamed behaviour 1 case, the Task 7 anchor gains W2_CUT_F); ⟳ 165 -> 166 (explain-w2-t9, plan Task 9: +1 — W-5 drops w2-goals-refuses-missing, which cut F' turned MET; 1 re-bound — the Task 7 W-5 entry, its anchor and case name moved with W2_CUT_F_PRIME); ⟳ 161 -> 163 (explain-w2-t6 coordinator ruling R15 after r4: +2 — the goals refusal MET by any one single-key input, each refusal input dropping both keys; 1 re-bound — the refusal input keeping its key); ⟳ 156 -> 161 (explain-w2-t6 review r4 fold: +5 — the G3 guard requiring only the ROOTS key named, a several-observation guard MET by any one, the first decoy text only, the G3 decoy planting no DEPENDS entry, a control already naming a planted slug; 2 re-bound — g3_sites by READERS_STAGE, a refusal not naming the planted item); ⟳ 151 -> 156 (explain-w2-t6 review r3 fold: +5 — plant_sites defaulting its stage again, g3_sites planting by READERS_STAGE, a skipped Task 9 flip staying green, the goals decoy reusing the planted root, the goals decoy looked for in the fragment only; 2 repurposed — a CANNOT RUN line and a line without the data file or missing-word become a line without the data file and a line without a negation; 3 re-bound); ⟳ 148 -> 151 (explain-w2-t6 review r2 fold: +3 — in stage data the plant goes into the literal too, a CANNOT RUN line read as a refusal, any line naming ROOTS without the data file or a missing-word; 5 re-bound); ⟳ 140 -> 148 (explain-w2-t6 review r1 fold: +8 — a plant skipping the data file, a plant writing an absent literal, a guard judged with nothing planted, the refusal input keeping roots/depends, foreign content passing with keys unplanted, plant_data marking a depends relation, a crash read as a refusal, edges dropping the relation); ⟳ 116 -> 121 (explain-w2-s1 review r2 fold: +5 — an unbounded int() on --wave, all-zeros not read as 0, leading zeros not stripped, a block scalar's line read as a step, the pin's red message not naming the supported form; main's unknown-wave entry re-bound); 108 -> 116 (explain-w2-s1 review r1 fold: +8 — wave_tree and main refusing an unknown wave, the bare mode refused, a --wave that is no number and one that is no ASCII digit, the acceptance dispatch, a commented-out run: line read as a step, the W-4 pin losing an id); 86 -> 108 (backlog #789 review r2: -1 retired — the pid printed by type, whose code went when `status` joined DRIVE_FIELDS — +23 new: the world's identity held from before the subject ran, lsof's device and inode, 5000 digits, a zombie, what ps cannot say x2, the busy port, the two programs, printed text, a WorldFault at a subject's step x3, the driver never a file in the world, a replaced world or repository, the subject's files read x5, a page that is no file, status fields, the stand-in's WorldFault; 14 re-bound); 72 -> 86 (backlog #789 review r1, ownership asked of the OS: -4 retired with the audit-log rule — the named pid signalled, a named pid left alive not said, the server never recognised as ours, a deep-nested audit line — +18 new on `_lsof`, `_listening`, `_cwd`, `_within`, `_stop_ours` and the teardown that calls them; 3 re-bound); 54 -> 72 (backlog #789 review r1: +18 — drive.py field types x4, their faults read by steps 3 and 4, the pid printed by type, a page absolute / climbing out / holding a NUL, deep nesting x2, the contract read once and as UTF-8, the port bounded before the world, the stand-in kinds x3; none retired, the case 2 and case 4 pages entries re-bound); 46 -> 54 (backlog #789, the acceptance seam: -2 retired — the M1 reload entry (the clause no longer names the reader) and accept_main's port entry (the bound is preflight's alone, pinned in mkt_isolate) — +10 new: contract decode, pid validity and bound, pages and step shape, iso names, one output channel, kill-only-ours x2 and its other side; Codex H2 re-anchored to wave1_tree); 45 -> 46 (backlog #798: a raise's message keeps the got-delimiter unbroken; killed by the new case); 43 -> 45 (explain wave 1 S7 review r2/r3, backlog #762: the refusal handler never loads the map reader, an out-of-range --port refused); 38 -> 43 (explain wave 1 S7 review r1, backlog #762: step 4's port half, step 5's named command, the base-prefix rc, the CannotRun and OSError catches); 27 -> 38 (explain wave 1 S7 plan Task 11, backlog #762: the acceptance run — the --world guard, step 2 rc, step 4 body, step 7 path check, CANNOT RUN rc, one build_world, the outside survivor check, foreign_paths not a prefix test, no /etc exemption, unobservable printed, no EXPLAINER_SERVE_ROOT in world.env); merge of master (21, above) and S6 (18 -> 22 -> 24): 21 + 6 = 27 — 22 -> 24 (explain wave 1 S6 review r1, backlog #762: target 16 meets the page root absent; _env creates no root without a port); 18 -> 22 (explain wave 1 S6 plan Task 10, backlog #762: the page root read from EXPLAINER_SERVE_ROOT, the seed remedy, the seed current, target 16: target 16 accepts a page under <HOME>/explainers, a contract naming the bootstrap; _env drops a root without a port; the fetch never reads the mention)
    # ⟳ 2026-11-30 backlog #762 (explain wave 1, plan Task 5): pinned in the commit that creates it (2) — the presence
    # case passing for an absent hook, and the warned case accepting a silent exit 0 (the broken hook of behaviour 3).
    # ⟳ r1 M1 (3): the absent branch of `_run_hook` reading as a silent pass, killed by case 1's count of the
    # nested run's red lines.
    # ⟳ r2 C1 (4): the absent branch printing a fake path-naming `[FAIL]` line and passing — the count survived it;
    # case 1 now reads the nested red lines BY CASE NAME.
    # ⟳ r3 fold, Phase 6 redesign 2026-12-01 (5): case 1 compares `hook_cases` VALUES and reads no output, so the r2
    # entry (a fake printed line) is retired — nothing reads printed lines any more — and two are added: `hook_cases`
    # returning nothing (the `CASES[1:]` clause), and the drive of `main` skipped (the `None` default; r3 M1).
    "scripts/check-regen-features-hook.py": 5,
    # 2026-12-22 explain wave 2, plan Task 14 (spec §8 Q6-B): pinned in the commit that creates it (9) — case 1's
    # controls: presence always yes, the absent branch reading as empty output, `hook_cases` returning nothing, the
    # drive of `main` skipped, and behaviour 4's refusal removed; and one per awk case, each killed by its own
    # stand-in program (`CONTROLS`): the count, the both-warnings check, the ordinary lines, the orphan indent.
    # ⟳ r1 fold (9 -> 14): one per new refusal or branch — an undecodable hook read with replaced bytes, an unreadable
    # hook reported as missing its line, the empty-program refusal removed, the program split at `awk ` again (the
    # IndexError and the tab), and awk's exit status and stderr ignored (r1 Claude L1).
    "scripts/check-regen-backlog-hook.py": 14,
    # ⟳ 2026-12-09 explain wave 2, plan Task 4: pinned in the commit that creates it (8) — one refusal removed each for
    # behaviours 5, 6, 7, 8, 9 (no run line; absent section) and 12, and the unlisted listing made to change the rc (11).
    # ⟳ 2026-12-09 its round-1 fold: 19 (8 + 11) — one each for a malformed row skipped, a duplicate keyed by cite
    # text, prefix matching outside --legacy-columns, a blank typed time silencing the other, a future End, a time
    # refused twice, a reversed transcript, an unparsable transcript timestamp, 02-29, the NOT RUN listing, and the
    # coordinator estimate counting a text message.
    # ⟳ 2026-12-09 its round-2 fold: 25 (19 + 6) — a malformed transcript timestamp's value echoed, a non-UTF-8
    # transcript refused with the codec's byte report, a typed Start allowed a day into the future (the 12-31 year
    # choice), a dropped coordinator record not counted, all-dropped read as "no needle", and a non-UTF-8 session
    # file crashing the estimate.
    # ⟳ 2026-12-09 its Phase 6 redesign fold (r3; the year of a typed time is no longer guessed): 35 (25 - 2 + 12).
    # RETIRED 2, their anchors deleted with the year-picking loop: 02-29 read only in two years, and a typed Start
    # allowed a day into the future. ADDED 7 for the one-plausible-year rule (two plausible years resolved to the
    # earlier; to the later; the past-year bound including exactly a year ago; next year never tried; a 02-29
    # within the past year for four years; a typed year ignored; the past-year bound applied to a typed year) and
    # 5 for r3's LOWs (a string `message` crashing the estimate; an unreadable record naming a needle uncounted; an
    # unparsable coordinator line skipped; an unparsable transcript line skipped; a non-string timestamp skipped).
    # Three earlier ones were re-anchored (an End before its Start, a blank time silencing the other, a future End).
    # ⟳ 2026-12-09 its round-4 fold (r4 X4-H1; a typed time is read in a zone, a span is a difference of UTC
    # instants): 38 (35 + 3). ADDED: a time inside a clock change read at fold 0 instead of refused; a time in the
    # skipped hour refused as one that occurs twice; a placed span left in the zone, so it subtracts as wall clock.
    # Two re-anchored (two plausible years taken as the earlier; as the later): the line they mutate now converts.
    # ⟳ 2026-12-09 its round-5 fold (r5 CL5-M1, CL5-L1): 41 (38 + 3). ADDED: on the machine-zone path the fold
    # ignored; the clock-change refusal skipped on the machine-zone path (both killed by a child run under
    # TZ=America/Los_Angeles); a year the conversion cannot hold not refused first.
    "scripts/check-spend-log.py": 52,  # ⟳ 2026-12-24 backlog #909 r2 fold (CX-2): 51 -> 52 — 1 added, the End test adding a day to now; 1 re-bound to the changed line, same intent. 48 -> 51 (backlog #909 r1 fold: the backwards test overflowing on the last day of 9999, the day after now never named, or always named); 44 -> 48 (backlog #909: the backwards refusal skipped, a future Start called backwards, the 10000 refusal skipped, that refusal naming the Start's year; each killed on a copy by its named case); 42 -> 44 (explain-w2-s1 review r2 fold: a block scalar's line read as the W-2 step, W-2's red message not naming the supported form); 41 -> 42 (explain-w2-s1 review r1 fold: the W-2 pin reads a step's run:, never a comment)
    # The page-type gate (backlog #479, comprehensibility suite plan Task 11). Pinned in the commit that creates it
    # (25): at least one for each of the plan's rows 11.1-11.11, and one for each way an unread input or a skipped
    # rule could count as a pass (undecodable bytes, a git failure, no page, an unexpected exception, no --base).
    # ⟳ 2026-12-10 plan Task 12: 47 (25 + 22): at least one for each row 12.1-12.8, the rule's call site in the gate,
    # and one for each unread input (a --built page absent or misnamed, the tree or backlog, a drawn number or node,
    # goal-tree's own failed count, an absent read_open_rows).
    # ⟳ 2026-12-10 its round-1 fold (X1-H1, CL1-M1, CL1-M2, CL1-L2, CL1-L3): 59 (47 + 12). ADDED: the section and the
    # refresh button searched for as text; a class in capitals, written twice, on a self-closed tag, or only starting
    # with the mark; unreadable tags taken as none; the legacy pages not judged; -BRIEF- in capitals; a link not
    # refused, a link read as a page, a submodule not refused. Five re-anchored, one of them renamed.
    # ⟳ 2026-12-10 its round-2 fold (X2-H1, X2-M1, X2-M2): 70 (59 + 11). ADDED: the parser asked where a section is; a
    # section quoted in the goal tree taken as held; a class split at any Unicode space; a section tag cut at 4000
    # characters, or at its first >; one that never ends, or holds ==, taken as read; a Unicode space left to
    # html.parser; <sectionx, or a letter that folds to s, read as a section; <section/ not read. One re-anchored,
    # two given their case's new name.
    # ⟳ 2026-12-13 backlog #475 S3 Task 5: 81 (70 + 11). ADDED: a topic page with no subject; a subject naming no row;
    # a subject on a page that is not a topic; a page and its fragment that disagree; a card not linking its
    # subject's page; a PR or concept page linked back; a link on any card taken as the subject's; an untracked
    # link not counted; no --built not saying the links back are NOT CHECKED; a backlog with no row; the fragments
    # read as pages.
    # ⟳ 2026-12-13 S3 r1 fold: 88 (81 + 7). ADDED: a card recognised whatever its tag, or whatever its class
    # (R1-CX-H1); a page link read as inside `explained` anywhere, and every element read as `explained` (R1-CL-M1);
    # a fragment's refused subject not reported (R1-CL-L1); a card id not read back through key_link, and a void
    # element pushed as open (R1-CL-L2).
    # ⟳ 2026-12-24 backlog #959 r1 fold: 89 (88 + 1): a declaration written outside the head not asked for.
    # ⟳ 2026-12-24 backlog #959 r2 fold: 90 (89 + 1; two re-anchored): a fragment's declaration outside its head not
    # asked for.
    "scripts/check-page-types.py": 90,
    # ⟳ 2026-12-13, backlog #814: the explainer inventory check gets its manifest in the commit that creates it — 31
    # entries over R1-R6, the stamp, stamp_reason and main (its exit codes, --rev, the working inventory).
    # ⟳ 2026-12-14 r1 fold: 38 (31 + 7; one re-targeted). ADDED: a subdirectory name a member again, and a listed one
    # judged as gone (R1-CX-M1); no page and an empty inventory judged instead of CANNOT RUN (R1-CX-H1); --stamp blind
    # to a working fragment (R1-CX-M2); --stamp writing as it goes, and its refusal naming no page (R1-CL-L3).
    # RE-TARGETED: the case-sensitive TITLE_END regex is gone, so its entry restores the text search (R1-CL-L2); the
    # stamp no longer gathers HEAD, so 'reads the committed inventory' now reads it with `git show`.
    # ⟳ 2026-12-24 backlog #959 r1 fold: 40 (38 + 2): a declaration outside the head not asked for; the stamp not read
    # back.
    "scripts/check-explainer-inventory.py": 40,
    # The idle-stop guard (owner 2026-11-16 02:51; its backlog row is filed after PR #596): a Stop with nothing
    # running is refused. Pinned in the commit that creates it (48): each exception, each of the three signals,
    # NOT CHECKED, and the hook's exit codes. r1 fold -> 79.
    # r2 fold -> 99 (79 + 20, none retired): the answered-card rule (6: an answered card, any id, a hook refusal read
    # as a rejection, a rejection without is_error, a list-form rejection, a card with no id), the transcript split
    # and its unreadable cases (6: splitlines, a torn middle line skipped, torn edges unreadable, RecursionError not
    # caught, an unreadable transcript granting the exception, the unread transcript not said), malformed and deep
    # gh / cache answers (6), and the per-file walk deadline and its lstat seam (2). Five anchors on the rewritten
    # question exception re-bound to the same intent.
    # Phase 6 fold (option D, 2026-11-16) -> 86 = 99 - 23 + 10, DELIBERATE. RETIRED 23, every one anchored in code
    # that no longer exists: the pause marker (3), the AskUserQuestion exception and its transcript parser (16),
    # `read_tail` and the line of main() that called it (4). ADDED 10: a marker read re-added to decide() (D1), a
    # transcript open re-added to main() blocking and non-blocking (D4), a rejected card / a rejected card then an
    # announcement / any card excusing the stop (D2, D3, D6), the old block message and a dropped second out (D5),
    # a malformed `__typename` read past (r3 Cm1, D7), a signal asked before the order's allows (D8). Three
    # surviving anchors re-bound to the same intent (the two prose-question mutants, the question-teaching one).
    # backlog #848 r1 fold (2026-12-06): 96 -> 97. A heartbeat replaces command-text coverage, so seven command-
    # text mutations retire (any entry type, non-string command, self-test a watcher, --from-ledger covers nothing,
    # relative name, watched builder still blocked, ledger problem blocks with a watchdog live) and two re-bind;
    # eight are added: H1 prefix cover, L2 ledger spelling vs realpath, H3 a heartbeat excusing an unread ledger,
    # unreadable heartbeats covering everything, H4 a deadline started late / no deadline, no heartbeat read, and
    # H3 advice recommending --from-ledger.
    # backlog #848 r2 fold (2026-12-06): 97 -> 102 (+5; six re-bound to the new coverage line and the hook's
    # heartbeat deadline). M1 no live agent named to the ledger pass / a teammate id read whole / a worktree-less
    # builder covered by realpath('') / the NOT WATCHABLE repair dropped from the message; H2 the hook's heartbeat
    # read given no deadline.
    "scripts/check-idle-stop.py": 104,  # 102 -> 104 (backlog #1128: the time kept for the heartbeats, why they were not read, a remedy that advises by name again; the --from-ledger advice retired); 83 -> 96 (backlog #848: the watch rule never asked, a teammate not an agent, a finished agent live, any entry type / a non-string command / the self-test a watcher, --from-ledger covering nothing, a relative name covering nothing, a watched builder still blocked, a ledger problem blocking past a watchdog or never blocking, a raising ledger pass read as no builders, main never reading the ledger); 79 -> 83 (backlog #751, PR #652 r3 Claude Y1/Y2: the handler narrowed, the line built outside the try, a short write undetected, its torn bytes left; the "never written" mutation re-bound to the new write line, same intent); 72 -> 79 (backlog #750 r2 Codex: LOCK_NB, the lock deadline, rotated-away, mid-rotation missing, the moving-path deadline, the reopen through _open_log, the old fd held until the new one is open); 65 -> 72 (backlog #750 r1: surrogate, FIFO, not-regular, parser reason, PR placeholder, 0600, rule names); 61 -> 65 (backlog #750: the decision log — written, live-only, a failed write said, rotation)
    # backlog #657 (2026-11-16): the agent watchdog, pinned in the commit that creates it. 43: the argument rules
    # (10, the 270 s floor and its identity with `check-agent-long-call.LIMIT_S` among them), the git directory (4),
    # what counts as activity (12: files, directories, the three git files, the three excluded directories, the
    # transcript, the walk's error rule), the loop (8: the boundary, arming, the poll, both exit codes, the silent
    # skip, each builder judged) and the report (6, the re-arm command among them). r1 fold -> 53: two retired with
    # the code they mutated (the absolute-mtime window and the active age from arming), twelve added: the window
    # judged by CHANGE (3) and the active age (1), a missing or non-regular `.git` (2), a non-UTF-8 `.git`, any
    # OSError on an optional git file or a worktree entry (2), the git-file loop's `continue` (staged: no index, fresh
    # logs/HEAD), a directory transcript, and the walk's `onerror` call site. Not mutated: the WALK's
    # `except FileNotFoundError: continue` (a file that vanishes between listing and lstat), which no case can stage.
    # r2 fold -> 63: the activity signal is a FINGERPRINT of the observation, not its newest time. One retired with
    # the code it mutated (an mtime compared with now); eleven added: only the newest time compared again, an
    # entry's size and its time each left out, the fingerprint's order-independence, the default clock (wall
    # again; never advancing), elapsed time read from the wall clock in the loop, the report dated by the elapsed
    # clock, a ValueError and an unanticipated OSError each ending the poll for every builder, and the fstat's
    # verdict on a non-regular `.git` dropped. Re-anchored, same intent: the `.git` open made blocking again, a
    # `.git` that cannot be opened taken as the git directory. Not mutated: `GITFILE_MAX` (a read bound no case
    # can observe short of a 64 KiB pointer file) and the walk's vanished-file `continue`, as before.
    # r3 fold (Phase 6, `docs/reviews/architecture-review-2026-11-16-agent-watchdog.md`) -> 70: the entry is a
    # three-field `Entry` with no `kind`, witnessed by ONE class case over an independent literal of its fields.
    # Seven added: the name left out (R3m1), a tree name its basename only, its directory only, a clock mixed into
    # the fingerprint (the identity row), a fourth field with no witness, the walk following symlinks (R3m2) and
    # the re-arm command unquoted (R3m3). Re-anchored, same intent: HEAD left out, size and time left out, only the
    # newest time compared (`e.mtime_ns`, was `e[2]`), the re-arm listing the quiet. Not mutated: a GIT entry's
    # name made a constant -- unseen only when `index` and `logs/HEAD` exchange their exact time and size between
    # two polls, which no git operation does, so the class case cannot witness it.
    # ⟳ 2026-11-20, backlog #672: 70 -> 73, none retired. Three new: newest_change_ns returning the OLDEST time,
    # QUIET_MIN drifting from the checklist's armed window, a missing worktree read as time 0 instead of CANNOT RUN.
    # ⟳ 2026-12-06, backlog #848: 73 -> 87, none retired. Fourteen new, over inflight_builders / git_dirty /
    # ledger_builders / --from-ledger: uncommitted changes ignored, the window's edge, a clean quiet worktree in
    # flight, a gone worktree kept, an entry with no id kept, past-deadline and NOT READ builders dropped, a failing
    # git read as clean, untracked files ignored, an unread ledger line not a problem, a relative worktree read
    # against the cwd, --from-ledger over an unread ledger / with nothing to watch / with a repeated name.
    # backlog #848 r1 fold (2026-12-06): 87 -> 105 (+18; seven re-bound). M2 the stale-dirty bound (none / not
    # inclusive); H4 one deadline (an entry past it walked, discovery after it / with the full timeout, git status
    # unclamped, a walk ignoring it); the heartbeat read (future fresh, stale, dead pid, any window, pid not its
    # file name, watches not realpaths) and written (never removed, written once); H2 no re-read / mid-run
    # unreadable ignored; the not-written warning repeating.
    # backlog #848 r2 fold (2026-12-06): 105 -> 122 (+17; five re-bound: the walk's per-file deadline, the skew's
    # lower bound, staleness, identity in place of liveness, pid vs file name). H1 the skew any size, the uid not
    # filtered, any argv naming the script, the self-test a watchdog, a directly executed script missed, any pid
    # passed to ps; H2 a blocking open, any file type read, an oversize beat parsed, the scan admitting any entry
    # type / not capped, the heartbeat deadline ignored, the walk checking only per directory; M1 a worktree-less
    # entry skipped / named only before the deadline / agents dropped by ledger_builders; M2 a moved worktree kept.
    # backlog #848 Phase 6 build (2026-12-07): 122 -> 131 (-5 +14; four re-bound). The `ps` identity rows go with the
    # code they mutated; the lock: the probe LOCK_EX / acquiring read as held / any OSError held / a symlink followed /
    # any file type; held never asked / probed under a fixed name; the deadline checked once; the watchdog taking no
    # lock / a SHARED one / never removing it / never re-taking a gone one / writing a beat without it / an
    # inheritable descriptor. Re-bound: a dead pid's beat covers (lock file merely present), the beat never removed,
    # any file type read (the shared open helper), the read ignoring its deadline (renamed case).
    # backlog #848 r4 fold R4-1 (2026-12-07): 131 -> 133 (+2). A reused pid: the stale <pid>.json not removed before
    # the lock is taken; a failure removing it swallowed and the lock taken anyway.
    # backlog #848 r5 fold R5-BLOCKER1 (2026-12-07): 133 -> 135 (+2; four re-bound). The reader reading the heartbeat
    # BEFORE probing the lock; a non-ASCII digit stem scanned (int() would raise). Re-bound to the probe-first loop:
    # a dead pid's heartbeat covers, the pid/name match dropped, held never asked, probed under a fixed name.
    "scripts/agent-watchdog.py": 168,  # 167 -> 168 (r2 fold: the window is not rounded); 2026-12-31 backlog #1133 r1 fold: 161 -> 167 - 6 added: what the by-name command leaves out is named, read back by the parser; 3 re-bound. 158 -> 161 (backlog #1133: the by-name command printed on a ledger fault); 156 -> 158 (backlog #1128: a read cut off by its deadline, and a folder that cannot be listed, are CANNOT RUN); backlog #865 (2026-12-08): 135 -> 143 (+8 sweep), -> 147 (+4 r1 fold), -> 151 (r2 fold: -3 cursor/r1-L1, +7), -> 153 (12-08 landing: +2, the pid_alive and sweep_rng seams check-fixture-variation found unvaried), -> 156 (backlog #874: +3, L2 bool, L3 EPERM, L4 rng)
    # The publishability scan (marketplace-inventory plan Tasks 8-12, spec §5). Pinned in the commit that creates it
    # (Task 8, 2026-11-17): 17 — the file set (emptied, substituted member, count, symlinks, undeclared, coordinates,
    # absent file, outside the repository), the CANNOT RUN entry's shape, measured_at, and the CLI's exits.
    # ⟳ Task 9 (2026-11-17): 17 → 57 — detector 1: +12 the derived vocabulary, +4 term matching, +21 the
    # dependency/mention judgement, +3 the finding/mention rows and their ids.
    # ⟳ Task 10 (2026-11-17): 57 → 81 — +15 detector 2 (the package's set, cwd-relative and its fix, outside-set,
    # shell comments, rooted paths, workflows, Python loads), +9 detector 3 (no-self-test, no-user-doc, the roles).
    # ⟳ Task 11 (2026-11-17): 81 → 108 — +18 detector 4 (the dated tool list and its refusals, guard names, doc paths
    # and the package's set, the finding/mention split, the row), +9 detector 5 (the four sentence shapes, Markdown
    # only, a skill of the same package, the row).
    # ⟳ Task 12 (2026-11-17): 108 → 145 — +21 detector 6 (imports and the package's set, the program a runner or a
    # shell line names, environment reads, the row), +15 detector 7 (the stanza, production callers, the declaration
    # and where it may stand, the roles and files asked), +1 the line splitter (a form feed starts no line).
    # ⟳ review r1 fold (2026-11-17): 145 → 148 — +1 a None default is no working default (XM1), +1 a missing file a
    # runner names is outside-set (XM2), +1 "use"/"call"/"invoke" instruct (XM3); three anchors rebound in place.
    # ⟳ review r2 fold (2026-11-17): 148 → 154 — +1 a None through `or` is no fallback, +2 detector 2 (a `./` runner
    # target normalised; an unread load is a finding), +3 detector 4 (a colon-introduced list item, an untagged
    # block, the imperative the introduction must hold); five anchors rebound in place.
    # ⟳ review r3 fold (2026-11-17): 154 → 158 — +1 an `or` of None operands, +3 detector 4 (blank lines inside a
    # list, an earlier list ends the introduction, a negated verb); three anchors rebound in place.
    # ⟳ Task 16 (2026-11-21): 158 → 175 — +12 detector 2 install-root (the call site, installed coordinates, the
    # .parent / parents[k] / dirname levels, the join and its literal names, the shipped filter, the depth, the
    # binding and inner-path skips), +5 the Markdown read/follow references (the clause, the verb, ../ resolution,
    # docs/ left to detector 4, one finding per target per line). Experiment failures S1 and S3.
    # ⟳ Task 16 review r1 fold (2026-11-21): 175 → 226 — four anchors rebound in place (the name lookup, the
    # placed depth, the longer-path and binding skips); +51: detector 2 scopes (function/lambda/comprehension/class,
    # parameters, global/nonlocal, except-as, import, def, annotation, disagreeing stores, the provisional memo),
    # the `..` climb and absolute part, the inert uses (comparison, f-string, str(), print/relpath, relative_to
    # either side, existence tests of the root only), the class-body and globals() bindings, `x.resolve()`;
    # detector 6 home-path guards (B1: the guard, raise/exit/return, the existence forms, every HOME producer, the
    # first-store rule); detector 4 section openers (M1: the exact span, the heading, the body bound, the acting
    # verbs); the invocation/read shared dedup (m6). ⟳ 2026-11-23 option 1 (owner): 228 -> 232 — a stop below the
    # install depth is NOT JUDGED (dropped / a named part / beside a judged line / emitted under the judged kind).
    "scripts/check-publishability.py": 257,  # 2026-12-24 256 -> 257 (build-review-lows r1 CL-2: the reason about what sessions list is back); 2026-12-24 253 -> 256 (backlog #930: the refresh advice drops the second block; strict decoding; stderr read as the answer); 2026-12-10 244 -> 253 (backlog #895 r1 fold: one version header above the names, length limits, the missing interpreter); 2026-12-10 233 -> 244 (backlog #895: the tool list's age, one per rule); 232 -> 233 (backlog #798: a raise's message keeps the got-delimiter unbroken; killed by the new case)
    # 2026-12-04, side job transcript-page: the explainer server's /transcripts page arrives WITH its manifest —
    # escaping, the days bound, the per-record cut, CANNOT RUN, the git-ignore refusal and its marker scope,
    # the failure banner's set/clear/show, the built stamp, and one-build-at-a-time.
    # ⟳ 13 -> 39 in the round-1 fold: the 26 lines the fold added (the marked sanitiser and URL allow-list, the CSP and
    # its nonce, the refresh Origin rule, output confined to the ignored cache and failing closed, per-session sections,
    # teammate messages, skipped files), each killed by a case seen red by hand first.
    # ⟳ 39 -> 42 in the round-2 fold (R2-CX-H1): the CSP's img-src 'self', and an image keeping its URL only on this
    # origin and only as http(s) — each killed by a case seen red by hand first.
    # ⟳ 42 -> 44 in the round-3 fold (R3-CL-H1): the DNS-prefetch-off meta first in <head>, and the same header on the
    # page response — each killed by a case seen red first.
    # ⟳ 70 -> 78 in the backlog #967 S1 round-1 fold: the lossless key (Codex M1), the prompt's lossy-safe encoding
    # and the kill-and-reap on ANY exception, kept re-raised (Claude M1, two), a non-zero exit refusing a success
    # (Codex M2), the exited-but-held-open reason (Claude L3), `_utc`'s own body (L1), the no-letter title (Claude L2)
    # — each killed by its named case, seen red first.
    # ⟳ 78 -> 81 in the S1 round-2 fold: a natural exit between the timeout's poll and its kill, and the kill's own
    # SIGKILL never counted as one (R2-CX-L1); the blank rule is punctuation/spaces only, so an emoji title is kept
    # (R2-CX-L2) — each killed by its named case, seen red first.
    # ⟳ 81 -> 84 in the S1 round-3 fold (Claude L1): an inherited SIGCHLD = SIG_IGN detected, its untrustworthy
    # returncode never deciding the reason, and the test not inverted — killed by 2.14 (two) and 2.3, 2.14 seen red first.
    # ⟳ 84 -> 78 in the S1 Phase 6 fold on titles-call (architecture-review-2026-12-15-titles-call.md): the timeout has
    # ONE sentence and the handler reads no process state, so the six entries that guarded the exit classification are
    # RETIRED WITH IT (the exited-but-held-open reason, both r2 entries, all three r3 entries); "only a timeout kills
    # and reaps" re-bound to `except BaseException as exc:` + `p.kill()`, killed by 2.9 on a scratch copy, seen red.
    # 2026-12-15, backlog #967 S2 Task 4: +38 — the title pass as ONE child process (its final save and a failed
    # save said, the switch FILE, the cache's load/prune/`last`, the lifetime lock, its own-group refusal, the
    # saves as it goes, who may start a pass, the 409 busy, --title-rounds, end_pass's repeated kill and its two
    # /proc scans, read_pass's grace, cap and limit, pass_note) — each run by hand on a scratch copy and seen red
    # via its named case (the full suite is over the 10-minute local budget); "a good refresh does not clear the
    # failure" re-bound to `build(days, report=report)`.
    # 2026-12-15, backlog #967 S2 Task 5: +9 — the fold line and the gist (the model's title and the gist escaped,
    # the gist never through md(), the message shown under a title, the failed and pending marks, the blank-message
    # title, the titling-off header, the busy label) — each seen red on a scratch copy via its named case; "the
    # section title is no longer escaped" re-bound to `section_head`'s `return html.escape(head), ...`.
    # 2026-12-24, backlog #974: +4 — a held page refused before the pass, a build taken during the pass waited for,
    # the 409 after a pass saying what it made and never that it is shown (4.26-4.28) — each seen red by hand on a
    # scratch copy via its named case; "the busy check is dropped" re-bound to the acquire with a timeout.
    # 2026-12-24, backlog #975: +1 — the child's cut-off sent as a wall-clock time again (P28), seen red by hand on a
    # scratch copy; the entries on the cut-off (P20, P25, 4.25) re-bound to `child_span` and `--title-span`.
    # 2026-12-24, round-1 fold: +6 — the one account of a pass whose page was not rebuilt (given by the 500 too, true for
    # a pass that made none or failed, its note, the failed ones called again: 4.29, 4.30) and the button's longer
    # wait (5.11) — each seen red by hand on a scratch copy via its named case; the 409's two entries re-bound.
    # 2026-12-24, the redesign of what a Refresh says: 156 - 2 + 4 — retired with the sentences they bound: kept titles
    # for a pass that made none, and the failed ones still due. New: the account says the page was not rebuilt (4.29), a
    # cache that cannot be written costs no call (4.31), a read that raises is a failed pass (4.32), the button shows
    # the error's text (5.12) — each seen red by hand on a scratch copy via its named case; the 409's, the failed
    # pass's and the note's entries re-bound.
    "scripts/transcript_browser.py": 183,  # 182 -> 183 (backlog #1153); 163 -> 182 (backlog #1060)
    # 2026-12-15, backlog #471 S1 Task 1: the four values, the word map, the first-word skip, the four owner
    # reasons and the one-statement walker — each killed by its named case.
    # Task 2 adds 7 (15): the owner list's item proposal and sort, the ask's table and its entries, the row index's
    # repeated-number refusal, the ask's no-overwrite, and the item flag read over every reason.
    # ⟳ 15 -> 28 in the round-1 fold: NEEDS_YOU's value, the word map's FILED, the walker's suite-name prefix, a
    # parked or needs-you value beside a tick, counts and the sort under the LAST reason, the ask's size cap, the
    # status head's cut, and the owner list's refusals (an unread line, a failed rev-parse, rows that do not
    # reconcile) and its +dirty label (R1-CL-L5) — each killed by its named case (R3-CL-L3 recorded the gap).
    # ⟳ 28 -> 30 in the round-2 fold: a backlog HEAD does not hold (untracked or git-ignored) is labelled +dirty
    # (R2-CX-L1), and bytes that are not UTF-8 are refused (R2-CX-L2) — each killed by its named case, seen red first.
    # ⟳ 30 -> 31 in S2 (Phase 6, architecture-review-2026-12-15-backlog-status-owner-list.md): the two +dirty label
    # mutations are REPLACED by three for the new rule — the count read from the working tree, the file read at a
    # second resolution of HEAD, and a commit holding no backlog not refused by name — each killed by its named case.
    # ⟳ 31 -> 62 in S2 Task 3 (the pending set, the migration, the answer and the gate): the plan's 31 entries
    # (Step 4 of docs/superpowers/plans/2026-12-13-backlog-status-facet.md, which counted from 15 and so said 46),
    # each killed by its named case 3.1-3.31.
    # ⟳ 2026-12-15, backlog #471 S2 Task 5: 62 -> 64. two new — the probe's pins overriding an explicit binding (5.18), the probe's copy command writing its record to RECORD_PATH (5.19). One re-bound to the moved no-record default, same intent.
    # ⟳ 2026-12-15, backlog #471 S2 Task 6: 64 -> 62. the strict probe is deleted with its copy command, so its two
    # entries (5.18, 5.19) go with it. The plan says 46 (48 - 2); it counted from Task 3's planned 46, not the 64 built.
    # ⟳ 2026-12-15, status-s2 r1 fold: 62 -> 66. four new — verify never comparing the pending set to the rows the
    # migration gives a reason, each direction of that comparison dropped, and a second rule (unmapped only) in place
    # of `reasons` (Codex High); each killed by case 3.32.
    # ⟳ 2026-12-17, S2a: 66 -> 67. the ask's quoted Status cell drawn bare instead of as inline code (a row's own
    # bare `#22` then reads as a reference the ask makes); killed by the case that runs check-reference-namespace on it.
    # ⟳ 2026-12-17, S2a r2 fold: 76 -> 92. sixteen new — the later answer line winning per field (R2-CX-H1), every
    # line not read reported rather than dropped (malformed, indented, fenced, and apply's NOT READ lines), the Item's
    # own Other, the re-apply of a changed answer never over a later edit, and the closed-early report plus the
    # follow-up ask's name and its never-ask-twice guard (R2-CX-M2).
    # ⟳ 2026-12-17, S2a Phase 6 fold: 92 -> 98. 16 bound to deleted code (applied_state, reanswer_line, the re-apply
    # branch) out; 22 on row_states' branches, the ready rule, apply writing only ready rows, rederive and closed_early in.
    # ⟳ 2026-12-17, S2a plain-B retreat (Codex r4 HIGH): 98 -> 97. 4 bound to deleted code (rederive, the decided
    # report's unwritten latest answer) out; 3 in — `--apply --base` refused, the decided report saying only what the
    # row reads, the gate's red sentence carrying the written recovery.
    # ⟳ 2026-12-17, S2a r5 fold (C5-1 BLOCKER, C5-3): 97 -> 100. 3 in — `recover` restoring the whole file and record,
    # `recover` putting back the base's asks, the decided-set sentence losing its deleted-row instruction.
    # ⟳ 2026-12-17, S2a r6 fold (R6-1, R6-2 BLOCKERs): 100 -> 102. 2 in — the written recovery losing its clause that a
    # hand edit on a named row must be copied and made again, the gate naming the old deciding ask over a later one.
    # ⟳ 2026-12-18, backlog #994 per-row hold-back at --apply: 102 -> 109. 7 in — apply writing a held row, --apply
    # exiting 0 after a hold, the hold's scope (gone/decided rows), the three unread recorders, the later-line clear.
    # ⟳ 2026-12-19, explain wave 2 Task 5b (the vocabulary gets a module of its own): 109 -> 107. 7 out, MOVED to
    # `backlog_vocab.json` with their text (the fifth value, NEEDS_YOU, the repeated key, `norm_ask_path`, the record
    # path from the current directory, the canonical-path check, no record -> {}); 5 in — `PENDING` taken by value,
    # case 1.2 skipping the old owner, `_apply_cli` rebinding only its own root, the `__setattr__` refusal dropped,
    # `classify` reading a from-imported `STATUSES`; 4 re-bound to `_V.<NAME>`, same intent.
    # ⟳ 2026-12-19, explain wave 2 Task 5b r1 fold: 107 -> 108. 1 in — the `__delattr__` refusal dropped (CX-M1 /
    # CL-L1), killed by hand by its named case on a copy.
    # ⟳ 2026-12-24, backlog #995 (a number of thousands of digits): 108 -> 112. 4 in — the two answer patterns
    # unbounded, a too-long row number handed to `int()`, `classify_rows` leaving one to the parser.
    # ⟳ 2026-12-24, backlog #990 (a row with too few cells): 112 -> 115. 3 in — `_now` raising on such a line, one with
    # its pin read as ready, the parser's ShapeError a traceback; two anchors re-bound, same intent.
    # ⟳ 2026-12-24, backlog #965 (1): 115 -> 116. 1 in — a git read that fails under a readable commit is "no record".
    # ⟳ 2026-12-24, checker-lows r1 fold (CX-1): 116 -> 119. 3 in — leading zeros counted as digits by either answer
    # pattern, or stripped by the row reader before it counts (r2 fold); three anchors re-bound, same intent.
    # 2026-12-30, backlog #1115 cut 3: 119 -> 120. 1 in — the classifier reading the project's own pending set.
    "scripts/backlog_status.py": 120,
    # 2026-12-19, explain wave 2 Task 5b: the status vocabulary's own module — the seven entries moved from
    # `backlog_status.json` with their text, and the `sys.modules` alias dropped (its `__main__` case).
    # 2026-12-30, backlog #1115 cut 3: 8 -> 11. 3 in — the pending rows of a present record ignored, a link that
    # leads nowhere and a folder read as no record; the entry for an absent record inverted, since no record now means no pending row.
    "scripts/backlog_vocab.py": 11,
    # 2026-12-17, backlog #471 S2a: the walkthrough page generator for the status ask — eight guards (an unregistered
    # ask, a row that left the pending set, an older ask's listed filter, the Item card condition, an answer drawn,
    # the reason sentence refusal, the group order, the walks declaration).
    # ⟳ 2026-12-17, S2a r2 fold: 19 -> 26. seven new — the changed-from note, the Item Other on its own card, the
    # applied card reading the row's CURRENT line (R2-CX-M3), the closed-early banner, the lines-not-read box, and a
    # row a follow-up ask decided or still lists.
    # ⟳ 2026-12-17, S2a Phase 6 fold: 26 -> 21. 12 bound to deleted code (the applied states, changed_note, gather's
    # raises) out; 7 on the closed-state card, the decided card reading the row, the answered count and the closed group.
    # ⟳ 2026-12-17, S2a plain-B retreat: 21 -> 20. 2 bound to deleted code (the decided card's unwritten latest answer,
    # the off-record wording) out; 1 in — a decided card drawn as the full card instead of "decided; reads X" alone.
    "scripts/gen-status-ask-page.py": 20,
    # 2026-12-24, backlog #954: the Post-Plan Gate marker's finished-plan rule: 68 on the marker's lines, the record, the
    # header read whole, the ids, the open work, the newer rounds and the reads of git and disk; and 23 on the clauses of
    # the two hooks, each through one row of the suite's `_HOOK_CLAUSES`.
    # ⟳ 2026-12-24, redesign r1 fold: 78 -> 91. 13 in: the five weakenings that stayed green (CL-1), a file off the
    # round pattern, replacement refs, an object that is no file (2), and four clauses of the refusal text.
    # ⟳ 2026-12-24, redesign r2 fold: 91 -> 105. 14 in: a file off the round pattern (4: its name, its folder, its
    # header's number, and none), the last of several candidates, the ref by its exact name (2), the closing fence's line,
    # a file name that is not UTF-8 (3), the reason of a round that cannot be placed, and two clauses of the refusal text.
    # ⟳ 2026-12-24, redesign r3 fold: 105 -> 110. 5 in, each a weakening that stayed green in round 3: the plan read in
    # the main checkout, two copies of one plan judged as one, a filter on the rounds' file names (2), one skill name.
    # 2026-12-28, backlog #1049: 110 -> 120 (one weakening for each clause that refuses a call the hook cannot judge).
    # 2026-12-31, backlog #1056: 120 -> 134 (the hook that arms skips a draft; 13 on which plan a bad record refuses).
    "scripts/check-plan-gate-marker.py": 134,
}
