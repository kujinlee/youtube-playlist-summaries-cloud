<!-- codex-review: model=gpt-6.1-terra -->

**BLOCKER — A configured default push can update a heavy branch while classified as non-counting.** [scripts/ci-capacity.py:1213](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t3-cx/scripts/ci-capacity.py:1213)

With `push.default=matching`, a local fixture had changed `feat` and `batch/x`, with `feat` checked out. Input:

```sh
git push origin
```

`classify` returned one `Start(kind='push', branch='feat', counts=False, replaces=frozenset(), ...)`. In the same fixture, `git push --dry-run origin` showed updates to **both** `feat` and `batch/x`. The batch update therefore escapes the count.

Fix: resolve Git’s effective push configuration and every destination, or return a counting doubt when a no-refspec push could update more than the resolved branch.

**BLOCKER — A literal push supplied to `xargs` can bypass the trigger.** [scripts/ci-capacity.py:346](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t3-cx/scripts/ci-capacity.py:346)

Input `echo push origin feat | xargs git` returned `[]`; `xargs` executes `git push origin feat`. The plan explicitly excludes this reversed-word-order class, but it is a fail-open case under the requested severity definition.

Fix: recognize a literal `push` supplied before a later `git` through `xargs`, conservatively returning an unread counting start when its arguments cannot be resolved.

**Medium — A mutation targets the self-test rather than production behavior.** [scripts/mutations/ci-capacity.json:692](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t3-cx/scripts/mutations/ci-capacity.json:692)

The mutation named `trigger scan the self-test reads only *.yaml workflow files` changes [the workflow enumeration inside the self-test](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t3-cx/scripts/ci-capacity.py:1917). It does not change the production gate, so it is equivalent with respect to production behavior.

Fix: remove it from the production mutation manifest, or test the self-test machinery separately.

The replacement exception refuses a push when any in-flight heavy run is outside `replaces` or any reservation exists. It does admit above the limit: with limit `1`, two in-flight heavy runs with IDs `1` and `2`, and a push whose `replaces={1,2}`, `decide` returned `ADMIT`. That follows the plan’s stated “every heavy run” rule; the existing count remains above the limit.

The local classifier probes returned the following. `counting` means `counts=True`; `unread` is also counting. Resolved branch and SHA values came from a stubbed Git runner except for the matching-push fixture above.

| Input | `classify` result |
|---|---|
| `'g'it push origin feat` | `push`, counting |
| `g\it push origin feat` | `push`, counting |
| `true; gh pr create` | `pr-create`, counting |
| `true && gh pr create` | `pr-create`, counting |
| `false || gh pr create` | `pr-create`, counting |
| `echo x \| gh pr create` | `pr-create`, counting |
| `(gh pr create)` | `unread`, counting |
| `echo $(gh pr create)` | `pr-create`, counting, branch `None` |
| `` echo `gh pr create` `` | `pr-create`, counting, branch `None` |
| `eval 'gh pr create'` | `unread`, counting |
| `bash -c 'gh pr create'` | `unread`, counting |
| `echo push origin feat \| xargs git` | `[]` |
| `alias p="git push"; p` | `unread`, counting |
| `env X=1 gh pr create` | `pr-create`, counting |
| `command gh pr create` | `pr-create`, counting |
| `nohup gh pr create` | `pr-create`, counting |
| `true` newline `gh pr create` | `pr-create`, counting |
| `git -C /tmp push origin +feat:feat` | `push`, counting |
| `git push --all` | `push`, counting, branch `None` |
| `git push --mirror` | `push`, counting, branch `None` |
| `git push` | `push`, counting, branch `None` in the stubbed fixture |
| `gh api -X POST repos/o/r/actions/workflows/a/dispatches` | `api`, counting |
| `gh pr merge --auto` | `[]` |
| `gh workflow run ci.yml` | `dispatch`, `counts=False` |
| `gh run rerun 123` | `rerun`, counting, run ID `123` |

Three mutations were applied one at a time in a scratch copy outside the repository. All were **red**: changing `all` to `any` in the replacement exception failed two cases; removing newline separation failed two cases; resolving `--all` as the current branch failed one case.

| Command | rc |
|---|---:|
| `python3 scripts/ci-capacity.py --self-test` | 0 |
| `python3 scripts/check-plan-code.py --self-test` | 0 |

NOT RUN: the complete mutation sweep; live GitHub operations and network calls, as instructed.

VERDICT: NOT CONVERGED
