Reviewed head: 4a1dbdcf47b1bffbd1e28f7fcd24d5dbb24b3104

# backlog #851, round 1, Claude half: the answerer's refusal of a page its generator rebuilds

Branch `fix-851-ask-recompose`, base 2734ac8d, head 4a1dbdcf. Mandate: refute. Scratch: `/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/scratchpad/r851cl/`.

## What I drove end to end (question 1)

I drove the real served path, not the suite. `e2e/e2e.py` in scratch does this:

1. It builds a served folder in scratch from the REAL `~/explainers/goal-tree.html` and `goal-tree.fragment.html` (28.9 MB each). The branch's mark goes in right after `</title>`, where `page_fragment` puts it (`scripts/goal-tree.py:4380`).
2. It starts `scripts/explainer-serve.py` from this worktree on an ephemeral port, with `EXPLAINER_SERVE_ROOT` set to that folder.
3. It runs `ask_answerer.py --once` once as a baseline. Then it POSTs `/questions` with `doc: /goal-tree`.
4. It runs `ask_answerer.py --once` again with `ASK_ANSWERER_CLAUDE` set to a stub binary. The stub prints a success `result` JSON.
5. It GETs `/goal-tree`. Then it rewrites both files from the generator's sources (a stand-in for the Refresh, with a new `BUILD-2` tag) and GETs the page again.

The servers were stopped by pid after each run, and I confirmed each one was gone.

| run | answerer time | ledger `written` | panel before the Refresh | after the Refresh |
|---|---|---|---|---|
| branch (marked) | **1.1 s** | `false`, with the reason "goal-tree.html is rebuilt by goal-tree.py on every Refresh…" | the answer in full, with that reason | `BUILD-2` is served AND the answer is in the panel |
| control (the same page with NO mark, so pre-fix behaviour) | **112.1 s** (against `compose_with_brief_compose`'s 120 s) | `true`, `at the end of the page` | the answer | the answer is still in the panel, under "this copy of the page is not the one the answer was written into" |

So "the answer survives a Refresh" is TRUE on the branch through the real server and the real answerer. Two things are untested: the model call (stubbed) and the Refresh itself (simulated by rewriting the files). I did not run a real `POST /regenerate`, because that runs `regen-pages.py`'s fresh origin/master clone.

The control also matters for question 3. The recompose the fix removes measured **112.1 s today**, not the row's 75.4 s. That is 93% of its bound, so the fix arrived close to the overrun the row predicted.

## Question 3: is anything else still composing the whole fragment on an Ask?

No. `write_into_page` returns at `scripts/ask_answerer.py:714-718` before `insert_answer` and before the composer call. The suite case counts composer calls (`[]`), and the e2e run took 1.1 s. After the answer, the server's `/_rev` changes, and the reload is a GET that appends `panel_html`; no compose happens there. One related cost remains, and it is not a compose. `page_source` (`scripts/ask_answerer.py:767-774`) still hands the model the 28.9 MB fragment path to Read. That existed before this branch and is outside #851. It is noted here, not graded.

## Question 2: false refusals

An answer cannot forge the mark. `render_answer` and `answer_block` escape it. My probe put the mark both inside backticks and in a fenced block of a reply, and in the question text: `regenerated_by` returned `''` on all of them. A raw HTML comment cannot come from a reader or the model. The only way one gets in is a fragment that carries it raw. See R1-CL-L2.

## Question 4: mutations, applied by hand on scratch copies

| mutation | red cases | named case red |
|---|---|---|
| ask_answerer: the refusal removed (`gen = ""`) | 1: the #851 drive case | yes |
| ask_answerer: `regenerated_by` returns `""` | 2: the drive case AND the mark/parse case | yes (the named one is the parse case; the drive case also dies, which is expected, since it depends on the parse) |
| ask_answerer: the bare-name check off (`if False:`) | 1: the mark/parse case | yes |
| goal-tree: the mark removed from `page_fragment` | 1 of 736: the #851 fragment-and-page case | yes (run on a `git archive HEAD` copy, because a `scripts/`-only copy cannot run the suite) |

Every new clause of the fix has a mutation that kills it. No un-mutated clause carries behaviour: the rest are the reason text and the loop placement.

## Findings

### R1-CL-L1 (LOW): the same defect class is left on three other Refresh-rebuilt pages

`regen-pages.py:141-147` registers `backlog-table`, `goals` and `features` beside `goal-tree`. Each one has a `.fragment.html` beside it in `~/explainers` and an Ask tray (`grep -c 'id="qbox"'` = 1 on all four). None carries the mark: `regenerated_by` returns `''` for all three real served fragments. So an Ask on the backlog page still recomposes a 5.9 MB fragment, and I measured that recompose at **23.6 s** (`compose_with_brief_compose` on a scratch copy). It then writes an answer that the next Refresh rebuilds away, and the regen hook rebuilds that page on every `docs/backlog.md` edit. The answer still reaches the reader through the panel (shown by the control run above), so the cost is time and a misleading reason, not a lost answer. The fix is one call to `regenerated_mark(...)` per generator, plus a case for each. The code comment's BOUND at `scripts/ask_answerer.py:681` states this honestly. It belongs in the backlog as a filed class row rather than staying only in that comment.
Command: `python3 -c "import sys,os;sys.path.insert(0,'scripts');import ask_answerer as a;[print(p,repr(a.regenerated_by(open(os.path.expanduser(f'~/explainers/{p}.fragment.html')).read()))) for p in ('backlog-table','goals','features')]"` prints `''` three times.

### R1-CL-L2 (LOW): the mark is matched anywhere in the fragment, not only in the head

`_REGENERATED.search(fragment)` (`scripts/ask_answerer.py:693-696`) scans the whole fragment, so a raw mark in a brief's BODY makes the answerer refuse that page. The page is then told it is "rebuilt by goal-tree.py on every Refresh", which is false. The plausible way in is a brief composed from a copy of the goal-tree fragment, since brief-compose itself prints "re-compose with --content that path". An answer cannot put the mark there (question 2). Anchoring the match to the fragment's head would close this: right after `<title>…</title>`, which is where `page_fragment` always puts it.
Command: `regenerated_by('<title>Brief</title><style></style><h2>How the mark works</h2><!--ask-answerer: regenerated by goal-tree.py--><p>x</p>')` returns `'goal-tree.py'`.

### R1-CL-L3 (LOW): "the next Refresh erased the answer" was not what the reader saw before; the case's survival clauses do not discriminate

The control run (no mark, so pre-fix behaviour) recorded `written: true`. After the simulated Refresh, the panel still showed the answer in full, through `panel_lines`' not-held branch (`scripts/ask_answerer.py:1174-1178`). The backlog row's FAILS IF ("an answer … is gone after the next Refresh") therefore did not fail before the fix either. The pre-fix effect was a misleading reason plus the 75-112 s recompose. The same holds in the suite. Of the new #851 drive case's clauses, `data-ask-id in panel` would pass on the base too, and only `composed == []`, `written`, `where` and `untouched` tell the fix apart. The fix is correct. What is overstated is the written account in the row, the code comment at `scripts/ask_answerer.py:675-680`, and the case name. The row should say that the measured defect was the recompose's cost and the reason the panel gave.

### R1-CL-L4 (LOW): a SESSION's answer on the goal-tree page is still erased by a Refresh, with no trace on the page

`--claim` tells the session to "answer it in the page with data-ask-id" (`scripts/ask_answerer.py:1336`). The panel skips every answer the session gave (`scripts/ask_answerer.py:1167-1168`), and `--answered` records no html. So a session that follows the instruction on `goal-tree.html` writes an answer that the next Refresh removes, and nothing shows it afterwards. This is the one path where an answer is really lost. It existed before this branch and sits outside the row's FAILS IF, which is scoped to the answerer. The mark the branch adds is what `--claim` could read to say "answer this one in chat, the page is rebuilt".

## Gates (run on this worktree, head 4a1dbdcf)

| check | result |
|---|---|
| `python3 scripts/ask_answerer.py --self-test` (3.14.4) | 131/131, rc 0 |
| `/usr/local/bin/python3.12 scripts/ask_answerer.py --self-test` | 131/131, rc 0 |
| `python3 scripts/goal-tree.py --self-test` | 736/736, rc 0 |
| `/usr/local/bin/python3.12 scripts/goal-tree.py --self-test` | 736/736, rc 0 |
| `check-sweep-growth.py --base 2734ac8d` | OK: growth 31.1 s, within the 32 s allowance, rc 0 |
| `check-reference-namespace.py --base 2734ac8d` | OK, rc 0 |
| `check-docs.py` | Documentation integrity OK, rc 0 |
| `check-ratchet-contract.py` | OK, rc 0 |
| `check-selftest-counts.py --only scripts/ask_answerer.py` | 1 of 102 verified, rc 0 |
| manifest anchors | ask_answerer.json 65 edits, 0 not-once; goal-tree.json 712 edits, 0 not-once; the 4 #851 anchors resolve once each |
| 4 new mutations by hand | each kills its named case (table above) |
| e2e served Ask (branch) | 1.1 s, not written, panel shows the answer before and after the Refresh |
| e2e control (no mark) | 112.1 s, written, panel shows the answer after the Refresh |

No BLOCKER, HIGH or MEDIUM finding. The four LOWs are for filing: one is the class (L1), and the others are accuracy (L3) and neighbouring paths (L2, L4).

VERDICT: CONVERGED
