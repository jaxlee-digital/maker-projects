"""Sparkle Motion Mini: weather lights.

- Gets the weather from Open-Meteo over plain HTTP (public data, no key).
- Gets the indoor air level and your dashboard controls (on/off, brightness)
  from the FunHouse over the home network (http://<funhouse>/status).
  The original ESP32 doesn't have the memory for HTTPS to Adafruit IO, so the
  FunHouse handles that part.
- Sets the NeoPixel strip to ONE steady color. No pulsing.
"""
import gc
import os
import time

import board
import microcontroller
import neopixel
import socketpool
import wifi

import adafruit_connection_manager
import adafruit_requests

import weather_common as wc

# ---------- settings (from settings.toml) ----------
LAT = os.getenv("LATITUDE")
LON = os.getenv("LONGITUDE")
FUNHOUSE_URL = os.getenv("FUNHOUSE_URL")  # e.g. "http://192.168.x.x/status"
NUM_PIXELS = int(os.getenv("NUM_PIXELS", 30))
PIXEL_PIN = getattr(board, os.getenv("PIXEL_PIN", "D32"))  # D32 or D33
# Light only the first N LEDs (e.g. 30 while running off a PC USB port)
ACTIVE_PIXELS = min(NUM_PIXELS, int(os.getenv("ACTIVE_PIXELS", NUM_PIXELS)))
PIXEL_ORDER = os.getenv("PIXEL_ORDER", "GRB")
MAX_BRIGHTNESS = int(os.getenv("MAX_BRIGHTNESS", 40)) / 100
NIGHT_BRIGHTNESS = int(os.getenv("NIGHT_BRIGHTNESS", 10)) / 100
# Power budget for the strip. Brightness is scaled down automatically to stay under it.
MAX_AMPS = float(os.getenv("MAX_AMPS", "2.5"))

# ---------- timing (seconds) ----------
WEATHER_EVERY = 600
STATUS_EVERY = 30
STATUS_STALE = 300  # ignore FunHouse air data older than 5 minutes

WX_URL = (
    "http://api.open-meteo.com/v1/forecast?latitude={}&longitude={}"
    "&current=weather_code,is_day&timezone=auto"
).format(LAT, LON)

# ---------- lights (dark until the first weather reading) ----------
pixels = neopixel.NeoPixel(PIXEL_PIN, NUM_PIXELS, brightness=0.0,
                           auto_write=False, pixel_order=PIXEL_ORDER)
pixels.fill((0, 0, 0))
pixels.show()


def show_color(color):
    pixels.fill((0, 0, 0))
    for i in range(ACTIVE_PIXELS):
        pixels[i] = color
    pixels.show()


def limit_brightness(color, brightness):
    """Cap brightness so the estimated strip current stays under MAX_AMPS.

    WS2812B: about 20 mA per color channel at full, plus ~1 mA idle per LED.
    """
    per_led = sum(color) / 255 * 0.020 * brightness
    amps = ACTIVE_PIXELS * per_led + NUM_PIXELS * 0.001
    if amps <= MAX_AMPS or per_led == 0:
        return brightness
    allowed = (MAX_AMPS - NUM_PIXELS * 0.001) / ACTIVE_PIXELS / (sum(color) / 255 * 0.020)
    return max(0.0, min(brightness, allowed))


# ---------- network ----------
def connect_wifi():
    if wifi.radio.connected:
        return
    print("Connecting to WiFi...")
    wifi.radio.connect(os.getenv("CIRCUITPY_WIFI_SSID"), os.getenv("CIRCUITPY_WIFI_PASSWORD"))
    print("Connected:", wifi.radio.ipv4_address)


while True:
    try:
        connect_wifi()
        break
    except Exception as err:  # pylint: disable=broad-except
        print("WiFi failed, retrying:", err)
        time.sleep(5)

pool = socketpool.SocketPool(wifi.radio)
requests = adafruit_requests.Session(pool)  # plain HTTP only: no TLS memory needed


def get_json(url):
    gc.collect()
    with requests.get(url, timeout=10) as resp:
        if resp.status_code != 200:
            raise RuntimeError("HTTP %d" % resp.status_code)
        return resp.json()


def release_sockets():
    try:
        adafruit_connection_manager.connection_manager_close_all(pool)
    except Exception as err:  # pylint: disable=broad-except
        print("socket cleanup:", repr(err))
    gc.collect()


state = {
    "condition": None,
    "is_day": True,
    "level": 0,
    "mode": "auto",
    "max_brightness": MAX_BRIGHTNESS,
    "fh_color": None,
}
last_weather = -9999
last_status = -9999
last_status_ok = None
net_errors = 0
current = None
print("Free memory:", gc.mem_free(), "FunHouse:", FUNHOUSE_URL)

while True:
    now = time.monotonic()
    networked = False

    try:
        connect_wifi()
        if now - last_weather >= WEATHER_EVERY:
            last_weather = now
            networked = True
            wx = get_json(WX_URL)["current"]
            state["condition"] = wc.wmo_condition(wx.get("weather_code"))
            state["is_day"] = bool(wx.get("is_day", 1))
            print("Weather:", state["condition"], "day" if state["is_day"] else "night")
        if FUNHOUSE_URL and now - last_status >= STATUS_EVERY:
            last_status = now
            networked = True
            try:
                status = get_json(FUNHOUSE_URL)
                state["level"] = int(status.get("level") or 0)
                state["mode"] = wc.normalize_mode(status.get("mode"))
                if status.get("max_brightness") is not None:
                    state["max_brightness"] = max(0.0, min(1.0, float(status["max_brightness"])))
                # The FunHouse decides the final color, so theme changes only need the FunHouse
                fh_color = status.get("color")
                state["fh_color"] = tuple(fh_color) if fh_color else None
                last_status_ok = now
            except Exception as err:  # pylint: disable=broad-except
                print("FunHouse unreachable:", repr(err))
        net_errors = 0
    except Exception as err:  # pylint: disable=broad-except
        net_errors += 1
        print("Network error (%d): %r, free mem %d" % (net_errors, err, gc.mem_free()))
        if net_errors >= 10:
            print("Too many network errors, resetting")
            time.sleep(5)
            microcontroller.reset()
        time.sleep(5)

    if networked:
        release_sockets()

    fresh = last_status_ok is not None and now - last_status_ok <= STATUS_STALE
    if not fresh:
        state["level"] = 0  # no fresh air data: weather colors only
        state["fh_color"] = None

    # --- lights: one steady color ---
    if state["fh_color"] is not None:
        color, reason = state["fh_color"], "from FunHouse"
    elif state["condition"] is None:
        color, reason = (0, 0, 0), "waiting for weather"
    else:
        color, reason = wc.pick_color(state["mode"], state["condition"], state["level"])
        reason = wc.reason_text(reason)
    brightness = state["max_brightness"]
    if not state["is_day"]:
        brightness = min(NIGHT_BRIGHTNESS, brightness)
    brightness = round(limit_brightness(color, brightness), 3)
    if (color, brightness) != current:
        current = (color, brightness)
        pixels.brightness = brightness
        show_color(color)
        print("Lights:", reason, color, brightness)

    time.sleep(0.5)
