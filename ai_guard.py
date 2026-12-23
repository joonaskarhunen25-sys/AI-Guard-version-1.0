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
    r"\bsk-[A-Za-z0-9_-]{10,}\b",  # Estää yleiset API-avaimet ennen kuin ne päätyvät lokeihin tai malliin.
    r"\bBearer\s+[A-Za-z0-9._-]{10,}\b",  # Estää auth-tokenit, jotta tunnisteita ei vuoda ulos.
    r"(?i)\b(api[_-]?key|secret|password|token)\s*[:=]\s*['\"]?[A-Za-z0-9._-]{6,}",  # Pysäyttää selkokieliset salaisuudet.
)


@dataclass(frozen=True)
class GuardConfig:
    """Kootut rajat yhdessä paikassa, jotta ne eivät hajaudu ympäri projektia."""
    max_chars: int = 4000  # Rajaa syötteen koon ennustettavan hinnan ja kontekstin vuoksi.
    max_output_chars: int = 8000  # Estää jättimäiset mallivastaukset ennen kuin ne päätyvät kutsujalle.
    default_system_prompt: str = (
        "Vastaa napakasti, selkeästi ja asiatyylisesti ilman turhaa täytettä."
    )  # Lukitsee perustyylin oletuksena.
    secret_patterns: tuple[str, ...] = DEFAULT_SECRET_PATTERNS  # Mahdollistaa sääntöjen päivittämisen ilman runkoa.


def _contains_secret(text: str, patterns: tuple[str, ...]) -> bool:
    """Yhteinen salaisuustarkistus, jotta syötteen ja vastauksen säännöt pysyvät samana."""
    return any(re.search(pattern, text) for pattern in patterns)  # Välttää regex-silmukan toiston.


def validate_input(text: object, config: GuardConfig = GuardConfig()) -> GuardResult:
    """Tarkistaa syötteen ennen LLM-kutsua, jotta roska ja salaisuudet pysähtyvät heti."""
    if not isinstance(text, str):
        return GuardResult(False, "", "invalid_type")  # Varmistaa merkkijonon ennen strip/len-kutsuja.

    cleaned = text.strip()  # Poistaa reunavälit, jotta pelkkä rivinvaihto ei mene läpi.
    if not cleaned:
        return GuardResult(False, "", "empty_input")  # Säästää kutsun ja estää tyhjät promptit.

    if len(cleaned) > config.max_chars:
        return GuardResult(False, "", "too_long")  # Katkaisee ylipitkät syötteet hallitusti.

    if _contains_secret(cleaned, config.secret_patterns):
        return GuardResult(False, "", "secret_detected")  # Estää salaisuusvuodon ennen mallikutsua.

    return GuardResult(True, cleaned, "ok")  # Palauttaa siivotun tekstin jatkokäsittelyyn.


def build_messages(
    user_text: str,
    system_prompt: str | None = None,
    config: GuardConfig = GuardConfig(),
) -> list[dict[str, str]]:
    """Rakentaa system- ja user-viestit yhtenäiseen muotoon."""
    prompt = (system_prompt or "").strip() or config.default_system_prompt  # Varmistaa ettei system jää tyhjäksi.
    return [
        {"role": "system", "content": prompt},  # Ohjaa sävyä ja rajauksia.
        {"role": "user", "content": user_text},  # Varsinainen käyttäjän syöte.
    ]


def guarded_call(
    call_fn: Callable[[list[dict[str, str]]], str],
    user_text: object,
    system_prompt: str | None = None,
    config: GuardConfig = GuardConfig(),
) -> GuardResult:
    """Suorittaa validoinnin ja LLM-kutsun turvakuoressa, joka ei kaada sovellusta."""
    check = validate_input(user_text, config)  # Ei kutsuta mallia, jos syöte on virheellinen.
    if not check.ok:
        return check

    messages = build_messages(check.text, system_prompt, config)  # Syöttää vain siivotun tekstin.

    try:
        output = call_fn(messages)  # Irrottaa guardin tietystä SDK:sta tai mallista.
    except Exception:
        return GuardResult(False, "", "llm_error")  # Piilottaa raa'at tracebackit ja pitää rajapinnan vakaana.

    if not isinstance(output, str):
        return GuardResult(False, "", "invalid_output_type")  # Estää ei-merkkijonojen etenemisen.

    cleaned_output = output.strip()  # Siistii vastauksen ennen lopputarkistuksia.
    if not cleaned_output:
        return GuardResult(False, "", "empty_output")  # Estää tyhjän vastauksen etenemisen.

    if len(cleaned_output) > config.max_output_chars:
        return GuardResult(False, "", "output_too_long")  # Katkaisee liian pitkän vastauksen hallitusti.

    if _contains_secret(cleaned_output, config.secret_patterns):
        return GuardResult(False, "", "output_secret_detected")  # Estää mallin vuotaman salaisuuden.

    return GuardResult(True, cleaned_output, "ok")  # Yhtenäinen onnistunut paluu.
