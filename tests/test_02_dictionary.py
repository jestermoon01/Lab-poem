import pytest, resolver

def test_known_bytes():
    assert [resolver.to_octet(w) for w in ("driver", "diode", "decryption", "string")] \
        == [92, 119, 165, 74]

def test_unknown_word_rejected():
    with pytest.raises(resolver.ResolutionError):
        resolver.to_octet("nonexistent")

def test_decoys_do_not_collide():
    payload = {"driver", "diode", "decryption", "string"}
    payload_bytes = {resolver.DICTIONARY[w] for w in payload}
    decoys = {"salt", "cable", "glass", "wire", "paper", "hum", "dust",
              "handshake", "noise", "room", "dark", "fans", "wall", "key", "door"}
    assert len(resolver.DICTIONARY) > 4
    assert payload_bytes.isdisjoint({resolver.DICTIONARY[d] for d in decoys})
