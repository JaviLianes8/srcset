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
