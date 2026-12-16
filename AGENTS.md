# For every agent that opens this repository

This repository holds the **paper-movie** skill. With it you turn a research project into a movie of its paper: each figure is an
episode, each plot an act with its real analysis steps, formulas, decisions and checks.

- **Someone asks for a movie of their project.** Ask where the project is, if they did not say. Then run
  `python skills/paper-movie/scripts/movie.py init PATH_TO_PROJECT` (add `--folders` for a new, empty project), go to that project, and
  follow `skills/paper-movie/SKILL.md`. Do not put their data, code or pages into this repository.
- **Someone wants to see what it looks like.** `cd example && python analysis.py --view all && python ../skills/paper-movie/scripts/movie.py serve`
- **Someone asks you to improve the skill.** Work in `skills/paper-movie/`. The links in `.agents/skills` and `.claude/skills` point there.
  Run `python tests/test_movie.py`. Look at the example pages before you call it done. Use only invented data here: no real names,
  paths, unpublished results or project details, also not in examples and commit messages.

Needs Python 3.9 or later, numpy, pandas, and pillow for the published panels; matplotlib for the figures of the example.
