
#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("chunk_message",)

_MESSAGE_LIMIT = 2000


def chunk_message(text: str, limit: int = _MESSAGE_LIMIT) -> list[str]:
    """Split text into Discord-sized pieces, preferring newline breaks."""
    chunks: list[str] = []
    remaining = text
    while len(remaining) > limit:
        split_at = remaining.rfind("\n", 0, limit)
        if split_at <= 0:
            split_at = limit
        chunks.append(remaining[:split_at])
        remaining = remaining[split_at:].lstrip("\n")
    chunks.append(remaining)
    return chunks