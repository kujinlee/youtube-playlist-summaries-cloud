Reviewed head: 9899fb93f9abd888a78acd86fb33d10d86d22901

# fix-1016-t15-residuals — round 6, Claude half (adversarial)

Scope: commits 66ee4543d (three suite defects in `scripts/check-explain-waves.py`'s own runner) and 7e43bea39
(the sweep-growth row). This is a capped round: only a BLOCKER gets fixed, everything else is filed.

Ran: `python3 scripts/check-explain-waves.py --self-test` at the reviewed head. Result: `307/307 self-test cases
passed`, rc 0, 72 s. Then I made a copy of the tree with `git archive HEAD` into a scratch directory outside the
repository, applied the new manifest entry's edit by hand (the runner's `print` back to `{got!r} want {want!r}`), ran
the self-test there, and applied `check-plan-code.parse_fail_names`'s rule (`l.strip()[7:].rsplit(": got ", 1)[0].strip()`,
`scripts/check-plan-code.py:4417`) to its output.

## Findings

### C6-1 — BLOCKER — the new mutation is killed but cannot be attributed to its case, so it reads "caught by something else" (the class this commit fixes)

`scripts/check-explain-waves.py:4484-4496` (`got_attributes` and its case), together with the manifest entry
"PR #795 CI: the runner prints its got and want with the got-delimiter intact again".

The probe case returns the LIST of parsed names and compares it to `["a: b"]`. Under the mutant the inner line does not
parse back, so the outer case goes red as intended. But its `got` is that list, and the list holds the delimiter. The
outer `[FAIL]` line is printed by the same **mutated** runner, so nothing escapes it. Measured mutant output: exactly one
`[FAIL]` line, `306/307`:

```
[FAIL] a red case whose got and want carry the got-delimiter (a captured suite's own [FAIL] line) still parses back to its case name — PR #795 CI, backlog #1016 r3 CL-1's mutation read as 'caught by something else': got ["a: b: got ['[FAIL] x: got 1'] want ['[FAIL] y"] want ['a: b']
```

`parse_fail_names` cuts at the LAST `": got "`, which is the one inside `x: got 1`. It returns:

```
a red case whose … read as 'caught by something else': got ["a: b: got ['[FAIL] x
```

That does not equal the entry's `expect`. Attribution matches exact names (`scripts/check-plan-code.py:4131`,
`w == f`), so the entry reaches the `unnamed` branch: "`expect` … matched 0 red case(s) — it was caught by something
else". `ok = False`. The suite really kills the mutant, but the sweep reports it unattributed and the shard goes red,
just as r3 CL-1's mutation did before this fix. The mutant switches off the very escape the case would need in order to
be read.

The existing backlog #798 probe avoids this on purpose: "Compared to True; no case name holds the delimiter"
(`:4476`).

**Proposed fix:** make the probe's got a value with no delimiter in it. For example, `got_attributes` returns
`[...] == ["a: b"]` and the case wants `True`, or the case wraps it as `lambda: got_attributes() == ["a: b"]`. Under the
mutant the outer line then reads `got False want True`, which parses back to the case name exactly. Re-run the mutant the
same way to confirm. No change to the count pin (still 244); the entry's `expect` is unchanged.

Not verified through `check-plan-code.py --mutate . --only check-explain-waves.py` itself, because that runs all 244
entries at about 72 s each, far over the 270 s bound. The parse rule I applied is the harness's own one-liner, quoted
above, and the matching rule is its exact-equality line.

### C6-2 — MINOR — a leftover in-tree directory is still possible on SIGKILL, though it can no longer turn a control red

`scripts/check-explain-waves.py:4275-4282`. Under a mutant that skips the in-repository refusal, `accept_wave2(inside)`
builds its world under `scripts/never-made-by-wave-2-<pid>-<hex>`. The `finally` removes it. It cannot run if the mutant
process is SIGKILLed (a harness timeout) between creating the world and the `finally`. `ignore_errors=True` also drops a
failed removal without a word. Because the name is unique per run, a leftover no longer collides with the next run's
`inside.exists()`, so the original defect (the re-control going red) is closed. What can remain is an untracked
directory in `scripts/` of a mutant tree. I found no suite that globs directories under `scripts/` (checks list
`scripts/*.py`), so this is litter, not a false result. **Proposed fix (file it):** put `inside` under a `tempfile`
directory that is itself inside REPO. Or keep the unique name and report a removal that failed rather than ignore it.

### C6-3 — MINOR — the sweep-growth row's `subject` differs from its siblings'

`scripts/sweep-growth.jsonl` (last row): `"subject": "explain-w2-t15"`. The three rows before it for the same work say
`"fix-1016-t15-residuals"`. `check-sweep-growth.py` accepts any non-empty subject (`:241`), so no gate is affected. Only
grouping by subject would split this work in two. **Proposed fix (file it):** use `fix-1016-t15-residuals`.

### Probes that did NOT refute the fixes

- **Can the escape change how a legitimate case name parses?** No. `_unparsed` applies only to got and want; `name` is
  printed raw. After the replacement, no `": got "` can survive in a repr: `str.replace` is non-overlapping, and each
  replacement leaves `:got`, whose `got` follows a colon, not a space. So no new `": got "` can form across a boundary
  either. The runner's own `": got "` is therefore always the LAST one, even when a case name itself contains one.
- **Does catching broadly swallow a real failure as a pass?** No. In `interrupted_with_note` (`:4187-4194`) an escape
  sets `rc` to the string `"ESCAPED <class>"`, which can never equal the wanted `2`, so the case goes red with a name. The
  pattern is the same as the sibling `seam()` at `:5037-5041`. A genuine operator Ctrl-C during this one case is now
  recorded red and the suite continues. That is acceptable for a test and is not a pass.
- **Can the temp path collide?** pid plus 32 random bits, under `scripts/`. It cannot name a tracked file, and the
  `rmtree` is confined to that one generated name.

## Verdict

C6-1 is a BLOCKER under this round's own definition. A mutant the suite really kills is reported unattributed ("caught
by something else"), which makes the sweep shard red. It is the same misattribution these commits set out to remove, and
the case added to witness the fix reintroduces it in its own report. The fix is one line and clearly specified.

## What I could NOT verify

- I did not run the full harness (`check-plan-code.py --mutate . --only check-explain-waves.py`): 244 entries at about
  72 s each is far over the 270 s bound. C6-1 rests on running the mutant by hand in a copy of the tree and applying
  `parse_fail_names`'s quoted rule and the exact-match attribution line. It does not rest on the harness's printed
  verdict.
- I did not re-run the two other previously red entries (behaviour 10's re-control, the CX-2 KeyboardInterrupt entry)
  under their mutants. Their fixes are judged from the code only.
- The SIGKILL leftover in C6-2 is reasoned, not reproduced.

VERDICT: NOT CONVERGED
