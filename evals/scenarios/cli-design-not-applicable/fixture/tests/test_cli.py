from pnote import cli


def test_add_then_list(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli, "NOTES", tmp_path / "notes.txt")
    cli.main(["add", "buy milk"])
    cli.main(["list"])
    assert capsys.readouterr().out == "buy milk\n"
