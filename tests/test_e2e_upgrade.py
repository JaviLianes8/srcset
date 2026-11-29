"""Upgrade the published 0.2.0 in place to the wheel built here and keep consumers working.

Needs the network and the build backend, so it runs only with SRCSET_E2E=1.
"""

from __future__ import annotations

import os
import subprocess
import sys
import venv
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

pytestmark = pytest.mark.skipif(
    os.environ.get("SRCSET_E2E") != "1", reason="set SRCSET_E2E=1 to build and install"
)

# Written against the 0.2.0 API only; it must pass before and after the upgrade.
CONSUMER = """
from __future__ import annotations

import sys

import srcset
from srcset import Candidate, Environment, ImageSource, Issue, SrcsetError, build, parse
from srcset import parse_sizes, select, source_set, validate

env = Environment(width=390, height=844, density=3)
items: list[Candidate] = parse("a.png 1x, b.png 100w 50h, c.png 1.x")
assert items == [Candidate("a.png", density=1), Candidate("b.png", 100, height=50)]
assert build(items) == "a.png 1x, b.png 100w 50h"
assert build([("x.png", " 2x ")]) == "x.png 2x"
size: float = parse_sizes("(min-width: 1024px) 33vw, calc(100vw - 2rem)", env)
assert size == 358.0
chosen: ImageSource | None = select("s 480w, m 960w, l 1440w", env, sizes="358px")
assert chosen is not None and chosen.url == "l"
assert source_set("a 1x, b 1x", env, src="f") == [ImageSource("a", 1.0)]
issues: list[Issue] = validate("a 400w", sizes=None)
assert [issue.code for issue in issues] == ["missing-sizes"]
try:
    build([("a b", "1x")])
except SrcsetError as error:
    assert isinstance(error, ValueError)
else:
    raise AssertionError("build accepted whitespace")
print(srcset.__version__, sys.version_info >= (3, 10))
"""


def _run(*cmd: str | Path, cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run([str(c) for c in cmd], cwd=cwd, capture_output=True, text=True)


def test_upgrade_from_the_published_release(tmp_path: Path) -> None:
    dist = tmp_path / "dist"
    built = _run(sys.executable, "-m", "build", "--wheel", "--outdir", dist, ROOT, cwd=ROOT)
    assert built.returncode == 0, built.stderr
    (wheel,) = dist.glob("srcset-*.whl")
    env_dir = tmp_path / "venv"
    venv.create(env_dir, with_pip=True)
    bindir = env_dir / ("Scripts" if sys.platform == "win32" else "bin")
    python = bindir / "python"
    work = tmp_path / "work"
    work.mkdir()
    (work / "consumer.py").write_text(CONSUMER, encoding="utf-8")

    old = _run(python, "-m", "pip", "install", "-q", "srcset==0.2.0", "mypy", cwd=work)
    assert old.returncode == 0, old.stderr
    before = _run(python, "-I", "consumer.py", cwd=work)
    assert (before.returncode, before.stdout.split()) == (0, ["0.2.0", "True"]), before.stderr

    new = _run(python, "-m", "pip", "install", "-q", "--upgrade", wheel, cwd=work)
    assert new.returncode == 0, new.stderr
    after = _run(python, "-I", "consumer.py", cwd=work)
    assert (after.returncode, after.stdout.split()) == (0, ["1.0.0", "True"]), after.stderr
    typed = _run(python, "-m", "mypy", "--strict", "--no-incremental", "consumer.py", cwd=work)
    assert typed.returncode == 0, typed.stdout
    parsed = _run(bindir / "srcset", "parse", "a.png 100w 50h, b.png 2x", cwd=work)
    assert parsed.returncode == 0
    assert parsed.stdout.strip() == (
        '[{"url": "a.png", "width": 100, "density": null, "height": 50}, '
        '{"url": "b.png", "width": null, "density": 2.0, "height": null}]'
    )
    bad = _run(bindir / "srcset", "select", "a 1x", "--dpr", "0", cwd=work)
    assert bad.returncode == 2 and "density" in bad.stderr
