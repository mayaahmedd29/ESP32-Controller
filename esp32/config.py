# ---- Team configuration: edit these ----
SSID = "CN-Team01"          # CN-TeamNN, NN = your team number
PASSWORD = "team01pass"     # WPA2 needs >= 8 characters
PORT = 80

# Allow-list: lowercase MACs. Add the TA's phone here during the demo.
# The 403 page shows each device's own MAC so it can be copied here.
ALLOWED_MACS = [
    "aa:bb:cc:00:00:01",   # phone 1 (member A)
    "aa:bb:cc:00:00:02",   # phone 2 (member B)
    "aa:bb:cc:00:00:03",   # phone 3 / laptop (member C)
]

# Touch sensing
TOUCH_GPIO = 4
TOUCH_THRESHOLD = 0.30      # touched when reading deviates >30% from baseline
