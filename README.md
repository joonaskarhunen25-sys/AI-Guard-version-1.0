# AI-Guard

AI-Guard on pieni kokeellinen Python-työkalu, joka tarkistaa käyttäjän tekstin ennen LLM-kutsua ja mallin vastauksen kutsun jälkeen. Tavoite on estää tai maskata muutamia tavallisia salaisuuksien ja henkilötietojen vuotoja, kuten `sk-`-alkuisia avaimia, sähköposteja ja puhelinnumeroita.

> **Tärkeää:** Tämä on prototyyppi, ei tietoturvatakuu. Älä luota siihen oikeiden salaisuuksien tai arkaluontoisten tietojen suojauksessa.

## Mitä työkalu tekee

- Tarkistaa, että käyttäjän teksti ei ole tyhjä ja että se on sallitun pituinen.
- Yrittää estää (`block`) tai maskata (`redact`) tavallisia salaisuuksia sekä perustason henkilötietoja (sähköposti, puhelinnumero) käyttäjän tekstistä ennen mallikutsua.
- Palauttaa tuloksen aina `GuardResult`-rakenteena: `ok`, `text`, `reason` ja `redacted`.
- Tarkistaa mallin vastauksen tyypin, pituuden, tunnetut salaisuudet ja perustason henkilötiedot.
- Palauttaa virheen turvallisesti, jos `call_fn` nostaa poikkeuksen.

## Tärkeimmät rajoitukset

- Salaisuudet ja henkilötiedot tunnistetaan vain yksinkertaisilla regex-säännöillä. Moni tavallinen avain, nimi tai erikoismuotoinen puhelinnumero jää tunnistamatta, ja jotkin tavalliset numerot voivat osua väärin.
- `system_prompt`-tekstiä ei tarkisteta lainkaan.
- Työkalu ei näe keskusteluhistoriaa, työkalujen tuloksia, lokituksia eikä striimausta.
- Se ei korvaa oikeaa tietoturvasuunnittelua tai varsinaisia tietosuojatyökaluja.

## Tiedostot

- `ai_guard.py` – tarkistukset, maskaus ja `guarded_call`-funktio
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


config = GuardConfig(max_chars=2000, max_output_chars=4000, mode="redact")
result = guarded_call(oma_llm, "Hei! Mailini on testi@esimerkki.fi", config=config)

if result.ok:
    print(result.text)
    if result.redacted:
        print(f"Huom: osa tekstistä maskattiin ({result.reason})")
else:
    print(f"Estetty: {result.reason}")
```

## Asetukset

- `max_chars` – käyttäjän tekstin enimmäispituus, oletus 4000 merkkiä
- `max_output_chars` – mallin vastauksen enimmäispituus, oletus 8000 merkkiä
- `mode` – käsittelytapa: `"block"` (estää osuman, oletus) tai `"redact"` (maskaa osuman)
- `default_system_prompt` – oletusohje mallille, jos omaa ohjetta ei anneta
- `secret_patterns` – salaisuuksien tunnistamiseen käytettävät regex-säännöt
- `pii_patterns` – henkilötietojen tunnistamiseen ja maskaamiseen käytettävät `(regex, korvausteksti)`-parit

## Vastauksen `reason`-arvot

| Arvo | Merkitys |
| :--- | :--- |
| `ok` | Tarkistus meni läpi ilman ongelmia |
| `invalid_type` | Käyttäjän teksti ei ole merkkijono |
| `empty_input` | Käyttäjän teksti on tyhjä |
| `too_long` | Käyttäjän teksti on liian pitkä |
| `secret_detected` | Mahdollinen salaisuus käyttäjän tekstissä (`block`-tila) |
| `pii_detected` | Mahdollinen henkilötieto käyttäjän tekstissä (`block`-tila) |
| `redacted` | Käyttäjän tekstistä maskattiin salaisuus tai henkilötieto (`redact`-tila) |
| `llm_error` | `call_fn` nosti poikkeuksen/errorin |
| `invalid_output_type` | Mallin vastaus ei ole merkkijono |
| `empty_output` | Mallin vastaus on tyhjä |
| `output_too_long` | Mallin vastaus on liian pitkä 
| `output_secret_detected` | Mahdollinen salaisuus mallin vastauksessa (`block`-tila) |
| `output_pii_detected` | Mahdollinen henkilötieto mallin vastauksessa (`block`-tila) |
| `output_redacted` | Mallin vastauksesta maskattiin salaisuus tai henkilötieto (`redact`-tila) |
| `invalid_mode` | `GuardConfig.mode` ei ole `"block"` tai `"redact"` |

## Lisenssi

Tämä projekti on lisensoitu MIT-lisenssillä. Katso [LICENSE](LICENSE).
