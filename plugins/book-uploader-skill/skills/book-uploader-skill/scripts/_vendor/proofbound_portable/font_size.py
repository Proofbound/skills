"""Body-text size catalog: pure data shared by the server, the frontend mirror and the skills.

Each preset is applied to the PDF interior only, through the KOMA ``fontsize=``
class option and Quarto's ``linestretch`` (``\\setstretch``). Leading values are
measured in ``cc-template-base`` (Quarto 1.10.18, scrbook/xelatex): KOMA's 11pt
default sets 13.6pt, 12.5pt with stretch 1.07 sets 16.05pt, 16pt with stretch 1.09
sets 20.93pt.

``normal`` carries no settings at all: it *is* the absence of the managed
options, i.e. KOMA's own default. Writing ``fontsize=11pt`` plus a stretch
measured 14.42pt leading (about 6% more pages), so a book switched Large ->
Normal would not get its original layout back.

``page_ratio`` is the estimated rendered-page multiplier against ``normal``; it
feeds the pre-render gutter estimate and the frontend's page-count hint. It is an
estimate, never a limit.

Industry basis: trade body text runs 10.5-12pt, mass-market 9-10pt; large print
is 16-18pt (APH/NAVH guidance; KDP's Large Print floor is 16pt).

Mirrored in ``apps/shared/src/config/fontSizes.ts``; parity is pinned by
``shared/python/tests/test_font_size_catalog_parity.py``.
"""

from __future__ import annotations

FONT_SIZES: dict[str, dict[str, object]] = {
    "compact": {
        "label": "Compact",
        "pt": 10.0,
        "linestretch": 1.04,
        "ragged": False,
        "page_ratio": 0.85,
    },
    "normal": {
        "label": "Normal",
        "pt": None,
        "linestretch": None,
        "ragged": False,
        "page_ratio": 1.0,
    },
    "large": {
        "label": "Large",
        "pt": 12.5,
        "linestretch": 1.07,
        "ragged": False,
        "page_ratio": 1.25,
    },
    "large_print": {
        "label": "Large Print",
        "pt": 16.0,
        "linestretch": 1.09,
        "ragged": True,
        "page_ratio": 2.0,
    },
}
DEFAULT_FONT_SIZE = "normal"

#: Read-back value for sources that declare a size no preset matches.
CUSTOM_FONT_SIZE = "custom"


def font_size_page_ratio(preset: str | None) -> float:
    """Estimated page multiplier for *preset*; 1.0 for unknown, custom or ``None``."""
    spec = FONT_SIZES.get(preset or "")
    return float(spec["page_ratio"]) if spec else 1.0  # type: ignore[arg-type]
