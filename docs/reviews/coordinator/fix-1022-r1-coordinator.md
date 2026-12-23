# Round 1 — `fix-1022` — coordinator — ⟳ NOT CONVERGED (both halves); ACCRETE, the write rule flipped to an allow-list

```yaml
round: 1
fixes_nontrivial: true
subject: fix-1022
halves:
  codex: ran
  claude: ran
findings:
  - {id: CX-1, severity: Major, aim: deliverable, fix_induced: false, component: write-target-rule, disposition: fixed}
  - {id: C1-1, severity: Major, aim: deliverable, fix_induced: false, component: write-target-rule, disposition: fixed}
  - {id: C1-2, severity: Major, aim: deliverable, fix_induced: false, component: write-target-rule, disposition: fixed}
  - {id: C1-3, severity: Low, aim: deliverable, fix_induced: false, component: write-target-rule, disposition: fixed}
```

Both halves on head `de350b820` (Codex `docs/reviews/codex/fix-1022-r1-codex.md`; Claude
`docs/reviews/claude/fix-1022-r1-claude.md`, commit `a8fec1447`).

**Held (both, ~95 probes by the Claude half):** the lexer's safe-implies-literal rule (expansions, braces, globs,
`~+`/`~-`/`~user`, `$'…'`); `source`/`.`/`eval`/`exec 3>`/`>(bash)`/`tee`/`| bash`; `>|`, `&>`, `1<>`;
backslash-newline joins; `cd .`, `cd -`, `CDPATH`, `pushd`; `git -c`, `--template`, `-t`, `--fixup`, `-e` and its
abbreviations; an alias or function defined in the same command; the quoted-heredoc delimiter forms. Self-test
1024/1024; anchors resolve; growth row covered; 3 of 10 mutations hand-killed by the Claude half, the anchors check
by Codex.

**Findings — one root cause, the write-target rule is a DENY-list.** `_runnable_target` names the runnable places
and treats every other path as inert; the filesystem has more runnable places than a list can name.
- **CX-1** — a symlink: `cat > /tmp/link/pre-commit <<'EOF'` where `/tmp/link → .git/hooks`; the text is literal,
  the destination is a hook. Master counted it; the branch returns no start.
- **C1-1** — paths missing from the list: a user-owned `/usr/local/etc/gitconfig` `core.fsmonitor` (git runs it
  through the shell on the next `git status`; the reviewer ran it), `package.json` scripts, Makefile,
  `node_modules/.bin/*`, `*.pth`, `~/.ssh/config` ProxyCommand, LaunchAgents, `.vscode/tasks.json`.
- **C1-2** — "after the write" is decided by text order, but a loop re-runs the earlier segments after the write:
  `for i in 1 2; do git add n.txt; cat >> <gitconfig> <<'EOF' … EOF; done` — the reviewer ran it end to end;
  the marker appeared on iteration 2.
- **C1-3** — `CLAUDE.md`/`AGENTS.md` (instructions an agent will follow): folds into C1-1.

**Route: ACCRETE, by REPLACING the rule rather than extending the list.** A write is data only if ALL hold, else
the command keeps master's reading (counts):
1. the target's real path (`os.path.realpath`, resolving every existing component, under every directory a `cd`
   may reach) lies inside an ALLOW-listed scratch root (the session temp roots: `$TMPDIR`, `~/.claude-tmp`,
   `/tmp`/`/private/tmp`), or is `/dev/null`; an unresolvable path counts;
2. its basename has an inert suffix from a closed list (`.txt .md .log .json .jsonl .csv .out .diff .patch`) and is
   not one of the instruction names (`CLAUDE.md`, `AGENTS.md`);
3. no other segment of the command can create a link, move or copy a file, or change the filesystem shape
   (`ln`, `mv`, `cp`, `install`, `rsync`, `mkdir` with a link …) — i.e. every other segment is from the inert set;
4. no loop (`_LOOPS`) is present when the rule is relied on.
The git-data (`commit`/`add -m/-F`) and quoted-heredoc rules are untouched.
