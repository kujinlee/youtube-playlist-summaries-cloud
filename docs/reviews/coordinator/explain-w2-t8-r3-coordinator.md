# Round 3 — `explain-w2-t8` — coordinator — CONVERGED (Claude half; Codex sits out by alternation)

Subject: explain-plugin wave 2, Task 8 "The data file and its one loader". Claude
(`docs/reviews/claude/explain-w2-t8-r3-claude.md`) reviewed head `87eec9232`: the round-1 fold plus the round-2 records.
Its brief asked it to hunt what rounds 1 and 2 had not covered: a valid file the new refusals reject, where the 6-digit
row bound comes from, the error-text truncation, the scope of the RecursionError catch, and whether behaviour 1's
reversed control really permutes every field it claims to.

It reported its checks:
- self-tests 300/300 and 244/244, and the wave-2 run at 7 MET, 6 NOT MET, 0 NOT RUN;
- every anchor resolves, with 116 generator mutations against 116 expected;
- sweep-growth arithmetic correct against both bases.

The 6-digit bound is a ruling, not a spec value. It cannot reject a real file: the highest backlog row is 1012. The
committed file has no whitespace in its keys.

Five LOW findings, no BLOCKER, HIGH or MEDIUM: CONVERGED. All five are **FIXED in the round-3 fold**, not filed:
`check-review-decision` treats a FILED finding aimed at the deliverable as still open, so filing would have left the
round owed. There is no backlog row for them. Round 4 (Codex, at the round cap) reviews the fold. Three of the LOWs
(L1, L2 and L3) trace to the round-1 fold. Each is a LOW in a different place, so the arming condition (two consecutive
rounds of fix-induced findings in one component) is not met: round 2 had none.

What the fold did, each red before green (self-test 300/304 before, 304/304 after):
- **L1**: the loader is split into `_parsed`, which holds the ONLY `RecursionError` catch, around `json.loads`, and
  `_page_shape`, the shape walk. The walk follows the fixed schema one level per field and never recurses on the input;
  no container is ever `repr`-ed whole any more. Red: with the walk patched to recurse forever, the old loader raised
  `PageDataError: … nested too deeply to read`. Green: the r3 R1 case gets `RecursionError` from the patched walk and
  `PageDataError` from 200,000 nested arrays.
- **L2**: one helper, `_shown`, quotes every key or value a refusal names, cutting a string past 24 characters to the
  first 24 and its length. Non-strings are shown only by type. Red: a 5,000-character `notes` name, relation or root
  field gave messages of 5,160, 5,170 and 5,140 characters. Green: six raise sites (a repeated key, an unknown top-level
  key, a `notes` name, a root's unknown field, a relation, a row key) each give a message under 300 characters.
- **L3**: behaviour 1's reversed copy now also reverses each group's members, and the case name says exactly what is
  permuted. It also says that `roots` and the answers keys hold one entry each, so they cannot move. A third element
  shows the copy's members differ even with the groups list put back. This is a test-only change: the loader keeps
  member order, so the case was green on the old loader too.
- **L4**: a group member is held to the row-key rule (an integer 1-999999, never a bool) and may not repeat in its
  group. A refusal names the group and the member. Red: members 0, -1, 10**7 and `[3, 3]` all loaded. Green: each is
  refused, as is `true`; 999999 loads; the real file still equals the literals.
- **L5**: a string that does not encode as UTF-8 is refused, naming the field. This covers object keys at any depth (in
  the duplicate-key hook) and every string value (in `text_of`, which `notes` lines now go through too). Red:
  `"\ud800"` as a summary and as a root key both loaded. Green: both are refused, and so is `"x\udfff"` in a `notes`
  line. Non-ASCII text and a surrogate pair load.

There are six new mutations, each applied in memory and killed by its named case (the manifest grows from 116 to 122
entries). A new sweep-growth row of 134 s covers them.

REVIEW GAP: codex — alternation (round 1 ran both halves; rounds 2+ alternate)

```yaml
round: 3
fixes_nontrivial: true
subject: explain-w2-t8
halves:
  codex: gap
  claude: ran
findings:
  - {id: CL3-L1, severity: Low, aim: deliverable, fix_induced: true, component: wave2-page-data-loader, disposition: fixed}
  - {id: CL3-L2, severity: Low, aim: deliverable, fix_induced: true, component: wave2-page-data-loader, disposition: fixed}
  - {id: CL3-L3, severity: Low, aim: instrument, fix_induced: true, component: wave2-page-data-loader, disposition: fixed}
  - {id: CL3-L4, severity: Low, aim: deliverable, fix_induced: false, component: wave2-page-data-loader, disposition: fixed}
  - {id: CL3-L5, severity: Low, aim: deliverable, fix_induced: false, component: wave2-page-data-loader, disposition: fixed}
```

The round-1 Claude half has no verdict file. `record-review-verdict.py` refuses to record a half once the tree has
moved past the head it reviewed (576f73cfa), and the fold had already been committed. That round's evidence is the
review document itself. Rounds 2 and 3 have verdict files.

VERDICT: CONVERGED
