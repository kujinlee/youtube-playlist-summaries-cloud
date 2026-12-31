<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX1-1 — MAJOR — `scripts/ci-capacity.py:7889`, after-read timeout case — claim E**

The case can fail before it reaches the step it is supposed to slow. Its two-second alarm starts before input reading, home discovery and parsing. If those steps take two seconds, `own` is still false and the expected admit becomes a deny.

I fed the same command text to both versions in a scratch project, delaying `_parsed_starts` for 2.2 seconds and instrumenting the case’s delayed `reserve_command`:

```text
$ HOME="$scratch/home" PATH="$scratch/bin:$PATH" python3 "$scratch/check.py" "$scratch/old.py"
2s case with slow parse: admit reserve reached: False

$ HOME="$scratch/home" PATH="$scratch/bin:$PATH" python3 "$scratch/check.py" "$scratch/new.py"
2s case with slow parse: deny reserve reached: False
```

The new case would report a failure even though its intended reservation delay never ran. The shorter cases likewise depend on reaching their injected delay before their alarms expire; an early alarm can also make the mutation case pass for the wrong reason.

**Smallest fix:** make the test synchronize the alarm with entry to the injected step, or otherwise explicitly verify that the intended step was reached before asserting its result. Use an after-parse delay to exercise the architecture review’s requested boundary.

**CX1-2 — MINOR — `scripts/ci-capacity.py:3728` and `:3797`, timeout contract and refusal — claim D**

The docstring says the override is read first so “no failure after it can lose it.” A timeout during parsing does lose an already-read loose override. The refusal then advises the user to prefix the command with the override even when the command already has that prefix.

I delayed `_parsed_starts` after the loose scan and fed `ALLOW_CI_OVER_CAPACITY=1 gh pr create` to both versions:

```text
$ HOME="$scratch/home" PATH="$scratch/bin:$PATH" python3 "$scratch/trial.py" "$scratch/old.py"
_parsed_starts False admit

$ HOME="$scratch/home" PATH="$scratch/bin:$PATH" python3 "$scratch/trial.py" "$scratch/new.py"
_parsed_starts False deny
reason: CI capacity: NOT RUN — the command could not be read (no answer within the hook's time limit of 0.15 seconds; an override counts then only if every start was read with its own before the limit: run the command again, split it, or run it from a script file). Treat the count as unknown. Refused; prefix ALLOW_CI_OVER_CAPACITY=1 to proceed.
```

**Smallest fix:** qualify the docstring’s guarantee for timeouts and give timeout refusals recovery text that does not prescribe an override already present.

## Held

- **A:** In the trials, the new version denied the mixed-override commands when the alarm interrupted parsing; the preceding version admitted them. The new version also denied the tested commands when the alarm interrupted input reading or the loose override scan.
- **B:** In the tested reservation and answer-building interruptions, a single start with its own override was admitted.
- **C:** The four tested command texts had the same answers at `8348e3001` and HEAD without an alarm.
- **D:** A scratch script-file invocation was admitted in the full-reading trial. The recovery message also recommends retrying and splitting.
- **E:** The injected reservation delay does exercise a point after `own` is set when execution reaches it. CX1-1 limits what the case establishes.
- **F:** The swapped mutation’s anchor occurred once. In a scratch mutant, the two command texts named by the turned case were admitted when parsing was delayed, whereas HEAD denied them.

## Not checked

- **A:** I did not inject a ring between the two assignments or after an actual reservation save, nor exhaust all command shapes.
- **B:** I did not exercise every `answered` path, exceptions, loops, or nested commands after `own` becomes true.
- **C:** The comparison covered four command texts, not all no-ring inputs.
- **D:** I did not verify every sentence of the bound, including actual post-save state and expiry.
- **E:** I did not measure the cases under real runner load.
- **F:** I did not run the mutation sweep or establish whether any removed mutation was the sole protection for another behavior.
- **G:** I did not establish the master-versus-branch behavior for every flagged execution path. Unanswered IDs remain on hold; the answers below cover documentation or self-test-only changes.

The scratch project, scratch HOME, stub and copied scripts were removed. No repository file was changed.

## Loosening answers
LOOSENING-CHECK 535887668e55: not a loosening
LOOSENING-CHECK 857a81ca3c3c: not a loosening
LOOSENING-CHECK e0549f985c41: not a loosening
LOOSENING-CHECK 83725e2081e9: not a loosening
LOOSENING-CHECK a62bbd84ed3e: not a loosening

VERDICT: NOT CONVERGED
