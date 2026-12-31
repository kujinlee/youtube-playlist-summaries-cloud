<!-- codex-review: model=gpt-6.1-terra effort=high -->

### CX1-1 — Blocker: unread JSON can admit a bare start

**Place:** [ci-capacity.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1139/scripts/ci-capacity.py:3487), `_hook_input` and `_text_override`  
**Claims:** A, C, H

Adding a space after the second backslash in `\\t` can manufacture an override assignment that is not present in the command. On a changed scratch copy, `python3 /tmp/cap-review.dheu5u/bare.py` passed both versions unread JSON whose decoded command was `X=foo\tALLOW_CI_OVER_CAPACITY=1 gh pr create`:

```text
old: permissionDecision "deny"
new: admitted because ALLOW_CI_OVER_CAPACITY=1 was used
```

The command contains a literal backslash followed by `t`. The shell treats the supposed override as part of `X`’s value. I checked that interpretation:

```text
$ bash -c 'X=foo\tALLOW_CI_OVER_CAPACITY=1; printf "ALLOW=%s X=%s\n" "${ALLOW_CI_OVER_CAPACITY-unset}" "$X"'
ALLOW=unset X=footALLOW_CI_OVER_CAPACITY=1
```

**Smallest fix:** Recognize JSON escapes without inserting a separator inside an escaped backslash; ensure normalization cannot manufacture an override prefix.

### CX1-2 — Blocker: the deadline case now passes a late hook

**Place:** [check-stalled-work.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1139/scripts/check-stalled-work.py:3964), case R2-2  
**Claims:** F, H

I added `sleep 8` after the scratch hook’s Python process returned and instrumented R2-2’s elapsed time. Running the scratch suite produced:

```text
$ python3 /tmp/cap-review.dheu5u/current/scripts/check-stalled-work.py --self-test
REVIEW R2-2 elapsed: 11.4
385/385 self-test cases passed
```

The former case required elapsed time below five seconds, so this same delayed return would have failed it. Counting fewer than 64 starts does not establish that the hook returned at its deadline.

**Smallest fix:** Retain a check for timely return, using a controlled clock or another bounded test designed to tolerate scheduling load. If late return is intentionally outside this case’s coverage, say so and restore coverage elsewhere.

### CX1-3 — Major: a later assignment cancels the override but the fallback admits

**Place:** [ci-capacity.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1139/scripts/ci-capacity.py:3545), `_seg_override` and `_override`  
**Claim:** A

With `_starts` made to raise, a scratch probe tried:

```text
ALLOW_CI_OVER_CAPACITY=1 ALLOW_CI_OVER_CAPACITY=0 gh pr create
```

Its output was:

```text
$ python3 /tmp/cap-review.dheu5u/duplicate.py
old admit
new admit
```

The effective value is zero:

```text
$ ALLOW_CI_OVER_CAPACITY=1 ALLOW_CI_OVER_CAPACITY=0 sh -c 'printf "effective override=%s\n" "$ALLOW_CI_OVER_CAPACITY"'
effective override=0
```

This admission also existed at the base; the new guarantee that each trigger has its own effective override does not hold for it.

**Smallest fix:** Evaluate the final assignment to this variable in the prefix, and require its value to be `1` in both parsed and text fallback paths.

### CX1-4 — Minor: the case claiming to test two starts tests one

**Place:** [ci-capacity.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1139/scripts/ci-capacity.py:8099), the two “every trigger” cases  
**Claim:** E

The positive “two starts” input combines `gh pr view` with one `gh pr create`. I changed the scratch override reader to refuse commands containing two `gh pr create` starts, then ran the case inputs and a two-start input:

```text
$ python3 /tmp/cap-review.dheu5u/case.py
ALLOW_CI_OVER_CAPACITY=1 gh pr view 7 && gh pr create => deny
gh pr create; ALLOW_CI_OVER_CAPACITY=1 gh pr view 7 => deny
ALLOW_CI_OVER_CAPACITY=1 gh pr view 7 && ALLOW_CI_OVER_CAPACITY=1 gh pr create => admit
ALLOW_CI_OVER_CAPACITY=1 gh pr create --title "a; b" => admit
ALLOW_CI_OVER_CAPACITY=1 gh pr create; ALLOW_CI_OVER_CAPACITY=1 gh pr create => deny
```

The four existing observations still match the case’s expected values while two overridden starts are refused.

**Smallest fix:** Add an input with two actual starts, each carrying its own override, to both the parser-crash and unparseable-text cases.

## Held

- **B:** On 300 normally parsed compound commands in a scratch comparison, decisions matched the base: `compared 300 decision differences 0`. This is a sample, not a proof over all commands.
- **D:** For the tested hostile assignment-prefix input of 100,001 characters, `_OVERRIDE_AT.search` took approximately 0.0106 seconds in each version. This measurement does not prove linear complexity for every input.
- **E/G:** `python3 scripts/check-plan-code.py --anchors .` reported: `every mutation anchor resolves exactly once ... 126 manifests, 11561 entries`. Seven added manifest entries at the recorded 115 seconds each give the growth row’s 805 seconds. The delayed scratch run reported 385/385 cases.
- **H:** The specific flagged paths are answered below.

## Not checked

- **A/C:** I did not exhaust every quoting, here-document, substitution, prefix, and JSON-escape combination.
- **B:** The 300-command comparison did not cover every normally parsed command or the full range of live reservation states.
- **D:** I did not establish a general complexity bound.
- **E:** I did not run every changed mutation through its named case, verify that each case fails for no other reason, or independently establish that case 15f reaches only the last net. A scratch `t5a` run ended early with `FileNotFoundError` after 16 cases, so it provides no full-part result.
- **F:** I did not reproduce the fresh-deadline mutant under sustained load or prove concurrent stub writes complete on every supported filesystem.
- **G:** I did not complete the 1177-case CI-capacity suite, independently verify the backlog’s historical load measurements, or verify every statement in both backlog rows.

The scratch directory was deleted; `git status --short` produced no output.

## Loosening answers
LOOSENING-CHECK 535887668e55: not a loosening
LOOSENING-CHECK 42d78c42a698: not a loosening
LOOSENING-CHECK 46dbe2cc123c: not a loosening
LOOSENING-CHECK dc775836412c: not a loosening
LOOSENING-CHECK e3ee778b206b: not a loosening
LOOSENING-CHECK 0173ad5eb8cf: not a loosening
LOOSENING-CHECK c648c288bf22: finding: unread JSON containing an escaped backslash can manufacture an override and admit a bare start that master refused
LOOSENING-CHECK 5f56868f2edd: finding: unread JSON containing an escaped backslash can manufacture an override and admit a bare start that master refused
LOOSENING-CHECK ce3a3674db63: not a loosening
LOOSENING-CHECK 28c10c99c678: not a loosening
LOOSENING-CHECK 33c4bd841418: not a loosening
LOOSENING-CHECK 0b742401bb13: not a loosening
LOOSENING-CHECK 54e18fa63539: not a loosening
LOOSENING-CHECK e4b39f603c51: finding: unread JSON containing an escaped backslash can manufacture an override and admit a bare start that master refused
LOOSENING-CHECK 892d03cc82d0: finding: unread JSON containing an escaped backslash can manufacture an override and admit a bare start that master refused
LOOSENING-CHECK 8bfa26a95b45: not a loosening
LOOSENING-CHECK 857a81ca3c3c: not a loosening
LOOSENING-CHECK 25f6a3b99e17: not a loosening
LOOSENING-CHECK 096ab173916c: not a loosening
LOOSENING-CHECK 20bca5527f13: not a loosening
LOOSENING-CHECK b1cfd10161e2: not a loosening
LOOSENING-CHECK 1502670b3b3b: not a loosening
LOOSENING-CHECK 398509008a10: not a loosening
LOOSENING-CHECK e0549f985c41: not a loosening
LOOSENING-CHECK 83725e2081e9: not a loosening
LOOSENING-CHECK a62bbd84ed3e: not a loosening
VERDICT: NOT CONVERGED
