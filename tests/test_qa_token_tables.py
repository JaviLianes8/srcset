"""Table-driven tokenizer and grammar contracts (CSS Syntax 3, CSS Values 4)."""

from __future__ import annotations

import pytest

from srcset import Environment, build, parse_sizes, validate
from srcset._css_tokens import tokenize

ENV = Environment(800)

TOKENS = [
    ('"a\'b"', [("string", "a'b")]),
    ("'a\"b'", [("string", 'a"b')]),
    (r"\6D", [("ident", "m")]),
    (r"\6d", [("ident", "m")]),
    (r"\00006Dx", [("ident", "mx")]),
    (r"\6D x", [("ident", "mx")]),
    (r"\AbC", [("ident", "\u0abc")]),
    ("4px % 2", [("dimension", "4"), ("ws", ""), ("delim", "%"), ("ws", ""), ("number", "2")]),
    ("#a", [("hash", "a")]),
    ("@x", [("at-keyword", "x")]),
    ("1E3PX", [("dimension", "1E3")]),
    ("+.5e-1px", [("dimension", "+.5e-1")]),
    ("<!--", [("cdo", "<!--")]),
    ("-->", [("cdc", "-->")]),
    (";", [("semicolon", ";")]),
]


@pytest.mark.parametrize(("css", "tokens"), TOKENS)
def test_tokens(css: str, tokens: list[tuple[str, str]]) -> None:
    assert [(token.kind, token.value) for token in tokenize(css)] == tokens


@pytest.mark.parametrize(
    ("value", "px"),
    [
        (r"10\6Dm", 96 / 25.4 * 10),
        (r"10\6dm", 96 / 25.4 * 10),
        (r"10\70 x", 10.0),
        ("(foo 'a\"b') or (width > 1px) 10px, 20px", 10.0),
        ('(foo "a\'b") or (width > 1px) 10px, 20px', 10.0),
    ],
)
def test_escapes_and_quotes_in_sizes(value: str, px: float) -> None:
    assert parse_sizes(value, ENV) == pytest.approx(px)


@pytest.mark.parametrize(
    "value",
    [
        "calc(4px % 2)",
        "calc(4px ^ 2)",
        "calc(pow(-8, 0.5) * 1px)",
        "calc(sqrt(-4) * 1px)",
        "calc(log(-1) * 1px)",
        "calc(log(0) * 1px)",
        "calc(pow(0, -1) * 1px)",
    ],
)
def test_operators_and_results_without_a_real_value_are_invalid(value: str) -> None:
    assert parse_sizes(f"{value}, 20px", ENV) == 20.0
    assert [issue.code for issue in validate("a.png 1w", sizes=value)] == ["invalid-sizes"]


@pytest.mark.parametrize("item", [["a.png", "1x"], ("a.png",), ("a.png", "1x", "x")])
def test_build_takes_only_two_item_tuples(item: object) -> None:
    with pytest.raises(TypeError, match="pair, got"):
        build([item])  # type: ignore[list-item]


@pytest.mark.parametrize(
    ("value", "message"),
    [
        ("a.png 1x, ,", "a comma with no image candidate before it"),
        (", a.png 1x", "a comma with no image candidate before it"),
        ("a.png 1x,", "a comma after the last image candidate"),
        ("a.png 1x ,", "a comma after the last image candidate"),
    ],
)
def test_extra_comma_messages(value: str, message: str) -> None:
    assert [(i.code, i.message) for i in validate(value)] == [("extra-comma", message)]


@pytest.mark.parametrize(
    "value",
    [
        "(width > 1px) (width > 9000px) 10px",
        "(width > 1px) (width > 9000px) (width > 9000px) 10px",
        "(orientation: portrait foo) 10px",
        "calc(50% * 2px)",
        "50%",
    ],
)
def test_invalid_conditions_and_percentages(value: str) -> None:
    env = Environment(800, 1000)
    assert parse_sizes(f"{value}, 20px", env) == 20.0
    assert "invalid-sizes" in [issue.code for issue in validate("a.png 1w", sizes=f"{value}, 20px")]


def test_srcset_issues_come_before_sizes_issues() -> None:
    codes = [issue.code for issue in validate("a.png 1x", sizes="50vw, 100vw")]
    assert codes == ["sizes-without-width", "invalid-sizes"]


@pytest.mark.parametrize(
    ("css", "kinds"),
    [("url(a  b)", ["bad-url"]), ("url(a b)", ["bad-url"]), ("url( a  )", ["url"])],
)
def test_whitespace_inside_an_unquoted_url(css: str, kinds: list[str]) -> None:
    assert [token.kind for token in tokenize(css)] == kinds


@pytest.mark.parametrize("value", ["round(, 5px)", "round(,max(1px))", "round()"])
def test_round_with_an_empty_first_argument_is_invalid(value: str) -> None:
    assert parse_sizes(f"{value}, 7px", ENV) == 7.0
    assert parse_sizes("*/round(,max(landscapemin-width:", ENV) == 800.0


@pytest.mark.parametrize("value", ["calc(1px + 1)", "calc(1px * 1px)", "min(1px, 1)"])
def test_validate_reports_a_bad_computed_feature_value(value: str) -> None:
    issues = validate("a 1w", f"(width: {value}) 1px, 2px")
    assert [issue.code for issue in issues] == ["invalid-sizes"]
