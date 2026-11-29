"""Seeded property tests and a hand-written reference parser.

The reference parser below is written in this file from the WHATWG prose, as a
straight state machine that shares no code with the library. It is a second reading
of the standard, not an external fixture.
"""

from __future__ import annotations

import math
import random
import re

from srcset import Candidate, Environment, build, parse, parse_sizes, select, source_set, validate

WS = "\t\n\x0c\r "
_INT = re.compile(r"[0-9]+\Z")
_FLOAT = re.compile(r"-?([0-9]+(\.[0-9]+)?|\.[0-9]+)([eE][-+]?[0-9]+)?\Z")


def reference(value: str) -> list[tuple[str, int | None, float | None, int | None]]:
    pos = 0
    out: list[tuple[str, int | None, float | None, int | None]] = []
    while True:
        while pos < len(value) and value[pos] in WS + ",":
            pos += 1
        if pos >= len(value):
            return out
        start = pos
        while pos < len(value) and value[pos] not in WS:
            pos += 1
        url, descriptors = value[start:pos], []
        if url.endswith(","):
            url = url.rstrip(",")
        else:
            while pos < len(value) and value[pos] in WS:
                pos += 1
            current, state = "", "descriptor"
            while True:
                c = value[pos] if pos < len(value) else None
                if state == "descriptor":
                    if c is not None and c in WS:
                        if current:
                            descriptors.append(current)
                        current, state = "", "after"
                    elif c == "," or c is None:
                        pos += c is not None
                        if current:
                            descriptors.append(current)
                        break
                    else:
                        current += c
                        state = "parens" if c == "(" else state
                elif state == "parens":
                    if c is None:
                        descriptors.append(current)
                        break
                    current += c
                    state = "descriptor" if c == ")" else state
                else:
                    if c is None:
                        break
                    if c not in WS:
                        state = "descriptor"
                        continue
                pos += 1
        found = _descriptors(descriptors)
        if url and found is not None:
            out.append((url, *found))


def _descriptors(items: list[str]) -> tuple[int | None, float | None, int | None] | None:
    error, w, x, h = False, None, None, None
    for item in items:
        head, last = item[:-1], item[-1]
        if last == "w" and _INT.match(head):
            error |= w is not None or x is not None or int(head) == 0
            w = int(head) if int(head) else w
        elif last == "x" and _FLOAT.match(head):
            error |= w is not None or x is not None or h is not None or float(head) < 0
            x = float(head) if float(head) >= 0 else x
        elif last == "h" and _INT.match(head):
            error |= h is not None or x is not None or int(head) == 0
            h = int(head) if int(head) else h
        else:
            error = True
    if h is not None and w is None:
        error = True
    return None if error else (w, x, h)


ALPHABET = [
    *list("ab,, ,\t\n\x0c\r()0123456789.-+eEwxhW"),
    "data:,",
    "1x",
    "2.5x",
    "100w",
    "50h",
    "0663",
    "00b2",
]


def _random_srcset(rng: random.Random) -> str:
    return "".join(rng.choice(ALPHABET) for _ in range(rng.randint(0, 40)))


def test_parse_agrees_with_the_reference_on_random_input() -> None:
    rng = random.Random(20261128)
    for _ in range(20_000):
        text = _random_srcset(rng)
        got = [(c.url, c.width, c.density, c.height) for c in parse(text)]
        assert got == reference(text), repr(text)


def test_build_round_trips_what_parse_keeps() -> None:
    rng = random.Random(7)
    for _ in range(5_000):
        kept = parse(_random_srcset(rng))
        assert parse(build(kept)) == kept


def test_random_candidates_round_trip() -> None:
    rng = random.Random(11)
    for _ in range(3_000):
        items = []
        for _ in range(rng.randint(1, 6)):
            url = "".join(rng.choice("ab/.:;,%(") for _ in range(rng.randint(1, 8))).strip(",")
            url = url or "u"
            kind = rng.randrange(4)
            if kind == 0:
                items.append(Candidate(url))
            elif kind == 1:
                items.append(Candidate(url, density=rng.choice([0, 0.5, 1, 1.5, 3, 1e-7, 1e300])))
            elif kind == 2:
                items.append(Candidate(url, rng.randint(1, 10**30)))
            else:
                items.append(Candidate(url, rng.randint(1, 5000), height=rng.randint(1, 5000)))
        assert parse(build(items)) == items


SIZES_ALPHABET = [
    "(",
    ")",
    ",",
    " ",
    "min-width:",
    "max-width:",
    "width",
    "<",
    ">=",
    "=",
    "and",
    "or",
    "not",
    "calc(",
    "min(",
    "max(",
    "clamp(",
    "+",
    "-",
    "*",
    "/",
    "1",
    "0",
    "100",
    ".5",
    "px",
    "vw",
    "em",
    "rem",
    "vh",
    "%",
    "auto",
    "/*",
    "*/",
    "\\",
    "e",
    "pi",
    "infinity",
    "٣px",
    "1²",
    "orientation:",
    "landscape",
    "resolution:",
    "2dppx",
    "aspect-ratio:",
    "16/9",
]


def test_sizes_selection_and_validation_never_crash() -> None:
    rng = random.Random(3)
    envs = [Environment(390, 844, 3), Environment(1280), Environment(0, 0, 0.5, 1)]
    for _ in range(6_000):
        sizes = "".join(rng.choice(SIZES_ALPHABET) for _ in range(rng.randint(0, 25)))
        srcset = _random_srcset(rng)
        env = rng.choice(envs)
        width = parse_sizes(sizes, env, auto_width=rng.choice([None, 0, 300.5]))
        assert math.isfinite(width) and width >= 0
        sources = source_set(srcset, env, sizes=sizes, src=rng.choice(["", "f.png"]))
        assert len({s.density for s in sources}) == len(sources)
        chosen = select(srcset, env, sizes=sizes)
        assert chosen is None or chosen in source_set(srcset, env, sizes=sizes)
        for issue in validate(srcset, rng.choice([None, sizes])):
            assert issue.code and issue.message
