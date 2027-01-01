Reviewed head: 24c3df32602185d0e124ced9e1be0da3078b7566

## Findings

### CL1-1 — MINOR — `scripts/codex-review.py`, `run_codex`, `except OSError`
Claim: a `codex` that cannot be started ends with exit 1 and a verdict file; any other start error is a fault on this side.
True instead: only `EACCES` and `ENOEXEC` are recorded. Run through the real wrapper in a scratch repository, with a `codex` file built for another processor: `rc=1 traceback=True verdicts=[] OSError: [Errno 86] Bad CPU type in executable: 'codex'`; with a link that points at itself: `rc=1 traceback=True verdicts=[] [Errno 62] Too many levels of symbolic links`. Both are Codex being unavailable, not a fault on this side, so the comment is wrong for them. origin/master did the same.
Smallest fix: re-raise only the errors that are known to be on this side (`E2BIG`), and record the rest.

### CL1-2 — MINOR (already on origin/master) — `scripts/codex-review.py`, `run_codex`
Claim: a fault on this side is not told as exit 1.
True instead: a prompt of 3,000,000 characters gives `rc=1 traceback=True verdicts=[] [Errno 7] Argument list too long`, and a NUL in the prompt gives `rc=1 ... ValueError: embedded null byte`. The new comment says that such a fault is on this side, and the exit code then says the opposite: 1 is "Codex unavailable, fall back". origin/master gives the same code, so nothing got worse.
Smallest fix: turn both into exit 2 with a message that names the prompt.

### CL1-3 — MINOR (already on origin/master) — `scripts/check-selftest-counts.py`, `changed_paths`
Claim: no base gives an empty scope by mistake.
True instead: `--base ''` (an unset shell variable) still gives git exit 0 and no file, since `...HEAD` means `HEAD...HEAD`. `--base=-S`, `--base=-Gx`, `--base=-O`, `--base=--relative=` do the same, and `--base=--output=zz` writes a file named `zz...HEAD`. All are the same on origin/master. Run through the script at this head: `--changed --base=` and `--changed --base=-S` both print `nothing to check` and exit 0.
Smallest fix: resolve the base first with `git rev-parse --verify --end-of-options "<base>^{commit}"`, and refuse an empty one.

### CL1-4 — MINOR — `scripts/gates-for-pr.py`, docstring of `job_lines`
Claim: the change is complete for its readers.
True instead: the docstring still says "BOUND: `job_blocks` can start a job's block at a line not read here, one of the same name under a top-level key before `jobs:` (backlog #1043)". This change removed that bound.
Smallest fix: delete the sentence.

### CL1-5 — MINOR (already on origin/master) — `scripts/check-python-pin.py`, `_job_starts` and `unreadable_jobs`
Claim: no job of a valid workflow is missed.
True instead: a line that holds only a tab ends the `jobs:` block in both scans, so every job after it is missed and not reported: two jobs, the second without a pin, gives names `['a']`, unreadable 0, `verdict` 0. origin/master returns the same. No workflow here has such a line.
Smallest fix: skip a line with only white space in both scans.

### CL1-6 — MINOR (already on origin/master) — `scripts/transcript_browser.py`, `load_titles`
Claim: no paid title is lost; the new docstring says a damaged file "holds none to keep".
True instead: one bad entry among three (a blank gist) makes the whole file damaged, and the pass replaces it: `rc=0 saves=3 calls=7`, and the two good titles are gone. A cache that is a link into a folder that is shut is taken as no cache and the link is replaced (the file behind it stays). origin/master did both.
Smallest fix: make the docstring say that the good entries of a damaged file are lost too, or keep the entries that are valid.

### CL1-7 — MINOR — `scripts/batch-ci.py`, docstring of `_run`; backlog row 1062, "Not covered"
Claim: git can never stop to ask at the terminal, except for a password helper and for `ssh` asking for a key's passphrase.
True instead: by reading, not run: `GIT_TERMINAL_PROMPT=0` binds git only, and `ssh` also asks at the terminal to confirm an unknown host key and for an account password. The stated bound names one of three.
Smallest fix: write "`ssh` asking anything (a passphrase, a password, an unknown host key)" in both places.

## Held

- **A.** The blocks, names and order from origin/master and from this head are equal for the four workflows. A comment at column 0, `jobs: # x`, `jobs:` not last and repeated names read the same and right. A quoted job key, `"jobs":`, `jobs :`, `jobs: &j` and another indent are refused (rc 2) on both sides. In 200,000 made texts no job name was lost, and each of the 13,376 differences had a key of the job's name before `jobs:`. Raw CRLF is never met: the live reader translates it. The importers' suites pass: gates-for-pr 108/108, pre-ci-gates 114/114, compaction-state 240/240.
- **B.** `origin/mast*` through the script is now rc 2, CANNOT RUN. Branch, `origin/master`, full and short sha, tag, `HEAD~1` and `:/text` list the same files as before. A space, `-`, `--`, `^base`, a range and `HEAD:` fail on both sides. The one scripted caller passes `origin/master`. The bases that still give an empty scope are in CL1-3.
- **C.** batch-ci: 14 shapes of a tree line were driven through `_tree_violations`. origin/master showed the secret for six; this head shows it for two, a secret with a raw `/` and an address without a scheme, and neither is an address that `_no_users` claims to know. Every other cut of a child's words cleans first. Every child passes through `_run`. codex-review: missing, no execute bit, no program, empty, no interpreter, a directory, a dangling link and a shut PATH folder each end with exit 1 and a verdict with `gate_ran` false.
- **D.** 15 trials on both sides. A save that raises in `every` is tried again in `finally`, and the titles are kept if that one works; an exception in the middle keeps every title made so far; a directory stops before any call; a cache of mode 000 is left alone with no save and no call; a pass with nothing due saves once and still removes an old entry.
- **E.** In a folder without `.git` the five suites pass: 116/116, 269/269, 254/254, 132/132, and 156/156 with jsdom at hand (without it, ten jsdom cases fail, none of them new). The case for a cache without read permission has its own branch for root. The anchors check passes over 126 manifests. All 17 new or changed mutations were run and each dies through the case its `expect` names.
- **F.** The docstring counts are the counts run (116, 132, 269, 254, 156). Growth is 493.0 s against an allowance of 494 s. The pins agree with the manifests. The rows tell what was done, apart from CL1-7.
- **G.** By place: `_job_starts` — not a loosening (a job that read a pin from another key is now red). `"--"` in `changed_paths` — not a loosening. `_tree_violations` — not a loosening, the verdict is still the raw text's. `_run`'s environment — not a loosening. `except OSError` in `run_codex` — not a loosening: the exit code is 1 as before and the verdict says the gate did not run. `must_read` — not a loosening. `finally` saving only when titles are unsaved — not a loosening.

## Not checked

- Linux, and a real root user: the cases were read for both, not run.
- A computer whose git speaks another language: the case for the terminal prompt expects the English words, and `fixture_git` passes `LANG` and `LC_ALL` on.
- Two title passes at once: the lock was read, not raced.
- A real remote, over ssh or https: none was contacted.
- The ssh prompts of CL1-7 were not provoked.

VERDICT: CONVERGED
