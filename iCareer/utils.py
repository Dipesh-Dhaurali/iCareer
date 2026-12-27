"""Shared helpers used by both the student and company apps."""

import mimetypes


def cv_content_type(filename):
    """Return the browser MIME type for a CV file (PDF or image)."""
    content_type, _ = mimetypes.guess_type(filename or "")
    return content_type or "application/octet-stream"
