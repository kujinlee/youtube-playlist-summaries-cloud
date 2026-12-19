Reviewed head: a6b28f494e951648f9f96618fdfc8aaf0bdcdce8

# Round 3 — `explain-w2-s1` — Claude half — NOT CONVERGED

Subject: explain-plugin wave 2, slice S1 (plan `docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md`, Task 5).
Head reviewed: `a6b28f494` (the r2 fold, fe88367f6 + a6b28f494). Whole branch: `git diff origin/master...HEAD`.
REVIEW GAP: codex — alternation (round 3 is the Claude half).

Mandate: refute that the r2 fold is correct, on the edges of `--wave` and `step_runs`, and classify every finding
as fold-caused or pre-existing.

## Gates run (on the worktree, head a6b28f494)

| Check | Result |
|---|---|
| `python3 scripts/check-explain-waves.py --self-test` | 185/185, rc 0 |
| `python3 scripts/check-spend-log.py --self-test` | 41/41, rc 0 |
| `python3 scripts/check-plan-code.py --anchors .` | every anchor resolves once — 120 manifests, 9498 entries, rc 0 |
| `step_runs` against a real YAML parse (js-yaml from `node_modules`) of every workflow: every step whose `run` is a single-line string | `ci.yml` 137/137, `schema-gates.yml` 8/8, `strace-measure.yml` 5/5 — no step missed, none extra |
| The two `step_runs`/`BLOCK_KEY`/`pin_red` copies, docstrings removed | identical code |

## Job 1 — the r2 fixes on edges

**`--wave` (both modes, `run`/`accept_main` replaced by recorders): every edge HOLDS.**
`""`, `"+1"`, `"-1"`, `" 1"`, `"1 "`, `"1\n"`, `"0x1"`, `"1.0"`, `"١"`, `"٠١"`, `"¹"`, `"１"` → rc 2 "is not a
number", nothing run. `"0"`, `"00"` → rc 2 "no wave 0". `"1"`, `"01"`, `"001"` → wave 1 dispatched. 5,000 ones and
5,000 nines → rc 2 "no wave …", no traceback, under `--run` and `--acceptance`. `--wave` alone, `--wave 1`,
`--wave 1 --bogus` → usage, rc 2. `--run --wave 1` → rc 2 "needs --wave N first". The `re.fullmatch(r"[0-9]+")` is
ASCII-only and rejects a trailing newline (fullmatch, not `$`).

**`step_runs`: valid-YAML block scalars are skipped for `|-`, `>+`, `|2`, `| # note`, a blank line inside the block,
a comment line inside the block, a block ending at the same or a lower indent with the next `run:` still read, a
`run:` after a `with:` mapping holding a `script: |` block.** Inputs that read "wrong" but are invalid YAML (js-yaml
refuses them): content at the key's own column (`duplicated mapping key`), a less-indented comment followed by deeper
text (`bad indentation`). Those do not count.

## Findings

### Low

**L1 — a block-scalar header with trailing whitespace puts the block's column too far right, and its text is read
as a step: a false GREEN. FOLD-CAUSED (fe88367f6).**
`scripts/check-explain-waves.py:1515` and `scripts/check-spend-log.py:142`:

    block = len(line) - len(s)     # the key's own column: deeper lines are the scalar's text

`s` is `line.strip()` (dash removed), so trailing spaces on the header line are counted into the column. Failing
input: `"      - run: |  \n          run: X\n      - run: Y\n"` → `step_runs` returns `['X', 'Y']` (js-yaml: `run` is
the text `"run: X\n"`). Against the real `ci.yml`: replace the `check-spend-log.py --self-test` step with
`run: |   ` / `  echo hi` / `  run: python3 scripts/check-spend-log.py --self-test` — `pin_red` returns `None` in BOTH
scripts, though no step runs the command. This is exactly the class the r2 fold claims closed ("`run:` text inside
a block scalar never satisfies it"). Today no workflow line has trailing whitespace (`grep -c '[[:space:]]+$'` = 0
in all three), so no pin is false-green now; reaching it needs the real step removed AND the command moved into a
block whose header ends in spaces. Hence Low.
Fix (verified in scratch: the input above then yields `['Y']`, and all three real workflows still match js-yaml
exactly): `block = len(line.rstrip()) - len(s)` in both copies, plus the trailing-space header as a fourth form in
the r2 cases (`reformed(wf, cmd, 'run: "true"\nenv:\n  NOTE: |  \n    run: {}')`), and a mutation restoring
`len(line)`.

**L2 — the r2 fold's block-scalar recognizer is pinned by ONE mutation (the whole skip removed); five hand
mutations of its parts all survive. FOLD-CAUSED (fe88367f6 added the code; the cases cover only `key: |`).**
Applied one at a time in a scratch copy of the tree
(`/Users/kujinlee/.claude-tmp/claude-501/s/810838017353/scratchpad/w2s1r3/tree`), each `185/185 passed`:

| Mutation | Effect if shipped |
|---|---|
| M1 `[|>][0-9+-]*` → `[|>]` (no indentation/chomping indicators) | text in a `run: |-` / `>+` / `|2` block is read as a step |
| M2 `[|>]` → `[|]` | text in a folded `run: >` block is read as a step |
| M3 drop `not line.strip() or` | a blank line ends the block; text after it is read as a step |
| M4 `indent > block` → `indent >= block` | a same-column sibling after a block is skipped (false red only) |
| M5 drop `(?: +#.*)?` | text in a `run: | # note` block is read as a step |

All five are equivalent on today's three workflows (each mutant's `step_runs` equals the js-yaml truth), which is
why the real-`ci.yml` cases cannot kill them. M1, M2, M3 and M5 reopen the r2 false green on a form the docstring
says is handled ("any `key: |` or `key: >`"). Fix: one synthetic case per form (`|-`, `>`, a blank line inside the
block, `| # note`) asserting the embedded `run:` is not read, and a mutation per regex part; spend-log's copy the same.

**L3 — other block-scalar forms still yield a false green. PRE-EXISTING class (the reader never handled them);
the r2 docstring states the handled form, so this is a residual, not a regression.** Each confirmed against
js-yaml, which reads the embedded line as text:
- a sequence-entry block `args:` / `- |` / `run: X` → `['X']` (BLOCK_KEY needs a key);
- an anchored or tagged header `run: &a |` / `run: !!str |` → `['&a |', 'X']`;
- a quoted key holding a colon `"A:B": |` → `['X']`;
- a multi-line double-quoted value whose continuation line is `run: X`.
Fix: either state in the docstring that only `key: |`/`key: >` headers are recognised (and drop "fails CLOSED" as an
unqualified claim — these fail OPEN), or replace the line heuristics with a parser (js-yaml is already in
`node_modules`; PyYAML is not installed). File it; it is not reachable without a deliberate workflow edit.

### Info

**I1 — the `DRIVE` docstring names `check-explain-waves.py --acceptance` without `--wave N`.**
`scripts/check-explain-waves.py:794`. Generated text only; `main` refuses that command line. Pre-existing rename
residue.

**I2 — `no wave <digits>` echoes the whole argument.** A 5,000-digit `--wave` prints 5,000 digits to stderr. Correct
rc and wording; cosmetic. Fold-caused, harmless.

## Job 2 — thrashing

L1 and L2 are caused by the r2 fold's own code (fe88367f6, `step_runs`'s new block-scalar skip), in the component
the r2 coordinator named **ci-pin** — the same component r2's XL1 hit, which was itself caused by r1's fold
(c858b23ba). That is **two consecutive rounds whose findings came from the previous round's fix, in one
component: THRASHING** by `docs/review-method.md` → *The arming condition*. The arming condition does not weigh
severity, and both are Low. *Can a redesign remove it?* Yes: the whole recurring class is a hand-written YAML
reader. Pinning against a real parse (or narrowing the claim to "an exact `run: <cmd>` line not inside any deeper-
indented region, false greens possible in the listed forms") removes the class instead of patching the next form.
The `--wave` component's r2 fold (string compare, zero strip) is clean on every edge tried — no fold-caused finding
there.

## Counts

BLOCKER 0 · High 0 · Medium 0 · Low 3 (L1, L2 fold-caused; L3 pre-existing) · Info 2.

NOT CONVERGED: L1 is a confirmed false green in the r2 fold's own fix (its stated guarantee fails on one input),
and L2 shows the fix's parts are unpinned. Round 3 is the last bug hunt before §0 Q4c files findings unless a
BLOCKER; none of these is a BLOCKER.

## Loosening answers
LOOSENING-CHECK f7c12c05228e: not a loosening
LOOSENING-CHECK cb014445d04b: not a loosening
LOOSENING-CHECK df3d20a48071: not a loosening
LOOSENING-CHECK 829908dca418: not a loosening
LOOSENING-CHECK e8f04c99dacb: not a loosening
LOOSENING-CHECK 8dfb5c9334cd: not a loosening
LOOSENING-CHECK d5f7413a2b8f: not a loosening
LOOSENING-CHECK 9cc1c0cd5b65: not a loosening
LOOSENING-CHECK d1f3da981e8a: not a loosening
LOOSENING-CHECK 5d346eb71d2f: not a loosening
LOOSENING-CHECK 14805eb4c43f: not a loosening
LOOSENING-CHECK 50077267f7f5: not a loosening
LOOSENING-CHECK a218e3dce026: not a loosening
LOOSENING-CHECK 77eaaeed4abb: not a loosening
LOOSENING-CHECK abe8ba373a1a: not a loosening
LOOSENING-CHECK f98f9a708916: not a loosening

VERDICT: NOT CONVERGED
