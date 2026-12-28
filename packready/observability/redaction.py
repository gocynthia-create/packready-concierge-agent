"""PII redaction and secret scrubbing utilities for logs, traces, and memory pipelines."""

from __future__ import annotations

import re
from typing import Any

_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    # API keys & bearer tokens
    (re.compile(r"\bAIza[0-9A-Za-z\-_]{20,}\b"), "[REDACTED_API_KEY]"),
    (re.compile(r"\bsk-[0-9A-Za-z\-_]{16,}\b"), "[REDACTED_API_KEY]"),
    (re.compile(r"(?i)\bBearer\s+[A-Za-z0-9\-._~+/]+=*"), "Bearer [REDACTED_TOKEN]"),
    # Email addresses
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[REDACTED_EMAIL]"),
    # SSN-style identifiers (XXX-XX-XXXX)
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[REDACTED_SSN]"),
    # Payment card numbers (13-19 digits with optional spaces/hyphens)
    (re.compile(r"\b(?:\d[ -]*?){13,19}\b"), "[REDACTED_CARD]"),
    # International / US phone numbers
    (
        re.compile(r"(?<!\w)(?:\+?\d{1,3}[\s.-]?)?(?:\(\d{3}\)|\d{3})[\s.-]?\d{3}[\s.-]?\d{4}(?!\w)"),
        "[REDACTED_PHONE]",
    ),
    # Passport-like references (e.g. "passport #AB1234567" or "passport: 123456789")
    (
        re.compile(r"(?i)\b(passport(?:\s*(?:no|num|number|#))?[:\s#-]*)([A-Z0-9]{6,12})\b"),
        r"\1[REDACTED_PASSPORT]",
    ),
]

_SENSITIVE_KEY_SUBSTRINGS = ("password", "secret", "token", "api_key", "apikey", "passport", "ssn", "credit_card")


def redact_text(value: str) -> str:
    """Scrub PII and secrets from a string using deterministic regex rules."""
    scrubbed = value
    for pattern, replacement in _PATTERNS:
        scrubbed = pattern.sub(replacement, scrubbed)
    return scrubbed


def redact_data(data: Any) -> Any:
    """Recursively scrub PII and sensitive keys from strings, dicts, lists, and tuples."""
    if isinstance(data, str):
        return redact_text(data)
    if isinstance(data, dict):
        sanitized: dict[Any, Any] = {}
        for k, v in data.items():
            key_str = str(k).lower()
            if any(tok in key_str for tok in _SENSITIVE_KEY_SUBSTRINGS):
                sanitized[k] = "[REDACTED_SENSITIVE_FIELD]"
            else:
                sanitized[k] = redact_data(v)
        return sanitized
    if isinstance(data, list):
        return [redact_data(item) for item in data]
    if isinstance(data, tuple):
        return tuple(redact_data(item) for item in data)
    return data
