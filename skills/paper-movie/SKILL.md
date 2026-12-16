---
name: paper-movie
description: Turn a research project into a movie of the paper that a person can watch step by step. The paper is the movie, each figure is an episode, each plot is an act with its real analysis steps, formulas, decisions and checks. Use when asked to make or extend a paper movie, to explain, replay or visualize how a plot or result was made, to start a new analysis, plot or figure in a project that has viewer/project.json, or to set up a research project so that people and agents can follow it.
---

# Paper movie

An analysis is finished when the researcher can follow how each step led to the result, not when the result exists.
The researcher brings field knowledge and intuition. Your part is to run the analysis, show each step, and point to what is worth
their attention.

| In the movie | In the paper | In the project |
|---|---|---|
| Movie | the whole paper | `viewer/project.json` |
| Episode | one figure, main or supplementary | one entry of `chapters` |
| Act | one plot or table | one item id, one `View` in the analysis, one page |
| Scene | one analysis step | one `V.step(...)` |

One act has one question. Never put a whole figure into one act.

## Find out where the project stands

Read the project's own rules first (`AGENTS.md`, `CLAUDE.md`, its start page). They win over this file. Then look, do not ask what
you can see: data, code, figures, manuscript, decision log. Run `python <skill>/scripts/movie.py status`.

- **New project** (little or no data analysed): `references/folders.md`, then make an act for every plot from the first one on.
- **Ongoing project** (analyses exist): keep its structure and its code. Move and rename nothing unless asked. Add recordings to the
  existing analysis, without changing a result.
- **Movie exists**: add only what is new or changed. Finished acts stay.

For each plot of the paper check three things: the data, the code that makes it, the published picture. All three: record it. Data but
no code: tell the researcher, rebuild the analysis in the project's place for it, and show whether it gives the published plot. No data:
the act stays "Not made yet". Never draw a plot from a picture or from numbers read off a figure.

## Make the movie

1. **Story.** Fill in `viewer/project.json`: question, colors and symbols as in the paper, one chapter per figure with a title and a
   question, one item per plot. Show the list to the researcher and wait for their yes. Titles and questions are your suggestions;
   `message` is their sentence and stays empty until they give it.
2. **Pictures.** Copy the published figures to `viewer/panels/` and set `box` for each panel, so that every page shows the original.
3. **One act first.** Make one act completely and let the researcher watch it. It becomes the model for the others.
4. **The rest, in parallel** if your tool can run several agents: `references/parallel.md`. Otherwise one after the other.
5. **Join and check.** Merge, run the project's own check, `movie.py story`, look at every page, compare with the published panels.
6. **Hand over.** `movie.py serve` and the address. Then one list: what the paper says differently from the data, decisions without a
   written reason, samples that deserve a look. Most important first, with numbers.
7. **After they watched**, they paste notes copied from the pages. A note is a question or an idea, not a decision. Answer it, improve
   the page if the explanation failed, and write only decisions into the decision log.

## Make one act

Details, pictures, formulas and decision cards: `references/recording.md`. In short, 4 to 8 steps of these types:

| Type | Answers | Usual picture |
|---|---|---|
| start | What do we have? | bars |
| filter | What was left out, and how much? | bars with totals |
| transform | How did the values change? | shift, lines |
| summarize | What is typical for each group? | ranges, heat, bars |
| compare | Where do groups differ? | heat (two-sided), ranges, shift |
| combine | How do two things go together? | dots, lines |
| model | What line or model describes it? | dots with line |
| test | Could chance do this? | hist |
| result | The plot or table itself | panel |

Write for someone who knows the science but did not write the code:
- **First step:** the idea, not the data. Show what we look for with a few real samples a reader can count, in everyday words. All the
  data, the special terms and the known answer come in later steps. One new thing per step.
- **First picture:** shows the data as a reader thinks of them. If bars differ only because of how things were measured (number of
  files, peaks or repeats), show that reason itself, and say that it is not an amount.
- **Title:** what happens, in a few words. **say:** one to three plain sentences, no code names, each technical term explained once.
- **before and after:** the count that changed (60 plants to 57 plants).
- **explain:** every line that calculates or selects something: the plain sentence, the formula or short pseudo-code, what each symbol
  means, and the same formula with real numbers. Follow one real sample through all steps.
- **function cards:** where a function holds a decision: what it does, how it is set, what another choice gives (calculated), and the
  recorded reason. Say openly when no reason is written down.
- **seen:** what stands out, with numbers computed in the run. Headline of at most 60 characters, then the detail. Look for exceptions,
  groups that rest on few samples, one sample that dominates, missing references, defaults that replace missing values, filters that
  remove unevenly, and text in the figure that the data do not fully support.
  A headline that names a winner or a direction ("B gains more") must be computed, or written after looking at the numbers and
  protected by a check. Read every headline once more beside its numbers before handing over.
- **ask:** open questions. Put every interpretation here, never in `seen`. Mark general knowledge as such.
- **checks:** conditions evaluated by the code, not sentences you believe. A failed check stays visible; never drop it.
- **The result step** looks like the published panel: same colors, symbols, axes and legend.

## What is never allowed

- Text, numbers or code that did not come from the run. No typed-in values, no simplified "illustrative" code.
- Changing a result while recording. The project's own number check gives the same output before and after.
- Presenting your own extra calculation as the project's result. Mark it "(extra check)".
- Inventing a reason for a decision, or writing the message for the researcher.
- Hiding or softening a difference between the paper and the data.
- Working around a guard in `viewer/project.json` (blinded data, numbers not to be quoted). Ask instead.
- Publishing pages or data. A page contains the data it shows. Push, upload or share only when the researcher says so.

## What-if runs

Change one thing in the analysis, run with `--view ITEM --run "Short name"`, then put the code back and run normally, so that stored
results are the real ones. The page then switches between the runs. Report it either way: "still the same" is as useful as a change.
