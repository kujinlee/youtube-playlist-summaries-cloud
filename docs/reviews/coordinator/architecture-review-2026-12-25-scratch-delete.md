# Architecture review (Phase 6, narrow) — the `find` exemption of the delete hook (`fix-1051-scratch-delete`, backlog #1051)

**Verdict: DECLINE round 3's finding and change no product line. The refusal of `find <scratch> -delete > <scratch>/out`
stays, as the documented safe side. The obvious repair (ask "is it in the scratch folder?" of the output file too) lets
a delete command empty a file OUTSIDE the scratch folder through a link, a hard link or a glob, and the suite stays
161/161 green over it. This is thrashing by the letter of the rule and not by its test: no fix re-opened the fix before
it, and no reshaping of the code removes the class. What removes it is settling one claim that two rulings made and the
code never kept: "no command goes from allowed to refused". MUST before landing: one case, one docstring sentence, and
the round 3 ruling recording the decline. Three backlog rows are FILED below.**

**Subject:** `scripts/check-rm-backup.py` at `65b483986`: `_writes_file`, `_plain_find`, the `find` branch of
`rm_calls`, the `FIND`/`FIND_ODD` branch of `plan`. Base of the branch: `c210a6cb2`. **Armed by** the coordinator on
round 3's Codex half (CX-1, "the round 2 fold caused the refusal"). ⚠ NOT VERIFIED by script:
`check-review-decision.py --subject fix-1051-scratch-delete` reads 2 rounds and says ROUND_OWED, because round 3 has no
ruling yet. Its rank, `find-exemption` first, agrees with the component reviewed here.

**Tagging:** **[M]** measured here, **[I]** inferred. Every verdict is a direct call of `plan()` on copies of the script
in one `mktemp -d` folder, HOME inside it. No delete was run; §2's shell facts used `: > FILE` on files in that folder.

## 1. Thrashing, or unrelated slips? — one row per fix-induced finding in the component

| Finding | Written by | Mechanism | Did its fix re-open the fix before it? |
|---|---|---|---|
| r2 CX-2 MAJOR | r1 fold `3b058aefc` | `plan`: the start test read "all in the backup folder, or all in scratch" | No. Fixed per start path; holds [M: backup + scratch together is allowed at HEAD] |
| r3 CX-1 MAJOR | r2 fold `96f308481` | `_writes_file`: any output file makes a `find` not plain, wherever the file is | No. It is the wide side of r2 CX-1's fix; CX-2's fix is untouched |

- **The same oracle, and the same folder.** [M] Both were found by comparing HEAD with the base, and both inputs use
  the OLDER folder form (`…/<project>/<session_id>/scratchpad`). There the base allowed every `find`, plain or not.
  At the live form (`…/s/<number>/scratchpad`) the base refused all 38 `find` commands probed, so there neither
  finding is a command that used to work.
- **The claim both findings refute was false from the round 1 fold on.** [M] Five shapes go from allowed at the base
  to refused at HEAD at the older form: an output file inside it, an output file outside it, a relative start, a
  `$PWD` start, `-exec rm <other path>`. Three of them are round 1's own deliberate tightening (CL-1, CL-3). Round 2's
  ruling still says "no command in it goes from allowed to refused" over 25,088 commands. That corpus did not hold the
  older form with a tightened shape [I, from the result; the corpus was not re-run].
- **By the rule's test** (*can a redesign remove it?*): no. Two requirements contradict at the older form: *exempt
  only a plain `find`* and *refuse nothing the base allowed*. A decision settles that, not a structure. The letter of
  the rule is met; the shape of the code is not what is wrong.

## 2. Is there a structure in which the class cannot recur? — three candidates, each attacked

**(a) One function names every path a `find` deletes OR writes, and one question is asked of all. REFUTED.** [M]
The two questions differ, and `in_scratch` answers the delete one: it judges the ENTRY `rm` removes and does not
follow the last name. An output redirection follows it. Built on a copy (`in_scratch` asked of each output file):

| Command, all words inside the scratch folder | base | HEAD | (a) naive | (a) careful |
|---|---|---|---|---|
| `find S/d -delete > S/out` | refuse | refuse | allow | allow |
| `… > S/link`, a symbolic link to a file outside (bash and zsh empty that file in all three bold rows [M]) | refuse | refuse | **allow** | refuse |
| `… > S/hard`, a hard link of a file outside | refuse | refuse | **allow** | refuse |
| `… > S/o*`, a glob that matches the link | refuse | refuse | **allow** | refuse |

- **The naive copy passes the suite 161/161.** [M] Every output-file case at HEAD names a file OUTSIDE the scratch
  folder, so the suite pins neither answer for one inside. A fold that "fixes" r3 CX-1 the obvious way re-opens
  round 2's BLOCKER and stays green. This is the one defect found here.
- The careful copy needs four clauses: the word is absolute with no `* ? [ { $ ~` or backquote; the answer is taken on
  `realpath`; an existing target has one link and is not a folder; the scratch folder only, never the backup folder
  (a delete there is exempt, a write there empties a backup [I: `_inside` is true; not run]). It gave no false
  allowance over the 55 probes. Each clause, left out, is one of the bold rows.
- Refused on every copy with a file outside [M]: `>|`, `&>`, `&>>`, `>& FILE`, `<>`, `1<>`, `{fd}>`, `> >(tee …)`, a
  redirection before the command word, between the words, after `2>&1` or `> /dev/null`, relative, `$OUT`.

**(b) Narrow the exemption. Not smaller, and it does not close the class.** Dropping the older form from the `find`
exemption removes the folder both findings came from, and adds a sixth base-allowed shape that is refused (a plain
`find` there). [M for the five; I for the sixth] The other direction, deleting `_writes_file`, is consistent with the
rest of the hook: `rm S/f > OUTSIDE` is allowed, a backup-folder `find … > OUTSIDE` is allowed at the base and at HEAD,
and five neighbour forms are allowed at HEAD although they empty the same outside file (`find … | tee OUT`,
`find …; : > OUT`, `{ find …; } > OUT`, `( find … ) > OUT`, `exec > OUT; find …`). [M] But it re-allows the exact
command round 2 rated BLOCKER, for the sake of consistency only. Rejected on the cost rule below.

**(c) Keep the refusal, decline the finding. ACCEPTED.** The docstring already says a plain `find` "writes no file"
and that a refusal is the answer to a shape the hook cannot read (Phase 6, 2026-11-20). The owner's yes covers DELETES
inside the scratch folder; an output file is a write. The refusal message names the shape and the rewrite. A false
refusal costs one rewritten command; a false allowance here empties a file with no backup. The shape is rare [I: no
count taken from the hook's log]. Backup-folder starts are untouched: all five probes of a `find` over that folder alone give the base's verdict. [M]

**What stops the class.** Not code. (1) The claim, stated once and the right way round: *at the live folder nothing
the base allowed is refused; at the older form a `find` that is not plain is now refused, on purpose.* (2) The case in
§3 makes the naive repair red. (3) No product line changes, so round 4 has no fold to find a fault in.

## 3. The smallest change

**No product line.** One case, after *a scratch `find` with an output file before it or between its words is refused*:

```python
os.symlink(os.path.join(work, "a.tmp"), os.path.join(scratch, "out-link"))
case("a scratch `find` whose output file is INSIDE the scratch folder is refused too: a name there can be a link "
     "out, which `>` follows and `rm` does not (backlog #1051, Phase 6)",
     [targets(f"find {scratch}/d6 -delete {r}") for r in
      (f"> {scratch}/out", f"> {scratch}/out-link", f">> {scratch}/out-l*")], ["refused"] * 3)
```

[M] With the case: HEAD 162/162. Naive copy 161/162, the case red with `[[], [], []]`. Careful copy 161/162, red on
the first element only (`[[], 'refused', 'refused']`).

- **What must fail without it:** a change that judges the output file by `in_scratch`. A later careful allowance edits
  the first expectation and keeps the other two.
- ⚠ NOT VERIFIED: no mutation was written or run for it (`check-plan-code.py --mutate` was out of scope).

One docstring sentence: *"Any other `find` … is refused unless every start is in the backup root, as it was before
this exemption"* is false at the older form [M: the five shapes]. Say that there it is NEW, and why (CL-1, CL-2).

## 4. MUST and FILE

**MUST before landing**
1. The case in §3. Fails if: the suite is green on a copy where `_writes_file` is replaced by `in_scratch` of the file.
2. The docstring sentence in §3, and the PR text must not repeat "no command goes from allowed to refused".
   Fails if: either text still says a non-plain `find` at the older form is treated as before the branch.
3. The round 3 ruling records CX-1 as `declined`, `fix_induced: true`, with this document as the reason, and states the
   claim the right way round for any later reviewer.

**FILE (rows not written here)**
1. *An output file inside the scratch folder on a scratch `find`* — the careful form of (a), a case per clause. Low.
2. *The hook reads an output redirection in one place only.* `rm … > FILE`, a backup-folder `find … > FILE` and the
   five neighbour forms are not read [M]. A stated bound of the whole hook, or part of backlog #1068.
3. *The older folder form.* Decide whether it stays exempt at all: Claude Code no longer makes it [I, the docstring].

**Not examined:** the rest of `rm_calls`; GNU `find`; the hook's log. The 55 probes are a sample, not a proof.
