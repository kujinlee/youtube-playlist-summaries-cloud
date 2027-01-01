Reviewed head: 5d558bd75d15658b00226a91229cb9fe05cb3c9d

Review round 1, Claude half, of backlog #1056. Base: origin/master e3186da90d19a7bb410e420c6b085725bc82f567.
Below, `P/` is `docs/superpowers/plans/` and `N` is `2026-01-02-demo.md`. In each trial the plan has one good record, and
another subject's round carries the bad line `converged_plan: ...`.

## Findings

### CL1-1 — BLOCKER — `named_plan` and `lacks`, scripts/check-plan-gate-marker.py — a bad line that is about no other plan now passes

**Claim:** a bad line refuses the plan it is about in every spelling, and passes only when it is about another plan.

**What is true:** any well-formed path that differs from the plan's path as text counts as "another plan", whether or not
such a plan exists. origin/master refused all of these; this head passes them:

| plan | bad line | origin/master | head |
|---|---|---|---|
| `P/old/N` | `P/Old/N` (folder in other case; the same file on this disk) | REFUSE | pass |
| `P/old/N` | `P/arch/N`, where `arch` is a symbolic link to `old` (the same file) | REFUSE | pass |
| `P/N` | `P/plans/N`, `P/superpowers/plans/N`, `P/current/N` (no such plan exists) | REFUSE | pass |
| `P/N` | `P/xN`, and a 40-digit id joined before `N`, with or without a slash | REFUSE | pass |
| `P/N` | `P/2026-01-02-demo P/old/N` (two paths, the first without `.md`) | REFUSE | pass |
| `P/café/N`, accent decomposed | the same folder, accent composed | REFUSE | pass |

End to end through both real hooks in a scratch repository, exit code of an implementation dispatch:

    master: folder case 2 | plans/ said twice 2 | symlinked folder 2 | control, a really different plan 0
    head:   folder case 0 | plans/ said twice 0 | symlinked folder 0 | control, a really different plan 0

(`os.path.samefile` is True for the folder-case and the symlink rows.)

**Reach:** the plan must also have a good record, and origin/master has no folder below `P/` today (115 plans, none nested).
So the likely form is a mistyped path such as `P/plans/N`. It is a Blocker by the brief's rule, because a gate passes what
origin/master refused; no plan is let through by it today.

**Smallest fix:** believe the path only when it is a plan on origin/master. Otherwise keep the old match on the base name,
and take a line that holds `docs/superpowers/plans/` twice as unreadable. `on_master` already returns the ids, so hand them
to `lacks`: a line refuses `rel` when `n in (None, rel)`, or when `n not in ids and Path(rel).name in line`. I ran that
predicate alone: folder case, `plans/` twice, a joined prefix, the symlink and the two paths all refuse, and lines about
real plans at `P/old/N` and `P/my-N` still pass. It was not run inside the script. The cases that want `[]` must then
put that other plan in `files`, and the suite needs rows for a path that is no plan.

### CL1-2 — MINOR — module docstring, and docs/round-header-template.md — which lines stop every plan is misstated or unsaid

1. The docstring says that a line which gives "more than one" path refuses every plan. Two paths are seen only when both
   end in `.md`; see the two-path row above, which is read as about its second path alone.
2. These now stop EVERY recorded plan, and origin/master let them pass: `converged_plan: none`, `converged_plan: n/a`, an
   empty value, the template's own `P/<file>.md <id>` pasted unfilled, and a value folded onto the next line. A key that only
   begins alike (`converged_plans: none`) is read as a bad line too. Through the hook, `none` in another subject's round
   gives exit 2. The docstring states the rule, but the two rows of docs/round-header-template.md, which a coordinator
   reads, say only that such a line "counts for nothing and the refusal names the file".

No such line is on origin/master: its two record lines are well formed.
**Way out for the person:** the refusal names the round file and quotes the line; correct it there, merge, and fetch.
**Smallest fix:** in the template, "leave the line out when there is nothing to record; a bad line can stop every plan"; in
the docstring, "more than one file ending in `.md`".

## Held

- **A, apart from CL1-1.** Still refused: `.MD`, `Plans/`, `..`, `.`, a doubled slash, backslashes, quotes, brackets, a
  trailing comma, colon or full stop, the id joined after the name, the path twice, a list of two, a comment after it, a
  URL, names that begin with `.`, `_` or `-`, names with a blank, `+` or round brackets, a name with `.md` inside it, and a
  line that spans two lines. Other letter case in the FILE name passes on both, so that is no change.
- **B.** No line of origin/master's rounds blocks anyone. CL1-2 has the forms that would.
- **C.** By reading: `r.plan == rel`, `ids.get(rel)` and `read_marker` compare whole paths, and no other comparison by base
  name decides anything. A path not spelled as on origin/master answers "not on origin/master".
- **D.** In a scratch repository a coordinator file named with byte E9 gives exit 2; renamed but not on origin/master, 2;
  renamed on origin/master, 0. The same name in the plans folder stops nothing. Checklist sentence: two plans armed and one
  recorded, 2; both recorded but not on origin/master, 2; then on origin/master, 0.
- **E.** 123/123 pass, also in a copy without `.git`. The 7 new mutations and the 3 existing ones about a malformed record
  die through the case each names (10 measured, 0 not ok). `check-plan-code.py --anchors .`: every anchor resolves once,
  126 manifests. With `if path.count("draft"): sys.exit()` put in the hook, only the new case goes red (122/123);
  origin/master's 118 stay green with an equal edit, as the row says.
- **F.** 123 cases; 127 manifest entries and the pin of 127 agree. 7 x 32 = 224 s, and `check-sweep-growth.py` predicts 224.0.
  `check-docs.py` is OK. The row's counts are right: 19 spellings, ten kinds of name, 115 plan names, no bad line. The row
  does not say what CL1-1 shows.
- **G**, by place, since the brief gives no ids:
  - `lacks`, the `{rel, None} & ...` clause: **a loosening**. Passing a line about another real plan is the intended part;
    the rest is CL1-1.
  - `named_plan` returning None: not a loosening; it refuses more than before.
  - `PART` and `ONE_PATH`: not a loosening by themselves; they feed the clause above.
  - `_HOOK_CLAUSES`, the new `draft` entry (False): not a loosening; it is test data, and the hook is unchanged.
  - The docstring bound and the checklist sentence: not a loosening; the checklist now promises less.
  - The pin 120 to 127 and the 224 s growth row: not a loosening; both follow from added mutations.

## Not checked

- E on Linux, as root and on a loaded machine as such: Docker was not running and I did not start it. By reading, the new
  cases use no file mode, no clock and no letter case of the disk; the arming case creates no file under its names.
- E: the other 117 mutations were not run; only their anchors were checked.
- D: the way out was run through git's index. A checkout of such a name on a Mac disk was not tried.

VERDICT: NOT CONVERGED
