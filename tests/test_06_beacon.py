import json, time
from conftest import beacons

def test_beacon_arrives_and_is_small():
    deadline = time.time() + 60
    while time.time() < deadline and not beacons():
        time.sleep(2)
    assert beacons(), "no beacon within 60s"
    b = json.loads(beacons()[-1])
    assert b["port"] == 3778 and len(b["body"]) <= 512
