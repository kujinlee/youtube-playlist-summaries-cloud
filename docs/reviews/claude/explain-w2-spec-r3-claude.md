Reviewed head: d5d9f0d05aa425e57cbafa7a5eaa63388563ea90

# Explain wave 2 design spec — review round 3, Claude half

**Subject:** `docs/superpowers/specs/2026-12-02-explain-plugin-wave-2-design.md` at `d5d9f0d0` (range
`9bafaab2..d5d9f0d0`, the round-2 fold). Round 3 is the last before the cap. Brief:
`scratchpad/w2spec-r3-claude.md`. Adversarial mandate: refute the fold's FIXED claims and the new text.

## Findings

### H1 (High) — the verdict enumeration catches Claude review halves, so a wave-2 row can never grade `measured`, or a review run is counted twice

§7 item 3 (spec:322-326) enumerates the wave's Codex runs as `docs/reviews/verdicts/w2-*.verdict.json`, and item 4
(spec:327-336) treats each such file as a Codex run timed by P-T's `started_at`/`ended_at`. But that directory is not
Codex-only. `scripts/record-review-verdict.py` writes the Claude half's verdict to the same path
(`:424`, `verdict = f"docs/reviews/verdicts/{rid}.verdict.json"`), and 274 of the files there today are Claude
halves (`ls docs/reviews/verdicts | grep -c claude`). The two writers are told apart only by a field:
`explain-w1-s7-r3-claude.verdict.json` has `"tool": "record-review-verdict"`, `"writer": "claude"`;
`explain-w2-spec-r2-codex.verdict.json` has `"tool": "codex-review"`. The spec names neither field.

The house review-id grammar is `<subject>-r<N>-<writer>` with one subject for both halves, so once the Codex id
carries `w2-`, the Claude id carries it too. Each Claude review run is then enumerated twice: once by its
`.meta.json` (agent id) and once by its verdict file (review id). Item 4 then has three outcomes, all wrong:
- list only the agent id → the verdict file is "an enumerated `w2-` run with no spend-log line" → exit 1;
- list both → the run is counted twice, and the verdict line has no P-T times → `reconstructed`, so by item 4's last
  sentence the row cannot grade `measured`, for every wave that has a Claude review half (every wave, by process);
- worse, if P-T is implemented the obvious way: `record-review-verdict.py` IMPORTS `codex-review.verdict_record`
  (its `--help`: "the record is `codex-review.verdict_record` … all IMPORTED"). If P-T adds the two fields to that
  shared record, the Claude verdict gets `started_at`/`ended_at` spanning the *recorder's* few seconds, and the
  checker grades it `measured` at ~0 minutes. P-T's FAILS IF (spec:309-310) speaks only of "a verdict written by the
  changed wrapper" and does not exclude this.

This is a new defect introduced by the round-2 fold (P-T and the verdict enumeration are new at `d5d9f0d0`). Not a
BLOCKER — done item 9 does not require `measured` — but it defeats Q10-C's purpose. Fix is one clause: enumerate
and time only verdicts whose `tool` is `codex-review`; P-T's fields are written by `run_codex`'s caller, not by the
shared `verdict_record`, and P-T's FAILS IF adds "a `record-review-verdict` record carries either field".

### M2 (Medium) — a run id graded `measured` need not belong to the wave, and need not be listed once

Item 4 (spec:331-334) refuses a spend-log id only if it is "neither a `.meta.json` agent id nor a verdict file". Any
agent id in the project (1133 `.meta.json` today) passes, prefixed or not. So a line naming an unrelated run, or the
same run on two lines, is graded `measured` from a real harness record of the wrong thing. That is exactly the
"measured without a real record of this run" the brief asks about: the record is real, the attribution is not
checked. Fix: a listed id must be in item 3's enumeration or be marked `reconstructed` with a reason, and ids are
unique across the rows.

### M3 (Medium) — where a `reconstructed` run's minutes come from is unspecified

Item 4 (spec:335-336) says a row "says how many minutes of how many are `reconstructed`", and Q11-A sums minutes into
a ratio. A run with no harness record has no harness minutes; the only other number on its line is the coordinator's
typed `date` pair, which item 2 (spec:319-321) says is "never compared … and never gate[s] anything". Either the
typed numbers flow into the row and the ratio for reconstructed runs (then they do carry a measurement, contrary to
§7's premise at spec:286-287), or reconstructed runs contribute zero (then the ratio is biased low). The spec should
say which. This is not a third join (nothing is compared), so it is not the thrashing shape the coordinator named;
it is an unstated input.

### L4 (Low) — the tray's "sends no request" clause is satisfied by the page's own poller

Run (below): the generated page fetches `/_rev?p=…` and `/_stale?p=…` on its own. With `send` mutated to return at
its top, jsdom still recorded 6 requests after the click, none a POST. So done item 3's clause "clicking `#sendbtn`
sends no request" (spec:76) and `w2-tray-on-first-page`'s "the click sends no request" (spec:232) cannot fail on
that mutation as worded. The other clauses (`#sentnote`, the marker in `questions.md`) did go red, so the case
still kills the mutation; the clause should read "sends no `POST` to `/questions`".

### L5 (Low) — the `w2-` prefix is not the house naming, so the stated bound is the default case

Item 3's bound (spec:325-326) is honest, but this spec's own reviews are `explain-w2-spec-r*-*` and wave 1's are
`explain-w1-s7-…`; neither matches `w2-*`. 0 of 1133 `.meta.json` descriptions start `w2-` today. Following the
existing convention produces exactly the invisible runs the bound describes. Either glob `*w2-*` (with a stated
collision bound) or state the prefix rule where dispatch briefs are written.

## The brief's four questions

1. **Timing.** No comparison against typed numbers remains (items 2 and 6; the coordinator row is `estimated` and kept
   out of the ratio). Graded `measured` without a real record of *the run*: yes, via M2 and via H1's third case.
   The `w2-` enumeration misses unprefixed runs (stated) and over-catches Claude verdicts (H1, not stated). P-T's
   FAILS IF is falsifiable (a verdict lacking a field is observable; a self-test mutation is observable) but does
   not cover the shared-record leak (H1). H1 is caused by round 2's fold in the same component (§7), after round 2's
   finding was caused by round 1's fold: by `dev-process.md`'s arming condition that is two consecutive
   fold-caused rounds in one component. The coordinator should answer *thrashing or prose floor?* in the round
   document. My read: H1 is not join-shaped and is fixed by a field filter, not by redesign.
2. **Tray in jsdom: it runs.** The generated page's own `send` executed, POSTed to `/questions`, `#sentnote` read
   `✓ Sent…`, and the marker landed in the world's `questions.md`. The early-`return` mutation went red on
   `#sentnote` and `questions.md`. The fallback (spec:78-81) is honest but is not needed on this evidence.
3. **Round-2 FIXED dispositions.** H1 (typed lines carry nothing): fixed in text. H2 (P-T): fixed in text, with H1
   above as a new hole. M3 (one classification): fixed — item 4 and done item 9 agree. M4 (tray handler): fixed, and
   now run. M5 (template in the refusal): fixed at spec:89-90 and :220-222. M6 (subset): fixed; citations
   `check-shipping-sets.py:931`, `:1465-1474` and `shipping-sets.json:194`, `:196` read as quoted. L7: fixed.
4. **New text.** Code citations checked and true: `codex-review.py` `verdict_record` dict at `:853-867` (no
   timestamp), `run_codex` at `:1311`, the message-file unlink in the `finally` at `:1375-1378`; `ci.yml:379` is
   `npm ci`; `explainer-serve.py:171` is `QUESTIONS = ROOT / "questions.md"`; `seed-page.html:193` is the `LIVE`
   test; `package.json:57` is `jest-environment-jsdom`. Numbers: 7 session files, oldest 2026-11-02 — confirmed;
   1109/23 background/foreground — now 1110 background (this run), consistent.

## What I ran

| Command | rc | Result |
|---|---|---|
| `git archive HEAD \| tar -x` into a fresh `mktemp -d` under the scratchpad | 0 | copy at `d5d9f0d0` |
| `gen-backlog-page.py` there, `HOME`/`EXPLAINER_SERVE_ROOT` in the temp dir | 0 | page under `$HOME/explainers` (finding 4 reconfirmed), no tray, the "re-run with --source …seed-page.html" message |
| `brief-compose.py --content <page> --slug backlog-table --out <root>/backlog-table.html --source …seed-page.html` | 0 | "tray lifted from seed-page.html"; 1 `id="qbox"`, 1 `fetch('/questions'` |
| `explainer-serve.py` on port 7477, root = temp | 0 | `GET /backlog-table` 200 |
| `node r3-jsdom-tray.js <url> plain` (jsdom 26.1.0 from the main checkout, Node 20.18.2) | 0 | scripts ran in 2.7 s, 0 jsdom errors; POST `/questions` with the marker; `#sentnote` `✓ Sent…`; marker in `questions.md`: 1 |
| same, `earlyreturn` (send returns at its top) | 0 | 6 poller requests, no POST; `#sentnote` empty; marker in `questions.md`: 0 |
| `explainer-serve.py --stop` | 0 | stopped; port free |
| `cat` of a Claude and a Codex verdict json; `grep -c claude` over the verdicts dir; `record-review-verdict.py --help` | 0 | H1 evidence |
| `.meta.json` survey (`ls`/`grep` over `*/subagents/*.meta.json`) | 0 | 1133 files, all with `description`, 0 starting `w2-` |

## NOT RUN

- jsdom under Node 22 (CI's version) and inside the repository's jest config; run under Node 20 standalone.
- P-T itself (not built); whether a SendMessage-continued agent's transcript span includes idle time (would
  inflate a `measured` run; the process forbids reused agents, so not filed as a finding).
- The ~30-day retention (not verified, as the spec says).
- The spec's other sections outside the round-2 diff beyond spot checks.

VERDICT: NOT CONVERGED
