#!/usr/bin/env python3
"""Every parameter of a function under test must be VARIED by its cases, or be exempt in writing.

    python3 scripts/check-fixture-variation.py                 # the declared POPULATION
    python3 scripts/check-fixture-variation.py --self-test     # 67 cases

⛔ WHAT THIS EXISTS FOR, AND IT WAS BOUGHT WITH SIX ADVERSARIAL ROUNDS ON ONE FILE.
Six rounds of review on `check-plan-code.py` produced six Blocking findings, and five of them are
ONE defect: a case that cannot fail for the thing it names, because every case passes the SAME
value for the parameter that decides it. The reviews found them one axis at a time:

    r2  the WANT was derived from the subject          -> fixed the want
    r3  the want was a literal but the INPUT was far
        from the boundary                              -> fixed the input's magnitude
    r5  the input was at the boundary of magnitude
        but had no POSITION ("S" * 5000 reads the
        same from either end)                          -> fixed the input's position
    r6  the label was varied on every axis and the
        OTHER TWO ARGUMENTS never were: every case
        called `progress_line(164, 434, …)`, whose
        head is exactly ten characters, so
        `PROGRESS_WIDTH - len(head)` and
        `PROGRESS_WIDTH - 10` are indistinguishable    -> and here we are

Each round improved the fixture along the axis the PREVIOUS round had been bitten by. The
generator is not any one of those axes. It is that **the fixtures vary one argument and the
reviews have been improving that one argument**. The question that catches all four at once is not
"is this input at the edge?" but:

    FOR EACH PARAMETER OF EACH FUNCTION UNDER TEST, DO AT LEAST TWO CASES PASS DIFFERENT VALUES?

Under that rule `progress_line` fails on `done`, on `total` and on the head width — which is
exactly what r6 found by hand, after five rounds of not finding it. A guard, not a rule to
remember: this project's own standard is that a convention catches what you READ and a script
catches what is THERE.

⚠ AND ITS OWN `--self-test` FLAG IS NOT GUARDED FROM INSIDE — r7 L1, measured: mutating
`if a.self_test:` to `if False:` makes `--self-test` print the ordinary OK line and exit 0, so the
CI step that runs it would pass without executing one case. No case here can catch that, because
the suite it would have to run is the thing being skipped. The observer is EXTERNAL and already
exists: `check-selftest-counts.py` has this file in its POPULATION, runs it as a subprocess, and
exits 2 when no `N/M passed` line appears. Recorded here rather than left for the next reader to
re-derive — a guard that cannot check one of its own clauses should say which other guard does.

⛔ A RULE FOR THIS FILE'S OWN CASES, and it is the one r10 said to write instead of running an
eleventh review round: A CASE THAT DRIVES `main` ASSERTS A SUBSTRING OF ITS OUTPUT, NEVER `rc`
ALONE. `main` returns 1 whenever ANY of 48 files reports ANYTHING, so an rc-only assertion
separates a clause from its absence only while the whole repository happens to be clean — and it
cannot see a TRANSPOSITION at all, which is how `pinned - keys` became `keys - pinned` and passed
57/57 while 287 keys went unwatched. Rounds 6–10 each found the previous round's FIX defective,
and every time the defect was in the CASE or the MANIFEST ENTRY rather than in the rule: the case
asserted a return code where it should have asserted a message, and the entry anchored the lines
the fix's NARRATIVE was about rather than the lines the fix ADDED. That cause is mechanical and
does not need another adversarial round to find.

⚠ WHAT THIS CANNOT DO, SAID PLAINLY SO PASSING IT IS NOT MISTAKEN FOR SAFETY. It compares the
SOURCE TEXT of arguments. Two call sites passing `x` and `y` satisfy it even if both evaluate to
the same thing; two passing `"S" * 5000` and `"S" * 5000` do not. So it is a floor — it proves a
parameter was *thought about*, never that the values chosen are good ones. It cannot see that
`"S" * 5000` and `"E" * 5000` are both position-free (r5's Blocking), and it would NOT have caught
r5 B1. It catches r6's class, which is the one no human question caught for five rounds.
"""
from __future__ import annotations
import argparse
import ast
import contextlib
import io
import pathlib
import sys
import tempfile

# ── THE POPULATION, DECLARED ─────────────────────────────────────────────────────────────
# §21: a check has a RULE and a POPULATION and they fail separately. An empty population is
# CANNOT RUN, never a pass — a zero over nothing is not a finding.
# ⟳ r7 B1: this file JOINED its own population once `main`'s verdict path was cased.
# It could not before — its own rule reported `main(argv=…)` unvaried, which was the
# same fact as the four surviving verdict mutations.
# ⟳ r7 H3 — DERIVED FROM DISK, not listed. A hand-written list of two files let a green tick
# imply a coverage the rule could already have had: MEASURED, 48 scripts define a self-test the
# rule can read, 35 of them report findings, and the declared population covered 1 of 16 readable
# ones. Deriving removes the drift; `POPULATION_FLOOR` keeps the count from silently falling.
# ⚠ BOTH SUITE NAMES. The first version knew only `_self_test` and returned CANNOT RUN on the 32
# files that spell it `self_test` — a refusal, not a pass, so nothing was claimed falsely; but it
# read as "this guard cannot see those" when in fact it could not see their SPELLING.
SUITE_NAMES = ("_self_test", "self_test")


def population_drift(found: "list[str]", pinned: "list[str]") -> "tuple[str | None, list[str]]":
    """`(cannot_run_line, findings)` for a discovered set that differs from the pinned one. PURE.

    ⛔ IDENTITY, NOT CARDINALITY — r8, Codex B1, measured. This once pinned a COUNT, and a count
    is preserved by SUBSTITUTION: making `check-docs.py` unparseable while adding one new script
    kept the total at 48 and the guard reported OK **over a different set**. A departure and an
    arrival cancelled out. Comparing the names cannot be satisfied that way.

    ⛔ AND THE TWO DIRECTIONS ARE NOT THE SAME EVENT, which cost nothing to get wrong for nine
    rounds because no reviewer was asked to measure COST, only correctness. MEASURED by replaying
    five real merged commits against this guard: FOUR of the five returned `NOT CHECKED` — not
    because anything was wrong with them, but because the set of scripts had changed at all.
    Adding a script is ordinary work, and it was halting the gate with a refusal.

      * a DEPARTURE is CANNOT RUN. A pinned file that stopped being discovered means the guard
        cannot speak about a subject it was told to watch — unreadable, renamed, deleted. A
        verdict over the remainder would be a zero over a population nobody checked.
      * an ARRIVAL is a FINDING, exit 1, with the line to paste. The check ran perfectly well;
        it met a file nobody has pinned yet. Calling that NOT CHECKED overstates the failure and
        understates what the reader has to do about it.

    ⚠ A gate that is right and expensive gets switched off, which is this project's own rule.
    Nine adversarial rounds established that this guard is CORRECT; none of them could establish
    that it is AFFORDABLE, because correctness is what they were pointed at.
    """
    gone, new = sorted(set(pinned) - set(found)), sorted(set(found) - set(pinned))
    cannot = None
    if gone:
        cannot = (f"CANNOT RUN — pinned script(s) are no longer discovered: {', '.join(gone)}. "
                  f"A verdict over what remains would be a zero over a population nobody "
                  f"checked. Restore them, or remove them from EXAMINED_KEYS deliberately. "
                  f"NOT CHECKED.")
    findings = [f"{n}: newly discovered and not pinned. Examine it and add its key set to "
                f"EXAMINED_KEYS — run `python3 scripts/check-fixture-variation.py {n}` to see "
                f"what it examines. This is a finding, not a refusal: the check ran."
                for n in new]
    return cannot, findings


def population(root: pathlib.Path) -> "list[pathlib.Path]":
    """Every script under `scripts/` that defines a suite this rule can read. PURE-ish (reads
    the directory, nothing else)."""
    out = []
    for f in sorted((root / "scripts").glob("*.py")):
        try:
            tree = ast.parse(f.read_text())
        except (OSError, SyntaxError):
            continue
        names = {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
        if names & set(SUITE_NAMES):
            out.append(f)
    return out


# ── THE RATCHET ─────────────────────────────────────────────────────────────────────────
# ⛔ THE PARAMETERS LISTED BELOW ARE ALREADY UNVARIED, and this branch is not the place to
# fix them — it is seven rounds deep on a progress line. They are frozen here BY NAME, not by
# count: a count alone is satisfied by fixing one and adding another. A new unvaried parameter
# fails; a fixed one is reported so the entry can be deleted, which is how the debt shrinks.
# This is the same shape as `EXPECTED_MUTATIONS` — visible, non-growing, and reducible — rather
# than a number nobody can act on.
KNOWN_UNVARIED: dict[str, tuple[str, ...]] = {
    'begin-plan.py': (
        'pp_count_drift.actual',
        'pp_count_drift.doc', 'render_banner.steps',
        'render_plan.steps', 'split_step.arg',),
    # ⟳ 2026-10-22 (work-lines r3 fold): FIVE leave the debt rather than being carried as
    # frozen — `render_plan.today`, `render_plan.slug`, `render_sentinel.now`,
    # `render_sentinel.plan_rel` and `cmd_begin.step_args` now vary, because the lineage and
    # sentinel-resolution cases arm distinct plans with distinct steps at distinct targets.
    'brief-compose.py': (
        'assert_theme_complete.also_read', 'assert_theme_complete.fragment_css',
        'assert_theme_complete.live_control',
        'find_source.explicit', 'referenced_vars.css',),
        # ⟳ 2026-12-01 (explain wave 1 Task 10): `vars_read_anywhere.css` REMOVED -- it now varies.
        # ⟳ 2026-10-06: `declared_vars.css` REMOVED -- it now varies. The text-style slice
        # added cases that pass it the scheme CSS and a page's CSS, so the guard can tell a
        # clause reading it from one that ignores it. A ratchet entry is a debt, and this one
        # is paid; leaving it would let the parameter silently stop varying again.
    'check-anchors.py': (
        'audit.cutoff', 'audit.docs', 'audit.subdirs',),
    'check-anon-exposure.py': (
        'evaluate.baseline', 'evaluate_m4_reads.expect_roles',
        'm4_functions.manifest_text',),
    'check-arch-findings.py': (
        'line_counts.rx',),
    # ⟳ 2026-09-22 — THREE OF FOUR PAID OFF, and the debt shrinks by deletion, which is what the
    # ⭐ direction of this ratchet is for. The r5 fold of the unheralded-class review gave
    # `log_line` cases at distinct `detail`, `session` and `when`, so those suppressions went
    # stale and this guard reported them. Only `reason` was still one value at every call site.
    # ⚠ It reported them at `02218390` and the red was COMMITTED: that fold ran the guard's own
    # suite and the mutation sweep, and never ran THIS guard over the file it had just changed.
    # ⟳⟳ 2026-09-23, r3 L3 — **THE FOURTH IS NOW PAID OFF TOO, SO `check-banner-armed.py` LEAVES
    # THIS DICT ENTIRELY.** The observer-log fold rewrote `log_line`'s call sites, `reason` now
    # varies, and this guard said so in its own advisory output. ⚠ AND IT SAID SO WHILE THE FOLD WAS
    # BEING REVIEWED, NOT WHEN IT LANDED — the identical omission the ⚠ above records: the fold ran
    # the mutation sweep and the touched suites, and did not run THIS guard over the file it changed.
    # Twice on one file is a habit, not an accident; the guard is advisory (`rc=0`), which is exactly
    # why it needs to be run deliberately rather than waited for.
    'check-catalog-coverage.py': (
        'classify.digested', 'digested_columns.sql',),
    'check-ci-watched.py': (
        'render_sentinel.sha', 'render_sentinel.when',),
    'check-docs.py': (
        'backlog_marker_errors.label', 'backlog_marker_errors.lines',
        'backlog_marker_errors.ok_lines', 'backlog_shape_errors.label',
        'backlog_shape_errors.lines',),
    'check-explainer-delivery.py': (
        'audit.shared_rel', 'audit.skills_dir',),
    'check-gate-falsifiability.py': (
        'find_gate_defects.known_scripts', 'find_gate_defects.path',
        'find_gate_defects.text',),
    'check-handoff-path.py': (
        'check_text.text',),
    'check-live-schema.py': (
        'residue.manifest', 'split_residue.manifest', 'verdict.manifest',),
    'check-paid-caller-arrival.py': (
        'report.migrations_dir', 'report.root', 'report.use_live',),
    'check-plan-file-tags.py': (
        'main.argv',),
    'check-plan-progress.py': (
        'next_pending_task.plan_text', 'strip_field.key',),
    'check-producer-enumeration.py': (
        'bare_alias.expr', 'branches_in.expr', 'defining_expression.line_no',
        'defining_expression.path', 'find_table.lines',),
    'check-ratchet-contract.py': (
        'check_caller.caller_blob', 'check_caller.path', 'check_caller.text',
        'check_contract.path', 'check_contract.text', 'discover_guards.script_paths',
        'discover_ratchets.ci_yaml', 'discover_ratchets.script_texts',
        'evaluate.caller_blob_for', 'evaluate.manifest_stems', 'evaluate.texts',),
    # ⟳ 2026-09-16 (#137, r4 Low 7): both entries DELETED — `review_added.paths` began varying
    # when this branch added a case, and `verdict.pr_body` when r4 Low 1 added two. ⚠ The
    # ratchet PRINTED 'delete it from KNOWN_UNVARIED' and exited 0, so a dead entry sat here
    # pre-authorising a regression on a green exit code — debt that has stopped being debt
    # still reads as permission.
    'check-review-rounds.py': (
        'audit.reviews',),
    'check-roadmap-consistency.py': (
        'find_inconsistencies.sources',),
    'check-selftest-counts.py': (
        'declares.count_drift', 'population_errors.pinned',),
    'check-test-counts.py': (
        'compare.actual', 'load_results.path',),
    # ⟳ 2026-09-23, backlog #176 — `verdict_record.out_path` LEAVES THIS DICT, and it is the
    # OTHER direction of the guard's own warning: not debt paid, but a SUBJECT DELETED. The
    # parameter is gone because the record's `review` field stopped being derived from the
    # scratch `--out` basename and is now built from the supplied `--review-id`. Its replacement
    # `verdict_record.review_id` is NOT added here: it is varied by five call sites at five
    # distinct review names, so it carries no debt to freeze.
    'codex-review.py': (
        'classify.exit_code', 'classify.message', 'classify.min_chars',
        'classify.out_path', 'classify.stdout', 'classify.timed_out',
        'dir_snapshot.directory',
        'intrusions.ours', 'quarantine.created', 'quarantine.dest',
        'unexpected_writes.before', 'verdict_record.attempts',
        # ⟳ 2026-09-23, folding review-identity-176 r1: `verdict_record.exit_code` and
        # `verdict_record.reason` LEAVE this pin, and the guard asked for both by name
        # (*"now varies — delete it from KNOWN_UNVARIED"*). They began varying because r1 B1's
        # fold added a REFUSAL record — `exit_code=2`, a refusal reason — beside the existing
        # `exit_code=0` cases. Debt that has become payable and is not paid is what
        # `widened_debt_drift` refuses in the other direction.
        'verdict_record.intrusions_seen', 'verdict_record.model',
        'write_verdict.record',),
    'explainer-serve.py': (
        # ⟳ 2026-09-16 — `safe_path.root` LEAVES this pin, and the gate asked for it by name:
        # *"`safe_path.root` now varies — delete it from KNOWN_UNVARIED"*. It began varying when
        # backlog #122's round-1 repair added a containment case against a NESTED root, which is
        # what made the parameter take more than one value. A debt that has become payable and is
        # not paid is what `widened_debt_drift` refuses in the other direction two files over.
        'revision.p',),
    'gen-backlog-page.py': (
        'build.edited', 'build.generated_at', 'build.sha', 'build.stamp',
        'link_contrast_errors.minimum', 'plain.text', 'report_run.rows',
        'report_run.unread', 'report_unread.unread', 'rows_of.text',),
    'gen-goals-page.py': (
        # ⟳ goal node tree Task 9: `parse_roots.text` left — Task 8's world case reads the real ROOTS.
        'parse_header.head_lines',),
    'gen-m4-manifest.py': (
        'has_m4.catalog', 'has_m4.manifest', 'psql.db',),
    # ⟳ 2026-10-19: `assert_wired.where` REMOVED — it now varies. The r6/r7/r8 folds added
    # cases that call `assert_wired` through several local helpers with distinct labels, so
    # the ratchet printed *"now varies — delete it from KNOWN_UNVARIED"* and this entry
    # became a dead exemption. A ratchet entry that no longer describes the suite makes the
    # ratchet looser than reality, which is the one failure mode a ratchet cannot report
    # about itself — it exits 0 while carrying it.
    'page_chrome.py': (
        'assert_wired.page',),
    # ⟳ backlog #470: `scan.s` leaves — the key-link cases call `scan` on a second input.
    # ⟳ comp-suite Task 9: `escape.s` leaves too — page_markup's suite now calls `escape` on a second input.
    'prior-art.py': (
        'search.show_all',),
    'subject_status.py': (
        'subject_banner.script',),
    'verify-exclusion-reasons.py': (
        'md5_payloads.sql',),
}


# ── WHAT WAS EXAMINED, PINNED BY NAME ───────────────────────────────────────────────────
# ⛔ r7 H1 pinned a per-file COUNT, because the rule is non-monotonic: a parameter with ONE call
# site is reported, one with ZERO is not examined at all, so deleting the last case that drives a
# function made this guard quieter. r8 then widened that count from 2 files to 48.
# ⟳ r9 B2 — AND A COUNT IS PRESERVED BY SUBSTITUTION, which r8's own commit message says in so
# many words about the population-level count it had just replaced with a name set. Within one
# file a departure and an arrival cancel out identically: measured, privatising a function and
# adding a decoy left the headline `402 parameter(s) examined` byte-identical to the control.
# 287 of the 402 keys — 71%, the healthy varied coverage this pin exists to protect — were held
# by nothing but that number.
# So the SET is pinned, as it already was at the population level. A key that stops being
# examined is a finding that names itself.
# ⚠ RESIDUAL, AND THE FIRST VERSION OF THIS PARAGRAPH OVERCLAIMED — r10 refuted it by
# measurement, which is the reason it is worth reading rather than skipping.
#   * identity here is `function.parameter`, a NAME. A replacement with the same name AND the
#     same signature is indistinguishable by anything this guard has (r9 B1's construction).
#     Name identity cannot be repaired by adding another name-shaped proxy — the move r8 made
#     twice and r9 refuted twice.
#   * ⛔ IT SAID "what is closed is every case where the signature differs". THAT IS FALSE.
#     This is a STATIC check: it reads source, never execution. Measured by Codex in r10 —
#     `if TYPE_CHECKING: def target(a, b)` beside a runtime `def target(a)`, with both calls
#     inside the TYPE_CHECKING block, has a DIFFERENT runtime signature and preserves the key
#     set exactly. So does `functools.wraps` rebinding a name to a wrapper. Dead branches are
#     now skipped, which closes the two that arise by accident; REBINDING AT RUNTIME IS NOT
#     CLOSED and cannot be by anything that parses rather than runs.
#   * the honest boundary: this guard proves a parameter was THOUGHT ABOUT in the source. It
#     does not prove the source it read is the code that runs.
EXAMINED_KEYS: dict[str, tuple[str, ...]] = {
    # 2026-12-10, comprehensibility suite plan Task 11 (backlog #479): the page-type gate, pinned in the commit that
    # creates it. DERIVED by running `analyse()` on the delivered source: 6 keys. ⟳ Task 12: 8, with
    # `owned_number_problems.repo` and `section_problems.pages`.
    "check-page-types.py": ("generated_types.repo", "main.argv", "main.root", "owned_number_problems.repo",
                            "registry_problems.generated", "registry_problems.hand", "registry_problems.types",
                            "section_problems.pages"),
    # 2026-12-09, explain wave 2 plan Task 4 (backlog #788): the spend-log checker, pinned in its round-1 fold (r1
    # CL-H3). DERIVED by running `analyse()` on the delivered source: 12 keys.
    "check-spend-log.py": ("check.descriptions", "check.legacy", "check.needles", "check.now", "check.section",
                           "check.sessions", "check.text", "check.transcripts", "check.verdicts",
                           "coordinator_minutes.session_file", "coordinator_minutes.worktrees", "main.argv"),
    # 2026-12-03, backlog #481 plan Task 1 (mutation early stop): pinned in the commit that adds it to the population.
    # DERIVED by running `analyse()` on the delivered source: 3 keys, each EXEMPT below with its helper's reason.
    "suite_stop.py": ("declared_tail.doc", "stop_arg.argv", "tail.st"),
    # 2026-11-30, explain wave 1 plan Task 5 (backlog #762): the regen hook's cases, pinned in the commit that creates
    # it. DERIVED by running the guard on the delivered source: 0 keys examined (its cases call no fixture builder).
    "check-regen-features-hook.py": (),
    # 2026-11-30, explain wave 1 plan Task 1 (backlog #762): the wave-1 targets, pinned in the commit that creates it.
    # DERIVED by running `analyse()` on the delivered source: 50 keys; `main.*` and `served.tree` are EXEMPT below.
    "check-explain-wave1.py": ("closure_fetch.comp", "closure_fetch.flag", "closure_fetch.src",
                               "closure_fetch.value", "closure_rule.forbid", "closure_rule.summary",
                               "fetch_get_root.ctx", "fetch_refresh.body", "fetch_refresh.ctx", "fetch_refresh.name",
                               "fetch_refresh.registered", "fetch_refresh.tracked", "fetch_refuses_start.ctx",
                               "fetch_stop_under_bad.ctx", "fetch_suite.argv", "fetch_suite.ctx", "fetch_suite.drop",
                               "fetch_suite.extra_files", "fetch_suite.name", "fetch_suite.needs",
                               "fetch_suite.tracked", "generator_absent_rule.obs", "get_root_rule.obs",
                               "hook_suite_rule.obs", "legal_set_rule.expected", "main.argv", "main.root",
                               "main.targets", "no_registration_rule.obs", "refuses_start_rule.obs", "request.body",
                               "request.method", "request.path", "request.port", "rule.obs", "run.argv",
                               "run.root", "run.targets", "served.tree", "socket_answers.port", "stop_rule.obs",
                               "tracked_tree.drop", "tracked_tree.dst", "tracked_tree.src", "wave1_suite_rule.obs",
                               "wave1_tree.drop", "wave1_tree.dst", "wave1_tree.extra", "wave1_tree.files",
                               "wave1_tree.src"),
    # backlog #625 (2026-11-13): the Ask answerer, pinned in the commit that creates it. DERIVED by running
    # `analyse()` on the delivered source: 85 keys; two are EXEMPT as table loops, every other one is varied.
    "ask_answerer.py": ("answer_block.body_html", "answer_block.passed_on", "answer_block.qid",
                        "answer_block.question", "answer_block.stamp", "answer_block.when", "answer_one.caps",
                        "answer_one.deps", "answer_one.q", "answer_one.root", "build_prompt.facts",
                        "build_prompt.q", "build_prompt.source", "build_prompt.when", "cap_refusal.caps",
                        "cap_refusal.runs", "cap_refusal.tokens", "caps_from.env", "check.doc", "check.qid",
                        "claim.at", "claim.by", "claim.doc", "claim.pid", "claim.qid", "claim.question",
                        "claim.root", "fold.events", "headless_argv.binary", "headless_argv.caps",
                        "headless_argv.dirs", "headless_argv.model", "insert_answer.block",
                        "insert_answer.fragment", "insert_answer.section", "main.argv", "main.env",
                        "page_name.doc", "panel_html.body", "panel_html.now", "panel_html.rel",
                        "panel_html.root", "panel_lines.body", "panel_lines.died", "panel_lines.items",
                        "panel_lines.now", "panel_lines.running", "panel_rev.rel", "panel_rev.root",
                        "parse_questions.text", "parse_reply.text", "parse_result.rc", "parse_result.stderr",
                        "parse_result.stdout", "pending.root", "pid_alive.pid", "read_inbox.root",
                        "read_ledger.root", "read_questions.root", "render_answer.text",
                        "run_headless.binary", "run_headless.caps", "run_headless.cwd", "run_headless.dirs",
                        "run_headless.model", "run_headless.prompt", "served_bytes.port", "served_has.port",
                        "served_root.env", "spent.day", "spent.events", "split_body.body", "state_dir.root",
                        "status_text.caps", "status_text.root", "watch.caps", "watch.deps", "watch.once",
                        "watch.passes", "watch.root", "watch.sleep", "watch.tick", "watcher_died.root",
                        "watcher_pid.root", "watcher_running.root",),
    # marketplace-inventory plan Task 2 (2026-11-15): the stranger-world isolation tool, pinned in the commit that
    # creates it. DERIVED by running `analyse()` on the delivered source: 12 keys.
    # marketplace-inventory plan Task 13 (2026-11-19): the seeded stranger repository. DERIVED by running
    # `analyse()` on the delivered source: 1 key, varied by two seeds (a, b) and the refusal case.
    "mkt_seed_repo.py": ("seed.out",),
    # marketplace-inventory plan Task 18 (2026-11-22): the shipped-corpus build. DERIVED by running `analyse()` on the
    # delivered source: 8 keys. ⟳ round-1 fold: 9 — `norm.text` is examined since `norm` gained its own case.
    # ⟳ round-3 fold: 10 — `norm.links`, the plain view beside the link-reduced one (r3 C1).
    # ⟳ 2026-11-23 backlog #698: 12, re-DERIVED by `analyse()` — `norm.links` gone with the regex link model it chose
    # between; `render.docs`, `render.inline` and `visible.html` added (the CommonMark renderer that replaces it).
    # marketplace-inventory plan Task 19 (2026-11-22): the inventory guard. DERIVED by running `analyse()` on the
    # delivered source: 11 keys.
    "check-inventory.py": ("checkpoint_fires.rows", "inventory_errors.ctx", "inventory_errors.inventory",
                           "inventory_errors.latest_scan", "main.argv", "render.rows", "row_errors.ctx",
                           "row_errors.row", "row_errors.scan", "row_errors.sidecar", "row_errors.spec_text"),
    "build-shipped-corpus.py": ("build.out", "build.root", "check.out", "check.root", "fragments.quote",
                                "groups.decision_text", "norm.text", "quotes.text", "render.docs", "render.inline",
                                "visible.html", "windows.fragment"),
    "mkt_isolate.py": ("build_world.allow", "build_world.root", "explainer_port.env", "main.argv", "preflight.port",
                       "preflight.world", "read_audit.text", "read_audit.top", "run_isolated.argv",
                       "run_isolated.cwd", "run_isolated.timeout", "run_isolated.world"),
    # marketplace-inventory plan Task 3 (2026-11-15): the staging tool, pinned in the commit that creates it. DERIVED
    # by running `analyse()` on the delivered source: 13 keys, every one varied by a case (none exempt).
    # ⟳ 2026-11-16 slice C (plan Task 6: declare, spec_from_map, workflow_entry, --declare): re-DERIVED by
    # `analyse()`, 13 + 14 = 27 (main.repo is examined now that two cases pass it).
    "mkt_stage.py": ("declare.installed", "declare.m", "declare.package", "declare_main.argv", "declare_main.kw",
                     "declare_main.repo", "install.mkt_root", "install.plugin", "install.run", "install.timeout",
                     "install.world", "main.argv", "main.repo", "plan.repo", "plan.spec", "read_marketplace.mkt_root",
                     "spec_from_map.m", "spec_from_map.package", "spec_from_map.repo", "spec_from_map.version",
                     "stage.marketplace", "stage.out", "stage.packages", "stage.repo", "workflow_entry.m",
                     "workflow_entry.package", "workflow_entry.repo"),
    # marketplace-inventory plan Task 5 (2026-11-16): the component-map completeness check, pinned in the commit that
    # creates it. DERIVED by running `analyse()` on the delivered source: 14 keys, every one varied by a case.
    # ⟳ 2026-11-16 plan Task 7 (the closure validator): re-DERIVED by `analyse()`, 14 + 11 = 25.
    # ⟳ 2026-11-16 review r1 fold (optional edges; the two path mappings called directly): re-DERIVED, 25 + 3 = 28.
    # ⟳ 2026-11-16 review r2 fold (the map's optional_edges retired, so `closure.optional` is gone; `python_loads`
    # returns the unresolved loads and is called directly): re-DERIVED, 28 - 1 + 2 = 29.
    # ⟳ 2026-11-17 Phase 6 fold (the reader fails closed; `python_loads` is handed the tree it reads as `is_file` /
    # `is_dir`, each varied by a case): 29 + 2 = 31.
    "check-shipping-sets.py": ("candidates.root", "check_declaration.decl", "check_declaration.name",
                               "closure.installed", "closure.repo", "closure_gaps.decl",
                               "closure_gaps.reached", "closure_gaps.repo", "exec_edges.rel", "exec_edges.root",
                               "installed_path.src", "load_map.path", "load_map.root",
                               "main.argv", "main.root", "map_gaps.cands", "map_gaps.m", "map_gaps.root",
                               "materialize.decl", "materialize.name", "materialize.out", "materialize.repo",
                               "python_loads.is_dir", "python_loads.is_file",
                               "python_loads.rel", "python_loads.text", "reach.root", "reach.seeds", "registered_hooks.root", "source_path.rel",
                               "tracked.root", "component_closure.m", "component_closure.root",
                               "component_closure.start"),
    # marketplace-inventory plan Task 8 (2026-11-17): the publishability scan, pinned in the commit that creates it.
    # DERIVED by `analyse`: 8. ⟳ Task 9 (2026-11-17): 12 — `classify_match` and `derive_vocabulary` arrive. Tasks 10, 11 and 12: still 12 (re-derived).
    "check-publishability.py": ("classify_match.file", "classify_match.line", "classify_match.token",
                                "derive_vocabulary.root", "main.argv", "main.root", "resolve.component",
                                "resolve.decl", "resolve.root", "scan.map_path", "scan.root", "scan.sets_path"),
    # backlog #586 slice 2 (2026-11-12): the strace-log path resolver, pinned in the commit that creates it. DERIVED by
    # running `analyse()` on the delivered source: 9 keys, every one varied by a case (none exempt).
    # ⟳ 2026-11-12 slice 3 (the default-deny classifier and record assembly): re-DERIVED by `analyse()`, 9 + 11 = 20.
    "strace_reads.py": ("classify.call", "copy_norm.ctx", "copy_norm.path", "cross_run.records", "decode_path.s",
                        "exempt_write.path", "measurement_disagrees.doc", "merge_seeds.a", "merge_seeds.b", "norm.path",
                        "parse_log.text", "process_tree.calls", "process_tree.root", "record_from_log.ctx",
                        "record_from_log.strace_version", "record_from_log.text", "rel_to_copy.ctx", "rel_to_copy.path",
                        "resolve_log.ctx", "resolve_log.text"),
    # backlog #586 slice 1 (2026-11-10): the strace measurement instrument, which joined this population when its
    # review-round-1 fold gave it a `--self-test`. DERIVED by running `analyse()` on the delivered source: 8 keys,
    # every one reached through ONE forwarding helper (`_read`, `_merge`) and EXEMPT below naming the cases that vary it.
    # ⟳ backlog #601 (2026-11-11): re-derived, 8 -> 7 keys; `analyse_log.copies` left with the removal classification.
    "strace-measure.py": ("analyse_log.log", "analyse_log.samples", "analyse_log.shapes",
                          "analyse_log.who", "merge.dirs", "merge.jobs", "merge.out"),
    # backlog #397 (2026-11-09): the CI-duration tripwire, pinned in the commit that creates it. DERIVED by running
    # `analyse()` on the delivered source. ⟳ r1 fold: re-derived, 36 -> 47 keys, none lost — combine_rc, is_timeout_kill,
    # last_complete_week, pct_text and valid_week are new, and main / record_main / report_main gained gh, today, clock.
    "ci-durations.py": ("append_log.fetched", "append_log.path", "combine_rc.rc_rec", "combine_rc.rc_rep", "compare_weeks.min_samples",
                        "compare_weeks.rows", "compare_weeks.week", "fetch.budget_s", "fetch.clock", "fetch.gh", "fetch.since",
                        "fetch.skip", "format_report.min_samples", "format_report.verdicts", "format_report.week", "is_rise.cur_median",
                        "is_rise.prev_median", "is_timeout_kill.annotations", "iso_week.merged_at", "job_rows.jobs",
                        "job_rows.merged_at", "job_rows.pr", "job_rows.sha", "last_complete_week.today", "main.argv", "main.gh",
                        "main.today", "new_rows.existing", "new_rows.fetched", "parse_log.text", "pct_text.cur", "pct_text.prev",
                        "pick_ci_run.runs", "pick_ci_run.sha", "previous_week.week", "read_log.path", "record_main.budget_s",
                        "record_main.clock", "record_main.gh", "record_main.path", "record_main.since", "report_main.min_samples",
                        "report_main.path", "report_main.today", "report_main.week", "valid_week.week", "verdict_rc.verdicts"),
    # backlog #589 (2026-11-09): the merged-worktree archiver. DERIVED by running `analyse()` on the delivered source:
    # 30 keys; the 17 single-value parameters CI found were each VARIED by a new or adjusted case, none EXEMPT.
    "prune-merged-worktrees.py": ("archive_note.archive", "archive_note.b", "check_prs.rows", "dev_of.p", "evaluate.b",
                                  "evaluate.cwd", "evaluate.cwds", "evaluate.idx", "evaluate.logged", "evaluate.now",
                                  "evaluate.refused", "evaluate.wt", "git_link.path", "hook_lines.archive",
                                  "hook_lines.note", "hook_lines.root", "hook_lines.rows", "hook_lines.stopped",
                                  "load_refused.p", "main.argv", "parse_lsof.text", "parse_time.s",
                                  "parse_worktrees.porcelain", "pr_index.rows", "run.argv", "run.budget", "run.devf",
                                  "run.now", "undo_cmd.dest", "undo_cmd.old"),
    # backlog #534 (2026-11-06): the batch full sweep, pinned in the commit that creates it. DERIVED by running
    # `analyse()` on the delivered source; every parameter varied by a case except `main.root`, EXEMPT with its reason.
    # ⟳ batch-ci r1 fold: re-derived — 25 -> 41 keys, none lost: `classify`, `import_closure`, `latest_run`,
    # `merge_ready_admits` and `widen` are new, and `members_of`/`merge_into` gained direct call sites. Five are
    # EXEMPT (`members_of.root`/`.run`, `merge_into.run`/`.sha`/`.wt`), each with its reason.
    # ⟳ batch-ci r2 fold: re-derived — 41 -> 47 keys. `import_closure.*` and `widen.*` (4) leave with the home-grown
    # closure they belonged to (deleted, not renamed: R2-F2 attributes through `check-plan-code.select_manifests`);
    # `answer_records`, `attribute.reach`, `first_red`, `merge_into.clean_only` and `reached` (10) join. The
    # `merge_into.sha`/`.wt` exemptions are deleted: the R2-F3 e2e merges real PR heads in a second worktree.
    # ⟳ batch-ci r3 fold: re-derived — 47 -> 52 keys, none lost. `postcondition.*` (5) joins: the whole-file check
    # that replaced the hunk-level `_moved` (private, so never a key). Its two direct call sites vary all five.
    "batch-ci.py": ("answer_records.texts", "attribute.diffs", "attribute.found", "attribute.reach",
                    "batch_name.now", "bisection_order.members", "classify.jobs", "classify.latest",
                    "failures.entries", "failures.log", "first_red.latest", "first_red.runs", "latest_run.runs",
                    "main.argv", "main.now", "main.out", "main.root", "main.run", "members_of.root",
                    "members_of.run", "members_of.tip", "merge_into.clean_only", "merge_into.run", "merge_into.sha",
                    "merge_into.wt", "merge_message.n", "merge_message.sha", "merge_ready_admits.conflict_ok",
                    "merge_ready_admits.rc", "merge_ready_admits.text", "parse_conflicts.text",
                    "parse_member.parents", "parse_member.subject", "postcondition.base", "postcondition.ours",
                    "postcondition.policy", "postcondition.result", "postcondition.theirs", "pr_ci_green.rollup", "reached.diffs",
                    "reached.harness", "reached.modules", "reached.select", "reached.sources", "resolve_hunk.base",
                    "resolve_hunk.ours", "resolve_hunk.policy", "resolve_hunk.theirs", "resolve_text.path",
                    "resolve_text.text", "select.exclude", "select.prs"),
    # backlog #438 (2026-11-01): the per-PR battery runner, pinned in the commit that creates it. DERIVED by running
    # `analyse()` on the delivered source; every parameter varied by a case, none exempt.
    # ⟳ PR #465 r1 fold: `classify.*`, `digest.inputs`, `git_refs.argv`, `last_green.*` and `read_ledger.path` leave with
    # the skip ledger they belonged to (deleted, not renamed); `exit_code.tally` and `run_gate.*` join.
    "gates-for-pr.py": ("ci_gates.base", "ci_gates.workflow", "exit_code.tally", "git.a", "main.argv", "main.root",
                        "mutation_gates.targets", "mutation_targets.changed", "mutation_targets.manifests",
                        "run_gate.gate", "run_gate.log", "run_gate.root", "run_gate.timeout",
                        "status_of.rc", "status_of.timed_out"),
    # backlog #440 (2026-11-01): the PreCompact boundary hook, pinned in the commit that creates it. DERIVED by
    # running `analyse()` on the delivered source; every parameter varied except main.*, EXEMPT with its reason.
    # ⟳ r1 fold: + `ceiling.w`, `log_path.*`, `read_tail.*`, `sentinel_armed.*` — the clamp, the log's fallback, the
    # cut tail and the sentinel's `paused:`/`session:`. Re-derived by running `analyse()`.
    # backlog #455 (2026-11-01): the subagent long-call hook, pinned in the commit that creates it. DERIVED by running
    # `analyse()` on the delivered source; `decide` is varied by every rule case, main.* EXEMPT with its reason.
    # backlog #457 (2026-11-01): the subagent large-read hook, pinned in the commit that creates it. DERIVED by running
    # `analyse()` on the delivered source; `decide` is varied by every rule case, main.* EXEMPT with its reason.
    # ⟳ r1 fold: the re-read rule and its state removed, so `decide.now`, `decide.state_dir` and `main.state_dir`
    # are gone with it. Re-derived by running `analyse()`.
    "check-agent-large-read.py": (
        "decide.doc", "decide.env", "main.argv", "main.env", "main.stdin_bytes",
    ),
    # backlog #685 (2026-11-20): the rm-backup hook, pinned in the commit that creates it. DERIVED by running
    # `analyse()` on the delivered source; `main.argv` EXEMPT with its reason.
    "check-rm-backup.py": (
        "decide.environ", "decide.now", "decide.payload", "decide.root", "main.argv", "main.env", "main.stdin_bytes",
        "plan.environ", "plan.payload", "plan.root", "prune.now", "prune.root",
    ),
    "check-agent-long-call.py": (
        "decide.doc", "decide.env", "main.argv", "main.env", "main.stdin_text",
    ),
    # backlog #811 S1 Task 1: the CI capacity gate's count and table, pinned in the commit that creates it. DERIVED
    # by running `analyse()` on the delivered source; every parameter varied, none exempt.
    # ⟳ Task 2 (reading GitHub): re-derived — 14 -> 30 keys, none lost. `deadline_run`, the five `gh_*` readers and
    # `main` join; all varied by a case except `main.now`/`main.stdin_text`, EXEMPT with their reason.
    "ci-capacity.py": (
        "ci_heavy_jobs.ci_text", "deadline_run.seconds", "decide.limit", "decide.reservations", "decide.runs",
        "decide.start", "dispatch_triggers.text", "gh_in_flight.limit", "gh_in_flight.run", "gh_light.limit",
        "gh_light.run", "gh_prs.limit", "gh_prs.run", "gh_recent.limit", "gh_recent.run", "gh_runs.limit",
        "gh_runs.run", "heavy_in_flight.runs", "in_flight.runs", "is_heavy.r", "load_table.path", "main.argv",
        "main.now", "main.out", "main.run", "main.stdin_text", "pull_request_types.text", "table_drift.ci_text",
        "table_drift.strace_text", "table_drift.table",
    ),
    # The idle-stop guard (owner 2026-11-16 02:51), pinned in the commit that creates it. DERIVED by running
    # `analyse()` on the delivered source; `decide` is varied by every rule case, main.* EXEMPT with its reason.
    # ⟳ round-1 fold: − `asks_owner.text` (the prose question test is GONE: XM2/CM1); + `decide.own`,
    # `moved_worktrees.own`/`.budget_s`/`.clock` (own checkout, walk budget) and `run_gh.root`/`.timeout_s`.
    # ⟳ Phase 6 fold (option D): − `decide.tail`, `last_tool_asked.tail`, `read_tail.cap`, `read_tail.path` — the
    # transcript reader is GONE (re-derived by `analyse()` on the folded source).
    # ⟳ r4 fold (XB1): − `decide.main`, `decide.own`, every `moved_worktrees.*` and `window_text.s` — the
    # builder-worktree recency signal (b) is REMOVED, not narrowed (re-derived by `analyse()` on the folded source).
    "check-idle-stop.py": (
        "decide.cache_text", "decide.doc", "decide.gh", "decide.now", "main.argv",
        "main.gh", "main.home", "main.now", "main.root", "main.stdin_bytes",
        "pending_ci.out", "pending_ci.rc", "run_gh.root", "run_gh.timeout_s",
    ),
    # backlog #657 (2026-11-16): the agent watchdog, pinned in the commit that creates it. DERIVED by running this
    # check on the delivered source; `main`'s clock and sleep are varied by the case that refuses bad arguments
    # before either is used.
    "agent-watchdog.py": (
        "main.argv", "main.clock", "main.sleep",
    ),
    "check-compaction-boundary.py": (
        "ceiling.w", "decide.ctx", "decide.last_at", "decide.now", "decide.sigs", "decide.trigger", "decide.w", "hook.env", "hook.home", "hook.now", "hook.payload_text", "hook.snapshot", "iso_epoch.stamp", "log_path.env", "log_path.payload_text", "main.argv", "main.env", "main.now", "main.snapshot", "main.stdin_fd", "read_tail.cap", "read_tail.path", "scan.lines", "sentinel_armed.fields", "sentinel_armed.session", "signals.now", "signals.plan_armed", "signals.scanned", "summary.log_text", "window.env_value", "window.files", "window.model",),
    # review-round cap (2026-10-31): a Claude half's verdict, pinned in the commit that creates it. DERIVED
    # by running `analyse()` on the delivered source; every parameter varied by a case, none exempt.
    # ⟳ PR #457 r1: + `claude_record.dirty`/`.verdict`, `review_problem.resolve`, `declared_heads.text`,
    # `review_verdict.text` — the observed overlay, the parsed verdict and the declaration rule.
    # ⟳ r2: `declared_heads` -> `declared_head` and `review_problem.resolve` is GONE — the first line
    # carries the full sha and is compared to the head, so no token is resolved.
    "record-review-verdict.py": ("claude_record.chars", "claude_record.dirty", "claude_record.head", "claude_record.prompt", "claude_record.review_id", "claude_record.tree", "claude_record.verdict", "declared_head.text", "main.argv", "main.root", "review_problem.body", "review_problem.head", "review_verdict.text", "writer_problem.review_id",),
    # backlog #410 (2026-10-30): every parameter varied except main.*, EXEMPT with its reason.
    # ⟳ r2: `unpushed_item.times` is gone — the oldest time and the count are measured into a FACT.
    "check-stalled-work.py": (
        "coordinator_rounds.names_by_tree", "fmt_age.seconds", "hook_block.lines", "hook_block.rc",
        "iso_epoch.stamp", "main.argv", "main.now", "main.prs", "main.stdin_text", "parse_refs.text",
        "parse_worktrees.porcelain", "pr_item.commit_ts", "pr_item.draft_limit_s", "pr_item.now",
        "pr_item.pr", "render.counts", "render.items", "render.notes", "review_items.halves",
        "review_items.now", "review_items.rounds", "run.argv", "run.now", "run.prs",
        "run.stdin_text", "scratch_for.project_dir", "scratch_for.session_id", "scratch_for.tmpdir",
        "scratch_for.uid", "unpushed_item.branch", "unpushed_item.limit_s", "unpushed_item.now",
        "unpushed_item.count", "unpushed_item.oldest", "unpushed_item.path", "unpushed_item.where",
        "own_prs.rows", "safe_ref.name",),
    # backlog #393 (2026-10-29): the plan-leak push gate, pinned in the commit that creates it. DERIVED by
    # running `analyse()` on the delivered source; every parameter varied by a case, none exempt.
    # ⟳ PR #443 r1: re-derived after the redesign onto git's pre-push hook.
    "check-plan-leak.py": (
        'candidate_windows.n', 'candidate_windows.removed', 'candidate_windows.runs', 'candidate_windows.win',
        'hooks_status.root', 'judged_text.body', 'judged_text.key', 'judged_text.removed', 'leak_hits.n',
        'leak_hits.public', 'leak_hits.removed', 'leak_hits.runs', 'leak_hits.win', 'main.argv', 'main.err',
        'main.out', 'main.root', 'main.stdin', 'main.tty', 'parse_added_paths.text', 'parse_log.log_text',
        'parse_messages.text', 'parse_updates.stdin_text', 'plan_strings.serving', 'plan_strings.text',
        'public_in.cands', 'public_in.texts', 'report.hits', 'report.n', 'report.n_runs', 'report.n_strings',
        'report.n_windows', 'session_start.root', 'show_lines.hits', 'tag_run.sha', 'tag_run.tag_text',
        'tag_target.tag_text', 'unquote_path.raw', 'windows.n', 'windows.sources', 'words.s',
    ),
    # PR #440 r2: the shared bounded reader, pinned in the commit that creates it.
    "bounded_read.py": (
        "hostile_payloads.d",
        "non_regular_payloads.d",
        "parse_json.data",
        "parse_jsonl.data",
        "read_file.cap",
        "read_file.path",
        "read_stream.cap",
        "read_stream.stream",
        "read_stream.wait",
        "read_text.path",
        "stop_transcript.payload",
    ),
    # backlog #399 (2026-10-30): every parameter varied by a case; none exempt.
    "check-usage-pace.py": (
        # ⟳ PR #446 r1 fold: override_active and spawn_output are gone (the override now expires and is read
        # from the MAIN checkout; the spawn and wake gates share gate_output), so their keys go with them.
        # ⟳ PR #446 r2 fold: addressed_home is gone (the wake gate reads the caller's agent_id, never the
        # recipient), so its key goes with it; sent_by_subagent, parse_json and the read's deadline are new.
        "sent_by_subagent.payload", "parse_json.text", "read_regular.deadline", "count.x", "evaluate.missing", "evaluate.now", "evaluate.text",
        "gate_output.message", "gate_output.override", "gate_output.verdict", "local_time.t",
        "evaluate.path", "locate_override.env", "locate_override.now", "locate_override.root",
        "main.argv", "main.env", "main.payload", "main_checkout.root", "override_path.root", "override_rule.now", "override_rule.reason", "override_rule.text",
        "pct.p", "prompt_output.message", "prompt_output.override", "prompt_output.verdict",
        "read_regular.limit", "read_regular.path", "safe_time.t", "session_of.payload",
        "told_this_session.payload", "told_this_session.root",
    ),
    # backlog #251 (2026-10-26): every parameter varied by a case; none exempt.
    "check-diff-coverage.py": (
        "binary_paths.diff_text",
        "decision_lines.source",
        "diff_path.raw",
        "edited_lines.edits",
        "edited_lines.source",
        "main.argv",
        "main.root",
        "measurable.src",
        "parse_diff.diff_text",
        "run_check.base",
        "run_check.root",
        "run_check.run",
        "self_test_lines.source",
        "uncovered.changed",
        "uncovered.edits",
        "uncovered.sources",
    ),
    # backlog #361 (2026-10-28): pinned in the commit that creates it; re-pinned at the PR #425 r2 REDESIGN the r3 SPLIT (`mentioned` deleted) and the r4 DEFER (`audit`, `explicit_names`, `bound_keys` deleted).
    # backlog #428 (2026-11-08): the push gate's detection, pinned in the commit that creates it. DERIVED by running
    # `analyse()` on the delivered source: `segments.cmd`, varied by 26 direct call sites.
    # ⟳ 2026-11-08, PR #542 round 3 fold (Phase 6 design (b)): `segments` is DELETED with the r2 reader, so its
    # key is removed deliberately; the fold's two public functions replace it. RE-DERIVED by running `analyse()`
    # on the delivered source: `decide.cmd/cur/default/has_remote` and `lex.cmd`, every one varied.
    "push-command.py": ("decide.cmd", "decide.cur", "decide.default", "decide.has_remote", "lex.cmd"),
    "compaction-state.py": (
        "main.argv",
        "main.aux_timeout",
        "main.capture_timeout",
        "main.child",
        "main.now",
        "main.root",
        "main.started",
        "main.stdin_text",
        "open_session_dir.create",
        "open_session_dir.root",
        "open_session_dir.session_id",
        "owner_items.records",
        "owner_items.session_id",
        "owner_section.answers",
        "owner_section.budget",
        "owner_section.err",
        "owner_section.prompts",
        "owner_section.text_turns",
        "owner_section.window",
        "pending_asks.root",
        "read_in.cap",
        "read_in.dfd",
        "read_in.name",
        "read_payload.cap",
        "read_payload.fd",
        "read_payload.stdin_text",
        "read_payload.wait",
        "read_receipt.sdir",
        "read_transcript.path",
        "render_print.now",
        "render_print.receipt",
        "render_print.receipt_err",
        "render_print.session_id",
        "render_print.snap_err",
        "render_print.snap_text",
        "run_capture.cmd",
        "run_capture.timeout",
        "session_dir.root",
        "session_dir.session_id",
        "snapshot.asks",
        "snapshot.nonce",
        "snapshot.now",
        "snapshot.payload",
        "snapshot.payload_err",
        "snapshot.root",
        "snapshot.run",
        "snapshot.transcript",
        "withhold_pasted.text",
        "worktree_section.budget",
        "worktree_section.err",
        "worktree_section.wts",
        "worktrees.root",
        "worktrees.run",
    ),
    # PR #496 r2 X1 (2026-11-04): the sweep-red alert helper, pinned in the commit that creates it. DERIVED by running
    # `analyse()` on the delivered source; every parameter varied by a case, none exempt. ⟳ PR #496 r3: auto-close
    # REMOVED, so `green_actions` and `recorded_shas` are deleted with their parameters, not renamed.
    # ⟳ backlog #495 r1 (2026-11-11): + the FLAKY filing's pure parser, body and directory read, each varied by a case.
    # ⟳ backlog #619 R1 (2026-11-13): the log parser and the shard-file read RETIRED with the grep they read; the
    # record reader and its checker in their place. DERIVED by `analyse()` on the delivered source.
    "sweep-red-alert.py": ("check_records.records", "flaky_body.event", "flaky_body.names", "flaky_body.run_url",
                           "flaky_body.sha", "read_records.record_dir", "red_body.event", "red_body.run_url",
                           "red_body.sha", "red_body.sweep", "step_run_block.workflow_text"),
    # 2026-12-04, side job transcript-page: the explainer server's /transcripts page, pinned in the commit that creates
    # it. DERIVED by running `analyse()` on the delivered source: 7 keys, each varied by a case.
    "transcript_browser.py": ("build.days", "build.out", "build.projects", "default_out.repo", "parse_days.raw",
                              "projects_dir.repo", "refresh_response.payload"),
    # backlog #588 (2026-11-14): the sweep cost-table builder, pinned in the PR that creates it. DERIVED by running
    # `analyse()` on the delivered source: 7 keys, each varied by a case that names what the second value decides.
    "sweep-costs.py": ("attribute.mine", "attribute.parsed", "attribute.render", "build_table.records",
                       "build_table.sources", "main.argv", "parse_log.text"),
    # backlog #362 (2026-10-26; re-pinned at the r2 REDESIGN and again at the r3 SPLIT, which removed the branch reads).
    "session-state.py": (
        "check_summary.rollup",
        "clean.value",
        "clean.width",
        "failing_names.rollup",
        "collect.now",
        "collect.root",
        "collect.run",
        "ledger_add.id_",
        "ledger_add.now",
        "ledger_add.on_done",
        "ledger_add.path",
        "ledger_add.what",
        "ledger_done.id_",
        "ledger_done.path",
        "main.argv",
        "main.root",
        "main.run",
        "read_ledger.path",
        "render.ledger",
        "render.ledger_problems",
        "render.now",
        "render.pr_error",
        "render.prs",
        "render.truncated",
    ),
    # backlog #373 (2026-10-27): the fixture-git guard varies every parameter but `main.argv` (EXEMPT, reason
    # below); the helper's one parameter is its extras, varied by the HOME and author-identity callers.
    "check-fixture-git-isolation.py": (
        "check_source.rel", "check_source.src", "main.argv", "main.exempt", "main.root",),
    "fixture_git.py": ("env.extra",),
    # backlog #364 (2026-10-27): the launcher's world runner. The world plumbing is EXEMPT with its
    # reason (one built world per suite run); everything a case decides is varied.
    "check-run-hook.py": (
        "apply_mutant.m", "apply_mutant.text", "build.launcher", "build.x", "cases.w", "discard.w",
        "kill_report.markers", "kill_report.mutants", "kill_report.real", "kill_report.w", "main.argv",
        "main.launcher", "no_git_base.candidates", "red_names.results", "run_worlds.markers", "run_worlds.only",
        "run_worlds.w", "verdict.got", "verdict.want",),
    # backlog #223 (2026-10-26): every parameter varied except `main.argv`, EXEMPT with its reason.
    "check-hook-commands.py": (
        "check.path", "check.root", "check.unregistered",
        "field_problems.settings",
        "main.argv", "main.root", "main.unregistered", "problems.commands", "problems.on_disk",
        "problems.unregistered",),
    # The work-lines backfill (2026-10-22). Every parameter is varied by a case; none is exempt.
    # ⟳ r1 fold: `read_transcripts.root` left — every checkout is read now, keyed in `replay`.
    "backfill-work-lines.py": (
        "apply_marker.marker", "apply_marker.text", "classify.args", "decide.births",
        "decide.plans", "decide.seen", "find_calls.cmd", "find_calls.cwd", "ground_truth.root",
        "ground_truth.tdir", "read_transcripts.tdir",
        "render_table.rows", "replay.events", "replay.root", "replay.stats", "run.births",
        "run.plan_dir",
        "run.root", "run.tdir", "run.write",
    ),
    # ⟳ dashboard-retire S2 Task 10: `needs_from_dashboard.text` left with its function (the old store is no
    # longer read); `needs_from_asks.directory` (dashboard-retire S1) is examined in its place.
    # The logged goal tree (backlog #363; `row_fates`, backlog #484). Every parameter is varied by a
    # case; none is exempt.
    "goal-tree.py": (
        "append_if_changed.path", "append_if_changed.snap", "changes.cur", "changes.prev",
        "collect.root", "collect.run", "consolidate.items", "counts_conflict.item", "derive.goals",
        "derive.now", "derive.src", "derive_thread.src", "derive_thread.t", "identity.text",
        "main.argv", "main.now", "main.root", "main.run", "multiplicity.text",
        "needs_from_asks.directory", "needs_from_backlog.text", "needs_from_ledger.entries",
        "needs_html.snap", "needs_lines.snap", "needs_owner.row", "needs_state.snap",
        "parse_threads.text", "read_log.path", "render_page.built", "render_page.live",
        "render_page.log", "render_text.snap", "row_fates.text",
        # ⟳ backlog #470: `segments.*` leave — `segments` moved into `page_markup.key_segments` (the
        # name in goal-tree is now an alias, not a definition), and is examined by page_markup's suite.
        "tree_lines.snap",
        "write_page.built", "write_page.live", "write_page.log", "write_page.out",
    ),
    # Every generated page rebuilt on merge (owner decision D3). Every parameter varied; none exempt.
    "regen-pages.py": (
        "main.argv", "main.pages", "main.run", "main.stdin", "may_merge.cmd", "pages_for.pages",
        "pages_for.payload", "regen.names", "regen.pages", "regen.run", "regen.timeout",
        "registered_events.settings", "report.results", "report.wall",
    ),
    # The plan-file reader (the work-lines PAGE retired, backlog #389: `render.*` and `main.plan_dir`
    # leave with the renderer and the page-writing main). `main.argv` is EXEMPT, with its reason.
    "gen-work-lines.py": (
        "build_forest.plans",
        "line_state.node",
        "main.argv",
        "parse_plan.name",
        "parse_plan.text",
        "parse_plan.touched",
    ),
    # The status guard's verdict. ⟳ 2026-12-09: `parse_status.text` left with the grammar, for page_markup.py's
    # entry below, where its cases now call it. `main.argv` is exempted above (its second value
    # re-enters the suite); everything else is varied by a case.
    "check-goal-status.py": (
        "main.argv",
        "main.armed_override",
        "main.repo",
        "verdict.armed",
        "verdict.docs",
    ),
    # ⟳ 2026-10-20, the transcript reference guard (backlog #328's sibling, owner-requested).
    # Ten parameters, every one varied by a case rather than exempted — the guard's first run
    # reported four unvaried (`transcript_for.td`, `.second`, `main.argv`, `main.log`) and each
    # was fixed by supplying a SECOND REAL INPUT, not by writing an exemption: a second temp
    # directory, a different closing message, the no-action argv branch, and a second log path
    # that must stay UNWRITTEN on a quiet turn.
    "check-transcript-references.py": (
        "assistant.text", "bare_references.text", "judge.payload", "main.argv", "main.log",
        "main.stdin", "transcript_for.first", "transcript_for.second", "transcript_for.td",
        "user.text",
    ),
    # ⟳ 2026-10-14, the round-6 one-canonical-source redesign. ⟳⟳ r6 CLAUDE M5: **FOUR**
    # parameters, all varied by cases — the word "Three" stood here while the enumeration below it
    # listed four and this guard reported "4 parameter(s) examined", the third instance on this
    # branch of a number sitting beside the data that contradicts it. They are: `audit.root` and
    # `main.root` over synthetic trees and the real repo, `audit.canons` over the live table and a
    # synthetic one-canon spec, and `main.argv` (see below).
    # ⛔ AND THE DIRECTION THIS PIN IS UNGUARDED IN, STATED HERE BECAUSE NOTHING ELSE WILL SAY IT
    # (r6 CLAUDE M5): under-pinning is SILENT. Measured on a copy over a green control and a green
    # re-control — removing `main.argv` from this tuple, which is the exact defect this entry was
    # corrected for, gives **rc=0, undetected**; adding a bogus `main.bogus` gives rc=1, caught.
    # The comparison is `pinned - keys` only, so a parameter added to `audit` or `main` with no pin
    # update produces NO signal. Re-derivation is what established this value and is all there is.
    # ⚠ `main.argv` IS here, and the route to it is the point: this check caught both driving
    # cases passing `[]`, so `argv` was indistinguishable from a constant. Removing the
    # parameter satisfied THIS guard and then broke `check-main-drivable.py`, whose
    # `_passes_extra_world` reads `positional[1:] | kwonly` and so needs the world to sit
    # BEYOND argv (ADR-0014 D1). So argv stays and carries real behaviour — an unknown flag
    # exits 2 — which is what makes it varied rather than exempted.
    "check-canonical-source.py": (
        "audit.canons",
        "audit.root",
        "main.argv",
        "main.root",
    ),
    # ⟳ 2026-10-16: the claim-propagation guard arrives. Key set DERIVED by running this
    # file's own `analyse()` against it, as the refusal message instructs — not guessed.
    "check-claim-propagation.py": (
        "audit.root",
    ),
    "check-main-drivable.py": (
        # ⟳ 2026-10-03, THE SCOPED ARCHITECTURE REVIEW. `reads_the_live_world` and
        # `case_locals` are GONE, deliberately: the review measured that the rule
        # dispatched on an expression's TOP NODE and defaulted to True — 21 of 21
        # element-level credits on disk exited that default without a child being
        # examined — so the whole expression rule was replaced by `world_class`, three
        # leaf classes recursing over the grammar. Those keys retire WITH their
        # functions and `world_class`'s own parameters take their place.
        # ⚠ DERIVED BY RUNNING `analyse()`, not edited by hand: a first attempt added
        # `_bound_values` and `guard_world_globals`, which this guard does not examine
        # because the suite does not drive them at two call sites — and it said so.
        "argv_forwarders.tree",
        "assess.debt",
        "assess.texts",
        "assess.whole",
        "classify.path",
        "classify.text",
        "computed_argv.expr",
        "computed_argv.fn",
        "computed_argv.tree",
        "computed_argv.world",
        "dispatches_a_suite.tree",
        "global_writes.aliased",
        "global_writes.fn",
        "globals_aliases.aliased",
        "globals_aliases.fn",
        "live_substitutions.aliased",
        "live_substitutions.fn",
        "live_substitutions.lineno",
        "live_substitutions.writes",
        "main.argv",
        "main.root",
        "module_globals.tree",
        "note_globals_imports.tree",
        "suite_main_calls.tree",
        "suite_reachable.tree",
        "world_class.depth",
        "world_class.expr",
        "world_class.fn",
        "world_class.tree",
        "world_class.world",
        "world_names.start",
        "world_names.tree",
    ),
    # ⟳ 2026-09-30, backlog #201/#202: the guard that reconciles the matcher's exit codes with its
    # hook's `case` arms. Pinned in the same commit that creates it — this guard REFUSED the file
    # until it was. DERIVED by running this module's own `analyse()` on the delivered source, not
    # transcribed: six keys over four pure functions, `findings = []` on the first run.
    # ⟳ 2026-10-01 — THREE KEYS RETIRED WITH THEIR SUBJECT, and this guard was right to demand
    # the deletion be deliberate. `dangling_detail` is GONE, and `verdict` no longer takes
    # `dangling`. R3 was four successive PROXIES for a semantic property — "does this sentence
    # promise a detail it does not have?" — and each proxy had a boundary a later round found:
    # adjacency (r3 M4), label spellings (r5 H1), the position of $OUT (r6 B1), render-invariance
    # (the r6 repair, defeated the same day). Measured over one eleven-arm corpus: the label
    # vocabulary caught 5 of 11, the render comparison that replaced it caught 3 — FEWER — and the
    # equality that replaced both catches 11. So the rule is now `undeclared_render`: what the hook
    # renders with no detail must EQUAL a hand-authored sentence in DECLARED_RENDER. No judgement
    # is computed; it moved to a human in a diff, which is the only authority a semantic question
    # has. The three keys below are its replacements.
    # ⟳ 2026-10-15, the reference-namespace guard. Four parameters, all varied by cases:
    # `violations.diff_text` over diffs the cases build, `violations.scope` over the live
    # tuple and a one-element one, and `main.argv`/`main.root` over TWO worlds — a spine-doc
    # world and a hook world, each driven in both directions.
    # ⚠ `main.root` took one value until THIS guard refused the file ("3x `bad`"), which is
    # the second world existing at all. The key set is DERIVED by calling `analyse()`, not
    # typed from reading the source.
    # ⟳ 2026-10-30, PR #442 r2: `violations.diff_text` RETIRES with the multi-file diff it parsed —
    # the exemption now reads the base file per path, so `violations` takes one path's added lines
    # and a budget, and the fetch is `scan`. Derived by calling `analyse()`; `scan.root`/`scan.base`
    # are passed by unpacking a world, which the analyser does not examine.
    "check-reference-namespace.py": (
        'added_lines.one_path_diff', 'exemption_budget.base', 'exemption_budget.head',
        'main.argv', 'main.root', 'scan.head', 'scan.scope',
        'violations.added', 'violations.budget', 'violations.path', 'violations.scope',
    ),
    "check-rc-contract.py": (
        'dead_arms.defined', 'dead_arms.hook_src', 'dead_arms.probe_max',
        'defined_codes.matcher_src', 'handled_codes.codes', 'handled_codes.hook_src',
        'observe.hook_src', 'observe.out', 'observe.rc', 'verdict.dead',
        'verdict.defined', 'verdict.handled'),

    # ⟳ 2026-10-01, backlog #196 + round 7 B2 — THE HOOK'S OWN GUARD, pinned in the commit that
    # creates it. R3 moved here from `check-rc-contract.py`, which is why THREE keys retired there
    # in the same change: `dangling_detail.codes`, `dangling_detail.hook_src` and
    # `verdict.dangling` — the keys a reader will actually see leaving, measured against HEAD.
    # ⚠ ROUND 7 L2 — THE FIRST VERSION OF THIS COMMENT NAMED `undeclared_render.*` AND
    # `verdict.undeclared`, which only ever existed in an intermediate uncommitted state during
    # the fold. It described a retirement no reviewer could find in the diff. A comment about a
    # change must be true of the change as it will be READ, not of a state it passed through.
    # Why it moved: R3's subject is the HOOK'S RENDERED TEXT, so it was never a cross-file rule —
    # every Blocking in rounds 3 to 7 landed on it while R1/R2 produced none. And the cross-file
    # guard observed the hook by STAGING A MINIMAL TREE, a proxy for the repo; this one runs the
    # REAL hook IN THE REAL REPO through one ARGV seam, so round 7 B2 (an arm branching
    # on `.claude/settings.json` rendering a dangling `Detail:` while the guard said clean) cannot
    # exist. DERIVED by running this module's own `analyse()` on the delivered source.
    # ⟳ 2026-11-28, backlog #755: the sweep-growth ratchet, pinned in the commit that creates it. Its four
    # `run_check` parameters were flagged never-varied; a direct-call case was added rather than an exemption.
    "check-sweep-growth.py": (
        'main.argv', 'main.root', 'row_problem.row', 'run_check.base', 'run_check.root', 'run_check.subject',
        'run_check.today', 'within.allow_s', 'within.growth_ms'),
    "check-surface-recall.py": (
        'coverage.declared', 'coverage.defined', 'render.hook',
        'render.out', 'render.rc', 'undeclared_render.declared',
        'undeclared_render.hook'),

    # ⟳ 2026-09-30, backlog #194: the memory-link guard, pinned in the commit that creates
    # it. Its `tracked` parameter was flagged here as never-varied and two cases were added
    # rather than an exemption taken — the comparison that reads it is now guarded.
    # ⟳ 2026-10-19: the memory-index injection budget, pinned in the commit that creates it
    # — this guard REFUSED the file until it was. DERIVED by running `analyse()` on the frozen
    # source, not transcribed: 8 keys, `findings = []`. ⚠ It reported FOUR keys on the first
    # draft; `main.index`, `main.limit` and `budget_verdict.label` exist because
    # `check-main-drivable.py` (ADR-0014 D1) demanded main() take its world as parameters, and
    # driving it that way immediately printed a CANNOT RUN naming `docs/memory/MEMORY.md`
    # about a temp fixture it had never opened. The pin and that defect have the same cause.
    "check-memory-index-budget.py": ('budget_facts.label', 'budget_facts.limit', 'budget_facts.n_chars', 'budget_verdict.label', 'budget_verdict.limit', 'budget_verdict.n_chars', 'index_chars.path', 'main.argv', 'main.index', 'main.limit', 'render.f', 'unknown_args.argv', 'warn_threshold.limit'),
    # backlog #470 (2026-11-03): the key-link guard, pinned in the commit that creates it. DERIVED by running
    # `analyse()` on the delivered source; every parameter varied by a case, none exempt.
    # ⟳ review round 1: + rules 1b, 4, 5 and the page-set / node parameters of `check_pages`, re-derived.
    "check-page-links.py": ("built_hrefs.name", "built_hrefs.text", "check_pages.d", "check_pages.names",
                            "check_pages.node", "check_sources.root", "dangling.pages", "duplicate_ids.page",
                            "fragment_targets.own", "fragment_targets.page", "ids.page", "inline_scripts.page",
                            "main.argv", "main.root", "nested_anchors.page", "script_errors.node",
                            "script_errors.pages", "unlinked_keys.page"),
    # ⟳ 2026-11-19 (memory hygiene option B, part 1): the memory-shape guard, pinned in the commit
    # that creates it. DERIVED by running `analyse()` on the delivered source: 7 keys, no findings —
    # after `main.argv`, `main.memdir`, `link_targets.text` and `unknown_args.argv` were each varied
    # by a second call site rather than exempted.
    # ⟳ 2026-11-20, PR #605 review r1 fold: + `scalar_problem.value` (the YAML-scalar check), re-derived
    # with `analyse()`: 8 keys, no findings.
    # ⟳ 2026-11-20, PR #605 Phase 6 fold (the link reader brackets instead of parsing): `link_targets`
    # is gone; + `link_reading.text`, `uncertain_regions.text`, `index_violations.index_text` and
    # `index_violations.texts` (the CANNOT-READ message cases call it directly). Re-derived with
    # `analyse()`: 11 keys, no findings.
    "check-memory-shape.py": ('index_violations.index_text', 'index_violations.texts',
                              'link_reading.text', 'main.argv', 'main.memdir', 'parse_frontmatter.text',
                              'scalar_problem.value', 'shape_violations.index_text',
                              'shape_violations.texts', 'uncertain_regions.text', 'unknown_args.argv'),
    "check-memory-link.py": ('link_verdict.is_symlink', 'link_verdict.link_exists', 'link_verdict.n_entries', 'link_verdict.target', 'link_verdict.tracked', 'slug_for.repo'),
    # ⟳ 2026-09-29, backlog #191: the LLM recall matcher, pinned in the commit that creates it
    # — this guard REFUSED the file until it was, the fifth time it has caught a new script
    # arriving unmeasured. DERIVED by running `analyse()` on the delivered source AFTER the module
    # was frozen, not transcribed: 33 keys, `findings = []`. Nine were findings on the first run
    # (all six parameters of `cache_document`, plus `load_triggers.d` and `memory_files.d`) and
    # every one was fixed by VARYING the value, never by an EXEMPT row — a second cache document
    # differing in all six arguments, a second corpus directory and an empty one.
    'recall-llm.py': (
        'build_prompt.steps',
        'build_prompt.triggers',
        'cache_document.corpus_size',
        'cache_document.picks',
        'cache_document.plan',
        'cache_document.plan_text',
        'cache_document.triggers',
        'cache_document.when',
        'cache_path.slug',
        'cache_verdict.cache',
        'cache_verdict.plan_text',
        'corpus_verdict.n_files',
        'corpus_verdict.n_triggers',
        'fire_output.entry',
        'fire_output.trigger',
        'first_unticked.plan_text',
        'frontmatter_description.text',
        'load_triggers.d',
        'lookup.cache',
        'lookup.step',
        'memory_files.d',
        'parse_cache.text',
        'parse_response.step_numbers',
        'parse_response.text',
        'parse_response.valid_names',
        'parse_trigger.description',
        'paused.sentinel_text',
        'plan_fingerprint.plan_text',
        'plan_steps.plan_text',
        'plan_verdict.steps',
        'render.entry',
        'render.trigger',
        'sentinel_plan.sentinel_text',
    ),
    # ⟳ 2026-09-23, backlog #166 + #170: the ONE owner of the observer-log record, pinned in the
    # commit that adds it — this guard refused the file until it was, which is now the fourth time
    # it has caught a new script arriving unmeasured. DERIVED by running `analyse()` on the final
    # source, not transcribed: ⚠ an earlier slice derived this honestly and then invalidated it
    # with a later edit IN THE SAME COMMIT, so it is re-derived after the module is frozen.
    # It reports NO findings — all EIGHT parameters are genuinely varied by the suite.
    # ⛔ **r3 M3 — THE COMMENT ABOVE DESCRIBED ITS OWN DEFECT AND THEN COMMITTED IT.** It said "all
    # six" and "re-derived after the module is frozen"; round 3 added a FIFTH function,
    # `append_or_raise`, and did not re-derive, so `append_or_raise.line` and `append_or_raise.path`
    # were missing — the two parameters of the fold's own headline fix.
    # ⚠ **NOTHING CATCHES THIS, BY DESIGN, AND THAT IS THE DURABLE PART OF THE FINDING:** the check
    # iterates `sorted(pinned - keys)`, so a parameter LEAVING is a finding and a parameter ARRIVING
    # is not. The live guard was `rc=0` with a pin that under-described its file by two keys. No
    # coverage was missing (`findings = []`, the suite varies `path` and `line` for both functions),
    # so this was a derivation defect — but a pin that cannot notice a new parameter is a pin whose
    # silence means nothing, which is the same one-directional asymmetry r2 M1 was about.
    # RE-DERIVED by running this guard's own `analyse(src, "observer_log.py")` on the delivered
    # module: 8 keys, `findings = []`, `pinned - keys` empty in both directions.
    'observer_log.py': (
        'append.line',
        'append.path',
        'append_or_raise.line',
        'append_or_raise.path',
        'col.v',
        'record.fields',
        'record.session',
        'record.when',
    ),
    # ⟳ 2026-09-20: the closing-table guard, pinned in the commit that adds it — this guard
    # refused it until it was, which is the third time in two days it has caught a new file
    # arriving unmeasured. DERIVED by running `analyse()`, not transcribed. It reports NO
    # findings: all six parameters are genuinely varied by the suite.
    # ⟳ 2026-10-15, backlog #49. `read` is varied by two cases that differ ONLY in the injected
    # reader at one identical citation — this guard refused the suite until they existed.
    # ⟳ 2026-10-15 — 3 KEYS BECAME 23 when that guard's `violations` stopped taking diff text.
    # ⟳⟳ 2026-10-16, backlog #291 — 23 BECOME 25, and FOUR ARE RETIRED WITH THEIR SUBJECTS:
    # `added_lines.diff_text` and `violations.doc_lines` (the guard no longer parses a diff or
    # indexes a document's lines), and `findings_for.fetch_file_diff` / `main.fetch_file_diff` (the
    # per-file diff is gone; both images come from `git cat-file`). Six arrive with the new core:
    # `added_citations.pre`/`.post`, `blob.ref_path`/`.root`, `findings_for.fetch_blob`,
    # `main.fetch_blob`. ⚠ This guard REFUSED the stale `main.fetch_file_diff` exemption as DEAD in
    # the same run, which is its own rule about exemptions working on its own population.
    'check-doc-citations.py': (
        'added_citations.post', 'added_citations.pre', 'blob.ref_path', 'blob.root',
        'changed_files.base', 'changed_files.root', 'findings_for.base',
        'findings_for.fetch_blob', 'findings_for.path', 'findings_for.read', 'findings_for.root',
        'findings_for.source', 'findings_for.tracked', 'in_scope.path', 'main.argv',
        'main.fetch_blob', 'main.fetch_changed', 'main.fetch_tracked', 'main.make_reader',
        'main.root', 'tracked_files.root', 'violations.added', 'violations.path',
        'violations.read', 'violations.tracked',),
    'check-closing-table.py': (
        'closing_acts_of.records',
        'coalesce_injected.make',
        'coalesce_injected.windows_in',
        'command_segments.command',
        'decide.acts',
        'decide.final_text',
        'final_text_of.texts',
        'has_closing_table.text',
        'mask_heredocs.command',
        'mask_quotes.command',
        'run_decide.payload',
    ),
    # ⟳ 2026-09-20: the merge-readiness checker, pinned in the commit that adds it —
    # this guard refused it until it was, one day after doing the same to the feature
    # hub's two scripts. DERIVED by running `analyse()`, not transcribed: the lesson
    # recorded just above is that a written key set goes stale between measuring and
    # pinning. `analyse()` reports NO findings here — every parameter is genuinely
    # varied by the suite.
    'check-merge-ready.py': (
        'ci_conclusion.checks',
        'pr_only_steps.workflow',
        'verdict.results',
    ),
    # ⟳ 2026-09-19: the feature hub's two scripts, pinned in the commit that wires them into CI —
    # this guard REFUSED both files until they were, which is the population half of the rule
    # doing its job on files added the same day. `analyse()` reports NO findings for either: every
    # parameter below is genuinely varied by the suite, not merely present in a signature.
    # ⚠ `sev_glyphs.severity` is the reason this set was DERIVED rather than copied from the
    # handover that measured it. That handover recorded six keys for `gen-features-page.py`,
    # correctly, and then a review fix added a seventh function an hour later — so the written set
    # was already stale when it was handed over, and pinning it would have red-ed this guard with
    # a key set that disagreed with the file by exactly the parameter the fix existed to cover.
    'check-features.py': (
        'backlog_areas.text',
        # ⟳ goal node tree Task 7: `check_cross.anchors_declared` left with the registry it read.
        'check_cross.areas_in_use',
        'check_cross.nodes',
        'check_nodes.nodes',
        'parse_features.text',
    ),
    'gen-features-page.py': (
        'render.built_at',
        'render.fragments',
        'render.generated_at',
        'render.nodes',
        'render.notes',
        'render.problems',
        'sev_glyphs.severity',
    ),
    # ⟳ 2026-09-17: the python-pin guard, pinned in the commit that creates it — this guard
    # REFUSED the file until it was. ⭐ And it earned its keep immediately: `analyse()` reported TWO
    # unvaried parameters on the first draft (`job_blocks.text` passed one value twice,
    # `verdict.exempt` omitted at all 13 call sites). Both were VARIED rather than exempted, which
    # is backlog #137's round-4 lesson applied one day later, to its own author.
    'check-python-pin.py': (
        'declared_pins.text', 'job_blocks.text', 'job_names.text',
        'running_version.version_info', 'unpinned_jobs.exempt', 'unpinned_jobs.workflows',
        'verdict.exempt', 'verdict.in_ci', 'verdict.running', 'verdict.workflows',),
    # ⟳ 2026-09-14: the review decision procedure's rules. Pinned in the commit that
    # creates them — this guard REFUSED the file until it was, which is the population
    # half of the rule doing its job. `analyse()` reports NO findings: every parameter
    # below is genuinely varied by the suite, not merely present in a signature.
    # NEW 2026-10-20 — the route-escalation promise. Pinned on arrival with ZERO findings:
    # every parameter is varied by at least two call sites, including `main()`'s world,
    # which is built inline per case because a helper's return is opaque to
    # `check-main-drivable.py` and one wrapper is one call site to THIS guard.
    # ⟳ 2026-10-20 r1 FOLD: `subjects_starved.added` and `.since` are GONE — the
    # starvation rule was REDESIGNED, not patched. It asked which path ARRIVED; it now
    # asks what the tree HELD before arming, so the parameters are `armed` and `before`.
    # `derive_routes_tried`, `derive_outcome`, `group_by_unit`, `unit_key`,
    # `parse_armed_at`, `tree_at` and `shallow_refusal` joined with it.
    # ⟳ 2026-10-20 r2 FOLD: `derive_outcome.tally` -> `seen` and `subjects_starved.before`
    # -> `before_rounds`, both RENAMED BY THE REDESIGN rather than dropped.
    # `derive_outcome` stopped taking scope_tally's COUNTS and now takes a round SET
    # (r2 YL7 — a count cannot answer a question about position); `subjects_starved`
    # stopped taking a set of PATHS and now takes (subject, round) pairs (r2 YH2 — a path
    # is not a stable identity). `component_rounds`, `rounds_in_paths`, `round_shapes`
    # and `empty_listing_refusal` joined with them.
    # ⟳ 2026-10-23: `t3_routes_collapsed.rows` is GONE WITH ITS FUNCTION — trigger 3 changed
    # its question (route collapse -> a lost bet whose next route was never logged). Retired
    # with its subject; `lost_bets`, `t3_lost_bet_not_escalated` and `t10_escalated_in_hindsight`
    # join, each varied by two distinct inputs per branch. ⟳ r1 fold: t10 is renamed
    # `t10_missed_escalation_acknowledged`, and `invalid_rows` (extracted from `main`) joins.
    # ⟳ r3 fold: the in-log acknowledgment is REMOVED (thrashing), and every key that belonged
    # to it goes WITH its subject — `acknowledgment_rejection`, `half_verdict`, `review_rounds`,
    # `main.rounds` and the `rounds` parameter of the trigger-3 readers. t10 is renamed
    # `t10_pre_trigger_lost_bet`; the readers take `pinned`, and `pinned_lost_bets` joins.
    # ⟳ r5 fold: trigger 2's WARN half, `t11_ladder_exhausted_closed`, joins; so do
    # `ladder_restarts` and `t12_ladder_restarted`, the owner's restart containment.
    'check-decision-scheme.py': (
        'component_rounds.rounds',
        'derive_outcome.after_round',
        'derive_outcome.seen',
        'derive_outcome.subject',
        'derive_outcome.unit',
        'derive_routes_tried.prior',
        'empty_listing_refusal.paths',
        'empty_listing_refusal.sha',
        'group_by_unit.rows',
        'invalid_rows.rows',
        'ladder_restarts.rows',
        'lost_bets.rows',
        'main.argv',
        'main.baseline_path',
        'main.corpus',
        'main.log_path',
        'main.starved',
        'parse_armed_at.raw',
        'pinned_lost_bets.baseline',
        'read_log.path',
        'rounds_in_paths.paths',
        'rounds_in_paths.shapes',
        'route_next.tried',
        'route_sequence_error.tried',
        'shallow_refusal.flag',
        'subjects_starved.armed',
        'subjects_starved.before_rounds',
        'subjects_starved.docs',
        't1_not_fed.rows',
        't1_not_fed.subjects_since_arming',
        't2_non_termination.rows',
        't10_pre_trigger_lost_bet.pinned',
        't10_pre_trigger_lost_bet.rows',
        't11_ladder_exhausted_closed.rows',
        't12_ladder_restarted.rows',
        't3_lost_bet_not_escalated.pinned',
        't3_lost_bet_not_escalated.rows',
        't4_no_improvement.baseline_median',
        't4_no_improvement.rows',
        't5_ranker_miss.rows',
        't6_denominator_moved.now',
        't6_denominator_moved.pinned',
        't6_denominator_moved.tol',
        't7_sample_reached.floor',
        't7_sample_reached.rows',
        'tree_at.epoch',
        'unit_key.row',
        'validate_row.prior',
        'validate_row.row',
    ),
    # ⟳ 2026-10-20 r1 FOLD: `rounds_for.base`, `.subject` and `.writers` are GONE, not
    # unexamined — the halves-relocation they belonged to was removed by route SPLIT
    # (backlog #320), so `rounds_for` is back to one parameter. Retired with their
    # subject, which is the one permitted kind of fall. `scope_lead`/`scope_tally`/
    # `scope_lead_lines` joined for the margin and abstention.
    # dashboard-retire S3 Task 15: K8's scanner. Its cases drive `scan` through many worlds.
    'check-retired-references.py': (
        'scan.root',),
    'check-review-decision.py': (
        'converged.rounds',
        'converged.scope',
        'decide.rounds',
        'decide.scope',
        'decide.tree_reviewed',
        'exit_code_for.decision',
        'parse_header.text',
        'review_scope.rounds',
        'scope_for.is_prose',
        'scope_for.paths',
        'scope_lead.rounds',
        'scope_lead_lines.lead',
        'scope_tally.rounds',
        'sequence_error.rounds',
        'thrashing_component.rounds',
    ),
    # ⟳ 2026-09-13: the CI storage fixture's falsifier. Pinned in the commit that creates it —
    # this guard REFUSED the file until it was, which is §21's population half doing its job.
    'check-storage-independence.py': (
        'gate_files.root',
        'namespace_scopes.sql',
        'problems.files',
        'problems.root',
        'storage_refs.src',
    ),
    'begin-plan.py': (
        'cmd_begin.slug_raw', 'cmd_begin.step_args', 'cmd_pause.why',
        'first_unticked.steps', 'normalise_slug.raw', 'parse_steps.plan_text',
        'pp_count_drift.actual', 'pp_count_drift.doc', 'render_banner.index',
        'render_banner.steps', 'render_plan.slug', 'render_plan.steps',
        'render_plan.today', 'render_sentinel.now', 'render_sentinel.plan_rel',
        'split_step.arg', 'tick.index', 'tick.plan_text',),
    'brief-compose.py': (
        'assert_theme_complete.also_read', 'assert_theme_complete.fragment_css',
        'assert_theme_complete.live_control', 'chrome_for.content',
        'chrome_for.generated_at', 'compose.content', 'compose.css',
        'compose.generated_at', 'compose.markup', 'compose.script', 'compose.title',
        'css_of.document', 'declared_vars.css', 'extract_tray.fragment_css',
        'extract_tray.html', 'find_source.exclude', 'find_source.explicit',
        'find_source.root', 'has_tray.html', 'light_palette_tokens.fragment_css',
        'main.argv', 'referenced_vars.css', 'shim_dark_tokens.shim',
        'vars_read_anywhere.css',),
    'build-m4-schema.py': (
        'apply_edits.s03', 'apply_edits.s04', 'assert_end_state.sql',
        'strip_comments.sql',),
    'check-anchors.py': (
        'audit.cutoff', 'audit.docs', 'audit.floor', 'audit.roots_text', 'audit.subdirs',),
    'check-anon-exposure.py': (
        'derive_no_session_access.relations', 'derive_no_session_access.spec_text',
        'evaluate.allow', 'evaluate.baseline', 'evaluate.funcs', 'evaluate.money',
        'evaluate_m4.expect_roles', 'evaluate_m4.m4rel', 'evaluate_m4.no_access',
        'evaluate_m4_functions.expect_roles', 'evaluate_m4_functions.m4fn',
        'evaluate_m4_reads.expect_roles', 'evaluate_m4_reads.m4rel',
        'evaluate_m4_reads.no_access', 'm4_functions.manifest_text',
        'm4_relations.manifest_text', 'parse_rows.stdout', 'pg_bool.s',
        'session_readable.spec_text',),
    'check-arch-findings.py': (
        'line_counts.line', 'line_counts.rx', 'line_counts.skip_comments',),
    'check-backlog-closure.py': (
        'closing_ids.subjects', 'findings.closes', 'findings.markers',
        'row_markers.text',),
    'check-banner-armed.py': (
        'assistant_texts_since_last_user.lines', 'decide.armed', 'decide.edited',
        'decide.steps', 'decide.texts', 'edited_paths_of.records',
        'highest_banner.texts', 'is_judgable.window', 'judged_window.wins',
        'log_line.detail', 'log_line.reason', 'log_line.session', 'log_line.when',
        'records_since_last_user.lines', 'run_decide.payload', 'texts_of.records',
        'windows.records',),
    'check-catalog-coverage.py': (
        'classify.column', 'classify.digested', 'digested_columns.sql',),
    # ⟳ 2026-09-22 — 7 -> 15. The warn log's producers (`log_line`, `warn_reason`, `_col`)
    # and the payload readers (`run_decide.payload`, `payload_from.stream`). ⚠ DERIVED by
    # running `analyse()` over the file, NOT transcribed: r1 Medium 4 measured that the pin
    # is compared in ONE direction (`pinned - keys`), so an ARRIVAL is silent at key level —
    # coverage leaving the new code would go unnoticed exactly as it is caught for the old.
    # ⟳ 2026-09-22 — 7 -> 17, RE-DERIVED AFTER THE CODE WAS FINAL (r2 Medium 1).
    # ⛔ THE FIRST ATTEMPT WAS DERIVED AND STILL WRONG, which is the part worth keeping: it ran
    # `analyse()` honestly, pinned 15, and THEN the same commit added `main(argv, stream)` — so
    # the derived value went stale inside the commit whose message said it was derived rather
    # than transcribed. Deriving is not a property of the method, it is a property of WHEN you
    # run it. r2 proved the gap by construction: renaming `main` to `_main` left this guard
    # GREEN while renaming `payload_from` turned it RED.
    # ⚠ The pin is compared in ONE direction (`pinned - keys`), so an ARRIVAL is silent at key
    # level — nothing would ever have told me.
    'check-ci-watched.py': (
        'decide.head_sha',
        'decide.rows',
        'decide.watching_sha',
        'log_line.detail',
        'log_line.reason',
        'log_line.session',
        'log_line.when',
        'main.argv',
        'main.stream',
        'parse_sentinel.text',
        'payload_from.stream',
        'payload_from.wait',
        'render_sentinel.sha',
        'render_sentinel.when',
        'run_decide.payload',
        'unresolved_checks.rows',
        'warn_reason.head_sha',
        'warn_reason.watching_sha',
    ),
    # ⟳ dashboard-retire S2: R1's `verdict`, `added_entry_problems` and `added_reference_errors`
    # are deleted with the entry ratchet, so their eight keys leave this table.
    'check-ask-store.py': (
        'decision_errors.category',
        'decision_errors.plain', 'decisions.plain', 'exemption_reason.marker',
        'exemption_reason.pr_body', 'fence_closes.open_run', 'fence_closes.rest',
        'fence_closes.run', 'fenced_lines.text',),
    'check-docs.py': (
        'backlog_marker_errors.label', 'backlog_marker_errors.lines',
        'backlog_marker_errors.ok_lines', 'backlog_shape_errors.label',
        'backlog_shape_errors.lines',),
    'check-explainer-delivery.py': (
        'audit.page_skills', 'audit.shared_rel', 'audit.skills_dir',),
    'check-fixture-variation.py': (
        'analyse.exempt', 'analyse.path', 'analyse.source', 'dead_exemptions.sources',
        'main.argv', 'population.root', 'population_drift.found',
        'population_drift.pinned',),
    'check-function-revokes.py': (
        'audit.allow', 'audit.files', 'migrations.d',),
    'check-gate-falsifiability.py': (
        'find_gate_defects.current_release', 'find_gate_defects.known_scripts',
        'find_gate_defects.path', 'find_gate_defects.sections', 'find_gate_defects.text',),
    'check-group-claims.py': (
        'claim_errors.all_nums', 'claim_errors.groups', 'claim_errors.open_nums',
        'duplicate_errors.groups', 'load_rows.text',),
    'check-guard-coverage.py': (
        'evaluate.covered_by', 'evaluate.exempt', 'evaluate.guards', 'evaluate.labels',
        'evaluate.live',),
    'check-handoff-path.py': (
        'check_file.path', 'check_text.text',),
    'check-live-schema.py': (
        'ambiguous.live', 'ambiguous.manifest', 'forbidden.live', 'load_accepted.path',
        'owned_relations.manifest', 'residue.live', 'residue.manifest', 'residue.mode',
        'split_residue.live', 'split_residue.manifest', 'unexpected.accepted',
        'unexpected.live', 'unexpected.manifest', 'verdict.accepted', 'verdict.live',
        'verdict.manifest', 'verdict.mode',),
    'check-paid-caller-arrival.py': (
        'report.migrations_dir', 'report.root', 'report.use_live',),
    'check-plan-code.py': (
        'count_drift.actual', 'count_drift.doc', 'diagnostic_tail.stderr',
        'diagnostic_tail.stdout', 'diagnostic_tail.window', 'home_escapes.src',
        'load_manifests.root', 'main.argv', 'mutate_delivered.progress',
        'mutate_delivered.root', 'parse_fail_names.out', 'progress_line.done',
        'progress_line.label', 'progress_line.total', 'run_mutations.d',
        'run_mutations.known', 'run_mutations.muts', 'run_mutations.progress',
        'run_suite.d', 'run_suite.name', 'run_suite_parts.d', 'run_suite_parts.name',
        'stage_tree.dest', 'stage_tree.root', 'stderr_progress.done',
        'stderr_progress.label', 'stderr_progress.total', 'tally_line.ok',
        'tally_line.verdict',),
    'check-plan-file-tags.py': (
        'audit.root', 'coverage_shortfall.docs_root', 'coverage_shortfall.seen',
        'main.argv',),
    'check-plan-progress.py': (
        'count_steps.plan_text', 'decide.plan_text', 'decide.prev_unticked',
        'decide.sentinel_text', 'decide.stop_hook_active',
        'next_pending_task.plan_text', 'parse_sentinel.text', 'strip_field.key',
        'strip_field.text',),
    'check-plan-task-order.py': (
        'forward_refs.consumes', 'forward_refs.preexisting', 'forward_refs.produces',
        'identifiers_in.line', 'parse_plan.text',),
    'check-producer-enumeration.py': (
        'bare_alias.expr', 'branches_in.expr', 'defining_expression.ident',
        'defining_expression.line_no', 'defining_expression.path', 'find_table.lines',),
    'check-ratchet-contract.py': (
        'check_caller.caller_blob', 'check_caller.path', 'check_caller.text',
        'check_contract.path', 'check_contract.text', 'discover_guards.script_paths',
        'discover_ratchets.ci_yaml', 'discover_ratchets.script_texts',
        'evaluate.caller_blob_for', 'evaluate.manifest_stems', 'evaluate.texts',),
    'check-review-recorded.py': (
        'guarded_changes.paths', 'review_added.paths', 'verdict.added',
        'verdict.changed', 'verdict.pr_body', 'verdict.reason_of',),
    'check-review-rounds.py': (
        'audit.known', 'audit.reviews', 'has_gap_line.text', 'parse.name',
        'read_verdicts.directory', 'verdict_problems.records',
        'verdict_problems.review_names',),
    'check-roadmap-consistency.py': (
        'find_inconsistencies.sources',),
    'check-selection-card.py': (
        'card_problems.questions', 'payload_of.raw',),
    'check-selftest-counts.py': (
        'borrow_errors.mod', 'declares.count_drift', 'declares.src',
        'population_errors.found', 'population_errors.pinned', 'printed_total.out',),
    'check-sentinel-meanings.py': (
        'evaluate.conjunction_ok', 'evaluate.live', 'evaluate.meanings',),
    'check-storage-grant-pin.py': (
        'digest.sql', 'extract_policy.text',),
    'check-test-counts.py': (
        'actual_counts.results', 'assert_describes_this_tree.config',
        'assert_describes_this_tree.results', 'compare.actual', 'compare.documented',
        'documented_counts.roadmap_text', 'load_results.path', 'test_sources.config',),
    'check-theme-token-coverage.py': (
        'audit.known_gap', 'audit.light', 'audit.shim', 'css_block_tokens.selector',
        'css_block_tokens.text', 'shim_tokens.text',),
    'check-vocabulary-collisions.py': (
        'evaluate.allowed', 'evaluate.cols', 'evaluate.stems',),
    # ⟳ 2026-09-23, backlog #176 — RE-DERIVED by running `analyse()` over the frozen source, not
    # edited by hand, and it grew 28 -> 49. THREE pins left for cause and the guard named all three
    # by refusing: `verdict_path.out_path`, `verdict_path.override` and `verdict_record.out_path`
    # are gone because the review's identity stopped being derived from the scratch `--out` and is
    # now SUPPLIED (`--review-id`). That is a subject deleted, not coverage quietly dropped — the
    # distinction this dict exists to force someone to state. What arrived with it: the promotion
    # (`promotion_path`, `promote`), the one overwrite policy (`overwrite_refusal`), the id's
    # validation (`review_identity`), and the pure helpers this file already had cases for but had
    # never pinned (`case_line`, `timeout_advice`, `unredirected`, `reviewed_state.repo_root`).
    # ⚠ DERIVED BY RUNNING `analyse()`, not written by hand — this dict's own rule.
    # Newly examined 2026-10-07: the file gained a `--self-test`, which is what puts it in
    # this population at all. `usable_models` is the pure ordering rule split out of the
    # cache read so it could be cased on a machine with no `~/.codex` — which CI is.
    'codex-frontier-model.py': (
        'refusal_message.data',
        'usable_models.data',
    ),
    'codex-review.py': (
        'case_line.got', 'case_line.name', 'case_line.ok', 'case_line.reason',
        'case_line.want', 'classify.exit_code', 'classify.message', 'classify.min_chars',
        'classify.out_path', 'classify.stdout', 'classify.timed_out',
        'dir_snapshot.directory', 'intrusions.after', 'intrusions.before', 'intrusions.ours',
        'overwrite_refusal.allow_overwrite', 'overwrite_refusal.exists',
        'overwrite_refusal.path', 'overwrite_refusal.what', 'promote.allow_overwrite',
        'promote.body', 'promote.dest', 'promotion_path.review_id', 'promotion_path.who',
        'prompt_demands_a_file.text', 'quarantine.created', 'quarantine.dest',
        'review_identity.review_id', 'reviewed_state.repo_root', 'timeout_advice.attempts',
        'timeout_advice.timeout', 'unexpected_writes.after', 'unexpected_writes.before',
        'unexpected_writes.written_by_us', 'unredirected.env', 'verdict_path.review_id',
        'verdict_record.attempts', 'verdict_record.dirty', 'verdict_record.exit_code',
        'verdict_record.gate_ran', 'verdict_record.head', 'verdict_record.intrusions_seen',
        'verdict_record.model', 'verdict_record.prompt', 'verdict_record.reason',
        'verdict_record.review_id', 'watched_dirs.out_path', 'write_verdict.path',
        'write_verdict.record',),
    'coverage_verdict.py': (
        'not_measured_reason.cause', 'not_measured_reason.declared',
        'not_measured_reason.entries',),
    # ⟳ 2026-09-15, PR #295 — the `src_root_help` keys are pinned HERE, in the entry that
    # WINS, and the reason is r5's High: they were first added as a SECOND `'explainer-serve.py'`
    # key earlier in this literal. A duplicate key in a dict literal is not an error — the last
    # one silently replaces the first — so all three pins were discarded at import, and the guard
    # stayed green while the remedies for r1 H1 and r2 High were unprotected.
    #
    # ⚠ AND THE FIRST ATTEMPT PINNED NAMES THE REDESIGN HAD ALREADY DELETED — `env_value` and
    # `repo`, copied from a comment written BEFORE r3 changed the signature to `(observed,
    # pidfile)`. The guard refused immediately and said so by name, which is the pin working in
    # the direction it is built for: `pinned - examined` is exactly "coverage left and nobody
    # noticed". A pin copied from prose is a pin about the prose.
    'explainer-serve.py': (
        'explainers.root', 'format_question_entry.now', 'format_question_entry.payload',
        'index_html.root', 'is_fragment.p', 'is_standing.p', 'latest_target.root',
        'md_render.text', 'pid_alive.pid', 'question_text.payload', 'resolve_page.root',
        'resolve_page.url_path', 'revision.p', 'safe_path.url_path',
        'src_root_help.observed', 'src_root_help.pidfile',
        'stale_verdict.built_ns', 'stale_verdict.newest_source_ns',),
    'gen-backlog-page.py': (
        'build.edited', 'build.generated_at', 'build.rows', 'build.sha', 'build.stamp',
        'build.unread', 'bundle_options.rows', 'bundle_tags.raw',
        'changes_from_versions.versions', 'contradiction_errors.rows', 'dep_rank.num',
        'dependency_mermaid.by_num', 'dependency_svg.by_num', 'depends_errors.depends',
        'depends_errors.open_nums', 'depends_errors.roots', 'drift_notes_for.rows',
        'drift_notes_for.unread', 'is_delimiter.line', 'link_contrast_errors.minimum',
        'link_contrast_errors.page', 'link_rule_drift.page', 'md.text', 'parse.lines',
        'parse.unread', 'plain.text', 'report_run.rows', 'report_run.unread',
        'report_unread.unread', 'row_ish.line', 'rows_of.text',
        # ⛔ `undescribed.groups` and `undescribed.open_nums` REMOVED 2026-09-11, deliberately and
        # with a reason, which is what this guard's message asks for. `undescribed()` is DELETED,
        # not renamed and not made private: under backlog #90's adopted policy an open item that
        # belongs to no group is normal rather than debt, so the question the function answered
        # ("which open items has nobody described?") stopped being a question. Two keys retired
        # WITH THEIR SUBJECT. `sanitise_groups` keeps both of its keys — it survived the change.
        'sanitise_groups.groups', 'sanitise_groups.open_nums',
        'unread_note.unread', 'waiting_on.size',
        'word_diff.after', 'word_diff.before',),
    'gen-goals-page.py': (
        'parse_adr.text', 'parse_header.head_lines', 'parse_header.text',
        'parse_milestones.text', 'parse_roots.text',),
    'gen-m4-manifest.py': (
        'derive.source', 'has_m4.catalog', 'has_m4.manifest', 'psql.db', 'psql.sql',),
    'page_chrome.py': (
        'assert_wired.page', 'assert_wired.where', 'chrome_bar.refresh',
        'chrome_bar.slug', 'chrome_bar.when', 'contrast_ratio.bg', 'contrast_ratio.fg',
        'has_control.page', 'missing_palettes.page', 'provenance.now', 'provenance.root',
        'stamp.when',),
    # ⟳ 2026-09-16 — `peer-sites.py` arrives pinned rather than as debt. Note `parse_hunks.diff`
    # in this set: the RULE was split out of `changed_lines` because this very guard refused the
    # welded version, so the pin records not just what is examined but that the split happened.
    'peer-sites.py': (
        'changed_lines.path', 'changed_lines.ref', 'containers.src',
        'parse_hunks.diff', 'report.src', 'report.touched',),
    # ⟳ backlog #470: + the key-link functions, re-derived by running `analyse()`.
    # ⟳ review round 1: + `page_tokens`, `render_unlinked`, `use_rows`, re-derived.
    # ⟳ 2026-12-09: + the document-Status grammar moved from check-goal-status.py (`parse_status`, `head_lines`).
    'page_markup.py': (
        'escape.s', 'head_lines.n', 'head_lines.text', 'key_link.key', 'key_link.kind', 'key_link.repo', 'key_segments.repo',
        'key_segments.text', 'link_html.page', 'link_html.repo', 'link_keys.repo', 'link_keys.text',
        'page_tokens.page', 'parse_status.text', 'render_unlinked.s', 'repo_from_remote.url', 'safe_href.url', 'scan.keys',
        'scan.s', 'thread_id.key', 'trim_url_tail.url', 'use_repo.repo', 'use_rows.rows',),
    'prior-art.py': (
        'search.show_all', 'search.terms',),
    'subject_status.py': (
        'last_commit.path', 'runtime_references.tables', 'subject_banner.script',
        'subject_banner.subject', 'subject_tables.subject',),
    'verify-exclusion-reasons.py': (
        'md5_payloads.sql',),
}

# ── EXEMPTIONS, EACH WITH ITS REASON ─────────────────────────────────────────────────────
# `"<function>.<parameter>": "<why one value is right>"`. A parameter genuinely decided by one
# value is not a defect; an UNWRITTEN one is. Prose here is the artefact that says the question
# was asked and answered, which is what r4 L1 proved is needed.
# ⛔ KEYED `file:function.parameter` — r8 H2. `KNOWN_UNVARIED` was keyed by file and this was
# not, so an exemption written for one script silenced the same `function.parameter` in EVERY
# script. r7 widened the population from 2 files to 48 and gave only one of the two ratchets a
# file dimension; a brand-new script defining a function called `run_suite_parts` would have
# inherited an excuse written about a different file entirely.
EXEMPT: dict[str, str] = {
    "check-page-types.py:main.argv": "main() has ONE call site in the suite, the `gate` helper; its callers vary argv (no flag, --base with base, origin/base, origin/absent and an empty string; --built with a whole directory, one lacking a page, one holding a wrong page, and none)",
    "check-page-types.py:main.root": "main() has ONE call site in the suite, the `gate` helper; its callers hand it a fresh repository per case (the trees vary through `world`), a shallow clone, a directory that is no repository, and for the owned number a plain directory holding the tree and the backlog",
    # 2026-12-06, backlog #847 round-1 fold (R1-L1): the byte-identity reference is page_fragment's own output.
    "goal-tree.py:page_fragment.live": "page_fragment has TWO suite call sites, both in backlog #847's round-1 cases, and both build the INDEPENDENT reference a write_page output is compared with, so each must pass exactly what that write_page call was given; every one of these parameters is varied at write_page's own call sites, which forward it to page_fragment unchanged",
    "goal-tree.py:page_fragment.answers": "page_fragment has TWO suite call sites, both in backlog #847's round-1 cases, and both build the INDEPENDENT reference a write_page output is compared with, so each must pass exactly what that write_page call was given; every one of these parameters is varied at write_page's own call sites, which forward it to page_fragment unchanged",
    "goal-tree.py:page_fragment.answers_error": "page_fragment has TWO suite call sites, both in backlog #847's round-1 cases, and both build the INDEPENDENT reference a write_page output is compared with, so each must pass exactly what that write_page call was given; every one of these parameters is varied at write_page's own call sites, which forward it to page_fragment unchanged",
    "goal-tree.py:page_fragment.judge": "page_fragment has TWO suite call sites, both in backlog #847's round-1 cases, and both build the INDEPENDENT reference a write_page output is compared with, so each must pass exactly what that write_page call was given; every one of these parameters is varied at write_page's own call sites, which forward it to page_fragment unchanged",
    "goal-tree.py:page_fragment.nodes": "page_fragment has TWO suite call sites, both in backlog #847's round-1 cases, and both build the INDEPENDENT reference a write_page output is compared with, so each must pass exactly what that write_page call was given; every one of these parameters is varied at write_page's own call sites, which forward it to page_fragment unchanged",
    "goal-tree.py:page_fragment.open_rows": "page_fragment has TWO suite call sites, both in backlog #847's round-1 cases, and both build the INDEPENDENT reference a write_page output is compared with, so each must pass exactly what that write_page call was given; every one of these parameters is varied at write_page's own call sites, which forward it to page_fragment unchanged",
    # 2026-12-03, backlog #481 plan Tasks 1-2 (mutation early stop): suite_stop.py and check-plan-code.py's stop.
    "suite_stop.py:declared_tail.doc": "declared_tail has ONE suite call site, case 29's `dt` helper, whose callers vary the doc (three declaration forms, and no declaration at all) and the count it is checked against; `dt.doc` is what the cases vary",
    "suite_stop.py:stop_arg.argv": "stop_arg has ONE suite call site, case 30's `sa` helper, whose callers vary argv (no flag, the flag with a value, the flag with none) while sys.argv holds a DIFFERENT value, so a read of sys.argv goes red",
    "suite_stop.py:tail.st": "tail is the closure declared_tail RETURNS; its one suite call site is inside `dt`, which builds a fresh state per call from the varied `ran` count (3 and 4), so the state it reads is varied",
    "check-plan-code.py:control_parts.d": "control_parts' ONE direct suite call site is #481 case 3, which asks one question — does a control of an OPTED-IN target get a stop — so it needs one opted-in tree; every other control is driven end to end through run_mutations, whose cases vary the tree, the target name and the seeds",
    "check-plan-code.py:control_parts.name": "control_parts' ONE direct suite call site is #481 case 3, which asks one question — does a control of an OPTED-IN target get a stop — so it needs one opted-in tree; every other control is driven end to end through run_mutations, whose cases vary the tree, the target name and the seeds",
    "check-plan-code.py:control_parts.seeds": "control_parts' ONE direct suite call site is #481 case 3, which asks one question — does a control of an OPTED-IN target get a stop — so it needs one opted-in tree; every other control is driven end to end through run_mutations, whose cases vary the tree, the target name and the seeds",
    "check-plan-code.py:control_parts.trees": "trees is read only when seeds are given (it is forwarded to seed_apply/seed_revert's callers); its ONE suite call site is #481 case 3, an UNSEEDED control asserting no stop is passed, where trees is unread; seeded controls are driven end to end through run_mutations, whose own trees argument the seeded cases vary",
    "check-regen-features-hook.py:main.argv": "main() has ONE call site in the suite, case 1's drive of the whole suite; its only other argv is a usage error (rc 2) that reads no world. A second suite-driving call site would not recurse (only a run over the real hook nests, `if hook == _HOOK`), but it could only pass `--self-test` again: the argv decides nothing but whether the suite runs at all",
    "check-regen-features-hook.py:main.hook": "main() has ONE call site, which hands it a constructed path that does not exist; the real hook is the default every run of the suite uses, and passing it from a case would drive the suite inside itself without end",
    # 2026-11-30, explain wave 1 plan Task 1 (backlog #762): check-explain-wave1.py and check-shipping-sets.py's closure.
    "check-explain-wave1.py:main.argv": "main() has ONE call site in the suite, the `run` helper; its callers vary argv (no flag, --require a, a,b, a,c, all, --only, an unknown id) and `run.argv` is examined and varied",
    "check-explain-wave1.py:main.root": "main() has ONE call site, the `run` helper, which hands it a fresh copy of the fixture source tree each call; what main decides on is the targets' observations, varied through `run.targets`, and root only reaches the fetches, whose own cases vary the tree (src, src_today, registered, tracked)",
    "check-explain-wave1.py:main.targets": "main() has ONE call site, the `run` helper, which forwards targets unchanged; `run.targets` is examined and varied (the fake MET / NOT MET / NOT RUN three, and the raising fetch)",
    "check-explain-wave1.py:served.root": "served() has ONE direct suite call site, `_serve_get`, which serves the default root; the root a project uses (docs/explainers) is passed only by fetch_page_root, which target 16 runs end to end on the real tree under CI's --require, and `_env.root`, which builds it, is examined and varied (a root alone, a port alone, neither)",
    "check-explain-wave1.py:served.tree": "served() has ONE direct suite call site, `_serve_get`; every fetch case starts it over a different tree (wave1_tree of src or src_today, registered or not, tracked_tree), and those fetches' own keys are examined and varied",
    "check-shipping-sets.py:component_closure.m": "the closure cases share ONE fixture world and its map, whose edges are what each case reads; the start component is what the closure decides on and is varied (skill, run, opt), and the `--component-closure` CLI cases reach it through main over their own maps",
    "check-shipping-sets.py:component_closure.root": "the closure cases share ONE fixture world `cw`; root only locates the files whose loads are read, and the start component, the varied input, decides the result; a second identical world would vary the path and nothing the closure decides on",
    # backlog #631 (2026-11-27): explainer-serve.py — the server binds LOOPBACK only, and after_fork is driven through
    # ONE helper, `_after_fork_with`, whose callers vary what the listener answers and what the parent owns.
    "explainer-serve.py:listener_identity.host": "HOST is the module constant 127.0.0.1, the only address the server ever binds or probes; no caller passes another, and a second host would test a path that does not exist",
    "explainer-serve.py:patient_identity.host": "HOST is the module constant 127.0.0.1, the only address the server ever binds or probes; patient_identity only forwards it to listener_identity, whose host is exempt for the same reason (backlog #861)",
    "explainer-serve.py:port_busy.host": "HOST is the module constant 127.0.0.1, the only address the server ever binds or probes; no caller passes another",
    # backlog #748 (2026-12-02): the signed stop is sent to the same loopback address the server binds.
    "explainer-serve.py:request_stop.host": "HOST is the module constant 127.0.0.1, the only address the server ever binds or a signed stop is sent to; every caller (stop_by_record, --stop, the suite) passes it, and a second host would test a path that does not exist",
    # backlog #888 Phase 6 (2026-12-09): reap_child's logic is driven on a model child through ONE helper, `_drive_reap`.
    "explainer-serve.py:reap_child.pid": "reap_child has ONE suite call site, `_drive_reap`, whose callers vary the model child it is handed (one that ignores SIGTERM, one whose sleep raises, one whose waitpid raises after the reap, a plain one), so what each injected call does is varied; every model has its own pid and records a kill naming any other. The real defaults are driven by the X-H1 probe, in a child process this analysis does not read (backlog #888 Phase 6, the test seam)",
    "explainer-serve.py:reap_child.kill": "reap_child has ONE suite call site, `_drive_reap`, whose callers vary the model child it is handed (one that ignores SIGTERM, one whose sleep raises, one whose waitpid raises after the reap, a plain one), so what each injected call does is varied; every model has its own pid and records a kill naming any other. The real defaults are driven by the X-H1 probe, in a child process this analysis does not read (backlog #888 Phase 6, the test seam)",
    "explainer-serve.py:reap_child.waitpid": "reap_child has ONE suite call site, `_drive_reap`, whose callers vary the model child it is handed (one that ignores SIGTERM, one whose sleep raises, one whose waitpid raises after the reap, a plain one), so what each injected call does is varied; every model has its own pid and records a kill naming any other. The real defaults are driven by the X-H1 probe, in a child process this analysis does not read (backlog #888 Phase 6, the test seam)",
    "explainer-serve.py:reap_child.sleep": "reap_child has ONE suite call site, `_drive_reap`, whose callers vary the model child it is handed (one that ignores SIGTERM, one whose sleep raises, one whose waitpid raises after the reap, a plain one), so what each injected call does is varied; every model has its own pid and records a kill naming any other. The real defaults are driven by the X-H1 probe, in a child process this analysis does not read (backlog #888 Phase 6, the test seam)",
    "explainer-serve.py:after_fork.pid": "the pid must be a real child the parent can reap, so the helper always forks one; the callers vary the ANSWER's pid against it (the child's, 1, the test process's), and the manifest entry that drops the pid compare dies via the case naming it",
    # backlog #750 (2026-11-27): check-idle-stop.py — `decide_why` is the reason-returning core; `decide` and `main` forward to it.
    "check-idle-stop.py:decide_why.now": "driven through `decide()` and `main()`, which forward it unchanged; their call sites across the suite vary it (every D-series and END TO END case), and this one direct call reads the third element, the reason, which `decide` drops",
    # backlog #625 (2026-11-13): ask_answerer.py — two PURE functions each driven by ONE table loop. This scan
    # compares argument EXPRESSIONS, so a loop variable reads as one value; the ROWS vary.
    # goal node tree Task 6 (2026-11-24): check-anchors.py — each case builds its OWN tree under `tmp`, bound to
    # one name; this scan compares argument EXPRESSIONS, so a reassigned name reads as one value.
    "check-anchors.py:anchored_slugs.docs": "every case binds a freshly built tree to `d` (a spec, a plan and an ADR naming one slug; an ADR with no header), and the two expected maps differ; guarded by the manifest entry that drops docs/adr from the directories read, which dies via the case naming it",
    "check-anchors.py:read_tree.path": "one table loop of 4 files (missing, malformed, no node, a good tree), only the last readable; guarded by the manifest entry that reads a malformed tree as a vocabulary, which dies via the case naming it",
    "ask_answerer.py:page_name.doc": "one table loop of 13 rows (a page, a slug, a query string, a path that leaves the folder, the state folder, a fragment, an encoded slash); guarded by the manifest entry that drops the containment test, which dies via the case naming it",
    "ask_answerer.py:parse_reply.text": "one table loop of 6 rows (instruction, question, a KIND line in the wrong case, the label inside a sentence, an unknown kind, a KIND line alone); guarded by the manifest entry that reads every reply as a question, which dies via the case naming it",
    # ⟳ comp-suite Task 9: the six `write_into_page` exemptions (backlog #851 r1) leave — comp-suite Task 8's
    # direct --replaces calls of write_into_page vary every parameter, so each exemption guarded nothing.
    # backlog #495 r1 (2026-11-11): check-plan-code.py's re-run snapshot is threaded through run_mutations' OWN
    # recursion — every external caller passes None and run_mutations sets it to `rerun_snapshot()`'s result.
    "check-plan-code.py:run_mutations.rerun_from": "an internal recursion parameter: every external call passes None and run_mutations replaces it with `rerun_snapshot(d, ...)` before any mutant runs; the snapshot's effect is varied by the FLAKY end-to-end cases (a suite writing state BESIDE itself must NOT become FLAKY — red when the re-run reuses the first run's tree) and `rerun_fresh`'s direct cases (a CANNOT RUN string, a real snapshot)",
    # backlog #586 slice 1 (2026-11-10): strace-measure.py — its two entry points are driven through ONE helper each
    # (`_read` for analyse_log, `_merge` for merge), which forward their arguments; the helpers' CALLERS vary them.
    "strace-measure.py:analyse_log.samples": "driven through ONE helper, `_read`; its callers vary samples: an EMPTY store, which must gain the line credited to `who` (case `r2 X3`, red under both of review round 2's mutations: no insert, a wrong owner), and one already holding a key, which must keep its first owner",
    "strace-measure.py:analyse_log.shapes": "driven through ONE helper, `_read`; its callers vary shapes (an empty store per case, and the store `_stores` reads back to check each shape's owner)",
    "strace-measure.py:analyse_log.who": "driven through ONE helper, `_read`; its callers vary who (`case`, and `second.py`, whose lines must be credited to it and not to the store's earlier owner)",
    "strace-measure.py:analyse_log.log": "a temp-file path written by `_read`; analyse_log decides on the file's CONTENT, which every case varies",
    "strace-measure.py:merge.dirs": "driven through ONE helper, `_merge`; its callers vary dirs: one directory, and two directories each holding one shard, where BOTH targets and BOTH shards must be merged (cases `r2 X4`, red under review round 2's mutation that reads only the last directory)",
    "strace-measure.py:merge.jobs": "driven through ONE helper, `_merge`; its callers vary jobs (None, and a `gh run view --json jobs` view with a job that has no completedAt)",
    "strace-measure.py:merge.out": "a temp-file path `_merge` reads back; merge writes the same document wherever it goes",
    # backlog #397 (2026-11-09): ci-durations.py — temp-file paths, and the three entry points driven through ONE
    # helper each (`rec`, `rep`, `cli`), so their parameters have one call site; the helpers' CALLERS vary them.
    # ⟳ r1 fold: `fetch.*` and `append_log.path` exemptions deleted (now varied at direct call sites); the wrong
    # `main.argv` reason ("the record path needs the network") deleted — main takes an injected gh (R1-F6).
    "ci-durations.py:read_log.path": "a temp-file path; read_log decides on the file's content, which parse_log's own cases vary",
    "ci-durations.py:record_main.budget_s": "driven through ONE helper, `rec`, which forwards **kw; its callers vary budget_s (the default, 35 with a fake clock, and -1)",
    "ci-durations.py:record_main.clock": "driven through ONE helper, `rec`, which forwards **kw; its callers vary clock (time.monotonic, and a fake clock that advances 10 s per gh call)",
    "ci-durations.py:main.gh": "driven through ONE helper, `cli`; its callers vary gh (a broken gh on the --report paths, and a fake gh whose PR is already logged on the record + report paths)",
    "ci-durations.py:main.argv": "driven through ONE helper, `cli`; its callers vary argv (--report with --week 2026-W45, with --week 2025-W53, without --week; and the default record + report, with and without --budget-s -1, over two logs)",
    "ci-durations.py:main.today": "driven through ONE helper, `cli`; its callers vary today (2026-11-10, and a non-date that must crash into rc 2)",
    # backlog #534 (2026-11-06): batch-ci.py's main() runs against ONE fixture clone — every repository, PR and run
    # it acts on lives inside that clone and its fake gh, and those ARE varied (five batches, eight PRs, three runs).
    "batch-ci.py:main.root": "main() is driven against ONE fixture clone: building a second clone would vary the path and nothing main decides on; what it decides on (the batches, PRs, runs and trees inside that clone and the fake gh) is varied across the e2e's calls",
    # batch-ci r1 fold: the direct calls added for R1-F7 run over that same one clone, and the union fixture's one repo.
    "batch-ci.py:members_of.root": "members_of() is called against the ONE fixture clone, like main(); what it decides on is the TIP, varied (a batch with members, and master with none)",
    "batch-ci.py:members_of.run": "the e2e's ONE runner, real git over the fixture clone; a second runner would vary nothing members_of decides on, which is the tip's history",
    "batch-ci.py:merge_into.run": "merge_into() is driven through ONE helper (`merged`) in the union fixture, whose runner is real git; what it decides on is the two sides' CONTENT, varied across five real merges (and through plan/land in the main e2e)",
    # backlog #933 (2026-12-11): the self-test now calls `_refresh` directly, so `land`'s two closures are reached through
    # `_refresh`'s parameters. One call site each: no added case could vary the EXPRESSION. The run-time gap is backlog #940.
    "batch-ci.py:renew.n": "`_refresh` calls `land`'s closures through its own `renew`/`bind` PARAMETERS, one call site each, so one expression at one site is all a static reading can see. At run time the suite refreshes ONE member, PR 2 on `pr2` (batch-ci.py:3052-3058): a value hard-coded to it would pass too — backlog #940",
    "batch-ci.py:bind.head_branch": "`_refresh` calls `land`'s closures through its own `renew`/`bind` PARAMETERS, one call site each, so one expression at one site is all a static reading can see. At run time the suite refreshes ONE member, PR 2 on `pr2` (batch-ci.py:3052-3058): a value hard-coded to it would pass too — backlog #940",
    "batch-ci.py:bind.sha": "`_refresh` calls `land`'s closures through its own `renew`/`bind` PARAMETERS, one call site each. The sha is not supplied by a case: it is the commit `_refresh` builds itself with `commit-tree` (batch-ci.py:1417) and pushes, and T7 row 6 asserts the bind carries the pushed sha",
    # backlog #440 (2026-11-01): the PreCompact boundary hook, pinned in the commit that creates it. DERIVED by
    # running `analyse()` on the delivered source; every parameter varied except main.*, EXEMPT with its reason.
    # ⟳ r1 fold: + `ceiling.w`, `log_path.*`, `read_tail.*`, `sentinel_armed.*` — the clamp, the log's fallback, the
    # cut tail and the sentinel's `paused:`/`session:`. Re-derived by running `analyse()`.
    # backlog #455 (2026-11-01): the subagent long-call hook, pinned in the commit that creates it. DERIVED by running
    # `analyse()` on the delivered source; `decide` is varied by every rule case, main.* EXEMPT with its reason.
    # backlog #457 (2026-11-01): the subagent large-read hook, pinned in the commit that creates it. DERIVED by running
    # `analyse()` on the delivered source; `decide` is varied by every rule case, main.* EXEMPT with its reason.
    # ⟳ r1 fold: the re-read rule and its state removed, so `decide.now`, `decide.state_dir` and `main.state_dir`
    # are gone with it. Re-derived by running `analyse()`.
    "check-agent-large-read.py": (
        "decide.doc", "decide.env", "main.argv", "main.env", "main.stdin_bytes",
    ),
    # backlog #685 (2026-11-20): the rm-backup hook, pinned in the commit that creates it. DERIVED by running
    # `analyse()` on the delivered source; `main.argv` EXEMPT with its reason.
    "check-rm-backup.py": (
        "decide.environ", "decide.now", "decide.payload", "decide.root", "main.argv", "main.env", "main.stdin_bytes",
        "plan.environ", "plan.payload", "plan.root", "prune.now", "prune.root",
    ),
    "check-agent-long-call.py": (
        "decide.doc", "decide.env", "main.argv", "main.env", "main.stdin_text",
    ),
    # backlog #811 S1 Task 1: the CI capacity gate's count and table, pinned in the commit that creates it. DERIVED
    # by running `analyse()` on the delivered source; every parameter varied, none exempt.
    # ⟳ Task 2 (reading GitHub): re-derived — 14 -> 30 keys, none lost. `deadline_run`, the five `gh_*` readers and
    # `main` join; all varied by a case except `main.now`/`main.stdin_text`, EXEMPT with their reason.
    "ci-capacity.py": (
        "ci_heavy_jobs.ci_text", "deadline_run.seconds", "decide.limit", "decide.reservations", "decide.runs",
        "decide.start", "dispatch_triggers.text", "gh_in_flight.limit", "gh_in_flight.run", "gh_light.limit",
        "gh_light.run", "gh_prs.limit", "gh_prs.run", "gh_recent.limit", "gh_recent.run", "gh_runs.limit",
        "gh_runs.run", "heavy_in_flight.runs", "in_flight.runs", "is_heavy.r", "load_table.path", "main.argv",
        "main.now", "main.out", "main.run", "main.stdin_text", "pull_request_types.text", "table_drift.ci_text",
        "table_drift.strace_text", "table_drift.table",
    ),
    # The idle-stop guard (owner 2026-11-16 02:51), pinned in the commit that creates it. DERIVED by running
    # `analyse()` on the delivered source; `decide` is varied by every rule case, main.* EXEMPT with its reason.
    # ⟳ round-1 fold: − `asks_owner.text` (the prose question test is GONE: XM2/CM1); + `decide.own`,
    # `moved_worktrees.own`/`.budget_s`/`.clock` (own checkout, walk budget) and `run_gh.root`/`.timeout_s`.
    # ⟳ Phase 6 fold (option D): − `decide.tail`, `last_tool_asked.tail`, `read_tail.cap`, `read_tail.path` — the
    # transcript reader is GONE (re-derived by `analyse()` on the folded source).
    # ⟳ r4 fold (XB1): − `decide.main`, `decide.own`, every `moved_worktrees.*` and `window_text.s` — the
    # builder-worktree recency signal (b) is REMOVED, not narrowed (re-derived by `analyse()` on the folded source).
    "check-idle-stop.py": (
        "decide.cache_text", "decide.doc", "decide.gh", "decide.now", "main.argv",
        "main.gh", "main.home", "main.now", "main.root", "main.stdin_bytes",
        "pending_ci.out", "pending_ci.rc", "run_gh.root", "run_gh.timeout_s",
    ),
    # backlog #657 (2026-11-16): the agent watchdog, pinned in the commit that creates it. DERIVED by running this
    # check on the delivered source; `main`'s clock and sleep are varied by the case that refuses bad arguments
    # before either is used.
    "agent-watchdog.py": (
        "main.argv", "main.clock", "main.sleep",
    ),
    "check-compaction-boundary.py": (
        "ceiling.w", "decide.ctx", "decide.last_at", "decide.now", "decide.sigs", "decide.trigger", "decide.w", "hook.env", "hook.home", "hook.now", "hook.payload_text", "hook.snapshot", "iso_epoch.stamp", "log_path.env", "log_path.payload_text", "main.argv", "main.env", "main.now", "main.snapshot", "main.stdin_fd", "read_tail.cap", "read_tail.path", "scan.lines", "sentinel_armed.fields", "sentinel_armed.session", "signals.now", "signals.plan_armed", "signals.scanned", "summary.log_text", "window.env_value", "window.files", "window.model",),
    # review-round cap (2026-10-31): a Claude half's verdict, pinned in the commit that creates it. DERIVED
    # by running `analyse()` on the delivered source; every parameter varied by a case, none exempt.
    # ⟳ PR #457 r1: + `claude_record.dirty`/`.verdict`, `review_problem.resolve`, `declared_heads.text`,
    # `review_verdict.text` — the observed overlay, the parsed verdict and the declaration rule.
    # ⟳ r2: `declared_heads` -> `declared_head` and `review_problem.resolve` is GONE — the first line
    # carries the full sha and is compared to the head, so no token is resolved.
    "record-review-verdict.py": ("claude_record.chars", "claude_record.dirty", "claude_record.head", "claude_record.prompt", "claude_record.review_id", "claude_record.tree", "claude_record.verdict", "declared_head.text", "main.argv", "main.root", "review_problem.body", "review_problem.head", "review_verdict.text", "writer_problem.review_id",),
    # backlog #410 (2026-10-30): every parameter varied except main.*, EXEMPT with its reason.
    # ⟳ r2: `unpushed_item.times` is gone — the oldest time and the count are measured into a FACT.
    "check-stalled-work.py": (
        "coordinator_rounds.names_by_tree", "fmt_age.seconds", "hook_block.lines", "hook_block.rc",
        "iso_epoch.stamp", "main.argv", "main.now", "main.prs", "main.stdin_text", "parse_refs.text",
        "parse_worktrees.porcelain", "pr_item.commit_ts", "pr_item.draft_limit_s", "pr_item.now",
        "pr_item.pr", "render.counts", "render.items", "render.notes", "review_items.halves",
        "review_items.now", "review_items.rounds", "run.argv", "run.now", "run.prs",
        "run.stdin_text", "scratch_for.project_dir", "scratch_for.session_id", "scratch_for.tmpdir",
        "scratch_for.uid", "unpushed_item.branch", "unpushed_item.limit_s", "unpushed_item.now",
        "unpushed_item.count", "unpushed_item.oldest", "unpushed_item.path", "unpushed_item.where",
        "own_prs.rows", "safe_ref.name",),
    # backlog #393 (2026-10-29): the plan-leak push gate, pinned in the commit that creates it. DERIVED by
    # running `analyse()` on the delivered source; every parameter varied by a case, none exempt.
    # ⟳ PR #443 r1: re-derived after the redesign onto git's pre-push hook.
    "check-plan-leak.py": (
        'candidate_windows.n', 'candidate_windows.removed', 'candidate_windows.runs', 'candidate_windows.win',
        'hooks_status.root', 'judged_text.body', 'judged_text.key', 'judged_text.removed', 'leak_hits.n',
        'leak_hits.public', 'leak_hits.removed', 'leak_hits.runs', 'leak_hits.win', 'main.argv', 'main.err',
        'main.out', 'main.root', 'main.stdin', 'main.tty', 'parse_added_paths.text', 'parse_log.log_text',
        'parse_messages.text', 'parse_updates.stdin_text', 'plan_strings.serving', 'plan_strings.text',
        'public_in.cands', 'public_in.texts', 'report.hits', 'report.n', 'report.n_runs', 'report.n_strings',
        'report.n_windows', 'session_start.root', 'show_lines.hits', 'tag_run.sha', 'tag_run.tag_text',
        'tag_target.tag_text', 'unquote_path.raw', 'windows.n', 'windows.sources', 'words.s',
    ),
    # PR #440 r2: the shared bounded reader, pinned in the commit that creates it.
    "bounded_read.py": (
        "hostile_payloads.d",
        "non_regular_payloads.d",
        "parse_json.data",
        "parse_jsonl.data",
        "read_file.cap",
        "read_file.path",
        "read_stream.cap",
        "read_stream.stream",
        "read_stream.wait",
        "read_text.path",
        "stop_transcript.payload",
    ),
    # backlog #399 (2026-10-30): every parameter varied by a case; none exempt.
    "check-usage-pace.py": (
        # ⟳ PR #446 r1 fold: override_active and spawn_output are gone (the override now expires and is read
        # from the MAIN checkout; the spawn and wake gates share gate_output), so their keys go with them.
        # ⟳ PR #446 r2 fold: addressed_home is gone (the wake gate reads the caller's agent_id, never the
        # recipient), so its key goes with it; sent_by_subagent, parse_json and the read's deadline are new.
        "sent_by_subagent.payload", "parse_json.text", "read_regular.deadline", "count.x", "evaluate.missing", "evaluate.now", "evaluate.text",
        "gate_output.message", "gate_output.override", "gate_output.verdict", "local_time.t",
        "evaluate.path", "locate_override.env", "locate_override.now", "locate_override.root",
        "main.argv", "main.env", "main.payload", "main_checkout.root", "override_path.root", "override_rule.now", "override_rule.reason", "override_rule.text",
        "pct.p", "prompt_output.message", "prompt_output.override", "prompt_output.verdict",
        "read_regular.limit", "read_regular.path", "safe_time.t", "session_of.payload",
        "told_this_session.payload", "told_this_session.root",
    ),
    # backlog #251 (2026-10-26): every parameter varied by a case; none exempt.
    "check-diff-coverage.py": (
        "binary_paths.diff_text",
        "decision_lines.source",
        "diff_path.raw",
        "edited_lines.edits",
        "edited_lines.source",
        "main.argv",
        "main.root",
        "measurable.src",
        "parse_diff.diff_text",
        "run_check.base",
        "run_check.root",
        "run_check.run",
        "self_test_lines.source",
        "uncovered.changed",
        "uncovered.edits",
        "uncovered.sources",
    ),
    # backlog #361 (2026-10-28): pinned in the commit that creates it; re-pinned at the PR #425 r2 REDESIGN the r3 SPLIT (`mentioned` deleted) and the r4 DEFER (`audit`, `explicit_names`, `bound_keys` deleted).
    # backlog #428 (2026-11-08): the push gate's detection, pinned in the commit that creates it. DERIVED by running
    # `analyse()` on the delivered source: `segments.cmd`, varied by 26 direct call sites.
    # ⟳ 2026-11-08, PR #542 round 3 fold (Phase 6 design (b)): `segments` is DELETED with the r2 reader, so its
    # key is removed deliberately; the fold's two public functions replace it. RE-DERIVED by running `analyse()`
    # on the delivered source: `decide.cmd/cur/default/has_remote` and `lex.cmd`, every one varied.
    "push-command.py": ("decide.cmd", "decide.cur", "decide.default", "decide.has_remote", "lex.cmd"),
    "compaction-state.py": (
        "main.argv",
        "main.aux_timeout",
        "main.capture_timeout",
        "main.child",
        "main.now",
        "main.root",
        "main.started",
        "main.stdin_text",
        "open_session_dir.create",
        "open_session_dir.root",
        "open_session_dir.session_id",
        "owner_items.records",
        "owner_items.session_id",
        "owner_section.answers",
        "owner_section.budget",
        "owner_section.err",
        "owner_section.prompts",
        "owner_section.text_turns",
        "owner_section.window",
        "pending_asks.root",
        "read_in.cap",
        "read_in.dfd",
        "read_in.name",
        "read_payload.cap",
        "read_payload.fd",
        "read_payload.stdin_text",
        "read_payload.wait",
        "read_receipt.sdir",
        "read_transcript.path",
        "render_print.now",
        "render_print.receipt",
        "render_print.receipt_err",
        "render_print.session_id",
        "render_print.snap_err",
        "render_print.snap_text",
        "run_capture.cmd",
        "run_capture.timeout",
        "session_dir.root",
        "session_dir.session_id",
        "snapshot.asks",
        "snapshot.nonce",
        "snapshot.now",
        "snapshot.payload",
        "snapshot.payload_err",
        "snapshot.root",
        "snapshot.run",
        "snapshot.transcript",
        "withhold_pasted.text",
        "worktree_section.budget",
        "worktree_section.err",
        "worktree_section.wts",
        "worktrees.root",
        "worktrees.run",
    ),
    # PR #496 r2 X1 (2026-11-04): the sweep-red alert helper, pinned in the commit that creates it. DERIVED by running
    # `analyse()` on the delivered source; every parameter varied by a case, none exempt. ⟳ PR #496 r3: auto-close
    # REMOVED, so `green_actions` and `recorded_shas` are deleted with their parameters, not renamed.
    # ⟳ backlog #495 r1 (2026-11-11): + the FLAKY filing's pure parser, body and directory read, each varied by a case.
    # ⟳ backlog #619 R1 (2026-11-13): the log parser and the shard-file read RETIRED with the grep they read; the
    # record reader and its checker in their place. DERIVED by `analyse()` on the delivered source.
    "sweep-red-alert.py": ("check_records.records", "flaky_body.event", "flaky_body.names", "flaky_body.run_url",
                           "flaky_body.sha", "read_records.record_dir", "red_body.event", "red_body.run_url",
                           "red_body.sha", "red_body.sweep", "step_run_block.workflow_text"),
    # 2026-12-04, side job transcript-page: the explainer server's /transcripts page, pinned in the commit that creates
    # it. DERIVED by running `analyse()` on the delivered source: 7 keys, each varied by a case.
    "transcript_browser.py": ("build.days", "build.out", "build.projects", "default_out.repo", "parse_days.raw",
                              "projects_dir.repo", "refresh_response.payload"),
    # backlog #588 (2026-11-14): the sweep cost-table builder, pinned in the PR that creates it. DERIVED by running
    # `analyse()` on the delivered source: 7 keys, each varied by a case that names what the second value decides.
    "sweep-costs.py": ("attribute.mine", "attribute.parsed", "attribute.render", "build_table.records",
                       "build_table.sources", "main.argv", "parse_log.text"),
    # backlog #362 (2026-10-26; re-pinned at the r2 REDESIGN and again at the r3 SPLIT, which removed the branch reads).
    "session-state.py": (
        "check_summary.rollup",
        "clean.value",
        "clean.width",
        "failing_names.rollup",
        "collect.now",
        "collect.root",
        "collect.run",
        "ledger_add.id_",
        "ledger_add.now",
        "ledger_add.on_done",
        "ledger_add.path",
        "ledger_add.what",
        "ledger_done.id_",
        "ledger_done.path",
        "main.argv",
        "main.root",
        "main.run",
        "read_ledger.path",
        "render.ledger",
        "render.ledger_problems",
        "render.now",
        "render.pr_error",
        "render.prs",
        "render.truncated",
    ),
    # backlog #373 (2026-10-27): the fixture-git guard varies every parameter but `main.argv` (EXEMPT, reason
    # below); the helper's one parameter is its extras, varied by the HOME and author-identity callers.
    "check-fixture-git-isolation.py": (
        "check_source.rel", "check_source.src", "main.argv", "main.exempt", "main.root",),
    "fixture_git.py": ("env.extra",),
    # backlog #364 (2026-10-27): the launcher's world runner. The world plumbing is EXEMPT with its
    # reason (one built world per suite run); everything a case decides is varied.
    "check-run-hook.py": (
        "apply_mutant.m", "apply_mutant.text", "build.launcher", "build.x", "cases.w", "discard.w",
        "kill_report.markers", "kill_report.mutants", "kill_report.real", "kill_report.w", "main.argv",
        "main.launcher", "no_git_base.candidates", "red_names.results", "run_worlds.markers", "run_worlds.only",
        "run_worlds.w", "verdict.got", "verdict.want",),
    # backlog #223 (2026-10-26): every parameter varied except `main.argv`, EXEMPT with its reason.
    "check-hook-commands.py": (
        "check.path", "check.root", "check.unregistered",
        "field_problems.settings",
        "main.argv", "main.root", "main.unregistered", "problems.commands", "problems.on_disk",
        "problems.unregistered",),
    # The work-lines backfill (2026-10-22). Every parameter is varied by a case; none is exempt.
    # ⟳ r1 fold: `read_transcripts.root` left — every checkout is read now, keyed in `replay`.
    "backfill-work-lines.py": (
        "apply_marker.marker", "apply_marker.text", "classify.args", "decide.births",
        "decide.plans", "decide.seen", "find_calls.cmd", "find_calls.cwd", "ground_truth.root",
        "ground_truth.tdir", "read_transcripts.tdir",
        "render_table.rows", "replay.events", "replay.root", "replay.stats", "run.births",
        "run.plan_dir",
        "run.root", "run.tdir", "run.write",
    ),
    # ⟳ dashboard-retire S2 Task 10: `needs_from_dashboard.text` left with its function (the old store is no
    # longer read); `needs_from_asks.directory` (dashboard-retire S1) is examined in its place.
    # The logged goal tree (backlog #363; `row_fates`, backlog #484). Every parameter is varied by a
    # case; none is exempt.
    "goal-tree.py": (
        "append_if_changed.path", "append_if_changed.snap", "changes.cur", "changes.prev",
        "collect.root", "collect.run", "consolidate.items", "counts_conflict.item", "derive.goals",
        "derive.now", "derive.src", "derive_thread.src", "derive_thread.t", "identity.text",
        "main.argv", "main.now", "main.root", "main.run", "multiplicity.text",
        "needs_from_asks.directory", "needs_from_backlog.text", "needs_from_ledger.entries",
        "needs_html.snap", "needs_lines.snap", "needs_owner.row", "needs_state.snap",
        "parse_threads.text", "read_log.path", "render_page.built", "render_page.live",
        "render_page.log", "render_text.snap", "row_fates.text",
        # ⟳ backlog #470: `segments.*` leave — `segments` moved into `page_markup.key_segments` (the
        # name in goal-tree is now an alias, not a definition), and is examined by page_markup's suite.
        "tree_lines.snap",
        "write_page.built", "write_page.live", "write_page.log", "write_page.out",
    ),
    # Every generated page rebuilt on merge (owner decision D3). Every parameter varied; none exempt.
    "regen-pages.py": (
        "main.argv", "main.pages", "main.run", "main.stdin", "may_merge.cmd", "pages_for.pages",
        "pages_for.payload", "regen.names", "regen.pages", "regen.run", "regen.timeout",
        "registered_events.settings", "report.results", "report.wall",
    ),
    # The plan-file reader (the work-lines PAGE retired, backlog #389: `render.*` and `main.plan_dir`
    # leave with the renderer and the page-writing main). `main.argv` is EXEMPT, with its reason.
    "gen-work-lines.py": (
        "build_forest.plans",
        "line_state.node",
        "main.argv",
        "parse_plan.name",
        "parse_plan.text",
        "parse_plan.touched",
    ),
    # The status guard's verdict. ⟳ 2026-12-09: `parse_status.text` left with the grammar, for page_markup.py's
    # entry below, where its cases now call it. `main.argv` is exempted above (its second value
    # re-enters the suite); everything else is varied by a case.
    "check-goal-status.py": (
        "main.argv",
        "main.armed_override",
        "main.repo",
        "verdict.armed",
        "verdict.docs",
    ),
    # ⟳ 2026-10-20, the transcript reference guard (backlog #328's sibling, owner-requested).
    # Ten parameters, every one varied by a case rather than exempted — the guard's first run
    # reported four unvaried (`transcript_for.td`, `.second`, `main.argv`, `main.log`) and each
    # was fixed by supplying a SECOND REAL INPUT, not by writing an exemption: a second temp
    # directory, a different closing message, the no-action argv branch, and a second log path
    # that must stay UNWRITTEN on a quiet turn.
    "check-transcript-references.py": (
        "assistant.text", "bare_references.text", "judge.payload", "main.argv", "main.log",
        "main.stdin", "transcript_for.first", "transcript_for.second", "transcript_for.td",
        "user.text",
    ),
    # ⟳ 2026-10-14, the round-6 one-canonical-source redesign. ⟳⟳ r6 CLAUDE M5: **FOUR**
    # parameters, all varied by cases — the word "Three" stood here while the enumeration below it
    # listed four and this guard reported "4 parameter(s) examined", the third instance on this
    # branch of a number sitting beside the data that contradicts it. They are: `audit.root` and
    # `main.root` over synthetic trees and the real repo, `audit.canons` over the live table and a
    # synthetic one-canon spec, and `main.argv` (see below).
    # ⛔ AND THE DIRECTION THIS PIN IS UNGUARDED IN, STATED HERE BECAUSE NOTHING ELSE WILL SAY IT
    # (r6 CLAUDE M5): under-pinning is SILENT. Measured on a copy over a green control and a green
    # re-control — removing `main.argv` from this tuple, which is the exact defect this entry was
    # corrected for, gives **rc=0, undetected**; adding a bogus `main.bogus` gives rc=1, caught.
    # The comparison is `pinned - keys` only, so a parameter added to `audit` or `main` with no pin
    # update produces NO signal. Re-derivation is what established this value and is all there is.
    # ⚠ `main.argv` IS here, and the route to it is the point: this check caught both driving
    # cases passing `[]`, so `argv` was indistinguishable from a constant. Removing the
    # parameter satisfied THIS guard and then broke `check-main-drivable.py`, whose
    # `_passes_extra_world` reads `positional[1:] | kwonly` and so needs the world to sit
    # BEYOND argv (ADR-0014 D1). So argv stays and carries real behaviour — an unknown flag
    # exits 2 — which is what makes it varied rather than exempted.
    "check-canonical-source.py": (
        "audit.canons",
        "audit.root",
        "main.argv",
        "main.root",
    ),
    # ⟳ 2026-10-16: the claim-propagation guard arrives. Key set DERIVED by running this
    # file's own `analyse()` against it, as the refusal message instructs — not guessed.
    "check-claim-propagation.py": (
        "audit.root",
    ),
    "check-main-drivable.py": (
        # ⟳ 2026-10-03, THE SCOPED ARCHITECTURE REVIEW. `reads_the_live_world` and
        # `case_locals` are GONE, deliberately: the review measured that the rule
        # dispatched on an expression's TOP NODE and defaulted to True — 21 of 21
        # element-level credits on disk exited that default without a child being
        # examined — so the whole expression rule was replaced by `world_class`, three
        # leaf classes recursing over the grammar. Those keys retire WITH their
        # functions and `world_class`'s own parameters take their place.
        # ⚠ DERIVED BY RUNNING `analyse()`, not edited by hand: a first attempt added
        # `_bound_values` and `guard_world_globals`, which this guard does not examine
        # because the suite does not drive them at two call sites — and it said so.
        "argv_forwarders.tree",
        "assess.debt",
        "assess.texts",
        "assess.whole",
        "classify.path",
        "classify.text",
        "computed_argv.expr",
        "computed_argv.fn",
        "computed_argv.tree",
        "computed_argv.world",
        "dispatches_a_suite.tree",
        "global_writes.aliased",
        "global_writes.fn",
        "globals_aliases.aliased",
        "globals_aliases.fn",
        "live_substitutions.aliased",
        "live_substitutions.fn",
        "live_substitutions.lineno",
        "live_substitutions.writes",
        "main.argv",
        "main.root",
        "module_globals.tree",
        "note_globals_imports.tree",
        "suite_main_calls.tree",
        "suite_reachable.tree",
        "world_class.depth",
        "world_class.expr",
        "world_class.fn",
        "world_class.tree",
        "world_class.world",
        "world_names.start",
        "world_names.tree",
    ),
    # ⟳ 2026-09-30, backlog #201/#202: the guard that reconciles the matcher's exit codes with its
    # hook's `case` arms. Pinned in the same commit that creates it — this guard REFUSED the file
    # until it was. DERIVED by running this module's own `analyse()` on the delivered source, not
    # transcribed: six keys over four pure functions, `findings = []` on the first run.
    # ⟳ 2026-10-01 — THREE KEYS RETIRED WITH THEIR SUBJECT, and this guard was right to demand
    # the deletion be deliberate. `dangling_detail` is GONE, and `verdict` no longer takes
    # `dangling`. R3 was four successive PROXIES for a semantic property — "does this sentence
    # promise a detail it does not have?" — and each proxy had a boundary a later round found:
    # adjacency (r3 M4), label spellings (r5 H1), the position of $OUT (r6 B1), render-invariance
    # (the r6 repair, defeated the same day). Measured over one eleven-arm corpus: the label
    # vocabulary caught 5 of 11, the render comparison that replaced it caught 3 — FEWER — and the
    # equality that replaced both catches 11. So the rule is now `undeclared_render`: what the hook
    # renders with no detail must EQUAL a hand-authored sentence in DECLARED_RENDER. No judgement
    # is computed; it moved to a human in a diff, which is the only authority a semantic question
    # has. The three keys below are its replacements.
    # ⟳ 2026-10-15, the reference-namespace guard. Four parameters, all varied by cases:
    # `violations.diff_text` over diffs the cases build, `violations.scope` over the live
    # tuple and a one-element one, and `main.argv`/`main.root` over TWO worlds — a spine-doc
    # world and a hook world, each driven in both directions.
    # ⚠ `main.root` took one value until THIS guard refused the file ("3x `bad`"), which is
    # the second world existing at all. The key set is DERIVED by calling `analyse()`, not
    # typed from reading the source.
    # ⟳ 2026-10-30, PR #442 r2: `violations.diff_text` RETIRES with the multi-file diff it parsed —
    # the exemption now reads the base file per path, so `violations` takes one path's added lines
    # and a budget, and the fetch is `scan`. Derived by calling `analyse()`; `scan.root`/`scan.base`
    # are passed by unpacking a world, which the analyser does not examine.
    "check-reference-namespace.py": (
        'added_lines.one_path_diff', 'exemption_budget.base', 'exemption_budget.head',
        'main.argv', 'main.root', 'scan.head', 'scan.scope',
        'violations.added', 'violations.budget', 'violations.path', 'violations.scope',
    ),
    "check-rc-contract.py": (
        'dead_arms.defined', 'dead_arms.hook_src', 'dead_arms.probe_max',
        'defined_codes.matcher_src', 'handled_codes.codes', 'handled_codes.hook_src',
        'observe.hook_src', 'observe.out', 'observe.rc', 'verdict.dead',
        'verdict.defined', 'verdict.handled'),

    # ⟳ 2026-10-01, backlog #196 + round 7 B2 — THE HOOK'S OWN GUARD, pinned in the commit that
    # creates it. R3 moved here from `check-rc-contract.py`, which is why THREE keys retired there
    # in the same change: `dangling_detail.codes`, `dangling_detail.hook_src` and
    # `verdict.dangling` — the keys a reader will actually see leaving, measured against HEAD.
    # ⚠ ROUND 7 L2 — THE FIRST VERSION OF THIS COMMENT NAMED `undeclared_render.*` AND
    # `verdict.undeclared`, which only ever existed in an intermediate uncommitted state during
    # the fold. It described a retirement no reviewer could find in the diff. A comment about a
    # change must be true of the change as it will be READ, not of a state it passed through.
    # Why it moved: R3's subject is the HOOK'S RENDERED TEXT, so it was never a cross-file rule —
    # every Blocking in rounds 3 to 7 landed on it while R1/R2 produced none. And the cross-file
    # guard observed the hook by STAGING A MINIMAL TREE, a proxy for the repo; this one runs the
    # REAL hook IN THE REAL REPO through one ARGV seam, so round 7 B2 (an arm branching
    # on `.claude/settings.json` rendering a dangling `Detail:` while the guard said clean) cannot
    # exist. DERIVED by running this module's own `analyse()` on the delivered source.
    # ⟳ 2026-11-28, backlog #755: the sweep-growth ratchet, pinned in the commit that creates it. Its four
    # `run_check` parameters were flagged never-varied; a direct-call case was added rather than an exemption.
    "check-sweep-growth.py": (
        'main.argv', 'main.root', 'row_problem.row', 'run_check.base', 'run_check.root', 'run_check.subject',
        'run_check.today', 'within.allow_s', 'within.growth_ms'),
    "check-surface-recall.py": (
        'coverage.declared', 'coverage.defined', 'render.hook',
        'render.out', 'render.rc', 'undeclared_render.declared',
        'undeclared_render.hook'),

    # ⟳ 2026-09-30, backlog #194: the memory-link guard, pinned in the commit that creates
    # it. Its `tracked` parameter was flagged here as never-varied and two cases were added
    # rather than an exemption taken — the comparison that reads it is now guarded.
    # ⟳ 2026-10-19: the memory-index injection budget, pinned in the commit that creates it
    # — this guard REFUSED the file until it was. DERIVED by running `analyse()` on the frozen
    # source, not transcribed: 8 keys, `findings = []`. ⚠ It reported FOUR keys on the first
    # draft; `main.index`, `main.limit` and `budget_verdict.label` exist because
    # `check-main-drivable.py` (ADR-0014 D1) demanded main() take its world as parameters, and
    # driving it that way immediately printed a CANNOT RUN naming `docs/memory/MEMORY.md`
    # about a temp fixture it had never opened. The pin and that defect have the same cause.
    "check-memory-index-budget.py": ('budget_facts.label', 'budget_facts.limit', 'budget_facts.n_chars', 'budget_verdict.label', 'budget_verdict.limit', 'budget_verdict.n_chars', 'index_chars.path', 'main.argv', 'main.index', 'main.limit', 'render.f', 'unknown_args.argv', 'warn_threshold.limit'),
    # backlog #470 (2026-11-03): the key-link guard, pinned in the commit that creates it. DERIVED by running
    # `analyse()` on the delivered source; every parameter varied by a case, none exempt.
    # ⟳ review round 1: + rules 1b, 4, 5 and the page-set / node parameters of `check_pages`, re-derived.
    "check-page-links.py": ("built_hrefs.name", "built_hrefs.text", "check_pages.d", "check_pages.names",
                            "check_pages.node", "check_sources.root", "dangling.pages", "duplicate_ids.page",
                            "fragment_targets.own", "fragment_targets.page", "ids.page", "inline_scripts.page",
                            "main.argv", "main.root", "nested_anchors.page", "script_errors.node",
                            "script_errors.pages", "unlinked_keys.page"),
    # ⟳ 2026-11-19 (memory hygiene option B, part 1): the memory-shape guard, pinned in the commit
    # that creates it. DERIVED by running `analyse()` on the delivered source: 7 keys, no findings —
    # after `main.argv`, `main.memdir`, `link_targets.text` and `unknown_args.argv` were each varied
    # by a second call site rather than exempted.
    # ⟳ 2026-11-20, PR #605 review r1 fold: + `scalar_problem.value` (the YAML-scalar check), re-derived
    # with `analyse()`: 8 keys, no findings.
    # ⟳ 2026-11-20, PR #605 Phase 6 fold (the link reader brackets instead of parsing): `link_targets`
    # is gone; + `link_reading.text`, `uncertain_regions.text`, `index_violations.index_text` and
    # `index_violations.texts` (the CANNOT-READ message cases call it directly). Re-derived with
    # `analyse()`: 11 keys, no findings.
    "check-memory-shape.py": ('index_violations.index_text', 'index_violations.texts',
                              'link_reading.text', 'main.argv', 'main.memdir', 'parse_frontmatter.text',
                              'scalar_problem.value', 'shape_violations.index_text',
                              'shape_violations.texts', 'uncertain_regions.text', 'unknown_args.argv'),
    "check-memory-link.py": ('link_verdict.is_symlink', 'link_verdict.link_exists', 'link_verdict.n_entries', 'link_verdict.target', 'link_verdict.tracked', 'slug_for.repo'),
    # ⟳ 2026-09-29, backlog #191: the LLM recall matcher, pinned in the commit that creates it
    # — this guard REFUSED the file until it was, the fifth time it has caught a new script
    # arriving unmeasured. DERIVED by running `analyse()` on the delivered source AFTER the module
    # was frozen, not transcribed: 33 keys, `findings = []`. Nine were findings on the first run
    # (all six parameters of `cache_document`, plus `load_triggers.d` and `memory_files.d`) and
    # every one was fixed by VARYING the value, never by an EXEMPT row — a second cache document
    # differing in all six arguments, a second corpus directory and an empty one.
    'recall-llm.py': (
        'build_prompt.steps',
        'build_prompt.triggers',
        'cache_document.corpus_size',
        'cache_document.picks',
        'cache_document.plan',
        'cache_document.plan_text',
        'cache_document.triggers',
        'cache_document.when',
        'cache_path.slug',
        'cache_verdict.cache',
        'cache_verdict.plan_text',
        'corpus_verdict.n_files',
        'corpus_verdict.n_triggers',
        'fire_output.entry',
        'fire_output.trigger',
        'first_unticked.plan_text',
        'frontmatter_description.text',
        'load_triggers.d',
        'lookup.cache',
        'lookup.step',
        'memory_files.d',
        'parse_cache.text',
        'parse_response.step_numbers',
        'parse_response.text',
        'parse_response.valid_names',
        'parse_trigger.description',
        'paused.sentinel_text',
        'plan_fingerprint.plan_text',
        'plan_steps.plan_text',
        'plan_verdict.steps',
        'render.entry',
        'render.trigger',
        'sentinel_plan.sentinel_text',
    ),
    # ⟳ 2026-09-23, backlog #166 + #170: the ONE owner of the observer-log record, pinned in the
    # commit that adds it — this guard refused the file until it was, which is now the fourth time
    # it has caught a new script arriving unmeasured. DERIVED by running `analyse()` on the final
    # source, not transcribed: ⚠ an earlier slice derived this honestly and then invalidated it
    # with a later edit IN THE SAME COMMIT, so it is re-derived after the module is frozen.
    # It reports NO findings — all EIGHT parameters are genuinely varied by the suite.
    # ⛔ **r3 M3 — THE COMMENT ABOVE DESCRIBED ITS OWN DEFECT AND THEN COMMITTED IT.** It said "all
    # six" and "re-derived after the module is frozen"; round 3 added a FIFTH function,
    # `append_or_raise`, and did not re-derive, so `append_or_raise.line` and `append_or_raise.path`
    # were missing — the two parameters of the fold's own headline fix.
    # ⚠ **NOTHING CATCHES THIS, BY DESIGN, AND THAT IS THE DURABLE PART OF THE FINDING:** the check
    # iterates `sorted(pinned - keys)`, so a parameter LEAVING is a finding and a parameter ARRIVING
    # is not. The live guard was `rc=0` with a pin that under-described its file by two keys. No
    # coverage was missing (`findings = []`, the suite varies `path` and `line` for both functions),
    # so this was a derivation defect — but a pin that cannot notice a new parameter is a pin whose
    # silence means nothing, which is the same one-directional asymmetry r2 M1 was about.
    # RE-DERIVED by running this guard's own `analyse(src, "observer_log.py")` on the delivered
    # module: 8 keys, `findings = []`, `pinned - keys` empty in both directions.
    'observer_log.py': (
        'append.line',
        'append.path',
        'append_or_raise.line',
        'append_or_raise.path',
        'col.v',
        'record.fields',
        'record.session',
        'record.when',
    ),
    # ⟳ 2026-09-20: the closing-table guard, pinned in the commit that adds it — this guard
    # refused it until it was, which is the third time in two days it has caught a new file
    # arriving unmeasured. DERIVED by running `analyse()`, not transcribed. It reports NO
    # findings: all six parameters are genuinely varied by the suite.
    # ⟳ 2026-10-15, backlog #49. `read` is varied by two cases that differ ONLY in the injected
    # reader at one identical citation — this guard refused the suite until they existed.
    # ⟳ 2026-10-15 — 3 KEYS BECAME 23 when that guard's `violations` stopped taking diff text.
    # ⟳⟳ 2026-10-16, backlog #291 — 23 BECOME 25, and FOUR ARE RETIRED WITH THEIR SUBJECTS:
    # `added_lines.diff_text` and `violations.doc_lines` (the guard no longer parses a diff or
    # indexes a document's lines), and `findings_for.fetch_file_diff` / `main.fetch_file_diff` (the
    # per-file diff is gone; both images come from `git cat-file`). Six arrive with the new core:
    # `added_citations.pre`/`.post`, `blob.ref_path`/`.root`, `findings_for.fetch_blob`,
    # `main.fetch_blob`. ⚠ This guard REFUSED the stale `main.fetch_file_diff` exemption as DEAD in
    # the same run, which is its own rule about exemptions working on its own population.
    'check-doc-citations.py': (
        'added_citations.post', 'added_citations.pre', 'blob.ref_path', 'blob.root',
        'changed_files.base', 'changed_files.root', 'findings_for.base',
        'findings_for.fetch_blob', 'findings_for.path', 'findings_for.read', 'findings_for.root',
        'findings_for.source', 'findings_for.tracked', 'in_scope.path', 'main.argv',
        'main.fetch_blob', 'main.fetch_changed', 'main.fetch_tracked', 'main.make_reader',
        'main.root', 'tracked_files.root', 'violations.added', 'violations.path',
        'violations.read', 'violations.tracked',),
    'check-closing-table.py': (
        'closing_acts_of.records',
        'coalesce_injected.make',
        'coalesce_injected.windows_in',
        'command_segments.command',
        'decide.acts',
        'decide.final_text',
        'final_text_of.texts',
        'has_closing_table.text',
        'mask_heredocs.command',
        'mask_quotes.command',
        'run_decide.payload',
    ),
    # ⟳ 2026-09-20: the merge-readiness checker, pinned in the commit that adds it —
    # this guard refused it until it was, one day after doing the same to the feature
    # hub's two scripts. DERIVED by running `analyse()`, not transcribed: the lesson
    # recorded just above is that a written key set goes stale between measuring and
    # pinning. `analyse()` reports NO findings here — every parameter is genuinely
    # varied by the suite.
    'check-merge-ready.py': (
        'ci_conclusion.checks',
        'pr_only_steps.workflow',
        'verdict.results',
    ),
    # ⟳ 2026-09-19: the feature hub's two scripts, pinned in the commit that wires them into CI —
    # this guard REFUSED both files until they were, which is the population half of the rule
    # doing its job on files added the same day. `analyse()` reports NO findings for either: every
    # parameter below is genuinely varied by the suite, not merely present in a signature.
    # ⚠ `sev_glyphs.severity` is the reason this set was DERIVED rather than copied from the
    # handover that measured it. That handover recorded six keys for `gen-features-page.py`,
    # correctly, and then a review fix added a seventh function an hour later — so the written set
    # was already stale when it was handed over, and pinning it would have red-ed this guard with
    # a key set that disagreed with the file by exactly the parameter the fix existed to cover.
    'check-features.py': (
        'backlog_areas.text',
        # ⟳ goal node tree Task 7: `check_cross.anchors_declared` left with the registry it read.
        'check_cross.areas_in_use',
        'check_cross.nodes',
        'check_nodes.nodes',
        'parse_features.text',
    ),
    'gen-features-page.py': (
        'render.built_at',
        'render.fragments',
        'render.generated_at',
        'render.nodes',
        'render.notes',
        'render.problems',
        'sev_glyphs.severity',
    ),
    # ⟳ 2026-09-17: the python-pin guard, pinned in the commit that creates it — this guard
    # REFUSED the file until it was. ⭐ And it earned its keep immediately: `analyse()` reported TWO
    # unvaried parameters on the first draft (`job_blocks.text` passed one value twice,
    # `verdict.exempt` omitted at all 13 call sites). Both were VARIED rather than exempted, which
    # is backlog #137's round-4 lesson applied one day later, to its own author.
    'check-python-pin.py': (
        'declared_pins.text', 'job_blocks.text', 'job_names.text',
        'running_version.version_info', 'unpinned_jobs.exempt', 'unpinned_jobs.workflows',
        'verdict.exempt', 'verdict.in_ci', 'verdict.running', 'verdict.workflows',),
    # ⟳ 2026-09-14: the review decision procedure's rules. Pinned in the commit that
    # creates them — this guard REFUSED the file until it was, which is the population
    # half of the rule doing its job. `analyse()` reports NO findings: every parameter
    # below is genuinely varied by the suite, not merely present in a signature.
    # NEW 2026-10-20 — the route-escalation promise. Pinned on arrival with ZERO findings:
    # every parameter is varied by at least two call sites, including `main()`'s world,
    # which is built inline per case because a helper's return is opaque to
    # `check-main-drivable.py` and one wrapper is one call site to THIS guard.
    # ⟳ 2026-10-20 r1 FOLD: `subjects_starved.added` and `.since` are GONE — the
    # starvation rule was REDESIGNED, not patched. It asked which path ARRIVED; it now
    # asks what the tree HELD before arming, so the parameters are `armed` and `before`.
    # `derive_routes_tried`, `derive_outcome`, `group_by_unit`, `unit_key`,
    # `parse_armed_at`, `tree_at` and `shallow_refusal` joined with it.
    # ⟳ 2026-10-20 r2 FOLD: `derive_outcome.tally` -> `seen` and `subjects_starved.before`
    # -> `before_rounds`, both RENAMED BY THE REDESIGN rather than dropped.
    # `derive_outcome` stopped taking scope_tally's COUNTS and now takes a round SET
    # (r2 YL7 — a count cannot answer a question about position); `subjects_starved`
    # stopped taking a set of PATHS and now takes (subject, round) pairs (r2 YH2 — a path
    # is not a stable identity). `component_rounds`, `rounds_in_paths`, `round_shapes`
    # and `empty_listing_refusal` joined with them.
    # ⟳ 2026-10-23: `t3_routes_collapsed.rows` is GONE WITH ITS FUNCTION — trigger 3 changed
    # its question (route collapse -> a lost bet whose next route was never logged). Retired
    # with its subject; `lost_bets`, `t3_lost_bet_not_escalated` and `t10_escalated_in_hindsight`
    # join, each varied by two distinct inputs per branch. ⟳ r1 fold: t10 is renamed
    # `t10_missed_escalation_acknowledged`, and `invalid_rows` (extracted from `main`) joins.
    # ⟳ r3 fold: the in-log acknowledgment is REMOVED (thrashing), and every key that belonged
    # to it goes WITH its subject — `acknowledgment_rejection`, `half_verdict`, `review_rounds`,
    # `main.rounds` and the `rounds` parameter of the trigger-3 readers. t10 is renamed
    # `t10_pre_trigger_lost_bet`; the readers take `pinned`, and `pinned_lost_bets` joins.
    # ⟳ r5 fold: trigger 2's WARN half, `t11_ladder_exhausted_closed`, joins; so do
    # `ladder_restarts` and `t12_ladder_restarted`, the owner's restart containment.
    'check-decision-scheme.py': (
        'component_rounds.rounds',
        'derive_outcome.after_round',
        'derive_outcome.seen',
        'derive_outcome.subject',
        'derive_outcome.unit',
        'derive_routes_tried.prior',
        'empty_listing_refusal.paths',
        'empty_listing_refusal.sha',
        'group_by_unit.rows',
        'invalid_rows.rows',
        'ladder_restarts.rows',
        'lost_bets.rows',
        'main.argv',
        'main.baseline_path',
        'main.corpus',
        'main.log_path',
        'main.starved',
        'parse_armed_at.raw',
        'pinned_lost_bets.baseline',
        'read_log.path',
        'rounds_in_paths.paths',
        'rounds_in_paths.shapes',
        'route_next.tried',
        'route_sequence_error.tried',
        'shallow_refusal.flag',
        'subjects_starved.armed',
        'subjects_starved.before_rounds',
        'subjects_starved.docs',
        't1_not_fed.rows',
        't1_not_fed.subjects_since_arming',
        't2_non_termination.rows',
        't10_pre_trigger_lost_bet.pinned',
        't10_pre_trigger_lost_bet.rows',
        't11_ladder_exhausted_closed.rows',
        't12_ladder_restarted.rows',
        't3_lost_bet_not_escalated.pinned',
        't3_lost_bet_not_escalated.rows',
        't4_no_improvement.baseline_median',
        't4_no_improvement.rows',
        't5_ranker_miss.rows',
        't6_denominator_moved.now',
        't6_denominator_moved.pinned',
        't6_denominator_moved.tol',
        't7_sample_reached.floor',
        't7_sample_reached.rows',
        'tree_at.epoch',
        'unit_key.row',
        'validate_row.prior',
        'validate_row.row',
    ),
    # ⟳ 2026-10-20 r1 FOLD: `rounds_for.base`, `.subject` and `.writers` are GONE, not
    # unexamined — the halves-relocation they belonged to was removed by route SPLIT
    # (backlog #320), so `rounds_for` is back to one parameter. Retired with their
    # subject, which is the one permitted kind of fall. `scope_lead`/`scope_tally`/
    # `scope_lead_lines` joined for the margin and abstention.
    # dashboard-retire S3 Task 15: K8's scanner. Its cases drive `scan` through many worlds.
    'check-retired-references.py': (
        'scan.root',),
    'check-review-decision.py': (
        'converged.rounds',
        'converged.scope',
        'decide.rounds',
        'decide.scope',
        'decide.tree_reviewed',
        'exit_code_for.decision',
        'parse_header.text',
        'review_scope.rounds',
        'scope_for.is_prose',
        'scope_for.paths',
        'scope_lead.rounds',
        'scope_lead_lines.lead',
        'scope_tally.rounds',
        'sequence_error.rounds',
        'thrashing_component.rounds',
    ),
    # ⟳ 2026-09-13: the CI storage fixture's falsifier. Pinned in the commit that creates it —
    # this guard REFUSED the file until it was, which is §21's population half doing its job.
    'check-storage-independence.py': (
        'gate_files.root',
        'namespace_scopes.sql',
        'problems.files',
        'problems.root',
        'storage_refs.src',
    ),
    'begin-plan.py': (
        'cmd_begin.slug_raw', 'cmd_begin.step_args', 'cmd_pause.why',
        'first_unticked.steps', 'normalise_slug.raw', 'parse_steps.plan_text',
        'pp_count_drift.actual', 'pp_count_drift.doc', 'render_banner.index',
        'render_banner.steps', 'render_plan.slug', 'render_plan.steps',
        'render_plan.today', 'render_sentinel.now', 'render_sentinel.plan_rel',
        'split_step.arg', 'tick.index', 'tick.plan_text',),
    'brief-compose.py': (
        'assert_theme_complete.also_read', 'assert_theme_complete.fragment_css',
        'assert_theme_complete.live_control', 'chrome_for.content',
        'chrome_for.generated_at', 'compose.content', 'compose.css',
        'compose.generated_at', 'compose.markup', 'compose.script', 'compose.title',
        'css_of.document', 'declared_vars.css', 'extract_tray.fragment_css',
        'extract_tray.html', 'find_source.exclude', 'find_source.explicit',
        'find_source.root', 'has_tray.html', 'light_palette_tokens.fragment_css',
        'main.argv', 'referenced_vars.css', 'shim_dark_tokens.shim',
        'vars_read_anywhere.css',),
    'build-m4-schema.py': (
        'apply_edits.s03', 'apply_edits.s04', 'assert_end_state.sql',
        'strip_comments.sql',),
    'check-anchors.py': (
        'audit.cutoff', 'audit.docs', 'audit.floor', 'audit.roots_text', 'audit.subdirs',),
    'check-anon-exposure.py': (
        'derive_no_session_access.relations', 'derive_no_session_access.spec_text',
        'evaluate.allow', 'evaluate.baseline', 'evaluate.funcs', 'evaluate.money',
        'evaluate_m4.expect_roles', 'evaluate_m4.m4rel', 'evaluate_m4.no_access',
        'evaluate_m4_functions.expect_roles', 'evaluate_m4_functions.m4fn',
        'evaluate_m4_reads.expect_roles', 'evaluate_m4_reads.m4rel',
        'evaluate_m4_reads.no_access', 'm4_functions.manifest_text',
        'm4_relations.manifest_text', 'parse_rows.stdout', 'pg_bool.s',
        'session_readable.spec_text',),
    'check-arch-findings.py': (
        'line_counts.line', 'line_counts.rx', 'line_counts.skip_comments',),
    'check-backlog-closure.py': (
        'closing_ids.subjects', 'findings.closes', 'findings.markers',
        'row_markers.text',),
    'check-banner-armed.py': (
        'assistant_texts_since_last_user.lines', 'decide.armed', 'decide.edited',
        'decide.steps', 'decide.texts', 'edited_paths_of.records',
        'highest_banner.texts', 'is_judgable.window', 'judged_window.wins',
        'log_line.detail', 'log_line.reason', 'log_line.session', 'log_line.when',
        'records_since_last_user.lines', 'run_decide.payload', 'texts_of.records',
        'windows.records',),
    'check-catalog-coverage.py': (
        'classify.column', 'classify.digested', 'digested_columns.sql',),
    # ⟳ 2026-09-22 — 7 -> 15. The warn log's producers (`log_line`, `warn_reason`, `_col`)
    # and the payload readers (`run_decide.payload`, `payload_from.stream`). ⚠ DERIVED by
    # running `analyse()` over the file, NOT transcribed: r1 Medium 4 measured that the pin
    # is compared in ONE direction (`pinned - keys`), so an ARRIVAL is silent at key level —
    # coverage leaving the new code would go unnoticed exactly as it is caught for the old.
    # ⟳ 2026-09-22 — 7 -> 17, RE-DERIVED AFTER THE CODE WAS FINAL (r2 Medium 1).
    # ⛔ THE FIRST ATTEMPT WAS DERIVED AND STILL WRONG, which is the part worth keeping: it ran
    # `analyse()` honestly, pinned 15, and THEN the same commit added `main(argv, stream)` — so
    # the derived value went stale inside the commit whose message said it was derived rather
    # than transcribed. Deriving is not a property of the method, it is a property of WHEN you
    # run it. r2 proved the gap by construction: renaming `main` to `_main` left this guard
    # GREEN while renaming `payload_from` turned it RED.
    # ⚠ The pin is compared in ONE direction (`pinned - keys`), so an ARRIVAL is silent at key
    # level — nothing would ever have told me.
    'check-ci-watched.py': (
        'decide.head_sha',
        'decide.rows',
        'decide.watching_sha',
        'log_line.detail',
        'log_line.reason',
        'log_line.session',
        'log_line.when',
        'main.argv',
        'main.stream',
        'parse_sentinel.text',
        'payload_from.stream',
        'payload_from.wait',
        'render_sentinel.sha',
        'render_sentinel.when',
        'run_decide.payload',
        'unresolved_checks.rows',
        'warn_reason.head_sha',
        'warn_reason.watching_sha',
    ),
    # ⟳ dashboard-retire S2: R1's `verdict`, `added_entry_problems` and `added_reference_errors`
    # are deleted with the entry ratchet, so their eight keys leave this table.
    'check-ask-store.py': (
        'decision_errors.category',
        'decision_errors.plain', 'decisions.plain', 'exemption_reason.marker',
        'exemption_reason.pr_body', 'fence_closes.open_run', 'fence_closes.rest',
        'fence_closes.run', 'fenced_lines.text',),
    'check-docs.py': (
        'backlog_marker_errors.label', 'backlog_marker_errors.lines',
        'backlog_marker_errors.ok_lines', 'backlog_shape_errors.label',
        'backlog_shape_errors.lines',),
    'check-explainer-delivery.py': (
        'audit.page_skills', 'audit.shared_rel', 'audit.skills_dir',),
    'check-fixture-variation.py': (
        'analyse.exempt', 'analyse.path', 'analyse.source', 'dead_exemptions.sources',
        'main.argv', 'population.root', 'population_drift.found',
        'population_drift.pinned',),
    'check-function-revokes.py': (
        'audit.allow', 'audit.files', 'migrations.d',),
    'check-gate-falsifiability.py': (
        'find_gate_defects.current_release', 'find_gate_defects.known_scripts',
        'find_gate_defects.path', 'find_gate_defects.sections', 'find_gate_defects.text',),
    'check-group-claims.py': (
        'claim_errors.all_nums', 'claim_errors.groups', 'claim_errors.open_nums',
        'duplicate_errors.groups', 'load_rows.text',),
    'check-guard-coverage.py': (
        'evaluate.covered_by', 'evaluate.exempt', 'evaluate.guards', 'evaluate.labels',
        'evaluate.live',),
    'check-handoff-path.py': (
        'check_file.path', 'check_text.text',),
    'check-live-schema.py': (
        'ambiguous.live', 'ambiguous.manifest', 'forbidden.live', 'load_accepted.path',
        'owned_relations.manifest', 'residue.live', 'residue.manifest', 'residue.mode',
        'split_residue.live', 'split_residue.manifest', 'unexpected.accepted',
        'unexpected.live', 'unexpected.manifest', 'verdict.accepted', 'verdict.live',
        'verdict.manifest', 'verdict.mode',),
    'check-paid-caller-arrival.py': (
        'report.migrations_dir', 'report.root', 'report.use_live',),
    'check-plan-code.py': (
        'count_drift.actual', 'count_drift.doc', 'diagnostic_tail.stderr',
        'diagnostic_tail.stdout', 'diagnostic_tail.window', 'home_escapes.src',
        'load_manifests.root', 'main.argv', 'mutate_delivered.progress',
        'mutate_delivered.root', 'parse_fail_names.out', 'progress_line.done',
        'progress_line.label', 'progress_line.total', 'run_mutations.d',
        'run_mutations.known', 'run_mutations.muts', 'run_mutations.progress',
        'run_suite.d', 'run_suite.name', 'run_suite_parts.d', 'run_suite_parts.name',
        'stage_tree.dest', 'stage_tree.root', 'stderr_progress.done',
        'stderr_progress.label', 'stderr_progress.total', 'tally_line.ok',
        'tally_line.verdict',),
    'check-plan-file-tags.py': (
        'audit.root', 'coverage_shortfall.docs_root', 'coverage_shortfall.seen',
        'main.argv',),
    'check-plan-progress.py': (
        'count_steps.plan_text', 'decide.plan_text', 'decide.prev_unticked',
        'decide.sentinel_text', 'decide.stop_hook_active',
        'next_pending_task.plan_text', 'parse_sentinel.text', 'strip_field.key',
        'strip_field.text',),
    'check-plan-task-order.py': (
        'forward_refs.consumes', 'forward_refs.preexisting', 'forward_refs.produces',
        'identifiers_in.line', 'parse_plan.text',),
    'check-producer-enumeration.py': (
        'bare_alias.expr', 'branches_in.expr', 'defining_expression.ident',
        'defining_expression.line_no', 'defining_expression.path', 'find_table.lines',),
    'check-ratchet-contract.py': (
        'check_caller.caller_blob', 'check_caller.path', 'check_caller.text',
        'check_contract.path', 'check_contract.text', 'discover_guards.script_paths',
        'discover_ratchets.ci_yaml', 'discover_ratchets.script_texts',
        'evaluate.caller_blob_for', 'evaluate.manifest_stems', 'evaluate.texts',),
    'check-review-recorded.py': (
        'guarded_changes.paths', 'review_added.paths', 'verdict.added',
        'verdict.changed', 'verdict.pr_body', 'verdict.reason_of',),
    'check-review-rounds.py': (
        'audit.known', 'audit.reviews', 'has_gap_line.text', 'parse.name',
        'read_verdicts.directory', 'verdict_problems.records',
        'verdict_problems.review_names',),
    'check-roadmap-consistency.py': (
        'find_inconsistencies.sources',),
    'check-selection-card.py': (
        'card_problems.questions', 'payload_of.raw',),
    'check-selftest-counts.py': (
        'borrow_errors.mod', 'declares.count_drift', 'declares.src',
        'population_errors.found', 'population_errors.pinned', 'printed_total.out',),
    'check-sentinel-meanings.py': (
        'evaluate.conjunction_ok', 'evaluate.live', 'evaluate.meanings',),
    'check-storage-grant-pin.py': (
        'digest.sql', 'extract_policy.text',),
    'check-test-counts.py': (
        'actual_counts.results', 'assert_describes_this_tree.config',
        'assert_describes_this_tree.results', 'compare.actual', 'compare.documented',
        'documented_counts.roadmap_text', 'load_results.path', 'test_sources.config',),
    'check-theme-token-coverage.py': (
        'audit.known_gap', 'audit.light', 'audit.shim', 'css_block_tokens.selector',
        'css_block_tokens.text', 'shim_tokens.text',),
    'check-vocabulary-collisions.py': (
        'evaluate.allowed', 'evaluate.cols', 'evaluate.stems',),
    # ⟳ 2026-09-23, backlog #176 — RE-DERIVED by running `analyse()` over the frozen source, not
    # edited by hand, and it grew 28 -> 49. THREE pins left for cause and the guard named all three
    # by refusing: `verdict_path.out_path`, `verdict_path.override` and `verdict_record.out_path`
    # are gone because the review's identity stopped being derived from the scratch `--out` and is
    # now SUPPLIED (`--review-id`). That is a subject deleted, not coverage quietly dropped — the
    # distinction this dict exists to force someone to state. What arrived with it: the promotion
    # (`promotion_path`, `promote`), the one overwrite policy (`overwrite_refusal`), the id's
    # validation (`review_identity`), and the pure helpers this file already had cases for but had
    # never pinned (`case_line`, `timeout_advice`, `unredirected`, `reviewed_state.repo_root`).
    # ⚠ DERIVED BY RUNNING `analyse()`, not written by hand — this dict's own rule.
    # Newly examined 2026-10-07: the file gained a `--self-test`, which is what puts it in
    # this population at all. `usable_models` is the pure ordering rule split out of the
    # cache read so it could be cased on a machine with no `~/.codex` — which CI is.
    'codex-frontier-model.py': (
        'refusal_message.data',
        'usable_models.data',
    ),
    'codex-review.py': (
        'case_line.got', 'case_line.name', 'case_line.ok', 'case_line.reason',
        'case_line.want', 'classify.exit_code', 'classify.message', 'classify.min_chars',
        'classify.out_path', 'classify.stdout', 'classify.timed_out',
        'dir_snapshot.directory', 'intrusions.after', 'intrusions.before', 'intrusions.ours',
        'overwrite_refusal.allow_overwrite', 'overwrite_refusal.exists',
        'overwrite_refusal.path', 'overwrite_refusal.what', 'promote.allow_overwrite',
        'promote.body', 'promote.dest', 'promotion_path.review_id', 'promotion_path.who',
        'prompt_demands_a_file.text', 'quarantine.created', 'quarantine.dest',
        'review_identity.review_id', 'reviewed_state.repo_root', 'timeout_advice.attempts',
        'timeout_advice.timeout', 'unexpected_writes.after', 'unexpected_writes.before',
        'unexpected_writes.written_by_us', 'unredirected.env', 'verdict_path.review_id',
        'verdict_record.attempts', 'verdict_record.dirty', 'verdict_record.exit_code',
        'verdict_record.gate_ran', 'verdict_record.head', 'verdict_record.intrusions_seen',
        'verdict_record.model', 'verdict_record.prompt', 'verdict_record.reason',
        'verdict_record.review_id', 'watched_dirs.out_path', 'write_verdict.path',
        'write_verdict.record',),
    'coverage_verdict.py': (
        'not_measured_reason.cause', 'not_measured_reason.declared',
        'not_measured_reason.entries',),
    # ⟳ 2026-09-15, PR #295 — the `src_root_help` keys are pinned HERE, in the entry that
    # WINS, and the reason is r5's High: they were first added as a SECOND `'explainer-serve.py'`
    # key earlier in this literal. A duplicate key in a dict literal is not an error — the last
    # one silently replaces the first — so all three pins were discarded at import, and the guard
    # stayed green while the remedies for r1 H1 and r2 High were unprotected.
    #
    # ⚠ AND THE FIRST ATTEMPT PINNED NAMES THE REDESIGN HAD ALREADY DELETED — `env_value` and
    # `repo`, copied from a comment written BEFORE r3 changed the signature to `(observed,
    # pidfile)`. The guard refused immediately and said so by name, which is the pin working in
    # the direction it is built for: `pinned - examined` is exactly "coverage left and nobody
    # noticed". A pin copied from prose is a pin about the prose.
    'explainer-serve.py': (
        'explainers.root', 'format_question_entry.now', 'format_question_entry.payload',
        'index_html.root', 'is_fragment.p', 'is_standing.p', 'latest_target.root',
        'md_render.text', 'pid_alive.pid', 'question_text.payload', 'resolve_page.root',
        'resolve_page.url_path', 'revision.p', 'safe_path.url_path',
        'src_root_help.observed', 'src_root_help.pidfile',
        'stale_verdict.built_ns', 'stale_verdict.newest_source_ns',),
    'gen-backlog-page.py': (
        'build.edited', 'build.generated_at', 'build.rows', 'build.sha', 'build.stamp',
        'build.unread', 'bundle_options.rows', 'bundle_tags.raw',
        'changes_from_versions.versions', 'contradiction_errors.rows', 'dep_rank.num',
        'dependency_mermaid.by_num', 'dependency_svg.by_num', 'depends_errors.depends',
        'depends_errors.open_nums', 'depends_errors.roots', 'drift_notes_for.rows',
        'drift_notes_for.unread', 'is_delimiter.line', 'link_contrast_errors.minimum',
        'link_contrast_errors.page', 'link_rule_drift.page', 'md.text', 'parse.lines',
        'parse.unread', 'plain.text', 'report_run.rows', 'report_run.unread',
        'report_unread.unread', 'row_ish.line', 'rows_of.text',
        # ⛔ `undescribed.groups` and `undescribed.open_nums` REMOVED 2026-09-11, deliberately and
        # with a reason, which is what this guard's message asks for. `undescribed()` is DELETED,
        # not renamed and not made private: under backlog #90's adopted policy an open item that
        # belongs to no group is normal rather than debt, so the question the function answered
        # ("which open items has nobody described?") stopped being a question. Two keys retired
        # WITH THEIR SUBJECT. `sanitise_groups` keeps both of its keys — it survived the change.
        'sanitise_groups.groups', 'sanitise_groups.open_nums',
        'unread_note.unread', 'waiting_on.size',
        'word_diff.after', 'word_diff.before',),
    'gen-goals-page.py': (
        'parse_adr.text', 'parse_header.head_lines', 'parse_header.text',
        'parse_milestones.text', 'parse_roots.text',),
    'gen-m4-manifest.py': (
        'derive.source', 'has_m4.catalog', 'has_m4.manifest', 'psql.db', 'psql.sql',),
    'page_chrome.py': (
        'assert_wired.page', 'assert_wired.where', 'chrome_bar.refresh',
        'chrome_bar.slug', 'chrome_bar.when', 'contrast_ratio.bg', 'contrast_ratio.fg',
        'has_control.page', 'missing_palettes.page', 'provenance.now', 'provenance.root',
        'stamp.when',),
    # ⟳ 2026-09-16 — `peer-sites.py` arrives pinned rather than as debt. Note `parse_hunks.diff`
    # in this set: the RULE was split out of `changed_lines` because this very guard refused the
    # welded version, so the pin records not just what is examined but that the split happened.
    'peer-sites.py': (
        'changed_lines.path', 'changed_lines.ref', 'containers.src',
        'parse_hunks.diff', 'report.src', 'report.touched',),
    # ⟳ backlog #470: + the key-link functions, re-derived by running `analyse()`.
    # ⟳ review round 1: + `page_tokens`, `render_unlinked`, `use_rows`, re-derived.
    # ⟳ 2026-12-09: + the document-Status grammar moved from check-goal-status.py (`parse_status`, `head_lines`).
    'page_markup.py': (
        'escape.s', 'head_lines.n', 'head_lines.text', 'key_link.key', 'key_link.kind', 'key_link.repo', 'key_segments.repo',
        'key_segments.text', 'link_html.page', 'link_html.repo', 'link_keys.repo', 'link_keys.text',
        'page_tokens.page', 'parse_status.text', 'render_unlinked.s', 'repo_from_remote.url', 'safe_href.url', 'scan.keys',
        'scan.s', 'thread_id.key', 'trim_url_tail.url', 'use_repo.repo', 'use_rows.rows',),
    'prior-art.py': (
        'search.show_all', 'search.terms',),
    'subject_status.py': (
        'last_commit.path', 'runtime_references.tables', 'subject_banner.script',
        'subject_banner.subject', 'subject_tables.subject',),
    'verify-exclusion-reasons.py': (
        'md5_payloads.sql',),
}

# ── EXEMPTIONS, EACH WITH ITS REASON ─────────────────────────────────────────────────────
# `"<function>.<parameter>": "<why one value is right>"`. A parameter genuinely decided by one
# value is not a defect; an UNWRITTEN one is. Prose here is the artefact that says the question
# was asked and answered, which is what r4 L1 proved is needed.
# ⛔ KEYED `file:function.parameter` — r8 H2. `KNOWN_UNVARIED` was keyed by file and this was
# not, so an exemption written for one script silenced the same `function.parameter` in EVERY
# script. r7 widened the population from 2 files to 48 and gave only one of the two ratchets a
# file dimension; a brand-new script defining a function called `run_suite_parts` would have
# inherited an excuse written about a different file entirely.
EXEMPT: dict[str, str] = {
    "check-page-types.py:main.argv": "main() has ONE call site in the suite, the `gate` helper; its callers vary argv (no flag, --base with base, origin/base, origin/absent and an empty string; --built with a whole directory, one lacking a page, one holding a wrong page, and none)",
    "check-page-types.py:main.root": "main() has ONE call site in the suite, the `gate` helper; its callers hand it a fresh repository per case (the trees vary through `world`), a shallow clone, a directory that is no repository, and for the owned number a plain directory holding the tree and the backlog",
    # 2026-12-06, backlog #847 round-1 fold (R1-L1): the byte-identity reference is page_fragment's own output.
    "goal-tree.py:page_fragment.live": "page_fragment has TWO suite call sites, both in backlog #847's round-1 cases, and both build the INDEPENDENT reference a write_page output is compared with, so each must pass exactly what that write_page call was given; every one of these parameters is varied at write_page's own call sites, which forward it to page_fragment unchanged",
    "goal-tree.py:page_fragment.answers": "page_fragment has TWO suite call sites, both in backlog #847's round-1 cases, and both build the INDEPENDENT reference a write_page output is compared with, so each must pass exactly what that write_page call was given; every one of these parameters is varied at write_page's own call sites, which forward it to page_fragment unchanged",
    "goal-tree.py:page_fragment.answers_error": "page_fragment has TWO suite call sites, both in backlog #847's round-1 cases, and both build the INDEPENDENT reference a write_page output is compared with, so each must pass exactly what that write_page call was given; every one of these parameters is varied at write_page's own call sites, which forward it to page_fragment unchanged",
    "goal-tree.py:page_fragment.judge": "page_fragment has TWO suite call sites, both in backlog #847's round-1 cases, and both build the INDEPENDENT reference a write_page output is compared with, so each must pass exactly what that write_page call was given; every one of these parameters is varied at write_page's own call sites, which forward it to page_fragment unchanged",
    "goal-tree.py:page_fragment.nodes": "page_fragment has TWO suite call sites, both in backlog #847's round-1 cases, and both build the INDEPENDENT reference a write_page output is compared with, so each must pass exactly what that write_page call was given; every one of these parameters is varied at write_page's own call sites, which forward it to page_fragment unchanged",
    "goal-tree.py:page_fragment.open_rows": "page_fragment has TWO suite call sites, both in backlog #847's round-1 cases, and both build the INDEPENDENT reference a write_page output is compared with, so each must pass exactly what that write_page call was given; every one of these parameters is varied at write_page's own call sites, which forward it to page_fragment unchanged",
    # 2026-12-03, backlog #481 plan Tasks 1-2 (mutation early stop): suite_stop.py and check-plan-code.py's stop.
    "suite_stop.py:declared_tail.doc": "declared_tail has ONE suite call site, case 29's `dt` helper, whose callers vary the doc (three declaration forms, and no declaration at all) and the count it is checked against; `dt.doc` is what the cases vary",
    "suite_stop.py:stop_arg.argv": "stop_arg has ONE suite call site, case 30's `sa` helper, whose callers vary argv (no flag, the flag with a value, the flag with none) while sys.argv holds a DIFFERENT value, so a read of sys.argv goes red",
    "suite_stop.py:tail.st": "tail is the closure declared_tail RETURNS; its one suite call site is inside `dt`, which builds a fresh state per call from the varied `ran` count (3 and 4), so the state it reads is varied",
    "check-plan-code.py:control_parts.d": "control_parts' ONE direct suite call site is #481 case 3, which asks one question — does a control of an OPTED-IN target get a stop — so it needs one opted-in tree; every other control is driven end to end through run_mutations, whose cases vary the tree, the target name and the seeds",
    "check-plan-code.py:control_parts.name": "control_parts' ONE direct suite call site is #481 case 3, which asks one question — does a control of an OPTED-IN target get a stop — so it needs one opted-in tree; every other control is driven end to end through run_mutations, whose cases vary the tree, the target name and the seeds",
    "check-plan-code.py:control_parts.seeds": "control_parts' ONE direct suite call site is #481 case 3, which asks one question — does a control of an OPTED-IN target get a stop — so it needs one opted-in tree; every other control is driven end to end through run_mutations, whose cases vary the tree, the target name and the seeds",
    "check-plan-code.py:control_parts.trees": "trees is read only when seeds are given (it is forwarded to seed_apply/seed_revert's callers); its ONE suite call site is #481 case 3, an UNSEEDED control asserting no stop is passed, where trees is unread; seeded controls are driven end to end through run_mutations, whose own trees argument the seeded cases vary",
    "check-regen-features-hook.py:main.argv": "main() has ONE call site in the suite, case 1's drive of the whole suite; its only other argv is a usage error (rc 2) that reads no world. A second suite-driving call site would not recurse (only a run over the real hook nests, `if hook == _HOOK`), but it could only pass `--self-test` again: the argv decides nothing but whether the suite runs at all",
    "check-regen-features-hook.py:main.hook": "main() has ONE call site, which hands it a constructed path that does not exist; the real hook is the default every run of the suite uses, and passing it from a case would drive the suite inside itself without end",
    # 2026-11-30, explain wave 1 plan Task 1 (backlog #762): check-explain-wave1.py and check-shipping-sets.py's closure.
    "check-explain-wave1.py:main.argv": "main() has ONE call site in the suite, the `run` helper; its callers vary argv (no flag, --require a, a,b, a,c, all, --only, an unknown id) and `run.argv` is examined and varied",
    "check-explain-wave1.py:main.root": "main() has ONE call site, the `run` helper, which hands it a fresh copy of the fixture source tree each call; what main decides on is the targets' observations, varied through `run.targets`, and root only reaches the fetches, whose own cases vary the tree (src, src_today, registered, tracked)",
    "check-explain-wave1.py:main.targets": "main() has ONE call site, the `run` helper, which forwards targets unchanged; `run.targets` is examined and varied (the fake MET / NOT MET / NOT RUN three, and the raising fetch)",
    "check-explain-wave1.py:served.root": "served() has ONE direct suite call site, `_serve_get`, which serves the default root; the root a project uses (docs/explainers) is passed only by fetch_page_root, which target 16 runs end to end on the real tree under CI's --require, and `_env.root`, which builds it, is examined and varied (a root alone, a port alone, neither)",
    "check-explain-wave1.py:served.tree": "served() has ONE direct suite call site, `_serve_get`; every fetch case starts it over a different tree (wave1_tree of src or src_today, registered or not, tracked_tree), and those fetches' own keys are examined and varied",
    "check-shipping-sets.py:component_closure.m": "the closure cases share ONE fixture world and its map, whose edges are what each case reads; the start component is what the closure decides on and is varied (skill, run, opt), and the `--component-closure` CLI cases reach it through main over their own maps",
    "check-shipping-sets.py:component_closure.root": "the closure cases share ONE fixture world `cw`; root only locates the files whose loads are read, and the start component, the varied input, decides the result; a second identical world would vary the path and nothing the closure decides on",
    # backlog #631 (2026-11-27): explainer-serve.py — the server binds LOOPBACK only, and after_fork is driven through
    # ONE helper, `_after_fork_with`, whose callers vary what the listener answers and what the parent owns.
    "explainer-serve.py:listener_identity.host": "HOST is the module constant 127.0.0.1, the only address the server ever binds or probes; no caller passes another, and a second host would test a path that does not exist",
    "explainer-serve.py:patient_identity.host": "HOST is the module constant 127.0.0.1, the only address the server ever binds or probes; patient_identity only forwards it to listener_identity, whose host is exempt for the same reason (backlog #861)",
    "explainer-serve.py:port_busy.host": "HOST is the module constant 127.0.0.1, the only address the server ever binds or probes; no caller passes another",
    # backlog #748 (2026-12-02): the signed stop is sent to the same loopback address the server binds.
    "explainer-serve.py:request_stop.host": "HOST is the module constant 127.0.0.1, the only address the server ever binds or a signed stop is sent to; every caller (stop_by_record, --stop, the suite) passes it, and a second host would test a path that does not exist",
    # backlog #888 Phase 6 (2026-12-09): reap_child's logic is driven on a model child through ONE helper, `_drive_reap`.
    "explainer-serve.py:reap_child.pid": "reap_child has ONE suite call site, `_drive_reap`, whose callers vary the model child it is handed (one that ignores SIGTERM, one whose sleep raises, one whose waitpid raises after the reap, a plain one), so what each injected call does is varied; every model has its own pid and records a kill naming any other. The real defaults are driven by the X-H1 probe, in a child process this analysis does not read (backlog #888 Phase 6, the test seam)",
    "explainer-serve.py:reap_child.kill": "reap_child has ONE suite call site, `_drive_reap`, whose callers vary the model child it is handed (one that ignores SIGTERM, one whose sleep raises, one whose waitpid raises after the reap, a plain one), so what each injected call does is varied; every model has its own pid and records a kill naming any other. The real defaults are driven by the X-H1 probe, in a child process this analysis does not read (backlog #888 Phase 6, the test seam)",
    "explainer-serve.py:reap_child.waitpid": "reap_child has ONE suite call site, `_drive_reap`, whose callers vary the model child it is handed (one that ignores SIGTERM, one whose sleep raises, one whose waitpid raises after the reap, a plain one), so what each injected call does is varied; every model has its own pid and records a kill naming any other. The real defaults are driven by the X-H1 probe, in a child process this analysis does not read (backlog #888 Phase 6, the test seam)",
    "explainer-serve.py:reap_child.sleep": "reap_child has ONE suite call site, `_drive_reap`, whose callers vary the model child it is handed (one that ignores SIGTERM, one whose sleep raises, one whose waitpid raises after the reap, a plain one), so what each injected call does is varied; every model has its own pid and records a kill naming any other. The real defaults are driven by the X-H1 probe, in a child process this analysis does not read (backlog #888 Phase 6, the test seam)",
    "explainer-serve.py:after_fork.pid": "the pid must be a real child the parent can reap, so the helper always forks one; the callers vary the ANSWER's pid against it (the child's, 1, the test process's), and the manifest entry that drops the pid compare dies via the case naming it",
    # backlog #750 (2026-11-27): check-idle-stop.py — `decide_why` is the reason-returning core; `decide` and `main` forward to it.
    "check-idle-stop.py:decide_why.now": "driven through `decide()` and `main()`, which forward it unchanged; their call sites across the suite vary it (every D-series and END TO END case), and this one direct call reads the third element, the reason, which `decide` drops",
    # backlog #625 (2026-11-13): ask_answerer.py — two PURE functions each driven by ONE table loop. This scan
    # compares argument EXPRESSIONS, so a loop variable reads as one value; the ROWS vary.
    # goal node tree Task 6 (2026-11-24): check-anchors.py — each case builds its OWN tree under `tmp`, bound to
    # one name; this scan compares argument EXPRESSIONS, so a reassigned name reads as one value.
    "check-anchors.py:anchored_slugs.docs": "every case binds a freshly built tree to `d` (a spec, a plan and an ADR naming one slug; an ADR with no header), and the two expected maps differ; guarded by the manifest entry that drops docs/adr from the directories read, which dies via the case naming it",
    "check-anchors.py:read_tree.path": "one table loop of 4 files (missing, malformed, no node, a good tree), only the last readable; guarded by the manifest entry that reads a malformed tree as a vocabulary, which dies via the case naming it",
    "ask_answerer.py:page_name.doc": "one table loop of 13 rows (a page, a slug, a query string, a path that leaves the folder, the state folder, a fragment, an encoded slash); guarded by the manifest entry that drops the containment test, which dies via the case naming it",
    "ask_answerer.py:parse_reply.text": "one table loop of 6 rows (instruction, question, a KIND line in the wrong case, the label inside a sentence, an unknown kind, a KIND line alone); guarded by the manifest entry that reads every reply as a question, which dies via the case naming it",
    # ⟳ comp-suite Task 9: the six `write_into_page` exemptions (backlog #851 r1) leave — comp-suite Task 8's
    # direct --replaces calls of write_into_page vary every parameter, so each exemption guarded nothing.
    # backlog #495 r1 (2026-11-11): check-plan-code.py's re-run snapshot is threaded through run_mutations' OWN
    # recursion — every external caller passes None and run_mutations sets it to `rerun_snapshot()`'s result.
    "check-plan-code.py:run_mutations.rerun_from": "an internal recursion parameter: every external call passes None and run_mutations replaces it with `rerun_snapshot(d, ...)` before any mutant runs; the snapshot's effect is varied by the FLAKY end-to-end cases (a suite writing state BESIDE itself must NOT become FLAKY — red when the re-run reuses the first run's tree) and `rerun_fresh`'s direct cases (a CANNOT RUN string, a real snapshot)",
    # backlog #586 slice 1 (2026-11-10): strace-measure.py — its two entry points are driven through ONE helper each
    # (`_read` for analyse_log, `_merge` for merge), which forward their arguments; the helpers' CALLERS vary them.
    "strace-measure.py:analyse_log.samples": "driven through ONE helper, `_read`; its callers vary samples: an EMPTY store, which must gain the line credited to `who` (case `r2 X3`, red under both of review round 2's mutations: no insert, a wrong owner), and one already holding a key, which must keep its first owner",
    "strace-measure.py:analyse_log.shapes": "driven through ONE helper, `_read`; its callers vary shapes (an empty store per case, and the store `_stores` reads back to check each shape's owner)",
    "strace-measure.py:analyse_log.who": "driven through ONE helper, `_read`; its callers vary who (`case`, and `second.py`, whose lines must be credited to it and not to the store's earlier owner)",
    "strace-measure.py:analyse_log.log": "a temp-file path written by `_read`; analyse_log decides on the file's CONTENT, which every case varies",
    "strace-measure.py:merge.dirs": "driven through ONE helper, `_merge`; its callers vary dirs: one directory, and two directories each holding one shard, where BOTH targets and BOTH shards must be merged (cases `r2 X4`, red under review round 2's mutation that reads only the last directory)",
    "strace-measure.py:merge.jobs": "driven through ONE helper, `_merge`; its callers vary jobs (None, and a `gh run view --json jobs` view with a job that has no completedAt)",
    "strace-measure.py:merge.out": "a temp-file path `_merge` reads back; merge writes the same document wherever it goes",
    # backlog #397 (2026-11-09): ci-durations.py — temp-file paths, and the three entry points driven through ONE
    # helper each (`rec`, `rep`, `cli`), so their parameters have one call site; the helpers' CALLERS vary them.
    # ⟳ r1 fold: `fetch.*` and `append_log.path` exemptions deleted (now varied at direct call sites); the wrong
    # `main.argv` reason ("the record path needs the network") deleted — main takes an injected gh (R1-F6).
    "ci-durations.py:read_log.path": "a temp-file path; read_log decides on the file's content, which parse_log's own cases vary",
    "ci-durations.py:record_main.budget_s": "driven through ONE helper, `rec`, which forwards **kw; its callers vary budget_s (the default, 35 with a fake clock, and -1)",
    "ci-durations.py:record_main.clock": "driven through ONE helper, `rec`, which forwards **kw; its callers vary clock (time.monotonic, and a fake clock that advances 10 s per gh call)",
    "ci-durations.py:main.gh": "driven through ONE helper, `cli`; its callers vary gh (a broken gh on the --report paths, and a fake gh whose PR is already logged on the record + report paths)",
    "ci-durations.py:main.argv": "driven through ONE helper, `cli`; its callers vary argv (--report with --week 2026-W45, with --week 2025-W53, without --week; and the default record + report, with and without --budget-s -1, over two logs)",
    "ci-durations.py:main.today": "driven through ONE helper, `cli`; its callers vary today (2026-11-10, and a non-date that must crash into rc 2)",
    # backlog #534 (2026-11-06): batch-ci.py's main() runs against ONE fixture clone — every repository, PR and run
    # it acts on lives inside that clone and its fake gh, and those ARE varied (five batches, eight PRs, three runs).
    "batch-ci.py:main.root": "main() is driven against ONE fixture clone: building a second clone would vary the path and nothing main decides on; what it decides on (the batches, PRs, runs and trees inside that clone and the fake gh) is varied across the e2e's calls",
    # batch-ci r1 fold: the direct calls added for R1-F7 run over that same one clone, and the union fixture's one repo.
    "batch-ci.py:members_of.root": "members_of() is called against the ONE fixture clone, like main(); what it decides on is the TIP, varied (a batch with members, and master with none)",
    "batch-ci.py:members_of.run": "the e2e's ONE runner, real git over the fixture clone; a second runner would vary nothing members_of decides on, which is the tip's history",
    "batch-ci.py:merge_into.run": "merge_into() is driven through ONE helper (`merged`) in the union fixture, whose runner is real git; what it decides on is the two sides' CONTENT, varied across five real merges (and through plan/land in the main e2e)",
    # backlog #933 (2026-12-11): the self-test now calls `_refresh` directly, so `land`'s two closures are reached through
    # `_refresh`'s parameters. One call site each: no added case could vary the EXPRESSION, only the value it holds.
    "batch-ci.py:renew.n": "`_refresh` calls them through its own `renew`/`bind` PARAMETERS, one call site each, so one expression at one site is all a static reading can see; the PR number it carries is each member's own, varied by the e2e's land runs over several members (the #933 case passes None for both, since it stops before either is called)",
    "batch-ci.py:bind.head_branch": "`_refresh` calls them through its own `renew`/`bind` PARAMETERS, one call site each, so one expression at one site is all a static reading can see; the head branch comes from the PR view `v`, varied across the e2e's members",
    "batch-ci.py:bind.sha": "`_refresh` calls them through its own `renew`/`bind` PARAMETERS, one call site each, so one expression at one site is all a static reading can see; the sha is the refresh commit `_refresh` builds itself, a different commit on every refresh",
    # backlog #440 (2026-11-01): check-compaction-boundary.py's main() is driven once.
    # backlog #457 (2026-11-01): check-agent-large-read.py's main() is driven from one helper.
    # backlog #685 (2026-11-20): the hook has one mode; `--self-test` is reached through `sys.argv`, not `main(argv)`.
    "check-rm-backup.py:main.argv": "the hook has ONE mode, `--hook`; the payloads and environments it decides on are varied at `decide` and at main's own `stdin_bytes` (a deny, a silent backup, an unreadable payload)",
    "check-agent-large-read.py:main.argv": "main() has ONE call site, `drive` (one call site keeps check-main-drivable fast); the payloads and environments it decides on are varied at `decide`, which main only forwards to, and `drive` passes seven distinct payloads",
    "check-agent-large-read.py:main.env": "main() has ONE call site, `drive` (one call site keeps check-main-drivable fast); the payloads and environments it decides on are varied at `decide`, which main only forwards to, and `drive` passes seven distinct payloads",
    "check-agent-large-read.py:main.stdin_bytes": "main() has ONE call site, `drive` (one call site keeps check-main-drivable fast); the payloads and environments it decides on are varied at `decide`, which main only forwards to, and `drive` passes seven distinct payloads",
    # backlog #455 (2026-11-01): check-agent-long-call.py's main() is driven from one helper.
    "check-agent-long-call.py:main.argv": "main() has ONE call site, `drive` (one call site keeps check-main-drivable fast); the payloads and environments it decides on are varied at `decide`, which main only forwards to, and `drive` passes four distinct payload texts",
    "check-agent-long-call.py:main.env": "main() has ONE call site, `drive` (one call site keeps check-main-drivable fast); the payloads and environments it decides on are varied at `decide`, which main only forwards to, and `drive` passes four distinct payload texts",
    "check-agent-long-call.py:main.stdin_text": "main() has ONE call site, `drive` (one call site keeps check-main-drivable fast); the payloads and environments it decides on are varied at `decide`, which main only forwards to, and `drive` passes four distinct payload texts",
    # backlog #811 S1 Task 2: ci-capacity.py's main() takes the plan's fixed signature now, but no mode built so far
    # reads these two; the hook (Task 5) is their first reader and varies them, which retires these rows.
    "ci-capacity.py:main.now": "no mode built through Task 2 reads `now` (only `--status` and `--self-test` exist); the plan fixes main's signature, and the reservation clock that reads it arrives with Task 4 and 5's `--hook`/`--ask`",
    "ci-capacity.py:main.stdin_text": "no mode built through Task 2 reads `stdin_text` (only `--status` and `--self-test` exist); the plan fixes main's signature, and the hook payload that reads it arrives with Task 5's `--hook`",
    "ci-capacity.py:classify.home": "backlog #811 S1 Task 5 r1 fold: the suite reaches it through `--hook` (reserve_command -> _reserve -> classify(home=home, start=start)), where rows 22, 33 and 33b vary it (home, a clone of another origin, a foreign repository, a directory in no repository) and the mutants of Home.holds/Home.names/_gh_place are killed; the four DIRECT calls are T3/T4 rows that predate the hook",
    "ci-capacity.py:classify.start": "backlog #811 S1 Task 5 r1 fold: the suite reaches it through `--hook`, where row 33b varies it (a start in home from outside reads gh in home) and the mutant that reads gh in the input cwd instead is killed; the four DIRECT calls are T3/T4 rows that predate the hook",
    # (backlog #848 r2 fold, 2026-12-06: `check-idle-stop.py:main.builders` retired — a case now drives main with
    # an injected `builders` and a clock, so the parameter varies and the exemption was dead.)
    "check-compaction-boundary.py:main.argv": "main() has ONE call site (one call site keeps check-main-drivable fast); the parameters it decides on are varied at `hook`, `evaluate` and `decide`, which main only forwards to",
    "check-compaction-boundary.py:main.env": "main() has ONE call site (one call site keeps check-main-drivable fast); the parameters it decides on are varied at `hook`, `evaluate` and `decide`, which main only forwards to",
    "check-compaction-boundary.py:main.now": "main() has ONE call site (one call site keeps check-main-drivable fast); the parameters it decides on are varied at `hook`, `evaluate` and `decide`, which main only forwards to",
    "check-compaction-boundary.py:main.snapshot": "main() has ONE call site (one call site keeps check-main-drivable fast); the parameters it decides on are varied at `hook`, `evaluate` and `decide`, which main only forwards to",
    "check-compaction-boundary.py:main.stdin_fd": "main() has ONE call site (one call site keeps check-main-drivable fast); the parameters it decides on are varied at `hook`, `evaluate` and `decide`, which main only forwards to",
    # backlog #410 (2026-10-30): check-stalled-work.py's main() is driven through one helper.
    "check-stalled-work.py:main.argv": "main() has ONE call site, the suite's `_drive_main` helper (one call site keeps check-main-drivable fast); the variation is at the helper's three callers, which pass three different argv/stdin/prs/now worlds (hook stalled, hook clear, plain report)",
    "check-stalled-work.py:main.now": "main() has ONE call site, the suite's `_drive_main` helper (one call site keeps check-main-drivable fast); the variation is at the helper's three callers, which pass three different argv/stdin/prs/now worlds (hook stalled, hook clear, plain report)",
    "check-stalled-work.py:main.prs": "main() has ONE call site, the suite's `_drive_main` helper (one call site keeps check-main-drivable fast); the variation is at the helper's three callers, which pass three different argv/stdin/prs/now worlds (hook stalled, hook clear, plain report)",
    "check-stalled-work.py:main.stdin_text": "main() has ONE call site, the suite's `_drive_main` helper (one call site keeps check-main-drivable fast); the variation is at the helper's three callers, which pass three different argv/stdin/prs/now worlds (hook stalled, hook clear, plain report)",
    # backlog #811 S1 Task 8: the OVER-CAPACITY line's two new functions and main's new `runs`.
    "check-stalled-work.py:capacity_facts.repo": "`repo` is only forwarded to `runs`, as a cwd; the suite's direct callers pass fakes that ignore it, and the production path, collect handing the repo and its budget's share to the REAL gh_heavy_runs, is driven by the r1 M1 case through main, run and hook_output against a stub gh on PATH (#811 T8 r1 R1-CL-M1)",
    "check-stalled-work.py:gh_heavy_runs.b": "gh_heavy_runs() has ONE direct suite call site, row 9, whose FakeBudget answers five concurrent --status queries behind a barrier (the r1 M1 case reaches it through the defaults of main, run and hook_output, against a stub gh on PATH); `repo` is only the cwd forwarded to `b.call` and `b` the per-measurement budget, and the query set (the variation that matters) is ci-capacity's `_in_flight_argvs`, varied in ci-capacity.py's own suite",
    "check-stalled-work.py:gh_heavy_runs.repo": "gh_heavy_runs() has ONE direct suite call site, row 9, whose FakeBudget answers five concurrent --status queries behind a barrier (the r1 M1 case reaches it through the defaults of main, run and hook_output, against a stub gh on PATH); `repo` is only the cwd forwarded to `b.call` and `b` the per-measurement budget, and the query set (the variation that matters) is ci-capacity's `_in_flight_argvs`, varied in ci-capacity.py's own suite",
    "check-stalled-work.py:main.runs": "main() has ONE call site, the suite's `_drive_main` helper (one call site keeps check-main-drivable fast); `runs` is varied at run() and hook_output(), which main only forwards to (rows 5 and 6 of backlog #811 Task 8); the r1 M1 case drives main's DEFAULT, `_drive_main(runs=None)`, against a stub gh on PATH",
    # PR #440 r2: the shared hostile-payload fixture's scratch directory.
    "bounded_read.py:hostile_payloads.d": "a scratch directory the fixture writes its transcript files and FIFO into; the payloads' CONTENT is the variation, and any directory is equivalent",
    # PR #440 r3 C4: the same fixture, filtered to its non-regular members — the same scratch directory.
    "bounded_read.py:non_regular_payloads.d": "the scratch directory it hands to `hostile_payloads`, whose members it filters; the payloads' CONTENT is the variation, and any directory is equivalent",
    # backlog #402 (2026-10-30): the scoped-mode cases are the first in the suite to call `audit`, and its
    # two borrowed functions have ONE implementation each by design — the file imports them from
    # check-plan-code rather than copying the rule, which is the defect its docstring refuses.
    "check-selftest-counts.py:audit.count_drift": "the borrowed rule has one implementation by design (check-plan-code.count_drift); a second would be the copy this script exists not to make",
    "check-selftest-counts.py:audit.child_env": "the borrowed HOME redirect has one implementation by design (check-plan-code.child_env); a second would be the copy this script exists not to make",
    # backlog #389 (2026-10-28): the page-writing main retired; besides `--self-test` (which would re-enter
    # the suite from inside itself) it has ONE path, the refusal, and the suite drives it.
    "gen-work-lines.py:main.argv": "the retired main has one path besides `--self-test`, which re-enters the suite from inside itself; the refusal is driven by main([])",
    # backlog #373 (2026-10-27).
    "check-fixture-git-isolation.py:main.argv": "argv has two values and the second is `--self-test`, which re-enters the suite from inside itself; the dispatch is covered by the six main([]) cases",
    # backlog #364 (2026-10-27): check-run-hook.py's world plumbing — one world per suite run.
    "check-run-hook.py:build.x": "one git world tree per suite run, built once from real `git init`/`worktree add`/`submodule add` (~1s); the variation is in the 31 cases' cwd, environment and arguments INSIDE it, and the launcher is varied end to end by main(launcher=…) over three launchers, each of which builds its own world",
    "check-run-hook.py:build.launcher": "one git world tree per suite run, built once from real `git init`/`worktree add`/`submodule add` (~1s); the variation is in the 31 cases' cwd, environment and arguments INSIDE it, and the launcher is varied end to end by main(launcher=…) over three launchers, each of which builds its own world",
    "check-run-hook.py:cases.w": "one git world tree per suite run, built once from real `git init`/`worktree add`/`submodule add` (~1s); the variation is in the 31 cases' cwd, environment and arguments INSIDE it, and the launcher is varied end to end by main(launcher=…) over three launchers, each of which builds its own world",
    "check-run-hook.py:kill_report.w": "one git world tree per suite run, built once from real `git init`/`worktree add`/`submodule add` (~1s); the variation is in the 31 cases' cwd, environment and arguments INSIDE it, and the launcher is varied end to end by main(launcher=…) over three launchers, each of which builds its own world",
    "check-run-hook.py:discard.w": "one git world tree per suite run, built once from real `git init`/`worktree add`/`submodule add` (~1s); the variation is in the 31 cases' cwd, environment and arguments INSIDE it, and the launcher is varied end to end by main(launcher=…) over three launchers, each of which builds its own world",
    "check-run-hook.py:run_worlds.markers": "a scratch directory for the probe's marker files, cleared before every run; any directory is equivalent",
    "check-run-hook.py:kill_report.markers": "a scratch directory for the probe's marker files, cleared before every run; any directory is equivalent",
    "check-run-hook.py:kill_report.real": "the launcher text the world was built with — every mutant is an edit OF it, so a second value would be a second launcher, which main(launcher=…) already varies",
    "check-run-hook.py:main.argv": "argv has two values and the second is `--self-test`, which re-enters the suite from inside itself; the dispatch is covered by the three main([]) cases",
    # ⛔ argv has exactly two values and the suite cannot pass the second: `main(["--self-test"])`
    # re-enters `_self_test()` from inside itself and never terminates. Measured by writing it.
    # The dispatch IS covered — every `main([])` case reaches it and takes the other branch —
    # so what is unvaried here is a parameter whose second value is self-referential, not an
    # untested clause.
    # ⚠ The suite drives `field_problems` through a local `fp()` wrapper — a case must not RAISE inside its arguments, or
    # a mutated `_walk` crashes the table with no `[FAIL]` line (backlog #368 r1). Its ONE syntactic call site is that
    # wrapper; the variation is at `fp`'s four call sites, each a different settings literal, and the CLI cases vary it
    # again through `check()`.
    "check-hook-commands.py:field_problems.settings": "driven through the suite's local fp() wrapper (a case must not raise); the variation is at fp's four call sites, each a different settings literal, and again through check()",
    "check-hook-commands.py:main.argv": "argv has two values and the second is `--self-test`, which re-enters the suite from inside itself; the dispatch is covered by the three main([]) cases",
    "check-goal-status.py:main.argv": "argv has two values and the second is `--self-test`, which re-enters the suite from inside itself; the dispatch is covered by every other case",
    # ⟳⟳ 2026-09-16 — TWO `peer-sites.py:changed_lines.*` EXEMPTIONS STOOD HERE AND ARE GONE,
    # because round 1's Codex half measured their premise FALSE. They claimed varying `ref` and
    # `path` "would require a real .git, which the harness tree lacks". It does not:
    # `subprocess.run` is a module attribute, the reviewer monkeypatched it and read both
    # parameters straight out of the argv it was handed. `peer-sites.py`'s suite now does exactly
    # that, so both are genuinely varied and no exemption is owed. ⭐ An exemption resting on
    # something untrue is worse than none: it is a written reason that stops the next person
    # looking, and this guard's whole value is that someone looks.
    "check-plan-code.py:diagnostic_tail.window": "the budget is a module constant with its own boundary cases and "
                              "its own manifest entry; callers never pass it",
    # ⟳ 2026-09-12. TABLE-DRIVEN CASES HAVE ONE SYNTACTIC CALL SITE, and this scan counts call
    # SITES. `WIDENED_DRIFT_CASES` has four rows whose `violating`/`examined` sets all differ — the
    # values vary, the call site does not. ⚠ NOT TAKEN ON TRUST: both parameters are MEASURED as
    # load-bearing by mutation. Dropping the `& examined` clause reddens "a pinned entry NOT
    # examined is silent, not 'paid'"; dropping `- WIDENED_MANIFEST_DEBT` reddens "a pinned
    # violator is silent". Both are manifest entries in scripts/mutations/check-ratchet-contract.json,
    # so the clauses this scan calls unguarded are the two with the strongest evidence in the file.
    # ⟳ 2026-09-12 r2. `check_manifest.path` was EXEMPTED here and is not any more — the right
    # answer turned out to be a missing CASE, not an exemption: nothing drove the
    # `stem in manifest_stems` branch at all. `text` stays exempt because the two call sites are
    # both table loops and this scan compares argument EXPRESSIONS, not values; the rows differ
    # (docstring / comment / string literal), which is exactly what distinguishes the clause.
    # MEASURED: the mutation replacing `ast.get_docstring(ast.parse(text))` with `text` dies via
    # "a COMMENT does not exempt from R4" — so the clause reading this parameter is guarded.
    "check-ratchet-contract.py:check_manifest.text": "two table loops, one argument expression "
                         "each; the ROWS vary (docstring vs comment vs literal). Guarded by the "
                         "whole-file-vs-docstring mutation, which dies via the case naming it",
    "check-ratchet-contract.py:discover_self_tested_nonguards.script_paths": "table-driven; the "
                         "rows vary, and one passes a path deliberately ABSENT from `texts` so the "
                         "two arguments disagree. Guarded by the mutation that drops the guards "
                         "exclusion, which dies via the case naming it",
    "check-ratchet-contract.py:discover_self_tested_nonguards.texts": "same table; guarded by the "
                         "mutation that drops the self-test requirement, which dies via its case",
    "check-ratchet-contract.py:widened_debt_drift.violating": "driven by a 4-row table whose sets "
                         "all differ; a call-SITE scan cannot see per-row variation. Guarded by "
                         "mutation instead — see the manifest entry naming its case",
    "check-ratchet-contract.py:widened_debt_drift.examined": "same table; the NOT-EXAMINED clause "
                         "is the one that stopped an empty corpus reading as paid debt, and its "
                         "mutation dies via the case it names",
    # ⟳ 2026-10-15 — SIX `check-doc-citations.py:main.*` ROWS. ADR-0014 injection has ONE driver
    # in that suite (`drive()`), by design: a second `main(...)` call site would be a second copy
    # of the same four-step sequence, which `check-vocabulary-collisions.py` describes as this
    # repository's most-measured defect. The VALUES vary per case — `drive` takes `argv`, `root`,
    # `doc_readable` and `diff_override` and the cases pass different ones — and the call SITE is
    # one expression, which is what this scan compares.
    # ⛔⛔ CORRECTED 2026-10-15, SAME DAY, BY THE ROUND-4 REVIEW (M4). THE FIRST VERSION OF THESE
    # ROWS NAMED A CASE THAT DOES NOT REDDEN, IN THREE OF THE SIX — written hours after quoting
    # this table's own rule that an exemption resting on something untrue is worse than none. All
    # four stated COUNTS reproduced; three of the named CASES were false. Each row below was
    # re-performed (insert the module default immediately after `args = parser.parse_args(argv)`,
    # run the suite, read the `[FAIL]` names) and now names a case measured to redden.
    # ⚠ AND ONE RECIPE WAS ITSELF UNRUNNABLE, which is the dangerous half: substituting
    # `parse_args([])` removes `--self-test`, so `main()` runs the real check instead of the suite
    # and yields rc=2 with ZERO red cases — indistinguishable from "this parameter is not
    # load-bearing". The runnable variant is recorded in its row.
    "check-doc-citations.py:main.argv": "one driver by design. ⚠ RECIPE: substitute "
                         "`parse_args([a for a in argv if a == '--self-test'])` — a bare "
                         "`parse_args([])` makes main() run the real check and yields rc=2 with "
                         "ZERO red cases. Measured: 2 red, '--base reaches the fetchers rather "
                         "than a hardcoded default' and '--root reaches the fetchers as the "
                         "resolved path it names'",
    "check-doc-citations.py:main.root": "one driver by design. ⚠ RECIPE: `root = ROOT` AFTER the "
                         "`--root` override, not before — before it, only 1 case reddens because "
                         "the other tests the flag rather than the parameter. Measured after: 2 "
                         "red, both '--root reaches the fetchers as the resolved path it names' "
                         "and '...and without --root it is the root main() was handed'",
    "check-doc-citations.py:main.fetch_changed": "one driver by design; measured — substituting "
                         "`changed_files` reddens 7 cases, including 'main() returns 0 over a "
                         "clean world'",
    "check-doc-citations.py:main.fetch_tracked": "one driver by design; measured — substituting "
                         "`tracked_files` reddens 7 cases, including 'main() returns 1 when a "
                         "citation has drifted'",
    "check-doc-citations.py:main.make_reader": "one driver by design; measured — substituting "
                         "`_reader` reddens 6 cases, including 'main() returns 0 over a clean "
                         "world'. ⛔ NOT the CANNOT RUN cases, which an earlier version of this "
                         "row claimed: neither CAN redden, because both reach rc=2 before the "
                         "injected reader matters — the hunk-header case raises inside "
                         "`added_lines`, and the unreadable-document case raises because the real "
                         "`_reader` also returns None for a path that does not exist",
    "check-doc-citations.py:main.fetch_blob": "one driver by design; measured 2026-10-16 — "
                         "substituting `blob` reddens 6 cases, including 'main() returns 1 when a "
                         "citation has drifted'. ⟳ REPLACES the dead `main.fetch_file_diff` row: "
                         "#291 deleted that parameter with the diff parsing it served, and this "
                         "guard refused the stale exemption, which is its own rule working",
}


def _is_case_arg(node: ast.AST) -> bool:
    """A `case(...)` call is the assertion, not a call under test."""
    return isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "case"


def analyse(source: str, path: str,
            exempt: dict | None = None) -> "tuple[list[str], set[str]]":
    """(findings, the set of `fn.param` keys EXAMINED). PURE — no filesystem, no argv.

    A parameter is EXAMINED when its function is defined at module level and called from
    the suite. Called once is reported too: one call site cannot vary anything.

    ⛔ THE SECOND RETURN VALUE IS A SET, NOT A COUNT — r8 B1, and the count was why the
    ratchet could be satisfied by deleting the subject. With only a number, "this entry
    did not fire" and "this parameter is no longer examined at all" are the same
    observation, and the caller reported both as DEBT PAID: renaming one public function
    to `_private` took three parameters out of the guard's field of view and earned three
    gold stars. The set makes the two distinguishable, which is the whole fix.
    """
    # ⚠ A SUBJECT THAT DOES NOT PARSE IS A POPULATION FAILURE, NOT A RULE FAILURE — r7 L2.
    # Unguarded, `ast.parse` raised and the traceback took rc 1, which is the code this guard
    # uses for "the rule found something". §21: the rule and the population fail separately.
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return ([f"CANNOT RUN — {path} does not parse ({exc.msg} at line {exc.lineno}), so no "
                 f"case can be read from it. NOT CHECKED."], set())
    suite = next((n for n in ast.walk(tree)
                  if isinstance(n, ast.FunctionDef) and n.name in SUITE_NAMES), None)
    # ⛔ PLUMBING IS DISTINGUISHED BY LOCATION, NOT BY A NAMING CONVENTION — r8 M1. The leading
    # underscore was a proxy: measured, 82 of the 484 "parameters examined" across 22 files
    # belonged to helpers DEFINED INSIDE the suite, and 9 of the 124 ratcheted findings were
    # about them. A fixture builder is plumbing whether or not someone remembered the underscore.
    # ⛔ THE SUITE'S CONTINUATION IS THE SUITE — r10 M1. The field of view was ONE function
    # deep: `brief-compose.py` and `check-docs.py` route their whole suite through a module-level
    # private helper (`_self_test_body`, `_shape`, `_markers`), so 39 public functions between
    # them examined ZERO parameters and both were pinned at `()` — a pin over nothing, unable to
    # notice even the deletion of the suite it watches. That is ordinary suite structure, not
    # evasion. A module-level PRIVATE function the suite calls is where the suite continues;
    # `_`-prefixed names are already excluded from being SUBJECTS (r8 M1), so following them
    # widens what is examined without widening what is audited.
    module_fns = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    scope, frontier = ([suite] if suite else []), list(scope_seed := ([suite] if suite else []))
    seen_scope = set()
    while frontier:
        cur = frontier.pop()
        if id(cur) in seen_scope:
            continue
        seen_scope.add(id(cur))
        for c in ast.walk(cur):
            if isinstance(c, ast.Call) and isinstance(c.func, ast.Name):
                h = module_fns.get(c.func.id)
                if h is not None and h.name.startswith("_") and id(h) not in seen_scope:
                    scope.append(h)
                    frontier.append(h)
    inner = {n for s_ in scope for n in ast.walk(s_) if isinstance(n, ast.FunctionDef)}
    # ⛔ STATICALLY DEAD BRANCHES ARE NOT COVERAGE — r10, Codex, measured. `ast.walk` reaches
    # every call in the source, including ones that never execute: `if False:` and
    # `if TYPE_CHECKING:` bodies both counted as variation, so a parameter could be "varied" by
    # two calls that run zero times. The second is not hypothetical — `TYPE_CHECKING` blocks are
    # ordinary in typed code, and Codex's construction had a DIFFERENT runtime signature while
    # preserving the key set exactly.
    dead: set = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.If):
            t = node.test
            never = (isinstance(t, ast.Constant) and t.value is False) or (
                isinstance(t, ast.Name) and t.id == "TYPE_CHECKING") or (
                isinstance(t, ast.Attribute) and t.attr == "TYPE_CHECKING")
            if never:
                for b in node.body:
                    dead.update(ast.walk(b))
    # ⚠ `not name.startswith("_")` IS NOW REDUNDANT, AND THAT IS MEASURED RATHER THAN REASONED
    # — r10. `ast.walk(node)` yields the node ITSELF, so a private helper that joins `scope`
    # lands in `inner` and is already excluded by `node not in inner`. Public functions are
    # never added to scope; private ones always are, transitively. So the underscore test can
    # no longer decide anything, and its mutation survived a full suite — the same shape as
    # `max(room - 1, 0)` in `check-plan-code.py`, which r5 measured dead and kept.
    # It STAYS as a cheap defence against a future change to what `scope` collects, and its
    # manifest entry is RETIRED WITH ITS SUBJECT rather than left to survive every run.
    defs: dict[str, ast.FunctionDef] = {}
    for node in ast.walk(tree):
        if (isinstance(node, ast.FunctionDef) and not node.name.startswith("_")
                and node not in inner):
            defs.setdefault(node.name, node)

    if suite is None:
        return ([f"CANNOT RUN — {path} defines no self-test, so there are no cases to read. "
                 f"NOT CHECKED."], set())

    # arg source text per (function, parameter), across every call site inside the suite
    seen: dict[tuple[str, str], list[str]] = {}
    for node in (n for s_ in scope for n in ast.walk(s_)):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)):
            continue
        fn = defs.get(node.func.id)
        if fn is None or _is_case_arg(node) or node in dead:
            continue
        # ⚠ KEYWORD-ONLY PARAMETERS TOO — r7 L1. Reading `fn.args.args` alone left them out of
        # `names`, so the omitted-default synthesis below could not cover them and a kwonly
        # parameter given at one site and omitted at another recorded ONE value and was reported
        # unvaried: the exact false positive that clause exists to prevent, on the other half of
        # the grammar. Latent when found (no public function here has one) — fixed before the
        # population widened into one.
        # ⛔ POSITIONAL-ONLY FIRST — r8 L1, and this one fails WORSE than the kwonly gap above.
        # Positional arguments are matched to `names` BY INDEX, so a `/` in the signature shifted
        # every mapping: arguments were recorded against the WRONG parameter, not merely dropped.
        # r7 called kwonly "the other half of the signature grammar"; there is a third part.
        names = [a.arg for a in fn.args.posonlyargs] + [a.arg for a in fn.args.args]
        kwonly = [a.arg for a in fn.args.kwonlyargs]
        # ⛔ `*args` AND `**kwargs` ARE PARAMETERS — r9, Codex B1. Omitting them did not merely
        # lose coverage, it made a whole function INVISIBLE: `def target(*items)` examined ZERO
        # parameters and the gate passed. And `target(**options)` called as `target(mode=1)`
        # recorded `target.mode` — a key naming something that is not a formal parameter at all.
        # Extra positionals belong to the vararg; unrecognised keywords belong to the kwarg.
        vararg = fn.args.vararg.arg if fn.args.vararg else None
        kwarg = fn.args.kwarg.arg if fn.args.kwarg else None
        given, extra_pos, extra_kw = set(), [], []
        # ⚠ `*unpacked` AT THE CALL SITE OCCUPIES ONE INDEX AND SUPPLIES UNKNOWN MANY — r10 L2.
        # Matching by index made `audit(*P1)` bind P1 to the FIRST parameter and erase the rest,
        # and `audit(**K)` made the function invisible: the same "other half of the grammar"
        # that cost r7 (kwonly) and r8 (positional-only), now on the call-site side. Measured as
        # LATENT — zero such call sites in today's 48 suites — and fixed before the corpus grows
        # one, which is the precedent r7 L1 set.
        starred = any(isinstance(a, ast.Starred) for a in node.args)
        for i, arg in enumerate(node.args):
            if isinstance(arg, ast.Starred):
                if vararg:
                    extra_pos.append(ast.unparse(arg))
                continue
            if starred:
                continue          # positions after an unpack cannot be matched by index
            if i < len(names):
                seen.setdefault((fn.name, names[i]), []).append(ast.unparse(arg))
                given.add(names[i])
            elif vararg:
                extra_pos.append(ast.unparse(arg))
        for kw in node.keywords:
            if kw.arg is None:                      # `**payload` at the call site
                if kwarg:
                    extra_kw.append("**" + ast.unparse(kw.value))
            elif kw.arg in names or kw.arg in kwonly:
                seen.setdefault((fn.name, kw.arg), []).append(ast.unparse(kw.value))
                given.add(kw.arg)
            elif kwarg:
                extra_kw.append(f"{kw.arg}={ast.unparse(kw.value)}")
        # ⚠ ONE VALUE PER CALL SITE, not one per element. A single `target(1, 2)` must not read as
        # two differing values — one call site cannot vary anything, which is this rule's premise.
        if vararg:
            seen.setdefault((fn.name, vararg), []).append("(" + ", ".join(extra_pos) + ")")
            given.add(vararg)
        if kwarg:
            seen.setdefault((fn.name, kwarg), []).append("{" + ", ".join(extra_kw) + "}")
            given.add(kwarg)
        # ⛔ OMITTING A DEFAULTED ARGUMENT IS A VALUE, and the first version of this did not
        # count it. `mutate_delivered(root)` and `mutate_delivered(root, progress=…)` are the
        # two sides of the reporter seam that cost this branch its first Blocking — read as
        # "one call site", they looked unvaried while being the best-covered parameter here.
        # A parameter with no default cannot be omitted, so this only ever ADDS a real value.
        defaulted = names[len(names) - len(fn.args.defaults):] if fn.args.defaults else []
        defaulted += [a for a, d in zip(kwonly, fn.args.kw_defaults) if d is not None]
        for d in defaulted:
            if d not in given:
                seen.setdefault((fn.name, d), []).append("<omitted, default>")

    findings = []
    for (fn, param), values in sorted(seen.items()):
        if f"{path}:{fn}.{param}" in (EXEMPT if exempt is None else exempt):
            continue
        if len(set(values)) < 2:
            only = values[0] if values else "?"
            findings.append(
                f"{path}: `{fn}({param}=…)` is passed the SAME value at every call site in the "
                f"suite ({len(values)}x `{only[:40]}`). No case can tell that parameter apart "
                f"from a constant, so any clause that reads it is unguarded. Vary it, or add "
                f"`{fn}.{param}` to EXEMPT with the reason one value is right.")
    return findings, {f"{fn}.{param}" for fn, param in seen}


_ANALYSE = analyse  # the module function, which dead_exemptions' memoising local shadows


def dead_exemptions(sources: "list[tuple[str, str]]") -> list[str]:
    """Exemptions not load-bearing ANYWHERE in the population: removing one changes nothing. PURE.

    ⛔ AN UNNEEDED EXEMPTION IS WORSE THAN NO EXEMPTION — r7 H1, found by a reviewer and not by
    this guard. `progress_line.label` was exempted on the reasoning that its axes matter more than
    its literal count, and MEASURED, the parameter passed the rule with no exemption at all. The
    entry changed nothing and would have masked that axis the moment it regressed to one value.
    An exemption is a standing promise that a parameter needs no variation; one doing no work
    today is a promise nobody will re-examine. The test is the one this project applies to any
    clause: REMOVE IT AND SEE.

    ⚠ DEADNESS IS A PROPERTY OF THE POPULATION, NOT OF ONE FILE, and the first version got that
    wrong. It judged each file alone, so an exemption written for `check-plan-code.py` read as
    dead the moment the population grew to a second file — two correct exemptions were reported
    as dead by the very commit that widened it. An exemption earns its place if it is needed
    SOMEWHERE; it is dead only if it is needed NOWHERE.
    """
    # ⚠ AN EMPTY POPULATION IS CANNOT RUN, NOT "EVERY EXEMPTION IS DEAD" — r8 L2. `any(... for
    # ... in [])` is False, so with no sources every exemption read as needed-nowhere and was
    # reported dead. A zero over nothing is the shape §21 exists to refuse, and this function is
    # public and called from two places.
    if not sources:
        return ["CANNOT RUN — deadness was judged over an EMPTY population, so every exemption "
                "would read as needed nowhere. NOT CHECKED."]
    # MEMOISED, so its cost is not the number of exemptions TIMES the number of files (backlog #847, PR #715 CI shard 5).
    # `analyse` reads an exemption only as `f"{path}:{fn}.{param}" in exempt`, so its result for one
    # source depends on that FILE's own exemptions alone; the key is exactly that. Today each key
    # misses (only `kfile` is analysed, and its own exemptions differ per `k`), so nothing is saved;
    # it is the mutant judging over EVERY file that re-analysed every other file once per exemption,
    # 594 s on master and 661 s with six more exemptions, over the harness's 600 s ceiling.
    memo: dict = {}

    def analyse(src: str, name: str, exempt: dict) -> "tuple[list[str], set[str]]":
        key = (src, name, tuple(sorted(kk for kk in exempt if kk.startswith(f"{name}:"))))
        if key not in memo:
            memo[key] = _ANALYSE(src, name, exempt=exempt)
        return memo[key]

    out = []
    for k in EXEMPT:
        trimmed = {kk: vv for kk, vv in EXEMPT.items() if kk != k}
        kfile, _, rest = k.partition(":")
        fn, _, param = rest.partition(".")
        needed = any(any(f"`{fn}({param}=" in x for x in analyse(src, name, exempt=trimmed)[0])
                     for src, name in sources if name == kfile)
        if not needed:
            out.append(f"the exemption `{k}` is DEAD — the rule passes without it anywhere in the "
                       f"population, so it guards nothing today and will mask that parameter the "
                       f"moment it stops varying. Delete it; an exemption nobody needs is one "
                       f"nobody re-examines.")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("paths", nargs="*", help="override the declared POPULATION")
    a = ap.parse_args(argv)
    if a.self_test:
        return _self_test()

    root = pathlib.Path(__file__).resolve().parent.parent
    targets = [pathlib.Path(p) for p in a.paths] or population(root)
    missing = [str(p) for p in targets if not p.is_file()]
    if missing or not targets:
        print(f"CANNOT RUN — population is empty or unreadable: {missing or 'no targets'}. "
              f"A zero over nothing is not a pass. NOT CHECKED.", file=sys.stderr)
        return 2

    all_findings, examined, sources, paid = [], 0, [], []
    for t in targets:
        text = t.read_text()
        f, keys = analyse(text, t.name)
        n = len(keys)
        # ⛔ THE RATCHET, APPLIED BY NAME. A known entry is filtered out; anything else fails.
        known = set(KNOWN_UNVARIED.get(t.name, ()))
        # ⛔ THREE CAUSES, NOT TWO — r9 M1, and this is r8 B1's defect a third time. A ratcheted
        # key produces no finding because (a) it started varying — paid; (b) it is no longer
        # examined — lost; or (c) IT IS EXEMPT, suppressed before the finding is ever emitted.
        # r8 partitioned (a) and (b) and left (c) landing in the paid bucket, where an
        # exempt-and-ratcheted key would earn a permanent false gold star nobody can act on.
        exempted = {k.split(":", 1)[1] for k in EXEMPT if k.startswith(f"{t.name}:")}
        fresh, seen_known = [], set()
        for x in f:
            if x.startswith("CANNOT RUN"):
                fresh.append(x)
                continue
            key = x.split("`")[1].replace("(", ".").replace("=…)", "")
            (seen_known.add(key) if key in known else fresh.append(x))
        all_findings += fresh
        # ⛔ PAID versus LOST, and they are NOT the same observation — r8 B1. A ratcheted entry
        # stops firing either because the parameter started varying (paid) or because it left the
        # guard's field of view entirely (lost: renamed, privatised, its last call site deleted).
        # This reported both as paid, so a one-token `audit` -> `_audit` refactor across 17 call
        # sites earned THREE GOLD STARS while three parameters went unwatched. The key set from
        # `analyse` is what tells them apart.
        for gone in sorted(known & keys - seen_known - exempted):
            paid.append(f"{t.name}: `{gone}` now varies — delete it from KNOWN_UNVARIED")
        for lost in sorted(known - keys):
            all_findings.append(
                f"{t.name}: `{lost}` is ratcheted but NO LONGER EXAMINED — its function was "
                f"renamed, made private, or lost its last call site. That is coverage leaving, "
                f"not debt being paid. Restore it, or delete the entry deliberately and say why.")
        examined += n
        sources.append((text, t.name))
        pinned = set(EXAMINED_KEYS.get(t.name, ()))
        if t.name in EXAMINED_KEYS:
            for gone_key in sorted(pinned - keys):
                all_findings.append(
                    f"{t.name}: `{gone_key}` was examined and is NOT any more — its function was "
                    f"renamed, made private, or lost its last call site. Restore it, or update "
                    f"EXAMINED_KEYS deliberately and say why in the commit.")
    # ⚠ AFTER the loop, and ONLY over a population that was actually read. Deadness is judged
    # across the whole set (see the docstring), so a member that could not be parsed makes every
    # verdict about it meaningless — reporting exemptions dead on the strength of a file nobody
    # could read is a zero over nothing, which is the shape §21 exists to refuse.
    cannot = [x for x in all_findings if x.startswith("CANNOT RUN")]
    # ⚠ ONLY OVER THE FULL POPULATION — r8 H1. `--help` documents `paths` as an override, and
    # running the guard on ONE file made every exemption read as dead, so the documented
    # single-file invocation emitted two standing false positives. Deadness is a property of the
    # whole set; a subset cannot judge it.
    if not cannot and not a.paths:
        all_findings += dead_exemptions(sources)
    if cannot:
        # ⚠ `all_findings`, NOT `cannot` — deliberately. Printing only the CANNOT-RUN lines
        # made the `if not cannot:` guard above invisible: deadness was still computed, just
        # never shown, so no case could tell the guard from its absence. Printing everything
        # that was collected makes the guard's effect observable, which is what lets a mutation
        # of it be attributed.
        for x in all_findings:
            print(f"  {x}", file=sys.stderr)
        return 2
    drift_cannot, drift_findings = (None, []) if a.paths else population_drift(
        sorted(t.name for t in targets), sorted(EXAMINED_KEYS))
    if drift_cannot:
        print(f"  {drift_cannot}", file=sys.stderr)
        return 2
    all_findings += drift_findings
    for x in paid:
        print(f"  ⭐ {x}")
    if all_findings:
        print(f"FAILED — {len(all_findings)} parameter(s) never varied by any case:")
        for x in all_findings:
            print(f"  ✗ {x}")
        return 1
    print(f"fixture variation OK — {examined} parameter(s) examined across {len(targets)} "
          f"file(s); {sum(len(v) for v in KNOWN_UNVARIED.values())} known-unvaried ratcheted, "
          f"{len(EXEMPT)} exempt with a written reason")
    return 0


def _duplicate_ratchet_keys(source: str) -> "list[str]":
    """Every key written more than once in this file's three ratchet literals. PURE.

    ⛔ WHY THIS EXISTS — PR #295 r5 High, and it is a hole nothing else in this repo could see.
    A repeated key in a dict literal is NOT an error: the last one silently replaces the first.
    Two `'explainer-serve.py'` and two `'page_chrome.py'` entries were added to `EXAMINED_KEYS`
    and every pin in the earlier copy was discarded at import — including `repo_root.start`, the
    remedy for r1's High, and `src_root_help.pidfile`, the seam for r2's High. The guard stayed
    GREEN while the things it had just been told to protect were unprotected.

    ⚠ AND NO EXISTING CHECK COULD CATCH IT, which is the reason this is a function and not a
    convention: `population_drift` and the population case compare NAME SETS, and a collapsed
    duplicate leaves the name set identical. The defect is invisible to everything that reads the
    dict — it is only visible in the SOURCE, before Python throws the first copy away.
    """
    import ast as _ast
    dupes: "list[str]" = []
    try:
        tree = _ast.parse(source)
    except SyntaxError:
        return ["CANNOT RUN: the source does not parse"]
    wanted = {"EXEMPT", "KNOWN_UNVARIED", "EXAMINED_KEYS"}

    # ⛔ MODULE BODY ONLY — `tree.body`, NOT `ast.walk` — r6 Low. `walk` descends into function
    # bodies, so it also scanned `_self_test`'s own FIXTURE literals: a future fixture written to
    # contain a deliberate duplicate (exactly what the falsifier case below does) would be
    # reported as a defect in this file. No false positive today; a trap laid for the next person
    # to add a case. The three ratchets are module-level constants, so the narrower walk is not a
    # compromise — it is the correct population.
    for node in tree.body:
        if isinstance(node, _ast.AnnAssign):
            names = {getattr(node.target, "id", None)}
        elif isinstance(node, _ast.Assign):
            # ⚠ `a = b = {...}` gives several targets, and a target can be a Tuple or Subscript
            # with no `.id`, so this set can contain `None` — r6 Low, where a version that did
            # `sorted(names)` raised TypeError comparing None with str.
            names = {getattr(x, "id", None) for x in node.targets}
        else:
            continue
        # ⚠ r1 L3 — THIS FILTER IS BELT-AND-BRACES NOW, NOT THE CRASH FIX ITS OLD COMMENT
        # CLAIMED. Both remaining uses intersect with `wanted` (`:927`, `:929`), and `wanted`
        # holds only `str`, so a `None` could never reach `sorted()` even without this line —
        # measured: deleting it passes the suite. Kept because it makes the set's type honest at
        # the point it is built rather than relying on every future reader noticing the
        # intersection, but the comment is corrected so nobody defends it as load-bearing.
        names = {n for n in names if isinstance(n, str)}
        if not (names & wanted) or not isinstance(node.value, _ast.Dict):
            continue
        label = sorted(names & wanted)[0]
        seen: "set[str]" = set()
        for k in node.value.keys:
            if isinstance(k, _ast.Constant) and isinstance(k.value, str):
                if k.value in seen:
                    dupes.append(f"{label}: {k.value!r} (line {k.lineno})")
                seen.add(k.value)
    return dupes


def _self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: every `--self-test` runs isolated (backlog #382)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    global EXEMPT, KNOWN_UNVARIED, EXAMINED_KEYS   # blocks below swap these
    ok = fail = 0

    def case(name: str, got, want) -> None:
        nonlocal ok, fail
        if got == want:
            ok += 1
        else:
            fail += 1
            print(f"  [FAIL] {name}: got {got!r} want {want!r}")

    # ── r5 High: a duplicate key silently discards the earlier entry ───────────────────
    import pathlib as _pl
    case("this file's own ratchet literals have no repeated key",
         _duplicate_ratchet_keys(_pl.Path(__file__).read_text()), [])
    case("a repeated key IS detected — over a literal written to have one",
         _duplicate_ratchet_keys(
             "EXAMINED_KEYS: dict[str, tuple[str, ...]] = {\n"
             "    'a.py': ('x',),\n    'b.py': ('y',),\n    'a.py': ('z',),\n}\n"),
         ["EXAMINED_KEYS: 'a.py' (line 4)"])
    case("…and a literal with none is clean",
         _duplicate_ratchet_keys(
             "EXAMINED_KEYS: dict[str, tuple[str, ...]] = {\n"
             "    'a.py': ('x',),\n    'b.py': ('y',),\n}\n"),
         [])
    # ⛔ CANNOT RUN IS A FAILURE: unparseable source must not read as "no duplicates".
    case("unparseable source is CANNOT RUN, not clean",
         _duplicate_ratchet_keys("def ("), ["CANNOT RUN: the source does not parse"])
    # ⛔⛔ r1 M1 — THE GUARD CLAIMS THREE LITERALS AND ONLY ONE WAS EVER EXERCISED. Every fixture
    # above spells `EXAMINED_KEYS`, and the real-file case asserts `== []`, which stays `[]` under
    # a narrowing. MEASURED: `wanted = {"EXEMPT", "KNOWN_UNVARIED", "EXAMINED_KEYS"}` reduced to
    # `{"EXAMINED_KEYS"}` passed **64/64** — so the cover of `KNOWN_UNVARIED` (127 entries) and
    # `EXEMPT` (7) was asserted by prose alone. A duplicate in `KNOWN_UNVARIED` is the identical
    # silent-discard defect the r5 High was filed for, and the guard against it could be deleted
    # with nothing going red. The finding was about ONE literal and the fix was widened to three;
    # this is the widening finally being measured rather than asserted.
    for _lit in ("KNOWN_UNVARIED", "EXEMPT"):
        # ⚠ Bound as a default arg, not captured — a closure over the loop variable makes both
        # cases test the LAST name, which is this file's own `guard's operands share one closure`.
        case(f"a repeated key in {_lit} is detected too, not just in EXAMINED_KEYS",
             _duplicate_ratchet_keys(
                 f"{_lit} = {{\n    'a.py': ('x',),\n    'b.py': ('y',),\n    'a.py': ('z',),\n}}\n"),
             [f"{_lit}: 'a.py' (line 4)"])
    # ⛔ r1 M1, second half — THE `tree.body` NARROWING WAS UNFALSIFIABLE. Restoring the r6 Low
    # verbatim (`for node in _ast.walk(tree)`) passed 64/64, because no fixture puts a ratchet-named
    # literal inside a function. The comment at the loop says it is "a trap laid for the next
    # person"; a trap nothing springs is a comment. This case does not need a real duplicate in
    # this file — it needs a duplicate somewhere `walk` would reach and `tree.body` must not.
    case("a duplicate inside a FUNCTION body is not this guard's subject",
         _duplicate_ratchet_keys(
             "def f():\n    EXAMINED_KEYS = {'a.py': (), 'a.py': ()}\n"), [])

    SRC = '''
def progress_line(done, total, label):
    return f"[{done}/{total}] {label}"

def _self_test():
    case("a", progress_line(164, 434, "x"), "…")
    case("b", progress_line(164, 434, "y"), "…")
'''
    f, n = analyse(SRC, "t.py")
    # ⛔ THE CENTRAL CASE: `done` and `total` are the same at both sites; `label` differs.
    case("a parameter passed one value at every site is reported",
         sorted(x.split("`")[1] for x in f), ["progress_line(done=…)", "progress_line(total=…)"])
    case("...and a parameter that DOES vary is not", any("label" in x for x in f), False)
    case("...and the examined keys are returned, not just the failures",
         sorted(n), ["progress_line.done", "progress_line.label", "progress_line.total"])

    VARIED = SRC.replace('progress_line(164, 434, "y")', 'progress_line(7, 38, "y")')
    f2, _ = analyse(VARIED, "t.py")
    case("varying both at one site clears both", f2, [])

    # One call site cannot vary anything, and that is the shape r6 B1 actually had for `head`.
    # ⚠ NOT named `progress_line`: the live EXEMPT covers `progress_line.label`, so reusing
    # that name would have this case measure the exemption instead of the rule. Measured — it
    # reported 2 findings where the rule gives 3.
    ONE = '''
def pline(done, total, label):
    return ""

def _self_test():
    case("a", pline(164, 434, "x"), "…")
'''
    f3, _ = analyse(ONE, "t.py")
    case("a single call site is reported for every parameter", len(f3), 3)
    case("...and the message says how many times the value appears",
         "1x" in f3[0], True)

    # Keyword arguments are call sites too — `mutate_delivered(root, progress=…)` is how this
    # file's own reporter seam is driven, and reading only positional args would miss it.
    KW = '''
def f(a, b):
    return None

def _self_test():
    case("x", f(1, b=2), None)
    case("y", f(1, b=3), None)
'''
    f4, _ = analyse(KW, "t.py")
    case("keyword arguments count as call sites", [x.split("`")[1] for x in f4], ["f(a=…)"])

    # ⛔ OMITTING A DEFAULTED ARGUMENT IS A VALUE. Without this, the reporter seam that cost
    # this branch its first Blocking — `f(1)` beside `f(2, b=3)` — reads as one call site and is
    # reported as unvaried, which is a false positive on the best-covered parameter in the file.
    DEFAULTED = '''
def g(a, b=None):
    return None

def _self_test():
    case("x", g(1), None)
    case("y", g(2, b=3), None)
'''
    fD, nD = analyse(DEFAULTED, "t.py")
    case("omitting a defaulted argument counts as a distinct value",
         (fD, sorted(nD)), ([], ["g.a", "g.b"]))

    # An exemption is honoured, and ONLY for the named function+parameter.
    # ⚠ PASSED, NOT PATCHED — r7. These drove the rule by swapping the global `EXEMPT`, so the
    # `exempt=` parameter was omitted at all twelve call sites and the guard's own rule reported
    # it unvaried. Using the parameter is both what the rule asks for and less stateful.
    f5, _ = analyse(SRC, "t.py", exempt={"t.py:progress_line.done": "test"})
    case("an exemption removes exactly its own finding",
         [x.split("`")[1] for x in f5], ["progress_line(total=…)"])
    f6, _ = analyse(SRC, "t.py", exempt={"t.py:progress_line.nonexistent": "test"})
    case("...and an exemption for a parameter that does not exist changes nothing",
         len(f6), 2)

    # ⚠ A file with no suite is CANNOT RUN, not a pass — the rule and the population fail
    # separately (§21), and a zero over an unread population is the shape this project has
    # been burned by four times.
    f7, n7 = analyse("def f(a):\n    return a\n", "t.py")
    # ⚠ `any(...)` NOT `f7[0]` — indexing raises when the list is empty, which is exactly what
    # this case's own mutation produces, so the suite would DIE rather than report. A case that
    # dies from its defect attributes nothing; a case that reports it names the guard.
    case("a file with no _self_test is CANNOT RUN, not a clean bill",
         (any(x.startswith("CANNOT RUN") for x in f7), n7), (True, set()))

    # `case(...)` itself is the assertion, never a subject.
    CASECALL = '''
def case(name, got, want):
    return None

def _self_test():
    case("a", 1, 1)
    case("b", 1, 1)
'''
    f8, _ = analyse(CASECALL, "t.py")
    case("the case() helper is not treated as a function under test", f8, [])

    # A function defined but never driven by the suite has no call sites to compare, so it is
    # not examined — silence here is correct, and saying so is what stops a reader assuming
    # this guard covers every function in the file.
    UNCALLED = '''
def helper(a, b):
    return a

def _self_test():
    case("a", 1, 1)
'''
    f9, n9 = analyse(UNCALLED, "t.py")
    case("a function the suite never calls is not examined", (f9, n9), ([], set()))

    # Private helpers (leading underscore) are test plumbing, not the subject.
    PRIV = '''
def _mini(root, val):
    return None

def _self_test():
    _mini(1, 2)
    _mini(1, 2)
'''
    f10, n10 = analyse(PRIV, "t.py")
    case("a private helper is test plumbing, not a subject", (f10, n10), ([], set()))

    # ⛔ A DEAD EXEMPTION IS A FINDING — r7 H1, found by a reviewer and not by this guard.
    # `progress_line.label` was exempted here while the rule passed without it, so the entry did
    # nothing today and would have masked the label axis the moment it regressed.
    _sv = dict(EXEMPT)
    try:
        EXEMPT = {"t.py:g.b": "this parameter already varies, so the exemption guards nothing"}
        case("an exemption the rule does not need is reported as DEAD",
             len(dead_exemptions([(DEFAULTED, "t.py")])), 1)
        case("...and the message names the exemption so it can be deleted",
             "`t.py:g.b`" in dead_exemptions([(DEFAULTED, "t.py")])[0], True)
        # ...and one that IS load-bearing is silent: `a` is passed 1 and 2, `b` only 3.
        ONEVAL = DEFAULTED.replace("g(1)", "g(1, b=3)")
        EXEMPT = {"t.py:g.b": "needed — b is one value at every site"}
        case("...while a load-bearing exemption is not reported",
             dead_exemptions([(ONEVAL, "t.py")]), [])
        # ⛔ NEEDED SOMEWHERE IS NOT DEAD: the same exemption, with the file that needs it SECOND
        # in the population. The first version judged each file alone and reported this as dead.
        case("...and an exemption needed by only ONE file in the population survives",
             dead_exemptions([(DEFAULTED, "t.py"), (ONEVAL, "t.py")]), [])
        # ⛔ AND main() MUST SURFACE IT, not merely compute it. Without this case, deleting
        # `+ dead_exemptions(...)` from the findings leaves the check running and its result
        # unreachable — a guard that reaches a correct verdict and drops it on the floor.
        with tempfile.TemporaryDirectory() as _td:
            _f = pathlib.Path(_td) / "t.py"
            _f.write_text(DEFAULTED)
            EXEMPT = {"t.py:g.b": "dead — b already varies at its two call sites"}
            # ⚠ CALLED DIRECTLY, output captured inline. A `_quiet_main(...)` helper was tried
            # and this guard rejected it in one run: three varied call sites collapsed into one
            # passing `argv`, so `main.argv` read as unvaried. INDIRECTION HIDES VARIATION FROM
            # A RULE THAT READS CALL SITES — a true limit of the rule, recorded rather than
            # worked around, and the reason these three lines are shaped the way they are.
            # ⛔ A FULL-POPULATION RUN — r8 H1 made deadness a whole-set judgement, so a path
            # override deliberately does NOT judge it. Driving this with `[str(_f)]` would now
            # assert the opposite of what it is named for.
            # ⚠ THE REAL EXEMPTIONS STAY. Replacing them outright made their parameters fire as
            # ordinary findings, so `main` returned 1 for a reason that had nothing to do with
            # deadness and the case passed with the deadness aggregation deleted.
            EXEMPT = dict(_sv)
            EXEMPT["check-plan-code.py:nosuchfunction.nosuchparam"] = "cannot fire anywhere"
            # ⚠ ASSERT THE OUTPUT, NOT ONLY rc — r9 H1. `main` returns 1 whenever ANY file
            # reports ANYTHING, so `rc == 1` distinguished the deadness aggregation from its
            # absence only while every other script in the repo happened to be clean. r8 saw
            # this hazard, fixed its own fixture, and left the class.
            _dead_out = io.StringIO()
            with contextlib.redirect_stdout(_dead_out), contextlib.redirect_stderr(io.StringIO()):
                _rc_f = main([])
            case("main() surfaces a dead exemption as a failure",
                 (_rc_f, "nosuchfunction.nosuchparam` is DEAD" in _dead_out.getvalue()), (1, True))
            # ...and the documented single-file override does NOT, which is r8 H1 itself.
            _one_out = io.StringIO()
            with contextlib.redirect_stdout(_one_out), contextlib.redirect_stderr(io.StringIO()):
                _rc_one = main([str(_f)])
            case("...while a single-file override does not judge deadness at all",
                 (_rc_one, "is DEAD" in _one_out.getvalue()), (0, False))
            # ⛔ ...AND THE CLEAN PATH, which is the other half of the verdict — r7 B1. Four
            # mutations of `main`'s gate survived at 21/21 because NO case ever drove it to
            # rc 0 or rc 1: `if all_findings:` → `if False:` printed "OK", exited 0 and threw
            # the findings away, in a script wired into CI. ⭐ The guard's OWN RULE predicted
            # it — `main(argv=…)` had one call site and one value — so the unvaried parameter
            # and the four survivors were the same fact seen twice. That is why this file is
            # now in its own POPULATION: it could not have been, while this was true.
            EXEMPT = {}
            _clean = pathlib.Path(_td) / "clean.py"
            _clean.write_text(DEFAULTED.replace("g(1)", "g(1, b=9)"))
            _clean_out = io.StringIO()
            with contextlib.redirect_stdout(_clean_out):
                _rc_clean = main([str(_clean)])
            case("...and a subject with nothing to report exits 0",
                 (_rc_clean, "fixture variation OK" in _clean_out.getvalue()), (0, True))
    finally:
        EXEMPT = _sv

    # ⟳ r7 L2 — a subject that does not parse is a POPULATION failure with its own exit code.
    fS, nS = analyse("def f(\n", "broken.py")
    case("a subject that does not parse is CANNOT RUN, not a rule finding",
         (any(x.startswith("CANNOT RUN") for x in fS), nS), (True, set()))

    # ⟳ r7 L1 — keyword-only parameters are half the signature grammar. Given at one site and
    # omitted at another, they must read as TWO values, exactly like a positional default.
    KWONLY = '''
def h(a, *, b=None):
    return None

def _self_test():
    case("x", h(1), None)
    case("y", h(2, b=3), None)
'''
    fK, nK = analyse(KWONLY, "t.py")
    case("a keyword-only parameter omitted at one site counts as varied",
         (fK, sorted(nK)), ([], ["h.a", "h.b"]))

    # ⟳ r7 H1 — the floor, driven through the real entry point. A file whose coverage has been
    # DELETED must fail, not go quiet.
    _sv2 = dict(EXEMPT)
    try:
        # ⚠ NO EXEMPTIONS while this runs. With the live list, every entry reads as dead over a
        # one-file population, so `main` returned 1 for that reason and the case passed with the
        # floor disabled — measured, both floor mutations survived. The floor must be the ONLY
        # thing that can fail here, or the case is not about the floor.
        EXEMPT = {}
        with tempfile.TemporaryDirectory() as _td:
            # ⟳ r9 B2 — the pin is a SET now, so the falsifier is a key that stopped being
            # examined, not a number that fell. A count is preserved by substitution.
            _fl = pathlib.Path(_td) / "check-plan-code.py"   # name matches a pinned entry
            _fl.write_text(DEFAULTED.replace("g(1)", "g(1, b=9)"))
            _fl_out = io.StringIO()
            with contextlib.redirect_stdout(_fl_out):
                _rc_fl = main([str(_fl)])
            case("a file missing a pinned examined key fails",
                 (_rc_fl, "was examined and is NOT any more" in _fl_out.getvalue()), (1, True))
            # ...and the same subject with no floor pinned for it passes, so the case above is
            # about the FLOOR and not about the file being small.
            _nf = pathlib.Path(_td) / "unpinned.py"
            _nf.write_text(DEFAULTED.replace("g(1)", "g(1, b=9)"))
            _nf_out = io.StringIO()
            with contextlib.redirect_stdout(_nf_out):
                _rc_nf = main([str(_nf)])
            case("...while the same file with nothing pinned for it passes",
                 (_rc_nf, "fixture variation OK" in _nf_out.getvalue()), (0, True))
            # ⛔ AND A NEW UNVARIED PARAMETER STILL FAILS — the ratchet must filter only what is
            # named in KNOWN_UNVARIED. Its mutation (swallow everything) survived until this
            # case existed, because every other case reaches `analyse` and never the filter.
            _new = pathlib.Path(_td) / "brand-new.py"
            _new.write_text(SRC)
            _new_out = io.StringIO()
            with contextlib.redirect_stdout(_new_out):
                _rc_new = main([str(_new)])
            case("a NEW unvaried parameter is not swallowed by the ratchet",
                 (_rc_new, "never varied by any case" in _new_out.getvalue()), (1, True))
            # ⟳ r7 L2 + the ordering guard: an unreadable member reports CANNOT RUN and says
            # NOTHING about exemptions, because deadness over an unparsed population is a zero
            # over nothing.
            _bad = pathlib.Path(_td) / "broken.py"
            _bad.write_text("def f(\n")
            EXEMPT = {"g.b": "would read as dead over a population nobody could parse"}
            _e = io.StringIO()
            with contextlib.redirect_stderr(_e), contextlib.redirect_stdout(io.StringIO()):
                _rc_bad = main([str(_bad)])
            case("an unreadable member says CANNOT RUN and nothing about exemptions",
                 (_rc_bad, "is DEAD" in _e.getvalue()), (2, False))
    finally:
        EXEMPT = _sv2

    # ⟳ r7 H3: the population is DERIVED now, so what is asserted is that discovery finds a
    # real set and that every pinned floor names a file discovery actually returns.
    _root = pathlib.Path(__file__).resolve().parent.parent
    _pop = population(_root)
    # ⛔ IDENTITY, NOT CARDINALITY — r8. A DEPARTURE and an ARRIVAL cancel out under a count and
    # cannot under a set. ⟳ AND THEY ARE NOT THE SAME EVENT: measured forward, adding a script is
    # the ordinary case and was returning NOT CHECKED, which overstates the failure and tells the
    # reader nothing to do. A departure refuses; an arrival is a finding carrying its own fix.
    _c_swap, _f_swap = population_drift(["a.py", "c.py"], ["a.py", "b.py"])
    case("a DEPARTURE from the pinned set is CANNOT RUN",
         (_c_swap or "").startswith("CANNOT RUN"), True)
    case("...naming the file that left", "b.py" in (_c_swap or ""), True)
    _c_new, _f_new = population_drift(["a.py", "b.py", "c.py"], ["a.py", "b.py"])
    case("...while an ARRIVAL alone is a finding, not a refusal",
         (_c_new, len(_f_new)), (None, 1))
    case("...and the arrival's message carries the command that fixes it",
         "check-fixture-variation.py c.py" in _f_new[0], True)
    # ⛔ AND main() MUST SURFACE IT. Testing `population_drift` alone left the join to
    # `all_findings` uncovered — the helper reached the right answer and the caller dropped it,
    # which is r3 H2's shape and the third time it has appeared on this branch.
    _svA = dict(EXAMINED_KEYS)
    try:
        _drop = sorted(EXAMINED_KEYS)[0]
        EXAMINED_KEYS = {k: v for k, v in _svA.items() if k != _drop}
        _ao = io.StringIO()
        with contextlib.redirect_stdout(_ao), contextlib.redirect_stderr(io.StringIO()):
            _rc_a = main([])
        case("main() reports an unpinned arrival as a finding, and exits 1 not 2",
             (_rc_a, "newly discovered and not pinned" in _ao.getvalue()), (1, True))
    finally:
        EXAMINED_KEYS = _svA
    # ⚠ A THIRD PINNED SET, because the guard's own rule asked: the two cases above both passed
    # `["a.py", "b.py"]`, so `pinned` was indistinguishable from a constant and `set(pinned)`
    # could have been a literal.
    case("...while the same set in a different order is not drift",
         population_drift(["z.py", "y.py"], ["y.py", "z.py"]), (None, []))

    # ⛔ LOST IS NOT PAID — r8 B1. The falsifier is a one-token privatisation: the parameter
    # stops being examined, the ratchet entry stops firing, and the old code called that success.
    _LOST = '''
def audit(cutoff):
    return cutoff

def _self_test():
    case("x", audit(1), 1)
    case("y", audit(1), 1)
'''
    # The falsifier drives `main` over a real file whose ratcheted parameter has been
    # privatised: `known - keys` must be a FINDING, and `known & keys - fired` the gold star.
    _svK, _svF = dict(KNOWN_UNVARIED), dict(EXAMINED_KEYS)
    try:
        with tempfile.TemporaryDirectory() as _lt:
            _lf = pathlib.Path(_lt) / "lost.py"
            _lf.write_text(_LOST.replace("def audit(", "def _audit(").replace("audit(1)", "_audit(1)"))
            KNOWN_UNVARIED = {"lost.py": ("audit.cutoff",)}
            EXAMINED_KEYS = {"lost.py": ()}
            _eo = io.StringIO()
            with contextlib.redirect_stdout(_eo):
                _rc_lost = main([str(_lf)])
            # ⛔ AND NO GOLD STAR. Asserting only the finding let `known & keys` -> `known`
            # through: the entry is reported lost AND congratulated in the same run.
            case("a ratcheted entry whose parameter is no longer examined is a finding",
                 (_rc_lost, "NO LONGER EXAMINED" in _eo.getvalue(),
                  "now varies" in _eo.getvalue()), (1, True, False))
            # ...and one that IS still examined and now varies is a gold star, not a finding.
            _lf2 = pathlib.Path(_lt) / "paid.py"
            _lf2.write_text(_LOST.replace("audit(1), 1)\n    case(\"y\", audit(1)", "audit(1), 1)\n    case(\"y\", audit(2)"))
            KNOWN_UNVARIED = {"paid.py": ("audit.cutoff",)}
            EXAMINED_KEYS = {"paid.py": ("audit.cutoff",)}
            _po2 = io.StringIO()
            with contextlib.redirect_stdout(_po2):
                _rc_paid = main([str(_lf2)])
            case("...while one that started varying is debt paid, not a finding",
                 (_rc_paid, "now varies" in _po2.getvalue()), (0, True))
    finally:
        KNOWN_UNVARIED, EXAMINED_KEYS = _svK, _svF

    # ⟳ r8 L1 — a `/` shifts every positional mapping, so arguments land on the WRONG parameter.
    _PO = '''
def f(a, /, b):
    return a

def _self_test():
    case("x", f(1, 2), 1)
    case("y", f(1, 3), 1)
'''
    _f_p, _k_p = analyse(_PO, "t.py")
    case("a positional-only parameter is matched to its own name, not its neighbour's",
         (sorted(_k_p), [x.split("`")[1] for x in _f_p]), (["f.a", "f.b"], ["f(a=…)"]))

    # ⟳ r8 H2 — an exemption is an excuse about ONE file.
    _SH = '''
def run_suite_parts(d, name):
    return d

def _self_test():
    case("x", run_suite_parts(TMP, "a"), TMP)
    case("y", run_suite_parts(TMP, "b"), TMP)
'''
    case("an exemption is scoped to its file and does not silence another",
         [x.split("`")[1] for x in analyse(_SH, "other.py",
                                           exempt={"t.py:run_suite_parts.d": "elsewhere"})[0]],
         ["run_suite_parts(d=…)"])
    # ⛔ SCOPED DEADNESS: the exemption names a.py, where the parameter VARIES (so the exemption
    # is dead), while b.py has the same `function.parameter` unvaried. Judged against every file,
    # b.py's finding would keep a.py's exemption alive — an excuse kept by a different script's
    # debt. Only the scoped form can tell them apart.
    _A = DEFAULTED.replace("g(1)", "g(1, b=7)")          # b varies -> no finding here
    _B = DEFAULTED.replace("g(2, b=3)", "g(2, b=3)\n    case(\"z\", g(4, b=3), None)")
    _sv3 = dict(EXEMPT)
    try:
        EXEMPT = {"a.py:g.b": "claims b needs no variation in a.py"}
        # b.py must REPORT `g.b`, or both arms agree and the case sees nothing. DEFAULTED has
        # b varying; stripping the second call site makes it constant.
        _Bc = "def g(a, b=None):\n    return None\n\ndef _self_test():\n    case(\"x\", g(1, b=3), None)\n    case(\"y\", g(2, b=3), None)\n"
        case("an exemption is judged only against the file it names",
             len(dead_exemptions([(_A, "a.py"), (_Bc, "b.py")])), 1)
    finally:
        EXEMPT = _sv3

    # ⛔ `*args` AND `**kwargs` ARE PARAMETERS — r9, Codex B1. Omitting them made a whole
    # function INVISIBLE: `def target(*items)` examined zero parameters and the gate passed.
    _STAR = '''
def target(*items, **options):
    return items

def _self_test():
    case("a", target(1, mode="x"), None)
    case("b", target(1, mode="x"), None)
'''
    _fS2, _kS2 = analyse(_STAR, "t.py", exempt={})
    case("a *args parameter is examined, not invisible",
         (sorted(_kS2), sorted(x.split("`")[1] for x in _fS2)),
         (["target.items", "target.options"], ["target(items=…)", "target(options=…)"]))
    # ...and ONE call site cannot vary: `target(1, 2)` is one value, not two.
    _ONE_CALL = _STAR.replace('target(1, mode="x"), None)\n    case("b", target(1, mode="x")',
                              'target(1, 2, mode="x"), None)\n    case("b", target(1, 2, mode="x")')
    case("...and several values at ONE call site are one value, not several",
         sorted(x.split("`")[1] for x in analyse(_ONE_CALL, "t.py", exempt={})[0]),
         ["target(items=…)", "target(options=…)"])
    # ⛔ A KEY MUST NAME A FORMAL PARAMETER — r9 L1 / Codex's mis-key. `target(mode=1)` against
    # `def target(**options)` recorded `target.mode`, which is not a parameter of anything.
    _KWA = '''
def target(**options):
    return options

def _self_test():
    case("a", target(mode=1), None)
    case("b", target(mode=2), None)
'''
    case("an unrecognised keyword is attributed to the **kwargs parameter, not to itself",
         sorted(analyse(_KWA, "t.py", exempt={})[1]), ["target.options"])

    # ⛔ AN EXEMPT-AND-RATCHETED KEY IS NOT DEBT PAID — r9 M1, the third cause of "no finding".
    _svM = dict(EXEMPT); _svK2 = dict(KNOWN_UNVARIED); _svE2 = dict(EXAMINED_KEYS)
    try:
        with tempfile.TemporaryDirectory() as _mt:
            _mf = pathlib.Path(_mt) / "exempt-and-ratcheted.py"
            _mf.write_text(SRC)                       # progress_line.done/total are unvaried
            EXEMPT = {"exempt-and-ratcheted.py:progress_line.done": "excused here"}
            KNOWN_UNVARIED = {"exempt-and-ratcheted.py": ("progress_line.done",)}
            EXAMINED_KEYS = {"exempt-and-ratcheted.py": ("progress_line.done",
                                                         "progress_line.total",
                                                         "progress_line.label")}
            _mo = io.StringIO()
            with contextlib.redirect_stdout(_mo), contextlib.redirect_stderr(io.StringIO()):
                main([str(_mf)])
            case("an exempt key that is also ratcheted earns no false gold star",
                 "now varies" in _mo.getvalue(), False)
    finally:
        EXEMPT, KNOWN_UNVARIED, EXAMINED_KEYS = _svM, _svK2, _svE2

    # ⛔ A CALL THAT NEVER RUNS IS NOT COVERAGE — r10, Codex. `ast.walk` reaches every call in
    # the source; two of them inside `if False:` counted as variation for a parameter that is
    # called zero times.
    _DEAD = '''
def target(a):
    return a

def _self_test():
    if False:
        case("x", target(1), 1)
        case("y", target(2), 2)
'''
    case("calls inside a statically dead branch are not coverage",
         (sorted(analyse(_DEAD, "t.py", exempt={})[1]), analyse(_DEAD, "t.py", exempt={})[0]),
         ([], []))
    # ...and `if TYPE_CHECKING:` is the one that arises by accident: ordinary in typed code, and
    # Codex's construction had a DIFFERENT runtime signature while preserving the key set.
    _TC = '''
from typing import TYPE_CHECKING

def target(a):
    return a

def _self_test():
    if TYPE_CHECKING:
        case("x", target(1, 2), 1)
        case("y", target(3, 4), 3)
'''
    case("...and a TYPE_CHECKING block is dead for the same reason",
         sorted(analyse(_TC, "t.py", exempt={})[1]), [])
    # ⚠ AND A LIVE BRANCH IS STILL LIVE. Skipping too much is the other way to be wrong, and it
    # would be silent: coverage would simply stop being counted.
    _LIVE = _DEAD.replace("if False:", "if True:")
    case("...while a live branch still counts",
         sorted(analyse(_LIVE, "t.py", exempt={})[1]), ["target.a"])

    # ⛔ THE PIN'S DIRECTION — r10 B1. `pinned - keys` -> `keys - pinned` survived the ENTIRE
    # suite while deletion of the same line was killed three ways: the only case beside it
    # asserted `rc == 1`, and an rc cannot see a transposition. Live harm, measured: privatising
    # `check_file` in check-handoff-path.py went rc=1 -> rc=0 with the headline falling 402 ->
    # 401 and the guard reporting OK — r7 H1's count defect and r8 B1's deleted-subject defect,
    # both restored through the one line that replaced them.
    # ⭐ The sibling loop eight lines up IS direction-anchored, because it accumulated cases over
    # two rounds. This one arrived with one rc-only case. A NEW LINE INHERITS THE RULE AND NOT
    # THE CASES. The pair below is asymmetric on purpose: a key LEAVING is a finding, a key
    # ARRIVING is free, and no single transposition can satisfy both.
    _svP = dict(EXAMINED_KEYS)
    try:
        with tempfile.TemporaryDirectory() as _pt:
            _pf = pathlib.Path(_pt) / "pindir.py"
            _pf.write_text(SRC)                     # examines progress_line.{done,total,label}
            EXAMINED_KEYS = {"pindir.py": ("progress_line.done", "progress_line.total",
                                           "progress_line.label", "progress_line.gone")}
            _po3 = io.StringIO()
            with contextlib.redirect_stdout(_po3), contextlib.redirect_stderr(io.StringIO()):
                _rc_p1 = main([str(_pf)])
            case("a pinned key that is no longer examined names itself",
                 (_rc_p1, "`progress_line.gone` was examined and is NOT any more"
                          in _po3.getvalue()), (1, True))
            # ...and coverage GROWING is free. Under a transposition this is where it fails.
            EXAMINED_KEYS = {"pindir.py": ("progress_line.done",)}
            _po4 = io.StringIO()
            with contextlib.redirect_stdout(_po4), contextlib.redirect_stderr(io.StringIO()):
                _rc_p2 = main([str(_pf)])
            case("...while a key the pin does not mention is not a finding",
                 "was examined and is NOT any more" in _po4.getvalue(), False)
    finally:
        EXAMINED_KEYS = _svP

    # ⛔ AND THE STARRED PARAMETERS' VALUES, not only their keys — r10 H1. The key-producing half
    # was killed three ways and the VALUE-producing half zero: dropping the collected arguments
    # made every starred parameter permanently unvaried, which is a false finding forever.
    _VARY = '''
def target(*items, **options):
    return items

def _self_test():
    case("a", target(1, mode="x"), None)
    case("b", target(2, mode="y"), None)
'''
    case("a starred parameter given DIFFERENT values at two sites is varied",
         [x.split("`")[1] for x in analyse(_VARY, "t.py", exempt={})[0]], [])

    # ⛔ THE SUITE'S CONTINUATION IS THE SUITE — r10 M1. Two real files routed their whole suite
    # through a module-level private helper and examined ZERO of their 39 public functions, both
    # pinned at `()` — a pin that could not notice its own suite being deleted.
    _ROUTED = '''
def target(a, b):
    return a

def _body():
    def helper(q):
        return q
    helper(1); helper(1)
    case("x", target(1, 2), 1)
    case("y", target(3, 4), 3)

def _self_test():
    _body()
'''
    case("a suite that routes through a private helper is still the suite",
         sorted(analyse(_ROUTED, "t.py", exempt={})[1]), ["target.a", "target.b"])
    # ...and the helper itself is not a SUBJECT: `_`-names are plumbing (r8 M1), so widening what
    # is EXAMINED must not widen what is AUDITED.
    # ⚠ ...AND A FUNCTION DEFINED INSIDE THAT HELPER IS PLUMBING TOO. `inner` is what excludes
    # it; widening the scope must widen what is EXAMINED without widening what is AUDITED, and
    # `helper` is the only thing that can tell those two apart.
    case("...and a function defined inside that helper is not audited",
         [x for x in sorted(analyse(_ROUTED, "t.py", exempt={})[1]) if x.startswith("helper")], [])
    # ⛔ AND AN UNPACKED CALL SITE CANNOT BE MATCHED BY INDEX — r10 L2. `audit(*P)` bound P to the
    # FIRST parameter and erased the rest; an honest empty answer beats a confident wrong one.
    _STARCALL = '''
def audit(cutoff, docs):
    return cutoff

def _self_test():
    case("a", audit(*P1, 5), None)
    case("b", audit(*P2, 5), None)
'''
    case("an unpacked call site attributes nothing rather than attributing wrongly",
         sorted(analyse(_STARCALL, "t.py", exempt={})[1]), [])

    # ⛔ THE MESSAGE NAMES THE FILE AND THE REMEDY, and it did not until 2026-09-11. This case
    # asserted a bare equality, so the first person to add a script to this repo got
    # `got False want True` — no filename, no command, no clue which direction the mismatch ran.
    # PR #289's handoff predicted the cost would be paid one day and said *"if the first person to
    # hit it finds it obstructive, the fix is the message, not the rule"*. I was that person, on
    # this branch, and it was obstructive, so the message is fixed rather than the rule relaxed.
    def _pin_gap() -> str:
        have, want = set(EXAMINED_KEYS), {f.name for f in _pop}
        bits = []
        if want - have:
            bits.append(f"discovered but NOT pinned: {sorted(want - have)} — add each to "
                        f"EXAMINED_KEYS (run this file's `analyse()` on it to get its key set)")
        if have - want:
            bits.append(f"pinned but NOT discovered: {sorted(have - want)} — the file was deleted "
                        f"or renamed; retire the entry and say why")
        return "; ".join(bits)

    case("every discovered file has a pinned key set, and vice versa",
         _pin_gap(), "")
    case("...and every ratcheted file is one discovery returns",
         sorted(set(KNOWN_UNVARIED) - {f.name for f in _pop}), [])
    # ⚠ A SECOND ROOT, because this guard's own rule asked for one: `population(root=…)` had a
    # single call site until now. A tree with no `scripts/` yields nothing — which is also the
    # shape that must trip the population floor rather than read as a clean repo.
    with tempfile.TemporaryDirectory() as _er:
        case("discovery over a tree with no scripts/ finds nothing",
             population(pathlib.Path(_er)), [])
    case("...and every exemption carries a non-empty reason",
         all(isinstance(v, str) and v.strip() for v in EXEMPT.values()), True)
    case("...and every exemption names a function and a parameter",
         all(len(k.split(":")) == 2 and len(k.split(":")[1].split(".")) == 2
             for k in EXEMPT), True)

    # The real subject, read from disk — the guard must be able to run on what it ships for.
    root = pathlib.Path(__file__).resolve().parent.parent
    live = root / "scripts" / "check-plan-code.py"
    # ⚠ UNCONDITIONAL. These were guarded by `if live.is_file()`, so the case COUNT varied with
    # the state of the world — and a suite whose count moves cannot be ratcheted. The existence
    # of the file is its own case; the reads below assume it and fail loudly if wrong.
    case("the declared population exists on disk", live.is_file(), True)
    f11, n11 = analyse(live.read_text() if live.is_file() else "", live.name)
    case("...and reading it examines a non-zero number of parameters", len(n11) > 0, True)
    case("...and it reports no CANNOT RUN on the live file",
         any(x.startswith("CANNOT RUN") for x in f11), False)

    case("main() refuses an unreadable population with rc 2",
         main(["/nonexistent/nope.py"]), 2)

    print(f"\n{ok}/{ok + fail} passed")
    # ⛔ THE DECLARED NUMBER IS READ, NOT REPEATED — and this line used to hold a SECOND copy of
    # it (`!= 60`, plus "the docstring declares 60" in the message), which is the same
    # two-copies-of-one-number defect the drift check exists to report. Adding four cases moved
    # the docstring and left this at 60, so the check reported drift against its own stale twin.
    # `__doc__` is the one owner; if it cannot be read that is CANNOT RUN, never a pass.
    import re as _re
    _m = _re.search(r"--self-test\s+#\s*(\d+)\s+cases", __doc__ or "")
    if _m is None:
        print("  CANNOT RUN — this file's docstring no longer declares a case count, so the "
              "suite size is unverifiable. Treat this as NOT CHECKED.")
        return 2
    _declared = int(_m.group(1))
    if ok + fail != _declared:
        print(f"  [DRIFT] the docstring declares {_declared} cases; the suite ran {ok + fail}")
        return 1
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
