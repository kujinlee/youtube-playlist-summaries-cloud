Reviewed head: e455d90dfae1ccfdfd9c813b6aa71431cdd02a5c

Subject: `git diff origin/master HEAD`, the redesign `git diff dd41ee6f6 HEAD`. Suite in this worktree: 181/181 passed, 27.4 s.
All drivers ran on a copy of the tree outside the repository, with made-up files.

## Findings

### CL-1 · MAJOR · the page tells the reader that uncommitted changes were not read, when they were
- **Where:** `scripts/ask_answerer.py:1053-1054` (stamp); `docs/backlog.md:1084`, "an answer does not see uncommitted work, and the page says so".
- **Input:** a committed page `docs/explainers/p.html`, then edited and not committed; an untracked `.claude/inflight.jsonl`; one question on that page.
- **What happens:** the run is told to read the page from the served folder (the working file) and gets the ledger as it is on disk. Through `answer_one` with a stand-in `claude` that reads the two paths the prompt names, the answer was `page says UNCOMMITTED EDIT; ledger says UNTRACKED LEDGER`, and the stamp under it `Read at commit 0926906... (master), ...; uncommitted changes were not read.`
- **What should happen:** the stamp says which part is from the commit and which is as it is on disk.
- **Fix:** stamp: `Repository files read at commit <sha> (<branch>), <when>, without uncommitted changes; the served folder and the in-flight ledger as they were on disk.` Update the case `answered: the stamp names the commit read...` and any mutation anchored to the clause. Row 1116: `an answer does not see uncommitted work outside the served folder and the in-flight ledger, and the page says so`.
- **Ordinary state:** yes. `~/explainers` is a link to the main checkout's `docs/explainers`, and that checkout has 15 modified, uncommitted files there now. The ledger is never tracked.

### CL-2 · MAJOR · two texts say no untracked file is in the copy, and one always is
- **Where:** `scripts/ask_answerer.py:27-28` ("only what git holds, as git holds it, so neither an uncommitted change nor an untracked file is there") and `:670` ("What git does not track is not in it").
- **Input:** any repository with `.claude/inflight.jsonl`.
- **What happens:** `_write_inflight` copies that untracked file. The driver of CL-1 read it from the copy. The docstring at 669 names the ledger one sentence before it says that nothing untracked is there; the header names it nowhere.
- **What should happen:** both name the one exception, as row 1116's `Fails if` and `explainer-delivery.md:558` do.
- **Fix:** header: `only what git holds, as git holds it, and the untracked .claude/inflight.jsonl; no other uncommitted change or untracked file is there`. Docstring: `Nothing else that git does not track is in it`.
- **Ordinary state:** yes, every question.

### CL-3 · MAJOR · a failed reason can still show the copy's path: it is cut before the path is taken out
- **Where:** `scripts/ask_answerer.py:1044`, with the cuts at `[:300]` and `[:200]` inside `parse_result`.
- **Input:** (a) a result with `is_error: true` whose text is 130 characters, a space, then `<copy>/scripts/a.py`; (b) no result, and a stderr of 200 characters, a space, then the same path.
- **What happens:** the cut falls inside the path, so `without_copy` finds neither spelling. Through `answer_one`, both failed; the reason in the ledger and in `answerer.log` ended with `.../scratchpad/asr-` for (a) and `.../tmp2/ask-copy-98141-` for (b). The panel shows the same reason.
- **What should happen:** no part of the copy's path reaches the page, the ledger or the log. The design (section 3, "And the script") states this for the answer; the builder's departure extends it to the reason.
- **Fix:** take the path out before the cut: call `without_copy` on `stdout` and `stderr` where `run_headless` hands them to `parse_result` (it has `copy`), or cut after line 1044 and not in `parse_result`. Add a case with a path across the cut, for each of the two cuts.
- **Ordinary state:** possible, not seen: it needs an error text that names a file of the copy near the cut. The success path is not cut and is clean.

### CL-4 · MINOR · the 60 s limit does not bound the ledger's read, nor a git that leaves a child
- **Where:** `scripts/ask_answerer.py:664-665` and `:633-644`.
- **Input:** (a) a sparse ledger of 3 GB, limit 1 s; (b) a `git` whose own child keeps the output pipe open for 7 s, limit 2 s.
- **What happens:** (a) ended after 10.3 s, with the whole file read into memory; (b) after 7.4 s, because the timer kills git and not the child that holds the pipe. Both end as the right failure ("it took more than ..."), with no thread, child or folder left. The docstring says "The whole of it, writing included, has `limit_s`".
- **Fix:** refuse a ledger over a fixed size, for example 5 MB, and copy without it. For (b), state the bound in the docstring; git starts no child here with lazy fetch off.
- **Ordinary state:** no. The ledger is 3,204 bytes.

### CL-5 · MINOR · a killed answerer's copy is not always removed "by the next one"
- **Where:** `docs/backlog.md:1084`; docstring at `scripts/ask_answerer.py:693`, "each one a killed answerer left".
- **Input:** a leftover `ask-copy-<pid>-x` whose pid now belongs to another live process, or a later start with another `TMPDIR`.
- **What happens:** run for the first: the folder stays. It holds tracked files and the ledger only, in the user's own temporary folder, mode 0700.
- **Fix:** add the bound to the docstring and the row: `unless its process id is in use again or TMPDIR changed`. No code: leaving it is the safe side.
- **Ordinary state:** rare.

### CL-6 · MINOR · a link at `.claude` itself is followed
- **Where:** `scripts/ask_answerer.py:653-656`; `O_NOFOLLOW` guards the last part of the path only.
- **Input:** `.claude` a link to a folder outside the repository that holds `inflight.jsonl`.
- **What happens:** the outside file's bytes are in the copy (seen, 8 bytes). A link at the ledger's own name, and a FIFO there, are left out as stated.
- **Fix:** return early when `os.path.islink(repo / ".claude")`, or extend the docstring: `a link at .claude itself is`. Only a file of that exact name can come in.
- **Ordinary state:** no; `.claude` is a real folder.

### CL-7 · MINOR · five lines can be removed with the suite still green
- **Where and what I ran:** each edit alone, on a copy outside the repository, the whole suite each time, 0 red cases: `O_NONBLOCK` removed (656; a FIFO ledger would then hang the watcher past its limit); `p.kill()` in the `finally` removed (648); `.casefold()` removed from the `.claude` test (594; a tracked `.Claude/x` would be copied); mode `0o600` to `0o644` (602); the prompt's `name a file by its path BELOW that folder, never the folder` removed.
- **Fix:** a case with a FIFO at the ledger's name and a time bound, and a tracked `.Claude/settings.json` in the fixture of refused names, each with a mutation. The other three may stay unwitnessed: `mkdtemp` already gives 0700 and `without_copy` backs up the sentence.
- **Ordinary state:** the code is right today; only its protection is missing.

### CL-8 · MINOR · the growth row is what the check requires, and about a third of the real growth
- **Where:** `scripts/sweep-growth.jsonl`, last row, 476 s = 49 x 9.71.
- **What the check requires:** the added mutations at the higher of the two tables' prices, plus a price rise if the branch re-prices. It printed `growth 475.8 s ... OK`. Its own docstring states the hole: a suite slowed without a re-price is invisible to it.
- **What is real:** the suite, timed twice each on this machine outside the repository, took 15.9 and 13.7 s on master, 26.4 and 25.0 s on this head: 1.74 times as long. At that ratio a mutation costs about 16.9 s, and the growth is about 122 x 16.9 - 73 x 9.71 = 1,350 s. That is an estimate from local times, not a CI measurement.
- **Fix:** say so in the row's reason (`the suite is also about 1.7 times slower; the 73 kept mutations are not re-priced here`), and re-price from the next full sweep.
- **Ordinary state:** yes, every full sweep.

## Held

1. **The K list.** K1 to K14 each have a case. K5's non-UTF-8 name and K8 on a disk that keeps letter case apart need Linux, as the design says.
2. **What reaches the copy.** Links, submodules, `..`, absolute names and refused names in any letter case are not written. A newline name, an empty file and a decomposed Unicode name arrive whole. A FIFO and a link at the ledger's name are left out. The git calls drop `GIT_*`, replace refs and lazy fetch, and read raw blobs, so no filter runs. The only tracked links here are 18 under `.claude/skills`, and there are no submodules, so an ordinary question loses nothing but `.claude`, `.env.local.example` and `.env.test.local.example`.
3. **What a question can still reach.** One real `claude` run through `run_headless`, 13 turns, $0.035, 12 paths of made-up files. Read: a file of the copy, the page, `.ask/ledger.jsonl` in the served folder. Refused, 9 of 9: `.env.local` in the served folder, the same as `.ENV.LOCAL`, `.serve.1.token`, a link in the served folder to the repository's `.env.local`, another to an untracked file, an untracked file by its real path, by `<copy>/../../`, and two through `/System/Volumes/Data`. So the reach is: every file in the served folder but `NEVER_READ`, tracked or not, all earlier questions and answers included, and the copy. Row 1116 and `explainer-delivery.md` say that truthfully, apart from CL-1.
4. **Time limit.** A `cat-file` that prints for ever, adds endless output after the blobs, closes its output early, or a listing that hangs: each ended within the limit with the right sentence, one thread, no child, no folder. The exceptions are CL-4.
5. **Removal.** 150 stops at random moments of `answer_one`: no copy was left in any. One stop fell where the claim had no outcome yet; that window is on master too, and `recover_stale` closes it at the next start. Another user's folder, a link and a live process's folder are left alone by the code and its cases.
6. **Path in an answer.** The three spellings the code names are removed, also after `file://` and before a full stop. Not removed: a JSON-escaped path, a relative one, and the folder's bare name; I saw none of them from a run. `<copy>2/x` becomes `the repository2/x`, which needs a second folder with this one's name as its beginning.
7. **Failures.** Every failure driven ended in one `failed` line; a failed copy recorded no `run` line, so it uses no budget.
8. **Mutations.** Nine manifest entries by hand (positions 86, 89, 93, 95, 101, 104, 109, 112, 118): each red in exactly the cases it names; the control was green. `check-plan-code.py --anchors .`: all anchors resolve and the counts equal their pins.
9. **`check-fixture-variation.py`.** The only keys gone are `headless_argv.dirs` and `run_headless.dirs`, both renamed to `copy`; the rest are added. The check passes. Nothing is loosened.
10. **The other changed sentences** in the prompt, `explainer-delivery.md` and `goal-threads.md` hold.
11. **Simplicity.** I found no code that could go without losing a stated property.

## Not checked

- Linux: a case-sensitive disk, non-UTF-8 names, `/tmp` shared by several users.
- A disk that is really full; read only. The copy is removed before the failed record is written, which frees the space first.
- The other 113 mutations of the manifest, and a real watcher process against a served page.
- The price of a mutation in CI (CL-8 is an estimate).

## Loosening answers
LOOSENING-CHECK 8adb31a1da91: not a loosening
LOOSENING-CHECK bb38527b09a1: not a loosening
LOOSENING-CHECK be2fb7a704a7: not a loosening
LOOSENING-CHECK 83bd1b5524da: not a loosening
LOOSENING-CHECK 2346b507529b: not a loosening
LOOSENING-CHECK f343f2ab15e7: not a loosening
LOOSENING-CHECK 5aa7143e0c76: not a loosening
LOOSENING-CHECK b7459e2a4dd0: not a loosening
LOOSENING-CHECK 22d66b7ca2dc: not a loosening
LOOSENING-CHECK 1efb122a59e7: not a loosening
LOOSENING-CHECK b97b8ed86a7c: not a loosening
LOOSENING-CHECK 333f918bbaac: not a loosening
VERDICT: NOT CONVERGED
