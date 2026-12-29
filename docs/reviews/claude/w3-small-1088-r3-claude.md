Reviewed head: 94abbb593322c12b9c6724036159d5f525e7b3e9

Scope: the fold `4f3086368` and `git diff fc265cafb..HEAD`, backlog #1088 and backlog #1103. macOS; prototypes ran on a clone outside the worktree.

## Findings

**CL-1 — MINOR — `docs/reviews/coordinator/w3-small-1088-r1-coordinator.md` (CX-2) and `-r2-coordinator.md` (CX-1): two reasons are not quite what the code says.** Neither changes a disposition.

- Round 1: "The keys are pairs of a cut and a script, twelve on the real tree." `w3_mutations_rule` makes one key per group of `_cut_groups`, and that takes the tray pair of cut K (`brief-compose.py`, `gen-backlog-page.py`) as one. Summing `len(_cut_groups(s))` over `WAVE3_CUTS` gives 11 keys. There are twelve cut and script pairs, but they are not the keys. The point stands: 11 is far below the depth that raises.
- Round 2: "Its reasons end in text that varies (the composer's own output after exit 3)". That is true of one of the three. The two exit 0 reasons in `write_page` of `scripts/gen-features-page.py` are fixed strings, whole in `W3_COMPOSER_WAYS`. The rest of the ruling is right, and is enough to decline.

**Fix:** write "eleven" and "one of its three reasons ends in text that varies"; or leave both.

## Held

- **A.** The diff adds seven entries (six of backlog #1088, one of backlog #1103) and removes or edits none. Each has one name in `expect`. I took the case names from the syntax tree of each suite, with the loop's f-string evaluated for its three rows: each `expect` equals exactly one, by the whole name. None holds `: got ` or outer spaces, so the sweep's cut leaves it whole. Every anchor is in its script once.
- **B.** `check-explain-waves.py --self-test`: 413/413, exit 0, 2 min 10 s. `check-stalled-work.py --self-test`: 385/385, exit 0. Both docstrings say so. The manifests hold 354 and 290 entries, as pinned, and every other pin equals its manifest's length. `check-sweep-growth.py --base fc265cafb`: growth 193.6 s, allowance 194 s, OK; the row's sum (6 x 30.0 + 13.63) agrees. Backlog #1088 says one case for the first part and three for the second, and backlog #1103 one: right. Both rows still say `PR #NNN`, to be filled when the pull request exists.
- **C.** I found no reason the generator can print today that begins with the right text and is wrong. `write_page` sets `fault` in one `if`/`elif` chain, from the exit code, then the file, then the tray, and `main` prints it unchanged between `FAILED — ` and the kept text. After exit 3 the code printed is that of the last run made. An `OSError` gives its own text, which begins with none of the three. The declined finding needs a line no code writes.
- **C, the target itself.** `--wave 3 --run --only w3-keeps-tray-page` is MET on this head. In the clone, with the generator's exit code check taken out it is NOT MET, naming the exit 3 way; with the missing page check taken out it is NOT MET, naming the "no file" way. These are the two edits backlog #1088 was filed for.
- **D.** `--wave 3 --run --only w3-mutations-grew`, which neither earlier round ran, is MET on this head (4 min 5 s), so the assignment works on the real lists and the real passed names. `without_their_own` left out as few keys as brute force allows in 4,000 random inputs of up to 5 keys and 5 entries. I found no wrong MET or NOT MET.

## Not checked

- The mutants were not rerun, as the brief says; credit by exact name rests on the earlier proof and on A.
- CI's sweep, and anything on Linux.
- The third check of the generator (a page without the tray) was not taken out in the clone.
- The rulings' statements about how earlier runs were made (the local runner's comparison) were not checked; they are not about code in this tree.

VERDICT: CONVERGED
