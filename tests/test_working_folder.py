"""Every file and folder `mw` writes under `.masterwork/` refuses a symbolic link anywhere on its path.

Each case puts a link where `mw` would write: a folder on the path linked to a folder outside the project, or the
file itself linked to a file outside it. The command is refused, names the link by its path inside the project,
and leaves everything outside exactly as it was.
"""
from __future__ import annotations

import datetime
import os
import shutil
import threading

import pytest

from conftest import run_mw
from masterwork import package, project

SLUG = "demo"
MARKER = "zzoutsidezz\n"
TEMPLATE_INDEX = (project.TEMPLATES / "canon" / "index.md").read_text(encoding="utf-8")
PKG = ".masterwork/packages/%s" % SLUG
TODAY = datetime.date.today().isoformat()


def ok(root, *args):
    code, out = run_mw(root, *args)
    assert code == 0, out
    return out


def _setup(root, stage):
    """A project with one brief, one exploration record and the package `demo`, created or approved."""
    ok(root, "brief", "create", "--title", "An old idea")
    ok(root, "exploration", "record", "--idea", "one::kept")
    ok(root, "package", "create", SLUG, "--kind", "feature", "--title", "Demo")
    if stage == "approved":
        ok(root, "package", "advance", SLUG, "shaping")
        for role in ("security-engineer", "privacy-engineer"):
            ok(root, "screening", "record", SLUG, role, "clear", "ok")
        ok(root, "package", "advance", SLUG, "approved")


def _link(root, rel, kind, outside):
    """Put a link at `rel` to a place outside the project. What was at `rel` is moved there first."""
    path = root / rel
    target = outside / path.name
    if os.path.lexists(str(path)):
        shutil.move(str(path), str(target))
    elif kind == "dir":
        target.mkdir()
    else:
        target.write_text((TEMPLATE_INDEX if path.name == "index.md" else "") + MARKER, encoding="utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.symlink_to(target, target_is_directory=kind == "dir")


def _held(folder):
    """Every entry under `folder`, not following a link, with each file's bytes."""
    found = {}
    for top, dirs, files in os.walk(str(folder)):
        for name in dirs + files:
            path = os.path.join(top, name)
            rel = os.path.relpath(path, str(folder))
            if os.path.islink(path):
                found[rel] = ("link", os.readlink(path))
            elif os.path.isdir(path):
                found[rel] = ("dir",)
            else:
                with open(path, "rb") as f:
                    found[rel] = ("file", f.read())
    return found


# (link, what it links, stage, command, exit code). Exit 2 rows must name the link; exit 0 rows must leave the
# outside alone while the command does its work.
ROWS = [
    # the working folder itself, for every command that writes under it
    (".masterwork", "dir", "created", ("package", "resume", SLUG), 2),
    (".masterwork", "dir", "created", ("package", "create", "other", "--kind", "feature", "--title", "t"), 2),
    (".masterwork", "dir", "created", ("brief", "create", "--title", "A new idea"), 2),
    (".masterwork", "dir", "created", ("exploration", "record", "--idea", "two::kept"), 2),
    # the current-package pointer
    (".masterwork/current", "file", "created", ("package", "resume", SLUG), 2),
    (".masterwork/current", "file", "created", ("package", "create", "other", "--kind", "feature", "--title", "t"), 2),
    (".masterwork/current", "file", "approved", ("package", "finish", SLUG), 0),
    (".masterwork/current", "file", "created", ("package", "abandon", SLUG), 0),
    # the packages folder and a package's manifest
    (".masterwork/packages", "dir", "created", ("package", "create", "other", "--kind", "feature", "--title", "t"), 2),
    (".masterwork/packages", "dir", "created", ("package", "resume", SLUG), 2),
    (PKG + "/package.md", "file", "created", ("package", "advance", SLUG, "shaping"), 2),
    (PKG + "/package.md", "file", "created", ("screening", "record", SLUG, "security-engineer", "clear", "ok"), 2),
    (PKG + "/package.md", "file", "created", ("canon", "amend", SLUG, "canon:DESIGN.md#colour"), 2),
    # a package's drafted documents index
    (PKG + "/canon", "dir", "created", ("canon", "set-state", SLUG, "DESIGN.md", "present"), 2),
    (PKG + "/canon/index.md", "file", "created", ("canon", "set-state", SLUG, "DESIGN.md", "present"), 2),
    # briefs and exploration records
    (".masterwork/briefs", "dir", "created", ("brief", "create", "--title", "A new idea"), 2),
    (".masterwork/briefs", "dir", "created", ("exploration", "record", "--idea", "two::kept"), 2),
    (".masterwork/briefs/B-0001-an-old-idea.md", "file", "created",
     ("brief", "status", "B-0001", "declined", "--reason", "not now"), 2),
    (".masterwork/briefs/explorations", "dir", "created", ("exploration", "record", "--idea", "two::kept"), 2),
    (".masterwork/briefs/explorations/%s-2.md" % TODAY, "file", "created",
     ("exploration", "record", "--idea", "two::kept"), 2),
    # the archive, and the package folder that moves into it
    (".masterwork/archive", "dir", "approved", ("package", "finish", SLUG), 2),
    (".masterwork/archive", "dir", "created", ("package", "abandon", SLUG), 2),
    (".masterwork/archive/%s" % SLUG, "dir", "created", ("package", "abandon", SLUG), 0),
    (PKG, "dir", "approved", ("package", "finish", SLUG), 2),
    (PKG, "dir", "created", ("package", "abandon", SLUG), 2),
]


@pytest.mark.parametrize("link,kind,stage,args,code", ROWS,
                         ids=["%s:%s" % (row[0].replace(PKG, "<package>"), " ".join(row[3][:2])) for row in ROWS])
def test_every_write_refuses_a_link(initialized, tmp_path_factory, link, kind, stage, args, code):
    root = initialized
    _setup(root, stage)
    outside = tmp_path_factory.mktemp("outside")
    _link(root, link, kind, outside)
    before = _held(outside)
    got, out = run_mw(root, *args)
    assert got == code, out
    assert _held(outside) == before, "something outside the project was written, made or removed"
    for absolute in {str(root), os.path.realpath(str(root)), str(outside), os.path.realpath(str(outside))}:
        assert absolute not in out
    if code == 2:
        assert out.startswith("refused: %s is a symbolic link" % link), out
        assert out.count("\n") == 1
    if args[:2] in (("package", "finish"), ("package", "abandon")) and code == 2:
        assert os.path.lexists(str(root / PKG / "package.md")), "the package stays open where it was"
        assert not os.path.lexists(str(root / ".masterwork" / "archive" / SLUG))


def _run_with_timeout(root, *args):
    """Run `mw` and give up after a few seconds, unblocking a reader stuck on a FIFO so the test can end."""
    result = {}
    worker = threading.Thread(target=lambda: result.update(out=run_mw(root, *args)), daemon=True)
    worker.start()
    worker.join(10)
    return worker.is_alive(), result.get("out")


@pytest.mark.parametrize("stage,action", [("approved", "finish"), ("created", "abandon")])
def test_a_fifo_at_the_current_pointer_does_not_stall_finish_or_abandon(initialized, stage, action):
    root = initialized
    _setup(root, stage)
    pointer = project.paths(root).current
    pointer.unlink()
    os.mkfifo(str(pointer))
    stuck, result = _run_with_timeout(root, "package", action, SLUG)
    if stuck:  # let the stuck read end, so nothing is left waiting on the FIFO
        handle = os.open(str(pointer), os.O_WRONLY | os.O_NONBLOCK)
        os.close(handle)
    assert not stuck, "mw package %s waited on a FIFO at .masterwork/current" % action
    code, out = result
    assert code == 0, out
    assert not package.dir_for(root, SLUG).exists() and (project.paths(root).archive / SLUG).is_dir()
    assert os.path.lexists(str(pointer)), "a pointer that is not a regular file is left as it is"


def test_a_dangling_link_at_the_drafted_index_is_refused(initialized, tmp_path_factory):
    root = initialized
    _setup(root, "created")
    outside = tmp_path_factory.mktemp("outside")
    drafted = root / PKG / "canon" / "index.md"
    drafted.parent.mkdir()
    drafted.symlink_to(outside / "index.md")  # points at nothing yet: a write through it would create a file there
    log = (root / PKG / "decision-log.md").read_bytes()
    code, out = run_mw(root, "canon", "set-state", SLUG, "DESIGN.md", "present")
    assert code == 2 and out.startswith("refused: %s/canon/index.md is a symbolic link" % PKG), out
    assert list(outside.iterdir()) == [] and drafted.is_symlink()
    assert (root / PKG / "decision-log.md").read_bytes() == log
    assert package.load(root, SLUG).baselines == {}
