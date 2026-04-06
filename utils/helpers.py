"""Small file I/O and formatting helpers."""

import os


def read_file(path: str) -> str:
    """Read a file and return its contents, or empty string on failure."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def write_file(path: str, content: str) -> bool:
    """Write content to a file. Returns True on success."""
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return True
    except OSError:
        return False


def truncate(text: str, max_len: int = 300) -> str:
    """Truncate text for display, adding ellipsis if needed."""
    if len(text) <= max_len:
        return text
    return text[:max_len] + "..."
