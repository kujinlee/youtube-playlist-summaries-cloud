# Round 1 — `build-997` (backlog #997 slice A, an expired agenda says EXPIRED) — coordinator — folded

Both halves reviewed head `ba5dfde22`. Codex: NOT CONVERGED, 1 MAJOR, 1 MINOR. Claude: NOT CONVERGED, 2 MAJOR, 4 LOW.
Eight findings, two of them the same (CX-1 = CL-3): six fixed, two open for the coordinator (CL-1, CL-5).

```yaml
round: 1
fixes_nontrivial: true
subject: build-997
halves:
  codex: ran
  claude: ran
findings:
  - {id: CX-1, severity: High, aim: deliverable, fix_induced: false, component: agenda-page, disposition: fixed, summary: "a page built before the end and opened after it shows the agenda as current"}
  - {id: CX-2, severity: Medium, aim: deliverable, fix_induced: false, component: timeline, disposition: fixed, summary: "changes() is silent when a recorded agenda's declared end moves"}
  - {id: CL-1, severity: High, aim: deliverable, fix_induced: false, component: agenda-command, disposition: fixed, summary: "the /agenda command rewrites the heading, so it never prints EXPIRED"}
  - {id: CL-2, severity: High, aim: instrument, fix_induced: false, component: agenda-clock, disposition: fixed, summary: "the clock can be dropped at three call sites with every case passing"}
  - {id: CL-3, severity: Low, aim: deliverable, fix_induced: false, component: agenda-page, disposition: fixed, summary: "same as CX-1"}
  - {id: CL-4, severity: Low, aim: deliverable, fix_induced: false, component: agenda-store, disposition: fixed, summary: "an agenda already past its end is recorded without a word"}
  - {id: CL-5, severity: Low, aim: deliverable, fix_induced: false, component: agenda-page, disposition: fixed, summary: "NEEDS YOU and the agenda section can read different snapshots"}
  - {id: CL-6, severity: Low, aim: instrument, fix_induced: false, component: agenda-page, disposition: fixed, summary: "the page's warning style on the expired line is unguarded"}
```

`filed` is the header's only word for an open finding. Neither CL-1 nor CL-5 has a backlog row yet: both are handed to
the coordinator, who gives them one or answers them.

## Fixed

- **CX-1 = CL-3.** The page has no view-time script that judges an age or an expiry: it carries the theme, text-size and
  Refresh script and the timeline's "since" form. The server's `/_stale` compares file times, so the clock passing the
  end does not trigger it, and the page is rebuilt only by Refresh or `/goal-tree`. So no new mechanism: a current
  agenda's line now ends `current as of <minute>, not judged since`, from the clock it was judged with. The bound,
  including that NEEDS YOU's "nothing" is also judged at the build, is in the plan's Bounds. This makes the staleness
  visible; it does not remove it. Case at three clocks; two mutations (the words dropped; the snapshot's minute named
  instead).
- **CX-2.** Red first: `changes()` returned `[]` for an end added, removed and changed. It now says
  `agenda end added: X`, `agenda end removed: was X` or `agenda end changed: X → Y`, and nothing when the end stands.
  One case over all four; two mutations.
- **CL-2.** One case per call site, each comparing the caller's output with the callee's at a late and an early clock:
  `render_text` → `needs_lines`, `render_page` → `needs_html`, `main --print` → `render_text`. With the clock dropped at
  one site, only that site's new case goes red (1016 of 1017), so no older case saw it, as the reviewer said. These
  cases passed on arrival, since the code was right; the three mutations are what show they can fail.
- **CL-4.** Red first: the message was the ordinary one for an end a year past. The agenda is still recorded, and the
  message adds "⚠ it is already past its end …, so it reads EXPIRED", naming the `until:` line to check. Nothing in the
  plan forbids it. Case at three ends (a year past, equal to now, a minute ahead); one mutation.
- **CL-6.** A case that the warning class is present when expired and absent when current; one mutation.

## Open, for the coordinator

⟳ 2026-12-24, before landing: CL-1 is fixed. `~/.claude/scripts/agenda.sh` line 6 now reads
`/^AGENDA/{on=1; print; next}`, the reviewer's own fix (read on this date; the file is outside this repository, so no
commit here shows it). CL-5 is backlog #1030.

- **CL-1.** Reproduced read-only by running the script's own awk program over `render_text` at 03:00, an hour past the
  end: it prints `AGENDA (set 2026-12-17 20:00)`, the same line as before the end. The script is the owner's file
  outside this repository, so it was not touched. The reviewer's fix is to replace the script's `/^AGENDA/{…}` rule with
  `/^AGENDA/{on=1; print; next}`; the same run with it prints
  `AGENDA — EXPIRED 2026-12-18 02:00 — no current agenda (set 2026-12-17 20:00 · w)`. The plan's Bounds name the gap.
- **CL-5.** Reproduced: with an incomplete live run whose agenda log is malformed, NEEDS YOU says "nothing" above an
  EXPIRED agenda. The split is on `origin/master` (`render_page`, `live if live is not None else newest` beside
  `newest`), so it is older than this branch. The small fix, judging `newest`'s agenda in NEEDS YOU, would be wrong in
  another case, also run: a new agenda is recorded after the old one expired, and the next live run is incomplete.
  There NEEDS YOU's "nothing" is right, and it is the agenda section that shows the old agenda. A repair has to choose
  which snapshot the agenda section draws, which touches why it draws from `newest` (its steps and the tree's leaves
  agree). Stated in the plan's Bounds.

## Mutations and cost

Nine added, 991 → 1000; cases 1010 → 1017. Each was run by hand on its own copy and went red through exactly the case it
names; an unmutated copy passed 1017 of 1017. The branch's one `sweep-growth.jsonl` row is amended from 246 s to 362 s
(28 × 12.9 s = 361.2 s).

## Thrashing

No finding came from an earlier fold: this is the subject's first round.

⟳ 2026-12-24: CL-5 is fixed in this same pull request, by backlog #1030 (subject `fix-1030`, four rounds), so its
disposition above now reads `fixed`.
