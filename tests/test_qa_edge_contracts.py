"""Edge contracts from the later contract-strength rounds (CSS Values 4, Syntax 3, MQ4)."""

from __future__ import annotations

import pytest

from srcset import Environment, parse_sizes, validate

ENV = Environment(800, 600)


@pytest.mark.parametrize(
    "value",
    [
        "calc(pow(NaN, 0) * 10px)",
        "calc(10px * pow(1, NaN))",
        "calc(sign(NaN) * 10px + 5px)",
        "calc(abs(NaN * 1px))",
        "calc(round(NaN * 1px, 1px))",
        "calc(mod(NaN * 1px, 2px))",
        "calc(exp(NaN) * 1px)",
        "calc(log(NaN) * 1px)",
    ],
)
def test_any_nan_argument_makes_the_size_invalid(value: str) -> None:
    assert parse_sizes(f"{value}, 7px", ENV) == 7.0
    assert [issue.code for issue in validate("a 1w", value)] == ["invalid-sizes"]


@pytest.mark.parametrize(
    ("value", "px"),
    [
        ("min(10px)", 10.0),
        ("max(10px)", 10.0),
        ("(width > 1px) or () 10px, 20px", 10.0),
        ("(width > 1px) or (a;b) 10px, 20px", 10.0),
        ("calc(1px\x0b+\x0b2px)", 800.0),
        ("calc(round(-2.5, 1) * 1px + 5px)", 3.0),
        ("calc(round(-3.5, 1) * 1px + 5px)", 2.0),
    ],
)
def test_single_arguments_any_value_whitespace_and_negative_ties(value: str, px: float) -> None:
    assert parse_sizes(value, ENV) == px


@pytest.mark.parametrize(
    ("value", "px"),
    [
        ("calc(1px / calc(infinity) + 5px)", 5.0),
        ("calc(1px / (infinity) + 5px)", 5.0),
        ("calc(round(5, infinity) * 1px + 5px)", 5.0),
        ("calc(1px * mod(5, infinity) + 5px)", 10.0),
        ("calc(1px * rem(-5, infinity) + 15px)", 10.0),
        ("min(calc(infinity * 1px), 10px)", 10.0),
        ("calc(1px / pow(10, 400) + 5px)", 5.0),
        ("calc(1px / exp(1000) + 5px)", 5.0),
        ("calc(1px * mod(-5, infinity) + 5px), 7px", 7.0),
        ("calc(round(up, 5, infinity) * 1px), 7px", 7.0),
        ("calc(infinity * 1px), 7px", 7.0),
    ],
)
def test_infinities_pass_through_nested_calculations(value: str, px: float) -> None:
    # CSS Values 4, 10.9.1 and 10.3.1: only an infinite or NaN top-level result is invalid.
    assert parse_sizes(value, ENV) == px


def test_unitless_resolution_and_unused_auto_width() -> None:
    assert parse_sizes("(resolution: 1) 10px, 20px", ENV) == 20.0
    issues = validate("a 1w", "(resolution: 1) 10px, 20px")
    assert [issue.code for issue in issues] == ["invalid-sizes"]
    for width in (-1.0, float("nan")):
        assert parse_sizes("100vw", ENV, auto_width=width) == 800.0


BS = "\\"


def test_crlf_after_a_backslash_and_one_space_after_a_hex_escape() -> None:
    assert parse_sizes('(width > 1px) or (x: "a' + BS + '\r\nb") 10px, 20px', ENV) == 10.0
    assert parse_sizes("1" + BS + "70 x", ENV) == 1.0
    assert parse_sizes("1" + BS + "70  x", ENV) == 800.0


@pytest.mark.parametrize(
    ("value", "px"),
    [
        ("calc(1px / round(infinity, 5) + 5px)", 5.0),
        ("calc(1px * round(up, 0, infinity) + 5px)", 5.0),
        ("calc(1px * round(down, 0, infinity) + 5px)", 5.0),
        ("calc(1px / round(infinity, infinity) + 5px), 7px", 7.0),
        ("calc(1px / round(infinity, 0) + 5px), 7px", 7.0),
        ("calc(1px * sign(pow(-10, 400)) + 5px)", 6.0),
        ("calc(1px * sign(pow(-10, 401)) + 5px)", 4.0),
        ("calc(1px * mod(0, infinity) + 5px)", 5.0),
        ("calc(1px * mod(-5 * 0, infinity) + 5px), 7px", 7.0),
        ("calc(1px / pow(0, -1) + 5px)", 5.0),
        ("calc(1px / log(0) + 5px)", 5.0),
    ],
)
def test_signed_zeros_and_infinities_in_math_functions(value: str, px: float) -> None:
    assert parse_sizes(value, ENV) == px
