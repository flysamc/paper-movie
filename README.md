# paper-movie

**Turn your research project into a movie that explains every plot of your paper, step by step.**

You point an AI agent at your project. It records the real steps of your analysis and builds a small website: your figures are the
episodes, your plots are the acts. You watch, ask questions, and understand how every number was made, without reading code.

![Start page of the example movie: two figures with two plots each](docs/home.png)

## What one plot looks like

![One step of a plot: a filter that removes more plants from one group, with a failed check](docs/act.png)

Every step shows:

- **what went in and what came out**, in plain words and as a picture;
- **the formula**, what each symbol means, and the same formula with your real numbers;
- **the decisions** hidden in the code (median or mean? which limit?), what another choice would have given, and the reason you wrote down, or that none was written down;
- **what stands out**: small groups, unequal filters, one sample that dominates;
- **checks that can fail**. A failed check stays visible. The picture above is one: the filter removed more plants from one group.

The last step redraws your plot, and your published figure is shown under it, so you can compare.

## Start

You need Python 3.9 or later and an AI coding agent, for example Claude Code or Codex.

```
git clone https://github.com/flysamc/paper-movie
cd paper-movie
pip install -r requirements.txt
```

Open your agent in this folder and say:

> Make a paper movie of my project in /path/to/my/project.

The agent looks at what you have, proposes the story (which figures, which plots, which questions), and waits for your yes. It makes one
plot first. When you like it, it makes the others, several at a time if your agent can work in parallel.

### Look at the example first

```
cd example
python analysis.py --view all
python ../skills/paper-movie/scripts/movie.py serve
```

The example is an invented experiment with bean plants. Nothing in it was measured.

## Where are you in your project?

| You have | Say to your agent | What happens |
|---|---|---|
| **Nothing yet** | "Set up a new project for a paper movie in this folder." | It makes the folders and rules. From then on, every new plot becomes an act. |
| **Data and some analyses** | "Make a movie of this project. Do not change my results." | It keeps your folders and your code, and adds the recording to it. |
| **A finished draft** | "Make a movie of all figures in my manuscript and compare them with the data." | You also get a list of places where the paper and the data differ. |
| **A movie, and a new plot** | "Add my new plot to the movie." | Only the new act is made. |

What must exist for a plot: **the data** and **the code that makes it**. If you only have the data, the agent rebuilds the analysis and shows
whether it gives your plot. If you only have the picture, the plot stays "Not made yet".

Today the analysis must be in Python. Other languages are not supported yet.

## How to organise a project

You do not have to reorganise a running project. For a new one, this works well on a laptop and with a cloud drive:

| Place | What goes there |
|---|---|
| **Documents** (Google Drive, OneDrive or a local folder) | `00_START_HERE` (read first: where things are, rules, decisions), manuscript, reviews, figures for people, reports |
| **Code** (a git repository) | analysis, small data, accepted numbers, `DECISIONS.md`, the story and the published figures in `viewer/` |
| **Raw data** (cluster, lab share, public repository) | instrument files and heavy steps |

Three habits matter most: one live manuscript; numbers enter the text only from the results file; every decision gets one line with its
reason. The full structure and the rules: [folders.md](skills/paper-movie/references/folders.md).

## Your notes

Write a note on any step. Notes stay in your browser and nobody sees them. Press **Copy all notes** and paste them to your agent; it knows
which step you mean, answers, and improves the page.

## Your data stay yours

- Everything runs on your computer. The pages load fonts from Google Fonts; nothing else is loaded or sent by the pages.
- Your AI agent reads your project files. What it sends to its provider depends on the agent you use.
- **A page contains the data it shows.** Do not publish a movie of unpublished or personal data.
- Blinded groups or excluded samples can be forbidden in `viewer/project.json`; the build stops if one appears.

## What is inside

```
AGENTS.md                    what any agent should do when it opens this repository
skills/paper-movie/          the skill: copy this folder to use it somewhere else
  SKILL.md                   how to make a movie
  references/recording.md    recording one plot: pictures, formulas, decision cards
  references/folders.md      how to organise a project
  references/parallel.md     several agents at the same time, with the brief for them
  scripts/movie.py           init, status, story, serve, shot, copies
  scripts/stepviewer.py      the recorder and page builder
example/                     a complete small project
tests/                       python tests/test_movie.py
```

## Limits

- The explanations are written by an AI agent. The numbers come from your code, but read the words with the same care as any draft.
- A passed check only says that the checked condition is true. It does not prove that the analysis is right.
- Published panels are shown if the figure files are in `viewer/panels/`.

## Licence

Not decided yet. Until a licence is added here, all rights are reserved.
