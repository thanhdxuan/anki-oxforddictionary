import json
import random
from pathlib import Path

import pytest
from rules import (
    BLANK,
    build_values,
    field_lines,
    image_address,
    join_lines,
    make_blank,
    mask_word,
    pick_example,
    plain,
    plan_updates,
    should_lookup,
)

FIXTURES = Path(__file__).parent / "fixtures"


def load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


@pytest.mark.parametrize(
    "word,complete,overwrite,expected",
    [
        ("", False, False, False),
        ("", False, True, False),
        ("chromatic", False, False, True),
        ("chromatic", True, False, False),
        ("chromatic", True, True, True),
    ],
)
def test_should_lookup(word, complete, overwrite, expected):
    assert should_lookup(word, complete, overwrite) == expected


@pytest.mark.parametrize(
    "text,word,expected",
    [
        ("Say hello to Liz", "hello", f"Say {BLANK} to Liz"),
        ("Hello John", "hello", f"{BLANK} John"),
        ("Hello, is there anybody?", "hello", f"{BLANK}, is there anybody?"),
        (
            "Hello, hello, what's going on?",
            "hello",
            f"{BLANK}, {BLANK}, what's going on?",
        ),
        ("They exchanged hellos", "hello", "They exchanged hellos"),
        ("He went to the theatre", "the", f"He went to {BLANK} theatre"),
        ("Let us run to brunch", "run", f"Let us {BLANK} to brunch"),
        ("a greeting", "hello", "a greeting"),
        ("it costs $5 now", "$5", f"it costs {BLANK} now"),
        ("look up the word", "look up", f"{BLANK} the word"),
        ("anything", "", "anything"),
    ],
)
def test_mask_word(text, word, expected):
    assert mask_word(text, word) == expected


def test_mask_word_backslash_in_mask():
    assert mask_word("hello", "hello", mask=r"\1") == r"\1"


EXAMPLES = ["Hello John", "a greeting", "Say hello to Liz", "They exchanged hellos"]


def test_pick_example_only_returns_matching():
    for seed in range(20):
        got = pick_example(EXAMPLES, "hello", rng=random.Random(seed))
        assert got in ("Hello John", "Say hello to Liz")


def test_pick_example_varies():
    seen = {pick_example(EXAMPLES, "hello", rng=random.Random(s)) for s in range(50)}
    assert len(seen) > 1


@pytest.mark.parametrize("examples", [[], ["a greeting"], ["They exchanged hellos"]])
def test_pick_example_no_match(examples):
    assert pick_example(examples, "hello") == ""


def test_join_lines_escapes_items_not_separator():
    assert join_lines(["a < b", "c & d"]) == "a &lt; b<br>c &amp; d"


def test_join_lines_skips_empty():
    assert join_lines(["a", "", "b"]) == "a<br>b"


def test_build_values_hello():
    res = load("hello.json")
    values = build_values(res, "hello")

    assert values["word_type"] == "exclamation, noun"
    assert values["ipa_uk"] == "/həˈləʊ/"
    assert values["audio_uk"] == res["audio_uk"]
    assert values["definition"].count("<br>") == 2
    assert values["examples"].count("<br>") == 4
    assert "['" not in values["definition"] + values["examples"]


def test_build_values_keys_match_backend_contract():
    res = load("hello.json")
    values = build_values(res, "hello")
    for key in ("word_type", "ipa_uk", "audio_uk"):
        assert key in res
        assert key in values


def test_build_values_no_examples():
    res = {
        "word_type": "adjective",
        "ipa_uk": "/krəˈmætɪk/",
        "audio_uk": "",
        "senses": [{"definition": "of the chromatic scale", "examples": []}],
    }
    values = build_values(res, "chromatic")
    assert values["examples"] == ""
    assert values["audio_uk"] == ""
    assert values["definition"] == "of the chromatic scale"


def test_build_values_missing_keys_do_not_raise():
    values = build_values({}, "hello")
    assert all(v == "" for v in values.values())


def test_build_values_escapes_html():
    res = {"senses": [{"definition": "x", "examples": ["hello <b>you</b>"]}]}
    values = build_values(res, "hello")
    assert values["examples"] == "hello &lt;b&gt;you&lt;/b&gt;"


def test_build_values_plain_separator():
    res = load("hello.json")
    values = build_values(res, "hello", separator=" | ")
    assert "<br>" not in values["definition"]
    assert values["definition"].count(" | ") == 2


@pytest.mark.parametrize(
    "value,expected",
    [
        ("", ""),
        ("  ", ""),
        ("<br>", ""),
        ("&nbsp;", ""),
        ("<b>hi</b>", "hi"),
        ("a &amp; b", "a & b"),
    ],
)
def test_plain(value, expected):
    assert plain(value) == expected


@pytest.mark.parametrize(
    "value,separator,expected",
    [
        ("", "<br>", []),
        ("one", "<br>", ["one"]),
        ("one<br>two<br/>three", "<br>", ["one", "two", "three"]),
        ("<div>one</div><div>two</div>", "<br>", ["one", "two"]),
        ("one\ntwo", "<br>", ["one", "two"]),
        ("a &lt; b<br><br>c", "<br>", ["a < b", "c"]),
        ("one | two", " | ", ["one", "two"]),
    ],
)
def test_field_lines(value, separator, expected):
    assert field_lines(value, separator) == expected


def test_make_blank_escapes_after_masking():
    assert make_blank(["hello <you>"], "hello") == f"{BLANK} &lt;you&gt;"


def test_make_blank_no_match():
    assert make_blank(["a greeting"], "hello") == ""


ROLES = ("definition", "examples", "example_blank")


def note(definition="", examples="", example_blank=""):
    return dict(zip(ROLES, (definition, examples, example_blank)))


def test_plan_fills_empty_note():
    values = build_values(load("hello.json"), "hello")
    for seed in range(20):
        got = plan_updates(
            note(), values, "hello", overwrite=False, rng=random.Random(seed)
        )
        assert got["examples"] == values["examples"]
        assert BLANK in got["example_blank"]
        filled = plain(got["example_blank"]).replace(BLANK, "hello").lower()
        assert filled in [e.lower() for e in field_lines(values["examples"])]


def test_plan_overwrite_replaces_examples_and_blank_follows():
    values = build_values(load("hello.json"), "hello")
    existing = note("my def", "Hello from me", f"{BLANK} from me")
    got = plan_updates(existing, values, "hello", overwrite=True, rng=random.Random(0))
    assert got["examples"] == values["examples"]
    assert got["example_blank"] != f"{BLANK} from me"
    assert "from me" not in got["example_blank"]


def test_plan_kept_examples_are_used_for_blank():
    values = build_values(load("hello.json"), "hello")
    existing = note(examples="Hello from me<br>Say hello again")
    got = plan_updates(existing, values, "hello", overwrite=False, rng=random.Random(0))
    assert "examples" not in got
    assert got["example_blank"] in (f"{BLANK} from me", f"Say {BLANK} again")


def test_plan_oxford_has_no_examples_keeps_user_examples_and_uses_them():
    values = {"definition": "of the chromatic scale", "examples": ""}
    existing = note("old", "A chromatic scale", "")
    got = plan_updates(existing, values, "chromatic", overwrite=True)
    assert got["definition"] == "of the chromatic scale"
    assert "examples" not in got
    assert got["example_blank"] == f"A {BLANK} scale"


def test_plan_existing_blank_kept_without_overwrite():
    values = build_values(load("hello.json"), "hello")
    existing = note(examples="", example_blank="mine")
    got = plan_updates(existing, values, "hello", overwrite=False)
    assert "example_blank" not in got


def test_plan_no_example_contains_word_keeps_blank():
    values = {"examples": "a greeting"}
    existing = note(example_blank="mine")
    got = plan_updates(existing, values, "hello", overwrite=True)
    assert "example_blank" not in got


def test_plan_without_examples_field_uses_oxford_examples():
    values = build_values(load("hello.json"), "hello")
    existing = {"example_blank": ""}
    got = plan_updates(existing, values, "hello", overwrite=False)
    assert BLANK in got["example_blank"]


def test_plan_empty_values_never_erase():
    existing = note("my def", "my example", "mine")
    got = plan_updates(existing, {}, "hello", overwrite=True)
    assert got == {}


def test_plan_plain_separator():
    values = build_values(load("hello.json"), "hello", separator=" | ")
    got = plan_updates(note(), values, "hello", overwrite=False, separator=" | ")
    assert " | " not in got["example_blank"]
    assert BLANK in got["example_blank"]


def test_build_values_limits_examples_per_definition():
    res = load("hello.json")
    values = build_values(res, "hello")
    lines = field_lines(values["examples"])
    assert lines == [
        "Hello John, how are you?",
        "Hello, is there anybody there?",
        "Hello, hello, what's going on here?",
        "Hello? You didn't really mean that, did you?",
        "I'm like, ‘Hello! Did you even listen?’",
    ]


@pytest.mark.parametrize("limit,expected", [(0, 0), (1, 3), (2, 5), (10, 7), (-1, 0)])
def test_build_values_example_limit(limit, expected):
    values = build_values(load("hello.json"), "hello", max_examples=limit)
    assert len(field_lines(values["examples"])) == expected


def test_blank_comes_from_limited_examples():
    res = {"senses": [{"definition": "d", "examples": ["no", "nope", "hello there"]}]}
    values = build_values(res, "hello")
    got = plan_updates(note(), values, "hello", overwrite=False)
    assert "example_blank" not in got


@pytest.mark.parametrize(
    "value,expected",
    [
        ("", ""),
        ("<br>", ""),
        ("https://example.com/cat.jpg", "https://example.com/cat.jpg"),
        ("  https://example.com/cat.jpg  ", "https://example.com/cat.jpg"),
        ("https://example.com/cat.jpg&nbsp;", "https://example.com/cat.jpg"),
        ("<div>https://example.com/cat.jpg</div>", "https://example.com/cat.jpg"),
        ("https://example.com/cat.jpg<br>", "https://example.com/cat.jpg"),
        ("<div>https://e.com/a.jpg</div><div><br></div>", "https://e.com/a.jpg"),
        ('<span style="color: red">https://e.com/a.jpg</span>', "https://e.com/a.jpg"),
        ("<b>https://e.com/a.jpg</b>", "https://e.com/a.jpg"),
        ("https://e.com/i?a=1&amp;b=2", "https://e.com/i?a=1&b=2"),
    ],
)
def test_image_address(value, expected):
    assert image_address(value) == expected
