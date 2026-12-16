# How to organise a project

For a new project, set this up. For a running one, only compare and say what is missing; move or rename nothing unless asked.

Every project is a path to a paper: question, data, preparation, analysis, plots, figures, text. Anyone should see where it stands, and
trace any number in the paper back to its analysis step, its input and the code version.

## One job per place

| Place | Holds | Does not hold |
|---|---|---|
| **Code folder** (a git repository, for example on GitHub) | code, small data (files below about 50 MB), final numbers, decisions, agent rules, this skill | raw data, reports |
| **Documents folder** (Google Drive, OneDrive, or a local folder) | start page, manuscript, figures for people, reports, larger derived data | code |
| **Raw data place** (cluster, lab share, public repository) | instrument files, heavy steps | the only copy of anything, if it is scratch space |

Only a laptop? Use one folder with `documents/` and `code/` side by side. The rules stay the same.

## Documents folder

```
My paper/
  00_START_HERE          one page: read this first
  01_sent_versions/      what co-authors or the journal received; never edited
  02_manuscript/         the one live draft, dated copies beside it
  03_review/             comments and the list of changes
  04_figures/            final/ and in_progress/
  05_data/               larger derived data, and an inventory: every file, where it lives, checksum
  06_reports/            results and notes for people
  07_history/            everything superseded
```

`00_START_HERE` has: where things live; the question and the plan; the rules; the decision log, one dated line per decision; open points.
It names the one live draft. Update it whenever one of these changes.

## Code folder

```
my-paper/
  AGENTS.md              rules for every agent; Claude Code also reads CLAUDE.md, which then only points here
  README.md              question, layout, how to run
  DECISIONS.md           every definition and data decision, with date and reason
  data/                  inputs, read-only
  analysis.py            every analysis, in sections by topic; writes results/ and compares with expected_numbers.csv
  plots.py               every figure, from the results
  expected_numbers.csv   the accepted value of every number in the paper
  viewer/project.json    the story: question, colors, chapters, panels
  viewer/panels/         the published figures
  movie/                 the pages; generated, not tracked
  .agents/skills/        this skill; .claude/skills/ links to it
```

`python <skill>/scripts/movie.py init --folders PATH` makes the code folder, without overwriting anything.

## Rules that make it reproducible

1. **One live draft**, named in the start page. Everything else is a dated copy.
2. **A number enters the text only from the results file**, never by copying between documents.
3. **An accepted value for every number.** A run that changes one must fail until someone accepts the change and says why.
4. **Stable ids** for plots and tables (`growth-curve`), never figure numbers: figures get renumbered.
5. **Every decision gets one line with its reason**, on the day it is made. The movie shows which ones have none.
6. **No `_v2` or `_final` files.** Git keeps the history.
7. **Unpushed work is lost work.** At the end of a session, the code behind every new figure is committed, and pushed if the
   researcher agreed.
8. **Private data stay private.** Raw data, personal data and unpublished results never go into a public repository, and a movie page
   contains the data it shows.

## Adding a plot later

Write the analysis in its section, record the steps while writing, add the item to its chapter in `viewer/project.json`, run with
`--view ITEM`, then `movie.py story`. Finished acts are not touched.
