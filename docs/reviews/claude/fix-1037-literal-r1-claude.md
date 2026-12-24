Reviewed head: 74f7fadb7394d063660af0e573a3d800c5c47ea1

# Backlog #1037 redesign (the literal comparison), round 1, Claude half

Subject: `git diff 52b02817c HEAD`. Everything was run on one copy in a scratch directory, with a fake `gh` first on
PATH that logs its calls and exits 97. It logged only my own probe, so no self-test run reached it. "YAML reads"
below means Ruby's parser (libyaml). GitHub itself was never asked.

## Findings

### CL-1 — MAJOR — a line that continues the command is taken for a comment when a non-ASCII space precedes its `#`

- **File, symbol:** `scripts/sweep-red-alert.py`, `alert_step_drift`, the `code` lambda (`l.lstrip().startswith("#")`).
- **Exact input:** in ci.yml, after `        run: python3 scripts/sweep-red-alert.py`, the line
  `          <U+00A0># don't add arguments` (ten spaces, one no-break space, then the comment). U+3000 does the same.
- **What happens:** Python's `lstrip()` strips U+00A0, so the line looks like a comment and is skipped, and
  `alert_step_drift` returns None. YAML does not count U+00A0 as white space, so the `#` starts no comment and the line
  is folded into the command. Measured with the real `main`, the suite's own fake `gh`, SWEEP=failure and EVENT=schedule:

| Line after `run:` (after the ten spaces) | Drift | Exit code | Issues filed |
|---|---|---|---|
| none (control) | None | 1 (no records, expected) | 1 |
| `<U+00A0># --self-test` | None | **0**, "61/61 self-test cases passed" | **0** |
| `<U+00A0># don't add arguments` | None | 2, bash: unmatched quote | **0** |
| `<U+00A0># note (see #1037)` | None | 2, bash: syntax error | **0** |
| `<U+00A0># plain note` | None | 1, as the control | 1 |

  The whole suite was also run on the first harmful row: exit 0, 61/61.
- **What should happen:** the line is reported as belonging to the step.
- **Inside a stated bound:** no. It is the shape case "a line after `run:` that belongs to the step" claims to cover.
- **GitHub accepts it:** NOT VERIFIED. libyaml accepts it, and U+00A0 is an ordinary printable character in YAML.
- **Weight:** MAJOR by the brief's definition (a red sweep loses its issue). It is unlikely: it needs a no-break space
  pasted before a `#`, on a line indented deeper than the step.
- **Proposed fix:** the architecture review's section 4 says a text shape this function misreads is not to be patched,
  and names a retreat. By its letter this finding is one. ⚠ The retreat would NOT catch this input: both of its
  substring tests still hold, and it would also stop catching the plain continued command. The alternative is one
  definition of white space, the YAML one, with anything unknown counting as content:
  `lines = text.split("\n")` and `code = lambda l: bool(l.strip(" ")) and not l.lstrip(" ").startswith("#")`, `depth`
  unchanged. Run on the copy: 61/61, and every odd-space and odd-line-end edit placed on the alert step or its `needs:`
  line goes red, here and in CL-2. The choice is the coordinator's; I would take the two-line change and one case.

### CL-2 — MINOR — `splitlines()` ends a line where YAML may not, so an edit of a compared line can be no difference

- **File, symbol:** `alert_step_drift`, `lines = text.splitlines()`.
- **Exact input:** any of U+000B, U+000C, U+001C, U+0085, U+2028, U+2029 appended to the `run:` line; or
  `      # x<U+2028>` with the step's 11 lines joined by U+2028, which is one comment line in YAML 1.2.
- **What happens:** all green. libyaml rejects U+000B, U+000C and U+001C ("control characters are not allowed") and
  treats U+0085, U+2028 and U+2029 as line breaks, as YAML 1.1 does, so there the step survives. A YAML 1.2 reader
  would see no step, or a file name ending in the odd character. Which one GitHub is: NOT VERIFIED.
- **What should happen:** a difference. The docstring says "ANY edit of these lines is a difference", and this is an
  edit that is not.
- **Inside a stated bound:** no. MINOR because no loss was shown under the parser I could run.
- **Proposed fix:** `text.split("\n")`, as in CL-1.

### CL-3 — MINOR — the rule that skips a comment after `run:` has no case

- **File, symbol:** `alert_step_drift`, `after = next((l for l in lines[end:] if code(l)), "")`.
- **Exact input:** replace `code(l)` there by `l.strip()`. The suite stays 61/61.
- **What happens:** with that change, `run: …`, then `      # c`, then `        continue-on-error: true` (or `shell:`,
  or `working-directory:`) would no longer be reported. Today's code does report it (run: red). ci.yml has a comment
  right after the step, so this is the layout the file really has.
- **What should happen:** a case goes red. The present fixture puts only a blank line between.
- **Proposed fix:** put a comment line, at the step's own depth, between `run:` and the key in the second half of the
  "a line after `run:`" case.
- **Other survivors, not worth a case:** `len(needs) != 1` as `not needs` (a second `needs:` is a duplicate key);
  `max(0, …)` dropped; the `\b`; comments counted when looking for the job's key; blanks not skipped after `needs:`.

### CL-4 — NIT — the instruction names one literal where three can be the one to update

- **File, symbol:** the ⭐ case name in `_self_test_body`, and `step_run_block`.
- **What happens:** the name says "you edited that step … update ALERT_STEP". The case is also red when the `needs:` line
  changed (the literal is `ALERT_NEEDS`) or when another line names the script. For a renamed step the suite ends
  later, at `StopIteration` with an empty message, and the ⭐ case never prints.
- **Is the rename message good enough:** yes. The run is red, and the traceback's last line shows
  `if l.strip() == STEP_NAME`, which is the constant to edit. An edit that renames the step AND breaks a value gets the
  full instruction on the next run, once STEP_NAME is fixed. It behaved this way before the redesign.
- **Proposed fix:** "update ALERT_STEP, ALERT_NEEDS or STEP_NAME".

### CL-5 — NIT — bound (1) does not say that the text can be there and not be a step

- **Exact input:** `    name: |` inserted directly above the step. The step's lines become the job's display name, YAML
  finds no step running the script, and the case stays green (whole suite run: 61/61). A quoted scalar over the
  `needs:` line does the same to `needs:`.
- **Inside a stated bound:** yes, by the letter of (1): the edit is in another line of the job.
- **Proposed fix:** add to (1) "so a line above that turns them into a string is not seen".

## Held

**1. Other attacks on ci.yml.** "Rejected" for GitHub is by reading only, NOT VERIFIED, on every row.

| Edit | The case | What becomes of the step |
|---|---|---|
| A continued command, also after a blank line; a comment then a key; a merge key after `run:` | red | — |
| A continued line after a comment | red | libyaml rejects the file |
| Quoted scalar from an earlier step swallowing the step | red | — |
| CRLF through the whole file | green | reads the same, harmless |
| One tab before a continued line; a key at depth 5 above the step | green | libyaml rejects the file |
| Anchor on the job key; a second document after the end | green | the step is intact; GitHub presumably rejects a second document |
| `needs` a second time (bare, quoted, or `? needs`), or `steps:` a second time | green | Ruby takes the last one, so the value or step is lost; GitHub presumably rejects a duplicate key |
| `---` before the job; the job's value as a block scalar | green | step lost; GitHub presumably rejects both |
| The `mutation-sweep` job renamed | green | GitHub presumably rejects an unknown `needs:` |
| `issues: write` removed; `defaults:` on the job or the workflow; the schedule removed | green | a real loss, inside bound (1) as the docstring words it |

⚠ That last row: the docstring's bound (1) names `permissions:` and "other lines"; the architecture review's list named
only the job's `if:`. The docstring is the accurate one. Dropping `issues: write` is the likeliest harmful edit left.

**2. Green where it must be.** None on this branch's ci.yml, on master's (an ancestor of this branch), on
`origin/fix-1021-verify-split`'s, and on the ci.yml that `git merge-tree` gives for this branch with that one. That
merge conflicts in `decision-log.jsonl` and `sweep-growth.jsonl`, not in ci.yml.

**3. Nothing else changed meaning.** By `ast` comparison, the only top-level differences are the docstring, the
constants, `alert_wiring` out, `alert_step_drift` in, and `_self_test_body`; `main` and `step_run_block` are identical.
In `_self_test_body` the statements dropped are the reader's and those added are the seven cases with their fixture;
all others are identical and in the same order. 48 of the 60 mutations are identical, each anchor still occurs exactly
once and in the same function, and the 12 dropped are the reader's.

**4. The six new mutations.** Each applied alone: exactly one red case, the one in `expect`, by full name. Control 0 red.

**5. Text.** The counts are right (61 cases, 54 mutations). The other bounds are true as written. A changed SHA prints
the instruction and `line 7: have … want …`, which is enough to act on.

## Not checked

- GitHub's own parser and validation, and `actionlint` (not installed). Every "GitHub rejects" above is reasoning.
- `check-plan-code.py` (`--anchors`, `--mutate`), `check-selftest-counts`, `check-docs` and `check-sweep-growth`.
- One edit of mine (U+2028 after SWEEP) landed in the aggregate step, so it says nothing about the alert step.
- The shell runs used macOS bash 3.2, not the runner's.
- The Codex half was not read.

VERDICT: NOT CONVERGED
