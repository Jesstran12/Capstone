# Archive: the rest of Projects 1 and 2

The capstone runs on the files left in `corporate/` (Project 1) and `investment/` (Project 2): the engines it
imports, the data they read, and each project's own tests. Everything else from the two submitted projects is
kept here, unchanged and with its history, in the same folder structure:

- `project1-nvda/`: Project 1's labs, report, pro-forma and sensitivity write-ups, its app, the 10-K downloads,
  its docs (memo, validation record, video transcripts) and output.
- `project2-portfolio/`: Project 2's labs, rule cards, spec, as-of and panel apps, investor memos, docs and
  screenshots.

Nothing here is imported or read by the capstone (checked by tracing every file opened while
`src/integration.py`, the capstone tests, both project test suites and Project 2's `make_output.py` run).
Some of these files refer to paths as they were in the original projects.
