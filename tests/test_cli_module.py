"""`python -m srcset` passes the exit status through (fast, no build needed)."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "PYTHONPATH": str(SRC)}
    return subprocess.run(
        [sys.executable, "-m", "srcset", *args], capture_output=True, text=True, env=env
    )


def test_module_exit_status_is_the_command_status() -> None:
    assert _run("check", "a.png 1x, b.png 1x").returncode == 1
    assert _run("check", "a.png 1x").returncode == 0
    assert _run("select", "").returncode == 1
    assert _run("select", "a 1x", "--dpr", "0").returncode == 2
    assert _run("bogus").returncode == 2
