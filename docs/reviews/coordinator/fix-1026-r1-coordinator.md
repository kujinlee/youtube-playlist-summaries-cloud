# Backlog #1026 (the CI workflow readers accept a verify half that cannot fail): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: fix-1026
halves:
  codex: ran
  claude: ran
findings:
  - id: CL-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: yaml-reader
    disposition: fixed
    summary: "a quoted value left open across lines adds a job-level key to a half, or hides the aggregate's if, and all three readers accept the file"
  - id: CX-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: needs-reader
    disposition: fixed
    summary: "a comment after a half's job id makes ci_runs_real_time raise TypeError instead of answering (also CL-2)"
  - id: CX-2
    severity: Low
    aim: deliverable
    fix_induced: false
    component: messages
    disposition: fixed
    summary: "needs with a trailing comment, quoted ids or a block list is refused as not a one-line list, which is untrue or unhelpful (also CL-5)"
  - id: CX-3
    severity: Low
    aim: deliverable
    fix_induced: false
    component: messages
    disposition: fixed
    summary: "timeout-minutes with a trailing comment is refused as not a number (also CL-5)"
  - id: CX-4
    severity: Low
    aim: deliverable
    fix_induced: false
    component: messages
    disposition: fixed
    summary: "a name on any job is refused and neither the message nor ci.yml says why (also CL-5)"
  - id: CX-5
    severity: Low
    aim: deliverable
    fix_induced: false
    component: needs-reader
    disposition: fixed
    summary: "a comment after a half's job id is accepted where master refused it; correct YAML, so the case records it as intended"
  - id: CL-3
    severity: Low
    aim: deliverable
    fix_induced: false
    component: self-tests
    disposition: fixed
    summary: "strategy and permissions could join the half's key set, and a non-number timeout on a half could pass, with every case green"
  - id: CL-4
    severity: Low
    aim: deliverable
    fix_induced: false
    component: yaml-reader
    disposition: fixed
    summary: "the docstring says no key can change the shell, but the value of runs-on is not read and a Windows runner has another shell"
  - id: CL-6
    severity: Low
    aim: deliverable
    fix_induced: false
    component: yaml-reader
    disposition: declined
    summary: "job ids that look like verify in another letter case or with other punctuation are accepted"
```

Codex: NOT CONVERGED (1 MAJOR, 4 MINOR). Claude: NOT CONVERGED (1 MAJOR, 5 MINOR). Both ran both suites green (90 of 90,
142 of 142).

Rulings:

- CL-1: MAJOR, not a BLOCKER. Master accepts the same texts, so this change does not make it worse; the text is one that
  nobody writes by accident; and the reviewer did not test whether GitHub accepts it. It is fixed by ONE rule and not by
  the listed spellings: outside a block scalar, at every depth, step lines included, a value that opens with a quote or a
  flow bracket and is not closed on its own line under YAML's escape rules is UNREADABLE.
- CX-1, CL-2, CX-5: every reader finds a job through `job_blocks`, so there is no second notion of a job line. A comment
  after a job id is accepted, on a half and on `verify` alike; a value there is refused with a sentence.
- CX-2, CX-3, CL-5: a trailing comment is dropped before the value is read, by one function that respects quotes. Quoted
  ids and a block list stay refused, and the message says which form is wanted: `needs: [a, b]` on one line.
- CX-4: the refusal of `name:` says that a check run is named by it, so a second job could report under the required
  check's name. `ci.yml` gets one comment line with the same reason.
- CL-3: a one-line value for each of the two keys, and a non-number timeout on a half.
- CL-4: the docstring states the bound. The value of `runs-on:` is not pinned.
- CL-6: declined. Whether branch protection ignores letter case is not known, and the prefix check exists to find a half
  that was forgotten, which nobody would name so. The docstring says what is not seen.

The retreat, decided now: these readers read text and are no YAML parser. They exist to catch an edit made in good faith.
If round 2 finds one more text that only a hostile author would write, it is not patched: the docstrings say that such a text
is outside what the readers claim, and the finding is declined with that bound.
