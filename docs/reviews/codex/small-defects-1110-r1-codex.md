<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX1-1 — Major:** [scripts/suite_parts.py:143](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1110/scripts/suite_parts.py:143) drops skipped-case names from a green part when their combined output exceeds 20,000 characters. Claim B and backlog #1111 say the skipped cases are named; the backlog result describes the cutoff only for red or problem parts.

I ran a scratch part that recorded one passing case and printed 400 ordinary skipped-case names. Its whole-suite result was:

```text
rc 4 first skip visible False last skip visible True named lines 253
head 'p | (11599 earlier characters not shown)\np | xxxx — absent\np | NOT RUN: case 0147 ...'
tail '... — absent\n400 cases NOT RUN\n1/401 self-test cases passed\n'
```

The command used the real whole-suite runner, with a scratch child equivalent to:

```python
for i in range(400):
    fixture_git.not_run("case %04d " % i + "x" * 50, "absent")
fixture_git.report_not_run()
c.record("ok", True)
c.finish(1, 1, 400)
sys.exit(4)
```

The smallest fix is to preserve every skipped-case line for a green part, rather than applying the diagnostic-output tail limit to those lines. Add a case whose combined names exceed the cutoff.

**CX1-2 — Minor:** [scripts/suite_parts.py:426](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1110/scripts/suite_parts.py:426) still names case 2 “a green part’s output is not shown.” That states the old #1111 rule without the exception for skipped-case lines.

```text
$ rg -n "a green part's output is not shown" scripts/suite_parts.py
426:        case("2 a green part's output is not shown", text, "")
```

A scratch green part with one skip printed `p | NOT RUN: one — absent`. Rename the case to say that a green part **with no skips** does not show its output.

## Held

- **A:** For absent, `15`, `1.5`, `0`, `-1`, `'15'`, and `banana`, the old/new scratch readers agreed except that `15` changed from 900 to 1,800 seconds. Both rejected the fractional, negative, quoted, and unreadable forms. A hanging scratch command returned `TIMEOUT`, rc `-9`, under both a hand-supplied limit and a step limit. I did not wait 30 minutes.
- **B:** One and two skipped names appeared; a part with no skips showed none. A crashed part and a timed-out part returned rc 2. A part that reported two skips but printed one returned rc 4 and reported two; the mismatch was not detected. `check-selftest-counts.py`, `check-plan-code.py`, and `pre-ci-gates.py` did not turn the tested skip or failure-looking name into a pass. Separately, `suites_fresh_rule` rejected the prefixed names as unnamed; I did not establish a new regression from that result, since the baseline also omitted those names.
- **C:** Scratch old/new runs of `ci-capacity.py` both returned rc 0 and `1126/1126`. Runs of `check-explain-waves.py` both returned rc 1 and `516/517`, with the same existing `ps`-related failure. Concurrent scratch mutation trials mean these runs are not conclusive for every possible suite.
- **D:** Exact `None`, `str`, `bytes`, and `int` resolved in both copies; honest subclasses were foreign in both. A hostile `str` subclass raised `RuntimeError: compared` before and was foreign afterward. On Python 3.12 and 3.14, 3,000 trials per operation reproduced outside accesses recorded inside: respectively 631/619 and 646/653 for opens/listings.
- **E:** Scratch calls using `str`, `bytes`, `int`, `operator.index`, and an enum’s held value each successfully drove both `listdir` and `scandir`.
- **F:** All six new mutation anchors occurred once and each mutation produced its named failing case in the scratch copy. The declared mutation-count increases total six, matching the growth row.
- **G:** The search found the stale case name in CX1-2, in addition to the two excluded comments.
- **H:** The three answered lines below are documentation changes and do not themselves alter a refusal.

## Not checked

- **A:** A full 30-minute run and every possible manual timeout value.
- **B:** Every downstream output reader and every possible mismatch between printed lines and the protocol count. CX1-1 refutes the general naming claim.
- **C:** Every split suite and every input or environment; the two comparison runs above matched.
- **D:** Every possible honest type and subclass.
- **E:** Every class that overrides its conversion.
- **F:** The re-bound mutations, the growth row’s elapsed-time figure, and every assertion in the three backlog rows.
- **G:** An exhaustive semantic search of all historical and generated text.
- **H:** The other flagged IDs were not reviewed sufficiently to assert that their paths refuse everything `master` refused. Their missing answers leave the merge on HOLD.

## Loosening answers
LOOSENING-CHECK a7809b5647fd: not a loosening
LOOSENING-CHECK e01a1154f948: not a loosening
LOOSENING-CHECK df9ca71512cc: not a loosening
VERDICT: NOT CONVERGED
