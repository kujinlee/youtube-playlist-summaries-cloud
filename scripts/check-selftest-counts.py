#!/usr/bin/env python3
"""Every declared `--self-test` case count is checked by an OUTSIDE observer.

WHY THIS EXISTS (backlog #69)
------------------------------
`check-plan-code.py` ends its suite with `return _drift_rc(__doc__, ok, fail)` — the docstring's
declared count is compared against the number of cases that actually ran. Replacing that line with
`return 1 if fail else 0` deletes the check and **nothing notices**, because observing it requires
observing the suite's own exit code from inside the suite.

That is not a false green: the counts are correct today. The gap is that the guard's own REMOVAL is
invisible. Round 5 had already lifted `count_drift` to module level so cases could reach it, and
three cases do — but the CALL inherited the blind spot the inline version had. A fix that corrects
the verdict without covering the mechanism.

So this runs each `--self-test` as a SUBPROCESS and compares what it printed with what its docstring
declares. Same shape as `scripts/check-test-counts.py`, which does exactly this for the jest suite,
and for the same reason: a number a program reports about itself is not evidence.

⚠ IT CHECKS ITSELF. This script is in `POPULATION`, so its own declared count is verified by the
same external run. That is the whole point — the thing that could not be self-checked now has an
outside observer, including for the observer.

ONE CONVENTION, NOT A SECOND ONE
---------------------------------
The declaration form `--self-test  # N cases` and the regex that reads it ALREADY EXIST, in
`check-plan-code.count_drift`. This imports that function rather than re-implementing the rule.
This project has measured what a second implementation of one rule does: it drifts, and the two
copies then disagree about a live page. Re-deriving the regex here would be that defect on purpose.

WHAT IS IN SCOPE, MEASURED NOT GUESSED
---------------------------------------
38 scripts under `scripts/` accept `--self-test`; only **8** declared a count in the canonical form
before this one existed (measured 2026-09-01), and this script is the ninth. Declaring is voluntary
— a script that never claimed a number is not lying — so the population is PINNED rather than
derived, and the ratchet runs both ways:

  * a pinned script stops declaring   -> FAIL. Coverage cannot shrink by deleting a claim.
  * a script declares but is unpinned -> FAIL. A new declaration cannot arrive unmeasured.

HOME IS REDIRECTED FOR EVERY CHILD, AND THAT IS STRUCTURAL
-----------------------------------------------------------
Six delivered scripts resolve `pathlib.Path.home()` at MODULE level, so under the real home their
constants name the reader's LIVE pages under `~/explainers/`. `check-plan-code.child_env` exists
because that hazard has already fired once — a destructive mutation was promoted without the
redirect. A new spawner inherits none of that protection unless it asks for it, which is exactly how
the first incident happened. So this imports `child_env` too, rather than trusting that the eight
scripts it runs happen not to write today.

FAILS IF
--------
  * a declared count disagrees with the count the suite printed;
  * a pinned script no longer declares a count, or an unpinned script starts to;
  * a child suite exits non-zero (its own cases are red — the count means nothing);
  * a child prints no parseable `N/M … passed` line  -> exit 2, CANNOT RUN, never a pass;
  * a child times out (its whole process group is killed, or the line says a process in it refused), is killed by a signal even after
    printing a passing count, or the check of one crashes inside the pool -> exit 2, CANNOT RUN;
    the red suites are still printed alongside;
  * a package in `NODE_PACKAGES` is missing from `node_modules` (a fresh worktree, an empty or partial
    `node_modules`; backlog #869) -> the suites in `NODE_SUITES` are NOT RUN, by name, the reason naming
    each missing package, and exit 2; every other suite still runs and keeps its verdict, so a red Python
    suite is still printed. A node suite run without its packages reads RED, which accused healthy suites;
  * a pinned suite's source carries the node marker and is in neither `NODE_SUITES` nor `NODE_BINARY_ONLY`,
    is in both, or is listed in `NODE_BINARY_ONLY` but no longer carries it (the NODE_SUITES drift case, in the
    self-test). It checks the PARTITION only: a real node suite misfiled in `NODE_BINARY_ONLY` passes every case,
    and reads RED (never green) on a checkout without `node_modules` — see the STATED BOUND at `NODE_SUITES`.

SCOPED MODE — THE LOCAL GATE (backlog #402)
--------------------------------------------
The full run starts every pinned suite, about 351 s under load. Agents ran it 366 times locally in
eight days, while CI runs it on every PR anyway. So locally the gate is SCOPED:

  * `--only <script>…` checks the named pinned suites. A name not in POPULATION is an ERROR (rc 2),
    never skipped: a typo that checks nothing would read as a pass.
  * `--changed [--base origin/master]` checks the suites the branch can have moved: the files in
    `git diff --name-only <base>...HEAD`, plus uncommitted and untracked edits (a local gate runs
    before the commit as often as after it), CLOSED, to a fixed point, over a dependency rule — a script is reached
    when its CODE imports a reached module by name, or a non-docstring string constant in it holds a
    reached file's basename; a rename counts BOTH names (how `spec_from_file_location(SCRIPTS / "check-plan-code.py")`,
    `LAUNCHER_REL` and every `docs/…` path constant name what they read). Read with `ast`, so a
    comment or a docstring mentioning a file is not a dependency; a string in an error message is,
    which over-selects — the safe direction. A dependency built at runtime from pieces is NOT seen.
  * an empty scope prints `nothing to check` and exits 0 — said, never a silent pass.
  * the POPULATION ratchet is never scoped: it only parses, so it always covers every script.

The unscoped run stays CI's (`.github/workflows/ci.yml`), unchanged.

THE SUITES RUN IN A POOL (backlog #487)
----------------------------------------
Measured on docs-only CI runs, the serial loop took 167 s and 197 s of a 6–7 min `verify` job. The
suites are independent subprocesses, so `--jobs N` (default 4, capped at the host's cores) runs them
at once. It still RE-RUNS every suite — reusing `verify`'s results would cost the independence this
script exists for (backlog #69). Each suite gets its OWN temp HOME, the report is in name order
whatever finished first, and a worker that raises or a suite that times out is CANNOT RUN.

A HUNG SUITE IS NAMED BEFORE THE REPORT (backlog #802)
-------------------------------------------------------
Each suite may take 600 s and CI's step cap is 15 min, so a suite that hangs late is killed with the
whole run before it has a verdict. So every `HEARTBEAT` seconds one stderr line names the suites in
flight, oldest first: `still running: check-x.py (212 s), check-y.py (3 s)`. In a killed log, the last
such line names what was running then, and a suite that had already timed out is in the earlier
lines, aged up to 600 s. A run shorter than one heartbeat prints none.
⚠ STATED BOUNDS: a suite that starts after the last heartbeat before the kill is not named. If stderr's reader
has GONE, a green run that printed a heartbeat exits 120 (Python's failed flush at exit): a false red, and CI
sends both streams to one log. If stderr is FULL and never read, `run_suites` still returns after
`HEARTBEAT_JOIN`, but the process does not end: Python's flush at exit waits for a reader.

A SUITE THAT DOES NOT PASS SHOWS WHAT IT PRINTED (backlog #1029)
----------------------------------------------------------------
Under its line: its stdout and its stderr, each labelled: whole up to 200,000 characters, else its end, with how many
characters are not shown. The count is of what the suite printed; what is SHOWN is changed in three ways, so that GitHub's
runner obeys no workflow command in it (backlog #1033): each line starts with a `| `, each line end (a carriage return is
one) is shown as a line break, and `##[` is shown as `##[\\`. One sentence in the report says the last two. Every other
text the report prints and did not write itself, a file's name or an exception's text, is shown the same way.
No line is chosen, because every rule that chose lines hid a cause
(`docs/reviews/architecture-review-2026-12-23-fix-1029-evidence.md`). In CI the `verify` job stops at this step, so the
suite's own step never runs, and the bare "exited 1" was the only trace (PR #795). EVERY verdict on a suite that ran
carries this, a wrong or unread count included; a suite whose count agrees shows nothing.
⚠ STATED BOUNDS: text before the last 200,000 characters of a stream is not shown. On a timeout, what the suite had not
flushed is lost, and what it flushes after SIGTERM is not shown; and a suite that had closed BOTH its streams and then
hung is reported as having printed nothing, whatever it had flushed. That a stream did not end with a line end is not said,
and a byte that is no UTF-8 is shown and counted as U+FFFD. What `argparse` or a Python traceback prints is not this
report's and is not changed. Nothing is redacted, so a red suite that prints its
environment (`PATH`, say) puts it in this log, as running that suite does.

Usage:
    python3 scripts/check-selftest-counts.py                       # every pinned suite (CI)
    python3 scripts/check-selftest-counts.py --changed             # the local gate
    python3 scripts/check-selftest-counts.py --changed --base <ref>
    python3 scripts/check-selftest-counts.py --only check-run-hook.py fixture_git.py
    python3 scripts/check-selftest-counts.py --jobs 1                # serially
    python3 scripts/check-selftest-counts.py --self-test  # 135 cases
"""
from __future__ import annotations

import argparse
import ast
import concurrent.futures
import importlib.util
import os
import re
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"

# MEASURED 2026-09-01: of 38 scripts accepting --self-test, 8 declared a count canonically; this
# file is the ninth, so the set below is 10. Pinned, not derived — see the docstring. Add a name
# here when a script starts declaring, or the run fails naming it.
#
# ⚠ FIVE OF THESE WERE STALE ON THE FIRST RUN, which is the debt backlog #69 predicted:
# check-anchors 14->15, check-test-counts 12->27, explainer-serve 47->71, gen-goals-page 16->15,
# page_chrome 35->47. Corrected in the same commit. `dev-process.md`'s eight quoted counts were
# separately verified against the real suites and were all ACCURATE — including the two that print
# no total at all, whose case lines were counted by hand (10 and 11).
POPULATION: frozenset[str] = frozenset({
    # 2026-12-15, backlog #471 S1: the status facet's vocabulary and one-time classifier, pinned in the branch
    # that creates it (a library, not a `check-*` guard).
    "backlog_status.py",
    # 2026-12-19, explain wave 2 Task 5b: the status vocabulary, split from backlog_status.py, pinned in the branch
    # that creates it (a library, not a `check-*` guard).
    "backlog_vocab.py",
    # 2026-12-04, side job transcript-page: the /transcripts page builder, pinned in the branch that creates it.
    "transcript_browser.py",
    # 2026-12-25, backlog #823: the runner of a self-test's parallel parts, pinned in the branch that creates it (a
    # library, not a `check-*` guard).
    "suite_parts.py",
    # 2026-12-03, backlog #481 (build r1 H2): the early-stop reporter, pinned in the branch that creates it.
    "suite_stop.py",
    # ⟳ 2026-11-16, backlog #657: pinned in the commit that creates it (the agent watchdog; not a `check-*` guard).
    "agent-watchdog.py",
    # ⟳ 2026-11-14, backlog #588 r1: its suite went 16 → 26 in the fold that added the identity and
    # exact-label rules, so its declared count gets a reader in that same commit.
    "sweep-costs.py",
    # ⟳ 2026-11-13, backlog #625: pinned in the commit that creates it (the Ask answerer).
    "ask_answerer.py",
    # ⟳ 2026-11-15, marketplace-inventory plan Task 2: pinned in the commit that creates it (the isolation tool).
    "mkt_isolate.py",
    # 2026-11-19, marketplace-inventory plan Task 13: pinned in the commit that creates it (the seeded repository).
    "mkt_seed_repo.py",
    # 2026-11-22, marketplace-inventory plan Task 18: pinned in the commit that creates it (the shipped-corpus build).
    "build-shipped-corpus.py",
    # 2026-11-22, marketplace-inventory plan Task 19: pinned in the commit that creates it (the inventory guard).
    "check-inventory.py",
    # ⟳ 2026-11-15, marketplace-inventory plan Task 3: pinned in the commit that creates it (the staging tool). Its
    # one live case (`claude plugin validate`) is tallied apart from the N/N line, so the count is CI's count too.
    "mkt_stage.py",
    # ⟳ 2026-11-16, marketplace-inventory plan Task 5: pinned in the commit that creates it (the component map check).
    "check-shipping-sets.py",
    # 2026-11-30, explain wave 1 plan Task 1 (backlog #762): pinned in the commit that creates it (the wave-1 targets).
    "check-explain-waves.py",
    # 2026-11-30, explain wave 1 plan Task 5 (backlog #762): pinned in the commit that creates it (the regen hook's cases).
    "check-regen-features-hook.py",
    # 2026-12-22, explain wave 2 plan Task 14 (spec §8 Q6-B): pinned in the commit that creates it (the backlog regen
    # hook's cases, moved out of gen-backlog-page's suite).
    "check-regen-backlog-hook.py",
    # 2026-12-09, explain wave 2 plan Task 4 (backlog #788): pinned in the commit that creates it (the spend-log checker).
    "check-spend-log.py",
    # 2026-12-10, comprehensibility suite plan Task 11 (backlog #479): pinned in the commit that creates it (the page-type gate).
    "check-page-types.py",
    # 2026-12-14, backlog #814: pinned in the commit that creates it (the explainer inventory check).
    "check-explainer-inventory.py",
    # ⟳ 2026-11-17, marketplace-inventory plan Task 8: pinned in the commit that creates it (the publishability scan).
    "check-publishability.py",
    # ⟳ 2026-11-12, backlog #586 slice 2: pinned in the commit that creates it (a library, no caller yet).
    "strace_reads.py",
    # ⟳ 2026-10-16, pinned in the commit that creates it. Its suite went 23 → 25 → 27 → 30
    # while it was being written — twice because a mutation proved a case was missing — so a
    # docstring count with no reader would have been wrong three times in one hour. ⚠ Backlog
    # #291's branch shipped exactly this defect (`check-doc-citations.py` declared a count and
    # was absent here), which is why this entry lands with the guard rather than after it.
    "check-claim-propagation.py",
    # ⟳ 2026-10-07: gained a `--self-test`, so its declared count needs a reader.
    "codex-frontier-model.py",
    # ⟳ 2026-10-31: pinned in the commit that creates it (the review-round cap's Claude verdict).
    "record-review-verdict.py",
    # ⟳ 2026-10-02, ADR-0014's rule D2: pinned in the commit that creates it. Its suite went
    # 46 → 73 → 74 → 76 → 79 while it was being written, each step for a real reason, so a
    # docstring count nothing verifies would have been wrong four times in one evening.
    "check-main-drivable.py",
    # ⟳ 2026-10-26 (backlog #251): pinned in the commit that creates it.
    "check-diff-coverage.py",
    # ⟳ 2026-10-26 (backlog #362): pinned in the commit that creates it.
    "session-state.py",
    # ⟳ 2026-10-28 (backlog #361): pinned in the commit that creates it.
    "compaction-state.py",
    # ⟳ 2026-11-04 (PR #496 r2 X1): the sweep-red alert helper, pinned in the commit that creates it.
    "sweep-red-alert.py",
    # ⟳ 2026-12-25 (backlog #1070): the nightly sweep's starter, pinned in the commit that creates it.
    "start-full-sweep.py",
    # 2026-12-31 (backlog #1042): the session skill report, pinned in the commit that gives it a self-test.
    "session-skill-report.py",
    # ⟳ 2026-11-06 (backlog #534): the batch full sweep, pinned in the commit that creates it.
    "batch-ci.py",
    # ⟳ 2026-11-09 (backlog #397): the CI-duration tripwire, pinned in the commit that creates it.
    "ci-durations.py",
    # ⟳ 2026-10-30 (backlog #410): pinned in the commit that creates it.
    "check-stalled-work.py",
    # ⟳ 2026-11-01 (backlog #440): pinned in the commit that creates it.
    "check-compaction-boundary.py",
    # ⟳ 2026-11-01 (backlog #455): pinned in the commit that creates it.
    "check-agent-long-call.py",
    # ⟳ 2026-11-01 (backlog #457): pinned in the commit that creates it.
    "check-agent-large-read.py",
    # ⟳ 2026-11-20 (backlog #685): pinned in the commit that creates it.
    "check-rm-backup.py",
    # ⟳ 2026-12-04 (backlog #811 S1 Task 1): the CI capacity gate, pinned in ddea6b83, a commit AFTER the one that created it.
    "ci-capacity.py",
    # ⟳ 2026-10-26 (backlog #223): pinned in the commit that creates it.
    "check-hook-commands.py",
    # ⟳ 2026-11-16 (the idle-stop guard, owner 02:51): pinned in the commit that creates it.
    "check-idle-stop.py",
    # ⟳ 2026-10-27 (backlog #364): pinned in the commit that creates it.
    "check-run-hook.py",
    # ⟳ 2026-10-27 (backlog #373): the fixture-git guard and its helper, pinned in the commit that creates them.
    "check-fixture-git-isolation.py",
    "fixture_git.py",
    # ⟳ 2026-10-19: pinned in the commit that creates it, because this guard REFUSED it until
    # it was — a declared count with no reader is exactly `a-count-with-no-owner`. Earned:
    # its suite went 16 → 18 → 19 → 24 → 26 → 37 → 39 while being written, each step for a
    # real reason (a surviving mutation, ADR-0014 D2, then five r1 CODEX findings), so an
    # unverified docstring number would have been wrong SIX times in one evening.
    "check-memory-index-budget.py",
    # ⟳ 2026-11-19 (memory hygiene option B, part 1): pinned in the commit that creates it.
    "check-memory-shape.py",
    # ⟳ 2026-10-20: pinned in the commit that creates it, for the reason the two entries above
    # record — this guard REFUSED it otherwise ("declares a case count but is not in POPULATION,
    # so nothing checks it"). Earned the same way: its suite went 13 → 17 → 18 while it was being
    # written, each step forced by another guard rather than chosen — ADR-0014's drivable `main`,
    # then `check-fixture-variation` finding four parameters no case could tell from a constant.
    # A docstring count nothing verified would have been wrong three times in twenty minutes.
    "check-transcript-references.py",
    "check-memory-link.py",
    # ⟳ 2026-11-01 (backlog #438): the per-PR battery runner, pinned in the commit that creates it.
    "gates-for-pr.py",
    # 2026-12-24 (backlog #1024): the before-a-push runner of verify's fast steps, pinned in the commit that creates it.
    "pre-ci-gates.py",
    # ⟳ 2026-10-29 (backlog #393): the plan-leak push gate, pinned in the commit that creates it.
    "check-plan-leak.py",
    # 2026-12-24 (backlog #954): the Post-Plan Gate marker's rule, pinned in the branch that creates it.
    "check-plan-gate-marker.py",
    # ⟳ 2026-11-08 (backlog #428): the push gate's detection, pinned in the commit that creates it.
    "push-command.py",
    # ⟳ 2026-09-29, backlog #191: pinned in the commit that creates `recall-llm.py`. Its own
    # docstring is the only place its case count is stated, and a count nothing verifies is the
    # drift this file exists to refuse — doing that on a brand-new file would be that shape one
    # remove away.
    "recall-llm.py",
    "check-python-pin.py",
"check-backlog-closure.py",   # backlog #98 — the inverted row-vs-git check
    "begin-plan.py",                 # ⟳ 2026-09-04, task #224. Not a `check-*` guard, so the
                                     # ratchet contract's population never sees it — this is the
                                     # only outside observer of its declared count.
    "check-anchors.py",
    # ⟳ 2026-09-20, the closing-table guard. Pinned in the SAME commit that creates it —
    # a script that declares a count nothing verifies is exactly the drift this file refuses.
    "check-closing-table.py",
    # ⟳ 2026-09-19, the feature hub. Both pinned in the commit that wires them into CI — a script
    # that declares a count nothing verifies is the drift this file exists to refuse, and doing it
    # on a NEW file would be that shape at one remove. ⚠ BARE NAMES here and FULL PATHS in
    # `check-plan-code.EXPECTED_MUTATIONS`: the same two scripts are registered under two
    # different string shapes, which is a trap worth naming rather than rediscovering.
    "check-features.py",
    "gen-features-page.py",          # not a `check-*` guard, so the ratchet contract's population
                                     # never sees it — this is its only outside observer.
    # ⟳ 2026-09-12: gained a declared count when it gained its own manifest — the guard that
    # enforces R4 had exempted itself from it, because the escape regex matched its own docstring.
    # ⟳ 2026-09-30, backlog #201/#202. Pinned in the SAME commit that creates it — a script
    # declaring a count nothing verifies is the drift this file exists to refuse, and doing that on
    # a brand-new guard would be the shape at one remove. This guard REFUSED it until it was pinned.
    "check-rc-contract.py",
    # ⟳ 2026-10-01, backlog #196. The HOOK'S own guard, pinned in the commit that creates it — for
    # the reason this file keeps restating, and because #196's finding was that
    # `.claude/hooks/surface-recall.sh` had NO self-test, NO mutation entry and NO reader. This
    # gives it a suite and a reader; mutating the hook ITSELF still cannot be expressed, because
    # `run_mutations` runs a mutation's `file` AS the suite (`check-plan-code.py`, `run_suite(d,
    # fname)`), so a non-suite subject has no home. Filed rather than left implied.
    "check-surface-recall.py",
    "check-ratchet-contract.py",
    "check-banner-armed.py",
    # ⟳ 2026-09-23, backlog #166 + #170. The ONE owner of the observer-log record, pinned in the
    # same commit that creates it — for the reason this file keeps restating, and because it is a
    # LIBRARY: `check-ratchet-contract`'s population is `check-*` guards, so nothing else observes
    # its declared count at all. Its own first run printed 37 against a docstring saying 34.
    "observer_log.py",
    # ⟳ PR #440 r2: the ONE bounded reader of the five guards' untrusted input — a LIBRARY, pinned in the commit
    # that creates it, so this list is the outside observer of its declared count.
    "bounded_read.py",
    "check-ci-watched.py",           # ⟳ 2026-09-04: CI ran unwatched on 2 of 3 pushes
    "check-group-claims.py",         # ⟳ 2026-09-11. Pinned in the commit that creates it:
                                     # a guard declaring a count nothing verifies is the
                                     # drift this file exists to refuse.
    "check-fixture-variation.py",    # ⟳ 2026-09-11. Pinned in the same commit that creates
                                     # it, for the reason given on check-selection-card
                                     # below — and this guard REFUSED the file until it was,
                                     # which is the population half of §21 doing its job on
                                     # a file added an hour earlier.         # ⟳ 2026-09-04, task #224 residue (warn-only detector)
    "check-plan-code.py",
    "check-selection-card.py",       # ⟳ 2026-09-10. Pinned in the same commit that creates it —
                                     # shipping a declared count nothing verifies is the drift this
                                     # script exists to stop, and doing it on a NEW file would be
                                     # that shape at one remove.
    "gen-backlog-page.py",           # ⟳ 2026-09-10, backlog #110 r2 finding L-4. Not a `check-*`
                                     # guard, so nothing else observes its number, and it moved
                                     # 86 → 124 in one branch while the docstring said nothing.
    "brief-compose.py",              # ⟳ 2026-09-10, backlog #106. Not a `check-*` guard, so the
                                     # ratchet contract never sees it, and until now it declared
                                     # no count at all — the only numbers anywhere were in
                                     # `.agents/skills/brief/SKILL.md`, which handled it honestly
                                     # (a dated "14 on that day", then "since grown to 30") and
                                     # still went stale at 30 against a suite of 102. Honest prose
                                     # about a moving number still drifts; the script declares it
                                     # now and the skill cites the script.
    "check-plan-file-tags.py",       # ⟳ 2026-09-08, plan-mode retirement. It fences a rule that
                                     # NOTHING else reads any more, so an unpinned count is how
                                     # its cases would leave without a gate noticing.
    "check-plan-progress.py",        # ⟳ 2026-09-04, architecture review #5 finding E. The Stop
                                     # hook's comment declared a count NOTHING checked, and it had
                                     # drifted (said 18, suite ran 17). The number is now declared
                                     # by the script and verified here; the hook cites the script
                                     # instead of restating it, so there is one copy, not three.
    "codex-review.py",              # ⟳ 2026-09-04, task #222: docs/plugins.md claimed 35
                                    # while the suite ran 51. Now declared AND externally observed.
    "check-plan-task-order.py",
    "check-doc-citations.py",        # ⟳ 2026-10-16, r5 M7. Its declaration had said
                                    # "--self-test runs N cases" since the day it was written —
                                    # no `#`, so `count_drift`'s canonical form did not match, so
                                    # `declares()` was False and the file was never in population.
                                    # Its declared count was therefore NEVER verified while being
                                    # rewritten four times in one day (41 -> 58 -> 74 -> 64 -> 72),
                                    # and 64 was committed against a suite running 67.
                                    # ⚠ The guard's own rule — "a script declares but is unpinned
                                    # -> FAIL" — could not fire, because the near-miss declaration
                                    # meant it did not count as declaring at all. A detector that
                                    # recognises only the canonical form is silent, not loud, about
                                    # the near-miss; that is the gap this row closes.
    "check-review-rounds.py",
    "check-review-decision.py",
    "check-decision-scheme.py",   # NEW 2026-10-20 — pinned on arrival, because its
                                  # sibling above drifted 61 -> 68 -> 80 in two days

    "check-review-recorded.py",      # ⟳ 2026-09-14, r11 Medium. It had a `--self-test`, declared no
                                     # count, and was in neither direction this file reports:
                                     # `population_errors` catches pinned-but-no-longer-declaring
                                     # and declaring-but-not-pinned, and a script that does NEITHER
                                     # is reported by neither. Its suite went 31 → 113 across one
                                     # branch — while it acquired the zero-round gate AND the
                                     # final-tree rule — with nothing anywhere observing the number.
                                     # Its two closest siblings were both already pinned, and
                                     # `codex-review.py` was pinned for exactly this drift.
    "check-selftest-counts.py",      # this file — the observer observes itself
    "coverage_verdict.py",           # ⟳ 2026-09-08, backlog #91. Not a `check-*` guard, so
                                     # the ratchet contract never sees it; its cases ARE the
                                     # union's falsifiers F1-F3, and an unpinned count is how
                                     # a falsifier leaves without anyone noticing.
    "check-test-counts.py",
    "explainer-serve.py",
    "gen-goals-page.py",
    "gen-work-lines.py",
    "backfill-work-lines.py",
    "goal-tree.py",               # backlog #363, pinned on arrival
    "check-page-links.py",        # backlog #470, pinned on arrival
    "regen-pages.py",             # backlog #363 / owner decision D3, pinned on arrival
    "page_chrome.py",
    "page_markup.py",             # land-1209b r1 CL1-L1: the Status cases moved here from a pinned suite
    "peer-sites.py",
    # ⟳ 2026-09-07 — THE FOURTEEN, added together, and the reason is worth more than the names.
    # Paying down the R4 mutation-manifest debt kept hitting output contracts with
    # check-plan-code that bind only when a manifest first points at a file. One of them is
    # `control_is_green(rc, out)` == `rc == 0 and "passed" in out` — an exit code alone cannot
    # tell "green" from "never ran", since a script with no __main__ exits 0 in silence.
    #
    # ⛔ MEMBERSHIP HERE ALREADY ENFORCES THAT, as a side effect of running each suite and
    # parsing `N/M … passed`. MEASURED 2026-09-07: of the unpaid guards, 5 were already in this
    # set and 5 of 5 satisfied the contract; of the 14 outside it, ONE (check-producer-enumeration,
    # printing `PASS`) did not. So the enforcement was never missing — it was pointed at 14 too
    # few files. Widening an existing, mutation-tested guard beat writing a new one, which would
    # have added to the very manifest debt it existed to pay down.
    #
    # ⚠ The three catalog-reading guards are in DELIBERATELY. Their ENTRY POINT needs a live
    # Postgres; their `--self-test` rules are pure and run here in ~0.1s. Conflating those two is
    # what left three ratchets untestable for eight days once already.
    "check-anon-exposure.py",
    "check-arch-findings.py",
    "check-catalog-coverage.py",     # entry point needs the catalog; its self-test does not
    "check-docs.py",
    "check-function-revokes.py",
    "check-gate-falsifiability.py",
    "check-goal-status.py",
    "check-guard-coverage.py",
    "check-live-schema.py",          # ⟳ its summary moved to LAST in the same commit: it sat
                                     # before a multi-line epilogue, and `printed_total` reads the
                                     # LAST ratio line
    "check-merge-ready.py",
    "check-paid-caller-arrival.py",  # ~12s, the slowest member; still well inside the timeout
    "check-producer-enumeration.py",  # ⟳ printed `PASS`, so it failed control_is_green outright
    "check-roadmap-consistency.py",
    "check-sentinel-meanings.py",
    "check-storage-grant-pin.py",
    "check-vocabulary-collisions.py",
    "check-usage-pace.py",           # backlog #399 — pinned in the commit that creates it.
})

# The denominator is the total, read from the suite's summary LINE. ⟳ 2026-11-06 (backlog #506 r2 Codex M1): the
# rule that recognises that line is `check-plan-code.py`'s `summary_total` — ONE definition, borrowed below, because
# the mutation harness asks the same question ("did this suite print its summary?") and its own copy, a substring
# test for `passed`, read a case NAME as a summary. This script's copy was the RATIO plus the word `passed` anywhere on
# a line; a whole-line match over the enumerated shapes (including the `N of M` arm that
# `check-paid-caller-arrival.py`'s "32 of 32 self-test cases passed" needs) replaced both.


BORROWED = ("count_drift", "child_env", "summary_total")


def borrow_errors(mod) -> list[str]:
    """The borrowed names `mod` does NOT provide, in BORROWED order.

    ⚠ A FUNCTION RATHER THAN AN INLINE COMPREHENSION, and a mutation run is why. The rule used to
    live inside `_load_plan_code`, and the case asserting it re-derived the same comprehension over
    `pc` — a SECOND implementation of one rule, so deleting the real one left the case green. It
    was testing its own copy. Now the case calls this, and the refusal below calls this, so there
    is one rule and the case reaches it.
    """
    return [n for n in BORROWED if not hasattr(mod, n)]


def _load_plan_code():
    """Import `check-plan-code.py` by path — a hyphen makes it un-importable by name.

    Its module body is guarded by `if __name__ == "__main__"`, so importing runs no work.

    ⚠ THE BORROWED NAMES ARE CHECKED HERE, and a mutation run is why. Renaming `count_drift`
    upstream previously got past the import and died on attribute access — an uncaught
    AttributeError with rc=1, which reads as "a declared count disagrees" when the truth is
    "the instrument is broken". Borrowing a function instead of copying it is still the right
    trade, but it makes THIS script's health depend on a name in another file, so the dependency
    is asserted rather than assumed.
    """
    spec = importlib.util.spec_from_file_location(
        "_plan_code", SCRIPTS / "check-plan-code.py")
    if spec is None or spec.loader is None:
        raise ImportError("cannot load scripts/check-plan-code.py")
    mod = importlib.util.module_from_spec(spec)
    # ⚠ REGISTER IT BEFORE EXECUTING. `check-plan-code.py` uses `from __future__ import
    # annotations`, so every annotation is a STRING, and `@dataclass` resolves
    # InitVar/ClassVar by looking the module up in `sys.modules`. Without this line the
    # exec raises `AttributeError: 'NoneType' object has no attribute '__dict__'` from
    # inside dataclasses — a crash that names neither this file nor the real cause.
    # MEASURED 2026-09-08 (backlog #91): green before the module gained a dataclass, red
    # the moment it did, with nothing about the loader having changed.
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    missing = borrow_errors(mod)
    if missing:
        raise ImportError(
            f"scripts/check-plan-code.py no longer defines {', '.join(missing)} — this script "
            f"borrows them rather than copying the rule. Re-point it, or the counts go unchecked")
    return mod


def declares(src: str, count_drift) -> bool:
    """True when the module docstring carries a canonical count declaration.

    Asks `count_drift` rather than re-matching the regex: passing an actual it cannot equal
    means a MISSING declaration is the only way to get the CANNOT RUN answer back.
    """
    try:
        doc = ast.get_docstring(ast.parse(src)) or ""
    except SyntaxError:
        return False
    return "CANNOT RUN" not in (count_drift(doc, -1) or "")


def declaring_scripts(root: Path, count_drift) -> set[str]:
    found = set()
    for p in sorted((root / "scripts").glob("*.py")):
        src = p.read_text(encoding="utf-8")
        if "--self-test" in src and declares(src, count_drift):
            found.add(p.name)
    return found


def population_errors(found: set[str], pinned: frozenset[str]) -> list[str]:
    out = []
    for name in sorted(pinned - found):
        out.append(f"{name}: pinned in POPULATION but no longer declares a case count. "
                   f"Restore the `--self-test  # N cases` line, or remove it from POPULATION "
                   f"and say why — coverage cannot shrink silently.")
    for name in sorted(found - pinned):
        out.append(f"{name}: declares a case count but is not in POPULATION, so nothing checks "
                   f"it. Add it.")
    return out


class LeftRunning(subprocess.TimeoutExpired):
    """A suite that timed out, and whose process group could not be shown to be gone (backlog #917)."""


def run_self_test(script: Path, env: dict[str, str], timeout: float = 600,
                  grace: float = 2.0) -> tuple[int, str, str]:
    """(rc, stdout, stderr) of `script --self-test`, in its OWN session, so a timeout reaches every process it started.

    ⛔ `subprocess.run(timeout=…)` kills only the direct child. A suite that started a helper and
    hung left that helper running after CANNOT RUN — holding a core the pool's other slots wanted,
    and writing into a temp HOME that was being deleted (PR #487 r1). So the whole group gets
    SIGTERM, then SIGKILL after `grace`. A descendant that leaves the group (`setsid` or `setpgid`)
    is not reached — the same stated bound as the repo's hooks."""
    proc = subprocess.Popen([sys.executable, str(script), "--self-test"], cwd=str(ROOT), env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE,     # BYTES: a text pipe rewrites `\r`
                            start_new_session=True)
    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        if not kill_group(proc, grace):
            raise LeftRunning(exc.cmd, exc.timeout, exc.output, exc.stderr) from exc
        raise
    return proc.returncode, decoded(out), decoded(err)


def kill_group(proc: subprocess.Popen, grace: float) -> bool:
    """SIGTERM to `proc`'s process group, SIGKILL to it after `grace`, then reap `proc`. True: the group was SEEN gone.

    The leader is NOT reaped until after the last SIGKILL, so the group id cannot be reused by an
    unrelated process in between.

    ⚠ NO ANSWER BUT "NO SUCH GROUP" SHOWS THAT NOTHING IS LEFT (backlog #917). macOS refuses (`PermissionError`) a signal
    to a group whose members have all exited and are not yet reaped, SIGTERM included, and both systems refuse one to
    living processes of another user. Linux accepts one for exited, unreaped processes, and for a group of which only
    some members may be signalled. And on macOS one SIGKILL can miss a process that is being forked, so it is sent again
    until it is refused, at most 20 times. Once `proc` is reaped the group is asked with signal 0 until it is gone.
    ⚠ So False can also mean a killed process that nobody has reaped (a container with no init): the caller says "may".

    It waits three times `grace` at most: `grace` after SIGTERM, a tenth among the SIGKILLs, `grace` for the reap, and
    the rest among the probes. A `proc` that a SIGKILL cannot end (stuck in the kernel) is waited for without a bound."""
    for sig in (signal.SIGTERM, *[signal.SIGKILL] * 20):
        try:
            os.killpg(proc.pid, sig)
        except ProcessLookupError:
            break
        except PermissionError:
            if sig == signal.SIGKILL:
                break
        time.sleep(grace if sig == signal.SIGTERM else grace / 200)
    try:
        proc.communicate(timeout=grace)
    except subprocess.TimeoutExpired:   # a pipe held by a process that escaped the group, or `proc` is alive
        try:
            proc.kill()
            proc.wait()
        except PermissionError:         # `proc` is another user's now: a wait for it would have no end
            pass
    for _ in range(18):
        try:
            os.killpg(proc.pid, 0)
        except ProcessLookupError:
            return True
        except PermissionError:         # no more an answer than an accepted signal is: see above
            pass
        time.sleep(grace / 20)
    return False


def printed_total(out: str) -> int | None:
    """The denominator of the LAST summary line, or None if there is none — `check-plan-code`'s `summary_total`.

    ⚠ LAST, NOT FIRST, and this script is why. The first version took the first match and was
    wrong on its OWN suite: the case labels here quote example summaries (`` `12/12 … passed` ``),
    which match the pattern, so it read 12 while the suite printed 13. A guard whose test data
    looks like its input is exactly where a first-match parser breaks — and only putting this
    script in POPULATION surfaced it. Summary lines are last by convention in every member.

    ⚠ STATED LIMIT: a script printing a SECOND summary after the main one — `check-dashboard-entry`
    ends with `6/6 cannot-run cases passed` — would have that trailing number read as its total.
    It declares no count today so it is out of population; if it ever declares one, the mismatch
    surfaces as a loud DRIFT (77 vs 6), not a silent pass. The case below pins that behaviour so
    it is a known shape rather than a surprise.
    """
    return _summary_total()(out)


_SUMMARY: list = []


def _summary_total():
    """`check-plan-code.py`'s `summary_total`, loaded once. `main` primes it before the pool starts, so the suites'
    threads never race to load it."""
    if not _SUMMARY:
        _SUMMARY.append(_load_plan_code().summary_total)
    return _SUMMARY[0]


# ── the pool (backlog #487) ─────────────────────────────────────────────────────────────────────
# MEASURED on docs-only CI runs: this step took 167 s and 197 s of a 6–7 min `verify` job, because it
# ran every pinned suite ONE AFTER ANOTHER. The suites are independent subprocesses, so they now run
# in a bounded pool. ⛔ It still RE-RUNS every suite; reusing `verify`'s own results would make this
# a less independent observer, which is the whole of backlog #69.
DEFAULT_JOBS = 4   # ubuntu-latest has 4 vCPUs; capped below by the host's count either way


def pool_size(requested: int | None, cpus: int | None) -> int:
    """How many suites run at once: the request (default DEFAULT_JOBS), never more than the host's
    cores, never fewer than one. An UNKNOWN core count (`os.cpu_count()` is None) is one — serial is
    slower, never wrong."""
    want = DEFAULT_JOBS if requested is None else requested
    return max(1, min(want, cpus or 1))


# One line per 30 s is about ten in CI's normal run (max 292 s over 159 jobs, `ci.yml`) and at most 30 under its cap.
HEARTBEAT = 30.0
# How long `run_suites` waits for a heartbeat line that is mid-write. Only a stderr that accepts nothing outlasts it.
HEARTBEAT_JOIN = 10.0


def still_running(started: dict[str, float], now: float) -> str:
    """The heartbeat line: each suite in flight and its age, the OLDEST first, since a hung one ages."""
    return neutral("still running: " + ", ".join(
        f"{name} ({int(now - at)} s)" for name, at in sorted(started.items(), key=lambda kv: kv[1])))


def run_suites(names: list[str], job, jobs: int) -> list[tuple[str, str] | None]:
    """`job(name)` for every name, at most `jobs` at once; the outcomes IN THE ORDER OF `names`.

    ⚠ ORDER IS THE GIVEN ORDER, NEVER COMPLETION ORDER — so a report reads the same on every run
    and a diff of two reports shows a real change, not a scheduling accident.

    ⛔ A WORKER THAT RAISES IS CANNOT RUN, NEVER A PASS. Before the pool an exception in the loop
    crashed the whole script loudly; inside a pool a future's exception is only seen if someone
    asks for it, so a dropped one would read as a suite with nothing wrong.

    ⚠ A HEARTBEAT, NOT A LINE AT COMPLETION (backlog #802): a suite killed with the run never completes.
    It goes to stderr, which Python line-buffers even into a file, so a SIGKILL cannot lose a printed line.
    It is stopped and joined however the pool ends, so no line follows the report, unless a write is stuck for
    longer than `HEARTBEAT_JOIN`: then `run_suites` returns anyway.

    ⛔ A name given twice is refused: both outcomes would be one entry."""
    twice = sorted({name for name in names if names.count(name) > 1})
    if twice:   # `outcomes` and `started` are keyed by name
        raise ValueError(f"run_suites: named more than once: {', '.join(twice)}")
    outcomes: dict[str, tuple[str, str] | None] = {}
    started: dict[str, float] = {}
    done = threading.Event()

    def timed(name: str) -> tuple[str, str] | None:
        started[name] = time.monotonic()
        try:
            return job(name)
        finally:
            del started[name]

    def beat() -> None:
        while not done.wait(HEARTBEAT):
            print(still_running(dict(started), time.monotonic()), file=sys.stderr)

    heart = threading.Thread(target=beat, daemon=True)
    heart.start()
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
            futures = {pool.submit(timed, name): name for name in names}
            for fut in concurrent.futures.as_completed(futures):
                name = futures[fut]
                try:
                    outcomes[name] = fut.result()
                except Exception as exc:  # noqa: BLE001 — reported as CANNOT RUN, by name
                    outcomes[name] = ("cannot", neutral(f"{name}: the check itself crashed "
                                                        f"({type(exc).__name__}: {exc}). NOT CHECKED."))
    finally:   # whatever a job raised, SystemExit included
        done.set()
        heart.join(HEARTBEAT_JOIN)
    return [outcomes[name] for name in names]


# `fixture_git.NOT_RUN_RC` (explain wave 1, plan Task 8; spec §8 Q8-A): "every case that ran passed; N NOT RUN".
NOT_RUN_RC = 4

# ── what a suite that did not pass printed (backlog #1029) ─────────────────────────────────────
EVIDENCE_INDENT = "      "
EVIDENCE_NOTE = "counted as printed; shown with every line end as a line break and a `\\` after each `##[`:"
EVIDENCE_QUOTE = "| "     # before each of the suite's own lines: GitHub's runner trims an indent and obeys `::error::`
SHOWN_CHARS = 200_000     # of each stream, from its END


def line_ends(text: str) -> str:
    """`text` with each line end as `\\n`. A lone carriage return is one: GitHub's runner ends a line there too."""
    return text.replace("\r\n", "\n").replace("\r", "\n")


def neutral(text: str) -> str:
    """`text`, which this script did not write itself, so that GitHub's runner obeys no workflow command in it (backlog
    #1033). The runner obeys `::error::` at the start of a line, so every line after the first starts with the bar; and
    `##[error]` anywhere in a line, so that is broken. What a caller puts it in must start the FIRST line itself."""
    return line_ends(text).replace("##[", "##[\\").replace("\n", f"\n{EVIDENCE_INDENT}{EVIDENCE_QUOTE}")


def evidence(out: str, err: str) -> str:
    """What the suite printed, as the lines that go under its verdict: each stream whole when it fits, else its end.
    ⛔ No line is chosen here and none is read: every rule that picked lines hid a cause (backlog #1029, r1-r3).
    ⛔ The count and the cut are of the text as it came: `neutral` runs after both (backlog #1033 review r1)."""
    body = [EVIDENCE_NOTE]
    for name, text in (("stdout", out), ("stderr", err)):
        if not text:
            body.append(f"nothing on its {name}")
            continue
        cut = max(0, len(text) - SHOWN_CHARS)
        body.append(f"its {name}, {len(text)} character(s)" + (f", the first {cut} NOT SHOWN" if cut else "") + ":")
        body.append(EVIDENCE_QUOTE + neutral(text[cut:]).removesuffix(neutral("\n")))     # the last line end opens no line
    return "".join(f"\n{EVIDENCE_INDENT}{ln}" for ln in body)


def decoded(part: bytes | None) -> str:
    """What a suite's pipe gave (None: nothing yet). It may stop inside a character: that shows, and counts, as U+FFFD."""
    return (part or b"").decode("utf-8", "replace")


def captured(exc: subprocess.TimeoutExpired) -> tuple[str, str]:
    """(stdout, stderr) of a timed-out suite so far.
    ⚠ A suite whose stdout is a pipe buffers it, so lines it had not flushed when it was killed are lost."""
    return decoded(exc.output), decoded(exc.stderr)


def verdict(script: Path, env: dict[str, str], count_drift, run) -> tuple[str, str] | None:
    """One suite's verdict: None (its count agrees), ("problem", why) or ("cannot", why). `run` gives (rc, all
    it printed)."""
    name = script.name
    try:
        rc, out = run(script, env)
    except LeftRunning:
        return ("cannot", f"{name}: --self-test did not finish, and its process group was not seen to end: a "
                          f"process in it may still be running. NOT CHECKED.")
    except subprocess.TimeoutExpired:
        return ("cannot", f"{name}: --self-test did not finish. NOT CHECKED.")
    if rc < 0:
        return ("cannot", f"{name}: --self-test was killed by signal {-rc} before it finished, "
                          f"so whatever count it printed is not a verdict. NOT CHECKED.")
    if rc == NOT_RUN_RC:
        counts = re.findall(r"(\d+) cases NOT RUN", out)
        return ("cannot", f"{name}: --self-test exited {NOT_RUN_RC} — {counts[-1] if counts else '?'} cases NOT RUN, "
                          f"so its tally counts only the cases that ran and cannot meet its declared count. "
                          f"NOT CHECKED.")
    if rc != 0:
        return ("problem", f"{name}: --self-test exited {rc} — its own cases are red, so its "
                           f"declared count proves nothing. Fix the suite first.")
    total = printed_total(out)
    if total is None:
        return ("cannot", f"{name}: --self-test printed no `N/M … passed` line, so the count "
                          f"could not be read. NOT CHECKED.")
    doc = ast.get_docstring(ast.parse(script.read_text(encoding="utf-8"))) or ""
    why = count_drift(doc, total)
    return ("problem", f"{name}: {why}") if why else None


def check_one(script: Path, env: dict[str, str], count_drift, run=None) -> tuple[str, str] | None:
    """`verdict`, with what the suite printed under EVERY one that is not a pass, attached here and nowhere else.
    ⛔ The verdict is read from stdout + stderr joined bare, as before #1029; only the evidence reads them apart
    (review r2: reading the count apart accepted a suite that had been refused). It is read with each line end as `\\n`,
    as a text pipe gave it before #1033 r1; the evidence gets the text as it came."""
    out = err = ""

    def joined(script: Path, env: dict[str, str]) -> tuple[int, str]:
        nonlocal out, err
        try:
            rc, out, err = (run or run_self_test)(script, env)
        except subprocess.TimeoutExpired as exc:
            out, err = captured(exc)
            raise
        return rc, line_ends(out) + line_ends(err)
    bad = verdict(script, env, count_drift, joined)
    return bad and (bad[0], neutral(bad[1]) + evidence(out, err))


# ── the node half (backlog #869) ────────────────────────────────────────────────────────────────
# The pinned suites whose `--self-test` needs this checkout's `node_modules` (typescript, markdown-it, jsdom).
# MEASURED 2026-12-08 on a clean clone with no `node_modules`: these five went RED (exit 1) — read as "its own
# cases are red", a false accusation — and all four that could finish went green once the main checkout's
# `node_modules` was linked in. A fresh worktree has none, so without this set every branch-local full run
# accused five healthy suites.
# The PRECONDITION is each package these suites import, not the directory: an empty `node_modules`, or one an
# interrupted `npm ci` left holding only `typescript/`, ran all five and read them RED (r1, both halves measured).
#
# ⚠ STATED BOUND. A self-test case (the NODE_SUITES drift case) reads every pinned suite's source and finds the
# ones that reach node by ONE marker — a `"node"` string (an argv element) or `node_modules` in the text, see
# `node_marked` — and holds that set, less the suites pinned by name in `NODE_BINARY_ONLY`, EQUAL to this one. So a
# new pinned suite that names node is red until it is classified here or there, and a listed suite that stops
# naming node is red too. It still CANNOT see node reached only THROUGH ANOTHER MODULE (a suite that imports a
# helper which runs node, or builds the argv from a variable), and it cannot see a package beyond NODE_PACKAGES.
# A missing `node` BINARY is not detected here.
# ⚠ It proves a PARTITION, not a CLASSIFICATION (r2, R2-CL-M1): it checks that each marked suite sits in exactly ONE
# of NODE_SUITES and NODE_BINARY_ONLY, and cannot say WHICH. A real node suite moved into NODE_BINARY_ONLY passes every
# case (measured r2: three such moves, each 74/74). Each NODE_BINARY_ONLY entry is a MEASURED claim (a clean clone
# with no `node_modules`, 2026-12-08: all 16 agree) that the self-test does NOT re-check. A wrong entry whose suite
# reaches node on EVERY run is loud: without `node_modules` it runs and reads RED (the original #869 false
# accusation). One that reaches node only on SOME path (an env var, a flag, a branch its self-test skips) can read
# GREEN, a false pass (r3, R3-CX-L1: a suite needing jsdom only under an env var printed its declared count, rc 0).
# An automatic re-check of the 16 without `node_modules` (~2 min) is filed, not built here; it shares that limit.
# ⚠ The probe is PRESENCE, not integrity: an empty `package.json` counts as installed, so a package an interrupted
# `npm ci` left half-extracted still runs its suites, which read RED. jsdom's own dependencies (check-plan-code
# stages about 20) are not probed at all.
# ⚠ The drift case reads EVERY pinned suite's source from the live tree, so a PR that only adds a `node_modules`
# mention or a `"node"` string to some other pinned script turns THIS self-test red, until that script is
# classified. That is the drift it exists to catch, and only CI shows it: the local `--changed` gate does not run
# this self-test for an unrelated script's change.
NODE_SUITES = frozenset({
    "build-shipped-corpus.py",
    "check-paid-caller-arrival.py",
    "check-plan-code.py",
    "check-shipping-sets.py",
    "transcript_browser.py",
})

# The packages the node suites import — the three `check-plan-code.py` stages for them. Each must be installed:
# `node_modules/<pkg>/package.json` present.
NODE_PACKAGES = ("typescript", "markdown-it", "jsdom")

# The pinned suites the marker finds that do NOT need `node_modules`, each with why. MEASURED 2026-12-08 (r1): a full
# run on a clean clone with no `node_modules` left every one of them un-red. A new name here needs the same evidence.
_BINARY = "runs the `node` binary only (no package import); green on a clean clone with no `node_modules`"
_NOT_ARGV = "its `\"node\"` string is not a node invocation"
_EXCLUDES = "names `node_modules` only to exclude or describe it, never to import from it"
NODE_BINARY_ONLY: dict[str, str] = {
    "agent-watchdog.py": _EXCLUDES,
    "brief-compose.py": _BINARY,
    "check-arch-findings.py": _EXCLUDES,
    "check-docs.py": _EXCLUDES,
    "check-explain-waves.py": f"{_NOT_ARGV} — a program allow-list entry",
    "check-page-links.py": _BINARY,
    "check-page-types.py": f"{_NOT_ARGV} — a goal-tree node key (64/64 with no `node_modules`, 2026-12-10)",
    "check-publishability.py": f"{_NOT_ARGV} — a program-name list",
    "check-selftest-counts.py": f"{_EXCLUDES} — this file, which probes for it",
    "check-stalled-work.py": f"{_EXCLUDES} — STRANDED_PRUNE, and fixture dirs it builds itself (backlog #849)",
    "ci-capacity.py": f"{_NOT_ARGV} — an interpreter-name list",
    "explainer-serve.py": f"{_BINARY}; its `node_modules` mentions describe what it serves",
    "gen-backlog-page.py": f"{_BINARY} — case 5.2 runs `node -e` over the page's stateShown (backlog #471)",
    "gen-features-page.py": _BINARY,
    "gen-goals-page.py": f"{_NOT_ARGV} — a goal-tree node key",
    "goal-tree.py": f"{_NOT_ARGV} — a goal-tree node key",
    "page_chrome.py": _BINARY,
    "page_markup.py": f"{_NOT_ARGV} — a goal-tree node key",
    "pre-ci-gates.py": f"{_EXCLUDES} — paths whose absence makes a step NOT RUN (113/113 with none, 2026-12-24)",
    "push-command.py": f"{_NOT_ARGV} — an interpreter-name list",
    "strace_reads.py": f"{_EXCLUDES} — a path inside a fixture trace line",
}

_NODE_MARK = re.compile(r"""["']node["']|node_modules""")


def node_marked(sources: dict[str, str]) -> frozenset[str]:
    """The names whose source carries the node marker: a `"node"` string or `node_modules`. One marker, stated
    once — the NODE_SUITES drift case holds `node_marked(...) - NODE_BINARY_ONLY == NODE_SUITES`."""
    return frozenset(n for n, src in sources.items() if _NODE_MARK.search(src))


def node_drift(sources: dict[str, str], node_suites: frozenset[str],
               binary_only: dict[str, str]) -> tuple[list[str], list[str], list[str]]:
    """(marked but not in NODE_BINARY_ONLY, listed in NODE_BINARY_ONLY but no longer marked, in BOTH lists). The
    drift case holds the first EQUAL to NODE_SUITES and the other two empty. It proves a PARTITION of the marked
    suites into the two lists, never which list a suite belongs in (see the STATED BOUND)."""
    marked = node_marked(sources)
    return (sorted(marked - set(binary_only)), sorted(set(binary_only) - marked),
            sorted(node_suites & set(binary_only)))


def node_half(root: Path, names: list[str], node_suites: frozenset[str],
              packages: tuple[str, ...] = NODE_PACKAGES) -> tuple[list[str], list[str]]:
    """(names to run, CANNOT RUN reasons). With every package in `root/node_modules` every name runs; with
    any missing, the node suites are NOT RUN, by name, and only the rest run — so the Python half keeps its
    verdict. The reason names each missing package and the path probed."""
    missing = [p for p in packages if not (root / "node_modules" / p / "package.json").is_file()]
    if not missing:
        return names, []
    skipped = [n for n in names if n in node_suites]
    return ([n for n in names if n not in node_suites],
            [f"{n}: needs `node_modules` — missing {', '.join(missing)} under {root / 'node_modules'} — the node "
             f"half is NOT RUN (run `npm ci`, or link the main checkout's). NOT CHECKED." for n in skipped])


def audit(root: Path, pinned: frozenset[str], count_drift, child_env,
          only: frozenset[str] | None = None, jobs: int = 1, run=None,
          node_suites: frozenset[str] = frozenset()) -> tuple[list[str], list[str], int]:
    """(problems, cannot_run, agreed). Kept separate so a cannot-run is never reported as a pass. `agreed`
    counts the suites that RAN TO A VERDICT and agree — never one that timed out or printed no count.

    `only` scopes which suites RUN; the population ratchet always covers every script. `jobs`
    suites run at once (`run_suites`); `run` replaces `run_self_test`, for the self-test.

    ⛔ EVERY SUITE GETS ITS OWN HOME. Serially, one shared temp HOME was harmless — one suite at a
    time. Concurrently, two suites writing the same `~/…` path would collide, which is the
    shared-directory shape backlog #388's flake had. This parent does not redirect TMPDIR itself:
    each suite's `fixture_git.isolated()` nests its own `fixture-tmp-*` scratch directory under it and
    removes it on exit (backlog #512), so two concurrent suites never share one. That keeps
    `check-run-hook.world_base`'s ancestors (backlog #388) the same, plus one sparse directory."""
    problems: list[str] = []
    cannot: list[str] = []

    found = declaring_scripts(root, count_drift)
    problems.extend(map(neutral, population_errors(found, pinned)))

    def job(name: str) -> tuple[str, str] | None:
        with tempfile.TemporaryDirectory() as td:
            return check_one(root / "scripts" / name, child_env(Path(td)), count_drift, run)

    names = sorted(pinned & found if only is None else pinned & found & only)
    names, not_run = node_half(root, names, node_suites)
    cannot.extend(map(neutral, not_run))
    outcomes = run_suites(names, job, jobs)
    for outcome in outcomes:
        if outcome is not None:
            (problems if outcome[0] == "problem" else cannot).append(outcome[1])
    agreed = sum(o is None for o in outcomes)
    return problems, cannot, agreed


# ── scoped mode (backlog #402) ──────────────────────────────────────────────────────────────────
class CannotScope(Exception):
    """The scope could not be computed (git failed, a name is unknown): rc 2, never a pass."""


def code_refs(src: str) -> tuple[frozenset[str], tuple[str, ...]]:
    """(module names imported, non-docstring string constants) of `src`. Unparseable -> nothing.

    Comments never reach the AST, and docstrings are dropped by position, so PROSE naming a file is
    not a dependency — only code that imports it or holds its name in a string."""
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return frozenset(), ()
    docs = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            body = node.body
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
                docs.add(id(body[0].value))
    imports, strings = set(), []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            imports.add(node.module.split(".")[0])
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs:
            strings.append(node.value)
    return frozenset(imports), tuple(strings)


def depends_on(refs: tuple[frozenset[str], tuple[str, ...]], path: str) -> bool:
    """True when code with `refs` imports `path` (a `.py` by its stem) or holds its basename."""
    imports, strings = refs
    p = Path(path)
    if p.suffix == ".py" and p.stem in imports:
        return True
    return any(p.name in s for s in strings)


def reached(changed: set[str], sources: dict[str, str]) -> set[str]:
    """`changed`, plus — to a FIXED POINT — every `scripts/<name>` that imports a reached module by
    stem or holds a reached path's basename in a non-docstring string.

    `sources` maps a script's basename to its text. Both edges are transitive: a helper that a pinned
    suite loads BY FILE NAME (`spec_from_file_location`) puts that helper's own imports inside the
    suite exactly as an `import` would, so a one-hop string edge left helper -> (import) -> loaded
    script -> suite unreached (PR #450 r1, Codex finding 2, constructed). The cost of closing the
    string edge is real and accepted: any script that names many others in a string reaches every one
    of them, and through it whatever loads or names it. (⟳ backlog #533: the largest such list, the
    `EXPECTED_MUTATIONS` pins keyed by every script's path, moved out of `check-plan-code.py` into
    `scripts/mutations/expected_mutations.py`, which is not a `scripts/*.py` source here, so that cost
    shrank.) Over-selecting is the safe direction; the full run is CI's."""
    refs = {name: code_refs(src) for name, src in sources.items()}
    reach = set(changed)
    grew = True
    while grew:
        grew = False
        for name, r in refs.items():
            key = f"scripts/{name}"
            if key not in reach and any(depends_on(r, p) for p in reach):
                reach.add(key)
                grew = True
    return reach


def git_lines(root: Path, *args: str) -> list[str]:
    proc = subprocess.run(["git", *args], cwd=str(root), capture_output=True, text=True)
    if proc.returncode != 0:
        raise CannotScope(f"`git {' '.join(args)}` exited {proc.returncode}: {proc.stderr.strip()}")
    return [ln for ln in proc.stdout.split("\n") if ln]


def changed_paths(root: Path, base: str) -> set[str]:
    """What the branch moved: committed since the merge base, plus uncommitted and untracked edits."""
    # `--no-renames`: by default `--name-only` prints a rename's NEW name only, and a suite that names the
    # OLD one (a launcher it runs) would then be unreached — a false green (PR #450 r1, both halves).
    # `base` becomes a commit's sha first: as part of `git diff`'s arguments an empty one means HEAD, one with a dash
    # is an option (`--output=` writes a file) and one with a glob is a path pattern: each an empty scope (backlog #1040).
    # Two calls: a base such as `:/words` takes all that follows it for words.
    base = "".join(git_lines(root, "rev-parse", "--verify", base))
    base = "".join(git_lines(root, "rev-parse", "--verify", f"{base}^{{commit}}"))
    return (set(git_lines(root, "diff", "--name-only", "--no-renames", f"{base}...HEAD"))
            | set(git_lines(root, "diff", "--name-only", "--no-renames", "HEAD"))
            | set(git_lines(root, "ls-files", "--others", "--exclude-standard")))


def only_names(names: list[str], pinned: frozenset[str]) -> frozenset[str]:
    """`--only`'s names as POPULATION basenames. An unknown name RAISES — a typo must not check nothing."""
    picked = {n[len("scripts/"):] if n.startswith("scripts/") else n for n in names}
    unknown = sorted(picked - pinned)
    if unknown:
        raise CannotScope(f"not in POPULATION: {', '.join(unknown)} — no declared count to check "
                          f"(a name, e.g. check-run-hook.py)")
    return frozenset(picked)


def changed_scope(root: Path, pinned: frozenset[str], base: str) -> frozenset[str]:
    """The pinned suites `--changed` runs: the branch's changed paths, closed over the dependency rule."""
    sources = {p.name: p.read_text(encoding="utf-8") for p in sorted((root / "scripts").glob("*.py"))}
    reach = reached(changed_paths(root, base), sources)
    return frozenset(n for n in pinned if f"scripts/{n}" in reach)


def _positive(text: str) -> int:
    n = int(text)
    if n < 1:
        raise argparse.ArgumentTypeError(f"--jobs must be at least 1, got {n}")
    return n


def report(problems: list[str], cannot: list[str], agreed: int = 0) -> int:
    """Print every failure, and return 2 if any suite is CANNOT RUN, else 1 if any is red, else 0.

    ⚠ BOTH LISTS ARE PRINTED. Returning after the CANNOT RUN list hid the red suites until the
    CANNOT RUN was fixed and the run repeated (PR #487 r1).

    With CANNOT RUN and nothing red, one line says how many suites (`agreed`) RAN and agree — on stderr, with
    the CANNOT RUN list, so one captured stream holds both. Zero ran -> it says so, never "every suite agrees"."""
    if problems:
        print("declared self-test counts disagree with what the suites printed:\n")
        for p in problems:
            print(f"  ✗ {p}")
    if cannot:
        if not problems:
            print(f"{agreed} suite(s) ran and agree with their declared counts — but not every suite ran:"
                  if agreed else "no suite ran to a verdict — nothing here agrees or disagrees:", file=sys.stderr)
        print("CANNOT RUN — a declared count could not be read. Treat these as NOT CHECKED:\n",
              file=sys.stderr)
        for c in cannot:
            print(f"  ? {c}", file=sys.stderr)
        return 2
    return 1 if problems else 0


def cannot_run(exc: Exception) -> int:
    """`main` stops: the reason on stderr, and the exit code. `exc` may quote a name from `--only`, or git."""
    print(neutral(f"CANNOT RUN — {exc}. Treat this as NOT RUN."), file=sys.stderr)
    return 2


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if "--self-test" in argv:
        return self_test()
    ap = argparse.ArgumentParser(description="Every declared --self-test case count, checked by running it.")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--only", nargs="+", metavar="SCRIPT", help="check only these pinned suites")
    mode.add_argument("--changed", action="store_true", help="check only the suites this branch can move")
    ap.add_argument("--base", default="origin/master", help="the ref --changed diffs against")
    ap.add_argument("--jobs", type=_positive, default=None, metavar="N",
                    help=f"suites run at once (default {DEFAULT_JOBS}, capped at the host's cores)")
    args = ap.parse_args(argv)
    jobs = pool_size(args.jobs, os.cpu_count())

    try:
        pc = _load_plan_code()
    except (ImportError, OSError) as exc:
        return cannot_run(exc)
    _SUMMARY[:] = [pc.summary_total]

    only = None
    try:
        if args.only:
            only = only_names(args.only, POPULATION)
        elif args.changed:
            only = changed_scope(ROOT, POPULATION, args.base)
    except CannotScope as exc:
        return cannot_run(exc)
    scope = ("" if only is None else
             " (scope: --only)" if args.only else f" (scope: --changed against {args.base})")

    problems, cannot, agreed = audit(ROOT, POPULATION, pc.count_drift, pc.child_env, only, jobs,
                                     node_suites=NODE_SUITES)

    rc = report(problems, cannot, agreed)
    if rc:
        return rc

    if only is None:
        print(f"self-test counts: {len(POPULATION)} script(s) declare a count, "
              f"every one verified by running it ({jobs} at a time)")
    elif not only:
        print(neutral(f"self-test counts: nothing to check{scope} — no changed file reaches a pinned suite; "
                      f"the population ratchet passed over all {len(POPULATION)}. The full run is CI's."))
    else:
        print(neutral(f"self-test counts: {len(only)} of {len(POPULATION)} pinned suite(s) verified by running "
                      f"them{scope}: {', '.join(sorted(only))}. The full run is CI's."))
    return 0


# ── self-test ───────────────────────────────────────────────────────────────────────────────────
# ⚠ THE FAILURE LINE IS A CONTRACT. `check-plan-code.py` reads red cases from lines that START WITH
# `[FAIL] `, split on the LAST ": got ". A prettier form parses as ZERO red cases, which reads as a
# broken manifest rather than a working guard. Measured once before, over 12 mutations.
def self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: every `--self-test` runs isolated (backlog #382)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    cases, failures = 0, 0

    def check(label: str, got, want) -> None:
        nonlocal cases, failures
        cases += 1
        if got == want:
            print(f"  ✓ {label}")
        else:
            failures += 1
            print(f"  [FAIL] {label}: got {got!r} want {want!r}")

    pc = _load_plan_code()
    cd = pc.count_drift

    # ── the borrowed convention still behaves as this script assumes ──
    check("a canonical declaration is detected",
          declares('"""x\n\n    --self-test  # 7 cases\n"""', cd), True)
    check("a bare `7 cases` mention is NOT a declaration",
          declares('"""x\n\n    runs 7 cases\n"""', cd), False)
    check("no docstring is not a declaration", declares("x = 1", cd), False)
    check("unparseable source is not a declaration", declares("def (:", cd), False)

    # ── the printed-total parser ──
    check("a `12/12 self-test cases passed` summary reads 12",
          printed_total("\n12/12 self-test cases passed"), 12)
    check("a `self-test: 9/9 passed` summary reads 9", printed_total("self-test: 9/9 passed"), 9)
    # ⚠ THE BARE RATIO MUST COME AFTER THE SUMMARY. Written the other way round this case was
    # VACUOUS — measured 2026-09-01 by deleting the `passed` filter, which still returned 8,
    # because last-match-wins discards an extra match that appears EARLIER. The `passed`
    # requirement can only be observed by a stray ratio that would otherwise win.
    check("a ratio on a line without the word is ignored",
          printed_total("8/8 passed\nscanned 3/4 files"), 8)
    check("no parseable line -> None, never 0",
          printed_total("everything is fine"), None)
    # THE DEFECT THIS SCRIPT FOUND IN ITSELF. A case label that quotes an example summary matches
    # the pattern; taking the first match read the label instead of the suite's real total.
    check("an earlier quoted summary does not win over the real one",
          printed_total("  ok `12/12 cases passed` -> 12\n\n13/13 self-test cases passed"), 13)
    # The stated limit, pinned so it is a known shape rather than a surprise.
    check("a trailing SECOND summary is what gets read (known limit)",
          printed_total("77/77 passed\n6/6 cannot-run cases passed"), 6)
    # check-paid-caller-arrival.py really prints this shape.
    check("`32 of 32 … passed` reads 32",
          printed_total("32 of 32 self-test cases passed"), 32)
    # Found by mutating this script: a renamed upstream helper used to crash with rc=1, which is
    # the code for "a count disagrees" — the opposite of what happened.
    check("every borrowed name is present upstream", borrow_errors(pc), [])
    # …and the rule itself reports a missing name rather than swallowing it. Without this the
    # refusal in `_load_plan_code` has no case at all: the line above passes on a HEALTHY module
    # whether the rule works or returns [] unconditionally.
    check("a missing borrowed name is named, not swallowed",
          borrow_errors(object()), list(BORROWED))

    # ── the population ratchet, both directions ──
    pinned = frozenset({"a.py", "b.py"})
    check("a fully declared population is clean",
          population_errors({"a.py", "b.py"}, pinned), [])
    check("a pinned script that stopped declaring fails",
          len(population_errors({"a.py"}, pinned)), 1)
    # `any(...)` rather than `[0]`. Indexing RAISES when the list is empty, and an uncaught
    # exception kills the suite — every later case then prints nothing, so a mutation that
    # emptied this list would be scored on a truncated `[FAIL]` list rather than a red case.
    check("…and it names the script",
          any("b.py" in e for e in population_errors({"a.py"}, pinned)), True)
    check("a new declaration outside POPULATION fails",
          len(population_errors({"a.py", "b.py", "c.py"}, pinned)), 1)
    # A drifted count must be reported THROUGH the borrowed function, not a local copy.
    check("a drifted count is reported by count_drift",
          "[DRIFT]" in (cd('"""x\n\n    --self-test  # 5 cases\n"""', 6) or ""), True)

    # ── scoped mode (backlog #402): the dependency rule ──
    # A refusal comes back as TEXT, never as an exception: an uncaught one would end the suite and
    # leave a mutation run with no `[FAIL]` line to attribute.
    def result(fn):
        try:
            return fn()
        except CannotScope as exc:
            return f"CannotScope: {exc}"

    check("a docstring or a comment naming a file is NOT a reference",
          depends_on(code_refs('"""reads a.py"""\n# a.py\ndef f():\n    """a.py"""\n'), "scripts/a.py"), False)
    check("a string constant holding the basename IS a reference",
          depends_on(code_refs('X = "scripts/a.py"\n'), "scripts/a.py"), True)
    check("an import of the stem IS a reference",
          depends_on(code_refs("import fixture_git\n"), "scripts/fixture_git.py"), True)
    check("an import matches a .py only — `import backlog` does not reach docs/backlog.md",
          depends_on(code_refs("import backlog\n"), "docs/backlog.md"), False)
    srcs = {"a.py": "", "b.py": 'P = "a.py"\n', "c.py": 'P = "b.py"\n', "d.py": "import b\n",
            "e.py": "import d\n", "f.py": ""}
    check("a changed script is reached, an unrelated one is not",
          sorted(reached({"scripts/f.py"}, srcs)), ["scripts/f.py"])
    check("an unparseable script reaches nothing, and is not itself reached",
          sorted(reached({"scripts/a.py"}, {"a.py": "", "x.py": "def (: a.py"})), ["scripts/a.py"])
    check("string and import edges are BOTH closed to a fixpoint",
          sorted(reached({"scripts/a.py"}, srcs)),
          ["scripts/a.py", "scripts/b.py", "scripts/c.py", "scripts/d.py", "scripts/e.py"])
    check("helper -> (import) -> script loaded by path -> suite is reached",
          sorted(reached({"scripts/h.py"}, {"h.py": "", "m.py": "import h\n",
                                            "suite.py": 'M = "m.py"\n', "other.py": ""})),
          ["scripts/h.py", "scripts/m.py", "scripts/suite.py"])
    check("--only accepts a bare name or a scripts/ path",
          result(lambda: only_names(["a.py", "scripts/b.py"], frozenset({"a.py", "b.py", "c.py"}))),
          frozenset({"a.py", "b.py"}))
    check("--only with a name outside POPULATION is an ERROR, never a skip",
          str(result(lambda: only_names(["a.py", "nope.py"], frozenset({"a.py"})))).startswith(
              "CannotScope: not in POPULATION: nope.py"), True)

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "scripts").mkdir()

        def git(*args: str) -> None:
            subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=str(root),
                           check=True, capture_output=True)

        for n, body in (("a.py", "A = 1\n"), ("b.py", "import a\n"), ("c.py", "C = 1\n")):
            (root / "scripts" / n).write_text(body)
        git("init", "-q")
        git("add", "-A")
        git("commit", "-q", "-m", "base")
        git("branch", "base")
        pinned = frozenset({"a.py", "b.py", "c.py", "d.py"})
        check("a clean branch with no commits is an EMPTY scope", changed_scope(root, pinned, "base"), frozenset())
        (root / "scripts/c.py").write_text("C = 2\n")
        git("commit", "-qam", "c moves")
        # The BASE moves after the fork: three dots diff from the merge base, so its own later
        # commit is not the branch's change. Two dots would put a.py in scope.
        git("checkout", "-q", "base")
        (root / "scripts/a.py").write_text("A = 9\n")
        git("commit", "-qam", "the base moves on")
        git("checkout", "-q", "-")
        check("--changed reaches a script committed since the base",
              changed_scope(root, pinned, "base"), frozenset({"c.py"}))
        check("…and against HEAD the committed change is out of scope", changed_scope(root, pinned, "HEAD"),
              frozenset())
        (root / "scripts/a.py").write_text("A = 2\n")
        check("an UNCOMMITTED edit is in scope, with its importer",
              changed_scope(root, pinned, "base"), frozenset({"a.py", "b.py", "c.py"}))
        git("checkout", "-q", "--", "scripts/a.py")
        (root / "scripts/r.py").write_text('R = "launcher.sh"\n')
        (root / "launcher.sh").write_text("#!/bin/sh\n")
        git("add", "-A")
        git("commit", "-qm", "r reads the launcher")
        git("branch", "-f", "base2", "HEAD")
        git("mv", "launcher.sh", "launcher-v2.sh")
        check("a STAGED rename reaches the suite that names the OLD name",
              "r.py" in changed_scope(root, frozenset({"r.py"}), "base2"), True)
        git("commit", "-qm", "rename the launcher")
        check("a COMMITTED rename reaches the suite that names the OLD name",
              "r.py" in changed_scope(root, frozenset({"r.py"}), "base2"), True)
        git("reset", "-q", "--hard", "HEAD~1")
        (root / "scripts/a.py").write_text("A = 2\n")
        (root / "scripts/d.py").write_text("D = 1\n")
        check("an UNTRACKED script is in scope", "d.py" in changed_scope(root, pinned, "base"), True)
        check("an unknown base is CANNOT RUN, never an empty scope",
              str(result(lambda: changed_scope(root, pinned, "no-such-ref"))).startswith("CannotScope: `git rev-parse"), True)
        # backlog #1040: as part of `git diff`'s arguments, a value with a glob is a path pattern and one with a dash an option.
        check("#1040: a base that holds a glob is CANNOT RUN, never an empty scope",
              [str(result(lambda: changed_scope(root, pinned, g))).startswith("CannotScope: `git rev-parse")
               for g in ("bas*", "bas[e]", "refs/heads/b?se")], [True] * 3)
        git("tag", "-a", "note", "-m", "a tag", "base2~1")
        fork = subprocess.run(["git", "rev-parse", "base2~1"], cwd=str(root), check=True, capture_output=True,
                              text=True).stdout.strip()
        check("#1040: ...while a branch, a full sha and `HEAD~1` are still read as the base",
              [changed_scope(root, pinned | {"r.py"}, b) for b in ("base2", fork, "HEAD~1")],
              [frozenset({"a.py", "b.py", "d.py"}), *[frozenset({"a.py", "b.py", "d.py", "r.py"})] * 2])
        check("#1040: ...and so are a tag with a message, a short sha and a commit's words",
              [result(lambda: changed_scope(root, pinned | {"r.py"}, b)) for b in ("note", fork[:12], ":/^c moves")],
              [frozenset({"a.py", "b.py", "d.py", "r.py"})] * 3)
        before = sorted(p.name for p in root.iterdir())
        check("#1040: an empty base, or one that git reads as an option, is CANNOT RUN and writes no file",
              ([str(result(lambda: changed_scope(root, pinned, b))).split(":")[0]
                for b in ("", " ", "-S", "-Gx", "--relative=", "--output=zz")], sorted(p.name for p in root.iterdir())),
              (["CannotScope"] * 6, before))
        check("#1040: a base that is a tree, a range or an excluded commit is CANNOT RUN: it is not one commit",
              [str(result(lambda: changed_scope(root, pinned, b))).split(" --")[0] for b in ("HEAD:", "base..HEAD", "^base2")],
              ["CannotScope: `git rev-parse"] * 2 + ["CannotScope: `git diff"])

    # ── scoped mode: `only` scopes which suites RUN, never the population ratchet ──
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "scripts").mkdir()
        decl = '"""x\n\n    --self-test  # 1 cases\n"""\nimport sys\n'
        (root / "scripts/ok.py").write_text(decl + 'print("1/1 passed")\n')
        (root / "scripts/red.py").write_text(decl + 'print("0/1 passed")\nsys.exit(1)\n')
        pinned = frozenset({"ok.py", "red.py"})
        check("unscoped, the red suite is reported",
              [p.split(":")[0] for p in audit(root, pinned, cd, pc.child_env)[0]], ["red.py"])
        check("scoped to the green one, the red suite does not run", audit(root, pinned, cd, pc.child_env,
                                                                        frozenset({"ok.py"})), ([], [], 1))
    with tempfile.TemporaryDirectory() as td:
        other = Path(td)
        (other / "scripts").mkdir()
        (other / "scripts/ok.py").write_text(decl + 'print("1/1 passed")\n')
        (other / "scripts/new.py").write_text(decl + 'print("1/1 passed")\n')
        check("…but the population ratchet is never scoped",
              any("new.py" in p for p in audit(other, frozenset({"ok.py"}), cd, pc.child_env, frozenset())[0]), True)
        check("--changed outside a git checkout is CANNOT RUN, never an empty scope",
              str(result(lambda: changed_scope(other, frozenset({"ok.py"}), "HEAD"))).startswith(
                  "CannotScope: `git rev-parse"), True)

    # ── the pool (backlog #487) ──
    check("the pool defaults to DEFAULT_JOBS on a host with more cores", pool_size(None, 16), DEFAULT_JOBS)
    check("the pool never exceeds the host's cores", pool_size(8, 2), 2)
    check("an unknown core count runs serially, never zero workers", pool_size(None, None), 1)

    # `a` waits until the COLLECTOR has consumed `b`'s result, so `a` can only see it if both run AT ONCE,
    # and `b` is always COLLECTED FIRST. The wait is bounded: a serial pool makes `a` report the miss, never hang.
    # ⛔ backlog #495: `a` used to wait only for `b` to START (an event `b` set). `as_completed` yields futures that
    # are ALREADY done in no defined order, so when the main thread reached the loop late both were done and
    # `b` was collected first only by luck — the completion-order mutant SURVIVED two CI runs of PR #489. Now the event
    # is set by the collector itself (`collecting`, wrapping `as_completed`), AFTER it has taken `b`, so `a`
    # cannot finish before `b` is collected: the completion order is b, a on every run.
    def ordered(wait: float):
        consumed = threading.Event()

        def job(name: str):
            if name == "a":
                return ("problem", "a saw b") if consumed.wait(wait) else ("problem", "a ran alone")
            return ("problem", "b")
        return job, consumed

    def collected(names, wait: float, jobs: int):
        """`run_suites` with `ordered(wait)`, its `as_completed` wrapped to set the event once the collector
        has taken a result — the generator resumes only when the loop asks for the NEXT future."""
        job, consumed = ordered(wait)
        real = concurrent.futures.as_completed

        def collecting(fs, timeout=None):
            for fut in real(fs, timeout=timeout):
                yield fut
                consumed.set()
        concurrent.futures.as_completed = collecting
        try:
            return run_suites(names, job, jobs)
        finally:
            concurrent.futures.as_completed = real

    got = collected(["a", "b"], 10, 2)
    check("two suites run AT ONCE in a pool of two", got[0], ("problem", "a saw b"))
    check("outcomes come back in the given order, not completion order", [g[1] for g in got],
          ["a saw b", "b"])
    # backlog #506 (1): the case above once saw `b` finish first only when the scheduler let it (fixed by #495, above).
    # Here the completion order is FORCED a second way: `as_completed` yields the futures in reverse, so an
    # implementation returning completion order fails on every run, over THREE suites.
    _real_as_completed = concurrent.futures.as_completed

    def _reversed_completion(fs, timeout=None):
        concurrent.futures.wait(list(fs), timeout=timeout)
        return list(reversed(list(fs)))
    concurrent.futures.as_completed = _reversed_completion
    try:
        _forced = run_suites(["a", "b", "c"], lambda n: ("problem", n), 3)
    finally:
        concurrent.futures.as_completed = _real_as_completed
    check("backlog #506: outcomes come back in the given order when completion is forced to the reverse",
          [g[1] for g in _forced], ["a", "b", "c"])
    # The other value of `jobs`: a pool of one is serial, so `a` finishes before `b` starts.
    check("a pool of one runs the suites one at a time",
          [g[1] for g in collected(["a", "b"], 0.3, 1)], ["a ran alone", "b"])

    def crashing_job(name: str):
        if name == "boom":
            raise RuntimeError("worker died")
        return None

    got = run_suites(["boom", "fine"], crashing_job, 2)
    check("a worker that RAISES is CANNOT RUN, never a pass",
          got[0] is not None and got[0][0] == "cannot" and "worker died" in got[0][1], True)
    check("…and the other suites are still checked", got[1], None)

    # ── backlog #802: a run KILLED before its report has already named the suite that hung ──
    check("the heartbeat line names every suite in flight with its age, the OLDEST first (backlog #802)",
          (still_running({"a.py": 95.0, "b.py": 40.0}, 100.0), still_running({"c.py": 7.0}, 8.5)),
          ("still running: b.py (60 s), a.py (5 s)", "still running: c.py (1 s)"))
    check("the heartbeat is rare enough for a normal log and far inside CI's 15-minute step cap (backlog #802)",
          20 <= HEARTBEAT <= 60, True)
    with tempfile.TemporaryDirectory() as td:
        # A REAL `main` in a child, one suite at a time: `a_quick.py` finishes, then `b_hangs.py` starts LATE and
        # hangs. The child is SIGKILLed long before b's own 600 s, as a step cap would, so no verdict and no report
        # is ever printed. ⛔ stdout and stderr go to ONE FILE and the child is not unbuffered: a line left in a
        # buffer is lost with the process, which is what CI would see.
        root = Path(td)
        (root / "scripts").mkdir()
        decl = '"""x\n\n    --self-test  # 1 cases\n"""\nimport os, time\n'
        pidfile, log = root / "b.pid", root / "log"
        (root / "scripts/a_quick.py").write_text(decl + 'time.sleep(0.5)\nprint("1/1 passed")\n')
        (root / "scripts/b_hangs.py").write_text(
            decl + f"open({str(pidfile)!r}, 'w').write(str(os.getpid()))\ntime.sleep(60)\n")
        driver = (
            "import importlib.util, sys\nfrom pathlib import Path\n"
            f"sys.path.insert(0, {str(SCRIPTS)!r})\n"
            f"spec = importlib.util.spec_from_file_location('counts', {str(Path(__file__).resolve())!r})\n"
            "m = importlib.util.module_from_spec(spec)\nspec.loader.exec_module(m)\n"
            f"m.ROOT, m.HEARTBEAT = Path({str(root)!r}), 0.2\n"
            "m.POPULATION = frozenset({'a_quick.py', 'b_hangs.py'})\n"
            "sys.exit(m.main(['--jobs', '1']))\n")
        with log.open("w") as sink:
            child = subprocess.Popen([sys.executable, "-c", driver], stdout=sink, stderr=sink,
                                     env={k: v for k, v in os.environ.items() if k != "PYTHONUNBUFFERED"})
            try:
                # Up to 30 s for b to start, then up to 10 s for a line naming it: ticks are 0.2 s apart.
                deadline, hung_at = time.monotonic() + 30, None
                while child.poll() is None and time.monotonic() < deadline:
                    if hung_at is None and pidfile.exists() and pidfile.read_text():
                        hung_at = time.monotonic()
                        deadline = hung_at + 10
                    if hung_at is not None and "b_hangs.py" in log.read_text():
                        break
                    time.sleep(0.05)
            finally:
                child.kill()
                child.wait()
                if pidfile.exists() and pidfile.read_text():   # the hung suite has its own session
                    try:
                        os.kill(int(pidfile.read_text()), signal.SIGKILL)
                    except ProcessLookupError:
                        pass
        last = (log.read_text().splitlines() or [""])[-1]
        check("⭐ a run KILLED while a late-starting suite hangs has already printed its name, and its last line "
              "names no finished suite (backlog #802)",
              (child.returncode, re.sub(r"\d+ s", "N s", last)), (-signal.SIGKILL, "still running: b_hangs.py (N s)"))
    # The other half: a run that finishes inside one heartbeat says nothing, and leaves no heartbeat thread behind.
    import contextlib
    import io
    quiet, threads = io.StringIO(), threading.active_count()
    with contextlib.redirect_stderr(quiet):
        run_suites(["x", "y"], lambda n: None, 2)
        until = time.monotonic() + 5
        while threading.active_count() > threads and time.monotonic() < until:
            time.sleep(0.02)
    check("a run shorter than one heartbeat prints no heartbeat line, and its heartbeat thread ENDS (backlog #802)",
          (quiet.getvalue(), threading.active_count() > threads), ("", False))

    # ── #802 r1: the heartbeat ends WITH `run_suites`, however it ends ──
    def exiting_job(name: str):
        raise SystemExit(f"{name} left")

    threads = threading.active_count()
    try:
        left = str(run_suites(["x"], exiting_job, 1))
    except SystemExit as exc:
        left = str(exc)
    check("a job that raises SystemExit still propagates it, and no heartbeat thread is left (backlog #802 r1)",
          (left, threading.active_count() - threads), ("x left", 0))

    class HeldStderr(io.StringIO):
        """A stderr whose heartbeat write is held until `let_go` is set, or for `hold` seconds."""
        def __init__(self, hold: float):
            super().__init__()
            self.hold, self.writing, self.let_go = hold, threading.Event(), threading.Event()
            self.released: bool | None = None   # None: still held. Else: was `let_go` set, or did `hold` run out?

        def write(self, text: str) -> int:
            if not self.writing.is_set():
                self.writing.set()
                self.released = self.let_go.wait(self.hold)
            return super().write(text)

    def held_run(hold: float, join: float) -> tuple[bool, bool | None, str]:
        """A run whose job ends only once the heartbeat is INSIDE a write: (that happened, `released` and the text
        at the moment `run_suites` returned). `let_go` is set only after it returned."""
        err, saved = HeldStderr(hold), (HEARTBEAT, HEARTBEAT_JOIN)
        before = threading.active_count()
        globals()["HEARTBEAT"], globals()["HEARTBEAT_JOIN"] = 0.05, join
        try:
            with contextlib.redirect_stderr(err):
                run_suites(["x"], lambda n: err.writing.wait(15) and None, 1)
                seen = (err.writing.is_set(), err.released, err.getvalue()[:14])
        finally:
            globals()["HEARTBEAT"], globals()["HEARTBEAT_JOIN"] = saved
            err.let_go.set()
            until = time.monotonic() + 5
            while threading.active_count() > before and time.monotonic() < until:
                time.sleep(0.02)
        return seen

    # The write takes 1 s and the join may take 60, so load cannot redden this: only returning DURING the write can.
    check("a heartbeat line being written when the last suite ends is finished BEFORE run_suites returns "
          "(backlog #802 r1)", held_run(1, 60), (True, False, "still running:"))
    # The write is stuck for 15 s and the join gives up after 0.2, so `released` is None: it was still stuck.
    check("⭐ a heartbeat STUCK writing does not hold run_suites: the join gives up (backlog #802 r1)",
          held_run(15, 0.2), (True, None, ""))
    check("the real join waits long enough for a slow write and far less than CI's step cap (backlog #802 r1)",
          5 <= HEARTBEAT_JOIN <= 60, True)

    ran: list[str] = []
    try:
        twice = str(run_suites(["x", "y", "x"], ran.append, 2))
    except ValueError as exc:
        twice = str(exc)
    check("a suite named TWICE is refused by name before any suite runs (backlog #802 r1)",
          (twice, ran), ("run_suites: named more than once: x", []))

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "scripts").mkdir()
        decl = '"""x\n\n    --self-test  # 1 cases\n"""\nimport os, sys\n'
        homes = root / "homes"
        homes.mkdir()
        for n in ("h1.py", "h2.py"):
            (root / "scripts" / n).write_text(
                decl + f'open({str(homes / n)!r}, "w").write(os.environ["HOME"])\nprint("1/1 passed")\n')
        pinned = frozenset({"h1.py", "h2.py"})
        audit(root, pinned, cd, pc.child_env, jobs=2)
        seen = {n: (homes / n).read_text() if (homes / n).exists() else None for n in pinned}
        check("every suite runs under its OWN home, never a shared one",
              None not in seen.values() and seen["h1.py"] != seen["h2.py"], True)

        def fake(script: Path, env):
            if script.name == "h1.py":
                raise subprocess.TimeoutExpired("x", 600)
            raise OSError("cannot start")
        problems, cannot, _ = audit(root, pinned, cd, pc.child_env, jobs=2, run=fake)
        check("a TIMED-OUT suite in the pool is CANNOT RUN, never a pass",
              problems == [] and any(c.startswith("h1.py: --self-test did not finish") for c in cannot), True)
        check("a suite that cannot START is CANNOT RUN, never a pass",
              any(c.startswith("h2.py: the check itself crashed") for c in cannot), True)

        # backlog #869 r1 (CL-L1): the agreement line counts the suites that RAN TO A VERDICT — never a timed-out one.
        def one_hangs(script: Path, env):
            if script.name == "h1.py":
                raise subprocess.TimeoutExpired("x", 600)
            return (0, "1/1 passed", "")
        problems, cannot, agreed = audit(root, pinned, cd, pc.child_env, jobs=2, run=one_hangs)
        import contextlib
        import io
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = report(problems, cannot, agreed)
        check("backlog #869: one suite TIMED OUT, one agreed — the line counts 1, on stderr with the NOT RUN list",
              (agreed, rc, "1 suite(s) ran and agree" in err.getvalue(), out.getvalue()), (1, 2, True, ""))

    # ── backlog #869: the node half is NOT RUN without `node_modules`; the Python half keeps its verdict ──
    import contextlib
    import io
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "scripts").mkdir()
        decl = '"""x\n\n    --self-test  # 1 cases\n"""\n'
        for n in ("n.py", "p.py"):
            (root / "scripts" / n).write_text(decl)
        pinned, ran = frozenset({"n.py", "p.py"}), []

        def node_run(printed: str):
            def fake(script: Path, env):
                ran.append(script.name)
                # The node suite, run without node, is RED — what a fresh worktree saw (measured).
                return (1, "0/1 passed", "") if script.name == "n.py" else (0, printed, "")
            return fake
        problems, cannot, _ = audit(root, pinned, cd, pc.child_env, run=node_run("1/1 passed"),
                                    node_suites=frozenset({"n.py"}))
        check("⭐ node_modules ABSENT: the node suite is NOT RUN by name, never run and never red (backlog #869)",
              (problems, [c.split(":")[0] for c in cannot], "NOT RUN" in "".join(cannot), sorted(ran)),
              ([], ["n.py"], True, ["p.py"]))
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            absent_rc = report(problems, cannot)
        check("…and the whole run still exits 2 (NOT RUN), never a pass", absent_rc, 2)
        ran.clear()
        problems, cannot, _ = audit(root, pinned, cd, pc.child_env, run=node_run("2/2 passed"),
                                    node_suites=frozenset({"n.py"}))
        check("…and the Python half keeps its verdict: a drifting Python suite is still a problem, by name",
              ([p.split(":")[0] for p in problems], [c.split(":")[0] for c in cannot]), (["p.py"], ["n.py"]))
        # backlog #869 r1 (CX-H1 / CL-M1): the precondition is each PACKAGE, not the directory. An empty
        # `node_modules`, or one holding only `typescript/` (an interrupted `npm ci`), read the five RED (measured).
        (root / "node_modules").mkdir()
        for label, have in (("EMPTY", ()), ("holding only typescript", ("typescript",))):
            for pkg in have:
                (root / "node_modules" / pkg).mkdir()
                (root / "node_modules" / pkg / "package.json").write_text("{}")
            ran.clear()
            problems, cannot, _ = audit(root, pinned, cd, pc.child_env, run=node_run("1/1 passed"),
                                        node_suites=frozenset({"n.py"}))
            missing = [p for p in NODE_PACKAGES if p not in have]
            check(f"⭐ node_modules {label}: the node suite is NOT RUN by name, naming each missing package "
                  f"(backlog #869 r1)",
                  (problems, [c.split(":")[0] for c in cannot], sorted(ran),
                   f"missing {', '.join(missing)} under {root / 'node_modules'}" in "".join(cannot)),
                  ([], ["n.py"], ["p.py"], True))
        for pkg in NODE_PACKAGES:
            (root / "node_modules" / pkg).mkdir(exist_ok=True)
            (root / "node_modules" / pkg / "package.json").write_text("{}")
        ran.clear()
        problems, cannot, _ = audit(root, pinned, cd, pc.child_env, run=node_run("1/1 passed"),
                                    node_suites=frozenset({"n.py"}))
        check("node_modules PRESENT: the node suite runs and is judged like any other",
              (sorted(ran), [p.split(":")[0] for p in problems], cannot), (["n.py", "p.py"], ["n.py"], []))
        # backlog #869 r2 (R2-CL-L2): the probe is a FILE. A `package.json` that is a DIRECTORY is not an installed
        # package, so `.exists()` in its place would run the node suites over it and read them RED.
        half = root / "half"
        for pkg in NODE_PACKAGES:
            (half / "node_modules" / pkg).mkdir(parents=True)
            target = half / "node_modules" / pkg / "package.json"
            target.mkdir() if pkg == "jsdom" else target.write_text("{}")
        runs, why = node_half(half, ["n.py", "p.py"], frozenset({"n.py"}))
        check("⭐ a `package.json` that is a DIRECTORY counts as MISSING: the node suite is NOT RUN (backlog #869 r2)",
              (runs, [w.split(":")[0] for w in why], "missing jsdom under" in "".join(why)), (["p.py"], ["n.py"], True))
        # land-1208 fixture variation: node_half at a second root, names, node-suite set and package list. `half` has
        # no `left-pad`, so both node suites of three are NOT RUN naming it; `lp` has it, so its one node suite runs.
        lp = root / "lp"
        (lp / "node_modules" / "left-pad").mkdir(parents=True)
        (lp / "node_modules" / "left-pad" / "package.json").write_text("{}")
        lp_skip = node_half(half, ["a.py", "b.py", "c.py"], frozenset({"a.py", "c.py"}), ("left-pad",))
        lp_run = node_half(lp, names=["x.py"], node_suites=frozenset({"x.py"}), packages=("left-pad",))
        check("node_half reads every argument: the packages GIVEN are probed under the root GIVEN, and only the GIVEN "
              "node suites of the GIVEN names are NOT RUN (land-1208 fixture variation)",
              (lp_skip[0], [w.split(":")[0] for w in lp_skip[1]], all("missing left-pad under" in w for w in lp_skip[1]),
               lp_run), (["b.py"], ["a.py", "c.py"], True, (["x.py"], [])))
    check("every NODE_SUITES name is pinned in POPULATION (a stale name would skip nothing, silently)",
          sorted(NODE_SUITES - POPULATION), [])
    # backlog #869 r1 (CX-M1 / CL-L2): NODE_SUITES is hand-kept, so it is held against the suites' own source.
    # The marker (`node_marked`) cannot tell a package import from a bare `node` call, a `"node"` list entry or a
    # `node_modules` exclusion, so those suites are pinned BY NAME, with a reason, in NODE_BINARY_ONLY — the
    # marker itself is not widened or narrowed to fit. Bound: node reached only through another module is unseen.
    check("⭐ NODE_SUITES drift: the pinned suites the node marker finds, less NODE_BINARY_ONLY, EQUAL NODE_SUITES",
          node_drift({n: (SCRIPTS / n).read_text(encoding="utf-8") for n in sorted(POPULATION)},
                     NODE_SUITES, NODE_BINARY_ONLY),
          (sorted(NODE_SUITES), [], []))
    # backlog #869 r2 (R2-CL-L1): the STALE half — a NODE_BINARY_ONLY name whose source no longer carries the marker
    # (renamed, or it stopped naming node) — is empty on the live tree, so it is driven over a fixture here.
    check("…and a NODE_BINARY_ONLY name whose source lost the marker is reported STALE, by name (backlog #869 r2)",
          node_drift({"real.py": 'run(["node", x])', "gone.py": "print(1)"}, frozenset({"real.py"}),
                     {"gone.py": "why"}),
          (["real.py"], ["gone.py"], []))
    check("…and the marker is the stated one: a `\"node\"` argv or a `node_modules` path, nothing else",
          sorted(node_marked({"a": 'run(["node", x])', "b": "p / 'node_modules' / 'jsdom'",
                              "c": "nodes = 1  # node", "d": 'run(["deno", x])'})), ["a", "b"])
    check("…and at a second corpus: a single-quoted 'node' is marked, a module that never names node is not",
          sorted(node_marked({"e": "argv = ['node', 'x.js']", "f": "import os"})), ["e"])

    # ── PR #487 r1: a run that could not complete, and what `main` reports ──
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        limits: dict[str, float | None] = {}

        def once_ready(name: str, run):
            """(what `run()` returns, whether the suite `name` wrote `<name>.ready` before its time limit began). The
            limit starts when the suite is ready, so a slow start of Python changes nothing (backlog #1095). The limit
            that the suite was given is kept in `limits`."""
            real, was_ready = subprocess.Popen, []

            class Ready(real):
                def communicate(self, input=None, timeout=None):
                    if not was_ready:       # ⛔ no `poll` here: it would reap a suite that has already exited
                        until = time.monotonic() + 60
                        while not (root / f"{name}.ready").exists() and time.monotonic() < until:
                            time.sleep(0.02)
                        was_ready.append((root / f"{name}.ready").exists())
                        limits[name] = timeout
                    return super().communicate(input, timeout)
            subprocess.Popen = Ready
            try:
                return run(), was_ready == [True]
            finally:
                subprocess.Popen = real

        # The helper IGNORES SIGTERM, so only the SIGKILL that follows it can remove the helper. The suite is ready once
        # the helper ignores it.
        pidfile = root / "helper.pid"
        (root / "ignores.py").write_text(
            "import signal, sys, time\nsignal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
            "open(sys.argv[1], 'w').close()\ntime.sleep(60)\n")
        (root / "hangs.py").write_text(
            "import os, subprocess, sys, time\n"
            f"h = subprocess.Popen([sys.executable, {str(root / 'ignores.py')!r}, {str(root / 'hangs.py.part')!r}])\n"
            f"open({str(pidfile)!r}, 'w').write(str(h.pid))\n"
            f"while not os.path.exists({str(root / 'hangs.py.part')!r}):\n    time.sleep(0.01)\n"
            f"open({str(root / 'hangs.py.ready')!r}, 'w').close()\n"
            "time.sleep(60)\n")

        def hangs() -> bool | str:
            try:
                run_self_test(root / "hangs.py", dict(os.environ), timeout=0.4, grace=0.2)
            except subprocess.TimeoutExpired:
                return True
            except OSError as exc:  # a refusal that escapes `kill_group` is a red case, not the end of the suite
                return repr(exc)
            return False
        timed_out = once_ready("hangs.py", hangs)
        helper = int(pidfile.read_text()) if pidfile.exists() else None
        gone = False
        for _ in range(40):
            try:
                os.kill(helper, 0) if helper else None
            except ProcessLookupError:
                gone = True
                break
            time.sleep(0.05)
        if helper and not gone:
            os.kill(helper, signal.SIGKILL)   # never leave the probe's own helper behind
        check("a TIMED-OUT suite's descendants are killed with it, never left running",
              (timed_out, helper is not None, gone), ((True, True), True, True))

        # ── backlog #917: a group that REFUSES a signal. macOS refuses one to a group of exited, unreaped processes and
        # Linux accepts it, so the answers are INJECTED: each row is (to SIGTERM, to the SIGKILLs, to the probes after
        # the reap), the last of a list repeated, an exception refusing; then how many SIGKILLs the group must be sent.
        # An accepted signal is really sent, to the suite's own group.
        refused, no_group = PermissionError(1, "Operation not permitted"), ProcessLookupError(3, "No such process")

        def past(outcome: tuple[str, str] | None) -> tuple[str, str] | None:
            """The outcome without the fixed sentence of `evidence`. One case holds that sentence; the others look past it."""
            return outcome and (outcome[0], outcome[1].replace(f"\n{EVIDENCE_INDENT}{EVIDENCE_NOTE}", ""))

        def timed_out_suite(name: str, answers=None, timeout: float = 0.05, grace: float = 0.1):
            """(the outcome `run_suites` gives a suite that outlives `timeout`, the signals its group was sent)."""
            real, sent = os.killpg, []
            term, kills, probes = answers or (None, (), ())
            left_of = {signal.SIGTERM: [term], signal.SIGKILL: list(kills), 0: list(probes)}

            def answering(pgid: int, sig: int) -> None:
                answer = left_of[sig].pop(0) if len(left_of[sig]) > 1 else left_of[sig][0]
                if sig:
                    sent.append(sig)
                if answer is not None:
                    raise answer
                if sig:
                    with contextlib.suppress(OSError):      # this platform's own answer is not the one under test
                        real(pgid, sig)
            if answers:
                os.killpg = answering
            try:
                return past(run_suites([name], lambda n: check_one(
                    root / n, dict(os.environ), cd,
                    run=lambda s, env: run_self_test(s, env, timeout=timeout, grace=grace)), 1)[0]), sent
            finally:
                os.killpg = real

        (root / "sleeps.py").write_text("import time\ntime.sleep(60)\n")
        nothing = "".join(f"\n{EVIDENCE_INDENT}nothing on its {name}" for name in ("stdout", "stderr"))
        finished_not = ("cannot", "sleeps.py: --self-test did not finish. NOT CHECKED." + nothing)
        for label, answers, kills in (
                ("it died on SIGTERM (macOS)", (None, [refused], [no_group]), 1),
                ("it had exited before SIGTERM (macOS)", (refused, [refused], [no_group]), 1),
                ("no such group at the SIGKILL", (None, [no_group], [no_group]), 1),
                ("a process being forked outlived the first SIGKILLs", (None, [None] * 4 + [refused], [no_group]), 5),
                ("a killed helper is reaped a moment later (macOS)",
                 (None, [None, refused], [refused] * 12 + [no_group]), 2),
                ("a killed helper is reaped a moment later (Linux)", (None, [None], [None] * 12 + [no_group]), 20)):
            check(f"⭐ backlog #917: a timed-out suite \"did not finish\", whatever its group answers: {label}",
                  timed_out_suite("sleeps.py", answers), (finished_not, [signal.SIGTERM] + [signal.SIGKILL] * kills))
        left = ("cannot", "sleeps.py: --self-test did not finish, and its process group was not seen to end: a process "
                          "in it may still be running. NOT CHECKED." + nothing)
        for label, answers, kills in (
                ("the whole group refuses both signals", (refused, [refused], [refused]), 1),
                ("the suite took them, another user's helper is left", (None, [None], [refused]), 20),
                ("SIGKILL was refused and the group still answers", (None, [refused], [None]), 1),
                ("every signal was accepted and the group still answers", (None, [None], [None]), 20),
                ("a probe was refused and the next one accepted", (None, [None], [refused, None]), 20)):
            check(f"⭐ backlog #917: a process that may be ALIVE is never reported as gone: {label}",
                  timed_out_suite("sleeps.py", answers), (left, [signal.SIGTERM] + [signal.SIGKILL] * kills))
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            rcs = [report([], [why]) for _, why in (finished_not, left)]
        check("backlog #917: ...and either way the run exits 2", rcs, [2, 2])

        class Unkillable:
            """A suite that outlives every signal and refuses a kill of its own: waiting for it would never end."""
            def __init__(self, pid: int):
                self.pid, self.waited = pid, False

            def communicate(self, timeout):
                raise subprocess.TimeoutExpired("x", timeout)

            def kill(self):
                raise refused

            def wait(self):
                self.waited = True
        real, stuck, emptied = os.killpg, Unkillable(2 ** 22 + 1), Unkillable(2 ** 22 + 2)  # no real process has these

        def refusing(pgid: int, sig: int) -> None:
            raise refused if pgid == stuck.pid else no_group
        os.killpg = refusing
        try:
            gone = [kill_group(stuck, 0.1), kill_group(emptied, 0.05)]     # the second: the same, but no such group
        except OSError as exc:
            gone = repr(exc)
        finally:
            os.killpg = real
        check("backlog #917: a suite that itself refuses the kill is not waited for, and is not gone",
              (gone, stuck.waited, emptied.waited), ([False, True], False, False))

        def waits(grace: float) -> list[float]:
            """What `kill_group` waits, on a clock that does not run, for a suite and a group that accept every signal
            and never end: [after SIGTERM, among the SIGKILLs, for the reap, among the probes]."""
            spent, phase = {}, [None]

            def spend(seconds: float) -> None:
                spent[phase[0]] = spent.get(phase[0], 0) + seconds

            class Endless(Unkillable):
                def communicate(self, timeout):
                    phase[0] = "reap"
                    spend(timeout)
                    raise subprocess.TimeoutExpired("x", timeout)
            real, real_sleep = os.killpg, time.sleep
            os.killpg, time.sleep = (lambda pgid, sig: phase.__setitem__(0, sig)), spend
            try:
                kill_group(Endless(2 ** 22 + 1), grace)
            finally:
                os.killpg, time.sleep = real, real_sleep
            return [round(spent.get(p, 0), 6) for p in (signal.SIGTERM, signal.SIGKILL, "reap", 0)]
        check("backlog #917: the SIGKILLs and the probes are spread over time, and the whole wait is three times `grace`",
              [waits(1.0), waits(2.0)], [[1.0, 0.1, 1.0, 0.9], [2.0, 0.2, 2.0, 1.8]])

        # The same two macOS shapes with REAL signals (Linux accepts them, and must say the same). The first suite
        # sleeps. The second exits at once and leaves a helper OUTSIDE its group that holds its output open, so it never
        # "finishes". The third stops inside a UTF-8 character. ⛔ Each of the three reaches its state before its time
        # limit begins, or the case is red: a suite killed on its way there passed for the wrong reason (review r1, X1-L2).
        def ready_then_cut(name: str) -> tuple[tuple[str, str] | None, bool]:
            return once_ready(name, lambda: timed_out_suite(name, timeout=0.3, grace=0.2)[0])
        # The helper is ready once its parent is no longer the suite: the suite has exited.
        (root / "helper.py").write_text(
            "import os, sys, time\n"
            "while os.getppid() == int(sys.argv[1]):\n    time.sleep(0.01)\n"
            "open(sys.argv[2] + '.part', 'w').write(str(os.getpid()))\n"
            "os.replace(sys.argv[2] + '.part', sys.argv[2])\n"
            "time.sleep(60)\n")
        ready = root / "escapes.py.ready"
        (root / "escapes.py").write_text(
            "import os, subprocess, sys\n"
            f"subprocess.Popen([sys.executable, {str(root / 'helper.py')!r}, str(os.getpid()), {str(ready)!r}], "
            "start_new_session=True)\n")
        (root / "dies.py").write_text(
            f"import time\nopen({str(root / 'dies.py.ready')!r}, 'w').close()\ntime.sleep(60)\n")
        real_runs = [ready_then_cut("dies.py"), ready_then_cut("escapes.py")]
        if ready.exists():
            with contextlib.suppress(ProcessLookupError):
                os.kill(int(ready.read_text()), signal.SIGKILL)     # never leave the probe's helper behind
        check("⭐ backlog #917: with real signals, a suite that was still running and one that had already exited both "
              "\"did not finish\"", real_runs,
              [(("cannot", f"{n}: --self-test did not finish. NOT CHECKED." + nothing), True) for n in ("dies.py", "escapes.py")])
        cut = "import sys, time\nsys.stdout.buffer.write(b'ok \\xe2\\x9c')\nsys.stdout.flush()\n"
        (root / "cut.py").write_text(cut + f"open({str(root / 'cut.py.ready')!r}, 'w').close()\ntime.sleep(60)\n")
        (root / "cut_ends.py").write_text(cut + "sys.exit(3)\n")
        try:
            ended = run_self_test(root / "cut_ends.py", dict(os.environ), timeout=60, grace=1.0)
        except UnicodeDecodeError as exc:
            ended = repr(exc)
        check("backlog #917: output that stops inside a UTF-8 character is not a crash of the check, whether the suite "
              "timed out or ended", (ready_then_cut("cut.py"), ended),
              ((("cannot", "cut.py: --self-test did not finish. NOT CHECKED.\n"
                           f"{EVIDENCE_INDENT}its stdout, 4 character(s):\n"
                           f"{EVIDENCE_INDENT}{EVIDENCE_QUOTE}ok \ufffd\n{EVIDENCE_INDENT}nothing on its stderr"), True), (3, "ok \ufffd", "")))
        # backlog #1029: a suite that hangs shows what it printed before the kill, from both its streams. It prints later
        # than its 0.3 s limit, as under a slow start of Python: a limit that began with the process would find nothing.
        (root / "hangs_red.py").write_text(
            "import sys, time\ntime.sleep(0.8)\nprint('[FAIL] case delta\\nwaiting', end='', flush=True)\n"
            "print('[FAIL] case epsilon', file=sys.stderr, flush=True)\n"
            f"open({str(root / 'hangs_red.py.ready')!r}, 'w').close()\ntime.sleep(60)\n")
        check("backlog #1029: a TIMED-OUT suite's verdict carries what it printed on each stream before the kill",
              ready_then_cut("hangs_red.py"),
              (("cannot", "hangs_red.py: --self-test did not finish. NOT CHECKED.\n"
                          + "\n".join(EVIDENCE_INDENT + ln for ln in (
                              "its stdout, 25 character(s):", f"{EVIDENCE_QUOTE}[FAIL] case delta", f"{EVIDENCE_QUOTE}waiting",
                              "its stderr, 20 character(s):", f"{EVIDENCE_QUOTE}[FAIL] case epsilon"))), True))
        check("backlog #1095: a suite is given the time limit that was asked for, no more and no less",
              limits, {"hangs.py": 0.4, **dict.fromkeys(("dies.py", "escapes.py", "cut.py", "hangs_red.py"), 0.3)})

        def left_running(script: Path, env: dict[str, str]):
            raise LeftRunning("x", 1, b"[FAIL] case zeta\n", None)

        class Survivor:
            """A timed-out suite with output, whose group `kill_group` reports as not gone."""
            def __init__(self, *args, **kwargs): pass

            def communicate(self, timeout):
                raise subprocess.TimeoutExpired("x", timeout, b"out", b"err")
        saved_popen, saved_kill = subprocess.Popen, globals()["kill_group"]
        subprocess.Popen, globals()["kill_group"] = Survivor, lambda proc, grace: False
        try:
            run_self_test(root / "x.py", {})
            kept = None
        except subprocess.TimeoutExpired as exc:
            kept = (type(exc).__name__, exc.output, exc.stderr)
        finally:
            subprocess.Popen, globals()["kill_group"] = saved_popen, saved_kill
        check("backlog #1029: ...and so does a suite whose process group may still be running",
              ((past(check_one(root / "x.py", {}, cd, run=left_running)) or ("", ""))[1].split("\n")[1:], kept),
              ([EVIDENCE_INDENT + ln for ln in (
                  "its stdout, 17 character(s):", f"{EVIDENCE_QUOTE}[FAIL] case zeta", "nothing on its stderr")],
               ("LeftRunning", b"out", b"err")))

        (root / "dies.py").write_text(
            "import os, signal\nprint('1/1 passed', flush=True)\nos.kill(os.getpid(), signal.SIGKILL)\n")
        got = past(check_one(root / "dies.py", dict(os.environ), cd))
        check("a suite KILLED BY A SIGNAL is CANNOT RUN even after printing a passing count",
              got is not None and got[0] == "cannot" and got[1].startswith(
                  "dies.py: --self-test was killed by signal 9"), True)
        check("backlog #1029: ...and that verdict shows what it printed before the signal",
              got and got[1].split("\n")[1:],
              [f"{EVIDENCE_INDENT}its stdout, 11 character(s):", f"{EVIDENCE_INDENT}{EVIDENCE_QUOTE}1/1 passed",
               f"{EVIDENCE_INDENT}nothing on its stderr"])

        # The contrasting inputs: a suite that FINISHES returns its own rc and output, under the env
        # it was given; and a count the docstring disagrees with is a named problem.
        (root / "echo.py").write_text("import os, sys\nprint(os.environ['MARK'])\nprint('e', file=sys.stderr)\nsys.exit(3)\n")
        check("a suite that finishes in time returns its rc and output, under the env it was given",
              run_self_test(root / "echo.py", {**os.environ, "MARK": "m7"}, timeout=60, grace=1.0),
              (3, "m7\n", "e\n"))
        (root / "drifts.py").write_text('"""x"""\n')
        check("a printed count the docstring disagrees with is a problem, by name",
              [part.split("\n")[0] for part in check_one(
                  root / "drifts.py", {}, lambda doc, total: f"declares 2, printed {total}",
                  run=lambda script, env: (0, "1/1 passed", ""))],
              ["problem", "drifts.py: declares 2, printed 1"])

        # backlog #1029: a red suite's verdict carries its own evidence, through `check_one`, never the helper alone.
        bare = ("drifts.py: --self-test exited 1 — its own cases are red, so its declared count proves nothing. "
                "Fix the suite first.")

        def under(out: str, err: str = "") -> list[str] | str:
            """The lines under the red suite's ✗ line, unindented and unquoted; the whole verdict if that line is not the usual one."""
            kind, why = past(check_one(root / "drifts.py", {}, cd, run=lambda script, env: (1, out, err))) or ("", "")
            first, *rest = why.split("\n")
            return [ln.removeprefix(EVIDENCE_INDENT).removeprefix(EVIDENCE_QUOTE) for ln in rest] if (kind, first) == ("problem", bare) else why
        silent = "nothing on its stderr"
        check("⭐ backlog #1029 r4: each stream is shown apart and whole, line by line, and an empty one is said to be empty",
              [under("  ok 1\n\n[FAIL] a\n\tgot: 1\nok: the database is corrupt\nprogress", "\x1b[31mlast words\n"),
               under("", "e\n"), under("only line\n"), under("")],
              [["its stdout, 61 character(s):", "  ok 1", "", "[FAIL] a", "\tgot: 1", "ok: the database is corrupt",
                "progress", "its stderr, 16 character(s):", "\x1b[31mlast words"],
               ["nothing on its stdout", "its stderr, 2 character(s):", "e"],
               ["its stdout, 10 character(s):", "only line", silent], ["nothing on its stdout", silent]])
        check("backlog #1033: whitespace at the end of a stream is shown and counted, and a stream of only whitespace is "
              "not called empty",
              [under(" \t\n"), under("\n"), under("[FAIL] a \t\n\n")],
              [["its stdout, 3 character(s):", " \t", silent], ["its stdout, 1 character(s):", "", silent],
               ["its stdout, 12 character(s):", "[FAIL] a \t", "", silent]])
        # GitHub's runner trims a line's start and obeys a `::command::`; it ends a line at a carriage return too, and
        # a suite's output keeps its own, whether the suite ended or timed out.
        check("⭐ backlog #1033: every quoted line starts with a visible bar, a line that follows a carriage return "
              "included, so CI's runner obeys no `::` command in it",
              past(check_one(root / "drifts.py", {}, cd, run=lambda script, env: (
                  1, "::error::oops\n  ::add-mask::a\n10%\r::add-mask::b\nend\n", "::stop-commands::t\n")))[1].split("\n")[1:],
              ["      its stdout, 52 character(s):", "      | ::error::oops", "      |   ::add-mask::a", "      | 10%",
               "      | ::add-mask::b", "      | end", "      its stderr, 19 character(s):", "      | ::stop-commands::t"])
        check("⭐ backlog #1033: a workflow command in the older `##[` form, which the runner obeys anywhere in a line, is shown broken by a "
              "backslash", under("x ##[error]a ##[debug]b\n"),
              ["its stdout, 24 character(s):", "x ##[\\error]a ##[\\debug]b", silent])
        # backlog #1033 review r1 (CX-1, CX-3, CL-2). The sentence is spelled out HERE and nowhere else in the suite.
        note = "      counted as printed; shown with every line end as a line break and a `\\` after each `##[`:"

        def progress(script: Path, env: dict[str, str]):
            raise subprocess.TimeoutExpired("x", 1, b"10%\r20%\r\nx ##[error]y\r\n", None)
        check("⭐ backlog #1033 r1: each count is of what the suite printed, a carriage return and the last line end "
              "included, and one sentence says what the display changes",
              [check_one(root / "drifts.py", {}, cd, run=run)[1].split("\n")[1:]
               for run in (lambda script, env: (1, "a\r\nb", "x\n"), progress)],
              [[note, "      its stdout, 4 character(s):", "      | a", "      | b",
                "      its stderr, 2 character(s):", "      | x"],
               [note, "      its stdout, 23 character(s):", "      | 10%", "      | 20%", "      | x ##[\\error]y",
                "      nothing on its stderr"]])
        (root / "crlf.py").write_text("import sys\nsys.stdout.buffer.write(b'a\\r\\nb')\nsys.stderr.buffer.write(b'c\\r')\nsys.exit(1)\n")
        check("⭐ backlog #1033 r1: a suite that ENDED hands over its carriage returns too, not Python's translation of them",
              run_self_test(root / "crlf.py", dict(os.environ), timeout=60, grace=1.0), (1, "a\r\nb", "c\r"))
        check("backlog #1033 r1: ...and its tally is read as before, whichever line end follows it",
              [check_one(root / "drifts.py", {}, lambda doc, total: f"printed {total}",
                         run=lambda script, env, out=out: (0, out, ""))[1].split("\n")[0]
               for out in ("7/7 passed\r\n", "10%\r8/8 passed\r")],
              ["drifts.py: printed 7", "drifts.py: printed 8"])
        # CX-2: whatever the report prints that it did not write itself. ⛔ ONE sample for EVERY place that prints such a
        # text, holding all that `neutral` changes: a lone carriage return, a line feed and a `##[`. With a value picked
        # per case, a place could lose half of `neutral` and stay green (5 of 9 did; the round 3 architecture review).
        hostile = "a\r::error::b ##[error]c\nd"
        safe = "a\n      | ::error::b ##[\\error]c\n      | d"
        check("⭐ backlog #1033 r1: the verdict line shows the suite's own NAME with its workflow commands broken",
              check_one(root / f"{hostile}.py", {}, cd, run=lambda script, env: (1, "ok", ""))[1].split(": --self-test")[0],
              f"{safe}.py")

        def dies_saying(name: str):
            raise RuntimeError(hostile)
        check("⭐ backlog #1033 r1: ...and so does the line for a check that crashed, its exception's text included",
              run_suites([f"{hostile}.py"], dies_saying, 1),
              [("cannot", f"{safe}.py: the check itself crashed (RuntimeError: {safe}). NOT CHECKED.")])
        odd = root / "odd"
        (odd / "scripts").mkdir(parents=True)
        for name in (f"{hostile}new.py", f"{hostile}node.py"):
            (odd / "scripts" / name).write_text('"""x\n\n    --self-test  # 1 cases\n"""\n')
        problems, cannot, _ = audit(odd, frozenset({f"{hostile}node.py", f"{hostile}gone.py"}), cd, pc.child_env,
                                    node_suites=frozenset({f"{hostile}node.py"}))
        check("⭐ backlog #1033 r1: ...and so does a line about a suite that was not run: one missing from the population, "
              "one missing on disk, one that needs `node_modules`",
              [line.split(": ")[0] for line in problems + cannot],
              [f"{safe}gone.py", f"{safe}new.py", f"{safe}node.py"])
        check("⭐ backlog #1033 r1: ...and so does the heartbeat line", still_running({f"{hostile}.py": 0.0}, 1.0),
              f"still running: {safe}.py (1 s)")

        def long(n: int, m: int) -> list[str | tuple[int, str, str]]:
            """`under` for an `n`-character stdout and an `m`-character stderr, a long line as (length, first, last)."""
            return [(len(ln), ln[0], ln[-1]) if len(ln) > 99 else ln
                    for ln in under(*("<" + "x" * (size - 2) + ">" for size in (n, m)))]
        check("⭐ backlog #1029 r4: each stream has its own 200,000 characters; over that its END is shown, and how much is not",
              [long(199_999, 200_000), long(200_001, 200_000), long(150_000, 200_345)],
              [["its stdout, 199999 character(s):", (199_999, "<", ">"),
                "its stderr, 200000 character(s):", (200_000, "<", ">")],
               ["its stdout, 200001 character(s), the first 1 NOT SHOWN:", (200_000, "x", ">"),
                "its stderr, 200000 character(s):", (200_000, "<", ">")],
               ["its stdout, 150000 character(s):", (150_000, "<", ">"),
                "its stderr, 200345 character(s), the first 345 NOT SHOWN:", (200_000, "x", ">")]])
        # Round 3 (CL-2): 200,012 characters as printed and 200,010 once each CRLF is one line break. The cut is of the
        # first, so what is shown starts exactly at the `<`.
        check("backlog #1033 r3: the cut too is of the text as it came: carriage returns move neither where it falls nor how "
              "many characters it says are not shown",
              [(len(ln), ln[0], ln[-1]) if len(ln) > 99 else ln
               for ln in under("0123456789\r\n<" + "x" * 199_995 + ">\r\nz")],
              ["its stdout, 200012 character(s), the first 12 NOT SHOWN:", (199_997, "<", ">"), "z", silent])
        check("backlog #1029: a suite whose count agrees shows none of its output, even a [FAIL] line",
              check_one(root / "drifts.py", {}, lambda doc, total: None,
                        run=lambda script, env: (0, "[FAIL] a demo of the failure line\n1/1 passed\n", "a warning")), None)

        def ends(rc: int | type, tally: str = ""):
            """A run that prints evidence on both streams, then ends with `rc`, or times out as that exception."""
            def run(script: Path, env: dict[str, str]) -> tuple[int, str, str]:
                out, err = f"[FAIL] a\n  cause\n{tally}", "last words\n"
                if isinstance(rc, int):
                    return rc, out, err
                raise rc("x", 1, out.encode(), err.encode())
            return run
        endings = {"and its process group was not seen to end": ends(LeftRunning),
                   "--self-test did not finish. NOT": ends(subprocess.TimeoutExpired),
                   "killed by signal 9": ends(-9), "exited 4": ends(4), "exited 1": ends(1),
                   "printed no `N/M": ends(0), "declares 2, printed 1": ends(0, "1/1 passed\n")}
        shown = [(check_one(root / "drifts.py", {}, lambda doc, total: f"declares 2, printed {total}", run=run)
                  or ("", ""))[1].split("\n") for run in endings.values()]
        check("⭐ backlog #1029 r2: each of the seven verdicts that are not a pass shows the suite's output, from both streams",
              [(words in first, [ln for ln in rest if ln.strip(" |") in ("[FAIL] a", "cause", "last words")])
               for words, (first, *rest) in zip(endings, shown)],
              [(True, [EVIDENCE_INDENT + EVIDENCE_QUOTE + ln for ln in ("[FAIL] a", "  cause", "last words")])] * 7)

        def first_line(rc: int, out: str, err: str) -> str | None:
            got = check_one(root / "drifts.py", {}, lambda doc, total: f"printed {total}",
                            run=lambda script, env: (rc, out, err))
            return got and got[1].split(".py: ")[1].split(",")[0].split("\n")[0]
        check("⭐ backlog #1029 r2: a verdict is read from stdout + stderr joined bare, as before #1029: two counts that "
              "run together are no count, and a digit before a NOT RUN line is part of it",
              [first_line(0, "80/80 passed", "81/81 passed\n"), first_line(0, "80/80 passed\n", "81/81 passed\n"),
               first_line(4, "1", "2 cases NOT RUN\n")],
              ["--self-test printed no `N/M … passed` line", "printed 81", "--self-test exited 4 — 12 cases NOT RUN"])

        # Review r1: every case above stops at `check_one`, so `report` could drop the evidence with the suite green.
        # This one is the whole path: real suites, `run_self_test`, `audit` and what `report` PRINTS.
        (root / "scripts").mkdir()
        decl = '"""x\n\n    --self-test  # 1 cases\n"""\nimport os, signal, sys, time\n'
        suites = {
            # The first by name ends last, so in the pool the order of the report is not the order of completion.
            "a_red.py": "time.sleep(0.4)\nprint('  [FAIL] case one\\n    ok: is what it said\\nout end', end='')\n"
                        "sys.stderr.write('[FAIL] case two\\n')\nsys.exit(1)\n",
            "b_crash.py": "print('[FAIL] a demo')\nraise RuntimeError('planted cause')\n",
            "c_killed.py": "print('[FAIL] case three', flush=True)\nsys.stderr.write('last words\\n')\nsys.stderr.flush()\n"
                           "os.kill(os.getpid(), signal.SIGKILL)\n",
            "d_notrun.py": "print('NOT RUN: case four — no page\\n1 cases NOT RUN')\nsys.exit(4)\n",
            "f_drifts.py": "print('[FAIL] case five\\n  cause: lost data\\n2/2 passed')\n",
            "g_uncounted.py": "print('[FAIL] case six\\n  cause: no tally')\n",
            "e_green.py": "print('[FAIL] a green demo\\n1/1 passed')\nsys.stderr.write('a warning\\n')\n"}
        for name, src in suites.items():
            (root / "scripts" / name).write_text(decl + src)
        far = root / "far"      # suites whose cause is past character 1,000 of what they print
        (far / "scripts").mkdir(parents=True)
        far_suites = {"a_red.py": "print('A' * 2000 + ' cause one')\nsys.exit(1)\n",
                      "b_uncounted.py": "print('B' * 2000 + ' cause two')\n"}
        for name, src in far_suites.items():
            (far / "scripts" / name).write_text(decl + src)

        def printed_report(jobs: int, root: Path = root, suites: dict[str, str] = suites) -> tuple[int, dict[str, list[str]], dict[str, list[str]]]:
            """(exit code, stdout, stderr) of `report` over the real suites, each stream as {verdict line: lines under it}."""
            result = audit(root, frozenset(suites), cd, pc.child_env, jobs=jobs)
            streams = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(streams[0]), contextlib.redirect_stderr(streams[1]):
                rc = report(*result)
            split = []
            for stream in streams:
                under_line: dict[str, list[str]] = {}
                name = ""
                for ln in stream.getvalue().replace(f"{EVIDENCE_INDENT}{EVIDENCE_NOTE}\n", "").split("\n"):
                    if ln.startswith(("  ✗ ", "  ? ")):
                        name = ln[2:].split(":")[0]
                        under_line[name] = []
                    elif name and ln.startswith(EVIDENCE_INDENT):
                        under_line[name].append(ln.removeprefix(EVIDENCE_INDENT).removeprefix(EVIDENCE_QUOTE))
                split.append(under_line)
            return rc, split[0], split[1]
        printed = [printed_report(1), printed_report(4)]
        crash = "RuntimeError: planted cause"
        check("⭐ backlog #1029 r1: the PRINTED report has each red suite's evidence, from both streams, under its own ✗ line",
              [(rc, list(red), red.get("✗ a_red.py"), [ln for ln in red.get("✗ b_crash.py", []) if ln in (
                  "[FAIL] a demo", crash)], red.get("✗ f_drifts.py")) for rc, red, _ in printed],
              [(2, ["✗ a_red.py", "✗ b_crash.py", "✗ f_drifts.py"],
                ["its stdout, 49 character(s):", "  [FAIL] case one", "    ok: is what it said", "out end",
                 "its stderr, 16 character(s):", "[FAIL] case two"],
                ["[FAIL] a demo", crash],
                ["its stdout, 47 character(s):", "[FAIL] case five", "  cause: lost data", "2/2 passed", silent])] * 2)
        check("⭐ backlog #1029 r1: the PRINTED report has each CANNOT RUN suite's evidence under its own ? line, and nothing "
              "of a green suite",
              [stopped for _, _, stopped in printed],
              [{"? c_killed.py": ["its stdout, 18 character(s):", "[FAIL] case three",
                                  "its stderr, 11 character(s):", "last words"],
                "? d_notrun.py": ["its stdout, 45 character(s):", "NOT RUN: case four — no page", "1 cases NOT RUN", silent],
                "? g_uncounted.py": ["its stdout, 34 character(s):", "[FAIL] case six", "  cause: no tally", silent]}] * 2)
        check("backlog #1033: the PRINTED report shows a cause past character 1,000, of a red suite and of a CANNOT RUN one",
              printed_report(1, far, far_suites),
              (2, {"✗ a_red.py": ["its stdout, 2011 character(s):", "A" * 2000 + " cause one", silent]},
               {"? b_uncounted.py": ["its stdout, 2011 character(s):", "B" * 2000 + " cause two", silent]}))

        # Explain wave 1, plan Task 8 (spec §8 Q8-A): rc 4 is "every case that ran passed; N cases NOT RUN". Its
        # tally counts only the cases that RAN, so it cannot be held to the declared count: CANNOT RUN, by count.
        (root / "notrun.py").write_text(
            "import sys\nprint('NOT RUN: a case — its page is absent')\nprint('3 cases NOT RUN')\n"
            "print('5/5 self-test cases passed')\nsys.exit(4)\n")
        import contextlib
        import io
        got = check_one(root / "notrun.py", dict(os.environ), cd)
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            rc4 = report([], [got[1]] if got and got[0] == "cannot" else [])
        check("⭐ a suite that exits 4 is CANNOT RUN (exit 2), naming NOT RUN and its count (explain wave 1 Task 8)",
              (got and got[0], got is not None and "NOT RUN" in got[1] and "3 cases" in got[1], rc4),
              ("cannot", True, 2))
        (root / "notrun_red.py").write_text(
            "import sys\nprint('NOT RUN: a case — x')\nprint('1 cases NOT RUN')\nprint('4/5 passed')\nsys.exit(1)\n")
        got = check_one(root / "notrun_red.py", dict(os.environ), cd)
        check("...while a suite with a FAILED case and a NOT RUN is still red (a failure outranks a NOT RUN)",
              got and got[0], "problem")

    import contextlib
    import io
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = report(["red.py: drift"], ["hung.py: did not finish"])
    check("with a CANNOT RUN suite the red suites are STILL printed, and rc is 2",
          (rc, "red.py: drift" in out.getvalue(), "hung.py" in err.getvalue()), (2, True, True))
    with contextlib.redirect_stdout(io.StringIO()):
        alone = (report(["red.py: drift"], []), report([], []))
    check("red suites alone are rc 1, nothing wrong is rc 0", alone, (1, 0))
    # backlog #869 r1 (CL-L1): the agreement line is never printed beside a red suite, and never claims agreement
    # when NOTHING ran (`--only` on node suites with no `node_modules`).
    lines = []
    for args in ((["red.py: drift"], ["hung.py: x"], 3), ([], ["n.py: NOT RUN"], 0), ([], ["n.py: NOT RUN"], 2)):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            report(*args)
        lines.append([ln for ln in (out.getvalue() + err.getvalue()).splitlines() if "suite(s) ran" in ln or "no suite ran" in ln])
    check("backlog #869: the agreement line — absent beside a red suite; 0 ran says so; 2 ran says 2",
          lines, [[], ["no suite ran to a verdict — nothing here agrees or disagrees:"],
                  ["2 suite(s) ran and agree with their declared counts — but not every suite ran:"]])

    # `main`'s own wiring: the audit and the plan-code import are replaced, the core count fixed.
    seen_jobs: list[int] = []

    seen_node: list[frozenset[str]] = []

    def fake_audit(root, pinned, count_drift, child_env, only=None, jobs=1, run=None, node_suites=frozenset()):
        seen_jobs.append(jobs)
        seen_node.append(node_suites)
        return [], [], 0
    import types
    saved = (globals()["audit"], globals()["_load_plan_code"], os.cpu_count, globals()["POPULATION"],
             globals()["changed_scope"])
    globals()["audit"] = fake_audit
    globals()["_load_plan_code"] = lambda: types.SimpleNamespace(count_drift=cd, child_env=pc.child_env,
                                                                      summary_total=pc.summary_total)
    os.cpu_count = lambda: 8
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            rc = main(["--jobs", "3"])
        check("`main` passes --jobs through to the pool", (rc, seen_jobs), (0, [3]))
        check("`main` hands NODE_SUITES to the audit (backlog #869)", seen_node, [NODE_SUITES])
        seen_jobs.clear()
        code = None
        with contextlib.redirect_stderr(io.StringIO()):
            try:
                main(["--jobs", "0"])
            except SystemExit as exc:
                code = exc.code
        check("--jobs 0 is refused before anything runs", (code, seen_jobs), (2, []))
        # backlog #1033 review r1: what `main` itself prints that it did not write.
        odd_name = f"{hostile}x.py"
        globals()["POPULATION"] = frozenset({odd_name})
        with contextlib.redirect_stdout(io.StringIO()) as said:
            rc = main(["--only", odd_name])
        check("⭐ backlog #1033 r1: the line that names the suites a green scoped run verified breaks a workflow command in a name",
              (rc, said.getvalue().split(" (scope: --only): ")[-1]), (0, f"{safe}x.py. The full run is CI's.\n"))
        globals()["changed_scope"] = lambda root, pinned, base: frozenset()
        with contextlib.redirect_stdout(io.StringIO()) as said:
            rc = main(["--changed", "--base", hostile])
        check("⭐ backlog #1033 r2: the line that says there is nothing to check breaks a workflow command in the `--base` it "
              "quotes", (rc, said.getvalue().split(" — ")[0]),
              (0, f"self-test counts: nothing to check (scope: --changed against {safe})"))

        def unloadable():
            raise ImportError(hostile)
        stops = []
        for load, only in ((globals()["_load_plan_code"], f"{hostile}y.py"), (unloadable, odd_name)):
            globals()["_load_plan_code"] = load
            with contextlib.redirect_stderr(io.StringIO()) as said:
                stops.append((main(["--only", only]), said.getvalue()))
        check("⭐ backlog #1033 r1: ...and so does each CANNOT RUN line of `main`, over the error it quotes", stops,
              [(2, f"CANNOT RUN — not in POPULATION: {safe}y.py — no declared count to check (a name, e.g. "
                   "check-run-hook.py). Treat this as NOT RUN.\n"),
               (2, f"CANNOT RUN — {safe}. Treat this as NOT RUN.\n")])
    finally:
        globals()["audit"], globals()["_load_plan_code"], os.cpu_count, globals()["POPULATION"], \
            globals()["changed_scope"] = saved

    def print_sites(node: ast.AST, inside: str = "<module>") -> list[str]:
        """The function around each place under `node` that names `print`, `sys.stdout`, `sys.stderr`, `os.write` or a
        `print_*` method. The `file=` of a `print` is part of that place. The self-test's own functions are left out.
        ⚠ Not seen: a stream reached under another name, a child that inherits it, an exception that ends the script."""
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.name in ("self_test", "_self_test_body"):
                return []
            inside = node.name
        name = ast.unparse(node) if isinstance(node, (ast.Name, ast.Attribute)) else ""
        found = [inside] if (name in ("print", "sys.stdout", "sys.stderr", "sys.__stdout__", "sys.__stderr__", "os.write")
                             or isinstance(node, ast.Attribute) and node.attr.startswith("print_")) else []
        for child in ast.iter_child_nodes(node):
            if not (isinstance(child, ast.keyword) and child.arg == "file" and ast.unparse(node).startswith("print(")):
                found += print_sites(child, inside)
        return found
    # Two review rounds each found a place that printed a foreign text raw. A NEW place is red here until someone has read
    # it: does it print a value this script did not write? Then through `neutral`, with a case over `hostile`. Then list it.
    check("⭐ backlog #1033 r3: the places outside the self-test that print, by function, are these and no others",
          sorted(print_sites(ast.parse(Path(__file__).read_text(encoding="utf-8")))),
          ["beat", "cannot_run", "main", "main", "main", "report", "report", "report", "report", "report"])

    print(f"\n{cases - failures}/{cases} self-test cases passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
