Reviewed head: 1919c0131c66d0fed3a0f659499fa1610777c8f4

(branch fix-1021-verify-split; latest fold ea0515920..1919c0131; whole diff origin/master...HEAD)

# fix-1021 r4 — Claude half (THE CAPPED ROUND: findings below BLOCKER are FILED)

Mandate: REFUTE. Find a `.github/workflows/ci.yml` text that EVERY reader accepts — `gates-for-pr.split_problems`
(with `aggregate_problems` and `workflow_problems` inside it), `check-plan-code.anchors_ci_problems`,
`compaction-state.ci_runs_real_time` — and that makes the required `verify` pass while a half failed or did not
run, or makes `gates-for-pr.py --results` report success in that situation.

Method: every variant is a mutated COPY of the live ci.yml, built in memory by a harness under the session
scratchpad (`r4/h.py`, `b1.py`..`b4.py`). The harness calls the three pure readers on the text, and calls
`results_main` on a temporary root whose `.github/workflows/ci.yml` holds the variant — so `--results` reads the
FILE through `Path.read_text()`, exactly as CI does. The worktree's ci.yml was never edited. Where the claim is about
what GitHub would parse, PyYAML 6.0.5 (its pure `SafeLoader` and the libyaml `CSafeLoader`, installed into scratch)
is the stand-in, and that stand-in is named as such below.

## Findings

### C4-1 — BLOCKER — a Unicode line break (U+2028, U+2029 or U+0085) hides a `shell: true {0}` on the results step from every reader

- **Where:** `scripts/gates-for-pr.py:180` `allow_level` and `:269` `workflow_problems` split on `"\n"` only;
  `:371` `results_main` reads the file with `Path.read_text()`, whose universal-newline mode turns `\r` and `\r\n`
  into `\n` but leaves U+0085 NEL, U+2028 LS and U+2029 PS untouched. YAML parsers in the libyaml family treat all
  three as line breaks. The edit goes at `.github/workflows/ci.yml:1289` (the results step) or `:1280` (the
  aggregate's `runs-on:`).
- **Text A** (the results step's `name:` line; ` ` is ONE character, invisible in most editors):

  ```
        - name: Every half of verify succeeded         shell: true {0}
  ```

  | reader | answer |
  |---|---|
  | `split_problems` | `[]` — ACCEPT |
  | `anchors_ci_problems` | `[]` — ACCEPT |
  | `ci_runs_real_time` | `None` — ACCEPT |
  | `--results` (file read, both halves `success`) | rc 0 |
  | PyYAML `SafeLoader` and `CSafeLoader` | the results step is `{'name': 'Every half of verify succeeded', 'shell': 'true {0}', 'env': {...}, 'run': 'python3 scripts/gates-for-pr.py --results'}` |

  The same answers hold for U+2029 and U+0085 (all three were run).
- **Text B** (a job-level key smuggled after a value that no reader compares):

  ```
      runs-on: ubuntu-latest     defaults:       run:         shell: true {0}
  ```

  `split_problems []`, `anchors_ci_problems []`, `ci_runs_real_time None`, `--results` rc 0. PyYAML reads the
  aggregate job's keys as `['defaults', 'if', 'needs', 'runs-on', 'steps', 'timeout-minutes']` with
  `defaults = {'run': {'shell': 'true {0}'}}`.
- **Why it is a BLOCKER:** with `shell: true {0}` the runner executes `true <script-file>`; the step exits 0 without
  running `--results`, so the aggregate `verify` is green whatever `needs` holds. When the same variant is run
  locally with `verify-1 = failure`, `--results` returns rc 1, but only because locally the script runs. On GitHub the
  script never runs. This is the r1 C1-M2 hole again, reached through a line break the readers do not model.
  The split made it new: master's `verify` had no single step that decides the required check on its own.
- **What was refused, so the class is exactly this:** a lone `\r` (`read_text()` normalises it, so `--results`
  refuses: *"the aggregate's results step carries `shell: true {0}`, outside its allow-list"*), whole-file CRLF, a
  BOM, and Text B placed after `if: always()` (the `if` value is compared). `ci_runs_real_time` uses `splitlines()`,
  which DOES split on U+2028, yet it accepts both texts, because it hands the aggregate to `aggregate_problems`
  over `job_blocks` (which splits on `"\n"`).
- **Proposed fix (one place, every reader inherits it):** in `workflow_problems`, which `split_problems` and
  through it `anchors_ci_problems` call, and which `ci_runs_real_time` calls directly, refuse the whole file as
  UNREADABLE when it contains any character that `str.splitlines()` treats as a line boundary other than `\n`:
  `\r \x0b \x0c \x1c \x1d \x1e \x85    `. Test for "`ci_text.splitlines()` differs from
  `ci_text.split('\n')` once a trailing newline is accounted for", not a hand-written list, so the set cannot drift.
  Add a case per character on the results step's `name:` line and on the aggregate's `runs-on:` line, with the live
  file as the adjacent negative, plus a mutation that drops the check.

### C4-2 — MAJOR (exists on master; FILE) — `--results` holds a half's job keys to a DENY-list read by a plain-key regex, so a quoted `"continue-on-error": true` passes it

- **Where:** `scripts/gates-for-pr.py:104` `HALF_REFUSED_KEYS` and `:320-322`, read through `job_keys` (`:151`,
  regex `^    ([A-Za-z_][\w-]*):`). This is the deny-list shape that r1 (aggregate) and r3 (top level) replaced.
- **Text** (after `verify-2:` / `runs-on: ubuntu-latest`): `    "continue-on-error": true`

  `split_problems []`, `--results` rc 0, `ci_runs_real_time None`; `anchors_ci_problems` REFUSES (*"UNREADABLE: the
  `verify-2` job itself carries `"continue-on-error": true`"*). `    defaults:\n      run:\n        shell: true {0}`
  on a half gives the same split: split and `--results` accept, anchors refuses.
- **Why it is below BLOCKER:** one reader refuses it. But that reader runs as a STEP INSIDE `verify-2`, so on GitHub
  the job-level `continue-on-error` (or the half's `defaults` shell) also masks the anchors check's own failure. This
  is the r3 R3-1 shape, rated MAJOR then. Master has the same exposure: its `verify` with a quoted
  `continue-on-error` is refused only by the anchors step inside it.
- **Proposed fix:** in `split_problems`, hold each half's job level to an allow-list through `allow_level`
  (`ANCHORS_JOB_KEYS`, i.e. `runs-on`, `timeout-minutes`, `steps`, imported rather than copied), so the check that
  runs in the aggregate refuses what today only a half-internal step refuses.

### C4-3 — MAJOR (exists on master; FILE) — a second job whose `name:` is `verify` passes every reader

- **Where:** no reader looks at any job's `name:` value. `scripts/gates-for-pr.py:269` `workflow_problems` counts
  job IDS only.
- **Text** (a new job anywhere under `jobs:`):

  ```
    shadow:
      name: verify
      runs-on: ubuntu-latest
      steps:
        - run: true
  ```

  On the branch: `split_problems []`, `anchors_ci_problems []`, `ci_runs_real_time None`, `--results` rc 0. On
  `origin/master` 122b38170, the same insertion: `anchors_ci_problems []`, `ci_runs_real_time None`.
- **Why it matters:** a check run takes its name from the job's `name:`, so two check runs called `verify` report on
  the commit. Which of the two branch protection reads is GitHub's behaviour, NOT VERIFIED here. If it reads the most
  recent, a shadow job with `needs: [verify]` and `if: always()` finishes last and wins.
- **Proposed fix:** in `workflow_problems`, refuse any job other than the aggregate whose `name:` (plain or quoted)
  equals `verify`, or any job whose `name:` is a `verify-*` half id. Better still, refuse any job-level `name:` equal
  to a required context, with the list read from `check-merge-ready`'s required set if one exists.

### C4-4 — MINOR (FILE) — `needs: verify-1, verify-2` (no brackets) is read as two halves, while YAML reads one string

- **Where:** `scripts/gates-for-pr.py:170-171`, where `(m.group(1) if m else needs).split(",")` accepts the bare
  form.
- **Text:** `    needs: verify-1, verify-2`. All four answers: ACCEPT (`--results` rc 0 with both halves `success`).
- **Why only MINOR:** GitHub reads the value as the single job id `"verify-1, verify-2"`, which does not exist, so
  the workflow is invalid and `verify` never reports. That fails safe (the PR is blocked), but the reader states a
  shape GitHub does not see.
- **Proposed fix:** accept a bare value only when it is ONE job id with no comma, and otherwise require `[...]`.

### C4-5 — NIT (FILE) — the aggregate's `timeout-minutes:` value is never read

- **Where:** `scripts/gates-for-pr.py:197-201`, where `allow_level` checks only the key and an unreadable prefix of
  the value.
- **Text:** `    timeout-minutes: 0` on the aggregate. All four answers: ACCEPT.
- **Why only NIT:** a bad value makes the aggregate time out or invalidates the workflow. Both are red or absent,
  never green.
- **Proposed fix:** require `timeout-minutes` to be all digits and between 1 and 30.

### C4-6 — NIT (FILE) — "every `verify-*` job is in `needs:`" is case-sensitive

- **Where:** `scripts/gates-for-pr.py:306-307` (`j.startswith(f"{CI_JOB}-")`).
- **Text:** an extra job `Verify-2:` beside the real halves. All four answers: ACCEPT.
- **Why only NIT:** the extra job carries no gate the halves need. Whether GitHub treats `Verify-2` and `verify-2` as
  one id (and rejects the file) is NOT VERIFIED.

### Held — tried and refused by at least `--results` (and in most cases by all three readers)

Run on the aggregate unless noted:
- block scalars `run: |`, `run: >`, `if: >`;
- a flow-mapping results step;
- `steps: &s`;
- a `<<:` merge key;
- `#` inside the run value;
- a duplicate `run:` or `if:`;
- job-level `continue-on-error`, `strategy.matrix` and `env: PATH`;
- step-level `if`, `shell` and `working-directory`;
- an extra `PYTHONSTARTUP` in env;
- `needs` as a block list;
- `needs: [verify-1]`;
- Cyrillic lookalike keys (`ѕhell`, `іf`);
- tab-indented keys;
- a results step at a deeper dash indent;
- `with: ref:` on checkout;
- `actions/checkout@main`;
- top-level `env:` and `run-name:`;
- a lone CR before `defaults:` or `continue-on-error:`.

Benign accepts (GitHub parses the same thing the readers read): trailing whitespace, a tab after the colon, and `#`
inside a quoted name.

`--results` over NEEDS (`results_problems`):
- a half `cancelled`, `skipped`, `failure` or missing, `Success` in the wrong case, a non-dict half, `{}`, `null`,
  `[]`, unset, and an extra `verify-3` key: each gives a problem.
- `results_main` with `verify-2 cancelled` and with `verify-1 skipped`: rc 1.
- One accepted input cannot come from GitHub: a JSON object with a duplicate key where the last value is `success`.
  `toJSON` cannot emit it.

### Gates (head 1919c0131, worktree)

| gate | result |
|---|---|
| `python3 scripts/gates-for-pr.py --self-test` | 79/79, rc 0 |
| `python3 scripts/compaction-state.py --self-test` | 136/136, rc 0 |
| `python3 scripts/check-plan-code.py --anchors .` | rc 0 — 122 manifests, 9791 entries, every anchor resolves once |

### Hand-kills (a `git archive 1919c0131` copy under the scratchpad, outside the repo)

| mutation (r3) | control | mutant |
|---|---|---|
| compaction-state: `allow = _gates().workflow_problems(ci_text) + ...` → `allow = _gates().aggregate_problems(` | 136/136, rc 0 | 135/136, rc 1; the failing case is `⭐ #1021 r3 R3-1: ...and the WORKFLOW's top level held to gates-for-pr's allow-list` |
| gates-for-pr: `_PLAIN_KEY.match(ln[ind:].rstrip())` → `_PLAIN_KEY.match(s)` | 79/79, rc 0 | 77/79, rc 1; the named case `a top-level key indented by a TAB -> UNREADABLE` fails |

## Verdict

**NOT CONVERGED** — C4-1 is a BLOCKER: one invisible character in ci.yml lets the aggregate `verify` go green without
running `--results`, and every reader accepts the file. C4-2 to C4-6 are below BLOCKER and are FILED under the round
cap.

## What I could NOT verify

- **GitHub's own YAML parser** treating U+2028, U+2029 and U+0085 as line breaks. It is inferred from the YAML 1.1
  break set, which libyaml and PyYAML implement (both read the injected `shell:` key here). It was not observed on a
  GitHub run. If GitHub's parser follows YAML 1.2, which drops those three characters from the break set, C4-1
  falls to MINOR, because the line becomes one long `name:` value. The fix costs one check either way.
- That the runner executes `shell: true {0}` as `true <file>` and exits 0. This is from GitHub's documented custom
  shell form, not observed here.
- That a job-level `continue-on-error: true` makes `needs.<half>.result` read `success` (C4-2's premise, and the
  reason `HALF_REFUSED_KEYS` lists it). Not observed.
- Which of two same-named `verify` check runs branch protection honours (C4-3).
- Whether GitHub treats job ids as case-insensitive (C4-6).
- No mutation sweep was run (none was asked for, and `--allow-long-local` is barred). The gates-for-pr mutant also
  failed a second case besides the one it names; the full output was not inspected.

VERDICT: NOT CONVERGED
