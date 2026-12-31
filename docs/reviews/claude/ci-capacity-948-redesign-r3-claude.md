Reviewed head: fc9c5ece9033fe0213ab85429fdee1d6dc155eb6

Round 3, Claude half. Every command below was only TEXT given to the script, in a scratch clone with a scratch HOME, a stub
`gh`, and a `git` whose `fetch` and `push` do nothing. "Old" is `0049b1342`, "new" is HEAD.

## Findings

None: no Blocker, no Major, no Minor.

## Held

**A. The four sentences are true.** Each was run against `hook` at HEAD.

| Sentence | What was run | Result |
|---|---|---|
| "Every answer is `_answer_of`'s" | calls of `_answer_of` counted | one call for a read, a start, a start with the override and unread JSON; none for another tool or a text without a trigger, where nothing is printed |
| "on the main thread, `_alarm_bounded`" | a `gh` that takes 3 s, limit 0.5 s | main thread: refused after 0.5 s; another thread: refused after 3.1 s, by the failed read and not by the limit |
| the bound on the loose scan | `_parsed_starts` made to crash, and unread JSON | an override beside a trigger (`gh pr create`, `gh pr view 7`, `echo "git push"`) admits the whole; before `ls` it is refused when the text parses, and admitted when it does not (an open quote) or when the JSON is unread |
| "a refusal that meets a reservation left by this one names it" | a ring just after `_save`, then three more commands | the same push, a `gh pr create`, and a push with a second heavy run in flight: each refusal names the reservation and its `--release`; a refusal because `gh` is down does not meet it and does not name it |

Note on the third, no defect: its last clause belongs to "where the starts cannot be listed". A text with an open quote and
no crash IS listed, as one unread start, so `ALLOW_CI_OVER_CAPACITY=1 ls; git push origin feat; echo 'open` is refused.
The sentence says nothing else, and the difference is to the safe side.

I found no contradiction with the rest of the docstring or the module's bounds.

**B. No start that was refused passes now.** 165 commands: 100 as the real hook process, and 65 more start forms through
the script's own reading of starts. All but one of the starts are refused by both versions while a heavy run is in flight.
The one is a `python3 - <<'EOF'` body holding `['git','push',…]`: it spells no trigger and passes in both.
The answers that changed, all from refused to let through, and all reads:

| Command (shortened) | Old | New |
|---|---|---|
| `for n in 829 830 831; do echo "== $n"; gh pr view $n --json … --jq …; done` | refused | passes |
| `for n in 829 830; do gh pr view "$n" --json … -q …; done \| sort` | refused | passes |
| `gh api repos/o/r/pulls/832/files --paginate --jq … \| sort \| uniq -c` | refused | passes |
| `gh api -X GET repos/o/r/actions/runs -f status=in_progress … --jq …` | refused | passes |
| `gh api --method GET search/issues -f q=… --jq .total_count` | refused | passes |
| `gh run view 555 --json jobs --jq … > <scratch>/fails.txt; wc -l <scratch>/fails.txt` | refused | passes |
| `S=<scratch>; gh pr view 832 --json body -q .body > $S/body.txt; head -40 $S/body.txt` | refused | passes |
| `i=0; while [ $i -lt 9 ]; do gh run view 555 --json status -q .status; sleep 20; done` | refused | passes |
| `grep -n "git push" .claude/hooks/*.sh \| sed -n 1,20p` | refused | passes |
| `sed -n '1,40p' docs/dev-process.md; grep -c 'gh workflow run' docs/dev-process.md` | refused | passes |
| `gh pr diff 832 --name-only \| grep '^scripts/' \| sort -u` | refused | passes |
| `gh pr view 832 -R o/r --json state` | refused | passes |
| `mkdir -p <scratch> && cat > <scratch>/prompt-x.txt <<'EOF'` (names `gh pr create`) `; wc -l …` | refused | passes |
| `n=832; gh pr view $n …; gh pr checks $n \| awk … \| sort \| uniq -c` | refused | passes |
| `x=$(gh pr view 832 --json state -q .state); [ "$x" = MERGED ] && echo yes` | refused | passes |

- Real commands of this project: 24,619 distinct ones from its 400 newest transcript files, 1,473 of them with a trigger.
  1,114 are refused by both versions, 50 pass only now, none is newly refused, none crashes. A second reader (quotes and
  heredoc bodies taken out, then a search for a start or an interpreter) flagged 5 of the 50. A check of their structure
  found no start at a command position and no interpreter in them: four hold a file name ending in `.sh`, one a substitution.
- With the pushed branch's OWN run in flight, 177 commands, the 165 and 12 pushes behind the words that are new here
  (`seq`, `mkdir`, `sort`, `sed`, `tr`, `n=7`, …): no start is answered differently.

**C. With nothing in flight** the 100 real-process commands get the same answer and leave the same number of
reservations in both versions. No read leaves one. Seen, and the same in both versions, so no finding on this branch:
`git push origin feat && gh pr checks 7` is refused even then, because the read beside the push counts as a second start
and meets the reservation of the push.

**D. Time.** The slowest of the 100 as a real process (`.claude/hooks/ci-capacity.sh`, JSON on stdin) took 1.4 s, a read
0.4 to 0.5 s. The slowest real command took 0.36 s to read.

**Checks.** `check-plan-code.py --anchors .`: each anchor resolves once and the counts equal their pins. Self-test part
`t5a`: 61/61.

## Not checked

- The other parts of the self-test, and the mutations; only words changed since round 2.
- The 65 further start forms and the transcript commands as a real process: they were read in process.
- For the transcript commands the scratch clone stands for this repository, and the working directory is its top.
- What a real `gh`, GitHub or the harness does with an answer.

VERDICT: CONVERGED
