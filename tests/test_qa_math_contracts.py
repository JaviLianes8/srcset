"""Math function grammar: argument counts and types (CSS Values 4, 10), and CLI defaults."""

from __future__ import annotations

import pytest

from srcset import Environment, parse_sizes, validate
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
