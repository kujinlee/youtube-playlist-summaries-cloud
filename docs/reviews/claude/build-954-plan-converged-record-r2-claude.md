Reviewed head: 79210c5e1a104cd78f8c1df0a1d64d2462e8312f

# build-954-plan-converged-record r2, Claude half

Subject: `git diff ab5a8ba71 HEAD`, backlog #954, most weight on 79210c5e1. The suite was run with a temporary HOME:
`check-plan-gate-marker.py --self-test`, 100 of 100 passed, 22.9 s under load. All worlds are small git repositories in
scratch, driven through the two real hooks and `report`, removed afterwards. All 91 manifest entries and 16 mutants of my
own were run by hand on scratch copies of the four files; `check-plan-code.py --mutate` was not used. The Codex half of
this round was in the tree and was not opened.

No BLOCKER. Three MAJOR, four MINOR.

## Findings

### CL-1 MAJOR: a shipped mutation no longer goes red, because the fold's new check refuses its world for another reason
- FIX-INDUCED: yes (point 5 of the ruling, the "no file content" check in `on_master`)
- Where: `scripts/mutations/check-plan-gate-marker.json`, "folders below the rounds are not read"; case "a newer round in
  a folder below is not missed".
- Input: the entry's own edit, `"ls-tree", "-r", "-z"` to `"ls-tree", "-z"`.
- What happens: 100 of 100 green, in two separate runs. Without `-r` git lists the folder as a tree object, and the new
  check answers `could not determine: git has no file content for docs/reviews/coordinator/old: 4a99e55f... tree 56`.
  The case asks only for dispatch 2, so it passes for a reason that is not the one in its name.
- What should happen: the case asserts the reason (`refuses(..., NEWER)`), so that the entry goes red again. As it stands
  the sweep will report this entry as not caught, and the "91 mutations" in the sweep rows include one that proves nothing.
- Siblings searched: the other 90 entries go red with their `expect` among the red cases. 65 turn exactly one case red;
  25 turn 2 to 24 cases red, the named one included.

### CL-2 MAJOR: when refs/remotes/origin/master is absent, a local branch or tag of that name stands in for it
- FIX-INDUCED: no
- Where: `on_master`, `git(root, "ls-tree", ..., MASTER, ...)`. git resolves the name by its search rules, so with no such
  ref it goes on to `refs/refs/remotes/origin/master`, `refs/tags/refs/remotes/origin/master` and
  `refs/heads/refs/remotes/origin/master`.
- Input: a repository without the remote-tracking ref; the plan and a recording round are only committed locally.
  Dispatch is 2 ("git ls-tree failed with 128"). Then one ordinary command: `git branch refs/remotes/origin/master`.
- What happens: `for-each-ref` shows only `refs/heads/master` and `refs/heads/refs/remotes/origin/master`; the answer is
  `FINISHED`, dispatch 0. The same with a tag of that name, and with `refs/refs/remotes/origin/master`.
- What should happen: a refusal. `git show-ref --verify refs/remotes/origin/master` takes the exact name only (it exits
  128 in this world); read the commit id from it and give that id to `ls-tree`.
- Severity, stated openly: the literal BLOCKER sentence is met, as it was for r1's CX-1. I follow that ruling's reasoning.
  It needs two things at once: no remote-tracking ref (a renamed remote, a one-branch clone, a pruned ref), and a mistyped
  branch or tag. No planted object is needed, only an ordinary command. While the real ref exists it wins: tested with
  all of these names present at once, dispatch 2.

### CL-3 MAJOR: six more weakenings that open the gate leave the suite at 100/100, four of them in the fold's new rule
- FIX-INDUCED: yes for the first five rows (rule and cases written by the fold), no for the last
- Where: `read_round`, `MASTER`; cases "a file not named as a round cannot be placed ...", "a round that could be of two
  subjects cannot be placed in either".
- For each, the shipped code answers exit 1 on the world named, and the mutant answers exit 0.

| Edit | World where it wrongly passes |
|---|---|
| an off-pattern file counts only when its name starts with the subject | `notes.md` declaring `subject: demo-plan` |
| an off-pattern file is placed by its header's `round:` | `demo-plan-r1.md`, header round 1, beside a record in r2 |
| an off-pattern file counts only at the top level | `old/notes.md` declaring the subject |
| an off-pattern file counts only when it has a `round:` line | a header with `subject:` alone |
| `exc.candidates` becomes `exc.candidates[-1:]` | subject `demo`, unplaceable `demo-r4-plan-r3-coordinator.md` (candidates `demo`, `demo-r4-plan`) |
| `MASTER = "origin/master"` | a local branch named `origin/master` that holds a record |

- Why: all four names in `off` begin with `demo-plan`, lie at the top level and carry `round: 10` against a record at 9.
  The "in either" case tests only the second of the two subjects, so the fold closed CL-1's example (`[:1]`) and not its
  mirror. No case has a local ref competing with origin/master.
- What should happen: vary `off` in name, folder and round number; test both candidates; add the competing-ref world, which
  also serves CL-2. The shipped code is right in all six. MAJOR follows r1's ruling on the same class (its CL-1).

### CL-4 MINOR: followed literally, the text deletes a marker whose only line is a plan line of an unknown shape
- FIX-INDUCED: no (r1's CX-2 fix named one kind of unreadable line; the class stayed)
- Where: `block-implementation-before-plan-gate.sh`, "Delete the file itself only when it has no "plan: " line and no
  "unreadable plan path" line left"; the same condition in `docs/process-checklists.md`.
- Input: a marker holding only `  plan: <path>`, or `plan:<path>`, of an unreviewed plan.
- What happens: the refusal says "the marker has a line this check does not know" and gives no way to resolve it. Both
  conditions for deleting the file hold, and deleting it removes the only trace of that plan.
- What should happen: delete the file only when no line is left but `armed: ` and `clears when: `; a line of an unknown kind
  is resolved like an unreadable one. MINOR because the hooks never write such a line; only a hand edit does, though the
  text does ask people to edit this file by hand.
- Sibling: a plan that was deleted or renamed gives "the file on disk cannot be read", and the text names only a removed
  worktree. The way out is the same, so a few words are enough.

### CL-5 MINOR: an off-pattern file whose header names the subject is still missed in several spellings
- FIX-INDUCED: no (before the fold every such file was missed)
- Where: `read_round`, through `declared_subject`; docstring rule (c) and BOUNDS.
- Input, beside a good record: an off-pattern file with `"subject": demo-plan`, `subject : demo-plan`, an indented key,
  `Subject:`, `Demo-Plan`, CRLF line ends, a `yml` fence, the header as the second yaml block, or one byte that is not UTF-8.
- What happens: `FINISHED`, dispatch 0. Quoted values, a trailing comment and a subfolder are seen and refuse.
- What should happen: one sentence in the bounds. The present one speaks only of a second record in another spelling.
- Size today: on origin/master 97 off-pattern files give no subject. Seven have a line starting with `Subject:`; the four I
  opened use it in prose, not in a header.

### CL-6 MINOR: a fence line with words after it cuts the header short unseen
- FIX-INDUCED: no
- Where: `read_head`, `if not body.endswith("\n")`, which catches a ``` only when it is not at the start of a line.
- Input: after the record, inside the header, a line "``` note" and then `fixes_nontrivial: true`. In Markdown such a line
  does not close the block, so a reader sees one header with that key twice.
- What happens: `FINISHED`, dispatch 0, though the docstring of `read_head` says the header is read WHOLE.
- What should happen: refuse when the closing fence has anything after it on its line, or name it in the bounds.

### CL-7 MINOR: two round files whose names are not UTF-8 collapse into one, and the later hides the earlier
- FIX-INDUCED: no
- Where: `on_master`, `.decode("utf-8", "replace")` and then `ids = {path: ...}`.
- Input: `n\xfe.md` declaring `subject: demo-plan` and `n\xff.md` declaring another subject, both on origin/master.
- What happens: both names become the same text, the first file is never read, dispatch 0. The first should refuse.
- What should happen: decode with `surrogateescape`, then escape the name when it is printed. Very unlikely in practice.

## Held

- **A.** CX-1/CL-3: a replaced blob, tree or commit is not followed, also with `core.useReplaceRefs=true` and with
  `GIT_REPLACE_REF_BASE` set; making the variable apply to only one of the two git calls goes red. CX-2: held for unreadable
  lines (CL-4 is the neighbour). r1's CL-1: its five examples go red; the neighbours are CL-3 above. r1's CL-2: held for the
  shapes listed in CL-5. r1's CL-4, CL-6: the text names both cases. r1's CL-5: missing, submodule and tree entries give a
  reason. r1's CL-7, CL-8: the docstring says what the ruling asked.
- **B.** A graft; `core.quotePath`, `ignoreCase`, `bare`, `worktree`, `abbrev`, `color.ui`, `i18n.logOutputEncoding` and
  `extensions.partialClone`; and `PYTHONIOENCODING`, `PYTHONOPTIMIZE`, `LC_ALL=C`: no wrong pass, and a good plan still
  passes. `PYTHONVERBOSE` refuses a good plan, which is safe. A loose object overwritten by hand with another object's bytes
  is believed, since `cat-file` does not check the hash; that takes a planted file, not an accident, so it is not a finding.
- **C.** On the real origin/master exactly one off-pattern file declares a subject (`status-s2a-ask-p6-fold.md`), as the
  commit message says, and no other round with a subject is unplaceable. A foreign or older file that declares the subject
  does block the plan until it is renamed or corrected; the refusal names the file, so there is a way out.
- **D.** Names with a space, tab or newline, an empty file, a symlink, a corrupt object and a body that imitates a batch
  header: the reader stays in step and no exception escaped. A partial clone fetches the missing blobs and passes; with its
  remote gone it gives a reason. So in a partial clone the hook can reach the network.
- **E.** Unfinished, edited, proceeded and removed-worktree states: the text gives a way out that keeps other plans' lines.
- **F.** Tab, CR, trailing blank, `converged_plan :`, a quoted key, a quoted key with inner blanks and a `..` path are
  refused. Paths with a space, a nested folder or a composed letter pass. Another letter case, and a decomposed name where
  git holds the composed one, refuse. A second record behind a YAML anchor or in a second block is not seen, as bounded.
- **G.** Of my 16 mutants 7 go red and 9 stay green. Six of the nine are CL-3. For the other three (decoding a round with
  `replace`, stripping only quotes from a repeated key, matching the plan's path in place of its file name) I found no
  wrong pass; the last two were run on one world each.
- **H.** The sweep arithmetic is right: 34 x 15 = 510, 80 x 18 = 1,440, 93 x 23 = 2,139; 68 + 23 = 91 entries. The suite's
  22.9 s here agrees with the stated price.

## Not checked

- **B:** alternates and git include files were not run.
- **D:** a sha256 repository only through the suite's own case.
- **E:** the unreadable-line steps were read, not acted out end to end.
- **H:** the timings behind the 1.3 scale in `sweep-costs.json` were not measured again.
- The harness's own time limit for the dispatch hook, as in round 1.

VERDICT: NOT CONVERGED
