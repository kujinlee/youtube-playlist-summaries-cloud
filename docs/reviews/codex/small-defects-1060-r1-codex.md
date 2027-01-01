<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX1-1 — Major — `scripts/transcript_browser.py:1065`, claim D.** A failed child can put a single-word title or other section text in the page’s error note. `isidentifier()` accepts both ASCII words and identifiers in other scripts; it does not establish that the text is an error name.

I ran a scratch-copy probe that made a child print `{"unsaved": <fixture text>}`, exit 1, and then built a page from fixture transcripts:

```text
$ HOME=<scratch-home> TMPDIR=<scratch-tmp> /usr/local/bin/python3 <scratch>/probe.py
'秘密' report= {'broken': 1, 'unsaved': '秘密'} ... literal_on_page= True
'Payroll' report= {'broken': 1, 'unsaved': 'Payroll'} ... literal_on_page= True
'<b>title</b>' report= {'broken': 1} ... literal_on_page= False
'/private/title' report= {'broken': 1} ... literal_on_page= False
```

The page escapes the note, and these trials did not show markup execution. The smallest fix is to accept only recognized OS exception names, rather than arbitrary identifiers, and add cases for identifier-shaped fixture text.

## Held

- **A:** The tested directory and permission failures are named by the corresponding cases; this does not establish every save failure.
- **B:** The changed save call sites and cleanup paths were inspected. The trials did not establish every caller and exception interaction.
- **C:** The refusal mutation made case 4.38 fail as named, confirming that case distinguishes `CannotRun` from `CacheUnsaved`. It does not itself prove the child’s exit code.
- **D:** Failed reports remain failures in the exercised shapes. The restriction on child-supplied text does not hold, as shown in CX1-1.
- **E:** Six new mutations and the re-bound mutation reached their named red cases without an early suite crash. The scratch copies lacked `node_modules`, so unrelated jsdom cases also failed; these were not clean full-suite runs.
- **F:** P9 still checks the child’s failure, call count, report and page. 4.31 still checks the three presses, call counts, saved-title counts and failure notes; its new exact-note comparison is stricter than the former boolean comparison.
- **G:** The changed row, growth entry, pin, docstrings and comments were inspected. CX1-1 limits the statement that the parent recognizes only an error’s name.
- **H:** The four plan-gate answers marked as findings below describe a change already present in the reviewed base, not in `small-defects-joint...HEAD`. A scratch comparison produced `master ['...bad has a converged_plan line that does not count: malformed']` and `head []` for a malformed record naming another existing plan with the same basename.

## Not checked

- **A:** I did not exercise every timing and OS failure listed, including disk full, an overlong name and a failed rename.
- **B:** I did not independently prove all lock, token, child, call-count and exit-code outcomes.
- **C:** I did not run a complete refused-save child to verify exit 2.
- **D:** I did not exhaust every possible child output.
- **E:** Five new mutations were not run. I did not independently make every named case red for its stated reason.
- **F:** I compared the case assertions; I did not run separate base and head suites.
- **G:** I did not independently measure the growth time or verify every statement against all runtime conditions.
- **H:** The inherited plan-gate comparison was a focused pure-function probe, not a full hook run.

The scratch directory was deleted, and the worktree remained clean.

## Loosening answers
LOOSENING-CHECK b23c130806ca: not a loosening
LOOSENING-CHECK a948ddf68e3f: not a loosening
LOOSENING-CHECK 87a9bdbf8201: not a loosening
LOOSENING-CHECK e1de25cc33d8: not a loosening
LOOSENING-CHECK df718fc310c1: not a loosening
LOOSENING-CHECK 81c5ecd32323: not a loosening
LOOSENING-CHECK 7e2a18af52ac: not a loosening
LOOSENING-CHECK c103a75293a5: not a loosening
LOOSENING-CHECK 4783d88fb981: finding: an already-recorded plan can pass when a malformed record names another existing plan with the same basename
LOOSENING-CHECK e06ddb29387d: finding: an already-recorded plan can pass when a malformed record names another existing plan with the same basename
LOOSENING-CHECK 2d23b98a388e: finding: an already-recorded plan can pass when a malformed record names another existing plan with the same basename
LOOSENING-CHECK 63894ade3bc9: finding: an already-recorded plan can pass when a malformed record names another existing plan with the same basename
LOOSENING-CHECK 6e6e6be7d0b2: not a loosening
LOOSENING-CHECK 217a44539ad8: not a loosening
LOOSENING-CHECK ffcd4421c7b7: not a loosening
LOOSENING-CHECK 1b3a1c3b0f62: not a loosening
LOOSENING-CHECK 5c8228e8ab34: not a loosening
LOOSENING-CHECK 14643cf163d1: not a loosening
LOOSENING-CHECK 4af73b922b10: not a loosening
LOOSENING-CHECK 18528eee3a6c: not a loosening
LOOSENING-CHECK f0483b0cc088: not a loosening
LOOSENING-CHECK 4cd40a6d1e7f: not a loosening
LOOSENING-CHECK 54285fe31f17: not a loosening
LOOSENING-CHECK 7fc114051fdb: not a loosening
LOOSENING-CHECK 32f7d32bd41f: not a loosening
LOOSENING-CHECK 2282d0a59056: not a loosening
LOOSENING-CHECK a9e48f41e646: not a loosening
LOOSENING-CHECK c3ce8150506a: not a loosening
LOOSENING-CHECK f7ce2083a59f: not a loosening
LOOSENING-CHECK 2b2328349bd1: not a loosening
LOOSENING-CHECK b5b7eec2b60d: not a loosening
LOOSENING-CHECK 3e5a30bba213: not a loosening
LOOSENING-CHECK f87c6e435367: not a loosening
LOOSENING-CHECK e559b3f3448c: not a loosening
LOOSENING-CHECK 998d005f01fb: not a loosening
LOOSENING-CHECK 2e09a20ae366: not a loosening
LOOSENING-CHECK 580e3de4af87: not a loosening
LOOSENING-CHECK 14d44e4c6dfc: not a loosening
LOOSENING-CHECK 85755010fdd8: not a loosening
LOOSENING-CHECK 7fecaf926958: not a loosening
LOOSENING-CHECK 339cff510ed9: not a loosening
LOOSENING-CHECK c9601067c4d3: not a loosening
LOOSENING-CHECK 1c2aa8119a20: not a loosening
LOOSENING-CHECK 1cedf31d87b5: not a loosening
LOOSENING-CHECK 64c448f538ee: not a loosening
LOOSENING-CHECK 4e9c024e07d4: not a loosening
VERDICT: NOT CONVERGED
