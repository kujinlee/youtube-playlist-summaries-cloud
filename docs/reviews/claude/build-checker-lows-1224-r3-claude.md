Reviewed head: 681e46fa11cddeecb30a781be442bab28bbfd0fc

# Checker lows (backlog #995, #990, #965, #945, #946, #955): round 3, Claude half

Subject: `git diff 153bf780c HEAD`. "Old" below is 153bf780c and "new" is HEAD, each run from its own scratch copy.

Suites, run in the worktree with a temporary HOME, all rc 0: backlog_status 106/106, gen-status-ask-page 28/28,
check-reference-namespace 79/79, check-unlinked-keys 50/50, check-transcript-references 29/29, regen-pages 170/170,
prune-merged-worktrees 182/182.

## Findings

### CL-1 MINOR: the pin comment says the opposite of the mutation it counts

- **Where:** `scripts/mutations/expected_mutations.py`, the comment on the `scripts/backlog_status.py` pin (119).
- **Input:** read the comment beside the last "checker-lows" entry of `scripts/mutations/backlog_status.json`.
- **What happens:** the comment gives the third added mutation as leading zeros counted as digits "by the row reader".
  681e46fa1 turned that entry round. It is now "a row number's leading zeros are stripped before its digits are
  counted" (`m.group(1).lstrip("0")`), because counting them is now the correct behaviour.
- **What should happen:** the comment names the entry as it is: the row reader strips the zeros before it counts.
- **Evidence:** both texts read at HEAD. The entry itself is sound: it was run and dies by its named case.
- **FIX-INDUCED:** yes (681e46fa1 changed the manifest and not this comment).

### CL-2 MINOR: a pin comment describes a mutation as it was before round 1

- **Where:** the same file, the comment on the `scripts/check-unlinked-keys.py` pin (31).
- **Input:** read it beside the entry "backlog #945: the reader hides a URL's fragments from the shared rule".
- **What happens:** the comment says "the reader hides a URL's `=` from the shared rule". The entry passes `set()` in
  place of the fragments; the reader no longer handles the `=` at all.
- **What should happen:** "hides a URL's fragments".
- **Evidence:** both texts read at HEAD. The entry was run and dies by its named case.
- **FIX-INDUCED:** no; from 2f8ffe743, which re-anchored the entry.

Neither finding changes what any gate accepts or refuses.

## Held

- **A (#995).** 2,500 generated backlog, record and ask worlds were run old against new, after 1,500 with more broken
  rows. Nothing in the new code raised anything but `ValueError` or its subclass `Unread`. The only rows newly refused
  have more than six digits as written. Runs that newly write are those where one over-long answer number used to crash
  the whole run; the other answers are now applied, as the row intends. Arabic-Indic and full-width digits read as before.
  Note: `gen-backlog-page.py`'s own `parse` still gets `int()`'s raw `ValueError` for a 4,301-digit row. That file is
  not in this diff, and backlog_status never passes it such a row.
- **B (#990).** Every command over 11 row shapes in a scratch repository, and the generated worlds, gave an answer or
  CANNOT RUN. 384 old `ShapeError` tracebacks are now rc 2 with nothing written. The two scripts that catch `ShapeError`
  by name (`check-features.py`, `check-reference-namespace.py`) call the parser themselves and still receive it.
- **C (#965), real git.** An absent file is None. A present file, an empty one, a symlink, `a*b`, `é`, and a call from a
  subdirectory give the text. A glob is taken literally. A missing or corrupt tree or blob, a partial clone whose origin
  is gone, and a submodule raise a `ValueError` naming the ref, the file and git's words. A shallow clone reads. A
  time-out is reported. A directory still returns git's listing, as before.
- **D (#945).** Whole repository, 120,121 lines and 139 HTML files: 34 findings gone and none added, all 34 a fragment
  inside a URL. In shapes that occur in no file, a key glued to a URL whose query has begun, by a mark not in the closing
  list, is missed; that is the docstring's stated bound.
- **E (#946).** `main` was driven old and new through CANNOT RUN, a crash and a failing generator, with the page written
  long before, just before, just after and at once after the start, and the system clock 0 s and 5 s ahead. A page older
  than the start shows the banner in every path that did before (300 of 300 on the real clock). With the clock 5 s ahead,
  a page rebuilt after the start wrongly showed it in the old code and does not in the new. With no usable temporary
  folder, the start falls back to the system clock. A failing generator still marks its page without a start.
  `explainer-serve.py`'s own `began_ns` still uses the system clock; that is backlog #1056, already filed.
- **F (#955).** Dropping the `--not` clause turns exactly three cases red, all about the `direct` worktree. Eight product
  breaks were run with the old and the new `_MadeHere` condition: no break that the old fixture showed goes unseen by the
  new one. Ignoring `rev-list`'s exit code is seen by neither, as before. With real git, a branch whose only commit came
  from `git revert` or `git am` is KEPT, as the bound says. A commit, a cherry-pick, a merge, `revert -n` with a commit,
  and an amended revert count as the branch's own.
- **G.** All 122 pins equal their entry counts and `check-plan-code.py --anchors .` resolves all 10,088 entries once.
  Every new or changed entry of the six manifests was run on a scratch copy and dies by the case it names. Each new or
  changed case was also broken by hand. Two hand-made breaks stayed green, and neither is a defect: removing `--full-tree`
  (it matters only for a `root` below the top folder, which no caller passes), and `origin/master~1` for `origin/master`
  in `own_commit`.
- **I.** 300,000 generated texts agree with an independently written URL rule. 109,427 of them hold no URL, and there the
  old and new answers are identical. 80,000 repeats of each shape take at most 0.36 s, growing linearly. A row number is
  counted as written by every backlog_status reader; an answer's leading zeros are ignored.
- **H.** Apart from CL-1 and CL-2, the changed comments, docstrings and messages match the behaviour measured above.

## Not checked

- Linux's coarse file clock itself: this machine is macOS, so the lag was made by moving `time.time_ns`.
- A network file system with its own clock, which `file_clock_ns` states as a bound.
- `--verify` from the command line against a record that has landed rows: the scratch repository did not reach that state.
  `verify()` was exercised directly in the generated worlds.
- The regen-pages mutants ran in a scratch copy without the hook files. Seven cases there are red without any mutant,
  including the suite's crash case, so only reds beyond those seven were counted. A case after the crash did not run.
- The full mutation sweep, which the brief rules out.

VERDICT: CONVERGED
