Reviewed head: 046ab14aba44ad447265dae5588726e1e111d6eb

# Backlog #998, slice B (owner stop names its ask): adversarial review, round 2 (Claude half)

REVIEW GAP: codex — alternation

Subject: `git diff origin/master...HEAD` on `build-998-owner-stop`, with the round 1 fold (`20d914525..HEAD`) read
separately. Every experiment ran on a clone of the head outside the repository.

No BLOCKER, no MAJOR. One MINOR, three NITs. None makes a fired stop exit 0, and none refuses an honest state today.

## Findings

### CL2-1 — MINOR — the time bound covers the stop script's run, not its import, so a script that hangs on import still hangs the guard

`scripts/check-owner-stop.py:113-133` (`_load`, `read_declaration`), called before `run_stop` in `_check`; the claim is
in the docstring ("a stop script that itself failed or did not finish within STOP_TIMEOUT_S") and in
`.github/workflows/ci.yml:1020-1021` ("a stop script that outlives the guard's time bound included").

**Input:** a registered script with a valid `OWNER_STOP` and a module-level `time.sleep(25)`; bound 1 s.
**Observed:** no output for 25 s, then rc 2 after 26.0 s. The import ran in the guard's own process, unbounded; only
the second execution was killed at 1 s. A script that never finishes importing would hold `verify` until its 30 minute
limit and name no stop, which is the outcome CX-1 was about.
**Expected:** CANNOT RUN within the bound, or a text that says the bound starts after the import.
**Fix-induced:** partly. The unbounded import predates the fold; the fold wrote the sentence it makes false.
**Reach:** none today. `check-inventory.py` does no work at import. It fails as a red job, never as a pass.
**Proposed fix:** one clause under BOUNDS ("the declaration is read by importing the script in this process, with no
time bound"), or read the declaration in a child under the same `timeout_s`.
In the same place: `_load` does not put the module in `sys.modules`, so a gate that has
`from __future__ import annotations` and a `@dataclass` is refused with `AttributeError: 'NoneType' object has no
attribute '__dict__'`. That is rc 2 and loud, but the message does not help. Register the module before `exec_module`.

### CL2-2 — NIT — a gate that exited its stop code is reported as "did not finish … and was killed" when a process it started holds the pipe

`scripts/check-owner-stop.py:145-152` (`run_stop`).

**Input:** a script that starts `sleep 8`, prints, and exits 7 at once; bound 2 s.
**Observed:** rc 2 at 2.0 s: "it did not finish within 2 s and was killed". The script had finished with its stop code;
only its output pipe was still open. The rc is right (CANNOT RUN) and the guard does NOT hang past its bound; the stated
cause is false. **Fix-induced:** yes. **Proposed fix:** "it, or a process it started, still held its output after N s".

### CL2-3 — NIT — with ten asks on one day the answered line names `-9`, and that bound is not in the code

`scripts/check-owner-stop.py:103` (`max(was)`).

**Input:** answered `2026-12-22-bar.md` and `-2` to `-10`. **Observed:** "its ask docs/asks/2026-12-22-bar-9.md IS
answered". The rc is right, and an OPEN `-10` is accepted (rc 0). The coordinator's round 1 file states the bound; the
docstring does not, and the case's name says LATEST. **Fix-induced:** yes. **Proposed fix:** none needed, or one clause
beside `max`.

### CL2-4 — NIT — the quoted gate output is neither escaped nor bounded

`scripts/check-owner-stop.py:183-185`, and `said[-1]` on the rc 2 line (`:178`).

**Input:** (a) output containing `ESC[2K`, CR and NUL; (b) 200,000 lines; (c) a 100,000-character last line, rc 8.
**Observed:** (a) the escape and NUL bytes reach the terminal raw; (b) 5.0 MB printed; (c) a 100 KB verdict line.
What does hold: `splitlines` breaks at CR and VT, so every line gets the `  | ` prefix, and neither a line reading
`ok — scripts/stop.py: …` nor `::error::` can start a line. The scripts are this repository's own, so the harm is a
messy log. **Fix-induced:** yes for the block, no for the last line. **Proposed fix:** print the last 40 lines through
an escape of non-printing characters, or leave it.

## Held

- **No false 0 found.** Real scripts, one id removed from both `fired_over` lists, each state committed, with
  `check-ask-store.py --base HEAD~1` beside it (rc 0 every time):

  | State | guard rc |
  |---|---|
  | re-fired, no ask | 1, with the gate's "phase-1 rows now also: agent-watchdog" under it |
  | the ask added, open | 0 |
  | that ask answered, nothing recorded | 1, both causes |
  | `-2.md` added on the same day, open | 0 |
  | `-2.md` answered and the inventory recorded in one commit | 0 |

  So the PR that adds the ask and the PR that answers and records it are both green. The guard reads only files the
  checkout has: `docs/asks/`, the inventory's inputs and the scripts.
- **The timeout.** A child ignoring SIGTERM (2.0 s: the kill is SIGKILL), a child that hangs with a grandchild on the
  pipe (2.0 s), and partial output then a hang: all rc 2 at the bound, never INTERNAL ERROR. Death by signal is rc 2.
- **The answered line.** Both remedies are true of their own case, neither cause is claimed, and the gate's accurate
  reason is quoted. The printed `-2.md` form passes the guard and the ask store.
- **CX-2, claims.** The docstring, both verdict lines, `ci.yml`, the checklist and dev-process rows and the needs-you
  skill all say FILE NAME and promise nothing about the subject.
- **CL-2, CL-5, CL-6.** Empty table, shared slug and either order of codes: rc 2, each reproduced by its mutation.
- **Mutations.** All 26 `check-owner-stop` entries, and the 4 `check-inventory` entries that touch the new line, applied
  by hand on a copy: every one is red and each `expect` matches exactly one failing case; the control is rc 0. I
  then tried nine edits of my own. One died (`_check` ignoring `main`'s table). Eight survive: `sys.exit` dropped from
  `__main__` (it would make every live run exit 0; no self-test reaches that line), the child's stderr dropped, a strict
  decode, a wrong default root (loud in CI), the answered reader's problems dropped, a truncated quote line, and two
  message-text removals ("and was killed", "record it, exactly as answered"). Coverage notes, not findings.
- **Pins, recomputed.** `edges_at` gives 465 edges at the head and `b7292a5964dd722e`; against `origin/master` (461) it
  gained exactly the four edges the comments name and lost none. `check-fixture-variation` rc 0 and 87/87.
  `check-sweep-growth --base origin/master`: growth 327.1 s, allowance 328 s, rc 0.
- **Suites and gates on the clone, rc 0:** `check-owner-stop` 22/22 and live, `check-inventory` 376/376 and live,
  `check-plan-code --anchors .` (9871 entries), `check-docs`, `check-ratchet-contract`, `check-ask-store`,
  `check-python-pin`, `check-main-drivable`, and `check-shipping-sets --self-test` 241/241 (with the main checkout's
  `node_modules` linked in; a first run without it was 201/241 for that reason).

## Not run

- `check-selftest-counts.py`: no verdict inside my limit. Both stated counts were checked by running the suites.
- The mutation sweep (CI's), and CI itself.

## Loosening answers

`check-merge-ready.py --flagged-block`, run from the worktree, exited 0 and printed nothing: no line is flagged, so
there is nothing to answer.

VERDICT: CONVERGED
