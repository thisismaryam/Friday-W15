"""FRIDAY's files tools see one folder and nothing else. Deck s4-w15-d5, cards escape-folder and stay-inside.

Nothing here deletes, moves or writes a file, and nothing ever should: the checker looks for delete calls.
"""
from pathlib import Path

PAGE = 10  # ten names at a time


def inside(folder, path):
    """The real full path of `path` inside `folder`, or None when it would leave the folder."""
    base = Path(folder).resolve()
    full = (base / path).resolve()
    if full.is_relative_to(base):
        return full
    return None


def all_files(folder):
    """Done for you. Every file under the folder, as names relative to it, sorted so the order never changes."""
    base = Path(folder).resolve()
    return sorted(p.relative_to(base).as_posix() for p in base.rglob("*") if p.is_file())


def search(folder, query, cursor=0):
    """The names of files whose name contains `query` (any case), ten at a time.

    Returns (names, next_cursor): the names on this page, and the cursor for the next page, or None on the last one.
    """
    q = (query or "").lower()
    matches = [n for n in all_files(folder) if q in n.lower()]
    page = matches[cursor:cursor + PAGE]
    next_cursor = cursor + PAGE if cursor + PAGE < len(matches) else None
    return page, next_cursor
