Reviewed head: d0a2492bc4e0e286f27d5f22427819c3e73a4e48

# plan-967-titles — round 1 — Claude half

Reviewed: `docs/superpowers/plans/2026-12-15-transcript-titles.md` at `d0a2492bc` (branch `plan-967-titles`),
against backlog #967, `scripts/transcript_browser.py`, its manifest, `scripts/explainer-serve.py`,
`scripts/ask_answerer.py`. Coordinator decisions folded in as instructed: Q1 keep the order; Q2 titling OFF by default
in other installs, opt-in here.

Method: `git archive HEAD` into a scratch root (`<scratchpad>/review-967-claude/`, its own `git init`, `node_modules`
symlinked read-only). A script assembled the plan's fenced blocks and listed edits for Tasks 1..N, and each cumulative
copy was run. 30 mutations were applied by hand to the Task-5 copy, each followed by a full suite run. Nothing ran in
the worktree. No model was called. One fake `claude` on `PATH` stood in for the real one. EXECUTED marks a result that
was run. Everything else is reasoning.

**Baseline (EXECUTED):** 48/48 at base. With the plan's code: Task 1 57/57, Task 2 64/64, Task 3 76/76, Task 4 86/86
and Task 5 94/94 (cases 4.8–4.10 and the jsdom case 5.8 included). Every task's count matches the plan's arithmetic.

---

## H1 — HIGH — the mutation named for case 2.7 runs the REAL `claude` (Task 2, Step 5; Decision 1; Global "No case calls a model")

**Scenario (EXECUTED).** The mutation is "the suite's refusal of an outside binary is removed". Under it, case 2.7 calls
`call_model("p", binary="claude")`, and `Popen` resolves `claude` through `PATH`. I put a recording fake first on
`PATH` and ran the mutant. The fake was invoked with the full slim argv and the stdin `p`, and 2.7 went red with
`got 'fake'`. Without the fake, that is the owner's real `~/.local/bin/claude`. The plan says to see every mutation RED
by hand first, and its local runs use `check-plan-code --mutate --only scripts/transcript_browser.py`, so every
implementer and every local sweep starts the real CLI. `fixture_git.isolated()` gives the child an empty `HOME`, but
on macOS the CLI's credentials may sit in the Keychain, so this may be a real (small) spend. In CI no `claude` exists,
so the mutant is red for another reason (FileNotFoundError). The guard's own falsifier is the one path that reaches
the provider.

**Fix.** Case 2.7 passes a fake that lives OUTSIDE the suite's directory: a second `tempfile.mkdtemp()` that is not
under `td`, holding a recording script. The case asserts BOTH that the refusal was raised AND that the fake's marker
file is absent. The mutant then runs a fake and goes red on the marker. A bare name must never be the case's input.

## H2 — HIGH — "a GET that must build the first page starts NO call" is untested: its named mutation SURVIVES (Task 4, case 4.10; Decision 7)

**Scenario (EXECUTED).** The mutation is "`page_response` builds with `title_rounds=1`" (planned for 4.10). Result:
**94/94 green**. Case 4.8's GET finds a page that `build(3)` already wrote, so it builds nothing. By the time 4.10
deletes the page, the 4.8/4.9 Refreshes have cached every section of `_world`'s one titled section, so a GET build
with `title_rounds=1` has nothing to call. The property the row cares most about (a GET is not the owner's press) has
no case that can fail.

**Fix.** Before 4.10's GET-build, give that GET an UNCACHED due section. Either append a new session record to
`proj`, or delete `titles.json` and keep the page deleted. Then assert `len(seen4) - before == 0` AND that the built
page shows `· not yet titled`. Re-run the mutation and see it red.

## H3 — HIGH — Q2 (default OFF elsewhere) has no mechanism, and the page text is false whenever titling is off (Decisions 7, 8; Task 4 `title_all`, Task 5 `titles_line`)

**Scenario.** There are three parts.
1. **No opt-in path.** The plan's only switch is `TRANSCRIPTS_TITLES=off`. Q2 needs the opposite default plus an
   opt-in "by environment or config" for this repository. The server's registration file is a closed key set
   (`explainer-serve.py:451`, `set(data) <= {"runner", "transcripts"}`), and the plan says `explainer-serve.py` is NOT
   edited, so a config key there is refused. Nothing in the plan says where this repo's opt-in lives or who sets it at
   server start.
2. **False header (EXECUTED).** With titling off, `titles_line` prints
   `0 titled · 0 new · 5 not yet titled — Refresh titles up to 60 more · ⚠ titles are switched off`. It promises a
   Refresh that will never title. The `off` note is also only added when `rounds > 0`
   (`if rounds > 0 and os.environ…`). A page built by a GET under `off` therefore carries the promise and no off note
   at all.
3. **Noise by default.** Under Q2's default-off, every due section in every other install shows the
   `· not yet titled` mark. That is hundreds a week by the plan's own counts, permanently.

**Fix.** Make the switch tri-state (unset or `off` = off; `on` = on). Pick a concrete opt-in for this repo. Either use
an environment variable set wherever the owner's server is started (name that place in the plan), or use a file
`transcript_browser.py` itself reads (for example under `.claude/`). Compute the note regardless of `rounds`. When
titling is off, render due sections WITHOUT the pending mark. The header then says "titles off — set X to turn on" and
never "Refresh titles more". Invert case 4.4 (unset → no call) and add an opt-in case. Every existing refresh case
needs the opt-in set in the suite.

## M1 — MEDIUM — a section with a blank message gets a BLANK title in the `failed` and `pending` states (Task 5 `section_head`; row FAILS IF; case 5.6)

**Scenario (EXECUTED).** For `_sec("   ", "fixture reply")` with `sum` = failed, `section_head` returns `('', ' ·
⚠ title FAILED (no answer in 45 s) — showing the message')`. The fold line has an empty title, and the mark claims a
message is shown when none is. The pending state behaves the same way. `sections()` can produce this: a `mid-turn`
uses `str(attachment.get("prompt", ""))`, and an `event` is tag-stripped with `re.sub(r"<[^>]+>", " ", c)`, which
leaves only whitespace for a tags-only message. Any such section with a reply is `needs_title` → True. Case 5.6 claims
"no fold has a blank title, in any of the four states", but every one of its fixtures has non-blank text. This is the
row's third FAILS IF.

**Fix.** Give `section_head` a non-blank fallback, for example `(no message text — <kind>)`, when the clipped text is
blank. Add a 5.6 fixture with a blank message in the failed and pending states, plus a mutation removing the fallback.

## M2 — MEDIUM — two planned mutations CRASH the suite instead of printing their named case red (Tasks 4 and 5, Step 5)

**Scenario (EXECUTED).**
- "`title_all` never calls `save_titles`" (4.1): 4.1 prints red, then case 4.2's argument
  `(tp.parent / ".gitignore").read_text(...)` raises `FileNotFoundError` and the suite dies with no summary line.
- "a titled section's message is shown only when longer than 160 characters" (5.2): 5.2's argument
  `folds[0].index('class="prompt"')` raises `ValueError: substring not found`, so the suite dies before 5.2 prints.

`check-plan-code.py` counts a red run WITHOUT a summary line as not a kill (`:3079`, `:3093`, and the note at
`:1750`). Both entries will be refused or reported as unattributed.

**Fix.** Guard the case expressions so they cannot raise. For 4.2, use
`(tp.parent / ".gitignore").is_file() and ….read_text(...)`. For 5.2, use `.find()` with an explicit `-1` check, or
wrap in `attempt`. Then see both mutants print the named case red with a summary line.

## M3 — MEDIUM — the message cap (1,500 characters) is untested, and an uncapped message breaks the reply squeeze (Task 1 `model_input`; Decision 3; case 1.3)

**Scenario (EXECUTED).** The mutation `msg = sec["text"].strip()` (no squeeze) gives **94/94 green**. Case 1.3 uses a
4,000-character message, so the total still fits `TITLE_INPUT_CAP + 200`. With the measured largest message (17,837
characters), an uncapped message makes `room` negative. `_squeeze(rep, -11837, -5919)` then returns slices that drop
the reply END, which is the very part Decision 3 keeps. No case would notice.

**Fix.** Add a case with a message over `TITLE_INPUT_CAP` (for example 18,000 characters with HEAD and TAIL markers)
and a reply carrying a TAIL marker. Assert that the message part is at most `TITLE_PROMPT_CAP` plus the marker, that
both message markers are kept, and that the reply TAIL is present. Add the no-squeeze mutation against it.

## M4 — MEDIUM — the delivered file turns `check-fixture-variation.py` (a CI step, `ci.yml:864`) RED; the plan never names it (all tasks, Step 4 "rc 0")

**Scenario (EXECUTED** on the Task-5 copy). rc 1 with 10 `transcript_browser.py` findings, each a parameter passed one
value at every call site:
- `call_model.model`
- `needs_title.sec`
- `render.built`, `render.days`, `render.marked`, `render.skipped`
- `save_titles.at`, `save_titles.cache`, `save_titles.path`
- `title_prompt.sec`

The script's pinned key list (`check-fixture-variation.py:706`, 7 keys today) also does not hold the new functions.

**Fix.** Add this gate to every task's Step 4. Vary each parameter in a case that names what the second value decides,
or exempt it with a reason (`call_model.model` is a fair exemption). Re-pin the key list in the commit that creates the
functions.

## L1 — LOW — Task 4 unbinds a SECOND existing mutation the plan does not name (Global constraints, "The existing mutation that anchors on the title line moves")

**EXECUTED:** `check-plan-code.py --anchors` on the Task-5 copy reports 2 problems. One is the title-escape mutation
the plan does name. The other is *"a good refresh does not clear the failure"*, whose anchor `info = build(days)\n
STATE["error"] = None` Task 4 changes to `build(days, title_rounds=1)`. The per-task `--anchors` run would catch it,
but the plan should list the re-bind. I also checked the title-escape mutation after re-binding it to
`section_head`'s clipped line: it is still killed by the existing "render: the owner's text is ESCAPED" case and 6
others (EXECUTED).

## L2 — LOW — case 2.3 cannot tell a process-GROUP kill from killing the child alone (Task 2; Review focus 3)

**EXECUTED:** the mutation `os.killpg(p.pid, SIGKILL)` → `p.kill()` gives 94/94 green. The fake never forks, so
"killed with its process group" has no witness. The real CLI is a node process that can have children.
**Fix:** the slow fake starts a grandchild (`subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])`)
and records both pids. 2.3 asserts both are dead.

## L3 — LOW — the suite cost claim is wrong: +4.9 s, not "at most ~3 s" (Global constraints, "The suite stays fast")

**EXECUTED** (`/usr/bin/time -p`): base 1.74 s, after Task 2 5.11 s, after Task 5 6.58–6.60 s. Every one of 74
mutants re-runs the whole suite, so this script's sweep cost roughly triples. The hand-timed `3 s` entry in
`scripts/sweep-costs.json` also goes stale. Task 6 Step 4 appends to `sweep-growth.jsonl`. It should also correct
that figure and state the measured per-run time. Most of Task 2's +3.4 s is the timeout case and the seven
fake-process starts. Consider one fake that branches on an argument.

## L4 — LOW — the time bound holds, but case 3.12 and the live gate state it wrongly (Decision 5; case 3.12; Task 6 Step 2)

The worst case of a Refresh is load + sections (3.6 s measured for 7 days; more for 30) + the 90 s deadline + a 45 s
call + `_kill_group`'s `communicate(timeout=5)` + render + write. That is roughly 145–165 s. It is under
`BUILD_WAIT = 240`, so the bound HOLDS. The gaps:
- Case 3.12 asserts only `90 + 45 < 240`. Better is `TITLE_DEADLINE + TITLE_CALL_TIMEOUT + 5 + <load allowance> <
  BUILD_WAIT`.
- Task 6's FAILS IF "the Refresh takes longer than 135 s" uses the PASS bound for a whole Refresh, so a correct build
  can fail the live gate.
- `ThreadingHTTPServer` (`explainer-serve.py:4082`) means a long Refresh blocks no other route. Good.

## L5 — LOW — an interrupted pass loses every title it paid for and can orphan calls (Decision 10; Task 4 `title_all`)

The cache is saved only after a pass. If the server stops (or the CLI is interrupted) mid-pass, all titles made so far
are lost (up to 60 calls). The children were started with `start_new_session=True`, so they survive the parent. Once
the parent is gone, nothing enforces their 45 s timeout. **Fix:** save in a `finally` around the pass (the cache dict
is only ever added to under the lock). Or save every N results. State the orphan bound in BOUNDS.

## L6 — LOW — measured-claim inconsistencies (measurement table; Self-review)

- The table says "46 of 46 of the plan's cases pass". The self-review says cases 4.8–4.10 and 5.8 were NOT run, and it
  counts "11 of 11" for Task 4, which has 10 cases. My run passes all 94, so the outcome holds; the plan's account of
  what was run does not.
- "a missing or logged-out `claude` fails 5 times, not 60" understates. With 6 workers, up to `TITLE_FAIL_STOP +
  TITLE_WORKERS - 1 = 10` calls can be in flight or failed before the stop is seen.

## L7 — LOW — the shipped set's inventory claim becomes false (Decision 12; not in any task)

`docs/marketplace/inventory.json` grades `transcript_browser.py` "C2 pass: no service; it runs git and node". After
this plan it starts the `claude` CLI and spends the user's allowance (opt-in under Q2). The grade text should be
updated in Task 6. The closure check was not run (NOT RUN, below).

---

## Checked and holding (EXECUTED unless noted)

- **The cache key.** Each of these mutations is killed by its named case: replies left out (1.1, 1.4, 3.3), the time
  in the hash (1.1, 3.4), the prompt built from `secs[0]` (3.1 plus 5 others), a cached key queued anyway (3.2, 4.1,
  4.7, 4.9, 4.10). An unchanged section is not re-sent. A title comes only from its own key's text. A grown section is
  re-titled exactly once. Twins share a title by design.
- **Bounds and order.** The mutations removing `max_calls`, the kind sort, `TITLE_FAIL_STOP` or the deadline, and the
  one caching a failure, are each killed by their case.
- **The call cannot act.** `--tools`, `--setting-sources`, `--strict-mcp-config`, `--disable-slash-commands`,
  `--exclude-dynamic-system-prompt-sections` and `--no-session-persistence` all exist in `claude --help`.
  `--max-turns` is not listed in help (a hidden flag; the plan measured it accepted). The prompt goes on stdin, the
  cwd is an empty temporary directory outside the repo, and stderr is discarded.
- **Untrusted output.** The title, the gist and the gist-via-`md()` mutations are each killed by 5.2 and 5.8
  (jsdom). The `why` and `note` are not escaped-tested (those mutations survive), but both are code-made strings.
  Not a finding.
- **Privacy.** Every fixture is synthetic. Titles go only through `write_private`. Failure reasons carry no prompt or
  result text (2.6). Task 6 records counts only.

## NOT RUN

- The mutation harness itself (`check-plan-code.py --mutate`). The 30 mutations were hand-applied with a full-suite
  run each instead.
- `check-selftest-counts.py`: started, then stopped because it runs every suite.
- The shipping-set closure check: my invocation was refused as `CANNOT RUN`.
- `explainer-serve.py --self-test`.
- Any real model call, by instruction. Title quality and 6-at-a-time behaviour remain unmeasured, as the plan says.

VERDICT: NOT CONVERGED
