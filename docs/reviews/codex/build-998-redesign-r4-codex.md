<!-- codex-review: model=gpt-6.1-terra -->

## Findings

**CX4-1 — MAJOR — [scripts/check-inventory.py:919](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-998-owner-stop/scripts/check-inventory.py:919)**  
Exact input: two valid fixture trees with phase-1 IDs `{"a", "b, c", "d"}` and `{"a, b", "c", "d"}`, respectively, with all three rows at 9x. Both stop with rc 3 and print the identical line:

`This checkpoint is 3 phase-1 rows: a, b, c, d; 3 at >= 3x: a, b, c, d. An ask for this stop lists both sets.`

The line should distinguish the sets so an answer can be matched to the checkpoint. The fold caused this: IDs are joined without escaping, although commas are accepted in IDs. Print each set in an unambiguous encoding, such as a JSON array. The new docstring claim that no input value is printed except through `_show` is also false for this line.

**CX4-2 — MINOR — [scripts/check-inventory.py:852](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-998-owner-stop/scripts/check-inventory.py:852)**  
Exact input: `main(["--root", "--render"])`, with no directory named `--render`. `--render` is consumed as the root value, but the load error goes to stderr. It should go to stdout because rendering was not enabled. The fold caused this by selecting the stream through raw membership in `argv`. Select it using the parsed arguments, while retaining a defined stream for errors encountered during parsing.

**CX4-3 — MINOR — [scripts/check-inventory.py:851](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-998-owner-stop/scripts/check-inventory.py:851)**  
Exact input: call `main(bad())`, where `bad` is a generator that raises `ValueError` before yielding. At `4fde201ba`, `main` catches the exception, prints `INTERNAL ERROR`, and returns 2. The fold moves `list(argv)` outside the exception net, so the exception escapes instead. This also makes the docstring’s claim that unexpected exceptions return 2 false for argument conversion. Move argument conversion inside the net.

## Held

The self-test ran in a temporary copy and passed **386/386**. All seven new mutations were applied individually; each made its named case fail exactly once. The older crossed-line case was inspected, but its behavior was not independently mutation-tested in this review. The full mutation suite was not run.

The repeated argument shape `main(["--root", "--render", "--render"])` selected stderr, consistent with the second occurrence enabling rendering. The checks above found an exception-net regression, but did not establish that ordinary CLI exit codes changed on the same tree.

## Loosening answers
LOOSENING-CHECK d350ba689717: not a loosening
LOOSENING-CHECK 7a04cf604535: not a loosening
LOOSENING-CHECK cca3d065b937: not a loosening
LOOSENING-CHECK d44f727b0c51: not a loosening
LOOSENING-CHECK e764398bf8bb: not a loosening
LOOSENING-CHECK 098e8e733e5e: not a loosening
VERDICT: NOT CONVERGED
