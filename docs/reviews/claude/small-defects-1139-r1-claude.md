Reviewed head: dfe007e98822ebd69d61065b66764e9337133006

"Old" is 1d64b83fa, "new" is the reviewed head. Both were loaded side by side from `git archive` copies and asked
through `hook()` with a scratch repository as home and every `gh` call failing, so an override shows as admit and its
absence as deny.

## Findings

### CL1-1 — BLOCKER (by the brief's rule; reachable only through hook JSON that cannot be read)
**Place:** `scripts/ci-capacity.py`, `_hook_input` (`re.sub(r"\\[nt]", r"\g<0> ", text)`) with `_OVERRIDE_AT`.
**Claims refuted:** A ("nothing admitted now and refused there") and C ("`\\n` makes no harmful difference").
The space added after `\n` and `\t` ends an assignment's value inside `_OVERRIDE_AT`. So the override's text INSIDE a value
now matches as a prefix, and the bare start behind it is admitted. Truncated JSON, each beginning `{"tool_input": {"command": "`:

| command text in the JSON | old | new |
|---|---|---|
| `A=x\\nALLOW_CI_OVER_CAPACITY=1 gh pr create` | deny | **admit** |
| `A=x\\tALLOW_CI_OVER_CAPACITY=1 gh pr create` | deny | **admit** |
| `A='x\nALLOW_CI_OVER_CAPACITY=1 ' gh pr create` | deny | **admit** |
| `A='x\tALLOW_CI_OVER_CAPACITY=1 ' gh pr create` | deny | **admit** |
| `gh pr create` (control) | deny | deny |

bash run on the first and third with a stub `gh` prints `ran gh pr create | override=[]`: the override is not set for the
start. The same commands in whole JSON are denied by both versions. A random search (256,308 texts) found the same shape 5 times
and no other newly admitted shape. The harness sends whole JSON, so no person is known to meet this.
**Smallest fix:** let an assignment's value stop at the escape too: in `_OVERRIDE_AT`, `[^\s;&|()]*` becomes
`(?:(?!\\[nt])[^\s;&|()])*`. Tried: all four are deny again, and `ALLOW…=1 gh pr create` and `A=1 ALLOW…=1 gh pr create`
are still admitted. Add the first and third to the unread-JSON case, with a mutation.

### CL1-2 — MAJOR: from 2027-01-14 23:30 UTC, R2-2 no longer sees the hook it exists to catch
**Place:** `scripts/check-stalled-work.py`, R2-2 and its comment "a hook that gives each call a fresh deadline starts all 64";
the manifest entry `R2-2: each git call gets a FRESH budget`.
The 64 tips are dated `NOW - 9 h` with `NOW = 1_800_000_000`, which is 2027-01-14 23:00 UTC: still in the FUTURE today.
The hook uses the real clock, so today no tip is stale and only `git log` runs. Once the tips are 30 min old
(`STALL_MIN_S`), each also goes to `merged_tip`, whose `b.call("git merge-base", …)` uses the shared deadline even in the
broken hook. That raises at 3 s and cancels the rest.

Full self-test of a copy with the mutation applied:
- tips dated as today: the mutation is killed (64 of 64 started in a rebuild of the case).
- tips dated `time.time() - 9 h`: **385/385 passed**. The mutation survives; 15 to 21 of 64 started in the rebuild.

So the nightly sweep will report this mutation as surviving in about two weeks. The old case has the same expiry (old + mutation +
aged tips: 385/385), so this change did not introduce it. But it rewrote the case, re-bound the mutation to it, and
the claim "starts all 64" is true only until that date.
**Smallest fix:** make the count independent of the calendar: date the tips from the real clock and FRESH, inside
`STALL_MIN_S` (e.g. `time.time() - 60`), so `merged_tip` is never reached; correct the comment.

### CL1-3 — MINOR: a hook that runs past its deadline, or returns long after it, is no longer caught, and the text does not say so
**Place:** the same case, now named "the hook starts no more calls past its 3 s deadline".
Full self-tests of broken copies:

| broken hook | old suite | new suite |
|---|---|---|
| one shared deadline, but twice as long as asked (calls start until 6 s) | RED at R2-2 | **385/385 passed** |
| sleeps 12 s after the deadline before it returns | RED at R2-2 | **385/385 passed** (run alone, load 5) |

The first contradicts the case's own name: about 25 to 31 of 64 calls start, well past 3 s, and the case is green. An
earlier run of the second under load 38 went red, but at F4 (which call the message names), not at R2-2.
Also, with `git log` calls that cost 3.5 s (a very slow machine), the fresh-deadline hook started only 9 or 10 of 64 and the
case was green, so "caught also on a busy machine" has a limit.
**Smallest fix:** say in the comment that a late return and a longer shared deadline are not caught here, and
name the case for what it holds ("does not start all 64"); or add a pure case that `Budget(s).end - monotonic()` is about `s`.

### CL1-4 — MINOR: `_OVERRIDE_AT` is quadratic on one input (claim D), as it was before
`"command":"A=` repeated: 0.74 s at 25,000 characters, 3.0 s at 50,000, **12.0 s at 100,000** (old `search`: 12.6 s). Each
`"command":"` is a start, and each value runs to the end of the text. Fifteen other hostile shapes took 0.011 s or less at 100,000.
It fails closed: with a 2 s limit and 299,000 characters, `hook` answered deny at 2.0 s. Not a regression.
**Smallest fix:** none needed; if wanted, take the JSON alternative once only, or state the bound.

### CL1-5 — MINOR: the refusal's advice is wrong where only a read lacks the override
**Place:** `_answer_of`, "prefix ALLOW_CI_OVER_CAPACITY=1 to every start to proceed".
With `_starts` made to raise, `ALLOW_CI_OVER_CAPACITY=1 gh pr create && gh pr view 7` is refused with that sentence, although
every start has it. What is missing is one on the read.
**Smallest fix:** "to every `gh` and `git push` command, reads too" when the starts are unknown.

### CL1-6 — MINOR: the BOUND in `hook()` lists too few separators
It names a word in quoted text "behind a `;` or a newline". Where the text cannot be parsed, a word behind `(`, `)`, `|`, `&` or
a backquote counts too: with `_parse` made to raise, `ALLOW_CI_OVER_CAPACITY=1 gh pr create --body "see (gh) x"` is
admitted by old and refused by new.
**Smallest fix:** "behind a separator (`;`, `|`, `&`, a bracket, a backquote or a newline)".

## Held

- **A, apart from CL1-1.** For whole JSON the new answer can only be stricter: `all` over a non-empty list implies `any`, and
  `_text_override` can be true only if the old pattern matched. 47 commands (continuation, quotes, here-documents, substitutions,
  `env`/`sudo`/`xargs`, assignment before, override twice, tab, brackets, `if`, comments), each with `_starts`, `_parse` and
  `_parsed_starts` made to raise, plus about 64,000 random ones: none admitted now and refused before.
  `ALLOW…=1 gh pr view 7; echo push … | while read a; do git $a; done` is still admitted on a parser crash, as the normal path admits it
  in both versions: a word built at run time, the stated best-effort bound.
- **B.** The same 47 and about 64,000 random commands with nothing made to raise: 0 answers differ. The only new refusals
  need a parser crash or unread JSON, and are those of the BOUND plus CL1-6.
- **C, apart from CL1-1.** In 256,308 texts no start that old saw is hidden by the added space.
- **E.** All ten entries (seven new, two changed in `ci-capacity.json`, one in `check-stalled-work.json`) died with their named
  case red. Case 15f reaches the last net: replacing only that net's answer turns it red. `check-plan-code.py --anchors .`:
  every anchor resolves once, 126 manifests.
- **F, in part.** The right hook started 0 to 14 of 64 in ten runs at load 63 to 122, never 64. The record is an
  append of two bytes per call; the broken hook's 64 calls over 8 workers were all recorded.
- **G.** `ci-capacity.py --self-test` 1177/1177; `check-stalled-work.py --self-test` 385/385; the manifest holds 527 and the pin says
  527; 7 x 115 s = 805 s, and `check-sweep-growth.py` says "covered by the allowance". Row 1139 matches the code except that CL1-1
  was opened on the way; row 1104's "that one is still red" holds only until the date in CL1-2.
- **H, by place.**
  - `_override`, any to all, and the non-empty test: not a loosening.
  - `_text_override` in place of the bare search: not a loosening.
  - `_OVERRIDE_AT`, the longer match: not a loosening by itself (the match is only taken out of the text).
  - `_hook_input`, the added space: more starts seen, but **a loosening** together with the pattern (CL1-1).
  - `_answer_of`, the message: not a loosening (text only; see CL1-5).
  - `hook()`, unread JSON to `_text_override`: not a loosening apart from CL1-1.
  - `check-stalled-work.py` R2-2, clock to count: **a loosening** of that self-test (CL1-3); the hook itself is unchanged.
  - The two changed mutations of `ci-capacity.json`, the pin, the growth row: not a loosening.

## Not checked

- E: whether each case can be green for another reason was judged from its mutation, not by a second independent break per case.
- F: the counts in row 1104 (20 runs beside each load, 11 runs of the broken hook) were not repeated.
- G: no per-mutation time was measured; 115 s is the price in `scripts/sweep-costs.json`.
- The rest of the 527 and 290 mutations were not run, only their anchors.

VERDICT: NOT CONVERGED
