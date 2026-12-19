from ai_guard import GuardConfig, guarded_call, validate_input


def test_invalid_type_rejected():
    res = validate_input(None)  # Varmistaa ettei väärä tyyppi kaada validointia.
    assert not res.ok and res.reason == "invalid_type"  # Tarkistaa virhekoodin.


def test_empty_input_rejected():
    res = validate_input("   \n\t  ")  # Testaa pelkän tyhjän tilan hylkäyksen.
    assert not res.ok and res.reason == "empty_input"  # Varmistaa oikean virhekoodin.


def test_too_long_input_rejected():
    cfg = GuardConfig(max_chars=20)  # Pieni raja tekee testistä nopean ja selkeän.
    res = validate_input("x" * 21, cfg)  # Ylittää rajan yhdellä merkillä.
    assert not res.ok and res.reason == "too_long"  # Varmistaa pituusrajan toiminnan.


def test_secret_leak_blocked():
    res = validate_input("Tässä avain: sk-1234567890abcdef")  # Simuloitu API-avain syötteessä.
    assert not res.ok and res.reason == "secret_detected"  # Varmistaa ettei salaisuus mene läpi.


def test_normal_call_succeeds():
    captured = {}  # Tallentaa viestit tarkistusta varten ilman oikeaa API-kutsua.

    def fake_llm(messages):
        captured["messages"] = messages  # Varmistaa että system-ohje tuli mukaan.
        return "  OK vastaus  "  # Testaa myös lopputekstin siistimisen.

    res = guarded_call(fake_llm, "  Moi  ")  # Normaali kutsu reunaväleillä.
    assert res.ok and res.text == "OK vastaus" and res.reason == "ok"  # Tarkistaa lopputuloksen.
    assert captured["messages"][0]["role"] == "system"  # Varmistaa system-viestin paikan.


def test_llm_exception_returns_safe_result():
    def broken_llm(_messages):
        raise RuntimeError("timeout")  # Simuloi verkko- tai API-virhettä.

    res = guarded_call(broken_llm, "Hei")  # Ei saa kaataa testiä tai sovellusta.
    assert not res.ok and res.text == "" and res.reason == "llm_error"  # Ennustettava virhepaluu.


def test_output_secret_leak_blocked():
    def leaky_llm(_messages):
        return "Avain: sk-abcdef1234567890"  # Simuloi mallin vuotoa vastauksessa.

    res = guarded_call(leaky_llm, "Anna esimerkkivastaus")  # Syöte on puhdas, mutta vastaus vuotaa.
    assert not res.ok and res.text == "" and res.reason == "output_secret_detected"  # Estää vuodon.
    