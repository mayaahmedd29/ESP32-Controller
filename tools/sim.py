"""Laptop simulator: runs the SAME esp32/app.py logic on CPython, no hardware needed.
  python3 tools/sim.py            (serves on http://127.0.0.1:8080)
Fake MAC table is keyed by source IP:
  127.0.0.1 -> allowed phone,  127.0.0.2 -> unregistered device (use: curl --interface 127.0.0.2)
Press Enter in this terminal to simulate a touch."""
import os, sys, socket, threading
here = os.path.dirname(os.path.abspath(__file__))
os.chdir(os.path.join(here, "..", "esp32"))
sys.path.insert(0, os.getcwd())
import config, app
config.ALLOWED_MACS = ["aa:bb:cc:00:00:01"]


class FakeDev:
    led, touches = False, 0
    macs = {"127.0.0.1": "aa:bb:cc:00:00:01", "127.0.0.2": "de:ad:be:ef:00:02"}
    def set_led(self, on): self.led = on; print("LED", "ON" if on else "OFF")
    def mac_for_ip(self, ip): return self.macs.get(ip)       # None => refused
    def clients(self):
        return [{"mac": m, "ip": i, "allowed": app.allowed(m)} for i, m in self.macs.items()]

dev = FakeDev()
def touch_loop():
    for _ in sys.stdin:
        dev.touches += 1; print("touch #", dev.touches)
threading.Thread(target=touch_loop, daemon=True).start()

s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(("0.0.0.0", 8080)); s.listen(5); print("sim on :8080")
while True:
    c, a = s.accept()
    threading.Thread(target=app.serve, args=(c, a[0], dev), daemon=True).start()
