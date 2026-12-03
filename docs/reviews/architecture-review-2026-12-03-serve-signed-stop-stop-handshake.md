# Architecture review — the signed stop handshake in `scripts/explainer-serve.py` (backlog #748)

- **Date:** 2026-12-03
- **Convened on:** THRASHING — `check-review-decision.py:thrashing_component`: component `stop-handshake` carried a
  fix-induced finding in round 2 (L2) and in round 3 (L1) of the `serve-signed-stop` review (PR #685).
- **Subject:** `request_stop`, `accept_stop`, `Handler._stop`, `stop_mac` / `stop_ack`, `stop()`, and the self-test
  cases that exercise them, at commit `b0397e3d` (branch `serve-signed-stop`).
- **Reviewer:** Claude (Fable 5.2), one agent, no second half.
- **Legend:** **[M]** = a command I ran on a `git archive b0397e3d` copy outside the repository. **[I]** = inferred,
  not run.
- **Changed by this review:** `scripts/explainer-serve.py` (self-test only: one case added, one case renamed, two
  comments) and this file. Nothing else.

---

## 1. Verdict

**A test-strength gap, not a design defect of the handshake. One case that drives both real ends is added. The fix
that round 3 proposed for its own finding is withdrawn: measured, it would have opened a new hole.**

| Question | Answer |
|---|---|
| Is the handshake's design at fault? | No. Nothing found in this review or in rounds 1–3 lets a stop reach a server it was not signed for |
| Is it one defect class? | Two mechanisms. Round 3 L1 is a class (§2). Round 2 L2 is a wording defect in `stop()` with a different cause (§6) |
| Can a change remove the L1 class? | Yes, on the test side: a case with no hand-written peer (§4). Built here |
| Does "no case may test one end alone" hold as a rule? | No. Measured: 2 of 20 mutants pass the both-ends case and die only by a one-end case (§3) |
| Anything hard to reverse? | No |

## 2. The class

The handshake passes one server's identity — token, pid, port, root — through **four call sites**:

| # | Call site | Code |
|---|---|---|
| 1 | the asker SIGNS the request | `request_stop` → `stop_mac(ident["token"], nonce, ident["pid"], port, str(root))` |
| 2 | the server CHECKS the request | `Handler._stop` → `accept_stop(payload, SERVE_TOKEN, me, PORT, root, …)` |
| 3 | the server SIGNS the ack | `Handler._stop` → `stop_ack(SERVE_TOKEN, payload["nonce"], me, PORT, root)` |
| 4 | the asker CHECKS the ack | `request_stop` → `stop_ack(ident["token"], nonce, ident["pid"], port, str(root))` |

Every unit case gave ONE end a hand-written peer: `_signed(...)` plays the asker for the Handler (`_stop_drive`),
and a one-shot socket listener plays the server for `request_stop` (`_ask_signed`). A hand-written peer is a second
implementation of the other half, and it implements only the part its author had in mind. The listener answered
with an ack and never read the request's MAC, so call site 1 had no witness short of a forked server.

Each fix to such a case moves the hole instead of closing it, because the listener can be a CHECKER or a FORGER and
not both:

- as a forger (round 3's tree) it cannot see what the asker signs — round 3 L1;
- as a checker (round 3's proposed fix) it refuses a wrong request before the asker ever reads an ack, so it can
  no longer see whether the asker verifies the ack.

That second half is measured, not argued — see §3, row *CV-any*.

## 3. Evidence

**Instrument.** A probe that imports a copy of `explainer-serve.py`, extracts the handshake helpers' own text from
it (`_signed`, `_accepts`, `_stop_drive`, `_stop_ack_lost`, `_ask_stop_of`, `_ask_signed`, `_both_ends`) and runs
the cases' lambdas, retyped. It answers in 2 s where the suite takes about 125 s. Six mutants were then re-run
through the whole suite to confirm. The probe covers the handshake unit cases only; it says nothing about the
end-to-end cases, which is why the suite runs exist.

**The set: 20 call-site mutants** — one per identity field at each of the four call sites (16), the fixed-nonce ack,
"any 200 carrying an ack string is acked", and two where both ends drift together.

Unit cases that went red, per mutant **[M, probe]**. DRIVE = the Handler case (`_stop_drive`), LOST = the lost-ack
case, FORGER = the `_ask_signed` case, BOTH = the new case.

| Mutant | Before this review | After |
|---|---|---|
| CS-token, CS-pid, CS-port, CS-root — the asker signs for a wrong field | **none** (4 of 20) | BOTH |
| CV-token, CV-pid, CV-port, CV-root — the asker checks the ack for a wrong field | FORGER | FORGER, BOTH |
| CV-any — the asker takes any 200 carrying an ack string as acked | FORGER | FORGER |
| SV-token, SV-pid, SV-port, SV-root — the server checks for a wrong field | DRIVE, LOST | DRIVE, LOST, BOTH |
| SS-token, SS-nonce, SS-pid, SS-port, SS-root — the server acks for a wrong field | DRIVE | DRIVE, BOTH |
| SYM-pid — the asker signs AND the server checks for pid 0 | DRIVE, LOST | DRIVE, LOST, BOTH |
| SYM-ackpid — the server acks AND the asker checks for pid 0 | DRIVE, FORGER | DRIVE, FORGER |

**Whole-suite runs [M]**, each in its own copy:

| Tree | Mutant | Result | Red cases |
|---|---|---|---|
| this review's tree | none (control, in the worktree) | 438/438, 130 s with one other suite running | — |
| this review's tree | CS-pid (round 3 L1's mutant) | 430/438 | BOTH, and the 7 end-to-end cases round 3 named |
| this review's tree | SV-port | 428/438 | BOTH, DRIVE, LOST, the replay case and 6 end-to-end cases |
| this review's tree | CV-any | 437/438 | FORGER only |
| this review's tree | SYM-ackpid | 436/438 | DRIVE and FORGER only — **no end-to-end case** |
| `b0397e3d` + round 3's proposed fix | CV-any | **437/437 passed** | none |

Three things follow.

1. **The gap was one call site of four.** Before this review, 16 of the 20 mutants already died by a handshake unit
   case. The four that did not are all call site 1.
2. **Round 3's proposed fix would have been the third patch that creates the fourth finding.** With the listener
   made to check the request, an asker that accepts any ack passes the entire suite. Backlog row 797 carries that
   proposal as its fix for round 3 L1; it should be withdrawn (§7).
3. **A both-ends case cannot replace the one-end cases.** Both ends call the same `stop_mac` and `stop_ack`, so a
   drift the two ends make together is invisible to any case that uses real code on both sides — including every
   end-to-end case (SYM-ackpid: 436/438, no end-to-end case red). Only a case holding an independent literal sees
   it.

## 4. The candidates

| | Candidate | Removes the class? | Decision |
|---|---|---|---|
| A | Round 3's fix: the listener calls `accept_stop` and answers 403 unless "ok" | No — moves the hole to call site 4 (measured) | **Rejected** |
| B | Rename the case to what it tests, add nothing | No — call site 1 stays unwitnessed below a forked server | Rejected alone; the rename is kept |
| C | One case with no hand-written peer: `request_stop` against a real `Handler` on a real in-process server | Yes for call sites 1–4 taken one at a time; not for joint drift | **Built** |
| D | Replace every one-end case with C ("no case may test one end alone") | No — loses CV-any and SYM-ackpid | **Rejected** |
| E | Pass the identity as ONE value (token, pid, port, root) so no call site can pass one wrong field | Would make 16 of the 20 mutants unwritable [I] | Not built — §7 |

**What was built (C).** `_both_ends(tok, served, **wrong)` starts `ThreadingHTTPServer((HOST, 0), Handler)` in the
suite's own process, sets `SERVE_TOKEN`, `PORT` and `ROOT` for it, and calls the real `request_stop`. The server
really shuts down: the helper returns what the asker concluded and whether `serve_forever` ended. The case runs it
at two servers, each with a matching asker (acked, stopped) and four askers wrong in one field — token, pid, port,
root — (refused, still serving).

The three witnesses and what each owns, now written as comments beside the cases:

| Case | Peer | Owns |
|---|---|---|
| BOTH (`_both_ends`) | none hand-written | each call site's arguments, one at a time |
| FORGER (`_ask_signed`) | a listener that acks as one fixed server and never checks the request | the asker rejects an ack it did not expect |
| DRIVE (`_stop_drive`) | a request built from literals | the server checks and acks for ITS identity, against an independent copy |

## 5. Bounds of the new case

- **The server's pid cannot vary.** In-process it is always `os.getpid()`. The pid field is exercised from the
  asker's side only (an asker that signs for `os.getpid() + 1`).
- **"Still serving" is read 0.1 s after a refusal.** A server that wrongly shut down later than that would be
  missed by this case. `_stop_drive` records the shutdown call itself and has no such window.
- **Cost.** Eight refused legs wait 0.1 s each, so the case adds about 1 s **[I — by construction, not timed
  alone]**. The suite was already at 124 s against `SUITE_TIMEOUT = 120` (rounds 2 and 3); this does not help.
- **No mutation is registered for it.** This review was told not to edit `scripts/mutations/`. Until an entry
  names the case, nothing stops it being weakened (§7).

## 6. Round 2 L2 is a different mechanism

Round 2 L2 says two messages in `stop()` can misname what happened after a "no answer". Its cause is not a
hand-written peer. Round 1's fold added a third outcome ("no answer") to `request_stop`, and `stop()` chooses its
words in a chain of inline branches written when there were two. The restart branch says "was refused" for every
outcome, and the NOT STOPPED line ends with one fixed sentence for all three.

So the component did carry fix-induced findings in two consecutive rounds, and the gate armed correctly. But the
two findings do not share a cause, and candidate C does nothing for L2. The change that would remove L2's class is
to make the wording a pure function of what was observed — outcome, whether the port and record were released,
whether the record changed — with one table case over every combination. That touches lines that several mutation
entries anchor to, so it is not built here (§7).

## 7. Out of scope — proposed backlog text

Not built, for the coordinator to file. This review did not edit `docs/backlog.md`.

1. **Amend backlog row 797, round 3 L1.** Replace "fix: the listener calls `accept_stop` and answers 403 unless
   'ok'" with: *"WITHDRAWN 2026-12-03 (architecture review): measured, that fix lets 'any 200 carrying an ack
   string is acked' pass 437/437. Closed instead by the both-ends case `_both_ends`; the listener stays a forger."*
2. **Register two mutations** in `scripts/mutations/explainer-serve.json`, with a `scripts/sweep-growth.jsonl` row:
   - *the asker signs the stop for pid 0* — `stop_mac(ident["token"], nonce, ident["pid"], port, str(root))` →
     `… nonce, 0, port, str(root))` in `request_stop`'s `body` line; expect the case "#748 BOTH ends real — …".
   - *the asker takes any 200 carrying an ack string as acked* — the `macs_equal(answer.get("ack"), stop_ack(…))`
     condition → `isinstance(answer.get("ack"), str)`; expect the case "#748 request_stop is acked only when the
     ACK verifies for the server it asked — …".
   Both were run by hand here and die by exactly those cases.
3. **Backlog row 797, round 2 L2 — the shape of the fix.** *"`stop()`'s report becomes a pure function of
   (outcome, released, record changed, listener is the recorded pid), with one table case over every combination;
   the restart line says 'refused' only when the outcome was a refusal."* Size S. It re-anchors the mutation
   entries that edit `stop()` **[I — not counted]**.
4. **Candidate E, not recommended now.** One identity value passed whole to `stop_mac`, `stop_ack` and
   `accept_stop`. It would make single-field slips unwritable, but it changes six signatures and their anchors for
   a defect class the three cases already witness. File only if the class returns.

## 8. What was decided in this component and not written down

1. **What the ack is for.** `--stop` never decides "stopped" from the ack. It decides from what it observes: the
   port is free and the record is gone (`_released`). The ack changes two things only: a wrong ack skips the wait
   (exit 3 at once), and "acked but not released" is exit 1 where "no answer and not released" is exit 3. Nothing
   states this; the docstrings read as if the ack were the proof of stopping.
2. **Why the MAC binds pid, port and root when the token is already new at every start.** The token alone makes a
   captured request useless against a later server. The three extra fields are a second layer, and a mutant that
   drops them changes no end-to-end behaviour — only the pure `accept_stop` cases see it. The code says the fields
   are bound; it does not say they are redundant on purpose, and a later reader could remove them as dead weight
   with every end-to-end case green.
3. **Which test owns which half.** Until today nothing said the listener must stay a forger, and round 3 proposed
   changing it in good faith. Now written beside the cases (§4).
4. **The spent-nonce set holds at most one nonce in production.** The first accepted stop ends the process, so
   single-use matters only in the moment before exit. The comment at `_USED_STOP_NONCES` says so in part; it does
   not say the set is therefore unbounded by design and needs no eviction.

## 9. Not run

- `check-plan-code.py --mutate . --only scripts/explainer-serve.py`. The suite runs at about 125 s against the
  harness's 120 s control budget, as rounds 2 and 3 measured. Treat it as NOT RUN, not as a pass. CI's shards run
  it.
- The 14 call-site mutants not listed in §3's whole-suite table were run through the probe only. Their
  end-to-end kills are not measured.
- Codex. This is a one-agent review.
