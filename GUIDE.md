# srcset guide

The README shows the common calls. This guide covers the behaviour in detail: what each
function accepts, what it refuses, and where the library makes a choice the standard
leaves open. Every example below runs in the test suite and prints what its comments say.

## Parsing a srcset value

`parse(value)` follows the WHATWG "parse a srcset attribute" algorithm. A URL is a run of
characters up to ASCII whitespace, so a comma inside it, as in a data URI, never splits
the list; commas at the end of a URL are separators and are removed. Leading, repeated
and trailing commas are skipped. A candidate with no descriptor keeps `None` in all three
fields and stands for `1x`.

```python
from srcset import parse

print(parse("data:image/png;base64,iVBO,AAA 2x, b.png"))
# [Candidate(url='data:image/png;base64,iVBO,AAA', width=None, density=2.0, height=None), Candidate(url='b.png', width=None, density=None, height=None)]
print([c.url for c in parse(" ,a.png 1x,,b.png 2x,")])
# ['a.png', 'b.png']
```

Descriptors are read as browsers read them, and a candidate with any invalid descriptor
is dropped without an error:

- A width is one or more ASCII digits followed by a lower-case `w`, above zero.
- A density is an HTML floating-point number followed by a lower-case `x`: `.5x`, `1e1x`
  and `-0x` are valid, `1.x`, `+1x` and `1X` are not. A negative result drops the
  candidate; `0x` and `-0x` are kept as density `0.0`.
- The `h` descriptor is accepted only next to a width. It is reserved for future use, so
  `validate` reports it.
- Two descriptors of the same kind, or a width together with a density, drop the
  candidate. So does a parenthesised descriptor, which the standard reserves.

```python
from srcset import parse

print([c.url for c in parse("a.png 1x 2x, b.png 0x, c.png -0x, d.png 1e1x, e.png 1X")])
# ['b.png', 'c.png', 'd.png']
print([c.url for c in parse("a.png 100w 50h, b.png 50h, c.png (x 1x)")])
# ['a.png']
```

Widths and heights are exact integers of any length up to 100,000 significant digits.
Converting longer digit strings would cost more than linear time, so past that ceiling a
width or height counts as out of range and its candidate is dropped, much as browsers
drop a value that overflows their integers. `parse` never raises for a malformed value;
it raises `TypeError` only when the value is not a `str`.

## Building a srcset value

`build(candidates)` accepts `Candidate` values and `(url, descriptor)` pairs, and writes
`url descriptor` items joined by `", "`. Descriptor text in pairs is normalized. The
output always parses back to the same candidates, so `build` refuses anything that would
not: an empty URL, a URL with ASCII whitespace, a URL that starts or ends with a comma,
and descriptors a browser would drop. Those raise `SrcsetError`; an item that is neither
a `Candidate` nor a pair of strings raises `TypeError`, and so does a bare string.

```python
from srcset import SrcsetError, build

print(build([("a.png", "  320w  "), ("b.png", "1.50x")]))
# a.png 320w, b.png 1.5x
for bad in [("a.png", "100w 2x"), ("a b.png", "1x")]:
    try:
        build([bad])
    except SrcsetError as error:
        print(error)
# invalid descriptor: '100w 2x'
# candidate URL must not contain ASCII whitespace: 'a b.png'
```

`Candidate` validates itself: `width` and `height` must be `int` values above zero (not
`bool`), `density` a finite number not below zero, `height` needs `width`, and `density`
excludes both. Its `descriptor` property gives the text, `""` when there is none.

## Resolving sizes

`parse_sizes(value, environment, *, auto_width=None)` returns the layout width in CSS
pixels. Entries are tried in order and the first one with a valid size and a true media
condition wins; when none applies the result is `environment.width`, which is `100vw`.

`Environment(width, height=None, density=1.0, font_size=16.0)` describes the viewport in
CSS pixels, the device pixel ratio, and the root font size used by `em` and `rem`. All
values must be finite; `width` and `height` may be zero, `density` and `font_size` must be
above zero. When `height` is `None`, conditions and units that need it are unknown.

```python
from srcset import Environment, parse_sizes

laptop = Environment(width=1024, height=768, density=2)
print(parse_sizes("(min-width: 1024px) 50vw, 100vw", laptop))
# 512.0
print(parse_sizes("(width >= 600px) and (orientation: landscape) 400px, 100vw", laptop))
# 400.0
print(parse_sizes("min(100vw, 600px)", laptop), parse_sizes("calc(100vw - 2rem)", laptop))
# 600.0 992.0
print(parse_sizes("(prefers-color-scheme: dark) 10px, 20px", laptop))
# 20.0
print(parse_sizes("-10px, 30px", laptop), parse_sizes("calc(10px - 50px)", laptop))
# 30.0 0.0
print(parse_sizes("(min-height: 100px) 5px, 7px", Environment(width=1024)))
# 7.0
```

Media features other than `width`, `height`, `aspect-ratio`, `orientation` and
`resolution` evaluate to unknown, so their entry is skipped. So does a supported feature
with a value of the wrong type, such as `(min-width: 600)` without a unit, or a math
function as a `resolution` value. A negative literal length is invalid, while a negative
math result is clamped to zero, as CSS does for lengths that cannot be negative. A result
that is infinite or not a number makes the entry invalid; inside a calculation an infinity
is kept, so `calc(1px / calc(infinity) + 5px)` is a valid 5 pixels. Container units such
as `cqw` fall back to the small viewport units, because no container applies to `sizes`.
The trigonometric functions and angle units are not supported; an entry using them is
skipped.

`auto` stands for `auto_width` only when the value is `auto` or starts with `auto,` (ASCII
case-insensitive) and `auto_width` is given; it must then be a finite number not below
zero. Otherwise `auto` is skipped and the next entry applies, and `auto_width` is not
looked at. Work grows linearly with the length of the value; the CSS reader costs a few
microseconds per character, so a megabyte of `sizes` takes seconds.

```python
from srcset import Environment, parse_sizes

laptop = Environment(width=1024, height=768, density=2)
print(parse_sizes("auto, 50vw", laptop), parse_sizes("auto, 50vw", laptop, auto_width=320))
# 512.0 320.0
```

### Known limitations

The CSS math functions follow CSS Values 4, including infinities, NaN and signed zeros,
for the cases the tests pin. Unusual combinations of these special values inside nested
math functions are not exhaustively checked against the specification; they have no
practical use in a `sizes` attribute. Trigonometric functions and angle units are not
supported, and font-relative units other than `em` and `rem` use fixed ratios.

## Source sets and selection

`source_set(srcset, environment, *, sizes="", src="", auto_width=None)` gives every
candidate as an `ImageSource(url, density)`. A width candidate gets `width / size`, where
the size comes from `parse_sizes`; a bare candidate is `1x`. `src` joins as `1x` when no
candidate has a `1x` descriptor and none has a width. Later entries with a density that
is already present are removed, which is why `src` loses to a bare candidate.

```python
from srcset import Environment, source_set

laptop = Environment(width=1024, height=768, density=2)
print(source_set("a.png 1x, b.png 1x, c.png", laptop))
# [ImageSource(url='a.png', density=1.0)]
print(source_set("a.png 2x", laptop, src="f.png"))
# [ImageSource(url='a.png', density=2.0), ImageSource(url='f.png', density=1.0)]
print(source_set("a.png 400w", laptop, src="f.png"))
# [ImageSource(url='a.png', density=0.390625)]
```

`select` takes the same arguments and returns one `ImageSource`, or `None` when the
source set is empty. The standard lets browsers choose freely; `select` returns the
lowest density that is at least `environment.density`, and the highest density when none
reaches it. A width candidate with a size of zero gets an infinite density.

```python
from srcset import Environment, select

laptop = Environment(width=1024, height=768, density=2)
print(select("a.png 1x, b.png 1.5x", laptop))
# ImageSource(url='b.png', density=1.5)
print(select("a.png 480w, b.png 1080w", laptop, sizes="50vw"))
# ImageSource(url='b.png', density=2.109375)
print(select("", laptop))
# None
```

## Validation

`validate(srcset, sizes=None)` reports what the standard asks authors not to write, as
`Issue(code, message)` values. `sizes=None` means the attribute is absent, so width
descriptors are reported as `missing-sizes`. The codes are stable: `empty`,
`extra-comma`, `invalid-descriptor`, `duplicate-width`, `duplicate-density`,
`zero-density`, `height-descriptor`, `mixed-descriptors`, `sizes-without-width`,
`missing-sizes` and `invalid-sizes`. Messages are for people and may be reworded; quoted
input in them is cut to 80 characters.

`invalid-sizes` covers entries that do not parse, a supported media feature with a value
of the wrong type, an infinite value or a `min-`/`max-` prefix it does not take (a
degenerate ratio such as `1/0` is accepted), and sizes that are infinite
or not a number when evaluated for a 1000 by 1000 pixel viewport (a value that divides
by a viewport-dependent zero is only caught at that size). As browsers do, a math result
below zero is accepted and clamped rather than reported.

```python
from srcset import validate

for issue in validate("a.png 400w, b.png 2x,"):
    print(issue.code)
# extra-comma
# mixed-descriptors
# missing-sizes
print(validate("a.png 400w", sizes="(min-width: 600px) 50vw"))
# [Issue(code='invalid-sizes', message='sizes entry 1: the last entry takes no condition')]
```

## Errors

- `TypeError`: an argument of the wrong type, such as `bytes` for a value, a `bool`
  width, or a non-`Environment` environment.
- `SrcsetError`, a subclass of `ValueError`: a value of the right type that is out of
  range, or a candidate that `build` cannot write so that it reads back the same.

`parse`, `parse_sizes`, `source_set`, `select` and `validate` never raise for malformed
attribute text; they behave as browsers do with it.

## Command line

`srcset parse VALUE` prints the candidates as JSON; a width or height of more than 400
digits is written as a string of digits, so every JSON reader can take it. `srcset select
VALUE` prints the URL a browser would fetch, with `--sizes`, `--src`, `--width` (1280 by
default), `--height`, `--dpr` and `--json` (the density is `null` when it is infinite); it
exits 1 when there is no candidate and 2 for an invalid environment. `srcset check VALUE
[--sizes SIZES]` prints one `code: message` line per issue and exits 1 when there is any.
`python -m srcset` is the same program. Usage errors exit 2 with a short message;
an argument quoted in it is cut to 80 characters.

## Upgrade from 0.2.0

Code written for 0.2.0 runs unchanged: the names, signatures, defaults, error types and
issue codes are the same. The one behaviour change concerns widths and heights longer
than 100,000 significant digits, which 0.2.0 converted at a cost that grows faster than
the input. They are now out of range: `parse` drops the candidate, `validate` reports
`invalid-descriptor`, and `build` and `Candidate` raise `SrcsetError`.
