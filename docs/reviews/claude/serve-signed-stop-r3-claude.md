Reviewed head: ec94892e298914a4e1e8ae1df01d8fa01ae47f1b

# serve-signed-stop — adversarial review, round 3 (Claude half)

Backlog #748. Subject: 1adb195f (three self-test cases that vary `request_stop`, `forget_own` and `finish_stopped`,
plus one `EXEMPT` row in `scripts/check-fixture-variation.py`) and 1d9ad9f7 (two classifier cases for the root and
port FIELD checks, and the two manifest entries re-pointed at them). Codex is skipped this round (alternation). The
merge of origin/master (ec94892e) is not the subject. Every experiment ran in a `git archive HEAD` copy under a fresh
`mktemp -d`, and each mutant ran in its own copy of that. No live server was touched: the suite binds only ephemeral
ports, and no port was named by hand. Nothing in the worktree was edited except this file and its verdict.

## Findings

### L1 (Low, fix_induced: true) — the signed-stop case checks only the ACK, not what `request_stop` signs

`scripts/explainer-serve.py:7690-7727` (`_ask_signed` and the case "#748 request_stop is acked only when it signed for
the server that answers"). The one-shot listener reads the nonce and answers with `stop_ack(...)`. It never checks the
request's `mac`. So the case proves that `request_stop` VERIFIES the ack against `ident` and `root`. It does not prove
that `request_stop` SIGNS the request for them, which is what the case name and the commit message both claim.

Measured with a hand mutant on a copy. I changed the request body in `request_stop` to
`stop_mac(ident["token"], nonce, 0, port, str(root))`, which signs for the wrong pid. Result: 430/437. **The new case
PASSED.** Seven end-to-end cases went red: the control, Z1, the replay case, Y4, X6 on two ports, and both "behaviour
11" cases. So the defect is caught by the suite, but not by the case that says it catches it.

Fix: make the listener call `accept_stop(payload, "tk-S", 5151, port, "/srv/a", set())` and answer 403 unless it
returns `"ok"`. The case then covers both directions at no cost. The other option is to rename the case to "acked only
when the ACK verifies for…".

### L2 (Low, fix_induced: true) — two legs of the `forget_own` case cannot fail for a realistic mutant

`scripts/explainer-serve.py:7783-7808` (`_forget_scoped`). Legs 1 and 2 call `forget_own` at another root (`b`) and
at another port (9102). At those paths no token file exists, so they return `None` with the files kept for ANY
`forget_own`. The case is still able to fail as a whole, but only through other legs. I measured two hand mutants on a
copy:
- `tokenfile_for(root, PORT)`: 435/437.
- `tokenfile_for(ROOT, port)`: 435/437.

Both mutants went red only through the `finish_stopped` leg (and the existing XM2 case). Legs 1 and 2 passed under
both. The token leg and the pid leg do bite: dropping the pid compare gave 435/437, with this case red. Fix: drop legs
1 and 2, or reword the case so they read as path scoping. The other option is to run the `finish_stopped` leg at two
roots and two ports, which is where the root and port arguments are actually exercised.

### Info — the deadline case and the two classifier cases hold

- **The deadline case bites.** I replaced `timeout` with `STOP_ASK_TIMEOUT` in `request_stop`: 436/437, and "keeps the
  deadline it is given" went red.
- **The two re-pointed manifest entries die by the cases they now name.**
  - "the classifier ignores the root" (`if served != str(root):` → `if False:`): 436/437, red only via "an answer whose
    ROOT field names another root…".
  - "r1 X6 the classifier ignores the port": 435/437, red via both cases it names.
- **Ack-side mutant.** I pinned the ack verify to pid 5151. Result: 429/437, and the new signed case went red.
- **The upper timing bound is safe under load.** The silent-listener case's upper bound (`< timeout + 0.5`) passed
  with seven suites running at once (load ~7).
- **The time budget is still short, and this round does not cause it.** The suite is now 437 cases. One unloaded
  run took 124 s wall time, against `SUITE_TIMEOUT = 120` (`scripts/check-plan-code.py:114`). r2 measured the same
  shortfall. The five new cases add about 1 s (two silent-listener waits of 0.2 s and 0.4 s, plus four one-shot
  listeners).

## REFUTE questions — what was checked and held

1. **Can each new case fail?** Yes, all five, each by a hand mutant on a copy: B, C/D/E, F, G and H above. The
   caveats are L1 (the signing direction is not what the case catches) and L2 (two legs are inert).
2. **Did a case change weaken an assertion, or rely on ambient state?** No.
   - 1adb195f only ADDS cases.
   - 1d9ad9f7 removes two `expect` names from manifest entries: the old root case, and the end-to-end X6 "never
     signalled" case. Since the proof binds root and port, neither case can go red under those mutants. Keeping
     them would have left an expectation that could never be met (the shard 29 red). Both cases still run, and the
     end-to-end X6 case is still expected by two other entries ("start returns 0…" and "stop signals the recorded
     pid again").
   - The new cases use ephemeral `(HOST, 0)` listeners, a `TemporaryDirectory`, and a redirected stdout. They read
     no real port and no real state dir.
3. **Did `check-fixture-variation.py` loosen?** One `EXEMPT` row was added: `request_stop.host`. The reason holds.
   `HOST` is the module constant, and every caller (`stop_by_record`, `stop`, the suite) passes it. No other line in
   the script changed on the branch (`git diff origin/master...HEAD -- scripts/check-fixture-variation.py`: 2
   insertions, a comment and that row). The other 12 parameters it reported are now varied, so they are not exempt.
4. **Do the manifests and pins agree?** Yes. The manifest still has 197 entries, unchanged by 1d9ad9f7. Only two
   `expect` lists were re-pointed. `check-selftest-counts.py --only scripts/explainer-serve.py` agrees with the 437
   in the usage line.

## rc table

| command | rc | result |
|---|---|---|
| `python3 scripts/explainer-serve.py --self-test` (copy) | 0 | 437/437 passed, 124 s |
| `python3 scripts/check-fixture-variation.py` | 0 | OK — 2821 parameters, 98 ratcheted, 92 exempt |
| `python3 scripts/check-selftest-counts.py --only scripts/explainer-serve.py` | 0 | 1 of 99 pinned suites verified |
| `python3 scripts/check-plan-code.py --mutate . --only scripts/explainer-serve.py` | 1 | CANNOT RUN — the control run did not finish in 120 s |
| hand mutants A–H (8, each in its own copy) | 1 each | A: the new signed case passed (L1); B–H: red via the cases named above |

## NOT RUN

- **The `check-plan-code.py --mutate` sweep for `explainer-serve.py`.** The control run timed out at 120 s while six
  of my hand-mutant suites were loading the machine. Even with an unloaded machine, the suite is at 124 s against the
  120 s budget (see Info above). A full 197-entry sweep at about 2 minutes per suite is far past the local limit.
  This is CI's. Treat it as NOT RUN, not as a pass. The two entries this subject re-pointed (G, H) were run by hand
  and died by the cases they name.
- **CI timing for the suite.** Not read.

VERDICT: CONVERGED
