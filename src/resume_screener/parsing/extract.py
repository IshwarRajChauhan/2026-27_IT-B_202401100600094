"""Text extraction for PDF, DOCX and TXT files (REQ-2.2, REQ-2.3)."""

from collections.abc import Callable
from io import BytesIO
from pathlib import PurePath

from docx import Document
from docx.table import Table
from pypdf import PdfReader


class UnsupportedFileError(ValueError):
    """The file extension is not accepted."""


def _pdf_text(content: bytes) -> str:
    return "\n".join(page.extract_text() for page in PdfReader(BytesIO(content)).pages)


def _docx_text(content: bytes) -> str:
    lines: list[str] = []
    for block in Document(BytesIO(content)).iter_inner_content():
        if isinstance(block, Table):
            lines += [" | ".join(cell.text for cell in row.cells) for row in block.rows]
        else:
            lines.append(block.text)
    return "\n".join(lines)


def _plain_text(content: bytes) -> str:
    return content.decode("utf-8-sig", errors="replace")


RESUME_EXTRACTORS: dict[str, Callable[[bytes], str]] = {".pdf": _pdf_text, ".docx": _docx_text}
JD_EXTRACTORS = RESUME_EXTRACTORS | {".txt": _plain_text}


def extract_text(
    file_name: str, content: bytes, extractors: dict[str, Callable[[bytes], str]] = RESUME_EXTRACTORS
) -> str:
    extension = PurePath(file_name).suffix.lower()
    if extension not in extractors:
        accepted = ", ".join(sorted(ext.lstrip(".").upper() for ext in extractors))
        raise UnsupportedFileError(f"Unsupported file type. Accepted types: {accepted}.")
    return extractors[extension](content)
