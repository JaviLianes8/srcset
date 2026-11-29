"""Contracts added by the contract-strength rounds of the 1.0.0 certification."""

from __future__ import annotations

import json
from collections.abc import Callable

import pytest

from srcset import (
    Candidate,
    Environment,
    ImageSource,
    build,
    parse,
    parse_sizes,
    select,
    source_set,
    validate,
)
from srcset._cli import main
from srcset._css_tokens import tokenize


def test_only_a_closing_paren_ends_an_open_descriptor_paren() -> None:
    # An unclosed "(" swallows the rest of the value, commas included.
    assert parse("a (], b 2x") == []
    assert parse("a (x), b 2x") == [Candidate("b", density=2.0)]


def test_build_splits_descriptors_on_every_ascii_whitespace() -> None:
    for space in "\t\n\x0c\r ":
        assert build([("a", f"100w{space}50h")]) == "a 100w 50h"


def test_select_falls_back_to_the_highest_density_wherever_it_is() -> None:
    assert select("a 2x, b 1x", Environment(800, density=3)) == ImageSource("a", 2.0)
    assert select("b 1x, a 2x, c 1.5x", Environment(800, density=3)) == ImageSource("a", 2.0)


def test_a_block_ends_only_at_its_matching_closer() -> None:
    assert parse_sizes("(], 50vw", Environment(800, 600)) == 800.0
    assert parse_sizes("[), 50vw", Environment(800, 600)) == 800.0


def test_cli_height_is_unknown_unless_given(capsys: pytest.CaptureFixture[str]) -> None:
    value, sizes = "a.png 100w, b.png 1000w", "(orientation: landscape) 10px, 100vw"
    assert main(["select", value, "--sizes", sizes]) == 0
    assert main(["select", value, "--sizes", sizes, "--height", "600"]) == 0
    assert capsys.readouterr().out.split() == ["b.png", "a.png"]


def test_a_dot_without_a_digit_is_not_a_fraction() -> None:
    assert [(t.kind, t.value) for t in tokenize("1.px")] == [
        ("number", "1"),
        ("delim", "."),
        ("ident", "px"),
    ]
    assert parse_sizes("1.px", Environment(800, 600)) == 800.0


@pytest.mark.parametrize("condition", ["(width == 800px)", "(800px = width = 800px)"])
def test_equality_never_combines_in_a_range(condition: str) -> None:
    assert parse_sizes(f"{condition} 10px, 100vw", Environment(800, 600)) == 800.0
    assert [i.code for i in validate("a 1w", f"{condition} 10px, 100vw")] == ["invalid-sizes"]
    assert parse_sizes("(width = 800px) 10px, 100vw", Environment(800, 600)) == 10.0


def test_a_long_duplicate_width_is_reported() -> None:
    width = "7" * 5000
    (issue,) = validate(f"a {width}w, b {width}w", sizes="100vw")
    assert issue.code == "duplicate-width" and len(issue.message) < 200


@pytest.mark.parametrize("value", ["calc(nan * 1px)", "calc(10px + NaN * 1px)"])
def test_a_nan_result_makes_the_entry_invalid(value: str) -> None:
    # Documented in README and GUIDE; the web-platform-tests sizes cases expect the fallback.
    assert parse_sizes(f"{value}, 50vw", Environment(800, 600)) == 400.0
    assert parse_sizes(value, Environment(800, 600)) == 800.0


def test_an_overflowing_width_ratio_is_an_infinite_density() -> None:
    huge = "1" + "0" * 400
    env = Environment(800, density=2)
    chosen = select(f"a.png {huge}w, b.png 100w", env, sizes="100px")
    assert chosen is not None and chosen.url == "a.png"
    (source,) = source_set(f"a.png {huge}w", env, sizes="100px")
    assert source.density == float("inf")


@pytest.mark.parametrize("value", ["calc(10px / 2px)", "calc([1px] + 2px)", "calc({1px} + 2px)"])
def test_calc_refuses_a_length_divisor_and_non_paren_groups(value: str) -> None:
    assert parse_sizes(f"{value}, 50vw", Environment(800, 600)) == 400.0


@pytest.mark.parametrize("strategy", ["", "up, ", "down, ", "to-zero, ", "nearest, "])
def test_round_keeps_exact_multiples(strategy: str) -> None:
    assert parse_sizes(f"round({strategy}10px, 5px)", Environment(800, 600)) == 10.0


def test_one_height_descriptor_is_enough_to_report() -> None:
    issues = validate("a.png 100w 50h, b.png 200w", sizes="100vw")
    assert [issue.code for issue in issues] == ["height-descriptor"]


def test_an_empty_condition_is_invalid() -> None:
    assert [i.code for i in validate("a.png 100w", sizes="() 10px, 100vw")] == ["invalid-sizes"]
    assert parse_sizes("() 10px, 100vw", Environment(800, 600)) == 800.0


@pytest.mark.parametrize(
    ("sizes", "px"),
    [
        ("(min-resolution: 2DPPX) 10px, 100vw", 10.0),
        ("(min-resolution: 192DPI) 10px, 100vw", 10.0),
        ("(Min-Resolution: 2X) 10px, 100vw", 10.0),
        ("(MIN-WIDTH: 1PX) 10PX, 100vw", 10.0),
        ("CALC(10PX + 5Px)", 15.0),
        ("MIN(5VW, 100px)", 40.0),
        ("(Orientation: LANDSCAPE) 10px, 100vw", 10.0),
        ("(width) AND (height) 10px, 100vw", 10.0),
        ("NOT (max-width: 1px) 10px, 100vw", 10.0),
        ("AUTO, 7px", 3.0),
    ],
)
def test_css_names_units_and_keywords_ignore_ascii_case(sizes: str, px: float) -> None:
    assert parse_sizes(sizes, Environment(800, 600, density=2), auto_width=3) == px


@pytest.mark.parametrize("field", ["width", "density", "font_size"])
def test_only_height_may_be_none(field: str) -> None:
    values: dict[str, object] = {"width": 1, field: None}
    with pytest.raises(TypeError, match=field):
        Environment(**values)  # type: ignore[arg-type]
    assert Environment(1, None).height is None


def test_cli_writes_a_huge_height_as_text(capsys: pytest.CaptureFixture[str]) -> None:
    height = "1" + "0" * 5000
    assert main(["parse", f"a.png 1w {height}h"]) == 0
    (row,) = json.loads(capsys.readouterr().out)
    assert row["height"] == height and row["width"] == 1


def test_url_tokens_and_escaped_function_names() -> None:
    assert [(t.kind, t.value) for t in tokenize(r"-\75rl(")] == [("function", "-url")]
    assert tokenize("url(a(b)")[0].kind == "bad-url"
    env = Environment(800)
    assert parse_sizes("(width > 1px) or (foo url(a(b)) 10px, 20px", env) == 20.0
    assert parse_sizes(r"(width > 1px) or (foo -\75rl(a(b))) 10px, 20px", env) == 10.0


@pytest.mark.parametrize("condition", ["((foo bar))", "(not (foo bar))", "((width) and (foo bar))"])
def test_general_enclosed_is_refused_at_every_depth(condition: str) -> None:
    issues = validate("a.png 1w", sizes=f"{condition} 10px, 100vw")
    assert [issue.code for issue in issues] == ["invalid-sizes"]


class _Duck:
    def __len__(self) -> int:
        return 0

    def count(self, *args: object) -> int:
        return 0


@pytest.mark.parametrize("value", [b"a.png 1x", _Duck(), None])
def test_parse_names_the_wrong_type(value: object) -> None:
    with pytest.raises(TypeError, match="srcset value must be a str"):
        parse(value)  # type: ignore[arg-type]


def test_type_errors_name_the_argument() -> None:
    env = Environment(800)
    cases: list[tuple[Callable[[], object], str]] = [
        (lambda: parse_sizes(1, env), "sizes value must be a str"),  # type: ignore[arg-type]
        (lambda: parse_sizes("1px", 1), "environment must be an Environment"),  # type: ignore[arg-type]
        (lambda: parse_sizes("auto", env, auto_width="1"), "auto_width must be a number"),  # type: ignore[arg-type]
        (lambda: source_set("a", env, src=1), "src must be a str"),  # type: ignore[arg-type]
        (lambda: validate(1), "srcset value must be a str"),  # type: ignore[arg-type]
        (lambda: validate("a", 1), "sizes value must be a str or None"),  # type: ignore[arg-type]
        (lambda: build("a"), "not a string"),  # type: ignore[arg-type]
        (lambda: build([("a", 1)]), "must both be str"),  # type: ignore[list-item]
        (lambda: Candidate(1), "url must be a str"),  # type: ignore[arg-type]
        (lambda: Candidate("a", 1.0), "width must be an int"),  # type: ignore[arg-type]
        (lambda: Candidate("a", 1, height="2"), "height must be an int"),  # type: ignore[arg-type]
        (lambda: Candidate("a", density="2"), "density must be a number"),  # type: ignore[arg-type]
        (lambda: Environment(800, font_size="16"), "font_size must be a number"),  # type: ignore[arg-type]
    ]
    for call, message in cases:
        with pytest.raises(TypeError, match=message):
            call()


def test_usage_errors_go_to_stderr(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        main(["select"])
    out, err = capsys.readouterr()
    assert out == "" and "usage:" in err
