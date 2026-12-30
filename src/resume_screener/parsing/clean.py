"""Text normalisation (REQ-2.5)."""

import re

import ftfy

_BULLETS = re.compile(r"^[ \t]*[•●▪■◦‣∙·○➢➤✓✔\uf0b7\uf0a7][ \t]*", re.MULTILINE)


def clean_text(text: str) -> str:
    text = ftfy.fix_text(text).replace("\u00a0", " ").replace("\u200b", "")
    text = _BULLETS.sub("- ", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" ?\n ?", "\n", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()
