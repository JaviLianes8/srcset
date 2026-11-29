# srcset 1.0.0 certification report

Progress:
- [x] Release branch created from main `cbfefc3`; no earlier release branch
- [x] PyPI 0.2.0 identified; three pinned references fetched and verified
- [x] Stable API review, executable examples and strict typing
- [x] README, GUIDE, dated CHANGELOG and production metadata
- [x] Final complete suite: 839 passed, no skips (wheel and upgrade e2e enabled)
- [x] Installed wheel, CLI, PyPI upgrade and distribution inspection
- [x] Every available supported interpreter
- [x] Mutation round of at least ten deliberate defects
- [x] Final four gates
- [x] Five independent QA lenses (item 19)
- [x] Independent reviewer (item 16)
- [x] PR #3 from `release/1.0.0` to `main`, trace guard CLEAN, final gates on a fresh clone
- [ ] Merge and publication (maintainer)

## API review

The eleven names in `__all__` keep the names, signatures, defaults, error types and
issue codes of the published 0.2.0. `tests/test_cert_contract.py` pins every signature
as read from the released 0.2.0 wheel, the dataclass and named tuple shapes, freezing,
hashing and pickling. The 0.2.0 test suite from the PyPI sdist passes against 1.0.0,
except two tests that read 0.2.0's own source tree and version string. Pickles cross
between the two versions in both directions.

Public classes now report `srcset` as their module. Every public name, the
`Candidate.descriptor` property and the package docstring carry runnable examples;
the module doctests run in the suite. `mypy --strict src tests` passes and an external
strict consumer of the installed wheel passes with no `Any` from the public API.

Behaviour changes from 0.2.0, all listed in CHANGELOG.md:

- Widths and heights over 100,000 significant digits are out of range (exact
  conversion of longer values costs more than linear time).
- The repr of very long widths no longer raises; wrong `build` items are reported
  by type; `auto_width` overflow raises `SrcsetError`; CLI usage errors are short;
  `select --json` writes `null` for an infinite density.
- `validate` reports wrong-type values of supported media features; container query
  units resolve to the small viewport units.
- CSS math corrections: NaN in any argument position, negative `round` steps,
  infinities inside nested calculations and signed zeros follow CSS Values 4.
- `Candidate` and `Environment` store plain `int` and `float` values.

## Ground truth

Fetched again during this preparation on 2026-11-28 by `scripts/fetch_upstream.py`;
all three downloads matched the pinned size and SHA-256 in `tests/upstream/MANIFEST.json`
(commit `d80fedd035bb0b03e1226efb30eebec73914d1c0` of web-platform-tests, BSD-3-Clause).
The files are not committed or shipped; their tests skip when they are absent.

- https://raw.githubusercontent.com/web-platform-tests/wpt/d80fedd035bb0b03e1226efb30eebec73914d1c0/html/semantics/embedded-content/the-img-element/srcset/parse-a-srcset-attribute.html
- https://raw.githubusercontent.com/web-platform-tests/wpt/d80fedd035bb0b03e1226efb30eebec73914d1c0/html/semantics/embedded-content/the-img-element/srcset/select-an-image-source.html
- https://raw.githubusercontent.com/web-platform-tests/wpt/d80fedd035bb0b03e1226efb30eebec73914d1c0/html/semantics/embedded-content/the-img-element/sizes/support/sizes-iframed.sub.html

Independent checks: lens b fetched the WHATWG images section, CSS Values 4 and Media
Queries 4, extracted every web-platform-tests case with its own code at the pinned
commit and at master `7171919f` (236/236 srcset parsing, 179/179 sizes, 13/13
duplicate selection, 161/161 master selection cases), and compared `parse_sizes`
with headless Chromium 159 on 670 values (630 agree; every gap is a documented
choice, a measurement limit, or Chromium lacking a CSS Values 4 feature).
`tests/test_properties.py` holds a second, hand-written reading of the srcset
algorithm that shares no code with the library and agrees on 20,000 seeded inputs.
Other vectors in the suite are hand-written and labelled as such.

## Scorecard

| Item | Result | Evidence |
| --- | --- | --- |
| 1 | PASS | 0.2.0 signatures pinned from the released wheel; 0.2.0 suite passes; changes in CHANGELOG |
| 2 | PASS | `__all__` equals the public namespace; no private imports in docs or examples |
| 3 | PASS | Examples on every public name; doctests, README and GUIDE examples executed |
| 4 | PASS | `mypy --strict src tests`; installed-wheel strict consumer; `py.typed` shipped |
| 5 | PASS | `TypeError`/`SrcsetError` documented; messages cut input to 80 characters; CLI bounded |
| 6 | PASS | 839 tests cover every exported name, failure paths, CLI and metadata |
| 7 | PASS | Three hash-verified fetched references; independent WPT extraction and Chromium oracle |
| 8 | PASS | Wheel e2e, PyPI 0.2.0 upgrade in place, both CLI launchers, strict consumer |
| 9 | PASS | Seeded properties, reference parser, twelve linear scaling shapes, lens c fuzzing |
| 10 | PASS | CPython 3.10 to 3.14 and free-threaded 3.14t |
| 11 | PASS | `twine check --strict`; absolute links; problem, why with checked facts, install, links |
| 12 | PASS | `[1.0.0] - 2026-11-28` with Stable, Added, Changed and Fixed sections |
| 13 | PASS | 1.0.0, Production/Stable, 3.10 to 3.14, MIT, Homepage/Source/Issues/Changelog, no deps |
| 14 | PASS | Wheel and sdist contents asserted in the e2e test; LICENSE in both; no third-party files |
| 15 | PASS | Each of the four gates exits 0 |
| 16 | PASS | Independent reviewer (see below) |
| 17 | PASS | PR #3 from `release/1.0.0`, trace guard CLEAN; merge and publication by the maintainer |
| 18 | PASS | 27 isolated mutations: 26 detected, 1 equivalent (table below) |
| 19 | PASS | Lenses a to d PASS; lens e closed as described below |

## Packaging and end-to-end checks

`tests/test_e2e_wheel.py` builds both distributions, asserts their contents and drives
the installed package and CLI from an empty folder. `tests/test_e2e_upgrade.py` installs
the actual PyPI 0.2.0 (https://pypi.org/pypi/srcset/json, uploaded 2026-10-22), runs a
consumer written for 0.2.0, upgrades in place to the built wheel, runs it again, checks
it with `mypy --strict` and drives the CLI. Lens d repeated this independently on all
five interpreters, installed from the sdist and ran its tests against the installed
copy. The sdist lists its contents explicitly: source, tests, the manifest only, scripts,
the Markdown documents, LICENSE and pyproject. A build hook drops Hatchling's forced
VCS files.

## Interpreter matrix

Isolated CPython builds on the laptop; the wheel was installed into a fresh venv for
each and the suite ran from a copy of the tests with `python -I`, the package imported
from site-packages. The two opt-in e2e tests are skipped there and ran in the gates.

| Interpreter | Result |
| --- | --- |
| CPython 3.10.22 | all passed, 2 e2e skipped |
| CPython 3.11.18 | all passed, 2 e2e skipped |
| CPython 3.12.16 | all passed, 2 e2e skipped |
| CPython 3.13.18 | all passed, 2 e2e skipped |
| CPython 3.14.10 | all passed, 2 e2e skipped |
| CPython 3.14.2t (free-threaded, this PC) | 835 passed, 2 e2e skipped, 2 typing tests not run (no mypy) |

## Robustness and mutation round

Seeded property tests cover parsing against the reference reading, build round trips,
and sizes, selection and validation on random CSS. Twelve adversarial shapes (many
candidates, long URLs, many commas, unclosed parentheses, long widths, many sizes,
comments, long calc sums, open blocks, long identifiers, escapes) must grow linearly
from 2,000 to 32,000 units. Lens c fuzzed every entry point (about 630,000 cases on
five interpreters), measured 24 shapes at three sizes, swept the CLI over seven console
encodings and ran 96,000 threaded calls on free-threaded 3.14 without a mismatch.

Each mutation was applied alone to a copy of the final library and the full suite ran
with stop-on-first-failure on the laptop. Baseline and restored suites pass.

| # | Deliberate defect | Test that caught it |
| --- | --- | --- |
| 1 | digit ceiling one lower (`_numbers.py`) | `test_cert_errors.py::test_widths_keep_exact_values_up_to_the_digit_ceiling` |
| 2 | ceiling compared with `>=` (`_numbers.py`) | `test_cert_errors.py::test_widths_keep_exact_values_up_to_the_digit_ceiling` |
| 3 | density after height not refused (`_descriptors.py`) | equivalent: a height needs a width, which already refuses the density |
| 4 | `0x` dropped (`_descriptors.py`) | `test_build.py::test_parse_reads_back_whatever_build_writes` |
| 5 | height without width kept (`_descriptors.py`) | `test_cert_contract.py::test_guide_examples_run_and_print_their_comments` |
| 6 | negative densities not parsed (`_numbers.py`) | `test_cert_contract.py::test_guide_examples_run_and_print_their_comments` |
| 7 | trailing comma count fixed at one (`_scan.py`) | `test_qa_math_contracts.py::test_extra_comma_message_quotes_the_url` |
| 8 | exact density not covering (`_select.py`) | `test_cert_errors.py::test_select_returns_a_member_of_the_source_set` |
| 9 | `src` joins next to widths (`_select.py`) | `test_cert_contract.py::test_guide_examples_run_and_print_their_comments` |
| 10 | fallback picks the lowest density (`_select.py`) | `test_cert_contract.py::test_guide_examples_run_and_print_their_comments` |
| 11 | width ratio inverted (`_select.py`) | `test_cert_contract.py::test_every_public_name_has_an_executable_example` |
| 12 | fallback is half the viewport (`_sizes.py`) | `test_cert_contract.py::test_guide_examples_run_and_print_their_comments` |
| 13 | zero literal size refused (`_sizes.py`) | `test_select.py::test_zero_size_gives_infinite_density` |
| 14 | negative math result not clamped (`_sizes.py`) | `test_cert_contract.py::test_guide_examples_run_and_print_their_comments` |
| 15 | `auto,` prefix not recognised (`_sizes.py`) | `test_cert_contract.py::test_every_public_name_has_an_executable_example` |
| 16 | `missing-sizes` inverted (`_validate.py`) | `test_cert_contract.py::test_every_public_name_has_an_executable_example` |
| 17 | duplicates need three (`_validate.py`) | `test_cert_contract.py::test_every_public_name_has_an_executable_example` |
| 18 | ceiling value itself accepted (`_model.py`) | `test_cert_errors.py::test_widths_past_the_digit_ceiling_are_out_of_range` |
| 19 | URL ending in a comma built (`_build.py`) | `test_build.py::test_build_rejects_urls_the_parser_would_split[a.png,]` |
| 20 | `check` always exits 0 (`_cli.py`) | `test_cli.py::test_check_reports_issues_and_exit_status` |
| 21 | negative environment values accepted (`_model.py`) | `test_cert_errors.py::test_out_of_range_values_raise_srcset_error` |
| 22 | `min-`/`max-` swapped (`_media_features.py`) | `test_cert_contract.py::test_every_public_name_has_an_executable_example` |
| 23 | `vmin`/`vmax` swapped (`_calc.py`) | `test_qa_grammar_tables.py::test_unit_factors` |
| 24 | leading zeros count toward the ceiling (`_numbers.py`) | `test_cert_errors.py::test_widths_keep_exact_values_up_to_the_digit_ceiling` |
| 25 | `and` checks unknown before false (`_media.py`) | `test_qa_regressions.py::test_three_valued_logic_and_clamp_precedence` |
| 26 | `clamp` lets MAX win over MIN (`_math_functions.py`) | `test_qa_regressions.py::test_three_valued_logic_and_clamp_precedence` |
| 27 | second `auto` entry accepted (`_validate.py`) | `test_qa_regressions.py::test_auto_is_only_allowed_as_the_first_entry` |

A systematic sweep of 1,067 single-point operator, constant and boolean mutants found
45 that the suite did not kill; probing showed three real gaps, which are now pinned,
and the rest equivalent. Lens e added its own mutants over 24 rounds (see below).

## Final gates

On CPython 3.14.6 (laptop), each command exited 0: `ruff format --check .`, `ruff check .`,
`mypy --strict src` and `pytest`; `mypy --strict src tests` also passed. With
`SRCSET_E2E=1` and the verified upstream files the suite passed 839 tests, no skips.

## QA lenses (item 19)

Five independent lenses each ran their own checks and reported back only to the
orchestrator. Every finding was fixed with a regression test, or documented.

| Lens | Rounds | Final verdict | Findings fixed |
| --- | --- | --- | --- |
| a. API and docs | 2 | PASS | long-width repr, `auto_width` overflow, JSON null, units list, package module |
| b. Correctness and ground truth | 3 | PASS | wrong-type feature values in `validate`, container units, degenerate ratios |
| c. Adversarial and robustness | 2 | PASS | bounded CLI usage errors, int and float subclasses stored as plain values |
| d. Packaging and real e2e | 1 | PASS | changelog wording for the `build` message |
| e. Contract strength | 24 | closed | 91 surviving mutants turned into contracts; 7 CSS math defects fixed |

Lens e designed over 500 fresh mutants in 24 rounds, each round aimed at paths the
earlier ones had not touched; round 20 had no survivor. Every finding that
affects real `srcset` or `sizes` use was fixed and pinned. Its last rounds probed the
IEEE special values (NaN, infinities, signed zeros) inside nested CSS math functions;
those findings were fixed as far as round 24 and, by the maintainer's direction, the
remaining combinations are documented as known limitations in GUIDE.md rather than
pursued, since they have no practical use in a `sizes` attribute. Lens reports are in
`D:/pylib-scratch/srcset-cert/lens-{a,b,c,d,e}-r*`.

## Independent reviewer (item 16)

Round 1 at `8124117`. Verdict PASS, no change required before 1.0.0. The reviewer ran
the gates, the suite with `SRCSET_E2E=1` and the verified references (839 passed, no
skips), doctests, both builds with `twine check --strict`, a PyPI 0.2.0 upgrade in a
throwaway venv with `pip check`, the CLI by subprocess, CPython 3.10 and 3.12 from the
laptop set, a 0.2.0 versus 1.0.0 API dump (identical apart from the module name) and a
30,000-input behaviour diff whose every difference is a CHANGELOG item, hostile inputs
of 1 to 10 MB, and 14 mutants of its own (13 caught, 1 equivalent). Its notes: record
the matrix, mutation table and lens verdicts here (done above); some lens rounds left
logs rather than report files, so their verdicts are quoted from their reports to the
orchestrator; one README line over 100 characters (rewrapped); one lens e signed-zero
mutant has no observable effect and falls under the documented limitation.

| Item | Result |
| --- | --- |
| 1 to 9, 11 to 16 | PASS |
| 10 | PASS (full matrix recorded above) |
| 17 | PENDING at review time (PR and guard) |
| 18, 19 | PASS on evidence, now recorded |

## Fresh clone

A fresh clone of `release/1.0.0` on the laptop (CPython 3.14.6) installed the
development extras, fetched and verified the references, and passed each gate on its
own: `ruff format --check .`, `ruff check .`, `mypy --strict src`, `mypy --strict src tests`
and `pytest` with `SRCSET_E2E=1`, 839 passed, no skips.

## Remaining stages

Merge of PR #3 and publication to PyPI are left to the maintainer, as in the earlier
certifications.
