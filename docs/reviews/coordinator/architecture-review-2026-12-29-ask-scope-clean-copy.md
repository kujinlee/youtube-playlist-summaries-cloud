# Architecture review (Phase 6, narrow): the Ask answerer reads a clean copy of the commit (`ask-scope`, backlog #1116)

**Verdict: BUILD WITH NAMED CHANGES.** The route is right: a folder that holds only what the commit holds has nothing
to forget, and all four round-3 inputs are absent from it. The proposal as written leaves the WAY the copy is made
open, and the obvious way (`git archive`) puts bytes into the copy that are not in the commit. Six changes, section 8.

**Subject:** `scripts/ask_answerer.py` at `e093db517` (`NEVER_READ` to `run_headless`, `build_prompt`, `repo_facts`,
`page_source`, `served_copy`, `answer_one`, their cases), row #1116, rounds 1 to 3. **Armed by** rounds 2 and 3, each
with a fold-caused finding in `repo_facts`. **Runs:** throwaway repositories of made-up files in one scratch folder,
now deleted; macOS; a reference writer of 40 lines I wrote for the purpose. No real `claude` run.
## 1. Can anything that is not in the commit reach the copy?
Yes with `git archive`. No with raw blobs, once three things are fixed. Every row below was RUN.
| Input (made up) | `git archive HEAD` piped to `tar -x` | `ls-tree -r -z` + `cat-file --batch`, clean environment |
|---|---|---|
| tracked `vault.txt` holding `CIPHERTEXT`, `filter=crypt` in the tree, a smudge command in config | copy holds `PLAINTEXT-SECRET` | holds `CIPHERTEXT` |
| a filter named only in `.git/info/attributes` (untracked) | applied: a line the commit lacks | not applied |
| a replace ref on a tracked blob | the REPLACEMENT's text | the commit's text, with `--no-replace-objects` |
| `export-subst`, `ident`, `text eol=crlf` | author name and id filled in, `$Id$` expanded, CRLF written | raw bytes |
| `export-ignore` | file left out (narrows only) | file present |
| a link to `/etc/hosts` | the link is written, target outside | never written (mode 120000 skipped) |
| `docs/a`, `Docs/a`, `DOCS/A` in one commit | one folder, later entry overwrites | first spelling written, 2 skipped, no crash |
| an edit to `.gitattributes` in the working folder | not applied | not applied |

The first row is the finding: a secret kept encrypted in git is DECRYPTED into the copy by `git archive`. A filter
can also run any program and reach the network (large-file storage does). So: raw blobs.

Three faults of the raw route, each RUN, each with its fix:
- **Replace refs.** Plain `git cat-file blob HEAD:plain.txt` printed the replacement. Fix: `--no-replace-objects`.
- **Inherited variables.** With `GIT_DIR` set by a parent, `git -C <repo> rev-parse HEAD` named ANOTHER repository's
  commit. Fix: each `GIT_*` name is removed from the environment of every git call. The same run under `GIT_DIR`,
  `GIT_INDEX_FILE` and `GIT_WORK_TREE` then gave the right commit and files. The index is never read.
- **Names.** `git ls-tree -r -z` prints `..`, `../../escape` and `/abs` from a hand-made tree unchanged. Fix: a name
  with an empty, `.` or `..` part is not written. RUN: nothing appeared outside the folder.
Alternates and a partial clone are no fault: an object is named by the hash of its bytes. A missing one must fail,
not be fetched: `GIT_NO_LAZY_FETCH=1`. NOT RUN.
## 2. Are the rules simple enough to be right?
Allow: ONE rule, `Read(//<copy>/**)`, the copy's real path. The served folder is the working folder, as today.
Deny: `NEVER_READ` at any depth, unchanged. Nothing else. No rule names the repository's path, so a pattern
character in that path no longer matters, and the command line no longer grows with the working folder.
- **The in-flight ledger is COPIED IN**, to `<copy>/.claude/inflight.jsonl`. As one allowed file it would be the only
  rule naming the working folder. Copied, the prompt's path is unchanged and the file is as old as the CONTEXT block.
- **A read through the repository's real path:** no rule allows it, so headless it should be refused. ⚠ NOT RUN, and
  not shown by row #1116 either: its refusals inside the repository were all made by deny rules. The served folder
  in use lies INSIDE the repository (`.gitignore` names `docs/explainers/.ask/`). Whether the CLI treats the top of
  the checkout around its working folder as readable is the one open fact. Gate G1, section 9.
- **A served folder inside the repository:** its files, untracked ones included, are readable. The owner's decision.
- **`~/explainers`, a symbolic link:** unchanged (`root.resolve()`). The copy's path must be resolved too:
  `tempfile.gettempdir()` here is `/var/folders/...`, its real path `/private/var/folders/...`.
## 3. Where the folder lives, who removes it, how many
- **The system's temporary folder**, by `mkdtemp`, mode 0700, named `ask-copy-<pid>-XXXX`. Not `<root>/.ask/tmp`: that
  is inside the served folder and, here, inside the working tree, where 9,259 new files a question are watched.
- **Removed by `answer_one` in a `finally`**, beside `served_copy`'s. That covers a failure, a stop (`Stopped`) and an
  unforeseen exception. Removing the real copy took 1.8 s.
- **A killed watcher leaves one folder.** At each start, and before each copy, remove every `ask-copy-<pid>-*` there
  whose pid is not alive (`pid_alive` exists). ⚠ Bound: a later start with another `TMPDIR` does not find it.
- **Disk full:** the write raises, the question fails with the reason, the `finally` removes the part. The run starts
  only after every blob is written and `cat-file` exited 0.
- **One copy per question.** A copy kept per commit id is 118 MB of state that anything can change between two
  questions; proving it unchanged is the list problem again. Questions are rare (cap: 40 a day), 2.8 s each.
## 4. The time, and a failure
MEASURED on this repository at `e093db517`, once, warm: the reference writer wrote 9,259 files, 118 MB, in 2.8 s
(9,315 tree entries less 18 links and 38 names left out). The proposal's `git archive` plus unpacking was 4.0 s.
- The copy is made BEFORE the `run` line is recorded: it does not count against the 240 s limit, and no token is
  counted for it. Its own limit: 60 s for the whole copy, git calls included, the child killed on a stop.
- Every failure (no git, no commit, the limit, a write error, a bad reply from `cat-file`) raises `_Failure`:
  "a clean copy of commit <id> could not be made (<why>), so no run was started". The page shows NOT ANSWERED.
- ⛔ There is no second route: no code path builds the argv with the working folder in the copy's place.
## 5. What the reader loses, and what the prompt must say
- **Lost:** uncommitted edits, staged files, files git does not track, submodule files. The served page is not lost.
  The stamp already says `Read at commit <id> (<branch>)`; with the copy that becomes true. Add: "uncommitted
  changes were not read."
- **The prompt:** "The repository's files are a copy of commit <id> at <copy>. Uncommitted changes are not in it.
  Give Read the full path. In your answer name a file by its path BELOW that folder, never the folder."
- **And the script:** before the answer is rendered, the copy's path plus `/` is removed from the text, in both
  spellings (`/var/...` and `/private/var/...`). A path that outlives the folder is worse than none.
## 6. Is there a simpler design?
None that closes all four. **The needed files only:** the model chooses what to read during the run, so the set is
not known before. **One allow rule per tracked file:** 9,315 rules pass the command-line limit, and each names a path
in the working folder, where a tracked name can be a folder, a link or an edited file: rounds 2 and 3 again.
**`git worktree add --detach`:** writes into `.git`, applies filters, writes links. **`git archive`:** section 1.
## 7. What is deleted, by name
- **Code:** all of `readable` but its last line (the deny loop, `top`, `rule`, `shut`); `_LITERAL`; in `repo_facts`
  the lists `others` and `index`, `is_folder`, and the keys `untracked` and `tree`; in `no_run` the clause on
  `untracked` and the check of the repository's path (it moves to the copy's path); two `git ls-files` calls a question.
- **Cases** (11, by their line at `e093db517`): 1791, 1797, 1800, 1804, 1807, 1811, 1837, 1839, 1850, 1854, 2262.
  Kept and reshaped: 1781, 1852, 1859, 1864, 2268, 2276.
- **Mutations** (12 of 21 on this row): "only the last untracked entry is refused"; "an untracked file in the served
  folder is refused"; "a folder that only begins like the served folder is taken for it"; "a folder above the served
  folder is refused, and the pages with it"; both "an untracked name no rule can say ..."; "a name that ends in a space
  is written as a rule"; "git's names are trimmed"; "a submodule is not listed"; "a run starts with no list of the
  untracked files"; "a tracked name that is now a folder is not listed"; "a name the index holds twice is listed twice".
- **Texts:** the header's step 2; the prompt's "Refused: files git does not track (the served folder's can be read)";
  §6b's "refused too: other files git does not track"; in row #1116 the bounds "an untracked file made after the run's
  list was read", "a top folder holding an untracked entry that cannot be refused" and `Argument list too long`. Code is about even (some 40 lines out, 45 in); cases, mutations, bounds go down.
## 8. The named changes, and the design to build
(1) Raw blobs, never `git archive` or a checkout. (2) Every git call: `GIT_*` removed from the environment,
`GIT_NO_LAZY_FETCH=1`, `--no-replace-objects`. (3) The writer refuses bad names and never follows or writes a link.
(4) The in-flight ledger is copied in; the allow list is one rule. (5) The copy lives in the system's temporary
folder, with its own 60 s limit. (6) The script removes the copy's path from the answer; prompt and stamp say what was read.
**The design, per question, after the claim and the caps:**
1. Resolve `HEAD^{commit}` once to a full id, in `deps.repo`, clean environment. The stamp, the log lines and the
   copy all use that id. No id: `_Failure`, no run.
2. Remove leftovers of dead pids. `mkdtemp` `ask-copy-<pid>-` in the real path of the temporary folder. If that path
   holds a pattern character or a part matching `NEVER_READ`: `_Failure`.
3. List the tree by that id, names as BYTES. Keep an entry only if it is a blob of mode 100644 or 100755, no part of
   its name is empty, `.` or `..`, its first part is not `.claude`, and no part matches `NEVER_READ` (letter case
   ignored). Links (120000) and submodules (160000) are never kept.
4. Feed the kept ids to ONE `cat-file --batch`. For each reply check the id and the type `blob`, make the folders,
   open with `O_CREAT|O_EXCL|O_NOFOLLOW`, mode 0600, write. A name the disk refuses or already holds is skipped and
   counted; any other error, a wrong reply, a non-zero exit or 60 s is `_Failure`.
5. Copy `<repo>/.claude/inflight.jsonl` to the same place in the copy, if it is a regular file (`O_NOFOLLOW`).
6. Record `run`. Start `claude -p` in the served folder with allow `Read(//<copy>/**)` and deny `NEVER_READ`.
7. `finally`: remove the copy. Then strip its path from the answer, render, write, record as today.
## 9. The cases it needs (each fails on the observation named)
| Case | Fails if | Closes |
|---|---|---|
| K1 a smudge filter in the tree's attributes and one in `info/attributes` | the copy holds a byte the blob lacks | new (section 1) |
| K2 a replace ref on a tracked blob | the copy holds the replacement | new |
| K3 parent sets `GIT_DIR`, `GIT_INDEX_FILE`, `GIT_WORK_TREE` | the id or the file set differs from the plain run | r3 CX-4 |
| K4 an untracked file, an ignored one, a staged one, an edit; `core.ignoreCase` set | any of the four is in the copy | r1 CX-1, CL-1; r3 CX-2 |
| K5 a tracked file replaced by a folder with a file in it | that file is in the copy | r2 CL2-1; r3 CX-1 |
| K6 a submodule replaced by a file; a link to a path outside | anything exists at either name | r3 CX-3 |
| K7 a hand-made tree naming `..`, `../../x`, `/abs` | a file appears outside the copy | new |
| K8 two names that differ in letter case | the writer raises, or the file holds bytes of neither blob | new |
| K9 the argv, in a repository whose path holds `*` and with 5,000 untracked files | any rule names the repository's path, or the argv grows | r1 CX-2; r2 CL2-3 |
| K10 no git, a slow git, no commit, a write error | the stand-in program is started, or a run is counted | r1 CX-4; r2 CL2-4 |
| K11 after answered, failed, stopped, an exception; a dead pid's leftover; a live pid's folder | a folder remains, or a live one is removed | new |
| K12 the ledger copied in; a link at its name | the copy's ledger differs, or the link is followed | r1 |
| K13 an answer naming `<copy>/scripts/x.py` | the page holds the copy's path | new |
| K14 an untracked page in the served folder | the run is refused it by a rule | r2 CL2-2; owner's decision |
**G1, by hand with the real CLI, recorded with its version, before the PR:** served folder inside a throwaway
repository. Fails if a read of `<repo>/x.txt` through the real path (no rule) returns text, or if a read in the copy
is refused. K5's non-UTF-8 name and K8 on a disk that keeps case apart need Linux.
## 10. What would show this verdict wrong
- G1 returns text for the repository's real path. Then the working folder must move OUT of the repository: start the
  run in the copy and allow the served folder by one rule. The rest of the design stands.
- A raw-blob copy is shown to hold bytes the commit lacks. Then the route itself is wrong, not a detail of it.
- The copy takes over 10 s as a rule on this repository. Then one copy per question is the wrong grain.
**NOT RUN:** any real `claude`; Linux; a full disk; a partial clone; alternates; a kill mid-copy. One warm timing. Rule matching by the CLI is taken from row #1116's recorded runs.
## 11. Gate G1, run by the coordinator after this review (2026-12-29, Claude Code 2.1.358, model alias `sonnet`)
**Passed.** One real run, made-up files, the served folder inside a throwaway repository, one allow rule (the copy). Refused: a file at the top of
the repository, a file in its `docs/`, and `.env.local` in the served folder and in the copy. Read: the served page and a file of the copy.
The other arrangement (start in the copy, the served folder allowed by a rule) gave the same six results, so the design of section 8 stands.
