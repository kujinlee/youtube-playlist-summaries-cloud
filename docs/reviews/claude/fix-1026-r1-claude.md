Reviewed head: 38729ee38231be5aa3d642ff275bffe018ff5c57

# Backlog #1026, round 1, Claude half

"The readers" are `split_problems` (`scripts/gates-for-pr.py`, also run by `--results`), `ci_runs_real_time`
(`scripts/compaction-state.py`) and `anchors_ci_problems` (`scripts/check-plan-code.py`). "Psych" is Ruby's YAML
parser over libyaml, used as the YAML stand-in because PyYAML is not installed. GitHub's own parser was not run.

Suites, whole, on this head with a temporary HOME:
- `gates-for-pr.py --self-test`: rc 0, `90/90 cases passed`
- `compaction-state.py --self-test`: `142/142 self-test cases passed`

## Findings

### CL-1 (MAJOR): a quoted value left open across lines hides or adds a job-level key that no reader sees

Claim 1 is refuted under Psych. If GitHub's parser reads these files as Psych does, this is a BLOCKER. Strict YAML
forbids the under-indented continuation lines in (a), so GitHub may reject that file; that was not tested.

`gates-for-pr.py:allow_level`. Its open-quote test compares only a value's first and last character, and it does not read
the lines under a `parents` key (`steps:`) at all.

(a) Add a key to a half. In the live `ci.yml`, move `verify-2` to the end of the file and append after its last step:

```
      - name: "x
  decoy:
    runs-on: ubuntu-latest
    steps:
      - run: echo
permissions:
  # "
        run: echo
    continue-on-error: true
```

- What happens: all three readers ACCEPT. Psych reads `verify-2` with `continue-on-error=true`, and no job `decoy`.
  Ending with `    defaults:` / `      run:` / `        shell: true {0}` instead gives `verify-2` that shell, also accepted.
  `--results` with both halves `success` returned rc 0.
- Why: the text readers end the half at `  decoy:`, then take everything after column-0 `permissions:` as its unread children.

(b) Hide the aggregate's `if: always()`. Make this the end of the results step:

```
        name: "Every half\"
    if: always()
    # "
```

- What happens: all three readers ACCEPT. Psych shows the aggregate with no `if:`, so a failed half would skip it.
  `'Every half''` does the same, and so does a `runs-on: "${{ format('ubuntu-latest', '\"` left open over the `if:` line.
- Why: `\"` and `''` are escapes, not closing quotes.

(c) The same `runs-on:` trick on a half hides its `timeout-minutes:`.

- What should happen: refusal. Outside a block scalar, a quoted value not closed on its own line, under YAML's
  escape rules, should be UNREADABLE at every depth, step lines included.
- Origin: master's `split_problems` and `ci_runs_real_time` also accept the (a) texts, so the hole is older than this
  change. The change claims to close it: `half_problems` says "so no key can skip it, make it non-fatal or change the
  shell its gates run under".

### CL-2 (MINOR): `ci_runs_real_time` crashes on a file master refused with a sentence

- Input: `  verify-1: # first half` (valid YAML), or `  verify-1: x`.
- What happens: `TypeError: list indices must be integers or slices, not NoneType`. Master said "needs `verify-1`, which
  the workflow does not define". `split_problems` accepts both texts.
- Why: the `job_at(n) is None` check was dropped. `job_at` requires a bare `name:` line, while `verify_halves` uses
  `job_blocks`, which allows text after the colon.
- What should happen: accept the comment, refuse the value, and never raise.
- Related: a comment after `verify:` itself is refused with "no `verify` job", which is untrue.

### CL-3 (MINOR): the half key-set cases do not test the key set for `strategy` and `permissions`

- `compaction-state.py`, case "#1026 C4-2: ...and EVERY half is held to gates-for-pr's half allow-list".
- Input: add `"strategy", "permissions"` to `HALF_JOB_KEYS`. Neither suite gains a red case. The case uses block-style
  bodies (`strategy:` / `x: y`), which are still refused with those keys allowed, so it passes for another reason.
- Consequence: with `strategy` allowed, `    strategy: ${{ fromJSON('{}') }}` on `verify-2` is ACCEPTED. The shipped code
  refuses it. A one-line value in the case would bind it.
- Same gap in `minutes_problems`: skipping the "not a plain number" refusal for halves leaves gates-for-pr at 90/90, and
  then `timeout-minutes: 300.0` on a half is ACCEPTED. The case tries a non-number only on the aggregate.

### CL-4 (MINOR): "change the shell" is too strong, because the value of `runs-on:` is not read

- Input: `runs-on: windows-latest` on a half. All three readers ACCEPT.
- That runner's default shell is PowerShell (from knowledge, not run). `half_problems` should state this as a bound or
  pin the value.

### CL-5 (MINOR): loud but misleading refusals of ordinary edits

- `timeout-minutes: 30 # cap` gives "not a plain number of minutes".
- `needs: [verify-1, verify-2] # c` gives "is not a one-line list of job names", though it is one.
- `"needs":` and `needs :` give a "not split" message.
- `name: Lint` on an unrelated job gives "outside its allow-list (...)" with no reason. The reason is only in the comment
  at `JOB_KEYS`; neither the message nor `ci.yml` states the ban.
- Also refused on an unrelated job: `env:`, `outputs:`, `services:`, `concurrency:`, `uses:`, `permissions: {}`,
  `permissions: {contents: read}`, `runs-on: [self-hosted, linux]`, `if: >-`.

### CL-6 (MINOR): lookalike job ids are accepted

- All readers accept `Verify`, `VERIFY`, `verify_`, `verify_3` and `xverify-3` as extra jobs. `Verify-1` is refused by
  `split_problems` and `anchors_ci_problems` but not by `ci_runs_real_time`.
- This matters only if branch protection matches check names without regard to case, which was not checked.

## Held

- Claim 1, plain spellings: quoted, escaped, space-before-colon, tab, merge-key, `?`, flow-map, tagged, anchored,
  odd-indent and NBSP keys on a half are refused by both readers, as are `needs`, `name`, `outputs` and a duplicate
  `timeout-minutes`.
- Claim 2: `ci.yml` is the only workflow file with a `verify` job id, no workflow has a job-level `name:`, and a duplicate
  `verify` id is refused. The stated bound (this file only) is true; CL-1 is the exception inside the file.
- Claim 3, `needs:`. Accepted: `[verify-1, verify-2]`, extra spaces inside the brackets, and bare `verify-1` (which
  `split_problems` then refuses as fewer than two halves). Valid YAML but refused, all loudly: trailing comment, quoted ids,
  trailing comma, both block-list indents, multi-line flow list, `"needs":`, `needs :`. The unbracketed
  `verify-1, verify-2` is refused. `[verify-1, verify-1]` and one bare id are refused by `split_problems` only.
- Claim 4: for halves and aggregate, `1` is accepted. Refused: `0`, `-1`, `31`, `+30`, `030`, `0x1e`, `1e1`, `30.0`, `3_0`,
  quoted 30, `${{ 30 }}` and Arabic-Indic digits. `ci_runs_real_time` reads no timeout and does not claim to.
- Claim 6: the live `ci.yml` is accepted by all three readers.
- Claim 7: no crash on empty text, no jobs, `jobs:` only, aggregate only, an empty half, CRLF, or `jobs: # x`. CL-2 is the
  one crash found. The only newly accepted file seen was a comment after `verify-2:`, which is correct.
- Claim 8: every #1026 mutation and the re-bound ones, in both manifests, turned the case it names red.
  - gates-for-pr: the unedited copy was 90/90. Each mutant showed two reds, the second being the nested "PASSES when
    run_gate runs it" case.
  - compaction-state: the unedited scratch copy was 141/142. Its one red (`#407: the marker is the one the harness sets`)
    came from a module missing from the copy and appears in every mutant run too; it is not a repository failure.
  - No re-bound mutation was found weaker. CL-3 is a gap in the cases, not in a listed mutation.

## Not checked

- GitHub's real YAML parser, and what `needs.<job>.result` holds under a job-level `continue-on-error:`.
- How branch protection matches check names.
- The `83` seconds in the `sweep-growth.jsonl` row.
- `check-plan-code.py`'s own suite, the full mutation sweep, and `check-plan-code.py --anchors`.
- `check-guard-coverage.py`: started, then stopped unfinished after about ten minutes. No result.

VERDICT: NOT CONVERGED
