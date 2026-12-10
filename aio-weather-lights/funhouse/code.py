"""FunHouse: indoor air hub for the weather lights.

- Reads PM2.5/PM10 (PMSA003I) and CO2/temp/humidity (SCD-30) over STEMMA QT.
- Gets outdoor temperature + AQI from Open-Meteo (free, no key).
- Logs everything to Adafruit IO in ONE batched request every 2 minutes.
- Reads the light-mode / light-brightness dashboard controls.
- Shows the readings on its screen.
- Serves http://<funhouse-ip>/status on the home network so the Sparkle Motion
  Mini (which is too memory-tight for HTTPS) knows the air level and controls.
"""
import gc
import os
import ssl
import time

import board
import busio
import displayio
import socketpool
import terminalio
import wifi

import adafruit_dotstar
import adafruit_requests
import adafruit_scd30
from adafruit_display_text import label
from adafruit_httpserver import JSONResponse, Server
from adafruit_pm25.i2c import PM25_I2C

import weather_common as wc

# ---------- settings (settings.toml) ----------
AIO_USER = os.getenv("ADAFRUIT_AIO_USERNAME")
AIO_KEY = os.getenv("ADAFRUIT_AIO_KEY")
LAT = os.getenv("LATITUDE")
LON = os.getenv("LONGITUDE")
DEFAULT_BRIGHTNESS = int(os.getenv("MAX_BRIGHTNESS", 40)) / 100

# ---------- timing (seconds) ----------
SENSOR_EVERY = 5
PUBLISH_EVERY = 120
WEATHER_EVERY = 600
MODE_EVERY = 60
SCREEN_EVERY = 2

AIO_BASE = "https://io.adafruit.com/api/v2/" + AIO_USER
AIO_HEADERS = {"X-AIO-Key": AIO_KEY, "Content-Type": "application/json"}
WX_URL = (
    "http://api.open-meteo.com/v1/forecast?latitude={}&longitude={}"
    "&current=weather_code,is_day,temperature_2m"
    "&temperature_unit=fahrenheit&timezone=auto"
).format(LAT, LON)
AQ_URL = (
    "http://air-quality-api.open-meteo.com/v1/air-quality"
    "?latitude={}&longitude={}&current=us_aqi"
).format(LAT, LON)

# ---------- screen ----------
display = board.DISPLAY
root = displayio.Group()
display.root_group = root


def text(x, y, scale=2, color=0xFFFFFF, value=" "):
    lbl = label.Label(terminalio.FONT, text=value, color=color, scale=scale,
                      anchor_point=(0, 0), anchored_position=(x, y))
    root.append(lbl)
    return lbl


text(6, 2, 2, 0x88CCFF, "Indoor air")
t_co2 = text(6, 26, 3, value="CO2 --")
t_co2_label = text(6, 62, 2, 0xCCCCCC)
t_pm = text(6, 86, 3, value="PM2.5 --")
t_pm_label = text(6, 122, 2, 0xCCCCCC)
t_rh = text(6, 148, 2, value="RH --")
t_out = text(6, 174, 2, 0x88CCFF)
t_temps = text(6, 200, 2)
t_status = text(6, 228, 1, 0x888888, "Starting...")


def status(msg):
    print(msg)
    t_status.text = str(msg)[:38]


# ---------- status LEDs (the 5 DotStars on top), steady colors only ----------
# Order: CO2, indoor AQI (PM2.5), humidity, outdoor AQI, overall (worst of the four)
leds = adafruit_dotstar.DotStar(board.DOTSTAR_CLOCK, board.DOTSTAR_DATA, 5,
                                brightness=0.1, auto_write=False)
leds.fill(0)
leds.show()


# LEDs show red much stronger than the screen does, so purple looks pink on them.
# Map each theme color to an LED-tuned version (blue-heavier purple, cyan-leaning blue).
LED_COLORS = {
    wc.THEME_GOOD: (90, 0, 255),    # purple
    wc.THEME_OK: (0, 110, 255),     # sky blue
    wc.THEME_WARN: (255, 0, 120),   # pink
    wc.THEME_BAD: (255, 0, 50),     # hot pink
    wc.THEME_WORST: (255, 0, 10),   # deep pink-red
}


def led(color):
    return LED_COLORS.get(color, color) if color else 0


def humidity_color(rh):
    return wc.rh_color(rh) if rh is not None else 0


def temp_color(temp_f):
    return wc.temp_color(temp_f) if temp_f is not None else 0


def update_leds():
    pm_aqi = wc.pm25_to_aqi(state["pm25"])
    out_aqi = state["outdoor_aqi"]
    colors = [
        wc.co2_color(state["co2"]) if state["co2"] is not None else 0,
        wc.aqi_color(pm_aqi) if pm_aqi is not None else 0,
        humidity_color(state["humidity"]),
        wc.aqi_color(out_aqi) if out_aqi is not None else 0,
    ]
    rank = [wc.THEME_GOOD, wc.THEME_OK, wc.THEME_WARN, wc.THEME_BAD, wc.THEME_WORST]
    known = [c for c in colors if c in rank]
    overall = max(known, key=rank.index) if known else 0
    for i, c in enumerate(colors + [overall]):
        leds[i] = led(c)
    leds.show()


# ---------- sensors ----------
try:
    i2c = busio.I2C(board.SCL, board.SDA, frequency=50000)  # SCD-30 likes 50 kHz
except (AttributeError, ValueError):
    i2c = board.I2C()


def init_sensor(name, factory):
    try:
        sensor = factory()
        print(name, "found")
        return sensor
    except Exception as err:  # pylint: disable=broad-except
        print(name, "not found:", err)
        return None


pm_sensor = init_sensor("PMSA003I", lambda: PM25_I2C(i2c, None))
scd = init_sensor("SCD-30", lambda: adafruit_scd30.SCD30(i2c))

# ---------- network ----------
while not wifi.radio.connected:
    try:
        status("Connecting to WiFi...")
        wifi.radio.connect(os.getenv("CIRCUITPY_WIFI_SSID"),
                           os.getenv("CIRCUITPY_WIFI_PASSWORD"))
    except Exception as err:  # pylint: disable=broad-except
        status("WiFi retry: %s" % err)
        time.sleep(5)

IP = str(wifi.radio.ipv4_address)
pool = socketpool.SocketPool(wifi.radio)
requests = adafruit_requests.Session(pool, ssl.create_default_context())


def get_json(url):
    with requests.get(url, timeout=20) as resp:
        if resp.status_code != 200:
            raise RuntimeError("HTTP %d" % resp.status_code)
        return resp.json()


def read_feed(key):
    try:
        with requests.get(AIO_BASE + "/feeds/" + key + "/data/last",
                          headers=AIO_HEADERS, timeout=20) as resp:
            if resp.status_code != 200:
                return None
            return resp.json().get("value")
    except Exception as err:  # pylint: disable=broad-except
        print("Feed", key, "unavailable:", repr(err))
        return None


def aio_publish(values):
    """Send several feed values in ONE request (group data API)."""
    body = {"feeds": [{"key": k, "value": v} for k, v in values.items()]}
    with requests.post(AIO_BASE + "/groups/default/data", json=body,
                       headers=AIO_HEADERS, timeout=20) as resp:
        if resp.status_code not in (200, 201):
            raise RuntimeError("Adafruit IO HTTP %d" % resp.status_code)


class Average:
    def __init__(self):
        self.total = 0.0
        self.count = 0

    def add(self, value):
        self.total += value
        self.count += 1

    def take(self):
        if not self.count:
            return None
        value = self.total / self.count
        self.total = 0.0
        self.count = 0
        return value


def smooth(old, new, k=0.2):
    return new if old is None else old + k * (new - old)


averages = {
    "indoor-pm25": Average(),
    "indoor-pm10": Average(),
    "indoor-co2": Average(),
    "indoor-temp": Average(),
    "indoor-humidity": Average(),
}
state = {
    "condition": None,
    "is_day": True,
    "outdoor_aqi": None,
    "outdoor_temp": None,
    "mode": "auto",
    "max_brightness": DEFAULT_BRIGHTNESS,
    "co2": None,
    "pm25": None,
    "temp": None,
    "humidity": None,
    "last_sent": None,
    "strip_seen": None,
    "err": None,
}
outdoor_pending = {}

# ---------- local status server for the Sparkle Motion Mini ----------
server = Server(pool, debug=False)


@server.route("/status")
def status_route(request):
    state["strip_seen"] = time.monotonic()
    indoor_aqi = wc.pm25_to_aqi(state["pm25"])
    level = wc.overall_level(state["co2"], state["pm25"], state["humidity"],
                             state["temp"], state["outdoor_aqi"])
    if state["condition"] is None and level == 0:
        color = None  # let the strip use its own weather until we have ours
    else:
        color = list(wc.pick_color(state["mode"], state["condition"] or "cloudy", level)[0])
    return JSONResponse(request, {
        "level": level,
        "color": color,
        "mode": state["mode"],
        "max_brightness": state["max_brightness"],
        "condition": state["condition"],
        "is_day": state["is_day"],
        "co2": state["co2"],
        "pm25": state["pm25"],
        "indoor_aqi": indoor_aqi,
        "outdoor_aqi": state["outdoor_aqi"],
    })


server.start(IP, port=80)
status("Status: http://%s/status" % IP)


def draw():
    co2, pm25 = state["co2"], state["pm25"]
    if co2 is not None:
        t_co2.text = "CO2 %d ppm" % round(co2)
    t_co2.color = wc.co2_color(co2)
    t_co2_label.text = wc.co2_label(co2)
    t_co2_label.color = wc.co2_color(co2)
    aqi = wc.pm25_to_aqi(pm25)
    if pm25 is not None:
        summary = "PM " + wc.aqi_label(aqi)          # one-word summary, e.g. "PM Moderate"
        t_pm.scale = 3 if len(summary) <= 13 else 2
        t_pm.text = summary
        t_pm_label.text = "In AQI %d PM2.5 %d" % (aqi, round(pm25))
    t_pm.color = wc.aqi_color(aqi)
    t_pm_label.color = wc.aqi_color(aqi)
    rh = state["humidity"]
    if rh is not None:
        t_rh.text = "RH %d%% %s" % (round(rh), wc.rh_label(rh))
    t_rh.color = wc.rh_color(rh)
    if state["temp"] is not None:
        out_t = state["outdoor_temp"]
        t_temps.text = "In %dF  Out %s" % (round(state["temp"]),
                                           "--" if out_t is None else "%dF" % round(out_t))
        t_temps.color = wc.temp_color(state["temp"])
    out_aqi = state["outdoor_aqi"]
    if out_aqi is not None:
        t_out.text = "Out AQI %d %s" % (out_aqi, wc.aqi_label(out_aqi))
        t_out.color = wc.aqi_color(out_aqi)


last_sensor = last_weather = last_mode = last_screen = -9999
last_publish = time.monotonic()

while True:
    now = time.monotonic()

    try:
        server.poll()
    except Exception as err:  # pylint: disable=broad-except
        print("server:", repr(err))

    if now - last_sensor >= SENSOR_EVERY:
        last_sensor = now
        if pm_sensor:
            try:
                data = pm_sensor.read()
                averages["indoor-pm25"].add(data["pm25 env"])
                averages["indoor-pm10"].add(data["pm100 env"])
                state["pm25"] = smooth(state["pm25"], data["pm25 env"])
            except (RuntimeError, OSError) as err:
                print("PM read failed:", err)
        if scd:
            try:
                if scd.data_available:
                    co2 = scd.CO2
                    if co2:
                        averages["indoor-co2"].add(co2)
                        state["co2"] = smooth(state["co2"], co2)
                    temp_f = scd.temperature * 9 / 5 + 32
                    averages["indoor-temp"].add(temp_f)
                    averages["indoor-humidity"].add(scd.relative_humidity)
                    state["temp"] = temp_f
                    state["humidity"] = scd.relative_humidity
            except (RuntimeError, OSError) as err:
                print("SCD-30 read failed:", err)

    try:
        if now - last_weather >= WEATHER_EVERY:
            last_weather = now
            wx = get_json(WX_URL)["current"]
            state["condition"] = wc.wmo_condition(wx.get("weather_code"))
            state["is_day"] = bool(wx.get("is_day", 1))
            state["outdoor_temp"] = wx.get("temperature_2m")
            state["outdoor_aqi"] = get_json(AQ_URL)["current"].get("us_aqi")
            if state["outdoor_temp"] is not None:
                outdoor_pending["outdoor-temp"] = round(state["outdoor_temp"], 1)
            if state["outdoor_aqi"] is not None:
                outdoor_pending["outdoor-aqi"] = state["outdoor_aqi"]

        if now - last_mode >= MODE_EVERY:
            last_mode = now
            state["mode"] = wc.normalize_mode(read_feed("light-mode"))
            level = read_feed("light-brightness")
            if level is not None:
                state["max_brightness"] = max(0.0, min(100.0, float(level))) / 100

        if now - last_publish >= PUBLISH_EVERY:
            last_publish = now
            batch = dict(outdoor_pending)
            for feed, avg in averages.items():
                value = avg.take()
                if value is not None:
                    batch[feed] = round(value, 1)
            if batch:
                aio_publish(batch)
                outdoor_pending = {}
                state["last_sent"] = now
                print("Sent", batch)
                status("Sent %d feeds  %s" % (len(batch), IP))
    except Exception as err:  # pylint: disable=broad-except
        status("Net err: %r" % err)
        state["err"] = now
        time.sleep(2)

    if now - last_screen >= SCREEN_EVERY:
        last_screen = now
        draw()
        update_leds()
        if state["err"] is None or now - state["err"] > 10:
            parts = [IP]
            if state["last_sent"] is not None:
                parts.append("sent %ds" % (now - state["last_sent"]))
            seen = state["strip_seen"]
            parts.append("strip %s" % ("--" if seen is None else "%ds" % (now - seen)))
            t_status.text = "  ".join(parts)[:38]
        gc.collect()

    time.sleep(0.1)
