<!-- codex-review: model=gpt-6.1-terra -->

**BLOCKER — A push URL can invalidate the replacement exception.** [scripts/ci-capacity.py:1264](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t3-r2-cx/scripts/ci-capacity.py:1264)

With `remote.origin.pushurl` configured to a second repository, input `git push origin HEAD:feat` returned:

```text
Start(kind='push', branch='feat', counts=True, replaces=frozenset({11}))
```

The independent implementation returned the same branch with `replaces=frozenset()`. A local Git dry run confirmed that the push went to the second repository. Run 11 belongs to the repository queried by the gate, so the push cannot replace it. At the limit, the gate can admit a new heavy run while retaining run 11.

Fix: establish that the effective push destination is the repository whose runs were queried, including push URLs and URL rewriting; otherwise count the push with an empty `replaces`.

**BLOCKER — The independent reader misses feeder and interpreter-heredoc starts.** [scripts/ci-capacity.py:322](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t3-r2-cx/scripts/ci-capacity.py:322)

The following inputs returned one counting `unread` start in the reviewed implementation and `[]` in commit `70522919`:

```sh
echo push origin feat | xargs git
cat args | xargs git
ls | parallel git
find . -exec git {} \;
python3 - <<'X' | sh
print("gh pr create --fill")
X
```

Fix: carry the feeder and piped-interpreter-heredoc trigger handling into the independent reader.

The other probes produced no counting disagreement. Both readers counted `git push origin @`, `git push origin heads/feat`, `git -c push.default=matching push origin`, an inline function containing `gh pr create`, `exec`, `time`, `!`, `coproc`, here-string and process-substitution shell inputs, `$IFS` splitting, brace expansion producing `git push`, `trap`, and `PROMPT_COMMAND`. Both returned `[]` for `source /tmp/x`, whose contents were not supplied. Both classified `git push origin HEAD:other` as non-counting in the fixture, which had no PR for `other`. Extractable literal command strings from the independent implementation produced no additional counting disagreements in that fixture.

The 25 new mutation entries target production code; none targets self-test code. No equivalent mutation was established by inspection. Three hand breaks in separate scratch copies all failed their intended cases:

| Command or check | rc |
|---|---:|
| `python3 scripts/ci-capacity.py --self-test` | 0 |
| `python3 scripts/check-plan-code.py --self-test` | 0 |
| Remove the reservation condition | 1 |
| Remove the `origin` check | 1 |
| Stop updating the `exact` flag | 1 |
| Classifier probe harnesses | 0 |
| Local Git push-URL dry run | 0 |

NOT RUN: the complete mutation sweep; non-literal independent self-test inputs that could not be extracted mechanically; GitHub and network calls.

VERDICT: NOT CONVERGED
