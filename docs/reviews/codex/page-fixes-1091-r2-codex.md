<!-- codex-review: model=gpt-6.1-terra effort=high -->

Reviewed head: 197fe7281118dcb8e8f8e8eb76dd7e0dcb8dc28a

### Findings

None.

The diff from `54b931cd8` changes only documents, including review records and verdict JSON files; no script, manifest, or template changed.

The closing claims in backlog rows 1085 and 1091 hold in the checks I ran. With an unexpanded `~/…` output argument, the backlog page wrote into the stand-in HOME and left no literal `~` directory, both with and without the Ask tray. The features self-test passed 127/127, including the untouched-template check for the single trunk, READER SITE. This also supports the acceptance record’s statement that the template fault was fixed after its run.

Row 1092’s goals-page results reproduced with a valid tray seed: `--out=~/g.html` wrote the page in HOME but exited 1 claiming the composer had not written it; `--fragment-only=~/g.html` raised `FileNotFoundError`.

**The goal-tree fault is real.** Reading the code shows `--out` is parsed as a `Path` and passed unchanged to `write_page`. A direct call to that production write function with `Path("~/tree.html")` wrote `./~/tree.html`, not the file under HOME. The full goal-tree CLI path was **NOT RUN**; the direct call used a constructed snapshot.

The additional caller and old-heading search found no missed regression. The callers inspected use ordinary output paths, and no script or test outside the template names the old heading or its slug.

**NOT RUN:** a whole mutation sweep, a whole wave of `check-explain-waves.py`, the backlog self-test suite, and browser or Linux checks.

VERDICT: CONVERGED
