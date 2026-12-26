# Architecture review 2026-12-26: wave 3 targets that judge printed text

Convened on thrashing in `scripts/check-explain-waves.py` (explain wave 3 Task 1, rounds 2 and 3), branch
`explain-w3-t1` at `3662a8d38`. Not committed.

## Conclusion

1. **`W3_KEPT` goes. The kept-page line is compared with the path the fetch made** (option a). The fetch wrote
   the page, so it holds the path: the rule builds the sentence's tail from it and compares text with text. Every
   r2 and r3 finding is answered by construction. Run in memory: 352 of 352 self-test cases pass.
2. **`W3_SET_ASIDE` stays as it is** (option d). Its stream ended: round 3 held it. Its patterns read the base
   commit's page, which exists and does not move. One bound is stated below.
3. **The `wrote` line has the r3 weakness today** (`WROTE` in `first_page`): same fold, same cure. Three leads follow.

## Why the pattern thrashed, and whether a redesign removes it

The other wave 3 rules compare a printed line with what the fetch knows (`w3_no_tree_rule` builds its line from
`obs['missing']`; `first_page_faults` tests `obs["said"] == obs["want"]`). `W3_KEPT` alone described a path by a
character class, `[^\s;]+`, a guess at a value the checker holds. Each round found the guess wrong: a redesign removes it.

| Round | Finding | Under the comparison |
|---|---|---|
| r1 CL-3 | a bare `FAILED` passed | refused: the line must end with the tail, and the reason must not be blank |
| r2 CX-1 | no page named passed | refused: the tail holds the page's path |
| r2 CX-1 | `is not kept` passed | refused: the tail is literal text |
| r3 CX-1 | a path with a space or `;` refused | accepted: any path the fetch made is compared whole |
| r3 CX-2 | words after the sentence passed | refused: the line must END with the tail |
| new | another page's path passed (`/t/other.html`) | refused. The pattern accepts this today |

## The edit (one script, one line of the plan)

In `scripts/check-explain-waves.py`, replace `W3_KEPT` with:

```python
W3_FAILED = "FAILED — "


def kept_line(out: str, page: str) -> bool:
    """Whether a line of `out` is `FAILED — <reason>; <page> is kept as it was`, `page` being the path the fetch made."""
    tail = f"; {page} is kept as it was"
    return any(ln.startswith(W3_FAILED) and ln.endswith(tail) and ln[len(W3_FAILED):len(ln) - len(tail)].strip()
               for ln in out.split("\n"))
```

- `w3_keeps_rule`: `not W3_KEPT.search(r["out"])` becomes `not kept_line(r["out"], r["page"])`.
- `fetch_w3_keeps`: the observation gains `"page": str(at)`.
- `_self_test`, the P8 block: `keep` gains `"page": "/t/features.html"`. The existing reason case gains two outputs,
  `…; /t/features.html is kept as it was not` and `…; /t/other.html is kept as it was`. One new case: MET at
  `/t/my pages/features.html` and at `/t/x;features.html`, the reason holding a `;` of its own.
- Plan, Task 3 step 5, add: "on one line; `<page>` is the output path, spelt as the `wrote` line spells it."
  Today's generator prints `args.out` in both lines, and `first_page` already holds the `wrote` line to that same
  string, so no new spelling is asked of the build.

**Cost.** One case (351 to 352), no mutation. None is anchored on `W3_KEPT` today (the P8 mutation's anchor,
`if not r.get("marker", True):`, is untouched). One for `kept_line` would cost about 30 s, the price the growth
ledger records for this suite, against 5 s to spare: add none. ⚠ So the sweep does not witness the new examples.

## The `wrote` line, the same weakness

`WROTE = re.compile(r"^wrote (\S+)", re.M)` cuts a path at its first space; `first_page` then compares the cut
path with `obs["want"]`. In a scratch folder whose path holds a space a correct build is NOT MET in
`w3-page-under-project-root` and `w3-no-tree-refusal`: r3 CX-1 again. Same design: in `first_page`, look for a
line that begins `wrote {want}` and then a space or the line's end. `WROTE` is shared with wave 2 and stays.

## Leads, read only, not run

| Symbol | Weakness | Weight |
|---|---|---|
| `W3_LINE` (`w3_links_rule`) | `(.+?): ` ends the root at the first `: `, and the names split on `, `; a root holding either is misread before it is compared with `obs["root"]` | low: same cure, compare with `obs["root"]` first |
| `W3_COPY` (`w3_no_tree_rule`) | every `cp …` in the output counts, so a refusal that mentions `cp` in a second place fails a correct build | low: the plan pins one line |
| `w3_words_rule` | "no hook", "no self-test", "no enforcement" are word lists (`hooks?`, `lags?`, `watcher`, `self-tests?`, `Enforced by`); a build that rewords the claim passes | a bound, not a defect: there is no value to compare with. State it, do not grow the list |

## `W3_SET_ASIDE`: left, with its bound

Each of the five patterns matched exactly once in today's home page (365,648 characters; 77, 57, 25, 226 and
175 set aside). Round 3 held it. The self-test sentence and the legend line are where Task 3 changes the page.
**Bound:** anything inside `<p class="legend">Tree: …</p>` is unread here (P7 (c) names the line; `w3-own-words`
reads it), and a Task 3 legend that does not begin `<p class="legend">Tree: ` fails a correct build. A redesign
(holes cut from the base page alone) was considered and dropped: a hole accepts any text, which is looser.

**Options not taken.** (b) Pin the sentence only: the plan pins it since r2, and the stream continued. (c) Exit
status and bytes, less wording: it deletes more, but reopens r1 CL-3 and r2 CX-1 (BLOCKER, MAJOR).

## What would show this wrong

- **The next round carries a finding against `kept_line` that this fold caused.** The redesign bet failed; the
  ladder says SPLIT: ship the rule on exit status, bytes and marker, and file the sentence as its own subject.
- **Task 3 spells the page otherwise than `str(at)`** (relative, a resolved symlink): a correct build is
  refused (`w3-page-under-project-root` refuses it first, on `wrote`). Or its reason needs more than one line.

## What was run, and what was not

Run: the edit applied to the script's source in memory, `--self-test`, 352 of 352, 81 s; sixteen outputs through
the old pattern and the new function side by side (the old wrong on four, the new on none); the five exclusions
counted over `~/explainers/features.html`, read only; `WROTE` over one line with a space (it gave `/tmp/my`).

Not run: any wave 3 target (`--run`), the mutation sweep, Codex, the base commit's own page (today's home page
stands in), the `wrote` fix, the three leads. The new case was not run red on the tree; the side-by-side run
is the evidence that the pattern fails its examples.
