<!-- codex-review: model=gpt-6.1-terra effort=high -->

### CX2-1 — BLOCKER: qualifying commits beyond the history window are not read

**Place:** [gen-features-page.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/features-note-1089/scripts/gen-features-page.py:1373), commit-attachment sentence.

**Claim:** A commit attaches when its subject has the stated PR suffix and matches the slug or identifying words.

**What is true:** The generator reads only the latest 400 subjects. A matching commit outside that window is never considered. In a scratch repository containing one matching commit followed by 400 unrelated commits, I called `git_subjects()` and `subject_matches()`:

```text
git subjects read: 400
oldest matches: True
oldest in read: False
newest in read: unrelated change (#2)
total commits: 401
```

The trial created those commits with `git commit-tree` in the scratch repository, then called the functions from the worktree script. The page’s separate warning that matches can miss commits does not explain that the stated attachment condition applies only to subjects read from the latest 400 commits.

**Smallest fix:** Qualify the attachment rule with the 400-subject read limit.

### CX2-2 — BLOCKER: “three letters” does not describe identifying words

**Place:** [gen-features-page.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/features-note-1089/scripts/gen-features-page.py:1375), identifying-word sentence.

**Claim:** An identifying word is a slug part with three letters or more, excluding small words.

**What is true:** `slug_words` counts characters, including digits. Numeric and mixed alphanumeric slug parts are valid. The following calls were run against the script:

```text
slug_words abc-def ['abc', 'def']
slug_words 123-def ['123', 'def']
slug_words a1b-def ['a1b', 'def']
slug_words the-beacon ['beacon']
match '123-def' '123 define (#1)' True
```

**Smallest fix:** Say “three characters or more” rather than “three letters or more.”

### CX2-3 — BLOCKER: `PR #N` in inline code does not become a link

**Place:** [gen-features-page.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/features-note-1089/scripts/gen-features-page.py:1377), final sentence.

**Claim:** A PR number becomes a link where the subject writes `PR #N` and `origin` is on GitHub.

**What is true:** Inline markup can prevent that conversion. With the repository set to `owner/repo`, this call was run:

```python
render_fragments({"changes": [
    {"label": "beacon `PR #12` (#1)"},
    {"label": "beacon PR #12 (#2)"},
]})
```

Its relevant output was:

```html
<div class="frag">beacon <code>PR #12</code> (#1)</div>
<div class="frag">beacon <a href="https://github.com/owner/repo/pull/12">PR #12</a> (#2)</div>
```

**Smallest fix:** Qualify the sentence to cover PR references rendered as ordinary text, rather than references inside inline code or existing links.

### CX2-4 — MAJOR: the count case fails on a harmless line break

**Place:** [gen-features-page.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/features-note-1089/scripts/gen-features-page.py:2394).

**Claim:** The commit-count case works wherever the note’s lines break.

**What is true:** Its regex requires a literal space between `At` and `most`. I wrapped `render` in memory, replacing only `At most five` with `At\nmost five`, and ran `_legend_cases`:

```text
wrap got (3, 5) want (3, "no number: ''") PASS False
```

The rendered words and count are unchanged, but the case goes red. A separate replacement of the stated number with six produced:

```text
six got (3, 5) want (3, 6) PASS False
```

**Smallest fix:** Accept whitespace between `At` and `most`, as the regex already does between the later words.

## Held

- **C:** The wave-3 self-test passed, including its built-page held-words case. The held text matches the current note as written.
- **D, duplicate-note probe:** In an in-memory trial, the case passed for the current comparison and failed when every matching note was removed whole: `(True, ['gone', 'the note twice'])`, expected `(True, [])`. The line-break qualification is CX2-4.
- **E:** `python3 scripts/check-plan-code.py --anchors .` exited 0: `126 manifests, 11379 entries`. The pins were included in that audit. The growth row records three mutations and 66 seconds. Targeted in-memory trials killed all three named mutations: the count cap gave `(3, 6)` versus `(3, 5)`; comparing the note gave `(False, [])`; the greedy exception left broken observations MET. Both changed-script self-tests passed: `133/133` and `97/97`.
- **F:** The old phrases found in the wave-3 acceptance output and the owner’s ask are dated records of the earlier page. The search found no other present-tense description of these matches calling them lower bounds.
- **G:** **A loosening**, at `W3_SET_ASIDE` in [check-explain-waves.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/features-note-1089/scripts/check-explain-waves.py:3813): the comparison now sets aside the note’s text. The ruling records the owner’s agreement to that exception.

## Not checked

- **A:** The findings above refute the universal claim. I did not complete two independent inputs for every sentence, including the empty-project page.
- **B:** I did not conduct a one-reading comprehension test with a reader unfamiliar with the code.
- **C:** I did not independently run `w3-held-words` against a changed page; the self-test exercises its held-words rule.
- **D:** I tested a break between `At` and `most`, not every possible line-break position.
- **E:** The three mutations were exercised through their named cases in memory; I did not run CI’s mutation sweep, as instructed.
- **F:** The search covered the named directories, but I did not manually read every result unrelated to the targeted wording.
- **G:** No other loosening was identified in the reviewed diff; I did not prove the absence of all possible indirect effects.

The scratch folder was deleted, and `git status --short` produced no output.

VERDICT: NOT CONVERGED
