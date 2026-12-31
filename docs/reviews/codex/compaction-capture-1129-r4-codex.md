<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX4-1 — MAJOR: malformed or non-command text can be rewritten and lose words.**  
Place: [scripts/compaction-state.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/compaction-capture-1129/scripts/compaction-state.py:412). Claims A and B. The behavior was present before the last repair; the last repair leaves it in place.

The check removes tag pairs independently and obtains the name from the original text. It neither requires a slash name nor verifies that the three elements form one non-nested wrapper.

Command:

```bash
python3 - <<'PY'
import runpy
m = runpy.run_path('scripts/compaction-state.py')
for s in [
    '<command-name>ordinary words</command-name>',
    '<command-message><command-name>/wrong</command-name></command-message>'
    '<command-name>/right</command-name><command-args>keep this</command-args>',
]:
    print(repr(m['_prompt_text'](s)))
PY
```

Output:

```text
'ordinary words'
'/wrong keep this'
```

The first text is rewritten although it is not a slash command. The second loses `/right` and presents `/wrong` as the command. The new docstring’s claim that every other text is shown as it is is therefore false. Comparing the same inputs with `HEAD~1` produced the same outputs.

Smallest fix: validate one non-nested wrapper and a slash command name before rewriting; otherwise return the paste-withheld text unchanged. Add literal expected values for both shapes.

**CX4-2 — MAJOR: a paste notice can disappear inside a command-message element.**  
Place: [scripts/compaction-state.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/compaction-capture-1129/scripts/compaction-state.py:412). Claims A and J; the paste content itself remains withheld for this input, so this does not refute C’s confidentiality claim. The behavior was present before the last repair.

The architecture review says a paste around or inside a wrapper is withheld **and said**. Here the notice is produced, then discarded with the command-message element.

Command:

```bash
python3 - <<'PY'
import runpy
m = runpy.run_path('scripts/compaction-state.py')
s = ('<command-message><pasted_content>SECRET</pasted_content></command-message>'
     '<command-name>/x</command-name>')
print(repr(m['_prompt_text'](s)))
PY
```

Output:

```text
'/x'
```

The same input at `HEAD~1` also returned `'/x'`. Smallest fix: treat a wrapper containing a paste notice in an element that would be discarded as raw paste-withheld text, or otherwise retain the notice.

## Held

- **A:** The tested real wrapper shapes render correctly, and the tested malformed examples retain a nonempty prompt. CX4-1 refutes the full rewriting rule.
- **B:** The tested empty-name human turn produces a prompt and is not falsely reported as lost. CX4-1 refutes the paragraph’s statement that other text is shown unchanged.
- **C:** The tested closed, unclosed, and wrapper-contained synthetic pastes did not expose their contents.
- **D:** Tested no arguments and multiline arguments returned `/x` and `/x a\nb`.
- **E:** Synthetic inputs of about 200 kB of openers, closers, and complete names took 0.0003 s, 0.0005 s, and 0.0002 s respectively in this run.
- **F:** The all-cut case reported five cut for size without a “none” line; the zero-prompt case retained that line.
- **H:** `python3 scripts/check-plan-code.py --anchors .` reported: `anchors: every mutation anchor resolves exactly once, no home path is hardcoded, and every manifest's count equals its pin — 126 manifests, 11432 entries read under .` A static check found all 203 manifest entries’ expected names among literal `case` or `skip` names.
- **I:** **not a loosening** in the last commit’s gate or check. Its changes are the prompt rewrite, prompt-size reporting, documentation, and self-test cases.
- **J:** CX4-1 and CX4-2 were present before the last repair. The branch also deliberately accepts human-origin queued prompts that master omitted, as noted in the required loosening answer below.

## Not checked

- **A–E:** The synthetic trials are counterexamples or samples, not exhaustive proofs over all strings and transcript shapes.
- **G:** I did not establish that every new or changed case can independently go red for its stated reason with a literal expected value. The removed empty-name case’s no-false-lost-form behavior was sampled, but its full replacement coverage was not proved.
- **H:** I did not capture the self-test’s printed output, so the static name check does not establish that every expected case actually prints in that run.
- **J:** I did not rerun the mutation sweep, workflows, or real-session payloads. The review does not establish that the whole change has no other blocker or major defect.

## Loosening answers
LOOSENING-CHECK efd402e621ef: finding: human-origin queued prompt attachments are now read as owner prompts, while master omitted them
LOOSENING-CHECK 3f8bc8969376: not a loosening
LOOSENING-CHECK 9e0e8b2207ac: not a loosening
VERDICT: NOT CONVERGED
