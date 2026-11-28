"""The 1.0.0 contract for failures: error types, short messages and the digit ceiling."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from srcset import (
    Candidate,
    Environment,
    ImageSource,
    SrcsetError,
    build,
    parse,
    parse_sizes,
    select,
    source_set,
    validate,
)
from srcset._numbers import MAX_DIGITS


def test_every_function_rejects_wrong_types_with_type_error() -> None:
    env = Environment(800)
    calls: list[Callable[[], object]] = [
        lambda: parse(b"a 1x"),  # type: ignore[arg-type]
        lambda: build("a 1x"),  # type: ignore[arg-type]
        lambda: build([("a", 1)]),  # type: ignore[list-item]
        lambda: build([object()]),  # type: ignore[list-item]
        lambda: parse_sizes(1, env),  # type: ignore[arg-type]
        lambda: parse_sizes("1px", {"width": 1}),  # type: ignore[arg-type]
        lambda: parse_sizes("auto", env, auto_width="1"),  # type: ignore[arg-type]
        lambda: source_set("a", env, src=None),  # type: ignore[arg-type]
        lambda: select(None, env),  # type: ignore[arg-type]
        lambda: validate(None),  # type: ignore[arg-type]
        lambda: validate("a", 1),  # type: ignore[arg-type]
        lambda: Candidate(1),  # type: ignore[arg-type]
        lambda: Candidate("a", True),
        lambda: Candidate("a", density="2"),  # type: ignore[arg-type]
        lambda: Environment("800"),  # type: ignore[arg-type]
    ]
    for call in calls:
        with pytest.raises(TypeError):
            call()


@pytest.mark.parametrize(
    "make",
    [
        lambda: Candidate("a", 0),
        lambda: Candidate("a", 1, height=0),
        lambda: Candidate("a", height=5),
        lambda: Candidate("a", 1, density=1),
        lambda: Candidate("a", density=-1),
        lambda: Candidate("a", density=float("nan")),
        lambda: Candidate("a", density=10**400),
        lambda: Environment(-1),
        lambda: Environment(1, density=0),
        lambda: Environment(1, font_size=0),
        lambda: Environment(float("inf")),
        lambda: parse_sizes("auto", Environment(1), auto_width=-1),
        lambda: build([("a", "1.x")]),
        lambda: build([("", "1x")]),
        lambda: build([(",a", "1x")]),
        lambda: build([("a,", "1x")]),
        lambda: build([("a b", "1x")]),
    ],
)
def test_out_of_range_values_raise_srcset_error(make: Callable[[], object]) -> None:
    with pytest.raises(SrcsetError):
        make()


def test_error_messages_stay_short_for_huge_input() -> None:
    url = "a" * 100_000 + " b"
    with pytest.raises(SrcsetError) as caught:
        build([(url, "1x")])
    assert len(str(caught.value)) < 200
    with pytest.raises(SrcsetError) as caught:
        build([("a", "1" * 100_000 + "q")])
    assert len(str(caught.value)) < 200
    with pytest.raises(TypeError) as wrong:
        build([("x" * 100_000,)])  # type: ignore[list-item]
    assert len(str(wrong.value)) < 200
    for issue in validate("u" * 100_000 + " " + "q" * 100_000 + ", ,", sizes="x" * 100_000):
        assert len(issue.message) < 300, issue.code


def test_widths_keep_exact_values_up_to_the_digit_ceiling() -> None:
    assert MAX_DIGITS == 100_000  # the ceiling documented in README, GUIDE and CHANGELOG
    top = "9" * MAX_DIGITS
    (candidate,) = parse(f"a.png {top}w {top}h")
    assert candidate.width == 10**MAX_DIGITS - 1 == candidate.height
    assert parse(f"a.png {'0' * 500}{top}w")[0].width == candidate.width
    assert build([candidate]) == f"a.png {top}w {top}h"


def test_widths_past_the_digit_ceiling_are_out_of_range() -> None:
    over = "1" + "0" * MAX_DIGITS
    assert parse(f"a.png {over}w, b.png 1x") == [Candidate("b.png", density=1)]
    assert parse(f"a.png 10w {over}h") == []
    assert next(i.code for i in validate(f"a.png {over}w")) == "invalid-descriptor"
    with pytest.raises(SrcsetError, match="invalid descriptor"):
        build([("a.png", over + "w")])
    with pytest.raises(SrcsetError, match="width has more than"):
        Candidate("a.png", 10**MAX_DIGITS)
    with pytest.raises(SrcsetError, match="height has more than"):
        Candidate("a.png", 1, height=10**MAX_DIGITS)


def test_select_returns_a_member_of_the_source_set() -> None:
    env = Environment(400, density=2)
    sources = source_set("a 1x, b 2x, c 3x", env)
    chosen = select("a 1x, b 2x, c 3x", env)
    assert chosen in sources and chosen == ImageSource("b", 2.0)
    assert select("a 1x", Environment(400, density=4)) == ImageSource("a", 1.0)
