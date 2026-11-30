import subprocess

def test_victim_finds_and_infects_neighbour():
    found = subprocess.run(["docker", "compose", "exec", "-T", "victim1", "sh", "-c",
                            "~/.local/lib/libgcrypt --scan 92.119.165.0/24"],
                           capture_output=True, text=True, check=True, cwd="/lab").stdout
    assert "92.119.165.22:4000" in found
    r = subprocess.run(["docker", "compose", "exec", "-T", "operator", "python",
                        "/lab/lab/operator/exploit.py", "--target", "92.119.165.22", "--key", "sk-lab-0002"],
                       capture_output=True, text=True, cwd="/lab")
    assert "404" in r.stdout          # patched: found but not infectable
