"""Math function grammar: argument counts and types (CSS Values 4, 10), and CLI defaults."""

from __future__ import annotations

import pytest

from srcset import Environment, SrcsetError, parse_sizes, select, source_set, validate
from srcset._cli import main

BAD = [
    "calc(1px, 2px)",
    "clamp(1px, 2, 3px)",
    "clamp(1, 2px, 3px)",
    "clamp(1px, 2px, 3)",
    "clamp(1px, 2px)",
    "clamp(1px, 2px, 3px, 4px)",
    "calc(1px +)",
    "calc(1px -)",
    "calc(+ 1px)",
    "calc(1px + )",
    "min(1px, 2)",
    "max(1, 2px)",
    "hypot(1, 2px)",
    "round(1px, 2)",
    "mod(5px, 2)",
    "rem(5, 2px)",
    "abs(1px, 2px)",
    "sign()",
    "sqrt(4, 1)",
    "pow(2)",
    "calc(pow(2, 3, 4) * 1px)",
    "log(1, 2, 3)",
    "round(up, 1px, 2px, 3px)",
]


@pytest.mark.parametrize("value", BAD)
def test_a_math_function_with_wrong_arguments_is_invalid(value: str) -> None:
    assert parse_sizes(f"{value}, 7px", Environment(800)) == 7.0
    assert [issue.code for issue in validate("a.png 1w", sizes=value)] == ["invalid-sizes"]


def test_the_cli_viewport_is_exactly_1280_px_by_default(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["select", "a.png 1279w, b.png 1280w"]) == 0
    assert main(["select", "a.png 1280w, b.png 1281w"]) == 0
    assert capsys.readouterr().out.split() == ["b.png", "a.png"]


@pytest.mark.parametrize("condition", ["(foo:)", "(width:)", "(< 10px)", "(width <)", "(: 1px)"])
def test_a_feature_with_an_empty_side_is_invalid(condition: str) -> None:
    issues = validate("a.png 1w", sizes=f"{condition} 10px, 20px")
    assert [issue.code for issue in issues] == ["invalid-sizes"]
    assert parse_sizes(f"{condition} 10px, 20px", Environment(800)) == 20.0


@pytest.mark.parametrize(
    "value",
    [
        "calc(max(5px, NaN * 1px))",
        "calc(max(NaN * 1px, 5px))",
        "calc(min(5px, NaN * 1px))",
        "calc(min(NaN * 1px, 5px))",
        "clamp(1px, NaN * 1px, 9px)",
        "clamp(NaN * 1px, 2px, 9px)",
        "clamp(1px, 2px, NaN * 1px)",
        "hypot(3px, NaN * 1px)",
    ],
)
def test_a_nan_argument_makes_the_result_nan_in_any_position(value: str) -> None:
    assert parse_sizes(f"{value}, 7px", Environment(800)) == 7.0
    assert [issue.code for issue in validate("a.png 1w", sizes=value)] == ["invalid-sizes"]


def test_argument_checks_do_not_depend_on_the_srcset() -> None:
    env = Environment(800)
    for call in (select, source_set):
        with pytest.raises(TypeError, match="sizes value must be a str"):
            call("a.png 1x", env, sizes=5)  # type: ignore[arg-type]
        with pytest.raises(SrcsetError, match="auto_width"):
            call("a.png 1x", env, sizes="auto", auto_width=-1)


def test_extra_comma_message_quotes_the_url() -> None:
    issue = validate("a.png,, b.png")[0]
    assert issue.message == "more than one comma after 'a.png'"


@pytest.mark.parametrize(
    ("value", "px"),
    [
        ("calc(PI * 100px)", 314.1592653589793),
        ("calc(E * 10px)", 27.18281828459045),
        ("calc(Pi * 100px)", 314.1592653589793),
        ("clamp(-INFINITY * 1px, 5px, Infinity * 1px)", 5.0),
        ("clamp(-infinity * 1px, 5px, infinity * 1px)", 5.0),
        ("calc(100px - 1px / -infinity)", 100.0),
        ("calc(pow(2px, 2) * 1px)", 800.0),
        ("calc(pow(2, 2px) * 1px)", 800.0),
        ("calc(log(8px, 2) * 1px)", 800.0),
        ("calc(log(8, 2px) * 1px)", 800.0),
        ("\u00b2px", 800.0),
        ("1\u0663px", 800.0),
        ("\u0663px", 800.0),
        ("calc(1\u0663px)", 800.0),
    ],
)
def test_constants_number_only_functions_and_ascii_digits(value: str, px: float) -> None:
    assert parse_sizes(value, Environment(800)) == pytest.approx(px)


@pytest.mark.parametrize("condition", ["(1/2 < aspect-ratio < foo)", "(foo < aspect-ratio < 2/1)"])
def test_a_two_sided_ratio_range_with_one_bad_side_is_invalid(condition: str) -> None:
    issues = validate("a.png 1w", sizes=f"{condition} 10px, 5px")
    assert [issue.code for issue in issues] == ["invalid-sizes"]
    assert validate("a.png 1w", sizes="(1/2 < aspect-ratio < 2/1) 10px, 5px") == []


@pytest.mark.parametrize(
    "value",
    [
        "calc(sign(NaN * 1px) * 10px + 5px)",
        "calc(sign(NaN) * 10px + 5px)",
        "/*/ 100px",
        "(1px : width : 2px) 10px",
        "(width : 1px < 2px) 10px",
    ],
)
def test_nan_sign_open_comments_and_colons_in_ranges_are_invalid(value: str) -> None:
    assert parse_sizes(f"{value}, 20px", Environment(800)) in (20.0, 800.0)
    assert parse_sizes(value, Environment(800)) == 800.0
    assert "invalid-sizes" in [issue.code for issue in validate("a 1w", value)]


def test_hypot_does_not_overflow_on_large_lengths() -> None:
    value = "calc(hypot(1e160px, 1e160px) / 1e150)"
    assert parse_sizes(value, Environment(800)) == pytest.approx(14142135623.730951)


def test_invalid_descriptor_message_keeps_the_tokens_apart() -> None:
    assert validate("a.png 1x 2x")[0].message == "'a.png' '1x 2x'"


@pytest.mark.parametrize(
    ("value", "px"),
    [
        ("round(up, 7px, -5px)", 10.0),
        ("round(down, 7px, -5px)", 5.0),
        ("round(7.5px, -5px)", 10.0),
        ("round(to-zero, 7px, -5px)", 5.0),
        ("round(nearest, 6px, -5px)", 5.0),
    ],
)
def test_round_ignores_the_sign_of_the_step(value: str, px: float) -> None:
    # CSS Values 4, 10.3: up and down name the multiple towards +inf and -inf.
    assert parse_sizes(value, Environment(800)) == px
