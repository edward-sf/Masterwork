import pytest

from masterwork import frontmatter, yamlsub


def test_frontmatter_split_join():
    meta, body = frontmatter.split("---\na: 1\n---\n# Body\n", "x.md")
    assert meta == {"a": 1} and body == "# Body\n"
    assert frontmatter.join(meta, body) == "---\na: 1\n---\n# Body\n"


def test_frontmatter_missing_raises():
    with pytest.raises(yamlsub.YamlSubsetError):
        frontmatter.split("# no frontmatter\n", "x.md")


def test_unterminated_raises():
    with pytest.raises(yamlsub.YamlSubsetError) as e:
        frontmatter.split("---\na: 1\n", "x.md")
    assert str(e.value).startswith("x.md:")


def test_error_line_is_file_line():
    with pytest.raises(yamlsub.YamlSubsetError) as e:
        frontmatter.split("---\na: 1\nb: &x 2\n---\nbody\n", "role.md")
    assert str(e.value).startswith("role.md:3:")


def test_non_mapping_raises():
    with pytest.raises(yamlsub.YamlSubsetError):
        frontmatter.split("---\n- a\n---\n", "x.md")


def test_empty_frontmatter_and_body_with_dashes():
    meta, body = frontmatter.split("---\n---\ntext\n---\nmore\n", "x.md")
    assert meta == {} and body == "text\n---\nmore\n"
    assert frontmatter.join({}, body) == "---\n---\ntext\n---\nmore\n"


def test_frontmatter_unicode_separators_round_trip_and_line_numbers():
    meta = {"t": "a\x0cb\u2028c", "n": {}}
    text = frontmatter.join(meta, "body\x0cmore\n")
    assert frontmatter.split(text, "x.md") == (meta, "body\x0cmore\n")
    with pytest.raises(yamlsub.YamlSubsetError) as e:
        frontmatter.split("---\na: x\x0cy\nb: &z 1\n---\n", "x.md")
    assert str(e.value).startswith("x.md:3:")
