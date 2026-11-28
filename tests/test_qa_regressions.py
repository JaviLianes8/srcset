"""One test per QA finding of the 1.0.0 certification; each fails on the code before the fix."""

from __future__ import annotations

import json
import pickle

import pytest

import srcset
from srcset import Candidate, Environment, SrcsetError, build, parse, parse_sizes, select
from srcset._cli import main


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
    assert b"srcset\nCandidate" in pickle.dumps(Candidate("a", 1), protocol=0) or (
        b"srcset" in pickle.dumps(Candidate("a", 1))
        and b"_model" not in pickle.dumps(Candidate("a", 1))
    )
