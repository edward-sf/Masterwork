"""Drafts read once, with a size limit, and refused when they hold a full path or a character that does not print.

These checks run at every finish, by hand and adoption included, and at the final checks of a run."""
from __future__ import annotations

import os
from pathlib import Path

import pytest

from conftest import run_mw
from masterwork import GuardError, drafts, escalation, package, screening, state

FIXTURE = Path(__file__).parent / "fixtures" / "roster.json"
SLUG = "export-csv"


@pytest.fixture(autouse=True)
def _roster(monkeypatch):
    monkeypatch.setattr(escalation, "ROSTER_PATH", FIXTURE)


@pytest.fixture
def approved(feature_pkg):
    state.advance(feature_pkg, SLUG, "shaping")
    for role in ("security-engineer", "privacy-engineer"):
        screening.record(feature_pkg, SLUG, role, "clear", "ok")
    state.advance(feature_pkg, SLUG, "approved")
    return feature_pkg


def draft(root, rel, text):
    f = package.dir_for(root, SLUG) / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8")
    return f


def finish_refused(root):
    code, out = run_mw(root, "package", "finish", SLUG)
    assert code == 2 and out.startswith("refused: "), out
    return out[len("refused: "):]


def test_read_returns_every_document_and_decision_draft_by_name(approved):
    draft(approved, "canon/PRODUCT.md", "# Product\n")
    draft(approved, "adrs/01-use-csv.md", "---\ntitle: Use CSV\n---\nBody.\n")
    texts, problems = drafts.read(approved, SLUG)
    assert problems == []
    assert texts == {"canon/PRODUCT.md": b"# Product\n", "adrs/01-use-csv.md": b"---\ntitle: Use CSV\n---\nBody.\n"}


def test_a_draft_holding_the_project_or_home_path_is_refused_by_kind(approved):
    draft(approved, "canon/PRODUCT.md", "# Product\n\nLine two.\nSee %s/src.\n" % approved)
    draft(approved, "adrs/01-use-csv.md", "---\ntitle: Use CSV\n---\nIn %s/notes.\n" % os.path.expanduser("~"))
    out = finish_refused(approved)
    assert out.startswith("2 problems in the drafts of package export-csv, so nothing was recorded.\n")
    assert "draft problem: the full path of the project folder, in PRODUCT.md, line 4\n" in out
    assert "draft problem: the full path of your home folder, in 01-use-csv.md, line 4\n" in out
    assert str(approved) not in out and os.path.expanduser("~") not in out
    assert not (approved / "masterwork" / "canon" / "PRODUCT.md").exists()


def test_a_draft_with_a_character_that_does_not_print_is_refused_by_line_and_code_point(approved):
    draft(approved, "canon/PRODUCT.md", "# Product\n\nA​hidden word.\n")
    out = finish_refused(approved)
    assert "draft problem: a character that does not print (U+200B), in PRODUCT.md, line 3\n" in out
    assert out.endswith("Ask the Role that owns each document to redo its draft without these problems, then run "
                        "mw package finish export-csv again.\n")


def test_a_draft_larger_than_the_limit_is_refused(approved, monkeypatch):
    monkeypatch.setattr(drafts, "DRAFT_LIMIT", 10)
    draft(approved, "canon/PRODUCT.md", "# Product, longer than ten bytes\n")
    assert "draft problem: PRODUCT.md is larger than 1 MiB\n" in finish_refused(approved)


def test_a_draft_behind_a_link_is_refused(approved, tmp_path):
    outside = tmp_path / "elsewhere.md"
    outside.write_text("# Elsewhere\n")
    d = package.dir_for(approved, SLUG) / "canon"
    d.mkdir()
    os.symlink(str(outside), str(d / "PRODUCT.md"))
    assert "symbolic link" in finish_refused(approved)
    texts, problems = drafts.read(approved, SLUG)
    assert texts == {} and problems == ["PRODUCT.md is a symbolic link or not a regular file"]


def test_a_draft_name_that_cannot_be_shown_is_counted(approved):
    draft(approved, "adrs/Weird Name!.md", "---\ntitle: T\n---\nIn %s.\n" % approved)
    out = finish_refused(approved)
    assert "draft problem: the full path of the project folder, in a draft whose name cannot be shown\n" in out
    assert "Weird" not in out


def test_draft_problems_are_listed_at_most_50_then_a_count(approved):
    draft(approved, "canon/PRODUCT.md", "".join("line %d ​\n" % n for n in range(60)))
    out = finish_refused(approved)
    assert out.startswith("60 problems in the drafts")
    assert out.count("draft problem:") == 50
    assert "and 10 more problems, not listed; fix the ones above, then run mw package finish export-csv again\n" in out


def test_no_finish_refusal_repeats_a_draft(approved):
    draft(approved, "canon/PRODUCT.md", "# zzmarkerzz %s\nAsk zzmarkerzz%smail.zz\n" % (approved, "@"))
    out = finish_refused(approved)
    assert "zzmarkerzz" not in out and "mail.zz" not in out
    assert "draft problem: an email address, in PRODUCT.md, line 2" in out


def test_finish_writes_the_bytes_it_checked(approved, monkeypatch):
    f = draft(approved, "canon/PRODUCT.md", "# Product, as checked\n")
    real = drafts.read

    def read_then_change(root, slug):
        found = real(root, slug)
        f.write_text("# Product, changed after the check\n", encoding="utf-8")
        return found

    monkeypatch.setattr(drafts, "read", read_then_change)
    code, out = run_mw(approved, "package", "finish", SLUG)
    assert code == 0, out
    assert (approved / "masterwork" / "canon" / "PRODUCT.md").read_text() == "# Product, as checked\n"


def test_the_checks_hold_for_an_adoption_too(initialized):
    code, out = run_mw(initialized, "package", "create", "adopt", "--kind", "adoption", "--title", "Adopt")
    assert code == 0, out
    d = package.dir_for(initialized, "adopt") / "canon"
    (d / "PRODUCT.md").write_text("# Product %s\nAsk someone%smail.zz\n" % (initialized, "@"), encoding="utf-8")
    with pytest.raises(GuardError) as exc:
        drafts.refuse_problems(initialized, "adopt", "mw package finish adopt")
    assert "draft problem: the full path of the project folder, in PRODUCT.md, line 1" in str(exc.value)
    assert "draft problem: an email address, in PRODUCT.md, line 2" in str(exc.value)


def test_shown_names_only_documents_and_plain_names():
    assert drafts.shown("canon/PRIVACY.md") == "PRIVACY.md"
    assert drafts.shown("adrs/01-use-csv.md") == "01-use-csv.md"
    assert drafts.shown("canon/NOTES.md") is None
    assert drafts.shown("adrs/Use CSV.md") is None
    assert drafts.shown("adrs/%s.md" % ("a" * 300)) is None


# --- email addresses (made-up values only: a refused address is built at run time, at the unused `.zz`) ---

import time  # noqa: E402

AT = "@"
SOMEONE = "someone" + AT + "mail.zz"
DESCRIBE = ("Where a draft holds an email address, say what kind it is and where to find it, instead of copying it. "
            "An address at example.com is allowed as a made-up example.\n")


def test_a_draft_holding_an_email_address_is_refused_by_kind_and_file(approved):
    draft(approved, "canon/PRODUCT.md", "# Product\n\nWrite to %s for help.\n" % SOMEONE)
    out = finish_refused(approved)
    assert out == ("1 problem in the drafts of package export-csv, so nothing was recorded.\n"
                   "draft problem: an email address, in PRODUCT.md, line 3\n" + DESCRIBE +
                   "Ask the Role that owns each document to redo its draft without these problems, then run "
                   "mw package finish export-csv again.\n")
    for part in (SOMEONE, "someone", "mail.zz"):
        assert part not in out
    assert not (approved / "masterwork" / "canon" / "PRODUCT.md").exists()
    log = (package.dir_for(approved, SLUG) / "decision-log.md").read_text(encoding="utf-8")
    assert "mail.zz" not in log


def test_an_email_in_a_draft_whose_name_cannot_be_shown_is_counted(approved):
    draft(approved, "adrs/Weird Name!.md", "---\ntitle: T\n---\nAsk %s.\n" % SOMEONE)
    out = finish_refused(approved)
    assert "draft problem: an email address, in a draft whose name cannot be shown\n" in out
    assert "Weird" not in out and "mail.zz" not in out


def test_the_other_problems_do_not_add_the_describe_sentence(approved):
    draft(approved, "canon/PRODUCT.md", "# Product​\n")
    assert "say what kind it is" not in finish_refused(approved)


@pytest.mark.parametrize("line", [
    "react" + AT + "18.2.0", "npm i " + AT + "types/node", AT + "app.route", "user" + AT + "localhost",
    "a " + AT + " b.zz", "git" + AT + "forge.zz:owner/repo.git", "Git" + AT + "forge.zz:owner/repo.git",
    "someone" + AT + "example.com", "a" + AT + "x.example.org", "a" + AT + "example.net", "a" + AT + "b.example",
    "a" + AT + "b.invalid", "a" + AT + "b.test", "a" + AT + "b.localhost", "a" + AT + "b.c1",
    "no address here", AT * 20, "x" + AT + "y" + AT + "z",
])
def test_what_is_not_an_address(line):
    assert list(drafts._addresses(line)) == []


@pytest.mark.parametrize("line, found", [
    (SOMEONE, [SOMEONE]),
    ("First.Last+tag" + AT + "Sub.Mail.zz", ["first.last+tag" + AT + "sub.mail.zz"]),
    ("<%s>" % SOMEONE, [SOMEONE]),
    ("mailto:%s." % SOMEONE, [SOMEONE]),
    ("%s and other%smail.zz" % (SOMEONE, AT), [SOMEONE, "other" + AT + "mail.zz"]),
])
def test_what_counts_as_an_address(line, found):
    assert list(drafts._addresses(line)) == found


def test_reserved_example_addresses_finish(approved):
    draft(approved, "canon/PRODUCT.md", "# Product\n\nFor example %s, %s or git%sforge.zz:a/b.git.\n"
          % ("someone" + AT + "example.com", "a" + AT + "b.test", AT))
    code, out = run_mw(approved, "package", "finish", SLUG)
    assert code == 0, out


def test_a_redraft_may_keep_an_address_the_current_document_holds(approved):
    current = approved / "masterwork" / "canon" / "SECURITY.md"
    current.write_text("# Security\n\nReport to Contact%sMail.zz.\n" % AT, encoding="utf-8")
    draft(approved, "canon/SECURITY.md", "# Security\n\nReport to contact%smail.zz.\n" % AT)
    assert drafts.check(approved, drafts.read(approved, SLUG)[0]) == []
    draft(approved, "canon/SECURITY.md", "# Security\n\nReport to contact%smail.zz.\nOr to %s.\n" % (AT, SOMEONE))
    assert drafts.check(approved, drafts.read(approved, SLUG)[0]) == ["an email address, in SECURITY.md, line 4"]
    draft(approved, "canon/SECURITY.md", "# Security\n")
    draft(approved, "adrs/01-reports.md", "---\ntitle: Reports\n---\nReport to contact%smail.zz.\n" % AT)
    assert drafts.check(approved, drafts.read(approved, SLUG)[0]) == ["an email address, in 01-reports.md, line 4"]


def test_the_kept_addresses_are_never_read_through_a_link(approved, tmp_path_factory):
    outside = tmp_path_factory.mktemp("outside") / "SECURITY.md"
    outside.write_text("Report to contact%smail.zz.\n" % AT, encoding="utf-8")
    current = approved / "masterwork" / "canon" / "SECURITY.md"
    if current.exists():
        current.unlink()
    current.symlink_to(outside)
    draft(approved, "canon/SECURITY.md", "# Security\n\nReport to contact%smail.zz.\n" % AT)
    assert drafts.check(approved, drafts.read(approved, SLUG)[0]) == ["an email address, in SECURITY.md, line 3"]


def test_the_address_check_is_linear_on_a_draft_at_the_limit(approved):
    room = drafts.DRAFT_LIMIT - 16
    runs = ("a" * room, AT * room, ("ab." * (room // 3)), ("a" + AT) * (room // 2),
            ("a" * 70 + AT + "ab." * 100 + AT) * (room // 372))
    current = approved / "masterwork" / "canon" / "PRODUCT.md"
    for run in runs:
        current.write_text(run, encoding="utf-8")
        texts = {"canon/PRODUCT.md": run.encode("utf-8")}
        began = time.perf_counter()
        drafts.check(approved, texts)
        assert time.perf_counter() - began < 5


def test_the_draft_check_reads_no_git(approved, monkeypatch):
    from masterwork import gitops

    def no_git(*args, **kwargs):
        raise AssertionError("the draft check ran git")

    monkeypatch.setattr(gitops, "run", no_git)
    draft(approved, "canon/PRODUCT.md", "# Product\n\nWrite to %s.\n" % SOMEONE)
    assert drafts.check(approved, drafts.read(approved, SLUG)[0]) == ["an email address, in PRODUCT.md, line 3"]
