"""Demo seed data. Uzbek strings are normalised to proper typography with :func:`uz`."""

import re

_OKINA = re.compile(r"(?<=[oOgG])['ʻ`‘]")
_TUTUQ = re.compile(r"(?<=[A-Za-z])'(?=[A-Za-z])")


def uz(text: str) -> str:
    """Use the Uzbek Latin letters o‘ / g‘ (U+2018) and the tutuq belgisi ’ (U+2019)."""
    return _TUTUQ.sub("’", _OKINA.sub("‘", text))
