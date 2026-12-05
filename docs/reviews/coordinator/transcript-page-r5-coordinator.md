# Round 5 — `transcript-page` — coordinator

REVIEW GAP: codex — alternation

```yaml
round: 5
fixes_nontrivial: true
subject: transcript-page
halves:
  claude: ran
  codex: gap
findings:
  - {id: R5-CL-B1, severity: BLOCKER, aim: deliverable, fix_induced: true, component: module-loader, disposition: fixed}
  - {id: R5-CL-L1, severity: Low, aim: tests, fix_induced: true, component: server-suite, disposition: filed}
  - {id: R5-CL-I1, severity: Info, aim: deliverable, fix_induced: true, component: module-loader, disposition: filed}
```

**Subject:** the CI fix `git diff c5a8d10f ee16c612` (optional /transcripts via a `"transcripts"` registration in
`scripts/explainer-pages.json`; sweep limit 65→70). Past the round cap, so only a BLOCKER is fixed; the rest is filed.
The wave-1 install is MET, the 65→70 edit changes only that limit, and three hand reverts went red. The review's
first line was corrected by the coordinator to the bare full sha (the brief asked for short + full; the recorder
requires the full sha alone).

- **R5-CL-B1 (BLOCKER), the loader follows a symlink out of `scripts/`.** `_transcript_module`
  (explainer-serve.py ~1558–1568) checks `is_file()`, which follows symlinks, and loads the name unresolved; a
  symlink placed or swapped after registration runs outside code. Reproduced both ways. **Decision:** at LOAD time
  resolve the path and require it inside `scripts/` and a regular file, exactly as the page runner does; refuse with
  a 500 that names the reason. A case for each route (absent at start then a symlink; swapped before first load).
- **R5-CL-L1 (Low), FILED:** nothing runs the real transcript module through the real request handler together.
- **R5-CL-I1 (Info), FILED:** the `"transcripts"` key accepts any bare `.py` in `scripts/`; the runner needs a marker.
