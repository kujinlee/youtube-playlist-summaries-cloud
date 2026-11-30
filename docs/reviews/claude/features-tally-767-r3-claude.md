Reviewed head: f0dc1e9a17293df12ec6e033118b14739b0db584
REVIEW GAP: codex — alternation

# PR #667 (backlog #767) — round 3, Claude half

Subject: commit f0dc1e9a, `scripts/gen-features-page.py` (the G7 double-count case asserts the G7 sum refusal's opening;
`sections()` skips a `group_tree` group with no heading node and no entries).

## What was run

| Check | Result |
|---|---|
| `python3 scripts/gen-features-page.py --self-test` (worktree, HEAD f0dc1e9a) | rc=0, 76/76 cases passed |
| `python3 scripts/check-plan-code.py --mutate . --only scripts/gen-features-page.py` on a `git archive HEAD` copy (own `git init`, `node_modules` symlinked) | rc=0: 93 mutations, 93 killed, 93 attributed to the case each names, 0 survivors (a diagnostic slice, not the gate) |
| Random fuzz of `group_tree` (20,000 random node lists: levels 2–5, three trunk names, parents drawn from earlier slugs, `None` and a missing slug) | 47,334 groups, 0 with no heading node and no entries |

## Can `group_tree` produce a headless, empty group on real input?

No. I tried to construct one and could not. A group is appended to `trunks` in exactly two places
(`scripts/gen-features-page.py`, `group_tree`):
- `if n.level == 2:` appends `[n.trunk, n, []]`, so the group has a heading node;
- the parentless branch appends `[n.trunk, None, []]`, and the next statement, `here = trunks[-1][2]`,
  sets `here` to that same list, and `here.append((n, kids))` follows unconditionally. A headless group is
  never left empty.

The fuzz agrees (0 of 47,334). So the new clause `if t is not None or es` is false only under a mutant, such as
the S1 r3 orphan mutant (`continue` in place of `here = trunks[-1][2]`) or the older `here = ... if n.level == 3
else []` mutant. On real input it drops nothing a reader or the tally could see. Under a mutant it drops an
empty group with no cards, which the tally would only have shown as a row of 0s. The trunks loop still gives
every trunk that holds no node its own `(name, None, [])` row. So the filter cannot hide a node; it can only
stop a crash that hid the case the mutant names.

## The strengthened G7 case

`g7_refusal` has three exits: None, the tally line (`"REFUSED — G7, the page-top tally ..."`, taken only when
`total == want`), and the sum line (`"REFUSED — G7: the cards' primary open-gap counts sum to {total}, but the
backlog has {want} "`). The mutant `if not unread and total == want:` → `if not unread:` sends the
double-counted page (total 3, want 2) down the tally exit. The old assertion (`startswith("REFUSED")`, "3", "2")
accepted the tally line. The new prefix does not, so the mutant now dies on the case it names (confirmed by the
sweep: 93/93 attributed). The unmutated build still returns the sum line for `_double()` and None for the
correct render (the fourth tuple element), so the case passes when it should.

## Findings

**Low 1 — the new filter is pinned only through another mutant's attribution, with no case of its own.**
Failure scenario: someone later "simplifies" `sections()` by deleting `if t is not None or es`, because no real
input reaches it (it is dead on real input, as shown above). Every self-test case still passes. The only
signal is that the S1 r3 orphan mutant crashes again and its kill becomes unattributable, which shows up only
in a mutation sweep (nightly or when the diff selects this manifest), not in `--self-test`. Possible fixes: a
one-line comment at the clause saying it exists so a parentless-node regression fails the orphan case instead
of an `IndexError`, or a direct `sections()` case fed a hand-built headless empty group. Not blocking: the
behaviour is correct and the sweep does catch the deletion.

**Low 2 — the expected text copies 90 characters of the refusal's wording.** Failure scenario: a legitimate
rewording of the sum line (for example "open-gap counts add up to") turns the case red even though behaviour is
unchanged. It fails closed (loudly red, never silently green), so it is cheap to fix when it happens. A less
brittle form that still separates the two exits would assert `"sum to 3" in s and "page-top tally" not in s`,
or compare against a shared prefix constant. Optional.

No Blocking, High or Medium findings. No other mutation in `scripts/mutations/gen-features-page.json` survives
or is killed by a case other than the one it names (93/93 attributed on a HEAD copy).

VERDICT: CONVERGED
