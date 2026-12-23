from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Callable


@dataclass(frozen=True)
class GuardResult:
    """Vakioitu tulos, jotta kutsujan ei tarvitse käsitellä poikkeuksia tai sekavia paluuarvoja."""
    ok: bool
    text: str
    reason: str


DEFAULT_SECRET_PATTERNS: tuple[str, ...] = (
    r"\bsk-[A-Za-z0-9_-]{10,}\b",
    r"\bBearer\s+[A-Za-z0-9._-]{10,}\b",
    r"(?i)\b(api[_-]?key|secret|password|token)\s*[:=]\s*['\"]?[A-Za-z0-9._-]{6,}",
)


@dataclass(frozen=True)
class GuardConfig:
    """Kootut rajat yhdessä paikassa, jotta ne eivät hajaudu ympäri projektia."""
    max_chars: int = 4000  
    max_output_chars: int = 8000 
    default_system_prompt: str = (
        "Vastaa napakasti, selkeästi ja asiatyylisesti ilman turhaa täytettä."
    )  
    secret_patterns: tuple[str, ...] = DEFAULT_SECRET_PATTERNS  


def _contains_secret(text: str, patterns: tuple[str, ...]) -> bool:
    """Yhteinen salaisuustarkistus, jotta syötteen ja vastauksen säännöt pysyvät samana."""
    return any(re.search(pattern, text) for pattern in patterns)


def validate_input(text: object, config: GuardConfig = GuardConfig()) -> GuardResult:
    """Tarkistaa syötteen ennen LLM-kutsua, jotta roska ja salaisuudet pysähtyvät heti."""
    if not isinstance(text, str):
        return GuardResult(False, "", "invalid_type")  

    cleaned = text.strip()  
    if not cleaned:
        return GuardResult(False, "", "empty_input") 

    if len(cleaned) > config.max_chars:
        return GuardResult(False, "", "too_long")  

    if _contains_secret(cleaned, config.secret_patterns):
        return GuardResult(False, "", "secret_detected")  

    return GuardResult(True, cleaned, "ok") 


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
    """Suorittaa validoinnin ja LLM-kutsun turvakuoressa, joka ei kaada sovellusta."""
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
        
    if _contains_secret(cleaned_output, config.secret_patterns):
        return GuardResult(False, "", "output_secret_detected")  

    return GuardResult(True, cleaned_output, "ok")  
