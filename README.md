# AI-Guard

Pieni, nollariippuvuuksinen Python-moduuli, joka toimii turvaporttina LLM-kutsujen ympärillä (`ai_guard.py`). Validoi syötteen ja vastauksen, estää ilmeiset API-avaimet/salaisuudet regexillä ja palauttaa aina `GuardResult(ok, text, reason)` ilman kaatumisia.

## Tiedostot
- `ai_guard.py` – ydin (`GuardResult`, `GuardConfig`, `validate_input`, `build_messages`, `guarded_call`)
- `test_guard.py` – yksikkötestit (`pytest`, mock `call_fn`)

## Testien ajaminen
```powershell
py -m pytest -v
```
Jos `pytest` puuttuu: `py -m pip install pytest`.

## Käyttö
```python
from ai_guard import GuardConfig, guarded_call

cfg = GuardConfig(max_chars=2000)

def llm(messages: list[dict[str, str]]) -> str:
    return messages[-1]["content"]

res = guarded_call(llm, "ping", system_prompt="Vastaa yhdellä sanalla.", config=cfg)

if res.ok:
    print(res.text)
else:
    print(f"Estetty: {res.reason}")
```

## `reason`-koodit
- `ok` – läpäisi tarkistukset
- `invalid_type` – syöte ei ole `str`
- `empty_input` – tyhjä syöte
- `too_long` – ylittää `max_chars`-rajan
- `secret_detected` – mahdollinen salaisuus syötteessä
- `llm_error` – `call_fn` heitti poikkeuksen
- `invalid_output_type` – vastaus ei ole `str`
- `empty_output` – tyhjä vastaus
- `output_secret_detected` – mahdollinen salaisuus vastauksessa
