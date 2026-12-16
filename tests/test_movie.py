"""Run with: python tests/test_movie.py   Checks the recorder, the example and the setup of a new project."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skills" / "paper-movie" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import stepviewer as sv  # noqa: E402


def run(*a, cwd, ok=True):
    r = subprocess.run([sys.executable, *map(str, a)], cwd=cwd, capture_output=True, text=True)
    assert (r.returncode == 0) == ok, f"{a}\n{r.stdout}\n{r.stderr}"
    return r.stdout + r.stderr


def refused(f, *a, **k):
    try:
        f(*a, **k)
    except sv.ViewerError:
        return True
    return False


def test_formulas():
    assert "<mfrac>" in sv.mathml(r"G = 100 \times \frac{a - b}{b}")
    assert "munderover" in sv.mathml(r"\sum_{i=1}^{n} x_i")
    assert refused(sv.mathml, r"\unknown x") and refused(sv.mathml, r"\frac{a}{b")


def test_pictures():
    assert refused(sv.panel, [dict(kind="circle", x=[1], y=[1])])
    assert refused(sv.panel, [dict(kind="dots", x=[1, 2], y=[1])])
    assert refused(sv.bars, range(7000), range(7000))


def test_every_picture_has_numbers():
    P = [sv.bars(["a"], [1], totals=[2]), sv.shift(["a"], [1], [2]), sv.ranges(["a"], {"g": ([1], [0], [2])}), sv.heat(["r"], ["c"], [[1]]), sv.dots([1], [2], ["a"]),
         sv.lines([("s", "g", [1, 2], [3, 4])]), sv.hist([1, 2, 3], observed=2), sv.panel([dict(kind="dots", x=[0.1], y=[2], group="g")], xticks={0: "Control", 1: "Treated"})]
    assert all(sv.picture_table(p)["rows"] for p in P)
    assert "Control" in sv.picture_table(P[-1])["rows"][0]


def test_example():
    ex = ROOT / "example"
    before = (ex / "expected_numbers.csv").read_text()
    assert "0 differ" in run("analysis.py", cwd=ex)                          # a normal run does not need the viewer
    assert "0 differ" in run("analysis.py", "--view", "all", cwd=ex)         # recording changes no number
    assert (ex / "expected_numbers.csv").read_text() == before
    assert "4 of 4 acts made" in run(SCRIPTS / "movie.py", "status", cwd=ex)
    run(SCRIPTS / "movie.py", "story", cwd=ex)
    page = (ex / "movie" / "final-height.html").read_text(encoding="utf-8")
    assert "Could chance make this difference?" in page and "data:image/png" in page


def test_new_project():
    with tempfile.TemporaryDirectory() as t:
        p = Path(t) / "my paper"
        run(SCRIPTS / "movie.py", "init", p, "--folders", cwd=ROOT)
        (p / "README.md").write_text("mine")
        out = run(SCRIPTS / "movie.py", "init", p, "--folders", cwd=ROOT)    # a second time overwrites nothing
        assert (p / "README.md").read_text() == "mine" and "left as it is" in out
        assert (p / "AGENTS.md").read_text().count("## Paper movie") == 1
        s = json.loads((p / "viewer" / "project.json").read_text())
        s["chapters"] = [{"name": "Fig 1", "title": "One", "items": [{"item": "first", "panel": "a", "title": "First"}, "second"]}]
        (p / "viewer" / "project.json").write_text(json.dumps(s))
        (p / "analysis.py").write_text(
            "import sys\nsys.path.insert(0, '.agents/skills/paper-movie/scripts')\nfrom stepviewer import View, bars\n"
            "V = View('first', question='Does it work?')\nx = sorted([3, 1, 2])\n"
            "V.step('start', 'Sort', after=(3, 'values'), picture=bars(['a', 'b', 'c'], x), explain={'sorted(': 'Put in order.'}, checks=[(x[0] == 1, 'The smallest is first.')])\n"
            "V.finish()\nprint('done')\n")
        assert run("analysis.py", cwd=p).strip() == "done" and not (p / "movie").exists()
        assert "1 steps" in run("analysis.py", "--view", "first", cwd=p)
        assert "1 of 2 acts made" in run(".agents/skills/paper-movie/scripts/movie.py", "status", cwd=p)


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok ", name)
