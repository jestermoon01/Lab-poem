import pytest, resolver

def test_four_words():
    text = resolver.fetch("http://dropbox/ejejejdfbbebe/nodejs.org/refs/heads/main/static/dash.css")
    assert resolver.extract_poem_phrase_field(text) == {
        1: "decryption", 2: "string", 3: "driver", 4: "diode"}

@pytest.mark.parametrize("broken", [
    "In the silent hum of cable, decryption",          # anchor 2/3/4 gone
    "In the silent hum of cable decryption, x",        # no space before comma -> rule 3
    "Beyond the wall of glass, driver and the diode of distant servers"
    " each pulse of the wire is a string threading",   # rule 4 loses "the"
])
def test_fails_closed(broken):
    with pytest.raises(resolver.ResolutionError):
        resolver.resolve(broken)
