#!/usr/bin/env python3
"""Back up what a Bash `rm` would delete BEFORE it runs, or refuse the call (backlog #685).

WHY THIS EXISTS. The owner's rule (11-20 09:08, the `no-command-approval-ceremony` memory): before an `rm`, make a
temporary backup instead of asking for approval — asking is ceremony, a backup is a gate. The same day the session ran
11 `rm`s of its own temp files (`../b.tmp`, `../e.txt` under `.claude/worktrees/`) and backed up none, with the rule
in the always-loaded memory index. MEASURED from the session transcript, so it was not a recall failure: each `rm` was
cleanup appended to a longer command and never registered as a delete. A convention catches only what is read; this
hook reads every Bash call.

THE DESIGN: the hook MAKES the backup (it does not ask the agent for one). For each `rm` it can see, every target that
exists is copied — a symlink as the link, a directory whole — to

    $RM_BACKUP_ROOT (default ~/.claude/rm-backups) / <session_id> / <stamp> / <the target's absolute path>

and one line is appended to `<root>/log.jsonl` (the command, the cwd, each target and its copy). Then the call is
allowed. Restoring is a `cp -a` back from that tree. Backups older than KEEP_DAYS are pruned on each run.

THE DECISION, for a PreToolUse payload (the first that applies wins):

    allow        the tool is not Bash, or the command has no `rm` in a command position
    NOT CHECKED  the payload or command cannot be read (stderr, exit 1: allowed, and said)
    deny         an `rm` whose targets the hook cannot SEE: `xargs rm`, `xargs find … -delete`, `-exec rm`,
                 `find -delete`, `find -L`, a target holding `$(`, a backtick, a brace list or a variable with no known value, a RELATIVE target after a
                 `cd` the hook cannot follow (a `$(mktemp …)` value is unknown: r2 S21); and a command substitution the lexer cannot split (an unquoted heredoc body, a
                 double-quoted string) whose text holds an `rm` word; a command NAME that is a glob or brace list
                 that may expand to `rm`/`find`/`xargs` (`/bin/r? v`, `{rm,v}`); after `eval`/`source`/`.`, any
                 relative or variable target; a target holding `[` at all — a bracket name or set, quoted, escaped
                 or bare (r7: the lexer drops quotes, so no reading of bash's matching is safe; backlog #686)
    deny         the targets total more than MAX_BYTES or MAX_FILES (too large to copy on every call)
    deny         a copy failed (the `rm` must not run without its backup)
    allow        every visible target is backed up, needs none (missing, inside this session's own scratch
                 folder or the backup root), and the copies are logged

THE SCRATCH FOLDER (backlog #1051; the owner's yes, 2026-12-25): a delete inside THIS session's own scratch folder
makes no backup and has no size limit. Everything outside it is protected, another session's scratch folder and this
one's parent folders included. `in_scratch` is the one place that decides. The folder is

    $CLAUDE_CODE_TMPDIR / claude-<uid> / s / <number> / scratchpad
    $CLAUDE_CODE_TMPDIR / claude-<uid> / <project> / <session_id> / scratchpad      (the form before December 2026)

where <number> is the first 8 bytes of sha256(session_id), modulo 10^12, as 12 digits. MEASURED 2026-12-25, not
documented by Claude Code: it holds for 5 of 5 sessions' transcripts, and for all 884 scratch deletes in this hook's
log. `session_id` is the payload's and $CLAUDE_CODE_TMPDIR is the HOOK process's, so nothing written in the command
changes either. If one is missing or malformed, or Claude Code changes the number, nothing is exempt: the safe side.

A REFUSAL IS THE ANSWER TO A SHAPE THE HOOK CANNOT READ (Phase 6, 2026-11-20): it is the safe side, and it is how a
thrash on re-deriving bash's behaviour ends — `xargs rm`, brace lists, opaque variables and bracket targets alike.

A `find` in that folder or in the backup root is exempt only when it is PLAIN (`_plain_find`): every start path is
written out, absolute, with no variable, glob or brace; it follows no links; it deletes with `-delete` or `-exec rm [options] {}`, runs no other
command and writes no file. A relative start is never exempt, nor is `$PWD` or a variable set from it: both need the
shell's directory, and what the hook makes of a `cd` can be wrong (`set -P`, `CDPATH`, `env -C`, a `cd` that fails;
CL-1). Any other `find` that has `-delete`, or an `rm` as a word of its own, is refused. At the older form of the folder
(`<project>/<session>/scratchpad`) that refusal is new, on purpose: before this exemption any `find` there was allowed. An output file is refused inside the folder too, because `>` follows a link
that `rm` does not (docs/reviews/coordinator/architecture-review-2026-12-25-scratch-delete.md). A `find` anywhere whose
`-exec` starts a shell on text holding an `rm` or a `-delete` is refused (`-exec sh -c 'rm x' \\;`, backlog #1068);
no shell is looked for where `-exec` or `xargs [options]` is followed at once by a program that never runs its arguments
(`-exec grep -e sh -e 'rm x' {} \\;`) and the hook is certain of that program and of where its words end.

WHAT IS READ. Heredoc bodies are removed first (their text is data, not commands). The rest is split into words by
`shlex` with the shell operators as punctuation; a word is in a COMMAND POSITION at the start and after `;`, `&`,
`&&`, `|`, `||`, `(`, a newline, or `then`/`do`/`else`/`{`. Leading `NAME=value` words are skipped (and remembered:
a later `$NAME` expands to it — but not past the subshell or pipeline part that set it). `$'…'` is decoded as bash
decodes it, and a backtick substitution is read as the `$(…)` it is. `\\rm` and `/bin/rm` count. Any command NOT in
NOT_RUNNERS (`echo`, `grep`, `git`, …) is read as a possible runner: a later standalone `rm` word in it starts an
`rm` call (`sudo -u root rm x`, `timeout 5 rm x`) — too wide costs an extra backup. `git rm` is not an `rm` (git
holds a tracked file). The working directory starts at the payload's `cwd` (so does `$PWD`) and
follows a top-level `cd <literal>`, moving `$PWD`/`$OLDPWD`; any other `cd` (inside `(…)` or a compound, `cd -`, after
`||`, unresolvable) makes it UNKNOWN. A `cd` into a directory that does not exist now, or after a command in its own
`&&` chain, is followed only to the end of that chain (r2 R2-4). A relative `cd` is not followed when `CDPATH` is set or
named, and an `rm` that `env -C` or `sudo -D` runs has an UNKNOWN directory (backlog #1068). VARIABLES ARE READ ONLY IN A COMMAND THAT SETS
THEM BY PLAIN `NAME=value` WORDS (r3): if anything else that can set one appears anywhere — `let`, `read`, `declare`
and the other OPAQUE_WORDS, `eval`/`source`/`.` as a command, `printf -v`/`wait -p`/`compgen -V`, a `$`-built command
name, `((…))`, `$[…]`, `[[…]]`, `IFS`, `X+=`, `X[i]=`, a `${…}` holding `=`, a computed subscript or `:offset`, or a
non-default IFS in the environment — every `$`, `${…}` and `~` in an `rm` target is refused (use a literal path). A
name given to `for`/`select`/`unset` is unknown for the whole command; other variables stay read (r3 replay).
A plain assignment under a guard that may not run is UNKNOWN unless the variable already held that value (r2 S20). A `)`
is a `case` pattern only after `case W in` or `;;`/`;&`/`;;&` (r2 S16). Targets are expanded for `~`,
`$VAR`/`${VAR}`, `${V:-x}`/`${V-x}` (assigned earlier in the command, else the hook's environment) and
`*`/`?` globs, each target also kept as the literal name (bash passes an unmatched glob through); a variable's value holding blanks is backed up whole AND word by word (the quotes are gone). A glob matching
nothing, like a missing file, needs no backup. `T=$(mktemp …)` is UNKNOWN — no exemption, it is a taint the hook cannot track
(r2 S13/S14/R2-5/S17/S21) — except `T=$(mktemp [-d] <this session's scratch folder, literal>/x.XXXX)`, which is the glob of the names it
can make, inside the scratchpad, so needs no backup: make temp dirs there.

⚠ BOUNDS, stated: an `rm` the shell builds at run time is not seen and not backed up — inside a quoted string
(`trap 'rm -f "$T"' EXIT`, `bash -c "rm x"`, `eval`), in a script file the command runs, or by another language
(`python -c 'os.remove(…)'`). `unlink` and `rmdir` are not gated (`rmdir` removes only an empty directory). A heredoc
whose delimiter is not on a line of its own takes the rest of the command as its body, as bash does: at worst an extra
backup or a refusal, never a missed `rm` in real command text. A command NAME from an unknown variable (`$X v`) is
not seen, nor is a glob word found after a runner's options (`timeout 5 /bin/r? v`). Containment in an exempt place is
judged on the ENTRY `rm` removes (its last link not followed), as the disk is BEFORE the command runs. The environment is the HOOK's, not the shell's after
earlier commands ran (a `source` is not followed). After `set -P`, or a `cd` run by a command name from an unknown
variable, a relative `rm` target is looked for in the directory the hook believes in, which can be the wrong one; so it is
after `env -C $(…)` with no quotes, which ends the command at the bracket, and after `sudo -i`, which starts in the other
user's home folder (backlog #1068). What a `find` or an `xargs` runs is read for the shells in SHELLS only: another shell, a
shell whose name is a variable or comes from the input of an `xargs -I`, `su -c` and `env -S` are not seen. A `find` is not read past a `$(…)` that holds a `case`.

EXIT CODES: `--hook` 0 = allowed (silent) or denied (the decision on stdout as JSON) · 1 = NOT CHECKED (allowed,
said on stderr). `--self-test` 0 = every case passed, 1 = a case failed.

    python3 scripts/check-rm-backup.py --self-test  # 194 cases
"""
from __future__ import annotations

import datetime as _dt
import fnmatch
import getopt
import glob
import hashlib
import itertools
import json
import os
import re
import shlex
import shutil
import sys
import tempfile
from pathlib import Path

MAX_BYTES = 256 * 1024 * 1024
MAX_FILES = 20_000
KEEP_DAYS = 14
SESSION_ID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")
SEPARATORS = {";", "&", "&&", "|", "||", "|&", "(", ")", "\n", ";;", ";&", ";;&"}
KEYWORDS = {"then", "do", "else", "elif", "{", "}", "!", "if", "while", "until"}
LOOK_THROUGH = {"sudo", "command", "env", "nice", "time", "nohup", "exec", "builtin"}     # r2 R2-7: `builtin cd`
# commands that never run their arguments: a later word `rm` is data to them. Every OTHER command is read as a
# possible runner (`timeout 5 rm x`, `sudo -u root rm x`): a later standalone `rm` word starts an `rm` call. Too
# wide costs an extra backup; too narrow would miss a deletion (r1 R1-6 and the push-time review).
NOT_RUNNERS = {"echo", "printf", "grep", "egrep", "fgrep", "rg", "git", "gh", "man", "which", "type", "whatis",
               "apropos", "help", "alias", "unalias", "hash", "cd", "pushd", "popd", "test", "[", "[[", "cat",
               "ls", "head", "tail", "wc", "sort", "uniq", "diff", "sed", "awk", "jq", "tr", "cut", "less", "more",
               "tee", "export", "declare", "local", "readonly", "unset", "set", "shift", "read", "return", "exit",
               "true", "false", ":"}     # never `for`/`case`/`function`: their bodies run (push-time review)
# the members of NOT_RUNNERS with no option or argument that runs a command: after one of these, and no other, no shell
# is looked for. `git bisect run`, `gh alias`, `rg --pre`, `man -P`, `sort --compress-program`, `awk`, `sed`, `less` can.
NEVER_RUN = {"echo", "printf", "grep", "egrep", "fgrep", "cat", "ls", "wc", "head", "tail", "uniq", "tr", "cut", "test", "true", "false"}
# the `getopt` options of `xargs`, short and long: to find the program it runs. Another option leaves the program unknown.
XARGS_OPTIONS = ("0oprtxa:d:E:I:J:L:n:P:R:s:S:", ["null", "no-run-if-empty", "arg-file=", "delimiter=", "max-args=", "max-procs="])
# `rm` as a word in text the lexer does not split into commands, after quote characters are dropped (`r\m`, `"r"m`)
RM_WORD = re.compile(r"(?<![A-Za-z0-9_.-])(?:[A-Za-z0-9_./-]*/)?rm(?![A-Za-z0-9_.-])")
ANSI_ESCAPE = re.compile(r"\\(x[0-9A-Fa-f]{1,2}|u[0-9A-Fa-f]{1,4}|U[0-9A-Fa-f]{1,8}|[0-7]{1,3}|c.|.)", re.S)
ANSI_SIMPLE = {"n": "\n", "t": "\t", "r": "\r", "a": "\a", "b": "\b", "e": "\x1b", "E": "\x1b", "f": "\f",
               "v": "\v", "\\": "\\", "'": "'", '"': '"', "?": "?"}
REDIRECTS = {"<", ">", ">>", "<<", "<<<", ">&", "<&", "&>", "&>>", ">|"}
WORD_START = " \t\r\n;&|()<>"     # a `#` after one of these opens a comment
ASSIGN = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)=(.*)$", re.S)
OPERATOR = re.compile(r"&>>|<<<|&&|\|\||;;&|;;|;&|\|&|>>|<<|&>|>&|<&|>\||[;&|()<>\n]")
VAR = re.compile(r"\$(?:\{([A-Za-z_][A-Za-z0-9_]*)\}|([A-Za-z_][A-Za-z0-9_]*))")
DEFAULT = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(:?)([-?])([^}]*)\}")      # `${S:-x}` `${S-x}` `${S:?}`
PUNCT = ";&|()<>\n"
PROTECT = {ord(c): chr(0xE000 + k) for k, c in enumerate(PUNCT)}     # a QUOTED operator character (r2 R2-11)
UNPROTECT = {ord(v): k for k, v in PROTECT.items()}     # r2 R2-11 fold: keyed by code point, or nothing is restored
BRACE = re.compile(r"(?<!\$)\{[^}]*(,|\.\.)[^}]*\}")
# r3: every way a command can set a variable other than a plain `NAME=value` word. When one appears ANYWHERE in the
# command, no variable is read: a `$`, `${…}` or `~` in an `rm` target refuses. An allowlist of what is read, not a
# list of setters to follow — rounds 1–3 each found another setter (S15/S22 `declare`, R2-6 `read`, R3-1 `let`,
# R3-2 `IFS`, S23 `eval`, S24 `${X:=v}`). A `for`/`select`/`unset` poisons only the names it is given: the replay
# refused 37 more past commands when they were opaque words, 11 once narrowed — each true by this rule.
OPAQUE = "\0opaque"
OPAQUE_WORDS = {"let", "declare", "typeset", "local", "export", "readonly", "read", "mapfile", "readarray", "getopts",
                "coproc"}                                  # opaque wherever they appear
RUNS_TEXT = {"eval", "source", "."}                         # opaque in COMMAND POSITION (`git diff .` is not `.`)
OPTION_SETTERS = {"printf": "v", "wait": "p", "compgen": "V"}   # opaque with that option letter anywhere
NAMERS = {"for", "select", "unset"}                         # the names they are given are unknown for the whole command
OPAQUE_TEXT = re.compile(r"\(\(|\[\[|\bIFS\b|\+=|\w\[[^\]]*\]=")     # `((…))`, `[[ -eq ]]`, IFS, `X+=`, `X[0]=`
# a `${…}` that can assign: any `=`, a subscript other than `[0]`/`[@]`/`[*]`, or a `:offset` (both arithmetic)
ASSIGNING_BRACE = re.compile(r"=|\[(?!\d+\]|[@*]\])|^[!#]?[A-Za-z_][A-Za-z0-9_]*:(?![-?+])")
COMPOUND_OPEN, COMPOUND_CLOSE = {"if", "while", "until", "{"}, {"fi", "done", "esac", "}"}


HEREDOC_RM = ("an unquoted heredoc body runs a command substitution with an `rm` the hook does not read; quote the "
              "delimiter (`<<'EOF'`)")
FIND = "\0find"     # marks a `find … -delete` / `-exec rm` call: its start paths follow
FIND_ODD = "\0find-odd"      # … one that is not `_plain_find`: no exemption covers it (backlog #1051, backlog #1068)
FIND_EXEC = {"-exec", "-execdir", "-ok", "-okdir"}
SHELLS = {"sh", "bash", "dash", "csh", "tcsh", "fish", "ksh", "zsh"}
FIND_WRITES = {"-fprint", "-fprint0", "-fprintf", "-fls"}       # each empties the file it is given
PLAIN_RM = re.compile(r"rm\0(?:--?[A-Za-z][A-Za-z-]*\0)*(?:--\0)?\{\}\0([;+])\0")   # `rm [options] {}`, NUL after each word


class Unreadable(Exception):
    """The call cannot be judged: NOT CHECKED, allowed, and said."""


class Refuse(Exception):
    """The `rm` must not run: its targets cannot be seen or backed up."""


class PatternName(Refuse):
    """A command NAME that is a glob or brace list and may expand to `rm`, `find` or `xargs` (r2 R2-9)."""


def _subst_end(text: str, j: int) -> int:
    """The index just past the `)` closing a `$(` whose body starts at `j`; its quotes are its own. Unclosed: the end."""
    depth, quote, n = 1, None, len(text)
    while j < n:
        c = text[j]
        if c == "\\" and quote != "'":
            j += 2
            continue
        if quote:
            quote = None if c == quote else quote
        elif c in "'\"":
            quote = c
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return j + 1
        j += 1
    return n


def substitutions(text: str) -> list[str]:
    """The body of every `$(…)` and backtick substitution in `text`, read as bash reads one in double quotes."""
    bodies, i, n = [], 0, len(text)
    while i < n:
        if text[i] == "\\":
            i += 2
        elif text.startswith("$(", i):
            j = _subst_end(text, i + 2)
            bodies.append(text[i + 2:j - 1] if text[j - 1:j] == ")" else text[i + 2:])
            i = j
        elif text[i] == "`":
            j = i + 1
            while j < n and text[j] != "`":
                j += 2 if text[j] == "\\" else 1
            bodies.append(text[i + 1:j])
            i = j + 1
        else:
            i += 1
    return bodies


def runs_rm(text: str) -> bool:
    """A substitution body holds an `rm` call, read by `rm_calls` itself (push-time review: a word search is
    defeated by `r$X`, and a quote inside the body ends no outer string). Unreadable counts as yes."""
    try:
        return bool(rm_calls(text, "/", {}))
    except Refuse:
        return True


def mentions_rm(text: str) -> bool:
    """`rm` appears as a word once quoting is dropped (`r\\m`, `"r"m`, `$'\\x72m'` all run `rm`)."""
    try:
        text = decode_ansi_c(text)
    except Refuse:
        return True
    return bool(RM_WORD.search(re.sub(r"[\\'\"]", "", text))) or "$'" in text


def decode_ansi_c(text: str) -> str:
    """Every `$'…'` outside quotes replaced by the word bash makes of it, single-quoted (r1 push-time review)."""
    out, i, n, quote = [], 0, len(text), None
    while i < n:
        c = text[i]
        if quote:
            if c == "\\" and quote == '"' and i + 1 < n:
                out.append(text[i:i + 2])
                i += 2
                continue
            quote = None if c == quote else quote
            out.append(c)
            i += 1
        elif c == "\\" and i + 1 < n:
            out.append(text[i:i + 2])
            i += 2
        elif c == "$" and text.startswith("$'", i):
            j = i + 2
            while j < n and text[j] != "'":
                j += 2 if text[j] == "\\" else 1
            if j >= n:
                raise Refuse("an unterminated `$'…'` string cannot be read")
            out.append(shlex.quote(ANSI_ESCAPE.sub(_ansi_char, text[i + 2:j])))
            i = j + 1
        elif c == "$" and text.startswith('$"', i):
            i += 1          # `$"…"` is a translated string: without a catalogue it is `"…"`
        else:
            if c in "'\"":
                quote = c
            out.append(c)
            i += 1
    return "".join(out)


def _ansi_char(m: re.Match) -> str:
    s = m.group(1)
    if s[0] in "xuU" and len(s) > 1:
        code = int(s[1:], 16)
        return chr(code) if code < 0x110000 else "\\" + s     # r2 R2-12: out of range stays literal, as bash 3.2
    if s[0] in "01234567":
        return chr(int(s, 8))
    if s[0] == "c" and len(s) == 2:
        return chr(ord(s[1]) & 31)
    return ANSI_SIMPLE.get(s, "\\" + s)


def _heredoc_word(command: str, i: int) -> tuple[int, bool, str, bool]:
    """At a `<<`: (end, `<<-`, the delimiter after quote removal, quoted?). The delimiter is the WHOLE shell word
    (r2 R2-1: `END-X`, `E"OF"`, `\\EOF`); a word that cannot be read refuses."""
    j = i + 2
    strip = command.startswith("-", j)
    j += strip
    while j < len(command) and command[j] in " \t":
        j += 1
    word, quoted, n, start = [], False, len(command), j
    while j < n and command[j] not in " \t\r\n;&|()<>":
        c = command[j]
        if c == "\\" and j + 1 < n:
            word.append(command[j + 1])
            quoted, j = True, j + 2
        elif c in "'\"":
            end = command.find(c, j + 1)
            if end < 0:
                raise Refuse("a heredoc delimiter with an unterminated quote cannot be read")
            word.append(command[j + 1:end])
            quoted, j = True, end + 1
        else:
            word.append(c)
            j += 1
    if j == start:
        raise Refuse("a heredoc with no delimiter word cannot be read")
    return j, strip, "".join(word), quoted


def _brace_end(text: str, j: int) -> int:
    """The index just past the `}` closing a `${` whose body starts at `j`. Unclosed: the end."""
    depth, quote, n = 1, None, len(text)
    while j < n:
        c = text[j]
        if c == "\\" and quote != "'":
            j += 2
            continue
        if quote:
            quote = None if c == quote else quote
        elif c in "'\"":
            quote = c
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return j + 1
        j += 1
    return n


def strip_heredocs(command: str) -> str:
    """The command with every comment and every heredoc BODY removed, read the way bash reads them.

    One scan that tracks quoting, because both rules depend on it: `#` opens a comment only at the START of a
    word and outside quotes (`a#b` is one word), and `<<` opens a heredoc only outside quotes and never as part
    of `<<<` (a here-string). A heredoc whose delimiter never comes takes the rest of the command as its body,
    as bash does, so nothing after it runs."""
    out, pending = [], []
    i, n, quote, escaped = 0, len(command), None, -1
    while i < n:
        c = command[i]
        if quote == "'":
            quote = None if c == "'" else quote
            out.append(c)
            i += 1
        elif c == "\\" and i + 1 < n:
            out.append(command[i:i + 2])
            escaped = i + 1     # an escaped blank is part of a word: a `#` after it opens no comment (r1 R1-1)
            i += 2
        elif quote == '"' and (command.startswith("$(", i) or c == "`"):
            j = _subst_end(command, i + 2) if c == "$" else command.find("`", i + 1) + 1 or n
            if runs_rm(command[i + 2:j - 1] if c == "$" else command[i + 1:j - 1]):
                raise Refuse("a command substitution inside a double-quoted string runs an `rm` the hook does not "
                             "back up")
            out.append(command[i:j])
            i = j
        elif quote == '"':
            quote = None if c == '"' else quote
            out.append(c)
            i += 1
        elif c in "'\"":
            quote = c
            out.append(c)
            i += 1
        elif c == "$" and command.startswith("$'", i):
            j = i + 2       # `$'…'`: a backslash escapes its quote; decoded after the bodies are gone
            while j < n and command[j] != "'":
                j += 2 if command[j] == "\\" else 1
            out.append(command[i:j + 1])
            i = j + 1
        elif command.startswith("${", i):
            j = _brace_end(command, i + 2)      # r2 R2-10: a subscript's `<<` is a shift; copied whole
            out.append(command[i:j])
            i = j
        elif c == "`":
            j = i + 1
            while j < n and command[j] != "`":
                j += 2 if command[j] == "\\" else 1
            if j >= n:
                raise Refuse("an unterminated backtick substitution cannot be read")
            out.append("$(" + command[i + 1:j] + ")")    # read it as the `$(…)` it is
            i = j + 1
        elif command.startswith("((", i) or command.startswith("$[", i):
            opener, close = ("[", "]") if c == "$" else ("(", ")")
            depth, j = 0, i + (c == "$")
            while j < n:     # arithmetic: its `<<` is a shift, never a heredoc (r1 Claude probe); copied whole
                depth += (command[j] == opener) - (command[j] == close)    # its own bracket only: `a[1]` (push-time review)
                j += 1
                if depth == 0:
                    break
            if any(runs_rm(b) for b in substitutions(command[i:j])):    # unclosed: the rest, all of it read here
                raise Refuse("an arithmetic expression runs a command substitution with an `rm`")
            out.append(command[i:j])
            i = j
        elif c == "#" and (i == 0 or (command[i - 1] in WORD_START and i - 1 != escaped)):
            nl = command.find("\n", i)
            i = n if nl < 0 else nl
        elif (command.startswith("<<", i) and (i == 0 or command[i - 1] != "<")    # `<<<` is a here-string
              and not command.startswith("<<<", i)):
            end, strip, word, literal = _heredoc_word(command, i)
            pending.append((strip, word, literal))
            out.append(command[i:end])
            i = end
        elif c == "\n" and pending:
            out.append(c)
            i += 1
            body: list[str] = []
            while pending and i < n:
                nl = command.find("\n", i)
                line = command[i:] if nl < 0 else command[i:nl]
                i = n if nl < 0 else nl + 1
                strip, word, literal = pending[0]
                if (line.lstrip("\t") if strip else line) == word:
                    pending.pop(0)
                    text = "\n".join(body)     # one `$(` may span lines (push-time review): read the WHOLE body
                    if not literal and any(runs_rm(b) for b in substitutions(text)):
                        raise Refuse(HEREDOC_RM)
                    body = []
                else:
                    body.append(line)
            if pending and not pending[0][2] and any(runs_rm(b) for b in substitutions("\n".join(body))):
                raise Refuse(HEREDOC_RM)     # a body whose delimiter never comes
            if not pending and i <= n and i > 0 and command[i - 1] == "\n":
                i -= 1      # the newline that ends the delimiter line separates commands: keep it
        else:
            out.append(c)
            i += 1
    return "".join(out)


def _protect(text: str) -> str:
    """An operator character that shlex will read as QUOTED or escaped becomes a placeholder, so only an unquoted
    run is an operator (r2 R2-11: `echo ")"`). A backslash-newline outside single quotes is a line continuation,
    removed as bash removes it (`rm a \\<newline>b` names `b`). The quote state mirrors shlex's own."""
    out, i, n, quote = [], 0, len(text), None
    while i < n:
        c = text[i]
        if c == "\\" and quote != "'" and i + 1 < n:
            if text[i + 1] != "\n":
                out.append(c + text[i + 1].translate(PROTECT))
            i += 2
            continue
        if quote:
            quote = None if c == quote else quote
            out.append(c if quote is None else c.translate(PROTECT))
        else:
            quote = c if c in "'\"" else None
            out.append(c)
        i += 1
    return "".join(out)


def words(command: str) -> list[str]:
    """Shell words and operators; a newline is its own operator."""
    text = _protect(decode_ansi_c(strip_heredocs(command)))
    lex = shlex.shlex(text, posix=True, punctuation_chars=PUNCT)
    lex.whitespace = " \t\r"
    lex.whitespace_split = True
    lex.commenters = ""     # comments are removed by `strip_heredocs`, which knows where a word starts
    try:
        toks = list(lex)
    except ValueError as exc:
        raise Unreadable(f"the command does not split into shell words ({exc})")
    out = []
    for t in toks:
        # a run of punctuation such as `);` or `;\n` arrives as ONE token: split it into shell operators, longest first
        if t and set(t) <= set(PUNCT):
            out.extend(OPERATOR.findall(t))
        else:
            out.append(t)     # a quoted operator character stays a placeholder until `expand` (r2 S18)
    return out


def expand(word: str, env: dict[str, str | None]) -> str:
    """`~` and `$VAR`; raises Refuse when the value cannot be known."""
    if "$(" in word or "`" in word:
        raise Refuse(f"the target `{word}` is built by a command substitution")
    if OPAQUE in env and ("$" in word or word.startswith("~")):
        raise Refuse(f"the target `{word}` uses a variable, and the command sets variables in a way the hook does not "
                     "read (`let`, `read`, `declare`, `for`, `IFS`, `((…))`, `${X:=v}`, `X+=`, `eval` …): use a "
                     "literal path")     # r3

    def default(m: re.Match) -> str:     # r2 R2-8: the default replaces an unset (or, with `:`, empty) value
        name, colon, op, alt = m.groups()
        if op == "?" or (name in env and env[name] is None):
            return "${" + name + "}"     # `${S:?}` names S; an unknown value refuses below
        if name in env and not (colon and env[name] == ""):
            return env[name]
        return expand(alt, env) if alt else ""
    word = DEFAULT.sub(default, word)
    word = word.replace("$$", "*")    # the shell's pid: a glob over every pid backs up a superset
    if BRACE.search(word):     # `{a,b}` and the range `{1..3}` (r1 Claude probe)
        raise Refuse(f"the target `{word}` is a brace list")

    def sub(m: re.Match) -> str:
        name = m.group(1) or m.group(2)
        val = env.get(name)
        if val is None:
            raise Refuse(f"the variable `${name}` in `{word}` has no value the hook can see")
        return val
    word = VAR.sub(sub, word)
    if "$" in word:
        raise Refuse(f"the target `{word}` holds a `$` the hook cannot expand")
    if word == "~" or word.startswith("~/"):
        home = env.get("HOME")
        if not home:
            raise Refuse(f"`~` in `{word}` has no HOME the hook can see")
        word = home + word[1:]
    elif word.startswith("~"):     # `~-`, `~+`, `~user` (backlog #1068): not a name in the working directory
        raise Refuse(f"the `~` form in `{word}` names a directory the hook does not know")
    return word.translate(UNPROTECT)     # r2 R2-11 fold: `rm "a;b"` names `a;b`


def expand_words(word: str, env: dict[str, str | None]) -> list[str]:
    """`expand`, and when a variable's value holds blanks, each blank-separated piece too: the lexer has dropped the
    quotes, so `rm $X` (split) and `rm "$X"` (whole) look alike — back up both readings (r2 R2-3)."""
    val = expand(word, env)
    return [val] + val.split() if "$" in word and re.search(r"\s", val) else [val]


def _mktemp_template(toks: list[str], s: int, scratch: tuple[str, str] | None) -> str | None:
    """`toks[s:]` is a substitution body that is exactly `mktemp [-d|-q|-u] /literal/name.XXX…` whose directory is this
    session's scratchpad, closed by `)` and a separator: the glob of the names it can make (`x.????`). Anything else
    is an unknown value (r2: the `mktemp` exemption is dropped — a value, not a taint)."""
    if not scratch or s >= len(toks) or toks[s] != "mktemp":
        return None
    c, words_ = s + 1, []
    while c < len(toks) and toks[c] not in SEPARATORS:
        words_.append(toks[c])
        c += 1
    if not (c < len(toks) and toks[c] == ")" and (c + 1 == len(toks) or toks[c + 1] in (";", "&&", "||", "\n", ")"))):
        return None
    opts, rest = [w for w in words_ if w in ("-d", "-q", "-u")], [w for w in words_ if w not in ("-d", "-q", "-u")]
    if len(rest) != 1 or not os.path.isabs(rest[0]) or re.search(r"[$`*?\[{\\]", rest[0]):
        return None
    m = re.fullmatch(r"(.*/)([^/]*?)(X{3,})", rest[0])
    if not m or not in_scratch(os.path.realpath(m[1]), scratch):
        return None
    return m[1] + m[2] + "?" * len(m[3])


def _hidden_setter(word: str, toks: list[str]) -> bool:
    """A `$`-built command name whose value could be a setter: a variable no plain `NAME=value` word in the command
    gives, or one given a setter's name (`X=eval; $X …`)."""
    if "$" not in word or ASSIGN.match(word):
        return False
    given = {m[1]: m[2] for m in map(ASSIGN.match, toks) if m}
    setters = OPAQUE_WORDS | RUNS_TEXT | set(OPTION_SETTERS) | NAMERS
    for m in VAR.finditer(word):
        name = m[1] or m[2]
        if name not in given or os.path.basename(given[name]) in setters:
            return True
    return False


def _opaque(toks: list[str], command: str, environ: dict[str, str]) -> tuple[bool, set[str]]:
    """(opaque, poisoned): opaque when the command can set a variable other than by a plain `NAME=value` word or a
    name a NAMER is given; poisoned, the names `for`/`select`/`unset` are given (r3)."""
    if environ.get("IFS", " \t\n") != " \t\n" or OPAQUE_TEXT.search(strip_heredocs(command)):
        return True, set()       # shell syntax: a heredoc body is data, a comment is nothing
    if "$((" in command or "$[" in command:
        return True, set()       # these assign in an unquoted heredoc body too, so the raw text is read
    if any(ASSIGNING_BRACE.search(b) for b in re.findall(r"\$\{([^}]*)\}?", command)):
        return True, set()       # `${X:=v}`, `${a[X=0]}`, `${X:off}`
    poisoned: set[str] = set()
    for i, t in enumerate(toks):
        name = os.path.basename(t)
        j = i - 1
        while j >= 0 and toks[j].startswith("-") and toks[j] not in SEPARATORS:
            j -= 1               # `command -p .`: options of a look-through word
        prev = toks[j] if j >= 0 else ";"
        at_command = (prev in LOOK_THROUGH if j < i - 1 else
                      prev in SEPARATORS or prev in KEYWORDS or prev in LOOK_THROUGH or bool(ASSIGN.match(prev)))
        if name in OPAQUE_WORDS or (at_command and name in RUNS_TEXT) or (at_command and _hidden_setter(t, toks)):
            return True, set()
        if name in OPTION_SETTERS and any(w.startswith("-") and OPTION_SETTERS[name] in w
                                          for w in itertools.takewhile(lambda w: w not in SEPARATORS, toks[i + 1:])):
            return True, set()
        if name in NAMERS:
            for w in toks[i + 1:]:
                if w in SEPARATORS or w in ("in", "do"):
                    break
                if w.startswith("-"):
                    if "n" in w:
                        return True, set()   # `unset -n`
                    continue
                if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", w):
                    return True, set()       # `unset 'a[X=0]'`, `for ((`
                poisoned.add(w)
                if name != "unset":
                    break
    return False, poisoned


def _unsure(word: str) -> bool:
    """Whether the shell may make other words of `word`, or none: a redirection, or a variable, a substitution, a glob or a
    brace list. The lexer drops quotes, so a quoted one counts too."""
    return word in REDIRECTS or bool(re.search(r"[$`*?\[]", word)) or "{" in word and word not in ("{}", "-I{}")


def _system_name(program: str) -> str:
    """`program` without a system folder before it. With any other folder it stays as it is: that is another program."""
    return re.sub(r"^(/usr|/usr/local|/opt/homebrew)?/bin/", "", program)


def _xargs_program(args: list[str]) -> str:
    """The program that `args`, an `xargs` and its words, runs (backlog #1068). Empty where that is not certain: a word up
    to it is `_unsure`, an option is not in XARGS_OPTIONS, or the program holds the mark that `-I` or `-J` puts text in."""
    run = list(itertools.takewhile(lambda w: not _unsure(w), args))
    try:
        opts, run = getopt.getopt(run[1:], *XARGS_OPTIONS)
    except getopt.GetoptError:
        return ""
    marked = any(v in w for w in run[:1] for o, v in opts if o in ("-I", "-J"))
    return run[0] if run and not marked and _system_name(args[0]) == "xargs" else ""


def _exec_words(args: list[str]) -> list[str]:
    """A `find`'s words from its first `-exec` on, without each `-exec` whose program never runs its arguments and whose end
    is certain; the tests before the first `-exec` kept are left out too (backlog #1068). From a word that is `_unsure`, or
    an `-exec` with no end or with another `-exec` before it, every word is kept. BOUND: not from one before the first `-exec`."""
    rest, out = list(itertools.dropwhile(lambda w: w not in FIND_EXEC, args)), []
    while rest:
        end, keep = 1, bool(out)
        if rest[0] in FIND_EXEC:
            end = next((k for k in range(1, len(rest)) if rest[k].translate(UNPROTECT) == ";"
                        or rest[k - 1:k + 1] == ["{}", "+"]), len(rest))
            if end == len(rest) or any(_unsure(w) or w in FIND_EXEC for w in rest[1:end]):
                return out + rest
            keep = _system_name(rest[1]) not in NEVER_RUN
        elif _unsure(rest[0]):
            return out + rest
        out += rest[:end] if keep else []
        rest = rest[end:]
    return out


def _shell_deletes(run: list[str]) -> bool:
    """Whether `run`, the words a `find -exec` or an `xargs` runs, starts a shell on text holding an `rm` or a `-delete`
    (backlog #1068). BOUND: a shell not in SHELLS, or named by a variable or by the input of an `xargs -I`, `su -c` and
    `env -S` are not seen; text from a variable or a script file is not read, nor is another language's or one that a program
    runs itself (`git submodule foreach 'rm x'`)."""
    shell = next((k for k, w in enumerate(run) if os.path.basename(w) in SHELLS), len(run))
    return any(mentions_rm(t) or "-delete" in re.sub(r"[\\'\"]", "", t) for t in run[shell + 1:])


def _after_substitution(toks: list[str], j: int) -> list[str]:
    """The words a simple command goes on with after the `(` at `toks[j]`, which cuts it there: an unquoted `$(…)`, backquote
    or `<(…)` (backlog #1068). What is inside the brackets is its own command and is left out. BOUND: a `case` inside them
    ends the reading at its first `)` or `;;`, so a `-delete` after it is not seen."""
    rest: list[str] = []
    depth = 0
    for t in toks[j:]:
        if t == "(":
            depth += 1
        elif depth == 0:
            if t in SEPARATORS:
                break
            rest.append(t)
        elif t == ")":
            depth -= 1
    return rest


def _moves(before: list[str]) -> bool:
    """Whether the words before an `rm` may run it in another directory: `env -C W rm x`, `sudo --chdir=W rm x` (backlog
    #1068). Any option with a `C`, `D` or `R` counts, whatever the runner: too wide refuses a relative target only."""
    return any(re.match(r"-[A-Za-z]*[CDR]|--c", w) for w in before)


def _writes_file(cmd: list[str]) -> bool:
    """Whether one simple command sends output to a file, which empties that file, wherever it is (backlog #1051, r2).
    BOUND: only the `find`'s own redirections; one on a `{ …; }` round it is as unseen here as a bare `> FILE`."""
    return any(w in REDIRECTS and ">" in w and to != "/dev/null" and not (w == ">&" and re.fullmatch(r"\d+|-", to))
               for w, to in zip(cmd, cmd[1:] + [""]))


def _plain_find(tests: list[str], starts: list[str]) -> bool:
    """THE one rule for a `find` an exemption covers, in the scratch folder or the backup root (backlog #1051): what it
    deletes is under the start paths written. `starts` are as written, not expanded; `tests` is every word after them. `-L`/`-follow` are refused before."""
    if not starts or any(not os.path.isabs(t) or re.search(r"[*?\[{$`]", t) for t in starts):
        return False         # relative or `$PWD`: the shell's directory is a guess. `--`, `-O3`, `-files0-from` hide the real
    if any(re.search(r"[$`]", w) or "{" in w and w != "{}" for w in tests):     # start. A glob may match a link out
        return False         # the shell may turn it into more words; the lexer drops the quotes in `{"}",W/dir}`
    if FIND_WRITES & set(tests):
        return False
    for a in (a for a, w in enumerate(tests) if w in FIND_EXEC):
        m = PLAIN_RM.match("".join(w.translate(UNPROTECT) + "\0" for w in tests[a + 1:]))
        if not m or m[1] == "+" and tests[a] in ("-ok", "-okdir"):
            return False     # only `rm [options] {}`: no other command, path or `{}/..`. `+` does not end an `-ok`
    return True


def rm_calls(command: str, cwd: str, environ: dict[str, str],
             scratch: tuple[str, str] | None = None) -> list[tuple[list[str], str | None]]:
    """Each `rm` in a command position: (its expanded target words, the cwd it runs in or None if unknown)."""
    toks = words(command)
    env: dict[str, str | None] = dict(environ)
    env["PWD"] = cwd                     # r2 R2-6: the shell's own, not the hook's
    opaque, poisoned = _opaque(toks, command, environ)
    if opaque:
        env[OPAQUE] = None
    for v in poisoned:
        env[v] = None            # r3: a `for`/`select`/`unset` name is unknown for the whole command
    here: str | None = cwd
    cdpath = bool(environ.get("CDPATH")) or any("CDPATH" in t for t in toks)     # where a `cd dir` looks first
    depth = compound = in_case = 0
    in_pat = cond = False        # r2 S16: inside a `case` pattern list; this command may not run
    chained: set[str] = set()    # r2 S20: set only after `&&`: true for the rest of that `&&` chain, unknown after it
    chain_only = False
    cond_cd = risky = False      # r2 R2-4: a `cd` whose outcome is known only inside its chain; a command before it
    assigned_at: dict[str, int] = {}
    calls = []
    i, n = 0, len(toks)
    prev_sep = None
    piped = False

    def setvar(var: str, val: str | None) -> None:
        if depth > 0:
            assigned_at[var] = depth
        if piped or var in poisoned:
            val = None
        elif cond and (var not in env or env[var] != val):
            if chain_only:
                chained.add(var)         # r2 S20: a later `&& rm $X` runs only if this ran
            else:
                val = None               # r2 S20: under a guard, the old value (or unset) or the new one
        env[var] = val

    def value(val: str) -> str | None:
        try:
            return expand(val, env) if val else ""
        except Refuse:
            return None

    while i < n:
        # one simple command: toks[i:j]
        j = i
        while j < n and toks[j] not in SEPARATORS:
            j += 1
        cmd = toks[i:j]
        sep_after = toks[j] if j < n else None
        piped = prev_sep in ("|", "|&", "&") or sep_after in ("|", "|&", "&")
        k = 0
        while k < len(cmd) and cmd[k] in KEYWORDS:
            compound = max(0, compound + (cmd[k] in COMPOUND_OPEN) - (cmd[k] == "}"))
            k += 1
        guarded = k > 0 or compound > 0      # r2 R2-4: under `then`/`do`/`{`/…, a `cd` may not run
        cond = guarded or prev_sep in ("&&", "||")
        chain_only = not guarded and prev_sep == "&&"
        assigns = []
        while k < len(cmd) and (m := ASSIGN.match(cmd[k])):
            assigns.append(m.groups())
            k += 1
        while k < len(cmd) and cmd[k] in LOOK_THROUGH:
            k += 1
            while k < len(cmd) and cmd[k].startswith("-"):
                k += 1
            while k < len(cmd) and ASSIGN.match(cmd[k]):
                k += 1
        args = cmd[k:]
        name = args[0].lstrip("\\") if args else ""
        if "$" in name:
            try:
                name = expand(name, env)       # `X=rm; $X victim`
            except Refuse:
                pass                           # a command name the hook cannot see: a stated BOUND
        first = base = os.path.basename(name)
        header = first == "case" and args[2:3] == ["in"]
        pattern = (in_pat and cmd[:1] != ["esac"]) or (header and len(args) > 3)     # a `case` pattern `x*)`
        pat_list = pattern or header     # r2 S16: its `(` and `)` open and close no subshell
        if pattern:
            pass
        elif BRACE.search(name) or (re.search(r"[*?\[]", base) and any(fnmatch.fnmatchcase(c, base)
                                                                    for c in ("rm", "find", "xargs"))):
            raise PatternName(f"the command name `{name}` is a pattern or brace list that may run `rm`")    # r2 R2-9
        if name and base not in ("rm", "xargs", "find") and name not in NOT_RUNNERS:
            for a in range(1, len(args)):
                w = args[a].lstrip("\\")
                if os.path.basename(w) in ("rm", "xargs", "find") and args[a - 1] not in REDIRECTS:
                    args, name = args[a:], w   # `timeout 5 rm x`, `nice -n 5 find …` (r2 R2-2)
                    break
            base = os.path.basename(name)
        cut = sep_after == "(" and base in ("find", "xargs")
        if cut:
            args = args + _after_substitution(toks, j)
        if not args:
            for var, val in assigns:     # a bare assignment sets a shell variable; forgotten when its subshell
                if val == "$" and sep_after == "(":     # closes (S3); piped: None
                    setvar(var, _mktemp_template(toks, j + 1, scratch))    # `T=$(…)`: unknown, but a scratchpad
                elif val == "" and sep_after == "(":                       # `mktemp` template is its glob
                    setvar(var, None)    # an array `X=(a b)`
                else:
                    setvar(var, value(val))
        elif base == "rm":
            targets, opts_done = [], False
            a = 1
            while a < len(args):
                w = args[a]
                if w in REDIRECTS:
                    a += 2
                    continue
                if not opts_done and w == "--":
                    opts_done = True
                elif not opts_done and w.startswith("-") and w != "-":
                    pass
                else:
                    targets.append(w)
                a += 1
            moved = _moves(cmd[:len(cmd) - len(args)])
            calls.append(([w for t in targets for w in expand_words(t, env)], None if moved else here))
        elif base == "xargs" and any(os.path.basename(w.lstrip("\\")) == "rm" for w in args[1:]):
            raise Refuse("`xargs rm` deletes targets the hook cannot see")
        elif base == "xargs" and _system_name(_xargs_program(args)) not in NEVER_RUN and (
                _shell_deletes(args) or "-delete" in args and any(os.path.basename(w) == "find" for w in args)):
            raise Refuse("an `xargs` runs a `find -delete`, or a shell on text that deletes, on targets the hook cannot see")
        elif base == "find" and _shell_deletes(_exec_words(args)):
            raise Refuse("a `find` runs a shell whose text deletes targets the hook cannot see")
        elif base == "find" and ("-delete" in args or (
                FIND_EXEC & set(args)       # `-exec sudo rm {}` is an `-exec rm`
                and any(os.path.basename(w.lstrip("\\")) == "rm" for w in args[1:]))):
            if cut:
                raise Refuse("a `find` that deletes has an unquoted substitution among its words")
            starts = []
            lead, follow = 1, False
            while lead < len(args) and re.fullmatch(r"-[HLPEXdsxf]+", args[lead]):
                if set(args[lead]) & {"L", "f"}:
                    raise Refuse("`find -L` / `-f` reaches targets the hook cannot see")
                follow = follow or "H" in args[lead]
                lead += 1
            if "-follow" in args:
                raise Refuse("`find -follow` reaches targets the hook cannot see")
            for w in args[lead:]:
                if w.startswith("-") or w in ("(", "!"):
                    break
                starts.append(w)
            found = [t for raw in (starts or ["."]) for t in expand_words(raw, env)]
            plain = not _writes_file(cmd) and _plain_find(args[lead + len(starts):], starts)
            calls.append(([FIND if plain else FIND_ODD] + found, here))
        elif name == "cd":
            old = here
            simple = (depth == 0 and not guarded and prev_sep in (None, ";", "&&", "\n")
                      and sep_after in (None, ";", "&&", "\n"))
            if not simple or len(args) != 2 or args[1] == "-":
                here = None
            else:
                try:
                    dest = expand(args[1], env)
                    if cdpath and not re.match(r"/|\.\.?(/|$)", dest):
                        here = None      # backlog #1068: the shell may find `dir` under a `CDPATH` folder
                    elif os.path.isabs(dest) or here is not None:
                        dest = os.path.join(here or "/", dest)
                        here = os.path.normpath(dest)
                except Refuse:
                    here = None
                if here is not None and os.path.isdir(dest) and not os.path.isdir(here):
                    here = None      # a symbolic link before `..`: the shell goes to a third folder (backlog #1068)
                if here is not None and (risky or not os.path.isdir(dest)):
                    cond_cd = True   # r2 R2-4: it may fail or not run; the shell is there only inside its `&&` chain.
                    # `dest` is as written (backlog #1068): `cd none/..` fails, though its collapsed path exists
            env["OLDPWD"], env["PWD"] = old, here
        elif name in ("pushd", "popd"):
            here = env["PWD"] = None
        if first in ("eval", "source", "."):
            here = None                          # r2 R2-7: the text it runs is not read (its variables: r3 OPAQUE)
        in_case = max(0, in_case + (first == "case") - (first == "esac"))
        if pat_list:
            in_pat = sep_after != ")"
        elif sep_after in (";;", ";&", ";;&"):
            in_pat = True
        elif cmd[:1] == ["esac"]:
            in_pat = False
        if first in ("for", "case", "select", "function"):
            compound += 1
        elif first in COMPOUND_CLOSE:
            compound = max(0, compound - 1)
        risky = risky or bool(args) and not (name == "cd" and here is not None and not cond_cd)
        if sep_after not in ("&&", "|", "|&"):     # `a && b | c && d` is one chain
            if cond_cd:
                here = env["PWD"] = None
            cond_cd = risky = False
            for v in chained:
                env[v] = None
            chained.clear()
        if sep_after == "(" and not pat_list:
            depth += 1        # a `cd` inside a subshell makes the cwd UNKNOWN (conservative: it may not leak out)
        elif sep_after == ")" and not pat_list:    # a `case` pattern's `)` closes no subshell
            depth = max(0, depth - 1)
            for var in [v for v, d in assigned_at.items() if d > depth]:
                env[var] = None                  # bash's outer value is not the one the subshell set
                del assigned_at[var]
        prev_sep = sep_after
        i = j + 1
    return calls


def _entry(path: str) -> str:
    """The directory entry `rm` removes: its parent resolved, its own last name NOT followed (r1 R1-4)."""
    head, tail = os.path.split(path.rstrip("/") or "/")     # never `normpath`: `link/..` is not `.` to the kernel
    if tail in ("", ".", ".."):
        return os.path.realpath(path)
    return os.path.join(os.path.realpath(head or "."), tail)


def _inside(path: str, root: str) -> bool:
    try:
        return os.path.commonpath([_entry(path), os.path.realpath(root)]) == os.path.realpath(root)
    except ValueError:
        return False


def _number(session: str) -> str:
    """The folder number Claude Code gives a session (measured, see the docstring's SCRATCH FOLDER)."""
    return f"{int.from_bytes(hashlib.sha256(session.encode()).digest()[:8], 'big') % 10**12:012d}"


def scratch_key(payload: dict, environ: dict[str, str]) -> tuple[str, str] | None:
    """(Claude Code's temp folder for this user, resolved; the session id), or None: then nothing is exempt. Both come
    from the hook's own payload and environment, which no word of the command can set."""
    session, tmp = payload.get("session_id"), environ.get("CLAUDE_CODE_TMPDIR") or ""
    if not isinstance(session, str) or not SESSION_ID.fullmatch(session) or not os.path.isabs(tmp):
        return None
    return os.path.realpath(os.path.join(tmp, f"claude-{os.getuid()}")), session


def scratch_dir(payload: dict, environ: dict[str, str]) -> str | None:
    """This session's scratch folder, to name it in a message."""
    key = scratch_key(payload, environ)
    return os.path.join(key[0], "s", _number(key[1]), "scratchpad") if key else None


def in_scratch(path: str, key: tuple[str, str] | None) -> bool:
    """THE one rule for "inside this session's own scratch folder" (backlog #1051), the folder itself included. Judged
    on the ENTRY `rm` removes, so a path that leaves through a link is outside."""
    if key is None:
        return False
    base, session = key
    parts = os.path.relpath(_entry(path), base).split(os.sep)[:3]
    return parts == ["s", _number(session), "scratchpad"] or parts[0] != ".." and parts[1:] == [session, "scratchpad"]


def _size(path: str) -> tuple[int, int]:
    """(bytes, files) under path, stopping early once past either cap."""
    if os.path.islink(path) or not os.path.isdir(path):
        return (os.lstat(path).st_size, 1)
    total, count = 0, 0
    for dirpath, dirnames, filenames in os.walk(path):
        for f in filenames + [d for d in dirnames if os.path.islink(os.path.join(dirpath, d))]:
            try:
                total += os.lstat(os.path.join(dirpath, f)).st_size
            except OSError:
                pass
            count += 1
            if total > MAX_BYTES or count > MAX_FILES:
                return (total, count)
    return (total, count)


def plan(payload: dict, environ: dict[str, str], root: str) -> list[str]:
    """The absolute paths to back up; raises Refuse or Unreadable."""
    ti = payload.get("tool_input")
    if not isinstance(ti, dict):
        raise Unreadable("`tool_input` is not an object")
    command = ti.get("command")
    if not isinstance(command, str):
        raise Unreadable("`command` is not a string")
    bare = re.sub(r"[\\'\"]", "", command)       # r2 R2-9: `-de""lete` is `-delete`
    no_rm = not mentions_rm(command) and "-delete" not in bare and "$" not in command    # `r$X` builds a name
    if no_rm and not re.search(r"[*?\[{]", bare):
        return []
    cwd = payload.get("cwd")
    if not isinstance(cwd, str) or not os.path.isabs(cwd):
        raise Unreadable("the payload has no absolute `cwd`")
    scratch = scratch_key(payload, environ)
    out: list[str] = []
    try:
        calls = rm_calls(command, cwd, environ, scratch)
    except (Unreadable, Refuse) as exc:
        if no_rm and not isinstance(exc, PatternName):
            return []     # read only for a pattern command name (`/bin/r? v`); anything else names no `rm`
        raise
    for targets, here in calls:
        if targets and targets[0] in (FIND, FIND_ODD):
            # a `find` that deletes: allowed only when it is plain and every start path is exempt (it needs no backup)
            starts = [t if os.path.isabs(t) else os.path.join(here, t) if here is not None else None for t in targets[1:]]
            ends = [p for t in starts if t is not None for p in (t, os.path.realpath(t))]    # -H, `link/`: where it LEADS
            if targets[0] == FIND_ODD or None in starts or not all(_inside(p, root) or in_scratch(p, scratch) for p in ends):
                raise Refuse("a `find` with `-delete` or an `rm` deletes targets the hook cannot see. In the session "
                             "scratchpad or the backup folder write it as `find /absolute/path [tests] -delete` or "
                             "`… -exec rm [options] {} \\;`: no relative path, `( )`, `$`, `{…}`, other command or output file, and any "
                             "redirection last, to `/dev/null` or a descriptor")
            continue
        for t in targets:
            # r7: ANY `[` in a target is refused, quoted, escaped or bare. The lexer drops quotes, so `"[a]"[bc]` (one
            # literal set, one active) and `[a\]-z]` (an escaped `]`) arrive in shapes no reading of bash's matching
            # recovers; four rounds running found a hole in the previous round's bracket reading (Phase 6 §4: a
            # refusal is the answer to a shape the hook cannot read). Backlog #686 (bash matches, a quote-keeping
            # lexer) is what turns these back into backups.
            if "[" in t:
                raise Refuse(f"a `[` in an rm target (`{t}`): bracket names and sets are refused until backlog #686 "
                             "lets bash read them")
            if not os.path.isabs(t):
                if here is None:
                    raise Refuse(f"the relative target `{t}` is in a folder the hook cannot know: a `cd`, `pushd`, `popd`, "
                                 "`eval` or `source` comes before it, or an option such as `env -C` or `sudo -D`; or `CDPATH` is set")
            lit = t if os.path.isabs(t) else os.path.join(here, t)       # r6 push-time: the NAME, unescaped
            pat = t if os.path.isabs(t) else os.path.join(glob.escape(here), t)   # Phase 6 P6-2: `cd app/[id]` is literal
            matches = (glob.glob(pat) if any(c in t for c in "*?") else []) + [lit]   # the lexer drops quotes: a
            for m in dict.fromkeys(matches):     # quoted `'a*'` is a literal name too, so read it both ways
                follow = m.endswith("/")         # `rm -r link/` deletes what the link points at, on macOS
                m = _entry(m)                    # the parent RESOLVED, so `lnk/../x` is where the kernel finds it
                if not os.path.lexists(m):
                    continue
                if follow and os.path.islink(m):
                    m = os.path.realpath(m)
                if _inside(m, root) or in_scratch(m, scratch):
                    continue
                out.append(m)
    total, count = 0, 0
    for p in out:
        b, c = _size(p)
        total, count = total + b, count + c
        if total > MAX_BYTES or count > MAX_FILES:
            raise Refuse(f"the targets are too large to back up on every call (over {MAX_BYTES >> 20} MB or "
                         f"{MAX_FILES} files)")
    return out


def back_up(paths: list[str], payload: dict, root: str, now: _dt.datetime) -> list[tuple[str, str]]:
    """Copy each path under root/<session>/<stamp>/; returns (original, copy) pairs. Raises Refuse on a failure."""
    session = re.sub(r"[^A-Za-z0-9_.-]", "_", str(payload.get("session_id") or "no-session"))
    dest_dir = os.path.join(root, session, now.strftime("%Y%m%d-%H%M%S-%f"))
    pairs = []
    for p in paths:
        dest = os.path.join(dest_dir, p.lstrip(os.sep))
        try:
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            if os.path.isdir(p) and not os.path.islink(p):
                shutil.copytree(p, dest, symlinks=True, dirs_exist_ok=True)
            else:
                shutil.copy2(p, dest, follow_symlinks=False)
        except OSError as exc:
            raise Refuse(f"the backup of `{p}` failed ({exc})")
        pairs.append((p, dest))
    try:
        with open(os.path.join(root, "log.jsonl"), "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"at": now.isoformat(timespec="seconds"), "session": session,
                                 "cwd": payload.get("cwd"), "command": payload["tool_input"]["command"],
                                 "copies": pairs}, ensure_ascii=False) + "\n")
    except OSError as exc:
        raise Refuse(f"the backup log could not be written ({exc})")
    return pairs


def prune(root: str, now: _dt.datetime) -> None:
    """Remove stamp directories older than KEEP_DAYS (they were backups made by this hook)."""
    cutoff = (now - _dt.timedelta(days=KEEP_DAYS)).strftime("%Y%m%d-%H%M%S")
    real_root = os.path.realpath(root)
    for sess in glob.glob(os.path.join(root, "*")):
        if os.path.islink(sess) or not os.path.isdir(sess):
            continue                    # a link here leads out of the root (r1 R1-5)
        for stamp in glob.glob(os.path.join(sess, "[0-9]" * 8 + "-*")):
            if os.path.islink(stamp) or os.path.dirname(os.path.dirname(os.path.realpath(stamp))) != real_root:
                continue
            if os.path.basename(stamp)[:15] < cutoff:
                shutil.rmtree(stamp, ignore_errors=True)


def decide(payload: object, environ: dict[str, str], root: str, now: _dt.datetime) -> str | None:
    """None to allow (after any backup), or a denial reason. Raises Unreadable for NOT CHECKED."""
    if not isinstance(payload, dict):
        raise Unreadable("the payload is not a JSON object")
    if payload.get("tool_name") != "Bash":
        return None
    try:
        paths = plan(payload, environ, root)
        if paths:
            back_up(paths, payload, root, now)
    except Refuse as exc:
        scratch = scratch_dir(payload, environ)
        where = (f"make temp dirs in this session's scratch folder with its literal path (`mktemp -d "
                 f"{shlex.quote(scratch + '/x.XXXX')}`); "
                 f"deletes inside that folder need no backup and have no size limit" if scratch else
                 "note that this session's scratch folder is not known here, so nothing is exempt")
        return (f"⛔ REFUSED (backlog #685): {exc}. An `rm` runs only after its targets are backed up, and this hook "
                f"could not do that. Write each target as a literal path (a variable assigned earlier in the SAME "
                f"command is fine), or {where}, "
                f"or copy the target under {root}/ yourself and delete it with `rm` on the literal path.")
    return None


def main(argv: list[str] | None = None, stdin_bytes: bytes | None = None, env: dict | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv == ["--self-test"]:
        return self_test()
    if argv != ["--hook"]:
        print("usage: check-rm-backup.py --hook | --self-test", file=sys.stderr)
        return 2
    environ = dict(os.environ if env is None else env)
    root = environ.get("RM_BACKUP_ROOT") or os.path.expanduser("~/.claude/rm-backups")
    now = _dt.datetime.now()
    try:
        raw = sys.stdin.buffer.read() if stdin_bytes is None else stdin_bytes
        try:
            payload = json.loads(raw.decode("utf-8", "replace"))
        except ValueError:
            raise Unreadable("the payload is not JSON")
        reason = decide(payload, environ, root, now)
    except Unreadable as exc:
        print(f"⚠ check-rm-backup: {exc}; this call was NOT CHECKED for an `rm` without a backup (backlog #685).",
              file=sys.stderr)
        return 1
    if reason:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                 "permissionDecisionReason": reason}}))
        return 0
    try:
        prune(root, now)
    except OSError:
        pass
    return 0


def self_test() -> int:
    """The suite, inside `fixture_git.isolated()` (backlog #382): the repo's rule for every suite."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    failures = []
    passed = 0

    def case(name: str, got: object, want: object) -> None:
        nonlocal passed
        if got == want:
            passed += 1
        else:
            failures.append(f"[FAIL] {name}: got {got!r}, want {want!r}")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = os.path.realpath(tmp)
        work = os.path.join(tmp, "repo", "sub")
        root = os.path.join(tmp, "backups")
        # two MEASURED pairs (backlog #1051): the session id, and the folder number Claude Code gave that session
        sid, number = "16dc5032-f2c7-4d06-ba4d-bff2c5ea6bee", "642214957085"
        sid2, number2 = "24da9b92-6597-4350-af08-f7b090df154a", "001930516083"
        base = os.path.join(tmp, "ctmp", f"claude-{os.getuid()}")
        scratch = os.path.join(base, "s", number, "scratchpad")
        scratch2 = os.path.join(base, "s", number2, "scratchpad")
        for d in (work, scratch, scratch2, os.path.join(work, "dir", "inner")):
            os.makedirs(d, exist_ok=True)
        for f, body in (("a.tmp", "A"), ("b.txt", "B"), ("dir/inner/c", "C")):
            Path(work, f).write_text(body)
        Path(tmp, "repo", "x.tmp").write_text("X")
        Path(scratch, "s.txt").write_text("S")
        Path(scratch2, "s.txt").write_text("S2")
        os.symlink(os.path.join(work, "b.txt"), os.path.join(work, "link"))
        now = _dt.datetime(2026, 11, 20, 16, 0, 0)
        env = {"HOME": tmp, "KNOWN": work, "CLAUDE_CODE_TMPDIR": os.path.join(tmp, "ctmp")}

        def pay(command, tool="Bash", cwd=work):
            return {"tool_name": tool, "session_id": sid, "cwd": cwd, "tool_input": {"command": command}}

        def targets(command, cwd=work, environ=env):
            try:
                return sorted(os.path.relpath(p, tmp) for p in plan(pay(command, cwd=cwd), environ, root))
            except Refuse:
                return "refused"
            except Unreadable:
                return "not checked"
            except Exception as exc:     # r2 R2-12: a crash is a red CASE, not a dead suite
                return f"crashed: {type(exc).__name__}"

        def as_session(session, command):
            try:
                return sorted(os.path.relpath(p, tmp) for p in plan({**pay(command), "session_id": session}, env, root))
            except TypeError:     # a crash is a red CASE, not a dead suite
                return "crashed"
        rel, rel2 = os.path.relpath(scratch, tmp), os.path.relpath(scratch2, tmp)

        # ── which `rm`s are seen, and what they back up
        case("the measured failure: `rm ../x.tmp` from a subdirectory is backed up",
             targets("rm ../x.tmp"), ["repo/x.tmp"])
        case("an `rm` appended to a longer command is seen (the 11-20 shape)",
             targets("python3 x.py --self-test | tail -1; rm -f a.tmp b.txt"), ["repo/sub/a.tmp", "repo/sub/b.txt"])
        case("an `rm` after `&&`, `||`, `|` and a newline is seen",
             targets("true && rm a.tmp\nfalse || rm b.txt"), ["repo/sub/a.tmp", "repo/sub/b.txt"])
        case("`rm -rf dir` backs up the directory", targets("rm -rf dir"), ["repo/sub/dir"])
        case("options are not targets; `--` ends them", targets("rm -f -- -f a.tmp"), ["repo/sub/a.tmp"])
        case("an absolute target", targets(f"rm {work}/b.txt"), ["repo/sub/b.txt"])
        case("a glob is expanded relative to the cwd", targets("rm *.tmp"), ["repo/sub/a.tmp"])
        case("a missing target, and a glob matching nothing, need no backup", targets("rm -f nope.txt *.zzz"), [])
        case("a target in this session's scratchpad needs no backup", targets(f"rm {scratch}/s.txt"), [])
        case("a target in ANOTHER session's scratchpad is backed up",
             [as_session(s, f"rm {d}/s.txt") for s in (sid, sid2) for d in (scratch, scratch2)],
             [[], [f"{rel2}/s.txt"], [f"{rel}/s.txt"], []])
        # ── backlog #1051: which folder is this session's own scratch, each case with its protected side
        case("the scratch folder's number is computed from the session id, as measured on two sessions (backlog #1051)",
             [scratch_dir({"session_id": s}, env) for s in (sid, sid2)], [scratch, scratch2])
        for d in (scratch, scratch2, work):
            os.makedirs(os.path.join(d, "big"))
            for n in "12":
                Path(d, "big", n).write_text(n)
        global MAX_FILES
        saved, MAX_FILES = MAX_FILES, 1
        try:
            case("a tree over the cap is allowed in this session's scratch only (backlog #1051)",
                 [targets(f"rm -rf {d}/big") for d in (scratch, scratch2, work)], [[], "refused", "refused"])
        finally:
            MAX_FILES = saved
        case("`find -delete` in another session's scratch, or from the parent of this one's, is refused (backlog #1051)",
             [targets(f"find {d} -delete") for d in (scratch, scratch2, os.path.dirname(scratch), base)],
             [[]] + ["refused"] * 3)
        # what a `find` in the scratch folder may run (backlog #1051): each refusal beside the plain form, allowed
        def finds(*tails, cwd=work):
            return [targets("find " + t.replace("S/", scratch + "/").replace("W/", work + "/"), cwd=cwd) for t in tails]
        case("a `find` in the scratch folder may delete with `-delete` or `-exec rm [options] {}` (backlog #1051)",
             finds("S/ -delete", "S/ -type f -exec rm -rf {} \\;", "S/ -exec rm {} ';'", "S/ -execdir rm -f -- {} +",
                   "S/ -exec rm {} \\; -o -exec rm -r {} +", "-H S/ -delete"), [[]] * 6)
        case("a scratch `find` whose `-exec rm` names an outside path is refused, each exec form (backlog #1051)",
             finds(*(f"S/ {x} rm -rf W/dir \\;" for x in ("-exec", "-execdir", "-ok", "-okdir"))), ["refused"] * 4)
        case("every exec clause of a scratch `find` must be plain, beside `-delete` too (backlog #1051)",
             finds("S/ -exec rm {} \\; -exec rm -rf W/dir \\;", "S/ -delete -exec rm -rf W/dir \\;",
                   "S/ -exec rm {} \\; -exec sh -c 'rm -rf W/dir' \\;"), ["refused"] * 3)
        case("`{}` with a prefix, a suffix or a second operand is refused in a scratch `find` (backlog #1051)",
             finds("S/ -exec rm -rf {}/../../x \\;", "S/ -exec rm -rf W/{} \\;", "S/ -exec rm -rf {} W/dir \\;",
                   "S/ -exec rm -rf W/dir {} +", "S/ -exec rm -- -x {} \\;", "S/ -exec rm - {} \\;"), ["refused"] * 6)
        case("a wrapped `rm` in a scratch `find` is refused (backlog #1051)",
             finds("S/ -exec sudo rm {} \\;", "S/ -exec sh -c 'x' rm \\;"), ["refused"] * 2)
        case("an `rm` in quoted text that no shell runs is not seen, in the scratch folder as outside it (backlog #1051)",
             finds("S/ -exec python3 -c 'print(\"rm x\")' \\;", "S/ -exec grep -l 'rm x' {} \\;",
                   "W/ -exec grep -l 'rm x' {} \\;"), [[]] * 3)
        case("a `find` that runs a shell on text holding an `rm` or a `-delete` is refused, wherever it starts (backlog #1068)",
             finds("W/ -exec sh -c 'rm x' \\;", "S/ -execdir /bin/bash -c 'rm \"$1\"' _ {} \\;", "W/ -ok env zsh -ec 'a;rm x' \\;",
                   "W/ -exec sh -c 'find \"$1\" -de\"\"lete' _ {} +"), ["refused"] * 4)
        case("a `find` that runs a shell on text holding neither is allowed (backlog #1068)",
             finds("W/ -exec sh -c 'wc -l \"$1\"' _ {} \\;", "W/ -name 'rm x' -exec sh -c 'echo confirm' \\;",
                   "W/sh -name 'rm x'"), [[]] * 3)
        case("a `find` that runs `csh`, `tcsh` or `fish` on text holding an `rm` is refused (backlog #1068)",
             finds(*(f"W/ -exec {s} -c 'rm x' \\;" for s in ("/bin/csh", "tcsh", "fish"))), ["refused"] * 3)
        case("a `find` that runs a program which never runs its arguments is allowed, a shell's name among them or not (backlog #1068)",
             finds("W/ -exec grep -e sh -e 'rm x' {} \\;", "W/ -execdir /usr/bin/grep -e bash -e 'x -delete' {} +",
                   "W/ -exec chmod +x {} + -exec grep -e sh -e 'rm x' {} +",
                   "W/ -exec grep -e x {} + -name sh -name 'rm x'"), [[]] * 4)
        case("a `find` that runs such a program and then a shell on text holding an `rm` is refused (backlog #1068)",
             finds("W/ -exec cat {} \\; -exec sh -c 'rm x' \\;", "W/ -exec cat {} + -exec sh -c 'rm x' \\;",
                   "W/ -exec sh -c 'rm x' \\; -exec cat {} \\;"), ["refused"] * 3)
        case("no `-exec` is left unread where its end is not certain (backlog #1068)",
             finds(*(f"W/ -exec cat {c} sh -c 'rm x' \\;" for c in (
                 "{} >out + -exec", "$X", "`x`", "{\\;,a}", "[\\;]", "* -name", "{} -exec")), "W/ -exec cat sh -c 'rm x'"),
             ["refused"] * 8)
        case("the words after an `-exec` are read from the first one the shell may expand (backlog #1068)",
             finds("W/ -exec cat {} \\; $X sh -c 'rm x' \\;"), ["refused"])
        case("a `find` or an `xargs` that runs a program which can run its arguments is refused (backlog #1068)",
             finds("W/ -exec git bisect run sh -c 'rm x' \\;")
             + [targets(f"ls | xargs {c} sh 'rm x'") for c in ("git bisect run", "gh alias set x --shell", "rg --pre", "man -P",
                                                              "sort --compress-program", "awk", "sed", "less", "./cat")],
             ["refused"] * 10)
        case("the words after an `-ok … {} +` are read too, where GNU `find` goes on to the `;` (backlog #1068)",
             finds("W/ -ok foo {} + sh -c 'rm x' \\;"), ["refused"])
        case("a word the shell still expands is refused in a scratch `find` (backlog #1051)",
             finds("S/ -delete $X", "S/ -delete $(cat x)", "S/ -delete {-exec,rm,W/dir}"), ["refused"] * 3)
        case("a `find` is read past an unquoted `$(…)`, backquotes or `<(…)` among its words (backlog #1068)",
             finds("W/$(echo x) -delete", "W/`echo x` -delete", "W/ -newer <(echo x) -delete", "S/ -newer <(echo x) -delete",
                   "W/$(echo x; (echo y)) -type f$(echo) -exec rm {} \\;", "W/$((1+1)) -exec sh -c 'rm x' \\;"), ["refused"] * 6)
        case("an `xargs` is read past an unquoted `$(…)` among its options (backlog #1068)",
             targets("ls | xargs -P$(nproc) rm"), "refused")
        case("a `find` with a `$(…)` that deletes nothing is allowed, whatever the next command says (backlog #1068)",
             finds("W/$(echo x) -name rm", "W/$(echo x); echo -delete", "W/$(echo x) | grep -- -delete")
             + [targets(f"echo $(find {work}/$(echo x)) -delete")], [[]] * 4)
        case("a brace list with a quoted `}` is refused in a scratch `find`, as a start and as a test (backlog #1051)",
             finds('{"}",W/dir} -delete', 'S/1/{"}",../../../dir} -delete',
                   'S/ -delete -name {"}",-exec} rm -rf W/dir \\;', "S/ -name {} -delete"), ["refused"] * 3 + [[]])
        case("a scratch `find` that writes a file is refused, each of the four tests (backlog #1051)",
             finds(*(f"S/ {x} W/b.txt -delete" for x in ("-fprint", "-fprint0", "-fls", "-fprintf"))), ["refused"] * 4)
        case("`+` ends an `-exec`, not an `-ok`: the words after it are deleted too (backlog #1051)",
             finds(*(f"S/ {x} rm -rf {{}} + W/dir \\;" for x in ("-ok", "-okdir")), "S/ -ok rm {} \\;"),
             ["refused"] * 2 + [[]])
        os.symlink(os.path.join(work, "dir"), os.path.join(scratch, "out"))
        case("a glob in a scratch `find` start is refused: a match may be a link leading outside (backlog #1051)",
             finds("S/*/ -delete", "S/o?t/ -delete", "S/[o]ut/ -delete") + [targets(f"G='*/'; find {scratch}/$G -delete")],
             ["refused"] * 4)
        os.remove(os.path.join(scratch, "out"))
        case("a scratch `find` that follows links is refused (backlog #1051)",
             finds("-L S/ -delete", "S/ -follow -delete", "-HL S/ -exec rm {} \\;")
             + [targets("X=-L; find $X . -delete", cwd=scratch)], ["refused"] * 4)
        case("a `find` run in the scratch folder must write its start path: `-files0-from`, `--`, `-O3` hide it (backlog #1051)",
             finds("-files0-from list -delete", "-- W/ -delete", "-O3 W/ -delete", cwd=scratch), ["refused"] * 3)
        case("a relative start is refused wherever the hook believes the shell is, an absolute one is not (backlog #1051)",
             [targets(c.replace("S/", scratch + "/"), cwd=scratch) for c in (
                 "find . -delete", "cd S/ && find ~-/dir -delete", "cd S/none/..; find . -delete",
                 f"CDPATH={work}; cd dir && find . -delete", f"env -C {work} find . -delete",
                 f"Y=$(echo cd); $Y {work}; find . -delete", "cd S/ && find ~user/x -delete", "find S/ s.txt -delete",
                 f"cd {work}; find S/ -delete")], ["refused"] * 8 + [[]])
        case("a start written with a variable is refused: `$PWD` is as much a guess as a relative path (backlog #1051)",
             [targets(c, cwd=scratch) for c in (
                 f"Y=$(echo cd); $Y {work}; find $PWD -delete", f"cd {scratch}/none/..; find ${{PWD}}/x -delete",
                 f"CDPATH={work}; cd dir && find $OLDPWD -delete", "D=$PWD; find $D -delete", f"X=dir; find {scratch}/$X -delete",
                 f'find "{scratch}/$(echo x)" -delete')], ["refused"] * 6)
        os.makedirs(os.path.join(root, "x"))
        case("a plain `find` in the backup root is allowed; with one start outside it is refused (backlog #1051)",
             [targets(f"find {root}/x {t}") for t in ("-delete", "-exec rm -rf {} \\;", f"{work}/dir -delete")],
             [[], [], "refused"])
        case("a `find` in the backup root that is not plain is refused, as in the scratch folder (backlog #1068)",
             [targets(f"find {root}/{t}") for t in (f"x -exec rm -rf {work}/dir \\;", "x -exec rm -rf {}/../../y \\;",
                                                    "* -delete", f"x -delete > {work}/b.txt")]
             + [targets("find . -delete", cwd=os.path.join(root, "x"))], ["refused"] * 5)
        shutil.rmtree(root)
        case("the scratch folder's parents are backed up, its content is not (backlog #1051)",
             [targets(f"rm -rf {d}") for d in (f"{scratch}/big", f"{scratch}/..", os.path.dirname(scratch), f"{base}/s")],
             [[], [os.path.dirname(rel)], [os.path.dirname(rel)], [os.path.dirname(os.path.dirname(rel))]])
        os.symlink(os.path.join(work, "dir"), os.path.join(scratch, "out"))
        case("a link in the scratch folder is removed freely; what it leads to outside is backed up (backlog #1051)",
             [targets(f"rm {scratch}/out"), targets(f"rm -rf {scratch}/out/"), targets(f"rm {scratch}/out/inner/c"),
              in_scratch(f"{scratch}/out/inner/c", scratch_key(pay(""), env))],
             [[], ["repo/sub/dir"], ["repo/sub/dir/inner/c"], False])
        os.remove(os.path.join(scratch, "out"))
        os.rename(scratch, scratch + ".aside")
        os.symlink(work, scratch)
        case("a scratch folder replaced by a link does not exempt what the link leads to (backlog #1051)",
             targets(f"rm {scratch}/a.tmp"), ["repo/sub/a.tmp"])
        os.remove(scratch)
        os.rename(scratch + ".aside", scratch)
        fake = os.path.join(tmp, "fake")
        alike = [os.path.join(fake, f"claude-{os.getuid()}", "s", number, "scratchpad"),
                 os.path.join(work, "s", number, "scratchpad"), os.path.join(work, sid, "scratchpad"),
                 os.path.join(tmp, "ctmp", f"claude-{os.getuid() + 1}", "s", number, "scratchpad"),
                 os.path.join(base, "s", number, "other", "scratchpad"), os.path.join(tmp, "ctmp", sid, "scratchpad")]
        for d in alike:
            os.makedirs(d)
            Path(d, "f").write_text("F")
        case("a path that only looks like the scratch folder is backed up (backlog #1051)",
             [targets(f"rm {d}/f") for d in alike], [[os.path.relpath(d, tmp) + "/f"] for d in alike])
        case("a variable set inside the command never moves the scratch folder; the hook's own does (backlog #1051)",
             [targets(f"CLAUDE_CODE_TMPDIR={fake} rm {alike[0]}/f"),
              targets(f"CLAUDE_CODE_TMPDIR={fake}; rm {alike[0]}/f"),
              targets(f"export CLAUDE_CODE_TMPDIR={fake} CLAUDE_CODE_SESSION_ID={sid2}; rm {scratch2}/s.txt"),
              targets(f"rm {alike[0]}/f", environ={**env, "CLAUDE_CODE_TMPDIR": fake})],
             [[os.path.relpath(alike[0], tmp) + "/f"]] * 2 + [[f"{rel2}/s.txt"], []])
        case("a missing, empty or relative temp folder in the hook's environment exempts nothing (backlog #1051)",
             [targets(f"rm {scratch}/s.txt", environ=e) for e in
              ({"HOME": tmp}, {**env, "CLAUDE_CODE_TMPDIR": ""},
               {**env, "CLAUDE_CODE_TMPDIR": os.path.relpath(os.path.join(tmp, "ctmp"))})], [[f"{rel}/s.txt"]] * 3)
        odd = ["", None, 7, "x", "..", sid.upper(), sid + "\n"]
        for s in odd:       # the folder a careless reading of that id would exempt
            Path(_made(os.path.join(base, "s", _number(str(s)), "scratchpad")), "f").write_text("F")
        case("a missing or malformed session id exempts nothing (backlog #1051)",
             [as_session(s, f"rm {base}/s/{_number(str(s))}/scratchpad/f") for s in odd],
             [[os.path.relpath(base, tmp) + f"/s/{_number(str(s))}/scratchpad/f"] for s in odd])
        olds = [Path(_made(os.path.join(base, "-a-project", s, "scratchpad")), "f") for s in (sid, sid2)]
        for f in olds:
            f.write_text("F")
        case("the older folder form, named by the full session id, is exempt for its own session only (backlog #1051)",
             [targets(f"rm {f}") for f in olds], [[], [os.path.relpath(olds[1], tmp)]])
        case("a `mktemp` template in another session's scratch is unknown (backlog #1051)",
             [targets(f"T=$(mktemp -d {d}/x.XXXX); rm -rf $T") for d in (scratch, scratch2)], [[], "refused"])
        odd = os.path.join(tmp, "t $NO 'q")
        hint = decide(pay("rm $(x)"), {**env, "CLAUDE_CODE_TMPDIR": odd}, root, _dt.datetime(2026, 11, 20))
        case("the `mktemp` line in a refusal, read by a shell, names the folder letter for letter (backlog #1051, r2)",
             "`mktemp -d '" + str(scratch_dir(pay("x"), {**env, "CLAUDE_CODE_TMPDIR": odd})).replace("'", "'\"'\"'")
             + "/x.XXXX'`" in (hint or ""), True)
        case("a `find` over this session's scratch and the backup folder together is exempt; with a third it is refused "
             "(backlog #1051, r2)",
             [targets(f"find {root}/x {scratch} -delete"), targets(f"find {root}/x {scratch} {work}/dir -delete")],
             [[], "refused"])
        case("a scratch `find` that writes its output to a file is refused; to `/dev/null` or a descriptor it is not "
             "(backlog #1051, r2)",
             [targets(f"find {scratch} -delete {r}") for r in
              (f"> {work}/c.txt", f"2> {work}/c.txt", f">> {work}/c.txt", f">| {work}/c.txt", f"&> {work}/c.txt",
               f">& {work}/c.txt", "> /dev/null", "2>/dev/null", "2>&1", "> /dev/null 2>&1", ">&-")],
             ["refused"] * 6 + [[]] * 5)
        case("a scratch `find` with an output file before it or between its words is refused (backlog #1051, r2)",
             [targets(c) for c in (f"> {work}/c.txt find {scratch} -delete", f"find {scratch} > {work}/c.txt -delete",
                                   f"find {scratch} -name x > {work}/c.txt -delete")], ["refused"] * 3)
        os.symlink(os.path.join(work, "a.tmp"), os.path.join(scratch, "out-link"))
        case("a scratch `find` whose output file is INSIDE the scratch folder is refused too: a name there can be a link "
             "out, which `>` follows and `rm` does not (backlog #1051, Phase 6)",
             [targets(f"find {scratch}/d6 -delete {r}") for r in
              (f"> {scratch}/out", f"> {scratch}/out-link", f">> {scratch}/out-l*")], ["refused"] * 3)
        os.remove(os.path.join(scratch, "out-link"))
        other = {**pay(""), "session_id": sid[:-1] + ("0" if sid[-1] != "0" else "1")}
        case("the scratch folder belongs to one session and one temp folder (backlog #1051)",
             [in_scratch(f"{scratch}/a", scratch_key(p, e)) for p, e in
              ((pay(""), env), (other, env), (pay(""), {**env, "CLAUDE_CODE_TMPDIR": work}), (pay(""), {}))]
             + [in_scratch(f"{work}/a", scratch_key(pay(""), env))], [True] + [False] * 4)
        case("a refusal names this session's scratch folder, or says it is not known (backlog #1051)",
             [f'mktemp -d {shlex.quote(scratch + "/x.XXXX")}`' in decide(pay("rm $(x)"), env, root, _dt.datetime(2026, 11, 20)),
              "not known" in decide(pay("rm $(x)"), {"HOME": tmp}, root, _dt.datetime(2026, 11, 20)),
              "not known" in decide(pay("rm $(x)"), env, root, _dt.datetime(2026, 11, 20))], [True, True, False])
        case("`sudo rm`, `command rm`, `\\rm` and `/bin/rm` are seen",
             targets("sudo rm a.tmp; command rm b.txt; \\rm ../x.tmp; /bin/rm dir/inner/c"),
             ["repo/sub/a.tmp", "repo/sub/b.txt", "repo/sub/dir/inner/c", "repo/x.tmp"])
        case("`NAME=value` before an `rm` is skipped, and `env -i rm`", targets("LC_ALL=C rm a.tmp; env -i rm b.txt"),
             ["repo/sub/a.tmp", "repo/sub/b.txt"])
        case("a variable assigned earlier in the command is expanded", targets("D=dir; rm -r $D/inner"),
             ["repo/sub/dir/inner"])
        case("a variable from the environment, and `${VAR}`", targets("rm ${KNOWN}/a.tmp $KNOWN/b.txt"),
             ["repo/sub/a.tmp", "repo/sub/b.txt"])
        case("`~` is expanded", targets("rm ~/repo/x.tmp"), ["repo/x.tmp"])
        case("a top-level `cd` is followed", targets(f"cd {tmp}/repo && rm x.tmp"), ["repo/x.tmp"])
        case("`cd ..; rm` is followed", targets("cd ..; rm x.tmp"), ["repo/x.tmp"])
        case("a symlink is backed up as the link, its referent is not counted twice", targets("rm link"),
             ["repo/sub/link"])

        # ── what is NOT an `rm`
        case("`git rm` is not an `rm`", targets("git rm -q a.tmp"), [])
        case("an `rm` inside a quoted string is not a command", targets("trap 'rm -f a.tmp' EXIT; echo 'rm b.txt'"), [])
        case("`rm` as an argument is not a command", targets("grep -n rm a.tmp; echo rm b.txt"), [])
        case("a word containing rm is not rm (`rmdir`, `perms`, `rm.sh`)", targets("rmdir dir/inner; ./rm.sh a.tmp"), [])
        case("a heredoc body is data, not commands",
             targets("cat > m.txt <<'EOF'\nrm a.tmp\n$(rm b.txt)\nEOF\necho done"), [])
        case("a command after a heredoc is still read",
             targets("cat > m.txt <<EOF\nhello\nEOF\nrm a.tmp"), ["repo/sub/a.tmp"])
        case("a comment is not a command", targets("echo hi  # then rm a.tmp"), [])
        case("an escaped blank ends no word: `\\ #` opens no comment (r1 R1-1)",
             targets("echo foo\\ #; rm a.tmp"), ["repo/sub/a.tmp"])
        case("an unquoted heredoc's command substitution with `rm` is refused; a quoted one is data (r1 R1-2)",
             [targets("cat <<EOF\n$(rm a.tmp)\nEOF"), targets("cat <<'EOF'\n$(rm a.tmp)\nEOF")],
             ["refused", []])
        case("`rm` inside a double-quoted substitution is refused; a backtick one is read (r1)",
             [targets('echo "$(rm a.tmp)"'), targets("echo `rm a.tmp`")], ["refused", ["repo/sub/a.tmp"]])
        case("a wrapper's option values do not hide `rm` (r1 R1-6, push-time S1)",
             targets("sudo -u root rm a.tmp; timeout 5 rm b.txt; nice -n 5 rm ../x.tmp"),
             ["repo/sub/a.tmp", "repo/sub/b.txt", "repo/x.tmp"])
        case("a quote inside a substitution ends no outer string; `r$X` inside one is parsed, not grepped",
             [targets('echo "$(echo "x"; rm a.tmp)"'), targets('echo "$(X=m; r$X a.tmp)"'),
              targets('echo "$(git log --oneline | grep rm)"'), targets("cat <<EOF\n$(date) rm\nEOF")],
             ["refused", "refused", [], []])
        case("`function f { rm x; }` and `find -LH` are seen",
             [targets("function f { rm a.tmp; }"), targets(f"find -LH {scratch} -delete"), targets(f"find -H {scratch} -delete")],
             [["repo/sub/a.tmp"], "refused", []])
        case("`rm` as data to a command that never runs it is not a call", targets("echo rm b.txt; git rm a.tmp"), [])
        case("ANSI-C `$'…'` and quote tricks spell `rm` and are seen (push-time S2)",
             targets("$'rm' a.tmp; $'\\x72m' b.txt; r\\m ../x.tmp"), ["repo/sub/a.tmp", "repo/sub/b.txt", "repo/x.tmp"])
        case("a command name from a known variable is expanded", targets("X=rm; $X a.tmp"), ["repo/sub/a.tmp"])
        case("a variable set in a subshell or a pipeline part is not the outer one (push-time S3)",
             [targets("( X=a.tmp ); rm $X"), targets("X=a.tmp | true; rm $X"), targets("( X=a.tmp; rm $X )")],
             ["refused", "refused", ["repo/sub/a.tmp"]])
        case("`find -L` is refused; `find -H` outside the scratchpad is refused (r2 R2-13)",
             [targets("find -L . -delete"), targets("find -H dir -delete")], ["refused", "refused"])
        case("a `#` inside a word opens no comment (the 11-20 security review)",
             targets("echo a#b; rm a.tmp"), ["repo/sub/a.tmp"])
        case("`<<<` and a quoted `<<` open no heredoc (the 11-20 security review)",
             [targets("cat <<<EOF\nrm a.tmp\nEOF"), targets('echo "<<EOF"\nrm b.txt\nEOF')],
             [["repo/sub/a.tmp"], ["repo/sub/b.txt"]])
        os.symlink(os.path.join(work, "dir"), os.path.join(work, "into-root"))
        case("a link OUTSIDE the backup root to a path inside it is backed up as the link (r1 R1-4)",
             sorted(plan(pay("rm into-root"), env, os.path.join(work, "dir"))), [os.path.join(work, "into-root")])
        case("`rm -r link/` backs up what the link points at (macOS follows it)",
             sorted(os.path.relpath(p, tmp) for p in plan(pay("rm -r into-root/"), env, root)), ["repo/sub/dir"])
        os.remove(os.path.join(work, "into-root"))
        os.symlink(os.path.join(work, "dir", "inner"), os.path.join(work, "lnk"))
        case("`lnk/../x` is found where the kernel finds it, past the link, not lexically",
             sorted(os.path.relpath(p, tmp) for p in plan(pay("rm lnk/../inner/c"), env, root)), ["repo/sub/dir/inner/c"])
        os.remove(os.path.join(work, "lnk"))
        case("a target inside the backup root needs no backup",
             sorted(plan(pay("rm -r dir/inner"), env, os.path.join(work, "dir"))), [])
        case("a non-Bash tool is allowed without reading",
             decide(pay("rm a.tmp", tool="Read"), env, root, now), None)

        # ── what is refused: the targets cannot be seen
        case("a command substitution target is refused", targets("rm $(cat list)"), "refused")
        case("an unknown variable is refused", targets("rm $NOPE/a.tmp"), "refused")
        case("a brace list and a brace range are refused", [targets("rm {a.tmp,b.txt}"), targets("rm f{1..3}")],
             ["refused", "refused"])
        case("a variable from a command substitution is refused", targets("T=$(ls -d x*); rm -f $T"),
             "refused")
        case("`xargs rm` is refused", targets("ls | xargs rm"), "refused")
        case("an `xargs` that runs a `find -delete`, or a shell on text holding an `rm`, is refused (backlog #1068)",
             [targets(f"echo {work}/ | {c}") for c in ("xargs -I% find % -delete", "xargs -0 /usr/bin/find . -type f -delete",
                                                       "xargs -I% sh -c 'rm %'")], ["refused"] * 3)
        case("an `xargs` that runs a `find` with no `-delete`, or only looks for the word, is allowed (backlog #1068)",
             [targets(f"ls | {c}") for c in ("xargs -I% find % -name rm.txt", "xargs ack -l -- -delete",
                                             "xargs grep -n 'rm x'")], [[]] * 3)
        case("an `xargs` that runs a program which never runs its arguments is allowed, a shell's name among them or not (backlog #1068)",
             [targets(f"ls | {c}") for c in ("xargs grep -e sh -e 'rm x'", "xargs grep -l -e find -e -delete")], [[]] * 2)
        case("such a program is found after the options of `xargs` (backlog #1068)",
             [targets(f"ls | {c} grep -e sh -e 'rm x'") for c in (
                 "xargs -0 -n 5 -P4 -I %", "/usr/bin/xargs --null --max-args 5")], [[]] * 2)
        case("a word that an option of `xargs` takes is not the program: the shell after it is refused (backlog #1068)",
             [targets(f"ls | xargs {c} cat sh -c 'rm x'") for c in ("-I", "-a")], ["refused"] * 2)
        case("no wrapper is looked through: the words after it are read for a shell (backlog #1068)",
             [targets(f"ls | xargs {c} cat sh -c 'rm x'") for c in (
                 "-I cat xargs", "-I A=b env A=b", "env -S", "sudo -n", "nice -n 5", "timeout -s KILL 5", "time -p",
                 "command -p", "nohup")]
             + finds(*(f"W/ -exec {c} cat sh -c 'rm x' \\;" for c in ("xargs", "env", "timeout {}"))), ["refused"] * 12)
        case("a shell is refused where the hook cannot tell which word is the program (backlog #1068)",
             [targets(f"ls | {c} cat sh -c 'rm x'") for c in (
                 "xargs -I >cat %", "R='a -I'; xargs -I $R", "xargs -I ?", "xargs --unknown", "./xargs")],
             ["refused"] * 5)
        case("a brace list, a bracket glob or a backquote before the program leaves it unknown (backlog #1068)",
             [targets(f"ls | xargs {c} cat sh -c 'rm x'") for c in ("-I{a,}", "-I {a,}", "-I [ab]", '-I "`x`"')], ["refused"] * 4)
        case("the program is unknown where `xargs -I` or `-J` puts other text in it (backlog #1068)",
             [targets(f"ls | xargs {c} cat sh -c 'rm x'") for c in ("-I cat", "-I ca", "-J cat")], ["refused"] * 3)
        case("`{}` for `xargs -I` is no doubt, and neither is what follows the program (backlog #1068)",
             [targets(f"ls | xargs {c} grep -e sh -e 'rm x' {{}} *") for c in ("-I{}", "-I {}")], [[]] * 2)
        case("`/usr/bin/xargs rm`, `/usr/bin/find -delete` and `-exec sudo rm` are refused (r1 Claude probe)",
             [targets("/usr/bin/xargs rm < list"), targets("/usr/bin/find . -delete"),
              targets("find . -exec sudo rm {} \\;")], ["refused", "refused", "refused"])
        case("arithmetic `<<` is a shift, not a heredoc: the `rm` after it is seen (r1 Claude probe)",
             [targets("x=1; y=2; echo $((x<<y))\nrm a.tmp"), targets("(( z = x << y ))\nrm a.tmp"),
              targets("echo $[x<<y]\nrm a.tmp")], [["repo/sub/a.tmp"]] * 3)
        Path(work, "a[1].txt").write_text("L")
        case("arithmetic counts only its own bracket and reads its substitutions, unclosed too (push-time review)",
             [targets("(( a[1] )); cat <<'X'\nrm a.tmp\nX"), targets('(( x; echo "$(rm a.tmp)"'), targets("echo $(( $(rm a.tmp) ))")],
             [[], "refused", "refused"])
        case("an unquoted heredoc body is read whole: a `$(` spanning lines, a body with no delimiter (push-time review)",
             [targets("cat <<EOF\n$(\nrm a.tmp\n)\nEOF"), targets("cat <<EOF\n$(rm a.tmp)")], ["refused", "refused"])
        os.symlink(os.path.join(work, "dir"), os.path.join(scratch, "out"))
        case("a `find` start that follows a link is judged where it LEADS (push-time review)",
             [targets(f"find -H {scratch}/out -delete"), targets(f"find {scratch}/out/ -delete"),
             ], ["refused"] * 2)
        os.remove(os.path.join(scratch, "out"))
        os.makedirs(os.path.join(work, "h", "[^a"))
        for n in ("a", "b", "k", "!", "^", "]", "[a]b", "ab", "[a][bc]", "a-z]"):
            Path(work, "h", n).write_text(n)
        Path(work, "h", "[^a", "b]one").write_text("B")
        case("r7: a quoted set beside an active one, and an escaped `]` hiding a range, are refused (R7-1 `\"[a]\"[bc]`, R7-2 `[a\\]-z]`)",
             [targets('rm -- h/"[a]"[bc]'), targets("rm -- h/[a\\]-z]")], ["refused"] * 2)
        case("every `[` in a target is refused, bare, quoted or escaped (r7: bracket names and sets wait for backlog #686)",
             [targets("rm -f h/[a-z]*"), targets('rm -f "h/[^a/"*'), targets("rm -f -- h/[a\\-z]x"),
              targets("rm -f h/[\\!a-]"), targets("rm -f h/?[k]"), targets("rm -f h/[!]-z]"),
              targets("rm -f h/[^k]"), targets("rm -f h/[\\!a]"), targets("rm -f h/[[:alpha:]]"),
              targets("rm -f h/[!a][!a][!a][!a][!a]"), targets("rm -f h/[][:alpha:]]"), targets("rm -f h/[k^]"),
              targets("rm -f h/[!]^]"), targets("rm -f h/[^a/b]one"), targets("rm -f 'a[1].txt'"),
              targets("rm -f a\\[1].txt"), targets('rm -f $\'a\\x5b1].txt\'')], ["refused"] * 17)
        os.makedirs(os.path.join(work, "app", "[id]"))
        Path(work, "app", "[id]", "x.bak").write_text("X")
        Path(work, "app", "i").write_text("I")
        case("a Next.js route directory as a target is refused, quoted or escaped (r7)",
             [targets('rm -rf "app/[id]"'), targets("rm -f app/\\[id\\]/x.bak"), targets("rm -f app/[id]/x.bak")],
             ["refused"] * 3)
        case("a bracketed working directory is a literal path, not a set (Phase 6 P6-2)",
             targets('cd "app/[id]" && rm -f *.bak'), ["repo/sub/app/[id]/x.bak"])
        case("a plain name inside a bracketed working directory is backed up as that name (r6 push-time review)",
             targets('cd "app/[id]" && rm -f x.bak'), ["repo/sub/app/[id]/x.bak"])
        shutil.rmtree(os.path.join(work, "h")); shutil.rmtree(os.path.join(work, "app"))
        os.makedirs(os.path.join(work, "nolist"))
        Path(work, "nolist", "a*").write_text("S")
        os.chmod(os.path.join(work, "nolist"), 0o300)
        try:      # bash's glob cannot list the directory either, so it passes `nolist/a*` to rm, which deletes `a*`
            case("a wildcard target in a directory the hook cannot list is backed up as the literal name (r7)",
                 targets("rm -f nolist/a*"), ["repo/sub/nolist/a*"])
        finally:
            os.chmod(os.path.join(work, "nolist"), 0o700)
        shutil.rmtree(os.path.join(work, "nolist"))
        os.remove(os.path.join(work, "a[1].txt"))
        case("`find -delete` under this session's scratchpad needs no backup",
             targets(f"find {scratch} -name '*.txt' -delete"), [])
        case("`${S:?}` names S, and `$$` backs up every pid's file",
             [targets("S=dir; rm -r ${S:?}/inner"), targets("rm -f a.$$")], [["repo/sub/dir/inner"], ["repo/sub/a.tmp"]])
        case("`find -delete` and `find -exec rm` are refused",
             [targets("find . -name '*.tmp' -delete"), targets("find . -exec rm {} \\;")], ["refused", "refused"])
        case("a relative target after `cd -` is refused", targets("cd - && rm a.tmp"), "refused")
        case("a relative target after a `cd` inside a subshell is refused", targets("(cd .. && ls); rm a.tmp"),
             "refused")
        case("a relative target after `cd x || …` is refused", targets("cd dir || exit; rm a.tmp"), "refused")
        case("an ABSOLUTE target after an unfollowable `cd` is still backed up",
             targets(f"cd - && rm {work}/a.tmp"), ["repo/sub/a.tmp"])

        # ── round 2 (r2 R2-1 … R2-13)
        case("a heredoc delimiter is the whole word after quote removal (r2 R2-1)",
             [targets("cat <<END-X\nhi\nEND-X\nrm a.tmp"), targets("cat <<E.OF\nhi\nE.OF\nrm a.tmp"),
              targets('cat <<E"OF"\nhi $(rm b.txt)\nEOF\nrm a.tmp'), targets("cat <<\\EOF\nhi\nEOF\nrm a.tmp")],
             [["repo/sub/a.tmp"]] * 4)
        case("a heredoc whose delimiter cannot be read is refused (r2 R2-1)", targets("cat <<'EOF\nrm a.tmp"),
             "refused")
        case("a wrapper with an option value does not hide `find` or `xargs rm` (r2 R2-2)",
             [targets("nice -n 5 find . -name a.tmp -delete"), targets("env -u HOME find . -name a.tmp -delete"),
              targets("nice -n 5 xargs rm < list"), targets("timeout 5 find . -delete")], ["refused"] * 4)
        case("an unquoted variable holding blanks is backed up whole and word by word (r2 R2-3)",
             targets('X="a.tmp b.txt"; rm $X'), ["repo/sub/a.tmp", "repo/sub/b.txt"])
        case("a `cd` into a missing directory leaves the shell where it was (r2 R2-4)",
             targets("cd nope; rm a.tmp"), "refused")
        case("a `cd` after a command that can fail is known only inside its `&&` chain (r2 R2-4)",
             [targets("test -d dir && cd dir; rm a.tmp"), targets("test -d dir && cd dir && rm inner/c")],
             ["refused", ["repo/sub/dir/inner/c"]])
        case("a `cd` under `if`/`then` may not run (r2 R2-4)",
             [targets("if false; then cd dir; fi; rm a.tmp"), targets("{ cd dir; }; rm a.tmp")], ["refused"] * 2)
        case("`$PWD` is the payload's cwd, and `cd` moves `$PWD` and `$OLDPWD` (r2 R2-6)",
             [targets("rm -f $PWD/a.tmp", environ={**env, "PWD": tmp}), targets("cd .. && rm -f $PWD/x.tmp"),
              targets("cd .. && rm -f $OLDPWD/a.tmp"), targets("cd nope; rm -f $PWD/a.tmp")],
             [["repo/sub/a.tmp"], ["repo/x.tmp"], ["repo/sub/a.tmp"], "refused"])
        case("a `for` variable is not the value assigned before the loop (r2 R2-6)",
             targets("X=dir/inner/c; for X in a.tmp; do rm $X; done"), "refused")
        case("`read`, `printf -v`, `getopts`, `mapfile` and `unset` make a variable unknown (r2 R2-6)",
             [targets(f"X=b.txt; {s}; rm $X") for s in ("read X < f", "printf -v X a.tmp", "getopts ab X",
                                                        "mapfile X < f", "unset X")], ["refused"] * 5)
        case("`export`/`declare`/`local` make every variable unreadable, with or without `=` (r3)",
             [targets("X=b.txt; export X=a.tmp; rm $X"), targets("X=b.txt; declare -x X; rm $X"),
              targets("local X=a.tmp; rm a.tmp")], ["refused", "refused", ["repo/sub/a.tmp"]])
        case("`let`, `((…))`, `$((…))`, `$[…]` and `[[ -eq ]]` assign arithmetically: variables are unreadable (r3 R3-1)",
             [targets(f"X=b.txt; {s}; rm $X") for s in ("let X=0", "(( X = 0 ))", "echo $((X=0))", "echo $[X=0]",
                                                        "[[ 1 -eq X=0 ]]", "\\let X=0")], ["refused"] * 6)
        case("an `IFS` in the command or a non-default one in the environment makes variables unreadable (r3 R3-2)",
             [targets("IFS=:; X=a.tmp:b.txt; rm $X"), targets("X=a.tmp; rm $X", environ={**env, "IFS": ":"}),
              targets("X=a.tmp; rm $X", environ={**env, "IFS": " \t\n"})], ["refused", "refused", ["repo/sub/a.tmp"]])
        case("`X+=v` and `X[0]=v` change X: variables are unreadable (r3)",
             [targets("X=a; X+=.tmp; rm $X"), targets("X=b.txt; X[0]=a.tmp; rm $X")], ["refused"] * 2)
        case("a `${…}` that can assign (`:=`, `[X=0]`, `:off`) makes variables unreadable; `${!X}` `${X#p}` do not (r3 S24)",
             [targets("rm -f ${S:=a.tmp} $S"), targets("X=b.txt; echo ${a[X=0]}; rm $X"),
              targets("X=b.txt; echo ${X:1}; rm $X"), targets("X=b.txt; echo ${!X} ${X#b} ${P[0]}; rm $X")],
             ["refused"] * 3 + [["repo/sub/b.txt"]])
        case("after `eval`, a default is not taken for a name the hook never saw set (r3 S23)",
             targets(f"eval S=b.txt; rm -f ${{S:-{work}/a.tmp}}"), "refused")
        case("a heredoc body's text is data, but its `$((…))` still assigns (r3 replay)",
             [targets("X=a.tmp; python3 - <<'E'\nd['k']=1; n+=1\nfor x in y: pass\nE\nrm $X"),
              targets("X=b.txt; cat <<E\n$((X=0))\nE\nrm $X")], [["repo/sub/a.tmp"], "refused"])
        case("an opaque command still backs up a LITERAL target (r3)",
             [targets("let X=0; rm a.tmp"), targets("read X < f; rm b.txt")], [["repo/sub/a.tmp"], ["repo/sub/b.txt"]])
        case("`.` as an argument, `printf` without `-v`, and a known command name are not setters (r3d replay)",
             [targets("git diff .; X=a.tmp; rm $X"), targets("printf '%s' x; X=a.tmp; rm $X"),
              targets("C=git; $C status; X=a.tmp; rm $X"),
              targets("printf x > f && grep -v y f; X=a.tmp; rm $X")], [["repo/sub/a.tmp"]] * 4)
        case("`printf -v`, `wait -p`, `compgen -V` and a hidden command name make variables unreadable (r3d)",
             [targets("X=a.tmp; printf -v X b.txt; rm $X"), targets("X=a.tmp; wait -p X; rm $X"),
              targets("X=a.tmp; compgen -V X; rm $X"), targets("X=a.tmp; $CMD X; rm $X"),
              targets("C=eval; X=$KNOWN/a.tmp; $C X=b.txt; rm $X"), targets("X=$KNOWN/a.tmp; command -p . f; rm $X")], ["refused"] * 6)
        case("a `for`/`select`/`unset` name is unknown for the whole command; other variables stay read (r3d)",
             [targets("for X in b.txt; do :; done; rm $X"), targets("X=a.tmp; unset X; rm $X"),
              targets("X=a.tmp; for f in b.txt; do :; done; rm $X"), targets("X=a.tmp; unset -n Y; rm $X"),
              targets("X=a.tmp; for X in b.txt; do :; done; rm $X"), targets("X=a.tmp; unset $V; rm $X"),
              targets("for KNOWN in b.txt; do :; done; rm $KNOWN/a.tmp")],
             ["refused", "refused", ["repo/sub/a.tmp"], "refused", "refused", "refused", "refused"])
        # backlog #1068: a relative target after a directory change the hook cannot follow
        case("a `~` form other than `~` and `~/` is refused, `cd` to one is not followed (backlog #1068)",
             [targets(c) for c in (f"cd {scratch}/ && rm -rf ~-/dir", "rm -rf ~+/dir", "rm -rf ~user/x", "cd ~- && rm a.tmp",
                                   "rm a.tmp~")], ["refused"] * 4 + [[]])
        case("a `cd` through a missing directory and back fails, so the shell may still be where it was (backlog #1068)",
             [targets(f"cd {work}/{c}") for c in ("none/..; rm -rf dir", "none/..; rm -rf $PWD/dir", "dir/..; rm a.tmp",
                                                  "none/.. && rm a.tmp")],
             ["refused"] * 2 + [["repo/sub/a.tmp"]] * 2)
        linked = os.path.join(tmp, "linked")
        for d in ("a", "other/deep", "other/b"):
            os.makedirs(os.path.join(linked, d))
        Path(linked, "other/b/keep.txt").write_text("x")
        os.symlink(os.path.join(linked, "other/deep"), os.path.join(linked, "a/link"))
        case("a `cd` through a symbolic link and back is not followed when the collapsed folder is missing (backlog #1068)",
             [targets(f"cd {linked}/{c}") for c in ("a/link/../b; rm keep.txt", "a/link/../b && rm keep.txt",
                                                    "other/deep/../b && rm keep.txt")],
             ["refused"] * 2 + [["linked/other/b/keep.txt"]])
        case("a relative target of an `rm` that `env` or `sudo` runs in another directory is refused (backlog #1068)",
             [targets(f"{c} rm -rf dir") for c in (f"env -C {work}", f"env -iC{work}", f"env --chdir={work}",
                                                   f"sudo -D {work}", f"sudo --chdir {work}", f"timeout 5 env -C {work}",
                                                   f"timeout 5 /usr/bin/env -C {work}")], ["refused"] * 7)
        def words_of(command):
            try:
                return str(plan(pay(command), env, root))
            except Refuse as exc:
                return str(exc)
        case("the refusal of a relative target names each cause, not a `cd` alone (backlog #1068)",
             [w in words_of(f"env -C {work} rm -rf dir") for w in ("`dir`", "`cd`", "`pushd`", "`popd`", "`eval`", "`source`",
                                                              "`env -C`", "`sudo -D`", "`CDPATH`")], [True] * 9)
        case("an absolute target after `env -C`, and a relative one after another `env` option, are backed up (backlog #1068)",
             [targets(f"env -C / rm {work}/a.tmp"), targets("env -u CC rm a.tmp"), targets("timeout -k 5 9 rm a.tmp")],
             [["repo/sub/a.tmp"]] * 3)
        case("a relative `cd` is not followed when the command or the environment sets `CDPATH` (backlog #1068)",
             [targets(f"CDPATH={tmp}; cd dir && rm inner/c"), targets(f"CDPATH={tmp} cd dir && rm inner/c"),
              targets(f"export CDPATH={tmp}; cd dir && rm inner/c"),
              targets("cd dir && rm inner/c", environ={**env, "CDPATH": tmp})], ["refused"] * 4)
        case("`CDPATH` changes no `cd` that is absolute or begins with `.` or `..`, and an empty one none (backlog #1068)",
             [targets(f"CDPATH={tmp}; cd {c} && rm inner/c") for c in (f"{work}/dir", "./dir", "../sub/dir")]
             + [targets("cd dir && rm inner/c", environ={**env, "CDPATH": ""})], [["repo/sub/dir/inner/c"]] * 4)
        case("`builtin cd` moves the shell (r2 R2-7)", targets("builtin cd ..; rm x.tmp"), ["repo/x.tmp"])
        case("`eval`, `source` and `.` make the cwd and every variable unknown (r2 R2-7)",
             [targets("source f; rm a.tmp"), targets("X=$KNOWN/a.tmp; eval X=b.txt; rm $X"), targets(". f; rm a.tmp")],
             ["refused"] * 3)
        case("`${S:-x}` and `${S-x}` use the default when S is empty or unset (r2 R2-8)",
             [targets("S=; rm -f ${S:-a.tmp}"), targets("S=b.txt; rm -f ${S:-a.tmp}"), targets("rm -f ${S-a.tmp}"),
              targets("S=; rm -f x${S-a.tmp}"), targets("X=$NOPE; rm ${X:-a.tmp}")],
             [["repo/sub/a.tmp"], ["repo/sub/b.txt"], ["repo/sub/a.tmp"], [], "refused"])
        case("`-de\"\"lete` is `-delete`: the prefilter reads quote-stripped text (r2 R2-9)",
             targets('find . -name a.tmp -de""lete'), "refused")
        case("a command name that is a glob or a brace list that may be `rm` is refused (r2 R2-9)",
             [targets("{rm,a.tmp}"), targets("/bin/r? a.tmp"), targets("ls *.tmp {a,b}"), targets("[ -f a.tmp ]")],
             ["refused", "refused", [], []])
        case("a `case` pattern is not a command name, and its `)` closes no subshell",
             [targets("case x in a) echo;; r*) echo hi;; esac; rm a.tmp"), targets("(case x in a) echo;; esac; X=b.txt); rm $X")],
             [["repo/sub/a.tmp"], "refused"])
        case("`<<` inside `${…}` opens no heredoc (r2 R2-10)", targets("echo ${a[x<<y]}\nrm a.tmp"),
             ["repo/sub/a.tmp"])
        case("a quoted operator character is a word, not an operator (r2 R2-11)",
             [targets('(echo ")"; cd dir; true); rm a.tmp'), targets('echo "x;rm b.txt"; rm a.tmp')],
             ["refused", ["repo/sub/a.tmp"]])
        case("a backslash-newline continues the word list (found in r2's fold)",
             targets("rm a.tmp \\\nb.txt"), ["repo/sub/a.tmp", "repo/sub/b.txt"])
        case("an out-of-range `\\U` escape is left as it is, not a crash (r2 R2-12)",
             targets("echo $'\\UFFFFFFFF'; rm a.tmp"), ["repo/sub/a.tmp"])

        case("`declare -n/-a/-A/-i` make a variable unknown, and a nameref's assignment every one (r2 S15)",
             [targets("declare -n X=/etc; rm -r $X"), targets("X=b.txt; declare -i X=a.tmp; rm $X"),
              targets("X=b.txt; typeset -a X=a.tmp; rm $X"), targets("declare -n R=X; X=b.txt; R=a.tmp; rm $X")],
             ["refused"] * 4)
        case("a subshell opened in a `case` arm is closed by its `)`, not read as a pattern (r2 S16)",
             [targets("X=a.tmp; case x in a) (X=a.tmp; true);; esac; rm $X"),
              targets("case x in a) echo;& r*) echo;;& c*) echo;; esac; rm a.tmp")],
             ["refused", ["repo/sub/a.tmp"]])
        case("an assignment under a guard that may not run leaves the variable unknown (found in r2 S16's fold)",
             [targets("X=b.txt; if false; then X=a.tmp; fi; rm $X"), targets("X=b.txt; false && X=a.tmp; rm $X")],
             ["refused"] * 2)
        case("a `$(mktemp …)` value is unknown: deleting it, `cd` into it or a `find` in it is refused (r2 S21)",
             [targets("T=$(mktemp -d); rm -rf $T"), targets("T=$(mktemp -d); cd $T; rm x"),
              targets("T=$(mktemp -d); find $T -delete"), targets("T=$(mktemp -d); cp a.tmp $T/; rm -rf $T")],
             ["refused"] * 4)
        case("a `mktemp` template in this session's scratchpad is the glob of its names and needs no backup (r2 S21)",
             [targets(f'T=$(mktemp -d "{scratch}/x.XXXX"); mv a.tmp $T/; rm -rf $T'),
              targets(f"T=$(mktemp -d {scratch}/x.XXXX) && cd $T && rm -rf w")], [[], []])
        os.symlink(os.path.join(work, "dir"), os.path.join(scratch, "out"))
        case("a `mktemp` template outside the scratchpad, through a link, or not alone in its word is unknown (r2 S21)",
             [targets(f"T=$(mktemp -d {work}/x.XXXX); mv a.tmp $T/; rm -rf $T"),
              targets(f"T=$(mktemp -d {scratch}/out/x.XXXX); mv a.tmp $T/; rm -rf $T"),
              targets(f"T=$(mktemp -d {scratch}/x.XXXX)/..; rm -rf $T/sub"),
              targets(f"T=$(mktemp -d {scratch}/x.XXXX; echo {work}); rm -rf $T")], ["refused"] * 4)
        os.remove(os.path.join(scratch, "out"))
        os.makedirs(os.path.join(scratch, "x.ABCD"))
        os.symlink(os.path.join(work, "dir", "inner"), os.path.join(scratch, "x.ABCD", "l"))
        case("a link inside a scratchpad `mktemp` dir is followed: the target it leads to is backed up (r3 S25)",
             targets(f"T=$(mktemp -d {scratch}/x.XXXX); rm $T/l/c"), ["repo/sub/dir/inner/c"])
        shutil.rmtree(os.path.join(scratch, "x.ABCD"))
        case("an assignment under a guard to an UNSET variable leaves it unknown; the same value stays (r2 S20)",
             [targets("if false; then X=a.tmp; fi; rm $X"), targets("X=a.tmp; if c; then X=a.tmp; fi; rm $X"),
              targets("cd /; true && X=a.tmp; rm $X"), targets("true && X=a.tmp || rm $X"),
              targets("true && X=a.tmp && echo && rm $X")], ["refused", ["repo/sub/a.tmp"], "refused", "refused",
                                                             ["repo/sub/a.tmp"]])
        case("`declare -l/-u/-c` transform a value, and a declared attribute outlives its `declare` (r2 S22)",
             [targets("declare -u X=a.tmp; rm $X"), targets("typeset -c X=a.tmp; rm $X"),
              targets("X=b.txt; declare -u X; X=a.tmp; rm $X")], ["refused"] * 3)
        Path(work, "q;x").write_text("Q")
        case("a quoted operator character in a target is restored before the path is read (r2 S18)",
             targets('rm "q;x"'), ["repo/sub/q;x"])
        os.remove(os.path.join(work, "q;x"))

        # ── NOT CHECKED
        case("an unbalanced quote is NOT CHECKED", targets("rm 'a.tmp"), "not checked")
        case("a relative cwd is NOT CHECKED", targets("rm a.tmp", cwd="rel"), "not checked")
        case("a command that is not a string is NOT CHECKED",
             _raises(lambda: decide({**pay(""), "tool_input": {"command": ["rm"]}}, env, root, now)),
             "Unreadable")

        # ── the copy itself
        case("a refusal tells the reader to make temp dirs in the scratchpad (r2 S21)",
             f'mktemp -d {shlex.quote(scratch + "/x.XXXX")}' in (decide(pay("T=$(mktemp -d); rm -rf $T"), env, root, now) or ""), True)
        reason = decide(pay("rm -rf dir ../x.tmp link"), env, root, now)
        case("decide allows once the copies are made", reason, None)
        stamp = os.path.join(root, sid, now.strftime("%Y%m%d-%H%M%S-%f"))
        case("the file is copied with its content",
             Path(stamp, tmp.lstrip("/"), "repo", "x.tmp").read_text(), "X")
        case("the directory is copied whole", Path(stamp, work.lstrip("/"), "dir", "inner", "c").read_text(), "C")
        case("the symlink is copied as a link", os.path.islink(os.path.join(stamp, work.lstrip("/"), "link")), True)
        log = [json.loads(x) for x in Path(root, "log.jsonl").read_text().splitlines()]
        case("one log line names the command and each copy",
             (len(log), log[-1]["command"], len(log[-1]["copies"])), (1, "rm -rf dir ../x.tmp link", 3))
        case("the originals are untouched (the hook copies; the shell deletes)",
             all(os.path.lexists(os.path.join(work, x)) for x in ("dir", "link")), True)

        # ── a failed copy refuses
        unreadable = os.path.join(work, "locked")
        os.makedirs(os.path.join(unreadable, "in"))
        Path(unreadable, "in", "f").write_text("F")

        def broken_copytree(*a, **k):
            raise OSError("injected copy failure")
        real_copytree, shutil.copytree = shutil.copytree, broken_copytree
        try:
            r = decide(pay("rm -rf locked"), env, root, now + _dt.timedelta(seconds=1))
        finally:
            shutil.copytree = real_copytree
        case("a copy that fails refuses the `rm`", ((r or "").startswith("⛔ REFUSED"), "injected" in (r or "")),
             (True, True))

        # ── the size cap
        saved, MAX_FILES = MAX_FILES, 1
        try:
            case("targets over the cap are refused", targets("rm -r dir a.tmp"), "refused")
        finally:
            MAX_FILES = saved

        # ── prune
        old = os.path.join(root, "sess-0", "20260101-000000-000000")
        os.makedirs(old)
        prune(root, _dt.datetime(2026, 1, 2))
        case("prune keeps a stamp younger than KEEP_DAYS", os.path.exists(old), True)
        prune(os.path.join(tmp, "no-such-root"), now)
        case("prune of a root that does not exist yet is a no-op", os.path.exists(os.path.join(tmp, "no-such-root")),
             False)
        outside = os.path.join(tmp, "outside", "20200101-000000-000000")
        os.makedirs(outside)
        os.symlink(os.path.join(tmp, "outside"), os.path.join(root, "linked-session"))
        prune(root, now)
        case("prune never follows a session link out of the root (r1 R1-5)", os.path.exists(outside), True)
        os.remove(os.path.join(root, "linked-session"))
        case("prune removes a stamp older than KEEP_DAYS and keeps today's",
             (os.path.exists(old), os.path.exists(stamp)), (False, True))

        # ── main --hook
        def run(payload, environ):
            import io
            buf, old_out = io.StringIO(), sys.stdout
            sys.stdout = buf
            try:
                rc = main(["--hook"], json.dumps(payload).encode(), environ)
            finally:
                sys.stdout = old_out
            return rc, buf.getvalue()
        henv = {**env, "RM_BACKUP_ROOT": root}
        rc, out = run(pay("rm $(cat x)"), henv)
        case("main --hook: a refusal is exit 0 with a deny decision on stdout",
             (rc, json.loads(out or "{}").get("hookSpecificOutput", {}).get("permissionDecision")), (0, "deny"))
        rc, out = run(pay("rm a.tmp"), henv)
        case("main --hook: a backed-up `rm` is exit 0, silent", (rc, out), (0, ""))
        other = os.path.join(tmp, "backups-2")
        case("decide backs up under the root it is given",
             (decide(pay("rm $KNOWN/b.txt"), env, other, now),
              any(f == "b.txt" for _, _, fs in os.walk(other) for f in fs)), (None, True))
        case("decide reads variables from the environment it is given",
             (decide(pay("rm $KNOWN/b.txt"), {"HOME": tmp}, other, now) or "").startswith("⛔ REFUSED"), True)
        import io
        err, old_err = io.StringIO(), sys.stderr
        sys.stderr = err
        try:
            rc = main(["--hook"], b"not json", henv)
        finally:
            sys.stderr = old_err
        case("main --hook: an unreadable payload is NOT CHECKED — exit 1, said on stderr",
             (rc, "NOT CHECKED" in err.getvalue()), (1, True))

    for f in failures:
        print(f)
    total = passed + len(failures)
    print(f"{passed}/{total} self-test cases passed")
    return 0 if not failures else 1


def _made(path: str) -> str:
    os.makedirs(path, exist_ok=True)
    return path


def _raises(fn) -> str:
    try:
        fn()
    except Exception as exc:  # noqa: BLE001 — the case names which exception it expects
        return type(exc).__name__
    return "no exception"


if __name__ == "__main__":
    sys.exit(main())
