Reviewed head: 992fdb542dae1cb3cbe6ed354f3eea6bd3a30d5b

# Explain wave 1, plan Task 3 (registration, backlog #762), review r1, Claude half

Subject: branch `explain-w1-s3-registration`, `git diff origin/master...HEAD`, HEAD `992fdb54`.
Brief: adversarial, refute that the build is correct and complete.

## What was run (all at HEAD 992fdb54, this worktree)

| Check | Result |
|---|---|
| `python3 scripts/explainer-serve.py --self-test` | rc 0, `self-test: 395/395 passed`, 110 s locally; 0 `NameError`/`Traceback` in output (behaviour 13a holds) |
| `python3 scripts/regen-pages.py --self-test` | rc 0, `128/128 self-test cases passed` |
| `python3 scripts/check-shipping-sets.py --self-test` / `--map` / `--closure` | rc 0, 202/202; 0 gaps; 0 gaps |
| `python3 scripts/check-explain-wave1.py --run` | every target in CI's `--require` is MET; NOT MET only `closure-generator`, `closure-runner`, `generator-suite-without-hook`, `server-suite-wave1-only` (Tasks 4/5, as planned); NOT RUN `hook-suite-without-hook` (Task 5) |
| The 11 new or re-bound mutations (9 new, 2 re-anchored onto `PAGE_RUNNER`), each applied to its own `git archive HEAD scripts` copy in scratch, its script's suite run | all 11: anchor found exactly once, suite rc 1, `[FAIL] <expect>` of the named case present |
| A probe of `register_pages` over 22 constructed registrations and runners (temp dirs), plus 2 through a real `start` on a free port | findings M1, L1 to L4 below |

The sweep-growth row's arithmetic is the faithful one: 7 × 55 s + 2 × 11.7 s = 408.4 → 409 s. The
`expected_mutations.py` pins (164 → 171, 61 → 63) equal the manifest's added entries. The edge re-pin 373 → 369 is
reproduced by `check-shipping-sets --self-test` passing at HEAD; it is a re-count, not a loosening (see L5 for the
comment's attribution only).

## Findings

### M1 (Medium): a deeply nested registration or runner crashes `start` with a traceback, rc 1, instead of the trust rule's rc 2 `FAIL:` line

`scripts/explainer-serve.py`, `register_pages` (the `json.loads` `except (OSError, UnicodeDecodeError, ValueError)`)
and `_runner_tables` (the `ast.parse` `except (SyntaxError, ValueError)`).

`json.loads` raises `RecursionError` on deep nesting and `ast.parse` raises `MemoryError` ("Parser stack
overflowed") on deep unary chains; neither is caught, and `start` catches only `BadRegistration`. Constructed and run
through a real `start` (temp tree, free port):

- `scripts/explainer-pages.json` = `"[" * 200000 + "]" * 200000` → **rc 1**, a `Traceback`, last line
  `RecursionError: Stack overflow ... while decoding a JSON array`.
- registration `{"runner": "r.py"}`, `r.py` = `EXPLAINER_PAGE_RUNNER = True\nREGENERABLE = ` + `"-" * 200000` + `1` →
  **rc 1**, a `Traceback`, `MemoryError: Parser stack overflowed - Python source too complex to parse`.

Review Focus 1 and behaviour 7 state the contract as "start refuses, rc 2, one `FAIL:` line naming
`scripts/explainer-pages.json`; no traceback". rc 1 is also the server's "a fork whose child never answered" code, so
the failure is misattributed. Fix: catch `RecursionError` and `MemoryError` at both parse sites and raise `_bad(...)`,
with a case per site (the `literal_eval` site already catches both, which is why a deep *literal* is refused cleanly
— the probe confirms it).

### L1 (Low): the trust rule accepts a `REGEN_TIMEOUTS` value the server cannot use, and every Refresh of that key then raises

`scripts/explainer-serve.py`, `_runner_tables` (the `REGEN_TIMEOUTS` loop: `isinstance(secs, (int, float)) ... and
secs > 0`) and `Handler._regenerate` (`lock.acquire(timeout=limit)`).

`REGEN_TIMEOUTS = {'a': 1e999}` (a literal that evaluates to `inf`) registers (probe: `OK ... {'a': inf}`), and so does
any finite value past `time_t` such as `1e12`. `threading.Lock().acquire(timeout=inf)` and `acquire(timeout=1e12)` both
raise `OverflowError: timestamp out of range for platform time_t` (measured, even on a free lock). `do_POST` does not
catch it, so the press gets no response and a traceback lands in the server's log. Before this task the table was the
server's own literal, so no such value could arrive; now the rule that admits a runner's table is the only check.
Fix: bound the value (e.g. `0 < secs <= REGEN_TIMEOUT` or a stated ceiling) and add it to behaviour 10's triggers.

### L2 (Low): "`scripts/<value>` is a regular file" is checked through symlinks, so a runner outside `scripts/` registers and is then executed

`scripts/explainer-serve.py`, `register_pages` (`runner.is_file()`) and `_regenerate` (`(PAGE_RUNNER.parent /
script).is_file()`).

Probe: `scripts/r.py` a symlink to `<tmp>/outside.py` holding a valid runner → registers (`OK r.py`); a Refresh then
runs `python3 scripts/r.py`, i.e. the outside file. The registration and `scripts/` are install content, so this is
not an escalation, but the plan's clause says a regular file in `scripts/` and the brief asks whether anything reads
outside `scripts/`: it does. Fix if wanted: `not runner.is_symlink()` (or `resolve().parent == scripts.resolve()`),
same for the generator check.

### L3 (Low): `PAGE_SOURCES` is accepted with keys outside `REGENERABLE` and with absolute or `..` paths

`scripts/explainer-serve.py`, `_runner_tables` (the `PAGE_SOURCES` loop checks only types).

Probe: `PAGE_SOURCES = {'zz': []}` and `{'a': ['/etc/passwd', '../../../x']}` both register. `/_stale` then stats
paths outside the repository (mtime only, no content). The "keyed by the same keys as `REGENERABLE`" invariant the
runner's comment cites is enforced only by the server suite's case over the REAL table, not by the trust rule for a
registered one. Fix: require `set(sources) <= set(table)` and repo-relative paths without `..`.

### L4 (Low): the server reads only the LAST plain module-level assignment, so a runner can hold a different table at run time than the one registered

`scripts/explainer-serve.py`, `_runner_tables` (only `ast.Assign` with one `Name` target is collected).

Probe: a valid runner followed by `REGENERABLE['b'] = '../evil.py'` registers with `{'a': 'g.py'}`; the runner's own
`regenerable()` would then return two keys. Nothing reaches the argv from this (the server passes only a key it
holds, and the runner re-checks), so the impact is the two tables disagreeing, not an escape. `check-retired-references`
already refuses a page table changed by subscript in this repository (its case `F1h`), so the residual is another
install's runner. Fix if wanted: refuse when any module-level statement other than the one plain assignment
targets `REGENERABLE`, `PAGE_SOURCES`, `REGEN_TIMEOUTS` or the marker.

### L5 (Low): the edge re-pin's comment attributes the gained edge to the wrong table

`scripts/check-shipping-sets.py`, `_self_test_body`, the 369 / `4a7406c0fa5d71d7` comment (and commit `992fdb54`'s
subject) say `regen-pages.py -> gen-features-page.py` is gained because "its own literal PAGE_SOURCES now names it".
`PAGE_SOURCES` names `docs/features.md`, not the script; the edge comes from `name_tables` reading the new literal
`REGENERABLE` (`"features": "gen-features-page.py"`). `origin/master`'s `regen-pages.py` already named the other three
generators in its suite's table (`table = {...}` in its self-test), which is why only this one is gained. The count and
hash are right; the recorded reason is not.

### L6 (Low): a stale pointer to the moved table

`.claude/hooks/regen-features-page.sh`, the header comment: "`PAGE_SOURCES["features"]` in
`scripts/explainer-serve.py` deliberately stays TWO WHOLE FILES". After this task that literal is in
`scripts/regen-pages.py`; the server's is empty until registration. A reader following it finds `{}`.

### L7 (Low): the sweep price is stale for the whole server manifest, not only for this row

`scripts/sweep-costs.json` prices `scripts/explainer-serve.py` at 55 s per mutation, from a hand timing at 343 cases
/ 80 s locally. At HEAD the suite is 395 cases and took 110 s locally (this run, machine otherwise lightly loaded):
the new cases start about 24 real servers (20 in the four behaviour 7-10 `start` cases, 2 each for behaviours 11 and 12). The 409 s row is the faithful arithmetic at the recorded price, so
this is not a loosening; but all 171 entries now cost more than the gate believes, which is what made PR #651's shard
run out of its time budget before. Worth a re-price note for the owner of `sweep-costs.json`.

### L8 (Low): behaviour 5's case is named by no mutation

Plan Task 3 Step 5 lists "the request's `page` passed through unchecked" (behaviour 5's stated red-turning mutation).
The only entry with that edit is the pre-existing "the allow-list resolves the caller's own string as the script",
whose `expect` is `/regenerate refuses a real script NAME that is not an allow-list KEY`, not the behaviour 5 case. The
mutation is witnessed, so the guard holds; but the plan names behaviour 5 as its witness and no manifest entry
records that the behaviour 5 case goes red under it. Fix: add the behaviour 5 case's name to that entry's `expect`
list.

### L9 (Low, Task 4 is scheduled to remove it): the suite's top-level `register_pages()` reports a refused real registration as a traceback

`scripts/explainer-serve.py`, `_self_test_body`: `register_pages()` is called bare, so a bad
`scripts/explainer-pages.json` in this repository ends the suite with a `BadRegistration` traceback and no
`N/M ... passed` summary line, rather than a `[FAIL]` line the mutation harness can parse. The comment says "a refused
one is the suite's red", which is true in rc only. Task 4 replaces the call (`_fixture_registration`), so this is
recorded, not owed here.

## Questions the brief asked, answered

- **Can a registration make the server execute code?** Not at registration: every probe, including a runner that
  writes a sentinel, left no mark; the runner is read with `ast`, never imported. At Refresh time only the registered
  runner runs, with `--page <key>`; a symlinked runner is L2.
- **Partial tables?** No: every check precedes the first `clear()`/`update()`; a refused registration leaves the
  tables as they were (by reading the code: the first `clear()` follows the last `_bad`; not separately probed).
- **Traceback instead of refusal?** Yes, M1.
- **`_regenerate`'s three states** match the plan's table exactly (400 body verbatim; 404 first line verbatim; argv
  exactly four elements). A key outside the table cannot reach the 404 branch or the runner: `REGENERABLE.get` comes
  first, and the generator name is a validated bare `*.py`, so `PAGE_RUNNER.parent / script` stays in `scripts/`.
- **Snapshot contract:** `start` registers once before the fork; behaviour 12a/12b pass against a real server, and
  `stop`/`status` never read the file (behaviour 11 and the `stop` mutation, killed).
- **Anything Task 3 leaves broken that Task 4 does not fix:** M1, L1 to L3 and L6 are not in Task 4's file list or
  behaviours.

VERDICT: NOT CONVERGED
