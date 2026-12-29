#!/usr/bin/env python3
"""Ratchet: a branch may not raise the mutation sweep's PREDICTED cost unless it records why (backlog #755).

WHY THIS EXISTS
---------------
The mutation sweep grew from 5 manifests (2026-09-01) to 107 manifests holding 6,851 mutations
(2026-11-28), predicted at 48,683 s of serial work, and every shard time limit was overrun in turn.
Nothing stopped one more manifest: each was individually reasonable. The owner chose a BRAKE (11-28,
option A): growth is allowed, but it is a recorded decision, never a by-product.

WHAT IT MEASURES — GROWTH PER TARGET, PRICED SO A PRICE EDIT CANNOT BUY ALLOWANCE
--------------------------------------------------------------------------------
The BASE is the FORK POINT, `git merge-base HEAD <base-ref>`, never the ref itself: on a branch behind
an advanced master, master's own later growth, retirements and ledger rows are not this branch's
(⟳ r1, Claude m2 / Codex MINOR 1). The base's manifests, cost table and ledger are all read there.

For every target with a manifest on either side, Δn = (branch's mutation count) − (base's), priced
with BOTH tables — the base's `scripts/sweep-costs.json` and the branch's — through check-plan-code's
own `_item_cost` (a target a table does not price is priced at that table's defaults):

    Δn > 0 (added)    Δn × the HIGHER of the two per-mutation prices
    Δn < 0 (removed)  Δn × the LOWEST of the two prices and the two tables' DEFAULT price
    kept              min(nb, nh) × max(0, branch price − base price)   — a price RISE, never a cut
    fixed term        a target that newly appears is charged the HIGHER control + re-control;
                      one that disappears is credited the LOWEST of the two and the two defaults;
                      one on both sides is charged max(0, branch fixed − base fixed)
    growth = the sum over targets.

⟳ r1 (Codex MAJOR 1 / Claude M1): pricing both sides with the branch's table let one PR add mutations
AND cut their price (or hand-price a new target near zero), so most of its growth vanished from the
figure. Now a price cut never lowers what an addition is charged, and a price rise never raises what a
removal is credited. ⟳ r1 (Claude m1): a CREDIT is also capped at the defaults, because the table is
keyed by target path: renaming an expensive suite (55 s a mutation) to an unpriced name credited the
old price and charged the defaults, and the gap covered real growth elsewhere. Capped, a rename nets
to no credit. ⚠ BOUND, stated: pruning a suite dearer than the defaults earns credit only at the
defaults — conservative, never permissive.

⟳ r3 (Claude R3-1, absorbing Codex r2 X5): a target's price is a property of its SUITE, and a branch
edits the suite. PR #651 grew `explainer-serve.py`'s self-test (8.4 → 55 s a mutation) and its 127
KEPT mutations' rise, ~5,918 s, was charged nothing. So the kept mutations' price RISE is growth now,
and a pure price CUT is still never credited. Consequence, intended: a pure re-price is no longer
always 0. A cost-table refresh PR (hand-run `scripts/sweep-costs.py`, e.g. PR #653) that raises rows
records its own ledger row for the drift it discovers. ⚠ BOUND, stated: a branch that slows a suite
WITHOUT re-pricing it is invisible here — its slowdown is charged to the later refresh PR, not to it.

Both revisions are read from the OBJECT STORE (committed blobs), never the working tree, so an
uncommitted edit is not seen — commit, then run.

THE ALLOWANCE — `scripts/sweep-growth.jsonl`, APPEND-ONLY
---------------------------------------------------------
One JSON object per line, one line per approved growth:

    {"date": "YYYY-MM-DD", "subject": "<branch or backlog id>", "seconds": <int>, "reason": "<why>"}

The branch's allowance is the sum of `seconds` over the rows it ADDS (rows at HEAD that are not on
the base, as a multiset, so a merge that reorders lines is not an edit). Rows already on the base
are spent; they allow nothing new. Every row on the base must still be present unchanged. It is a
`records` union file in `scripts/batch-ci.py`, so two growth PRs in one batch both land.

FAILS IF (exit 1)
-----------------
  * growth exceeds the allowance — it prints the growth, the allowance, the top contributing
    targets and the exact row to append;
  * a row the branch adds is malformed: not a JSON object of exactly those four keys, a bad date,
    an empty subject, `seconds` not a positive integer, or an empty / placeholder (`<…`) reason;
  * a row on the base was edited or removed.
Growth <= 0 (retiring cost) always passes.

CANNOT RUN (exit 2 — treat it as NOT RUN, never a pass)
-------------------------------------------------------
  the base does not name a commit, or shares no merge base with HEAD; a revision's tree cannot be
  read (a non-regular file, a blob that is not UTF-8); either side has no usable cost table; a
  manifest at either revision does not load, or holds an entry that is not an object with a string
  `file`; the base's ledger does not parse; and ⟳ r1 (Codex MAJOR 2 / Claude n1) ANY unexpected
  exception during the measurement — never a traceback and exit 1, which reads as a refusal.

CLASSIFICATION (`docs/dev-process.md` guard vocabulary): SHAPE. It judges one tree against one base;
a second branch arriving first changes the base, and the check is simply re-run — nothing reconciles.

Usage:
    python3 scripts/check-sweep-growth.py                     # against the fork point with origin/master
    python3 scripts/check-sweep-growth.py --base <ref>
    python3 scripts/check-sweep-growth.py --self-test
"""
from __future__ import annotations

import argparse
import collections
import contextlib
import datetime
import importlib.util
import io
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COSTS = "scripts/sweep-costs.json"
LEDGER = "scripts/sweep-growth.jsonl"
DEFAULT_BASE = "origin/master"
ROW_KEYS = ("date", "subject", "seconds", "reason")
DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
TOP = 5
PLACEHOLDER_REASON = "<why this growth is worth it>"


def _plan_code():
    """Borrow `load_manifests`, `load_sweep_costs`, `_item_cost` and `shard_estimate` — the sweep's own cost model."""
    spec = importlib.util.spec_from_file_location("_plan_code_sg", ROOT / "scripts" / "check-plan-code.py")
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {ROOT}/scripts/check-plan-code.py")
    mod = importlib.util.module_from_spec(spec)
    # ⚠ REGISTER IT BEFORE EXECUTING: its `@dataclass`es resolve through `sys.modules` (backlog #91).
    sys.modules["_plan_code_sg"] = mod
    spec.loader.exec_module(mod)
    return mod


def _git_in(root: Path):
    def git(*args: str) -> subprocess.CompletedProcess:
        try:
            return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True,
                                  encoding="utf-8", errors="strict")
        except UnicodeDecodeError as exc:   # ⟳ r1 (Codex MAJOR 2): a reason, never a traceback
            return subprocess.CompletedProcess(args, 1, "", f"its output is not UTF-8 ({exc.reason}, byte {exc.start})")
    return git


def snapshot(git, rev: str, snap: Path) -> "tuple[str | None, str | None]":
    """IO. Copy `rev`'s manifests and cost table BLOBS into `snap`, with an empty stub for every
    `scripts/*.py` (the loader checks a manifest's target exists). Returns `(ledger text, None)` —
    "" when `rev` has no ledger — or `(None, why it could not)`. Same shape as
    `check-diff-coverage.snapshot_head_manifests`, for any revision."""
    r = git("rev-parse", "--verify", "--quiet", f"{rev}^{{commit}}")
    if r.returncode != 0:
        return None, f"`{rev}` does not name a commit in this repository"
    r = git("ls-tree", "-r", "-z", rev, "--", "scripts/")
    if r.returncode != 0:
        return None, f"`git ls-tree {rev} scripts/` failed: {r.stderr.strip()[:160]}"
    (snap / "scripts" / "mutations").mkdir(parents=True)
    ledger = ""
    for rec in filter(None, r.stdout.split("\0")):
        meta, _, path = rec.partition("\t")
        parts = meta.split()
        rel = path.split("/")
        read = path in (COSTS, LEDGER) or (len(rel) == 3 and rel[1] == "mutations" and path.endswith(".json"))
        if read and (len(parts) != 3 or parts[1] != "blob" or parts[0] not in ("100644", "100755")):
            return None, f"{path} at {rev} is not a regular file (mode {parts[0] if parts else '?'})"
        if len(parts) != 3 or parts[1] != "blob":
            continue
        if len(rel) == 2 and path.endswith(".py"):
            (snap / path).touch()
        elif read:
            blob = git("cat-file", "blob", parts[2])
            if blob.returncode != 0:
                return None, f"cannot read {path} at {rev}: {blob.stderr.strip()[:120]}"
            if path == LEDGER:
                ledger = blob.stdout
            else:
                (snap / path).write_text(blob.stdout, encoding="utf-8")
    return ledger, None


def entry_problems(snap: Path) -> list:
    """IO. Every entry of a manifest that parses as a list must be an object with a string `file`; JSON that
    cannot be read, one nested too deep included, is left to `load_manifests`, which names its manifest."""
    problems = []
    for man in sorted((snap / "scripts" / "mutations").glob("*.json")):
        try:
            entries = json.loads(man.read_text(encoding="utf-8"))
        except (ValueError, RecursionError):
            continue
        if isinstance(entries, list):
            problems += [f"{man.name} entry {i}: not an object with a string `file`"
                         for i, e in enumerate(entries) if not (isinstance(e, dict) and isinstance(e.get("file"), str))]
    return problems


def counted(pc, snap: Path, costs: dict) -> "tuple[dict, int, list]":
    """IO. `({target: mutation count}, total ms at `costs`, problems)` for the manifests in `snap`. On a
    problem the counts are empty and the caller must refuse — never price a tree whose manifests did not load."""
    problems = entry_problems(snap)
    if problems:
        return {}, 0, problems
    entries, problems = pc.load_manifests(snap)
    if problems:
        return {}, 0, problems
    return dict(collections.Counter(e["file"] for e in entries)), pc.shard_estimate(entries, costs), []


def priced_delta(nb: int, nh: int, base_cost: tuple, head_cost: tuple, floor: tuple) -> int:
    """PURE. One target's growth in ms. `base_cost` / `head_cost` are `_item_cost`'s `(per-mutation, fixed)`
    under each table; `floor` is the lower of the two tables' DEFAULT `(per-mutation, fixed)`. An addition is
    charged the HIGHER price, a removal credited the LOWEST price or default — so no price edit buys allowance.
    ⟳ r3 (Claude R3-1): the mutations a target KEEPS are charged the head table's price RISE, and a target on
    both sides its fixed-cost rise; a price CUT is never credited."""
    (pb, fb), (ph, fh), (dm, df) = base_cost, head_cost, floor
    d = nh - nb
    ms = d * max(pb, ph) if d > 0 else d * min(pb, ph, dm)
    ms += min(nb, nh) * max(0, ph - pb)
    if nb == 0 and nh > 0:
        ms += max(fb, fh)
    elif nb > 0 and nh == 0:
        ms -= min(fb, fh, df)
    elif nb > 0:
        ms += max(0, fh - fb)
    return ms


def _defaults(pc, costs: dict) -> tuple:
    """The `(per-mutation, fixed)` a table charges a target it does not price — by `_item_cost`'s own rule."""
    return pc._item_cost({**costs, "targets": {}}, "")


def growth_by_target(pc, base_costs: dict, head_costs: dict, base_n: dict, head_n: dict) -> dict:
    """PURE (given the cost model). `{target: growth ms}` over every target with a manifest on either side."""
    floor = tuple(min(a, b) for a, b in zip(_defaults(pc, base_costs), _defaults(pc, head_costs)))
    return {t: priced_delta(base_n.get(t, 0), head_n.get(t, 0), pc._item_cost(base_costs, t),
                            pc._item_cost(head_costs, t), floor)
            for t in sorted(set(base_n) | set(head_n))}


def row_problem(row) -> "str | None":
    """PURE. None if `row` is a well-formed allowance row, else why not."""
    if not isinstance(row, dict) or sorted(row) != sorted(ROW_KEYS):
        return f"a row must be a JSON object with exactly the keys {', '.join(ROW_KEYS)}"
    d = row["date"]
    try:
        ok_date = isinstance(d, str) and bool(DATE_RE.fullmatch(d)) and bool(datetime.date.fromisoformat(d))
    except ValueError:
        ok_date = False
    if not ok_date:
        return f"`date` {d!r} is not a YYYY-MM-DD date"
    if not (isinstance(row["subject"], str) and row["subject"].strip()):
        return "`subject` is empty"
    s = row["seconds"]
    if not (isinstance(s, int) and not isinstance(s, bool) and s > 0):
        return f"`seconds` {s!r} is not a positive integer"
    why = row["reason"]
    if not (isinstance(why, str) and why.strip() and not why.strip().startswith("<")):
        return "`reason` is empty or still the placeholder — say why this growth is worth it"
    return None


def parse_ledger(text: str) -> "tuple[list, list]":
    """PURE. `(rows, problems)`. Blank lines are skipped; every other line must be a well-formed row."""
    rows, problems = [], []
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            problems.append(f"{LEDGER} line {n}: not JSON ({exc.msg})")
            continue
        why = row_problem(row)
        if why:
            problems.append(f"{LEDGER} line {n}: {why}")
            continue
        rows.append(row)
    return rows, problems


def _key(row: dict) -> str:
    return json.dumps(row, sort_keys=True, ensure_ascii=False)


def allowance(base_rows: list, head_rows: list) -> "tuple[int, list, list]":
    """PURE. `(seconds, rows the branch adds, problems)`. A MULTISET difference, so a merge that
    reorders lines is not an edit; a base row missing at HEAD is one."""
    b = collections.Counter(_key(r) for r in base_rows)
    h = collections.Counter(_key(r) for r in head_rows)
    missing = b - h
    if missing:
        return 0, [], [f"a row on the base was edited or removed — {LEDGER} is append-only: {k}"
                       for k in sorted(missing)]
    new = h - b
    added = [json.loads(k) for k in sorted(new) for _ in range(new[k])]
    return sum(r["seconds"] for r in added), added, []


def within(growth_ms: int, allow_s: int) -> bool:
    """PURE. Growth is allowed when it does not exceed the allowance. Retiring cost (<= 0) always is."""
    return growth_ms <= allow_s * 1000


def top_contributors(per: dict, n: int = TOP) -> list:
    """PURE. The `n` targets whose priced growth is largest, as `(target, ms)`, largest first."""
    grown = [(t, d) for t, d in per.items() if d > 0]
    return sorted(grown, key=lambda td: (-td[1], td[0]))[:n]


def _s(ms: int) -> str:
    return f"{ms / 1000:,.1f} s"


def _cannot(why: str) -> dict:
    return {"rc": 2, "lines": [f"CANNOT RUN — {why}. Treat this as NOT RUN."],
            "growth_ms": None, "allow_s": None, "top": []}


def run_check(root: Path, base: str, today: str, subject: str, load=_plan_code) -> dict:
    """IO. The verdict as `{"rc", "lines", "growth_ms", "allow_s", "top"}`. rc 0 OK, 1 refused, 2 CANNOT RUN.
    `load` returns the cost model (check-plan-code); a self-test passes a broken one."""
    try:
        pc = load()
    except Exception as exc:          # the cost model is another script; if it does not load, nothing was measured
        return _cannot(f"scripts/check-plan-code.py did not load ({type(exc).__name__}: {exc})")
    try:
        return _measure(pc, root, base, today, subject)
    except Exception as exc:          # ⟳ r1 (Codex MAJOR 2 / Claude n1): never a traceback and exit 1
        return _cannot(f"the measurement raised {type(exc).__name__}: {exc}")


def _measure(pc, root: Path, base: str, today: str, subject: str) -> dict:
    git = _git_in(root)
    if git("rev-parse", "--verify", "--quiet", f"{base}^{{commit}}").returncode != 0:
        return _cannot(f"`{base}` does not name a commit in this repository")
    mb = git("merge-base", "HEAD", base)
    if mb.returncode != 0 or not mb.stdout.strip():
        return _cannot(f"HEAD and `{base}` share no merge base, so there is no fork point to measure from")
    fork = mb.stdout.strip()
    with tempfile.TemporaryDirectory() as td:
        hs, bs = Path(td) / "head", Path(td) / "base"
        head_ledger, why = snapshot(git, "HEAD", hs)
        if why:
            return _cannot(why)
        base_ledger, why = snapshot(git, fork, bs)
        if why:
            return _cannot(f"the base is unreadable: {why}")
        head_costs, why = pc.load_sweep_costs(hs)
        if head_costs is None:
            return _cannot(f"the branch has no usable cost table: {why}")
        base_costs, why = pc.load_sweep_costs(bs)
        if base_costs is None:
            return _cannot(f"the base has no usable cost table: {why}")
        head_n, head_total, hp = counted(pc, hs, head_costs)
        base_n, base_total, bp = counted(pc, bs, base_costs)
    if hp or bp:
        return _cannot("a mutation manifest does not load: " + "; ".join(
            [f"HEAD {p}" for p in hp[:3]] + [f"{base} {p}" for p in bp[:3]]))
    base_rows, lp = parse_ledger(base_ledger)
    if lp:
        return _cannot(f"the base's {LEDGER} does not parse: {lp[0]}")
    head_rows, problems = parse_ledger(head_ledger)
    allow_s, added, ap = allowance(base_rows, head_rows) if not problems else (0, [], [])
    problems += ap
    per = growth_by_target(pc, base_costs, head_costs, base_n, head_n)
    growth = sum(per.values())
    top = top_contributors(per)
    lines = [f"sweep growth vs the fork point with {base} ({fork[:12]}), committed blobs only:",
             f"  base predicted   {_s(base_total)}  (base manifests, base {COSTS})",
             f"  branch predicted {_s(head_total)}  (branch manifests, branch {COSTS})",
             f"  growth           {_s(growth)}  (per target: additions at the higher price, removals at the lowest, "
             f"a price rise on kept mutations charged, a cut never credited)",
             f"  allowance        {allow_s} s from {len(added)} row(s) this branch adds to {LEDGER}"]
    if problems:
        return {"rc": 1, "lines": lines + ["REFUSED — the allowance ledger is not valid:"]
                + [f"  ✗ {p}" for p in problems], "growth_ms": growth, "allow_s": allow_s, "top": top}
    if within(growth, allow_s):
        verdict = "retires cost" if growth < 0 else ("no growth" if growth == 0 else "covered by the allowance")
        return {"rc": 0, "lines": lines + [f"OK — {verdict}."], "growth_ms": growth, "allow_s": allow_s, "top": top}
    short = math.ceil((growth - allow_s * 1000) / 1000)
    row = json.dumps({"date": today, "subject": subject, "seconds": short, "reason": PLACEHOLDER_REASON})
    lines += [f"REFUSED — this branch raises the sweep's predicted cost by {_s(growth)}, "
              f"{short} s past its allowance. Top contributors:"]
    lines += [f"  +{_s(d):>12}  {t}" for t, d in top]
    lines += ["Retire equal cost, or append this row to the ledger with a real reason:", f"  {row}"]
    return {"rc": 1, "lines": lines, "growth_ms": growth, "allow_s": allow_s, "top": top}


def _subject(root: Path) -> str:
    ref = os.environ.get("GITHUB_HEAD_REF") or _git_in(root)("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    return ref if ref and ref != "HEAD" else "<branch or backlog id>"


# ── self-test ────────────────────────────────────────────────────────────────────────────────

def self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: it builds git repositories (backlog #373)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    print("check-sweep-growth --self-test")
    cases, failures = 0, 0

    # ⚠ THE FAILURE LINE IS A CONTRACT: `check-plan-code.py` reads `[FAIL] <name>: got … want …`.
    def case(name: str, got, want) -> None:
        nonlocal cases, failures
        cases += 1
        if got == want:
            print(f"  ✓ {name}")
        else:
            failures += 1
            print(f"  [FAIL] {name}: got {got!r} want {want!r}")

    def manifest(stem: str, n: int) -> str:
        return json.dumps([{"name": f"{stem} m{i}", "file": f"scripts/{stem}.py",
                            "edits": [[f"anchor {stem} {i}", "x"]], "expect": ["c"]} for i in range(n)])

    def tbl(targets: dict, dm: float = 1, df: float = 2) -> str:
        # `targets` is `{stem: (control, recontrol, per-mutation seconds)}`; any other target is priced at
        # the defaults, `dm` a mutation and `df` fixed.
        return json.dumps({"schema": 1, "sources": ["self-test"], "defaults": {"mutation": dm, "fixed": df},
                           "targets": {f"scripts/{t}.py": {"control": c, "recontrol": r, "mutation": m}
                                       for t, (c, r, m) in targets.items()}})

    def table(per_mutation_s: float) -> str:
        # `scripts/a.py` priced: control 1 s + recontrol 1 s (fixed 2,000 ms), `per_mutation_s` each.
        # Any other target is priced at the defaults: 1 s a mutation, 2 s fixed.
        return tbl({"a": (1, 1, per_mutation_s)})

    def row(seconds, reason="the brake's own cases", date="2026-11-28", subject="t") -> str:
        return json.dumps({"date": date, "subject": subject, "seconds": seconds, "reason": reason})

    LINK = ("symlink", "elsewhere")

    def g_in(root: Path):
        def g(*a: str) -> None:
            subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=root,
                           capture_output=True, check=True)
        return g

    def commit(root: Path, tree: dict, msg: str) -> None:
        """Apply `tree` (`{path: str | bytes | LINK | None}`, None deletes) over the work tree and commit it."""
        for path, text in tree.items():
            p = root / path
            if p.is_symlink() or p.exists():
                p.unlink()
            if text is None:
                continue
            p.parent.mkdir(parents=True, exist_ok=True)
            if text == LINK:
                p.symlink_to(text[1])
            elif isinstance(text, bytes):
                p.write_bytes(text)
            else:
                p.write_text(text, encoding="utf-8")
        for stub in ("scripts/a.py", "scripts/b.py", "scripts/c.py"):
            (root / stub).touch()
        g_in(root)("add", "-A")
        g_in(root)("commit", "-q", "--allow-empty", "-m", msg)

    def world(td: Path, base: dict, head: dict) -> Path:
        """A repository whose branch `base` holds `base` and whose HEAD (master, one commit on) holds `head`."""
        root = td / "repo"
        root.mkdir()
        g_in(root)("init", "-q", "-b", "master")
        commit(root, base, "base")
        g_in(root)("branch", "base")
        commit(root, head, "head")
        return root

    def run(base: dict, head: dict, ref: str = "base", load=_plan_code) -> dict:
        with tempfile.TemporaryDirectory() as td:
            return run_check(world(Path(td), base, head), ref, "2026-11-28", "sr755", load=load)

    def text(res: dict) -> str:
        return "\n".join(res["lines"])

    BASE = {"scripts/mutations/a.json": manifest("a", 3), COSTS: table(2)}
    # a×3 → a×5 at 2 s each: 2 added × 2,000 ms = growth 4,000 ms.
    GROW = {"scripts/mutations/a.json": manifest("a", 5)}

    r = run(BASE, GROW)
    case("growth with no row fails", (r["rc"], r["growth_ms"], r["allow_s"]), (1, 4000, 0))
    case("a refusal prints the exact row to append, for the whole shortfall",
         f'"seconds": 4' in text(r) and '"subject": "sr755"' in text(r), True)
    case("a refusal names the contributing manifest", r["top"], [("scripts/a.py", 4000)])

    # The suggested row carries the date and subject it is GIVEN, and the base is the ref it is given
    # (a second ref on the same world), not constants: a different world, ref, date and subject from `run`.
    with tempfile.TemporaryDirectory() as td:
        w = world(Path(td), BASE, {"scripts/mutations/a.json": manifest("a", 4)})
        r = run_check(w, "master~1", "2027-01-02", "backlog-755")
    case("the suggested row carries the given date and subject, against the given base",
         (r["rc"], r["growth_ms"], '"date": "2027-01-02", "subject": "backlog-755"' in text(r)), (1, 2000, True))

    # ADR-0014: main() itself, over a constructed world — its argv reaches `--base`, and its exit code is the verdict's.
    # Two worlds — one grown, one not — so `root` is varied, not a constant.
    with tempfile.TemporaryDirectory() as td, tempfile.TemporaryDirectory() as td2:
        world(Path(td), BASE, {"scripts/mutations/a.json": manifest("a", 4)})
        world(Path(td2), BASE, {})
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            rcs = (main(["--base", "base"], root=Path(td) / "repo"),
                   main(["--base", "base"], root=Path(td2) / "repo"),
                   main(["--base", "no-such-ref"], root=Path(td) / "repo"))
    case("main() exits with the verdict over the world it is given, and a bad --base is CANNOT RUN on stderr",
         (rcs, "REFUSED" in out.getvalue(), "CANNOT RUN" in err.getvalue(), "CANNOT RUN" in out.getvalue()),
         ((1, 0, 2), True, True, False))

    r = run(BASE, {**GROW, LEDGER: row(4) + "\n"})
    case("growth covered by a row passes", (r["rc"], r["growth_ms"], r["allow_s"]), (0, 4000, 4))

    r = run(BASE, {**GROW, LEDGER: row(3) + "\n"})
    case("growth above the row fails", (r["rc"], r["allow_s"]), (1, 3))
    case("the suggested row covers only the shortfall", '"seconds": 1,' in text(r), True)

    # 2 more mutations at 2.25 s = 4,500 ms against 4 s allowed: 0.5 s short, which must ask for 1 s, not 0.
    r = run({**BASE, COSTS: table(2.25)}, {**GROW, LEDGER: row(4) + "\n"})
    case("a fractional shortfall rounds up, never down to zero",
         (r["rc"], r["growth_ms"], '"seconds": 1,' in text(r)), (1, 4500, True))

    # ⟳ r3 (Claude R3-1): a pure price CUT is 0 (never credited); a pure RISE is exactly the rise.
    r = run(BASE, {COSTS: tbl({"a": (0.5, 0.5, 1)})})
    case("a pure price cut with unchanged manifests gives 0", (r["rc"], r["growth_ms"]), (0, 0))
    # a×3 kept, 2 s → 9 s: 3 × 7 s = 21 s; refused without a row, covered by one.
    r = run(BASE, {COSTS: table(9)})
    r2 = run(BASE, {COSTS: table(9), LEDGER: row(21) + "\n"})
    case("a pure price rise is exactly the rise, refused without a row",
         (r["rc"], r["growth_ms"], r2["rc"]), (1, 21000, 0))
    # a×3 kept, fixed 2 s → 10 s, per-mutation unchanged: the fixed rise alone, 8 s.
    r = run(BASE, {COSTS: tbl({"a": (5, 5, 2)})})
    case("a fixed-cost rise on a kept target is growth", (r["rc"], r["growth_ms"]), (1, 8000))
    # PR #651's shape (measured): a×127 at 8.4 s grows to a×146 at 55 s. Charged 19 × 55 s for the
    # additions plus 127 × 46.6 s for the kept mutations' rise — the full predicted rise, 6,963.2 s.
    r = run({"scripts/mutations/a.json": manifest("a", 127), COSTS: tbl({"a": (1, 1, 8.4)})},
            {"scripts/mutations/a.json": manifest("a", 146), COSTS: tbl({"a": (1, 1, 55)})})
    case("a suite that grows its own price is charged the full predicted rise (PR #651's shape)",
         (r["rc"], r["growth_ms"]), (1, 19 * 55000 + 127 * 46600))

    # a×3 → a×1: 2 removed, credited at the lowest of 2 s, 2 s and the 1 s default.
    r = run(BASE, {"scripts/mutations/a.json": manifest("a", 1)})
    case("retiring cost passes", (r["rc"], r["growth_ms"]), (0, -2000))

    # ⭐ TWO DISTINCT INPUTS, ONE DERIVED FIGURE: growing a PRICED target (2 more × 2 s) and adding a NEW,
    # unpriced manifest (b×3 at the defaults: 3 × 1 s + 2 s fixed). A constant growth cannot satisfy both.
    g1 = run(BASE, GROW)["growth_ms"]
    g2 = run(BASE, {"scripts/mutations/b.json": manifest("b", 3)})["growth_ms"]
    case("growth is derived from the manifests, at two distinct inputs", (g1, g2), (4000, 5000))

    r = run(BASE, {"scripts/mutations/a.json": manifest("a", 4), "scripts/mutations/b.json": manifest("b", 6)})
    case("top contributors are ordered largest first", r["top"], [("scripts/b.py", 8000), ("scripts/a.py", 2000)])

    # ── r1 (Codex MAJOR 1 / Claude M1, m1): a price edit in the same PR cannot buy allowance ──
    # Probe 1: a×100 at 20 s grows to a×200 while the branch cuts a's price to 0.001 s. Real growth 100 × 20 s.
    r = run({"scripts/mutations/a.json": manifest("a", 100), COSTS: tbl({"a": (1, 1, 20)})},
            {"scripts/mutations/a.json": manifest("a", 200), COSTS: tbl({"a": (1, 1, 0.001)})})
    case("a same-PR price cut does not hide the growth it ships", (r["rc"], r["growth_ms"]), (1, 2000000))
    # Probe 2: a NEW target b×100 hand-priced at 0.001 s by the branch. The base prices it at its defaults.
    r = run(BASE, {"scripts/mutations/b.json": manifest("b", 100), COSTS: tbl({"a": (1, 1, 2), "b": (0.001, 0.001,
                                                                                                     0.001)})})
    case("a new target hand-priced cheap is charged at least the base's defaults", (r["rc"], r["growth_ms"]),
         (1, 100 * 1000 + 2000))
    # a×5 → a×3 while the branch RAISES a's price 2 s → 9 s; defaults 10 s / 20 s, so the 2 s base price is lowest.
    # Credit 2 × 2 s = −4 s; ⟳ r3 the 3 kept mutations' rise, 3 × 7 s = +21 s, is charged: 17 s. (At the
    # higher price the credit would be −18 s, giving 3 s.)
    r = run({"scripts/mutations/a.json": manifest("a", 5), COSTS: tbl({"a": (1, 1, 2)}, 10, 20)},
            {"scripts/mutations/a.json": manifest("a", 3), COSTS: tbl({"a": (1, 1, 9)}, 10, 20)})
    case("a removal is credited at the lower price, never the higher", (r["rc"], r["growth_ms"]), (1, 17000))
    # b retired whole while the branch cuts b's fixed cost 10 s → 1 s: credited 2 × 1 s + the lower fixed, 1 s.
    r = run({**BASE, "scripts/mutations/b.json": manifest("b", 2), COSTS: tbl({"a": (1, 1, 2), "b": (5, 5, 1)}, 10, 20)},
            {"scripts/mutations/b.json": None, COSTS: tbl({"a": (1, 1, 2), "b": (0.5, 0.5, 1)}, 10, 20)})
    case("retiring a whole target credits its fixed cost at the lower price", (r["rc"], r["growth_ms"]), (0, -3000))
    # Claude m1's scenario: a×100 at 55 s (fixed 110 s) renamed to an unpriced c, no cost-row rename, and b×50
    # added. The rename nets to nothing (credited at the defaults, charged at the defaults); b's 52 s is growth.
    r = run({"scripts/mutations/a.json": manifest("a", 100), COSTS: tbl({"a": (55, 55, 55)})},
            {"scripts/mutations/a.json": None, "scripts/mutations/c.json": manifest("c", 100),
             "scripts/mutations/b.json": manifest("b", 50)})
    case("renaming an expensive target credits no more than the defaults, so it covers no growth",
         (r["rc"], r["growth_ms"]), (1, 52000))
    case("priced_delta: added at the higher price, removed at the lowest, fixed charged and credited",
         (priced_delta(3, 5, (2000, 2000), (1000, 500), (1000, 2000)),
          priced_delta(0, 2, (1000, 2000), (3000, 100), (1000, 2000)),
          priced_delta(4, 0, (5000, 9000), (3000, 8000), (4000, 7000))), (4000, 8000, -19000))
    # ⟳ r3: kept mutations at a rise (6 × 1 s), a fixed rise (3 s), and a cut on both (0).
    case("priced_delta: a kept target's per-mutation and fixed RISE is charged, a cut is not",
         (priced_delta(6, 6, (1000, 2000), (2000, 5000), (1000, 2000)),
          priced_delta(6, 4, (3000, 9000), (1000, 1000), (500, 2000))), (6000 + 3000, -1000))

    # ── r1 (Claude m2 / Codex MINOR 1): the base is the FORK POINT, not the ref ──
    # Master moved on after the fork: it retired b×6 and appended its own ledger row. The branch, forked
    # before that, grows a by 4 s and appends a 4 s row. Measured from the fork it is exactly that.
    with tempfile.TemporaryDirectory() as td:
        fork = {**BASE, "scripts/mutations/b.json": manifest("b", 6)}
        w = world(Path(td), fork, {"scripts/mutations/b.json": None, LEDGER: row(7, subject="m") + "\n"})
        g_in(w)("checkout", "-q", "-b", "feature", "base")
        commit(w, {**GROW, LEDGER: row(4) + "\n"}, "feature")
        r = run_check(w, "master", "2026-11-28", "sr755")
    case("a branch behind an advanced master is measured from the fork point",
         (r["rc"], r["growth_ms"], r["allow_s"]), (0, 4000, 4))

    with tempfile.TemporaryDirectory() as td:
        w = world(Path(td), BASE, GROW)
        g_in(w)("checkout", "-q", "--orphan", "lonely")
        commit(w, BASE, "unrelated")
        g_in(w)("checkout", "-q", "master")
        r = run_check(w, "lonely", "2026-11-28", "sr755")
    case("a base with no merge base is CANNOT RUN", (r["rc"], "no merge base" in text(r)), (2, True))

    r = run({**BASE, LEDGER: row(5) + "\n"}, {**GROW, LEDGER: row(50) + "\n"})
    case("editing a base row is refused", (r["rc"], "append-only" in text(r)), (1, True))

    r = run({**BASE, LEDGER: row(100) + "\n"}, GROW)
    case("rows already on the base are not allowance", (r["rc"], r["allow_s"]), (1, 0))

    two = row(2, subject="x") + "\n" + row(3, subject="y") + "\n"
    r = run({**BASE, LEDGER: two}, {**GROW, LEDGER: row(3, subject="y") + "\n" + row(2, subject="x") + "\n"
                                    + row(4) + "\n"})
    case("a reordered ledger is not an edit; only the added row counts", (r["rc"], r["allow_s"]), (0, 4))

    r = run(BASE, {**GROW, LEDGER: row(4, reason="") + "\n"})
    case("a row with an empty reason is refused", (r["rc"], "`reason`" in text(r)), (1, True))
    r = run(BASE, {**GROW, LEDGER: row(4, reason=PLACEHOLDER_REASON) + "\n"})
    case("a row still carrying the placeholder reason is refused", (r["rc"], "`reason`" in text(r)), (1, True))
    r = run(BASE, {**GROW, LEDGER: row(0) + "\n" + row(4, subject="u") + "\n"})
    case("a row with non-positive seconds is refused", (r["rc"], "`seconds` 0" in text(r)), (1, True))
    r = run(BASE, {**GROW, LEDGER: "{not json\n"})
    case("a ledger line that is not JSON is refused", (r["rc"], "not JSON" in text(r)), (1, True))
    extra = json.dumps({**json.loads(row(4)), "note": "x"})
    r = run(BASE, {**GROW, LEDGER: extra + "\n"})
    case("a row with an extra key is refused", (r["rc"], "exactly the keys" in text(r)), (1, True))
    lacking = json.dumps({k: v for k, v in json.loads(row(4)).items() if k != "subject"})
    r = run(BASE, {**GROW, LEDGER: lacking + "\n"})
    case("a row missing a key is refused, not a traceback", (r["rc"], "exactly the keys" in text(r)), (1, True))
    r = run(BASE, {**GROW, LEDGER: row(4, subject="  ") + "\n"})
    case("a row with an empty subject is refused", (r["rc"], "`subject` is empty" in text(r)), (1, True))

    # ── every CANNOT RUN branch, each by the reason it prints ──
    r = run(BASE, GROW, ref="no-such-base")
    case("a missing base is CANNOT RUN", (r["rc"], "does not name a commit" in text(r)), (2, True))
    r = run(BASE, {COSTS: None})
    case("a branch with no cost table is CANNOT RUN", (r["rc"], "the branch has no usable cost table" in text(r)),
         (2, True))
    r = run({"scripts/mutations/a.json": manifest("a", 3)}, {COSTS: table(2)})
    case("a base with no cost table is CANNOT RUN", (r["rc"], "the base has no usable cost table" in text(r)),
         (2, True))
    r = run(BASE, {"scripts/mutations/a.json": "[{"})
    case("a manifest that does not parse is CANNOT RUN", (r["rc"], "does not load" in text(r)), (2, True))
    r = run(BASE, {"scripts/mutations/a.json": "[null]"})
    case("a manifest entry that is not an object is CANNOT RUN, not a traceback",
         (r["rc"], "not an object with a string `file`" in text(r)), (2, True))
    r = run(BASE, {"scripts/mutations/a.json": "[" * 200000 + "]" * 200000})
    case("a manifest nested too deep to read is CANNOT RUN, and named",
         (r["rc"], "does not load" in text(r), "a.json: not JSON" in text(r)), (2, True, True))
    r = run(BASE, {"scripts/mutations/a.json": b"[\xff]"})
    case("a blob that is not UTF-8 is CANNOT RUN, not a traceback", (r["rc"], "not UTF-8" in text(r)), (2, True))
    r = run(BASE, {COSTS: LINK})
    case("a HEAD cost table that is not a regular file is CANNOT RUN",
         (r["rc"], "not a regular file" in text(r)), (2, True))
    r = run({**BASE, LEDGER: LINK}, {LEDGER: row(4) + "\n"})
    case("a base ledger that is not a regular file is CANNOT RUN", (r["rc"], "the base is unreadable" in text(r)),
         (2, True))
    r = run({**BASE, LEDGER: "{broken\n"}, GROW)
    case("a base ledger that does not parse is CANNOT RUN", (r["rc"], "base's" in text(r)), (2, True))

    def broken_load():
        raise ImportError("no cost model")
    r = run(BASE, GROW, load=broken_load)
    case("a cost model that does not load is CANNOT RUN", (r["rc"], "did not load" in text(r)), (2, True))
    try:
        r = run(BASE, GROW, load=lambda: types.SimpleNamespace())
        got = (r["rc"], "the measurement raised AttributeError" in text(r))
    except Exception as exc:          # the case must FAIL, not crash the suite, when the net is removed
        got = (type(exc).__name__,)
    case("an unexpected exception in the measurement is CANNOT RUN, not a traceback", got, (2, True))

    # PURE units, each at values on both sides of its boundary.
    case("within: equal to the allowance passes, one ms over fails, retiring passes",
         (within(3000, 3), within(3001, 3), within(-5, 0)), (True, False, True))
    case("row_problem: a bool is not a number of seconds", row_problem(json.loads(row(True))) is not None, True)
    case("row_problem: an impossible date is refused", row_problem(json.loads(row(4, date="2026-02-30"))) is not None,
         True)
    case("row_problem: a well-formed row is accepted", row_problem(json.loads(row(7, subject="z"))), None)

    print(f"\n{cases - failures}/{cases} self-test cases passed")
    return 1 if failures else 0


def main(argv: "list[str] | None" = None, root: Path = ROOT) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--base", default=DEFAULT_BASE)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    res = run_check(root, args.base, datetime.date.today().isoformat(), _subject(root))
    print("\n".join(res["lines"]), file=sys.stderr if res["rc"] == 2 else sys.stdout)
    return res["rc"]


if __name__ == "__main__":
    sys.exit(main())
