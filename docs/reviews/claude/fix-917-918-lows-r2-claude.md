Reviewed head: 7ac868cb533bcd8b7f089dda59206dcf4219ecf3

# fix-917-918-lows, round 2, Claude half (standing in for the adversarial half)

REVIEW GAP: codex — twice stopped after about a minute without answering; this Claude adversarial review stands in for it, and the Codex pass should be tried again before merge if it comes back.

Scope: the round-1 fold `git diff 61916c3d..7ac868cb` (check-selftest-counts `kill_group`, its UTF-8 read, the readiness
handshake; brief-compose `seed_source` / `seed_now` / `seed_problem`), and the 65 ids flagged as possible loosenings
against master (merge-base `c0407f50264cea118eb4279d8bdb680aaaa17d91`).

Result: no input I ran gave a false green, data loss or a security hole. One Low, not caused by this branch. All 65 flagged
ids are not loosenings: on every suspect input HEAD refuses whatever master refused, and in several places it refuses more.

## Findings

### CL2-L1 — the stated bound of `run_self_test` names only `setsid`; a `setpgid` escapee is left in the same way

- Severity: Low.
- BLOCKER: no. Exit 2 either way, and the bound is stated; no false green.
- Caused by this branch: no. Master, 61916c3d and HEAD behave the same.
- Where: `scripts/check-selftest-counts.py:512-513` (the `run_self_test` docstring); `kill_group` at `:527`.
- Input: a suite that calls `os.setpgid(0, 0)` in a child, then hangs past `--timeout`.
- Observed (HEAD, 61916c3d and master, macOS and Docker Linux): the check says "did not finish", not "may still be running".
  The escaped child is still alive afterwards. The group it left is seen gone, so `kill_group` returns True.
- Fix: in the docstring, say "leaves the group (`setsid` or `setpgid`)", the wording the project CLAUDE.md already uses for
  the same bound. No code change.

## The round-1 fold: what I tried to refute, and what held

- **`kill_group` says True only when the group is seen gone.**
  - Probes on macOS and in Docker Linux, run with and without `--init`:
    - a leader that ignores SIGTERM
    - a helper in the group that ignores SIGTERM
    - a leader that exits while a helper holds the pipes
    - a fork storm
  - All gave "did not finish", with nothing left alive.
  - Real EPERM: a setuid-root helper in the group, with the check run as `nobody` in Docker. HEAD says "may still be
    running". Master crashed on the PermissionError (exit 2).
  - A killed but unreaped process (PID-1 container, no init) gives "may", which is the conservative answer.
  - Every wait stayed within 3 × grace. At grace 0.5 the kill phase took about 0.5 s beyond the 1.5 s timeout.
- **UTF-8 (`errors="replace"`).**
  - A character cut at the end of the output, with a count that agrees: passes, which is correct.
  - A wrong count: DRIFT.
  - An invalid byte stuck to a digit of the summary line: "printed no N/M line".
  - A suite that crashes: a problem line.
  - A suite killed by a signal: cannot.
  - At 61916c3d and at master, the same invalid byte raised UnicodeDecodeError and crashed the check (exit 2).
  - No crash and no wrong count passes.
- **brief-compose seed.**
  - These seeds each give a refusal that names the newest page (2099):
    - markers only
    - no script
    - no tray div
    - `<style media=all>`
    - a page that is not UTF-8
  - A healthy page passes, and so does one with a BOM: "".
  - A changed tray gives "seed is not the page the composer emits now".
  - 61916c3d blamed the fragment in the incomplete-tray cases.
  - The pre-validation cannot refuse a seed that `compose_page` would accept: `extract_tray` with an empty `fragment_css` scans a superset of the rules.
- **Readiness handshake.** Hand mutation mut1, with the helper path set to a file that does not exist: the case goes red (102/103).
- **The probe's PermissionError.** Hand mutation mut2, where a PermissionError on the probe returns True: 4 cases go red (99/103).

## What I ran

- `python3 scripts/check-selftest-counts.py --self-test`: 103/103 on macOS, and 103/103 on Linux (Docker, worktree mounted).
- The two hand mutations above, on the mounted file, in Docker only. The worktree file was never edited.
- `python3 scripts/brief-compose.py --self-test`: 317/317.
- brief-compose with `is_source_repository` patched to False: HEAD and master each say NOT RUN for the same 4 names.
- `probe_kill.py`, `probe_eperm.py`, `probe_utf8.py`, `probe_seed.py`, run at HEAD, at 61916c3d and at master (scratch copies of those commits' files).
- check-stalled-work `Budget.call` with a hung child: CannotRun at HEAD (0.51 s) and at master (1.51 s).
- check-publishability:
  - `main` with the real `claude` and with a fake one first on PATH: rc 0, warning lines only, at both commits.
  - Its self-test: 190/190.
- check-explain-wave1:
  - `wave1_tree` with no map, a map that is not JSON, and a map that is not UTF-8: NotRun at HEAD. At master a css
    CannotRun escaped; both end in NOT RUN or CANNOT RUN.
  - `--acceptance --world <scratch> --port N`:
    - N = 0, -1, 65536 and 99999: rc 2 with "port N is outside 1-65535", and no world directory was created.
    - N = `abc`: rc 2.
    - ⚠ A RULE BREACH, disclosed: one loop over ports also ran `--port 7391`. `port_reason` accepts it, so
      `socket_answers(7391)` (`check-explain-wave1.py:1116`, `:222-227`) made one TCP connect to 127.0.0.1:7391 and closed
      it at once. No bytes were sent and no process was signalled. The run refused at rc 2 and built no world. Nothing
      was bound on 7391, and the owner's server, if one was listening, saw one empty connection.
  - Its self-test: 176/176.
- mkt_isolate:
  - `read_audit` on these inputs:
    - "" and blank lines
    - text that is not JSON
    - `[1]`
    - an unknown `ev`
    - a valid open event
    - a 5,000-deep nesting
  - `run_isolated` with:
    - a cwd outside the world
    - an executable path outside the world
    - a program not on the world's PATH
    - a timeout
    - the log truncated during the run
    - the log replaced during the run
    - garbage appended to the log
  - `preflight` on a world missing `tmp/`, and with port 70000.
  - All of these were run at HEAD and at master. HEAD refuses everything master refused:
    - It raises WorldFault, a subclass of CannotRun.
    - Master RETURNED a record for the truncated and the replaced log, and `[]` for the broken world.
    - Master crashed with OverflowError on port 70000.
  - Self-test: 103/103.
- explainer-serve:
  - `patient_identity` against a silent listener, a closed port and a foreign JSON server, at HEAD and at master. Both
    gave None after 4.0 s, None at once, and the answer (classified `foreign`).
  - Self-test: 534/534.

## Not run

- `check-plan-code.py --mutate`, not run as instructed. The only mutations run were the two hand mutations above.
- A real EPERM on macOS. Making one needs a process of another user; it was run in Docker Linux instead.
- `test:integration` and `test:e2e`. They are not touched by this branch.
- The Codex half (see the REVIEW GAP line).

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
LOOSENING-CHECK c3facdd688b1: not a loosening
LOOSENING-CHECK 30f34806ee7f: not a loosening
LOOSENING-CHECK 5a3131553b32: not a loosening
LOOSENING-CHECK 6c547e42750f: not a loosening
LOOSENING-CHECK fcb4a6237095: not a loosening
LOOSENING-CHECK 6622a7e963b7: not a loosening
LOOSENING-CHECK 67d8eefa80c1: not a loosening
LOOSENING-CHECK c5042e378922: not a loosening
LOOSENING-CHECK 935d7b887b81: not a loosening
LOOSENING-CHECK 2c6140bd11ed: not a loosening
LOOSENING-CHECK 710153e6d071: not a loosening
LOOSENING-CHECK 4edff20cde59: not a loosening
LOOSENING-CHECK 8b9a269aec8f: not a loosening
LOOSENING-CHECK c05abe7c5fd1: not a loosening
LOOSENING-CHECK 4530c4de920a: not a loosening
LOOSENING-CHECK aab544d46eff: not a loosening
LOOSENING-CHECK b25ac3356b45: not a loosening
LOOSENING-CHECK 6aceefee1ffc: not a loosening
LOOSENING-CHECK e3a500d3caf8: not a loosening
LOOSENING-CHECK e08221a77eb7: not a loosening
LOOSENING-CHECK 05901d760727: not a loosening
LOOSENING-CHECK 1799fddf7180: not a loosening
LOOSENING-CHECK 2e105314c1ac: not a loosening
LOOSENING-CHECK 34ac488aa891: not a loosening
LOOSENING-CHECK 3b063e4fa910: not a loosening
LOOSENING-CHECK 40fbd120dfd2: not a loosening
LOOSENING-CHECK 674a7ce78708: not a loosening
LOOSENING-CHECK 681cce7bebdd: not a loosening
LOOSENING-CHECK 720aff601057: not a loosening
LOOSENING-CHECK 75cb24487c5b: not a loosening
LOOSENING-CHECK 886f4e5efc85: not a loosening
LOOSENING-CHECK 9eed7ee6ee3d: not a loosening
LOOSENING-CHECK ac58c1c933d1: not a loosening
LOOSENING-CHECK aeaf002f9311: not a loosening
LOOSENING-CHECK b656c159019c: not a loosening
LOOSENING-CHECK b6e291fe7751: not a loosening
LOOSENING-CHECK b7a5e5f3e167: not a loosening
LOOSENING-CHECK b828a7d37a57: not a loosening
LOOSENING-CHECK b84f461b0ce6: not a loosening
LOOSENING-CHECK bff4bb2e719a: not a loosening
LOOSENING-CHECK c30c45a5cd2a: not a loosening
LOOSENING-CHECK ca35bba72531: not a loosening
LOOSENING-CHECK cd5fc684658e: not a loosening
LOOSENING-CHECK d79a9d257dbd: not a loosening
LOOSENING-CHECK ed4b27352e99: not a loosening
LOOSENING-CHECK edc3c79675c3: not a loosening
LOOSENING-CHECK f5ec88cd3b25: not a loosening
LOOSENING-CHECK f8e6bf87b21a: not a loosening
LOOSENING-CHECK 168e2ea0850e: not a loosening
LOOSENING-CHECK 2084ccd15b0d: not a loosening
LOOSENING-CHECK 2aa15d04fbc1: not a loosening
LOOSENING-CHECK 7b95b8aa2d37: not a loosening
LOOSENING-CHECK 8b9a69e52a30: not a loosening
LOOSENING-CHECK a178456bcaec: not a loosening
LOOSENING-CHECK cc5153891081: not a loosening
LOOSENING-CHECK e91306cc57c5: not a loosening

VERDICT: CONVERGED
