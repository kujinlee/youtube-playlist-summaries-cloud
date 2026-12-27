# Architecture review 2026-12-26: the wave 3 acceptance and its one first page

## Conclusion

At `6bf836c1f`, branch `explain-w3-t5`, convened on thrashing. **The one-line guard is all that is owed, and it belongs in `first_followed`, not in `fetch_w3_links`.** No redesign.

- Rounds 1 and 2 were one mechanism fault: a fact about the first page read from the shared folder after something else
  wrote there. The redesign that removes it is "the first page is a record taken when it is built"; the folds of rounds
  1 and 2 already are that redesign.
- Round 3 is a missing branch in the ordinary target: what to say when the build failed AND the server cannot start.
  *Can a redesign remove it?* Only by moving the branch into the one function both callers use. That move is the guard.
- Section 3 is the evidence that nothing else of the round 1 and 2 kind is left: one real acceptance run, hashed per step.

## 1. The four shapes

| Shape | Verdict | Why |
|---|---|---|
| (a) the record carries its link answers, one function builds and follows | already there in substance | `first_followed` is that function, used by both. It lacks only "follows only when there is a page". Folding the answers into the record's dict changes `links_seen`'s signature, the two re-anchored mutations and the docstrings, and prevents nothing more: a caller can still call it late. |
| (b) each step in its own copy | rejected, measured | The generator's output names the root twice (`wrote <root>/features.html`, `not linked, no such page in <root>: ...`); the page's HTML names it 0 times. The first record judged in a copy of the tree is NOT MET: "the line of pages not linked says [('<original root>', ...)]". `refresh_seen` also reads `page["want"]`, the original path. |
| (c) links right after the build, page put back | rejected | The links step overwrites `features.html` and `features.fragment.html` twice and adds three pages (seen in the run below). Putting back is a new write to the shared folder, the thing rounds 1 and 2 were about. |
| (d) the guard | **recommended** | 2 lines, no anchor lost, verified below. |

## 2. The recommendation

**Edit 1, `first_followed`.** Before its `with serve as st:` line, add the two lines below; the docstring gains "A page
that was not built has no links: no server is started."

```python
    if page["rc"] != 0 or not page["html"]:
        return {}
```

**Edit 2, one new case**, after the `dead_links` case (the case ending `["/ok — answered 500"]))`):

```python
    def links_of(page):      # `fetch_w3_links`' two calls, over a page handed in and a server that does not start
        with tempfile.TemporaryDirectory(prefix="w3-links-") as t:
            tree, down = Path(t), lambda: contextlib.nullcontext(Started(0, 1, "no server"))
            for rel, text in ((FEATURES, W3_SECOND_TREE), (BACKLOG, W3_SECOND_BACKLOG)):
                (tree / rel).parent.mkdir(parents=True, exist_ok=True)
                (tree / rel).write_text(text)
            return judged_as(lambda: w3_links_rule(links_seen(page, first_followed(page, down()), None, tree, down(), tree)))
    case("explain wave 3 P5: a first build that failed is NOT MET at the links, by the build, though no server can start; a "
         "page that was built, behind that server, is NOT RUN",
         lambda: [links_of(p)[0] for p in ({"rc": 1, "out": "x", "html": ""}, {"rc": 0, "out": "x", "html": ""},
                                           {"rc": 0, "out": "x", "html": "<p>"})],
         ["NOT MET", "NOT MET", "NOT RUN"])
```

**What I ran** (the script compiled in memory with these edits; no repository file changed). The suite as committed:
368/368. Both edits: 369/369. The case without the guard: red, got `['NOT RUN', 'NOT RUN', 'NOT RUN']`. Both edits plus
the round 2 mutation (links followed late): red, by its own named case. Codex's round 3 comparison as committed: a failed
build behind a dead server is NOT RUN, 1 server entered; with the guard it is NOT MET "first build: no page — rc 1 —
generator failed", 0 servers entered, and a built page behind the dead server stays NOT RUN.

**What each finding becomes.** r1 (page rebuilt): unchanged; the `*_seen` functions take the page, and the two "builds
the page again" mutations guard the call sites. r2 (links followed late): unchanged, guarded by the "only at its last
step" mutation. r3: decided inside `first_followed`, before any server, for the target and the acceptance alike.

**Mutations.** No existing mutation loses its anchor: of the manifest's edits, three land in the functions of this
component outside `accept_wave3`, none in `first_followed`; the six acceptance mutations anchor in `accept_wave3`,
untouched. The guard wants one new mutation (delete the two guard lines, `expect` the new case). Nothing to re-anchor
instead: no existing mutation covers a build guard of `links_seen`, `tray_seen` or `refresh_seen`. So it costs about
31 s of growth against about 5 s spare. If the budget cannot move, land the case without the mutation and say so in
the round document; the case is shown red above. The suite goes 368 to 369; what states the count must follow.

## 3. What each step writes that a later step reads

One REAL acceptance run here (rc 0, 12 s), every file hashed around each step; a stand-in run agrees but for (real only).

| Step | Writes in the tree | Later reader | Can it hide a fault of the first page? |
|---|---|---|---|
| 1 refusal, copy, first build | `docs/features.md`, `features.html`, `features.fragment.html` (real only) | every step | this is the subject; the root is checked empty before it |
| 1 the follow (its server) | `.serve.log`, `.claude/regen-pages.lock` (real only) | none by content | no: neither is a servable page, and the answers are already taken |
| 2 words | `second-tree/` beside the tree; nothing in the tree | none | no |
| 3 tray | `questions.md`, `.serve.log` | step 5's server, which serves the root | **yes, before round 2: a dead link to a file this step adds. Closed: the answers are read in step 1** |
| 4 Refresh | `.serve.log` only (a failure would add `features.html.regen-failed`) | step 5's builds | no |
| 5 links | `features.html` and its fragment rewritten, `backlog-table.html`, its fragment, `goal-tree.html`, `away/` | nothing: it is last | no, and this is why it must stay last |

Three reads are still made late, from the folder and not from the record. None has a writer in an earlier step today:
`features.html` was byte-identical from its build until step 5; `docs/features.md` and `docs/backlog.md` never changed.

- The page the tray is driven on is the file as served at step 3 (`tray_seen`; `body_is_file` is computed, not judged).
- The bytes Refresh must leave alone are read at step 4 (`refresh_seen`: `before = at.read_bytes()`).
- The nodes and due rows the first page is judged against are read at step 5 (`links_seen`).

## 4. What would show this wrong

One of the three late reads gaining a writer in an earlier step: then the record must carry that fact too, and shape (a)
is owed in full. Or the server creating a servable file in the page root on start or on a GET, which no ordering removes.
Or a fourth round with a finding caused by the guard itself.

## Not checked

The new case repeats `fetch_w3_links`' two calls and does not call it, so a reordering inside it is seen only by a real
run. The table is one run on macOS; a failing Refresh and a failing tray were not observed. `fetch_w3_tray` and
`fetch_w3_refresh` under a failed build with a dead server were read (both check the build first), not run. No mutation
sweep, no `--wave 3 --run`, no gates before a push, no growth-row arithmetic, no count documents. The round 3 loosening
answer `315b11ea24c0` (wave 2's injected port finder) is outside this component.
