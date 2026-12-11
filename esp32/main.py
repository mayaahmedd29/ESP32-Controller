"""ESP32 firmware: WPA2 access point + hand-written TCP/HTTP server (MicroPython)."""
import network, socket, select, time
from machine import Pin, TouchPad
import config, app

# ---------- Layer 2/3: Wi-Fi access point (DHCP server is built in) ----------
ap = network.WLAN(network.AP_IF)
ap.config(essid=config.SSID, password=config.PASSWORD, authmode=network.AUTH_WPA2_PSK)
ap.active(True)
while not ap.active():
    time.sleep_ms(100)
print("AP up:", config.SSID, ap.ifconfig())          # expect 192.168.4.1


def fmt_mac(b):
    return ":".join("%02x" % x for x in b)


def fmt_ip(v):
    if isinstance(v, str):
        return v
    if isinstance(v, (bytes, bytearray)) and len(v) == 4:
        return ".".join(str(x) for x in v)
    return None


class Device:
    def __init__(self):
        self.led_pin = Pin(2, Pin.OUT)
        self.led = False
        self.led_pin.value(0)
        self.touches = 0
        self.tp = TouchPad(Pin(config.TOUCH_GPIO))
        # baseline measured at boot with nobody touching the wire
        self.baseline = sum(self.tp.read() for _ in range(20)) / 20
        self.was_touched = False
        self.ip_to_mac = {}
        print("touch baseline:", self.baseline)

    def set_led(self, on):
        self.led = on
        self.led_pin.value(1 if on else 0)

    def poll_touch(self):
        """Call ~10+ times/s. Counts only the untouched->touched transition."""
        v = self.tp.read()
        touched = abs(v - self.baseline) > config.TOUCH_THRESHOLD * self.baseline
        if touched and not self.was_touched:
            self.touches += 1
            print("touch #", self.touches, "reading", v)
        self.was_touched = touched

    # ---------- MAC <-> IP mapping ----------
    def stations(self):
        """[(mac, ip_or_None)] for every device associated to the AP.
        NOTE: the exact shape returned by ap.status('stations') depends on the
        MicroPython version; verify on the board (see README) and adapt here."""
        out = []
        try:
            for s in ap.status("stations"):
                if isinstance(s, (bytes, bytearray)):
                    out.append((fmt_mac(s), None))
                else:
                    ip = fmt_ip(s[1]) if len(s) > 1 else None
                    out.append((fmt_mac(s[0]), ip))
        except Exception as e:
            print("station lookup failed:", e)
        return out

    def refresh_map(self):
        st = self.stations()
        macs = [m for m, _ in st]
        # forget devices that left
        self.ip_to_mac = {i: m for i, m in self.ip_to_mac.items() if m in macs}
        for m, ip in st:
            if ip:
                self.ip_to_mac[ip] = m
        return st

    def mac_for_ip(self, ip):
        st = self.refresh_map()
        if ip in self.ip_to_mac:
            return self.ip_to_mac[ip]
        # Fallback by elimination: if exactly one associated MAC is not yet
        # mapped to an IP, it must be this client. Otherwise: unknown (=> 403).
        unmapped = [m for m, _ in st if m not in self.ip_to_mac.values()]
        if len(unmapped) == 1:
            self.ip_to_mac[ip] = unmapped[0]
            return unmapped[0]
        return None

    def clients(self):
        st = self.refresh_map()
        rev = {m: i for i, m in self.ip_to_mac.items()}
        return [{"mac": m, "ip": rev.get(m, "unknown"),
                 "allowed": app.allowed(m)} for m, _ in st]


dev = Device()

# ---------- Layer 4: TCP server on port 80 (our own, on raw sockets) ----------
srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.bind(("0.0.0.0", config.PORT))
srv.listen(5)
poller = select.poll()
poller.register(srv, select.POLLIN)
print("HTTP server listening on port", config.PORT)

while True:
    dev.poll_touch()                       # touch pin sampled every loop (~20 Hz)
    if poller.poll(50):                    # wait up to 50 ms for a new connection
        try:
            conn, addr = srv.accept()
            app.serve(conn, addr[0], dev)  # one request per connection, then close
        except Exception as e:
            print("accept error:", e)
