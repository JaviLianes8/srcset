"""Contracts added by the contract-strength rounds of the 1.0.0 certification."""

from __future__ import annotations

import pytest

from srcset import Candidate, Environment, ImageSource, build, parse, parse_sizes, select
from srcset._cli import main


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
