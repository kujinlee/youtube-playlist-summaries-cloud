Reviewed head: e8f69a55c0533b5652577c82e029d0f8fb24e17e

Round 8, the Claude half alone. Subject: `git diff ae44dd2ee..HEAD -- scripts/ docs/backlog.md`, which is `scripts/transcript_browser.py` only. All trials ran in private clones with a scratch HOME.

## Findings

### CL8-1 — MINOR — no case holds the value that the program uses for PASS_DRAIN

- **Place:** `scripts/transcript_browser.py:444`, and the restore at `:3500`.
- **Claim:** `end_pass` gives 5 s in the program, so `read_pass` is held to TITLE_PASS_BOUND (152 s).
- **What is true:** it is so today, but nothing in the suite would notice if it stopped. The suite overwrites PASS_DRAIN with 2 before its first case, so the value assigned at line 444 is never read by a case.
- **Evidence:** in a clone, `PASS_DRAIN = KILL_DRAIN` was changed to `PASS_DRAIN = 60`. `transcript_browser.py --self-test` then gave rc 0, `160/160 self-test cases passed`. The unchanged script gave the same: rc 0, 160/160. With 60 the real bound would be 140 + 2 + 120 = 262 s, and TITLE_PASS_BOUND would still say 152.
- **Smallest fix:** one case that compares the saved value with the constant, `saved[4]` with `KILL_DRAIN`, and one mutation that changes line 444. Or file it.

### CL8-2 — MINOR — the name of case P18 says KILL_DRAIN where the case now runs to PASS_DRAIN

- **Place:** `scripts/transcript_browser.py:2991`: "it kills on, to KILL_DRAIN, while a member lives or /proc cannot be read".
- **What is true:** `linux_end` sets PASS_DRAIN to 0.6 and leaves KILL_DRAIN at 5, so in this case the kills go on to PASS_DRAIN. At ae44dd2ee the sentence was true, because `linux_end` set KILL_DRAIN itself. This was found by reading the diff.
- **Same cause:** the docstring of `end_pass` (`:964`, `:973`, `:974`) names KILL_DRAIN, and the code below it reads PASS_DRAIN. It is true of the program, where the two are equal, and not of the self-test. Line 444 is the only place that explains it.
- **Smallest fix:** say PASS_DRAIN in the docstring of `end_pass`. The case name is the `expect` of three mutations (two `end_pass` entries of Task 4 and the r5 CANNOT TELL entry), so changing it means changing the manifest too; leaving the name as it is is reasonable.

## Held

- **A.** A fresh import reads PASS_DRAIN 5, KILL_DRAIN 5, TITLE_PASS_BOUND 152. `end_pass` on a stand-in that cannot be reaped called `wait(timeout=5)`. The only assignments to PASS_DRAIN are line 444 and those inside `_self_test_body`.
- **B.** From a probe placed inside the suite: `end_pass` called directly and from another thread waited `[2, 2]`, while KILL_DRAIN was 5 and `child_span(140, 45)` was 87. After a raise inside the `try`, PASS_DRAIN was 5 again. **A raise between the saving line and the `try`** (`_world` made to raise) also leaves 5: the value is set only inside the `try`, so nothing has been changed yet and nothing needs restoring. `saved[2:]` has three members for three targets, and the other reader, `saved[3]` at line 1830, still reads MARKED. By reading: 0.6 s is set only in `linux_end`, which serves P18 and P19 and restores the outer value in its `finally`. A child process that the suite starts has its own copy of the module, with 5 s; the two kinds read here (`--title-pass` and `pass_seen`) do not call `end_pass`.
- **C.** With `def second_way(): return _self_test_body()` added, `check-fixture-git-isolation.py` answered rc 1: "REFUSED scripts/transcript_browser.py:1693: `_self_test_body` is the isolated suite, but it is also reached here, OUTSIDE fixture_git.isolated()". These gave rc 0 with the same message at ae44dd2ee and at this head: `check-canonical-source.py`, `check-plan-code.py --anchors .`, `check-ratchet-contract.py`, `check-main-drivable.py`, `check-fixture-variation.py`. The isolation check on the unchanged head gave rc 0. This compares their answers on the two real trees; it does not plant a defect for each.
- **D.** The other comments and docstrings that name either constant are true, by reading: line 443, line 444, `child_span`, TITLE_PASS_LIMIT, TITLE_PASS_BOUND (140 + 2 + 2 * 5 = 152), `read_pass`, `linux_end`, and "At most 2 * KILL_DRAIN" for the program. The exception is CL8-2.
- **E.** The first anchor of all 182 mutations of this script occurs exactly once. Five were run, and each was killed by the case it names: `end_pass` kills the group once; `end_pass` kills nothing once the pass has exited; `end_pass` does not ask /proc; `end_pass` reads CANNOT TELL as empty; one empty scan stops the loop. "selected 5, measured 5, not ok 0".

## Not checked

- **Linux.** All runs were on macOS. That a mutated suite there now ends inside 600 s, and the "about 120 passes" and "past the 600 s" of the new comment, rest on round 6's measurements.
- **C, in part.** `check-selftest-counts.py` was stopped before it answered, since it runs every suite. `check-shipping-sets.py` was not run.
- **E, in part.** The mutations of `child_span` were not run: their anchors and cases are not in the diff.

VERDICT: CONVERGED
