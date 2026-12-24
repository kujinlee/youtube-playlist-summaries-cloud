Reviewed head: a281863b7c5d290683ee2c0c9d9918bcfb29a054

# Backlog #1028 "open body" redesign: review round 3, Claude half

Diff read: `git diff 37c0172b5 HEAD -- scripts/`, weighing `git diff 2478cf8d7 HEAD -- scripts/` most.

The whole suite ran at this head with a temporary HOME: `1116/1116 self-test cases passed`.

In every shape below, bash ran a harmless marker-writing stand-in where the reader was given the trigger spelling. "Ran" means the marker file was written. "All seven" means bash 3.2.57 (`/bin/bash`), 4.2, 4.4, 5.0, 5.1, 5.2 and 5.3.

There is no BLOCKER. Two shapes run a command the reader calls data. Both are contrived, and both give the same verdict at `d45095a5d`, so neither is a regression. CL-1 is inside the rule this branch adds, and it runs on bash 3.2, the shell the harness uses.

## Findings

### CL-1 MAJOR: a `:` after the `^` or `,` operator is a substring offset on bash 3.2, and `_PARAM` reads it

- **Where:** `scripts/ci-capacity.py`, `_PARAM`, the operator class `[-=?+#%/^,]` with the tail `[^\\`'"({\[]*`.
- **Input:** `for x in 'a[$(gh pr create)]'; do echo ${BASH_VERSINFO[0]^:x}; done`
- **What happens:** bash 3.2 runs the command. The reader returns `[]` (data), here and at `d45095a5d`. The likely cause (inferred, not read in the source) is that 3.2 has no `^` or `,` operator, so it takes the text after the `:` as an offset and evaluates `x` as arithmetic, which expands the subscript held in its value.
- **What should happen:** it counts, as `${PIPESTATUS[0]:x}` does.
- **Evidence:** 1,980 commands: 11 parameters, 18 operators, 10 tails, on bash 3.2, 4.2 and 5.3. `_PARAM` reads all of them. 120 ran, all on 3.2 only, and the reader called all 120 data.
  - Operators that ran: `^`, `,`, `^^` and `,,`. The other 14 ran nothing.
  - Tails that ran: `:x`, `:$x`, `y:x`, `:0:x`, ` :x` and `y :x`.
  - Parameters that ran: `BASH_VERSINFO[0]`, `BASH_VERSINFO[@]`, `BASH_VERSINFO[*]`, `GROUPS[0]` and `DIRSTACK[0]`. Plain names, positionals and the `#` forms ran nothing. No array has to be assigned first, because these are set by bash.
  - No loop is needed: `echo 'a[$(gh pr create)]'; echo ${BASH_VERSINFO[0]^:$_}` is a shape of the same kind. I ran it with `PIPESTATUS[0]`, and it ran on 3.2 and was called data.
- **The comment is therefore false:** "the text after an operator holds nothing that can open a command or hide the closing `}`".
- **Possible fix (not tested):** refuse a `:` in the tail of `^` and `,`.

### CL-2 MAJOR: `test` and `[` accept a `-v` the reader cannot see

- **Where:** `scripts/ci-capacity.py`, `_inert`, `if w in ("[", "test"): return all(f in _TEST_FLAGS for f in flags)`. `flags` holds only the words with a known literal that starts with `-`, so an expansion, a decoded escape or a brace list is not checked. The `printf` clause just above does check `x.safe`.
- **Inputs, each called data:**
  - `for f in -v; do test $f 'a[$(gh pr create)]'; done` (also with `"$f"`, and inside `$( )`)
  - `test {-v,'a[$(gh pr create)]'}` and `[ {-v,'a[$(gh pr create)]'} ]`
  - `test $'\x2dv' 'a[$(gh pr create)]'`
- **What happens:** `test -v NAME[sub]` evaluates the subscript, so bash 4.4, 5.0, 5.1, 5.2 and 5.3 run the command. Bash 3.2 and 4.2 do not.
- **What should happen:** each counts, as `test -v 'a[...]'` and `F=-v; test $F 'a[...]'` do now.
- **Evidence:** 332 second-evaluation commands on all seven. 198 were called data, and 20 of those ran, all of this one kind. The clause is the same at `d45095a5d`; this diff does not touch it.
- **Why it is not a BLOCKER:** nobody types this by accident, and `/bin/bash` on this machine is not affected. A newer bash on PATH is.
- **Possible fix (not tested):** in a triggered segment, accept `test` or `[` only when every word is `safe`, and any word that is not a literal cannot be a flag. `x.safe` alone does not cover `$f`. Measure the cost first: `[ "$x" = y ]` is common.

### CL-3 MINOR: the tables do not hold every text `_PARAM` reads, and unsafe one-step changes stay green

- **Where:** `scripts/ci-capacity.py`, the self-test comment at line 5738: "The first table is every text `_PARAM` reads", and "a reader wrong about ONE cell turns a table red".
- **What is false:** the first table has no row for `#NAME` with an operator (`${#X:-w}`), no subscript of two digits (`${a[10]}`) and no positional over two digits. Narrowing or widening the reader at such a cell turns nothing red.
- **Survivors that are unsafe.** For the first four, I ran an input that all seven bashes execute, that HEAD counts and that the mutant calls data. For the last two, HEAD reports an override of False on the held-body start and the mutant reports True, so every start then carries the override:

| Mutant | Input that separates it from HEAD |
|---|---|
| a subscript may be an upper-case name | `for x in 'a[$(gh pr create)]'; do echo ${X:=$x} ${a[X]}; done` |
| `_open_body` looks at depth 0 and 1 only | `echo 'gh pr create' "$(echo "$(cat <<EOF ...)")"`, body `$(gh pr create)` |
| `_open_body` looks at a segment's first two bodies only | `cat <<A <<B <<C`, third body `$(gh pr create)` |
| a `$` after five or more backslashes is text | an unquoted body of six backslashes, then `$(gh pr create)` |
| the override is honoured when ANY held body carries it | `cat <<A; ALLOW_CI_OVER_CAPACITY=1 cat <<B`, bodies `$(sh)` and `$y gh pr create` |
| the override is read from the FIRST held body only | the same two bodies in the other order, override on the first `cat` |

- **What should happen:** a case for each row, or a comment that says which texts the tables sample. The two override rows matter most: `_open_body`'s docstring promises "when every top-level segment that holds such a body does", and no case asks it.

## Held

- **Item 1, bodies.** 2,079 commands (33 frames, 15 delimiter spellings, several bodies) on bash 3.2 and 5.3. 490 were called data, 1,280 ran, and none was both.
- **Item 2, names.** OPTIND and HISTCMD ran on all seven, by `for` and by assignment. RANDOM and SRANDOM ran from 5.1. SECONDS ran from 5.1 in a `for`, and by assignment only once it had been read. MAILCHECK ran on all seven in an interactive shell only. LINENO, BASHPID, OPTINDS and PATH ran nothing. This matches the `_EVALUATED` comment, and HEAD counts every shape that ran. `${NAME:=$x}` ran nothing for all ten names, as the BOUND says.
- **Item 3, `_PARAM`.** 3,543 accepted forms on all seven. The only forms that ran are those of CL-1.
- **Item 4, loosening.** In 41 ordinary commands compared with `d45095a5d`, none went from counted to data.
- **Item 5, new refusals.** In the same 41, the newly counted ones are all inside a stated BOUND or already declined: `${SHA:0:7}`, an unquoted body holding `$`, `for PR in`, and `"${X:-'a'}"`.
- **Item 6, override.** `_override` gives the same answer at both versions for every shape tried. The override spelled in a body's text is never honoured. With two held bodies and one override, the `unread` start does not carry it.
- **Item 7, mutants.** 71 of my own, one change each, in a scratch copy. 40 turn a case red and 31 survive. None of the 31 is one of the six known `_EVALUATED` survivors.
  - `_PARAM` (24): `#` with an operator refused; name without `Z`, with a dash, or at most 8 long; subscript of one digit, of `1` only, empty, with a minus, `1+1`, upper-case name, or a space; positional with a subscript, or at most two digits; operators `:#`, `~`, `.` and `&` read; tail at most 6 long; tail refusing a newline, `~`, `:`, `<`, `,` or a second `$`.
  - `_open_body` (4): depth 0 and 1 only; first two bodies only; override on any; override of the first.
  - `_EXPANDS` (1): a `$` after five backslashes is text.
  - `_name_safe` (2): the upper-case test covers only part of the alphabet; a name holding a digit refused.
  - Many of these only make the reader stricter. The unsafe ones I could show are in CL-3.
- **The two retargeted mutations.** Manifest entries 453 and 463 each turn red the one case they name.

## Not checked

- The sweep of about 1,500 variable names was not repeated; I ran ten names.
- Bash 4.0, 4.1 and 4.3 were not run.
- The heredoc shapes ran on 3.2 and 5.3 only.
- The mutation manifests were not swept; I applied two entries.
- Ten survivors were first judged on a copy that ended the suite early (1013/1014). I re-ran parts t5a, t5b, t6 and t11 for those ten, and all stayed green. They were not judged in one single whole run.
- The proposed fixes were not tried.

VERDICT: NOT CONVERGED
