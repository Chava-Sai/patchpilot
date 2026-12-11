# PatchPilot sample repository

This folder is ready to copy into a separate demonstration repository. It deliberately contains a bug; one test should fail.

Run from this directory: `python3 -m unittest discover -s tests -v`.

Suggested issue: **Empty averages silently return zero**. The documented contract says `mean([])` must raise `ValueError`, but it returns zero. Preserve arithmetic means for nonempty inputs.

This sample has no connection to a published GitHub App yet. The PatchPilot workbench uses the equivalent bundled educational fixture.
