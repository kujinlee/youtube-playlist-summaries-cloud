Reviewed head: 6793d7280cda452414c8de125e741ee40b0132ea

Claude half, alone this round. All trials ran in a clone of this head outside the repository, with its own HOME, TMPDIR and page root.

## Findings

No Blocker, no Major. Five Minor.

**CL3-1, Minor.** Place: the case `rows_run` in `_w4_row_cases` of `scripts/check-explain-waves.py`, and the ruling on CX2-4.
- Claim: the case now passes on "a file system whose times are coarse".
- What is true: such a file system rounds a time down, so the page's time is before the start, not equal to it. `>=` helps only when the two are exactly equal.
- Evidence: the case run with TMPDIR on an HFS+ image (times of one second): RED 3 of 3 with `>=`, `[(0, 0), True, True, True, True, (False, False), True]`; the old `>` gives the same red. On APFS it is green. `w4_page_faults` compares in the same way, so there the rule would also call a page written within the same second not written by the run (by reading; a whole row was not run on that image).
- Harm: none in CI or on APFS. A false red only, never a false MET.
- Smallest fix: correct the ruling's reason, or name the bound in the docstring of `w4_page_faults`. No code is needed.

**CL3-2, Minor.** Place: the ruling on CX2-1, "No line of goal-tree.py that these rows read cuts a path."
- What is true: row R3's own line cuts one. Real output of R3: `docs/backlog.md NOT READ (FileNotFoundError: [Errno 2] No such file or directory: '/Users/.../r3ZEgy/tmp/expla…)`. The cut path is not taken out.
- Evidence of an effect: R3 run with TMPDIR under a folder called `a.sh` gives `NOT MET: with no page: names an absent script: a.sh; after a snapshot: names an absent script: a.sh`. With an ordinary TMPDIR, R3 is MET.
- The decision to decline still holds: I found no wrong product that passes. A row's words are phrases with spaces, except `unreadable` (R12, which also needs `NOT READ`) and the template's path (R1), so a temporary folder would have to be called by them.
- Smallest fix: correct the sentence in the ruling.

**CL3-3, Minor.** Place: the docstring of `follow_command_file`: "`?`, `[` and `{` are passed as they are, though a shell can expand them."
- What is true: unquoted `(` and `)` are passed too, and for bash they are a syntax error, so a line that no shell runs is run here.
- Evidence: for `python3 s.py a(]?)  a` the follower runs `['s.py', 'a(]?)', 'a']`; `/bin/bash` says `syntax error near unexpected token '('`. Of 400 random lines with brackets 258 differ; every difference I looked at (12) is a parenthesis.
- Harm: small. The scripts refuse an argument they do not know, so such a line would normally fail anyway.
- Smallest fix: add `(` and `)` to the characters looked for in `bare`.

**CL3-4, Minor.** Place: `w4_thread_shown` ("under it one line for each thread") and `w4-conventions`.
- What is true: `goal-tree.py --print` folds a thread that is not started and is `side` or `bookkeeping`. A right example with one of these two relations is therefore NOT MET, with the message "the thread is not under welcome-screen", though it is there, folded.
- Evidence: in the new project, `- side · backlog #1 · the first screen` and the same with `bookkeeping` were accepted (exit 0), and the tree printed `└─ … 1 later (collapsed on the page)` in place of the thread. With `blocker`, and with `fix` and two references, the thread is printed.
- Harm: a false red for whoever writes the conventions page, with a message that misleads. `fix` and `blocker` examples pass.
- Smallest fix: one sentence in the docstring, and in the message "or is folded there: use fix or blocker".

**CL3-5, Minor.** Place: `w4_examples`.
- What is true: the first example's comment is not dropped, though the follower drops one. `python3 scripts/session-state.py --add k 'a b' # note` gives the words `[..., 'a b', '#', 'note']`, so a right example with a comment is run with two extra words. An example with an open quote raises `ValueError`, which the runner reports as NOT RUN.
- Evidence: the output of `w4_examples` on both texts.
- Harm: a false red only.
- Smallest fix: split `w4_shell_line(adds[0])[0]`.

## Held

- **The repair e43b6b0e2.** The docstring and the message on ports are true (`the port is 8123` gives no match). The changed case still goes red for its fault. It is green unchanged, and red for each of: a generator that writes no page when one is there; a page dated far back; the start taken after the run; the start in seconds; the second reading of the page replaced by the first.
- **CX2-1.** Declining is right; one sentence of the reason is not (CL3-2).
- **CX2-2.** Declining is right. I ran 2304 thread lines (every relation, 1 to 3 references, 12 descriptions with dashes, dots, HTML, brackets and long text, `also`, `waits on`, queued and parked) through goal-tree.py's own parser and line printer: no right line refused; no line passed with another relation, other references, or a description one letter longer or shorter. What Codex describes needs words added after ` — `, which is the state's place.
- **A.** 376 changes of the spec's table (each cell and heading four ways, rows deleted, doubled, swapped) and 130 changes of the records (the row's name, exit code, words, input, both page states): a case went red for every one.
- **B.** As given, resolved, quoted, with a trailing slash, and inside a longer URL are taken out. A cut path is not (CL3-2); a percent-encoded one is not, and no line I read prints one.
- **C.** 3000 random lines of quotes, escapes, `#`, tabs, `*` and `~` against `/bin/bash` 3.2: 1348 run, all with bash's words; 1652 refused. No shell is started. By reading: a named command that was run already is refused, a named command that fails ends the run, and the loop is over a fixed list, so it ends.
- **D.** See CX2-2, with the bounds CL3-4 and CL3-5.
- **E.** It is as the docstring now says. Not seen: `port (8123)`, `port: "8123"`, `port-8123`, `0.0.0.0/8123`. Refused though innocent: `scripts/x.md:120`, `12:30:15`, `ratio 1:10`. These are false reds that the author sees.
- **F.** `check-plan-code.py --anchors .`: every anchor resolves once, 126 manifests, 11410 entries. Each of the nine new mutations was applied to a copy: the case in `expect` goes red each time, and all three case functions are green without one. Three of them also turn a second case red, which the sweep allows. The manifest holds 404 and the pin is 404; the growth row is 9 x 27 = 243 s.
- **G.** For the nine mutations' cases and `rows_run`: each goes red for its fault. The whole self-test: 495/495, in 1 min 49 s.
- **H.** All nineteen targets, each by its own fetch and rule (the conventions page is not there yet): eleven MET (R2 to R6, R8 to R13), eight NOT MET (R1, R7, `w4-main-page`, `w4-main-state-report`, `w4-command-shipped`, `w4-command-text`, `w4-command-followed`, `w4-conventions`), as stated.
- **I.** Not a loosening. `>` to `>=` in the case is what the rule already accepts, and the second half of the pair still sees an old page. In `ci.yml` the required list grows by eleven targets and none leaves; the step's time limit goes from 9 to 12 minutes. The changed helpers of earlier waves are extractions.

## Not checked

- **A.** Changes of two cells at once.
- **B.** A path cut in other rows' lines on a machine with a long temporary path.
- **C.** Lines that are continued with a backslash, `!` in an interactive shell, and variables beyond their refusal.
- **D.** A thread's states other than queued, parked and one pull request not found.
- **E.** Other languages and numbers written as words.
- **F.** The sweep itself was not run (forbidden here), nor the 27 s per mutation measured; the changed older mutations were checked for their anchors only.
- **G.** Linux, another time zone, another order of the cases, and red runs for the cases that no mutation names.
- **H.** The targets were called one by one in Python, not through `--run`; not every message and docstring was read.
- **I.** The CI run on this head and its time.

VERDICT: CONVERGED
