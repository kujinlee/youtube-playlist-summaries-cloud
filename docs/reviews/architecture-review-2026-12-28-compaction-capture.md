# Architecture review: how a compaction capture is published and kept (branch `compact-warn`)

Reviewed head: a177b6afb74231226177a393dec68dc6ff8bb08c

Phase 6, armed by thrashing in `put_snapshot` (rounds 3 and 4). Scope: how `scripts/compaction-state.py` publishes and keeps a
capture (`snapshot.md`, `whole.md`, `receipt.json`); not the marks. No ADR in `docs/adr/` bears on it. Everything "run" below
was run in a clone under a temporary folder, since deleted.

## 1. What the restore must show, what each wrong answer costs, how often two captures overlap

The restore must show the newest capture of this session and agent when it is whole and under 30 minutes old; otherwise say why not, and show the last whole one under its own time.

| Wrong answer | Cost | Can today's code give it? |
|---|---|---|
| An old capture passed off as the newest | The worst: stale PRs, ledger and owner words are believed | No. `render_print` shows `snapshot.md` only when its nonce is the receipt's (`elif sk.get("nonce") != r["nonce"]` refuses it); `whole.md` appears only under `EARLIER WHOLE CAPTURE, taken at <its own time>` |
| A whole capture lost | The restore says NOT CAPTURED and the agent checks git, gh and the ledger, as `CLAUDE.md` tells it anyway; the owner's recent words are lost. In an overlap the capture that survives is at most 13.5 s older (HOOK_DEADLINE) | Only in an overlap; the docstring says so ("BOUND: no lock is taken") |
| A failure not said | Here the line "the agent is NOT told that this compaction began". At a restore that compaction is over, so the line is a diagnosis, not something to act on. Small | Yes: section 2 |

How often: a capture holds its hook for 2 to 11 s and never over 13.5 s, and the harness runs one compaction of an agent at a
time, so an overlap needs a second PreCompact hook of the same agent inside that window. Measured today on this machine: the 25
receipts in the main checkout and every worktree give 12 gaps between successive captures of one session or agent. The smallest
is 1,474 s; none is under 60 s. ⚠ Bound: 12 gaps, and a folder keeps only its last receipt, so this is "not seen", not "cannot
happen". Both reviewers who reached an overlap built it by hand.

## 2. Thrashing in one design, or unrelated edges?

One design, two edges of it. It is not a fix that keeps breaking itself.

The design: N captures of one agent share ONE name (`snapshot.md`) and one spare (`whole.md`), and a note about a capture rides
inside that capture's text. Any rule about who gets the name drops what the loser carried. CL3-2 (round 3) is a true race of it:
the older of two overlapping captures took the name from the newer. CX4-2 (round 4) is recorded as caused by the round 3 fix;
that is one third true. Run on this head: A is an automatic capture whose mark failed, B a manual one begun later, then a restore.

| Order | Today (a) | Step-back deleted (b) |
|---|---|---|
| A ends, then B begins and ends (no overlap, no restore between) | B shown, note NOT said | B shown, note NOT said |
| Overlap, A ends first | B shown, note NOT said | B shown, note NOT said |
| Overlap, B ends first (CL3-2 and CX4-2) | B shown, note NOT said | A shown as EARLIER, note said, B gone from the disk |

The note is lost whenever a later whole capture is shown, overlap or not. The round 3 fix added the third row to a loss the
first two rows have had since the note existed. The cause is the single name, not `put_snapshot`; a third repair inside that
function could not close it, and the coordinator was right to make none.

## 3. The three designs

**(a) Today's.** Makes impossible: CX-2 and CL-2 of round 1 (a kill or a failure text destroys a good capture) and CL3-2. Leaves: the note loss in all three orders, and the stated bound for three hooks at once. Touches nothing.

**(b) The step-back deleted, the bound said.** Tried: `put_snapshot` becomes `set_aside(dfd)` then
`write_in(dfd, "snapshot.md", text)`, and `main` no longer prints "NOT written". 12 lines out, 4 in. Self-test 197 of 198; the
red case is "#1105 r3: of two whole captures at once, the one that began LATER is shown as the newest ...", to be rewritten to
the bound. Mutation "#1105 r3: a capture that began earlier replaces the newer whole one" is deleted (6.54 s of sweep back);
"#1105 r1: what replaces a whole capture does not set it aside first" must be re-anchored (its anchor ends in `vouched =`).
Makes impossible: only the third row. Reopens CL3-2 as a bound: the newest whole capture is lost, and one begun up to 13.5 s
earlier is shown under its own time. It trades one rare edge for another and closes neither class.

**(c) A file of its own for each capture; no `whole.md`, no copy.** A capture writes its own name at its start (a stub that says
"begun") and replaces that same name at its end. The restore lists the agent's folder, takes the newest by the time each file
carries, shows it if whole, else names its failure and shows the newest whole one, and prints every note of every file it read.
Makes impossible: CX-2, CL-2, CL3-2, CX4-2 in all three rows, and the three-hooks bound, since no capture takes another's name.
What cleans up: the restore removes the files it read, by name, after printing (as it removes its agent's marks), and a capture
removes files in its own agent's folder that are 30 minutes old or more. Each agent has its own folder already, so files that
only an unrelated session could remove (CX4-1 of the marks) cannot arise.
New edges: a restore killed between print and removal shows a capture twice (harmless, it carries its time); the listing needs
a count limit; two files with one time need a tie rule; a capture's removal can race a restore's listing. ⚠ The marks are the
same shape and had a removal finding in each of four rounds, so (c) is not free.
Size, counted on this head: 8 functions, about 130 lines; 15 of the 147 mutations and 34 of the 192 case names concern the
receipt, the nonce, `whole.md` or the earlier capture. With 0.1 s of sweep allowance left it must delete as many mutations as
it adds.

## 4. Which is right now, and which later

**Now: (a).** In no order run is an old capture passed off as the newest. What can be lost needs a second capture before the
restore of the first and, for the note, a mark that could not be written; no such pair is among the 25 captures. Master keeps no
earlier capture at all (`whole.md` and `put_snapshot` occur 0 times in its file), so the branch is better than master in every
row. (b) removes 8 lines but costs a fold and the last round, changes the function that armed this review a third time, and
still loses the note in two of three orders. (c) is a new store with a cleanup rule; one last round is too little review for it.

**Later, backlog row 1114: (c)**, as a slice with its own rounds. Not (b): it fails the row's own "Fails if" in two orders.
**Stop condition.** No further repair to `put_snapshot`, `set_aside` or `new_receipt`: the next change to them is (c), and a finding there before then is filed onto row 1114.

## 5. Decision

KEEP. No patch. Row 1114 stays filed; its text should change in three places:

1. It says the note is lost "when an automatic compaction capture gives way to a later one" and "needs two captures of one agent
   at once". Wrong by section 2: it is lost whenever a later whole capture of that agent is shown before a restore showed the
   first, at once or one after the other. Its "Fails if" should name all three orders.
2. Add what cleans up (section 3 (c)), a count limit on the listing, and a case for each kill point of the cleanup, because the
   marks had a removal finding in each of four rounds.
3. Add when: at the next finding or change in those three functions, or when a lost note or an overlap is SEEN in use. Size is
   M, not S.

## Not checked

- (c) was not built: its size is counted from the code it replaces, its new edges are reasoned, not run.
- Whether the harness can start two PreCompact hooks of one agent inside 13.5 s was not measured. Section 2's orders were run by calling the four functions in the order `main` and the print child do, not through the hooks.
- The self-test was run once, on (b) only (197 of 198, 42.6 s); the head was not re-run. No mutation was run.
- Backlog row 1113, the marks, the capture's content and the shell hooks.

DECISION: KEEP
