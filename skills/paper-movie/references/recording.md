# Recording the steps

## Setup, once per project

In the main analysis file, after the imports (adapt the path to the project's own root variable):

```python
sys.path.insert(0, str(ROOT / ".agents" / "skills" / "paper-movie" / "scripts"))
from stepviewer import View, bars, dots, heat, hist, lines, panel, ranges, shift  # does nothing without --view ITEM
```

Without `--view` a `View` returns at once, so normal runs, stored numbers and CI do not change. Check that: the project's own
check must give the same output before and after. The import removes `--view` and `--run` from the command line, so it
works with any argument parser, as long as the import comes before the arguments are parsed. If the skill folder is not committed, CI cannot import it.

## In the analysis

```python
V = View("item-id", question="One sentence?")            # first line of the section
...the analysis...
if V.on:                                                  # only for work that the viewer alone needs
    small = table.groupby("batch").size()
V.step("filter", "Keep runs with a blank", ...)           # closes the step: the code since the last step is copied
...
V.finish(R.numbers, EXPECTED)                             # saves and builds; compares this item with the accepted numbers
```

Rules the recorder enforces:
- The code of a step is everything between the previous `step` (or `View`) and this one. Put `step` right after the lines it
  describes. It cannot be called in a loop; loop first, then record the result.
- `explain` keys are fragments that must occur in that code, in one line. Values are the plain sentence.
- A value can also be `dict(say=, formula=, where={}, example=, function=)`: the sentence, the same thing as a formula or in short
  pseudo-code, what each symbol means, and the formula with real numbers. Give one to every line that calculates or selects
  something. See "Formulas" below.
- Every group needs a color in `viewer/project.json`. Add it there once. Do not reuse a color for another group.
- `caution` patterns add a red line to the step; `forbidden` patterns stop the build. Both look at what is shown (text,
  picture, table), not at the code.

`step(kind, title, say, before=(n, unit), after=(n, unit), explain={}, picture=, table=, table_title=, table_note=, views=[],
seen=[], ask=[], checks=[], warn="")`

- `seen` and `ask`: `(headline, detail)` or `(headline, detail, [labels to mark in the picture])`
- `checks`: `(condition, "what should be true")`
- `views`: buttons under the plot: `dict(name="D6", keep=[True, False, ...], note="what this view shows")`, one value per label
  (bars, ranges, shift, dots), row (heat) or series (lines). With more than 16 rows the page opens on the first view.
- `table`: a DataFrame or `(columns, rows)`; the first 400 rows are shown. Without one, the page lists the numbers of the picture by itself;
  give your own when a reader needs more than that, for example single samples behind a median.

## Pictures

| Call | Use |
|---|---|
| `bars(labels, values, totals=, groups=, unit=)` | counts; `totals` draws what was there before |
| `shift(labels, before, after, groups=, ylab=, log=, names=)` | each thing before and after |
| `ranges(labels, {group: (middle, low, high)}, ylab=, log=)` | groups compared per category; say what low and high are |
| `heat(rows, cols, values, low=, high=, digits=, center=, limits=)` | a matrix; `center=0` for differences; `limits=(0, 40)` when values are nearly equal |
| `dots(x, y, labels, groups=, xlab=, ylab=, line=(slope, intercept), logx=, logy=)` | two quantities; the line comes from the analysis |
| `lines([(name, group, x, y), ...], xlab=, ylab=, log=)` | traces over time or gradient; missing values leave a gap |
| `hist(values, observed=, xlab=, bins=)` | one observed value among many |
| `panel(layers, xlab=, ylab=, xlim=, ylim=, xticks=, yticks=, logx=, logy=, title=, sub=, legend=, zero=, yaxis=)` | a published panel redrawn from its parts (lines, dots, strokes, bars, shaded ranges, words), for the result step; see its docstring |

**The result step must look like the published panel.** Readers compare the two. Open the figure first, then:
- use its colors for the groups in `viewer/project.json`, and `"marks"` for its symbols, e.g. `"low light": {"open": true, "square": true,
  "dash": true}`. Every picture then draws the group that way, with a symbol at each point of a line;
- give `lines(..., panel=dict(title=, sub=, xlim=, ylim=, xticks=, yticks=, legend={group: text}, zero=True))` the panel's own text and axes.
Look at both side by side before handing over.

At most 6,000 marks. For more, show a summary, or a sample and say so. Never thin data without saying it.

## The story: all figures together

`chapters` in `viewer/project.json` is the story: one chapter per figure, in order, with `name`, `title`, `question`, `message` (the
researcher's sentence, empty until they give it), `image` (the published figure file) and `items`. An item is an id, or
`{"item": id, "panel": "a", "title": "...", "box": [left, top, right, bottom]}`; `box` cuts the panel out of the figure file, in fractions
of its size. Every page then links to the plots beside it and to the next one, and shows the published panel under its own.
One plot has one page and one id. If its numbers are stored under another item, give `View(..., numbers_of=["that-item"])`.
After recording, run `python <skill>/scripts/movie.py story` to rebuild all links, and `movie.py serve` to watch. Opened as a plain file, some
browsers do not save notes. `page.html#3` opens step 3.

## Formulas

```python
explain=V.on and {
    "100 * (high - low) / low": dict(
        say="The gain: how much taller plants are in high light, as a percentage of the plants in low light.",
        formula=r"G = 100 \times \frac{H_{\text{high}} - H_{\text{low}}}{H_{\text{low}}}",
        where={"G": "gain in %", "H_{\\text{high}}": "median height in high light", "H_{\\text{low}}": "median height in low light"},
        example=f"Variety A: G = 100 \u00d7 ({h:.1f} - {l:.1f}) / {l:.1f} = {100 * (h - l) / l:.0f}%")} or None
```

- `formula` is a small part of LaTeX: `_ ^ {}`, `\frac`, `\sqrt`, `\sum`, `\text{words}`, `\op{median}` and the names in `SYMBOLS` in
  `stepviewer.py`. An unknown name stops the build.
- For a selection, write the condition in words and symbols: `\text{not } (w = 28 \;\text{and}\; h < 5)`.
- Use the same letter for the same thing in all steps of a page, and follow one real sample through the steps.
- Numbers in `example` come from the run, never typed in. Work the formula by itself and compare it with the value of the code
  in `checks`, so that a wrong formula shows up as a failed check.

## Function cards

Not for every function. Give a card where a function holds a decision (median or mean, which test, a limit, what happens with
missing values), or where its name does not tell a reader what it does. `function=` takes one `dict` or a list of them:

```python
function=dict(
    name="dropna()",
    does="Removes every plant that has at least one missing week. A plant with one gap is lost completely.",
    settings={"default how='any'": "One missing value is enough."},
    choice="Leave out plants with gaps, or use the weeks they have?",
    other=f"Using all measured weeks, the median in low light on day 28 is {m:.1f} cm instead of {k:.1f} cm (extra check).",
    why=None)
```

- `name` and `does` are needed. `does` says what comes in, what comes out, and the behaviour that can surprise.
- `settings`: each key must occur in the code of the step. For a setting that is not written there, start with `default `.
- `choice`: the decision as a question. A card with a choice opens as "Decision", one without as "Function".
- `other`: what another choice gives, calculated in this run and marked "(extra check)". Also check in `checks` that the same
  recalculation gives the stored result when nothing is changed. If it was not calculated, say so.
- `why`: the reason as written down in the project, with the place. `None` if none is written down; the page then says so.
  Never invent a reason or guess the researcher's. An open `why` is a useful finding: name it when you hand over.
- `source=my_test`: for the project's own functions, shows their code as it ran.

## A full example

`example/analysis.py` in the paper-movie repository records four plots of an invented experiment. Read `run_final_height` first: it has
a filter, a test explained from scratch, decision cards, a check that fails on purpose and a redrawn panel.

A good check is one that can fail. In the example, one check asks whether the filter removed equally many plants from both groups. It
did not, and the page says so.

## Work on a cluster

Heavy steps run on the cluster and their outputs are archived in the project as its rules say. Record from the archived
outputs, in the analysis that reads them. The first step says where they came from (step name, commit). Do not run the viewer
on the cluster, and do not copy raw data to make a picture.
