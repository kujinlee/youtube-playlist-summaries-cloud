#!/usr/bin/env python3
"""Assemble, judge and land a BATCH of ready pull requests under ONE full mutation sweep (backlog #534).

    python3 scripts/batch-ci.py                          # = `plan`: assemble, print, push nothing
    python3 scripts/batch-ci.py plan [--exclude 12,40]   # leave PRs out (an ejected culprit, a bisection)
    python3 scripts/batch-ci.py plan --push              # push batch/<UTC yyyymmdd-hhmm>: CI runs the FULL sweep
    python3 scripts/batch-ci.py status batch/20261106-1820          # green? on red, which PR to eject
    python3 scripts/batch-ci.py land batch/20261106-1820            # DRY RUN: the merge plan
    python3 scripts/batch-ci.py land batch/20261106-1820 --land     # squash-merge each member, in order
    python3 scripts/batch-ci.py --self-test              # 269 cases

    0 = assembled / green / landed   1 = red, or a land STOPPED   2 = CANNOT RUN (treat as NOT RUN)

WHY THIS EXISTS. A pull request's CI sweeps only the manifests its diff selects (backlog #330, #533), so a
defect that only ANOTHER manifest's suite catches is seen only by a full sweep, which ran only after merge, on
master. This runs the full sweep BEFORE the merges, once for many PRs: the owner's design of 2026-11-06 18:20.

  1. `plan` starts at origin/master and merges each READY PR head one by one, in a temporary worktree on no branch,
     PR number ascending — except that a PR whose READY rests on exact-tree loosening answers (backlog #508,
     `answer_records`) goes first and is admitted only if it merges with NO conflict (see THE LANDING REFRESH). READY = open, not a draft, its own CI green (`select`), AND `check-merge-ready.py --pr N`,
     run at the PR's head, admits it (`merge_ready_admits`): READY, or NOT READY only because it conflicts with
     master. A PR the house rule HOLDS (a deploy, a loosened gate, `NO-REVIEW:`, app code with no local tests) is
     never batched. A conflict in an APPEND-ONLY file (`UNION_FILES`) is resolved here, once, keeping each side's
     added rows, entries and records whole; a conflict anywhere else EJECTS that PR (its merge is aborted, the
     reason printed, the rest go on). Every merge step, clean or resolved, must then pass `postcondition`, a
     WHOLE-FILE check of each union file both sides changed; a violation EJECTS the PR too (batch-ci r3).
  2. `--push` pushes the result to GitHub as `batch/<UTC yyyymmdd-hhmm>`, a branch that is never made here. Its
     `push: batch/**` triggers run CI (the FULL sweep plus the ordinary suite, with fail-fast shards: a batch needs a
     verdict, not an inventory) and Schema gates.
  3. `status` reads the LATEST run of each workflow at the tip. RED only when a job in it FAILED; cancelled,
     skipped, stale or still running is NO VERDICT (re-run, never eject), and so is a FIRST red whose log names
     no failing mutation or control (`first_red`: re-run the failed jobs once). On red, the ONE member whose diff
     touches the failing manifest or its target, or REACHES that target by the sweep harness's own rule
     (`check-plan-code.select_manifests`, `reached`), is EJECTED; when
     no single member does, the batch is BISECTED by dropping one PR at a time, newest first. Either way the next
     step is `plan --push --exclude N`. A fixed culprit rejoins the NEXT batch, never a solo sweep.
  4. `land --land` needs the latest run of EVERY workflow at the tip green. For each member, in batch order, it
     re-runs `check-merge-ready` at the head about to merge (STOP unless READY), re-reads the PR's base and head,
     re-fetches master and STOPS if it moved from the master already validated, PREDICTS GitHub's squash with
     `git merge-tree --write-tree` and STOPS unless it is the batch's tree for that step, and only then merges
     with `--match-head-commit`. After EACH merge it asserts origin/master's tree is the batch's. The race left:
     `gh pr merge` has no base-SHA guard, so a merge by someone else in the seconds between the fetch and the
     squash is caught only by that assertion, after the fact, and STOPS LOUDLY.
     What a green batch did NOT test is printed by `land` (`COVERAGE`): test:integration and test:e2e.

⛔ THE LANDING REFRESH, which the design did not settle (decided here, 2026-11-06). Nearly every PR appends a
row to `docs/backlog.md` and an entry to `docs/dashboard-entries.md`, so after the first member lands GitHub
sees the second as CONFLICTING (DIRTY) and refuses to squash it. The batch already resolved that conflict, so
`land` re-creates the same resolution as a merge commit ON TOP OF the PR head (parents: the batch's head, then
origin/master), asserts its tree IS the batch's tree for that step, pushes it to the PR branch and STOPS: the
PR's required checks must pass on the new head. Re-running `land --land` accepts exactly that commit (first
parent = the batch's head, tree = the batch's step tree) in place of the batch's head, and nothing else.
Just before that push `land` gives up its CI capacity reservation and asks for a new one (backlog #836): the first may
have expired during check-merge-ready. Refused, it pushes nothing and STOPS; re-run `land --land` when there is room.
⟳ batch-ci r2 (R2-F3): a member whose READY rests on `loosening_answers` (backlog #508) is NEVER refreshed: those
answers count only on the exact tree reviewed, so a refresh would void them and HOLD the member for good, after its
branch was rewritten. `plan` puts such members first and ejects one that conflicts ("needs re-review after the
master merge"); `land` STOPS before pushing if one is DIRTY anyway. Backlog #544 would make the refresh safe.

NO-CALLER: the owner (or an agent for the owner) runs this between pull-request CI and merging. CI cannot call
it: it reads CI's verdicts, and `land` merges pull requests, which CI must never do on its own.
"""

from __future__ import annotations

import argparse
import collections
import dataclasses
import datetime as dt
import difflib
import itertools
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "master"
REMOTE_BASE = "refs/remotes/origin/master"
BRANCH_PREFIX = "batch/"

# The append-only files whose conflicts this resolves, and HOW. Measured over the last 80 commits on master
# (2026-11-06): `dashboard-entries.md` was touched by 73, `backlog.md` by 72, the decision log by 51 and
# `goal-threads.md` by 34; the next file was touched by 47, `check-plan-code.py`, and it is code. A conflict
# in any file NOT listed here ejects the PR.
#   rows    — `| N | …` table rows keyed by N; a row changed on BOTH sides is refused (the coordinator's rule)
#   blocks  — additions only, kept WHOLE: each side's added lines are split into blocks at `## ` headings, and a
#             block of theirs is dropped only when ours added the IDENTICAL block. No single line is ever dropped.
#   records — additions only, one record per line (JSON lines): a line of theirs that ours added too lands once
#   Under every policy, a line present at the merge base must survive on both sides, else the PR is refused.
# ⟳ batch-ci r3 → Phase 6 (docs/reviews/architecture-review-2026-11-07-batch-ci-docs-union.md): the resolvers only
# PROPOSE. Whether a merged union file is right is decided by `postcondition` over the WHOLE file, on every merge
# step, clean or conflicted (git itself can misplace a line with no conflict: R3-F1-CLEAN); a violation ejects.
# ⟳ batch-ci r1 (C4, R1-F2): a per-LINE dedupe fused two same-day dashboard entries — both carry `## <date>` and
# `<!--tech-->`, so the second lost its heading and its marker. Lines are records only in the decision log
# and the sweep-growth ledger (`scripts/sweep-growth.jsonl`, backlog #755).
# `docs/goal-threads.md` is `## GOAL` blocks holding one thread per `- ` line: two PRs appending different
# threads to one goal keep both; the same thread line added by both is one identical block and lands once.
#   tree    — `docs/features.md` (goal node tree S3 Task 16, Phase 6 review 2026-11-24-batch-ci-tree): resolved
#             exactly as `blocks`, and JUDGED by P8 — the merged tree is the three-way merge of the three trees,
#             attribute by attribute, as the tree's ONE parser (`FEATURES_PARSER`) reads them. Its entry is kept
#             for that JUDGE, not for its conflict count: a CLEAN merge can re-parent a node, and only P8 sees it.
UNION_FILES = {
    "docs/backlog.md": "rows",
    "docs/dashboard-entries.md": "blocks",
    "docs/reviews/decision-scheme/decision-log.jsonl": "records",
    "docs/goal-threads.md": "blocks",
    "docs/features.md": "tree",
    # ⟳ 2026-11-28, backlog #755 (r1, Claude m3): the sweep-growth ledger is append-only JSON lines, and every PR
    # that grows the mutation sweep appends a row at its end, so two such PRs in one batch conflict there.
    # ⚠ r3 (Claude R3-3): the SAME row appended by two PRs is not fused — `postcondition` P1 ejects the second (PC10b).
    "scripts/sweep-growth.jsonl": "records",
}

# ⟳ batch-ci r1 (R1-F6): EVERY workflow a `batch/**` push runs. `land` needs the LATEST run of each, at the tip,
# to be green; `status` reads each. `test:integration` and `test:e2e` are in no workflow, so no batch tests them.
WORKFLOWS = ("CI", "Schema gates")
# A run counts as RED only when it FAILED and a job in it failed (`classify`); every other ending is NO VERDICT.
RED_RUNS = ("failure", "timed_out")
SWEEP_AGGREGATE = "mutation-sweep-complete"     # fails whenever a shard did not succeed: it measures nothing itself
# backlog #1021 r1 C1-M1: `verify` is an AGGREGATE of its halves (every `verify-*` job; gates-for-pr.py `split_problems`
# refuses a `verify-*` job the aggregate does not need). Under `if: always()` it FAILS after a half that timed out (read
# as cancelled), so its failure is derivative — like SWEEP_AGGREGATE's — WHEN a half did not succeed. When every half
# succeeded its red is its own (a shape problem `--results` found) and it stays a failed job.
VERIFY_AGGREGATE = "verify"

# ⟳ batch-ci r1 (R1-F1): the house rule's verdict, read per member. Run AT THE PR'S HEAD in a temporary worktree,
# because it compares the PR head to the local HEAD and refuses a different one.
MERGE_READY = "scripts/check-merge-ready.py"
READY_TIMEOUT = 600                             # seconds; a check that runs longer is CANNOT RUN, never a pass
READY_LINE = re.compile(r"^\s+\S+\s+(?P<name>\S.*?)\s+rc=(?P<rc>\d)\s+(?P<note>.*)$")
# The ONE not-ready reason a batch answers itself: a conflict with master. The batch either resolves it (an
# append-only file) or ejects the PR, and `land` re-creates the resolution as a refresh the PR's CI then checks.
ANSWERED_BY_BATCH = "mergeStateStatus is DIRTY"
# ⟳ batch-ci r2 (R2-F3): where `check-merge-ready.review_answers` reads a review's `loosening_answers` (backlog #508).
# An answer counts only on the EXACT tree that round reviewed, so a landing refresh (a merge of master pushed to the
# branch) voids it, and the member is then HELD for good. A member whose diff carries such a record is never
# refreshed: `plan` puts it first and admits it only if it merges with no conflict; `land` refuses to refresh one.
# ⚠ backlog #544 will bind each answer to the flagged FILE's blob instead of the whole tree. Then a refresh that
# leaves the flagged files alone keeps the answers, and this rule can be relaxed. Must equal check-merge-ready's.
VERDICT_DIR = "docs/reviews/verdicts/"
# ⟳ batch-ci r2 (R2-F5): GitHub computes mergeability lazily; right after a squash a PR may read UNKNOWN. `land`
# re-reads it this many times, this many seconds apart, and then STOPS rather than guess DIRTY or not.
MERGEABILITY_POLLS = 4
MERGEABILITY_WAIT = 3

# ⟳ batch-ci r2 (R2-F2): what a member's diff REACHES is decided by the sweep harness's own rule,
# `check-plan-code.select_manifests` — the one the pull-request sweep uses to pick its manifests — never by a second
# copy here. Round 1's own import closure missed hook scripts, workflow files, `import a, b`, `import_module` and
# data files, and each miss EJECTED an innocent member. Loaded from beside this file.
SELECTOR = "check-plan-code.py"
# The tree's ONE parser (ADR-0016), loaded from beside this file: P8 asks it what `docs/features.md` MEANS and has
# no heading pattern or parent rule of its own. A quoted literal, so the sweep selector picks this script's
# manifest when that parser changes.
FEATURES_PARSER = "check-features.py"
# ⟳ backlog #811 Task 7: the CI capacity gate. The hook reads a `batch-ci.py` invocation as no start (its Task 3
# row 30), so this script asks for itself: once before the batch push; and once at the start of a landing for its one
# possible refresh push, renewed just before that push (backlog #836). `gh pr merge` itself is never gated. The gate's
# rc is the cause
# (0 admitted, 1 refused, anything else CANNOT RUN); its text is only printed. Its path is built from the root,
# never the cwd; ALLOW_CI_OVER_CAPACITY=1 reaches it through the environment. A quoted literal, so the sweep
# selector picks this script's manifest when the gate changes.
GATE = "ci-capacity.py"
GATE_ID = re.compile(r"[0-9a-f]{16}")             # the reservation id an admitted `--ask` prints on a line of its own
# T7 round-1 fold (R1-CX-M1): the ONE admit that prints no id — the override admitting a CANNOT RUN, which reserves
# nothing. The gate's `_cannot` prints it; a case runs the real gate through `_ask`, so a change there is red here.
GATE_NO_RESERVATION = "ci-capacity: admitted because ALLOW_CI_OVER_CAPACITY=1 was used; no reservation was written"
# backlog #836: what the gate's `--release` says (rc 1) of a reservation that ended. A case runs the real gate.
GATE_GONE = "no live reservation has the id"

# A ready PR's own CI: every check it reported is green, and these reported at all. They are the three
# `required_status_checks` contexts on master (read with `gh api …/branches/master/protection`, 2026-11-06);
# a check that has not reported yet is not a pass, so its ABSENCE is not ready.
REQUIRED_CHECKS = ("verify", "schema-gates", "mutation-sweep-complete")
GOOD_CONCLUSIONS = ("SUCCESS", "NEUTRAL", "SKIPPED")
ROW = re.compile(r"^\| (\d+) \|")
SECTION = re.compile(r"^#{1,2} ")                # a section heading: the postcondition's P4 (and the prefix cut)
MEMBER = re.compile(r"^batch-ci: merge PR #(\d+) at ([0-9a-f]{40})$")
SWEEP_JOB = re.compile(r"^mutation-sweep\b")
# A line `check-plan-code.failing_cases` quotes from a red suite: an indent, then `> `. A job log puts the job, the step
# and a time in front of it.
QUOTED_LINE = re.compile(r"(?:[^\t]*\t[^\t]*\t)?(?:\d{4}-\d\d-\d\dT[\d:.]+Z )? +> ")


class Refuse(Exception):
    """A conflict this script will not resolve: the PR is ejected, with this as the reason."""


class CannotRun(Exception):
    pass


# ── THE RULES, pure ───────────────────────────────────────────────────────────────────────────
def batch_name(now: dt.datetime) -> str:
    """`batch/<UTC yyyymmdd-hhmm>`. PURE. An aware time in any zone is converted, never used as is."""
    return BRANCH_PREFIX + now.astimezone(dt.timezone.utc).strftime("%Y%m%d-%H%M")


def _few(names: list[str], k: int = 3) -> str:
    names = sorted(names)
    return ", ".join(names[:k]) + (f" (+{len(names) - k} more)" if len(names) > k else "")


def pr_ci_green(rollup: list) -> tuple[bool, str]:
    """Is a PR's OWN CI green? PURE. Every reported check passed and every REQUIRED_CHECKS name reported.

    ⚠ Fails toward NOT READY: a pending check, an empty rollup, or a required check that never reported is not
    green. A re-run that left an older failed run in the rollup also reads as not green — a false NOT READY costs
    one batch's wait, a false READY costs a full sweep spent on a PR its own CI had not passed.
    """
    if not rollup:
        return False, "no checks reported"
    names, pending, bad = set(), [], []
    for c in rollup:
        name = c.get("name") or c.get("context") or "?"
        names.add(name)
        if c.get("__typename") == "StatusContext":
            state = c.get("state")
            if state != "SUCCESS":
                (pending if state in ("PENDING", "EXPECTED") else bad).append(name)
        elif c.get("status") != "COMPLETED":
            pending.append(name)
        elif c.get("conclusion") not in GOOD_CONCLUSIONS:
            bad.append(name)
    if bad:
        return False, "failing: " + _few(bad)
    if pending:
        return False, "still running: " + _few(pending)
    missing = [r for r in REQUIRED_CHECKS if r not in names]
    if missing:
        return False, ", ".join(missing) + " has not reported"
    return True, f"{len(rollup)} check(s) green"


def select(prs: list[dict], exclude: set[int]) -> tuple[list[dict], list[tuple[int, str]]]:
    """The READY PRs in batch order (number ascending), and every other PR with why. PURE.

    READY = open, not a draft, based on master, from this repository (`land` may have to push a refresh to its
    branch, which a fork's is not), not `--exclude`d, and its own PR CI green (`pr_ci_green`). `plan` then asks
    `check-merge-ready` of each (`merge_ready_admits`); this is the cheap first filter.
    """
    ready, skipped = [], []
    for p in sorted(prs, key=lambda p: p["number"]):
        n = p["number"]
        if n in exclude:
            why = "excluded on the command line"
        elif p.get("state", "OPEN") != "OPEN":
            why = f"state is {p.get('state')}"
        elif p.get("isDraft"):
            why = "a draft"
        elif p.get("baseRefName") != BASE:
            why = f"based on {p.get('baseRefName')}, not {BASE}"
        elif p.get("isCrossRepository"):
            why = "from a fork: a landing refresh could not be pushed to its branch"
        else:
            green, note = pr_ci_green(p.get("statusCheckRollup") or [])
            why = None if green else f"its own CI is not green ({note})"
        if why is None:
            ready.append(p)
        else:
            skipped.append((n, why))
    return ready, skipped


def parse_conflicts(text: str) -> list[tuple]:
    """Split a diff3-marked file into ("ok", lines) and ("conflict", ours, base, theirs). PURE.

    ⛔ A conflict with no `|||||||` base section is REFUSED: without the base, an edit cannot be told from an
    addition, and a row union over that guess is how a row gets duplicated or an edit lost.
    """
    segs: list[tuple] = []
    buf: list[str] = []
    state, o, b, t = None, [], [], []
    for line in text.split("\n"):
        if state is None:
            if line.startswith("<<<<<<<"):
                segs.append(("ok", buf))
                buf, o, b, t, state = [], [], [], [], "o"
            else:
                buf.append(line)
        elif state == "o":
            if line.startswith("|||||||"):
                state = "b"
            elif line == "=======" or line.startswith("<<<<<<<"):
                raise Refuse("a conflict with no base section (diff3) cannot be resolved by union")
            else:
                o.append(line)
        elif state == "b":
            if line == "=======":
                state = "t"
            else:
                b.append(line)
        else:
            if line.startswith(">>>>>>>"):
                segs.append(("conflict", o, b, t))
                state = None
            elif line.startswith(("<<<<<<<", "|||||||")):
                raise Refuse("a nested conflict marker")
            else:
                t.append(line)
    if state is not None:
        raise Refuse("an unterminated conflict")
    segs.append(("ok", buf))
    return segs


def _rows(lines: list[str], side: str) -> dict[int, str]:
    out: dict[int, str] = {}
    for line in lines:
        m = ROW.match(line)
        if not m:
            raise Refuse(f"a line that is not a table row in a backlog conflict ({side}): {_cut(line, 60)!r}")
        k = int(m.group(1))
        if k in out:
            raise Refuse(f"backlog row {k} appears twice on {side}")
        out[k] = line
    return out


def _added(side: list[str], base: list[str], name: str) -> list[str]:
    need = collections.Counter(base)
    added = []
    for line in side:
        if need[line] > 0:
            need[line] -= 1
        else:
            added.append(line)
    if +need:
        raise Refuse(f"a line present at the merge base was edited or deleted on {name}: "
                     f"{_cut(next(iter(+need)), 60)!r}")
    return added


def resolve_hunk(policy: str, ours: list[str], base: list[str], theirs: list[str]) -> list[str]:
    """One conflict hunk, resolved under the file's policy, or Refuse. PURE.

    rows    — the coordinator's rule (`merge2.py`, 2026-11-06), made per row: a row changed on ONE side takes
              that side, a row changed on BOTH is refused; the result is in row order.
    blocks  — additions only: ours, then every block theirs added that ours did not add IDENTICALLY, verbatim; a
              heading-led block gets a blank line before it so two entries never fuse under one header.
    records — additions only: ours, then every line theirs added that ours did not add.
    tree    — exactly `blocks`; `postcondition` P8 judges the tree it makes.
    """
    if policy == "rows":
        o, b, t = _rows(ours, "ours"), _rows(base, "the base"), _rows(theirs, "theirs")
        out = []
        for k in sorted(set(o) | set(b) | set(t)):
            ov, bv, tv = o.get(k), b.get(k), t.get(k)
            if ov == tv:
                v = ov
            elif ov == bv:
                v = tv
            elif tv == bv:
                v = ov
            else:
                raise Refuse(f"backlog row {k} was changed on both sides")
            if v is not None:
                out.append(v)
        return out
    if policy == "records":
        oa = _added(ours, base, "ours")
        ta = [x for x in _added(theirs, base, "theirs") if not (x.strip() and x in oa)]
        if not any(x.strip() for x in ta):
            return list(ours)
        return list(ours) + ta
    if policy in ("blocks", "tree"):
        mine = {_trim(b) for b in _blocks(_added(ours, base, "ours")) if _trim(b)}
        to, tt = _tagged(ours, base, "o"), _tagged(theirs, base, "t")
        keep = [b for b in _blocks([y for y in tt if y[1][0] == "t"], key=lambda y: y[0])
                if not _trim([x for x, _ in b]) or _trim([x for x, _ in b]) not in mine]
        # ⟳ batch-ci r2 (R2-F1): theirs' HEADLESS prefix (added lines before its first `## `) belongs to the
        # section open where the hunk starts. Appended after ours' new `## ` block it would move under OURS'
        # new heading (a product thread filed under a new billing goal), so it goes in BEFORE ours' first
        # heading, ahead of the blank lines that lead it.
        prefix = keep.pop(0) if keep and not keep[0][0][0].startswith("## ") else []
        while prefix and not prefix[-1][0].strip():
            prefix = prefix[:-1]
        at = next((j for j, (x, _) in enumerate(to) if SECTION.match(x)), len(to))
        if prefix and at < len(to):
            while at and not to[at - 1][0].strip():
                at -= 1
        rest = [y for b in keep for y in b]
        if not any(x.strip() for x, _ in prefix + rest):
            return list(ours)
        out = to[:at] + prefix + to[at:]
        if rest and out and out[-1][0].strip() and rest[0][0].startswith("#"):
            out.append(("", ("sep",)))
        out += rest
        # ⟳ batch-ci r3 → Phase 6: whether every line kept its section is NOT judged here, per hunk (r2's `_moved`
        # saw one hunk, and git can misplace a line with no conflict at all: R3-F1). `postcondition` judges the
        # whole file, on every merge step, and a violation ejects the member.
        return [x for x, _ in out]
    raise Refuse(f"unknown policy {policy!r}")


def _tagged(side: list[str], base: list[str], tag: str) -> list[tuple]:
    """Each line of one side with an IDENTITY: ("b", text, k) for the k-th base line of that text it keeps (the
    same identity on both sides), (tag, i) for a line it added. PURE."""
    need, seen, out = collections.Counter(base), collections.Counter(), []
    for i, x in enumerate(side):
        if need[x] > 0:
            need[x] -= 1
            out.append((x, ("b", x, seen[x])))
            seen[x] += 1
        else:
            out.append((x, (tag, i)))
    return out


def _blocks(lines: list, key=lambda x: x) -> list[list]:
    """Added lines split into blocks, each new one starting at a `## ` heading. PURE."""
    out: list[list] = []
    for x in lines:
        if not out or (key(x).startswith("## ") and out[-1]):
            out.append([])
        out[-1].append(x)
    return out


def _trim(block: list[str]) -> tuple:
    """A block without its leading and trailing blank lines: what "identical" compares. PURE."""
    lo, hi = 0, len(block)
    while lo < hi and not block[lo].strip():
        lo += 1
    while hi > lo and not block[hi - 1].strip():
        hi -= 1
    return tuple(block[lo:hi])


def resolve_text(path: str, text: str) -> str:
    """A whole conflicted file, resolved, or Refuse. PURE. Only `UNION_FILES` are ever resolved."""
    policy = UNION_FILES.get(path)
    if policy is None:
        raise Refuse(f"{path} is not an append-only file this script resolves")
    segs = parse_conflicts(text)
    if not any(s[0] == "conflict" for s in segs):
        raise Refuse(f"{path} is unmerged but carries no conflict marker")
    out: list[str] = []
    for s in segs:
        out += s[1] if s[0] == "ok" else resolve_hunk(policy, s[1], s[2], s[3])
    return "\n".join(out)


def _nonblank(text: str) -> list[str]:
    return [x for x in text.split("\n") if x.strip()]


def _match(a: list[str], b: list[str]) -> dict[int, int]:
    """The monotone partial map a-index -> b-index. The algorithm is part of the rule, so verdicts are exact."""
    m: dict[int, int] = {}
    for blk in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(blk.size):
            m[blk.a + k] = blk.b + k
    return m


def _homes(lines: list[str], ident: list) -> list:
    """home[k] = the IDENTITY of the nearest heading at or before line k, None before the first. PURE."""
    cur, out = None, []
    for k, x in enumerate(lines):
        if SECTION.match(x):
            cur = ident[k]
        out.append(cur)
    return out


def _features():
    """`check-features`, loaded once from beside this file — the parser of `docs/features.md`. CannotRun when it
    cannot be loaded: P8 is then unmeasured, never a pass."""
    import importlib.util
    name = "_batch_ci_features"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parent / FEATURES_PARSER)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        try:
            spec.loader.exec_module(mod)
        except BaseException as exc:
            del sys.modules[name]
            raise CannotRun(f"the tree's parser {FEATURES_PARSER} cannot be loaded ({type(exc).__name__}), "
                            f"so a merged docs/features.md cannot be judged") from exc
    return sys.modules[name]


def _tree_map(text: str, parse) -> tuple[dict, list[str]]:
    """{(slug, attribute): value} for every attribute of every node `parse` reads in `text`, except `line` (a
    position, which every addition above a node moves); and the parser's problems, plus one per slug met twice.
    PURE."""
    nodes, problems = parse(text)
    out, bad = {}, list(problems)
    for n in nodes:
        if (n.slug, "slug") in out:
            bad.append(f"node `{n.slug}` appears twice")
            continue
        for k, v in dataclasses.asdict(n).items():
            if k == "line":
                continue
            out[(n.slug, k)] = v
    return out, bad


def _merge3(b, o, t) -> tuple[object, bool]:
    """The value a three-way merge gives one attribute, and whether both sides changed it differently. PURE."""
    if o == t:
        return o, False
    if o != b and t != b:
        return None, True
    return (o if o != b else t), False


def _tree_violations(base: str, ours: str, theirs: str, result: str) -> list[str]:
    """P8 over the FULL four texts: each must parse, and every (slug, attribute) of the result must be the
    three-way merge of the three sides' — a node added or removed is a key missing on a side (None)."""
    parse = _features().parse_features
    maps, bad = {}, []
    for side, text in (("merged", result), ("base", base), ("ours", ours), ("theirs", theirs)):
        maps[side], problems = _tree_map(text, parse)
        if problems:                                # the parser cuts the line it quotes, so the user parts go first
            problems = _tree_map(_no_users(text), parse)[1] or [
                "a line that holds the user part of an address, not shown"]
        bad += [f"P8 the {side} tree does not parse: {p}" for p in problems]
    if bad:
        return bad
    for key in sorted(set().union(*maps.values())):
        b, o, t, r = (maps[s].get(key) for s in ("base", "ours", "theirs", "merged"))
        want, both = _merge3(b, o, t)
        if both:
            bad.append(f"P8 both sides changed {key[0]}.{key[1]}")
        elif r != want:
            bad.append(f"P8 {key[0]}.{key[1]} is {r!r}, and the sides make it {want!r}")
    return bad


def postcondition(base: str, ours: str, theirs: str, result: str, policy: str) -> list[str]:
    """Is `result` a valid union of `ours` and `theirs` over `base`? The violations, each led by its clause id;
    [] = it holds. PURE. Specified in docs/reviews/architecture-review-2026-11-07-batch-ci-docs-union.md §4.

    ⟳ batch-ci r3 → Phase 6 (thrashing r1-r3 in the union): a placement decided per conflict hunk and validated per
    conflict hunk (r2's `_moved`) cannot see a line git misplaced with no conflict (R3-F1, and its clean variant), and
    each round's patch to it drew the next finding. This checks the OUTPUT against definitions independent of how it
    was produced, so a resolver defect can only cost an EJECTION, never a wrong tree.

    Blank lines are outside every clause (§6 bound 1). Each side's lines get an identity from `_match` against the
    base: ("b", i) for base line i it kept, (side, j) for a line it added. The result is attributed to ours first;
    its remaining lines must be exactly theirs' additions, in theirs' order.
      P1  theirs' additions land exactly once, in theirs' order, and nothing else lands
      P2  every line ours added lands
      P3  a base line lands iff BOTH sides kept it (R3-F2: theirs replaced it, so it must be gone)
      P4  every line sits under the very heading INSTANCE it sits under in the side it came from; a base line one
          side re-sectioned (a heading inserted above it) follows that side, and one both re-sectioned is refused
          (R1-F2, R2-F1, R3-F1)
      P6  `rows` only: no backlog row number twice, over the WHOLE result
      P7  no base line changed on BOTH sides (a union cannot decide it)
      P8  `tree` only, over the FULL four texts: each parses by the tree's own parser, and the merged tree is the
          three-way merge of the three trees attribute by attribute (`parent` is one attribute, so a re-parenting,
          a field line under another node's heading, a lost field and a doubled node are ONE comparison). Sibling
          and field-line order are in no attribute, so P8 does not judge them (P1 still fixes theirs' order).
          The parser cannot load -> CannotRun, never a pass
    ⚠ Bound (§6): an identical addition on both sides fails P1, so it EJECTS; a fixed alignment that picks a poor
    match among duplicate texts also ejects — the cost of the rule's blind spots is an ejection, never a pass.
    """
    full_r = _nonblank(result)
    B, O, T, R = _nonblank(base), _nonblank(ours), _nonblank(theirs), full_r
    # THE PREFIX CUT, for speed (the dashboard is ~19,000 lines): drop the prefix all four share, up to but not
    # past its last heading, which stays as the shared context. Every dropped line is a base line both sides kept,
    # present, under the same heading — so no clause can be decided by it.
    n = 0
    while n < min(len(B), len(O), len(T), len(R)) and B[n] == O[n] == T[n] == R[n]:
        n += 1
    cut = max((k for k in range(n) if SECTION.match(B[k])), default=0)
    B, O, T, R = B[cut:], O[cut:], T[cut:], R[cut:]
    bad: list[str] = []
    mo, mt = _match(O, B), _match(T, B)
    oid = [("b", mo[j]) if j in mo else ("o", j) for j in range(len(O))]
    tid = [("b", mt[j]) if j in mt else ("t", j) for j in range(len(T))]
    kept_o, kept_t = set(mo.values()), set(mt.values())
    home_b = dict(zip([("b", i) for i in range(len(B))], _homes(B, [("b", i) for i in range(len(B))])))
    home_o, home_t = dict(zip(oid, _homes(O, oid))), dict(zip(tid, _homes(T, tid)))
    # The attribution of R: to ours first; what is left, in order, to theirs' additions.
    rid: list = [None] * len(R)
    for r, j in _match(R, O).items():
        rid[r] = oid[j]
    rest = [r for r in range(len(R)) if rid[r] is None]
    tadd = [j for j in range(len(T)) if tid[j][0] == "t"]
    want, got = [T[j] for j in tadd], [R[r] for r in rest]
    if want != got:                                                     # P1
        for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, want, got, autojunk=False).get_opcodes():
            if tag in ("delete", "replace"):
                bad += [f"P1 theirs' added line missing or out of order: {_cut(x, 60)!r}" for x in want[i1:i2]]
            if tag in ("insert", "replace"):
                bad += [f"P1 a result line from no side (duplicated, invented, deleted or moved): {_cut(x, 60)!r}"
                        for x in got[j1:j2]]
    for k, j in _match(got, want).items():
        rid[rest[k]] = tid[tadd[j]]
    present = {x for x in rid if x is not None}
    for j in range(len(O)):                                             # P2
        if oid[j][0] == "o" and oid[j] not in present:
            bad.append(f"P2 ours' added line missing: {_cut(O[j], 60)!r}")
    for i in range(len(B)):                                             # P3
        both = i in kept_o and i in kept_t
        if both and ("b", i) not in present:
            bad.append(f"P3 a base line both sides kept is missing: {_cut(B[i], 60)!r}")
        if not both and ("b", i) in present:
            bad.append(f"P3 a base line {'theirs' if i in kept_o else 'ours'} deleted or replaced survives: "
                       f"{_cut(B[i], 60)!r}")
    for r, (ident, h) in enumerate(zip(rid, _homes(R, rid))):           # P4
        if ident is None:
            continue
        if ident[0] == "b":
            h0 = home_b[ident]
            ho, ht = home_o.get(ident, h0), home_t.get(ident, h0)
            if ho != h0 and ht != h0:
                bad.append(f"P4 both sides re-sectioned a base line: {_cut(R[r], 60)!r}")
                continue
            expect = ho if ho != h0 else ht
        else:
            expect = (home_o if ident[0] == "o" else home_t)[ident]
        if h != expect:
            bad.append(f"P4 moved to another section: {_cut(R[r], 60)!r}")
    if policy == "rows":                                                # P6
        nums = collections.Counter(m.group(1) for m in map(ROW.match, full_r) if m)
        bad += [f"P6 backlog row {k} appears {v} times" for k, v in sorted(nums.items()) if v > 1]
    for i in range(len(B)):                                             # P7
        if i not in kept_o and i not in kept_t:
            bad.append(f"P7 a base line changed on both sides: {_cut(B[i], 60)!r}")
    if policy == "tree":                                                # P8
        bad += _tree_violations(base, ours, theirs, result)
    return bad


def merge_message(n: int, sha: str) -> str:
    """The subject of the batch's merge commit for PR n. PURE. `parse_member` reads it back."""
    return f"batch-ci: merge PR #{n} at {sha}"


def parse_member(subject: str, parents: list[str]) -> "tuple[int, str] | None":
    """(PR, head) of a batch merge commit, or None. PURE. The subject's SHA must BE the second parent."""
    m = MEMBER.match(subject)
    if not m or len(parents) != 2 or parents[1] != m.group(2):
        return None
    return int(m.group(1)), m.group(2)


def failures(log: str, entries: list[tuple[str, dict]]) -> list[dict]:
    """The failing mutations and red controls a sweep log names, each with the paths that OWN it. PURE.

    It matches the harness's own report lines (`check-plan-code.py`): `— <name>: ` and `mutation '<name>'` for a
    mutation, `control run of <file> did not` and `CANNOT RUN — <file> is no longer green AFTER` for a file.
    Each is owned by its manifest and its target. A red line naming neither reads as NOTHING here, so the caller
    bisects — it never guesses.
    """
    # ⛔ backlog #495 r1 Codex 5: a `mutation FLAKY — <name>: ` line is GREEN (the harness re-ran a survivor and the
    # re-run killed it), but it matches `— <name>: ` — so it was read as a failure, and attribution EJECTED the PR
    # owning a green mutation beside the one owning the real red. Such lines are dropped before matching.
    log = "\n".join(l for l in log.split("\n") if "mutation FLAKY — " not in l)
    # A quoted line may hold any text, a report line of another file's sweep included, so it is dropped too.
    log = "\n".join(l for l in log.split("\n") if not QUOTED_LINE.match(l))
    found = []
    for mpath, e in entries:
        name, target = e.get("name"), e.get("file")
        if name and (f"— {name}: " in log or f"mutation {name!r}" in log):
            found.append({"what": name, "paths": {mpath} | ({target} if target else set()),
                          "targets": {target} if target else set()})
    targets = sorted({e.get("file") for _, e in entries if e.get("file")})
    for f in targets:
        if f"control run of {f} did not" in log or f"CANNOT RUN — {f} is no longer green AFTER" in log:
            found.append({"what": f, "paths": {f} | {m for m, e in entries if e.get("file") == f}, "targets": {f}})
    return found


def attribute(found: list[dict], diffs: dict[int, set[str]], reach: "dict | None" = None) -> tuple[str, object]:
    """("eject", [PR…]) when every failure is owned by exactly ONE member, else ("bisect", why). PURE.

    A member owns a failure when its diff touches the failure's manifest or target, or when its diff REACHES a
    failing target by the harness's rule (`reach[n]`: `reached`'s answer; None = the whole manifest).
    """
    if not found:
        return "bisect", "no failing mutation could be read from the red shards' logs"

    def reaches(n, f):
        r = (reach or {}).get(n, frozenset())
        return r is None or bool(r & f.get("targets", set()))
    eject = set()
    for f in found:
        owners = sorted(n for n, files in diffs.items() if files & f["paths"] or reaches(n, f))
        if len(owners) != 1:
            return "bisect", f"{f['what']!r} is touched by {len(owners)} member(s) {owners}, not exactly one"
        eject.add(owners[0])
    return "eject", sorted(eject)


def first_red(latest: dict, runs: list[dict]) -> bool:
    """Is `latest` the FIRST red at this tip? PURE. True when it is attempt 1 and no other run at the tip ended red.

    ⟳ batch-ci r2 (R2-F4): a red whose log names no failing mutation or control (a runner or setup failure, a
    known flake) measured nothing. The first such red is re-run once (`gh run rerun <id> --failed` makes attempt
    2), never bisected — a bisect that then goes green would convict the newest PR of a flake. A second one at the
    same tip bisects.
    """
    try:
        again = int(latest.get("attempt") or 1) > 1
    except (TypeError, ValueError):
        again = True                                # unreadable: do not loop on re-runs, bisect
    me = latest.get("databaseId")
    return not again and not any(r.get("databaseId") != me and r.get("conclusion") in RED_RUNS for r in runs)


def bisection_order(members: list[int]) -> list[int]:
    """The order in which members are dropped, one at a time: newest (highest number) first. PURE."""
    return sorted(members, reverse=True)


def reached(select, diffs: dict[int, set[str]], sources: dict, harness: frozenset,
            modules: dict) -> dict:
    """{member: the manifest targets its diff reaches, or None for ALL of them}. PURE over `select`, which is
    `check-plan-code.select_manifests`: the harness's own answer to "which targets can this diff affect?".

    ⛔ batch-ci r2 (R2-F2): round 1 answered that with its own import closure and claimed a miss "can only turn an
    eject into a bisect". FALSE: a missed dependency SHRINKS what a failure owns, so the innocent member that touched
    the target became the sole owner and was ejected. Now there is ONE rule, and the batch can never disagree with
    the pull-request sweep about what a diff reaches. ⚠ It inherits that rule's stated limit (`_walks_dir`: a lister
    applied to a bare parameter is not seen), and a miss there can still eject an innocent member — as it would
    leave a defect unswept on that member's own PR. ⟳ backlog #978 (r1 CL2): a `docs/backlog.md` edit no longer
    reaches 64 of 89 targets (measured 2026-11-07) — it is DATA, and reaches only its DECLARED readers
    (`check-plan-code.DATA_PATHS`, 5 targets on 2026-12-16), so a failure in another target is owned by the member
    whose CODE reaches it, and is EJECTED, not bisected. If a reader is missing from that declaration (backlog
    #979), a failure caused by a backlog edit can be pinned on an innocent member whose code reaches that reader, and
    ejected — the same class as the `_walks_dir` limit above. A bisect only costs sweeps; a wrong eject a re-queue.
    """
    return {n: select("pull_request", sorted(files), "", sources, harness, modules=modules)[0]
            for n, files in diffs.items()}


def _selector():
    """`check-plan-code`, loaded once from beside this file (its name has a hyphen, so it is not importable)."""
    import importlib.util
    name = "_batch_ci_selector"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parent / SELECTOR)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        try:
            spec.loader.exec_module(mod)
        except BaseException:
            del sys.modules[name]
            raise
    return sys.modules[name]


def answer_records(texts: dict) -> list[str]:
    """The review verdicts among a member's changed files `{path: text at its head, or None}` that carry a
    non-empty `loosening_answers`: what makes its READY depend on its exact tree (R2-F3). PURE. A record that is not
    JSON is not an answer (as `review_answers` reads it), so it binds nothing here either."""
    out = []
    for path, text in sorted(texts.items()):
        if not (path.startswith(VERDICT_DIR) and path.endswith(".json")) or text is None:
            continue
        try:
            rec = json.loads(text)
        except ValueError:
            continue
        if isinstance(rec, dict) and isinstance(rec.get("loosening_answers"), dict) and rec["loosening_answers"]:
            out.append(path)
    return out


def merge_ready_admits(rc: int, text: str, conflict_ok: bool) -> tuple[bool, str]:
    """Does `check-merge-ready.py`'s answer admit this PR? PURE. (admitted, why).

    ⛔ batch-ci r1 R1-F1, Blocking: the batch must never land what the house rule HOLDS. So:
      * any `HOLD` line refuses — whatever the rc, because `final_verdict` prints the holds of a PR that is
        NOT READY for another reason but returns only rc 1 for it;
      * rc 0 READY admits;
      * rc 1 admits ONLY when `conflict_ok` and EVERY failing component is `mergeability`, with the note exactly
        `ANSWERED_BY_BATCH` (a conflict with master, which the batch resolves or ejects). After any one member
        lands, every other open PR that appends a backlog row is DIRTY; refusing those would empty every batch;
      * everything else refuses: CANNOT RUN (rc 2), HOLD (rc 3), any other NOT READY, an unparseable answer.
    It fails CLOSED on its own parse: a line format it cannot read leaves a DIRTY PR refused, never admitted.
    `text` is read as it came; only the words this returns lose the user part of an address (r2 CX-1).
    """
    lines = text.splitlines()
    holds = [ln.strip() for ln in lines if ln.lstrip().startswith("HOLD ")]
    if holds:
        return False, "HOLD — " + _cut("; ".join(holds), 240)
    if rc == 0:
        return True, "READY"
    if rc == 1 and conflict_ok:
        bad = [(m["name"], m["note"].strip()) for m in map(READY_LINE.match, lines) if m and m["rc"] != "0"]
        if bad and all(n == "mergeability" and note == ANSWERED_BY_BATCH for n, note in bad):
            return True, "NOT READY only because it conflicts with master, which the batch resolves or ejects"
    label = {1: "NOT READY", 2: "CANNOT RUN", 3: "HOLD"}.get(rc, f"rc {rc}")
    last = next((ln.strip() for ln in reversed(lines) if ln.strip()), "(no output)")
    return False, f"check-merge-ready says {label}: {_cut(last, 200)}"


def latest_run(runs: list[dict]) -> "dict | None":
    """The LATEST run: highest run number, then highest attempt. PURE. None when there is none.

    ⛔ batch-ci r1 C3: never "any green run". A re-run that failed after an earlier success is the verdict.
    A run with no readable number is CANNOT RUN, never guessed at by list order.
    """
    if not runs:
        return None
    try:
        return max(runs, key=lambda r: (int(r["number"]), int(r.get("attempt") or 1)))
    except (KeyError, TypeError, ValueError):
        raise CannotRun("a CI run without a readable run number")


def classify(latest: "dict | None", jobs: list[dict]) -> tuple[str, object]:
    """("green" | "red" | "none", detail) for one workflow's latest run at the tip. PURE.

    ⛔ batch-ci r1 R1-F4: RED only when the run ended `failure`/`timed_out` AND a job in it FAILED (the shards'
    aggregate aside: it fails whenever any shard did not succeed; and `verify`'s, when a `verify-*` half did not
    succeed — backlog #1021 r1 C1-M1). Cancelled, skipped, stale, action_required,
    neutral, still running or absent: NO VERDICT — re-run it, never eject on it. A shard that hits
    `timeout-minutes` is reported CANCELLED, so a red run whose only casualties are cancelled shards is NO VERDICT.
    "red" carries the failed job names.
    """
    if latest is None:
        return "none", "no run at the tip yet"
    rid = latest.get("databaseId")
    if latest.get("status") != "completed":
        return "none", f"run {rid} is {latest.get('status')}"
    c = latest.get("conclusion")
    if c == "success":
        return "green", f"run {rid} succeeded"
    if c not in RED_RUNS:
        return "none", f"run {rid} ended {c}: it measured nothing. Re-run it (gh run rerun {rid}); never eject on it"
    half_down = any(str(j.get("name", "")).startswith(f"{VERIFY_AGGREGATE}-") and j.get("conclusion") != "success"
                    for j in jobs)
    failed = sorted(j.get("name", "?") for j in jobs if j.get("conclusion") == "failure"
                    and j.get("name") != SWEEP_AGGREGATE and not (half_down and j.get("name") == VERIFY_AGGREGATE))
    if not failed:
        # r2 C2-3: every job that neither succeeded nor failed, BY its conclusion — a skipped half says `skipped`.
        gone = sorted(f"{j.get('name', '?')} {j.get('conclusion')}" for j in jobs
                      if j.get("conclusion") not in ("success", "failure"))
        return "none", (f"run {rid} ended {c} but no job FAILED (did not succeed: {_few(gone) or 'none'}; "
                        f"a shard past its timeout reads as cancelled). Re-run it (gh run rerun {rid})")
    return "red", failed


# ── THE FETCH AND THE ACTS, behind an injectable `run` ───────────────────────────────────────

def _run(cmd: list[str], cwd: "str | Path | None" = None) -> subprocess.CompletedProcess:
    """Every child runs with `GIT_TERMINAL_PROMPT=0`: a git that needs a password fails and says so, where its prompt
    would show the address, token included, on the terminal (backlog #1062). BOUND: a password helper the caller set
    up (`GIT_ASKPASS`, a credential helper) is still used, and `ssh`
    may still ask for anything: a passphrase, a password, or whether to trust an unknown host key."""
    timeout = READY_TIMEOUT if cmd[:1] == ["python3"] else None
    try:
        return subprocess.run(cmd, capture_output=True, text=True, cwd=str(cwd or ROOT), timeout=timeout,
                              env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(cmd, 2, "", f"timed out after {timeout}s")


SAID_MAX = 2000     # characters of a failed git command's own words shown whole


def _both_ends(text: str) -> str:
    """PURE. `text`, or past `SAID_MAX` its two ends and how much was cut between them. Backlog #932: a pre-push hook
    writes its passing checks first and its advice last, so a refusal's own line is at neither end of a short cut: the
    first 300 characters lost the plan file's name, and the last 300 hold only the advice."""
    half = SAID_MAX // 2
    if len(text) <= SAID_MAX:
        return text
    return f"{text[:half]} …[{len(text) - 2 * half} characters cut]… {text[-half:]}"


def _no_users(text: str) -> str:
    """PURE. `text` with the user part of every address removed: `scheme://user:secret@host` and `scheme://token@host`
    both become `scheme://host` (build-review-lows r1 CX-1). A DECISION reads a child's words as they came; only what
    is SHOWN passes through here, BEFORE it is cut: a cut inside an address drops the `@` and leaves the secret (r2
    CX-1). `main` and `_stderr` pass every line they show, so words shown whole need no call of their own (r2 CX-2).
    A token cannot be told from a user name, so `ssh://git@host` loses its `git` too. The ssh short form
    `git@host:path` can hold no secret and is kept, as is an `@` after the host. BOUND: a secret holding a raw `/`,
    `?`, `#` or space is no valid address, and is not recognised. BOUND: all text between `://` and an at sign goes,
    when no space, slash, question mark or hash is between them, even when it is prose (`https://host"@word`)."""
    return re.sub(r"(?<=://)[^\s/?#]*@", "", text)


def _cut(text: str, limit: int) -> str:
    """PURE. The first `limit` characters of `text` as it is shown: the user parts go first, then the cut."""
    return _no_users(text)[:limit]


def _git(run, cwd, *args) -> str:
    r = run(["git", *args], cwd)
    if r.returncode:
        raise CannotRun(f"git {' '.join(args[:3])} failed: {_both_ends(_no_users(r.stderr or r.stdout).strip())}")
    return r.stdout


def _gh_json(run, cwd, *args):
    r = run(["gh", *args], cwd)
    if r.returncode:
        raise CannotRun(f"gh {' '.join(args[:2])} failed: {_no_users(r.stderr or r.stdout).strip()[:300]}")
    try:
        return json.loads(r.stdout)
    except json.JSONDecodeError as exc:
        raise CannotRun(f"gh {' '.join(args[:2])} printed no JSON ({exc})")


def _tree(run, cwd, rev: str) -> str:
    return _git(run, cwd, "rev-parse", f"{rev}^{{tree}}").strip()


def merge_into(run, wt, sha: str, clean_only: bool = False) -> "str | None":
    """Merge `sha` into the worktree's HEAD WITHOUT committing, resolving `UNION_FILES`. None, or why it was
    refused — and then the merge is ABORTED, so the worktree is as it was. `clean_only` refuses ANY conflict, even
    one in an append-only file (R2-F3: a member that must never be refreshed)."""
    r = run(["git", "-c", "merge.conflictStyle=diff3", "-c", "rerere.enabled=false",
             "merge", "--no-ff", "--no-commit", sha], wt)

    def abort(why):
        run(["git", "merge", "--abort"], wt)
        return why

    # ⛔ batch-ci r3 (R3-F1-CLEAN): a CLEAN merge is checked too — git itself can misplace a line with no conflict.
    if r.returncode == 0:
        return _checked(run, wt, sha, abort)

    unmerged = [f for f in _git(run, wt, "diff", "--name-only", "--diff-filter=U", "-z").split("\0") if f]
    if not unmerged:
        return abort(f"git merge failed: {_no_users(r.stderr or r.stdout).strip()[:200]}")
    if clean_only:
        return abort("it conflicts in " + ", ".join(unmerged))
    outside = [f for f in unmerged if f not in UNION_FILES]
    if outside:
        return abort("a conflict outside the append-only files: " + ", ".join(outside))
    for f in unmerged:
        stages = {ln.split()[2] for ln in _git(run, wt, "ls-files", "-u", "--", f).splitlines() if ln.strip()}
        if not {"2", "3"} <= stages:
            return abort(f"{f} was deleted on one side")
        try:
            new = resolve_text(f, (Path(wt) / f).read_text(encoding="utf-8"))
        except (Refuse, OSError, UnicodeDecodeError) as exc:
            return abort(f"{f}: {exc}")
        (Path(wt) / f).write_text(new, encoding="utf-8")
        _git(run, wt, "add", "--", f)
    return _checked(run, wt, sha, abort)


def _blob(run, wt, rev: str, f: str) -> str:
    """`f` at `rev`, or "" where `rev` has no `f`. A git failure is CANNOT RUN, never read as an empty file."""
    if not _git(run, wt, "ls-tree", rev, "--", f).strip():
        return ""
    return _git(run, wt, "show", f"{rev}:{f}")


def _checked(run, wt, sha: str, abort) -> "str | None":
    """The whole-file `postcondition` over every union file BOTH sides changed, on the merge `merge_into` is about to
    accept (clean or resolved). None, or why — and then the merge is ABORTED, so the member is ejected (§4.1)."""
    try:
        why = _union_violation(run, wt, sha)
    except CannotRun:
        abort(None)
        raise
    return abort(why) if why else None


def _union_violation(run, wt, sha: str) -> "str | None":
    bases = _git(run, wt, "merge-base", "--all", "HEAD", sha).split()
    sides = {f: (_blob(run, wt, "HEAD", f), _blob(run, wt, sha, f)) for f in sorted(UNION_FILES)}
    if len(bases) != 1:
        # A virtual (recursive) base cannot be read back with `git show`, so a union file changed on both sides
        # relative to any of them is refused rather than checked against a guess.
        for f, (o, t) in sides.items():
            for mb in bases:
                b = _blob(run, wt, mb, f)
                if b != o and b != t:
                    return f"{f}: several merge bases ({len(bases)}), and it changed on both sides"
        return "no merge base" if not bases else None
    for f, (o, t) in sides.items():
        b = _blob(run, wt, bases[0], f)
        if o == b or t == b:                        # git took one side whole: nothing was merged
            continue
        p = Path(wt) / f
        res = p.read_text(encoding="utf-8") if p.exists() else ""
        bad = postcondition(b, o, t, res, UNION_FILES[f])
        if bad:
            return f"{f}: {bad[0]}"
    return None


def _worktree(run, root, *args) -> Path:
    wt = Path(tempfile.mkdtemp(prefix="batch-ci-wt-")) / "wt"
    try:
        _git(run, root, "worktree", "add", "-q", *args[:-1], str(wt), args[-1])
    except BaseException as failed:                 # X1-L1: git can fail, or be interrupted, with the worktree registered
        try:
            _drop_worktree(run, root, wt, reraise=True)
        except Exception:                           # the clean-up's error was said; the add's own failure is raised
            raise failed
        raise
    return wt


def _drop_worktree(run, root, wt: Path, out=None, reraise: bool = False) -> None:
    """Remove the worktree and its temporary parent. `--force` is given twice, for one still locked by an interrupted
    `add`. Git is asked FIRST (backlog #933, CL3-L1): it drops the entry even when something in the folder cannot be
    deleted. Only if it refuses — a half-made worktree whose folder has no `.git` — does the folder go, and git is asked
    again. An Exception RAISED here is said in one line (`out`, else stderr) and goes no further (CL3-L3), as
    `_release_at_exit` does: a failure already on its way out stands, and so does the result of a run that had none.
    `reraise` (r1 CL1-F2): the error is said AND raised, for a caller that must know the clean-up failed and itself
    keeps its first failure standing (`_worktree` after a failed `add`).
    ⚠ BOUND: an `add` killed before git wrote where the worktree is leaves an entry no git command lists; an entry a
    raising clean-up leaves goes at the next `git worktree prune`."""
    remove = ["git", "worktree", "remove", "--force", "--force", str(wt)]
    try:
        if run(remove, root).returncode:
            shutil.rmtree(wt, ignore_errors=True)
            run(remove, root)
    except Exception as exc:
        (out or _stderr)(f"⚠ batch-ci: removing the temporary worktree {wt} raised {type(exc).__name__}: "
                         f"{' '.join(str(exc).split())}. `git worktree prune` drops what is left of it.")
        if reraise:
            raise
    finally:
        shutil.rmtree(wt.parent, ignore_errors=True)


def _stderr(line: str) -> None:
    print(_no_users(line), file=sys.stderr)


def _require_merge(run, wt, n: int, head: str) -> None:
    """CannotRun unless the merge in progress in `wt` is of exactly `head`: with nothing merged, PR #n would become an
    EMPTY member. CL-L3: git's own file is read, since the NAME also finds a local branch or tag called MERGE_HEAD."""
    path = Path(wt) / _git(run, wt, "rev-parse", "--git-path", "MERGE_HEAD").rstrip("\n")    # it may be relative to `wt`
    try:
        found = path.read_bytes().split()
    except OSError as exc:
        raise CannotRun(f"PR #{n}: no merge of its head {head[:12]} is in progress, so nothing new was merged "
                        f"(MERGE_HEAD: {exc.strerror})")
    if found != [head.encode()]:
        raise CannotRun(f"PR #{n}: the merge in progress is not of its head {head[:12]} alone")


def _merge_ready(run, root, n: int, head: str, conflict_ok: bool) -> tuple[bool, str]:
    """`check-merge-ready.py --pr n` run AT `head` (a temporary worktree), read by `merge_ready_admits`.

    ⚠ It is the PR's own copy of the checker that runs, as the house rule runs it; a PR that weakened its own
    checker is a review finding on that PR, and is beyond what this can see.
    """
    wt = _worktree(run, root, "--detach", head)
    try:
        r = run(["python3", str(wt / MERGE_READY), "--pr", str(n)], wt)
    finally:
        _drop_worktree(run, root, wt)
    return merge_ready_admits(r.returncode, f"{r.stdout or ''}\n{r.stderr or ''}", conflict_ok)


PR_FIELDS = "number,state,isDraft,baseRefName,isCrossRepository,headRefOid,headRefName,statusCheckRollup"


def _answer_bound(run, root, base: str, head: str) -> list[str]:
    """`answer_records` over the member's own diff (`base...head`), read at its head."""
    files = [f for f in _git(run, root, "diff", "--name-only", "-z", "--no-renames", f"{base}...{head}").split("\0")
             if f.startswith(VERDICT_DIR)]
    texts = {}
    for f in files:
        r = run(["git", "show", f"{head}:{f}"], root)
        texts[f] = r.stdout if r.returncode == 0 else None
    return answer_records(texts)


def plan(run, root, exclude: set[int], push: bool, now: dt.datetime, out) -> int:
    prs = _gh_json(run, root, "pr", "list", "--state", "open", "--base", BASE, "--limit", "200", "--json", PR_FIELDS)
    ready, skipped = select(prs, exclude)
    branch = batch_name(now)
    for n, why in skipped:
        out(f"  skip   PR #{n}: {why}")
    if not ready:
        out("nothing to batch: no ready pull request")
        return 0
    specs = [f"+refs/heads/{BASE}:{REMOTE_BASE}"] + [
        f"+refs/pull/{p['number']}/head:refs/remotes/origin/batch-ci/pr/{p['number']}" for p in ready]
    _git(run, root, "fetch", "-q", "origin", *specs)
    base = _git(run, root, "rev-parse", REMOTE_BASE).strip()
    # ⛔ R2-F3: a member whose READY rests on exact-tree answers can never take a landing refresh, so it must merge
    # with NO conflict at its step. Such members go FIRST (number order among them): the first lands onto the very
    # master it was reviewed against, so every batch lands at least one of them — none waits for ever.
    fetched = {p["number"]: _git(run, root, "rev-parse", f"refs/remotes/origin/batch-ci/pr/{p['number']}").strip()
               for p in ready}
    bound = {n: _answer_bound(run, root, base, h) for n, h in fetched.items()}
    ready = sorted(ready, key=lambda p: (not bound[p["number"]], p["number"]))
    members, ejected, held = [], [], []
    # ⛔ batch-ci LOWs r2: NO local batch branch is made, so there is none to clean up and none another session can move.
    # `made` is this run's own commit: the id `commit-tree` printed for it, never read back from a ref.
    made = base
    wt = _worktree(run, root, "--detach", base)
    try:
        for p in ready:
            n, head = p["number"], p["headRefOid"]
            got = fetched[n]
            if got != head:
                ejected.append((n, f"its head moved to {got[:8]} after its CI ran on {head[:8]}"))
                continue
            ok, note = _merge_ready(run, root, n, head, conflict_ok=True)
            if not ok:
                held.append((n, note))
                continue
            why = merge_into(run, wt, head, clean_only=bool(bound[n]))
            if why and bound[n]:
                why = (f"{why}. Its READY rests on loosening answers bound to its exact tree ({bound[n][0]}, backlog "
                       f"#508), and landing it would need a refresh that voids them: it needs re-review after the "
                       f"master merge")
            if why:
                ejected.append((n, why))
                continue
            _require_merge(run, wt, n, head)
            tree = _git(run, wt, "write-tree").strip()
            # ⚠ BOUND (CL-L4): `commit-tree` neither signs the commit (`commit.gpgsign`) nor runs commit hooks.
            new = _git(run, wt, "commit-tree", tree, "-p", made, "-p", head, "-m", merge_message(n, head)).strip()
            # ⛔ X2-H1: moves HEAD only if it is still at `made`, the commit merged onto; at another commit HERE is CANNOT
            # RUN. ⚠ BOUNDS: a HEAD re-pointed between members can make the next merges fail first, and those PRs are
            # then EJECTED (CL-L6); someone editing this worktree's FILES or index mid-merge is not seen.
            _git(run, wt, "update-ref", "--no-deref", "HEAD", new, made)
            _git(run, wt, "merge", "--quit")
            made = new
            members.append((n, head))
    finally:
        _drop_worktree(run, root, wt, out)
    for n, why in held:
        out(f"  skip   PR #{n}: not admitted by check-merge-ready — {why}")
    for n, why in ejected:
        out(f"  EJECTED PR #{n}: {why}")
    if not members:
        out("nothing to batch: every ready pull request was ejected")
        return 0
    tip = made
    out(f"{branch} = origin/master {base[:12]} + {len(members)} member(s), tip {tip[:12]}:")
    for n, head in members:
        out(f"  member PR #{n} at {head}")
    if not push:
        out(f"DRY RUN — nothing pushed, and no branch {branch} was made, here or on GitHub: the batch is commit {tip}. "
            f"For the full sweep, re-run with --push, which assembles it again and asks for CI room first.")
        return 0
    admitted, rid = _ask(run, root, out, "batch", "--branch", branch, "--sha", tip, "--holder", "batch-ci")
    if not admitted:
        return 1
    try:
        # ⛔ X2-M1: the id the gate was asked about, never a name. The lease with an EMPTY value means "only if GitHub has
        # no such branch": without it, git would move an existing batch branch that `tip` fast-forwards.
        # ⚠ BOUND: no ref holds `tip` now. git keeps such a commit for two weeks by default; a `git gc --prune=now` in
        # these seconds makes this push fail, never send something else.
        _git(run, root, "push", "-q", f"--force-with-lease=refs/heads/{branch}:", "origin", f"{tip}:refs/heads/{branch}")
    except BaseException:
        # R1-CL-M1, R3-CL-L1: a push that never left holds no start, so the reservation goes now, not at its expiry (a
        # CANNOT RUN, a crash or a Ctrl-C alike). ⚠ BOUND (r1 X1-L1): so does that of a push which reached GitHub but
        # was REPORTED as failed.
        _release_at_exit(run, root, out, rid)
        raise
    out(f"pushed {branch}: CI runs the FULL sweep. Then: python3 scripts/batch-ci.py status {branch}")
    return 0


def _fetch_batch(run, root, branch: str) -> str:
    _git(run, root, "fetch", "-q", "origin", f"+refs/heads/{BASE}:{REMOTE_BASE}",
         f"+refs/heads/{branch}:refs/remotes/origin/{branch}")
    return _git(run, root, "rev-parse", f"refs/remotes/origin/{branch}").strip()


def members_of(run, root, tip: str) -> list[dict]:
    """The batch's members, in order, read from its merge commits. Refuses a branch that is not a batch."""
    log = _git(run, root, "log", "--first-parent", "--reverse", "--format=%H%x00%P%x00%T%x00%s",
               f"{REMOTE_BASE}..{tip}")
    members = []
    for line in log.splitlines():
        c, parents, tree, subject = line.split("\x00", 3)
        got = parse_member(subject, parents.split())
        if got is None:
            raise CannotRun(f"{c[:12]} ({_cut(subject, 60)!r}) is not a batch merge commit")
        members.append({"pr": got[0], "head": got[1], "commit": c, "tree": tree, "parent": parents.split()[0]})
    if not members:
        raise CannotRun("the branch holds no batch merge commit beyond origin/master")
    return members


def _runs_at(run, root, branch: str, tip: str, workflow: str) -> list[dict]:
    runs = _gh_json(run, root, "run", "list", "--branch", branch, "--workflow", workflow, "--event", "push",
                    "--limit", "20", "--json", "databaseId,number,attempt,headBranch,headSha,status,conclusion,event")
    return [r for r in runs if r.get("headSha") == tip]


def _verdicts(run, root, branch: str, tip: str) -> dict[str, tuple]:
    """{workflow: (latest run, classify(...), every run at the tip)} for every workflow in WORKFLOWS."""
    got = {}
    for wf in WORKFLOWS:
        runs = _runs_at(run, root, branch, tip, wf)
        latest = latest_run(runs)
        jobs = []
        if latest and latest.get("status") == "completed" and latest.get("conclusion") in RED_RUNS:
            jobs = _gh_json(run, root, "run", "view", str(latest["databaseId"]), "--json", "jobs").get("jobs", [])
        got[wf] = (latest, classify(latest, jobs), runs)
    return got


def _reach_at(run, root, tip: str, diffs: dict[int, set[str]]) -> "tuple[dict, str | None]":
    """(`reached` over the batch tip's own tree, None), or ({}, why) when the selector could not run — and then the
    red BISECTS, saying so: an attribution that was not measured never ejects anyone."""
    wt = _worktree(run, root, "--detach", tip)
    try:
        sel = _selector()
        sources, harness = sel.sweep_sources(wt)
        return reached(sel.select_manifests, diffs, sources, harness, sel.module_sources(wt)), None
    except Exception as exc:
        return {}, (f"the sweep harness's selector could not run at the tip ({type(exc).__name__}: "
                    f"{_cut(str(exc), 120)}), so nothing is attributed")
    finally:
        _drop_worktree(run, root, wt)


def status(run, root, branch: str, out) -> int:
    tip = _fetch_batch(run, root, branch)
    got = _verdicts(run, root, branch, tip)
    reds = [wf for wf in WORKFLOWS if got[wf][1][0] == "red"]
    if not reds:
        none = [wf for wf in WORKFLOWS if got[wf][1][0] == "none"]
        if none:
            for wf in none:
                out(f"NO VERDICT — {wf} on {branch} at {tip[:12]}: {got[wf][1][1]}.")
            out("  Treat this as NOT RUN: nothing was measured red, so no PR is ejected.")
            return 2
        out(f"GREEN — the latest run of {', '.join(WORKFLOWS)} on {branch} at {tip[:12]} succeeded. "
            f"Land with: python3 scripts/batch-ci.py land {branch}")
        return 0
    members = members_of(run, root, tip)
    nums = [m["pr"] for m in members]
    failed = {wf: got[wf][1][1] for wf in reds}
    other = [f"{wf}: {j}" for wf, jobs in failed.items() for j in jobs if wf != "CI" or not SWEEP_JOB.match(j)]
    if other:
        verdict = ("bisect", "a job that is not a sweep shard failed: " + ", ".join(other))
    else:
        rid = got["CI"][0]["databaseId"]
        lr = run(["gh", "run", "view", str(rid), "--log-failed"], root)
        if lr.returncode:
            raise CannotRun(f"gh run view --log-failed failed: {_no_users(lr.stderr).strip()[:200]}")
        entries = []
        names = _git(run, root, "ls-tree", "-r", "--name-only", tip, "--", "scripts/mutations").splitlines()
        for path in (p for p in names if p.endswith(".json")):
            try:
                entries += [(path, e) for e in json.loads(_git(run, root, "show", f"{tip}:{path}"))
                            if isinstance(e, dict)]
            except json.JSONDecodeError:
                continue                        # an unreadable manifest owns nothing; the red then bisects

        found = failures(lr.stdout, entries)
        if not found and first_red(got["CI"][0], got["CI"][2]):
            out(f"NO VERDICT — CI run {rid} on {branch} at {tip[:12]} failed {_few(failed['CI'])}, and its log names "
                f"no failing mutation or red control: a runner, setup or flaky failure measured nothing.")
            out(f"  Re-run the failed jobs ONCE: gh run rerun {rid} --failed. Treat this as NOT RUN: no PR is "
                f"ejected. A second red at this tip that names nothing BISECTS.")
            return 2
        base = members[0]["parent"]
        diffs = {m["pr"]: set(f for f in _git(run, root, "diff", "--name-only", "-z", "--no-renames",
                                               f"{base}...{m['head']}").split("\0") if f) for m in members}
        reach, why = _reach_at(run, root, tip, diffs) if found else ({}, None)
        verdict = ("bisect", why) if why else attribute(found, diffs, reach)
    which = "; ".join(f"{wf} run {got[wf][0].get('databaseId')} failed {_few(failed[wf])}" for wf in reds)
    out(f"RED — {which} on {branch}; members {nums}")
    if verdict[0] == "eject":
        ex = ",".join(map(str, verdict[1]))
        out(f"  EJECT PR {', '.join('#' + str(n) for n in verdict[1])}: the only member whose diff touches the "
            f"failing manifest or its target, or reaches that target by the sweep harness's rule.")
        out(f"  Re-assemble without it: python3 scripts/batch-ci.py plan --push --exclude {ex}")
    else:
        order = bisection_order(nums)
        out(f"  BISECT — {verdict[1]}. Drop one PR at a time, newest first:")
        out(f"    python3 scripts/batch-ci.py plan --push --exclude {order[0]}")
        if order[1:]:
            out(f"    if still red, put it back and drop the next: {', '.join(map(str, order[1:]))}")
    out("  A fixed culprit rejoins the NEXT batch once its own CI is green — never a solo full sweep.")
    return 1


def _view(run, root, n: int) -> dict:
    return _gh_json(run, root, "pr", "view", str(n), "--json",
                    "state,baseRefName,headRefOid,headRefName,mergeStateStatus")


# What a green batch measured, and what it did not (R1-F6). Printed by `land` before it merges anything.
COVERAGE = ("TESTED on the batch tip: the CI workflow (verify, the ordinary suite, the FULL mutation sweep) and "
            "Schema gates (the fifteen schema gates). NOT tested by the batch: test:integration and test:e2e "
            "(in no workflow; run them locally), and each PR's pull-request-only steps, which check-merge-ready "
            "re-checks for each member immediately before it merges.")


def land(run, root, branch: str, do_land: bool, out) -> int:
    tip = _fetch_batch(run, root, branch)
    got = _verdicts(run, root, branch, tip)
    notgreen = [f"{wf}: {got[wf][1][1]}" for wf in WORKFLOWS if got[wf][1][0] != "green"]
    if notgreen:
        out(f"STOP — the LATEST run of every workflow at {branch}'s tip {tip[:12]} must be green, and "
            f"{'; '.join(notgreen)}. Only a green batch lands.")
        return 1
    members = members_of(run, root, tip)
    trees = [_tree(run, root, members[0]["parent"])] + [m["tree"] for m in members]
    merged = [_view(run, root, m["pr"]).get("state") == "MERGED" for m in members]
    k = merged.index(False) if False in merged else len(merged)
    if any(merged[k:]):
        out(f"STOP — members landed out of batch order: {[m['pr'] for m, x in zip(members, merged) if x]}")
        return 1
    master = _git(run, root, "rev-parse", REMOTE_BASE).strip()
    master_tree = _tree(run, root, master)
    if master_tree != trees[k]:
        out(f"⛔ STOP — origin/master's tree {master_tree[:12]} is not the batch's tree after {k} landed "
            f"member(s), {trees[k][:12]}: master moved outside this batch. Re-assemble; nothing was merged.")
        return 1
    out(f"land {branch} ({len(members)} member(s), {k} already landed):")
    for i, m in enumerate(members):
        out(f"  {i + 1}. PR #{m['pr']} at {m['head'][:12]} -> master tree {trees[i + 1][:12]}"
            + ("  (landed)" if i < k else ""))
    out("  " + COVERAGE)
    if not do_land:
        out("DRY RUN — nothing merged. Land with --land.")
        return 0
    admitted, rid = _ask(run, root, out, "land", "--holder", f"batch-ci-land:{branch}")
    if not admitted:
        return 1
    pushed: list = []

    def renew(n: int) -> bool:
        """Immediately before the refresh push of PR #n: give up land's reservation and ask for a new one (backlog
        #836). The first may have expired while check-merge-ready ran (READY_TIMEOUT is as long as it lives), and
        another session may hold the slot now: then the gate refuses, and nothing is pushed. Released FIRST, or the
        gate would count it against this very ask.
        ⚠ BOUNDS, each stopping before the push, and `land --land` can be re-run: another session can take the slot
        between the release and the ask, even when the first reservation was still live (r1 CL1-L2); and
        ALLOW_CI_OVER_CAPACITY=1 admits an ask that cannot run, never a release that cannot: CANNOT RUN, and the
        re-run with the override gets through (r1 CL1-L1)."""
        nonlocal rid
        if rid:
            _give_up(run, root, rid)                # raises with `rid` kept, so land's exit releases it again
            rid = None
        ok, rid = _ask(run, root, out, "land", "--holder", f"batch-ci-land:{branch}",
                       rest=f"PR #{n}'s refresh was not pushed; a member that landed stays landed. When there is room, "
                            f"re-run: python3 scripts/batch-ci.py land {branch} --land")
        return ok

    def bind(head_branch: str, sha: str) -> None:
        """After the refresh push: the reservation ends when THAT run appears (round-1 X1), not by a release."""
        pushed.append(sha)
        if rid:
            _settle(run, root, out, "--bind", rid, "--branch", head_branch, "--sha", sha)
    try:
        return _land_steps(run, root, branch, members, trees, k, master, out, renew, bind)
    finally:
        if not pushed:                              # every exit with no refresh push, a STOP or a crash included
            _release_at_exit(run, root, out, rid)


def _land_steps(run, root, branch: str, members: list, trees: list, k: int, master: str, out, renew,
                bind) -> int:
    """`land`'s merges, member by member from the first not yet landed, after the gate admitted the landing."""
    for i in range(k, len(members)):
        m = members[i]
        n, want = m["pr"], trees[i + 1]
        v = _view(run, root, n)
        if v.get("state") != "OPEN":
            out(f"STOP — PR #{n} is {v.get('state')}, not OPEN")
            return 1
        cur = v.get("headRefOid")
        if cur == m["head"]:
            # ⟳ R2-F5: UNKNOWN (not computed yet, usual right after the previous squash) is re-read, bounded; it is
            # never read as "not DIRTY", which sent a member that needed a refresh down the READY path.
            for _ in range(MERGEABILITY_POLLS):
                if v.get("mergeStateStatus") != "UNKNOWN":
                    break
                _pause(MERGEABILITY_WAIT)
                v = _view(run, root, n)
            if v.get("mergeStateStatus") == "UNKNOWN" or v.get("headRefOid") != cur:
                out(f"STOP — GitHub has not said whether PR #{n} conflicts with master after {MERGEABILITY_POLLS} "
                    f"re-reads (mergeStateStatus {v.get('mergeStateStatus')}, head {str(v.get('headRefOid'))[:12]}). "
                    f"Nothing pushed, nothing merged: re-run land --land.")
                return 1
        if cur == m["head"]:
            if v.get("mergeStateStatus") == "DIRTY":
                if v.get("baseRefName") != BASE:
                    out(f"STOP — PR #{n} is based on {v.get('baseRefName')}, not {BASE}. Nothing pushed.")
                    return 1
                # ⛔ R2-F3: a refresh pushed to a member whose READY rests on exact-tree answers voids them, and the
                # member is then HELD for good after its branch was already rewritten. `plan` never admits one that
                # would need it; a batch assembled otherwise STOPS here, before any push.
                # ⚠ backlog #544 (answers bound to the flagged file's blob) would make this refresh safe.
                bound = _answer_bound(run, root, master, m["head"])
                if bound:
                    out(f"STOP — PR #{n} needs re-review after the master merge: its READY rests on loosening answers "
                        f"bound to its exact tree ({bound[0]}, backlog #508), and the refresh it needs would void "
                        f"them. Nothing pushed, nothing merged. Land the rest without it: "
                        f"python3 scripts/batch-ci.py plan --push --exclude {n}")
                    return 1
                ok, why = _merge_ready(run, root, n, cur, conflict_ok=True)
                if not ok:
                    out(f"STOP — PR #{n} is no longer admitted ({why}). Nothing pushed, nothing merged.")
                    return 1
                return _refresh(run, root, branch, m, v, want, out, renew, bind)
            use = cur
        else:
            _git(run, root, "fetch", "-q", "origin",
                 f"+refs/heads/{v.get('headRefName')}:refs/remotes/origin/batch-ci/head/{n}")
            parents = _git(run, root, "rev-list", "--parents", "-n", "1", cur).split()
            if parents[1:2] != [m["head"]] or _tree(run, root, cur) != want:
                out(f"STOP — PR #{n}'s head {str(cur)[:12]} is neither the batch's {m['head'][:12]} nor its "
                    f"landing refresh. It moved since the batch: re-assemble.")
                return 1
            use = cur
        # ⛔ R1-F1: the house rule, re-asked NOW, at the head about to merge. A new push, a deploy hold or a
        # `NO-REVIEW:` that arrived after the batch was assembled stops the landing here.
        ok, why = _merge_ready(run, root, n, use, conflict_ok=False)
        if not ok:
            out(f"STOP — PR #{n} is not READY now ({why}). Nothing merged.")
            return 1
        # ⛔ C2: the base, and the head, read again immediately before the merge. `gh pr merge` merges into
        # whatever the PR is based on, and `--match-head-commit` guards the head only.
        v = _view(run, root, n)
        if v.get("baseRefName") != BASE or v.get("headRefOid") != use or v.get("state") != "OPEN":
            out(f"STOP — PR #{n} changed under the landing: base {v.get('baseRefName')}, head "
                f"{str(v.get('headRefOid'))[:12]}, state {v.get('state')}; it must be {BASE}, {use[:12]}, OPEN.")
            return 1
        # ⛔ C1 + R1-F3: bind the merge to the master that was validated, and PREDICT its tree before merging.
        _git(run, root, "fetch", "-q", "origin", f"+refs/heads/{BASE}:{REMOTE_BASE}")
        now = _git(run, root, "rev-parse", REMOTE_BASE).strip()
        if now != master:
            out(f"⛔ STOP — origin/master moved from {master[:12]} to {now[:12]} while landing {branch}. "
                f"Nothing more is merged: re-assemble.")
            return 1
        pr_ = run(["git", "merge-tree", "--write-tree", master, use], root)
        pred = pr_.stdout.split("\n")[0].strip() if pr_.returncode == 0 else None
        if pred != want:
            out(f"⛔ STOP — GitHub's squash of PR #{n} onto {master[:12]} would give tree "
                f"{(pred or 'a CONFLICT')[:12]}, not the batch's {want[:12]}. Nothing merged.")
            return 1
        # ⚠ THE REMAINING RACE, stated: `gh pr merge` has no base-SHA guard. A merge by someone else between the
        # fetch above and GitHub's squash (one `git merge-tree` and one `gh` call, seconds) is not refused here;
        # the tree assertion after the merge is the backstop, and it STOPS LOUDLY on exactly that.
        r = run(["gh", "pr", "merge", str(n), "--squash", "--match-head-commit", use], root)
        if r.returncode:
            out(f"STOP — gh refused to merge PR #{n}: {_no_users(r.stderr or r.stdout).strip()[:300]}")
            return 1
        _git(run, root, "fetch", "-q", "origin", f"+refs/heads/{BASE}:{REMOTE_BASE}")
        master = _git(run, root, "rev-parse", REMOTE_BASE).strip()
        got_tree = _tree(run, root, master)
        if got_tree != want:
            out(f"⛔ STOP — after PR #{n} landed, origin/master's tree {got_tree[:12]} is NOT the batch's {want[:12]}. "
                f"Master no longer equals what the green sweep measured. Stop and look.")
            return 1
        out(f"  landed PR #{n}: origin/master's tree == the batch's tree after step {i + 1}")
    out(f"LANDED — origin/master's tree {trees[-1][:12]} IS the green batch's tree.")
    return 0


def _refresh(run, root, branch: str, m: dict, v: dict, want: str, out, renew, bind) -> int:
    """Re-create the batch's resolution on top of a DIRTY member's head, push it to its branch, and STOP."""
    n = m["pr"]
    master = _git(run, root, "rev-parse", REMOTE_BASE).strip()
    wt = _worktree(run, root, "--detach", master)
    try:
        why = merge_into(run, wt, m["head"])
        tree = None if why else _git(run, wt, "write-tree").strip()
    finally:
        _drop_worktree(run, root, wt, out)
    if why:
        out(f"STOP — PR #{n} conflicts with master and the batch's resolution could not be re-created: {why}")
        return 1
    if tree != want:
        out(f"⛔ STOP — PR #{n}'s refresh has tree {tree[:12]}, not the batch's {want[:12]}. Nothing pushed.")
        return 1
    c = _git(run, root, "commit-tree", tree, "-p", m["head"], "-p", master,
             "-m", f"batch-ci: merge master into PR #{n} for landing {branch}").strip()
    if not renew(n):                                # backlog #836: land's admission may have expired by now
        return 1
    _git(run, root, "push", "-q", "origin", f"{c}:refs/heads/{v['headRefName']}")
    bind(v["headRefName"], c)
    out(f"REFRESHED PR #{n}: pushed {c[:12]} (parents: the batch's head, origin/master; tree == the batch's). "
        f"STOPPED — its required checks must pass on the new head. Then re-run: "
        f"python3 scripts/batch-ci.py land {branch} --land")
    return 1


def _gate(root) -> str:
    """The gate's path, from the root this script runs on, never the cwd (plan Task 7, round-1 M6)."""
    return str(Path(root) / "scripts" / GATE)


def _ask(run, root, out, kind: str, *opts: str,
         rest: str = "Nothing pushed, nothing merged.") -> "tuple[bool, str | None]":
    """Ask the gate for one start. (True, id) when admitted (id None when the override admitted a CANNOT RUN, which
    reserves nothing); (False, None) when refused, after printing the STOP, which ends in `rest`; CannotRun when the
    gate cannot decide."""
    r = run(["python3", _gate(root), "--ask", kind, *opts], root)
    said = [x.strip() for x in f"{r.stdout or ''}\n{r.stderr or ''}".splitlines() if x.strip()]
    if r.returncode == 1 and any(x.startswith("usage:") for x in said):    # R1-CL-L1: a caller bug, not "CI is busy"
        raise CannotRun(f"the CI capacity gate answered this script's argv with a usage error (a batch-ci.py bug): "
                        f"{_cut(' '.join(said), 600)}")
    if r.returncode == 1:
        why = re.sub(r"^CI capacity:\s*", "", _no_users(" ".join(said))).rstrip(".") or "the gate refused"   # R1-CL-L2
        out(f"STOP — CI capacity: {why}. {rest}")
        return False, None
    if r.returncode != 0:
        raise CannotRun(f"the CI capacity gate could not decide (rc {r.returncode}): {_cut(' '.join(said), 600)}")
    ids = [x for x in said if GATE_ID.fullmatch(x)]
    for x in said:
        if x not in ids:
            out(_no_users(x))
    if len(ids) == 1:
        return True, ids[0]
    if not ids and GATE_NO_RESERVATION in said:
        return True, None
    for i in dict.fromkeys(ids):                    # R1-CL-L4: one ask is one start; more ids is no answer, and
        _release_at_exit(run, root, out, i)         # what it reserved goes now; a raise is said (backlog #933 CL3-L4)
    # R2-CX-B1: dict.fromkeys keeps first-seen order and releases each DISTINCT id once, never once per line
    raise CannotRun(f"the CI capacity gate admitted (rc 0) but printed {len(ids)} reservation ids, not one, and no "
                    f"override line: its output format is not the one this script reads")


def _settle(run, root, out, *args: str) -> None:
    """`--release` or `--bind` a reservation. A failure is said, never fatal: the reservation then ends when its
    run appears or at its expiry."""
    r = run(["python3", _gate(root), *args], root)
    if r.returncode:
        said = " ".join(_no_users(f"{r.stdout or ''} {r.stderr or ''}").split())[:300]
        out(f"⚠ CI capacity: {args[0]} {args[1]} failed (rc {r.returncode}): {said}. The reservation ends when its "
            f"run appears or at its expiry.")


def _release_at_exit(run, root, out, rid: "str | None") -> None:
    """Release what `plan` or `land` still holds as it ends (None: nothing). An error RAISED here is said and goes no
    further (X2-M2, CL-L5): a failure already on its way out stands, and so does the result of a run that had none. A
    LANDED or a STOP is true whatever became of the reservation, as `_settle` already treats a release that failed."""
    if not rid:
        return
    try:
        _settle(run, root, out, "--release", rid)
    except Exception as exc:
        out(f"⚠ CI capacity: --release {rid} raised {type(exc).__name__}: {' '.join(str(exc).split())}. The "
            f"reservation ends at its expiry.")


def _give_up(run, root, rid: str) -> None:
    """`--release` a reservation that must be GONE before the next ask. One that already ended (the gate's "no live
    reservation") is gone; any other failure leaves that unknown: CannotRun. Judged on the first 300 characters of the
    gate's words AS THEY CAME: without the user parts, a phrase from past the cut would move into it (r2 CX-1)."""
    r = run(["python3", _gate(root), "--release", rid], root)
    said = " ".join(f"{r.stdout or ''} {r.stderr or ''}".split())
    if r.returncode and not (r.returncode == 1 and GATE_GONE in said[:300]):
        raise CannotRun(f"the CI capacity gate could not release {rid} to renew it (rc {r.returncode}): "
                        f"{_cut(said, 300)}. The landing refresh was not pushed")


def _pause(seconds: float) -> None:
    import time
    time.sleep(seconds)


def _numbers(s: str) -> set[int]:
    try:
        return {int(x) for x in s.split(",") if x.strip()}
    except ValueError:
        raise CannotRun(f"--exclude takes PR numbers joined by commas, not {s!r}")


def main(argv: list[str], run=_run, root=ROOT, now=None, out=print) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("plan")
    p.add_argument("--exclude", default="")
    p.add_argument("--push", action="store_true")
    for name in ("status", "land"):
        q = sub.add_parser(name)
        q.add_argument("branch")
        if name == "land":
            q.add_argument("--land", action="store_true")
    a = ap.parse_args(argv or ["plan"])

    def shown(line: str) -> None:                   # r2 CX-2: a job's name, a title or an error can hold an address
        out(_no_users(line))
    try:
        if a.cmd == "plan":
            return plan(run, root, _numbers(a.exclude), a.push, now or dt.datetime.now(dt.timezone.utc), shown)
        if not a.branch.startswith(BRANCH_PREFIX):
            raise CannotRun(f"{a.branch} is not a {BRANCH_PREFIX}* branch")
        if a.cmd == "status":
            return status(run, root, a.branch, shown)
        return land(run, root, a.branch, a.land, shown)
    except CannotRun as exc:
        shown(f"CANNOT RUN — {exc}. Treat this as NOT RUN.")
        return 2


# ── SELF-TEST ─────────────────────────────────────────────────────────────────────────────────
def _self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: it builds git repositories (backlog #373)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _raised(exc: BaseException) -> str:
    """A case that RAISED, as the text its `[FAIL]` line carries (backlog #798). `fixture_git.raised` cuts the
    message and breaks up a `": got "` inside it, so `check-plan-code.parse_fail_names`, which reads the case
    name up to the LAST `": got "`, still reads THIS case's name whatever the message says."""
    import fixture_git
    return fixture_git.raised(exc)


def _self_test_body() -> int:
    import os                                       # the fixture's commits need an identity; `isolated()`
    os.environ.update(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com",    # restores the caller's
                      GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com")  # environment on exit
    ok = fail = 0

    def case(label, got, want):
        nonlocal ok, fail
        if got == want:
            ok += 1
        else:
            fail += 1
            print(f"[FAIL] {label}: got {got!r} want {want!r}")

    def ran_to_end(name, thunk):
        """`thunk()`; a crash in it is a NAMED red case, never a dead suite."""
        try:
            thunk()
        except Exception as exc:                    # a crash in the fixture is a red case, never a dead suite
            case(name, _raised(exc), None)

    # backlog #798 r1 M2: the probe drives THIS suite's crash runner with a block that raises, and reads the `[FAIL]`
    # line it printed back by `check-plan-code.parse_fail_names`'s rule (typed in `fixture_git`, so no import edge)
    # — so the old f-string back in the runner's `except` turns this case red. Compared to True; no case name holds
    # the delimiter.
    _counts = (ok, fail)
    _attributes = __import__("fixture_git").runner_attributes_raise(ran_to_end)
    ok, fail = _counts
    case("a raise whose message carries the got-delimiter still parses back to its case name (backlog #798)", _attributes, True)

    def guarded(fn):
        try:
            return fn()
        except Exception as exc:                    # a stub or a crash is a red case, never a dead suite
            return f"raised {type(exc).__name__}: {exc}"

    def refused(fn):
        try:
            fn()
            return False
        except Refuse:
            return True
        except Exception as exc:
            return f"raised {type(exc).__name__}"

    def refusal(fn):                                # the REASON: a refusal for another cause must not pass
        try:
            fn()
            return None
        except Refuse as exc:
            return str(exc)
        except Exception as exc:
            return f"raised {type(exc).__name__}"

    # ── a failed git command's own words (backlog #932) ──
    def git_failure(err, out=""):
        """What the reader of `_git` sees when git fails having written `err` and `out`. No git is run."""
        said = guarded(lambda: _git(lambda cmd, cwd: subprocess.CompletedProcess(cmd, 1, out, err), ".", "push", "-q"))
        return said if isinstance(said, str) else repr(said)

    def leak_refusal(plan):                         # the hook's text for ONE hit: the anchors line, the hit, the advice
        return ("anchors: every mutation anchor resolves exactly once — 122 manifests, 10064 entries read under "
                "/Disks/someone/code/some-projects/the-repository/.claude/worktrees/land-1210c\n"
                "plan-leak: plan strings 4210 · 8-word windows 981234 · added runs 1822 · hits 1\n"
                f"  HIT docs/reviews/coordinator/land-1210c-r4-coordinator.md:118 in 0123456789  "
                f"(a run of plan text from {plan})\n"
                "Blocked: the commits above add lines quoting a PRIVATE plan (the repo is public). Reword them "
                "(`git commit --amend` / rebase), or for a judged coincidence push with ALLOW_PLAN_LEAK=1. "
                "`python3 scripts/check-plan-leak.py --show` in a terminal prints the matched words.\n"
                "error: failed to push some refs to 'https://github.com/someone/the-repository.git'\n")

    case("backlog #932: a one-hit plan-leak refusal after a passing anchors line still names the plan file",
         [("land-1210c-r4-coordinator.md:118" in s, plan in s) for plan in ("first-plan.md", "another-plan.md")
          for s in (git_failure(leak_refusal(plan)), git_failure("", leak_refusal(plan)))], [(True, True)] * 4)
    case("backlog #932: words longer than the limit keep both ends and say how many characters were cut; at the limit "
         "they are whole",
         guarded(lambda: [_both_ends(t) for t in ("a" * 1000 + "b" * 1000, "a" * 1000 + "x" + "b" * 1000,
                                                  "a" * 1000 + "x" * 57 + "b" * 1000)]),
         ["a" * 1000 + "b" * 1000] + ["a" * 1000 + f" …[{n} characters cut]… " + "b" * 1000 for n in (1, 57)])

    # ── no child's words show the user part of an address (build-review-lows r1 CX-1). Expected texts are by hand. ──
    addresses = [
        ("user and secret", "fatal: unable to access 'https://sam:s3cret@example.test/r.git/': 403",
         "fatal: unable to access 'https://example.test/r.git/': 403"),
        ("token only", "https://tok_abc@example.test/r", "https://example.test/r"),
        ("two addresses", "https://a:one@x.test/r then http://two@y.test/s", "https://x.test/r then http://y.test/s"),
        ("%40 in the secret", "https://sam:p%40ss@example.test/r", "https://example.test/r"),
        (": in the secret", "https://sam:p:s:s@example.test/r", "https://example.test/r"),
        ("@ in the secret", "https://sam:p@ss@example.test/r", "https://example.test/r"),
        ("a port", "https://sam:s3cret@example.test:8443/r", "https://example.test:8443/r"),
        ("ssh:// loses its user too", "ssh://git@example.test:22/o/r.git", "ssh://example.test:22/o/r.git"),
        ("the ssh short form can hold no secret: kept", "git@example.test:o/r.git", "git@example.test:o/r.git"),
        ("no user part", "https://example.test:8443/r.git", "https://example.test:8443/r.git"),
        ("@ in a path", "https://example.test/o/r@v2/x@y", "https://example.test/o/r@v2/x@y"),
        ("@ in a query", "https://example.test?by=a@b.test", "https://example.test?by=a@b.test"),
        ("a scoped package", "https://registry.test/@scope/pkg and @scope/pkg@1.2.3",
         "https://registry.test/@scope/pkg and @scope/pkg@1.2.3"),
        ("the bound: text up to an at sign goes too, past a closing quote", "https://example.test\"@word", "https://word"),
        ("a branch and a mail address", "feat/a@b, sam@example.test", "feat/a@b, sam@example.test"),
    ]
    case("r1 CX-1: an address in a child's words loses its user part, and nothing else in the text changes",
         [(what, guarded(lambda: _no_users(said))) for what, said, _ in addresses],
         [(what, shown) for what, _, shown in addresses])
    case("r1 CX-1: an address that sits across the cut has lost its user part before the cut",
         [git_failure("a" * 970 + "https://sam:" + secret + "@example.test/r" + "b" * 1500)
          for secret in ("s3cret" * 5, "x" * 40)],
         ["raised CannotRun: git push -q failed: " + "a" * 970 + "https://example.test/rbbbbbbbb …[492 characters cut]… "
          + "b" * 1000] * 2)

    def shown_by(limit, rc, act, before="", after=""):
        """(the first address's host is shown, a user part is shown) in all that `act(run, out)` says when its child
        ends `rc` having written `_said_with_users`. git's own bookkeeping commands succeed, saying nothing."""
        seen = []
        words = before + _said_with_users(limit) + after

        def child(cmd, cwd=None):
            quiet = cmd[1] in ("worktree", "diff") or "--abort" in cmd
            return subprocess.CompletedProcess(cmd, *((0, "", "") if quiet else (rc, "", words)))
        seen.append(str(guarded(lambda: act(child, seen.append))))
        said = " ".join(seen)
        return "https://example.test/r" in said, "sam:" in said

    case("r1 CX-1: every place outside `status` and `land` that shows a child's words drops the user part, before its cut",
         {what: shown_by(*how) for what, how in {
             "_git": (SAID_MAX, 1, lambda run, out: _git(run, ".", "fetch")),    # its cut has the case above
             "_gh_json": (300, 1, lambda run, out: _gh_json(run, ".", "pr", "list")),
             "merge_into": (200, 1, lambda run, out: merge_into(run, ".", "0" * 40)),
             "_merge_ready, a hold": (240, 3, lambda run, out: _merge_ready(run, ".", 7, "0" * 40, False), "HOLD "),
             "_merge_ready, its last line": (200, 2, lambda run, out: _merge_ready(run, ".", 7, "0" * 40, False)),
             "_ask, refused": (600, 1, lambda run, out: _ask(run, ".", out, "land")),
             "_ask, a usage error": (600, 1, lambda run, out: _ask(run, ".", out, "land"), "usage: "),
             "_ask, undecided": (600, 2, lambda run, out: _ask(run, ".", out, "land")),
             "_ask, admitted": (600, 0, lambda run, out: _ask(run, ".", out, "land"), "", "\n0123456789abcdef\n"),
             "_settle": (300, 1, lambda run, out: _settle(run, ".", out, "--release", "0123456789abcdef")),
             "_give_up": (300, 1, lambda run, out: _give_up(run, ".", "0123456789abcdef")),
         }.items()},
         dict.fromkeys(("_git", "_gh_json", "merge_into", "_merge_ready, a hold", "_merge_ready, its last line",
                        "_ask, refused", "_ask, a usage error", "_ask, undecided", "_ask, admitted", "_settle",
                        "_give_up"), (True, False)))

    # ── a decision reads a child's words as they came; what is shown is redacted, then cut (r2 CX-1, CX-2) ──
    def gave_up(end):
        """`_give_up`'s answer to a failed release whose "no live reservation" phrase ends at character `end` of the
        gate's words, after a long address: "gone", or the text of its CannotRun."""
        words = "https://" + "x" * (end - len("https://@h ") - len(GATE_GONE)) + "@h " + GATE_GONE
        return guarded(lambda: _give_up(lambda cmd, cwd=None: subprocess.CompletedProcess(cmd, 1, words, ""), ".",
                                        "0123456789abcdef")) or "gone"
    case("r2 CX-1: a failed release is judged on the gate's words as they came: a phrase past character 300 is not "
         "`gone`, though the shown words lose the address before it",
         [gave_up(end) for end in (299, 300, 301, 330)],
         ["gone"] * 2 + ["raised CannotRun: the CI capacity gate could not release 0123456789abcdef to renew it (rc 1): "
                         f"https://h {GATE_GONE}. The landing refresh was not pushed"] * 2)

    def cut_words(limit):                           # an address whose secret sits across character `limit`
        return "y" * (limit - 30) + " https://sam:" + "s3cret" * 9 + "@h/r"

    def not_a_batch(subject):
        return guarded(lambda: members_of(lambda cmd, cwd=None: subprocess.CompletedProcess(
            cmd, 0, "\x00".join(("0" * 40, "1" * 40, "2" * 40, subject)) + "\n", ""), ".", "0" * 40))

    def no_selector(words):                         # the selector raises `words`; git's own commands succeed
        def broken():
            raise OSError(words)
        keep = globals()["_selector"]
        globals()["_selector"] = broken
        try:
            return guarded(lambda: _reach_at(lambda cmd, cwd=None: subprocess.CompletedProcess(cmd, 0, "", ""), ".",
                                             "0" * 40, {})[1])
        finally:
            globals()["_selector"] = keep
    case("r2 CX-2: a commit subject, an exception's text and a file's line lose the user part before their cut",
         {what: ("https://h/r" in str(said), "sam:" in str(said)) for what, said in {
             "a commit subject": not_a_batch(cut_words(60)),
             "an exception's text": no_selector(cut_words(120)),
             "a refused table row": refusal(lambda: _rows([cut_words(60)], "ours")),
             "a union violation": guarded(lambda: postcondition("a\n", "a\n", "a\n" + cut_words(60) + "\n", "a\n",
                                                                "blocks")),
         }.items()},
         dict.fromkeys(("a commit subject", "an exception's text", "a refused table row", "a union violation"),
                       (True, False)))

    def dropped(words):                             # what stderr gets when the clean-up raises `words`
        def broken(cmd, cwd=None):
            raise OSError(words)
        import contextlib
        import io
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            guarded(lambda: _drop_worktree(broken, ".", Path(tempfile.mkdtemp(prefix="batch-ci-wt-")) / "wt"))
        return err.getvalue()
    case("r2 CX-2: a line written to stderr drops the user part of an address",
         [("raised OSError: see https://" + host in dropped(f"see https://sam:{secret}@{host}"), secret in
           dropped(f"see https://sam:{secret}@{host}")) for secret, host in (("s3cret", "h.test"), ("other", "g.test"))],
         [(True, False)] * 2)

    # ── a child git never asks on the terminal (backlog #1062) ──
    def with_env(act, **put):                       # `act()` with `put` in the environment; None takes a name out
        old = {k: os.environ.get(k) for k in put}
        try:
            for k, v in put.items():
                os.environ.pop(k, None) if v is None else os.environ.update({k: v})
            return guarded(act)
        finally:
            for k, v in old.items():
                os.environ.pop(k, None) if v is None else os.environ.update({k: v})

    def told():                                     # what a child of `_run` finds in its environment
        r = _run([sys.executable, "-c", "import os; print(os.environ.get('GIT_TERMINAL_PROMPT'), "
                                        "os.environ.get('BATCH_CI_CASE'))"], ".")
        return r.stdout.split()
    prompts = [with_env(told, GIT_TERMINAL_PROMPT=asks, BATCH_CI_CASE=kept) for asks, kept in ((None, "a"), ("1", "b"))]
    case("backlog #1062: a child may not ask on the terminal, whatever the caller's setting, and keeps the rest of its "
         "environment", prompts, [["0", "a"], ["0", "b"]])

    def refused_by(user):                           # git against a server on this machine that wants a password
        import http.server
        import threading

        class Asks(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(401)
                self.send_header("WWW-Authenticate", 'Basic realm="r"')
                self.send_header("Content-Length", "0")
                self.end_headers()

            def log_message(self, *_a):
                pass
        server = http.server.HTTPServer(("127.0.0.1", 0), Asks)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            url = f"http://{user}127.0.0.1:{server.server_address[1]}/r"
            said = with_env(lambda: _git(_run, ".", "ls-remote", url), GIT_ASKPASS=None, SSH_ASKPASS=None,
                            GIT_TERMINAL_PROMPT=None, no_proxy="127.0.0.1", NO_PROXY="127.0.0.1")
        finally:
            server.shutdown()
            server.server_close()
        head, _, words = said.partition(" failed: ")     # the head repeats the arguments; `main` cleans those
        return head.startswith("raised CannotRun: git ls-remote"), "terminal prompts disabled" in words, "tok_" in words
    # with no "0" in a child's environment this git would wait on a real terminal, so it is not run
    case("backlog #1062: a git that needs a password ends as a refusal that says so, and its words show no token",
         [refused_by(user) if prompts[0][:1] == ["0"] else "not run: git would ask" for user in ("", "tok_abc@")],
         [(True, True, False)] * 2)

    # ── names and readiness ──
    case("the batch branch is batch/<UTC yyyymmdd-hhmm>",
         guarded(lambda: batch_name(dt.datetime(2026, 11, 6, 18, 20, 59, tzinfo=dt.timezone.utc))),
         "batch/20261106-1820")
    case("...a non-UTC clock is converted to UTC, never used as is",
         guarded(lambda: batch_name(dt.datetime(2026, 11, 6, 9, 5, tzinfo=dt.timezone(dt.timedelta(hours=-9))))),
         "batch/20261106-1805")

    def run_(name, status="COMPLETED", conclusion="SUCCESS"):
        return {"__typename": "CheckRun", "name": name, "status": status, "conclusion": conclusion}

    green = [run_("verify"), run_("schema-gates"), run_("mutation-sweep-complete"), run_("mutation-sweep (1)")]
    case("every check green and every required one present is GREEN", guarded(lambda: pr_ci_green(green)[0]), True)
    case("a check still running is NOT green",
         guarded(lambda: pr_ci_green(green + [run_("mutation-sweep (2)", "IN_PROGRESS", None)])[0]), False)
    case("a failed check is NOT green",
         guarded(lambda: pr_ci_green(green[:3] + [run_("mutation-sweep (1)", conclusion="FAILURE")])[0]), False)
    case("a required check that never REPORTED is not green — absence is not a pass",
         guarded(lambda: pr_ci_green([c for c in green if c["name"] != "mutation-sweep-complete"])),
         (False, "mutation-sweep-complete has not reported"))
    case("no checks at all is not green", guarded(lambda: pr_ci_green([])[0]), False)
    case("SKIPPED and NEUTRAL count as green; a StatusContext is read by its state",
         guarded(lambda: (pr_ci_green(green + [run_("x", conclusion="SKIPPED"), run_("y", conclusion="NEUTRAL"),
                                               {"__typename": "StatusContext", "context": "z", "state": "SUCCESS"}])[0],
                          pr_ci_green(green + [{"__typename": "StatusContext", "context": "z",
                                                "state": "FAILURE"}])[0])),
         (True, False))

    def pr(n, **kw):
        d = {"number": n, "isDraft": False, "baseRefName": "master", "isCrossRepository": False,
             "headRefOid": f"{n:040x}", "headRefName": f"pr{n}", "statusCheckRollup": green}
        d.update(kw)
        return d

    _prs = [pr(9), pr(3), pr(4, isDraft=True), pr(5, baseRefName="other"), pr(6, isCrossRepository=True),
            pr(7, statusCheckRollup=[]), pr(8)]
    _sel = guarded(lambda: select(_prs, {8}))
    case("READY = open, not a draft, based on master, same repository, own CI green — and in PR number order",
         guarded(lambda: [p["number"] for p in _sel[0]]), [3, 9])
    case("...with nothing excluded and both ready, both are batched, in number order",
         guarded(lambda: ([p["number"] for p in select([pr(12), pr(2)], set())[0]], select([pr(12), pr(2)], set())[1])),
         ([2, 12], []))
    case("...and every PR left out is named with its reason",
         guarded(lambda: [n for n, _ in _sel[1]]), [4, 5, 6, 7, 8])
    case("...an --exclude'd PR says so",
         guarded(lambda: [why for n, why in _sel[1] if n == 8][0]), "excluded on the command line")

    # ── the conflict parser and resolver ──
    case("a text with no conflict parses to itself",
         guarded(lambda: "".join("\n".join(s[1]) for s in parse_conflicts("a\nb\n"))), "a\nb\n")
    case("a conflict WITHOUT a base section is refused (it needs diff3 to know what each side changed)",
         "no base section" in str(refusal(lambda: parse_conflicts("<<<<<<< o\na\n=======\nb\n>>>>>>> t\n"))), True)
    case("an unterminated conflict is refused", refused(lambda: parse_conflicts("<<<<<<< o\na\n||||||| b\n")), True)
    case("R1-F7: a NESTED conflict marker inside theirs is refused, for that reason",
         "nested" in str(refusal(lambda: parse_conflicts(
             "<<<<<<< o\na\n||||||| b\n=======\n<<<<<<< x\nb\n>>>>>>> t\n"))), True)

    r1, r2, r3 = "| 1 | one | x |", "| 2 | two | x |", "| 3 | three | x |"
    case("rows: each side appended a different row -> both, in row order",
         guarded(lambda: resolve_hunk("rows", [r1, r3], [r1], [r1, r2])), [r1, r2, r3])
    case("rows: one side edited row 1, the other appended row 2 -> the edit and the append",
         guarded(lambda: resolve_hunk("rows", [r1 + " ✅", ], [r1], [r1, r2])), [r1 + " ✅", r2])
    case("rows: the SAME row changed on both sides is refused",
         refused(lambda: resolve_hunk("rows", [r1 + " a"], [r1], [r1 + " b"])), True)
    case("rows: a line that is not a row is refused", refused(lambda: resolve_hunk("rows", ["prose"], [], [r2])), True)
    case("rows: a row deleted on one side and untouched on the other stays deleted",
         guarded(lambda: resolve_hunk("rows", [r2], [r1, r2], [r1, r2, r3])), [r2, r3])
    case("blocks: both appended -> ours, then theirs",
         guarded(lambda: resolve_hunk("blocks", ["a", "o"], ["a"], ["a", "t"])), ["a", "o", "t"])
    case("blocks: a block led by a heading gets a blank line after a non-blank last line",
         guarded(lambda: resolve_hunk("blocks", ["## A", "x"], [], ["## B", "y"])), ["## A", "x", "", "## B", "y"])
    case("blocks: a line present at the merge base and edited on one side is refused",
         refused(lambda: resolve_hunk("blocks", ["a2", "o"], ["a"], ["a", "t"])), True)
    _d = lambda w: ["", "## 2026-11-06", f"Summary {w}.", "Result: passed", "<!--tech-->", f"tech {w}"]
    case("⛔ R1-F2/C4: two SAME-DAY entries each keep their heading, marker and shared lines — theirs lands WHOLE",
         guarded(lambda: resolve_hunk("blocks", ["# E"] + _d("A"), ["# E"], ["# E"] + _d("B"))),
         ["# E"] + _d("A") + _d("B"))
    case("blocks: a block BOTH sides added identically lands once",
         guarded(lambda: resolve_hunk("blocks", ["# E"] + _d("A"), ["# E"], ["# E"] + _d("A"))), ["# E"] + _d("A"))
    case("blocks: an identical block is dropped, a different one beside it is kept whole",
         guarded(lambda: resolve_hunk("blocks", _d("A"), [], _d("A") + _d("B"))), _d("A") + _d("B"))
    case("⛔ R2-F1: a HEADLESS addition (a thread under the last goal) stays in its section when ours opened a new one",
         guarded(lambda: resolve_hunk("blocks", ["", "## GOAL billing", "> new goal", "- fix · PR 600"], [],
                                      ["- fix · PR 601"])),
         ["- fix · PR 601", "", "## GOAL billing", "> new goal", "- fix · PR 600"])
    case("R2-F1: ...and the mirror (ours headless, theirs opens a section) keeps both where they were added",
         guarded(lambda: resolve_hunk("blocks", ["- fix · PR 600"], [], ["", "## GOAL b", "- fix · PR 601"])),
         ["- fix · PR 600", "", "## GOAL b", "- fix · PR 601"])
    case("records: the same record added on both sides lands once, a different one is kept",
         guarded(lambda: resolve_hunk("records", ["{\"d\":1}"], [], ["{\"d\":1}", "{\"d\":2}"])),
         ["{\"d\":1}", "{\"d\":2}"])
    case("records: a line present at the merge base and deleted on one side is refused",
         refused(lambda: resolve_hunk("records", ["o"], ["a"], ["a", "t"])), True)
    # ── the whole-file postcondition (batch-ci r3 → Phase 6, docs/reviews/architecture-review-2026-11-07-batch-ci-
    # docs-union.md §4/§5): the union's OUTPUT checked against definitions that do not depend on how it was made ──
    def pc(b, o, t, r, policy="blocks"):
        return guarded(lambda: postcondition(b, o, t, r, policy))

    def clauses(got):                               # the clause ids a verdict names, or the crash as is
        return sorted({v.split(" ", 1)[0] for v in got}) if isinstance(got, list) else got

    def named(got, clause, text):                   # some violation of `clause` names `text`
        return isinstance(got, list) and any(v.startswith(clause + " ") and text in v for v in got)

    _f2b = "# T\n\n## GOAL product\n- fix · PR #1 · original\n"
    _f2o = _f2b + "- fix · PR #2 · A addition\n"
    _f2t = "# T\n\n## GOAL product\n- fix · PR #1 · replaced by B\n"
    _f2 = pc(_f2b, _f2o, _f2t, _f2o + "- fix · PR #1 · replaced by B\n")
    case("⛔ PC1 R3-F2: theirs REPLACED a base line and the union kept it too -> P3, naming the line",
         (clauses(_f2), named(_f2, "P3", "original")), (["P3"], True))
    _f1b = "# T\n\n## GOAL product\n> req\n- fix · PR #1 · existing\n"
    _f1o = _f1b + "- fix · PR #2 · A product thread\n"
    _f1t = ("# T\n\n## GOAL product\n> req\n\n## GOAL billing\n> breq\n- fix · PR #1 · existing\n"
            "- fix · PR #3 · B billing thread\n")
    _f1r = ("# T\n\n## GOAL product\n> req\n\n## GOAL billing\n> breq\n- fix · PR #1 · existing\n"
            "- fix · PR #2 · A product thread\n- fix · PR #3 · B billing thread\n")
    _f1 = pc(_f1b, _f1o, _f1t, _f1r)
    case("⛔ PC2 R3-F1: ours' product thread landed under theirs' NEW billing heading -> P4, naming it",
         (clauses(_f1), named(_f1, "P4", "A product thread")), (["P4"], True))
    _r21b = "## GOAL dev-speed\n- fix · one\n## GOAL product\n- fix · PR #392 · held\n"
    _r21o = _r21b + "\n## GOAL billing\n> new goal\n- fix · PR #600 · billing thing\n"
    _r21t = _r21b + "- fix · PR #601 · a product thread\n"
    _r21 = pc(_r21b, _r21o, _r21t, _r21o + "- fix · PR #601 · a product thread\n")
    case("⛔ PC3 R2-F1: the r1-era output (theirs' product thread after ours' new billing goal) -> P4",
         (clauses(_r21), named(_r21, "P4", "a product thread")), (["P4"], True))
    _ent = lambda w: f"\n## 2026-11-06\nSummary {w}.\nResult: passed\n<!--tech-->\ntech {w}\n"
    _fused = pc("# E\n", "# E\n" + _ent("A"), "# E\n" + _ent("B"),
                "# E\n" + _ent("A") + "Summary B.\ntech B\n")
    case("⛔ PC4 R1-F2: the fused output (theirs' same-date heading and marker lost) -> P1 and P4",
         clauses(_fused), ["P1", "P4"])
    case("PC5: the CORRECT outputs of PC1, PC3 and PC4 hold ([])",
         [pc(_f2b, _f2o, _f2t, "# T\n\n## GOAL product\n- fix · PR #1 · replaced by B\n- fix · PR #2 · A addition\n"),
          pc(_r21b, _r21o, _r21t, _r21t + "\n## GOAL billing\n> new goal\n- fix · PR #600 · billing thing\n"),
          pc("# E\n", "# E\n" + _ent("A"), "# E\n" + _ent("B"), "# E\n" + _ent("A") + _ent("B"))],
         [[], [], []])
    # PC2's shape has NO valid union: ours orders `existing` before its new thread, and theirs moves `existing` under
    # a heading it inserted after the product section's head, so the thread cannot be both after `existing` and
    # under product. It is a real conflict, and it ejects — whatever the resolver writes.
    _tail = ["## GOAL billing", "> breq", "- fix · PR #1 · existing", "- fix · PR #3 · B billing thread",
             "- fix · PR #2 · A product thread"]
    case("PC5b: PC2's shape has NO valid union — every one of the 120 arrangements of its tail is a violation",
         [p_ for p_ in itertools.permutations(_tail)
          if pc(_f1b, _f1o, _f1t, "# T\n\n## GOAL product\n> req\n" + "\n".join(p_) + "\n") == []], [])
    _ab = "# T\n\n## GOAL dev\n- fix · PR #1 · d\n\n## GOAL product\n- fix · PR #9 · p\n"
    case("PC6: a new goal opened directly ABOVE an existing goal moves no base line, and holds",
         pc(_ab, _ab + "- fix · PR #2 · A product thread\n",
            _ab.replace("## GOAL product", "## GOAL billing\n- fix · PR #3 · B billing\n\n## GOAL product")
            + "- fix · PR #4 · B product thread\n",
            _ab.replace("## GOAL product", "## GOAL billing\n- fix · PR #3 · B billing\n\n## GOAL product")
            + "- fix · PR #2 · A product thread\n- fix · PR #4 · B product thread\n"), [])
    _r5, _r1, _r9 = "| 5 | five |", "| 1 | one |", "| 9 | nine |"
    _ro = pc(f"{_r5}\n{_r1}\n", f"{_r5} ✅\n{_r1}\n", f"{_r5}\n{_r1}\n{_r9}\n", f"{_r1}\n{_r5} ✅\n{_r9}\n", "rows")
    case("⛔ PC7 the rows RE-SORT (§6 bound 4): base 5, 1 re-emitted as 1, 5 is a violation, so it EJECTS",
         clauses(_ro), ["P1", "P2"])
    _ib = "## Items\n| 1 | a |\n| 2 | b |\n"
    case("PC8: two members each file a DIFFERENT row 3 and both land -> P6",
         clauses(guarded(lambda: postcondition(_ib, _ib + "| 3 | ours |\n", _ib + "| 3 | theirs |\n",
                                               _ib + "| 3 | ours |\n| 3 | theirs |\n", "rows"))), ["P6"])
    case("PC9: one row edited differently on both sides, both versions landed -> P6 and P7",
         clauses(pc("## Items\n| 3 | x |\n", "## Items\n| 3 | a |\n", "## Items\n| 3 | b |\n",
                    "## Items\n| 3 | a |\n| 3 | b |\n", "rows")), ["P6", "P7"])
    _gb = "## G\n- a\n"
    case("PC10 (§6 bound 3): the SAME line added on both sides and landed once -> P1 (an identical addition ejects)",
         clauses(pc(_gb, _gb + "- b\n", _gb + "- b\n", _gb + "- b\n")), ["P1"])
    # ⟳ backlog #755 r3 (Claude R3-3): two PRs appending the SAME sweep-growth ledger row must not land as one row
    # (the merged ledger would record half the growth both were approved for). `resolve_hunk` proposes one copy;
    # P1 rejects it, so the second PR EJECTS — the same bound as PC10, pinned for the `records` policy.
    _lg = '{"date": "2026-11-28", "subject": "s", "seconds": 5, "reason": "r"}\n'
    case("PC10b: the same ledger row added on both sides and landed once -> P1 under `records` (it ejects)",
         clauses(pc("", _lg, _lg, _lg, "records")), ["P1"])
    case("PC11: theirs' two additions landed in REVERSE order -> P1",
         clauses(guarded(lambda: postcondition(_gb, _gb + "- o\n", _gb + "- t1\n- t2\n", _gb + "- o\n- t2\n- t1\n",
                                               "blocks"))), ["P1"])
    _gb2 = "## G\n- a\n- b\n"
    case("PC12: a base line BOTH kept is missing -> P3; an added line of ours is missing -> P2",
         [clauses(pc(_gb2, _gb2 + "- o\n", _gb2 + "- t\n", "## G\n- a\n- o\n- t\n")),
          clauses(pc(_gb2, _gb2 + "- o\n", _gb2 + "- t\n", _gb2 + "- t\n"))], [["P3"], ["P2"]])
    _mv = "## A\n- x\n- y\n## C\n- z\n"
    case("PC13: a base line re-sectioned by ONE side (a heading inserted above it), the result honouring it, holds",
         pc(_mv, _mv + "- o\n", "## A\n- x\n## B\n- y\n## C\n- z\n", "## A\n- x\n## B\n- y\n## C\n- z\n- o\n"), [])
    _pad = "# T\n" + "".join(f"- filler {k}\n" for k in range(20000))
    _cut = lambda s: _pad + s[len("# T\n"):]
    _t0 = dt.datetime.now()
    _big = pc(_cut(_f1b), _cut(_f1o), _cut(_f1t), _cut(_f1r))
    case("PC14: the prefix cut — 20,000 shared leading lines plus PC2's tail give PC2's verdict, fast",
         (clauses(_big), named(_big, "P4", "A product thread"), (dt.datetime.now() - _t0).total_seconds() < 5),
         (["P4"], True, True))
    _rb = "# B\n\n## Items\n| 1 | a |\n\n## Found later\n| 2 | b |\n"     # row 1 sits ABOVE the cut
    case("PC6b: P6 reads the WHOLE result: a row number reused from the shared prefix is still a duplicate",
         clauses(pc(_rb, _rb + "| 3 | ours |\n", _rb + "| 1 | again |\n", _rb + "| 3 | ours |\n| 1 | again |\n",
                    "rows")), ["P6"])
    case("the policies: rows for the backlog, blocks for the entries and goal threads, records for the decision log",
         sorted(UNION_FILES.items()),
         [("docs/backlog.md", "rows"), ("docs/dashboard-entries.md", "blocks"), ("docs/features.md", "tree"),
          ("docs/goal-threads.md", "blocks"), ("docs/reviews/decision-scheme/decision-log.jsonl", "records"),
          ("scripts/sweep-growth.jsonl", "records")])
    # ── goal node tree S3 Task 16: docs/features.md is a `tree` — resolved as `blocks`, judged by P8 through the
    # tree's own parser. Every conflict is MADE by `git merge-file --diff3` and resolved through `resolve_text` with
    # the path, the way `merge` reaches the policy; every verdict is `postcondition(…, "tree")` with the real parser ──
    def _mf(base, ours, theirs):
        d = Path(tempfile.mkdtemp(prefix="batch-ci-tree-"))
        try:
            for n, x in (("o", ours), ("b", base), ("t", theirs)):
                (d / n).write_text(x)
            r = subprocess.run(["git", "merge-file", "-p", "--diff3", "-L", "ours", "-L", "base", "-L", "theirs",
                                str(d / "o"), str(d / "b"), str(d / "t")], capture_output=True, text=True)
            return r.returncode, r.stdout
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def _union(base, ours, theirs, path="docs/features.md"):      # conflicted by git, resolved by the policy
        rc, text = _mf(base, ours, theirs)
        return guarded(lambda: resolve_text(path, text)) if rc > 0 else f"git merged it cleanly (rc {rc})"

    def _clean(base, ours, theirs):                                 # a merge git makes with no conflict
        rc, text = _mf(base, ours, theirs)
        return text if rc == 0 else f"git conflicted (rc {rc})"

    _fh = "# Feature map\n\n## PRODUCT\nslug: product\nfor: The product.\n\n"
    _u1b = _fh + "### alpha\nfor: Alpha does one thing.\n"
    _u1o, _u1t = _u1b + "\n#### a-ours\nfor: Ours' part.\n", _u1b + "\n#### a-theirs\nfor: Theirs' part.\n"
    _u1 = _union(_u1b, _u1o, _u1t)
    case("features union: two added nodes keep their own fields",
         (isinstance(_u1, str) and "#### a-ours\nfor: Ours' part." in _u1 and "#### a-theirs\nfor: Theirs' part." in _u1
          and _u1.index("a-ours") < _u1.index("a-theirs"), pc(_u1b, _u1o, _u1t, _u1, "tree")), (True, []))
    _u2b = _fh + "### bravo\nfor: Bravo.\n"
    _u2s = _u2b + "\n#### b-same\nfor: The same part.\n"
    _u2c = ("<<<<<<< ours\n" + _u2s + "||||||| base\n" + _u2b + "=======\n" + _u2s + ">>>>>>> theirs\n")
    _u2 = guarded(lambda: resolve_text("docs/features.md", _u2c))
    case("features union: the same node added twice ejects",
         "P1" in clauses(pc(_u2b, _u2s, _u2s, _u2, "tree")), True)
    _u3b = (_fh + "### charlie\nfor: Charlie.\n\n#### c1\nfor: C one.\n\n#### c2\nfor: C two.\n\n#### c3\n"
            "for: C three.\n\n### delta\nfor: Delta.\n\n#### d1\nfor: D one.\n")
    _u3t = _u3b.replace("for: Charlie.\n", "for: Charlie.\nadrs: 0003\n")
    _u3o = _u3b.replace("for: C three.\n", "for: C three.\n\n#### c4\nfor: C four.\n")
    _u3 = _clean(_u3b, _u3o, _u3t)
    case("features union: a distant edit and an addition both survive",
         ("adrs: 0003" in _u3 and "#### c4" in _u3, pc(_u3b, _u3o, _u3t, _u3, "tree")), (True, []))
    _u4b = _fh + "### echo\nfor: Echo.\n\n#### e1\nfor: E one.\n"
    case("features union: an edit inside the hunk is refused",
         "edited or deleted" in (refusal(lambda: resolve_text("docs/features.md", _mf(
             _u4b, _u4b.replace("for: E one.", "for: E one, edited."),
             _u4b + "\n#### e2\nfor: E two.\n")[1])) or ""), True)
    _u5b = _fh + "### foxtrot\nfor: Foxtrot.\n"
    case("features union: two edits of one field are refused",
         "edited or deleted" in (refusal(lambda: resolve_text("docs/features.md", _mf(
             _u5b, _u5b.replace("for: Foxtrot.", "for: Foxtrot, ours."),
             _u5b.replace("for: Foxtrot.", "for: Foxtrot, theirs."))[1])) or ""), True)
    _u6b = _fh + "### golf\nfor: Golf.\n\n#### g1\nfor: G one.\n"
    _u6o = _u6b + "\n#### g2\nfor: G two.\n"
    case("features union: a lost base line is a violation",
         "P3" in clauses(pc(_u6b, _u6o, _u6b, _u6o.replace("for: G one.\n", ""), "tree")), True)
    _u7b = _fh + "### hotel\nstate: built\nfor: Hotel.\nadrs: 0001\n"
    _u7o = _u7b.replace("state: built", "state: absent")
    _u7t = _u7b.replace("adrs: 0001", "adrs: 0001, 0004")
    _u7 = _clean(_u7b, _u7o, _u7t)
    case("features union: edits of two fields of one node both survive",
         ("state: absent" in _u7 and "adrs: 0001, 0004" in _u7, pc(_u7b, _u7o, _u7t, _u7, "tree")), (True, []))
    _u8 = _mf(_u1b, _u1o, _u1t)[1]
    _u8r = guarded(lambda: resolve_text("docs/features.md", _u8))
    case("features union: dispatch is by path",
         (_u8r == _u1 and not _u8r.startswith("raised") and "<<<<<<<" not in _u8r and "#### a-theirs" in _u8r,
          "not an append-only file" in (refusal(lambda: resolve_text("docs/other.md", _u8)) or "")), (True, True))
    _p8b = _fh + "### india\nfor: India.\n\n#### i1\nfor: I one.\n\n#### i2\nfor: I two.\n"
    _p8t = _p8b.replace("for: I one.\n", "for: I one.\n\n### juliet\nfor: Juliet.\n")
    _p8o = _p8b + "\n#### i3\nfor: I three.\n"
    _p8o2 = _p8b.replace("for: India.\n", "for: India.\n\n#### i3\nfor: I three.\n")
    _p8a, _p8c = pc(_p8b, _p8o, _p8t, _clean(_p8b, _p8o, _p8t), "tree"), pc(
        _p8b, _p8o2, _p8t, _clean(_p8b, _p8o2, _p8t), "tree")
    case("tree P8: a clean merge that re-parents a node ejects",
         (named(_p8a, "P8", "i3.parent"), any("i2." in v for v in _p8a) if isinstance(_p8a, list) else _p8a, _p8c),
         (True, False, []))

    def tree_words(line):                           # P8's words about a tree whose node holds `line`
        bad = pc(_p8b, _p8b, _p8b, _p8b.replace("for: I one.\n", "for: I one.\n" + line + "\n"), "tree")
        return " ".join(v for v in bad if v.startswith("P8")) if isinstance(bad, list) else bad
    case("backlog #1062: a tree line that does not parse is shown without its user part, though the parser cuts it",
         [("neither a field" in said, "https://" + host in said, "sam" in said, secret[:4] in said)
          for secret, host in (("s3cret" * 9, "h.test"), ("other" * 12, "g.test"))
          for said in (tree_words(f"see https://sam:{secret}@{host}/r"),)], [(True, True, False, False)] * 2)

    def only_raw(text):                             # a parser with a problem only where an address keeps its user part
        import types
        keep = globals()["_features"]
        globals()["_features"] = lambda: types.SimpleNamespace(
            parse_features=lambda t: ([], ["bad: " + t] if "@" in t else []))
        try:
            return guarded(lambda: _tree_violations("", "", "", text))
        finally:
            globals()["_features"] = keep
    case("backlog #1062: a tree that parses only once a user part is gone still ejects, and the line is not shown",
         [only_raw(text) for text in ("https://sam:s3cret@h.test", "https://tok@g.test", "https://h.test")],
         [["P8 the merged tree does not parse: a line that holds the user part of an address, not shown"]] * 2 + [[]])
    _p9b = _fh + "### kilo\nfor: Kilo.\n\n#### k1\nfor: K one.\n"
    _p9x, _p9y = _p9b + "\n### lima\nfor: Lima.\n", _p9b + "\n#### k2\nfor: K two.\n"
    _p9a, _p9c = _union(_p9b, _p9x, _p9y), _union(_p9b, _p9y, _p9x)
    case("tree P8: a union that re-parents a node ejects",
         (named(pc(_p9b, _p9x, _p9y, _p9a, "tree"), "P8", "k2.parent"), pc(_p9b, _p9y, _p9x, _p9c, "tree")),
         (True, []))
    _p10b = (_fh + "### mike\nfor: Mike.\n\n#### m1\nfor: M one.\n\n## OPERATIONS\nslug: operations\n"
             "for: Running it.\n\n### november\nfor: November.\n")
    _p10t = _p10b.replace("#### m1\n", "### oscar\nfor: Oscar.\n\n#### m1\n")
    _p10o = _p10b + "\n#### n1\nfor: N one.\n"
    _p10 = _clean(_p10b, _p10o, _p10t)
    case("tree P8: a one-sided re-parenting survives",
         ("### oscar" in _p10 and "#### n1" in _p10, pc(_p10b, _p10o, _p10t, _p10, "tree")), (True, []))
    _p11b = _fh + "### papa\nfor: Papa.\n\n#### p1\nfor: P one.\n"
    _p11o = _p11b.replace("#### p1\n", "### quebec\nfor: Quebec.\n\n#### p1\n")
    _p11t = _p11b.replace("#### p1\n", "### romeo\nfor: Romeo.\n\n#### p1\n")
    _p11r = _p11b.replace("#### p1\n", "### quebec\nfor: Quebec.\n\n### romeo\nfor: Romeo.\n\n#### p1\n")
    case("tree P8: both sides re-parenting one node is refused",
         named(pc(_p11b, _p11o, _p11t, _p11r, "tree"), "P8", "both sides changed p1.parent"), True)
    _p12b = _fh + "### sierra\nfor: Sierra.\n\n#### s1\nfor: S one.\n"
    _p12o, _p12t = _p12b + "\n#### s-added\nfor: Added under sierra.\n", _p12b + "adrs: 0003\n"
    _p12 = _union(_p12b, _p12o, _p12t)
    _p12v = pc(_p12b, _p12o, _p12t, _p12, "tree")
    case("tree P8: a field line keeps its node",
         (named(_p12v, "P8", "s1.adrs"), named(_p12v, "P8", "s-added.adrs"), pc(_p12b, _p12o, _p12t, _p12, "blocks")),
         (True, True, []))
    _p13b = _fh + "### tango\nfor: Tango.\n\n### uniform\nfor: Uniform.\n"
    _p13t = _p13b + "\n#### u1\nfor: U one.\n"
    _p13o = _p13b.replace("for: Tango.\n", "for: Tango.\n\n#### t1\nfor: T one, which wraps\nonto a prose line.\n")
    _p13ok = _p13b.replace("for: Tango.\n", "for: Tango.\n\n#### t1\nfor: T one.\n")
    _p13wb = _p13b.replace("for: Tango.\n", "for: Tango, which wraps\nonto a prose line.\n")
    _p13wo, _p13wt = _p13wb.replace("onto a prose line.\n", ""), _p13wb + "\n#### u1\nfor: U one.\n"
    case("tree P8: a result the parser refuses ejects",
         (named(pc(_p13b, _p13o, _p13t, _clean(_p13b, _p13o, _p13t), "tree"), "P8", "does not parse"),
          pc(_p13b, _p13ok, _p13t, _clean(_p13b, _p13ok, _p13t), "tree"),
          named(pc(_p13wb, _p13wo, _p13wt, _clean(_p13wb, _p13wo, _p13wt), "tree"), "P8", "base tree does not parse")),
         (True, [], True))
    _keepf = FEATURES_PARSER
    try:
        globals()["FEATURES_PARSER"] = "no-such-parser.py"
        sys.modules.pop("_batch_ci_features", None)
        _p14t, _p14b = pc(_u1b, _u1o, _u1t, _u1, "tree"), pc(_u1b, _u1o, _u1t, _u1, "blocks")
        case("tree P8: a parser that cannot load is CANNOT RUN",
             (isinstance(_p14t, str) and _p14t.startswith("raised CannotRun") and FEATURES_PARSER in _p14t, _p14b),
             (True, []))
    finally:
        globals()["FEATURES_PARSER"] = _keepf
        sys.modules.pop("_batch_ci_features", None)
    _two = ("# t\n<<<<<<< ours\n" + r1 + "\n||||||| base\n=======\n" + r2 + "\n>>>>>>> theirs\nmid\n"
            "<<<<<<< ours\n" + r3 + "\n||||||| base\n=======\n| 4 | f | x |\n>>>>>>> theirs\n")
    case("a whole file with two hunks resolves, and no marker survives",
         guarded(lambda: resolve_text("docs/backlog.md", _two)),
         "# t\n" + r1 + "\n" + r2 + "\nmid\n" + r3 + "\n| 4 | f | x |\n")
    case("a file not in UNION_FILES is refused, whatever its conflict",
         refused(lambda: resolve_text("scripts/x.py", "<<<<<<< o\nx\n||||||| b\n=======\ny\n>>>>>>> t\n")), True)

    # ── membership, attribution, bisection ──
    _h = "a" * 40
    case("a batch merge commit's subject and parents name its member",
         guarded(lambda: parse_member(merge_message(12, _h), ["p" * 40, _h])), (12, _h))
    case("...a subject whose SHA is not the second parent is not a member",
         guarded(lambda: parse_member(merge_message(7, "c" * 40), ["p" * 40, "b" * 40])), None)
    _entries = [("scripts/mutations/a.json", {"name": "drop the guard", "file": "scripts/a.py"}),
                ("scripts/mutations/b.json", {"name": "flip the sign", "file": "scripts/b.py"})]
    _log = ("mutation-sweep (2)\tstep\t2026Z mutation SURVIVED — drop the guard: the suite stayed green, so no\n"
            "mutation-sweep (3)\tstep\t2026Z CANNOT RUN — control run of scripts/b.py did not prove the suite\n")
    case("a SURVIVED line and a red CONTROL line are each read back to their manifest and target",
         guarded(lambda: [sorted(f["paths"]) for f in failures(_log, _entries)]),
         [["scripts/a.py", "scripts/mutations/a.json"], ["scripts/b.py", "scripts/mutations/b.json"]])
    _fl_entries = [("scripts/mutations/a.json", {"name": "benign", "file": "scripts/a.py"}),
                   ("scripts/mutations/b.json", {"name": "real", "file": "scripts/b.py"})]
    _fl_log = ("mutation-sweep (2)\tstep\t2026Z mutation FLAKY — benign: SURVIVED its first run, then KILLED on its one "
               "re-run in a fresh tree (by 'c'). Not red\n"
               "mutation-sweep (2)\tstep\t2026Z mutation SURVIVED — real: the suite stayed green, so no\n")
    case("⭐ #495 r1 Codex 5: a green FLAKY line is NOT a failure — only the SURVIVED owner is ejected, never both",
         guarded(lambda: attribute(failures(_fl_log, _fl_entries), {1: {"scripts/a.py"}, 2: {"scripts/b.py"}})),
         ("eject", [2]))
    # The lines a red control quotes from its suite, as the harness prints them, in the forms a log gives them.
    _qt = _selector().failing_cases("[FAIL] the report: got 'CANNOT RUN — control run of scripts/b.py did not pass'\n"
                                    "[FAIL] a name: got \"mutation 'flip the sign': SURVIVED\"\n"
                                    "[FAIL] one more: got 'CANNOT RUN — scripts/b.py is no longer green AFTER'\n", "")
    _ql = ("  ✗ CANNOT RUN — control run of scripts/a.py did not pass. Treat this run as NOT CHECKED.\n    " + _qt
           + "9/12 passed\n").split("\n")
    _qf = lambda pre, more=(): [f["what"] for f in failures("\n".join(pre + l for l in [*_ql, *more]), _entries)]  # noqa: E731
    _qs = "mutation-sweep (2)\tUNKNOWN STEP\t2026-12-22T00:40:45.7426381Z "
    case("⭐ #1090 r1 CL-3: in a job log a line quoted from a red suite is not a second failure; the red control still is",
         guarded(lambda: (_qt.count("\n      > "), _qf(_qs))), (3, ["scripts/a.py"]))
    case("⭐ #1090 r1 CL-3: ...nor in a log with no job, step or time in front of a line",
         guarded(lambda: _qf("")), ["scripts/a.py"])
    case("#1090 r1 CL-3: a real report line right after the quoted ones is still read, in both forms",
         guarded(lambda: [_qf(p, ["  ✗ mutation SURVIVED — flip the sign: the suite stayed green, so no"]) for p in (_qs, "")]),
         [["flip the sign", "scripts/a.py"]] * 2)
    case("⭐ #1090 r1 CL-3: a mutation whose NAME holds `> ` is still read as a failure, in both forms",
         guarded(lambda: [[f["what"] for f in failures(p + "  ✗ mutation SURVIVED — the limit goes from  > 3 to  > 4: the suite "
                                                       "stayed green, so no\n", [("scripts/mutations/a.json", {
                                                           "name": "the limit goes from  > 3 to  > 4", "file": "scripts/a.py"})])]
                          for p in (_qs, "")]), [["the limit goes from  > 3 to  > 4"]] * 2)
    case("a log naming no known mutation reads as NO failure (and so bisects)",
         guarded(lambda: failures("something else went red", _entries[1:])), [])
    _f = [{"what": "drop the guard", "paths": {"scripts/a.py", "scripts/mutations/a.json"}}]
    case("the ONE PR whose diff touches the target is ejected",
         guarded(lambda: attribute(_f, {3: {"scripts/a.py"}, 9: {"docs/x.md"}})), ("eject", [3]))
    case("...touching only the MANIFEST owns it too",
         guarded(lambda: attribute(_f, {3: {"docs/x.md"}, 9: {"scripts/mutations/a.json"}})), ("eject", [9]))
    case("two PRs touching it -> bisect, never a guess",
         guarded(lambda: attribute(_f, {3: {"scripts/a.py"}, 9: {"scripts/mutations/a.json"}})[0]), "bisect")
    case("no PR touching it -> bisect", guarded(lambda: attribute(_f, {3: {"docs/x.md"}})[0]), "bisect")
    case("nothing read from the log -> bisect", guarded(lambda: attribute([], {3: {"scripts/a.py"}})[0]), "bisect")
    case("bisection drops one PR at a time, newest first",
         guarded(lambda: (bisection_order([3, 12, 9]), bisection_order([1, 2]))), ([12, 9, 3], [2, 1]))

    # ── C5 / R1-F5 / R2-F2: a failure is owned by every member whose diff REACHES its target (the harness's rule) ──
    _sel = guarded(_selector)
    _sm = getattr(_sel, "select_manifests", None)
    _H = frozenset({"scripts/check-plan-code.py", ".github/workflows/ci.yml"})
    _src = {"scripts/a.py": "import os\nfrom lib_helper import h\n",
            "scripts/check-merge-ready.py": 'WORKFLOW_DIR = ROOT / ".github" / "workflows"\n',
            "scripts/t.py": "import os, helper2\nm = importlib.import_module('helper3')\n"
                            "subprocess.run(['bash', '.claude/hooks/h.sh'])\nX = load('scripts/ci/sub.py')\n",
            "scripts/unrelated.py": "Z = 3\n"}
    _mods = {**_src, "scripts/lib_helper.py": "import json\n", "scripts/helper2.py": "", "scripts/helper3.py": ""}

    def _att(found, diffs):
        return attribute(found, diffs, reached(_sm, diffs, _src, _H, _mods))
    _fa = [{"what": "drop the guard", "paths": {"scripts/a.py", "scripts/mutations/a.json"}, "targets": {"scripts/a.py"}}]
    case("⛔ C5: one PR edits the manifest, ANOTHER breaks a helper the target imports -> BISECT, never eject the first",
         guarded(lambda: _att(_fa, {3: {"scripts/mutations/a.json"}, 9: {"scripts/lib_helper.py"}})[0]), "bisect")
    case("...the ONLY member reaching the target (here through the helper) is ejected",
         guarded(lambda: _att(_fa, {3: {"app/x.ts"}, 9: {"scripts/lib_helper.py"}})), ("eject", [9]))
    case("...a member touching the HARNESS reaches every target -> bisect",
         guarded(lambda: _att(_fa, {3: {"scripts/a.py"}, 9: {"scripts/check-plan-code.py"}})[0]), "bisect")
    case("...a file the target does not reach owns nothing",
         guarded(lambda: _att(_fa, {3: {"scripts/a.py"}, 9: {"scripts/unrelated.py"}})), ("eject", [3]))
    _fc = [{"what": "scripts/check-merge-ready.py", "paths": {"scripts/check-merge-ready.py"},
            "targets": {"scripts/check-merge-ready.py"}}]
    case("⛔ R2-F2: a WORKFLOW edit reaches check-merge-ready (it reads .github/workflows): its red BISECTS, and the "
         "innocent member that edited check-merge-ready is never ejected",
         guarded(lambda: _att(_fc, {3: {"scripts/check-merge-ready.py"}, 9: {".github/workflows/schema-gates.yml"}})),
         ("bisect", "'scripts/check-merge-ready.py' is touched by 2 member(s) [3, 9], not exactly one"))
    _ft = [{"what": "t", "paths": {"scripts/t.py"}, "targets": {"scripts/t.py"}}]
    case("⛔ R2-F2: a hook script, `import a, b`'s second name, an `import_module` name and a nested `.py` path each "
         "reach the target, so the member editing the target is never the sole owner",
         guarded(lambda: [_att(_ft, {3: {"scripts/t.py"}, 9: {c}})[0] for c in
                          (".claude/hooks/h.sh", "scripts/helper2.py", "scripts/helper3.py", "scripts/ci/sub.py")]),
         ["bisect"] * 4)
    case("R2-F2: a member the selector answers FULL for (None) is kept as None — it reaches every target",
         guarded(lambda: reached(lambda *a, **k: (None, ["full"]), {7: {"package.json"}}, {"scripts/q.py": ""},
                                 frozenset({"scripts/h.py"}), {"scripts/m.py": ""})), {7: None})
    case("R2-F2: the selector that decides is the sweep harness's own (`check-plan-code.select_manifests`)",
         guarded(lambda: (_sel.__file__ == str(Path(__file__).resolve().parent / SELECTOR),
                          _sm.__name__)), (True, "select_manifests"))

    # ── R1-F1: what check-merge-ready's answer admits ──
    _ok = "  ok  dashboard entry    rc=0  fine\n"
    _dirty = _ok + "  NO  mergeability       rc=1  mergeStateStatus is DIRTY\n\nNOT READY — mergeability\n"
    case("READY (rc 0) admits", guarded(lambda: merge_ready_admits(0, _ok + "\nREADY — every gate\n", False)[0]), True)
    case("⛔ HOLD (rc 3) never admits", guarded(lambda: merge_ready_admits(
        3, _ok + "  HOLD needs a deploy first\n\nHOLD — ready by every gate\n", True)), (False, "HOLD — HOLD needs a deploy first; HOLD — ready by every gate"))
    case("⛔ a HOLD line refuses even under a NOT READY rc (final_verdict reports rc 1 then, and prints the holds)",
         guarded(lambda: merge_ready_admits(1, _dirty + "  HOLD NO-REVIEW: declared\n", True)[0]), False)
    case("NOT READY only because it is DIRTY admits while assembling (the batch resolves or ejects the conflict)",
         guarded(lambda: merge_ready_admits(1, _dirty, True)[0]), True)
    case("...but never where READY is required (immediately before a merge)",
         guarded(lambda: merge_ready_admits(1, _dirty, False)[0]), False)
    case("...DIRTY together with ANY other failure does not admit",
         guarded(lambda: merge_ready_admits(1, _dirty + "  NO  review recorded    rc=1  no round\n", True)[0]), False)
    case("...nor a mergeability note that is DIRTY and something else (a draft)",
         guarded(lambda: merge_ready_admits(
             1, "  NO  mergeability       rc=1  it is a DRAFT; mergeStateStatus is DIRTY\n", True)[0]), False)
    case("CANNOT RUN (rc 2) does not admit, and says so",
         guarded(lambda: merge_ready_admits(2, "CANNOT RUN — no gh\n", True)),
         (False, "check-merge-ready says CANNOT RUN: CANNOT RUN — no gh"))
    case("an rc 1 with no line it can read does not admit (it fails CLOSED on its own parse)",
         guarded(lambda: merge_ready_admits(1, "garbled\n", True)[0]), False)

    # ── R2-F3: which members' READY rests on exact-tree answers ──
    case("R2-F3: a verdict with a non-empty `loosening_answers` binds a member's READY to its exact tree; an empty "
         "one, a non-JSON one, an unreadable one and a file outside the verdicts do not",
         guarded(lambda: answer_records({VERDICT_DIR + "a.json": '{"loosening_answers": {"x": "not a loosening"}}',
                                         VERDICT_DIR + "b.json": '{"loosening_answers": {}}',
                                         VERDICT_DIR + "c.json": "not json", VERDICT_DIR + "e.json": None,
                                         "docs/d.json": '{"loosening_answers": {"x": "y"}}'})),
         [VERDICT_DIR + "a.json"])
    case("R2-F3: ...a member that changes no verdict at all is not answer-bound",
         guarded(lambda: answer_records({"docs/backlog.md": "| 1 | x |"})), [])
    case("R2-F3: VERDICT_DIR is check-merge-ready's own (an independent copy, checked against the original)",
         guarded(lambda: re.search(r'^VERDICT_DIR = "([^"]+)"', (Path(__file__).resolve().parent
                                   / Path(MERGE_READY).name).read_text(encoding="utf-8"), re.M).group(1)), VERDICT_DIR)

    # ── C3 / R1-F4: which run decides, and what it decides ──
    def _r(num, concl, att=1, st="completed", rid=None):
        return {"databaseId": rid or num * 10 + att, "number": num, "attempt": att, "status": st, "conclusion": concl}
    case("⛔ C3: the LATEST run decides — highest number, whatever order gh listed them in",
         guarded(lambda: (latest_run([_r(5, "success"), _r(6, "failure")])["conclusion"],
                          latest_run([_r(6, "failure"), _r(5, "success")])["conclusion"])), ("failure", "failure"))
    case("...and within one run number, the highest attempt",
         guarded(lambda: latest_run([_r(5, "success", 1), _r(5, "failure", 2)])["conclusion"]), "failure")
    case("...no run is None", guarded(lambda: latest_run([])), None)
    case("...a run with no number is CANNOT RUN, never guessed by list order",
         guarded(lambda: latest_run([{"databaseId": 1}])), "raised CannotRun: a CI run without a readable run number")
    case("classify: no run, and a run still in progress, are NO VERDICT",
         guarded(lambda: (classify(None, [])[0], classify(_r(1, None, st="in_progress"), [])[0])), ("none", "none"))
    case("⛔ R1-F4: a cancelled, skipped, stale or action_required run is NO VERDICT, and says re-run",
         guarded(lambda: [(classify(_r(1, c), [])[0], f"ended {c}: it measured nothing" in classify(_r(1, c), [])[1])
                          for c in ("cancelled", "skipped", "stale", "action_required")]),
         [("none", True)] * 4)
    case("⛔ R1-F4: a failed run whose shards were only CANCELLED (a timeout reads so) is NO VERDICT, not red",
         guarded(lambda: classify(_r(1, "failure"), [{"name": "mutation-sweep (3)", "conclusion": "cancelled"},
                                                     {"name": SWEEP_AGGREGATE, "conclusion": "failure"}])[0]), "none")
    case("a failed run with a FAILED job is RED, naming it (the aggregate aside)",
         guarded(lambda: classify(_r(1, "failure"), [{"name": "mutation-sweep (2)", "conclusion": "failure"},
                                                     {"name": SWEEP_AGGREGATE, "conclusion": "failure"}])),
         ("red", ["mutation-sweep (2)"]))
    case("⛔ #1021 r1 C1-M1: a verify HALF timed out (cancelled) and the aggregate `verify` failed -> NO VERDICT, "
         "never red: the aggregate measures nothing itself",
         guarded(lambda: classify(_r(1, "failure"), [{"name": "verify-1", "conclusion": "cancelled"},
                                                     {"name": "verify-2", "conclusion": "success"},
                                                     {"name": "verify", "conclusion": "failure"}])[0]), "none")
    case("#1021 r1 C1-M1: ...but every half SUCCEEDED and the aggregate failed -> RED naming `verify` (its own red is "
         "real: re-running it forever would never pass)",
         guarded(lambda: classify(_r(1, "failure"), [{"name": "verify-1", "conclusion": "success"},
                                                     {"name": "verify-2", "conclusion": "success"},
                                                     {"name": "verify", "conclusion": "failure"}])),
         ("red", ["verify"]))
    case("#1021 r2 C2-3: a SKIPPED verify half under a failed aggregate -> NO VERDICT whose message names the half "
         "as skipped, never `cancelled or timed out: none`",
         guarded(lambda: classify(_r(1, "failure"), [{"name": "verify-1", "conclusion": "skipped"},
                                                     {"name": "verify-2", "conclusion": "success"},
                                                     {"name": "verify", "conclusion": "failure"}])),
         ("none", "run 11 ended failure but no job FAILED (did not succeed: verify-1 skipped; a shard past its timeout "
                  "reads as cancelled). Re-run it (gh run rerun 11)"))
    case("⛔ R2-F4: the first red at a tip (attempt 1, no other red run there) is re-run before any bisect",
         guarded(lambda: [first_red(_r(4, "failure"), [_r(4, "failure")]),
                          first_red(_r(4, "failure"), [_r(3, "success"), _r(4, "failure")]),
                          first_red(_r(4, "failure", att=2), [_r(4, "failure", att=2)]),
                          first_red(_r(4, "failure"), [_r(3, "failure"), _r(4, "failure")])]),
         [True, True, False, False])
    case("...a timed_out run with a failed job is RED too; success is GREEN",
         guarded(lambda: (classify(_r(1, "timed_out"), [{"name": "verify", "conclusion": "failure"}])[0],
                          classify(_r(1, "success"), [])[0])), ("red", "green"))

    # ── end to end, over real git repositories and a fake gh ──
    ran_to_end("the end-to-end fixture ran to completion", lambda: _e2e(case))

    if fail:
        print(f"\n{ok} passed, {fail} FAILED")
        return 1
    print(f"\n{ok}/{ok + fail} self-test cases passed")
    return 0


def _fx(cwd, *args) -> str:
    r = subprocess.run(["git", *args], capture_output=True, text=True, cwd=str(cwd))
    if r.returncode:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr.strip()}")
    return r.stdout.strip()


def _said_with_users(limit: int) -> str:
    """A child's words with a user and a secret in two addresses: one at the start, one across character `limit`."""
    text = "see https://sam:s3cret@example.test/r "
    return text + "x" * (limit - 40 - len(text)) + "https://sam:" + "s3cret" * 10 + "@late.test/r" + "y" * 1500


class _FakeGitHub:
    """`gh` for the end-to-end cases: PRs, CI runs and squash merges over a bare `origin` repository. It also
    answers `check-merge-ready.py` (`merge_ready`): READY when GitHub could squash the head, else NOT READY only
    because it is DIRTY — unless a case sets `ready_override[n]`."""

    def __init__(self, origin: Path):
        self.origin = origin
        self.prs: dict[int, dict] = {}
        self.green_heads: set[str] = set()          # heads whose required checks passed
        self.runs: list[dict] = []
        self.jobs: dict[int, list] = {}
        self.logs: dict[int, str] = {}
        self.calls: list[list[str]] = []
        self.tamper = False                         # a squash whose tree is NOT what was asked for
        self.refuse_merge = False                   # gh refuses every merge
        self.ready_override: dict[int, tuple] = {}
        self.ready_calls: list[tuple] = []
        self.on_ready = None                        # called as on_ready(n) while check-merge-ready "runs"
        self.unknown_views: dict[int, int] = {}     # PR -> how many more `pr view`s read mergeability UNKNOWN
        self._n = 0

    def add_run(self, branch, sha, conclusion="success", status="completed", workflow="CI"):
        self._n += 1
        self.runs.append({"databaseId": 100 + self._n, "number": self._n, "attempt": 1, "headBranch": branch,
                          "headSha": sha, "status": status, "conclusion": conclusion, "event": "push",
                          "workflow": workflow})
        return 100 + self._n

    def green(self, branch, sha):
        for wf in WORKFLOWS:
            self.add_run(branch, sha, workflow=wf)

    def head(self, n):
        return _fx(self.origin, "rev-parse", f"refs/heads/{self.prs[n]['branch']}")

    def _squash_tree(self, head):
        r = subprocess.run(["git", "merge-tree", "--write-tree", "refs/heads/master", head],
                           capture_output=True, text=True, cwd=str(self.origin))
        return r.stdout.split("\n")[0].strip() if r.returncode == 0 else None

    def merge_ready(self, cmd, cwd):
        n, head = int(cmd[cmd.index("--pr") + 1]), _fx(cwd, "rev-parse", "HEAD")
        self.ready_calls.append((n, head))
        if self.on_ready:
            self.on_ready(n)
        if n in self.ready_override:
            rc, text = self.ready_override[n]
        elif self._squash_tree(head) is None:
            rc, text = 1, "  NO  mergeability       rc=1  mergeStateStatus is DIRTY\n\nNOT READY — mergeability\n"
        else:
            rc, text = 0, "  ok  mergeability       rc=0  open, CLEAN\n\nREADY — every gate\n"
        return subprocess.CompletedProcess(cmd, rc, text, "")

    def __call__(self, cmd):
        self.calls.append(cmd)
        a = cmd[1:]

        def ok(s):
            return subprocess.CompletedProcess(cmd, 0, s, "")

        def no(s):
            return subprocess.CompletedProcess(cmd, 1, "", s)

        if a[:2] == ["pr", "list"]:
            rows = []
            for n, p in self.prs.items():
                if p["state"] != "OPEN":
                    continue
                h = self.head(n)
                rows.append({"number": n, "isDraft": False, "baseRefName": p.get("base", "master"),
                             "isCrossRepository": False, "headRefOid": h, "headRefName": p["branch"],
                             "statusCheckRollup": [{"__typename": "CheckRun", "name": c, "status": "COMPLETED",
                                                    "conclusion": "SUCCESS" if h in self.green_heads else "FAILURE"}
                                                   for c in REQUIRED_CHECKS]})
            return ok(json.dumps(rows))
        if a[:2] == ["pr", "view"]:
            n = int(a[2])
            p, h = self.prs[n], self.head(n)
            mss = "CLEAN" if self._squash_tree(h) else "DIRTY"
            if mss == "CLEAN" and h not in self.green_heads:
                mss = "BLOCKED"
            if self.unknown_views.get(n, 0) > 0:
                self.unknown_views[n] -= 1
                mss = "UNKNOWN"
            return ok(json.dumps({"state": p["state"], "baseRefName": p.get("base", "master"), "headRefOid": h,
                                  "headRefName": p["branch"], "mergeStateStatus": mss}))
        if a[:2] == ["pr", "merge"]:
            n = int(a[2])
            want = a[a.index("--match-head-commit") + 1]
            h = self.head(n)
            if self.refuse_merge:
                return no("GraphQL: " + _said_with_users(291))
            if want != h:
                return no(f"head {h} does not match {want}")
            if h not in self.green_heads:
                return no("required status checks have not passed")
            tree = self._squash_tree(h)
            if tree is None:
                return no("Pull request is not mergeable: the merge commit cannot be cleanly created")
            if self.tamper:
                blob = subprocess.run(["git", "hash-object", "-w", "--stdin"], input="extra\n", capture_output=True,
                                      text=True, cwd=str(self.origin)).stdout.strip()
                listing = _fx(self.origin, "ls-tree", tree) + f"\n100644 blob {blob}\textra.txt\n"
                tree = subprocess.run(["git", "mktree"], input=listing, capture_output=True, text=True,
                                      cwd=str(self.origin)).stdout.strip()
            c = _fx(self.origin, "commit-tree", tree, "-p", "refs/heads/master", "-m", f"squash PR #{n}")
            _fx(self.origin, "update-ref", "refs/heads/master", c)
            self.prs[n]["state"] = "MERGED"
            return ok("")
        if a[:2] == ["run", "list"]:
            br, wf = a[a.index("--branch") + 1], a[a.index("--workflow") + 1]
            return ok(json.dumps([r for r in reversed(self.runs) if r["headBranch"] == br and r["workflow"] == wf]))
        if a[:2] == ["run", "view"]:
            rid = int(a[2])
            if "--log-failed" in a:
                log = self.logs.get(rid, "")
                return no(_said_with_users(200)) if log is None else ok(log)     # None: gh cannot give the log
            return ok(json.dumps({"jobs": self.jobs.get(rid, [])}))
        return no(f"fake gh: unhandled {a}")


def _e2e(case) -> None:
    td = Path(tempfile.mkdtemp(prefix="batch-ci-"))
    pause, tmp = _pause, tempfile.tempdir
    (td / "tmp").mkdir()
    tempfile.tempdir = str(td / "tmp")              # this suite's own: another run's temporary folders are not counted
    try:
        _e2e_body(case, td)
        _e2e_union(case, td)
    finally:
        globals()["_pause"], tempfile.tempdir = pause, tmp
        shutil.rmtree(td, ignore_errors=True)


def _plus_file(cwd, tree: str, name: str) -> str:
    """`tree` with one more file, `name`: a tree that differs from the one asked for (fixture helper)."""
    blob = subprocess.run(["git", "hash-object", "-w", "--stdin"], input="bogus\n", capture_output=True,
                          text=True, cwd=str(cwd)).stdout.strip()
    listing = _fx(cwd, "ls-tree", tree) + f"\n100644 blob {blob}\t{name}\n"
    return subprocess.run(["git", "mktree"], input=listing, capture_output=True, text=True,
                          cwd=str(cwd)).stdout.strip()


def _e2e_body(case, td: Path) -> None:
    origin, dev, root = td / "origin.git", td / "dev", td / "root"
    _fx(td, "init", "-q", "--bare", "-b", "master", str(origin))
    _fx(td, "clone", "-q", str(origin), str(dev))
    (dev / "docs" / "reviews" / "decision-scheme").mkdir(parents=True)
    (dev / "scripts" / "mutations").mkdir(parents=True)
    (dev / "docs" / "backlog.md").write_text("# Backlog\n\n| # | item |\n|---|---|\n| 1 | one |\n")
    (dev / "docs" / "dashboard-entries.md").write_text("# Entries\n\n## e0\nzero\n")
    (dev / "docs" / "stack.md").write_text("a\nb\nc\n")
    (dev / "scripts" / "a.py").write_text("from helper import H\nA = 1\n")
    (dev / "scripts" / "helper.py").write_text("H = 1\n")
    (dev / "scripts" / "x.py").write_text("X = 1\n")
    (dev / "scripts" / "docs_reader.py").write_text("D = ROOT / 'docs'\n")    # as the real gates read docs/
    for stem, entry_ in (("a", {"name": "drop the guard", "file": "scripts/a.py", "edits": [["A = 1", "A = 0"]]}),
                         ("x", {"name": "flip x", "file": "scripts/x.py", "edits": [["X = ", "X = -"]]}),
                         ("docs_reader", {"name": "d", "file": "scripts/docs_reader.py", "edits": [["D", "E"]]})):
        (dev / "scripts" / "mutations" / f"{stem}.json").write_text(json.dumps([{**entry_, "expect": "c"}]))
    _fx(dev, "add", "-A")
    _fx(dev, "commit", "-q", "-m", "base")
    _fx(dev, "push", "-q", "origin", "master")
    gh = _FakeGitHub(origin)

    def make_pr(n, edits, base="origin/master", branch=None):
        branch = branch or f"pr{n}"                 # backlog #940 r3 (CL3-L1): a real head branch is not `pr<N>`
        _fx(dev, "fetch", "-q", "origin")
        _fx(dev, "checkout", "-q", "-B", branch, base)
        for path, fn in edits.items():
            p = dev / path
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(fn(p.read_text() if p.exists() else ""))
        _fx(dev, "add", "-A")
        _fx(dev, "commit", "-q", "-m", f"PR {n}")
        _fx(dev, "push", "-q", "-f", "origin", branch)
        h = _fx(dev, "rev-parse", "HEAD")
        _fx(origin, "update-ref", f"refs/pull/{n}/head", h)
        gh.prs[n] = {"state": "OPEN", "branch": branch}
        gh.green_heads.add(h)
        return h

    def row(n):
        return lambda s: s + f"| {n} | item {n} |\n"

    def entry(n):
        return lambda s: s + f"\n## e{n}\nentry {n}\n"

    h1 = make_pr(1, {"docs/backlog.md": row(2), "docs/dashboard-entries.md": entry(1),
                     "scripts/a.py": lambda s: s + "B = 2\n", "scripts/x.py": lambda s: "X = 2\n"})
    h2 = make_pr(2, {"docs/backlog.md": row(3), "docs/dashboard-entries.md": entry(2),
                     "scripts/helper.py": lambda s: "H = 2\n"})
    make_pr(3, {"scripts/x.py": lambda s: "X = 3\n", "docs/backlog.md": row(4)})
    h10 = make_pr(10, {"docs/held.md": lambda s: "needs a deploy\n"})
    gh.ready_override[10] = (3, "  ok  CI                 rc=0  green\n  HOLD a migration deploys first\n\n"
                                "HOLD — ready by every gate, but the house rule's exceptions apply.\n")
    _fx(td, "clone", "-q", str(origin), str(root))
    hooks: dict = {}
    # backlog #811 Task 7: the CI capacity gate. A fake answers with `gate["rc"]` (an admit prints a fresh id) unless
    # `gate["real"]` routes the argv to the REAL gate; `order` is every argv this script ran, in order.
    gate: dict = {"rc": 0, "real": None, "ids": [], "say": None, "now": None}
    gate_calls: list = []
    order: list = []

    touched: list = []                              # every argv of this script that changed a LOCAL batch ref

    def local_batches():
        """{name: content} of every local `batch/` ref — a symbolic ref reads `ref: <its target>`, any other its sha.
        Asked of git, never read from `.git/refs` files: git 2.56 (CI) packs refs after a fetch, so the loose files
        vanish while no ref moved, and a file reader saw the fetch as touching three batch refs (PR #735's CI red)."""
        out = subprocess.run(["git", "for-each-ref", "--format=%(refname:lstrip=3)\t%(symref)\t%(objectname)",
                              "refs/heads/batch/"], cwd=root, capture_output=True, text=True, check=True).stdout
        return {n: (f"ref: {s}" if s else o) for n, s, o in (ln.split("\t") for ln in out.splitlines())}

    def fake_gate(cmd):
        gate_calls.append(cmd)
        if hooks.get("release_crash") and cmd[2] == "--release":
            raise OSError("the gate vanished\n(a fake release crash)")
        if hooks.get("release_crash_once") and cmd[2] == "--release":
            hooks.pop("release_crash_once")         # backlog #933 (4): only the FIRST release raises
            raise OSError("the gate vanished (a fake first-release crash)")
        if gate["real"] is not None:
            return gate["real"](cmd)
        if cmd[2] != "--ask":
            return subprocess.CompletedProcess(cmd, 0, "", "")
        if gate["say"] is not None:                 # the T7 round-1 fold: the gate's exact words, at `gate["rc"]`
            return subprocess.CompletedProcess(cmd, gate["rc"], gate["say"], "")
        if gate["rc"] == 0:
            gate["ids"].append(f"{len(gate['ids']) + 1:016x}")
            return subprocess.CompletedProcess(cmd, 0, f"CI capacity: admitted\n{gate['ids'][-1]}\n", "")
        said = {1: "CI capacity: 1 heavy run in flight, PR #9's", 2: "CI capacity: NOT RUN — gh exited 1"}
        return subprocess.CompletedProcess(cmd, gate["rc"], said.get(gate["rc"], "crashed") + "\n", "")

    def run(cmd, cwd=None):
        order.append(list(cmd))
        if hooks.get("at_push") and cmd[:2] == ["git", "push"]:
            hooks["at_push"]()                      # backlog #836: what the REAL gate holds as the push goes out
        was = local_batches()                       # before and after EACH command: made-then-deleted is seen too
        r = act(cmd, cwd)
        if local_batches() != was:
            touched.append(cmd[:4])
        for when, argvs in (("at_commit", (["git", "commit"], ["git", "commit-tree"])),
                            ("at_advanced", (["git", "merge", "--quit"],))):
            if hooks.get(when) and any(cmd[:len(a_)] == a_ for a_ in argvs):
                hooks.pop(when)(cwd)                # another session acts just after that command, once
        return r

    def act(cmd, cwd):
        if cmd[0] == "python3" and cmd[1].endswith(GATE):
            return fake_gate(cmd)
        if cmd[0] == "gh":
            return gh(cmd)
        if cmd[0] == "python3" and cmd[1].endswith(MERGE_READY):
            return gh.merge_ready(cmd, cwd)
        if hooks.get("push_crash") and cmd[:2] == ["git", "push"]:
            raise hooks["push_crash"]               # R3-CL-L1: an error that is NOT CannotRun, or a Ctrl-C
        if hooks.get("push_fails") and cmd[:2] == ["git", "push"]:
            return subprocess.CompletedProcess(cmd, 1, "", "fatal: the remote hung up (a fake push failure)")
        if hooks.get("write_tree_fails") and cmd[:2] == ["git", "write-tree"]:
            hooks["remove_crash"] = True            # backlog #933 (3): the clean-up that follows raises
            return subprocess.CompletedProcess(cmd, 1, "", "THE-REAL-FAILURE")
        if hooks.get("remove_crash") and cmd[1:3] == ["worktree", "remove"]:
            raise OSError("CLEANUP-ERROR\n(a fake clean-up crash)")
        r = subprocess.run(cmd, capture_output=True, text=True, cwd=str(cwd or root))
        if hooks.get("bad_refresh") and cmd[:2] == ["git", "write-tree"] and r.returncode == 0:
            r = subprocess.CompletedProcess(cmd, 0, _plus_file(cwd, r.stdout.strip(), "bogus.txt") + "\n", "")
        return r

    lines: list[str] = []
    text = lambda: "\n".join(lines)
    merges = lambda: [c for c in gh.calls if c[1:3] == ["pr", "merge"]]
    gate_path = str(root / "scripts" / GATE)

    def gated(cs, flag):                            # the gate argvs of one flag among `cs`
        return [c for c in cs if c[:1] == ["python3"] and c[1].endswith(GATE) and c[2:3] == [flag]]

    def pushes(cs):
        return [c for c in cs if c[:2] == ["git", "push"]]

    def at(cs, c):                                  # the position of argv `c` in `cs`, or None
        return next((i for i, x in enumerate(cs) if x is c), None)
    now = dt.datetime(2026, 11, 6, 18, 20, tzinfo=dt.timezone.utc)

    def go(*argv, at=None):
        lines.clear()
        return main(list(argv), run=run, root=root, now=at or now, out=lines.append)

    pauses: list = []
    globals()["_pause"] = pauses.append             # restored by `_e2e`; the bound is asserted, not waited out

    def theirs(b_, symbolic=False):
        """ANOTHER session's local ref of the batch's own name: a branch, or a symbolic ref to a branch of theirs."""
        c = _fx(root, "commit-tree", "HEAD^{tree}", "-p", "HEAD", "-m", "another session's")
        _fx(root, "update-ref", "refs/heads/batch/aimed-at" if symbolic else f"refs/heads/{b_}", c)
        if symbolic:
            _fx(root, "symbolic-ref", f"refs/heads/{b_}", "refs/heads/batch/aimed-at")
        return c
    # The plans at these minutes before `now` (part-way, dry run, refused, gate cannot run, sent, failed, crashed) each
    # run while another session holds a local branch of the batch's own name; the case is below, after the last of them
    for m_ in (2, 7, 8, 9, 11, 16, 18):
        theirs(batch_name(now - dt.timedelta(minutes=m_)))
    planted = local_batches()

    def kept():
        """(worktrees of `root` beyond its own, temporary worktree folders): what a run left behind."""
        return (_fx(root, "worktree", "list", "--porcelain").count("worktree ") - 1,
                len(list((td / "tmp").glob("batch-ci-wt-*"))))

    during: list = []

    def _boom(n):
        during.append(kept())
        raise CannotRun("a worktree could not be made")
    gh.on_ready = _boom
    rc = go("plan", at=now - dt.timedelta(minutes=2))
    gh.on_ready = None
    case("R2-F5: a plan that stops part-way is CANNOT RUN (rc 2), naming why, and neither its worktree nor the one "
         "check-merge-ready ran in is left, registered or as a folder",
         (rc, "could not be made" in text(), during, kept()), (2, True, [(2, 2)], (0, 0)))

    def failed_add(how, drop_raises=False):
        """(what `_worktree` raised, `kept()`) when `git worktree add` ends as `how(cmd)` says."""
        def broken(cmd, cwd=None):
            if cmd[1:3] == ["worktree", "add"]:
                return how(cmd)
            if drop_raises and cmd[1:3] == ["worktree", "remove"]:
                raise drop_raises if isinstance(drop_raises, BaseException) else OSError("a fake clean-up crash")
            return run(cmd, cwd)
        try:
            _worktree(broken, root, "--detach", REMOTE_BASE)
            said = "made"
        except (CannotRun, OSError, KeyboardInterrupt) as exc:
            said = f"{type(exc).__name__}: {exc}"
        left = kept()
        for d in (td / "tmp").glob("batch-ci-wt-*"):    # the next input starts clean
            shutil.rmtree(d / "wt", ignore_errors=True)
            subprocess.run(["git", "worktree", "remove", "-f", "-f", str(d / "wt")], cwd=str(root), capture_output=True)
            shutil.rmtree(d, ignore_errors=True)
        return said, left

    def no_ref(cmd):                                # nothing registered: only the temporary parent exists
        return run([*cmd[:-1], "no-such-ref"], root)

    def hook_fails(cmd):                            # a failing post-checkout hook: git says rc 1 and KEEPS the worktree
        run(cmd, root)
        return subprocess.CompletedProcess(cmd, 1, "", "a fake hook failure")

    def killed(cmd):                                # git killed part-way: still locked, its folder without a `.git`
        run(cmd, root)
        (Path(_fx(cmd[-2], "rev-parse", "--absolute-git-dir")) / "locked").write_text("initializing")
        (Path(cmd[-2]) / ".git").unlink()
        raise KeyboardInterrupt("Ctrl-C")
    got = [failed_add(no_ref), failed_add(hook_fails), failed_add(killed)]
    case("⛔ X1-L1: a `git worktree add` that fails on its ref, fails after it registered the worktree, or is interrupted "
         "part-way leaves no worktree and no temporary folder, and its own error is the one raised",
         [(x[0].split(": ")[0], w in x[0], x[1]) for x, w in zip(got, ("no-such-ref", "a fake hook failure", "Ctrl-C"))],
         [("CannotRun", True, (0, 0)), ("CannotRun", True, (0, 0)), ("KeyboardInterrupt", True, (0, 0))])
    got = failed_add(no_ref, drop_raises=True)
    case("⛔ X1-L1: a clean-up that itself RAISES after a failed `git worktree add` never replaces that failure, and the "
         "temporary folder still goes", (got[0].split(": ")[0], "no-such-ref" in got[0], got[1]), ("CannotRun", True, (0, 0)))
    got = failed_add(no_ref, drop_raises=KeyboardInterrupt("Ctrl-C in the clean-up"))
    _fx(root, "worktree", "prune")                  # the entry a raising clean-up leaves; the FOLDER is the point
    case("backlog #933 (3): a Ctrl-C in the clean-up after a failed `git worktree add` still takes the temporary folder",
         (got[0].split(": ")[0], got[1][1]), ("KeyboardInterrupt", 0))

    def undeletable():
        """`kept()` after `_drop_worktree` of a worktree holding a folder of mode 0500 with a file in it (CL3-L1)."""
        wt_ = _worktree(run, root, "--detach", REMOTE_BASE)
        ro = wt_ / "ro"
        ro.mkdir()
        (ro / "f").write_text("x\n")
        ro.chmod(0o500)
        try:
            _drop_worktree(run, root, wt_)
            return kept()
        finally:                                    # the next input starts clean
            ro.chmod(0o700)
            shutil.rmtree(wt_.parent, ignore_errors=True)
            _fx(root, "worktree", "prune")
    case("backlog #933 (1) CL3-L1: a temporary worktree holding something that cannot be deleted is still dropped from "
         "git's list (git is asked FIRST); only the folder is left", undeletable(), (0, 1))
    gh.ready_calls.clear()
    # ── backlog #811 Task 7: the CI capacity gate, asked by this script for itself ──
    mark = len(order)
    rc = go("plan", at=now - dt.timedelta(minutes=7))
    case("T7 row 3: a dry run does not ask the gate", (rc, "DRY RUN" in text(), gated(order[mark:], "--ask")),
         (0, True, []))
    gate["rc"] = 1
    mark = len(order)
    rc = go("plan", "--push", at=now - dt.timedelta(minutes=8))
    case("T7 row 2: a refused batch push pushes nothing: rc 1, the output ends in a STOP carrying the gate's words",
         (rc, lines[-1].startswith("STOP — CI capacity:"), "PR #9's" in lines[-1], pushes(order[mark:])),
         (1, True, True, []))
    # R4 CI (PR #706 shard 1): the failing gate also prints an id-shaped line, so an rc 2 that fell through to the
    # id check would ADMIT and push; without it the no-id rule raised CANNOT RUN anyway and the case could not fail
    gate["rc"], gate["say"] = 2, f"CI capacity: NOT RUN — gh exited 1\n{'d' * 16}\n"
    mark = len(order)
    rc = go("plan", "--push", at=now - dt.timedelta(minutes=9))
    case("T7 row 8: a gate that cannot run is CANNOT RUN (rc 2): nothing pushed",
         (rc, "CANNOT RUN" in text(), "Treat this as NOT RUN" in text(), pushes(order[mark:])), (2, True, True, []))
    # ── T7 round-1 fold: what an answer from the gate MEANS (R1-CX-M1 = R1-CL-M2, R1-CL-L1, L2, L4, R1-CL-M1) ──
    gate["rc"], gate["say"] = 0, "CI capacity: light runs: none\n"
    mark = len(order)
    rc = go("plan", "--push", at=now - dt.timedelta(minutes=12))
    case("T7 fold R1-CX-M1: an admit (rc 0) that prints no reservation id and no override line is CANNOT RUN (rc 2): "
         "nothing pushed, nothing released",
         (rc, "printed 0 reservation ids" in text(), pushes(order[mark:]), gated(order[mark:], "--release")),
         (2, True, [], []))
    gate["say"] = f"CI capacity: admitted\n{'a' * 16}\n{'b' * 16}\n"
    mark = len(order)
    rc = go("plan", "--push", at=now - dt.timedelta(minutes=13))
    case("T7 fold R1-CL-L4: an admit that prints TWO reservation ids is CANNOT RUN (rc 2): nothing pushed, and each "
         "id is released once",
         (rc, "printed 2 reservation ids" in text(), pushes(order[mark:]),
          sorted(c[3] for c in gated(order[mark:], "--release"))), (2, True, [], ["a" * 16, "b" * 16]))
    gate["say"] = f"CI capacity: admitted\n{'c' * 16}\n{'c' * 16}\n"
    mark = len(order)
    rc = go("plan", "--push", at=now - dt.timedelta(minutes=17))
    case("T7 fold R2-CX-B1: an admit that prints the SAME reservation id twice is CANNOT RUN (rc 2): nothing pushed, "
         "and that id is released exactly once",
         (rc, "printed 2 reservation ids" in text(), pushes(order[mark:]),
          [c[2:] for c in gated(order[mark:], "--release")]), (2, True, [], [["--release", "c" * 16]]))
    gate["rc"], gate["say"] = 1, "usage: ci-capacity.py --ask <kind> [--branch B] [--sha S] [--holder H] [--run-id N]\n"
    mark = len(order)
    rc = go("plan", "--push", at=now - dt.timedelta(minutes=14))
    case("T7 fold R1-CL-L1: a usage error from the gate (rc 1, `usage:`) is CANNOT RUN (rc 2) naming a caller bug, "
         "never a capacity STOP; nothing pushed",
         (rc, "usage error" in text(), any(x.startswith("STOP") for x in lines), pushes(order[mark:])),
         (2, True, False, []))
    gate["say"] = "CI capacity: REFUSED — 1 of 1 heavy runs in flight.\n"
    rc = go("plan", "--push", at=now - dt.timedelta(minutes=15))
    case("T7 fold R1-CL-L2: the STOP line carries ONE `CI capacity:` prefix and ONE full stop",
         (rc, lines[-1]), (1, "STOP — CI capacity: REFUSED — 1 of 1 heavy runs in flight. Nothing pushed, nothing "
                              "merged."))
    gate["rc"], gate["say"] = 0, None
    hooks["push_fails"], next_id = True, f"{len(gate['ids']) + 1:016x}"   # the id this ask will print
    mark = len(order)
    rc = go("plan", "--push", at=now - dt.timedelta(minutes=16))
    hooks.clear()
    case("T7 fold R1-CL-M1: a batch push that FAILS after an admit releases the id the ask printed, exactly once, and "
         "still reports the push failure (CANNOT RUN, rc 2)",
         (rc, "git push" in text() and "a fake push failure" in text(),
          [c[2:] for c in gated(order[mark:], "--release")], gated(order[mark:], "--bind")),
         (2, True, [["--release", next_id]], []))
    hooks["push_crash"], next_id = OSError("git vanished (a fake push crash)"), f"{len(gate['ids']) + 1:016x}"
    mark = len(order)
    try:
        go("plan", "--push", at=now - dt.timedelta(minutes=18))
        crashed = None
    except OSError as exc:                          # it must propagate: a crash is never turned into an rc
        crashed = str(exc)
    hooks.clear()
    case("T7 fold R3-CL-L1: a batch push that RAISES a non-CannotRun error (OSError) after an admit releases the id "
         "the ask printed exactly once, binds nothing, and the error propagates",
         (crashed, [c[2:] for c in gated(order[mark:], "--release")], gated(order[mark:], "--bind")),
         ("git vanished (a fake push crash)", [["--release", next_id]], []))
    # ── the redesign (batch-ci LOWs r2): `plan` makes no local branch. One member each, to keep them quick ──

    def short(minutes, *argv):
        """(rc or what it raised, the argvs it ran, the batch's name) of a one-member `plan`; clears the hooks."""
        t, mark_ = now - dt.timedelta(minutes=minutes), len(order)
        try:
            rc_ = go("plan", "--exclude", "2,3,10", *argv, at=t)
        except (OSError, KeyboardInterrupt) as exc:
            rc_ = f"{type(exc).__name__}: {exc}"
        hooks.clear()
        gh.on_ready, gate["rc"] = None, 0
        return rc_, order[mark_:], batch_name(t)

    def sent(b_):                                   # where GitHub's branch is, or ""
        return _fx(origin, "for-each-ref", "--format=%(objectname)", f"refs/heads/{b_}")

    def asked(cs):                                  # the commits the gate was asked about
        return [c[c.index("--sha") + 1] for c in gated(cs, "--ask")]

    theirs("batch/20261106-1759", symbolic=True)
    was, ends = local_batches(), []
    ends.append(short(21)[0])                       # a dry run
    dry = lines[-1]
    gh.ready_override[1] = gh.ready_override[10]
    ends.append(short(21, "--push")[0])             # no member admitted
    del gh.ready_override[1]
    for rc_ in (1, 2):                              # refused; the gate cannot run
        gate["rc"] = rc_
        ends.append(short(21, "--push")[0])

    def _crash(n):
        raise OSError("a crash part-way")
    gh.on_ready = _crash
    ends.append(short(21, "--push")[0])
    masked = []
    for fault in ({"push_fails": True}, {"push_crash": OSError("the send crashed")},
                  {"push_crash": KeyboardInterrupt("Ctrl-C")}):
        hooks.update(fault, release_crash=True)
        next_id = f"{len(gate['ids']) + 1:016x}"
        rc_, cs, _b = short(21, "--push")
        masked.append((rc_, "a fake push failure" in text(), [c[2:] for c in gated(cs, "--release")] ==
                       [["--release", next_id]], [x for x in lines if "a fake release crash" in x and "\n" not in x
                                                  and x.startswith(f"⚠ CI capacity: --release {next_id} ")] != []))
    rc_, cs, b_ = short(21, "--push")
    ends += [x[0] for x in masked] + [rc_]
    case("⛔ redesign: nine plans in ONE minute (dry run, none admitted, refused, gate cannot run, crash part-way, three "
         "failed sends, then a good one) each end for their own reason, and the last is sent: no re-run is refused",
         (ends, [sent(b_)] == asked(cs)),
         ([0, 0, 1, 2, "OSError: a crash part-way", 2, "OSError: the send crashed", "KeyboardInterrupt: Ctrl-C", 0],
          True))
    case("⛔ redesign X2-H2: through all nine, another session's SYMBOLIC ref of the batch's own name, and the branch it "
         "points to, are untouched",
         (was.get("20261106-1759"), "aimed-at" in was, local_batches() == was),
         ("ref: refs/heads/batch/aimed-at", True, True))
    case("⛔ redesign X2-M2: a release that RAISES after a failed send (CANNOT RUN, a crash, a Ctrl-C) was tried once, is "
         "said in one line, and never replaces the send's own failure", masked,
         [(2, True, True, True), ("OSError: the send crashed", False, True, True),
          ("KeyboardInterrupt: Ctrl-C", False, True, True)])
    ids_ = re.findall(r"\b[0-9a-f]{40}\b", dry)
    case("redesign: a dry run prints the batch's name and the full id of the commit it made, and says to re-run with "
         "--push, never to push by hand",
         ([m["pr"] for i in ids_ for m in members_of(run, root, i)], "batch/20261106-1759" in dry, "--push" in dry,
          "git push" in dry), ([1], True, True, False))

    moved: list = []
    hooks.update(at_advanced=lambda cwd: (_fx(cwd, "commit", "-q", "--allow-empty", "-m", "another session's"),
                                          moved.append("HEAD")),
                 at_push=lambda: moved.append(theirs("batch/20261106-1758")))
    rc_, cs, b_ = short(22, "--push")
    case("⛔ redesign X2-M1: the commit sent IS the one the gate was asked about, and is this run's own, though another "
         "session moved the worktree's HEAD and then a local branch of that name before the send",
         (rc_, [sent(b_)] == asked(cs), _fx(origin, "log", "-1", "--format=%s", f"refs/heads/{b_}"),
          ["HEAD", _fx(root, "rev-parse", f"refs/heads/{b_}")] == moved), (0, True, merge_message(1, h1), True))
    hooks["at_commit"] = lambda cwd: _fx(cwd, "commit", "-q", "--allow-empty", "-m", "another session's")
    rc_, cs, b_ = short(23, "--push")
    case("⛔ redesign X2-H1: a commit another session adds in the worktree as this run makes its own is never taken for "
         "this run's: CANNOT RUN (rc 2), the gate not asked, nothing sent",
         (rc_, asked(cs), pushes(cs), sent(b_)), (2, [], [], ""))
    before = _fx(origin, "rev-parse", "refs/heads/master")
    hooks["at_commit"] = lambda cwd: (_fx(root, "update-ref", "refs/heads/batch/attached", before),
                                      _fx(cwd, "symbolic-ref", "HEAD", "refs/heads/batch/attached"))
    rc_, cs, b_ = short(26)
    case("⛔ redesign: a branch another session attached to the worktree's HEAD, at this run's own commit, is not moved",
         (rc_, _fx(root, "rev-parse", "refs/heads/batch/attached") == before), (0, True))
    _fx(origin, "update-ref", "refs/heads/batch/20261106-1756", before)
    rc_, cs, b_ = short(24, "--push")
    case("⛔ redesign: a branch of that name already on GitHub is never moved, not even by a fast-forward: CANNOT RUN "
         "(rc 2), and the reservation is released",
         (rc_, len(pushes(cs)), sent(b_) == before, len(gated(cs, "--release"))), (2, 1, True, 1))
    rc_, cs, b_ = short(27, "--push")
    case("backlog #933 (2) CL3-L2: a SUCCESSFUL `plan --push` keeps no temporary worktree, registered or as a folder",
         (rc_, kept()), (0, (0, 0)))
    first = sent(b_)
    mark = len(order)
    rc = go("plan", "--push", "--exclude", "1,3,10", at=now - dt.timedelta(minutes=27))
    case("⛔ CL-L2: of two `plan --push` in ONE minute from one clone, with different members, the second is CANNOT RUN "
         "(rc 2): the first batch stays on GitHub as sent, and the second's reservation is released",
         (rc_, [first] == asked(cs), rc, [first] != asked(order[mark:]), len(pushes(order[mark:])), sent(b_) == first,
          [c[3] for c in gated(order[mark:], "--release")] == gate["ids"][-1:]), (0, True, 2, True, 1, True, True))
    hooks["write_tree_fails"] = True
    rc_, cs, b_ = short(28, "--push")
    _fx(root, "worktree", "prune")
    said = [x for x in lines if "CLEANUP-ERROR" in x]
    case("⛔ backlog #933 (3) CL3-L3: a clean-up that RAISES after a failed `plan` never replaces that failure: CANNOT "
         "RUN (rc 2) with the first failure, and the clean-up's error said in ONE line",
         (rc_, "THE-REAL-FAILURE" in text(), len(said), all("\n" not in x and x.startswith("⚠") for x in said),
          pushes(cs), kept()), (2, True, 1, True, [], (0, 0)))
    hooks["write_tree_fails"] = True
    lines.clear()
    try:
        _refresh(run, root, "batch/x", {"pr": 1, "head": h1}, {}, "", lines.append, None, None)
        got = "returned"
    except Exception as exc:
        got = f"{type(exc).__name__}: {exc}"
    hooks.clear()
    _fx(root, "worktree", "prune")
    said = [x for x in lines if "CLEANUP-ERROR" in x]
    case("⛔ backlog #933 (3) CL3-L3: ...and in a landing refresh (`_refresh`): its first failure (CannotRun) is the one "
         "raised, and the clean-up's error is said in ONE line",
         (got.split(": ")[0], "THE-REAL-FAILURE" in got, len(said), all("\n" not in x for x in said), kept()),
         ("CannotRun", True, 1, True, (0, 0)))
    gate["say"] = f"CI capacity: admitted\n{'e' * 16}\n{'f' * 16}\n"
    hooks["release_crash_once"] = True
    rc_, cs, b_ = short(29, "--push")
    gate["say"] = None
    case("⛔ backlog #933 (4) CL3-L4: two printed ids whose FIRST release raises: CANNOT RUN (rc 2), the raise said in "
         "one line, and the second id is still released; nothing pushed",
         (rc_, [c[3] for c in gated(cs, "--release")],
          len([x for x in lines if x.startswith(f"⚠ CI capacity: --release {'e' * 16} raised ")]), pushes(cs)),
         (2, ["e" * 16, "f" * 16], 1, []))
    make_pr(20, {"docs/inner.md": lambda s: "x\n"}, base=make_pr(21, {"docs/outer.md": lambda s: "y\n"}))
    rc = go("plan", "--exclude", "1,2,3,10", at=now - dt.timedelta(minutes=25))
    case("redesign: a PR whose head an earlier member already contains merges nothing, and is still CANNOT RUN (rc 2), "
         "never an empty member", (rc, "member PR" in text()), (2, False))
    got = []
    for ref, at_ in (("heads", before), ("heads", gh.head(21)), ("tags", gh.head(21))):
        _fx(root, "update-ref", f"refs/{ref}/MERGE_HEAD", at_)
        rc = go("plan", "--exclude", "1,2,3,10", at=now - dt.timedelta(minutes=25))
        _fx(root, "update-ref", "-d", f"refs/{ref}/MERGE_HEAD")
        got.append((rc, "PR #21" in lines[-1], "member PR" in text()))
    case("⛔ CL-L3: ...also when a local branch called MERGE_HEAD exists (elsewhere, or exactly at that head), or a tag at "
         "that head: CANNOT RUN (rc 2), naming the PR", got, [(2, True, False)] * 3)

    def merging(body):
        """What `_require_merge` says in `dev`, a MAIN checkout (git prints a RELATIVE path there), of a MERGE_HEAD
        file holding `body`."""
        (dev / ".git" / "MERGE_HEAD").write_text(body)
        try:
            _require_merge(run, dev, 21, h1)
            return "ok"
        except Exception as exc:                    # any other error is recorded, so the case names it
            return type(exc).__name__
        finally:
            (dev / ".git" / "MERGE_HEAD").unlink()
    case("⛔ CL-L3: the merge in progress must be of EXACTLY the member's head: its file is found from the worktree, and "
         "another commit, or a second one beside it, is CANNOT RUN",
         [merging(x) for x in (f"{h1}\n", f"{h2}\n", f"{h1}\n{h2}\n")], ["ok", "CannotRun", "CannotRun"])
    del gh.prs[20], gh.prs[21]
    gh.ready_calls.clear()

    import importlib.util
    import os
    spec = importlib.util.spec_from_file_location("_batch_ci_gate", Path(__file__).resolve().parent / GATE)
    cc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cc)
    common = td / "gate-common"
    common.mkdir()
    in_flight: list = []
    gh_down: list = []                              # non-empty: the gate's `gh run list` fails (its CANNOT RUN)

    def fake_gh(argv):                              # the gate's own `run`: its common dir is a temp dir
        if argv[:1] == ["git"] and "--git-common-dir" in argv:
            return 0, f"{common}\n", ""
        if argv[:3] == ["gh", "run", "list"] and not gh_down:
            k = argv[argv.index("--status") + 1] if "--status" in argv else None
            return 0, json.dumps([r for r in in_flight if k is None or r["status"] == k]), ""
        return 1, "", f"fake gh: unhandled {argv}"

    def real(cmd):
        said: list = []
        rc_ = cc.main(cmd[2:], run=fake_gh, now=gate["now"], out=said.append)
        return subprocess.CompletedProcess(cmd, rc_, "".join(f"{x}\n" for x in said), "")
    gate["real"] = real
    saved_override = os.environ.pop(cc.OVERRIDE, None)
    try:
        in_flight[:] = [{"databaseId": 9001, "workflowName": "CI", "event": "pull_request", "headBranch": "feat-9",
                         "headSha": "9" * 40, "status": "in_progress", "conclusion": "",
                         "createdAt": "2026-11-06T18:00:00Z"}]
        mark = len(order)
        rc = go("plan", "--push", at=now - dt.timedelta(minutes=10))
        refused = (rc, lines[-1].startswith("STOP — CI capacity:"), pushes(order[mark:]),
                   len(gated(order[mark:], "--ask")))
        real_stop = lines[-1]
        in_flight.clear()
        mark = len(order)
        rc = go("plan", "--push", at=now - dt.timedelta(minutes=11))
        cs = order[mark:]
        a, p_ = gated(cs, "--ask"), pushes(cs)
        admitted = (rc, len(a), len(p_), bool(a and p_) and at(cs, a[0]) < at(cs, p_[0]),
                    gated(cs, "--release"), gated(cs, "--bind"))   # R3-CL-M1: a pushed batch keeps its reservation
        # T7 round-1 fold (R1-CX-M1): the REAL gate's words through `_ask`, so a change to how the gate prints its
        # id, or its override's "no reservation was written" line, turns a case here red.
        held = common / "concurrency" / cc.RESERVATIONS
        held.unlink(missing_ok=True)                # the admitted batch above holds one; start from none
        said_: list = []
        try:
            got = _ask(run, root, said_.append, "land", "--holder", "batch-ci-land:x")
        except CannotRun as exc:                    # recorded, so the case below names it rather than the harness
            got = (f"CannotRun: {exc}", None)
        ids_held = [r.id for r in cc._load(held)]
        if got[1]:
            _settle(run, root, said_.append, "--release", got[1])
        real_admit = (got[0], [got[1]] == ids_held, [r.id for r in cc._load(held)], said_)
        held.unlink(missing_ok=True)                # what a broken parse left behind must not refuse the next ask
        gh_down.append(True)
        os.environ[cc.OVERRIDE] = "1"
        said_ = []
        try:
            got = _ask(run, root, said_.append, "land", "--holder", "batch-ci-land:x")
        except CannotRun as exc:                    # recorded, so the case below names it rather than the harness
            got = f"CannotRun: {exc}"
        finally:
            os.environ.pop(cc.OVERRIDE, None)
        real_override = (got, any("no reservation was written" in x for x in said_), cc._load(held))
        try:
            _ask(run, root, said_.append, "land", "--holder", "batch-ci-land:x")
            real_down = "admitted"
        except CannotRun:
            real_down = "CannotRun"
        gh_down.clear()
    finally:
        gate["real"] = None
        if saved_override is not None:
            os.environ[cc.OVERRIDE] = saved_override
    case("T7 row 12: the REAL gate decides: one heavy run in flight refuses the batch push (rc 1, STOP, no push); "
         "with none it is admitted and the push follows the ask (rc 0)",
         (refused, admitted), ((1, True, [], 1), (0, 1, 1, True, [], [])))
    case("⛔ redesign: another session's local BRANCH of the batch's own name is untouched by a plan that stopped "
         "part-way, a dry run, a refusal, a gate that cannot run, a sent batch, a failed send and a crashed one",
         (len(planted), {k: v for k, v in local_batches().items() if k in planted} == planted), (7, True))
    case("T7 fold R1-CX-M1: the REAL gate's admit is read as exactly the one id the reservation file holds, and its "
         "release leaves the file empty, nothing else said", real_admit, (True, True, [], []))
    case("T7 fold R1-CX-M1: the REAL gate's override admit of a CANNOT RUN (no reservation written) is the one admit "
         "taken without an id; without the override the same gate is CannotRun",
         (real_override, real_down), (((True, None), True, []), "CannotRun"))
    case("T7 fold R1-CL-L2: the REAL gate's refusal reads with ONE `CI capacity:` prefix and no doubled full stop",
         (real_stop.count("CI capacity:"), ".." in real_stop, real_stop.endswith(". Nothing pushed, nothing merged.")),
         (1, False, True))

    elsewhere = Path(tempfile.mkdtemp(prefix="batch-ci-cwd-"))
    here = os.getcwd()
    mark, ready_mark = len(order), len(gh.ready_calls)    # the T7 plans above asked check-merge-ready too
    os.chdir(elsewhere)
    try:
        rc = go("plan", "--push")
    finally:
        os.chdir(here)
        shutil.rmtree(elsewhere, ignore_errors=True)
    t7_main = order[mark:]
    branch = "batch/20261106-1820"
    case("plan --push assembles and pushes batch/<time> (rc 0)", (rc, _fx(origin, "branch", "--list", branch).strip()),
         (0, branch))
    case("...a conflict in a file outside UNION_FILES EJECTS that PR, naming the file, and the rest go on",
         ("PR #3" in text() and "scripts/x.py" in text() and "EJECTED" in text()), True)
    case("⛔ R1-F1: a PR whose own CI is green but which check-merge-ready HOLDS is never batched, and says why",
         ("skip   PR #10: not admitted by check-merge-ready — HOLD" in text(),
          "member PR #10" in text()), (True, False))
    case("R1-F1: check-merge-ready is asked AT each PR's head (a worktree there), never at the caller's checkout",
         sorted(x for x in gh.ready_calls[ready_mark:] if x[0] in (1, 2, 10)), [(1, h1), (2, h2), (10, h10)])
    tip = _fx(origin, "rev-parse", f"refs/heads/{branch}")
    case("...the batch holds both members' backlog rows and dashboard entries, union-resolved",
         (sum(f"| {n} | item {n} |" in _fx(origin, "show", f"{tip}:docs/backlog.md") for n in (2, 3, 4)),
          _fx(origin, "show", f"{tip}:docs/dashboard-entries.md").count("## e")), (2, 3))
    members = [parse_member(s.split("\x00")[1], s.split("\x00")[0].split())
               for s in _fx(origin, "log", "--first-parent", "--reverse", "--format=%P%x00%s",
                             f"refs/heads/master..{tip}").split("\n")]
    case("...its members, in PR order, at the exact heads CI tested", members, [(1, h1), (2, h2)])
    a, p_ = gated(t7_main, "--ask"), pushes(t7_main)
    case("T7 row 1: the batch push asks the gate first: one ask, for this branch at its tip, before the push",
         ([c[2:] for c in a], len(p_), bool(a and p_) and at(t7_main, a[0]) < at(t7_main, p_[0])),
         ([["--ask", "batch", "--branch", branch, "--sha", tip, "--holder", "batch-ci"]], 1, True))
    case("T7 row 13: the gate's path is the root's own, whatever the process cwd",
         [c[1] for c in a], [gate_path])

    # ── status: what is a verdict, and what is not ──
    rc = go("status", branch)
    case("R1-F7: status with NO run at the tip is NO VERDICT (rc 2), and ejects nobody",
         (rc, "NO VERDICT" in text(), "--exclude" in text()), (2, True, False))
    gh.green(branch, "0" * 40)                      # GREEN, so a lost tip filter would read as GREEN here
    rc = go("status", branch)
    case("R1-F7: a GREEN run at ANOTHER sha on the branch is not the tip's verdict — still NO VERDICT (rc 2)",
         (rc, "NO VERDICT" in text()), (2, True))
    rc = go("land", branch, "--land")
    case("R1-F7: ...and it never authorizes a landing", (rc, "must be green" in text(), merges()), (1, True, []))
    gh.add_run(branch, tip, workflow="Schema gates")
    rid = gh.add_run(branch, tip, None, status="in_progress")
    rc = go("status", branch)
    case("R1-F7: a run still in progress is NO VERDICT (rc 2), never RED, and says it is still running",
         (rc, "is in_progress" in text(), "RED" in text()), (2, True, False))
    gh.runs[-1].update(status="completed", conclusion="cancelled")
    rc = go("status", branch)
    case("⛔ R1-F4: a CANCELLED run is NO VERDICT (rc 2): re-run it, eject nobody",
         (rc, "Re-run it" in text(), "--exclude" in text()), (2, True, False))
    gh.runs[-1]["conclusion"] = "failure"
    gh.jobs[rid] = [{"name": "mutation-sweep (3)", "conclusion": "cancelled"},
                    {"name": SWEEP_AGGREGATE, "conclusion": "failure"}]
    rc = go("status", branch)
    case("⛔ R1-F4: a failed run whose only casualty is a CANCELLED (timed-out) shard is NO VERDICT, not a bisect",
         (rc, "no job FAILED" in text(), "BISECT" in text()), (2, True, False))
    gh.jobs[rid] = [{"name": "mutation-sweep (2)", "conclusion": "failure"},
                    {"name": SWEEP_AGGREGATE, "conclusion": "failure"}]
    gh.logs[rid] = "mutation-sweep (2)\tx\tZ ##[error]The runner has received a shutdown signal\n"
    rc = go("status", branch)
    case("⛔ R2-F4: a FIRST red whose log names no failing mutation is NO VERDICT: re-run the failed jobs once, "
         "eject nobody, bisect nothing",
         (rc, f"gh run rerun {rid} --failed" in text(), "BISECT —" in text(), "--exclude" in text()),
         (2, True, False, False))
    _rr = next(r for r in gh.runs if r["databaseId"] == rid)
    _rr["attempt"] = 2
    rc = go("status", branch)
    case("R2-F4: ...a SECOND red at the same tip that names nothing BISECTS, newest first",
         (rc, "BISECT —" in text(), "--exclude 2" in text()), (1, True, True))
    _rr["attempt"] = 1
    gh.jobs[rid] = [{"name": "mutation-sweep (2)", "conclusion": "failure"},
                    {"name": "mutation-sweep (3)", "conclusion": "cancelled"},
                    {"name": SWEEP_AGGREGATE, "conclusion": "failure"}]
    gh.logs[rid] = "mutation-sweep (2)\tx\tZ mutation SURVIVED — flip x: the suite stayed green, so no\n"
    rc = go("status", branch)
    case("status: a red sweep owned by ONE member's diff ejects it, and says how to re-assemble",
         (rc, "EJECT PR #1" in text(), "--exclude 1" in text()), (1, True, True))
    gh.logs[rid] = None
    rc = go("status", branch)
    case("r1 CX-1: `status` drops the user part of an address when gh cannot give a red run's log (rc 2)",
         (rc, "https://example.test/r" in text(), "sam:" in text()), (2, True, False))
    gh.logs[rid] = "mutation-sweep (2)\tx\tZ mutation SURVIVED — drop the guard: the suite stayed green, so no\n"
    rc = go("status", branch)
    case("⛔ C5 at the call site: PR 1 edits the target, PR 2 a helper it imports -> BISECT, never eject PR 1",
         (rc, "BISECT" in text(), "EJECT" in text()), (1, True, False))
    _keep = SELECTOR
    try:
        globals()["SELECTOR"] = "no-such-selector.py"
        sys.modules.pop("_batch_ci_selector", None)
        gh.logs[rid] = "mutation-sweep (2)\tx\tZ mutation SURVIVED — flip x: the suite stayed green, so no\n"
        rc = go("status", branch)
        case("R2-F2: a selector that cannot run BISECTS and says so — an unmeasured attribution ejects nobody",
             (rc, "selector could not run" in text(), "EJECT" in text()), (1, True, False))
    finally:
        globals()["SELECTOR"] = _keep
        sys.modules.pop("_batch_ci_selector", None)
    gh.jobs[rid][0] = {"name": "verify", "conclusion": "failure"}
    gh.logs[rid] = "mutation-sweep (2)\tx\tZ mutation SURVIVED — flip x: the suite stayed green, so no\n"
    rc = go("status", branch)
    case("status: a red job that is not a sweep shard BISECTS, newest first",
         (rc, "BISECT" in text(), "--exclude 2" in text(), "EJECT" in text()), (1, True, True, False))
    seen = []
    for ended, verb in (("failure", "status"), ("failure", "land"), ("cancelled", "status"), ("cancelled", "land")):
        gh.jobs[rid][0] = {"name": "job https://sam:s3cret@example.test/r", "conclusion": ended}
        rc = go(verb, branch)
        seen.append((verb, rc, text().count("job https://example.test/r"), "sam:" in text()))
    case("r2 CX-2: `status` and `land` show a job's name without the user part of an address in it, red or cancelled",
         seen, [("status", 1, 2, False), ("land", 1, 1, False), ("status", 2, 1, False), ("land", 1, 1, False)])
    gh.jobs[rid][0] = {"name": "verify", "conclusion": "failure"}

    rc = go("land", branch, "--land")
    case("land refuses a batch with no GREEN run at its tip, and merges nothing", (rc, merges()), (1, []))
    gh.add_run(branch, tip)                         # a re-run that went green: now the LATEST CI run
    gh.add_run(branch, tip, "failure", workflow="Schema gates")
    rc = go("land", branch, "--land")
    case("⛔ R1-F6: land refuses when CI is green but the latest Schema gates run is not, merging nothing",
         (rc, "Schema gates" in text(), merges()), (1, True, []))
    gh.add_run(branch, tip, workflow="Schema gates")
    rc = go("status", branch)
    case("status: the latest run of every workflow green at the tip is GREEN (rc 0)", rc, 0)
    gh.add_run(branch, tip, "failure")
    gh.jobs[gh.runs[-1]["databaseId"]] = [{"name": "verify", "conclusion": "failure"}]
    rc = go("land", branch, "--land")
    case("⛔ C3: a FAILED re-run after a green one is the verdict — land refuses, merging nothing",
         (rc, merges()), (1, []))
    rc = go("status", branch)
    case("⛔ C3: ...and status reports it RED, not GREEN", (rc, "RED" in text()), (1, True))
    gh.add_run(branch, tip)
    mark = len(order)
    rc = go("land", branch)
    case("T7 row 9: a land that only reports (no --land) does not ask the gate", gated(order[mark:], "--ask"), [])
    case("land WITHOUT --land is a dry run: it prints the plan and merges nothing",
         (rc, "PR #1" in text(), merges()), (0, True, []))
    case("⛔ R1-F6: land says what the batch did NOT test", "NOT tested by the batch: test:integration" in text(), True)

    gh.ready_override[2] = (3, "  HOLD NO-REVIEW: declared after the batch\n\nHOLD — ready by every gate\n")
    before = gh.head(2)
    mark = len(order)
    rc = go("land", branch, "--land")
    cs = order[mark:]
    case("T7 row 7: a land that STOPS after its ask (no refresh) releases the reservation the ask printed, once",
         (len(gated(cs, "--ask")), [c[2:] for c in gated(cs, "--release")], gated(cs, "--bind")),
         (1, [["--release", gate["ids"][-1]]], []))
    case("land --land squash-merges the first member with --match-head-commit at the batch's head",
         merges()[:1], [["gh", "pr", "merge", "1", "--squash", "--match-head-commit", h1]])
    case("⛔ R1-F1: a DIRTY member that went HOLD after the batch gets NO refresh pushed, and land STOPS",
         (rc, "no longer admitted" in text(), gh.head(2) == before, len(merges())), (1, True, True, 1))
    del gh.ready_override[2]
    gh.prs[2]["base"] = "other"
    rc = go("land", branch, "--land")
    case("⛔ C2: a DIRTY member retargeted away from master gets NO refresh pushed",
         (rc, "not master" in text(), gh.head(2) == before), (1, True, True))
    gh.prs[2]["base"] = "master"
    hooks["bad_refresh"] = True
    rc = go("land", branch, "--land")
    case("⛔ R1-F7 / Codex: a refresh whose tree is not the batch's is NEVER pushed",
         (rc, "Nothing pushed" in text(), gh.head(2) == before), (1, True, True))
    hooks.clear()
    # ── backlog #836: the member's check-merge-ready can outlive the reservation land took at its start. The REAL gate
    # over a temp directory, at a clock the check itself moves ──
    t0, me = 1_800_000_000.0, f"batch-ci-land:{branch}"

    def live():                                     # (holder, age, branch, sha) of each reservation live now
        return [(r.holder, int(gate["now"] - r.at), r.branch, r.sha) for r in cc._load(held)
                if not cc._ended(r, (), gate["now"])]

    def slow_land(took, other=False, push_fails=False, release_down=False, ask_down=False, no_id=False):
        """One `land --land` whose check takes `took` s: (rc, live() at each push, live() after). PR 2 is put back."""
        seen: list = []
        down = [True] if release_down else []
        held.unlink(missing_ok=True)

        def checked(_n):
            gate["now"] = t0 + took
            gh_down.extend([True] * ask_down)       # from here on the REAL gate's ask cannot run
            if other:
                real(["python3", gate_path, "--ask", "pr-create", "--branch", "feat-o", "--holder", "other"])

        def flaky(cmd):                             # the first --release cannot run; every later one can
            if cmd[2] == "--release" and down:
                down.clear()
                return subprocess.CompletedProcess(cmd, 2, "ci-capacity: CANNOT RUN — a fake lock failure\n", "")
            return real(cmd)
        over = os.environ.pop(cc.OVERRIDE, None)
        if no_id:                                   # the override admits an ask that cannot run, reserving nothing
            os.environ[cc.OVERRIDE] = "1"
            gh_down.append(True)
        gate.update(real=flaky, now=t0)
        hooks.update(at_push=lambda: seen.append(live()), push_fails=push_fails)
        gh.on_ready = checked
        try:
            rc_ = go("land", branch, "--land")
            after = [(h_, age, b_, "the pushed head" if s_ == gh.head(2) != before else s_)
                     for h_, age, b_, s_ in live()]
            return rc_, seen, after
        finally:
            gh.on_ready = None
            hooks.clear()
            gate.update(real=None, now=None)
            gh_down.clear()
            os.environ.pop(cc.OVERRIDE, None)
            held.unlink(missing_ok=True)
            _fx(origin, "update-ref", "refs/heads/pr2", before)
            if over is not None:
                os.environ[cc.OVERRIDE] = over

    renewed = (1, [[(me, 0, None, None)]], [(me, 0, "pr2", "the pushed head")])
    case("⛔ backlog #836: the refresh push goes out under ONE reservation, taken just before it, whether land's first "
         "one expired during check-merge-ready or was about to; it is then bound to the pushed run, with no warning",
         [(slow_land(took), "⚠" in text()) for took in (cc.RESERVATION_TTL_S + 1, cc.RESERVATION_TTL_S - 1)],
         [(renewed, False), (renewed, False)])
    got = slow_land(cc.RESERVATION_TTL_S + 1, other=True)
    case("⛔ backlog #836: another session that took the slot during check-merge-ready is respected: nothing is pushed, "
         "land STOPS, and only the other's reservation is left",
         (got, lines[-1].startswith("STOP — CI capacity:")), ((1, [], [("other", 0, "feat-o", None)]), True))
    case("backlog #836: ...and that STOP says what is true mid-landing: this refresh was not pushed and what landed "
         "stays landed, never `nothing merged`",
         ("PR #2's refresh was not pushed" in lines[-1], "nothing merged" in lines[-1].lower()), (True, False))
    case("⛔ backlog #836: a refresh push that FAILS after the renewal leaves no reservation held (CANNOT RUN, rc 2)",
         slow_land(cc.RESERVATION_TTL_S + 1, push_fails=True), (2, [[(me, 0, None, None)]], []))
    got = slow_land(5, release_down=True)
    case("⛔ backlog #836: a renewal whose release CANNOT RUN pushes nothing (rc 2), and land's exit releases the "
         "reservation it still holds", (got, "a fake lock failure" in text()), ((2, [], []), True))
    got = slow_land(5, ask_down=True)
    case("⛔ r1 CL1-L4: a renewal whose ASK cannot run pushes nothing and holds nothing: the error stands (rc 2), and the "
         "id already released is not released again (no warning)",
         (got, "the CI capacity gate could not decide" in text(), "⚠" in text()), ((2, [], []), True, False))
    mark = len(order)
    got = slow_land(5, no_id=True)
    cs = order[mark:]
    case("r1 CL1-L4: a renewal that starts with NO reservation id (the override admitted both asks, reserving nothing) "
         "releases and binds nothing, and the refresh is pushed",
         (got, len(gated(cs, "--ask")), gated(cs, "--release"), gated(cs, "--bind")), ((1, [[]], []), 2, [], []))
    got = []
    for fault in ({"push_fails": True}, {"push_crash": KeyboardInterrupt("Ctrl-C")}, None):
        if fault:                                   # the renewal's release works; the one at land's exit raises
            hooks.update(fault, at_push=lambda: hooks.update(release_crash=True))
        else:                                       # no failure at all: land STOPS for a reason of its own
            hooks["release_crash"], gh.prs[2]["base"] = True, "other"
        try:
            rc_ = go("land", branch, "--land")
        except (OSError, KeyboardInterrupt) as exc:
            rc_ = f"{type(exc).__name__}: {exc}"
        hooks.clear()
        gh.prs[2]["base"] = "master"
        got.append((rc_, "a fake push failure" in text(), "not master" in text(), gh.head(2) == before,
                    len([x for x in lines if x.startswith(f"⚠ CI capacity: --release {gate['ids'][-1]} raised ")])))
    case("⛔ CL-L5: a release that RAISES at land's exit is said once, and never replaces what land ended with: a failed "
         "refresh push (CANNOT RUN), a Ctrl-C in it, or a STOP", got,
         [(2, True, False, True, 1), ("KeyboardInterrupt: Ctrl-C", False, False, True, 1), (1, False, True, True, 1)])
    gh.unknown_views[2] = 99
    rc = go("land", branch, "--land")
    case("⛔ R2-F5: a member whose mergeability stays UNKNOWN is re-read a BOUNDED number of times, then land STOPS, "
         "pushing nothing", (rc, "has not said whether PR #2 conflicts" in text(), len(pauses), gh.head(2) == before),
         (1, True, MERGEABILITY_POLLS, True))
    gh.unknown_views[2] = 3                         # land's first read of every member, then the member's own read
    pauses.clear()
    mark = len(order)
    rc = go("land", branch, "--land")
    t7_refresh = order[mark:]
    case("⛔ R2-F5: ...an UNKNOWN that turns DIRTY within the bound takes the REFRESH path, never the READY one",
         (len(pauses), gh.unknown_views[2], "REFRESHED PR #2" in text()), (2, 0, True))
    case("backlog #933 (2) CL3-L2: ...and that landing refresh keeps no temporary worktree, registered or as a folder",
         kept(), (0, 0))
    refreshed = gh.head(2)
    cs = t7_refresh
    case("T7 row 6: a land's refresh renews its reservation once: ask, release of that id, ask, the refresh push, then "
         "one --bind of the SECOND id to that member's branch and the pushed sha, and no other release",
         [c[2:] if c[0] == "python3" else "push" for c in cs if c in pushes(cs) or c[1].endswith(GATE)],
         [["--ask", "land", "--holder", me], ["--release", gate["ids"][-2]], ["--ask", "land", "--holder", me], "push",
          ["--bind", gate["ids"][-1], "--branch", "pr2", "--sha", refreshed]])
    case("...the second is DIRTY after the first lands: a refresh is pushed whose first parent is the batch's head, "
         "and land STOPS for its CI (rc 1)",
         (rc, _fx(origin, "rev-parse", f"{refreshed}^1"), len(merges())), (1, h2, 1))
    case("...and the refresh's tree IS the batch's tree", _fx(origin, "rev-parse", f"{refreshed}^{{tree}}"),
         _fx(origin, "rev-parse", f"{tip}^{{tree}}"))
    gh.green_heads.add(refreshed)
    rc = go("land", branch, "--land")
    case("re-running land accepts exactly that refresh, merges it, and master's TREE equals the green batch's (rc 0)",
         (rc, _fx(origin, "rev-parse", "refs/heads/master^{tree}"), gh.prs[2]["state"]),
         (0, _fx(origin, "rev-parse", f"{tip}^{{tree}}"), "MERGED"))
    case("R1-F1: ...and check-merge-ready was asked again at the refresh, the head that merged",
         (2, refreshed) in gh.ready_calls, True)

    # A batch whose base master has since moved under it: land must stop before merging anything.
    rc = go("plan", "--push", at=now + dt.timedelta(minutes=1))
    b2 = "batch/20261106-1821"
    case("a PR ejected last time rejoins the next batch once it no longer conflicts... (here it still does: nothing to "
         "push, rc 0)", (rc, _fx(origin, "branch", "--list", b2).strip()), (0, ""))
    h4 = make_pr(4, {"docs/backlog.md": row(5)})
    make_pr(5, {"docs/dashboard-entries.md": entry(5)})
    _fx(origin, "update-ref", "refs/pull/5/head", h4)      # GitHub's ref is not the head its CI ran on
    rc = go("plan", "--push", "--exclude", "3", at=now + dt.timedelta(minutes=2))
    b3 = "batch/20261106-1822"
    case("a PR whose fetched head is not the head its CI ran on is EJECTED, never batched",
         "EJECTED PR #5: its head moved" in text(), True)
    gh.prs[5]["state"] = "CLOSED"
    t3 = _fx(origin, "rev-parse", f"refs/heads/{b3}")
    gh.green(b3, t3)

    def push_master(name):
        _fx(dev, "fetch", "-q", "origin")
        _fx(dev, "checkout", "-q", "-B", "side", "origin/master")
        (dev / "docs" / name).write_text("moved\n")
        _fx(dev, "add", "-A")
        _fx(dev, "commit", "-q", "-m", f"a merge outside the batch: {name}")
        _fx(dev, "push", "-q", "origin", "side:master")

    push_master("other.md")
    n0 = len(merges())
    rc = go("land", b3)
    case("⛔ land's DRY RUN STOPS when master moved outside the batch, instead of printing a landing plan",
         (rc, "moved outside this batch" in text(), "DRY RUN" in text()), (1, True, False))
    rc = go("land", b3, "--land")
    case("⛔ land STOPS LOUDLY when origin/master's tree is not the batch's base tree, merging nothing",
         (rc, "moved outside this batch" in text(), len(merges()) - n0), (1, True, 0))

    rc = go("plan", "--push", "--exclude", "3", at=now + dt.timedelta(minutes=3))
    b4 = "batch/20261106-1823"
    t4 = _fx(origin, "rev-parse", f"refs/heads/{b4}")
    gh.green(b4, t4)
    _fx(dev, "checkout", "-q", "-B", "pr4", "origin/pr4")
    (dev / "docs" / "late.md").write_text("pushed after the batch\n")
    _fx(dev, "add", "-A")
    _fx(dev, "commit", "-q", "-m", "late")
    _fx(dev, "push", "-q", "origin", "pr4")
    gh.green_heads.add(gh.head(4))
    rc = go("land", b4, "--land")
    case("land STOPS when a member's head moved since the batch and is not its landing refresh",
         (rc, "moved since the batch" in text(), gh.prs[4]["state"]), (1, True, "OPEN"))
    _fx(dev, "push", "-q", "-f", "origin", "pr4~1:pr4")
    gh.tamper = True
    rc = go("land", b4, "--land")
    case("⛔ land STOPS LOUDLY when the merged master's tree is not the batch's tree at that step",
         (rc, "is NOT the batch's" in text()), (1, True))
    gh.tamper = False

    # ── a two-member batch with no conflicts: every STOP before a merge, then a clean landing ──
    _fx(origin, "update-ref", "refs/heads/master", _fx(origin, "commit-tree", t4 + "^{tree}", "-p",
                                                       "refs/heads/master", "-m", "repair"))
    make_pr(6, {"docs/six.md": lambda s: "six\n"})
    make_pr(7, {"docs/seven.md": lambda s: "seven\n"})
    mark = len(order)
    rc = go("plan", "--push", "--exclude", "3", at=now + dt.timedelta(minutes=4))
    b5 = "batch/20261106-1824"
    cs = order[mark:]
    a, p_ = gated(cs, "--ask"), pushes(cs)
    case("T7 row 11: with every optional flag (--push --exclude), the ask still comes first, once, before the push",
         ([c[5] for c in a], len(p_), bool(a and p_) and at(cs, a[0]) < at(cs, p_[0])), ([b5], 1, True))
    t5 = _fx(origin, "rev-parse", f"refs/heads/{b5}")
    gh.green(b5, t5)
    case("a two-member batch of PRs 6 and 7 is assembled (PR 10 still HELD out)",
         (rc, "member PR #6" in text(), "member PR #7" in text(), "member PR #10" in text()), (0, True, True, False))
    n0 = len(merges())
    gh.prs[7]["state"] = "MERGED"
    rc = go("land", b5, "--land")
    case("R1-F7: land STOPS when members landed out of batch order, merging nothing",
         (rc, "out of batch order" in text(), len(merges()) - n0), (1, True, 0))
    gh.prs[7]["state"] = "OPEN"
    gh.prs[6]["state"] = "CLOSED"
    rc = go("land", b5, "--land")
    case("R1-F7: land STOPS when a member is not OPEN, merging nothing",
         (rc, "is CLOSED, not OPEN" in text(), len(merges()) - n0), (1, True, 0))
    gh.prs[6]["state"] = "OPEN"
    gh.ready_override[6] = (3, "  HOLD needs a deploy\n\nHOLD — ready by every gate\n")
    rc = go("land", b5, "--land")
    case("⛔ R1-F1: a member that went HOLD after the batch is NOT merged — land re-asks immediately before merging",
         (rc, "is not READY now" in text(), len(merges()) - n0), (1, True, 0))
    gh.ready_override[6] = (1, "  NO  mergeability       rc=1  mergeStateStatus is DIRTY\n\nNOT READY\n")
    rc = go("land", b5, "--land")
    case("R1-F1: ...and NOT READY-because-DIRTY, admissible while assembling, is not READY enough to merge",
         (rc, "is not READY now" in text(), len(merges()) - n0), (1, True, 0))
    del gh.ready_override[6]
    gh.on_ready = lambda n: gh.prs[n].update(base="other")
    rc = go("land", b5, "--land")
    case("⛔ C2: a member retargeted away from master just before its merge is NOT merged",
         (rc, "changed under the landing" in text(), len(merges()) - n0), (1, True, 0))
    gh.prs[6]["base"] = "master"
    m5 = _fx(origin, "rev-parse", "refs/heads/master")
    gh.on_ready = lambda n: push_master("race.md")
    rc = go("land", b5, "--land")
    case("⛔ C1: master moving after it was validated STOPS the landing before the merge, merging nothing",
         (rc, "origin/master moved from" in text(), len(merges()) - n0), (1, True, 0))
    gh.on_ready = None
    _fx(origin, "update-ref", "refs/heads/master", m5)
    gh.refuse_merge = True
    rc = go("land", b5, "--land")
    case("R1-F7: land STOPS on a merge gh refused, saying so",
         (rc, "gh refused to merge PR #6" in text(), gh.prs[6]["state"]), (1, True, "OPEN"))
    case("r1 CX-1: `land` drops the user part of an address in gh's refusal to merge",
         ("https://example.test/r" in text(), "sam:" in text()), (True, False))
    gh.refuse_merge = False
    gate["rc"] = 1
    mark, n1 = len(order), len(merges())
    rc = go("land", b5, "--land")
    gate["rc"] = 0
    case("T7 row 5: a land refused at its start merges nothing and pushes nothing: rc 1, the output ends in a STOP",
         (rc, lines[-1].startswith("STOP — CI capacity:"), len(merges()) - n1, pushes(order[mark:])),
         (1, True, 0, []))
    mark = len(order)
    rc = go("land", b5, "--land")
    cs = order[mark:]
    a = gated(cs, "--ask")
    first_merge = next((c for c in cs if c[:3] == ["gh", "pr", "merge"]), None)
    case("T7 row 4: land asks once, before its first merge",
         ([c[2:] for c in a], bool(a and first_merge) and at(cs, a[0]) < at(cs, first_merge)),
         ([["--ask", "land", "--holder", f"batch-ci-land:{b5}"]], True))
    case("T7 row 7: a land that lands whole (no refresh) releases the reservation the ask printed, once",
         ([c[2:] for c in gated(cs, "--release")], gated(cs, "--bind")), ([["--release", gate["ids"][-1]]], []))
    case("a clean two-member batch lands whole (rc 0), master's tree == the batch's",
         (rc, _fx(origin, "rev-parse", "refs/heads/master^{tree}"), gh.prs[6]["state"], gh.prs[7]["state"]),
         (0, _fx(origin, "rev-parse", f"{t5}^{{tree}}"), "MERGED", "MERGED"))
    hooks["release_crash"] = True
    try:
        rc = go("land", b5, "--land")
    except OSError as exc:
        rc = f"OSError: {exc}"
    hooks.clear()
    case("⛔ CL-L5: ...and a landing that is whole stays rc 0 and LANDED, with the failed release said",
         (rc, [x.split(" ")[0] for x in lines[-2:]]), (0, ["LANDED", "⚠"]))

    # ── R1-F3: a stacked member whose batch tree GitHub's squash would NOT reproduce ──
    h8 = make_pr(8, {"docs/stack.md": lambda s: s.replace("a\n", "a\nL\n")})
    make_pr(9, {"docs/stack.md": lambda s: s.replace("L\n", "")}, base=h8)
    rc = go("plan", "--push", "--exclude", "3", at=now + dt.timedelta(minutes=5))
    b6 = "batch/20261106-1825"
    t6 = _fx(origin, "rev-parse", f"refs/heads/{b6}")
    gh.green(b6, t6)
    n0 = len(merges())
    rc = go("land", b6, "--land")
    case("⛔ R1-F3: land PREDICTS the squash and refuses BEFORE merging a member whose squash is not the batch's tree",
         (rc, "would give tree" in text(), len(merges()) - n0, gh.prs[9]["state"]), (1, True, 1, "OPEN"))
    case("...the batch had dropped the stacked line; the squash would have kept it",
         (_fx(origin, "show", f"{t6}:docs/stack.md"), _fx(origin, "show", "refs/heads/master:docs/stack.md")),
         ("a\nb\nc", "a\nL\nb\nc"))

    # ── R2-F3: a member whose READY rests on exact-tree loosening answers is never refreshed ──
    answers = lambda s: json.dumps({"loosening_answers": {"x1": "not a loosening"}})
    h11 = make_pr(11, {"docs/backlog.md": row(11)})
    h12 = make_pr(12, {"docs/backlog.md": row(12), VERDICT_DIR + "r-r1.json": answers})
    make_pr(13, {"docs/backlog.md": row(13), VERDICT_DIR + "s-r1.json": answers})
    rc = go("plan", "--push", "--exclude", "3,9", at=now + dt.timedelta(minutes=6))
    t7 = _fx(origin, "rev-parse", "refs/heads/batch/20261106-1826")
    case("⛔ R2-F3: a member whose READY rests on exact-tree loosening answers is placed FIRST, ahead of a lower PR, "
         "so it lands onto the master it was reviewed against", [m["pr"] for m in members_of(run, root, t7)], [12, 11])
    case("⛔ R2-F3: a SECOND such member that conflicts with the first is EJECTED, never refreshed later: it needs "
         "re-review after the master merge",
         ("EJECTED PR #13" in text(), "needs re-review after the master merge" in text()), (True, True))
    bw = td / "bw"                                  # a batch assembled OTHERWISE: the answer-bound member second
    _fx(root, "worktree", "add", "-q", "--detach", str(bw), REMOTE_BASE)
    for n_, h_ in ((11, h11), (12, h12)):
        case(f"R2-F3 fixture: PR {n_} merges into the hand-built batch", merge_into(run, bw, h_), None)
        _fx(bw, "commit", "-q", "-m", merge_message(n_, h_))
    t8 = _fx(bw, "rev-parse", "HEAD")
    _fx(bw, "push", "-q", "origin", "HEAD:refs/heads/batch/20261106-1827")
    _fx(root, "worktree", "remove", "--force", str(bw))
    gh.green("batch/20261106-1827", t8)
    before12 = gh.head(12)
    rc = go("land", "batch/20261106-1827", "--land")
    case("⛔ R2-F3: land never REFRESHES an answer-bound member that went DIRTY: it STOPS before any push, naming the "
         "re-review and how to land the rest",
         (rc, "needs re-review after the master merge" in text(), "--exclude 12" in text(), gh.head(12) == before12,
          gh.prs[11]["state"]), (1, True, True, True, "MERGED"))

    # ── backlog #940: a refresh of a member that is NOT PR 2 on `pr2`, so a PR number or branch hard-coded in
    # `_refresh`'s `renew`/`bind` calls is seen. PRs 14 and 15 each add a backlog row: the batch unions them, and PR 15
    # turns DIRTY once PR 14 lands ──
    h15 = (make_pr(14, {"docs/backlog.md": row(14)}), make_pr(15, {"docs/backlog.md": row(15)}))[1]
    rc = go("plan", "--push", "--exclude", "3,9,12,13", at=now + dt.timedelta(minutes=8))
    b9 = "batch/20261106-1828"
    t9 = _fx(origin, "rev-parse", f"refs/heads/{b9}")
    gh.green(b9, t9)
    case("backlog #940 fixture: a batch of PRs 14 and 15 is assembled",
         (rc, [m["pr"] for m in members_of(run, root, t9)]), (0, [14, 15]))
    gh.on_ready = lambda n: gate.update(rc=1) if n == 15 else None     # the slot is taken while PR 15 is checked
    rc = go("land", b9, "--land")
    gh.on_ready, gate["rc"] = None, 0
    case("⛔ backlog #940: a renewal refused before PR 15's refresh names PR 15, pushes nothing, and PR 14 stays landed",
         (rc, "PR #15's refresh was not pushed" in lines[-1], gh.head(15) == h15, gh.prs[14]["state"]),
         (1, True, True, "MERGED"))
    mark, m15 = len(order), _fx(origin, "rev-parse", "refs/heads/master")
    rc = go("land", b9, "--land")
    cs, r15 = order[mark:], gh.head(15)
    case("⛔ backlog #940: T7 row 6 for PR 15: its refresh is bound to ITS branch `pr15` and the sha pushed to it",
         (rc, [c[2:] for c in gated(cs, "--bind")], [c[-1] for c in pushes(cs)],
          _fx(origin, "rev-list", "--parents", "-n", "1", r15).split()[1:]),
         (1, [["--bind", gate["ids"][-1], "--branch", "pr15", "--sha", r15]], [f"{r15}:refs/heads/pr15"], [h15, m15]))
    gh.green_heads.add(r15)
    rc = go("land", b9, "--land")
    case("backlog #940: ...and re-running land merges that refresh: master's tree is the batch's (rc 0)",
         (rc, _fx(origin, "rev-parse", "refs/heads/master^{tree}"), gh.prs[15]["state"]),
         (0, _fx(origin, "rev-parse", f"{t9}^{{tree}}"), "MERGED"))

    # ── backlog #940 r1 (CL1-M1): the member refreshed above is the LAST of its batch, as PR 2 is; so a refresh of
    # `members[-1]`/`trees[-1]` in place of the CURRENT member passed. PRs 16, 17, 18 each add a backlog row, and the
    # MIDDLE one, PR 17, is refreshed once PR 16 lands. It also asserts both parents (CL1-L1). PR 17's head branch is
    # `feat-17`, not `pr17`, so a refresh that derives the branch from the PR number is seen (r3, CL3-L1) ──
    make_pr(16, {"docs/backlog.md": row(16)})
    h17 = make_pr(17, {"docs/backlog.md": row(17)}, branch="feat-17")
    make_pr(18, {"docs/backlog.md": row(18)})
    rc = go("plan", "--push", "--exclude", "3,9,12,13", at=now + dt.timedelta(minutes=9))
    b10 = "batch/20261106-1829"
    t10 = _fx(origin, "rev-parse", f"refs/heads/{b10}")
    gh.green(b10, t10)
    ms10 = members_of(run, root, t10)
    case("backlog #940 r1 fixture: a batch of PRs 16, 17 and 18 is assembled", (rc, [m["pr"] for m in ms10]),
         (0, [16, 17, 18]))
    gh.on_ready = lambda n: gate.update(rc=1) if n == 17 else None
    rc = go("land", b10, "--land")
    gh.on_ready, gate["rc"] = None, 0
    case("⛔ backlog #940 r1: a renewal refused before the MIDDLE member's refresh names PR 17, and pushes nothing",
         (rc, "PR #17's refresh was not pushed" in lines[-1], gh.head(17) == h17, gh.prs[16]["state"]),
         (1, True, True, "MERGED"))
    mark, m17 = len(order), _fx(origin, "rev-parse", "refs/heads/master")
    rc = go("land", b10, "--land")
    cs, r17 = order[mark:], gh.head(17)
    case("⛔ backlog #940 r1: the MIDDLE member PR 17's refresh is bound to ITS branch `feat-17` and pushed there, "
         "its parents are "
         "PR 17's head then origin/master, and its tree is the batch's after PR 17",
         (rc, [c[2:] for c in gated(cs, "--bind")], [c[-1] for c in pushes(cs)],
          _fx(origin, "rev-list", "--parents", "-n", "1", r17).split()[1:], _fx(origin, "rev-parse", f"{r17}^{{tree}}")),
         (1, [["--bind", gate["ids"][-1], "--branch", "feat-17", "--sha", r17]], [f"{r17}:refs/heads/feat-17"], [h17, m17],
          ms10[1]["tree"]))

    try:
        members_of(run, root, _fx(root, "rev-parse", REMOTE_BASE))
        _why = "no exception"
    except Exception as exc:
        _why = f"{type(exc).__name__}: {exc}"
    case("R1-F7: members_of refuses a branch with no batch merge commit beyond master",
         _why, "CannotRun: the branch holds no batch merge commit beyond origin/master")
    case("...and reads a batch's members back from its merge commits, in order",
         [m["pr"] for m in members_of(run, root, t5)], [6, 7])

    _ran: list = []                                 # RECORDED, never raised: main turns an exception into rc 2,
    def _no_run(cmd, cwd=None):                     # the same rc the guard returns, so a raise could not fail
        _ran.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, "", "")
    case("status/land refuse a branch that is not batch/*, before running anything (rc 2)",
         ([main([c, "master"], run=_no_run, root=root, out=lambda _l: None) for c in ("status", "land")], _ran),
         ([2, 2], []))

    case("⛔ redesign: no command this script ran in this suite (every plan, status and land) made, moved or removed a "
         "local batch ref", touched, [])

    built = [c[2:] for c in gate_calls]
    misspelled = [[{"--branch": "--brnch", "--holder": "--holdr"}.get(w, w) for w in c] for c in built
                  if "--branch" in c or "--holder" in c]
    case("T7 row 10: every argv this script built for the gate parses with the gate's own parse_args (ask, bind and "
         "release each seen); the same argvs with a misspelled flag do not",
         (sorted({c[0] for c in built}), [c for c in built if cc.parse_args(c) is None],
          bool(misspelled) and all(cc.parse_args(c) is None for c in misspelled)),
         (["--ask", "--bind", "--release"], [], True))


def _e2e_union(case, td: Path) -> None:
    """The union policies through REAL git merges: diff3 hunks as git writes them (C4, R1-F2), and a
    modify/delete conflict (R1-F7)."""
    repo = td / "union"
    _fx(td, "init", "-q", "-b", "master", str(repo))

    def run(cmd, cwd=None):
        return subprocess.run(cmd, capture_output=True, text=True, cwd=str(cwd or repo))

    def merged(path, base, ours, theirs, clean_only=False):
        """`base` committed; ours/theirs are full new contents (None = delete). The merged text, or why refused."""
        _fx(repo, "checkout", "-q", "-B", "master")
        (repo / path).parent.mkdir(parents=True, exist_ok=True)
        (repo / path).write_text(base)
        _fx(repo, "add", "-A")
        _fx(repo, "commit", "-q", "--allow-empty", "-m", "base")
        for side, content in (("ours", ours), ("theirs", theirs)):
            _fx(repo, "checkout", "-q", "-B", side, "master")
            if content is None:
                _fx(repo, "rm", "-q", path)
            else:
                (repo / path).write_text(content)
                _fx(repo, "add", "-A")
            _fx(repo, "commit", "-q", "-m", side)
        _fx(repo, "checkout", "-q", "ours")
        why = merge_into(run, repo, "theirs", clean_only=clean_only)
        if why:
            return "REFUSED: " + why
        out = (repo / path).read_text()
        _fx(repo, "commit", "-q", "-m", "merged")
        return out

    def entry(w, date="2026-11-06"):
        return f"\n## {date}\nSummary {w}.\nResult: passed\n<!--tech-->\ntech {w}\n"

    # A spy on the postcondition: what `merge_into` asked it, and what it answered (restored by the caller's finally).
    calls: list = []
    real_pc = globals().get("postcondition")

    def spy(*a):
        got = real_pc(*a)
        calls.append((a[4], got))
        return got
    globals()["postcondition"] = spy
    try:
        _e2e_union_cases(case, repo, run, merged, entry, calls)
    finally:
        globals()["postcondition"] = real_pc


def _e2e_union_cases(case, repo: Path, run, merged, entry, calls: list) -> None:
    e = "docs/dashboard-entries.md"
    calls.clear()
    case("⛔ C4/R1-F2 through real git: two SAME-DAY dashboard entries both land WHOLE — heading, marker, shared line",
         merged(e, "# E\n", "# E\n" + entry("A"), "# E\n" + entry("B")), "# E\n" + entry("A") + entry("B"))
    case("PC18: ...and the postcondition was asked about that conflicted merge, once, and HELD",
         calls, [("blocks", [])])
    case("PC10 through real git (§6 bound 3): the same entry appended by both is EJECTED, by P1",
         merged(e, "# F\n", "# F\n" + entry("A"), "# F\n" + entry("A")).startswith(
             "REFUSED: docs/dashboard-entries.md: P1"), True)
    case("R2-F3 through real git: clean_only refuses even an append-only conflict the union would resolve",
         merged(e, "# G\n", "# G\n" + entry("A"), "# G\n" + entry("B"), clean_only=True),
         "REFUSED: it conflicts in docs/dashboard-entries.md")
    g = "docs/goal-threads.md"
    gb = "## GOAL g\n> 2026-11-06 09:00 \"x\"\n- fix · backlog #1 · one\n"
    case("goal threads through real git: two threads appended to one goal are both kept",
         merged(g, gb, gb + "- fix · backlog #2 · two\n", gb + "- fix · backlog #3 · three\n"),
         gb + "- fix · backlog #2 · two\n- fix · backlog #3 · three\n")
    rb = "## GOAL dev-speed\n- fix · one\n## GOAL product\n- fix · PR #392 · held\n"
    case("⛔ R2-F1 through real git: a thread appended to the LAST goal stays under it when the other member "
         "opened a new goal",
         merged(g, rb, rb + "\n## GOAL billing\n> new goal\n- fix · PR #600 · billing thing\n",
                rb + "- fix · PR #601 · a product thread\n"),
         rb + "- fix · PR #601 · a product thread\n\n## GOAL billing\n> new goal\n- fix · PR #600 · billing thing\n")
    eb = "# E\n" + entry("A")
    case("⛔ R2-F1 through real git: a line added to the last dashboard entry stays in it when the other member "
         "added a new entry",
         merged(e, eb, eb + entry("B", "2026-11-07"), eb + "addendum A\n"),
         eb + "addendum A\n" + entry("B", "2026-11-07"))
    d = "docs/reviews/decision-scheme/decision-log.jsonl"
    case("decision log through real git: one record per line, each side's records land",
         merged(d, '{"a":0}\n', '{"a":0}\n{"a":1}\n{"a":2}\n', '{"a":0}\n{"a":3}\n'),
         '{"a":0}\n{"a":1}\n{"a":2}\n{"a":3}\n')
    case("decision log through real git (§6 bound 3): a record BOTH sides added is EJECTED by P1, never deduped",
         merged(d, '{"a":0}\n', '{"a":0}\n{"a":1}\n{"a":2}\n', '{"a":0}\n{"a":1}\n{"a":3}\n').startswith(
             f"REFUSED: {d}: P1"), True)
    case("R1-F7: an append-only file DELETED on one side and appended on the other is refused, for that reason",
         merged("docs/backlog.md", "| 1 | one |\n", None, "| 1 | one |\n| 2 | two |\n"),
         "REFUSED: docs/backlog.md was deleted on one side")

    def clean_after():
        return _fx(repo, "status", "--porcelain", "--untracked-files=no")

    cb = ("# T\n\n## GOAL product\n> req\n- fix · PR #1 · one\n- fix · PR #5 · two\n- fix · PR #6 · three\n"
          "- fix · PR #7 · four\n")
    ct = cb.replace("- fix · PR #5", "\n## GOAL billing\n> breq\n- fix · PR #5")
    calls.clear()
    got = merged(g, cb, cb + "- fix · PR #2 · A product thread\n", ct)
    case("⛔ PC15 R3-F1-CLEAN: git merges a mid-section heading with NO conflict, misplacing ours' thread — the "
         "postcondition runs on the CLEAN path and ejects it (P4), and the merge is aborted",
         (got.startswith("REFUSED: docs/goal-threads.md: P4"), "A product thread" in got, clean_after(),
          [c for c, _ in calls]), (True, True, "", ["blocks"]))
    f1b = "# T\n\n## GOAL product\n> req\n- fix · PR #1 · existing\n"
    got = merged(g, f1b, f1b + "- fix · PR #2 · A product thread\n",
                 "# T\n\n## GOAL product\n> req\n\n## GOAL billing\n> breq\n- fix · PR #1 · existing\n"
                 "- fix · PR #3 · B billing thread\n")
    case("⛔ PC16 R3-F1 through real git (one conflict hunk; the heading merged cleanly) -> ejected, P4",
         (got.startswith("REFUSED: docs/goal-threads.md: P4"), clean_after()), (True, ""))
    f2b = "# T\n\n## GOAL product\n- fix · PR #1 · original\n"
    got = merged(g, f2b, f2b + "- fix · PR #2 · A addition\n", "# T\n\n## GOAL product\n- fix · PR #1 · replaced by B\n")
    case("⛔ PC17 R3-F2 through real git: theirs' replacement of a base line is not undone -> ejected, P3",
         (got.startswith("REFUSED: docs/goal-threads.md: P3"), "original" in got, clean_after()), (True, True, ""))

    # PC19: a criss-cross — two merge bases. A virtual base cannot be read back with `git show`, so a union file
    # changed on both sides is refused rather than checked against a guess.
    _fx(repo, "checkout", "-q", "-B", "master")
    (repo / g).write_text("## GOAL x\n- fix · base\n")
    (repo / "x.txt").write_text("x\n")
    (repo / "y.txt").write_text("y\n")
    _fx(repo, "add", "-A")
    _fx(repo, "commit", "-q", "-m", "cc base")
    for side, other in (("cx-o", "x.txt"), ("cx-t", "y.txt")):
        _fx(repo, "checkout", "-q", "-B", side, "master")
        (repo / other).write_text(side + "\n")
        _fx(repo, "commit", "-q", "-am", side)
    o1, t1 = _fx(repo, "rev-parse", "cx-o"), _fx(repo, "rev-parse", "cx-t")
    _fx(repo, "checkout", "-q", "cx-o")
    _fx(repo, "merge", "-q", "--no-edit", t1)
    _fx(repo, "checkout", "-q", "cx-t")
    _fx(repo, "merge", "-q", "--no-edit", o1)
    for side in ("cx-o", "cx-t"):
        _fx(repo, "checkout", "-q", side)
        (repo / g).write_text((repo / g).read_text() + f"- fix · {side}\n")
        _fx(repo, "commit", "-q", "-am", side + " thread")
    _fx(repo, "checkout", "-q", "cx-o")
    calls.clear()
    got = str(merge_into(run, repo, "cx-t"))
    case("⛔ PC19: SEVERAL merge bases with a union file changed on both sides -> refused, naming why; aborted",
         (len(_fx(repo, "merge-base", "--all", "cx-o", "cx-t").split()), "several merge bases" in got,
          "docs/goal-threads.md" in got, clean_after()), (2, True, True, ""))
    one = "## GOAL one\n- fix · one\n"
    _fx(repo, "checkout", "-q", "-B", "master")
    (repo / g).write_text(one)
    _fx(repo, "commit", "-q", "-am", "one base")
    _fx(repo, "checkout", "-q", "-B", "one-o", "master")
    (repo / g).write_text(one + "- fix · two\n")
    _fx(repo, "commit", "-q", "-am", "one-o")
    _fx(repo, "checkout", "-q", "-B", "one-t", "master")
    (repo / "y.txt").write_text("changed elsewhere\n")
    _fx(repo, "commit", "-q", "-am", "one-t")
    _fx(repo, "checkout", "-q", "one-o")
    calls.clear()
    got = merge_into(run, repo, "one-t")
    case("PC20: a union file changed on ONE side only is git's whole-side take: merged, and NOT checked",
         (got, (repo / g).read_text(), calls), (None, one + "- fix · two\n", []))
    _fx(repo, "commit", "-q", "-m", "one merged")


if __name__ == "__main__":
    sys.exit(_self_test() if "--self-test" in sys.argv else main(sys.argv[1:]))
