# Architecture review — backlog #1028, component `heredoc-body` of `scripts/ci-capacity.py` (2026-12-24)

Phase 6, armed by thrashing (rounds 2 and 3 carry fix-induced findings on unquoted heredoc bodies). Reviewed at `98af283ef`. No code changed.

## Verdict

**Redesign, by removal. One rule: a command with an unquoted heredoc body that holds `$` or a backtick is
not proven data.** It replaces `_RUNS` and both `_EXPANDS` clauses with one line in `_rule_holds`. It is
option (b) below. It is about 3 non-test lines shorter than today, it cannot be too narrow, and its width is
one stated bound that needs no knowledge of bash's grammar.

Option (a), reading the body with the lexer's own expansion reader, is more exact and works, but adds about
23 lines and a new reading context, and changes no verdict on 1,540 real commands. It is the next step only if
the bound ever costs a real command.

CL3-2 is **fixed** with a closed allow-list for `${…}`. CL3-3 is **declined**, as a case of a stated bound.

## Q1 — one structural cause, or independent slips?

One structural cause for the heredoc-body findings; the other findings of rounds 1–3 are independent.

| Finding | Component | Cause |
|---|---|---|
| r1 CL-1..CL-5 (Claude) | write target, lexer | independent slips, each fixed once, none came back |
| r1 security pass: body `$(sh)` runs another segment's data | heredoc-body | the body was read by `_EXPANDS` only where a segment itself needed the data proof; fix added a second regex, `_RUNS` |
| r2 CX-1: a write-target mutation survived | write target | independent (fix-induced, but in another component) |
| r2 CX-2: `$[1]`, `"${X:-'hello'}"` refused | lexer `_dollar` | independent; declined as a bound, did not come back |
| r2 CX-3: body `\$(sh)` refused, bash prints it | heredoc-body | `_RUNS` did not know backslash parity; fix taught the regex parity |
| r3 CL3-1: mutation on `_git_data`'s body clause survives | heredoc-body | `_RUNS` in `_rule_holds` answers first, so the older `_EXPANDS` clause is dead for that input |
| r3 CL3-4: body `${HOME}` refused, body `$HOME` and argument `"${HOME}"` data | heredoc-body | `_RUNS` treats every `${` as running; `_dollar` knows better |
| r3 CL3-2, CL3-3 | lexer, `_assigns_ahead` | pre-existing, see Q3 |

The suspicion is confirmed and is stronger than stated: the grammar (what bash expands in double-quote-like
text) has **four** readers, each knowing a different part: `_Lexer._dollar` (arguments), the `_EXPANDS`
clause in `_data`, the same clause in `_git_data`, and `_RUNS` in `_rule_holds`. Each heredoc-body finding is
one reader disagreeing with another or with bash, and each regex fix adds grammar knowledge to a regex
(parity in round 2; `${` shapes would be round 4). That is a mechanism defect: a redesign can remove it.

## Q2 — the three options, measured

Each option was built as a scratch copy of the script and run. Verdicts come from `classify`; what bash
does comes from `/bin/bash` 3.2.57 with a harmless stand-in that writes a marker file.

| | (a) lex the body with `_dollar` | (b) refuse any `$` or backtick | (c) keep and repair |
|---|---|---|---|
| Non-test lines | +29 / −6 (with the CL3-2 rule) | +3 / −3, then −3 more for `_RUNS` and its comment | + per round |
| Readers of the grammar after | 1 (`_dollar`) | 1 exact (`_dollar`) + 1 that knows no grammar | 4 |
| Mutations removed | 5 | 4, and 1 retargeted | 0, CL3-1 needs one more |
| Existing cases that go red | 2 (see below) | 2 (see below) | 0 |
| Fixes CL3-1 / CL3-4 | yes / yes | yes / yes, by refusing both spellings | needs two more repairs |
| Real commands whose verdict changes (of 1,540) | 0 | 0 | 0 |

**Harmful inputs.** Every probe in which a body runs a program counts under all options: `$(sh)`, a
backtick, `\\$(sh)`, `${X:-$(sh)}`, `$[a['$(sh)']]`, `<<-`, inside `$( )`, a wordless redirection. A
generated test (450 commands, bodies built from expansion tokens, four body frames and two argument frames)
found: HEAD 4 commands called data that ran the marker (all CL3-2, in arguments); (a) without the CL3-2 rule
3 (CL3-2 in a body, which `_RUNS` blocks today by accident); (a) with it 0; (b) with it 0. A control with the
body rule removed found 17, so the test can see a hole.

**Ordinary commands newly refused.** (a): none; it newly admits a body with `$X`, `${HOME}`, `\$5`, or
`$(date)` beside start text, for example a `git commit -F - <<EOF` message that names a start and a
variable. (b): three shapes that are data today become "counts": a body with only `$NAME`
(`echo '<start>' | cat <<EOF` + `$X`), an escaped `\$(sh)` or `` \` ``, and both when another segment holds
the start text. This takes back round 2's CX-3 fix on purpose.

**Real shapes.** 1,518 session transcripts: 139,921 Bash calls, 24,627 distinct commands with a heredoc,
1,540 spell a start. Only 27 of those have an unquoted body (all hold `$` or a backtick: 17 `$NAME` plus an
escaped `$`, 4 `$(`, 3 `$NAME`, 3 other), and all 27 count under every option because another segment counts.
HEAD, (a), (b), each with and without the CL3-2 rule: 1,197 count, 343 data, **0 verdicts differ**. Agents
almost always quote the delimiter, and no option touches a quoted body.

**Reading.** (c) is the design that thrashed. (a) and (b) both remove the cause. (a) admits shapes no real
command needed, through a new context whose differences from double quotes (`"` is literal, `<<-`, backtick
unescaping) are fresh places for the same class. The smallest right design is (b).

Cases red under (a): `row 22` (expects "unread" for a body `$(<push>)`; (a) parses it) and `backlog #845
negative (twenty-first command)` (NOT INSPECTED). Under (b): the r1 `ordinary spellings beside those stay data`
and r2 `escaped substitution … stays data` cases, both the intended change.

## Q3 — CL3-2 and CL3-3

**CL3-2: fixed.** `for X in 'a[$(<start>)]'; do echo ${a[X]}; done` runs the start and is called data; so do
`${!X}` and `${V:X}` (measured in bash). The cause is that `_dollar` uses a deny-list (`_PARAM_HIDES`) over
`${…}`. Smallest closed rule: an **allow-list**. `${…}` is read only if the text up to the first `}` is

a name (optionally `#` in front, optionally one subscript of digits, `@` or `*`), optionally followed by one of
`:- := :? :+ - = ? +` or `# % / ^ ,` and text holding none of ``\ ` ' " ( { [``; or one special parameter
(`0-9 @ * # ? $ ! -`). Anything else is unread. This refuses `${!X}`, `${V:offset}` and any subscript that is a name or an
expansion. Measured: added to HEAD alone, 0 existing cases go red and 0 of 1,540 real verdicts change; the
generated test's 4 holes close. Cost: `${SHA:0:7}` and `${a[$i]}` beside held start text become "counts".
Still data: `$X ${X} ${X%x} ${a[1]} ${X:-x} ${X##*/} ${#X} ${a[@]} ${#a[@]}`.

**CL3-3: declined.** `for PATH in /tmp/evil; do grep -c '<start>'; done` needs a program planted at
`/tmp/evil/grep` by an earlier command. The script already states that bound (one command only; a planted
program is out of reach), and the planted program can be run directly with no start text: `/tmp/evil/grep -c x`
is data today (measured). Closing the `for` spelling removes no capability. Add `for NAME in` to that
bound's sentence, nothing else.

## Q4 — recommendation

**The rule, in words.** If any segment of the command, at any depth, has a heredoc body under an unquoted
delimiter and that body contains `$` or a backtick, nothing in the command is proven data. A quoted
delimiter expands nothing and is unaffected. A body with neither character is text, as today.

**Functions touched** (all in `scripts/ci-capacity.py`): `_rule_holds` (its first test becomes `_EXPANDS` over
`s.open_bodies`, was `_RUNS`); `_data` and `_git_data` (each drops its body clause); `_RUNS` and its comment
deleted; `_Lexer._dollar` (`_PARAM_HIDES.search` becomes `not _PARAM.fullmatch`, `_PARAM_HIDES` deleted).

**Bound to write beside `_EXPANDS`.** An unquoted body with `$` or a backtick is refused even when bash would
only print it (`$HOME`, `\$5`, `\$(x)`): the body is not lexed, on purpose, so only `_dollar` knows the
grammar. Rephrase: quote the delimiter. Seen in 0 of 1,540 real commands.

**Cases to add.**

- Harmful, must count: a body with `$(sh)`, a backtick, `\\$(sh)`, `${X:-$(sh)}`, each with the start text in
  another segment, one under `git commit -F -` (kills the CL3-1 class); CL3-2 as an argument (quoted and
  unquoted) and in a body: `${a[X]}`, `${!X}`, `${V:X}`, `${a[$X]}`.
- Bound, must count, named as bounds (they replace the two red cases): a body with only `$HOME`, `${HOME}`, `\$(sh)`.
- Harmless, must stay data: the same commands with `<<'EOF'`; an unquoted body with no `$` or backtick; the
  nine `${…}` spellings listed under CL3-2, as arguments.
- Controls: one body quoted and unquoted in one case, verdicts differ; one `${…}` allowed and one refused in one case.

**Mutations.**

- Delete four: `b845 an expanding heredoc body is data`, `b1022 sec -- the git-data proof ignores an expanding
  heredoc body` (clauses gone), and both `b1028 r2 …` heredoc mutations (parity gone).
- Retarget: `b1028 r1 a heredoc body that runs a program taken for data` to the new line. Measured:
  deleting that line turns 8 existing cases red, so it is killable from three older case families.
- Retarget: `b1028 r1 a ${...} body not searched` to the `_PARAM` line. Measured: reverting to the
  deny-list turns **no** existing case red, so the CL3-2 cases above must exist first.

**Stop condition.** This design is wrong if the next review shows (1) a command with an unquoted body holding
neither `$` nor a backtick in which bash expands or runs something from the body, or (2) a `${…}` that the
allow-list reads and that runs a program.

**Retreat, fixed now.** For 1: any unquoted heredoc beside start text is unread, with no body test. For 2:
every `${` with anything but a bare name inside is unread. Neither narrows later. A finding that the rule
refuses something harmless is **not** a stop condition; the bound answers it, unless it quotes a command an
agent really ran: then build option (a) as its own slice, with the allow-list.

## Bounds of this review

- Bash 3.2.57 only; another version NOT RUN. No mutation sweep on any prototype: the two mutation claims are
  single hand-made mutants.
- The self-test ran in a scratch copy where 9 cases fail for reasons of the copy; results are differences against HEAD there.
- The generated test is 450 commands from a small token set: it shows holes, not their absence.
- The interpreter test in `_Lexer._bodies` (`python3 - <<EOF`, `"$("` or a backtick) is left alone: using
  `_EXPANDS` there changed no corpus verdict and only adds refusals. `${a[X]}` in a python body counts under
  every option; the reason was not traced. Option (a)'s backtick unescaping in a heredoc: NOT RUN against bash.
