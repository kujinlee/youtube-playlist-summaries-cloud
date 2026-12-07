<!-- codex-review: model=gpt-6.1-terra -->

Reviewed head: 6ec1d0ec9816050e457eb8284ad68da20a4e7bda

R1-1 | MED | `scripts/explainer-serve.py:1949`

The Z1 case can still fail on a slow runner before any of the enlarged waits apply. After the first start succeeds, the second start calls `listener_verdict` once, with a 1.5-second whoami timeout. If the running server is delayed longer than that, the second start returns rc 3, “NOT this server,” instead of rc 0, “already serving.” The same single probe affects `--status`. Thus row 861 is marked fixed while a timing-sensitive path in its case remains.

Evidence: I started a server on an ephemeral port, sent its process `SIGSTOP` for three seconds, and ran the start command again with the same root and port. The probe returned:

```text
first start rc 0 second start rc 3
second start: NOT STARTED — NOT this server: port 65013 ... did not answer as this server
cleanup stop rc 0
```

The requested self-test passed: `self-test: 473/473 passed`.

## Loosening answers
LOOSENING-CHECK adf1514d5fef: not a loosening
VERDICT: NOT CONVERGED
