import subprocess, resolver

def test_published_example():
    text = resolver.fetch("http://dropbox/ejejejdfbbebe/nodejs.org/refs/heads/main/static/dash.css")
    assert resolver.resolve(text) == "92.119.165.74"

def test_native_matches_python():
    src = "/lab/lab/dropbox/www/ejejejdfbbebe/nodejs.org/refs/heads/main/static/dash.css"
    subprocess.run(["gcc", "-O2", "-o", "/tmp/r", "/lab/lab/implant/resolver.c"], check=True)
    native = subprocess.run(["/tmp/r", src], capture_output=True, text=True, check=True).stdout.strip()
    assert native == resolver.resolve(open(src).read()) == "92.119.165.74"
