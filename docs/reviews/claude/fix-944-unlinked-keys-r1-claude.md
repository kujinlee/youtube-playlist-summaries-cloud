Reviewed head: bedd14179b4cab7746c7f8a1a463a796ae0376a5

# fix-944-unlinked-keys, review round 1, Claude half

Branch `fix-944-unlinked-keys` (commits de852c9d2, bedd14179) against `origin/master` (fork point 93a816ab9).
Subject: `scripts/check-unlinked-keys.py`, its manifest, `expected_mutations.py`, `sweep-growth.jsonl` (backlog #944).

## What was run, and what it showed

| Check | Result |
|---|---|
| `python3 scripts/check-unlinked-keys.py --self-test` (head) | 48/48 passed |
| R4-L1 mutation (`reverse=False`) on a scratch copy outside the repo, `--self-test` | 47/48; the one red case is exactly `R4-L1: of the ends past a tag, the longest is tried first` (got `#1`, `backlog #3`) |
| R4-M1 mutation (`own` sorted in with the rest) on a scratch copy, `--self-test` | 46/48; red: `R4-M1: once a digit precedes a tag that ends the block, ...` (got `#1`→`#123`, `PR #394`→`PR #3948`) and the older P6 case (`#12`→`#1234`). The `expect` names the R4-M1 case, which goes red. |
| Real tree, origin/master's script vs head's script (44 fragments) | byte-identical output, 1173 lines: the diff changes no behaviour |
| Real tree, head vs the R4-M1 mutant | exactly two lines differ: `2026-11-08-topic-ci-sweep-speed.fragment.html:389` `PR #394`→`PR #3948`, and `2026-11-08-topic-loosening-answer-binding.fragment.html:225` `PR #522`→`PR #5226`. Since that mutant tries every past-the-block end first, any `#1<font>23` shape in a fragment would also show here; none does, so the bound's "no such shape in the 44 fragments" holds |
| Real tree, head vs the R4-L1 mutant | identical (the ordering only matters on shapes no fragment holds) |
| `python3 scripts/check-sweep-growth.py --base origin/master` | rc 0; growth 2.0 s, allowance 2 s from one row |
| `python3 scripts/check-plan-code.py --anchors` | rc 0; every anchor resolves exactly once, 116 manifests, 8971 entries |
| `expected_mutations.py` count | 30, and the manifest holds 30 entries |
| bound (c) `&#10;`: `<p>x&#10;#12</p>` | reported `line 2`, source line 1: the bound is accurate. Fragments grepped case-insensitively for `&#0*10;`, `&#x0*a;`, `&NewLine;`, `&#0*13;`, `&#x0*d;`: no hit |
| bound (d) nested `<a>`: `<a href=x>a <a href=y>b</a> #12</a>` | no report (masked), where a browser closes the outer link at the inner `<a>` and shows `#12` unlinked: accurate. An HTMLParser walk of all 44 fragments finds no `<a>` opened inside an open `<a>` |

## Question 1: is there a correct reading of R4-M1 using what the code already has?

I tried to refute the builder's claim and could not. Two candidate discriminators, each with a counterexample:

- **Start tag vs end tag after the digit** ("continue across an opening tag, stop at a closing one"): `<p>#1<br>23</p>` is a
  line break (the reader sees `#1`), and `br` is deliberately not in `INLINE`, yet it is a start tag; the rule would
  report `#123`. Likewise `<li>#1<ul><li>2</li></ul></li>`. In the other direction, `<font>#1</font>23` is an END tag
  the reader reads straight through (`#123`). So the tag's open/close sense does not decide it.
- **The segment/joint structure**: `joints` records only that *some* rendered tag sat there, and `_Blocks._tag` knows
  only INLINE vs not-INLINE. `font` and `td` are both not-INLINE, so the parser holds no bit that separates them.
  Telling them apart needs a block list, which rule 1 forbids.

Keeping the behaviour, and keeping it as a declared bound, is therefore the right call: the bound costs a wrong
number on a shape no fragment holds, and the other order costs two wrong numbers on real rows (reproduced above).
The new docstring, however, does not describe the behaviour that was kept; see M1.

## Findings

### Medium

**M1 — the new docstring states a rule the code does not follow, and the R4-L1 case contradicts it.**
`scripts/check-unlinked-keys.py:37-39` (rule 2) and `:50-54` (the R4-M1 bound). Defect of THIS diff (both passages are
new). The comment at `:237-238` was already loose before this branch and says the same thing.

The bound says "digits after a tag that is not in `INLINE` are dropped once a digit came before it", and rule 2 says
"Once a digit precedes a tag that ends the block, the key ends at that tag". The code's actual rule is: **the `#`'s own
block is read first; if it yields a key, that is the key; only if it does not (no digit in that block after the `#`)
does the reading run on across ANY number of block ends within `KEY_REACH`, longest first.** Failing inputs, run on head:

| Input | Head reports | What the docstring predicts |
|---|---|---|
| `<p>#<font>1</font><font>2</font> x</p>` (the R4-L1 case itself) | `#12` | `#1`: a digit (`1`) precedes `</font><font>`, a not-INLINE tag, so `2` should be dropped |
| `<p>#<font>1</font><font>23</font></p>` | `#123` | `#1` |
| `<tr><td>#</td><td>1</td><td>2</td></tr>` | `#12` | `#1`; and this is the very "table cell's key would take the next cell's digits" reading the bound calls worse and says is avoided |
| `<p>#<b>1</b><font>2</font></p>` | `#1` | `#1` (consistent: here the digit is in the `#`'s own block, via the INLINE `b`) |

So the digit-before-the-tag condition is not what decides it; whether the digit is in the `#`'s own block is. A reader
of the docstring would predict `#1` for the R4-L1 case, whose expected value is `#12`.

**Fix (docs only, no behaviour change):** restate rule 2's sentence as, e.g., "The `#`'s own block is read first, and
wins whenever it yields a key, so once a digit sits in that block the key ends at the block's end (backlog #944). Only
when the block holds no digit after the `#` does the reading run on past it, through any further tags in reach,
longest first." Restate the bound as "digits after the tag that ends the `#`'s block are dropped once a digit came
before it IN that block", and add the converse as its own bound toward a wrong number: "a `#` that ends its block alone
takes digits from as many following blocks as fall in reach, so `<td>#</td><td>1</td><td>2</td>` is `#12`". Optionally
pin `<tr><td>#</td><td>1</td><td>2</td></tr>` → `#12` in the R4-L1 case so the stated converse has a witness. Correct
the `:237-238` comment the same way ("digits past a tag that ended the block are still read" is true only when the
block's own reading found none).

### Low

**L1 — bounds (c) and (d) name an observation, but nothing makes it.** `scripts/check-unlinked-keys.py:75-79`. Both bounds
are accurate (reproduced above) and each names its falsifier as a fragment shape, dated 2026-12-13. But backlog #944's
Fix said "(c) and (d) as stated bounds unless one turns up in a fragment", and no check reports one turning up: a new
fragment with `&#10;` before a key or a nested `<a>` would silently cost a line or a key. Not a defect of the diff's
logic; the stated bound is what the backlog asked for. **Fix (optional):** have `unlinked_keys` emit a `NOT JUDGED`-style
line, as it already does for `unclosed`, when the parser sees an `<a>` start tag while `self.links` is non-empty, which is
a one-line, report-only signal. The `&#10;` case is harmless enough to leave as prose. If neither is done, leave it.

**L2 — two corpus counts written into prose will go stale.** `:54` ("No `#1<font>23` shape is in the 44 fragments", no
date) and `:78` ("On 2026-12-13 ... the 44 fragments"). The `:78` one is dated; `:54` is not. **Fix:** date `:54`
("On 2026-12-13, ..."), as the neighbouring bounds do. Defect of this diff, cosmetic.

## Not findings (checked and refuted)

- The R4-L1 mutation is bound to the case it names: `reverse=False` reds exactly that case and no other.
- The R4-M1 mutation's `expect` names a case that goes red under it; it is also killed by the older P6 table case, as
  the sweep-growth row says ("already killed, unmanifested, by the P6 table case").
- The `PR #394` and `PR #522` rows the bound cites are real and read as the bound says under the other order.
- The sweep-growth row's 2 s equals `check-sweep-growth.py`'s own figure; the count 28 -> 30 equals the manifest.

No Blocking or High finding.

VERDICT: CONVERGED
