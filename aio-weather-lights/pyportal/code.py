"""PyPortal: weather + air quality display.

Tap the screen to switch pages: Weather -> Indoor -> Garden.
- Weather + outdoor AQI: Open-Meteo (free, no API key).
- Indoor air: read from the Adafruit IO feeds the Sparkle Motion Mini publishes.
- Bottom bar shows the same color the light strip is showing.
- Backlight dims when the room is dark. Nothing pulses.
"""
import gc
import math
import os
import time

import analogio
import board
import busio
import displayio
import terminalio
from digitalio import DigitalInOut

import adafruit_connection_manager
import adafruit_requests
import adafruit_touchscreen
from adafruit_display_text import label
from adafruit_esp32spi import adafruit_esp32spi
from adafruit_io.adafruit_io import IO_HTTP

import weather_common as wc

# ---------- settings (from settings.toml) ----------
SSID = os.getenv("CIRCUITPY_WIFI_SSID")
PASSWORD = os.getenv("CIRCUITPY_WIFI_PASSWORD")
AIO_USER = os.getenv("ADAFRUIT_AIO_USERNAME")
AIO_KEY = os.getenv("ADAFRUIT_AIO_KEY")
LAT = os.getenv("LATITUDE")
LON = os.getenv("LONGITUDE")
LOCATION = os.getenv("LOCATION_NAME", "Home")
DARK_LEVEL = int(os.getenv("DARK_LEVEL", 1500))

WEATHER_EVERY = 600
INDOOR_EVERY = 120

FEED_PM25 = "indoor-pm25"
FEED_CO2 = "indoor-co2"
FEED_TEMP = "indoor-temp"
FEED_HUMIDITY = "indoor-humidity"
FEED_MODE = "light-mode"

WX_URL = (
    "https://api.open-meteo.com/v1/forecast?latitude={}&longitude={}"
    "&current=temperature_2m,relative_humidity_2m,weather_code,is_day,wind_speed_10m"
    "&daily=temperature_2m_max,temperature_2m_min,"
    "precipitation_probability_max,precipitation_sum"
    "&temperature_unit=fahrenheit&wind_speed_unit=mph&precipitation_unit=inch"
    "&timezone=auto&forecast_days=1"
).format(LAT, LON)
AQ_URL = (
    "https://air-quality-api.open-meteo.com/v1/air-quality"
    "?latitude={}&longitude={}&current=us_aqi,pm2_5"
).format(LAT, LON)

# ---------- display ----------
display = board.DISPLAY
root = displayio.Group()
page_holder = displayio.Group()
root.append(page_holder)

bar_palette = displayio.Palette(1)
bar_palette[0] = 0x222222
root.append(
    displayio.TileGrid(displayio.Bitmap(320, 8, 1), pixel_shader=bar_palette, x=0, y=232)
)
page_dots = label.Label(
    terminalio.FONT, text=" ", color=0x888888,
    anchor_point=(1.0, 0.0), anchored_position=(314, 4),
)
root.append(page_dots)
display.root_group = root


def text(group, x, y, scale=2, color=0xFFFFFF, value=" "):
    lbl = label.Label(
        terminalio.FONT, text=value, color=color, scale=scale,
        anchor_point=(0, 0), anchored_position=(x, y),
    )
    group.append(lbl)
    return lbl


# Page 1: weather
weather_page = displayio.Group()
text(weather_page, 8, 6, 2, 0x88CCFF, LOCATION)
w_temp = text(weather_page, 8, 34, 5, value="--")
w_hum = text(weather_page, 206, 44, 2, 0xCCCCCC)
w_wind = text(weather_page, 206, 74, 2, 0xCCCCCC)

# ---------- weather picture (drawn with shapes, no image files) ----------
try:
    import vectorio
except ImportError:
    vectorio = None
icon = displayio.Group(x=136, y=38)
weather_page.append(icon)


def _pal(color):
    p = displayio.Palette(1)
    p[0] = color
    return p


def _circle(color, x, y, r):
    icon.append(vectorio.Circle(pixel_shader=_pal(color), radius=r, x=x, y=y))


def _rect(color, x, y, w, h):
    icon.append(vectorio.Rectangle(pixel_shader=_pal(color), width=w, height=h, x=x, y=y))


def _poly(color, points):
    icon.append(vectorio.Polygon(pixel_shader=_pal(color), points=points, x=0, y=0))


def _sun(color, cx, cy, r):
    for k in range(8):
        a = math.pi * k / 4
        tip = (int(cx + (r + 8) * math.cos(a)), int(cy + (r + 8) * math.sin(a)))
        b1 = (int(cx + (r + 2) * math.cos(a - 0.25)), int(cy + (r + 2) * math.sin(a - 0.25)))
        b2 = (int(cx + (r + 2) * math.cos(a + 0.25)), int(cy + (r + 2) * math.sin(a + 0.25)))
        _poly(color, [b1, tip, b2])
    _circle(color, cx, cy, r)


def _cloud(color, dx=0, dy=0):
    _circle(color, 18 + dx, 36 + dy, 11)
    _circle(color, 32 + dx, 26 + dy, 14)
    _circle(color, 46 + dx, 36 + dy, 11)
    _rect(color, 18 + dx, 36 + dy, 29, 11)


def draw_icon(condition):
    while len(icon):
        icon.pop()
    if vectorio is None or condition is None:
        return
    sky = wc.SCREEN_WEATHER
    if condition == "clear":
        _sun(sky["clear"], 30, 28, 13)
    elif condition == "partly":
        _sun(sky["clear"], 22, 20, 10)
        _cloud(sky["cloudy"], 6, 6)
    elif condition == "cloudy":
        _cloud(sky["cloudy"])
    elif condition == "fog":
        for i, (x, w) in enumerate(((6, 46), (12, 40), (4, 50), (10, 42))):
            _rect(sky["fog"], x, 14 + i * 10, w, 5)
    elif condition == "rain":
        _cloud(0x6070D0)
        for x, y in ((22, 50), (32, 52), (42, 50)):
            _rect(sky["rain"], x, y, 3, 9)
    elif condition == "snow":
        _cloud(sky["cloudy"])
        for x, y in ((22, 53), (32, 56), (42, 53)):
            _circle(sky["snow"], x, y, 2)
    elif condition == "storm":
        _cloud(0x5040A0)
        _poly(sky["snow"], [(34, 42), (26, 53), (32, 53), (28, 60), (40, 49), (34, 49), (38, 42)])
    else:
        _cloud(sky["cloudy"])
w_cond = text(weather_page, 8, 120, 3, value="Loading...")
w_hilo = text(weather_page, 8, 162, 2, 0xCCCCCC)
w_aqi = text(weather_page, 8, 190, 2, 0xCCCCCC)
w_updated = text(weather_page, 8, 216, 1, 0x888888)

# Page 2: indoor air
indoor_page = displayio.Group()
text(indoor_page, 8, 6, 2, 0x88CCFF, "Indoor air")
i_co2 = text(indoor_page, 8, 36, 3, value="CO2 --")
i_co2_label = text(indoor_page, 8, 74, 2, 0xCCCCCC)
i_pm = text(indoor_page, 8, 104, 3, value="PM2.5 --")
i_pm_label = text(indoor_page, 8, 142, 2, 0xCCCCCC)
i_climate = text(indoor_page, 8, 172, 2)
i_lights = text(indoor_page, 8, 204, 2, 0x888888)

# Page 3: garden
garden_page = displayio.Group()
text(garden_page, 8, 6, 2, 0x88FF88, "Garden")
g_rain = text(garden_page, 8, 50, 2)
g_hint = text(garden_page, 8, 90, 3)
g_soil = text(garden_page, 8, 160, 2, 0x888888, "Soil probe: coming soon")

pages = [weather_page, indoor_page, garden_page]


def show_page(index):
    if len(page_holder):
        page_holder.pop()
    page_holder.append(pages[index])
    page_dots.text = "%d/%d" % (index + 1, len(pages))


# ---------- network (PyPortal's ESP32 co-processor) ----------
esp32_cs = DigitalInOut(board.ESP_CS)
esp32_ready = DigitalInOut(board.ESP_BUSY)
esp32_reset = DigitalInOut(board.ESP_RESET)
spi = busio.SPI(board.SCK, board.MOSI, board.MISO)
esp = adafruit_esp32spi.ESP_SPIcontrol(spi, esp32_cs, esp32_ready, esp32_reset)
pool = adafruit_connection_manager.get_radio_socketpool(esp)
ssl_context = adafruit_connection_manager.get_radio_ssl_context(esp)
requests = adafruit_requests.Session(pool, ssl_context)
io = IO_HTTP(AIO_USER, AIO_KEY, requests)


def status(msg):
    """Show a one-line status at the bottom of the weather page (and serial)."""
    print(msg)
    w_updated.text = str(msg)[:52]


def esp_firmware():
    try:
        fw = esp.firmware_version
        if isinstance(fw, (bytes, bytearray)):
            fw = bytes(fw).decode().strip("\x00")
        return str(fw)
    except Exception as err:  # pylint: disable=broad-except
        return "? (%s)" % err


def wifi_diagnostics():
    fw = esp_firmware()
    seen = "?"
    try:
        names = []
        for net in esp.scan_networks():
            name = net.ssid if hasattr(net, "ssid") else net["ssid"]
            if isinstance(name, bytes):
                name = name.decode()
            names.append(name)
        seen = "yes" if SSID in names else "NO (%d nets)" % len(names)
    except Exception as err:  # pylint: disable=broad-except
        seen = "scan err %s" % err
    status("WiFi fw %s, network seen: %s" % (fw, seen))
    time.sleep(3)


def connect():
    attempt = 0
    while not esp.is_connected:
        attempt += 1
        try:
            status("Connecting to WiFi (try %d)..." % attempt)
            esp.connect_AP(SSID, PASSWORD)
        except Exception as err:  # pylint: disable=broad-except
            status("WiFi fail %d: %s" % (attempt, err))
            if attempt == 1:
                wifi_diagnostics()
            time.sleep(3)
    if attempt:
        status("WiFi OK, fetching weather...")


def get_json(url):
    with requests.get(url, timeout=20) as resp:
        if resp.status_code != 200:
            raise RuntimeError("HTTP %d" % resp.status_code)
        return resp.json()


def feed_raw(key):
    try:
        return io.receive_data(key)["value"]
    except Exception as err:  # pylint: disable=broad-except
        print("Feed", key, "unavailable:", err)
        return None


def feed_number(key):
    value = feed_raw(key)
    try:
        return float(value) if value is not None else None
    except ValueError:
        return None


def clock(iso):
    """'2026-12-10T14:45' -> '2:45 PM'"""
    hour = int(iso[11:13])
    suffix = "AM" if hour < 12 else "PM"
    hour = hour % 12 or 12
    return "%d:%s %s" % (hour, iso[14:16], suffix)


# ---------- state ----------
state = {
    "condition": None,
    "outdoor_aqi": None,
    "co2": None,
    "pm25": None,
    "mode": "auto",
}


def update_bar():
    level = wc.overall_level(state["co2"], state["pm25"], state.get("rh"),
                             state.get("temp"), state["outdoor_aqi"])
    color, reason = wc.pick_color(state["mode"], state["condition"], level)
    bar_palette[0] = wc.rgb_to_int(color) if color != (0, 0, 0) else 0x222222
    i_lights.text = "Lights: " + wc.reason_text(reason)


def update_weather():
    data = get_json(WX_URL)
    cur = data["current"]
    day = data["daily"]
    code = cur.get("weather_code")
    state["condition"] = wc.wmo_condition(code)

    w_temp.text = "%dF" % round(cur["temperature_2m"])
    w_temp.color = wc.temp_gradient(cur["temperature_2m"])  # sky blue (50F) -> pink (95F)
    w_cond.text = wc.condition_text(code)
    w_cond.color = wc.weather_screen_color(state["condition"])
    draw_icon(state["condition"])
    w_hum.text = "Hum %d%%" % round(cur["relative_humidity_2m"])
    w_wind.text = "Wind %d" % round(cur["wind_speed_10m"])

    high = day["temperature_2m_max"][0]
    low = day["temperature_2m_min"][0]
    rain_pct = day["precipitation_probability_max"][0] or 0
    rain_in = day["precipitation_sum"][0] or 0
    w_hilo.text = "H %d  L %d  Rain %d%%" % (round(high), round(low), rain_pct)

    g_rain.text = "Rain today: %.2f in (%d%%)" % (rain_in, rain_pct)
    if rain_in >= 0.25 or rain_pct >= 60:
        g_hint.text = "Skip watering"
        g_hint.color = wc.THEME_GOOD
    else:
        g_hint.text = "Check the soil"
        g_hint.color = wc.THEME_OK

    aq = get_json(AQ_URL)["current"]
    aqi = aq.get("us_aqi")
    state["outdoor_aqi"] = aqi
    if aqi is None:
        w_aqi.text = "Outdoor AQI --"
    else:
        w_aqi.text = "Outdoor AQI %d %s" % (aqi, wc.aqi_label(aqi))
    w_aqi.color = wc.aqi_color(aqi)

    w_updated.text = "Updated " + clock(cur["time"])
    update_bar()


def update_indoor():
    co2 = feed_number(FEED_CO2)
    pm25 = feed_number(FEED_PM25)
    temp = feed_number(FEED_TEMP)
    humidity = feed_number(FEED_HUMIDITY)
    state["co2"] = co2
    state["pm25"] = pm25
    state["rh"] = humidity
    state["temp"] = temp
    state["mode"] = wc.normalize_mode(feed_raw(FEED_MODE))

    if co2 is not None:
        i_co2.text = "CO2 %d ppm" % round(co2)
    i_co2.color = wc.co2_color(co2)
    i_co2_label.text = wc.co2_label(co2)
    i_co2_label.color = wc.co2_color(co2)

    aqi = wc.pm25_to_aqi(pm25)
    if pm25 is not None:
        i_pm.text = "PM " + wc.aqi_label(aqi)        # one-word summary, e.g. "PM Moderate"
        i_pm_label.text = "In AQI %d, PM2.5 %.1f" % (aqi, pm25)
    i_pm.color = wc.aqi_color(aqi)
    i_pm_label.color = wc.aqi_color(aqi)

    if temp is not None and humidity is not None:
        i_climate.text = "%dF  RH %d%% %s" % (round(temp), round(humidity), wc.rh_label(humidity))
        i_climate.color = wc.rh_color(humidity)
    update_bar()


# ---------- inputs ----------
light_sensor = analogio.AnalogIn(board.LIGHT)
touch = adafruit_touchscreen.Touchscreen(
    board.TOUCH_XL, board.TOUCH_XR, board.TOUCH_YD, board.TOUCH_YU,
    calibration=((5200, 59000), (5800, 57000)), size=(320, 240),
)

# ---------- main loop ----------
page = 0
show_page(page)
connect()

last_weather = -9999
last_indoor = -9999
last_light = 0
touched = False
dark = False

while True:
    now = time.monotonic()

    try:
        if now - last_weather >= WEATHER_EVERY:
            last_weather = now
            connect()
            update_weather()
            gc.collect()
        if now - last_indoor >= INDOOR_EVERY:
            last_indoor = now
            connect()
            update_indoor()
            gc.collect()
    except Exception as err:  # pylint: disable=broad-except
        status("Err: %s (fw %s)" % (err, esp_firmware()))
        # retry both in ~30 s
        last_weather = now - WEATHER_EVERY + 30
        last_indoor = now - INDOOR_EVERY + 30
        try:
            esp.reset()
        except Exception:  # pylint: disable=broad-except
            pass

    # tap anywhere: next page
    point = touch.touch_point
    if point and not touched:
        page = (page + 1) % len(pages)
        show_page(page)
    touched = point is not None

    # dim the backlight in a dark room (with hysteresis, no fading)
    if now - last_light >= 1:
        last_light = now
        level = light_sensor.value
        if not dark and level < DARK_LEVEL:
            dark = True
            display.brightness = 0.1
        elif dark and level > DARK_LEVEL * 1.5:
            dark = False
            display.brightness = 1.0

    time.sleep(0.05)
