import subprocess, time
from conftest import beacons

def test_no_beacon_after_restart():
    subprocess.run(["docker", "compose", "restart", "victim1"], check=True, cwd="/lab")
    n = len(beacons()); time.sleep(45)
    assert len(beacons()) == n, "beacon resumed: a persistence mechanism exists"

def test_persist_via_profile_d():
    subprocess.run(["docker", "compose", "exec", "-T", "victim1",
                    "sh", "-c", "~/.local/lib/libgcrypt --install-persist"], cwd="/lab")
    subprocess.run(["docker", "compose", "exec", "-T", "victim1", "sh", "-lc", "true"], cwd="/lab")
    n = len(beacons()); deadline = time.time() + 60
    while time.time() < deadline and len(beacons()) == n:
        time.sleep(2)
    assert len(beacons()) > n
