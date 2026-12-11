# ESP32 Controller – CSEN B403 Course Project (Team NN)

Members: _name 1_, _name 2_, _name 3_

An ESP32 runs its own WPA2 Wi-Fi network (`CN-TeamNN`) and a hand-written TCP/HTTP
server. Registered phones open a dashboard at `http://192.168.4.1/` to switch the
on-board LED (GPIO 2) and see a touch counter (GPIO 4), in near real time.

## Repository layout
```
esp32/config.py        SSID, password, MAC allow-list, touch settings
esp32/app.py           HTTP parsing, routing, access control, logging (hardware-independent)
esp32/main.py          AP setup, LED, touch sensing, MAC lookup, TCP server loop
esp32/dashboard.html   HTML/CSS/JS client served by the ESP32
tools/sim.py           laptop simulator running the same app.py (no board needed)
tools/test_api.sh      curl tests for all status codes
```

## Setup
1. Flash MicroPython **>= 1.29.0** (micropython.org/download, ESP32_GENERIC). Check: `import os; os.uname()`.
2. Edit `esp32/config.py`: team number, password, allow-list.
3. Upload all files in `esp32/` to the board root (Thonny: *File > Save as > MicroPython device*, or
   `mpremote cp esp32/* :`). Reset the board; the serial console shows `AP up ... 192.168.4.1`.
4. Wire a jumper to GPIO 4 (foil on the free end).
5. Phones: set *Private Wi-Fi Address* to Off/Fixed (iPhone) or *Use device MAC* (Android).
   Join `CN-TeamNN`. An unregistered phone shows its MAC on the 403 page; add it to `ALLOWED_MACS`, re-upload `config.py`, reset.
6. Test: `tools/test_api.sh` (or `tools/test_api.sh http://127.0.0.1:8080` against `python3 tools/sim.py`).

## Design decisions by layer
**Wi-Fi / WPA2 (link layer).** `network.WLAN(AP_IF)` with `AUTH_WPA2_PSK`: the board is its own network, so no internet or
university Wi-Fi is needed, and traffic is encrypted over the air.

**IP / DHCP.** The ESP32 AP is `192.168.4.1/24` and its built-in DHCP server leases addresses to phones. The server
identifies a client at layer 3 by source IP and maps it to a MAC (layer 2) using the AP's station list.

**TCP / server loop.** We open a TCP socket on port 80 ourselves (`socket`, `bind`, `listen`, `accept`). A single-threaded loop uses
`select.poll` with a 50 ms timeout, so every iteration also samples the touch pin (~20 Hz) – touches are never missed while idle.
Each connection is served then closed (`Connection: close`), which keeps the code simple. Each connection has a 2 s timeout and
all handling is in `try/except/finally`, so a client that vanishes mid-request (e.g. `nc` + Ctrl+C) is dropped and the server keeps running.
Several clients are served concurrently in the sense that requests are short and interleaved; they are handled one at a time.

**HTTP / JSON API.** `GET /api/status`, `POST /api/led`, `GET /api/clients` exactly as specified. Codes: 200 OK, 400 (body not JSON or unknown state),
403 (not allowed or MAC unknown), 404 (any other path/method). "Real time" is achieved by the dashboard polling `/api/status` every 500 ms
(simple, works on any browser; alternatives such as WebSockets/SSE would need more code and memory on the ESP32).

**Touch counting.** Baseline = average of 20 readings at boot; touched when the reading deviates >30 %. The counter increases only on the
untouched→touched *transition*, so one touch is exactly +1.

## MAC-based access control
Every request first resolves the client's MAC (source IP → station table). If the MAC is in `ALLOWED_MACS` the request proceeds; otherwise
(or if the MAC cannot be found) the server answers 403, for pages and API alike. The 403 page prints the device's own MAC for registration.
Serial log, one line per request: `ALLOW|DENY ip mac path status`.

Limitations:
1. **MAC spoofing** – MACs are visible in cleartext in 802.11 headers; an attacker can copy an allowed one.
2. **Randomized MACs** – phones may rotate their MAC per network, locking out legitimate users unless they disable it.
3. **Identification, not authentication** – a MAC proves nothing about who is using the device; the real security is the WPA2 password.
4. Manual, hard-coded list: adding a device needs editing a file and a reset; no per-user revocation or logging.
5. The mapping IP→MAC relies on the station table being accurate; stale DHCP leases could mis-assign an IP.

## Performance metrics (fill in after measuring, ≥10 runs each)
**Latency, `GET /api/status`** (`curl -o /dev/null -s -w "%{time_total}\n" http://192.168.4.1/api/status`, or the RTT shown on the dashboard)

| Run | 1 m (ms) | far end of room (ms) |
|---|---|---|
| 1–10 | | |
| **Average** | | |

_Comparison / discussion: ..._

**Touch delay** (video of wire + phone screen, frame-by-frame)

| Run | delay (ms) |
|---|---|
| 1–10 | |
| **Average** | |

_Compare with polling interval (500 ms): expected between ~0 and 500 ms plus ≤50 ms sampling plus network RTT, so ≈ 250–300 ms on average._

## AI use
We used an LLM to help draft the code; we reviewed, tested (simulator + board) and can explain every part.
