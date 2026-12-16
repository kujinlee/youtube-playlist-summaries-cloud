Reviewed head: b038123bb964d63769978a6758c2f3b54206c165

# titles-s1 — round 1 — Claude half (backlog #967 S1, plan Tasks 1–3)

Reviewed range: `24f8c6c39..b038123bb` (branch `titles-s1-core`, 4 commits).

**Method.** I read the whole diff against the plan's Decisions, Global constraints, Review focus and
the S1 section (`docs/superpowers/plans/2026-12-15-transcript-titles.md`, lines 94–1030). I compared the
code with the plan's blocks line by line: the code under test is the plan's code verbatim. I also ran
these:

- `transcript_browser.py --self-test`: 79/79, 6.5 s real.
- `check-plan-code.py --self-test`: 658/658.
- `check-plan-code.py --anchors`: every anchor resolves once, 118 manifests.
- `check-sweep-growth.py --base origin/master`: 510.0 s, covered by the allowance; the fork point is
  `24f8c6c39`, which is `origin/master`.
- `sweep-costs.py --fit`: FITS, 7428 s against 7980 s.
- `check-fixture-variation.py`: OK.

Probes ran against copies and a fake binary under the scratchpad. No real model was called, no git
write was made, and no full mutation sweep was run. EXECUTED marks what was run. Everything else is
reasoning.

---

## M1 — Medium — any non-timeout exception from `communicate` leaves the child running and unreaped, and a lone surrogate in the transcript raises one every time

**Where:** `scripts/transcript_browser.py:439-444` (`call_model`: `Popen(..., text=True, ...)` and then
`p.communicate(prompt, timeout=timeout)`). Only `subprocess.TimeoutExpired` is handled. Every other
exception leaves `call_model` with the child still alive.

**Scenario (EXECUTED, fake binary):**

1. Transcripts are JSONL read with `json.loads` (`:248`). A `\ud83d` escape, for example an emoji
   split by a truncation upstream, becomes a lone surrogate in `sec["text"]` or in a reply.
2. `section_key` survives it, because it encodes with `"replace"`.
3. `title_prompt` carries the surrogate into `call_model`.
4. `Popen(text=True)` encodes stdin strictly, so `communicate` raises `UnicodeEncodeError`.

Probe output:

```
RAISED UnicodeEncodeError False        # not TitleFailed
child returncode after raise: [None]   # the child is still running, blocked on a stdin pipe never closed
```

**Consequences:**

- `title_sections.one` turns the error into the failure `error: UnicodeEncodeError`.
- Failures are not cached (Decision 9), so the section fails again on every Refresh for as long as it
  is in the window. It never gets a title, although nothing is wrong with the model.
- Each attempt leaves one `claude` process alive, waiting on stdin, until S2's group kill.
- The same path is taken by:
  - a `UnicodeDecodeError` on CLI output that is not UTF-8;
  - a `KeyboardInterrupt` or `SystemExit` landing in the call.
- "A timeout that bounds" holds only for the one exception type that is handled.

**Fix:**

1. Pass `encoding="utf-8", errors="replace"` to the `Popen` instead of bare `text=True`. That makes
   both directions total.
2. Make the kill-and-reap path run for ANY exception out of `communicate`, not only
   `TimeoutExpired`: `except BaseException: p.kill(); p.wait(KILL_DRAIN); p.stdout.close(); raise`.
   Keep the `TitleFailed("no answer …")` mapping for the timeout.
3. Add a case: a section whose text holds `"\ud83d"`, sent through the recording fake, gives a title
   (or a fixed-sentence `TitleFailed`), and the launched child has a `returncode`.

## L1 — Low — case 3.19's "in UTC" leg derives its expected value from the function under test, so a broken `_utc` passes

**Where:** `scripts/transcript_browser.py:1610`. The expected value is `_utc(s19[2]["t"])`, and the
code under test is `:548`, which calls `_utc`. The definition of `_utc` is at `:476`.

**Scenario (EXECUTED on a scratch copy, `TZ=America/Los_Angeles`):**

- I mutated `_utc` to `return t.isoformat(timespec="seconds")`, which writes local time with a local
  offset.
- 3.19 still passes, and so does every other titles case.
- The mutant and an unmutated copy each scored 71/79. The 8 reds are the same node/jsdom cases in
  both, CANNOT RUN outside the repository.

The case claims "each new entry's `last` is its section's start, in UTC", but it compares the code's
output with itself. Manifest mutation 11 edits the call site, so it cannot see this. S2's `load_titles`
refuses a non-UTC `last`, so the defect would surface later as every entry being "unreadable". The
assertion that is meant to own the property does not hold it.

**Fix:** expect an independent literal. Give the section an explicit offset, for example
`{**s19[2], "t": dt.datetime(2026, 1, 2, 12, 2, tzinfo=dt.timezone(dt.timedelta(hours=-5)))}`,
and expect `"2026-01-02T17:02:00+00:00"`. Alternatively, assert
`dt.datetime.fromisoformat(last).utcoffset() == dt.timedelta(0)` and that it equals the start as an
instant. Add the `_utc`-body mutation to the manifest.

## L2 — Low — the prompt's own template, echoed back, is accepted and cached as a title

**Where:** `scripts/transcript_browser.py:397` (`parse_title_reply`) and `TITLE_ASK`, which shows
the model the literal `{"title": "...", "gist": "..."}`.

**Scenario (EXECUTED):** `parse_title_reply('{"title": "...", "gist": "..."}')` returns
`('...', '...')`.

A small model that answers with the template, which is a known failure shape for "answer with this
JSON", gets `...` filed as the title. Successes ARE cached, and the key never changes while the
section does not, so the section shows `...` for as long as it is in the window, with no failure mark
and no retry. This is the Review-focus-2 class: "never the reply's prose as a title". The bound
"a section CAN make its own title say anything" does not cover it, because here the section did
nothing.

**Fix:** in `parse_title_reply`, refuse a title or gist with no letter or digit, for example
`not any(ch.isalnum() for ch in title)`. Raise `TitleFailed("the reply's title or gist was blank")`
for it. Add `'{"title": "...", "gist": "..."}'` to case 1.7's list.

## L3 — Low — a reply that WAS produced is reported as "no answer in 45 s" when a grandchild keeps stdout open

**Where:** `:444`. `communicate` waits for EOF on stdout, not for the child to exit.

**Scenario (reasoned):**

1. `claude` prints its result and exits.
2. Something it started, such as a user-level hook (Decision 4 says these are not excluded), inherited
   stdout and is still alive.
3. `communicate` blocks until the timeout.
4. `p.kill()` then hits a process that has already exited. That is harmless, since `send_signal`
   polls first.
5. The call is reported as `TitleFailed("no answer in 45 s")`, though a reply was produced, and it is
   retried on every Refresh.

The pass's time bound holds. The page's stated reason is wrong.

**Fix:** optional. If `p.poll()` is not None when the timeout fires, say a different fixed sentence,
for example "the call exited but its output stayed open". If not fixed, state it as a BOUND.

## Info

- **I1 — the four stated divergences.** All four are acceptable.
  - (1) Task 1's red was a NameError that crashed the suite. That is still a red suite, rc ≠ 0. The
    plan's "raise inside the suite" was imprecise, and nothing depends on it.
  - (2) Mutation 11's fixed `-08:00` is right and NEEDED. The plan's "local time" mutant survives on
    UTC CI, because `astimezone()` gives `+00:00` there, the same string `_utc` writes. (But see L1:
    the case still cannot see a broken `_utc`.)
  - (3) The fixture-variation re-pin to the 30 derived keys plus the 2 exemptions is green. The
    builder's `needs_title.sec` reason, one call site seen as one argument name, describes the guard
    better than the plan's wording.
  - (4) The arithmetic checks: (2+70)×9 − (2+44)×3 = 648 − 138 = 510, which equals
    `check-sweep-growth`'s own figure. The 79-case suite ran in 6.5 s here, consistent with the
    5.88 s median ×1.44 → 9 s. S2 will need a re-price, because the plan measures 31–33 s for its
    121 cases.
- **I2 — the report's `pending` counts different things in two places.**
  - `title_sections` returns `pending = len(queue)`, which counts KEYS (`:553`).
  - `title_states` returns pending SECTIONS.
  - The two differ whenever twins are pending, as in 3.4's shape with `max_calls=0`.
  - The plan's header reads `title_states`' counts. Make sure S2 shows that one, not the report's.
- **I3 — comments that point forward to S2.** `TITLE_PASS_LIMIT`'s comment (`:472`) and
  `title_sections`' docstring name `run_pass`, which does not exist until S2. That is harmless, but a
  reader of S1 alone finds no such function.
- **I4 — what was checked and found sound.** I checked these and found no defect:
  - the fail-stop arithmetic of 3.13: the barrier of 6 forces exactly 4 + 6 starts;
  - the deadline check, 3.8;
  - the ordering by kind and then newest;
  - filing by key when calls finish out of order, 3.1;
  - one call per twin key, 3.4;
  - the 2.7 refusal: each mutant can reach only the recording fake;
  - 2.3's assertion that the call is reaped (`-SIGKILL` on the launched object);
  - the key's inputs: no time, no session, no tool output.

---

## Verdict

One Medium (M1: a non-timeout exception escapes `call_model` without kill or reap, and the input that
triggers it is reachable from ordinary transcripts) and three Lows. Each has a concrete fix and a case
that can go red.

VERDICT: NOT CONVERGED
