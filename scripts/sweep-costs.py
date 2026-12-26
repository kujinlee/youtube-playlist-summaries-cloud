#!/usr/bin/env python3
"""Build `scripts/sweep-costs.json` — the mutation sweep's per-target COST TABLE — from CI shard logs.

backlog #588. `check-plan-code.py --mutate --shard I/N` cuts the sorted mutation list into N contiguous
runs of equal ESTIMATED cost (`sweep_partition`). The estimate is this table: per target, the median
control seconds, the median re-control seconds and the mean seconds per mutation, measured from the
progress lines of real CI shard logs, plus two defaults for a target the table has never seen. ⟳ r1
(Claude M1): the defaults are the 90th percentile OVER TARGETS (nearest rank) of the per-mutation mean
and of control + re-control — a median was the optimistic guess for exactly the target that matters, a
big suite that is new or was renamed. check-plan-code also judges whether a table still covers the
POOL a run partitions — the manifest, or a pull request's selection (`cost_coverage`: at least 95% of its
ENTRIES priced, a count, not a share of the cost). ⟳ backlog #795: that floor no longer bounds the RUN — a
table under it is still cut by, with a loud warning, so the defaults may price any share of what a run
partitions. It governs the warning and `--fit`, which refuses to price a cut under the floor.

usage:
  python3 scripts/sweep-costs.py --run LABEL TREE LOGDIR [--run ...] [--out scripts/sweep-costs.json]
                                 [--predict N] [--keep TARGET ...]
  python3 scripts/sweep-costs.py --fit        # does the committed cut fit ci.yml's budget? (backlog #754)
  python3 scripts/sweep-costs.py --self-test  # 71 cases

  LABEL   names the run in the table's `sources` (e.g. `43662666915@033fe20c`: run id @ commit).
  TREE    a checkout of the repository AT THE RUN'S COMMIT (`git worktree add --detach <dir> <sha>`).
  LOGDIR  that run's shard job logs, one `shard*.log` per job (`gh run view <id> --log` split per job,
          or `gh api repos/<o>/<r>/actions/jobs/<job>/logs`).
  WHICH RUN (⟳ backlog #651): a completed NIGHTLY (`workflow_dispatch`) run of ci.yml — since #651 the only full sweep
          CI produces regularly (a master push no longer sweeps; a pull request sweeps a selection, refused
          below). `gh run list --workflow CI --event workflow_dispatch --branch master --status success`. A `batch/**`
          push sweeps in full at one seed and is read too.
  --predict N   print each shard's estimate under the NEW table for the CURRENT tree's manifest.
  --keep TARGET (backlog #754 C2) carry TARGET's HAND-PRICED row and its `hand-timed:TARGET@…` note over from the
          table at --out: a target no run can price yet (newer than every run, or a suite that grew since). Pool
          the last two or three green nightlies (one --run each); a single run's prices swing up to ~40%.
          ⚠ BIAS (r1 fold, Claude F3): a nightly goes red exactly when its shards run slow, so pooling GREEN runs
          only biases prices DOWN. It stays green-only because a red run cannot be read: a shard that ran out wrote
          no verdict line, which `parse_log` refuses, and `run_identity` refuses a run that lacks any shard 1..N.
          SLOWDOWN carries the bias: the completed shards of the two red nightlies 46287430957 and 46518077491
          ran at up to 1.294x the table these runs built, under its 1.44.
  --fit   (backlog #754 C1) price the CURRENT manifest's worst shard under the committed table and partition, and
          check it against each event's budget in the committed ci.yml: SETUP_S + seeds x (worst x SLOWDOWN +
          TAIL_RUNS x check-plan-code's SUITE_TIMEOUT_CEILING) must be at most limit x 60 - SWEEP_HEADROOM (the
          tail term is one slow mutant: see TAIL_RUNS). Exit 0 fits, 1 does not (it names the N or limit that
          would), 2 CANNOT RUN. Run by the `verify` job on every event. It FAILS when the manifest or a price
          grows, or the limit or N shrinks, until that sum no longer fits. ⚠ It reads the COMMITTED TEXT only:
          for honest edits, not a boundary against an edit written to get past it (`fit`'s docstring).
  A REFRESH PR that RAISES rows is growth to `scripts/check-sweep-growth.py` (backlog #755, r3): it
          appends its own `scripts/sweep-growth.jsonl` row for the drift it discovers (see that docstring).

⛔ ATTRIBUTION IS THE RUN'S OWN. Which mutations a shard held is decided by the partition function of
the tree that ran it — `sweep_shard` with that tree's own table where it exists, else `shard_slice`
(the round-robin of every run before backlog #588) — imported from TREE, never re-implemented here.
So is the text of each progress line: it must equal what that tree's `progress_line` writes for the
expected subject, exactly (⟳ r1, Codex 2 — a prefix match accepted a first character, an empty label
or a bare `…`). A log that does not match that attribution exactly (counts, order, text) is REFUSED,
never averaged: a cost assigned to the wrong target would skew every later partition in silence.
⛔ A RUN IS ITS SHARDS' IDENTITIES (⟳ r1, Codex 1): every index 1..total exactly once, one total, one
event, checked before any row is accumulated — a count let a duplicate stand in for a missing shard.
⛔ PER SEED (⟳ backlog #651 r1, Claude M2; was "a `schedule` run is refused"): the table is ONE seed's
seconds. A run that swept under N hash seeds (ci.yml's `--seeds`, backlog #506) ran every control, mutant
and re-control once per seed, so each line's gap is divided by N — and N is the RUN'S OWN: the seeds its
verdict line lists (`… under PYTHONHASHSEED 0, 654415945`, written by `check-plan-code.verdict_line` from
the seeds it actually ran), never a number written here. A `schedule` log whose verdict lists none is
REFUSED: its divisor would be a guess. ⚠ BOUND: gap / N is the MEAN over the seeds, an estimate of one
seed's cost — the file writes and reverts around a mutant are counted N-fold too (small), and the one-off
copy of the tree per extra seed happens before the first progress line, so it is in no gap.
⛔ NEVER WRITES A TABLE check-plan-code WOULD REFUSE (⟳ r1, Codex 3): the output is parsed by that
reader first, so a bad run can never replace a usable table on disk.

Exit: 0 written (or, --fit, fits); 1 a log REFUSED (its reason printed), or --fit does not fit; 2 CANNOT RUN (bad
arguments, unreadable input).

CALLERS: `--fit` is run by ci.yml's `verify` job on every event (backlog #754). The table BUILD is run by hand,
from completed nightly runs' logs (above), when the sweep's shard times drift, `--fit` fails, or `check-plan-code`
says the table no longer covers the manifest — it reads downloaded CI logs, which no hook or workflow step has;
`check-plan-code` reads the table it writes, and falls back to round-robin, LOUDLY, when that table is missing or
unusable; one that no longer covers the manifest is still cut by, with a loud annotation (backlog #795), and
`--fit` is CANNOT RUN on it.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import importlib.util
import io
import itertools
import json
import math
import pathlib
import re
import statistics
import sys

HERE = pathlib.Path(__file__).resolve().parent
TABLE = "scripts/sweep-costs.json"
SCHEMA = 1

# `2026-11-15T01:21:33.2365152Z <body>` — the runner's timestamp, 7 fractional digits, then the line.
LINE = re.compile(r"^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.(\d+))?Z (.*)$")
PROG = re.compile(r"^\[(\d+)/(\d+)\] (.*)$")
VERDICT = re.compile(r"^(OK|FAIL|NOT MEASURED|CANNOT RUN)\b.*\bmeasured over shard (\d+) of (\d+)")
# The events whose sweep runs more than one hash seed (ci.yml's `--seeds`, backlog #506): the nightly's dispatch, and
# `schedule`, its event until backlog #1070 — the log of an older nightly is still read by the same rule.
MULTI_SEED_EVENTS = ("workflow_dispatch", "schedule")
# The verdict line's own tail when the run was seed-varied (`check-plan-code.verdict_line`): the seeds it ran.
SEEDS = re.compile(r" under PYTHONHASHSEED ([0-9]+(?:, [0-9]+)*)$")
# backlog #651 r2 (Codex M2): the words that DECLARE a seed list, well-formed or not. Present means the run said it
# was seed-varied, so a tail SEEDS does not read is a damaged declaration, never "no seeds" (that read divided a
# two-seed run's gaps by 1). `PYTHONHASHSEED=3`, the per-mutation form, is no declaration.
SEEDS_DECLARED = " under PYTHONHASHSEED "


class Refused(ValueError):
    """A log that cannot be attributed exactly. Its message is the reason."""


def _secs(stamp: str, frac: "str | None") -> float:
    try:
        t = dt.datetime.fromisoformat(stamp + "+00:00").timestamp()
    except ValueError as exc:   # r1 (Codex 4): `2026-13-15…` matches LINE and is no date
        raise Refused(f"timestamp {stamp!r} is not a date ({exc})") from None
    return t + (float("0." + frac) if frac else 0.0)


# r2 (Codex 3): a count is at most this many ASCII digits. `\d+` bounded the ALPHABET and not the LENGTH, and
# past 4,300 digits `int()` raises a plain ValueError (Python's digit limit) — a crash where a reason was owed.
COUNT_DIGITS = 9


def _count(v: str, what: str) -> int:
    """PURE. A shard count read from a log -> int, else `Refused`. ⛔ THE ONE PLACE A LOG'S DIGITS BECOME AN
    INT: the env block's two counts AND the verdict line's two go through it (r2: the verdict's did not, and
    4,301 digits there crashed the same way). The refusal never echoes an over-long value."""
    if not re.fullmatch(r"[0-9]+", v):
        raise Refused(f"{what} is {v[:40]!r}, not a non-negative integer")
    if len(v) > COUNT_DIGITS:
        raise Refused(f"{what} is {len(v)} digits long, over {COUNT_DIGITS}: not a shard count")
    return int(v)


def _env_count(env: str, key: str) -> int:
    """`KEY: 12` -> 12. r1 (Codex 4): anything but a non-negative integer is a refusal, not a ValueError."""
    return _count(env.split(":", 1)[1].strip(), key)


def seed_count(verdict: str, event: str) -> int:
    """PURE. How many hash seeds the shard ran every suite under: the number of seeds its OWN verdict line
    lists, 1 when it lists none. ⛔ Never a constant: the workflow decides the seeds (`SEEDS=` in ci.yml's
    sweep step) and may decide otherwise tomorrow; the verdict line is what the harness actually ran. A
    `schedule` verdict that lists none is `Refused` — that event is seed-varied, so 1 would be a guess that
    doubles every cost in the table. ⛔ r2 (Codex M2): ABSENT and MALFORMED are different. A verdict that
    DECLARES seeds (SEEDS_DECLARED) but whose tail is not exactly one well-formed list — `0, bad`, a list
    mid-line, two declarations — is `Refused` for EVERY event: it is a seed-varied run whose count is unknown."""
    declared = verdict.count(SEEDS_DECLARED)
    m = SEEDS.search(verdict)
    if declared:
        if declared != 1 or not m:
            raise Refused(f"the verdict line declares hash seeds ({SEEDS_DECLARED.strip()!r}) but not as one "
                          f"well-formed list at its end: the number to divide its times by is unknown")
        return len(m.group(1).split(", "))
    if event in MULTI_SEED_EVENTS:
        raise Refused(f"a {event!r} run sweeps every suite under several hash seeds (`--seeds`), and this "
                      f"verdict line does not list them: the number to divide its times by is unknown")
    return 1


def parse_log(text: str) -> dict:
    """PURE. One shard job's log -> `{index, total, event, seeds, prog: [(t, line)], end, verdict}`.

    `index` is 1-based (the env block's `SHARD_INDEX` is the 0-based `--shard0`). `end` is the verdict
    line's time, so the last re-control has a cost. Raises `Refused` when any of them is missing or
    malformed, when the index is outside the total, when a seed-varied run's verdict does not list its
    seeds (`seed_count`), when the
    verdict is a selection (a PR run sweeps a DIFF-SCOPED subset, so its shards are not the table's
    partition), or when the run did not finish (NOT MEASURED / CANNOT RUN)."""
    idx = tot = end = verdict = event = None
    prog = []
    for raw in text.splitlines():
        m = LINE.match(raw.lstrip("\ufeff"))
        if not m:
            continue
        t, body = _secs(m.group(1), m.group(2)), m.group(3)
        env = body.strip()
        if env.startswith("SHARD_INDEX:") and idx is None:
            idx = _env_count(env, "SHARD_INDEX") + 1
        elif env.startswith("SHARD_TOTAL:") and tot is None:
            tot = _env_count(env, "SHARD_TOTAL")
        elif env.startswith("EVENT:") and event is None:
            event = env.split(":", 1)[1].strip()
        if PROG.match(body) and end is None:
            prog.append((t, body))
            continue
        v = VERDICT.match(body)
        if v and prog and end is None:
            end, verdict = t, body
    if idx is None or tot is None:
        raise Refused("no SHARD_INDEX / SHARD_TOTAL in the job's env block")
    if not 1 <= idx <= tot:   # r1 (Codex 1): index 0 was read by Python's negative indexing as the LAST shard
        raise Refused(f"SHARD_INDEX {idx - 1} is outside 0..{tot - 1} (SHARD_TOTAL {tot})")
    if event is None:
        raise Refused("no EVENT in the job's env block, so the number of hash seeds the run swept is unknown")
    if end is None:
        raise Refused("no verdict line (`OK|FAIL ... measured over shard I of N`) after the progress lines")
    if not verdict.startswith(("OK", "FAIL")):
        raise Refused(f"the shard did not finish: {verdict[:80]}")
    if "DIFF-SCOPED" in verdict or "ONLY" in verdict:
        raise Refused("a SELECTED run (a PR's diff-scoped sweep) is not the full partition")
    vm = VERDICT.match(verdict)
    v_idx, v_tot = _count(vm.group(2), "the verdict's shard"), _count(vm.group(3), "the verdict's total")
    if (v_idx, v_tot) != (idx, tot):
        raise Refused(f"the verdict names shard {vm.group(2)} of {vm.group(3)}, the env {idx} of {tot}")
    return {"index": idx, "total": tot, "event": event, "seeds": seed_count(verdict, event),
            "prog": prog, "end": end, "verdict": verdict}


def attribute(parsed: dict, mine: list, render) -> list:
    """PURE. `(kind, target, seconds)` for every progress line, given the mutations the shard HELD and
    the run tree's own `progress_line` (`render(done, total, label)`).

    The layout is exact: one `control <t>` per touched target in sorted order, then one line per
    mutation `[k/len(mine)]` naming it, then one `re-control <t>` per target — each line EQUAL to what
    `render` writes for it (a long name cut with `…` exactly where `progress_line` cuts it, nowhere
    else). A line's cost is the gap to the next line (the last one's: to the verdict) DIVIDED BY THE RUN'S
    SEED COUNT (`parsed["seeds"]`, backlog #651 r1: one seed's seconds, whatever the run swept under); a
    negative gap is a clock running backwards. Anything else is `Refused` — never skipped, never
    re-ordered to fit."""
    targets = sorted({m["file"] for m in mine})
    prog, n, k = parsed["prog"], len(targets), len(mine)
    if len(prog) != 2 * n + k:
        raise Refused(f"{len(prog)} progress line(s), expected {2 * n + k} "
                      f"({n} control + {k} mutation + {n} re-control)")
    out = []
    for j, (t, body) in enumerate(prog):
        cost = (prog[j + 1][0] if j + 1 < len(prog) else parsed["end"]) - t
        if cost < 0:   # r1 (Codex 3)
            raise Refused(f"line {j + 1}: {body[:60]!r} is followed by a line {-cost:.3f} s EARLIER — the "
                          f"log's clock runs BACKWARDS, so no cost can be read from it")
        if j < n:
            kind, target = "control", targets[j]
            want = render(j + 1, n, f"control {target}")
        elif j < n + k:
            kind, target = "mutation", mine[j - n]["file"]
            want = render(j - n + 1, k, mine[j - n]["name"])
        else:
            kind, target = "recontrol", targets[j - n - k]
            want = render(j - n - k + 1, n, f"re-control {target}")
        if body != want:
            raise Refused(f"line {j + 1}: {body[:80]!r} is not {kind} line {want[:80]!r}")
        out.append((kind, target, cost / parsed["seeds"]))
    return out


def _p90(xs: list) -> float:
    """PURE. The NEAREST-RANK 90th percentile: the smallest value with at least 90% of `xs` at or below it."""
    s = sorted(xs)
    return s[max(0, math.ceil(0.9 * len(s)) - 1)]


def build_table(records: list, sources: list) -> dict:
    """PURE. Attributed `(kind, target, seconds)` rows, pooled across every shard of every run -> the
    table. Per target: MEDIAN control, MEDIAN re-control (one sample per shard that touched it — a
    median, since a cold runner's first suite is an outlier), MEAN per-mutation (the quantity a
    partition SUMS). Defaults (⟳ r1, Claude M1): the p90 OVER TARGETS of the per-mutation mean and of
    control + re-control — conservative, so a target the table has never seen is spread, not packed.
    Seconds, to the millisecond."""
    by = {}
    for kind, target, cost in records:
        by.setdefault(target, {"control": [], "recontrol": [], "mutation": []})[kind].append(cost)
    r3 = lambda x: round(x, 3)
    targets = {}
    for t in sorted(by):
        b = by[t]
        if not (b["control"] and b["recontrol"] and b["mutation"]):
            continue   # a target seen without all three is costed at the defaults
        targets[t] = {"control": r3(statistics.median(b["control"])),
                      "recontrol": r3(statistics.median(b["recontrol"])),
                      "mutation": r3(statistics.fmean(b["mutation"])),
                      "samples": len(b["control"]), "mutations": len(b["mutation"])}
    if not targets:
        raise Refused("no target had a control, a re-control and a mutation: nothing to tabulate")
    return {"schema": SCHEMA, "sources": list(sources),
            "defaults": {"mutation": _p90([v["mutation"] for v in targets.values()]),
                         "fixed": r3(_p90([v["control"] + v["recontrol"] for v in targets.values()]))},
            "targets": targets}


def _load_cpc(tree: pathlib.Path):
    path = tree / "scripts" / "check-plan-code.py"
    spec = importlib.util.spec_from_file_location(f"cpc_{abs(hash(str(tree)))}", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def shard_holding(cpc, tree: pathlib.Path, muts: list, index: int, total: int) -> list:
    """IO. The mutations shard `index` of `total` held, by the run tree's OWN partition function and its
    OWN rule for whether its table was usable (`sweep_costs_for`, r1; `load_sweep_costs` before it)."""
    if hasattr(cpc, "sweep_costs_for"):
        return cpc.sweep_shard(muts, index, total, cpc.sweep_costs_for(tree, muts, total)[0])
    if hasattr(cpc, "sweep_shard"):
        return cpc.sweep_shard(muts, index, total, cpc.load_sweep_costs(tree)[0])
    return cpc.shard_slice(muts, index, total)


def run_identity(logs: list) -> int:
    """PURE. `[(file name, parsed)]` of ONE run -> its shard total, or `Refused`. ⟳ r1 (Codex 1, Claude M4):
    a run is every shard 1..total EXACTLY ONCE, under one total, one event and (backlog #651 r1) one SEED
    COUNT (two divisors in one run is two runs, or a shard misread) — checked by IDENTITY, before
    any row is accumulated. Counting distinct shards let a duplicate log (a re-run attempt downloaded beside
    the first) be pooled twice, and let index 0 (read as the last shard) stand in for a missing one."""
    totals = sorted({pa["total"] for _, pa in logs})
    if len(totals) != 1:
        raise Refused(f"two totals or more in one run ({totals}): a run is ONE partition")
    events = sorted({pa["event"] for _, pa in logs})
    if len(events) != 1:
        raise Refused(f"two events or more in one run ({events}): one run is one event")
    seeds = sorted({pa["seeds"] for _, pa in logs})
    if len(seeds) != 1:
        raise Refused(f"two seed counts or more in one run ({seeds}): one run sweeps under ONE set of seeds")
    total, seen = totals[0], {}
    for name, pa in logs:
        if pa["index"] in seen:
            raise Refused(f"a duplicate: {seen[pa['index']]} and {name} are both shard {pa['index']} of {total} "
                          f"— its targets would be counted twice")
        seen[pa["index"]] = name
    missing = sorted(set(range(1, total + 1)) - set(seen))
    if missing:
        raise Refused(f"missing shard(s) {missing[:5]} of {total}: a run is ALL its shards")
    return total


def tabulate(runs: list) -> "tuple[dict, list]":
    """IO. `[(label, tree, logdir)]` -> (table, per-run notes). Raises `Refused` on the first bad log."""
    records, notes = [], []
    for label, tree, logdir in runs:
        cpc = _load_cpc(tree)
        if not hasattr(cpc, "progress_line"):
            raise Refused(f"{label}: the run tree has no progress_line, so its log lines cannot be matched")
        muts, problems = cpc.load_manifests(tree)
        if problems:
            raise Refused(f"{label}: the run tree's manifests do not load: {problems[:2]}")
        logs = sorted(logdir.glob("shard*.log"))
        if not logs:
            raise Refused(f"{label}: no shard*.log in {logdir}")
        parsed = []
        for f in logs:
            try:
                text = f.read_text(encoding="utf-8")
                parsed.append((f.name, parse_log(text)))
            except Refused as exc:
                raise Refused(f"{label}: {f.name}: {exc}") from None
            except (OSError, UnicodeDecodeError) as exc:
                raise Refused(f"{label}: {f.name} is unreadable ({exc})") from None
        try:
            total = run_identity(parsed)
        except Refused as exc:
            raise Refused(f"{label}: {exc}") from None
        for name, pa in parsed:
            try:
                records += attribute(pa, shard_holding(cpc, tree, muts, pa["index"], total), cpc.progress_line)
            except Refused as exc:
                raise Refused(f"{label}: {name}: {exc}") from None
        notes.append(f"{label}: {total} shards, {len(muts)} mutations attributed")
    return build_table(records, [r[0] for r in runs]), notes


def write_table(table: dict, out: pathlib.Path, cpc) -> None:
    """IO. Write `table` to `out` ONLY if check-plan-code's own parser accepts it; else `Refused`, and the
    file on disk is untouched. ⟳ r1 (Codex 3): a table the reader refuses would silently demote every
    later sweep to round-robin — and replace the usable table it overwrote."""
    costs, why = cpc.parse_sweep_costs(json.dumps(table))
    if costs is None:
        raise Refused(f"the table just built does not parse as check-plan-code reads it: {why}")
    out.write_text(json.dumps(table, indent=1, sort_keys=False) + "\n", encoding="utf-8")


def predict(table: dict, n: int) -> list:
    """IO. Each shard's estimate (seconds) under `table` for the CURRENT tree's manifest."""
    cpc = _load_cpc(HERE.parent)
    muts, problems = cpc.load_manifests(HERE.parent)
    if problems:
        raise Refused(f"the current manifests do not load: {problems[:2]}")
    costs, why = cpc.parse_sweep_costs(json.dumps(table))
    if costs is None:
        raise Refused(f"the table just built does not parse: {why}")
    return [cpc.shard_estimate(p, costs) / 1000 for p in cpc.sweep_partition(muts, n, costs)]


# ── backlog #754 C2: a hand-priced row survives a rebuild from runs that cannot price it ─────────────
HAND_NOTE = "hand-timed:"


def keep_rows(table: dict, old: dict, keep: list, manifest: "set | frozenset") -> dict:
    """PURE. `table` (just built from runs) with each target in `keep` carried over from `old` (the table on disk):
    its row, and the `hand-timed:<target>@…` note in `old`'s sources that says where its price came from.

    A target a human priced by hand is one no nightly can price yet — newer than every run, or a suite that grew
    after the run that priced it (backlog #754: explainer-serve's runs price it at 8.4 s, its hand row says 85).
    A rebuild that dropped the row would price it at the default and pack its shard. Refused, never guessed:
      * ⟳ r1 fold (Claude F5): a target no mutation in `manifest` (the current manifests' target files) names —
        a row for a target that no longer exists is a stale price nobody re-reads;
      * a target `old` has no row for;
      * a row `old`'s sources carry no `hand-timed:<target>@` note for — only a price a human wrote down is kept.
    A target the runs DID price takes the hand price: naming it in --keep is the decision that the hand price is
    the newer one (the runs priced explainer-serve before its suite grew). Drop the --keep, and drop its note,
    once a run that postdates the growth prices it. The DEFAULTS stay the measured rows' (`build_table`'s p90,
    computed before any row is kept): a kept guess never moves them. ⟳ r1 fold (Claude F5): `keep` is read as a SET —
    a target named twice is kept once, so its note is written once (twice, the next rebuild refused its own table)."""
    out = dict(table, targets=dict(table["targets"]), sources=list(table["sources"]))
    for t in dict.fromkeys(keep):
        if t not in manifest:
            raise Refused(f"--keep {t}: no mutation in the current manifests targets it — drop the --keep and its "
                          f"`{HAND_NOTE}{t}@` note")
        if t not in old.get("targets", {}):
            raise Refused(f"--keep {t}: the table on disk has no row for it")
        note = [s for s in old.get("sources", []) if s.startswith(f"{HAND_NOTE}{t}@")]
        if len(note) != 1:
            raise Refused(f"--keep {t}: the table on disk has {len(note)} `{HAND_NOTE}{t}@` notes, not one — "
                          f"only a price a human wrote down, once, is kept")
        out["targets"][t] = old["targets"][t]
        out["sources"].append(note[0])
    out["targets"] = dict(sorted(out["targets"].items()))
    return out


# ── backlog #754 C1: the cut's HEADROOM, stated and checked against the committed ci.yml ──────────────
# The cut balances shards on the TABLE's prices; the runner is slower than those prices by a factor nobody wrote
# down, and shards ran out of budget (nightly 46287430957 shard 20; nightly 46518077491 shards 1, 5, 10, 11, 34;
# PR #668's run 46549679727 shard 34, twice). SLOWDOWN is the worst measured ratio of a shard's real work to its
# priced work: 1.44, PR #651 job 140996087998 (gen-backlog-page 28 s a mutation against 19.5 s priced),
# corroborated by nightly 46168422652's worst complete shard (1.37) and PR #668's shard 34 (at least 1.345 — it
# was killed before it finished, so that ratio is censored).
SLOWDOWN = 1.44
# SETUP_S: seconds from the job's first step (where the budget's clock starts) to the first control line —
# checkout, npm ci, the tree copy. Measured at most 43 s over every shard of those runs; 60 states a margin.
SETUP_S = 60
# ⟳ r1 fold (Claude F1): THE TAIL. A uniform factor on MEAN prices does not describe one slow mutant: nightly
# 46518077491 shard 5 (job 142199018990) ran out with a NEW-table price LOWER than the old one, because its mutation
# [2/367] took 808 s (two seeds) where the rest took ~62 s. The harness bounds one suite run at check-plan-code's
# SUITE_TIMEOUT_CEILING (read from it, never copied), and a mutant that comes in GREEN just under it is a survivor,
# which `rerun_fresh` runs ONCE MORE under the same limit — so one mutant can spend TAIL_RUNS ceilings per seed
# (a timeout is CANNOT RUN, which is never re-run, so not more). The fit adds that once per seed: it models ONE tail
# mutant per shard, on top of the shard's priced work x SLOWDOWN. ⚠ BOUND: two tail mutants in one shard exceed it.
TAIL_RUNS = 2
# The job ci.yml runs the sweep in. Equal to check-plan-code's SWEEP_JOB; `fit` refuses to run if they differ.
SWEEP_JOB = "mutation-sweep"
EVENTS = ("schedule", "other")   # the limit expression has two arms: "schedule" is the nightly's (event `workflow_dispatch`), and every other event
_LIMIT = re.compile(r"    timeout-minutes: &sweep-limit \$\{\{ github\.event_name == 'workflow_dispatch' && ([0-9]{1,4}) "
                    r"\|\| ([0-9]{1,4}) \}\}\s*")
# backlog #1071: the ceiling is written once, in the plan job; check-plan-code's `sweep_ceiling` reads the same line, and a
# self-test case holds the two readers to one answer. The matrix is whatever list that job printed.
_CEILING = re.compile(r"(?m)^ +SHARD_CEILING: ([1-9][0-9]*)[ \t]*$")
# ⟳ backlog #1071 r1 (Codex CX-2): what makes that line N — the plan command takes it, and the job's list is that step's.
PLAN_ARG = ' --plan-shards "$SHARD_CEILING" --plan-out '   # r2 (Codex CX-1): up to the next option, so `"$SHARD_CEILING"0` is not it
PLAN_LIST = "      shards: ${{ steps.plan.outputs.shards }}"
_SHARDS = re.compile(r" +shard: \$\{\{ fromJSON\(needs\.mutation-sweep-plan\.outputs\.shards\) \}\}\s*")
_SEEDS_SET = re.compile(r' +SEEDS="([^"]+)"\s*')
_SEEDS_INIT = re.compile(r' +SEEDS=""\s*')
_SCHEDULE_IF = re.compile(r''' +if \[ "\$EVENT" = "workflow_dispatch" \]; then\s*''')
# ⟳ r1 fold (Codex C1 = Claude F2): every line of the job that names SEEDS or `--seeds` must be one of three known
# ones — the `SEEDS=""` reset, the schedule's `SEEDS="…"`, and the command that passes it on as SEEDS_ARG. Anything
# else (`SEEDS+=`, a second `SEEDS=`, `export SEEDS`, `read SEEDS`, a literal `--seeds`) could change the count CI
# runs without changing the one this reader counts.
_SEEDS_WORD = re.compile(r"(?<![A-Za-z0-9_])SEEDS(?![A-Za-z0-9_])|--seeds\b")
SEEDS_ARG = '${SEEDS:+--seeds "$SEEDS"}'
_SEED_ONE = re.compile(r"[0-9]+|\$\(\([^()]*\)\)")   # one seed: a literal integer, or ONE $(( … )) (no parens inside)
_MATRIX = re.compile(r"( +)matrix:\s*")


def shard_ceiling(ci_text: str) -> "int | None":
    """PURE. The most shards a sweep may start: ci.yml's one `SHARD_CEILING: N` line, None unless it is there once."""
    found = _CEILING.findall(ci_text)
    return int(found[0]) if len(found) == 1 else None


def _job_code(ci_text: str, job: str) -> list:
    """PURE. One job's code lines: those after `  <job>:` up to the next code line indented under four spaces. A blank or
    comment line is no code. `Refused` unless the job is there once."""
    lines = ci_text.lstrip("﻿").replace("\r\n", "\n").split("\n")
    starts = [i for i, ln in enumerate(lines) if ln.rstrip() == f"  {job}:"]
    if len(starts) != 1:
        raise Refused(f"`  {job}:` appears {len(starts)} times in ci.yml, not once")
    end = next((i for i in range(starts[0] + 1, len(lines))
                if lines[i].strip() and not lines[i].lstrip().startswith("#")
                and len(lines[i]) - len(lines[i].lstrip(" ")) < 4), len(lines))
    return [ln for ln in lines[starts[0] + 1:end] if ln.strip() and not ln.lstrip().startswith("#")]


def ci_sweep_shape(ci_text: str) -> dict:
    """PURE. The committed ci.yml -> `{"shards": N, "limit": {event: minutes}, "seeds": {event: count}}`, else
    `Refused`. A NARROW line-pattern reader over the sweep job, as `check-plan-code.sweep_limit_pin` is (the
    architecture review of 2026-11-08 settled that the harness reads no ci.yml at RUN time; this is a static
    check over the committed file). It reads:
      * the job's `timeout-minutes: &sweep-limit ${{ github.event_name == 'workflow_dispatch' && A || B }}`, exactly once
        (that the job holds NO OTHER `timeout-minutes`, in any spelling, is `check-plan-code.sweep_limit_pin`'s rule,
        and `fit` asks it — ⟳ r3 F2: a second reader of that rule here drifted from it on a quoted key);
      * ⟳ backlog #1071: N is the shard CEILING, the plan job's one `SHARD_CEILING: N` line (`shard_ceiling`), and the
        matrix's one `shard:` line reads that job's list. ⟳ r1 (Codex CX-2): that job passes the ceiling to its one
        `--plan-shards` (PLAN_ARG) and its list is the plan step's (PLAN_LIST), else N is not what CI
        starts. A full sweep runs exactly N; a pull request may run fewer, and its plan (`planned_shards`) holds the slowest of those to `SHARD_TARGET_S`, or to its slowest at N;
      * ⟳ r1 fold (Codex C2 = Claude F4): the matrix holds `shard:` and NOTHING ELSE — CI cuts by
        `strategy.job-total`, so an `include:`, an `exclude:` or a second dimension would make the N CI runs differ
        from the list's length. Refused, never adjusted for;
      * the ONE non-empty `SEEDS="…"`, which must sit directly under `if [ "$EVENT" = "workflow_dispatch" ]; then`: its
        comma-separated seeds are the schedule's count; every other event runs one. ⟳ r1 fold (Codex C1 = Claude
        F2): each seed is a literal integer or ONE `$(( … ))` (an arithmetic expansion is one number, whatever it
        holds) — `"$SWEEP_SEEDS"`, `"${{ vars.SEEDS }}"` or `"$(cat f)"` could hold any count, so they are refused.
        And every other line naming SEEDS or `--seeds` is refused, except the `SEEDS=""` reset and ONE command
        passing it on exactly as `${SEEDS:+--seeds "$SEEDS"}` (SEEDS_ARG): an append, a second assignment, an
        `export`/`read`, or a literal `--seeds` would change what CI runs without changing what this reads.
    The job is the lines after `  mutation-sweep:` up to the next code line indented under four spaces; a
    comment is not read. Any other shape is a refusal: the arithmetic below would otherwise rest on a guess.
    ⚠ BOUND: a line-pattern reader, not a shell or YAML evaluator — it cannot see a seed list set OUTSIDE the job
    (a `PYTHONHASHSEED` exported by a composite action, say), only every spelling inside it that names SEEDS.
    ⚠ BOUND (⟳ r3, Phase 6: docs/reviews/coordinator/architecture-review-2026-12-01-754-ci-sweep-shape.md): it
    reads what the COMMITTED TEXT says, in the shapes above. It is for HONEST edits — an append, a refactor, a
    changed number. It is NOT a boundary against an edit written to get past it: shell indirection
    (`printf -v "$var"`, `eval`, `declare`), an env variable rewritten in the step, or a rewritten file between this
    text and the harness's start are not seen, and no reader inside the job could close that."""
    code = _job_code(ci_text, SWEEP_JOB)
    lim = [m for m in map(_LIMIT.fullmatch, code) if m]
    if len(lim) != 1:
        raise Refused(f"the job's time limit is not ONE `timeout-minutes: &sweep-limit ${{{{ github.event_name == "
                      f"'schedule' && A || B }}}}` ({len(lim)} found): a shape this reader does not know")
    sh = [m for m in map(_SHARDS.fullmatch, code) if m]
    if len(sh) != 1:
        raise Refused(f"the job's matrix does not read the plan job's shard list on ONE `shard:` line ({len(sh)} found)")
    n_shards = shard_ceiling(ci_text)
    if n_shards is None:
        raise Refused("ci.yml does not hold exactly one plain `SHARD_CEILING: N` line: N could not be read")
    plan = _job_code(ci_text, f"{SWEEP_JOB}-plan")
    if "\n".join(plan).count("--plan-shards") != 1 or PLAN_ARG not in "\n".join(plan) or PLAN_LIST not in plan:
        raise Refused(f"the plan job does not size its list from SHARD_CEILING (want ONE `{PLAN_ARG.strip()}` and the line "
                      f"`{PLAN_LIST.strip()}`): the ceiling would not be the N that CI runs")
    mx = [(i, m) for i, m in enumerate(map(_MATRIX.fullmatch, code)) if m]
    if len(mx) != 1:
        raise Refused(f"the job has {len(mx)} `matrix:` lines, not one")
    body = list(itertools.takewhile(lambda ln: len(ln) - len(ln.lstrip(" ")) > len(mx[0][1].group(1)),
                                    code[mx[0][0] + 1:]))
    if [ln for ln in body if not _SHARDS.fullmatch(ln)]:
        raise Refused("the job's matrix holds more than `shard:` (an include:, an exclude: or a second "
                      "dimension): CI cuts by strategy.job-total, which would then differ from the list's length")
    seeds = [(i, m) for i, m in enumerate(map(_SEEDS_SET.fullmatch, code)) if m]
    if len(seeds) != 1 or seeds[0][0] == 0 or not _SCHEDULE_IF.fullmatch(code[seeds[0][0] - 1]):
        raise Refused(f"the job has {len(seeds)} non-empty SEEDS=\"…\" lines; want ONE, directly under "
                      f"`if [ \"$EVENT\" = \"workflow_dispatch\" ]; then`")
    elems = re.split(r",(?![^(]*\)\))", seeds[0][1].group(1))   # a comma inside $(( … )) separates no seeds
    bad = [e for e in elems if not _SEED_ONE.fullmatch(e)]
    if bad:
        raise Refused(f"the schedule's seed {bad[0]!r} is neither a literal integer nor one $(( … )): the number of "
                      f"seeds CI runs could not be read")
    inits = [i for i, ln in enumerate(code) if _SEEDS_INIT.fullmatch(ln)]
    if len(inits) != 1 or inits[0] > seeds[0][0]:
        raise Refused(f"the job has {len(inits)} `SEEDS=\"\"` resets; want ONE, before the schedule's SEEDS line")
    args = [i for i, ln in enumerate(code) if ln.count(SEEDS_ARG) == 1]
    if len(args) != 1 or args[0] < seeds[0][0]:
        raise Refused(f"{len(args)} lines pass the seeds on as `{SEEDS_ARG}`; want ONE, after the schedule's SEEDS line")
    other = [ln.strip() for i, ln in enumerate(code)
             if _SEEDS_WORD.search(ln.replace(SEEDS_ARG, "") if i == args[0] else ln)
             and i not in (seeds[0][0], inits[0])]
    if other:
        raise Refused(f"the job names SEEDS or --seeds outside the three lines this reader knows: {other[0][:80]!r}")
    n_seeds = len(elems)
    return {"shards": n_shards, "limit": {"schedule": int(lim[0].group(1)), "other": int(lim[0].group(2))},
            "seeds": {"schedule": n_seeds, "other": 1}}


def need_s(worst_s: float, seeds: int, ceiling_s: float) -> float:
    """PURE. The seconds a shard whose priced work is `worst_s` may take: SETUP_S + seeds x (worst_s x SLOWDOWN +
    TAIL_RUNS x ceiling_s) — the runner's slowdown on the mean, plus one tail mutant per seed (TAIL_RUNS)."""
    return SETUP_S + seeds * (worst_s * SLOWDOWN + TAIL_RUNS * ceiling_s)


def fits(worst_s: float, seeds: int, limit_min: int, headroom: int, ceiling_s: float) -> "tuple[bool, float, int]":
    """PURE. `(fits, need_s, budget_s)`: THE inequality — `need_s(...) <= limit_min x 60 - headroom` (the budget is
    the harness's own, `check-plan-code.ci_deadline`: the job's limit less SWEEP_HEADROOM). ⛔ ONE COPY, called by
    `fit_verdicts` over what ci.yml SAYS. (⟳ r3, Phase 6: the runtime caller r2 added is deleted — at run time
    `ci_deadline`'s budget stop holds the clock and owns an overrun.)"""
    budget = limit_min * 60 - headroom
    need = need_s(worst_s, seeds, ceiling_s)
    return need <= budget, need, budget


def fit_verdicts(worst_s: float, shape: dict, headroom: int, ceiling_s: float) -> list:
    """PURE. `[(event, fits, line)]`: per event, does `need_s` fit within the budget `limit x 60 - headroom` (the
    harness's own: `check-plan-code.ci_deadline`, SWEEP_HEADROOM)? `ceiling_s` is check-plan-code's
    SUITE_TIMEOUT_CEILING. The inequality is `fits`'s."""
    out = []
    for e in EVENTS:
        limit, seeds = shape["limit"][e], shape["seeds"][e]
        ok, need, budget = fits(worst_s, seeds, limit, headroom, ceiling_s)
        out.append((e, ok, f"{'FITS' if ok else 'DOES NOT FIT'} — {e}: {SETUP_S} s setup + {seeds} seed(s) x "
                           f"({worst_s:.0f} s worst shard x {SLOWDOWN} slowdown + {TAIL_RUNS} x {ceiling_s:.0f} s "
                           f"tail) = {need:.0f} s against a {budget} s budget ({limit} min less {headroom} s "
                           f"headroom), {100 * (budget - need) / budget:.0f}% to spare"))
    return out


def min_shards(cpc, muts: list, costs: dict, cap_s: float, start: int) -> "int | None":
    """PURE (over `cpc`'s partition). The smallest N >= `start` whose worst shard estimate is at most `cap_s`
    seconds, or None when no N can (one item already costs more). The cut is `cpc.sweep_partition`'s own."""
    worst = lambda n: max(cpc.shard_estimate(p, costs) for p in cpc.sweep_partition(muts, n, costs)) / 1000
    if worst(len(muts)) > cap_s:
        return None
    return next(n for n in range(max(1, start), len(muts) + 1) if worst(n) <= cap_s)


def fit(root: pathlib.Path) -> int:
    """IO. `--fit`: does the committed cut fit the committed budget, with SLOWDOWN stated? 0 fits, 1 does not
    (each event's line, and the smallest N or limit that would fit), 2 CANNOT RUN — no ci.yml, a shape
    `ci_sweep_shape` does not know, manifests that do not load, or a table the sweep would not cut by.
    ⚠ BOUND: it prices the WHOLE manifest — the pool of the nightly and of a batch branch. A pull request runs
    at most N shards, sized by `check-plan-code.planned_shards`: its slowest shard is predicted within
    `SHARD_TARGET_S`, or within that selection's own slowest at N. `--fit` does not price it.
    ⟳ r3 F2: the job's ONE `timeout-minutes`, in any spelling (a quoted key included), is
    `check-plan-code.sweep_limit_pin`'s rule; `fit` asks it and refuses (rc 2) on its first problem, so the rule
    has one reader. A check-plan-code without it is CANNOT RUN too.
    ⚠ BOUND (⟳ r3, Phase 6 — docs/reviews/coordinator/architecture-review-2026-12-01-754-ci-sweep-shape.md): `--fit`
    asserts ONLY what the committed text says, in the shapes `ci_sweep_shape` and `sweep_limit_pin` recognise:
    one limit line and its two arms, the ceiling and the matrix that reads the plan, the schedule's seeds on the three known lines, and
    per event SETUP_S (a FIXED 60 s margin, not a measured setup) + seeds x (worst shard x SLOWDOWN + TAIL_RUNS x
    the ceiling) <= limit x 60 - SWEEP_HEADROOM. It is for HONEST edits — growth, a re-price, a changed number. It
    is NOT a boundary against an edit written to get past it: shell indirection (`printf -v "$var" 0,1,2`), an env
    variable rewritten in the step (`SWEEP_TIMEOUT_MINUTES` included), or a rewritten file are not seen, and it
    does not see whether the step that calls it exists. It also does not price a pull request's own selection, a
    second tail mutant in one shard, a setup slower than 60 s, or a round-robin shard. What ends an overrun in
    every one of those cases is `check-plan-code.ci_deadline`'s budget stop, at run time, from the clock — which
    trusts the step's environment as well."""
    try:
        text = (root / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        cpc = _load_cpc(root)
    except (OSError, UnicodeDecodeError) as exc:
        print(f"CANNOT RUN — treat this as NOT RUN: {exc}", file=sys.stderr)
        return 2
    try:
        if cpc.SWEEP_JOB != SWEEP_JOB:
            raise Refused(f"check-plan-code's SWEEP_JOB is {cpc.SWEEP_JOB!r}, this reader's {SWEEP_JOB!r}")
        shape = ci_sweep_shape(text)
        pin = getattr(cpc, "sweep_limit_pin", None)
        pinned = pin(text) if callable(pin) else ["check-plan-code has no sweep_limit_pin to ask"]
        if pinned:
            raise Refused(f"the sweep job breaks its budget contract (check-plan-code.sweep_limit_pin): {pinned[0]}")
        muts, problems = cpc.load_manifests(root)
        if problems:
            raise Refused(f"the manifests do not load: {problems[:2]}")
        costs, why = cpc.sweep_costs_for(root, muts, shape["shards"])
        # backlog #795: `(costs, why)` is a table UNDER THE COVERAGE FLOOR — the run still cuts by it, but too much of
        # its estimate is the defaults' guess for `--fit` to price. Refused either way, never a fit over a guess.
        if costs is None or why:
            raise Refused(f"the sweep would not cut by the cost table, or not by its prices alone ({why})")
        ceiling = getattr(cpc, "SUITE_TIMEOUT_CEILING", None)
        if not isinstance(ceiling, (int, float)) or isinstance(ceiling, bool) or ceiling <= 0:
            raise Refused(f"check-plan-code's SUITE_TIMEOUT_CEILING is {ceiling!r}, not a positive number of "
                          f"seconds: the per-mutant tail could not be priced")
    except Refused as exc:
        print(f"CANNOT RUN — treat this as NOT RUN: {exc}", file=sys.stderr)
        return 2
    n = shape["shards"]
    est = [cpc.shard_estimate(p, costs) / 1000 for p in cpc.sweep_partition(muts, n, costs)]
    worst = max(est)
    print(f"{len(muts)} mutations in {n} shards: worst shard {worst:.0f} s, best {min(est):.0f} s, priced by "
          f"{costs['sources'][0]}")
    rc = 0
    for e, ok, line in fit_verdicts(worst, shape, cpc.SWEEP_HEADROOM, ceiling):
        print(line)
        if not ok:
            rc = 1
            budget = shape["limit"][e] * 60 - cpc.SWEEP_HEADROOM
            seeds = shape["seeds"][e]
            cap = ((budget - SETUP_S) / seeds - TAIL_RUNS * ceiling) / SLOWDOWN
            need_n = min_shards(cpc, muts, costs, cap, n) if cap > 0 else None
            need_min = math.ceil((need_s(worst, seeds, ceiling) + cpc.SWEEP_HEADROOM) / 60)
            print(f"  to fit {e}: {need_n or 'no number of'} shard(s) at {shape['limit'][e]} min, or "
                  f"{need_min} min at {n} shards (`timeout-minutes: &sweep-limit` in .github/workflows/ci.yml)")
    return rc


# ── self-test ────────────────────────────────────────────────────────────────────────────────────
FIXTURE = HERE / "fixtures" / "sweep-costs" / "shard-excerpt.log"


def _self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: every `--self-test` runs isolated (backlog #382)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    passed = failed = 0

    def case(name, got, want):
        nonlocal passed, failed
        if got == want:
            passed += 1
        else:
            failed += 1
            print(f"  [FAIL] {name}: got {got!r} want {want!r}")

    def refusal(fn, *a):
        try:
            fn(*a)
        except Refused as exc:
            return str(exc)
        except Exception as exc:   # a crash is a FAIL line naming the case, never a traceback
            return f"RAISED {exc!r}"
        return None

    # A REAL log excerpt (scripts/fixtures/sweep-costs/shard-excerpt.log — its header says what was trimmed):
    # shard 5 of 38 of run 43662666915 at 033fe20c, two targets, five mutations, timestamps verbatim.
    text = FIXTURE.read_text(encoding="utf-8")
    # ⚠ The two calls every later case reads are GUARDED: a raise there must print a `[FAIL] <case>` line
    # (the mutation harness attributes a kill by it), never a traceback, and the rest are skipped.
    try:
        p, why = parse_log(text), None
    except Exception as exc:
        p, why = None, f"RAISED {exc!r}"
    case("the real excerpt parses: shard 5 of 38 (SHARD_INDEX 4 is 0-based), 9 progress lines, an OK verdict",
         why or (p["index"], p["total"], len(p["prog"]), p["verdict"][:4]), (5, 38, 9, "OK —"))
    if p is None:
        print(f"{passed}/{passed + failed} passed (the rest skipped: the fixture did not parse)")
        return 1
    case("...with the runner's 7-digit fractional seconds kept (control 1 -> control 2 is 9.887793 s)",
         round(p["prog"][1][0] - p["prog"][0][0], 6), 9.887793)
    case("...and the env block's EVENT read (push: one hash seed)", p.get("event"), "push")
    cpc = _load_cpc(HERE.parent)
    render = cpc.progress_line
    A, B = "scripts/ask_answerer.py", "scripts/backfill-work-lines.py"
    mine = [{"file": A, "name": "a claim counts as a run, so a question refused by the cap spends the cap"},
            {"file": A, "name": "a run that reported no usage counts as zero tokens"},
            {"file": B, "name": "the banner need not name the cleared plan"},
            {"file": B, "name": "a clean heredoc on stdin is still opaque"},
            {"file": B, "name": "--backup copies nothing"}]

    def attr(parsed, held):
        return attribute(parsed, held, render)
    try:
        rows, why = attr(p, mine), None
    except Exception as exc:
        rows, why = [], f"RAISED {exc!r}"
    case("⭐ every line is attributed to its target and kind; cost = gap to the next line (the last: to the verdict)",
         why or [(k, t[8:13], round(c, 3)) for k, t, c in rows],
         [("control", "ask_a", 9.888), ("control", "backf", 283.114),
          ("mutation", "ask_a", 9.353), ("mutation", "ask_a", 9.352), ("mutation", "backf", 0.64),
          ("mutation", "backf", 0.6), ("mutation", "backf", 832.999),
          ("recontrol", "ask_a", 9.37), ("recontrol", "backf", 279.123)])
    # Each REFUSAL, by its sentence — a log attributed to the wrong shard must never be averaged in.
    case("⛔ a wrong NAME at a mutation line is refused",
         "is not mutation line" in (refusal(attr, p, [dict(mine[0], name="a claim counts as a RUN")]
                                            + mine[1:]) or ""), True)

    def _relabel(j, body):   # the parsed log with progress line j's text replaced, its time kept
        return dict(p, prog=p["prog"][:j] + [(p["prog"][j][0], body)] + p["prog"][j + 1:])
    # r1 (Codex 2, Claude M4): a label was matched as a PREFIX, so its first character, an empty label or a
    # bare `…` matched any name at that position. The line must be EXACTLY what `progress_line` writes.
    case("⛔ r1: a mutation label that is only a PREFIX of its name (first character, empty, a bare `…`) is refused",
         {k: "is not mutation line" in (refusal(attr, _relabel(2, b), mine) or "")
          for k, b in {"first char": "[1/5] a", "empty": "[1/5] ", "ellipsis": "[1/5] …"}.items()},
         {"first char": True, "empty": True, "ellipsis": True})
    _long = "x" * 120
    case("...and a LONG name is matched cut exactly the way progress_line cuts it — that cut, and only that",
         (refusal(attr, _relabel(2, render(1, 5, _long)), [dict(mine[0], name=_long)] + mine[1:]),
          "is not mutation line" in (refusal(attr, _relabel(2, render(1, 5, _long)[:-2] + "…"),
                                             [dict(mine[0], name=_long)] + mine[1:]) or "")),
         (None, True))
    # check-fixture-variation: `attribute` had ONE call site (the `attr` helper above), so its three parameters
    # read as constants. Called here with another log, another shard and another RENDER: the cut is the
    # render's, never attribute's own — an UNCUT line matches under a render that does not cut, and is refused
    # under progress_line (the control).
    _raw = lambda d, t, n: f"[{d}/{t}] {n}"   # noqa: E731
    _held = [dict(mine[0], name=_long)] + mine[1:]
    try:
        _un = len(attribute(_relabel(2, _raw(1, 5, _long)), _held, _raw))
    except Exception as exc:
        _un = f"RAISED {exc!r}"
    case("⭐ a line is matched by the RENDER attribute is given: an uncut 120-character line matches under an "
         "uncut render (all 9 rows), and is refused under progress_line",
         (_un, "is not mutation line" in (refusal(attr, _relabel(2, _raw(1, 5, _long)), _held) or "")), (9, True))
    case("⛔ a wrong COUNT (the shard held one more mutation than the log ran) is refused",
         "expected 10" in (refusal(attr, p, mine + [dict(mine[4], name="x")]) or ""), True)
    case("⛔ a wrong TARGET order (the shard's targets are not the controls the log ran) is refused",
         "is not control line '[1/2] control scripts/aa.py'" in (
             refusal(attr, p, [dict(m, file="scripts/aa.py") if m["file"] == B else m for m in mine]) or ""),
         True)
    case("⛔ ...and a re-control naming another target is refused",
         "is not recontrol line" in (refusal(attr, _relabel(7, "[1/2] re-control scripts/zz.py"), mine) or ""),
         True)
    # r1 (Codex 3): a timestamp earlier than the line before it made a NEGATIVE cost, accepted here and only
    # rejected later by check-plan-code's parser — after the table was written.
    case("⛔ r1: a log whose clock runs BACKWARDS (a negative cost) is refused",
         "BACKWARDS" in (refusal(attr, dict(p, prog=[p["prog"][0], (p["prog"][0][0] - 1, p["prog"][1][1])]
                                             + p["prog"][2:]), mine) or ""), True)
    sel = text.replace("measured over shard 5 of 38", "measured over shard 5 of 38 of the DIFF-SCOPED selection")
    case("⛔ a DIFF-SCOPED (PR) run is refused: its shards are not the full partition",
         "SELECTED run" in (refusal(parse_log, sel) or ""), True)
    case("⛔ an unfinished shard (NOT MEASURED) is refused",
         "did not finish" in (refusal(parse_log, re.sub(r"Z OK — ", "Z NOT MEASURED — ", text)) or ""), True)
    case("⛔ a log with no env block is refused",
         "SHARD_INDEX" in (refusal(parse_log, re.sub(r"SHARD_INDEX: 4", "X: 4", text)) or ""), True)
    case("⛔ a verdict naming another shard than the env block is refused",
         "the env 5 of 38" in (refusal(parse_log, text.replace("shard 5 of 38", "shard 6 of 38")) or ""), True)
    # r1 (Codex 4, Claude M3): malformed values the line regexes accept crashed with a ValueError, not a reason.
    # (Codex 1): `SHARD_INDEX: -1` became shard 0, which Python's negative indexing read as the LAST shard.
    _bad_env = {"not a number": text.replace("SHARD_INDEX: 4", "SHARD_INDEX: nope"),
                # the verdict re-labelled to agree, as a log of that shard would be (Codex 1's input)
                "negative": text.replace("SHARD_INDEX: 4", "SHARD_INDEX: -1").replace(
                    "shard 5 of 38", "shard 0 of 38"),
                "past the total": text.replace("SHARD_INDEX: 4", "SHARD_INDEX: 38").replace(
                    "shard 5 of 38", "shard 39 of 38"),
                "zero shards": text.replace("SHARD_TOTAL: 38", "SHARD_TOTAL: 0"),
                "month 13": text.replace("2026-11-15T01:21:33", "2026-13-15T01:21:33")}
    case("⛔ r1: a malformed SHARD_INDEX / SHARD_TOTAL or timestamp is a REFUSAL with a reason, never a crash",
         {k: (lambda r: bool(r) and not r.startswith("RAISED"))(refusal(parse_log, v)) for k, v in _bad_env.items()},
         {k: True for k in _bad_env})
    # r2 (Codex 3): `\d+` admits any LENGTH, and past 4,300 digits `int()` raises Python's digit-limit ValueError —
    # a crash where a reason was owed. Codex's input (4,301 digits in SHARD_INDEX), and the same class in the
    # VERDICT line's own two counts, which the env block's bound does not reach.
    _long = {"SHARD_INDEX": text.replace("SHARD_INDEX: 4", "SHARD_INDEX: " + "1" * 4301),
             "SHARD_TOTAL": text.replace("SHARD_TOTAL: 38", "SHARD_TOTAL: " + "1" * 4301),
             "the verdict's shard": text.replace("shard 5 of 38", "shard " + "5" * 4301 + " of 38"),
             "the verdict's total": text.replace("shard 5 of 38", "shard 5 of " + "3" * 4301)}
    case("⛔ r2: a 4,301-digit count — env block or verdict line — is a REFUSAL naming the count, never a crash",
         {k: (lambda r: "RAISED" if (r or "").startswith("RAISED") else f"{k} is" in (r or "") and "digits" in r)(
             refusal(parse_log, v)) for k, v in _long.items()}, {k: True for k in _long})
    case("...and the longest count allowed, 9 digits, is READ as a number — refused only for disagreeing with the "
         "verdict, which names it",
         refusal(parse_log, text.replace("SHARD_TOTAL: 38", "SHARD_TOTAL: 123456789")),
         "the verdict names shard 5 of 38, the env 5 of 123456789")
    case("...and an index outside 1..total says so", "outside 0.." in (refusal(parse_log, _bad_env["past the total"]) or ""),
         True)
    # r1 (Claude M4): a SCHEDULE run sweeps every suite under several hash seeds, so its shard does that many
    # times a push's work. ⟳ backlog #651 r1: it is READ now (below), unless its verdict does not list them.
    case("⛔ r1: a SCHEDULE run whose verdict does NOT list its seeds is refused, and so is a log that does not "
         "say its event",
         ("does not list them" in (refusal(parse_log, text.replace("EVENT: push", "EVENT: schedule")) or ""),
          "no EVENT" in (refusal(parse_log, text.replace("EVENT: push", "X: push")) or "")), (True, True))
    # backlog #651 r1 (Claude M2): the nightly run is the only regular full sweep left, so it must be readable —
    # at ONE seed's cost. The divisor is the run's own: the seeds its verdict lists. TWO DISTINCT COUNTS IN ONE
    # CASE, so a divisor written as a constant (2, the count today) is red on the other. Row 0 is the fixture's
    # 9.887793 s control gap; the last row's gap runs to the VERDICT (279.1234887 s), the other path to a cost.
    _sched = text.replace("EVENT: push", "EVENT: schedule")

    def _seeded(tail, src=None):
        try:
            _p = parse_log((src or _sched).replace("(round-robin)", "(round-robin)" + tail))
            _r = attr(_p, mine)
            return (_p["seeds"], round(_r[0][2], 4), round(_r[-1][2], 4))
        except Exception as exc:
            return f"RAISED {exc!r}"
    _nightly = text.replace("EVENT: push", "EVENT: workflow_dispatch")
    case("⛔ backlog #1070: so is a DISPATCHED run, the nightly's event now: without its seeds it is refused, and with "
         "them it is read at one seed's cost",
         ("does not list them" in (refusal(parse_log, _nightly) or ""),
          _seeded(" under PYTHONHASHSEED 0, 7, 11", _nightly)[:1]), (True, (3,)))
    case("⭐ #651 r1: a SCHEDULE run is read at ONE seed's cost — every gap divided by the number of seeds its own "
         "verdict lists: by 2 under two seeds, by 3 under three, by 1 on a push that lists none",
         (_seeded(" under PYTHONHASHSEED 0, 654415945"), _seeded(" under PYTHONHASHSEED 0, 7, 11"),
          _seeded("", text)),
         ((2, 4.9439, 139.5617), (3, 3.2959, 93.0412), (1, 9.8878, 279.1235)))
    case("...and the seeds are read from ANY event's verdict (a seeded push divides too)",
         _seeded(" under PYTHONHASHSEED 3, 5", text)[:1], (2,))
    # backlog #651 r2 (Codex M2): r1's case here ACCEPTED a declaration mid-line as "no seeds", divisor 1. A
    # DECLARED but malformed list is refused on BOTH events — a push too, where absence would have read as 1.
    _malformed = {"a damaged list": " under PYTHONHASHSEED 0, bad", "a list mid-line": " under PYTHONHASHSEED 3, 5 (x)",
                  "an empty list": " under PYTHONHASHSEED ",
                  "two declarations": " under PYTHONHASHSEED 1 under PYTHONHASHSEED 2, 3"}
    case("⛔ #651 r2: a seed list that is DECLARED but malformed is REFUSED on a push and on a schedule run alike — "
         "never read as no seeds (divisor 1); the per-mutation `PYTHONHASHSEED=3` form is no declaration",
         ({k: ("RAISED Refused" in str(_seeded(v, text)) and "declares hash seeds" in str(_seeded(v, text)),
               "RAISED Refused" in str(_seeded(v)) and "declares hash seeds" in str(_seeded(v)))
           for k, v in _malformed.items()}, _seeded(" (killed under PYTHONHASHSEED=3)", text)[:1]),
         ({k: (True, True) for k in _malformed}, (1,)))
    # check-fixture-variation: `parse_log` had one direct call (the fixture); every other input reached it
    # through `refusal`, which only shows it refusing. A second log that PARSES, differing in what is read.
    try:
        _disp = parse_log(text.replace("EVENT: push", "EVENT: pull_request").replace(
            "SHARD_INDEX: 4", "SHARD_INDEX: 6").replace("shard 5 of 38", "shard 7 of 38"))
        _disp = (_disp["event"], _disp["index"], _disp["total"], len(_disp["prog"]))
    except Exception as exc:
        _disp = f"RAISED {exc!r}"
    case("...and a pull request's run (one seed) PARSES: its event and its own shard are what is read — "
         "shard 7 of 38 from SHARD_INDEX 6", _disp, ("pull_request", 7, 38, 9))

    # r1 (Codex 1, Claude M4): a run is its shards' IDENTITIES, not their count — every one of 1..total exactly
    # once, one total, one event. Checked before any log's rows are accumulated.
    def _ids(*xs, seeds=(1, 1)):
        return [(f"shard{i}.log", {"index": i, "total": t, "event": e, "seeds": seeds[j % 2]})
                for j, (i, t, e) in enumerate(xs)]
    _runs = {"complete": _ids((1, 2, "push"), (2, 2, "push")),
             "duplicate": _ids((1, 2, "push"), (1, 2, "push")),
             "missing": _ids((2, 2, "push")),
             "two totals": _ids((1, 2, "push"), (2, 3, "push")),
             "two events": _ids((1, 2, "push"), (2, 2, "workflow_dispatch"))}
    case("⭐ r1: a run must hold shards 1..total exactly once — a duplicate, a gap, two totals or two events are refused",
         {k: (lambda r: r if r is None else r.split(":")[0][:9])(refusal(run_identity, v)) for k, v in _runs.items()},
         {"complete": None, "duplicate": "a duplica", "missing": "missing s", "two totals": "two total",
          "two events": "two event"})
    case("⛔ #651 r1: two SEED COUNTS in one run are refused (a shard read without its seeds beside one read with "
         "them); the same count in every shard, 2 and 2, is a run",
         ((refusal(run_identity, _ids((1, 2, "schedule"), (2, 2, "schedule"), seeds=(2, 1))) or "")[:15],
          refusal(run_identity, _ids((1, 2, "schedule"), (2, 2, "schedule"), seeds=(2, 2)))),
         ("two seed counts", None))

    # build_table: medians for the fixed costs, MEAN for the per-mutation cost — values chosen so a
    # median and a mean of each list DIFFER, so swapping them goes red.
    recs = ([("control", "scripts/a.py", c) for c in (1.0, 2.0, 9.0)]
            + [("recontrol", "scripts/a.py", c) for c in (3.0, 4.0, 11.0)]
            + [("mutation", "scripts/a.py", c) for c in (1.0, 1.0, 7.0)]
            + [("control", "scripts/b.py", 5.0), ("recontrol", "scripts/b.py", 6.0),
               ("mutation", "scripts/b.py", 2.0)]
            + [("control", "scripts/c.py", 8.0)])   # c: no mutation seen -> defaults
    tab = build_table(recs, ["run@sha"])
    case("⭐ control and re-control are MEDIANS, per-mutation the MEAN; a partial target is left to the defaults",
         {t: (v["control"], v["recontrol"], v["mutation"]) for t, v in tab["targets"].items()},
         {"scripts/a.py": (2.0, 4.0, 3.0), "scripts/b.py": (5.0, 6.0, 2.0)})
    # r1 (Claude M1): the defaults were MEDIANS — the optimistic guess for exactly the target that matters, a
    # big new or renamed suite. They are now the 90th percentile OVER TARGETS of the per-mutation mean and of
    # control + re-control: a: (3.0, 6.0), b: (2.0, 11.0) -> nearest-rank p90 of two is the larger.
    case("⭐ r1: the defaults are the p90 over targets of the per-mutation mean and of control + re-control",
         tab["defaults"], {"mutation": 3.0, "fixed": 11.0})
    case("...p90 is NEAREST-RANK: over 1..20 it is 18 (the median is 10.5, the max 20)",
         _p90(list(range(20, 0, -1))), 18)
    case("⛔ nothing to tabulate is refused, not written as an empty table",
         "nothing to tabulate" in (refusal(build_table, [("mutation", "scripts/c.py", 1.0)], ["x"]) or ""), True)
    # check-fixture-variation: `build_table` had one direct call. Other rows and other sources: target a alone
    # (its first 9 rows) is the only row AND both defaults, and the sources are carried in the order given.
    try:
        _t2 = build_table(recs[:9], ["second@b", "first@a"])
        _t2 = (sorted(_t2["targets"]), _t2["defaults"], _t2["sources"], tab["sources"])
    except Exception as exc:
        _t2 = f"RAISED {exc!r}"
    case("...and the table is of the rows and sources GIVEN: target a alone is the one row and both defaults "
         "(3.0, 2.0 + 4.0), the sources kept in order",
         _t2, (["scripts/a.py"], {"mutation": 3.0, "fixed": 6.0}, ["second@b", "first@a"], ["run@sha"]))
    # The table this writes is the one check-plan-code reads: round-trip through ITS parser.
    case("⭐ the table it builds is one check-plan-code's parse_sweep_costs ACCEPTS",
         cpc.parse_sweep_costs(json.dumps(tab))[1], None)
    # r1 (Codex 3): the output was written WITHOUT that parse, so an invalid table could replace a usable one.
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        out = pathlib.Path(td) / "t.json"
        out.write_text("OLD", encoding="utf-8")
        _neg = json.loads(json.dumps(tab))
        _neg["targets"]["scripts/a.py"]["control"] = -1.0
        _wr_bad = refusal(write_table, _neg, out, cpc)
        _kept = out.read_text(encoding="utf-8")
        _wr_good = refusal(write_table, tab, out, cpc)
        _good = json.loads(out.read_text(encoding="utf-8")) == tab
    case("⛔ r1: a table check-plan-code would REFUSE is never written — the usable one on disk is kept",
         ("does not parse" in (_wr_bad or ""), _kept, _wr_good, _good), (True, "OLD", None, True))
    with contextlib.redirect_stderr(io.StringIO()) as _err:
        rc = main(["--run", "x", "/nonexistent-tree", "/nonexistent-logs"])
    case("a missing run tree is CANNOT RUN (rc 2), saying so, not a crash",
         (rc, _err.getvalue().startswith("CANNOT RUN")), (2, True))
    # check-fixture-variation: `main` was driven with one argv. With no --run at all it must say what to give.
    with contextlib.redirect_stderr(io.StringIO()) as _err:
        rc = main([])
    case("...and no --run at all is CANNOT RUN (rc 2), naming the argument to give",
         (rc, "give at least one --run LABEL TREE LOGDIR" in _err.getvalue()), (2, True))
    with tempfile.TemporaryDirectory() as td, contextlib.redirect_stderr(io.StringIO()) as _err:
        _d = pathlib.Path(td)
        (_d / "scripts").mkdir()
        (_d / "scripts" / "check-plan-code.py").write_text("", encoding="utf-8")
        rc = main(["--run", "r@x", td, td, "--keep", "scripts/h.py", "--out", str(_d / "absent.json")])
    case("#754 C2: --keep with no table at --out to carry the hand rows from is CANNOT RUN (rc 2), before any run is read",
         (rc, "--keep reads the hand rows" in _err.getvalue()), (2, True))

    # ── backlog #754 C2: a row no run can price (a newer hand price, a target newer than every run) is KEPT ──
    _old = {"schema": 1, "sources": ["9@old", "hand-timed:scripts/h.py@PR #1 (52 s a mutation)", "hand-timed:x"],
            "defaults": {"mutation": 9.0, "fixed": 9.0},
            "targets": {"scripts/h.py": {"control": 50.0, "recontrol": 51.0, "mutation": 52.0, "samples": 1,
                                         "mutations": 3},
                        "scripts/m.py": {"control": 1.0, "recontrol": 1.0, "mutation": 1.0, "samples": 1,
                                         "mutations": 1}}}
    _man = frozenset({"scripts/a.py", "scripts/h.py", "scripts/m.py", "scripts/zz.py"})   # the current manifests' targets
    try:
        _k = keep_rows(json.loads(json.dumps(tab)), _old, ["scripts/h.py"], _man)
        _k = (_k["targets"]["scripts/h.py"], _k["sources"], _k["defaults"], sorted(_k["targets"]))
    except Exception as exc:
        _k = f"RAISED {exc!r}"
    case("⭐ #754 C2: --keep carries a HAND-PRICED row and its own note from the old table; the new runs' sources "
         "stay first, the defaults stay the MEASURED rows' (a kept guess never moves them)",
         _k, (_old["targets"]["scripts/h.py"], ["run@sha", "hand-timed:scripts/h.py@PR #1 (52 s a mutation)"],
              {"mutation": 3.0, "fixed": 11.0}, ["scripts/a.py", "scripts/b.py", "scripts/h.py"]))
    case("...a kept target the old table has no row for is REFUSED",
         "no row" in (refusal(keep_rows, json.loads(json.dumps(tab)), _old, ["scripts/zz.py"], _man) or ""), True)
    case("...and so is one whose row has no `hand-timed:<target>@` note: only a price a human wrote down is kept",
         "hand-timed" in (refusal(keep_rows, json.loads(json.dumps(tab)), _old, ["scripts/m.py"], _man) or ""), True)
    # The case that made --keep: the runs priced explainer-serve.py at 8.4 s, from before its suite grew; the hand
    # row (85 s) is newer. Kept, the HAND price wins, and the defaults still come from the measured rows alone.
    try:
        _k2 = keep_rows(json.loads(json.dumps(tab)),
                        {**_old, "targets": {**_old["targets"], "scripts/a.py": _old["targets"]["scripts/h.py"]},
                         "sources": _old["sources"] + ["hand-timed:scripts/a.py@x"]}, ["scripts/a.py"], _man)
        _k2 = (_k2["targets"]["scripts/a.py"]["mutation"], _k2["defaults"], _k2["sources"][-1])
    except Exception as exc:
        _k2 = f"RAISED {exc!r}"
    case("...and a target the runs DID price takes the hand price (the newer one: --keep is that decision), "
         "its defaults still the measured rows'",
         _k2, (52.0, {"mutation": 3.0, "fixed": 11.0}, "hand-timed:scripts/a.py@x"))
    # A second, different built table: the output is THAT table's rows, sources and defaults plus the kept row —
    # never the first fixture's (the parameter is read, not a constant).
    _tab2 = {"schema": 1, "sources": ["other@sha2"], "defaults": {"mutation": 7.0, "fixed": 4.0},
             "targets": {"scripts/q.py": {"control": 2.0, "recontrol": 2.0, "mutation": 7.0, "samples": 2,
                                          "mutations": 5}}}
    try:
        _k3 = keep_rows(_tab2, _old, ["scripts/h.py"], _man)
        _k3 = (sorted(_k3["targets"]), _k3["sources"], _k3["defaults"])
    except Exception as exc:
        _k3 = f"RAISED {exc!r}"
    case("...over a DIFFERENT built table, the output is that table's rows, sources and defaults plus the kept row",
         _k3, (["scripts/h.py", "scripts/q.py"], ["other@sha2", "hand-timed:scripts/h.py@PR #1 (52 s a mutation)"],
               {"mutation": 7.0, "fixed": 4.0}))

    # ⟳ r1 fold (Claude F5): `keep` is a SET, and a kept target must still be in the manifests.
    _note = "hand-timed:scripts/h.py@PR #1 (52 s a mutation)"
    try:
        _k4 = keep_rows(json.loads(json.dumps(tab)), _old, ["scripts/h.py", "scripts/h.py"], _man)
        # the re-keep's manifests hold ONLY the kept target: nothing else needs to be present
        _k4 = (_k4["sources"].count(_note), keep_rows(json.loads(json.dumps(tab)), _k4, ["scripts/h.py"],
                                                      frozenset({"scripts/h.py"}))["sources"].count(_note))
    except Exception as exc:
        _k4 = f"RAISED {exc!r}"
    case("⭐ #754 r1 F5: a target named twice in --keep is kept ONCE (one note), so the next rebuild can keep it again",
         _k4, (1, 1))
    case("...and a kept target no mutation in the current manifests names is REFUSED, never carried as a stale row",
         "no mutation in the current manifests" in (refusal(keep_rows, json.loads(json.dumps(tab)), _old,
                                                            ["scripts/h.py"], frozenset({"scripts/m.py"})) or ""),
         True)

    # ── backlog #754 C1: the cut's HEADROOM is stated and checked against the committed ci.yml ──
    _CMD = '          python3 scripts/check-plan-code.py --mutate . --event "$EVENT" ${SEEDS:+--seeds "$SEEDS"}'
    def _ci(limit="${{ github.event_name == 'workflow_dispatch' && 100 || 50 }}", ceiling="3",
            matrix="${{ fromJSON(needs.mutation-sweep-plan.outputs.shards) }}",
            seeds='SEEDS="0,$(( 1 + RUN_ID % 4294967295 ))"', matrix_extra="", after_if="", cmd=_CMD,
            plan='--plan-shards "$SHARD_CEILING"', plan_out="${{ steps.plan.outputs.shards }}"):
        return ("jobs:\n  verify:\n    timeout-minutes: 30\n"
                f"  mutation-sweep-plan:\n    outputs:\n      shards: {plan_out}\n"
                f"    steps:\n      - env:\n          # SHARD_CEILING: 9\n          SHARD_CEILING: {ceiling}\n"
                f"        run: |\n          python3 scripts/check-plan-code.py --mutate . {plan} --plan-out o\n"
                f"  mutation-sweep:\n    runs-on: ubuntu-latest\n    # timeout-minutes: &sweep-limit 1 in a comment\n"
                f"    timeout-minutes: &sweep-limit {limit}\n    strategy:\n      fail-fast: false\n      matrix:\n"
                f"        shard: {matrix}\n{matrix_extra}    steps:\n      - run: |\n          SEEDS=\"\"\n"
                f"          if [ \"$EVENT\" = \"workflow_dispatch\" ]; then\n            {seeds}\n          fi\n{after_if}"
                f"{cmd}\n"
                "  after:\n    runs-on: x\n")
    def _val(fn, *a):
        """`fn(*a)`, or the refusal / crash it raised as a string — a case never tracebacks."""
        try:
            return fn(*a)
        except Exception as exc:
            return f"{type(exc).__name__}: {exc}"
    _shape = lambda text: _val(ci_sweep_shape, text)
    case("⭐ #754 C1: the committed shape is read — N shards, each event's limit, the schedule's seed count",
         _shape(_ci()), {"shards": 3, "limit": {"schedule": 100, "other": 50}, "seeds": {"schedule": 2, "other": 1}})
    case("...at a SECOND input: other limits, N and three seeds (a comma inside $(( )) is not a seed)",
         _shape(_ci("${{ github.event_name == 'workflow_dispatch' && 61 || 41 }}", "5",
                    seeds='SEEDS="0,7,$(( 1 + RUN_ID % 9 , 2 ))"')),
         {"shards": 5, "limit": {"schedule": 61, "other": 41}, "seeds": {"schedule": 3, "other": 1}})
    # ⟳ r2 fold: the refusal is read by its OWN words. "limit" alone was also in r2's step-timeout refusal, which
    # then answered for an unknown-shape limit and let a dropped count check survive (mutation sweep, 79/80).
    _lim_line = "    timeout-minutes: &sweep-limit ${{ github.event_name == 'workflow_dispatch' && 100 || 50 }}\n"
    case("...a limit in a shape this reader does not know is REFUSED, never guessed — an unknown shape, a second "
         "limit line of the known shape, and no limit line at all",
         ["a shape this reader does not know" in (refusal(ci_sweep_shape, t) or "")
          for t in (_ci("40"), _ci().replace("    strategy:", _lim_line + "    strategy:"),
                    _ci().replace(_lim_line, ""))],
         [True, True, True])
    _odd = ('"3"', "03", "0", "${{ vars.N }}", "3\n          SHARD_CEILING: 4", "3 # was 4")
    case("⭐ #1071: a shard ceiling that is quoted, zero-padded, zero, an expression, written twice or followed by a comment "
         "is REFUSED, never guessed", ["`SHARD_CEILING: N`" in (refusal(ci_sweep_shape, _ci(ceiling=c)) or "") for c in _odd],
         [True] * len(_odd))
    _ceil = [_ci(ceiling=c) for c in ("3", "120", *_odd)]
    case("⭐ #1071: this reader and check-plan-code's `sweep_ceiling` answer alike on every one of those texts, and on two "
         "plain ones", [_val(shard_ceiling, t) for t in _ceil], [cpc.sweep_ceiling(t) for t in _ceil])
    case("⭐ #1071: a sweep matrix that does not read the plan job's list (a literal list, another job's) is REFUSED: the ceiling "
         "would not bound it", ["does not read the plan" in (refusal(ci_sweep_shape, _ci(matrix=m)) or "")
                               for m in ("[1, 2, 3]", "${{ fromJSON(needs.other.outputs.shards) }}")], [True, True])
    case("⭐ #1071 r1: a plan job that does not hand the ceiling to `--plan-shards`, or prints a list that is not its plan's, "
         "is REFUSED: the count CI starts is then not the N read here",
         ["does not size its list from SHARD_CEILING" in (refusal(ci_sweep_shape, t) or "") for t in
          (_ci(plan="--plan-shards 1"), _ci(plan='--plan-shards 1  # --plan-shards "$SHARD_CEILING"'), _ci(plan=""),
           _ci(plan_out="'[1]'"), _ci(plan='--plan-shards "$SHARD_CEILING"0'))], [True] * 5)
    _real = (HERE.parent / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    case("⭐ #1071 r1: the COMMITTED ci.yml is read, and the same text with `--plan-shards 1` is REFUSED",
         [refusal(ci_sweep_shape, _real), "does not size its list from SHARD_CEILING" in
          (refusal(ci_sweep_shape, _real.replace('--plan-shards "$SHARD_CEILING"', "--plan-shards 1")) or "")], [None, True])
    case("...and a schedule with no SEEDS line is REFUSED", "SEEDS" in (refusal(ci_sweep_shape, _ci(seeds="X=1")) or ""),
         True)
    case("...and so is a SEEDS line under any branch but the schedule's (its count would be credited to the wrong event)",
         "SEEDS" in (refusal(ci_sweep_shape, _ci().replace('"workflow_dispatch" ]; then', '"push" ]; then')) or ""), True)
    case("...and a file with no sweep job is REFUSED", "mutation-sweep" in (refusal(ci_sweep_shape, "jobs:\n  x:\n") or ""),
         True)
    # ⟳ r1 fold (Codex C1 = Claude F2): the count CI runs must be the count read. Each variant below makes CI run a
    # different number of seeds than the `SEEDS="…"` line spells (or could), and each was rc 0 before the fold.
    _rf = lambda text, word: word in (refusal(ci_sweep_shape, text) or "")
    case("⭐ #754 r1 F2: a seed that is neither a literal integer nor ONE $(( … )) is REFUSED — a variable, a "
         "workflow expression, a command substitution, two expansions run together",
         [_rf(_ci(seeds=v), "neither a literal") for v in ('SEEDS="$SWEEP_SEEDS"', 'SEEDS="0,${{ vars.SEEDS }}"',
                                                           'SEEDS="$(cat seeds)"', 'SEEDS="0,$((1))$((2))"')],
         [True, True, True, True])
    case("⭐ #754 r1 C1: any OTHER line that writes SEEDS or passes --seeds is REFUSED — an append, an export, a read, "
         "a literal --seeds on the command",
         [_rf(_ci(after_if=v), "outside the three lines") for v in ('          SEEDS+=",42"\n',
                                                                    '          export SEEDS="0,1,2"\n',
                                                                    '          read -r SEEDS < seeds.txt\n')]
         + [_rf(_ci(cmd=_CMD + " --seeds 0,1,2"), "outside the three lines")],
         [True, True, True, True])
    case("...and so is a second SEEDS=\"\" reset (it would clear the schedule's list)",
         _rf(_ci(after_if='          SEEDS=""\n'), "resets"), True)
    case("...and a job whose command does not pass SEEDS on as ${SEEDS:+--seeds \"$SEEDS\"}, exactly once",
         [_rf(_ci(cmd='          python3 scripts/check-plan-code.py --mutate .'), "pass the seeds on"),
          _rf(_ci(cmd=_CMD + ' ${SEEDS:+--seeds "$SEEDS"}'), "pass the seeds on")], [True, True])
    # ⟳ r1 fold (Codex C2 = Claude F4): CI cuts by strategy.job-total, so the matrix must be the shard list alone.
    case("⭐ #754 r1 F4: a matrix with an exclude:, an include: or a second dimension is REFUSED (job-total would "
         "differ from the list's length)",
         [_rf(_ci(matrix_extra=v), "more than `shard:") for v in ("        exclude:\n          - shard: 3\n",
                                                                  "        include:\n          - shard: 4\n",
                                                                  "        os: [a, b]\n")],
         [True, True, True])
    # The bound: SETUP_S + seeds x (worst x SLOWDOWN + TAIL_RUNS x ceiling) <= limit x 60 - headroom. At limits
    # 100/50, headroom 120, a 100 s ceiling (tail 2 x 100 = 200 s per seed): every other event fits up to
    # (2880 - 60 - 200) / 1.44 = 1819.4 s; the schedule up to ((5880 - 60) / 2 - 200) / 1.44 = 1881.9 s.
    # ⟳ r1 fold (Claude F1): the tail term is per SEED — a tail added once would let the schedule fit to 1951 s.
    _sh = {"shards": 3, "limit": {"schedule": 100, "other": 50}, "seeds": {"schedule": 2, "other": 1}}
    _fits = lambda w: (lambda r: r if isinstance(r, str) else {e: ok for e, ok, _ in r})(
        _val(fit_verdicts, w, _sh, 120, 100))
    case("⭐ #754 r1 F1: with one slow mutant's tail per seed, a worst shard of 1819 s fits both events; 1820 s fails "
         "the 50-minute one alone; 1882 s fails both",
         (_fits(1819), _fits(1820), _fits(1882)),
         ({"schedule": True, "other": True}, {"schedule": True, "other": False}, {"schedule": False, "other": False}))
    case("...the constants it states are the ones measured (1.44 slowdown, 60 s setup) and the tail is the first run "
         "plus the survivor's ONE re-run (2)", (SLOWDOWN, SETUP_S, TAIL_RUNS), (1.44, 60, 2))
    # 60 + 1 x (1000 x 1.44 + 2 x 690) = 2880 = 50 x 60 - 120: exactly the budget; half a second more ceiling is 2881.
    case("...and `fits` is the one inequality `--fit` uses: the boundary is <=, at the budget exactly",
         (_val(fits, 1000.0, 1, 50, 120, 690), _val(fits, 1000.0, 1, 50, 120, 690.5)),
         ((True, 2880.0, 2880), (False, 2881.0, 2880)))
    # min_shards: ten targets, one 100 s mutation each, no fixed cost -> the worst shard is 100 x ceil(10 / N).
    _ten = [{"file": f"scripts/t{i}.py", "name": f"m{i}"} for i in range(10)]
    _c10, _ = cpc.parse_sweep_costs(json.dumps({"schema": 1, "sources": ["x"], "defaults": {"mutation": 1, "fixed": 0},
                                                "targets": {f"scripts/t{i}.py": {"control": 0, "recontrol": 0,
                                                                                 "mutation": 100} for i in range(10)}}))
    case("⭐ #754 C1: min_shards is the SMALLEST N whose worst shard fits the cap: 300 s -> 4 (100 x ceil(10/4)); "
         "199 s -> 10; under one item -> None",
         tuple(_val(min_shards, cpc, _ten, _c10, cap, 1) for cap in (300.0, 199.0, 99.0)), (4, 10, None))
    with tempfile.TemporaryDirectory() as td, contextlib.redirect_stderr(io.StringIO()) as _err:
        rc = _val(fit, pathlib.Path(td))
    case("⛔ #754 C1: --fit with no ci.yml to read is CANNOT RUN (rc 2), never a pass",
         (rc, "CANNOT RUN" in _err.getvalue()), (2, True))
    # --fit end to end over a STUB check-plan-code (fit reads only these names): ten 1-item mutations, a
    # round-robin cut, each item `unit` seconds, in 3 shards at limits 100/50, the stub's ceiling 400 s (tail 800 s a
    # seed). unit 100 -> worst 400 s: 60 + 576 + 800 = 1436 and 60 + 2 x 1376 = 2812, fits both. unit 600 -> worst
    # 2400 s: 60 + 3456 + 800 = 4316 > 2880 and 60 + 2 x 4256 = 8572 > 5880, both fail. Caps: other (2820 - 800) /
    # 1.44 = 1403 s, schedule (2910 - 800) / 1.44 = 1465 s, so N=5 (ceil(10/5) x 600 = 1200 s; N=4's 1800 s is over
    # both — without the tail it would fit, ⟳ r1 F1), or ceil((4316 + 120) / 60) = 74 and ceil((8572 + 120) / 60) =
    # 145 minutes. The stub's ceiling is NOT check-plan-code's 600: read from it, a copied 600 would print 81 and 185.
    def _fit_at(unit, ceiling="SUITE_TIMEOUT_CEILING = 400\n", ci_text=None,
                pin="def sweep_limit_pin(text): return []\n", real_pin=False, plan='{"sources": ["s@x"]}, None'):
        """`(rc, output)` of `fit` over a stub tree. `ci_text` replaces the fixture ci.yml; `pin` is the stub's
        `sweep_limit_pin` ("" = none); `real_pin` swaps in THE real check-plan-code's `sweep_limit_pin`; `plan` is
        what the stub's `sweep_costs_for` returns."""
        _real_load = globals()["_load_cpc"]
        def _with_real_pin(tree):
            mod = _real_load(tree)
            mod.sweep_limit_pin = cpc.sweep_limit_pin
            return mod
        with tempfile.TemporaryDirectory() as td, contextlib.redirect_stdout(io.StringIO()) as _o, \
                contextlib.redirect_stderr(io.StringIO()) as _e:
            _r = pathlib.Path(td)
            (_r / ".github" / "workflows").mkdir(parents=True)
            (_r / ".github" / "workflows" / "ci.yml").write_text(_ci() if ci_text is None else ci_text,
                                                                 encoding="utf-8")
            (_r / "scripts").mkdir()
            (_r / "scripts" / "check-plan-code.py").write_text(
                'SWEEP_JOB = "mutation-sweep"\nSWEEP_HEADROOM = 120\n' + ceiling +
                'def load_manifests(root): return [{"file": "t", "name": str(i)} for i in range(10)], []\n'
                f'def sweep_costs_for(root, m, n): return {plan}\n'
                'def sweep_partition(m, n, c): return [m[i::n] for i in range(n)]\n'
                f'def shard_estimate(p, c): return len(p) * {unit} * 1000\n' + pin, encoding="utf-8")
            if real_pin:
                globals()["_load_cpc"] = _with_real_pin
            try:
                _rc = _val(fit, _r)
            finally:
                globals()["_load_cpc"] = _real_load
        return _rc, _o.getvalue() + _e.getvalue()
    _f_ok, _f_bad = _fit_at(100), _fit_at(600)
    case("⭐ #754 C1: --fit exits 0 when every event fits and 1 when one does not, naming the N and the minutes that "
         "would fit",
         (_f_ok[0], _f_bad[0], _f_bad[1].count("DOES NOT FIT"), "to fit other: 5 shard(s) at 50 min, or 74 min at 3" in _f_bad[1],
          "to fit schedule: 5 shard(s) at 100 min, or 145 min at 3" in _f_bad[1],
          # the verdicts' own seconds, priced at the stub's 400 s ceiling (a copied 600 gives 3612 / 1836 s)
          "x 400 s tail) = 2812 s" in _f_ok[1], "x 400 s tail) = 1436 s" in _f_ok[1]), (0, 1, 2, True, True, True, True))
    _f_noc = [_fit_at(100, c) for c in ("", "SUITE_TIMEOUT_CEILING = 0\n", "SUITE_TIMEOUT_CEILING = '600'\n")]
    case("⛔ #754 r1 F1: --fit whose check-plan-code has no positive SUITE_TIMEOUT_CEILING (absent, 0, a string) is "
         "CANNOT RUN (rc 2): the tail is never priced at a guess",
         [(r, "SUITE_TIMEOUT_CEILING" in o) for r, o in _f_noc], [(2, True)] * 3)
    # ⟳ r3 F2 (fold of r2 Codex Medium): a STEP-level timeout-minutes stops the sweep step before the job's limit.
    # ONE reader owns "one timeout-minutes in the sweep job": `--fit` asks check-plan-code's REAL `sweep_limit_pin`,
    # here over the COMMITTED ci.yml with one key added under the step that runs `--mutate`, in the three spellings
    # GitHub's YAML accepts. The r2 reader of its own passed both quoted keys (r3 F2). The unedited file is the
    # control: the pin passes it, and the stub's 100 s worst shard fits, rc 0.
    _real_ci = (HERE.parent / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    def _step_key(key):
        ls = _real_ci.split("\n")
        job = ls.index(f"  {SWEEP_JOB}:")
        run = next(i for i in range(job, len(ls)) if "check-plan-code.py --mutate" in ls[i])
        step = next(i for i in range(run, job, -1) if ls[i].startswith("      - name: "))
        return "\n".join(ls[:step + 1] + [f"        {key}: 1"] + ls[step + 1:])
    _f_step = [_fit_at(100, ci_text=_step_key(k), real_pin=True)
               for k in ("timeout-minutes", '"timeout-minutes"', "'timeout-minutes'")]
    _f_ctl = _fit_at(100, ci_text=_real_ci, real_pin=True)
    case("⭐ #754 r3 F2: --fit REFUSES (rc 2) a `timeout-minutes` on the sweep STEP, by check-plan-code's "
         "sweep_limit_pin — a bare key, a double-quoted key and a single-quoted key; the unedited ci.yml fits, rc 0",
         ([(r, "sweep_limit_pin): the job has 2 timeout-minutes" in o) for r, o in _f_step], _f_ctl[0]),
         ([(2, True)] * 3, 0))
    # backlog #795: check-plan-code's `sweep_costs_for` answers `(costs, why)` for a table UNDER THE FLOOR (the run
    # still cuts by it) and `(None, why)` for one that does not load. --fit prices neither: rc 2, the reason named.
    _f_floor = [_fit_at(100, plan=q) for q in ('{"sources": ["s@x"]}, "under the floor here"',
                                               'None, "under the floor here"')]
    case("⛔ #795: --fit over a table UNDER THE COVERAGE FLOOR (the run still cuts by it) is CANNOT RUN (rc 2), as "
         "over one that does not load — never a fit priced by the defaults' guess",
         [(r, "(under the floor here)" in o) for r, o in _f_floor], [(2, True)] * 2)
    _f_nopin = _fit_at(100, pin="")
    case("⛔ #754 r3: --fit whose check-plan-code has no sweep_limit_pin is CANNOT RUN (rc 2), never a pass",
         (_f_nopin[0], "no sweep_limit_pin" in _f_nopin[1]), (2, True))
    print(f"{passed}/{passed + failed} passed")
    return 1 if failed else 0


def main(argv: "list | None" = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--run", nargs=3, action="append", metavar=("LABEL", "TREE", "LOGDIR"))
    ap.add_argument("--out", default=str(HERE.parent / TABLE))
    ap.add_argument("--predict", type=int, metavar="N")
    ap.add_argument("--keep", action="append", default=[], metavar="TARGET")
    ap.add_argument("--fit", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return _self_test()
    if a.fit:
        return fit(HERE.parent)
    if not a.run:
        print("CANNOT RUN — give at least one --run LABEL TREE LOGDIR", file=sys.stderr)
        return 2
    runs = [(lab, pathlib.Path(t), pathlib.Path(d)) for lab, t, d in a.run]
    for lab, t, d in runs:
        if not (t / "scripts" / "check-plan-code.py").is_file() or not d.is_dir():
            print(f"CANNOT RUN — {lab}: {t} is not a run tree, or {d} is not a log directory", file=sys.stderr)
            return 2
    old = None
    if a.keep:   # backlog #754 C2: the hand rows come from the table being replaced, so it must be readable
        try:
            old = json.loads(pathlib.Path(a.out).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            print(f"CANNOT RUN — --keep reads the hand rows from {a.out}, which is unreadable ({exc})",
                  file=sys.stderr)
            return 2
    try:
        table, notes = tabulate(runs)
        if a.keep:
            muts, problems = _load_cpc(HERE.parent).load_manifests(HERE.parent)
            if problems:
                raise Refused(f"--keep checks each target against the current manifests, which do not load: "
                              f"{problems[:2]}")
            table = keep_rows(table, old, a.keep, frozenset(m["file"] for m in muts))
    except Refused as exc:
        print(f"REFUSED — {exc}", file=sys.stderr)
        return 1
    try:   # r1 (Codex 3): through the reader's own parser, so a bad table never replaces a usable one
        write_table(table, pathlib.Path(a.out), _load_cpc(HERE.parent))
    except Refused as exc:
        print(f"REFUSED — {exc}", file=sys.stderr)
        return 1
    for n in notes:
        print(n)
    print(f"wrote {a.out}: {len(table['targets'])} target(s), defaults {table['defaults']}")
    if a.predict:
        try:
            est = predict(table, a.predict)
        except Refused as exc:
            print(f"REFUSED — {exc}", file=sys.stderr)
            return 1
        print(f"predicted at N={a.predict}: slowest shard {max(est):.0f} s, fastest {min(est):.0f} s, "
              f"mean {statistics.fmean(est):.0f} s (control + mutations + re-control; startup not included)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
