Reviewed head: acc97a85e83043b6b61efd91a3705465064a4fe1

# build-481 r3 — Claude adversarial code review (delta round; subject: the r1 fold `69bb545f..8e35d0bc`)

Round 3 is the Claude half under alternation. I read the r1/r2 coordinator docs and the r2 Codex half first. Codex
left two items NOT RUN, and this round closes both:

- (a) a stopped-versus-full rerun of the M2 argv attack, plus the stated limit;
- (b) an audit of the manifest against D7's limits.

Method. I drove the real `run_mutations` on the same toy guard as r1. The toy opts in and goes through the real
`suite_stop.py` and `fixture_git.py`. Each mutant ran twice:

- once with the stop: the toy opts in;
- once FULL: the constant is renamed, so the harness gives no stop.

The attack driver is
`/Users/kujinlee/.claude-tmp/claude-501/-Users-kujinlee-code-agentic-ai-docs-youtube-playlist-summaries-cloud/ca92d502-e60f-45ae-8940-518395e3c285/scratchpad/r3attack481.py`
(cases D, E1–E5). The audit script is `r3audit481.py`, and the adopter probe is `r3alias481.py`, both in the same
directory.

## (a) M2: stopped vs full, rebuilt against the fold

| Attack | edit | `stop_routing` | opted-in harness | full harness | agree |
|---|---|---|---|---|---|
| D (r1 M2) | `return 2 if len(sys.argv) > 2 else 1` | routed, by name `'argv'` | SURVIVED (`early_stop=False`) | SURVIVED | **yes** |
| E1 | the same read through `getattr(sys, 'ar' + 'gv')` | `None` | **KILLED** (`early_stop=True`) | SURVIVED | no |
| E2 | the same read through a module alias the CLEAN source holds (`ARGS = sys.argv`) | `None` | **KILLED** | SURVIVED | no |
| E3 | the body reads the stop's state: `f() == 1 and not st.wants` | `None` | **KILLED** | SURVIVED | no |
| E4 | a later case calls `getattr(os, '_ex' + 'it')(0)` | `None` | **KILLED** | SURVIVED | no |
| E5 | a later case calls the builtin `quit(0)` | `None` | KILLED | KILLED | yes |

- **D: M2 is closed for its demonstration.** The fold routes the entry FULL, and the opted-in harness now gives
  the full run's verdict.
- **E5 is safe.** `_collect` catches `SystemExit` from the body and counts it as a failed case, so a full run is
  rc 1 too.
- **E1 and E4 are inside the stated limits.** The docstring at `scripts/check-plan-code.py:2921-2927` names both:
  a stop read through a name built at runtime, and `getattr(os, "_ex" + "it")`.
- **E2 is covered only by the general clause.** That clause reads "a read that spells no member". The docstring's
  examples do not include an alias the clean source already binds (see L1).
- **E3 is NOT stated** (see M2 below).

## (b) Limit audit

- **Population.** `scripts/mutations/*.json` holds 111 files and 7,227 entries, over 111 distinct `file` targets.
- **Who opts in.** I ran `opts_in` on every target, and on every `.py` in the checkout outside `node_modules` and
  the worktrees. **No file opts in, and no target has a load problem.** `MUTATION_EARLY_STOP` appears only in
  `check-plan-code.py` (its constant and the toy fixtures in its self-test) and in `suite_stop.py` (prose).
  So no REVIEWED manifest mutation is judged stopped today.
- **Dry audit, in case one did opt in.**
  - 125 of the 7,227 entries spell a `STOP_NAMES` member, so they would be routed by name.
  - For the other 7,102, I scanned the text each edit INTRODUCES for these patterns: `getattr(`, `__import__`,
    `importlib`, `eval(`, `exec(`, `globals()`, `vars(`, `sys.modules`, `_getframe`, `inspect.`, `/proc`,
    `cmdline`, `f_locals`, `f_back`, any `os.<name>(` and any `sys.<name>`.
  - It found 22 hits. I read each one:
    - `os.open`, `fdopen`, `close`, `stat`, `lstat`, `walk`, `remove` and `unlink` are file operations;
    - `sys.stdin` is an input deadline;
    - `__import__("types")` uses a constant name (`batch-ci.json`);
    - `getattr(v, 'value', '')` reads an AST node (`check-shipping-sets.json`).
  - **None of them builds a process-ending name or reads the stop.**
  - Bound: this is a pattern scan plus reading, not a semantic proof. E2 and E3 show two read shapes that the
    scan cannot see. Neither applies today, because nothing opts in.
- **What Tasks 3–8 adopters will need.**
  1. They must pass `opts_in`. Four of the six do not today (M1).
  2. They must list any module-level alias of `sys.argv` (L1).
  3. They must not hand the suite `State` to code a mutation edits (M2).
  4. Each must re-run this scan on its own manifest once it opts in.

## Findings

### M1 (Medium). `_alias_problem` refuses `args.self_test`, the argparse flag read. Four of the six planned adopters cannot opt in

- **fix_induced:** yes (c1a75765, the L2 fix). **component:** routing.
- **Where:** `scripts/check-plan-code.py:2802-2803`:
  `elif isinstance(node, ast.Attribute) and node.attr in EXIT_ENTRIES: return f"it reaches the entry ..."`.
- **Evidence.** I ran `_alias_problem(ast.parse(<file>))` on each guard Tasks 3–8 plan to adopt:
  - `explainer-serve.py` → "it reaches the entry `self_test` as an attribute" (`a.self_test`, :7498);
  - `check-usage-pace.py` → the same (`args.self_test`, :1121);
  - `check-main-drivable.py` → the same (`a.self_test`, :2431);
  - `check-plan-code.py` → "it imports suite_stop as '_ss_mod'" (:4114, the constants-comparison case);
  - `check-merge-ready.py` → `None`;
  - `check-shipping-sets.py` → `None`.

  For a direct check, I put `MUTATION_EARLY_STOP = True` in front of `explainer-serve.py` and called `opts_in`. It
  returned `(False, 'opted in, but it reaches the entry `self_test` as an attribute; …')`. `load_problems` (:2426)
  turns that into CANNOT RUN. The failure is loud, so no verdict is wrong. But `args.self_test` is the argparse
  destination of `--self-test`, a boolean read and not a reach to the entry. The rule therefore blocks the plan's
  own adopters, starting with Task 3.
- **Why not Blocking.** No guard opts in on this branch, so no required gate is unpassable today.
- **Fix:**
  1. Refuse an attribute named in `EXIT_ENTRIES` only when it is called (`up.func is node`), or when its `.value`
     is a `Name` bound by an `import` in the source (a module).
  2. Add an `opts_in` case with `if a.self_test: return _self_test()` that expects `(True, None)`.
  3. For `check-plan-code.py`'s `_ss_mod`, Task 5 renames it to a plain function-local `import suite_stop`. Allowing
     a function-local `import suite_stop as X` whose `X` is only read for constants would be a second rule; the
     rename is simpler.

### M2 (Medium). The body can read the stop through `State` (`st.wants`, `st.left`, `st.probe`), and the bounds do not state it (demonstrated, E3)

- **fix_induced:** no. **component:** routing.
- **Where:** `scripts/suite_stop.py:57-61` exposes `wants`, `left` and `probe` on the object `run` hands the body.
  The bounds in the `stop_routing` docstring (`scripts/check-plan-code.py:2921-2925`) list three stop reads that
  spell no member: `/proc/self/cmdline`, a frame walk, and a name built at runtime. They do not list this one. By
  design, D7 keeps the body function eligible for the stop.
- **Evidence (E3).** The edit is `f() == 1, "got` → `f() == 1 and not st.wants, "got`. `stop_routing` returns
  `None`, and the two harnesses disagree: the opted-in one gives **KILLED** (`caught=True, early_stop=True`) and
  the full one gives **SURVIVED**. This is the false-KILLED shape. The edit is in a case body, which a mutation
  edits rarely. It is contrived, as r1's attack D was. `check-plan-code.py:4050` shows that the self-test's own
  fixtures already read `st.probe` from the body.
- **Fix:** pick one.
  1. Rename `State.wants`, `left` and `probe` to one distinctive prefix (`_stop_wants`, `_stop_left`,
     `_stop_probe`) and add `"_stop_"` to `STOP_NAMES`.
  2. Or, at the least, add this read to the docstring bounds and to the D7 list in the plan. Tasks 3–8 then list
     any helper that receives `st`.

### L1 (Low). A module-level argv alias in the CLEAN source defeats the `argv` member (E2). Only the general clause covers it

- **fix_induced:** no (the `argv` member is new in the fold, but the hole is that member's bound). **component:**
  routing.
- **Where:** `STOP_NAMES` at `scripts/check-plan-code.py:2735`, and its bound at :2924.
- **Evidence (E2).** The clean toy holds `ARGS = sys.argv`, and the edit reads `len(ARGS)`. `stop_routing`
  returns `None`; the opted-in harness gives KILLED and the full one gives SURVIVED. The red probe does not catch
  it, because the clean code never reads `ARGS` in a way that depends on the stop. None of the six adopters
  binds such an alias at module level. The three `= sys.argv` hits at column 0 in `check-explain-wave1.py` and
  `sweep-red-alert.py` are inside generated-code strings, and neither guard opts in.
- **Fix:** in `stop_routing`, add to the name set every module-level name the clean source binds to an expression
  that spells `argv`. These names come from `ast`, are cheap, and fail closed. Add a case with the E2 shape.
  Failing that, name the alias in the docstring bound.

### Nothing else the fold made worse

- `suite_stop --self-test` passes 31/31, and `check-plan-code --self-test` passes 577/577 at head.
- Widening `STOP_NAMES` (`exec`, `kill`, `argv`, …) routes 125 of the 7,227 entries by name. It would cost a full
  run for a guard that opts in, and it does not change a verdict.
- `edit_places` (M1 from r1): I found no new defect by reading it.

## rc table

| Command | rc | Note |
|---|---|---|
| `python3 scripts/suite_stop.py --self-test` | 0 | 31/31 |
| `python3 scripts/check-plan-code.py --self-test` | 0 | 577/577 |
| attack D, opted-in vs full | — | SURVIVED / SURVIVED, routed (M2 from r1 closed) |
| attacks E1, E4 (runtime-built names) | — | KILLED / SURVIVED, inside the stated limits |
| attack E2 (clean alias) | — | KILLED / SURVIVED (L1) |
| attack E3 (`st.wants`) | — | KILLED / SURVIVED (M2) |
| attack E5 (`quit(0)`) | — | KILLED / KILLED |
| `opts_in` over 111 manifest targets and every repo `.py` | — | 0 opt in, 0 load problems |
| `_alias_problem` over the six adopters | — | 4 refused (M1) |

## NOT RUN

- `--mutate . --only scripts/check-plan-code.py`, which the brief forbids. No new manifest rows were added in this
  round's subject beyond the five that Codex r2 applied individually, so I did not re-apply them.
- Any real guard opting in (Tasks 3–8). Every attack ran on a toy guard.
- A semantic proof that no manifest edit reads the stop. The audit is a pattern scan plus reading (above).
- CI, the PR-only gates, `test:unit` and `tsc`.

VERDICT: NOT CONVERGED
