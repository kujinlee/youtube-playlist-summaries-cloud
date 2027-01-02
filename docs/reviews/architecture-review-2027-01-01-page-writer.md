# Architecture review (Phase 6, very narrow): what a page writer says when a build fails (`explain-w5-task2`, backlog #1161, backlog #1147)

**Verdict: REDESIGN, design (b) now, design (d) after the wave.** Both findings that a repair caused came from one
thing: the failure line LOOKS at the disk (`page.is_file()`, `out.is_file()`) to choose between two sentences. Take the
look away and say one sentence that holds in every state. Two changed lines in `scripts/gen-goals-page.py`, one
docstring sentence, two cases turned, two mutation entries dropped, one re-bound and one added: the sweep gets 0.35 s
cheaper. The order of the two renames stays. The shared writer (backlog #1161) is right, and it is not for this pull
request: it is a slice of its own after wave 5. A later finding on the goals writer is declined unless it shows a
failed build that changed the page, or a state in which the new words are false.

**Subject:** `write_page`, `_compose`, `default_out`, `main` of `scripts/gen-goals-page.py` and `scripts/gen-features-page.py`,
`seed_retry`, `served_root`, `main` of `scripts/brief-compose.py`, `_replace_into` of `scripts/goal-tree.py`, the
fragment's readers, `docs/marketplace/components.json`, at `1e18ee7cb`; the rulings of rounds 1 to 3; the plan of wave 5.
**Armed by** rounds 2 and 3 (CX2-4, CL3-2), each made by the repair before it. **Runs:** one scratch folder outside
every checkout (the commit, and a copy with design (b)), `HOME` and `TMPDIR` scratch, the real generator through `main`,
Python 3.14.4 and 3.12. Port 7391 and `~/explainers` untouched. Each claim says RUN or read.

## 1. The one rule

**The page's rename is the last write, so a build that says FAILED has not changed the page; and what it says about
the disk is true in every state, so it needs no look at the disk.** The first half the code keeps (RUN: page locked
with `chflags uchg`, exit 1, the page byte for byte as it was). The second half it breaks, and each break was a repair:
round 1 added words about the fragment, round 2 found them false where no page stood and added `page.is_file()`, round
3 found that `is_file()` raises on Python 3.12, CI's pin, for a folder of mode 000 (RUN at the commit: 3.12 ends in a
`PermissionError` traceback and no FAILED line; 3.14 prints the line). A look at the disk after a failure is one more
operation on the disk that just failed: it can fail too, and its answer is one more claim (`os.path.isfile` would be the third).

## 2. Each finding: does a redesign remove it

| Finding | What it is | Verdict |
|---|---|---|
| CL1-1, CX1-1 | two renames are not one step | **survives every shape with two files.** It can be made harmless and said, no more |
| CX2-4 (made by the fix of round 1) | "already of the newer build" said where no page stood | **removed by (b)**: no sentence depends on the state |
| CL3-2 (made by the fix of round 2) | the look at the disk raises | **removed by (b)**: the look is gone (RUN, 3.12: one FAILED line) |
| CL3-1 | a page path that is a link becomes a plain file (RUN: the file the link named stays as it was) | **a choice, not a fault of this writer.** `gen-features-page.py` says it in its docstring, `goal-tree.py` writes THROUGH the link. One rule in two shapes: (d) settles it |
| CL1-4 | two copies of one writer | **only (c) or (d) removes it** |
| CX2-5, CX2-1 | an error that is no `OSError` is a traceback; a link as page root | survive; the rulings of round 2 stand (the second is `served_root`'s, backlog #783) |

**The order and the shape of the writes.** Page first, fragment second: a failure between them is a FAILED build that
changed the page; it breaks the first half of the rule. Putting the old fragment back: a third write that can fail
where the second just did, and with no earlier fragment there is nothing to put back. One file only: the fragment is
the page's source (backlog #88) and wave 5's `w5-print-out` expects it. Words that hold in every state: this is (b).

**Who reads the fragment.** RUN on `ask_answerer.py` and `explainer-serve.py`, a marked fragment alone and beside an
older page: `page_source` hands the model the fragment (newer than the page, for one build); the answerer writes
nothing into it (0 composer calls); the server never serves a fragment as a page. Read: `check-unlinked-keys.py` only reports; `check-page-types.py` and
`check-explainer-inventory.py` read tracked files, and `goals.*` is ignored by git; `page_markup.py` skips fragments.
No reader recomposes a page from a marked fragment: both mixed states are harmless, and the next build repairs them.

## 3. The designs

| | Removes | Costs | Risk to the owner's live pages |
|---|---|---|---|
| (a) leave it | nothing; CL3-2 stays a traceback in CI's Python | 0 | none new; the class stays open for round 4 |
| **(b) words that need no look** | CX2-4 and CL3-2 as a class, in the goals writer | 2 lines of code, 1 docstring sentence, 2 cases turned (27 changed lines in all); mutations −2, +1, 1 re-bound: −0.35 s | none: no write changes, only words on a failure, read by the suite alone (RUN: grep; `check-explain-waves.py` reads the FEATURES words, rule P8, and those do not change) |
| (c) shared writer now | CL1-4 and both faults of the features writer too | a new function and its cases in a wave 1 file; about 17 mutations of `gen-features-page.py` are bound to its writer, `default_out` and `main` (RUN: counted from the manifest) at 12 s each in the sweep, 13 of the goals writer at 0.35 s; re-binding is a two-file edit per entry | the features page is rebuilt by a hook on the owner's machine; its FAILED words are a contract of the wave 3 instrument; 29 s of sweep to spare |
| (d) shared writer after the wave | the same as (c) | the same, with the sweep's limit settled first | the same, in a slice that holds nothing else |

**Why not (c) now.** Read, plan of wave 5: Tasks 3, 5 and 6 edit `gen-goals-page.py`; none names `write_page`, `_compose` or
`default_out` of either generator. Nothing later reopens the writer, and (c) adds a review loop over the features page.

## 4. The verdict, to build: (b), in the pull request of Tasks 2 and 3

A patch against `1e18ee7cb`, RUN: `/Users/kujinlee/.claude-tmp/claude-501/s/196330124831/scratchpad/page-writer-design-b.patch`.
1. `write_page`, the `except OSError` of the second rename: drop the line `left = ...` and return
   `f"{' '.join(str(exc).split())}; the fragment {beside} is of this build, and the page is not"`.
2. `main`: `print(f"FAILED — this build put no page at {out}: {failed}", file=sys.stderr)`. No `is_file`.
3. Docstring of `write_page` (not in the patch): for "the page is as it was ... names that fragment" write "no page was
   put in place, whatever stands at its path, and the fragment beside it is of this build. The reason says so in the same
   words in every state, with no look at the disk". Add: "A page that is a symlink is replaced by a file; what the link named is left as it was."
4. Cases. "a failed build names the page it did not write ...": the line starts `FAILED — this build put no page at
   <w>/hm/explainers/goals.html: `. The second-rename case, renamed "... an earlier page is as it was, and the run says
   the same words whatever is at the page's path: no page was put there, and the fragment is of this build": all three
   starts expect the one line `FAILED — this build put no page at <w>/hm/explainers/goals.html: no room for it; the
   fragment <w>/hm/explainers/goals.fragment.html is of this build, and the page is not`, without "kept", "newer", "alone".
5. `scripts/mutations/gen-goals-page.json`. DROP "a fragment that stands alone is said to be newer than its page" and
   "a folder with the page's name is called a page that was kept" (anchors gone). RE-BIND "a second rename that fails
   does not name the fragment" to the new return line, edit `raise`, the renamed case. ADD "a failed build's line is chosen
   by a look at the page's path": step 2's `print` replaced by today's line, that case. Then `check-plan-code.py --anchors .`.
6. Backlog #1161 stays OPEN, amended: CL3-2 closed by this change; it gains the rule of §1, CL3-1 as the one choice
   the shared writer makes for all writers (replace the link, or write through it as `goal-tree.py` does), fault 1 of
   the features writer (RUN here: page locked, `FAILED — [Errno 1] ...; <page> is kept as it was`, the fragment already
   new and not named), and the shape of (d) below.

**RUN, the copy with (b):** the suite 138 of 138 on 3.14 and 3.12 (at the commit: 138 of 138); before the cases were
turned, exactly those two red. Through `main`: a folder at the page's path, a locked page, a folder of mode 000 on both
Pythons, a folder at the fragment's path: each one FAILED line, exit 1, no traceback, true of the disk listed after.
The re-bound mutation: red, that one case. The added one: red, both cases. **Not added:** a case for the mode 000
folder; with the look gone it could go red only on Python 3.12, and a case that cannot fail where it runs is no case.

**(d), the shared writer, after wave 5.** What thrashed is the placing of the pair, not the composing: the features
writer falls back to a page without a tray, the goals writer must not, and that difference is right. Share only the
placing: `place_pair(private, page) -> str` and `folder_locked` in `scripts/page_chrome.py`, returning "" or the reason
in the words of step 1. `page_chrome.py` is in `explain-wave-1`, every later subset holds it, and both generators,
`goal-tree.py`, `gen-backlog-page.py` and `brief-compose.py` import it already (read): a project with wave 3 and no
goals generator still builds. A new file is a new component in five subsets and a new mutation target, which the plan
forbids. Not `brief-compose.py`: the features writer must write when the composer is absent. The features words stay as
they are (`FAILED — <reason>; <page> is kept as it was`) unless rule P8 of `check-explain-waves.py` moves in the same slice.

## 5. The bound, and what would show this wrong
(b) changes what one generator SAYS. Two renames stay two steps; a killed run still leaves its dot folder; the
features writer keeps both its faults until (d). For one build the answerer may read a fragment newer than its page.

- A reader that builds or changes a PAGE from a fragment with the regenerated mark: then "new fragment, old page" is
  not harmless and the order of the renames is open again.
- `os.replace` raising after the rename took effect: then "this build put no page" is false. Not seen; no network disk tried.
- A later task of wave 5 that edits either writer: then (d) moves forward into that task.
- **NOT RUN:** (c) or (d) in code (costs read from the manifests and `sweep-costs.json`); the sweep; fault 2 of the features
  writer (read from round 1); Linux; a run as root; the server over HTTP; what a case adds to `page_chrome.py`'s 348 mutations.
