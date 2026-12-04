# vendor/

Source trees the lock file cannot carry.

`SynthAtlas/` prints `report.pdf`. Its repo is private, and it draws with
newer RDKit and numpy than synthex pins, so a pinned commit is cloned here with a
venv of its own, and the clone is gitignored. Fetch it with:

    scripts/fetch_synthatlas.sh

Without it the image still builds and a run still finishes; it simply writes no
report.
