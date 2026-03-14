from taskmining.recorder.privacy import anonymise_keystroke, should_block_app


def test_anonymise_regular_key():
    assert anonymise_keystroke("a") == "*"
    assert anonymise_keystroke("Z") == "*"
    assert anonymise_keystroke("5") == "*"


def test_anonymise_preserves_special_keys():
    assert anonymise_keystroke("Key.enter") == "Key.enter"
    assert anonymise_keystroke("Key.tab") == "Key.tab"
    assert anonymise_keystroke("Key.escape") == "Key.escape"
    assert anonymise_keystroke("Key.cmd") == "Key.cmd"
    assert anonymise_keystroke("Key.shift") == "Key.shift"


def test_should_block_app(monkeypatch):
    monkeypatch.setattr(
        "taskmining.recorder.privacy.settings",
        type("S", (), {"blocked_apps": ["1Password", "KeyChain"]})(),
    )
    assert should_block_app("1Password") is True
    assert should_block_app("1password") is True  # case insensitive
    assert should_block_app("Google Chrome") is False
    assert should_block_app(None) is False
