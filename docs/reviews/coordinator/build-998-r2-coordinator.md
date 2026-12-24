# Backlog #998, the owner stop names its ask: round 2 ruling and fold (coordinator)

Round 2 alternates, so only the Claude half ran, on head `046ab14ab`: CONVERGED (1 MINOR, 3 NIT; no BLOCKER or MAJOR).
Three of the four are folded at ae65670bb, so the code changed after that verdict and round 3 reads the fold.

REVIEW GAP: codex — alternation

```yaml
round: 2
fixes_nontrivial: true
subject: build-998
halves:
  codex: gap
  claude: ran
findings:
  - {id: CL2-1, severity: MINOR, aim: deliverable, fix_induced: true, component: check-owner-stop, disposition: fixed, summary: "the time bound covers the stop script's run, not its import, and two sentences deny it"}
  - {id: CL2-2, severity: Low, aim: deliverable, fix_induced: true, component: check-owner-stop, disposition: fixed, summary: "a gate that exited while a child holds its pipe is reported as not finished"}
  - {id: CL2-3, severity: Low, aim: deliverable, fix_induced: true, component: check-owner-stop, disposition: declined, summary: "with ten asks on one day the answered line names -9 as the latest"}
  - {id: CL2-4, severity: Low, aim: deliverable, fix_induced: true, component: check-owner-stop, disposition: fixed, summary: "the quoted gate output is neither escaped nor bounded"}
```

The three NITs read `Low`, the lowest word the round header takes.

Each fixed finding was reproduced on the reviewed head first.

| Finding | What changed | Evidence |
|---|---|---|
| CL2-1 | `read_declaration` parses the script's source and takes the one top-level assignment through `ast.literal_eval`; `_load` is gone. The script is executed once, under `STOP_TIMEOUT_S`. Chosen over a child process because `check-inventory.py` declares a plain literal and `_check` needs nothing else from the module. | A script that sleeps 8 s as it loads, bound 1 s: 9.0 s before, 1.0 s after, rc 2 both times. The `@dataclass` script that was refused with `AttributeError` is now judged (rc 1, no ask). |
| CL2-2 | The line says "it or a process it started was still running", which is all a timeout shows. | A script that exits 7 and leaves a child on its output: rc 2 at the bound, with that text. It is a case. |
| CL2-3 | Declined: it needs ten asks about one stop on one day, and the exit code is right. The bound is now stated beside `max`. | None needed. |
| CL2-4 | `quoted()` keeps the last 40 lines of 2,000 characters, escapes what would not print and says how much it cut; the last line under a rc 2 goes through it too. | The reviewer's three inputs: no raw ESC or NUL; 3.1 MB printed became 835 characters; a 100 KB verdict line became 2.2 KB. |
| The test gap (`sys.exit` dropped from `__main__`) | A case runs the script as a process over a tree whose stop fires with no ask and requires exit 1. `main` exits for `--self-test` itself, or the same edit would also have hidden that case's failure. | The mutation is killed, suite rc 1. |

Bound added by the fold, stated in the docstring: a script that changes its declaration as it runs is judged by what its
source spells. A name bound twice, or bound below the top level, is refused (rc 2).

Cases 22 -> 26, mutations 26 -> 34: all 34 applied by hand on copies, each `expect` naming exactly one failing case,
control rc 0. The full sweep was not run here.

The edge pin in `check-shipping-sets.py` went 465 -> 464: the shipped-registration case no longer loads
`check-inventory.py`, so that edge is gone, and none was gained. The branch's one sweep-growth row is amended, 328 -> 419 s.

Thrashing: not yet, but one round away. Round 1 carried no fold-caused finding; this round carries four, one in part.
