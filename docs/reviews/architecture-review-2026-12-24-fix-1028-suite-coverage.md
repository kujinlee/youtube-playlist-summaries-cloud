# Architecture review — backlog #1028, component `suite-coverage` (2026-12-24)

Phase 6, armed by thrashing on subject `fix-1028-open-body` (fix-induced findings in rounds 1 and 2). Reviewed at
`2478cf8d7`. No code changed. The approved design (`architecture-review-2026-12-24-heredoc-body.md`) is not reopened.

## Verdict

**CHANGE THE SHAPE OF THE CASES.** The reader stays as it is. The class is real and large: of 225 mutants that each
drop or narrow one alternative of `_PARAM`, `_open_body` or `_name_safe`, **162 leave all 1116 cases green**. It is a
coverage defect, not a mechanism defect, so no redesign removes it. Three tables and three names remove it: with them
**219 of 225 go red**, and the 6 left cannot go red by design. The fold is 10 lines out and 23 in, the case count stays
1116, and no new mutation is needed.

## 1. Is the class real? Measured, yes

Method, on a scratch copy of `2478cf8d7` (whole suite 1116/1116 there). Each mutant changes one alternative. A copy of
the reader that logs every input reaching the three rules gave the suite's whole input set: 47 `${...}` texts, 45
heredoc bodies, 29 names. The rules are pure, so a mutant that answers every logged input as the reader does survives
for certain: 158 mutants. The other 67 were run against the suite: 4 more survive.

| Rule | Mutants | Survive today | Survive with the tables |
|---|---|---|---|
| `_PARAM` | 181 | 145 | 0 |
| `_open_body` (`_EXPANDS`) | 23 | 9 | 0 |
| `_name_safe` | 21 | 8 | 6 (by design) |

Survivors today, by alternative. Each line is a reader broken in that one place with every case green.

- `_PARAM`, a plain name: any operator refused except `:-`, `%` and `#` (so `:=`, `:?`, `:+`, `-`, `=`, `?`, `+`, `/`,
  `^`, `,`); a name that starts with `_`, holds a digit or holds an upper-case letter refused; a tail holding `$` refused.
- `_PARAM`, a subscript: every operator and the length form refused on `a[1]` and on `a[@]`; `a[*]` refused whole.
- `_PARAM`, a positional parameter: the length form refused (round 2's CX-1); every operator refused except `:-` and `%`
  on one digit and `#` on two.
- `_PARAM`, forms let in that must be refused: `!K`, `K:offset`, `K[text]` and `K@Q` for a subscript or a positional
  parameter; every one of those plus any operator or `#` on each of the seven special parameters (`$@` offset excepted);
  a lone backslash after an operator; empty braces; a name that starts with a digit; `!x*`; two subscripts.
- `_open_body`: only the first line asked; only the last line asked; a `$` after a tab not asked; a lone `$`; a `$`
  before a special parameter; a `$` before a quote; a backtick behind exactly 2, 3 or 4 backslashes.
- `_name_safe`: only the name's first letter asked; a one-letter upper-case name allowed.
- `_name_safe`, cannot go red by design (6): each of the six listed names removed for a `for` loop, where the
  upper-case rule still refuses the name. The same six are killed on the assignment path, which is where the list decides.

**No reader finding.** I asked `/bin/bash` 3.2.57 to expand every form the reader reads (7 kinds of parameter, plain,
length, 18 operators, four tails, set and unset, quoted and unquoted: 2,576 expansions) with a marker-writing stand-in
inside. The marker never ran; a control (`"${a[x]}"`) ran it. Bound: no bash other than 3.2 was run.

## 2. Does one table close it for less code? Yes

One sample per finding is what rounds 1 and 2 did, and it would take about 156 more samples. A table costs one line per
axis. A reader wrong about one cell turns the table red, so the list of alternatives and the list of samples can no
longer drift apart by hand. Part `t3b` takes 7.6 s with the tables against 7.1 s without.

Shown on the scratch copy with the fold below applied: whole suite 1116/1116; all 181 `_PARAM` and all 23 `_open_body`
mutants red; 15 of 21 `_name_safe` mutants red. The first red case was one of the two grids for 162 mutants and the
body table for 14. CX-1's own mutant (`#` refused before a positional parameter) is red through the first grid. Of the
29 open-body mutations in `scripts/mutations/ci-capacity.json`, the 26 whose case is in `t3b` are still red through
the case they name (two after the retarget in step 5); the other 3 name cases in parts the fold does not touch and were not run.

## 3. The fold, in order (line numbers are `scripts/ci-capacity.py` at `2478cf8d7`)

1. Lines 5737-5738: replace the case "a special parameter in braces stays data" with:

```python
        # one row a form, one column a parameter (named, subscripted, positional; then the seven special ones): a reader
        # wrong about ONE cell turns a table red. The first table is every text `_PARAM` reads, the second the forms
        # beside them that bash evaluates again or that may hide a command or the closing brace
        params = ("x", "_Ab9", "a[1]", "a[@]", "a[*]", "1", "10") + tuple("@*#?$!-")
        ops = (":-", ":=", ":?", ":+", "-", "=", "?", "+", "#", "%", "/", "^", ",")
        grid = lambda forms: [[verdict(q + " ${" + f.replace("K", p) + "}") for p in params] for f in forms]   # noqa: E731
        case("backlog #1028 open body: every form of `${...}` the list reads, for every kind of parameter",
             grid(["K", "#K"] + ["K" + o + w for o in ops for w in ("w", "", "a $y/b")]),
             [["data"] * 14] + [["data"] * 7 + [True] * 7] * 40)
        case("backlog #1028 open body: every form of `${...}` beside those is refused, for every kind of parameter",
             grid(["!K", "K:2", "K:y", "K: -1", "K[y]", "K[1][y]", "K@Q", "!K*", "", "#K:2", "1y"]
                  + ["K" + o + c for o in ops for c in ("\\w", "`sh`", "'w'", '"w"', "$(sh)", "${y", "$[1]")]),
             [[True] * 14] * 102)
```

2. Lines 5746-5747: keep the "bound" case's name, put these lines before the `case(` and replace its two value lines:

```python
        # one row what follows the `$` (or a backtick), one column where it stands: behind 0 to 4 backslashes, on the
        # only line, the last, the first, or mid-line. Bash only prints most of these; the reader counts them all
        marks = ("$(sh)", "${X}", "$[1]", "$X", "$_", "$1", "$@", "$*", "$#", "$?", "$$", "$!", "$-", "$'q'", '$"q"', "$",
                 "`sh`", "`")
             [[verdict(heredoc(h, line.replace("K", "\\" * n + x))) for n in range(5)
               for line in ("K", "a\nK", "K\nb", "a K b", "a\tK") for h in (q + "; cat", q + "; git commit -F -")]
              for x in marks], [[True] * 50] * 18)
```

3. Lines 5775-5778: delete the case "r1: a positional parameter is read as a named one is". Every sample it holds is a
   cell of the grids, and **CX-1's `${#1}` and `${#10}` are row `#K`, columns `1` and `10`** of the first grid.
4. Lines 5784 and 5788, the `for` case: the names become
   `evals + ("PATH", "Optind", "pATH", "X", "x_Y", "optind", "random", "x", "_f1")` and the want's first term becomes
   `[True] * 11` (was `[True] * 8`).
5. `scripts/mutations/ci-capacity.json`: in "b1028 open body -- a special parameter in braces refused" and in "b1028
   open body r1 -- a positional parameter with an operator refused", change `expect` to the first grid's name. Then run
   `check-plan-code.py --anchors .`.
6. The declared count stays `# 1116 cases`: two cases leave, two arrive, one changes its values.
7. New mutations: **none are needed.** Round 2's ruling on CX-1 promised one mutation that refuses `#` before a
   positional parameter. It is shown red here through the first grid; adding it to the manifest buys a nightly re-check
   for 115 s of sweep. If the ruling is kept to the letter, that is the only one: anchor `re.compile(r"#?(?:[A-Za-z_]`,
   replacement `re.compile(r"(?:#?[A-Za-z_]`, `expect` the first grid.

## What this does not show

- The 225 mutants are one-alternative changes I wrote; a reader wrong in two places at once was not tried.
- The tables cover `_PARAM`, `_open_body` and `_name_safe` only. No other closed list in the reader was measured.
- The manifest was never swept (`--mutate` not run); step 5's two retargets were checked by applying each edit by hand.
