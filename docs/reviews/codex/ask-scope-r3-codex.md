<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

### CX-1 — MAJOR — Non-UTF-8 index names bypass the folder replacement check

[scripts/ask_answerer.py:607](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ask-scope/scripts/ask_answerer.py:607), [line 621](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ask-scope/scripts/ask_answerer.py:621)

**Input:** On Linux, commit a file whose name is the byte sequence `docs/bad\xff`, replace that file with a directory of the same byte name, and put an untracked `loose` file inside it.

**What happens:** Git emits the original bytes, but `errors="replace"` turns `\xff` into U+FFFD. `is_folder` consequently checks a different path. Git’s `--others --directory` emits nothing beneath the index name, and `readable` allows `docs/**` with no deny rule. In a network-disabled Linux container with real Git, `repo_facts` returned `untracked=[]` and `readable` returned the `docs/**` allow.

**What should happen:** The untracked file must be refused, or the question must fail before a run starts.

**Fix:** Preserve filesystem bytes through the Git listing and filesystem checks, and fail closed or shut the affected top-level entry when a name cannot be represented literally in a rule. Add this real-Git Linux fixture.

### CX-2 — MAJOR — `core.ignoreCase` hides a distinct untracked file

[scripts/ask_answerer.py:624](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ask-scope/scripts/ask_answerer.py:624)

**Input:** On a case-sensitive filesystem, commit `docs/name`, set `core.ignoreCase=true`, and create the distinct untracked file `docs/NAME`.

**What happens:** Real Git emitted nothing for `ls-files --others --directory`; `git ls-files --error-unmatch docs/NAME` exited 1. `repo_facts` returned an empty untracked list, so `readable` allowed `docs/**` without denying `docs/NAME`. I reproduced this in a network-disabled Linux container. This state can arise, for example, when a repository configured on a case-insensitive filesystem is moved to a case-sensitive one.

**What should happen:** The distinct untracked file must be refused or the question must fail before a run starts.

**Fix:** Do not rely on Git’s case-folded untracked enumeration for this boundary. Detect and fail closed for the unsafe configuration and filesystem combination, or use a representation built from tracked content that cannot include the untracked file. Add a case-sensitive real-Git regression fixture.

### CX-3 — MAJOR — A submodule replaced by a file gets a directory-only refusal

[scripts/ask_answerer.py:636](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ask-scope/scripts/ask_answerer.py:636)

**Input:** An index contains a gitlink at `docs/sub`; the working-tree path `docs/sub` is replaced by an ordinary file containing made-up text.

**What happens:** With real Git, the generated untracked list contains `docs/sub/`, and `readable` produces a deny for `docs/sub/**`, while allowing `docs/**`. That rule names descendants, not the replacement file itself. Git does not store the replacement file’s contents as the submodule.

**What should happen:** The replacement file must also be refused. The new list must not contain a directory refusal that misses the object occupying the indexed name.

**Fix:** Handle the actual on-disk type of a gitlink: refuse the exact path when it is a file, and refuse its descendants when it is a directory; cover links as well. Test the resulting rules against the supported CLI’s permission matcher. I did not run the real CLI, so the final matching behavior was not observed in this round.

### CX-4 — MAJOR — Inherited Git environment can make the lists describe a different index

[scripts/ask_answerer.py:607](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ask-scope/scripts/ask_answerer.py:607)

**Input:** A repository tracks `docs/tracked` and has an otherwise untracked `docs/loose`. Its parent process sets `GIT_INDEX_FILE` to an alternate index in which both files have been added, then starts the answerer.

**What happens:** `repo_facts` inherits that environment. In a throwaway repository with real Git, it returned `untracked=[]`, and `readable` allowed `docs/**` without a deny for `docs/loose`. The ordinary index had not tracked that file. Git-related environment variables can be inherited from a parent Git workflow.

**What should happen:** The lists must describe the intended repository and its normal index, or the answerer must fail visibly when that cannot be established.

**Fix:** Run the Git queries with a deliberately controlled environment that removes repository, worktree, index, and injected Git configuration overrides, and test alternate-index and alternate-worktree inputs. Account for applicable repository and global configuration as well.

### CX-5 — MAJOR — Delivery documentation contradicts the served-folder exception

[.agents/skills/shared/explainer-delivery.md:556](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ask-scope/.agents/skills/shared/explainer-delivery.md:556)

**Input:** An untracked `new.html` inside the served folder.

**What happens:** The sentence says other files Git does not track are refused. `readable` deliberately skips this file, and the served folder is the run’s working directory. The sentence also broadly says the listed files are those Git tracks, although the repository allow list is based on top-level entries in HEAD.

**What should happen:** The documentation must describe the served-folder exception and the HEAD-based scope.

**Fix:** Say that untracked files outside the served folder are refused, subject to the implementation’s bounds, and describe the repository list as the eligible top-level entries of HEAD rather than all tracked files.

## Held

- The required `python3 scripts/ask_answerer.py --self-test` ran and passed **155/155**.
- CL2-1’s original ASCII tracked-file-to-directory input now yields a directory deny. CL2-2’s differently cased served path still refuses the untracked page, as the revised docstring says. CL2-3’s large argument list failed visibly with `Argument list too long` and did not start the marker-writing stand-in. CL2-4’s slow Git stand-in produced the revised reason; six timed Git calls took 60 seconds in total.
- With real Git, untracked nested repositories with and without commits were named; a nested repository beneath already tracked paths also had its untracked files named. A sparse-checkout fixture named an untracked file outside the sparse cone. Newline, tab, and non-ASCII untracked names shut their top-level allow in the macOS fixture.
- The index contained 9,312 names here. One `repo_facts` measurement took 0.239 seconds; a separate folder-check pass took 0.269 seconds. The folder checks occur before `run_headless` starts its per-run timeout, so they do not count toward that timeout.
- All five new mutations were applied individually to copies outside the repository. Each produced exactly one failing self-test case, the case named by that mutation. Existing budget, retry, ledger, and failure-display cases passed in the suite.
- The checkout remained unchanged. No real secret was opened, no real Claude run was started, and the live server was not contacted. CX-3 from round 1 is not raised again.

## Not checked

- The real Claude permission matcher was not run; the Linux leak findings establish the Git lists and generated rules, not an observed model read. In particular, CX-3’s file-versus-directory glob behavior needs CLI confirmation.
- I did not exhaust every combination of submodule links, embedded worktrees, global Git settings, Unicode normalization, `core.quotePath`, or tracked-folder symlinks. The macOS filesystem rejected creation of a non-UTF-8 name; that input was run on Linux instead.
- I did not independently run every older behavior end to end or every mutation in the manifest. The suite and the five new mutations provide the coverage reported above.
- Row 1116’s bounds are incomplete in light of CX-1, CX-2, and CX-4.

## Loosening answers
LOOSENING-CHECK 8adb31a1da91: not a loosening
LOOSENING-CHECK bb38527b09a1: not a loosening
LOOSENING-CHECK b7459e2a4dd0: not a loosening
VERDICT: NOT CONVERGED
