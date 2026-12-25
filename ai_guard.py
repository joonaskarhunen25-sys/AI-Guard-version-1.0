from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Callable, Literal


GuardMode = Literal["block", "redact"]


@dataclass(frozen=True)
class GuardResult:
    """Vakioitu tulos, jotta kutsujan ei tarvitse käsitellä poikkeuksia tai sekavia paluuarvoja."""
    ok: bool
    text: str
    reason: str
    redacted: bool = False


DEFAULT_SECRET_PATTERNS: tuple[str, ...] = (
    r"\bsk-[A-Za-z0-9_-]{10,}\b",
    r"\bBearer\s+[A-Za-z0-9._-]{10,}\b",
    r"(?i)\b(api[_-]?key|secret|password|token)\s*[:=]\s*['\"]?[A-Za-z0-9._-]{6,}",
)

DEFAULT_PII_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", "[REDACTED_EMAIL]"),
    (r"(?<!\w)(?:\+?\d{1,3}[\s-]?)?(?:\(?\d{2,4}\)?[\s-]?){2,}\d{2,4}(?!\w)", "[REDACTED_PHONE]"),
)


@dataclass(frozen=True)
class GuardConfig:
    """Kootut rajat yhdessä paikassa, jotta ne eivät hajaudu ympäri projektia."""
    max_chars: int = 4000
    max_output_chars: int = 8000
    mode: GuardMode = "block"
    default_system_prompt: str = (
        "Vastaa napakasti, selkeästi ja asiatyylisesti ilman turhaa täytettä."
    )
    secret_patterns: tuple[str, ...] = DEFAULT_SECRET_PATTERNS
    pii_patterns: tuple[tuple[str, str], ...] = DEFAULT_PII_PATTERNS


def _contains_secret(text: str, patterns: tuple[str, ...]) -> bool:
    return any(re.search(pattern, text) for pattern in patterns)


def _redact_secrets(text: str, patterns: tuple[str, ...]) -> tuple[str, bool]:
    changed = False
    updated = text
    for pattern in patterns:
        new_text, count = re.subn(pattern, "[REDACTED_SECRET]", updated)
        if count > 0:
            changed = True
            updated = new_text
    return updated, changed


def _redact_pii(text: str, patterns: tuple[tuple[str, str], ...]) -> tuple[str, bool]:
    changed = False
    updated = text
    for pattern, replacement in patterns:
        new_text, count = re.subn(pattern, replacement, updated)
        if count > 0:
            changed = True
            updated = new_text
    return updated, changed


def validate_input(text: object, config: GuardConfig = GuardConfig()) -> GuardResult:
    """Tarkistaa ja tarvittaessa maskaa syötteen ennen LLM-kutsua."""
    if not isinstance(text, str):
        return GuardResult(False, "", "invalid_type")

    cleaned = text.strip()
    if not cleaned:
        return GuardResult(False, "", "empty_input")

    if len(cleaned) > config.max_chars:
        return GuardResult(False, "", "too_long")

    has_secret = _contains_secret(cleaned, config.secret_patterns)
    has_pii = any(re.search(pattern, cleaned) for pattern, _ in config.pii_patterns)

    if config.mode == "block":
        if has_secret:
            return GuardResult(False, "", "secret_detected")
        if has_pii:
            return GuardResult(False, "", "pii_detected")
        return GuardResult(True, cleaned, "ok", redacted=False)

    if config.mode == "redact":
        redacted_text, secret_changed = _redact_secrets(cleaned, config.secret_patterns)
        redacted_text, pii_changed = _redact_pii(redacted_text, config.pii_patterns)
        was_redacted = secret_changed or pii_changed
        reason = "redacted" if was_redacted else "ok"
        return GuardResult(True, redacted_text, reason, redacted=was_redacted)

    return GuardResult(False, "", "invalid_mode")


def build_messages(
    user_text: str,
    system_prompt: str | None = None,
    config: GuardConfig = GuardConfig(),
) -> list[dict[str, str]]:
    """Rakentaa system- ja user-viestit yhtenäiseen muotoon."""
    prompt = (system_prompt or "").strip() or config.default_system_prompt
    return [
        {"role": "system", "content": prompt},
        {"role": "user", "content": user_text},
    ]


def guarded_call(
    call_fn: Callable[[list[dict[str, str]]], str],
    user_text: object,
    system_prompt: str | None = None,
    config: GuardConfig = GuardConfig(),
) -> GuardResult:
    """Suorittaa validoinnin, LLM-kutsun ja vastauksen tarkistuksen turvakuoressa."""
    check = validate_input(user_text, config)
    if not check.ok:
        return check

    messages = build_messages(check.text, system_prompt, config)

    try:
        output = call_fn(messages)
    except Exception:
        return GuardResult(False, "", "llm_error")

    if not isinstance(output, str):
        return GuardResult(False, "", "invalid_output_type")

    cleaned_output = output.strip()
    if not cleaned_output:
        return GuardResult(False, "", "empty_output")

    if len(cleaned_output) > config.max_output_chars:
        return GuardResult(False, "", "output_too_long")

    has_secret = _contains_secret(cleaned_output, config.secret_patterns)
    has_pii = any(re.search(pattern, cleaned_output) for pattern, _ in config.pii_patterns)

    if config.mode == "block":
        if has_secret:
            return GuardResult(False, "", "output_secret_detected")
        if has_pii:
            return GuardResult(False, "", "output_pii_detected")
        return GuardResult(True, cleaned_output, "ok", redacted=False)

    if config.mode == "redact":
        redacted_out, secret_changed = _redact_secrets(cleaned_output, config.secret_patterns)
        redacted_out, pii_changed = _redact_pii(redacted_out, config.pii_patterns)
        was_redacted = secret_changed or pii_changed
        reason = "output_redacted" if was_redacted else "ok"
        return GuardResult(True, redacted_out, reason, redacted=was_redacted)

    return GuardResult(False, "", "invalid_mode")
