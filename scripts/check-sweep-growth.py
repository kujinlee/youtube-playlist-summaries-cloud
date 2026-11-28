#!/usr/bin/env python3
"""Ratchet: a branch may not raise the mutation sweep's PREDICTED cost unless it records why (backlog #755).

WHY THIS EXISTS
---------------
The mutation sweep grew from 5 manifests (2026-09-01) to 107 manifests holding 6,851 mutations
(2026-11-28), predicted at 48,683 s of serial work, and every shard time limit was overrun in turn.
Nothing stopped one more manifest: each was individually reasonable. The owner chose a BRAKE (11-28,
option A): growth is allowed, but it is a recorded decision, never a by-product.

WHAT IT MEASURES — GROWTH AT ONE PRICE LIST
-------------------------------------------
    growth = cost(HEAD's manifests, HEAD's cost table) - cost(BASE's manifests, HEAD's cost table)

`cost` is `shard_estimate(every manifest entry, costs)` from `scripts/check-plan-code.py`, with
`costs` from its `load_sweep_costs` and the entries from its `load_manifests` — the sweep's own cost
model, borrowed, never re-implemented (one rule, one place). BOTH sides are priced with the branch's
table, so a re-price (`scripts/sweep-costs.py` refreshing `sweep-costs.json`) never moves the figure:
only a manifest change does. A target the table does not price is priced at the table's defaults,
exactly as the sweep's partition prices it. Both revisions are read from the OBJECT STORE (committed
blobs), never the working tree, so an uncommitted edit is not seen — commit, then run.

THE ALLOWANCE — `scripts/sweep-growth.jsonl`, APPEND-ONLY
---------------------------------------------------------
One JSON object per line, one line per approved growth:

    {"date": "YYYY-MM-DD", "subject": "<branch or backlog id>", "seconds": <int>, "reason": "<why>"}

The branch's allowance is the sum of `seconds` over the rows it ADDS (rows at HEAD that are not on
the base, as a multiset, so a merge that reorders lines is not an edit). Rows already on the base
are spent; they allow nothing new. Every row on the base must still be present unchanged.

FAILS IF (exit 1)
-----------------
  * growth exceeds the allowance — it prints the growth, the allowance, the top contributing
    manifests and the exact row to append;
  * a row the branch adds is malformed: not a JSON object of exactly those four keys, a bad date,
    an empty subject, `seconds` not a positive integer, or an empty / placeholder (`<…`) reason;
  * a row on the base was edited or removed.
Growth <= 0 (retiring cost) always passes.

CANNOT RUN (exit 2 — treat it as NOT RUN, never a pass)
-------------------------------------------------------
  the base does not name a commit; a revision's tree cannot be read; the branch has no usable cost
  table; a manifest at either revision does not load; the base's ledger does not parse.

CLASSIFICATION (`docs/dev-process.md` guard vocabulary): SHAPE. It judges one tree against one base;
a second branch arriving first changes the base, and the check is simply re-run — nothing reconciles.

Usage:
    python3 scripts/check-sweep-growth.py                     # against origin/master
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
    """Borrow `load_manifests`, `load_sweep_costs` and `shard_estimate` — the sweep's own cost model."""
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
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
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


def predicted(pc, snap: Path, costs: dict) -> "tuple[int, dict, list]":
    """IO. `(total ms, {target: ms}, problems)` for the manifests in `snap`, at `costs`. On a problem the
    total is 0 and the caller must refuse — never price a tree whose manifests did not load."""
    entries, problems = pc.load_manifests(snap)
    if problems:
        return 0, {}, problems
    by: dict = {}
    for e in entries:
        by.setdefault(e["file"], []).append(e)
    return pc.shard_estimate(entries, costs), {t: pc.shard_estimate(es, costs) for t, es in by.items()}, []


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


def top_contributors(base_per: dict, head_per: dict, n: int = TOP) -> list:
    """PURE. The `n` targets whose predicted cost grew most, as `(target, delta ms)`, largest first."""
    deltas = {t: head_per.get(t, 0) - base_per.get(t, 0) for t in set(base_per) | set(head_per)}
    grown = [(t, d) for t, d in deltas.items() if d > 0]
    return sorted(grown, key=lambda td: (-td[1], td[0]))[:n]


def _s(ms: int) -> str:
    return f"{ms / 1000:,.1f} s"


def run_check(root: Path, base: str, today: str, subject: str) -> dict:
    """IO. The verdict as `{"rc", "lines", "growth_ms", "allow_s", "top"}`. rc 0 OK, 1 refused, 2 CANNOT RUN."""
    def cannot(why: str) -> dict:
        return {"rc": 2, "lines": [f"CANNOT RUN — {why}. Treat this as NOT RUN."],
                "growth_ms": None, "allow_s": None, "top": []}

    try:
        pc = _plan_code()
    except Exception as exc:          # the cost model is another script; if it does not load, nothing was measured
        return cannot(f"scripts/check-plan-code.py did not load ({type(exc).__name__}: {exc})")
    git = _git_in(root)
    with tempfile.TemporaryDirectory() as td:
        hs, bs = Path(td) / "head", Path(td) / "base"
        head_ledger, why = snapshot(git, "HEAD", hs)
        if why:
            return cannot(why)
        base_ledger, why = snapshot(git, base, bs)
        if why:
            return cannot(f"the base is unreadable: {why}")
        costs, why = pc.load_sweep_costs(hs)
        if costs is None:
            return cannot(f"the branch has no usable cost table: {why}")
        head_total, head_per, hp = predicted(pc, hs, costs)
        base_total, base_per, bp = predicted(pc, bs, costs)
    if hp or bp:
        return cannot("a mutation manifest does not load: " + "; ".join(
            [f"HEAD {p}" for p in hp[:3]] + [f"{base} {p}" for p in bp[:3]]))
    base_rows, lp = parse_ledger(base_ledger)
    if lp:
        return cannot(f"the base's {LEDGER} does not parse: {lp[0]}")
    head_rows, problems = parse_ledger(head_ledger)
    allow_s, added, ap = allowance(base_rows, head_rows) if not problems else (0, [], [])
    problems += ap
    growth = head_total - base_total
    top = top_contributors(base_per, head_per)
    lines = [f"sweep growth vs {base} (committed blobs, both priced at the branch's {COSTS}):",
             f"  base predicted   {_s(base_total)}",
             f"  branch predicted {_s(head_total)}",
             f"  growth           {_s(growth)}",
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

    def table(per_mutation_s: float) -> str:
        # `scripts/a.py` priced: control 1 s + recontrol 1 s (fixed 2,000 ms), `per_mutation_s` each.
        # Any other target is priced at the defaults: 1 s a mutation, 2 s fixed.
        return json.dumps({"schema": 1, "sources": ["self-test"], "defaults": {"mutation": 1, "fixed": 2},
                           "targets": {"scripts/a.py": {"control": 1, "recontrol": 1,
                                                        "mutation": per_mutation_s}}})

    def row(seconds, reason="the brake's own cases", date="2026-11-28", subject="t") -> str:
        return json.dumps({"date": date, "subject": subject, "seconds": seconds, "reason": reason})

    def world(td: Path, base: dict, head: dict) -> Path:
        """A repository whose branch `base` holds `base` and whose HEAD holds `head`. Each is
        `{path: text or None}` over the files a world varies; None deletes the file."""
        root = td / "repo"
        root.mkdir()

        def g(*a: str) -> None:
            subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=root,
                           capture_output=True, check=True)

        g("init", "-q", "-b", "master")
        for tree in (base, head):
            for path, text in tree.items():
                p = root / path
                if text is None:
                    if p.exists():
                        p.unlink()
                    continue
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(text, encoding="utf-8")
            for stub in ("scripts/a.py", "scripts/b.py"):
                (root / stub).touch()
            g("add", "-A")
            g("commit", "-q", "--allow-empty", "-m", "base" if tree is base else "head")
            if tree is base:
                g("branch", "base")
        return root

    def run(base: dict, head: dict, ref: str = "base") -> dict:
        with tempfile.TemporaryDirectory() as td:
            return run_check(world(Path(td), base, head), ref, "2026-11-28", "sr755")

    def text(res: dict) -> str:
        return "\n".join(res["lines"])

    BASE = {"scripts/mutations/a.json": manifest("a", 3), COSTS: table(2)}
    # a×3 at 2 s each + 2 s fixed = 8,000 ms; a×5 = 12,000 ms. Growth 4,000 ms.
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
         (rcs, "REFUSED" in out.getvalue(), "CANNOT RUN" in err.getvalue()), ((1, 0, 2), True, True))

    r = run(BASE, {**GROW, LEDGER: row(4) + "\n"})
    case("growth covered by a row passes", (r["rc"], r["growth_ms"], r["allow_s"]), (0, 4000, 4))

    r = run(BASE, {**GROW, LEDGER: row(3) + "\n"})
    case("growth above the row fails", (r["rc"], r["allow_s"]), (1, 3))
    case("the suggested row covers only the shortfall", '"seconds": 1,' in text(r), True)

    # 2 more mutations at 2.25 s = 4,500 ms against 4 s allowed: 0.5 s short, which must ask for 1 s, not 0.
    r = run({**BASE, COSTS: table(2.25)}, {**GROW, LEDGER: row(4) + "\n"})
    case("a fractional shortfall rounds up, never down to zero",
         (r["rc"], r["growth_ms"], '"seconds": 1,' in text(r)), (1, 4500, True))

    r = run(BASE, {COSTS: table(9)})
    case("a pure re-price with unchanged manifests passes", (r["rc"], r["growth_ms"]), (0, 0))

    r = run(BASE, {"scripts/mutations/a.json": manifest("a", 1)})
    case("retiring cost passes", (r["rc"], r["growth_ms"]), (0, -4000))

    # ⭐ TWO DISTINCT INPUTS, ONE DERIVED FIGURE: growing a PRICED target (2 more × 2 s) and adding a NEW,
    # unpriced manifest (b×3 at the defaults: 3 × 1 s + 2 s fixed). A constant growth cannot satisfy both.
    g1 = run(BASE, GROW)["growth_ms"]
    g2 = run(BASE, {"scripts/mutations/b.json": manifest("b", 3)})["growth_ms"]
    case("growth is derived from the manifests, at two distinct inputs", (g1, g2), (4000, 5000))

    r = run(BASE, {"scripts/mutations/a.json": manifest("a", 4), "scripts/mutations/b.json": manifest("b", 6)})
    case("top contributors are ordered largest first", r["top"], [("scripts/b.py", 8000), ("scripts/a.py", 2000)])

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

    r = run(BASE, GROW, ref="no-such-base")
    case("a missing base is CANNOT RUN", (r["rc"], "CANNOT RUN" in text(r)), (2, True))
    r = run(BASE, {COSTS: None})
    case("a branch with no cost table is CANNOT RUN", (r["rc"], "cost table" in text(r)), (2, True))
    r = run(BASE, {"scripts/mutations/a.json": "[{"})
    case("a manifest that does not parse is CANNOT RUN", (r["rc"], "does not load" in text(r)), (2, True))
    r = run({**BASE, LEDGER: "{broken\n"}, GROW)
    case("a base ledger that does not parse is CANNOT RUN", (r["rc"], "base's" in text(r)), (2, True))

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
