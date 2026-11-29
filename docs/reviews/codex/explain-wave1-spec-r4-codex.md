<!-- codex-review: model=gpt-6.1-terra -->

- **MAJOR — §5, “Registration is trusted narrowly.”** The rule widens the set of programs and page keys the server can accept. A new script in `scripts/` can declare itself a runner and supply a table with additional keys; the registration file can then select it. Today the server fixes both the runner and the keys in its own source:

  ```python
  REGEN_RUNNER = "regen-pages.py"
  REGENERABLE = {
      "backlog-table": "gen-backlog-page.py",
      "goals": "gen-goals-page.py",
      "features": "gen-features-page.py",
      "goal-tree": "goal-tree.py",
  }
  ```

  It then uses `REGENERABLE.get(want)` to reject unknown keys before invoking `REGEN_RUNNER`. The proposed rule preserves a trust boundary around who can modify `scripts/`, but it does not narrow the current allow-list of accepted runners or keys.

- **MAJOR — §9, prototype reproducibility.** The instructions describe edits but do not provide the script that made them or the implementation of `register_pages()`. Two reviewers can satisfy the prose with different validation, startup ordering, and missing-generator behavior. For example, one implementation can reject a bad registration before processing `--stop`, while another can process `--stop` first. The claimed prototype behavior therefore cannot be independently reproduced from the stated procedure alone.

The prototype was not rebuilt or re-measured in this review, and the Refresh states and seam FAILS IF lines were not independently exercised. The verdict therefore reflects no BLOCKER found in the inspected material, not a completed verification of the measured claims.

VERDICT: CONVERGED
