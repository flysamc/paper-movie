"""Record the steps of an analysis while it runs, build one self-contained page per plot or table (an act), and join them
into a movie of the whole paper (chapters = figures).

Inside an analysis (see references/recording.md):

    from stepviewer import View, bars, shift, ranges, heat, dots, lines, hist
    V = View("item-id", question="What does this plot answer?")
    ...analysis code...
    V.step("filter", "Keep samples with a blank", before=(161, "samples"), after=(140, "samples"),
           explain={"q = u[": "Keep rows marked yes."}, picture=bars(labels, values), table=df,
           seen=[("Short headline", "One or two sentences.")], ask=[("Short question?", "Why it matters.")],
           checks=[(len(q) == 140, "140 samples kept")])

A View does nothing unless it is asked for, so the normal run and CI are unchanged:

    python analysis.py --view item-id                   record and build figures/viewer/item-id.html
    python analysis.py --view item-id --run "No blanks"  record a what-if run next to the first one

From the shell:

    python stepviewer.py build ITEM     rebuild a page from its saved records
    python stepviewer.py story          rebuild every page and the contents page, so that all links between acts are right
    python stepviewer.py index          contents page of all viewers, grouped by chapter
    python stepviewer.py list           what has been recorded

Needs Python 3.9 or later; numpy and pandas only if the analysis uses them.
"""
import ast
import base64
import html
import io
import inspect
import json
import linecache
import math
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

TYPES = {"start": "Start", "filter": "Filter", "transform": "Transform", "summarize": "Summarize",
         "compare": "Compare", "combine": "Combine", "model": "Model", "test": "Test", "result": "Result"}
# The picture each type of step normally gets, so that a filter looks like a filter in every project.
USUAL = {"start": ("bars",), "filter": ("bars",), "transform": ("shift", "lines"), "summarize": ("heat", "ranges", "bars"),
         "compare": ("ranges", "heat", "shift"), "combine": ("dots", "lines"), "model": ("dots", "lines"), "test": ("hist",)}
MAX_MARKS = 6000
SKILL = Path(__file__).resolve().parent.parent


class ViewerError(Exception):
    pass


def _take(argv):
    """Read --view ITEM and --run NAME and remove them, so that the project's own argument parser never sees them."""
    want, run, rest, i = [], "As analysed", argv[:1], 1
    while i < len(argv):
        a, eq, v = argv[i].partition("=")
        if a in ("--view", "--run"):
            if not eq:
                i += 1
                if i >= len(argv):
                    sys.exit(f"viewer: {a} needs a value")
                v = argv[i]
            if a == "--view":
                want.append(v)
            else:
                run = v
        else:
            rest.append(argv[i])
        i += 1
    if run != "As analysed" and "--accept" in rest:
        sys.exit("viewer: a what-if run must not change the accepted numbers (--run together with --accept)")
    argv[:] = rest
    return want, run


WANT, RUN = _take(sys.argv)      # done on import: import this module before the project parses its arguments


def find_root(start=None):
    """The project folder: the nearest parent that holds viewer/project.json."""
    p = Path(start or Path.cwd()).resolve()
    for d in (p, *p.parents):
        if (d / "viewer" / "project.json").exists():
            return d
    raise ViewerError("viewer/project.json not found. Copy assets/project.example.json of the skill there first.")


def project(root):
    p = json.loads((root / "viewer" / "project.json").read_text(encoding="utf-8"))
    for k in ("name", "question", "groups"):
        if k not in p:
            raise ViewerError(f"viewer/project.json has no '{k}'")
    return p


def out_dir(root, p):
    d = root / p.get("output", "figures/viewer")
    (d / "records").mkdir(parents=True, exist_ok=True)
    return d


# ------------------------------------------------------------------------------------------------ plain values
def plain(v):
    """numpy, pandas and missing values to what JSON can hold."""
    if v is None or isinstance(v, (str, bool)):
        return v
    if hasattr(v, "item") and not hasattr(v, "__len__"):
        v = v.item()
    if isinstance(v, bool) or isinstance(v, int):
        return v
    if isinstance(v, float):
        return None if math.isnan(v) or math.isinf(v) else float(f"{v:.6g}")
    if isinstance(v, dict):
        return {str(k): plain(x) for k, x in v.items()}
    if hasattr(v, "tolist"):
        return plain(v.tolist())
    if isinstance(v, (list, tuple)) or hasattr(v, "__iter__"):
        return [plain(x) for x in v]
    return None if str(v) in ("NaT", "<NA>") else str(v)


def _col(name, v, n=None):
    v = plain(list(v))
    if n is not None and len(v) != n:
        raise ViewerError(f"{name} has {len(v)} values, expected {n}")
    return v


def _pic(kind, marks, **kw):
    if marks > MAX_MARKS:
        raise ViewerError(f"{kind}: {marks} marks. Show a summary or a stated sample (at most {MAX_MARKS}).")
    return dict(kind=kind, **{k: v for k, v in kw.items() if v is not None})


# ------------------------------------------------------------------------------------------------ the standard pictures
def bars(labels, values, totals=None, groups=None, unit=""):
    """How much there is, or how much is left. totals draws what was there before as a dashed outline."""
    n = len(list(labels))
    return _pic("bars", n, labels=_col("labels", labels), values=_col("values", values, n),
                totals=_col("totals", totals, n) if totals is not None else None,
                groups=_col("groups", groups, n) if groups is not None else None, unit=unit)


def shift(labels, before, after, groups=None, ylab="", log=False, names=("before", "after")):
    """The same things before and after a change; each dot travels from one to the other."""
    n = len(list(labels))
    return _pic("shift", n, labels=_col("labels", labels), before=_col("before", before, n), after=_col("after", after, n),
                groups=_col("groups", groups, n) if groups is not None else None, ylab=ylab, log=log, names=list(names))


def ranges(labels, series, ylab="", log=False):
    """Categories compared between groups. series = {group: (middle, low, high)}, e.g. median and quartiles."""
    n = len(list(labels))
    s = [dict(group=str(g), mid=_col(g, t[0], n), lo=_col(g, t[1], n), hi=_col(g, t[2], n)) for g, t in series.items()]
    return _pic("ranges", n * len(s), labels=_col("labels", labels), series=s, ylab=ylab, log=log)


def heat(rows, cols, values, low="low", high="high", digits=2, center=None, limits=None):
    """A table as color. values[row][col]; missing stays empty. center: value drawn neutral (two-sided color).
    limits=(0, 40): ends of the color scale. Set them when the values are nearly equal, or 39 and 40 get opposite colors."""
    v = plain(values)
    if len(v) != len(list(rows)) or any(len(r) != len(list(cols)) for r in v):
        raise ViewerError("heat: values must be rows x cols")
    return _pic("heat", len(v) * len(v[0]), rows=_col("rows", rows), cols=_col("cols", cols), values=v, low=low, high=high,
                digits=digits, center=center, limits=plain(limits))


def dots(x, y, labels, groups=None, xlab="", ylab="", line=None, logx=False, logy=False):
    """Two quantities against each other. line = (slope, intercept) as fitted in the analysis."""
    n = len(list(labels))
    return _pic("dots", n, x=_col("x", x, n), y=_col("y", y, n), labels=_col("labels", labels),
                groups=_col("groups", groups, n) if groups is not None else None, xlab=xlab, ylab=ylab,
                line=plain(list(line)) if line is not None else None, logx=logx, logy=logy)


def lines(series, xlab="", ylab="", log=False, panel=None):
    """Something followed over time or along a gradient. series = [(name, group, x, y), ...]
    panel: draw it like the published panel, dict(title=, sub=, xlim=, ylim=, xticks=, yticks=, legend={group: text}, zero=True)."""
    if panel is not None and set(panel) - {"title", "sub", "xlim", "ylim", "xticks", "yticks", "legend", "zero"}:
        raise ViewerError(f"lines: panel takes title, sub, xlim, ylim, xticks, yticks, legend, zero; got {', '.join(panel)}")
    s = [dict(name=str(a), group=str(g), x=_col("x", x), y=_col("y", y, len(list(x)))) for a, g, x, y in series]
    return _pic("lines", sum(len(k["x"]) for k in s), series=s, xlab=xlab, ylab=ylab, log=log, panel=plain(panel))


def hist(values, observed=None, xlab="", bins=40):
    """Where one observed value falls among many, e.g. shuffled results."""
    v = [x for x in plain(list(values)) if x is not None]
    if not v:
        raise ViewerError("hist: no values")
    lo, hi = min(v + [observed] * (observed is not None)), max(v + [observed] * (observed is not None))
    pad = (hi - lo) * 0.04 or 1.0
    lo, hi = lo - pad, hi + pad
    c = [0] * bins
    for x in v:
        c[min(bins - 1, int((x - lo) / (hi - lo) * bins))] += 1
    return _pic("hist", bins, counts=c, lo=lo, hi=hi, n=len(v), observed=plain(observed), first=v[:300], xlab=xlab)


LAYERS = {"line": ("x", "y"), "dots": ("x", "y"), "seg": ("x", "y", "x2", "y2"), "rect": ("x", "y", "x2", "y2"), "band": ("x", "lo", "hi"), "text": ("x", "y", "text")}


def panel(layers, xlab="", ylab="", xlim=None, ylim=None, xticks=None, yticks=None, logx=False, logy=False, title="", sub="",
          legend=None, zero=None, yaxis=True):
    """A published panel redrawn from its parts, in data coordinates. layers = [dict(kind, group, ...), ...], drawn in order:
      line  x, y            a line; name, width, dash, alpha
      dots  x, y            points; labels (shown when clicked), size (radius in pixels, one or one per point), open, square, diamond, triangle, alpha
      seg   x, y, x2, y2    straight strokes: medians, error bars, spectra; labels, width, dash
      rect  x, y, x2, y2    bars and boxes; labels, open
      band  x, lo, hi       a shaded range; alpha
      text  x, y, text      words; anchor start/middle/end, bold, size
    group gives the color (viewer/project.json). xticks, yticks: values, or {value: "label"}, where a label may hold a line break.
    zero: draw a dashed line at this y. legend: [(group, "text"), ...] or [(group, "text", "line"), ...]."""
    out, marks = [], 0
    for la in layers:
        k = la.get("kind")
        if k not in LAYERS:
            raise ViewerError(f"panel: layer kind {k!r}: use one of {', '.join(LAYERS)}")
        d = {a: _col(f"{k} {a}", la[a]) for a in LAYERS[k]}
        n = len(d[LAYERS[k][0]])
        for a, v in d.items():
            if len(v) != n:
                raise ViewerError(f"panel: {k} layer: {a} has {len(v)} values, expected {n}")
        for a, v in la.items():
            if a not in d and a != "kind":
                d[a] = plain(list(v)) if a in ("labels", "size") and hasattr(v, "__iter__") and not isinstance(v, str) else plain(v)
        if isinstance(d.get("labels"), list) and len(d["labels"]) != n:
            raise ViewerError(f"panel: {k} layer: labels has {len(d['labels'])} values, expected {n}")
        marks += n
        out.append(dict(d, kind=k))

    def ticks(t):
        return None if t is None else [[plain(a), str(b)] for a, b in (t.items() if isinstance(t, dict) else [(a, a) for a in plain(list(t))])]
    return _pic("panel", marks, layers=out, xlab=xlab, ylab=ylab, xlim=plain(xlim), ylim=plain(ylim), xticks=ticks(xticks), yticks=ticks(yticks),
                logx=logx, logy=logy, title=title, sub=sub, legend=plain(legend), zero=plain(zero), yaxis=yaxis)


def _table(t, title, note):
    if t is None:
        return None
    if hasattr(t, "columns"):
        cols, rows = [str(c) for c in t.columns], plain(t.values.tolist())
    else:
        cols, rows = [str(c) for c in t[0]], plain(t[1])
    return dict(title=title, note=note, cols=cols, rows=rows[:400], more=max(0, len(rows) - 400))


def picture_table(p):
    """The numbers behind a picture, for steps that were recorded without a table of their own."""
    k, note = p["kind"], ""
    grp = p.get("groups")
    if k == "bars":
        cols = ["", *(["group"] if grp else []), p.get("unit") or "value", *(["before"] if p.get("totals") else [])]
        rows = [[a, *([grp[i]] if grp else []), p["values"][i], *([p["totals"][i]] if p.get("totals") else [])] for i, a in enumerate(p["labels"])]
    elif k == "shift":
        cols = ["", *p["names"]]
        rows = [[a, p["before"][i], p["after"][i]] for i, a in enumerate(p["labels"])]
        note = p.get("ylab", "")
    elif k == "ranges":
        cols = ["", "group", "middle", "low", "high"]
        rows = [[a, s["group"], s["mid"][i], s["lo"][i], s["hi"][i]] for i, a in enumerate(p["labels"]) for s in p["series"] if s["mid"][i] is not None]
        note = p.get("ylab", "")
    elif k == "heat":
        cols, rows = ["", *map(str, p["cols"])], [[a, *p["values"][i]] for i, a in enumerate(p["rows"])]
    elif k == "dots":
        cols = ["", *(["group"] if grp else []), p.get("xlab") or "x", p.get("ylab") or "y"]
        rows = [[a, *([grp[i]] if grp else []), p["x"][i], p["y"][i]] for i, a in enumerate(p["labels"])]
    elif k == "lines":
        if all(s["x"] == p["series"][0]["x"] for s in p["series"]):
            cols = [p.get("xlab") or "x", *(s["name"] for s in p["series"])]
            rows = [[x, *(s["y"][i] for s in p["series"])] for i, x in enumerate(p["series"][0]["x"])]
            note = p.get("ylab", "")
        else:
            cols, rows = ["", p.get("xlab") or "x", p.get("ylab") or "y"], [[s["name"], x, y] for s in p["series"] for x, y in zip(s["x"], s["y"])]
    elif k == "hist":
        w = (p["hi"] - p["lo"]) / len(p["counts"])
        cols = [f"{p.get('xlab') or 'value'}: from", "to", "how many"]
        rows = [[p["lo"] + i * w, p["lo"] + (i + 1) * w, c] for i, c in enumerate(p["counts"]) if c]
        note = f"{p['n']:,} values in all" + (f"; observed: {p['observed']:.4g}" if p.get("observed") is not None else "")
    elif k == "panel":
        def named(ticks):
            """Positions that stand for words (such as Control and Drought): show the word, not the position."""
            t = [a for a in ticks or [] if a[1].strip()]
            if not t or all(re.fullmatch(r"[-\u2212]?[\d.,]+(e-?\d+)?", a[1].strip()) for a in t):
                return lambda v: v
            return lambda v: v if v is None else " ".join(min(t, key=lambda a: abs(a[0] - v))[1].split())
        nx, ny = named(p.get("xticks")), named(p.get("yticks"))
        use = sorted((la for la in p["layers"] if la["kind"] != "text"), key=lambda la: len(la["x"]))      # small, named layers first
        two, rows = any("x2" in la or "lo" in la for la in use), []
        for la in use:
            lab = la.get("labels")
            for i, x in enumerate(la["x"]):
                a = lab[i] if isinstance(lab, list) else lab or la.get("name") or ""
                y, x2, y2 = (la["lo"][i], None, la["hi"][i]) if la["kind"] == "band" else (la["y"][i], *((la["x2"][i], la["y2"][i]) if "x2" in la else (None, None)))
                rows.append([a, la.get("group") or "", nx(x), ny(y), *([nx(x2), ny(y2)] if two else [])])
        xn, yn = p.get("xlab") or "across", p.get("ylab") or "up"
        cols = ["", "group", xn, yn, *(["to (across)", "to (up)"] if two else [])]
        rows = [r[:4] + ["" if b is None or b == a else b for a, b in zip(r[2:4], r[4:])] for r in rows]
    else:
        return None
    for c in range(len(cols) - 1, -1, -1):                   # a column without any entry says nothing
        if rows and len(cols) > 1 and all(r[c] in ("", None) for r in rows):
            cols, rows = cols[:c] + cols[c + 1:], [r[:c] + r[c + 1:] for r in rows]
    return _table((cols, rows), "The numbers in the plot", note) if rows else None


# ------------------------------------------------------------------------------------------------ formulas
SYMBOLS = {"ge": "\u2265", "le": "\u2264", "ne": "\u2260", "times": "\u00d7", "cdot": "\u00b7", "in": "\u2208", "rho": "\u03c1", "sigma": "\u03c3",
           "mu": "\u03bc", "alpha": "\u03b1", "beta": "\u03b2", "Delta": "\u0394", "lambda": "\u03bb", "to": "\u2192", "pm": "\u00b1", "approx": "\u2248",
           "ldots": "\u2026", "sum": "\u2211", "prod": "\u220f", "bigcup": "\u22c3", "infty": "\u221e"}
BIG = ("sum", "prod", "bigcup")


def mathml(tex, block=True):
    """A small part of LaTeX to MathML, which browsers draw without any library: letters, numbers, _ ^ {}, \\frac, \\sqrt,
    \\text{words}, \\op{median}, \\sum and the names in SYMBOLS. Anything else is refused, so that no formula is half drawn."""
    tok = re.findall(r"\\[A-Za-z]+|\\[;, ]|\d+(?:\.\d+)?|\s+|.", tex)
    if any(ord(c) < 32 for c in tex):
        raise ViewerError(f"formula {tex!r}: a backslash was lost; write r\"\\\\text{{...}}\" or double the backslash")
    pos = 0

    def words():
        nonlocal pos
        if pos >= len(tok) or tok[pos] != "{":
            raise ViewerError(f"formula '{tex}': {{ expected")
        pos, out = pos + 1, ""
        while pos < len(tok) and tok[pos] != "}":
            out, pos = out + tok[pos], pos + 1
        pos += 1
        return html.escape(out)

    def atom():
        """One item and whether its limits belong under and over it."""
        nonlocal pos
        while pos < len(tok) and tok[pos].isspace():
            pos += 1
        if pos >= len(tok):
            raise ViewerError(f"formula '{tex}' ends too early")
        t, pos = tok[pos], pos + 1
        if t == "{":
            return row("}"), False
        if t == "\\frac":
            a, b = atom()[0], atom()[0]
            return f"<mfrac>{a}{b}</mfrac>", False
        if t == "\\sqrt":
            return f"<msqrt>{atom()[0]}</msqrt>", False
        if t == "\\text":
            w = words()                                  # browsers drop spaces at the ends, so keep them as fixed spaces
            return "<mtext>" + "\u00a0" * (len(w) - len(w.lstrip())) + w.strip() + "\u00a0" * (len(w) - len(w.rstrip())) + "</mtext>", False
        if t == "\\op":
            return f"<mi mathvariant='normal'>{words()}</mi>", True
        if t in ("\\;", "\\,", "\\ "):
            return "<mspace width='0.4em'/>", False
        if t[0] == "\\":
            if t[1:] not in SYMBOLS:
                raise ViewerError(f"formula '{tex}': {t} is not known. See SYMBOLS in stepviewer.py.")
            tag = "mo" if t[1:] in BIG or not SYMBOLS[t[1:]].isalpha() else "mi"
            return f"<{tag}>{SYMBOLS[t[1:]]}</{tag}>", t[1:] in BIG
        if t in "}_^":
            raise ViewerError(f"formula '{tex}': unexpected {t}")
        if t[0].isdigit():
            return f"<mn>{t}</mn>", False
        if t.isalpha():
            return f"<mi>{t}</mi>", False
        return f"<mo>{html.escape({'-': chr(0x2212)}.get(t, t))}</mo>", False

    def row(end):
        nonlocal pos
        out = []
        while True:
            while pos < len(tok) and tok[pos].isspace():
                pos += 1
            if pos >= len(tok):
                if end:
                    raise ViewerError(f"formula '{tex}': {end} is missing")
                break
            if tok[pos] == end:
                pos += 1
                break
            base, limits = atom()
            low = up = None
            while pos < len(tok) and tok[pos] in "_^":
                w, pos = tok[pos], pos + 1
                if w == "_":
                    low = atom()[0]
                else:
                    up = atom()[0]
            if low and up:
                base = f"<munderover>{base}{low}{up}</munderover>" if limits else f"<msubsup>{base}{low}{up}</msubsup>"
            elif low:
                base = f"<munder>{base}{low}</munder>" if limits else f"<msub>{base}{low}</msub>"
            elif up:
                base = f"<mover>{base}{up}</mover>" if limits else f"<msup>{base}{up}</msup>"
            out.append(base)
        return f"<mrow>{''.join(out)}</mrow>"
    return f"<math display='{'block' if block else 'inline'}'{' displaystyle=' + chr(39) + 'true' + chr(39) if block else ''}>{row(None)}</math>"


# ------------------------------------------------------------------------------------------------ recording
def _call(file, line):
    """First and last line of the View(...) or .step(...) call that is on this line."""
    tree = ast.parse("".join(linecache.getlines(str(file))))
    hits = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and n.lineno <= line <= n.end_lineno
            and (getattr(n.func, "attr", "") in ("step", "View") or getattr(n.func, "id", "") == "View")]
    if not hits:
        return line, line
    n = min(hits, key=lambda n: n.end_lineno - n.lineno)
    return n.lineno, n.end_lineno


def _card(c, code):
    """A function card: what a function does, how it is set here, which decision it holds and what the other choice gives.
    why=None means that no reason is written down in the project; the page then says so."""
    unknown = set(c) - {"name", "does", "settings", "choice", "other", "why", "source"}
    if unknown or not {"name", "does"} <= set(c):
        raise ViewerError(f"function card {c.get('name', '')!r}: name and does are needed, then settings, choice, other, why, source; got {', '.join(c)}")
    if c.get("choice") and "why" not in c:
        raise ViewerError(f"function card {c['name']!r}: a choice needs why=, the reason written down in the project, or None if there is none")
    for k in c.get("settings", {}):
        if not k.startswith("default") and k not in code:
            raise ViewerError(f"function card {c['name']!r}: setting '{k}' is not in the code of this step. Write 'default ...' if it is not set there.")
    return dict(name=c["name"], does=c["does"], settings=[[k, v] for k, v in c.get("settings", {}).items()], choice=c.get("choice", ""),
                other=c.get("other", ""), why=c.get("why") or "", source=inspect.getsource(c["source"]).rstrip() if c.get("source") else "")


class View:
    """One plot or one table. Inactive (and free) unless the run was started with --view ITEM or --view all."""

    def __init__(self, item, question, message="", root=None, numbers_of=None):
        """numbers_of: the items whose stored numbers this page shows, if they are kept under other ids; () if there are none."""
        self.on = item in WANT or "all" in WANT
        self.item, self.steps = item, []
        self.numbers_of = [item] if numbers_of is None else list(numbers_of)
        if not self.on:
            return
        if not re.fullmatch(r"[A-Za-z0-9_-]+", item):
            raise ViewerError("item ids: letters, digits, - and _ only")
        f = inspect.currentframe().f_back
        self.root = find_root(root or Path(f.f_code.co_filename).parent)
        self.project = project(self.root)
        self.run = RUN
        self.question, self.message, self.prev = question, message, 0
        self.last = _call(Path(f.f_code.co_filename), f.f_lineno)[1] + 1

    def step(self, kind, title, say="", before=None, after=None, explain=None, picture=None, table=None,
             table_title="", table_note="", views=None, seen=(), ask=(), checks=(), warn=""):
        """Close one step. The code since the previous step (or since View) is copied from the file that is running."""
        if not self.on:
            return
        if kind not in TYPES:
            raise ViewerError(f"step type '{kind}': use one of {', '.join(TYPES)}")
        f = inspect.currentframe().f_back
        code = self._code(f, explain or {})
        if picture and kind in USUAL and picture["kind"] not in USUAL[kind]:
            print(f"viewer note: a '{kind}' step usually shows {' or '.join(USUAL[kind])}, not {picture['kind']}")
        marks = picture and len(picture.get("labels") or picture.get("rows") or picture.get("series") or [])
        vs = []
        for v in views or ():
            keep = [bool(k) for k in v["keep"]]
            if len(keep) != marks:
                raise ViewerError(f"view '{v['name']}': keep has {len(keep)} values, the picture has {marks}")
            vs.append(dict(name=v["name"], keep=keep, note=v.get("note", "")))
        s = dict(type=TYPES[kind], title=title, say=say, before=plain(before), after=plain(after), code=code,
                 picture=picture, table=_table(table, table_title or title, table_note), views=vs,
                 seen=[self._find(x) for x in seen], ask=[self._find(x) for x in ask],
                 checks=[dict(ok=bool(a), text=b) for a, b in checks], warn=warn)
        self._guard(s)
        self.steps.append(s)

    @staticmethod
    def _find(x):
        if isinstance(x, str) or len(x) < 2:
            raise ViewerError(f"finding {x!r}: give (headline, detail) or (headline, detail, [labels to mark])")
        if len(x[0]) > 60:
            raise ViewerError(f"headline too long ({len(x[0])} characters, at most 60): {x[0]}")
        return dict(h=x[0], d=x[1], mark=plain(list(x[2])) if len(x) > 2 else [])

    def _code(self, f, explain):
        """The lines that ran between the previous step and this one, straight from the source file."""
        file = Path(f.f_code.co_filename)
        start, end = _call(file, f.f_lineno)
        a, src = self.last, [linecache.getline(str(file), i).rstrip("\n") for i in range(self.last, start)]
        if start <= self.prev:
            raise ViewerError(f"step at line {start} was already recorded or comes before the last one: do not record inside a loop")
        self.last, self.prev = end + 1, start
        while src and not src[0].strip():
            a, src = a + 1, src[1:]
        while src and not src[-1].strip():
            src.pop()
        ex = []
        for frag, words in explain.items():
            hit = [i for i, l in enumerate(src) if frag in l]
            if not hit:
                raise ViewerError(f"explain: '{frag}' is not in the code of this step (lines {a}-{a + len(src) - 1})")
            e = dict(line=a + hit[0], frag=frag, say=words)
            if isinstance(words, dict):
                unknown = set(words) - {"say", "formula", "where", "example", "function"}
                if unknown or "say" not in words:
                    raise ViewerError(f"explain '{frag}': use say (needed), formula, where, example, function; got {', '.join(words)}")
                cards = words.get("function") or []
                e["cards"] = [_card(c, "\n".join(src)) for c in ([cards] if isinstance(cards, dict) else cards)]
                e.update(say=words["say"], example=words.get("example", ""), formula=mathml(words["formula"]) if words.get("formula") else "",
                         where=[[mathml(k, block=False), v] for k, v in words.get("where", {}).items()])
            ex.append(e)
        ind = min((len(l) - len(l.lstrip()) for l in src if l.strip()), default=0)
        try:
            name = str(file.resolve().relative_to(self.root))
        except ValueError:
            name = file.name
        return dict(file=name, fn=f.f_code.co_name, start=a, lines=[l[ind:] for l in src],
                    explain=sorted(ex, key=lambda e: e["line"]))

    def _guard(self, s):
        """Project rules that must not depend on anyone remembering them."""
        p = s["picture"] or {}
        used = set(p.get("groups") or []) | {k["group"] for k in p.get("series", [])} | {k.get("group") for k in p.get("layers", [])} | {k[0] for k in p.get("legend") or [] if isinstance(k, list)}
        missing = sorted(str(g) for g in used if g is not None and str(g) not in self.project["groups"])
        if missing:
            raise ViewerError(f"no color in viewer/project.json for: {', '.join(missing)}. Add it there once, "
                              "so that the group keeps its color in every viewer.")
        # what is shown, not the code: code that leaves excluded samples out has to name them
        text = json.dumps({k: v for k, v in s.items() if k not in ("code", "warn")} |
                          {"examples": [[e["say"], e.get("example", ""), [{k: v for k, v in c.items() if k != "source"} for c in e.get("cards", [])]]
                                        for e in s["code"]["explain"]]}, ensure_ascii=False)
        for r in self.project.get("forbidden", []):
            if re.search(r["match"], text, re.I):
                raise ViewerError(f"viewer/project.json forbids this content ({r['match']}): {r['why']}")
        for r in self.project.get("caution", []):
            if re.search(r["match"], text, re.I) and r["text"] not in s["warn"]:
                s["warn"] = (s["warn"] + " " + r["text"]).strip()

    def finish(self, numbers=None, expected=None):
        """Save the record and build the page. numbers: this run's [{item_id, key, value}]; expected: the accepted csv."""
        if not self.on:
            return None
        if not self.steps:
            raise ViewerError(f"{self.item}: no steps recorded")
        # a what-if run is meant to differ, so only the normal run is held against the accepted numbers
        if self.numbers_of and numbers is not None and expected is not None and self.run == "As analysed" and Path(expected).exists():
            self.steps[-1]["checks"].append(self._accepted(numbers, expected))
        rec = dict(item=self.item, run=self.run, question=self.question, message=self.message, date=str(date.today()),
                   commit=self._commit(), steps=self.steps)
        d = out_dir(self.root, self.project)
        slug = re.sub(r"[^a-z0-9]+", "-", self.run.lower()).strip("-")
        (d / "records" / f"{self.item}--{slug}.json").write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
        page = build(self.item, self.root)
        print(f"viewer: {page.relative_to(self.root)} ({len(self.steps)} steps, run '{self.run}')")
        return page

    def _accepted(self, numbers, expected):
        import csv
        with open(expected, newline="", encoding="utf-8") as fh:
            exp = {(r["item_id"], r["key"]): r["value"] for r in csv.DictReader(fh)}
        mine = [n for n in numbers if n["item_id"] in self.numbers_of]

        def same(a, b):
            a = "" if a is None else a
            try:
                return abs(float(a) - float(b)) <= 1e-9 + 1e-6 * abs(float(b))
            except ValueError:
                return str(a) == str(b)
        good = sum((n["item_id"], n["key"]) in exp and same(n["value"], exp[(n["item_id"], n["key"])]) for n in mine)
        return dict(ok=bool(mine) and good == len(mine),
                    text=f"{good} of {len(mine)} stored numbers behind this plot equal the accepted ones in {Path(expected).name}."
                    if mine else "This plot has no stored numbers yet.")

    def _commit(self):
        def git(*a):
            return subprocess.run(["git", *a], cwd=self.root, capture_output=True, text=True).stdout.strip()
        try:
            c = git("rev-parse", "--short", "HEAD")
            return c + (" with uncommitted changes" if c and git("status", "--porcelain", "--untracked-files=no") else "")
        except OSError:
            return ""


# ------------------------------------------------------------------------------------------------ pages
def records(root, p, item=None):
    d = out_dir(root, p) / "records"
    r = [json.loads(f.read_text(encoding="utf-8")) for f in sorted(d.glob(f"{item or '*'}--*.json"))]
    return sorted(r, key=lambda x: (x["item"], x["run"] != "As analysed", x["run"]))


def acts(p):
    """The story: chapters in order, each with its acts. An entry of items is an id, or dict(item, panel, title, box)."""
    out = []
    for c in p.get("chapters", []):
        out.append(dict(c, acts=[dict(a) if isinstance(a, dict) else dict(item=a, panel="", title="") for a in c["items"]]))
    return out


def panel_image(root, chapter, act, width=1000):
    """The published panel, cut out of the figure file of its chapter (image, box = left, top, right, bottom as fractions)."""
    f = chapter.get("image")
    if not f or not act.get("box") or not (root / f).exists():
        return ""
    try:
        from PIL import Image
    except ImportError:
        print("viewer note: install pillow to show the published panels")
        return ""
    im = Image.open(root / f).convert("RGB")
    w, h = im.size
    a, b, c, d = act["box"]
    im = im.crop((int(a * w), int(b * h), int(c * w), int(d * h)))
    if im.size[0] > width:
        im = im.resize((width, round(im.size[1] * width / im.size[0])), Image.LANCZOS)
    buf = io.BytesIO()
    im.quantize(128).save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def story_of(item, root, p):
    """Where this page sits in the story: its chapter, the acts beside it, the one before and after, the published panel."""
    ch = acts(p)
    order = [(i, a) for i, c in enumerate(ch) for a in c["acts"]]
    pos = next((k for k, (_, a) in enumerate(order) if a["item"] == item), None)
    if pos is None:
        return None
    have = {r["item"] for r in records(root, p)}

    def ref(k):
        if not 0 <= k < len(order):
            return None
        i, a = order[k]
        return dict(item=a["item"], panel=a.get("panel", ""), title=a.get("title", ""), chapter=ch[i]["name"], ready=a["item"] in have)
    i, a = order[pos]
    ready = [k for k in range(len(order)) if order[k][1]["item"] in have]
    return dict(chapter=ch[i]["name"], title=ch[i].get("title", ""), panel=a.get("panel", ""), act=a.get("title", ""),
                acts=[ref(k) for k in range(len(order)) if order[k][0] == i], prev=ref(max([k for k in ready if k < pos], default=-1)),
                next=ref(min([k for k in ready if k > pos], default=len(order))), image=panel_image(root, ch[i], a))


def build(item, root=None):
    root = Path(root or find_root())
    p = project(root)
    runs = records(root, p, item)
    if not runs:
        raise ViewerError(f"nothing recorded for {item}; run the analysis with --view {item}")
    for s in (s for r in runs for s in r["steps"]):
        if not s["table"] and s["picture"]:
            s["table"] = picture_table(s["picture"])
    story = story_of(item, root, p)
    chapter = story["chapter"] if story else ""
    data = dict(project=dict(name=p["name"], groups=p["groups"], marks=p.get("marks", {})), chapter=chapter, item=item, runs=runs, story=story)
    js = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/").replace(" ", " ")
    t = (SKILL / "assets" / "viewer.html").read_text(encoding="utf-8")
    t = t.replace("<!--TITLE-->", html.escape(item)).replace("/*DATA*/null", js)
    f = out_dir(root, p) / f"{item}.html"
    f.write_text(t, encoding="utf-8")
    index(root)
    return f


def index(root=None):
    """Contents page: chapters (figures) with their paragraphs (plots and tables)."""
    root = Path(root or find_root())
    p = project(root)
    first = {}
    for r in records(root, p):
        first.setdefault(r["item"], r)
    e, ch, n = html.escape, acts(p), 0
    used = {a["item"] for c in ch for a in c["acts"]}
    rest = [i for i in first if i not in used]
    if rest:
        ch.append(dict(name="More", title="Not in a figure yet", acts=[dict(item=i, panel="", title=i) for i in rest]))
    out, total, ready = [], 0, 0

    def card(c, a):
        nonlocal n, ready
        r, img = first.get(a["item"]), panel_image(root, c, a, 560)
        pic = f"<img alt='' loading='lazy' src='{img}'>" if img else f"<span class='no'>{e(a.get('panel') or a['item'])}</span>"
        head = f"<b>{e(a.get('panel', ''))}</b> {e(a.get('title') or a['item'])}"
        if not r:
            return f"<li class='wait'><div class='pic'>{pic}</div><h3>{head}</h3><p>Not made yet.</p></li>"
        n, ready = n + 1, ready + 1
        bad = sum(not k["ok"] for s in r["steps"] for k in s["checks"])
        flag = f"<em class='bad'>{bad} open check{'s' * (bad > 1)}</em>" if bad else ""
        return (f"<li data-i='{e(a['item'])}'><a href='{e(a['item'])}.html'><div class='pic'>{pic}</div><h3>{head}</h3><p>{e(r['question'])}</p>"
                f"<small>{len(r['steps'])} steps {flag}<em class='seen' hidden>Watched</em></small></a></li>")
    for c in ch:
        cards = "".join(card(c, a) for a in c["acts"])
        total += len(c["acts"])
        out.append(f"<section><header><span>{e(c['name'])}</span><h2>{e(c.get('title') or c['name'])}</h2><p>{e(c.get('question', ''))}</p>"
                   f"{'<p class=msg>' + e(c['message']) + '</p>' if c.get('message') else ''}</header><ul>{cards}</ul></section>")
    t = (SKILL / "assets" / "index.html").read_text(encoding="utf-8")
    f = out_dir(root, p) / "index.html"
    for k, v in (("NAME", e(p["name"])), ("QUESTION", e(p["question"])), ("COUNT", f"{len(ch)} figures, {ready} of {total} plots explained"), ("BODY", "".join(out))):
        t = t.replace(f"<!--{k}-->", v)
    f.write_text(t, encoding="utf-8")
    return f


def main(a):
    if a[:1] == ["build"] and len(a) == 2:
        print(build(a[1]))
    elif a == ["story"]:
        root = find_root()
        for i in sorted({r["item"] for r in records(root, project(root))}):
            build(i, root)
        print(index(root))
    elif a == ["index"]:
        print(index())
    elif a == ["list"]:
        root = find_root()
        for r in records(root, project(root)):
            print(f"{r['item']:24} {r['run']:24} {len(r['steps'])} steps  {r['date']}  {r['commit']}")
    else:
        print(__doc__)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except ViewerError as err:
        sys.exit(f"viewer: {err}")
