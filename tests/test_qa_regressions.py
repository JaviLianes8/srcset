"""One test per QA finding of the 1.0.0 certification; each fails on the code before the fix."""

from __future__ import annotations

import json
import pickle

import pytest

import srcset
from srcset import (
    Candidate,
    Environment,
    Issue,
    SrcsetError,
    build,
    parse,
    parse_sizes,
    select,
    validate,
)
from srcset._cli import main
from srcset._css_tokens import tokenize


def test_repr_of_a_long_width_does_not_raise() -> None:
    digits = "1" + "0" * 5000
    (candidate,) = parse(f"a.png {digits}w {digits}h")
    assert repr(candidate) == (
        f"Candidate(url='a.png', width={digits}, density=None, height={digits})"
    )
    assert repr(Candidate("a.png", 320)) == (
        "Candidate(url='a.png', width=320, density=None, height=None)"
    )
    assert repr(Candidate("b", density=1.5)) == (
        "Candidate(url='b', width=None, density=1.5, height=None)"
    )


def test_build_reports_a_huge_wrong_item_as_type_error() -> None:
    with pytest.raises(TypeError, match="got int"):
        build([10**5000])  # type: ignore[list-item]


@pytest.mark.parametrize("call", ["parse_sizes", "select"])
def test_auto_width_too_large_for_a_float_is_out_of_range(call: str) -> None:
    env = Environment(800)
    with pytest.raises(SrcsetError, match="auto_width"):
        if call == "parse_sizes":
            parse_sizes("auto, 1px", env, auto_width=10**400)
        else:
            select("a 100w", env, sizes="auto", auto_width=10**400)


def test_select_json_writes_null_for_an_infinite_density(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["select", "a 400w", "--width", "0", "--json"]) == 0
    out = capsys.readouterr().out
    assert json.loads(out, parse_constant=lambda name: pytest.fail(name)) == {
        "url": "a",
        "density": None,
    }


def test_public_classes_live_under_the_package_name() -> None:
    for name in ("Candidate", "Environment", "ImageSource", "Issue", "SrcsetError"):
        assert getattr(srcset, name).__module__ == "srcset"
    data = pickle.dumps(Candidate("a", 1), protocol=0)
    assert b"_model" not in data and pickle.loads(data) == Candidate("a", 1)


@pytest.mark.parametrize(
    "condition",
    ["(min-width: 600)", "(orientation: sideways)", "(min-orientation: portrait)", "(width: red)"],
)
def test_validate_reports_a_wrong_value_for_a_supported_feature(condition: str) -> None:
    issues = validate("a 1w", f"{condition} 50vw, 100vw")
    assert [issue.code for issue in issues] == ["invalid-sizes"]
    assert parse_sizes(f"{condition} 50vw, 100vw", Environment(1000, 800)) == 1000.0


@pytest.mark.parametrize(
    "condition",
    [
        "(min-width: 600px)",
        "(min-width: 0)",
        "(resolution: calc(1dppx))",
        "(min-foo: 3)",
        "(orientation)",
        "(Min-Aspect-Ratio: 16/9)",
        "(600px <= width < 9e9px)",
    ],
)
def test_validate_still_accepts_valid_and_unknown_features(condition: str) -> None:
    assert validate("a 1w", f"{condition} 50vw, 100vw") == []


def test_container_units_fall_back_to_the_small_viewport() -> None:
    env = Environment(1000, 800)
    assert parse_sizes("50cqw", env) == 500.0 == parse_sizes("50svw", env)
    assert parse_sizes("50cqmin", env) == 400.0
    assert parse_sizes("10cqb", env) == 80.0
    assert validate("a 1w", "50cqi") == []


@pytest.mark.parametrize("ratio", ["1/0", "0/0", "0/1", "16 / 9"])
def test_degenerate_ratios_are_valid_conditions(ratio: str) -> None:
    for name in ("aspect-ratio", "min-aspect-ratio", "max-aspect-ratio"):
        assert validate("a 1w", f"({name}: {ratio}) 10px, 20px") == []
    assert validate("a 1w", "(aspect-ratio: 16px/9) 10px, 20px")[0].code == "invalid-sizes"


@pytest.mark.parametrize(
    "argv",
    [
        ["select", "a 1x", "--width", "q" * 30_000],
        ["z" * 30_000],
        ["select", "a", "--dpr", "x" * 9],
    ],
)
def test_cli_usage_errors_stay_short(argv: list[str], capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as stopped:
        main(argv)
    assert stopped.value.code == 2
    assert len(capsys.readouterr().err) < 600


def test_int_subclasses_are_stored_as_plain_values() -> None:
    class Sly(int):
        def __le__(self, other: object) -> bool:
            return False

        def __float__(self) -> float:
            raise ZeroDivisionError

    with pytest.raises(SrcsetError):
        Candidate("a", Sly(-5))
    candidate = Candidate("a", Sly(5), height=Sly(3))
    assert type(candidate.width) is int and type(candidate.height) is int
    assert Environment(Sly(3)).width == 3.0
    assert Candidate("a", density=Sly(2)).density == 2.0


@pytest.mark.parametrize(
    ("sizes", "px"),
    [
        ("(not ((max-width: 1px) and (foo))) 10px, 100vw", 10.0),
        ("((max-width: 1px) and (foo)) 10px, 100vw", 800.0),
        ("(not ((min-width: 1px) or (foo))) 10px, 100vw", 800.0),
        ("(not ((max-width: 1px) or (foo))) 10px, 100vw", 800.0),
        ("clamp(500px, 100px, 300px)", 500.0),
    ],
)
def test_three_valued_logic_and_clamp_precedence(sizes: str, px: float) -> None:
    assert parse_sizes(sizes, Environment(800)) == px


@pytest.mark.parametrize("sizes", ["auto, auto", "auto, auto, 100px"])
def test_auto_is_only_allowed_as_the_first_entry(sizes: str) -> None:
    (issue,) = validate("a.png 100w", sizes=sizes)
    assert issue == Issue("invalid-sizes", "sizes entry 2: auto is allowed only as the first entry")


@pytest.mark.parametrize(
    ("sizes", "px"),
    [
        # CSS Values 4, 7.1: a ratio with a zero part is degenerate and matches nothing.
        ("(max-aspect-ratio: 1/0) 10px, 100vw", 800.0),
        ("(min-aspect-ratio: 0/0) 10px, 100vw", 800.0),
        ("(min-aspect-ratio: 0/1) 10px, 100vw", 10.0),
        # round(): to-zero and down only differ below zero.
        ("calc(round(to-zero, -7px, 5px) + 20px)", 15.0),
        ("calc(round(down, -7px, 5px) + 20px)", 10.0),
        ("calc(round(up, -7px, 5px) + 20px)", 15.0),
    ],
)
def test_degenerate_ratios_and_negative_rounding(sizes: str, px: float) -> None:
    assert parse_sizes(sizes, Environment(800, 600)) == px


def test_an_underscore_starts_an_identifier() -> None:
    assert [(t.kind, t.value) for t in tokenize("_foo")] == [("ident", "_foo")]
    assert validate("a.png 100w", sizes="(_foo) 10px, 100vw") == []
