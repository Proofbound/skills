"""Text-preserving frontmatter split/assemble for Quarto ``.qmd`` files.

The write path never parses YAML — it concatenates the verbatim header string
with the body — so the frontmatter block round-trips byte-for-byte, preserving
comments, quoting, and key order.

``parse_header_title`` is the only function that parses YAML, and it is used
only to extract a read-only ``chapter_title`` convenience field for API
responses. Its output never touches the stored file.
"""

from __future__ import annotations

import re

import yaml

_FENCE = "---"
_H1 = re.compile(r"^#[ \t]+(?P<text>.*?)[ \t]*\r?\n?$")
_H1_ATTRS = re.compile(r"[ \t]*\{[^{}]*\}[ \t]*$")


def split_frontmatter(qmd_text: str) -> tuple[str, str]:
    """Split ``qmd_text`` into ``(header_raw, body)``.

    ``header_raw`` is the verbatim frontmatter block including both ``---``
    fence lines plus the trailing newline that follows the closing fence (if
    present). If the file has no frontmatter, ``header_raw`` is ``""`` and
    ``body`` is the original text.
    """
    if not qmd_text.startswith(_FENCE):
        return "", qmd_text

    # The opening fence line must be exactly "---" followed by a newline (or
    # the end of file, which is unusual but handled). If the leading "---"
    # is followed by other characters on the same line, this is not a
    # frontmatter block.
    first_newline = qmd_text.find("\n")
    if first_newline == -1:
        return "", qmd_text
    if qmd_text[:first_newline].rstrip("\r") != _FENCE:
        return "", qmd_text

    # Find the closing "---" fence on a line of its own.
    search_from = first_newline + 1
    while search_from < len(qmd_text):
        next_newline = qmd_text.find("\n", search_from)
        line_end = next_newline if next_newline != -1 else len(qmd_text)
        line = qmd_text[search_from:line_end].rstrip("\r")
        if line == _FENCE:
            close_end = line_end + 1 if next_newline != -1 else line_end
            return qmd_text[:close_end], qmd_text[close_end:]
        if next_newline == -1:
            break
        search_from = next_newline + 1

    # No closing fence found — treat the whole file as body.
    return "", qmd_text


def assemble_qmd(header_raw: str, body: str) -> str:
    """Concatenate ``header_raw`` and ``body`` without reformatting either.

    Guarantees:
    - If ``header_raw`` is empty, the result is ``body`` with a trailing
      newline appended if it does not already end in one.
    - Otherwise, the result is ``header_raw`` followed by ``body`` with a
      single newline between them (added only if ``header_raw`` does not
      already end in a newline) and a trailing newline on ``body``.

    No YAML parsing is performed. ``header_raw`` is preserved byte-for-byte.
    """
    if body and not body.endswith("\n"):
        body = body + "\n"
    elif not body:
        body = ""

    if not header_raw:
        return body

    if header_raw.endswith("\n"):
        return header_raw + body
    return header_raw + "\n" + body


def parse_header_title(header_raw: str) -> str:
    """Best-effort extract the ``title`` field from ``header_raw``.

    Returns ``""`` if the header is empty, missing the fence, missing a
    ``title`` key, or malformed. Never raises.
    """
    if not header_raw:
        return ""
    inner = _strip_fences(header_raw)
    if inner is None:
        return ""
    try:
        parsed = yaml.safe_load(inner)
    except yaml.YAMLError:
        return ""
    if not isinstance(parsed, dict):
        return ""
    title = parsed.get("title", "")
    return title if isinstance(title, str) else ""


def _strip_fences(header_raw: str) -> str | None:
    """Remove the opening and closing ``---`` fences, returning the inner
    YAML text, or ``None`` if the fences are not present as expected."""
    lines = header_raw.splitlines()
    if len(lines) < 2:
        return None
    if lines[0].rstrip("\r") != _FENCE:
        return None
    # Find closing fence from the end (frontmatter is small; this is cheap).
    for i in range(len(lines) - 1, 0, -1):
        if lines[i].rstrip("\r") == _FENCE:
            return "\n".join(lines[1:i])
    return None


def split_section(qmd_text: str) -> tuple[str, str, str]:
    """Split a front/back-matter ``.qmd`` into ``(prefix, title, body)``.

    ``prefix`` is the verbatim front matter plus the leading H1 line (and any
    blank lines around it) when one is present, so ``prefix + body`` always
    equals ``qmd_text``. An editor that rewrites only ``body`` therefore cannot
    disturb the heading or its attributes: dropping ``{.unnumbered}`` from a
    Preface would turn it into chapter 1 and renumber the book.

    ``title`` is the H1 text without its trailing ``{...}`` attributes, falling
    back to the front-matter ``title`` (imported books have no H1). Only the
    first non-blank line is considered an H1, so a ``#`` line inside a code
    block or later in the text is never mistaken for the heading.
    """
    header_raw, rest = split_frontmatter(qmd_text)
    lines = rest.splitlines(keepends=True)

    i = 0
    while i < len(lines) and not lines[i].strip():
        i += 1

    if i < len(lines):
        match = _H1.match(lines[i])
        if match:
            title = _H1_ATTRS.sub("", match.group("text")).strip()
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            prefix = header_raw + "".join(lines[:j])
            return (
                prefix,
                title or parse_header_title(header_raw),
                qmd_text[len(prefix) :],
            )

    return header_raw, parse_header_title(header_raw), rest


def join_section(prefix: str, body: str) -> str:
    """Rejoin a ``split_section`` prefix with a new body.

    The body is stored with a single trailing newline; an unterminated prefix
    (an H1 as the file's last line, no newline) gets one so the body does not
    run into the heading.
    """
    if body and not body.endswith("\n"):
        body += "\n"
    if prefix and body and not prefix.endswith("\n"):
        prefix += "\n"
    return prefix + body
