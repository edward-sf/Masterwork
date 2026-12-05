"""Drafts read once, with a size limit, and refused when they hold a full path or a character that does not print.

These checks run at every finish, by hand and adoption included, and at the final checks of a run."""
from __future__ import annotations

import hashlib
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




# --- the person's name, as git has it (made-up names only; the suite never sees a real identity) ---

def test_the_suite_never_sees_a_real_git_identity(tmp_path_factory, monkeypatch):
    from masterwork import gitops

    from conftest import GIT_IDENTITY

    assert [name for name in GIT_IDENTITY if name in os.environ] == []
    assert os.environ.get("GIT_CONFIG_NOSYSTEM") == "1"
    assert Path(os.environ["GIT_CONFIG_GLOBAL"]).read_text(encoding="utf-8") == ""
    assert (os.environ.get("GIT_CONFIG_COUNT"), os.environ.get("GIT_CONFIG_KEY_0"),
            os.environ.get("GIT_CONFIG_VALUE_0")) == ("1", "user.useConfigOnly", "true")
    folder = tmp_path_factory.mktemp("no-repository")
    unseen = gitops.author_name(folder) is None  # never the value itself in a message
    assert unseen, "git gave a name outside any repository, so the suite can see real git settings"
    made_up = folder / "made-up.gitconfig"  # the guard can see a name where one is set: it is not empty-handed
    made_up.write_text("[user]\n\tname = Ada Vexley\n\temail = ada@example.com\n", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(made_up))
    assert gitops.author_name(folder) == "Ada Vexley"


NAME = "Quill Zzmarkerzz"  # made up, with the marker as its second word
NAME_PROBLEM = "a person's name from git's settings"
NAME_DESCRIBE = ("Where a draft holds a person's name, write the Role, or the human, instead. If the words are not a "
                 "name, reword them.\n")


def _everything_under(root):
    return b"".join(f.read_bytes() for f in sorted(root.rglob("*")) if f.is_file() and not f.is_symlink())


def test_a_draft_holding_your_name_is_refused_by_kind(approved, monkeypatch):
    monkeypatch.setenv("GIT_AUTHOR_NAME", NAME)  # git_repo has a made-up address of its own
    draft(approved, "canon/PRODUCT.md", "# Product\n\nWritten by %s, twice: %s.\n" % (NAME, NAME))
    out = finish_refused(approved)
    assert out == ("1 problem in the drafts of package export-csv, so nothing was recorded.\n"
                   "draft problem: %s, in PRODUCT.md, line 3\n" % NAME_PROBLEM + NAME_DESCRIBE +
                   "Ask the Role that owns each document to redo its draft without these problems, then run "
                   "mw package finish export-csv again.\n")
    draft(approved, "canon/PRODUCT.md", "# Product\n")
    draft(approved, "adrs/Odd Name!.md", "---\ntitle: T\n---\nAsk %s or %s.\n" % (NAME, SOMEONE))
    out += finish_refused(approved)
    assert ("draft problem: an email address, in a draft whose name cannot be shown\n"
            "draft problem: %s, in a draft whose name cannot be shown\n" % NAME_PROBLEM) in out
    assert DESCRIBE + NAME_DESCRIBE + "Ask the Role" in out  # the address sentence first, then the name's
    (package.dir_for(approved, SLUG) / "adrs" / "Odd Name!.md").unlink()
    secret = hashlib.sha256(NAME.encode("utf-8")).hexdigest()
    for part in (NAME, "Zzmarkerzz", "zzmarkerzz", secret):
        assert part not in out
        assert part.encode("utf-8") not in _everything_under(approved / ".masterwork")
        assert part.encode("utf-8") not in _everything_under(approved / "masterwork")
    assert "Zzmarkerzz" not in (package.dir_for(approved, SLUG) / "decision-log.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("text", [
    "Ada Vexley", "By Ada Vexley.", "(Ada Vexley)", "Ada  Vexley wrote it", "Ada\tVexley", "x Ada Vexley, y",
    "Ada Vexle Ada Vexley",
])
def test_what_counts_as_your_name(approved, text):
    assert drafts.check(approved, {"canon/PRODUCT.md": text.encode("utf-8")}, name="Ada Vexley") == [
        "%s, in PRODUCT.md, line 1" % NAME_PROBLEM]
    assert drafts.check(approved, {"canon/PRODUCT.md": text.encode("utf-8")}, name="Ada   Vexley ") == [
        "%s, in PRODUCT.md, line 1" % NAME_PROBLEM]  # the name's own whitespace runs count as one


@pytest.mark.parametrize("text, name", [
    ("ada vexley", "Ada Vexley"), ("ADA VEXLEY", "Ada Vexley"),  # case as git has it
    ("XAda Vexley", "Ada Vexley"), ("Ada Vexleys", "Ada Vexley"), ("Ada Vexley2", "Ada Vexley"),  # in a longer word
    ("Ada wrote it", "Ada Vexley"), ("Vexley wrote it", "Ada Vexley"),  # one word of it alone
    ("Ada\nVexley", "Ada Vexley"),  # across two lines
    ("Vexley wrote it", "Vexley"), ("Al Bo wrote it", "Al Bo"),  # a one-word name, a name of four letters
    ("%s wrote it" % ("A" * 64 + " " + "B" * 64), "A" * 64 + " " + "B" * 64),  # over 128 characters
    ("Ada Vexley", None), ("Ada Vexley", ""), ("Ada Vexley", "   "),
])
def test_what_does_not_count_as_your_name(approved, text, name):
    assert drafts.check(approved, {"canon/PRODUCT.md": text.encode("utf-8")}, name=name) == []


def test_a_redraft_may_keep_your_name_where_the_document_holds_it(approved):
    current = approved / "masterwork" / "canon" / "SECURITY.md"
    current.write_text("# Security\n\nAsk Ada  Vexley.\n", encoding="utf-8")
    draft(approved, "canon/SECURITY.md", "# Security\n\nAsk Ada Vexley.\n")
    assert drafts.check(approved, drafts.read(approved, SLUG)[0], name="Ada Vexley") == []
    draft(approved, "canon/PRODUCT.md", "# Product\n\nAsk Ada Vexley.\n")  # another document's draft: not kept
    assert drafts.check(approved, drafts.read(approved, SLUG)[0], name="Ada Vexley") == [
        "%s, in PRODUCT.md, line 3" % NAME_PROBLEM]
    current.write_text("# Security\n\nAsk ada vexley.\n", encoding="utf-8")  # kept by the same rule only
    (package.dir_for(approved, SLUG) / "canon" / "PRODUCT.md").unlink()
    assert drafts.check(approved, drafts.read(approved, SLUG)[0], name="Ada Vexley") == [
        "%s, in SECURITY.md, line 3" % NAME_PROBLEM]


def test_a_decision_draft_never_keeps_your_name(approved):
    (approved / "masterwork" / "canon" / "SECURITY.md").write_text("# Security\n\nAsk Ada Vexley.\n",
                                                                   encoding="utf-8")
    draft(approved, "adrs/01-reports.md", "---\ntitle: Reports\n---\nAsk Ada Vexley.\n")
    assert drafts.check(approved, drafts.read(approved, SLUG)[0], name="Ada Vexley") == [
        "%s, in 01-reports.md, line 4" % NAME_PROBLEM]


def test_the_kept_name_is_never_read_through_a_link(approved, tmp_path_factory):
    outside = tmp_path_factory.mktemp("outside") / "SECURITY.md"
    outside.write_text("Ask Ada Vexley.\n", encoding="utf-8")
    current = approved / "masterwork" / "canon" / "SECURITY.md"
    if current.exists():
        current.unlink()
    current.symlink_to(outside)
    draft(approved, "canon/SECURITY.md", "# Security\n\nAsk Ada Vexley.\n")
    assert drafts.check(approved, drafts.read(approved, SLUG)[0], name="Ada Vexley") == [
        "%s, in SECURITY.md, line 3" % NAME_PROBLEM]


def _no_git_on_path(monkeypatch, tmp_path_factory):
    monkeypatch.setenv("PATH", str(tmp_path_factory.mktemp("no-git")))


def _no_name(monkeypatch, tmp_path_factory, root):
    from conftest import git

    git(root, "config", "--unset", "user.name")  # the test repository's own made-up name


def _git_fails(monkeypatch, tmp_path_factory, root=None):
    import subprocess

    real = subprocess.run

    def failing(cmd, **kwargs):
        if list(cmd[:2]) == ["git", "var"]:
            return subprocess.CompletedProcess(cmd, 128, "", "fatal: %s %s" % (MARKER_TEXT, NAME))
        return real(cmd, **kwargs)

    monkeypatch.setattr(subprocess, "run", failing)


MARKER_TEXT = "zzgitsaidzz"


@pytest.mark.parametrize("cause", ["no-git", "no-name", "git-fails"])
def test_the_name_check_is_skipped_without_git_or_a_name(approved, monkeypatch, tmp_path_factory, cause):
    draft(approved, "canon/PRODUCT.md", "# Product\n\nBy Test User.\nAsk %s.\n" % SOMEONE)
    if cause == "no-name":
        _no_name(monkeypatch, tmp_path_factory, approved)
    texts = drafts.read(approved, SLUG)[0]
    if cause == "no-git":
        _no_git_on_path(monkeypatch, tmp_path_factory)
    elif cause == "git-fails":
        _git_fails(monkeypatch, tmp_path_factory)
    assert drafts.check(approved, texts) == ["an email address, in PRODUCT.md, line 4"]  # the other checks still run
    out = finish_refused(approved)
    assert "draft problem: an email address, in PRODUCT.md, line 4\n" in out and NAME_PROBLEM not in out
    assert MARKER_TEXT not in out and "fatal" not in out and "git var" not in out


def test_the_name_check_is_linear_on_a_draft_at_the_limit(approved):
    room = drafts.DRAFT_LIMIT - 16
    long_name = "A" * 63 + " " + "A" * 64  # 128 characters, at the cap
    cases = [("Ada Vexley", "Ada Vexle" * (room // 9)), ("Ada Vexley", "Ada Vexle " * (room // 10)),
             ("Ada Vexley", "Ada " * (room // 4)), ("Ada Vexley", "Ada  " * (room // 5)),
             (long_name, long_name[:-1] * (room // 127)), (long_name, "A" * room),
             (long_name, (long_name[:-1] + " ") * (room // 128)), (long_name, ("A" * 63 + " ") * (room // 64))]
    current = approved / "masterwork" / "canon" / "PRODUCT.md"
    for name, run in cases:
        assert len(name) <= 128 and len(run.encode("utf-8")) <= drafts.DRAFT_LIMIT
        current.write_text(run, encoding="utf-8")  # the kept-name read covers the current document too
        texts = {"canon/PRODUCT.md": run.encode("utf-8")}
        began = time.perf_counter()
        drafts.check(approved, texts, name=name)
        assert time.perf_counter() - began < 5, (len(name), run[:20])


def test_a_finish_with_the_name_check_leaves_git_unchanged(approved, monkeypatch):
    from conftest import git_state

    monkeypatch.setenv("GIT_AUTHOR_NAME", NAME)
    before = git_state(approved)
    draft(approved, "canon/PRODUCT.md", "# Product\n\nBy %s.\n" % NAME)
    finish_refused(approved)
    assert git_state(approved) == before
    draft(approved, "canon/PRODUCT.md", "# Product\n\nBy the human.\n")
    code, out = run_mw(approved, "package", "finish", SLUG)
    assert code == 0, out
    assert git_state(approved) == before


def test_the_draft_check_runs_git_only_as_var_author_ident_once(approved, monkeypatch):
    from masterwork import gitops

    real, calls = gitops.run, []

    def spy(root, *args):
        calls.append(args)
        if args != ("var", "GIT_AUTHOR_IDENT"):
            raise AssertionError("the draft check ran git in another form")
        return real(root, *args)

    monkeypatch.setenv("GIT_AUTHOR_NAME", NAME)
    draft(approved, "canon/PRODUCT.md", "# Product\n\nWrite to %s.\nBy %s.\n" % (SOMEONE, NAME))
    draft(approved, "adrs/01-use-csv.md", "---\ntitle: Use CSV\n---\nAsk %s, %s.\n" % (NAME, SOMEONE))
    texts = drafts.read(approved, SLUG)[0]
    monkeypatch.setattr(gitops, "run", spy)
    assert drafts.check(approved, texts) == [
        "an email address, in PRODUCT.md, line 3", "%s, in PRODUCT.md, line 4" % NAME_PROBLEM,
        "an email address, in 01-use-csv.md, line 4", "%s, in 01-use-csv.md, line 4" % NAME_PROBLEM]
    assert calls == [("var", "GIT_AUTHOR_IDENT")]
    calls.clear()
    assert drafts.check(approved, {}) == [] and calls == []
    assert drafts.check(approved, texts, name="Someone Else") == [
        "an email address, in PRODUCT.md, line 3", "an email address, in 01-use-csv.md, line 4"]
    assert calls == []
