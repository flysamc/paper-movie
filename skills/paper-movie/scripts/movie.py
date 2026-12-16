#!/usr/bin/env python3
"""Set up, build and watch a paper movie.

    python movie.py init [PROJECT] [--folders]   put the skill into a project; --folders also makes the recommended code folder
    python movie.py status                        which acts exist, which are missing, what is not set up
    python movie.py story                         rebuild all pages and the start page
    python movie.py serve [--port 8765]           watch it in the browser; notes are saved there
    python movie.py shot ITEM STEP OUT.png        picture of one step, for checking (needs Chrome, Chromium or Edge)
    python movie.py copies N [--prefix movie]     N git worktrees, one for each agent that works in parallel

Run it inside the project. Nothing that exists is overwritten. Needs Python 3.9 or later; pillow for the published panels.
"""
import argparse
import functools
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stepviewer as sv  # noqa: E402

SKILL = Path(__file__).resolve().parent.parent
BEGIN = "<!-- paper-movie -->"
AGENT_RULE = f"""{BEGIN}
## Paper movie

Every plot of this project has a page that shows its real analysis steps. To make, extend or explain a plot, read
`.agents/skills/paper-movie/SKILL.md` first. The story is in `viewer/project.json`.
"""

FOLDER_FILES = {
    "README.md": "# Title of the project\n\nQuestion: \n\n## Run\n\n```\npython analysis.py            # writes the results and compares them with expected_numbers.csv\npython analysis.py --accept   # accept changed numbers, after deciding that the change is right\n```\n",
    "START_HERE.md": "# Start here\n\nKeep this page where all people of the project can read it (for example in the shared documents folder).\n\n## 1. Where things live\n\n| What | Where |\n|---|---|\n| Live manuscript | |\n| Code and numbers | |\n| Raw data | |\n\n## 2. Question and plan\n\n## 3. Rules\n\n1. One live manuscript. Everything else is a dated copy.\n2. Numbers enter the text only from the results file.\n3. Every decision gets one dated line with its reason.\n\n## 4. Decision log\n\n## 5. Open points\n",
    "DECISIONS.md": "# Decisions\n\nEvery definition and data decision, newest last: date, what was decided, why.\n",
    ".gitignore": "__pycache__/\nresults/\nmovie/\n# raw and private data never go into git\ndata/raw/\ndata/private/\n",
}


def install(project):
    """Copy the skill into the project and link it for Claude Code."""
    to = project / ".agents" / "skills" / "paper-movie"
    if to.resolve() == SKILL:
        return "skill: already here"
    if to.exists():
        return f"skill: {to.relative_to(project)} exists, left as it is (delete it first to update)"
    shutil.copytree(SKILL, to, ignore=shutil.ignore_patterns("__pycache__"))
    link = project / ".claude" / "skills" / "paper-movie"
    if not link.exists():
        link.parent.mkdir(parents=True, exist_ok=True)
        try:
            link.symlink_to(os.path.relpath(to, link.parent), target_is_directory=True)
        except OSError:                                   # Windows without the right to make links
            shutil.copytree(to, link)
    return "skill: copied to .agents/skills/paper-movie, linked in .claude/skills"


def init(a):
    project = Path(a.project).resolve()
    project.mkdir(parents=True, exist_ok=True)
    print(install(project))
    if a.folders:
        for d in ("data", "viewer/panels"):
            (project / d).mkdir(parents=True, exist_ok=True)
        for name, text in FOLDER_FILES.items():
            f = project / name
            print(f"{name}: " + ("exists, left as it is" if f.exists() else "made"))
            if not f.exists():
                f.write_text(text, encoding="utf-8")
    s = project / "viewer" / "project.json"
    print("viewer/project.json: " + ("exists, left as it is" if s.exists() else "made from the example; fill it in"))
    if not s.exists():
        s.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(SKILL / "assets" / "project.example.json", s)
    g = project / "AGENTS.md"
    old = g.read_text(encoding="utf-8") if g.exists() else "# Rules for every agent in this project\n"
    if BEGIN not in old:
        g.write_text(old.rstrip() + "\n\n" + AGENT_RULE, encoding="utf-8")
        print("AGENTS.md: added where the skill is")
    c = project / "CLAUDE.md"
    if not c.exists():
        c.write_text("@AGENTS.md\n", encoding="utf-8")
        print("CLAUDE.md: made, points to AGENTS.md")
    elif "AGENTS.md" not in c.read_text(encoding="utf-8"):
        print("CLAUDE.md: exists and does not mention AGENTS.md; add the line '@AGENTS.md' if you use Claude Code")
    print("\nNext: ask your agent: \"Use the paper-movie skill and make a movie of this project.\"")


def status(_):
    root = sv.find_root()
    p = sv.project(root)
    rec = {}
    for r in sv.records(root, p):
        rec.setdefault(r["item"], r)
    done = total = 0
    for c in sv.acts(p):
        img = c.get("image")
        note = "" if not img else "" if (root / img).exists() else f"   (published figure {img} is missing)"
        print(f"\n{c['name']}  {c.get('title', '')}{note}")
        for x in c["acts"]:
            r, total = rec.get(x["item"]), total + 1
            if r:
                done += 1
                bad = sum(not k["ok"] for s in r["steps"] for k in s["checks"])
                print(f"  [x] {x.get('panel', ''):4}{x['item']:28}{len(r['steps'])} steps, {r['date']}" + (f", {bad} open checks" if bad else ""))
            else:
                print(f"  [ ] {x.get('panel', ''):4}{x['item']:28}not made yet")
    used = {x["item"] for c in sv.acts(p) for x in c["acts"]}
    for i in sorted(set(rec) - used):
        print(f"\nrecorded, but in no chapter: {i}")
    print(f"\n{done} of {total} acts made")


def story(_):
    root = sv.find_root()
    for i in sorted({r["item"] for r in sv.records(root, sv.project(root))}):
        sv.build(i, root)
    print(sv.index(root))


def serve(a):
    root = sv.find_root()
    d = sv.out_dir(root, sv.project(root))
    if not (d / "index.html").exists():
        story(a)
    quiet = type("H", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *x: None})
    with http.server.ThreadingHTTPServer(("127.0.0.1", a.port), functools.partial(quiet, directory=str(d))) as s:
        url = f"http://127.0.0.1:{a.port}/"
        print(f"watching {d}\n{url}   (stop with Ctrl+C)", flush=True)
        if not a.no_browser:
            webbrowser.open(url)
        try:
            s.serve_forever()
        except KeyboardInterrupt:
            pass


def browser():
    for n in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "msedge", "microsoft-edge"):
        if shutil.which(n):
            return shutil.which(n)
    for f in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Chromium.app/Contents/MacOS/Chromium",
              "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge", r"C:\Program Files\Google\Chrome\Application\chrome.exe",
              r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"):
        if Path(f).exists():
            return f
    sys.exit("movie: no Chrome, Chromium or Edge found; open the page in a browser instead")


def shot(a):
    root = sv.find_root()
    page = sv.out_dir(root, sv.project(root)) / f"{a.item}.html"
    if not page.exists():
        sys.exit(f"movie: {page} does not exist; record it first with --view {a.item}")
    out = Path(a.out).resolve()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) if sys.version_info >= (3, 10) else tempfile.TemporaryDirectory() as tmp:
        subprocess.run([browser(), "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={tmp}", f"--window-size=1300,{a.height}",
                        "--virtual-time-budget=4000", f"--screenshot={out}", page.as_uri() + f"#{a.step}"], capture_output=True, timeout=90)
    print(out if out.exists() else "movie: the browser made no picture")


def copies(a):
    root = sv.find_root()

    def git(*x):
        return subprocess.run(["git", *x], cwd=root, capture_output=True, text=True)
    if git("rev-parse", "HEAD").returncode:
        sys.exit("movie: this needs a git repository with at least one commit")
    if git("status", "--porcelain", "--untracked-files=no").stdout.strip():
        sys.exit("movie: there are uncommitted changes; the copies would not have them. Commit first.")
    for k in range(a.n):
        name = f"{a.prefix}-{chr(97 + k)}"
        to = root.parent / f"{root.name}_{name}"
        r = git("worktree", "add", "-b", name, str(to), "HEAD")
        print(f"{to}   branch {name}" if not r.returncode else f"movie: {r.stderr.strip()}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("init"); s.add_argument("project", nargs="?", default="."); s.add_argument("--folders", action="store_true"); s.set_defaults(f=init)
    sub.add_parser("status").set_defaults(f=status)
    sub.add_parser("story").set_defaults(f=story)
    s = sub.add_parser("serve"); s.add_argument("--port", type=int, default=8765); s.add_argument("--no-browser", action="store_true"); s.set_defaults(f=serve)
    s = sub.add_parser("shot"); s.add_argument("item"); s.add_argument("step", type=int); s.add_argument("out"); s.add_argument("--height", type=int, default=1500); s.set_defaults(f=shot)
    s = sub.add_parser("copies"); s.add_argument("n", type=int, choices=range(1, 13), metavar="N"); s.add_argument("--prefix", default="movie"); s.set_defaults(f=copies)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    try:
        main()
    except sv.ViewerError as err:
        sys.exit(f"movie: {err}")
