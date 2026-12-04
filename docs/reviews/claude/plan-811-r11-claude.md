Reviewed head: 8949791c917f33dda5c6a2d920dcd30c814d2ad0

# Plan 811 round 11, Claude half (adversarial)

Subject: `docs/superpowers/plans/2026-12-04-concurrency-capacity-gate.md` (commit 786d330a, reviewed at 8949791c).
Focus per the brief: (a) a literal or bash-quoted CI start that `has_trigger` misses, by extending row 44's
generator and running it against the plan's extracted code with real bash and stub `gh`/`git`; (b) whether
P21's "reading B only adds letters" argument is false for some escape; (c) an at-limit `unread` command admitted.

## Findings

### F1. BLOCKER — a line continuation between `$` and its quote hides an ANSI-C spelling from both readings

- fix_induced: yes, round 10 (P21's readings; round 9 was the first to splice `$'…'`, but round 10's
  pairing-free `_A`/`_QUOTES` patterns are the code that drops this form)
- Where: plan *Interfaces*, `_A = re.compile(r"[\\'\"]|\$(?=['\"])")` and
  `_QUOTES = re.compile(r"['\"]|\$(?=['\"])")`; P21's argument ("each letter literal, `\L`, or a decoded
  `$'…'` escape, with only empty quotes and continuations between").
- Constructed input (real bash 3.2.57, stub `gh`/`git` first on PATH, `scratchpad/r11c/minimal.py`):

| command (Python repr) | bash ran | `has_trigger` | reading B |
|---|---|---|---|
| `"g$\\\n'\\x68' pr create --fill"` | `gh pr` | **False** | `'g$h pr create --fill'` |
| `"git pu$\\\n'\\x73'h origin feat"` | `git push` | **False** | `'git pu$sh origin feat'` |

- Why: bash removes a backslash-newline before it tokenises, so `$\⏎'\x68'` is `$'\x68'`, which is `h`.
  Both readings delete a `$` only when a quote follows IMMEDIATELY, so the `$` survives, is not a word
  character, and splits `g` from `h` (and `pu` from `sh`). The join-or-split mark cannot help: the `$`
  sits between the pieces. This refutes P21's "only empty quotes and continuations between": a
  continuation INSIDE the `$'` opener is a separator to the reading and nothing to bash. No expansion,
  glob, alias or wrapper is involved, so it is P20's in-scope LITERAL class, admitted at the limit (P4's
  early return fires, nothing is printed). Same shape as the round 8, 9 and 10 BLOCKERs.
- Row 44's generator cannot produce it: its "followed by a backslash-newline" form only appends `\⏎`
  AFTER a letter's form, never between a `$` and its quote.
- Fix (MEASURED on the extracted code): in BOTH patterns let the `$` lookahead skip continuations:
  `\$(?=(?:\\\n)*['"])`. With that change the two commands above trigger, row 44's own generator at N
  2,000 seed 811 still has 0 misses, and my extended generator (below) drops from 168 non-reverse misses
  to 0 at seed 1111 and 0 at seed 2. Add both commands to row 43 as their own cases, add the form
  `$` + `\⏎` + `'\xHH'` (and a double-quote opener `$\⏎"…"`) to row 44's generator, and a mutation
  "the `$` lookahead does not skip a backslash-newline" naming the new row-43 case.

### F2. High — `push` BEFORE `git` in the text: a literal, expansion-free start the order rule misses

- fix_induced: no (the "git with a LATER word push" rule dates to round 7)
- Where: `_spells` (`found[k + 1:]`), P18/P20's "a word `git` with a later word `push`"; Task 3 step 6
  lists `xargs git push` as a counted `unread` form.
- Constructed input, observed: `echo push origin feat | xargs git` — bash ran `git push`, `has_trigger`
  False. Also `printf '%s\n' push origin feat | xargs git` and `echo push | xargs -I{} git {} origin feat`
  (same result). Every word is literally typed; nothing is expanded. (`a=push; git $a origin feat`,
  `for s in push; do git $s …`, `set -- push …; git "$@"` also miss, but those use an expansion, P20's
  stated bound.)
- Not marked BLOCKER because one can read xargs's argv as "built at run time" (P20); but the plan's own
  step 6 treats `xargs git push` as a start that must count, and the reversed spelling of the same
  command escapes even the trigger, so at the limit it is admitted with nothing printed.
- Fix: drop the order clause: `git` and `push` both present as words in the same reading. Its price on
  the corpus is NOT MEASURED here (I did not rerun the P18 prototype); re-measure `unread` before adopting,
  and if it moves materially, state the xargs-reversed form as a bound in *Bounds* instead.

### F3. Low — P21's argument names B's `$` deletion as "that `$`" but the deletion is only for an ADJACENT quote

- fix_induced: yes, round 10
- The argument in P21's last cell should state the precondition F1 broke (a `$` deletes when the next
  non-continuation character is a quote), so the next reviewer can test it. Folds with F1.

## (b) Is "reading B only adds letters" false for some escape?

Beyond F1 (which is a `$` handling defect, not an escape), I found no escape where B removes a start
letter. Checked by construction and by the extended fuzz: 9-bit octal (`$'\551'` is `i` in bash 3.2 and
in B), upper-case hex digits, `\U00000067`, a continuation inside double quotes (`"g\⏎"`), `\c` followed
by a backslash or a separator (B yields a control character, still a boundary), a literal `\` in `'…'`
before a separator, `\x` with no digit. All triggered wherever bash ran a start.

## (c) An at-limit `unread` admitted

Not found. `unread` has `counts=True`, and Task 5's mapping sends `some`/`REFUSE`/no-override to the
deny; P19 changes only what is WRITTEN. The only at-limit admissions I found are F1 and F2, both before
`unread` exists (P4's early return).

## The extended generator

`scratchpad/r11c/fuzz.py` (scratchpad = `/Users/kujinlee/.claude-tmp/claude-501/-Users-kujinlee-code-agentic-ai-docs-youtube-playlist-summaries-cloud/ca92d502-e60f-45ae-8940-518395e3c285/scratchpad`).
`base` mode is row 44 as written. `ext` adds per-letter forms (upper-case hex digits, 9-bit octal,
`\U` eight digits, a continuation inside `"…"`, a continuation between `$` and `'`), ten more noise lines
(`: '\c'`, `# \c`, `: '\x6'`, `echo '\'`, `: $'\c\\'`, `# \u`, a backtick holding `'\'`, a `case` arm, a
`$(echo ')')`, `{ :; }`), ten prefixes (`command`, `env`, `/usr/bin/env`, `{ … }`, `if … fi`, `( … )`,
`&&`, `||`, `nice`) and six fixed reverse-order commands.

## What I ran

| command | rc | result |
|---|---|---|
| extract the fenced `import re` … `run_all` block to `trig.py`; `ast.parse` | 0 | parses (67 lines) |
| `python3 fuzz.py 2000 811 base` (plan's code) | 0 | started 1,003, misses 0 (plan states 1,077 started: a different hand-built generator, same description) |
| `python3 fuzz.py 3000 1111 ext` (plan's code) | 0 | started 1,438, misses 174: 6 reverse-order (F2), 168 the `$\⏎'` form (F1) |
| `python3 minimal.py` (plan's code) | 0 | F1 and F2 rows above |
| same three with F1's fix applied (`fixed/trig.py`) | 0 | base 811: 0 misses; ext 1111: 6 misses (all F2); ext seed 2: started 1,458, 6 misses (all F2) |
| `python3 scripts/record-review-verdict.py --help` | 0 | read |

All runs: macOS `/bin/bash` 3.2.57, stdin closed, 10 s timeout, no timeouts.

## NOT RUN

- Linux bash 5 (CI's shell): not available here.
- The P18 corpus prototype: F2's fix's price on `unread` is not measured.
- Fidelity (brief item 1), the lock/reservation race (4), the hook channel (5), S1b (6) and Task-level
  test-first (7) were NOT re-audited this round; folded rounds 1–10 and the two Phase 6 reviews cover
  them, and the round-11 focus was the trigger.
- No `gh` or network call; no commit.

VERDICT: NOT CONVERGED
