"""Load and chunk local PsyToolkit reference documents for retrieval."""

import os
import re
from dataclasses import dataclass, field


@dataclass
class Chunk:
    """A chunk of reference text with metadata."""

    text: str
    source_file: str
    section: str = ""
    chunk_index: int = 0

    @property
    def label(self) -> str:
        parts = [os.path.basename(self.source_file)]
        if self.section:
            parts.append(self.section)
        return " :: ".join(parts)


def load_reference_folder(folder_path: str) -> list[Chunk]:
    """Recursively load all .txt files from the reference folder and chunk them."""
    chunks: list[Chunk] = []
    if not os.path.isdir(folder_path):
        return chunks

    for root, _dirs, files in os.walk(folder_path):
        for fname in sorted(files):
            if fname.startswith("."):
                continue
            if not fname.endswith(".txt"):
                continue
            fpath = os.path.join(root, fname)
            try:
                with open(fpath, encoding="utf-8", errors="replace") as f:
                    text = f.read()
            except OSError:
                continue

            rel = os.path.relpath(fpath, folder_path)
            file_chunks = _chunk_text(text, source_file=rel)
            chunks.extend(file_chunks)

    return chunks


# ---------------------------------------------------------------------------
# Chunking strategy
# ---------------------------------------------------------------------------

_SECTION_HEADING_RE = re.compile(
    r"^(={3,}|#{1,3}\s|[A-Z][A-Za-z ]+$)", re.MULTILINE
)

# Target chunk size in characters (roughly 300-600 tokens).
_CHUNK_TARGET = 1200
_CHUNK_OVERLAP = 200


def _chunk_text(text: str, source_file: str) -> list[Chunk]:
    """Split text into overlapping chunks, preserving section headings.

    Strategy:
    1. Try to split on blank-line-separated sections first.
    2. If a section is too large, split it further at sentence boundaries.
    3. Keep a small overlap between consecutive chunks so retrieval doesn't
       miss context that spans a boundary.
    """
    # Split into paragraphs (separated by one or more blank lines).
    paragraphs = re.split(r"\n{2,}", text)
    paragraphs = [p.strip() for p in paragraphs if p.strip()]

    chunks: list[Chunk] = []
    current_section = ""
    buffer = ""
    idx = 0

    for para in paragraphs:
        # Detect section headings (lines of === or lines that look like titles).
        first_line = para.split("\n", 1)[0].strip()
        if _looks_like_heading(first_line):
            current_section = first_line.strip("=# ").strip()

        candidate = (buffer + "\n\n" + para).strip() if buffer else para

        if len(candidate) > _CHUNK_TARGET and buffer:
            # Flush current buffer as a chunk.
            chunks.append(Chunk(
                text=buffer,
                source_file=source_file,
                section=current_section,
                chunk_index=idx,
            ))
            idx += 1
            # Start new buffer with overlap from the end of previous.
            overlap = buffer[-_CHUNK_OVERLAP:] if len(buffer) > _CHUNK_OVERLAP else buffer
            buffer = overlap + "\n\n" + para
        else:
            buffer = candidate

    if buffer.strip():
        chunks.append(Chunk(
            text=buffer,
            source_file=source_file,
            section=current_section,
            chunk_index=idx,
        ))

    return chunks if chunks else [Chunk(text=text, source_file=source_file, chunk_index=0)]


def _looks_like_heading(line: str) -> bool:
    if line.startswith("===") or line.startswith("---"):
        return True
    if line.startswith("#"):
        return True
    # Title-case lines under ~80 chars with no punctuation at end.
    if len(line) < 80 and line and line[0].isupper() and not line.endswith((".",":",",")):
        words = line.split()
        if 1 <= len(words) <= 8:
            return True
    return False
