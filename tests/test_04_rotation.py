import hashlib, subprocess, resolver

SUPPORT = "/lab/lab/dropbox/www/ejejejdfbbebe/nodejs.org/refs/heads/main/static/dash.css"

def test_rotation_changes_ip_not_binary():
    original = open(SUPPORT).read()
    h0 = hashlib.sha256(open("/lab/lab/implant/libgcrypt", "rb").read()).hexdigest()
    try:
        assert resolver.resolve(original) == "92.119.165.74"
        subprocess.run(["python", "/lab/lab/operator/rotate.py", "--anchor", "2", "--word", "glass"], check=True)
        assert resolver.resolve(open(SUPPORT).read()) == "92.119.165.201"
        assert hashlib.sha256(open("/lab/lab/implant/libgcrypt", "rb").read()).hexdigest() == h0
    finally:
        # Rotate back so the dead drop keeps resolving to the C2 for later tests.
        open(SUPPORT, "w").write(original)
