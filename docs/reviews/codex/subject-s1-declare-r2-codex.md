<!-- codex-review: model=gpt-6.1-terra -->

## Findings

- **R2-CX-M1 — A FIFO can hang the entire subject-page read.** [scripts/page_markup.py:1041](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/subject-s1-declare/scripts/page_markup.py:1041) now skips directories but opens other non-regular files. If an explainers directory contains a FIFO named `pending.html` with no writer, `read_bytes()` blocks indefinitely, preventing all pages and notes from being returned. Reproduced with a temporary FIFO: the call was still blocked after one second. Restore a regular-file check while explicitly allowing symlinks through for the unreadable-link note; reject or note other special files before opening them.

The requested self-tests passed: `page_markup` 307/307 and `brief-compose` 338/338; both count checks passed. The fold’s named assertions and mutation anchors match their intended cases, and the pins are 135 and 201. A socket and a symlink loop produced unreadable notes in the local check; a symlink to a directory is skipped. Large regular files remain read in full, as before the fold.

## Loosening answers
LOOSENING-CHECK f3ddb3c99fd6: not a loosening
LOOSENING-CHECK 1701785769bb: not a loosening
VERDICT: NOT CONVERGED
