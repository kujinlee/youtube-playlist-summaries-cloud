# The Ask answerer and secret files: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: ask-scope
halves:
  codex: ran
  claude: ran
findings:
  - id: CX-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: readable
    disposition: fixed
    summary: "Untracked and ignored files inside a tracked folder are readable (also CL-1, CX-5)."
  - id: CX-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: readable
    disposition: fixed
    summary: "A pattern character in the repository path widens the allow list or empties it (also CL-2, Minor there)."
  - id: CX-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: run_headless
    disposition: declined
    summary: "A stand-in program that ignores its arguments is not noticed."
  - id: CX-4
    severity: Major
    aim: deliverable
    fix_induced: false
    component: repo_facts
    disposition: fixed
    summary: "With git missing the run starts without the repository and says so nowhere plainly."
  - id: CL-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: texts
    disposition: fixed
    summary: "The prompt and the shared document say untracked files are refused, and they are not (also CX-5)."
  - id: CL-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: repo_facts
    disposition: fixed
    summary: "A name at the top of HEAD that ends in a space is trimmed to another name."
```

Both halves read `4e7b066d6`. NOT CONVERGED, both. No reviewer opened a real secret.

**CX-1 with CL-1: the rule is corrected, not only the sentences.** Being untracked is what a secret under an ordinary name has in common with
every other file that was never meant to be shared; the Claude half read a made-up `docs/prod.env`. So what git does not track inside an allowed folder
is refused too, the served folder excepted, because pages are often untracked. Copying the files into a separate tree (Codex's other proposal)
is not needed for that. The texts then say what the rule does.

**CX-2: folded as a visible failure.** The Claude half SAW a file of a neighbour folder read. A repository whose path holds a pattern character gets no run: the
question fails and names the reason. An answer from the served folder alone would look complete.

**CX-3: declined.** The program is the one the person installed, and it is the boundary: a program that ignores its arguments could do anything
a check here asks it to report. A malformed settings value was SEEN to end the run with a message. That a later version could change the rules is a stated
bound of row #1116 and stays one.

**CX-4: folded** the same way as CX-2: when the list of the repository cannot be read, the question fails and says why.

**Loosening answers given as a finding, read by hand:** `8adb31a1da91` and `bb38527b09a1` are both CX-2. True for a path with a pattern character, and folded;
against the old command line, which could read every file below the main checkout, the new list is narrower in every other case.

All findings are in the first build; none comes from a fix.
