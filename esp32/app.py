"""Hardware-independent server logic: HTTP parsing, routing, access control.

Runs unchanged on the ESP32 (MicroPython) and on a laptop (CPython, see
tools/sim.py), so it can be tested before the board arrives.
The `dev` object supplies hardware: led, touches, mac_for_ip(ip), clients(), set_led(on).
"""
import json
import config

REASONS = {200: "OK", 400: "Bad Request", 403: "Forbidden", 404: "Not Found"}


def make_response(status, body, ctype="application/json"):
    """Build a full HTTP/1.1 response. Connection: close keeps the server simple."""
    if not isinstance(body, bytes):
        body = body.encode()
    head = ("HTTP/1.1 %d %s\r\nContent-Type: %s\r\nContent-Length: %d\r\n"
            "Cache-Control: no-store\r\nConnection: close\r\n\r\n"
            % (status, REASONS[status], ctype, len(body)))
    return head.encode() + body


def allowed(mac):
    return mac is not None and mac.lower() in config.ALLOWED_MACS


def forbidden_page(mac):
    return ("<!doctype html><meta name=viewport content='width=device-width'>"
            "<body style='font-family:sans-serif;text-align:center;padding:2em'>"
            "<h1>403 Forbidden</h1><p>This device is not registered.</p>"
            "<p>Your MAC address:</p><h2>%s</h2>"
            "<p>Give it to the team to be added to the allow-list.</p></body>"
            % (mac if mac else "unknown"))


def load_dashboard():
    with open("dashboard.html", "rb") as f:
        return f.read()


def route(method, path, body, mac, dev):
    """Return (status, response_bytes). Access control runs FIRST, for pages and API."""
    if not allowed(mac):                       # unknown MAC => refuse (fail closed)
        return 403, make_response(403, forbidden_page(mac), "text/html")

    path = path.split("?")[0]

    if method == "GET" and path == "/":
        return 200, make_response(200, load_dashboard(), "text/html")

    if method == "GET" and path == "/api/status":
        return 200, make_response(200, json.dumps(
            {"led": "on" if dev.led else "off", "touches": dev.touches}))

    if method == "GET" and path == "/api/clients":
        return 200, make_response(200, json.dumps(dev.clients()))

    if method == "POST" and path == "/api/led":
        try:
            data = json.loads(body.decode())
            state = data["state"]
        except Exception:                      # not JSON / not an object / no "state"
            return 400, make_response(400, json.dumps({"error": "body must be JSON with a state"}))
        if state not in ("on", "off"):
            return 400, make_response(400, json.dumps({"error": "state must be 'on' or 'off'"}))
        dev.set_led(state == "on")
        return 200, make_response(200, json.dumps({"led": state}))

    return 404, make_response(404, json.dumps({"error": "not found"}))


def read_request(conn):
    """Read one HTTP request: headers, then Content-Length bytes of body.
    Returns (method, path, body) or None if the client vanished / sent garbage."""
    data = b""
    while b"\r\n\r\n" not in data:
        chunk = conn.recv(512)
        if not chunk:                          # client closed mid-request
            return None
        data += chunk
        if len(data) > 4096:
            return None
    head, _, body = data.partition(b"\r\n\r\n")
    lines = head.decode().split("\r\n")
    parts = lines[0].split(" ")
    if len(parts) < 2:
        return None
    clen = 0
    for line in lines[1:]:
        if line.lower().startswith("content-length:"):
            clen = int(line.split(":", 1)[1].strip())
    while len(body) < clen:
        chunk = conn.recv(512)
        if not chunk:
            return None
        body += chunk
    return parts[0], parts[1], body


def serve(conn, ip, dev):
    """Handle one connection. Never raises: a bad client must not stop the server."""
    try:
        conn.settimeout(2)                     # a stalled client can't block us for long
        req = read_request(conn)
        if req is None:
            print("DROP", ip, "(incomplete request)")
            return
        method, path, body = req
        mac = dev.mac_for_ip(ip)
        status, resp = route(method, path, body, mac, dev)
        send = conn.sendall if hasattr(conn, "sendall") else conn.write
        send(resp)
        print("%s %s %s %s %s" % ("DENY" if status == 403 else "ALLOW",
                                  ip, mac or "unknown", path, status))
    except Exception as e:
        print("ERR", ip, repr(e))
    finally:
        try:
            conn.close()
        except Exception:
            pass
