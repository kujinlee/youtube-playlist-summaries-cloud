# explain-w2-t9 — round 3 coordinator disposition

Reviewed head: 0fa813123ada4d73ffa95742979a821609e5b7a3 (the round-2 fold, 993361920, plus its sweep-growth row).

REVIEW GAP: claude — alternation (round 1 ran both halves; rounds 2+ alternate, and round 2 was Claude's)

Codex's verdict is **CONVERGED**, with one LOW. Its `## Checked` section re-ran every gate the round-2 brief named. It
also rebuilt the post-Task-10 copy, a `git archive` with `ROOTS`, `DEPENDS` and `GROUPS` deleted from the generator.
There all three readers' mutations were killed and attributed: check-anchors 17/17, check-group-claims 14/14,
gen-goals-page 51/51.
It checked the widened exception handlers and found no case that passes merely because it swallows an error.
It found the Task 10 amendment complete, with no change to spec text.

**Did round 2's fix cause anything?** No. Codex attributes its one finding to the reader migration itself (Task 9's
first commit), not to the round-2 fold. Round 2 had fix-caused findings (CL2-M1 and CL2-L2). Round 3 has none, so
there is no second consecutive fix-caused round in `wave2-data-readers`, and the architecture-review trigger is not armed.

## CX3-L1 — LOW — a lone surrogate in a roots key gives a traceback, not a clean refusal — DECLINED

The finding is real. A data file containing `{"roots":{"\ud800":{}},"depends":{}}` passes `read_data`, G3 builds
a finding naming the key, and printing it raises `UnicodeEncodeError`.

It is declined, not fixed, for three reasons:

- **It fails closed.** The run ends non-zero with a traceback. It never reports a pass, and no anchor is judged as
  good. The defect is in how the refusal is worded, not in whether the run is refused.
- **No producer writes it.** `docs/backlog-page.json` is JSON, and the only way to get an unpaired surrogate into it is
  to type the `\ud800` escape by hand. Text read from `backlog.md` as UTF-8 cannot hold one.
- **The fix costs more than the gap.** A fix is new code, so it would open a fourth bug hunt, which is the round cap,
  for a wording problem that only a hand-typed escape can trigger.

NOT VERIFIED: the same input against the other two readers was not probed this round.

## Codex's LOOSENING-CHECK lines

Codex answered thirteen flagged ids with "finding". They cover the same three readings round 1 ruled on, plus
one new reading. Each one is **not a loosening — moved to docs/backlog-page.json**, and round 1's evidence stands:

- **The three still-reads guards plant their values in the data file and put decoys in the literal.** When a reader is
  mutated back to the literal, the guard goes NOT MET and names the decoy. Codex re-ran it this round, and it holds.
- **check-anchors behaviours 2 and 3 refuse a missing data file and a missing key**, with rc 2 CANNOT RUN.

| id | Codex's reading | Ruling |
|---|---|---|
| `b1c16995751e`, `3f5c61496a9a`, `9104ee29472e`, `e057b7b96fff` | stale ROOTS/DEPENDS in the literal are no longer judged | not a loosening — moved to docs/backlog-page.json |
| `5ec2341bac7e`, `7bb7e27c1958`, `f783f70a8ef6`, `7048a7da2d98` | a missing generator no longer stops the anchors check | not a loosening — moved to docs/backlog-page.json |
| `2858d2aa1d5d`, `60e25a2f09e3`, `6ec0c5d7e752`, `2d719cac2686` | a missing generator GROUPS literal no longer stops the group check | not a loosening — moved to docs/backlog-page.json |
| `ae23a47a618f` | an empty GROUPS literal no longer stops the group check when the data file has groups | not a loosening — moved to docs/backlog-page.json; an empty `groups` in the DATA file is still refused (Codex's own probe) |

These refusals are no longer made against the generator's literal because the literal is no longer the source. That is
the point of Task 9, and Task 10 deletes the literals.

```yaml
round: 3
fixes_nontrivial: false
subject: explain-w2-t9
halves:
  codex: ran
  claude: gap
findings:
  - {id: CX3-L1, severity: Low, aim: deliverable, fix_induced: false, component: wave2-data-readers, disposition: declined}
```
