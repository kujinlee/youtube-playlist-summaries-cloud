Reviewed head: af9ab9deedc73d4fd88dc1fd4f2068aa309cbe2a

# fix-878-serve-flake, round 3, Claude half

Scope: the whole branch under `scripts`, base f80fc68e. All runs were on macOS. The Docker daemon did not answer, so nothing
ran on Linux.

No High, Medium or Low finding. I could not make the server accept a listener that is not ours, and the port reservations
end with their case however it ends. Two flagged lines are answered "finding" below, because the branch does accept one
thing the base refused: our own server, after a pause. I found nothing wrong with that change. The gate's question, as
written, has that answer.

## What I attacked

### A pause at each line of `patient_identity` and `request_stop`

A real server of mine and its client were stopped together, once, at the first execution of one source line. I did this for
every line of `patient_identity`, `request_stop` and the HTTP functions below them. The pause was 6 s for a verdict (patience
5 s) and 4 s for `stop()` (its request is allowed 3 s).

| | lines where the pause happened | result |
|---|---|---|
| head, verdict | 42 | "ours" 42 |
| base, verdict | 42 | "ours" 31, "foreign" 11 |
| head, `stop()` | 40 | rc 0, 40 |
| base, `stop()` | 40 | rc 0, 40 |

The other lines in those functions were never reached on this path. `request_stop` is not changed by the branch. In 8 of the
head runs its answer was lost and `stop()` still reported a stop correctly, from the freed port and the removed record.
I tried one pause per run, not several.

### A listener that is not ours

Eleven kinds, through the real `start`, `--status` and `--stop`, on head and base. The record on disk named a live pid and a
token. The kinds: silent; dripping; closing at 1.4 s; a copied identity with no proof; the same after two silent tries; and,
after two silent tries, a wrong token, a proof for another port, a proof for another root, a replayed proof for an older
nonce, and non-JSON; and one echoing our own stop request. All were rc 3 for all three commands on both trees, in similar
times (at most 6.0 s), and the recorded pid was untouched. Control: a listener that does hold the token is rc 0 for `start`
and `--status` on both.

With a 6 s pause at each line of the HTTP exchange, silent, replaying and wrong-token listeners were never "ours" on the
head. The longest wait was 11.0 s, which is the patience plus the pause.

By reading: `classify_listener` is unchanged, and it needs a proof of the recorded token for this nonce, pid, port and root.
More time to answer does not help a program that lacks the token.

### The descriptor-limit case

- It does not depend on what the suite has open. It passed with stdin closed, with 150 inheritable files open in the parent
  (Python 3.14 and 3.12), and with the soft and hard limits at 256, 64, 40 and 30. `subprocess` closes the rest.
- It goes red, never falsely green, in two conditions I do not consider real: a hard limit below 30 (`setrlimit` refuses; run
  at 29 and 20), and 16 or more files opened by the child interpreter itself before the limit is set ("False EMFILE" at
  limit 20; at limit 30 that was seen from 26). With none added it has that much room.
- Linux, by reading only: nothing in the case is specific to macOS.

### A case that raises inside `case_ports()`

- ValueError, KeyboardInterrupt, SystemExit, GeneratorExit and StopIteration, each raised in a nested block and then in the
  outer one: the inner port was free at once, the outer two stayed reserved until their block ended, then were free, and
  the list of open blocks was empty.
- A child from a plain fork that raised and dropped its copies left the parent's reservation in place.
- If a case closes a reservation's descriptor itself, the block ends with "Bad file descriptor", and the case's own error is
  only its context. The ports are still released. I saw no case that does this, so it is a note, not a finding.

### The new cases under a pause, and the mutations

- The 10 cases for backlog rows 878 and 914 and the patience case, with their whole process group frozen four times per run
  (1, 2 or 3 s, five starting offsets, 15 runs): 10/10 every time.
- The 11 mutations whose names carry 878, 914 or `patient_identity`, on a scratch copy: 11 of 11 killed by the case each names.

## New evidence on "INCOMPLETE — 2/3"

This result means that no shard's summary was accepted at all. It does not mean two of three shards. The parent counts its
own two partition cases (2 of 2 pass, run) plus the leak check, and the leak check fails when a shard gives no verdict. That is 2/3.

I reproduced the line by making the shards unable to write their output: `ulimit -f 8`, then the self-test, printed
`INCOMPLETE — 2/3 passed in the shards that reported`, rc 2. A full disk would look the same; so would anything else that
stops all six shards, such as an error while the cases are registered. I do not know which it was in the earlier run. The
"CANNOT RUN" line on stderr names the first shard's reason, so that line is the one to keep next time.

## The flagged lines

Two ids, `a178456bcaec` and `2084ccd15b0d`, held the old clock deadline. The question is whether the branch "still refuses
everything master refused on that path". It does not: in the 11 runs above, the base said "foreign" of our own paused server
and the head says "ours". Nothing that lacks the token got through. This is the branch's intended change.

One correction for whoever clears the hold: the round 1 and round 2 texts say backlog row 914 asks for exactly this. The row as
it stands in `docs/backlog.md` reports an intermittent CI failure whose "cause is not established". It does not name this
change. The reason for it is in the code comment and the runs above, not in the row.

The other six ids: the clock reads, the question and the "silent" test do the same with the default arguments, which every
caller in the server uses; the rest are a usage line and two self-test ports.

## What I ran

| Command | Result |
|---|---|
| `python3 scripts/explainer-serve.py --self-test` (3.14) | rc 0, 534/534 |
| `python3.12 scripts/explainer-serve.py --self-test` | rc 1, 533/534, the known `os.waitid` case |
| the self-test under `ulimit -f 8` | rc 2, INCOMPLETE 2/3, as intended |
| pause at each line, head and base, 209 runs | table above |
| listeners that are not ours, 24 runs of three commands | above |
| the same with a pause at each line, head, 60 runs | never "ours" |
| descriptor probes, raise probes, freeze runs, 11 mutations | above |

My scratch programs are in the session scratchpad under `fix-878-serve-flake-r3`. The scratch copy of `scripts` is deleted. A
search found none of my processes left running.

## Not run

- Anything on Linux: `docker version` gave no answer in 20 s, twice. CI is the first Linux run.
- The other 281 mutations, and the repository's other checks.
- More than one pause in a single real request, and a pause of only the server or only the client.

## Loosening answers
LOOSENING-CHECK 168e2ea0850e: not a loosening
LOOSENING-CHECK 8b9a69e52a30: not a loosening
LOOSENING-CHECK a178456bcaec: finding: our own server, proven by its token, is accepted when it answers after a pause longer than the old 5 s clock deadline; no listener without the token was accepted
LOOSENING-CHECK 7b95b8aa2d37: not a loosening
LOOSENING-CHECK 2aa15d04fbc1: not a loosening
LOOSENING-CHECK 2084ccd15b0d: finding: our own server, proven by its token, is accepted when it answers after a pause longer than the old 5 s clock deadline; no listener without the token was accepted
LOOSENING-CHECK e91306cc57c5: not a loosening
LOOSENING-CHECK cc5153891081: not a loosening

VERDICT: CONVERGED
