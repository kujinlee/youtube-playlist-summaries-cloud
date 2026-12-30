<!-- codex-review: model=gpt-6.1-terra effort=high -->

### CX-1 — BLOCKER — Commit subjects can contain links the legend rules out

**Place:** [scripts/gen-features-page.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/features-note-1089/scripts/gen-features-page.py:1375)  
**Claim:** A

The new paragraph says a commit is plain text and a PR number inside it is linked only when written `PR #N` and the project has a GitHub remote. The inline renderer also links backlog references, URLs and Markdown links. In particular, a Markdown link can link `PR #N` without a GitHub remote.

```sh
python3 - <<'PY'
import sys, runpy
sys.path.insert(0, 'scripts')
g = runpy.run_path('scripts/gen-features-page.py')
p = g['page_markup']
for repo in [None, 'alice/project']:
    p.use_repo(repo)
    for s in ['beacon [PR #12](https://example.org/pr) (#1)',
              'beacon PR #13 (#2)']:
        print('repo', repo, ':', g['_frag_div']({'label': s}, 'frag'))
PY
```

Output:

```text
repo None : <div class="frag">beacon <a href="https://example.org/pr">PR #12</a> (#1)</div>
repo None : <div class="frag">beacon PR #13 (#2)</div>
repo alice/project : <div class="frag">beacon <a href="https://example.org/pr">PR #12</a> (#1)</div>
repo alice/project : <div class="frag">beacon <a href="https://github.com/alice/project/pull/13">PR #13</a> (#2)</div>
```

**Smallest fix:** Describe the commit as a rendered subject, including its possible inline links, and distinguish the automatically generated GitHub PR link from links present in the subject.

### CX-2 — BLOCKER — The legend omits a commit-matching route

**Place:** [scripts/gen-features-page.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/features-note-1089/scripts/gen-features-page.py:1374)  
**Claim:** A

The paragraph says the subject must hold the slug or two identifying words, with a one-word exception. The matcher also accepts the slug with hyphens replaced by spaces, even when it has no identifying words.

```sh
python3 - <<'PY'
import sys, runpy
sys.path.insert(0, 'scripts')
g = runpy.run_path('scripts/gen-features-page.py')
for slug, subject in [('of-it', 'fix of it (#1)'), ('a-to', 'fix a to (#2)')]:
    print(slug, repr(subject), 'identifying words:', g['slug_words'](slug),
          'matches:', g['subject_matches'](subject, slug, g['slug_words'](slug)))
PY
```

Output:

```text
of-it 'fix of it (#1)' identifying words: [] matches: True
a-to 'fix a to (#2)' identifying words: [] matches: True
```

**Smallest fix:** Include the spaced form of the slug in the paragraph’s matching rule.

### CX-3 — MAJOR — The comparison sets aside every paragraph with the marker

**Place:** [scripts/check-explain-waves.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/features-note-1089/scripts/check-explain-waves.py:3812)  
**Claims:** B, I

The new substitution is global. If another paragraph starts with the same marker, a change to that paragraph also disappears from the comparison.

```sh
python3 - <<'PY'
import sys, runpy
sys.path.insert(0, 'scripts')
w = runpy.run_path('scripts/check-explain-waves.py')
p = '<p class="legend"><strong>Two of the six sources are keyword matches'
a = p + ': first.</strong> Allowed.</p>' + p + ': second.</strong> Original.</p>'
b = p + ': first.</strong> Changed.</p>' + p + ': second.</strong> Changed too.</p>'
print(w['set_aside'](a) == w['set_aside'](b))
PY
```

Output:

```text
True
```

**Smallest fix:** Set aside exactly the intended first paragraph and reject or preserve additional occurrences; add a case in which the second marked paragraph changes.

**I: a loosening**, at this `W3_SET_ASIDE` substitution.

### CX-4 — MINOR — A present-tense code description still calls matches a lower bound

**Place:** [scripts/gen-features-page.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/features-note-1089/scripts/gen-features-page.py:167)  
**Claim:** G

The matcher’s docstring still describes its result as a lower bound, although the revised legend correctly acknowledges false positive attachments.

```sh
rg -n 'LOWER BOUND|lower bound' scripts/gen-features-page.py
```

Output includes:

```text
167:    """Whether a commit subject is plausibly ABOUT this node. PURE, and a LOWER BOUND.
```

**Smallest fix:** Replace that description with wording that permits both missed and wrongly attached work.

## Held

- **C, in part:** The wave 3 self-test passed its new-project held-words case: `97/97 self-test cases passed`.
- **D:** The new case passed unchanged and failed when either the cap or the number in the paragraph alone changed:

  ```text
  original  got (3, 5) want (3, 5) pass True
  cap six   got (3, 6) want (3, 5) pass False
  note six  got (3, 5) want (3, 6) pass False
  ```

- **F, in part:** `python3 scripts/check-plan-code.py --anchors .` exited 0: `126 manifests, 11379 entries read`, with every anchor resolving once and manifest counts matching their pins.
- The generator self-test passed: `133/133 self-test cases passed`.

## Not checked

- **A:** I did not test every stated behavior at two inputs, the other-remote configuration, or independently assess the paragraph’s clarity for a reader unfamiliar with the code.
- **B:** I did not exhaust the added, moved and removed sentence cases or the missing-marker case.
- **C:** I did not remove the held words and run the check to establish that it goes red.
- **E:** I did not establish that every case fails for its named reason or is independent of machine state, clock, load and order.
- **F:** I did not independently run each new mutation against its named case or verify the 66-second growth estimate.
- **G:** I did not establish that every other present-tense description is current or fully verify the spec note and backlog row.
- **H:** I did not build and compare this repository’s features page.

VERDICT: NOT CONVERGED
