# Round 1 — `fix-869-selftest-counts` — coordinator — both halves; NOT CONVERGED (an empty `node_modules` brings the false red back)

```yaml
round: 1
fixes_nontrivial: true
subject: fix-869-selftest-counts
halves:
  claude: ran
  codex: ran
findings:
  - id: R1-CX-H1
    severity: HIGH
    disposition: fix
  - id: R1-CL-M1
    severity: MEDIUM
    disposition: fix
  - id: R1-CX-M1
    severity: MEDIUM
    disposition: fix
  - id: R1-CL-L1
    severity: LOW
    disposition: fix
  - id: R1-CL-L2
    severity: LOW
    disposition: fix
```

The subject is `a77d33e5`. The halves are `docs/reviews/claude/fix-869-selftest-counts-r1-claude.md` and
`docs/reviews/codex/fix-869-selftest-counts-r1-codex.md`. Both ran the self-test (68/68) and `--only` on the script itself
(1 of 102 suites, exit 0). Between them they hand-applied every new mutation, and each went red on the case it names.
Codex answered both flagged lines `not a loosening`.

There are two findings, each reported by both halves; the decisions below bind the fold.

- **CX-H1 / CL-M1 (the same finding).** `node_half` asks only whether the `node_modules` DIRECTORY exists. An empty
  directory (both halves measured it), or one holding only `typescript/` (Claude measured it), lets the node suites run
  and reads them RED: exit 1, the exact false accusation backlog #869 removed.
  - **Decision:** the precondition is that each package the node suites import is present. Check
    `node_modules/<pkg>/package.json` for `typescript`, `markdown-it` and `jsdom`, the three named in the
    `NODE_SUITES` comment and in `check-plan-code.py`'s staged list.
  - If any is missing, the node suites are NOT RUN, and the reason names the missing package(s) and the path.
  - Cases: an empty `node_modules`, and one holding only `typescript`. Each must be NOT RUN by name, never in the run
    list. Each case must be red on `a77d33e5` and green after.
- **CX-M1 / CL-L2 (the same finding).** `NODE_SUITES` is hand-kept, and nothing checks it against the suites.
  - **Decision:** add a drift case that reads every pinned suite's source and finds the ones that reach node, by one
    stated marker test: a `"node"` argv element, or a `node_modules` path, in the source text. It asserts that the
    result EQUALS `NODE_SUITES`.
  - If the marker test cannot express a real member, say why in the case and pin that exception by name. Do not widen
    the marker until it matches.
  - Correct the STATED BOUND comment to say what the drift case now catches and what it still cannot catch: node
    reached only through another module.
  - Add a mutation that drops one name from `NODE_SUITES`; the drift case must kill it.
- **CL-L1.** The new `report()` line is untested and can say something false.
  - It must not claim agreement when nothing ran (for example, `--only` on node suites only).
  - It must count the suites that actually produced a verdict, and leave out any that timed out or printed no
    readable count.
  - It goes to the SAME stream as the NOT RUN list, so a reader who captures one stream sees both.
  - A case reads the line: zero suites ran, some ran, and a timed-out one. A mutation (`if not problems:` → `if True:`)
    must die.

Every fixed finding gets a case that is red on `a77d33e5` and green after. Update the declared count, and pin every new
mutation in `scripts/mutations/expected_mutations.py` with the reason in the commit message.
