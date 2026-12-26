"""File-type check by content, not just by name (2026-12-26).

A filename extension can lie: any file can be renamed to ``report.pdf``
or ``medicine.jpg``. Before an upload is read or sent to the AI, its
first bytes must match the signature of the type its name claims —
PDF, JPEG and PNG each start with fixed bytes. This is a cheap sanity
check, not a full parser: it stops renamed/wrong files early with a
friendly message instead of a confusing failure later.
"""

# Fixed starting bytes for each accepted type.
SIGNATURES = {
    ".pdf": b"%PDF-",
    ".jpg": b"\xff\xd8\xff",
    ".jpeg": b"\xff\xd8\xff",
    ".png": b"\x89PNG\r\n\x1a\n",
}


def matches_extension(file_bytes, extension):
    """True when the file's first bytes match its claimed type.

    Unknown extensions never match, so callers can rely on this alone
    after their own allowed-extension check.
    """
    signature = SIGNATURES.get((extension or "").lower())
    if signature is None or not file_bytes:
        return False
    return file_bytes.startswith(signature)
