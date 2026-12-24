# AI-Guard

AI-Guard on pieni kokeellinen Python-työkalu, joka tarkistaa käyttäjän tekstin ennen LLM-kutsua ja mallin vastauksen kutsun jälkeen. Tavoite on estää muutamia tavallisia salaisuuksien vuotoja, kuten `sk-`-alkuisia avaimia.

> **Tärkeää:** Tämä on prototyyppi, ei tietoturvatakuu. Älä luota siihen oikeiden salaisuuksien tai arkaluontoisten tietojen suojauksessa.

## Mitä työkalu tekee

- Tarkistaa, että käyttäjän teksti ei ole tyhjä ja että se on sallitun pituinen.
- Yrittää estää tavallisia salaisuuksia käyttäjän tekstistä ennen mallikutsua.
- Palauttaa tuloksen aina `GuardResult`-rakenteena: `ok`, `text` ja `reason`.
- Tarkistaa mallin vastauksen tyypin, pituuden ja tunnetut salaisuudet.
- Palauttaa virheen turvallisesti, jos `call_fn` nostaa poikkeuksen.

## Tärkeimmät rajoitukset

- Salaisuudet tunnistetaan vain kolmella regex-säännöllä. Moni tavallinen avain jää tunnistamatta.
- `system_prompt`-tekstiä ei tarkisteta lainkaan.
- Työkalu ei näe keskusteluhistoriaa, työkalujen tuloksia, lokituksia eikä striimausta.
- Se ei tunnista henkilötietoja. Se ei myöskään korvaa oikeaa tietoturvasuunnittelua.

## Tiedostot

- `ai_guard.py` – tarkistukset ja `guarded_call`-funktio
- `test_guard.py` – yksikkötestit
- `example_api.py` – pieni FastAPI-demo. Demo ei kutsu oikeaa tekoälyä, vaan palauttaa käyttäjän tekstin.

## Testien ajaminen

```powershell
py -m pytest -v
```

Jos `pytest` puuttuu:

```powershell
py -m pip install pytest
```

## Käyttö

```python
from ai_guard import GuardConfig, guarded_call

def oma_llm(messages):
    # Korvaa tämä oikealla funktiolla, joka kutsuu valitsemaasi kielimallia.
    return "Tämä on esimerkkivastaus."

config = GuardConfig(max_chars=2000, max_output_chars=4000)
result = guarded_call(oma_llm, "Hei!", config=config)

if result.ok:
    print(result.text)
else:
    print(f"Estetty: {result.reason}")
```

## Asetukset

- `max_chars` – käyttäjän tekstin enimmäispituus, oletus 4000 merkkiä
- `max_output_chars` – mallin vastauksen enimmäispituus, oletus 8000 merkkiä
- `default_system_prompt` – oletusohje mallille, jos omaa ohjetta ei anneta
- `secret_patterns` – salaisuuksien tunnistamiseen käytettävät regex-säännöt

## Vastauksen `reason`-arvot

| Arvo | Merkitys |
|---|---|
| `ok` | Tarkistus meni läpi |
| `invalid_type` | Käyttäjän teksti ei ole merkkijono |
| `empty_input` | Käyttäjän teksti on tyhjä |
| `too_long` | Käyttäjän teksti on liian pitkä |
| `secret_detected` | Mahdollinen salaisuus käyttäjän tekstissä |
| `llm_error` | `call_fn` nosti poikkeuksen |
| `invalid_output_type` | Mallin vastaus ei ole merkkijono |
| `empty_output` | Mallin vastaus on tyhjä |
| `output_too_long` | Mallin vastaus on liian pitkä |
| `output_secret_detected` | Mahdollinen salaisuus mallin vastauksessa |

## Lisenssi

Tämä projekti on lisensoitu MIT-lisenssillä. Katso [LICENSE](LICENSE).
