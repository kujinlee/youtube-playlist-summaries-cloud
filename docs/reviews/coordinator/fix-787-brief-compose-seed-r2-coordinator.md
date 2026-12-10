# Round 2 — `fix-787-brief-compose-seed` — coordinator — Codex half: the fold holds; a FIFO as a seed file hangs the suite (declined)

```yaml
round: 2
fixes_nontrivial: false
subject: fix-787-brief-compose-seed
halves:
  claude: gap
  codex: ran
findings:
  - {id: X2-M1, severity: Medium, aim: deliverable, fix_induced: false, component: seed-report, disposition: declined}
```

REVIEW GAP: claude — alternation

**Subject:** `0c374fc6`, the round-1 fold. Review: `docs/reviews/codex/fix-787-brief-compose-seed-r2-codex.md`, verdict NOT
CONVERGED on the one finding below.

**What held, as the reviewer ran it.** The self-test is 313/313 on this machine's `python3` and on 3.12. Nine kinds of broken
seed input, for each of the two files, went red and completed. All ten new mutations failed the case they name. The
link wording matches what the composer does from the top directory, from a subdirectory and with another root.

**X2-M1 (Medium, not a BLOCKER, declined).** A seed file replaced by a FIFO blocks the read, on `f80fc68e` too. Both files are
tracked, and git stores regular files, links and submodules, never a FIFO, so no commit or checkout can produce this
input. Someone has to run `mkfifo` over a tracked file by hand. A hang is also not a false green: the CI step that runs the
suites has its own time limit.

**Next:** round 3, the Claude half. Round 1's fixes were non-trivial, so this round alone is not convergence (§0 Q4a).
