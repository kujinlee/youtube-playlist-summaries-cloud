Reviewed head: 359289b95bdf588391407e4a7c9f9f335bb0301e

# Review r5 of backlog #475 slice S2: the Claude half (adversarial)

Subject: the r4 retreat, `git diff d8f4c8907..a5bbaf98c` (no title is read; every back-link shows its file
name). 359289b95 changes only backlog rows #766 and #838 (sweep evidence) and was checked for that only. The whole
slice (`git diff origin/master..HEAD`) was read where the retreat touches it. Spec: plan
`docs/superpowers/plans/2026-12-12-explainer-subject-backlinks.md`, Tasks 3 and 4 and Global constraints.

Mandate: try to refute that the retreat is correct. Result: the code is correct and its cases discriminate. Three
LOW findings remain: two backlog rows and one test input, plus the plan lines that go with it. All three are
stale text or a test input the retreat left behind. None is a wrong page.

## Findings

### R5-CL-L1: LOW. Backlog #958 states a title reader that no longer exists
- **File:** `docs/backlog.md:932` (row 958).
- **Failure scenario:** the row says "The S2 title reader (Phase 6 redesign) refuses such a title, so the back-link
  falls back to the file name". Since a5bbaf98c there is no title reader. A back-link shows the file name in every
  case, and the reason is that no title is read, not that a title was refused. Someone triaging #958 would think
  the composer's unescaped title still reaches a reader. In fact it now reaches no consumer in this repository
  except the browser tab.
- **Evidence:** `grep -rn page_title scripts/` finds only historical comments in `expected_mutations.py` and
  `sweep-growth.jsonl`. `subject_pages` (`scripts/page_markup.py`, the `found.setdefault(subj, []).append(name)` line)
  lists names only. a5bbaf98c updated row #957's closure but left #958 unchanged.
- **Fix:** reword #958's middle sentence: since the r4 retreat no back-link reads the title, so the stray markup only
  affects the page's own head.
- **fix_induced:** yes. **Component:** backlog rows (docs).

### R5-CL-L2: LOW. Backlog #959's proposed fix is the design the retreat just retracted
- **File:** `docs/backlog.md:933` (row 959).
- **Failure scenario:** **Fix:** "apply the same rule as the S2 title reader: accept a declaration only in the frame
  the composer writes". That rule was `_TITLE_FRAME`. r4 (R4-CX-H1) falsified it with an unterminated attribute quote
  (`<meta x='><title>T</title>`), and a5bbaf98c deleted it under *Stop condition* (4). A subject reader built the same
  way inherits the same falsifier: `<meta x='><meta name="subject" content="backlog #7">` would be accepted while a
  browser builds no such meta. The row now points the next builder at a mechanism this slice has shown to be wrong
  and has removed.
- **Evidence:** `docs/reviews/codex/subject-s2-backlinks-r4-codex.md` (H1). The architecture review's *Stop
  condition* (4). Row #959's text is unchanged across d8f4c8907..HEAD.
- **Fix:** amend #959's Fix. It should not cite the deleted frame rule. It should state that the title reader was
  retracted because of an unterminated-quote input, and it should require that falsifier as a case for any
  frame-shaped subject reader. The row is open and filed, so this is a hypothesis to correct, not code.
- **fix_induced:** yes (a5bbaf98c made the row's referent a retracted design). **Component:** backlog rows /
  page-markup-subject.

### R5-CL-L3: LOW. Case 3.7 lost its key-bearing input, and the plan still describes it
- **File:** `scripts/gen-backlog-page.py:4414` (`_ONE`), case 3.7 at `:4467-4477`. Plan row 3.7 at
  `docs/superpowers/plans/2026-12-12-explainer-subject-backlinks.md:527` ("the title holding `backlog #7`"). Also the
  same plan's `:279` (item 3, "A title that contains a key", annotated) and `:355` (Task 1 Step 4 still lists "the
  title written unescaped (1.11)").
- **Failure scenario:** before the retreat `_ONE` was `[("a.html", "How backlog #7 works")]`, so 3.7 put a key
  inside the explained element's `<a>` and checked that the final `link_html` pass left the element byte-equal.
  Now `_ONE` is `["a.html"]`, so the element holds no key. `PAGE_NAME` (`[A-Za-z0-9][A-Za-z0-9._-]*\.html`) means a
  LINKED name can never hold `backlog #N`. So 3.7 cannot fail for any key-related reason, and the plan row describes
  an input that no longer exists. A key can still enter the element through the `<span>` path, which is a name
  `key_link` refuses. There the final pass DOES change the element:
  `link_html(explained_html(['a.html', 'backlog #7.html']))` gives
  `<span><a href="/backlog-table#i7">backlog #7</a>.html</span>` (run on 3.14.4). That behaviour existed before the
  retreat, because a title was drawn in the same span. So the injection is NOT fix-induced. Only the loss of 3.7's
  input is.
- **Fix:** either give 3.7 a refused name holding a key and decide which answer is right, or rewrite plan row 3.7 to
  say the linked-name half is guaranteed by `PAGE_NAME`. Then bring the plan's `:279`/`:355` lines up to date, or
  mark them historical.
- **fix_induced:** yes for the lost input and the stale plan row; no for the span injection. **Component:**
  gen-backlog-page subject cases / plan.

## Hunt answers

1. **Title residue.** None in code. `page_title`, `_TITLE_FRAME`, the refused-title note and brief-compose's R1 are
   all gone. `import html as _html` is still used (`escape`, `page_markup.py:174`). The docstrings of
   `explained_html`, `subject_pages` and both `attach_explainers` say names only. Plan contract lines (`:309-323`, row
   1.11, row 4.7) and #957's closure are updated. The leftovers are L1, L2 and L3 above. `expected_mutations.py` and
   `sweep-growth.jsonl` keep historical comments that name `page_title`, and these are accurate as history. No skill
   doc or `docs/*.md` page claims a back-link shows a title.
2. **Escaping.** Both pages draw only through `page_markup.explained_html`: `gen-backlog-page.py:1950`, and
   `gen-goals-page.py:858` and `:867`. It escapes the name for both the `<a>` text and the `<span>`, and the href is
   `escape(key_link(...))`. A name `key_link` refuses is drawn as a `<span>`, which case 1.11 checks with
   `x & <b>.html`. The remaining notes are true. A refused name: `subject_pages` notes "listed with no link". A
   non-regular file, before and after the swap: cases 1.17 and 1.18. An oversized file: 1.20 and 1.21. The notes go to
   stderr/stdout (`⚠` lines), never into either page.
3. **Deletions.** The 16 MiB cap, `_read_bounded`, the `O_NONBLOCK` open, the fstat refusal and `subject()` are all
   unchanged. Their cases (1.13 to 1.22, 1.25 and the caller-read case) and their mutations are all present and all
   killed. Only cases about reading a title were deleted (1.23, 1.24, 1.26 to 1.29, and brief-compose R1). Each of
   them guarded behaviour that no longer exists. 1.11 and 1.30 were rebound and not dropped.
4. **New and changed cases, killed by hand beside a green control.** Control at HEAD: page_markup 314/314,
   gen-backlog-page 265/265, gen-goals-page 105/105 and brief-compose 339/339, on both 3.14.4 and 3.12.9. On
   scratch copies I ran two mutants by hand:
   - Mutant "subject_pages lists the `<title>` text in place of the name" (the manifest's 1.30 edit). It turns
     1.30 red on 3.14 and on 3.12. It also turns 3.11 red in gen-backlog-page and 4.10 red in gen-goals-page (plus
     3.4 and 4.4), so the generator cases are not vacuous.
   - Mutant "drop `escape(name)`". It turns 1.11 red on both interpreters.

   On the builder's claim that no mutation can be anchored inside the generators for 3.11 and 4.10: I agree, in
   substance. The generators receive names only and never open a page. A generator mutant that draws a title would
   have to add a file reader, which is a new feature and not a perturbation. The defect lives in the reader, where
   the 1.30 entry is anchored. Generator lines a mutant could reach, such as the `sorted(...)` in `attach_explainers`,
   are not title-related.
5. **Pins and counts.**
   - The pins match the manifests: page_markup has 150 entries (pin 150) and gen-goals-page has 47.
   - The self-test counts in all four docstrings match the actual totals (314, 265, 105, 339).
   - Mutation sweeps, run on a scratch copy with node_modules linked: `check-plan-code --mutate . --only
     scripts/page_markup.py` gave 150/150 killed and attributed. `--only scripts/gen-goals-page.py` gave 47/47.
   - `check-plan-code --anchors` resolves every mutation anchor exactly once (116 manifests, 8929 entries).
   - `check-sweep-growth --base origin/master` passes: growth 93.1 s, allowance 106 s.
6. fix_induced and component are given on each finding.

## Gates run

| Check | Result |
|---|---|
| page_markup / gen-backlog-page / gen-goals-page / brief-compose `--self-test`, python3 3.14.4 | 314/314, 265/265, 105/105, 339/339 |
| the same, `/usr/local/bin/python3.12` 3.12.9 | 314/314, 265/265, 105/105, 339/339 |
| `check-shipping-sets.py --self-test` (node_modules symlinked, then removed) | 241/241 |
| `check-docs.py` / `check-features.py` / `check-ratchet-contract.py` | OK / OK / OK |
| `check-plan-code --anchors` | OK, 116 manifests |
| `check-plan-code --mutate --only` page_markup / gen-goals-page (scratch copy) | 150/150, 47/47 |
| `check-sweep-growth --base origin/master` | OK |

**NOT RUN:**
- The gen-backlog-page mutation sweep. It is refused locally as a 48-minute run, and its manifest is unchanged by
  a5bbaf98c.
- `check-selftest-counts.py`, which exited 2 because the worktree has no node_modules, so the node half of
  check-shipping-sets and of transcript_browser was NOT RUN. I checked the four affected counts directly instead.
- `check-test-counts.py`, which needs a jest results file.

VERDICT: CONVERGED
