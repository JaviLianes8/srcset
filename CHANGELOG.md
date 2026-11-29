# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.0.0] - 2026-11-28

### Stable

The public API is stable from this release and follows Semantic Versioning: `parse`,
`build`, `parse_sizes`, `source_set`, `select`, `validate`, `Candidate`, `Environment`,
`ImageSource`, `Issue` and `SrcsetError`, with the signatures, defaults, error types and
issue codes of 0.2.0. Code written for 0.2.0 runs unchanged.

### Added

- Runnable examples in the docstring of every public name, checked by the tests.
- `GUIDE.md`: the behaviour in detail, edge cases, errors and the upgrade from 0.2.0.
- Tests: pinned 0.2.0 signatures, seeded property tests and input scaling checks, and an
  installed-wheel test that upgrades the published 0.2.0 in place.

### Changed

- Widths and heights longer than 100,000 significant digits are out of range: `parse`
  drops the candidate, `validate` reports `invalid-descriptor`, and `build` and
  `Candidate` raise `SrcsetError`. Converting such values cost more than linear time, so a
  hostile attribute could stall the caller. Shorter values stay exact.
- Public classes report `srcset` as their module, so tracebacks and pickles name
  `srcset.Candidate` rather than a private module. Pickles from 0.2.0 still load.
- Development status is Production/Stable. The source distribution lists its contents
  explicitly and leaves out repository-only files.

### Fixed

- The repr of a `Candidate` with a width or height of more than 4,300 digits no longer
  raises `ValueError`, and `build` reports a wrong item with `TypeError` whatever its size;
  the message now names the item's type instead of repeating its value.
- `auto_width` too large for a float raises `SrcsetError`, as `Environment` does, instead
  of `OverflowError`.
- `validate` reports a supported media feature with a value of the wrong type, such as
  `(min-width: 600)` or `(orientation: sideways)`, and a `min-`/`max-` prefix on a
  feature that takes none, as `invalid-sizes`. Media Queries 4 makes these unknown, and
  `parse_sizes` already never matched them.
- Container query units (`cqw`, `cqh`, `cqi`, `cqb`, `cqmin`, `cqmax`) resolve to the
  small viewport units instead of making the entry invalid, as in browsers.
- Command line usage errors cut the quoted argument to 80 characters instead of
  repeating it in full.
- `Candidate` and `Environment` store plain `int` and `float` values, so a subclass
  with its own comparisons or conversions cannot slip a negative width through or raise
  its own exception.
- A NaN argument to any math function makes the size invalid, in any position. Before,
  `min`, `max`, `clamp` and `hypot` only noticed it first, and `sign()` and `pow()` could
  turn it into a number.
- Infinities pass through nested math functions, as CSS Values 4 says: only an infinite or
  NaN result at the top level makes the size invalid. `round()`, `mod()` and `rem()` with
  an infinite or zero step, `pow()` and `log()` of zero, `pow()` and `exp()` overflows,
  and negative zero in sums follow the specification.
- `round()` with a negative step rounds in the direction its strategy names; the sign of
  the step no longer flips `up` and `down`.
- `srcset select --json` writes `null` for an infinite density instead of `Infinity`,
  which is not JSON.

## [0.2.0] - 2026-10-22

### Added

- `parse_sizes` reads a sizes attribute with the WHATWG algorithm on top of a CSS tokenizer:
  absolute, font and viewport lengths, the CSS math functions, and media
  conditions with `not`, `and`, `or`, range syntax and three-valued logic. `auto` resolves
  to a width the caller passes when the value starts with it.
- `source_set` and `select` build and normalize the source set (with the `src` fallback)
  and pick the image a browser fetches for an `Environment` (viewport, pixel ratio, font
  size).
- `validate` lists authoring errors with stable codes.
- The `srcset` command (`parse`, `select`, `check`) and `python -m srcset`.
- Tests against the web-platform-tests srcset and sizes cases, fetched locally by
  `scripts/fetch_upstream.py`, plus executed README examples, a typing check and an
  installed-wheel test.

### Changed

- `Candidate` is a frozen, validated value with `url`, `width`, `density` and `height`;
  its `descriptor` property gives the text. It replaces the `(url, descriptor)` tuple.
- `build` also accepts `Candidate` values, normalizes descriptor text and refuses a URL
  that starts with a comma.

### Fixed

- Numbers follow the HTML microsyntaxes: `1.x` is no longer accepted, `0x` and `-0x` are
  kept, and only ASCII digits count.
- `100w 50h` is a valid candidate: the `h` descriptor is accepted next to a width.
- Widths of any length parse exactly, past the interpreter's digit limit.

## [0.1.0]

- `parse` reads a srcset attribute into a list of `Candidate` values, following the
  WHATWG splitting algorithm so URLs that contain commas stay intact.
- `build` serialises candidates back into a srcset value and rejects anything that
  cannot round-trip (empty URLs, whitespace in a URL, a trailing comma, bad descriptors).
- `Candidate` named tuple and `SrcsetError` are part of the public surface.
