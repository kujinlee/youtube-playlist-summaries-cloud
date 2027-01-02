Reviewed head: 772ad1a2a10bbb33a736c92941a22edad9ea97b0

## Findings

### CL1-1 MAJOR: `--anchors` refuses real loop-built case names, because `known_length` takes each fixed part at its FIRST place

Place: `scripts/check-plan-code.py`, `known_length` (`found = name.find(part, at, end)`); the claims are in `expect_problems`, in its refusal text ("no name built there fits it") and in row 1143 ("Fails if: ... one built in a loop is refused").

`scripts/check-fixture-git-isolation.py:1062` names its cases in a loop over `PROBES`:
`f"...and executed, {name} {'writes the victim' if shows == 'writes' else 'exits 0 WITHOUT running its suite'}"`.
The middle fixed part is one space. Its first place is the first space INSIDE `{name}`, so the open parts are cut as `a` and `module-level builder ... writes the victim`; neither is a text of the script. Only about 18 characters count, and when the name is longer than about 72 that is under `KNOWN_SHARE`, so it is refused. Yet the script spells every open part, and the name does fit the built text.

Evidence:
- I recorded the names the suite passes to `case` (suite green). The family has 24. As the `expect` of one entry of that manifest in a scratch clone, `--anchors .` gives rc 1: `no text of scripts/check-fixture-git-isolation.py spells its case '...and executed, a module-level builder in a file with NO --self-test writes the victim', and no name built there fits it` ... `anchors: 9 problem(s) over 127 manifests — REFUSED`. 9 of the 24 are refused; 14 more are only NOT CHECKED, though the script spells all their parts.
- The sweep would accept that name. With the wanted value of these cases changed in a scratch copy, the suite prints exactly `[FAIL] ...and executed, a module-level builder in a file with NO --self-test writes the victim: got ...`, once, rc 1.

No manifest expects one of the 24 today, so the present tree passes. The first mutation bound to one of the 9 is stopped by the pre-push hook and by CI's `--anchors` step.

Smallest fix: try every place of a middle part, not only the first, with a bound on the number of splits (I used 200 per built text), and keep the best. On a scratch copy that made all 24 whole, in 0.03 s. `find` and then `rfind` is NOT enough: 23 stayed partial. Add a case with a one-space middle part whose open part holds spaces.

### CL1-2 MINOR: the totals in row 1143 are one too high

The row says 12,665 names, 11,817 of them spelled. Counted at this head with the script's own functions: 12,664 and 11,816 (766 built and 82 listed are right). The damage figures are right (8,833 of 8,993, 159, 1; 538 of 719, 163, 18), but they count DISTINCT names per script while the totals count uses, and the row does not say so. Fix: correct the two numbers; write "distinct" before 8,993 and 719.

### CL1-3 MINOR: a script that starts with a byte order mark is refused

`_read` decodes as `utf-8`, which keeps U+FEFF, and `ast.parse` of that text raises. A world whose script is the mark, `A = 1` and `X="x"`: rc 0 before, rc 1 now, `it cannot be parsed (SyntaxError: invalid non-printable character U+FEFF`. Python runs such a file. No script here has the mark. Fix: drop one leading U+FEFF before `ast.parse`.

### CL1-4 MINOR: the hook's header still lists three rules for `--anchors`

`.githooks/pre-push:9-10` gives anchors, home paths and counts as what stops a push; a wrong case name now does too. Fix: one clause there.

## Held

- A, apart from CL1-1: `--anchors .` is rc 0 on this tree. I recorded the names that the suites of the manifested scripts give to their case functions or print as passed, over 12,000 names: the only real ones refused are the 9 of CL1-1 (the rest were artefacts of my recorder: fixture strings such as `a: b`, and paths). Replay over earlier commits, 256 script and manifest pairs, 65,552 names: 7 refused, each naming a case its script did not spell at that commit; I read them as true drift. Names made only by `.join`, `.replace`, `format_map`, `+=` or a constant of another module are refused, as the docstring's bound says; so is the first line of a name with a newline, and a name whose outer spaces the harness strips. I found no such name in a suite here. Names cut at `: got ` pass.
- B: all 9,712 distinct names, damaged once each way; refused / listed / silent. Last word gone: spelled 8,833 / 159 / 1, built 538 / 163 / 18. First word gone: 8,839 / 153 / 1, built 534 / 133 / 52. One letter: 8,900 / 93 / 0, built 461 / 258 / 0. A number: 5,357 / 46 / 1, built 355 / 157 / 22. This agrees with the bound in the docstring.
- C: 82 lines are listed with their entry, and the last line says 82.
- D: before 9.2 and 9.4 s, 209 to 214 MB; now 16.6 to 18.6 s, 297 to 308 MB, on this Mac under load (the row: 8.4 to 14.8 s). Slowest single name 0.07 s; 3,000 built texts against a 220-character name 0.2 s.
- E: old and new on 17 small worlds. Nothing refused before passes now: bad anchor, doubled anchor, pin drift, home path, not UTF-8, mode 000, bad JSON and `expect: []` stay 1, unreadable pins stay 2. New refusals: a wrong name, a script that cannot be parsed. `expect_names` is the same expression as the two it replaced.
- F: the output of `--anchors .` is byte-identical under 3.12 and 3.14 on the Mac; it passes under 3.12 on Linux as root in a folder without `.git`. The 17 new cases are green on all three. Each of the 37 new mutations turns every case it names red, exactly once, on all three, in a run of the #1143 block of the suite; 6 of them were also run through the whole suite and hold.
- G: 788 + 17 = 805; 572 + 37 = 609, and the manifest holds 609 distinct entries; 37 x 57 = 2,109, less 172 is 1,937; `check-sweep-growth.py` is OK (3,682.3 s within 3,683 s). The comment's 0.36 (0.3603) and 159 of 8,993 measured again.
- H, by place (the brief holds no ids): `seed_outcome` and `run_mutations` using `expect_names`: not a loosening. `except (SyntaxError, RecursionError)` in `expect_problems`: not a loosening, it adds a problem, rc 1. `if texts[target] is None: continue`: not a loosening, `anchors_main` already made an unreadable target a problem. `unchecked` printed at rc 0: not a loosening, nothing read these names before. `bad += misnamed`: not a loosening, it adds refusals. `_anchors_world` adding `X = "x"`: not a loosening, a fixture only.

## Not checked

- F: 31 of the 37 mutations through the WHOLE suite; they were run through the #1143 block alone.
- G: the 57 s per mutation and the 4.4 s of parsing were not measured alone on a quiet Mac (I saw 5.9 s of parsing under load).
- Suites stopped at my 100 s limit gave names only up to there (`batch-ci`, `check-explain-waves`, `check-fixture-variation`, `check-run-hook`, `check-shipping-sets`); `check-ratchet-contract` and `check-gate-falsifiability` gave none.

VERDICT: NOT CONVERGED
