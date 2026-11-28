"""Parse, build, check and resolve the HTML srcset and sizes attributes like a browser.

>>> import srcset
>>> srcset.select("a.png 1x, b.png 2x", srcset.Environment(width=800, density=2)).url
'b.png'
"""

from __future__ import annotations

from ._build import build
from ._model import Candidate, Environment, ImageSource, Issue, SrcsetError
from ._parse import parse
from ._select import select, source_set
from ._sizes import parse_sizes
from ._validate import validate

__version__ = "1.0.0"

# Report the public classes under the package name, not the private module that holds
# them: tracebacks and pickles then name srcset.Candidate, which every version resolves.
for _public in (Candidate, Environment, ImageSource, Issue, SrcsetError):
    _public.__module__ = __name__
del _public

__all__ = [
    "Candidate",
    "Environment",
    "ImageSource",
    "Issue",
    "SrcsetError",
    "build",
    "parse",
    "parse_sizes",
    "select",
    "source_set",
    "validate",
]
