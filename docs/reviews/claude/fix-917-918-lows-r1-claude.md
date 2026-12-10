Reviewed head: 587a7fe076a5d19df150737d1d712644f870f1c7

# fix-917-918-lows, round 1, Claude half

Scope: `git diff 45dbe0ff7a42e3724bd4d3278434a4ea90811907..587a7fe07`, two commits. Both rows' stated defects are fixed.
Five Low findings, no blocker. No input gave an exit 0, or a verdict other than CANNOT RUN, for a suite that timed out.

## Findings

### CL1-L1 — on macOS a living process is reported as gone when the group forks while SIGKILL is sent

Severity Low. BLOCKER no (exit 2 either way, no false green). Caused by this branch: the survivor no, the claim that it is
gone yes. `scripts/check-selftest-counts.py`, `kill_group`, `return killed` and the docstring's last line.

Input: a suite that ignores SIGTERM and has a helper that forks a child and exits, over and over, for 6 s; the last one
writes its group id to a file. `run_self_test(timeout=0.6, grace=0.1)`, 40 runs. `kill_group` returned True 40 times, and
in 23 of them a process of the killed group wrote the file about 5.3 s AFTER the return. A second run: 13 of 25. One SIGKILL
to a group on macOS can miss a child being forked; that child is alive, accepts signal 0, and `killed` is True.
The verdict is the plain "did not finish". The base leaves the same survivor (9 of 20 runs) with the same line.
Expected: the process is killed, or the line says one may be left. The shape is rare: it needs a helper that ignores SIGTERM and
starts processes at that moment. On Linux I expect no survivor (the kernel restarts a fork that has a signal pending); reading only.

Fix: send SIGKILL again a few times BEFORE the reap, while the unreaped suite still holds the group id, and stop at the
first refusal. I ran that (up to 20 sends, 5 ms apart): 0 survivors in 25 runs. Otherwise, state the bound in the docstring.

### CL1-L2 — the docstring says "with no refusal since", and the code does not check that

Severity Low. BLOCKER no. Caused by this branch: yes. `scripts/check-selftest-counts.py`, `kill_group`, the probe loop.

Input: SIGKILL accepted, the first probe refused, the second accepted (answers injected). `kill_group` returned True. The
docstring says only "no such group", or a SIGKILL accepted "with no refusal since", is True. A refusal followed by an
acceptance is a living process whose user changed, for example a helper that dropped its privileges. A mutation that sets
`killed = False` on a refused probe, which is the documented rule, leaves the suite at 97/97, so no case holds either reading.
Fix: set `killed = False` in the probe's `except PermissionError`, and add the row `(None, None, [refused, None])`.

### CL1-L3 — a timed-out suite whose output stops inside a character is still "the check itself crashed"

Severity Low. BLOCKER no. Caused by this branch: no; the base has the same `communicate` call (read, not run on the base).
`scripts/check-selftest-counts.py`, `kill_group`, `proc.communicate(timeout=grace)`.

Input: a suite that writes `ok ` and two of the three bytes of a check mark, flushes, and sleeps. Result:
`cut_utf8.py: the check itself crashed (UnicodeDecodeError: 'utf-8' codec can't decode bytes in position 3-4 …). NOT CHECKED.`
This still meets backlog #917's own FAILS IF ("reported as anything but did not finish"), and the decoding error leaves
`kill_group` before the probe, so a process left running is not mentioned. Ordinary buffered `print` output did not
produce it: 0 of 120 lengths ended inside a character. It needs raw bytes from the suite or from a tool it runs.
Fix: the output is thrown away here, so catch `UnicodeDecodeError` beside `TimeoutExpired`, or open the pipes with
`errors="replace"`.

### CL1-L4 — a newest page with a broken tray is still blamed on the healthy seed fragment

Severity Low. BLOCKER no. Caused by this branch: no; it is the sibling of the defect fixed. `scripts/brief-compose.py`,
`seed_problem` and `seed_now`.

Input: `docs/explainers/2099-01-01-topic-new.html`, valid UTF-8, holding the three tray markers and no tray, beside a healthy
older page, seed and fragment. Result: `the seed cannot be composed from scripts/fixtures/seed-page.fragment.html: brief-compose:
incomplete tray in source (css=False markup=False script=False)`. The page is never named; `--reship-seed` gives the same
refusal, also without a name. Not UTF-8, no read permission, and a directory with a page's name are all named correctly now.
Fix: name the source page in the composing step as well, for example `composed from <fragment> with the tray of <page>`. The
new case asserts the fragment is absent from the reason only for the undecodable page, so it stays green.

### CL1-L5 — three new behaviours that no case holds

Severity Low. BLOCKER no. Caused by this branch: yes. Each edit below left the self-test fully green.

- `time.sleep(grace / 20)` in the probe loop replaced by `pass` (97/97). Without the wait, 20 probes pass in microseconds, and a killed
  helper that macOS has not yet reaped would be reported as possibly running: the opposite error to the one fixed.
- `range(20)` made `range(2)` (97/97). Same effect. The injected row needs only two probes.
- `step = "the newest page with a tray cannot be read"` removed from `seed_problem` (315/315). The reason then reads
  `<seed page> cannot be read: … <page> is not UTF-8`, which blames another healthy file.

Fix: give the "reaped a moment later" row several refusals, and assert that the probing lasts about `grace`; assert that `SEED_PAGE`
is absent from the reason in the first backlog #918 case.

## Pressed, and held

- Real signals on macOS: a suite that ignores SIGTERM, a stopped suite, an in-group helper that ignores SIGTERM, and an escaped
  helper holding the pipe all gave "did not finish", with nothing left in the group, in 1.5 to 2.0 s (timeout 1.0, grace 0.5).
- A dead process whose living parent left the group and does not reap it gives "may still be running", although it is dead.
  That errs on the safe side, and the line says "may".
- Group id reuse: both real signals are sent before the reap, so the id is held. After the reap only signal 0 is sent, which
  cannot harm a process that took the id. `proc.kill()` polls first and does not signal a reaped process. (Reading.)
- Time bound: at most about three times `grace` after the timeout, except `proc.wait()` after an accepted kill, which has no bound
  for a process stuck in the kernel. The base has the same wait. (Reading.)
- Linux, by reading: an exited, unreaped group accepts signals there, so the first real-signal case goes through "no such group"
  after the reap. The injected rows do not depend on the platform's answer.
- Load: 12 self-tests at the same time, load average about 28: 12 of 12 gave 97/97. By reading, one window is left: if
  `escapes.py` is killed between opening and writing `escaped.pid`, `int("")` ends the self-test. It is a few microseconds wide, 1.0 s
  after the start; I did not hit it.
- Cost: three paired runs, base 7.9 / 7.1 / 9.0 s, head 11.5 / 11.1 / 11.3 s. The waits are the cases' own timeouts. The growth gate
  passes (62.2 s against 64 s). The slower suite is not in that price: about 3 s times 72 mutations, some 220 s a full sweep.
  The growth row says so openly, so this is not a finding.
- All 10 new backlog #917 mutations, the re-anchored one, and all 4 backlog #918 mutations turn the case they name red, for the stated reason.
- `brief-compose` without `docs/marketplace/components.json`: 311 passed, 4 NOT RUN, exit 4; 315 in all, as declared.
- No page or seed is accepted that the base refused: the decode stays strict, and the comparison is still of whole pages.

## What I ran

Both self-tests at the head (97/97, 315/315); `check-selftest-counts.py --only` on the two; `check-sweep-growth.py --base 45dbe0ff7a…`;
probes of `kill_group`, `run_self_test`, `seed_problem` and `seed_now` with the inputs above; the 15 mutations and 7 of my own on
one scratch copy outside the repository, deleted afterwards. Every process signalled was started by a probe.

## Not run

Anything on Linux (Docker did not answer within 15 s); a process of another user (injected answers only); the full
mutation sweep and the all-manifest anchor check; the full `check-selftest-counts` run; the CI workflows. The Codex half was not read.

## Loosening answers
LOOSENING-CHECK 69b1456f8b74: not a loosening
LOOSENING-CHECK 2d3b5fd83e12: not a loosening
LOOSENING-CHECK 69f548ea3797: not a loosening
LOOSENING-CHECK 70c62b6bd5ed: not a loosening
LOOSENING-CHECK b221af20679c: not a loosening
LOOSENING-CHECK b4150cf4ea2d: not a loosening
LOOSENING-CHECK 2cc4712ec19a: not a loosening
LOOSENING-CHECK 3f4645ce7df5: not a loosening
LOOSENING-CHECK 6414dce13074: not a loosening

VERDICT: CONVERGED
