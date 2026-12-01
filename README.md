# poellm-lab

A runnable, offline, rootless Docker lab that reproduces the **PoeLLM dead-drop
resolver** bit-for-bit against the published example, then tests every other
claim from the report as a hypothesis you can falsify.

## The mechanism (six lines)

The implant fetches a public "stylesheet" (`dash.css`, a poem titled *On the
Nature of Connection*) from the drop box → four fixed phrases ("anchors") locate
four words → each word is looked up in a hardcoded word→byte dictionary → the
four bytes are assembled in the order **anchor 3, 4, 1, 2** → that is the C2
IPv4 (`driver`/`diode`/`decryption`/`string` → **92.119.165.74**). Rotating the
C2 = editing four words in a public file; the binary never changes.

The resolver is the only part of PoeLLM reproduced faithfully. Everything else
(LiteLLM MCP RCE, implant, miner, scanner) is a safe stand-in or a mock.

## What this is and is not

* **Is:** an offline lab where a mock LiteLLM exposes the vulnerable MCP preview
  endpoint, an operator forges the POST, a "safe malware" resolves the C2 through
  a real dead drop, beacons, gives a shell, scans, exfiltrates, and self-updates.
  Every stage has a test.
* **Is not:** a real miner (CPU burn instead of XMRig), a real ELF implant
  (Python, plus a C resolver for the native check), or a real LiteLLM (mock with
  the same request contract).
* **Safety:** no `--privileged`, no host mounts except `./out`, all ports bound to
  `127.0.0.1`, no egress needed (the drop box is local), the payload writes only
  under `$HOME` inside a throwaway container. The `operator` container mounts the
  Docker socket **only** so tests 07/08/09 can shell out to `docker compose`.

## Layout

```
poellm-lab/
├── docker-compose.yml          # 92.119.165.0/24 bridge; C2 pinned at .74
├── Makefile
├── out/                        # logs, pcap, exfil (git-ignored)
├── lab/
│   ├── dropbox/                # nginx dead drop serving dash.css
│   ├── c2/                     # stdlib C2: 81 payload, 3778 beacon, 5001 shell,
│   │                           #   5002 update, 9999 exfil
│   ├── victim/                 # mock LiteLLM (4000) + Gotenberg stub (3000)
│   ├── operator/               # forged POST, rotation, pytest runner
│   └── implant/                # resolver.py, resolver.c, libgcrypt (safe implant)
├── tests/                      # conftest + test_01 .. test_09
└── detections/                 # poellm.bpf, suricata.rules, sigma.yml
```

## Quick start

```bash
make up
docker compose exec victim1 sh -c 'mkdir -p ~/.local/lib ~/.local/share'
make infect                 # forged POST -> stager -> implant -> beacon
sleep 25 && make beacons    # >= 1
make verify                 # full suite
```

Expected: `make infect` prints `[200]` and `installed /root/.local/lib/libgcrypt`;
the resolver writes `92.119.165.74` to the log; the beacon lands on `3778`;
`out/c2.log` holds `download`, `beacon`, `shell-cmd`, `exfil` events;
`out/capture.pcap` opens in Wireshark with the `GET .../dash.css` preceding
every beacon.

Rotation (C2 changes, binary hash does not):

```bash
make rotate        # C2 -> 92.119.165.201, implant sha256 unchanged
make beacons       # keeps climbing, to a new address, same process
```

## Hypotheses under test

| ID | Hypothesis | Test | Pass criterion |
| --- | --- | --- | --- |
| H1 | Support fetched from a public trusted host | pcap + nginx log | `GET .../dash.css` precedes every resolution |
| H2 | Four fixed anchors, exact comma/`the` rules | test_01 | 4 words extracted; malformed poem fails closed |
| H3 | Word→byte dict, byte order 3-4-1-2 | test_02, test_03 | `92.119.165.74`; C resolver agrees with Python |
| H4 | Address only in memory, never in the binary | test_04 | Import sha256 identical before/after rotation |
| H5 | Authenticated command execution | test_05 | `id` output returned; no key → 401 |
| H6 | Patching removes the entry point | test_05 (victim2) | 404, no execution |
| H7 | No persistence mechanism exists | test_07 | Beacon absent after restart |
| H8 | Exfil is a capability, not an objective | test_08 | tar reaches 9999, sha256 matches |
| H9 | Victim becomes scanner → worm growth | test_09 | victim1 finds (but cannot infect) victim2 |
| H10 | Blocklists are short-lived | rotate twice, replay | old IP dead, new IP live |

## Persistence & privilege escalation

* **Privilege escalation:** the forged `POST /mcp-rest/test/connection` is an
  *authenticated* LiteLLM MCP **preview** feature, but it runs `command`/`args`
  as the service account — and the mock runs as **root**, so a normal API key
  yields a UID-0 shell. Test by `curl`-ing the endpoint with
  `"args": ["-c","id"]` and reading `uid=0(root)` in `stdout` (see `test_05`);
  a missing key → `401`, a patched target → `404`.
* **Persistence:** `libgcrypt --install-persist` drops two root-owned hooks —
  `/etc/profile.d/00-libgcrypt.sh` (login-shell relaunch) and
  `/etc/cron.d/libgcrypt` (`*/5 * * * * root … --loop`). Exercised by `test_07`.
* Minimal, runnable code for every technique (resolution, privesc, persistence,
  beacon, shell, exfil, self-update, rotation, scan) is in the run report, §7.3.

## Two things to know

1. **Poem fix (rule 3).** The resolver's rule 3 requires the comma to be
   space-preceded (`beyond the wall of glass and cooling fans , driver`). The
   resolver code is kept bit-for-bit as specified; the re-created poem carries
   the required space so it resolves to `92.119.165.74`.
2. **Two lab assumptions**, both load-bearing and both overridable in
   `libgcrypt`: re-resolution on every cycle (A2 — makes live rotation and H4
   testable), and a TCP line protocol on `3778` (A1 — the report names the port
   but not the transport).

## Run report & C2

* `REPORT-poellm-lab.md` — the run report: assumptions, the GitHub poem commit
  used, results, the evasion analysis, **how the C2 works end to end (§6)**, a
  **persistence + privilege-escalation guide with minimal code per technique
  (§7)**, and **how to stand a C2 up on a VPS or Raspberry Pi (§8)**.
* `c2-host/dashboard.py` — single-file operator dashboard (dead drop + C2 + VM
  control); `c2-host/c2_host.py` — standalone C2 listeners.

## Publication

This lab is published at `https://github.com/jestermoon01/Lab-poem` (branch
`main`).

The poem lives at
`lab/dropbox/www/ejejejdfbbebe/nodejs.org/refs/heads/main/static/dash.css` and is
mirrored to `https://github.com/jestermoon01/poem` (branch `main`) at the same
path, so the "public support" is a real, editable dead drop. Rotating the C2 is
a one-word edit in that file — no redeploy, no image rebuild.
