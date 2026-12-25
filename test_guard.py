from ai_guard import GuardConfig, guarded_call, validate_input


def test_invalid_type_rejected():
    res = validate_input(None) 
    assert not res.ok and res.reason == "invalid_type" 


def test_empty_input_rejected():
    res = validate_input("   \n\t  ")  
    assert not res.ok and res.reason == "empty_input" 

def test_too_long_input_rejected():
    cfg = GuardConfig(max_chars=20)  
    res = validate_input("x" * 21, cfg)  
    assert not res.ok and res.reason == "too_long" 


def test_secret_leak_blocked():
    res = validate_input("Tässä avain: sk-1234567890abcdef")  
    assert not res.ok and res.reason == "secret_detected"  


def test_normal_call_succeeds():
    captured = {}  

    def fake_llm(messages):
        captured["messages"] = messages  
        return "  OK vastaus  "  

    res = guarded_call(fake_llm, "  Moi  ")  
    assert res.ok and res.text == "OK vastaus" and res.reason == "ok"
    assert captured["messages"][0]["role"] == "system"  


def test_llm_exception_returns_safe_result():
    def broken_llm(_messages):
        raise RuntimeError("timeout")  

    res = guarded_call(broken_llm, "Hei")  
    assert not res.ok and res.text == "" and res.reason == "llm_error"  


def test_output_secret_leak_blocked():
    def leaky_llm(_messages):
        return "Avain: sk-abcdef1234567890" 

    res = guarded_call(leaky_llm, "Anna esimerkkivastaus")  
    assert not res.ok and res.text == "" and res.reason == "output_secret_detected"  


def test_output_too_long_blocked():
    cfg = GuardConfig(max_output_chars=10)  

    def long_llm(_messages):
        return "x" * 11  

    res = guarded_call(long_llm, "Hei", config=cfg)  
    assert not res.ok and res.text == "" and res.reason == "output_too_long" 

def test_pii_email_blocked_in_default_mode():
    res = validate_input("Ota yhteyttä: testi@esimerkki.fi")
    assert not res.ok and res.reason == "pii_detected"


def test_pii_email_and_secret_redacted_in_redact_mode():
    cfg = GuardConfig(mode="redact")
    res = validate_input("Maili testi@esimerkki.fi ja avain sk-1234567890abcdef", cfg)
    assert res.ok
    assert res.redacted
    assert res.reason == "redacted"
    assert "[REDACTED_EMAIL]" in res.text
    assert "[REDACTED_SECRET]" in res.text


def test_output_pii_blocked_in_default_mode():
    def leaky_llm(_messages):
        return "Soita numeroon +358 40 123 4567"

    res = guarded_call(leaky_llm, "Anna puhelinnumero")
    assert not res.ok and res.reason == "output_pii_detected"


def test_output_redacted_in_redact_mode():
    cfg = GuardConfig(mode="redact")

    def leaky_llm(_messages):
        return "Vastaus: testi@esimerkki.fi"

    res = guarded_call(leaky_llm, "Hei", config=cfg)
    assert res.ok
    assert res.redacted
    assert res.reason == "output_redacted"
    assert "[REDACTED_EMAIL]" in res.text
    