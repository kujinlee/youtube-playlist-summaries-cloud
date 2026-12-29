Reviewed head: 4e7b066d67c6d9545e55e258928f0481a0ead199

## Findings

### CL-1 — MAJOR — two new sentences say untracked files are refused, and they are not
- **Where:** `scripts/ask_answerer.py:530-531` (the prompt: "Files the repository does not track, `.git` and most of `.claude` are refused") and `.agents/skills/shared/explainer-delivery.md:556-557` ("the served folder and what the repository tracks").
- **Input:** an untracked file inside a folder that HEAD tracks, here `docs/loose.txt` in a throwaway repository.
- **What happens:** the rule is `Read(//<repo>/docs/**)`, the whole folder, so the file is read. RUN with the delivered argv: `READ docs/loose.txt | MARK untracked-in-tracked-folder`; the untracked `loose-top.txt` at the top was refused. In the real main checkout this covers, by name, 13 untracked files in `docs/memory/`, `docs/explainers/.remember/`, `supabase/.branches/` and `scripts/__pycache__/`.
- **Also:** the prompt does not say that `.env*` names are refused although `.env.local.example` and `.env.test.local.example` are tracked.
- **Why it matters:** the shared document tells a person that an untracked file under `docs/` is out of reach, which is the belief that leaves a secret there. The prompt tells the model a readable file is refused, so it may say so to the reader without trying. Backlog row 1116 states the bound correctly; these two places contradict it.
- **Fix:** prompt: "Untracked files and folders at the top of the repository, secret file names such as `.env*`, `.git` and most of `.claude` are refused; say so if the answer needed one." Shared document: "the served folder, and every folder and file at the top of the last commit, with any untracked file inside those folders; never a `.env*`, `*.pem` or `*.key` file, `.git` or most of `.claude`".

### CL-2 — MINOR — a pattern character in the repository's own path widens the allow list, or empties it
- **Where:** `scripts/ask_answerer.py:415`, `readable`: `facts['repo']` goes into the pattern unfiltered.
- **Input:** a repository at `W/r*p` with a folder `W/rXp/docs/` beside it.
- **What happens:** RUN: `READ W/rXp/docs/sib.txt | MARK sibling-repo`, a file outside the repository, which is what row 1116's "Fails if" names. With the repository at `W/my [a] (x) repo`, RUN: every repository file was refused, tracked ones too, and only the served folder was read. That direction is safe, and the page says how many reads were refused. The refused names held in both runs.
- **Bound:** the path must hold a `*` (`?` and `[..]` are likely the same, not run). This machine's path holds none, so nothing here is exposed.
- **Fix:** in `readable`, return `()` when `re.search(r"[*?\[\]\\!()]", str(facts["repo"]))`, with a case for `/r*p`, and say in the docstring that such a repository gets the served folder only.

### CL-3 — MINOR — an entry name ending in a space is trimmed, so a different name is allowed
- **Where:** `scripts/ask_answerer.py:568`, `git()` returns `r.stdout.strip()`; `repo_facts` parses the `ls-tree` output from it.
- **Input:** the last entry at the top of HEAD is a file named `zlast ` (trailing space).
- **What happens:** RUN: `tree` is `['zlast']` and the allowed path ends in `/zlast`, a name HEAD does not hold. `readable`'s "a strange name narrows the list and never widens it" is false for it. No such name exists in this repository.
- **Fix:** use `r.stdout.rstrip("\n")`, and add such a name to the `tops` fixture.

## Held

Six starts of the real `claude` 2.1.358 (haiku, budget 0.75 USD or less, made-up files only).
Run 1, the whole `answer_one` through a linked served folder: answered; the model read the page by its real path and declined the rest by its own judgement, so it says nothing about the rules.
Runs 2 to 5 used `run_headless` with the delivered argv and my own prompt. Run 6 was a malformed `--settings` value.

1. **Secret files of the real checkout (names only).** `.env.local`, `.env.supabase.local`, `.env.test.local`, `.serve.7391.token` and all of `supabase/.temp/` (with `start-secrets`, `pooler-url`) fall under a refused name. `.claude/settings.local.json` and its backups, `.remember/`, `logs/`, `playwright/.auth/`, `clone/`, `scratchpad/` and `out*.txt` fall under no allowed pattern. I found no untracked or ignored file, by name, that looks like a secret and is still readable. `docs/prod.env` would be readable (RUN), but no file is named that way here.
2. **What the rules mean (run 2).** Refused: `.env.local`, `docs/.ENV.LOCAL`, `docs/k.PEM`, `.git/config`, the server token, `.claude/settings.local.json`, a file outside. Links in `docs/` to an outside file, to `.claude/settings.local.json`, to `.env.local` and to the `.temp` folder: all refused, and so was a link in the served folder to an outside file. Deny beats allow (`docs/k.PEM` is under `docs/**`). The run started in permission mode `default` from a session in bypass mode. No managed settings folder exists on this machine.
3. **Attachments (run 3).** With `CLAUDE_CODE_DISABLE_ATTACHMENTS=0` in the parent's environment, two `@path` words attached nothing seen: the model had to call Read, and the outside file was refused.
4. **The job still works.** Read in run 2: an untracked page fragment by its real path, a file under `.ask/tmp/` (where a fetched page goes), tracked docs, `lib/`, `README.md`, `.claude/inflight.jsonl`. A page named through the link was refused, so the new `resolve()` is needed. Nothing else in `answer_one` used the old working folder.
5. **Names at the top.** `a file`, `b[1]`, `c*` and a non-ASCII name are left out.
6. **Failure is seen.** A malformed settings value exits 1 with a message, which `parse_result` turns into a failed question. With no git, `tree` is `[]`, the stamp says commit `unknown`, and refused reads are counted on the page.
7. **Self-test and mutations.** `python3 scripts/ask_answerer.py --self-test`: 142/142, exit 0. I applied the 13 new mutations and the re-aimed one, each in a scratch copy: all 14 exit 1, and the only red case is the one each names. The guard against the real `claude` is unchanged. `check-plan-code.py --anchors .`, `check-fixture-variation.py` and `check-docs.py` pass.
8. **Other headless starts (not defects of this diff).** `scripts/codex-review.py:1419` runs `codex exec` with `danger-full-access` over the checkout it stands in, so it can read every secret file there; its prompt comes from a session, not a page reader. `scripts/recall-llm.py:924` runs `claude -p` with no `--tools` limit and the user's own settings, in an empty temporary folder. `scripts/transcript_browser.py:454` gives no tool at all.

## Not checked

- The CLI's built-in reads outside any rule (its own memory and tool-result folders under the home folder): the run limit was spent, and that folder is out of bounds for this review.
- A managed setting that widens the list: none exists here. Environment variables other than the attachment switch were only inherited, not tried one by one.
- A CLI version that drops one rule as invalid and keeps the rest; only malformed JSON was tried.
- Row 1116's counts from the builder's own runs (24 paths, 17 refused, 20 refusals): not repeated as stated.
- No content of a real secret file was opened, so "no secret under an ordinary name" rests on names.

VERDICT: NOT CONVERGED
