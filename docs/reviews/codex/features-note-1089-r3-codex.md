<!-- codex-review: model=gpt-6.1-terra effort=high -->

### CX3-1 — BLOCKER — The note says non-PR commits are not looked at

**Place:** [gen-features-page.py:1374](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/features-note-1089/scripts/gen-features-page.py:1374), with the same words in `WAVE3_HELD_WORDS`. **Claim:** A.

The note says, “Only recent commits whose subject ends in a pull request number … are looked at.” The generator first reads up to 400 subjects from `git log`, including subjects without that suffix, and then examines each subject for the suffix. The round 2 ruling’s reason for the wording—that only commits with a PR number are looked at—is therefore false in the sense of what the generator reads and examines.

I ran this against a scratch repository with one subject of each kind:

```bash
python3 -B - <<'PY'
import os, sys, tempfile, subprocess, importlib.util
from pathlib import Path
repo = Path.cwd(); sys.path.insert(0, str(repo/'scripts'))
with tempfile.TemporaryDirectory(prefix='review1089-', dir='/tmp') as d:
    p = Path(d)
    for name in ('home', 'pages', 'project'):
        (p/name).mkdir()
    os.environ.update(HOME=str(p/'home'), EXPLAINER_SERVE_ROOT=str(p/'pages'))
    def git(*args):
        subprocess.run(['git', '-C', str(p/'project'), *args],
                       check=True, stdout=subprocess.DEVNULL)
    git('init', '-q')
    for subject in ('ordinary subject', 'beacon (#7)'):
        git('-c', 'user.name=Probe', '-c', 'user.email=probe@example.invalid',
            'commit', '--allow-empty', '-qm', subject)
    spec = importlib.util.spec_from_file_location('probe', repo/'scripts/gen-features-page.py')
    m = importlib.util.module_from_spec(spec); sys.modules[spec.name] = m
    spec.loader.exec_module(m); m.ROOT = p/'project'
    print('read:', m.git_subjects())
    print('after PR filter:', [x for x in m.git_subjects() if m.PR_TAIL.search(x)])
PY
```

```text
read: ['beacon (#7)', 'ordinary subject']
after PR filter: ['beacon (#7)']
```

**Smallest fix:** Say that recent subjects are read, but only those ending in `(#N)` are considered for attachment. Update the held words to match.

## Held

- **A:** The review-stem probe attached `pre-beacon-post.md` and excluded `other.md`. Matching probes included a spaced slug, an unrelated subject, a prefix match, and an exact stopword slug. A collection probe showed five of six matching PR subjects and excluded a subject without a PR suffix. PR markup linked `PR #3` with a GitHub repository, left it plain without one, and left it inside code marks. CX3-1 qualifies the reading claim.
- **B:** Apart from CX3-1, I found no sentence that I can show misleads a reader.
- **C:** The held-words rule passed on two built scratch pages with 45 pieces. Changing “five” to “six” on one page made it return false with one shown piece not held.
- **D:** The count case passed with line breaks between every word of its phrase. Changing the note’s number or `CHANGE_CAP` from five to six made it fail. The twice-note probe failed as intended when the comparison was changed to remove every matching note whole.
- **E:** `python3 scripts/check-plan-code.py --anchors .` passed: 126 manifests and 11,379 entries, with counts matching pins. The generator self-test passed 133/133 and the wave-3 self-test passed 97/97. In-memory trials of the three named mutations made their named cases fail. The growth row records three mutations and 66 seconds.
- **F:** The search found old wording in the dated owner’s ask and wave-3 acceptance record; those are historical records. I found no other present-tense description calling these matches lower bounds.
- **G:** **A loosening**, at `W3_SET_ASIDE` in [check-explain-waves.py:3811](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/features-note-1089/scripts/check-explain-waves.py:3811): the page comparison now sets aside the note’s text. The ruling records the owner’s agreement to that exception.

## Not checked

- **A:** I did not exhaust all possible slugs, subjects, review filenames, or remote forms.
- **B:** Comprehension was assessed by review, not tested with an independent reader.
- **C:** I tested a changed number, not every individual held word.
- **D:** I tested a break at every word boundary simultaneously, not every combination of boundaries.
- **E:** I did not run the full mutation sweep or wave run; the three mutations were tested at their named cases in memory.
- **F:** I did not independently classify every historical review or every unrelated use of “lower bound.”
- **G:** I inspected the change and its checks; I did not run every repository gate.

VERDICT: NOT CONVERGED
