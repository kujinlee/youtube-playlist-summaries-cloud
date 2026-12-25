Reviewed head: f7b92b3085b8526043758cdec22c00fcf9d598ac

# Review tools (backlog #884, #885, #908, #930, #932, #934, #1052): round 3, Claude half

## Findings

### CL-1 — MAJOR — a file's line is cut by the features parser BEFORE `_no_users` sees it, so `plan` shows a secret

FIX-INDUCED: no. The base shows the same words; f7b92b308 set out to cover every such place and missed this one.

- Where: `scripts/batch-ci.py` `_tree_violations` (P8), `bad += [f"P8 the {side} tree does not parse: {p}" ...]`. `p` comes
  from `scripts/check-features.py` `parse_features`, which quotes the offending line as `{line.strip()[:40]!r}`.
- Input: a PR adds this line inside a node of `docs/features.md`, and master changed the same file:
  `  see https://deploy:SECRETTOKENVALUE0123456789abcdef@github.test/r`
- What happens (a real `merge_into` in a scratch repository, its answer passed through `_no_users` as `main` does):
  `EJECTED PR #7: docs/features.md: P8 the merged tree does not parse: features.md:11: ... 'see https://deploy:SECRETTOKENVALUE01234'.`
  The 40-character cut drops the `@`, so `main`'s redaction finds no address. The user name and 21 characters of the
  secret are shown.
- What should happen: the same as the sibling clauses P1-P4 and P7, which this fix redacts before their cut. For
  example, `_tree_violations` can hand the parser text that has been through `_no_users` for the messages only, or the
  parser can stop cutting for this caller.
- The f7b92b308 commit message lists only P8's "changed values" (which `main` does cover), not its parser problems.
- Level: it is the same kind as round 2's CX-2 (ruled Medium): the words come from a tracked file of this repository, so
  the exposure is small, but the rule "redacted before it is cut" is broken in a place the fix says it covers.

### CL-2 — MINOR — the stated bound is not the only way left: git asks for a password on the terminal and names the token

FIX-INDUCED: no. The base does the same. Only the sentence in the f7b92b308 message is new.

- Where: `scripts/batch-ci.py` `_run` (`capture_output=True`, stdin and the terminal left open). The commit message gives one
  bound: "an exception that is not a CannotRun leaves main as a traceback".
- Input: a child git that needs a password for `https://SECRETTOKEN@127.0.0.1:1/x`, run through `_run` on a terminal, with no
  credential helper that answers (I used `git credential fill` under a pseudo-terminal, so nothing reached the network).
- What happens: git writes `Password for 'https://SECRETTOKEN@127.0.0.1:1':` straight to the terminal, outside the captured
  words, so no redaction can see it; batch-ci also waits there for an answer. HEAD and base are the same.
- What should happen: run git with `GIT_TERMINAL_PROMPT=0`, or name this second way in the bound.
- Bound of this finding: it needs a terminal. A run with no terminal (an agent, CI) shows nothing this way.

### CL-3 — MINOR — a `codex` on the PATH that is not executable ends the wrapper in a traceback, with no verdict

FIX-INDUCED: no. The base does the same.

- Where: `scripts/codex-review.py` `run_codex`: only `FileNotFoundError` is caught around the start of the program.
- Input: the PATH's only `codex` has mode 0644; `codex-review.py --model m --review-id noexec-r1-codex --out <scratch> "a prompt"`.
- What happens: `PermissionError: [Errno 13] Permission denied: 'codex'`, rc 1, no verdict file. The new docstring says `started`
  is False "when the program could not be started at all"; for this input nothing is returned.
- What should happen: the same as for a `codex` that is not on the PATH: rc 1, a verdict with `gate_ran: false` and no `effort`.
- It records nothing false, and rc 1 still means "the gate did not run".

## Held

Every item below was run, unless it says "by reading".

- **Suites** (temporary HOME, rc 0): agent-watchdog 170/170, batch-ci 261/261, check-decision-scheme 284/284,
  check-publishability 194/194, check-review-recorded 366/366, codex-review 253/253, check-fixture-variation 87/87.
- **A1.** The other places in `batch-ci.py` that show, raise or save a child's words remove the user part before the cut. Driven
  with an address across each cut, by my own script or by the suite's cases; P4 by reading (the same `_cut`). P8 is CL-1.
- **A2.** `_ask`, `_give_up` and `merge_ready_admits` against the base: 60,000 generated answers each, 0 differences.
  `_merge_ready` hands `merge_ready_admits` the raw words and decides nothing itself (by reading).
- **A3.** By reading: nothing in `batch-ci.py` reads a printed line back, and no other program was found that does.
- **A5.** A stub `codex` that exits 1, exits 127 or times out: `gate_ran: false`, effort recorded. Not on the PATH: no effort.
  Removed after the first model: effort kept. Not executable: CL-3.
- **A6.** The fixture-variation gate passes with the two exemptions removed, so they were dead.
- **B.** `_no_users` is linear: 4,000,000 characters in at most about 0.5 s. No address in the stated `://` form kept its user part.
  Text it loses without need (`https://h,sam@x`) is what its BOUND says. Outside the stated form and still shown: `u:pw@host:path`
  and `u:pw@proxy` (no `://`), a percent-encoded address, JSON's `https:\/\/`, and a secret that holds a no-break space. I did
  not find a child that prints one of these, so this is a note and not a finding.
- **C.** All five levels and the default reach the stub as one argument, and `tomllib` reads each back as that string. Three model
  attempts in one run each got `xhigh`. `ultra` and the empty word: rc 2, codex not called, no verdict.
- **D.** With and without `effort`, the same answer from check-review-rounds, check-review-recorded (13 verdicts),
  `check-merge-ready.review_answers` (1,296 comparisons) and `batch-ci.answer_records`. Refused and never-started runs carry none.
- **E.** By reading: the help, the comments and the verdict's field say "asked for"; nothing says what the model did.
- **F.** 20,000 generated worlds through `round_tails` and `tail_verdict` against the base: 0 differences in verdict or exit code. The
  history-bound sentence appeared 670 times, never when the pass did not rest on it, and was never missing when it did.
- **G.** `sweep_beats`: a json that cannot be removed for one sweep stays after its lock is gone, as the Bounds say; a lock that cannot
  be opened keeps all its files; the next sweep removes a lock left alone. `age_lines`: `harness-tools.txt` has the two blocks and
  three headers that the advice names.
- **H.** Second breaks of my own, 32 beside the manifests' entries: each turned its named case red for its reason. Every new
  batch-ci, codex-review, check-decision-scheme, check-publishability and check-review-recorded case had at least one of them.
- **I.** All 32 new or changed manifest entries turn red the case they name. Some also turn red a second case that covers the same
  line (for example the refusal's effort also reddens "r2 CX-3"). The five pins equal the entry counts (188, 135, 257, 147, 112). The
  rows' seconds follow from `sweep-costs.json`: 66.0, 109.7 and 111.5; `check-sweep-growth.py` prints growth 287.1 s, allowance 288 s.

## Not checked

- A3 and E by reading only (a search cannot prove that no reader exists).
- D: check-review-decision, check-decision-scheme and check-spend-log were read, not run, on verdicts with `effort`; they take fields by
  name. No real `codex` was called, so that the service honours each level is not shown.
- F: `main` was not compared with the base from end to end, only the two functions that decide.
- H: cases that were changed only in their wording got the manifests' break and not always a second one.
- CL-1 was driven through `merge_into`, then `_no_users`; the whole `plan` command was not run with that input.

VERDICT: NOT CONVERGED
