<!-- codex-review: model=gpt-6.1-terra effort=high -->

Reviewed head: e4dc9896add43fb7fc01ae2e95d8b9021a009fba

### Findings

None.

### Evidence

- The #1085 case runs the generator in a temporary world with the child’s `HOME` set to that world’s `home` directory. The flagged path is its expected output.
- On the marked line, blanking string tokens leaves no matching route. Removing the marker causes `home_escapes` to flag the fixture; placing a matching fixture on the next line is also flagged.
- Manifest loading found 10,960 mutations across 126 targets. `home_escapes` returned no findings for any target or the 11,063 replacement texts. Pin, opt-in and anchor checks returned no problems. An empty-selection call passed the global preflight, and staging passed after copying the installed dependencies into the isolated copy.
- `gen-backlog-page.py --self-test` passed **354/354**, matching its docstring.
- Reviewed the requested `scripts/` diff; found no additional issue.

**NOT RUN:** A whole mutation sweep, a whole explain wave, and CI-specific shard execution and budget checks.

VERDICT: CONVERGED
