<!-- codex-review: model=gpt-6.1-terra -->

**CX-1 — MAJOR — [ci-capacity.py:2583](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-1028-quoted-tilde/scripts/ci-capacity.py:2583), `classify`**

Input:

```sh
python3 - <<EOF
$HOME git push
EOF
```

`classify(..., resolve=False)` returns `[]`: it treats the trigger as data. The lexer records the unquoted body in `open_bodies`, but the skipped-interpreter-body exception in `classify` lets it through. Under the approved rule A, the `$` in that body means the command must never be proven data.

Evidence: I ran the reader on the exact input. With `/bin/bash` 3.2.57, a temporary HOME, and a harmless `python3` stand-in that saved its stdin, the same heredoc shape expanded `$HOME` before passing the body to the stand-in. The trigger spelling was supplied only to the reader. This demonstrates a violation of the unconditional redesign rule; it does not by itself demonstrate a CI run.

**CX-2 — MINOR — [ci-capacity.py:5715](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-1028-quoted-tilde/scripts/ci-capacity.py:5715), open-body bound case**

The new case named “a body bash would only print counts when it holds `$` or a backtick” stays green when the rule is broken for a spelling covered by the deleted r2 case:

```sh
echo 'git push'; cat <<EOF
\\\$(sh)
EOF
```

The current reader counts this input, as rule A requires. I mutated `_rule_holds` in the scratch copy to ignore bodies beginning with three backslashes followed by `$`; the mutant classified the input as data, but no backlog #1028 case failed. The replacement bound case tests one backslash before `$(sh)`, but does not retain the deleted assertion for three.

Evidence: the scratch mutant’s full self-test ran; its unrelated copy-fixture failures prevent using its overall tally, but the named case did not fail. `/bin/bash` 3.2 printed the equivalent harmless stand-in spelling without executing it. The test should cover this spelling so a regression in the stated bound turns it red.

## Held

- The required repository run completed with a temporary HOME: **1105/1105 self-test cases passed**.
- Five named redesign mutations were applied individually to the scratch copy and each copy’s full self-test was run. The interpreter-recording, indirect-parameter, arbitrary-subscript, substring-offset, and `[`-after-operator mutations each turned its named case red. The scratch runs also had unrelated failures from absent wider repository fixtures, so their overall totals are not evidence of mutation kills.
- For `for PATH in <dir>`, bash ran a harmless `grep` stand-in planted in that directory, while the reader returned `[]` for the corresponding trigger-text shape. The stated bound describes that behavior. A direct invocation of the planted program is also available, although the loop changes which executable a bare `grep` resolves to.
- Against `d45095a5d`, the tested quoted commit message, scratch-file heredoc write, read piped to `tail`, and loop echoing `${X}` all remained data.
- A load-sensitive self-test is “T2 row 4: the deadline returned within a few seconds, not the child’s 30”: it requires a real timed operation to finish in under five seconds. It passed in the required run; I did not observe or reproduce a timing-dependent failure.

## Not checked

I did not complete the requested exhaustive bash/reader matrix for every `_PARAM` alternative, heredoc nesting shape, or second-evaluation construct. I also did not verify every changed mutation individually or determine the cause of the builder’s unrecorded 1104/1105 failure.

VERDICT: NOT CONVERGED
