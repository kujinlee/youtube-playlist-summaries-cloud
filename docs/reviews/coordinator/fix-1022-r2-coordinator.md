# Round 2 — `fix-1022` — coordinator — ⟳ NOT CONVERGED (Codex half); ACCRETE, an executable target counts

REVIEW GAP: claude — alternation

```yaml
round: 2
fixes_nontrivial: true
subject: fix-1022
halves:
  codex: ran
  claude: skipped
findings:
  - {id: R2-1, severity: Major, aim: deliverable, fix_induced: true, component: write-target-rule, disposition: fixed}
```

Codex half on head `721e6b92c` (`docs/reviews/codex/fix-1022-r2-codex.md`).

**Held:** self-test 1064/1064; anchors; each of the 14 branch mutations names one existing case; 2 hand-kills;
TOCTOU, case, symlink and process-substitution probes produced nothing; the reverse probe (a relative `notes.txt`)
counts on both master and the branch.

**R2-1 — an existing EXECUTABLE scratch file.** `cat > /tmp/x.txt <<'EOF'` / `git push origin HEAD` / `EOF` onto a
`/tmp/x.txt` that is already `chmod +x`: master counted, the branch reads it as data; `>` keeps the mode, so a later
`/tmp/x.txt` runs the push (verified with a stub `git`). Codex rated it BLOCKER; **recorded as MAJOR**: the second
command (running the file) carries no start word and is unseen on master too, as is the same file written with the
Write tool — the hook judges one command, and multi-step indirection was never within its reach. What the branch
adds is that the WRITE step, which master happened to catch, is now data. **Fix-induced** (the round 1 allow-list
checked the suffix, not the mode).

**Route:** a write is data only if the target does not exist, or exists as a regular file with NO execute bit
(`st_mode & 0o111 == 0`) — the existing-file check already present gains the mode test. The bound is written into the
hook's docstring: the hook judges ONE command; a file made by one command and run by a later one is not seen (on
master either). A case for the executable target (red first) and one mutation.
