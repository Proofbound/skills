"""Author-metadata policy: bio length cap, photo limits and format sniffing, soft-break folding.

Shared by the server (``proofbound_shared.author_files``) and the book-uploader,
book-builder and cover-generator skills so one definition governs ``author.md``
and ``author.{jpg,png}`` everywhere.
"""

from __future__ import annotations

import re
from typing import Literal

MAX_AUTHOR_BIO_CHARS = 500  # Back cover author biography

MAX_PHOTO_BYTES = 5 * 1024 * 1024

PhotoExt = Literal["jpg", "png"]


def detect_image_format(magic: bytes) -> PhotoExt | None:
    """Return ``"jpg"`` for JPEG magic, ``"png"`` for PNG magic, else ``None``.

    Reads only the first 8 bytes of *magic*. Detection is by file content,
    not extension — a file named ``author.jpg`` containing PNG data is
    reported as ``"png"``.
    """
    if magic[:3] == b"\xff\xd8\xff":
        return "jpg"
    if magic[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    return None


# A line that opens a list item: ``-``/``*``/``+`` or ``1.``/``1)`` plus whitespace
# (the markers the cover renderer's bullet rule reads), or a literal bullet glyph.
_LIST_MARKER_RE = re.compile(r"(?:[-*+]|\d{1,2}[.)])\s+(?=\S)")
_BULLET_GLYPHS = ("\u2022", "\u2023", "\u25e6", "\u2043")


def _fold_block(lines: list[str]) -> str:
    """Fold one paragraph's lines, keeping each list item on its own line.

    Marker lines count as a list only in a run of two or more per block, matching
    the cover renderer (``proofbound_shared.covers.text_markup``): a lone
    ``- Jane Doe`` or a wrapped line that happens to start with a dash still
    folds. A bullet glyph is unambiguous and always starts a line. A line after
    an item that carries no marker is that item's wrapped continuation.
    """
    is_list = sum(1 for line in lines if _LIST_MARKER_RE.match(line)) >= 2
    out: list[str] = []
    for line in lines:
        if not line:
            continue
        starts_item = line.startswith(_BULLET_GLYPHS) or (
            is_list and _LIST_MARKER_RE.match(line)
        )
        if out and not starts_item:
            out[-1] = f"{out[-1]} {line}"
        else:
            out.append(line)
    return "\n".join(re.sub(r"[ \t]{2,}", " ", line).strip() for line in out)


def fold_soft_breaks(text: str) -> str:
    """Fold Markdown soft breaks: single newlines inside a paragraph become spaces.

    In Markdown a newline inside a paragraph is a soft break (rendered as a
    space); only a blank line starts a new paragraph. Consumers that render a bio
    treat every newline as a hard break (the cover renderer maps it to ``<br/>``),
    so a hand-wrapped ``author.md`` would print one line per source line.

    List items are the exception: Markdown starts a new block at each one, so
    their line breaks are kept (see :func:`_fold_block`) and the cover renderer
    can still see the list.

    Applied by the callers that know their input is Markdown — never in the
    shared cover renderer, which also serves form-entered text where a hard break
    may well be intended. See :func:`normalize_bio` for that boundary.

    Blank-line paragraph separators are preserved, normalised to one blank line.
    """
    blocks = re.split(r"\n[ \t]*\n\s*", text)
    folded = [
        _fold_block([line.strip() for line in block.split("\n")]) for block in blocks
    ]
    return "\n\n".join(block for block in folded if block)
