"""Table-driven contracts: every comparison in both orders, literals, calc types, comments.

Expected values are computed here from plain Python comparisons, not from the library.
"""

from __future__ import annotations

import operator
from collections.abc import Callable

import pytest

from srcset import Environment, parse_sizes, validate
from srcset._cli import main

ENV = Environment(800, 600)
OPS: dict[str, Callable[[float, float], bool]] = {
    "<": operator.lt,
    "<=": operator.le,
    ">": operator.gt,
    ">=": operator.ge,
    "=": operator.eq,
}
FLIP = {"<": ">", "<=": ">=", ">": "<", ">=": "<=", "=": "="}


@pytest.mark.parametrize("op", sorted(OPS))
@pytest.mark.parametrize("value", [700, 800, 900])
def test_every_range_comparison_in_both_orders(op: str, value: int) -> None:
    name_first = OPS[op](800, value)
    value_first = OPS[FLIP[op]](800, value)
    expected = (10.0 if name_first else 20.0, 10.0 if value_first else 20.0)
    got = (
        parse_sizes(f"(width {op} {value}px) 10px, 20px", ENV),
        parse_sizes(f"({value}px {op} width) 10px, 20px", ENV),
    )
    assert got == expected


@pytest.mark.parametrize(
    ("low", "high"), [(700, 900), (800, 900), (700, 800), (800, 800), (850, 900), (700, 750)]
)
@pytest.mark.parametrize("first", ["<", "<="])
@pytest.mark.parametrize("second", ["<", "<="])
def test_two_sided_ranges(low: int, high: int, first: str, second: str) -> None:
    inside = OPS[first](low, 800) and OPS[second](800, high)
    sizes = f"({low}px {first} width {second} {high}px) 10px, 20px"
    assert parse_sizes(sizes, ENV) == (10.0 if inside else 20.0)
    flipped = f"({high}px {FLIP[second]} width {FLIP[first]} {low}px) 10px, 20px"
    assert parse_sizes(flipped, ENV) == (10.0 if inside else 20.0)


@pytest.mark.parametrize(
    ("value", "px"),
    [("0", 0.0), ("-0", 0.0), ("+0", 0.0), ("1", None), ("-1", None), ("0.5", None)],
)
def test_only_a_zero_literal_is_a_unitless_size(value: str, px: float | None) -> None:
    assert parse_sizes(f"{value}, 7px", ENV) == (7.0 if px is None else px)
    codes = [issue.code for issue in validate("a.png 1w", sizes=value)]
    assert codes == ([] if px is not None else ["invalid-sizes"])


@pytest.mark.parametrize(
    "value",
    ["calc(2 + 1px)", "calc(1px + 2)", "calc(1px - 2)", "calc(2 - 1px)", "calc(1px * 2px)"],
)
def test_calc_refuses_mixed_sums_and_length_products(value: str) -> None:
    assert parse_sizes(f"{value}, 7px", ENV) == 7.0
    assert [issue.code for issue in validate("a.png 1w", sizes=value)] == ["invalid-sizes"]


@pytest.mark.parametrize(
    "value", ["/**/10px", "/**//**/10px", "/* a *//* b */ 10px /**/", "10px/**//**/"]
)
def test_every_comment_is_dropped(value: str) -> None:
    assert parse_sizes(value, ENV) == 10.0


def test_a_bad_number_option_says_so(capsys: pytest.CaptureFixture[str]) -> None:
    for option in ("--width", "--height", "--dpr"):
        with pytest.raises(SystemExit):
            main(["select", "a.png", option, "abc"])
        assert f"argument {option}: invalid number: 'abc'" in capsys.readouterr().err


UNITS = {
    "px": 1.0,
    "in": 96.0,
    "cm": 96 / 2.54,
    "mm": 96 / 25.4,
    "q": 96 / 101.6,
    "pt": 96 / 72,
    "pc": 16.0,
    "em": 20.0,
    "rem": 20.0,
    "vw": 8.0,
    "vh": 6.0,
    "vi": 8.0,
    "vb": 6.0,
    "vmin": 6.0,
    "vmax": 8.0,
}


@pytest.mark.parametrize("unit", sorted(UNITS))
@pytest.mark.parametrize("prefix", ["", "s", "l", "d", "cq"])
def test_unit_factors(unit: str, prefix: str) -> None:
    env = Environment(800, 600, font_size=20)
    viewport = unit.startswith("v")
    name = (prefix + unit) if viewport or not prefix else None
    if prefix == "cq":
        name = "cq" + unit[1:] if viewport else None
    if name is None:
        return
    assert parse_sizes(f"3{name.upper() if prefix == 'l' else name}", env) == pytest.approx(
        3 * UNITS[unit]
    )


@pytest.mark.parametrize(
    ("value", "px"),
    [
        ("calc(round(up, 2.5) * 100px)", 300.0),
        ("calc(round(down, 2.5) * 100px)", 200.0),
        ("calc(round(nearest, 2.4) * 100px)", 200.0),
        ("calc(round(2.5) * 100px)", 300.0),
        ("calc(round(to-zero, 2.7) * 100px)", 200.0),
    ],
)
def test_round_with_a_strategy_and_no_step(value: str, px: float) -> None:
    assert parse_sizes(value, Environment(800)) == px


def test_resolution_does_not_need_the_height() -> None:
    env = Environment(800, density=2)
    assert parse_sizes("(min-resolution: 2dppx) 10px, 20px", env) == 10.0
    assert parse_sizes("(max-resolution: 1dppx) 10px, 20px", env) == 20.0


def test_auto_width_negative_zero_is_plain_zero() -> None:
    width = parse_sizes("auto", Environment(800), auto_width=-0.0)
    assert width == 0.0 and str(width) == "0.0"


def test_cli_check_treats_empty_sizes_as_present(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["check", "a.png 1x", "--sizes", ""]) == 1
    assert "invalid-sizes" in capsys.readouterr().out
    assert main(["check", "a.png 1x"]) == 0


@pytest.mark.parametrize(
    "value",
    [
        "calc(round( up, 2.5) * 100px)",
        "calc(round(up , 2.5) * 100px)",
        "calc(round( up ,2.5 ) * 100px)",
    ],
)
def test_round_arguments_ignore_surrounding_whitespace(value: str) -> None:
    assert parse_sizes(value, Environment(800)) == 300.0


def test_duplicate_issues_follow_first_appearance() -> None:
    density = validate("b.png 2x, c.png 2x, a.png 1x, d.png 1x")
    assert [i.message for i in density] == [
        "2 candidates share the density 2",
        "2 candidates share the density 1",
    ]
    width = validate("b 20w, c 20w, a 10w, d 10w", sizes="1px")
    assert [i.message for i in width] == [
        "2 candidates share the width 20",
        "2 candidates share the width 10",
    ]


def test_a_computed_zero_counts_as_a_length_in_media_features() -> None:
    # web-platform-tests sizes-iframed.sub.html line 64 expects (min-width:calc(0)) to match.
    for condition in ("(min-width:calc(0))", "(width > calc(0))", "(height >= calc(0 * 5))"):
        assert parse_sizes(f"{condition} 10px, 20px", Environment(800, 600)) == 10.0
        assert validate("a.png 1w", sizes=f"{condition} 10px, 20px") == []


@pytest.mark.parametrize("value", ["min(, 10px)", "max(10px, )", "clamp(1px, , 3px)"])
def test_empty_math_arguments_are_invalid(value: str) -> None:
    assert parse_sizes(value, Environment(800)) == 800.0
    assert [issue.code for issue in validate("a.png 1w", sizes=value)] == ["invalid-sizes"]


def test_names_and_ratios_with_edge_values() -> None:
    issues = validate("a.png 1w", "(orientation\u00b2) 10px, 20px")
    assert [issue.code for issue in issues] == ["invalid-sizes"]
    assert parse_sizes("(aspect-ratio: calc(4 / 3)) 10px, 20px", Environment(800, 600)) == 10.0
