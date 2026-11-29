"""The 1.0.0 contract: the 0.2.0 surface is kept, documented and executable."""

from __future__ import annotations

import contextlib
import dataclasses
import doctest
import importlib
import inspect
import io
import itertools
import pickle
import re
from pathlib import Path

import pytest

import srcset
from srcset import (
    Candidate,
    Environment,
    ImageSource,
    Issue,
    SrcsetError,
)

ROOT = Path(__file__).resolve().parents[1]

# Signatures as published in 0.2.0, read from the released wheel with inspect.signature.
SIGNATURES_0_2_0 = {
    "Candidate": "(url: 'str', width: 'int | None' = None, density: 'float | None' = None, "
    "height: 'int | None' = None) -> None",
    "Environment": "(width: 'float', height: 'float | None' = None, density: 'float' = 1.0, "
    "font_size: 'float' = 16.0) -> None",
    "build": "(candidates: 'Iterable[Candidate | tuple[str, str]]') -> 'str'",
    "parse": "(value: 'str') -> 'list[Candidate]'",
    "parse_sizes": "(value: 'str', environment: 'Environment', *, "
    "auto_width: 'float | None' = None) -> 'float'",
    "select": "(srcset: 'str', environment: 'Environment', *, sizes: 'str' = '', "
    "src: 'str' = '', auto_width: 'float | None' = None) -> 'ImageSource | None'",
    "source_set": "(srcset: 'str', environment: 'Environment', *, sizes: 'str' = '', "
    "src: 'str' = '', auto_width: 'float | None' = None) -> 'list[ImageSource]'",
    "validate": "(srcset: 'str', sizes: 'str | None' = None) -> 'list[Issue]'",
}


@pytest.mark.parametrize("name", sorted(SIGNATURES_0_2_0))
def test_signatures_are_those_of_0_2_0(name: str) -> None:
    assert str(inspect.signature(getattr(srcset, name))) == SIGNATURES_0_2_0[name]


def test_value_types_keep_their_shape() -> None:
    assert ImageSource._fields == ("url", "density")
    assert Issue._fields == ("code", "message")
    assert issubclass(SrcsetError, ValueError)
    for cls in (Candidate, Environment):
        params = getattr(cls, "__dataclass_params__")  # noqa: B009
        assert params.frozen and params.eq and not params.order
    assert [f.name for f in dataclasses.fields(Candidate)] == ["url", "width", "density", "height"]
    fields = [f.name for f in dataclasses.fields(Environment)]
    assert fields == ["width", "height", "density", "font_size"]


def test_values_are_frozen_hashable_and_picklable() -> None:
    candidate = Candidate("a.png", 320, height=200)
    env = Environment(390, 844, 3)
    with pytest.raises(dataclasses.FrozenInstanceError):
        candidate.url = "b.png"  # type: ignore[misc]
    with pytest.raises(dataclasses.FrozenInstanceError):
        env.width = 1  # type: ignore[misc]
    assert len({candidate, Candidate("a.png", 320, height=200)}) == 1
    for value in (candidate, env, ImageSource("a", 2.0), Issue("empty", "m")):
        assert pickle.loads(pickle.dumps(value)) == value


def test_every_public_name_has_an_executable_example() -> None:
    for name in srcset.__all__:
        assert ">>>" in (getattr(srcset, name).__doc__ or ""), name
    assert ">>>" in (Candidate.descriptor.__doc__ or "")
    assert ">>>" in (srcset.__doc__ or "")
    attempted = 0
    for path in sorted(Path(srcset.__file__).parent.glob("*.py")):
        if path.stem == "__main__":
            continue
        module = importlib.import_module(
            "srcset" if path.stem == "__init__" else f"srcset.{path.stem}"
        )
        result = doctest.testmod(module)
        assert result.failed == 0, path.name
        attempted += result.attempted
    assert attempted >= 20


def _expected(block: str) -> list[str]:
    expected: list[str] = []
    for line, following in itertools.pairwise(["", *block.splitlines()]):
        if following.startswith("# ") and line.lstrip().startswith(("print(", "# ")):
            expected.append(following[2:])
    return expected


def test_guide_examples_run_and_print_their_comments() -> None:
    text = (ROOT / "GUIDE.md").read_text(encoding="utf-8")
    blocks = re.findall(r"```python\n(.*?)```", text, flags=re.DOTALL)
    assert len(blocks) >= 5
    for block in blocks:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            exec(compile(block, "GUIDE.md", "exec"), {"__name__": "guide"})
        assert out.getvalue().splitlines() == _expected(block), block
