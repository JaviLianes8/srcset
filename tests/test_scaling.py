"""Work grows linearly with input size on adversarial shapes: no quadratic blowup."""

from __future__ import annotations

import math
import time
from collections.abc import Callable

import pytest

from srcset import Environment, parse, parse_sizes, validate


def _seconds(work: Callable[[], object]) -> float:
    best = math.inf
    for _ in range(3):
        start = time.perf_counter()
        work()
        best = min(best, time.perf_counter() - start)
    return best


ENV = Environment(1000, 800)
SHAPES: dict[str, Callable[[int], Callable[[], object]]] = {
    "many candidates": lambda n: lambda: validate("a.png 1x, " * n),
    "long url": lambda n: lambda: parse("a" * (8 * n) + " 1x"),
    "many commas": lambda n: lambda: validate("," * (8 * n) + "a"),
    "unclosed parens": lambda n: lambda: parse("a (" + "x " * (4 * n)),
    "many descriptors": lambda n: lambda: parse("a " + "1x " * n),
    "long width": lambda n: lambda: parse("a " + "7" * (4 * n) + "w"),
    "many sizes": lambda n: lambda: validate("a 1w", "(min-width: 1px) 1px, " * (n // 4) + "1px"),
    "many comments": lambda n: lambda: parse_sizes("/**/" * (2 * n) + "1px", ENV),
    "long calc": lambda n: lambda: parse_sizes("calc(1px" + " + 1px" * (n // 2) + ")", ENV),
    "open blocks": lambda n: lambda: parse_sizes("(" * (4 * n) + "1px", ENV),
    "long ident": lambda n: lambda: parse_sizes("a" * (8 * n) + " 1px", ENV),
    "escapes": lambda n: lambda: parse_sizes("\\61" * (2 * n) + " 1px", ENV),
}


@pytest.mark.parametrize("shape", sorted(SHAPES))
def test_work_grows_linearly_with_input(shape: str) -> None:
    small, large = _seconds(SHAPES[shape](2_000)), _seconds(SHAPES[shape](32_000))
    # Sixteen times the input; quadratic work would take about 256 times as long.
    assert large < 48 * small + 0.05, (shape, small, large)
