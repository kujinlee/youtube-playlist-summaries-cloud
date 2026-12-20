<!-- codex-review: model=gpt-6.1-terra -->

## Checked

- `git rev-parse HEAD` → `0fa813123ada4d73ffa95742979a821609e5b7a3`. Reviewed the Task 9 and Task 10 plan text, the reader provisions in the spec, and the requested prior reviews.
- `python3 scripts/{check-anchors,check-group-claims,gen-goals-page}.py --self-test` → 38/38, 47/47, and 117/117 passed. `python3 scripts/check-explain-waves.py --self-test` → 244/244 passed.
- `python3 scripts/check-explain-waves.py --wave 2 --run` → rc 1, 8 MET and 5 NOT MET. The three data guards and the two-input missing-key target were MET.
- Real-data calls to the three readers → anchors rc 0; group claims rc 0 with six groups; goals parsed one root and six dependencies. I did not independently repeat the full before/after band comparison from round 2.
- Temporary-file probes for missing keys, wrong container types, wrong dependency arity, non-JSON, a directory, and a missing file → each reader refused invalid inputs it owns. Empty `roots` and `depends` objects were accepted; empty `groups` was refused. A separate escaped-surrogate probe produced the finding below.
- In a `git archive` copy with `ROOTS`, `DEPENDS`, and `GROUPS` removed, `check-plan-code.py --mutate . --only <reader>` → anchors 17/17 killed and attributed, group claims 14/14, goals 51/51. Inspection of the widened exception handlers found no case that passes merely because an exception is swallowed. The Task 10 amendment identifies the three old-location mutations; I found no spec-text change.
- `python3 scripts/check-plan-code.py --anchors .` → all 9,643 anchors resolve. The post-removal mutation runs killed the new reader mutations through their named cases.
- Applied the `W2_CUT_F_PRIME` mutation in a scratch copy and ran the wave self-test → its named W-5 case failed. The scratch copy lacked other fixtures, so unrelated cases also failed; this was not a clean full-suite mutation run.
- `python3 scripts/check-sweep-growth.py --base explain-w2-t8` → 31.0 seconds growth, 32 seconds allowance; `--base origin/master` → 341.8 seconds growth, 344 seconds allowance. Both passed.
- Inspected the behaviour-9 scans, W-5 change, and `sys.argv[:1]` helper change. The new goals scan covers the tested attribute and `gen.read_text` forms; indirect constructions remain outside that textual scan. I did not independently rerun the three decoy mutants or a shipping-sets self-load mutation in this round.

## Findings

**LOW — escaped surrogate in a root key causes a traceback** — [check-anchors.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w2-t9/scripts/check-anchors.py:688). With a data file containing `{"roots":{"\ud800":{}},"depends":{}}`, `read_data` accepts the JSON and G3 constructs a finding, but printing it raises `UnicodeEncodeError` instead of producing a clean refusal. I verified this by directing `DATA` to a temporary file and calling `main()`. This was introduced by the reader migration, not by the round-2 fold.

## Loosening answers
LOOSENING-CHECK b1c16995751e: finding: a stale ROOTS literal in the generator is no longer judged when the data file is current
LOOSENING-CHECK 3f5c61496a9a: finding: a stale DEPENDS root in the generator is no longer judged when the data file is current
LOOSENING-CHECK 312fb7bc294c: not a loosening
LOOSENING-CHECK 5ec2341bac7e: finding: a missing generator no longer prevents the anchors check from passing
LOOSENING-CHECK 7bb7e27c1958: finding: a missing generator no longer prevents the anchors check from passing
LOOSENING-CHECK f783f70a8ef6: finding: a missing generator no longer prevents the anchors check from passing
LOOSENING-CHECK 7048a7da2d98: finding: a missing generator no longer prevents the anchors check from passing
LOOSENING-CHECK 9104ee29472e: finding: stale generator ROOTS and DEPENDS literals are no longer judged when the data file is current
LOOSENING-CHECK 2858d2aa1d5d: finding: a missing generator GROUPS literal no longer prevents the group check from passing
LOOSENING-CHECK 7f1806d39239: not a loosening
LOOSENING-CHECK 067631180d39: not a loosening
LOOSENING-CHECK 34b3f326750b: not a loosening
LOOSENING-CHECK 3ffa5d8b55cd: not a loosening
LOOSENING-CHECK 58f293218d49: not a loosening
LOOSENING-CHECK 60e25a2f09e3: finding: a missing generator GROUPS literal no longer prevents the group check from passing
LOOSENING-CHECK a9dfa9aa68d2: not a loosening
LOOSENING-CHECK c5f5d65cf6d9: not a loosening
LOOSENING-CHECK 6ec0c5d7e752: finding: a missing generator GROUPS literal no longer prevents the group check from passing
LOOSENING-CHECK 7a86e578bae1: not a loosening
LOOSENING-CHECK 2d719cac2686: finding: a missing generator GROUPS literal no longer prevents the group check from passing
LOOSENING-CHECK ae23a47a618f: finding: an empty generator GROUPS literal no longer prevents the group check from passing when the data file has groups
LOOSENING-CHECK 06eaeada174d: not a loosening
LOOSENING-CHECK 980d4acc0705: not a loosening
LOOSENING-CHECK 78ec327b097c: not a loosening
LOOSENING-CHECK fba86a06e8d2: not a loosening
LOOSENING-CHECK 09d0115a7ed4: not a loosening
LOOSENING-CHECK e057b7b96fff: finding: stale generator ROOTS and DEPENDS literals no longer determine the goals bands when the data file is current
LOOSENING-CHECK 0aac4bd9ff70: not a loosening
LOOSENING-CHECK d99731cbfc22: not a loosening
LOOSENING-CHECK b59eb9765e06: not a loosening
VERDICT: CONVERGED
