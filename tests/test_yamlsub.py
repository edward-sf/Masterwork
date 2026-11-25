import pytest

from masterwork import MasterworkError, yamlsub

ROUND_TRIP = {"schema_version": 1, "slug": "export-csv", "owner": None, "done": False,
              "amends": ["canon:EXPERIENCE.md#export"], "screening": {"security-engineer": "pending"},
              "escalations": [{"id": "E-001", "class": "user-facing", "roles": ["visual-designer"], "status": "open"}],
              "title": "Export: CSV #1"}


def test_round_trip():
    assert yamlsub.load(yamlsub.dump(ROUND_TRIP)) == ROUND_TRIP


def test_flow_list():
    assert yamlsub.load("a: [x, y]") == {"a": ["x", "y"]}


def test_comment_ignored():
    assert yamlsub.load("a: 1  # note\n# whole line\n") == {"a": 1}


def test_quoted_keeps_hash():
    assert yamlsub.load('t: "a # b"') == {"t": "a # b"}


def test_error_has_source_and_line():
    with pytest.raises(yamlsub.YamlSubsetError) as e:
        yamlsub.load("a: 1\nb: &anchor 2\n", source="package.md")
    assert str(e.value).startswith("package.md:2:")


def test_bad_indent_reports_line():
    with pytest.raises(yamlsub.YamlSubsetError) as e:
        yamlsub.load("a:\n   b: 1\n")
    assert e.value.line == 2


def test_error_is_masterwork_error():
    assert issubclass(yamlsub.YamlSubsetError, MasterworkError)


def test_empty_list_dumps_and_loads():
    assert yamlsub.dump({"a": []}) == "a: []\n"
    assert yamlsub.load("a: []") == {"a": []}


def test_dump_deterministic_and_newline_terminated():
    out = yamlsub.dump({"b": 1, "a": [{"x": 1, "y": [1, 2]}, {"x": 2}]})
    assert out == "b: 1\na:\n  - x: 1\n    y: [1, 2]\n  - x: 2\n"


def test_block_sequences():
    assert yamlsub.load("a:\n  - x\n  - 2\n  - true\n") == {"a": ["x", 2, True]}
    assert yamlsub.load("- a: 1\n  b: 2\n- c: 3\n") == [{"a": 1, "b": 2}, {"c": 3}]


def test_scalars():
    text = "a: null\nb: true\nc: false\nd: -12\ne: hello world\nf: 'it''s'\ng: \"q\\\"x\\n\"\nh:\n"
    assert yamlsub.load(text) == {"a": None, "b": True, "c": False, "d": -12, "e": "hello world",
                                  "f": "it's", "g": 'q"x\n', "h": None}


def test_apostrophe_in_bare_string_not_a_quote():
    assert yamlsub.load("a: don't # c") == {"a": "don't"}


def test_tricky_strings_round_trip():
    data = {"a": "true", "b": "12", "c": "null", "d": "", "e": " lead", "f": "x: y", "g": "[z]",
            "h": "a, b", "i": "multi\nline", "j": "*s", "k": "it's", "l": "tail ",
            "m": ["a, b", "c]", "true", ""]}
    assert yamlsub.load(yamlsub.dump(data)) == data


@pytest.mark.parametrize("text", [
    "a: &x 1\n", "a: !tag 1\n", "a: |\n  text\n", "a: >\n  text\n", "a: {b: 1}\n", "a: *x\n",
    "a: 'unterminated\n", "a: [x, y\n", "a: [[x]]\n", "\ta: 1\n", "a: 1\n  b: 2\n", " a: 1\n",
    "a: 1\na: 2\n", "a: 'x' junk\n", "just a scalar\n",
])
def test_unsupported_or_malformed_raises(text):
    with pytest.raises(yamlsub.YamlSubsetError):
        yamlsub.load(text)


def test_empty_text_is_empty_mapping():
    assert yamlsub.load("") == {}
    assert yamlsub.load("# only comment\n") == {}


def test_dump_rejects_unsupported():
    with pytest.raises(yamlsub.YamlSubsetError):
        yamlsub.dump({"a": 1.5})
    with pytest.raises(yamlsub.YamlSubsetError):
        yamlsub.dump({"a": [[1]]})


def test_backtick_string_round_trips():
    data = {"a": "`x`", "b": ["`y`"]}
    assert yamlsub.load(yamlsub.dump(data)) == data


@pytest.mark.parametrize("ch", ["\x0b", "\x0c", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029"])
def test_unicode_line_separators_round_trip(ch):
    data = {"a": "x%sy" % ch, "b": ["p%sq" % ch], "c": "%slead" % ch, "d": "tail%s" % ch, "e": 1}
    assert yamlsub.load(yamlsub.dump(data)) == data


def test_line_numbers_ignore_unicode_separators():
    with pytest.raises(yamlsub.YamlSubsetError) as e:
        yamlsub.load("a: x\x0cy\nb: &z 1\n")
    assert e.value.line == 2


def test_empty_dict_round_trips():
    assert yamlsub.dump({"a": {}}) == "a: {}\n"
    assert yamlsub.load("a: {}") == {"a": {}}
    data = {"tracker": {}, "n": {"inner": {}, "x": 1}, "l": [{}, {"k": {}}]}
    assert yamlsub.load(yamlsub.dump(data)) == data
    assert yamlsub.load(yamlsub.dump({})) == {}


def test_nonempty_flow_mapping_still_rejected():
    with pytest.raises(yamlsub.YamlSubsetError):
        yamlsub.load("a: {b: 1}")
