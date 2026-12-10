"""Shared helpers for the PyPortal + Sparkle Motion Mini build.

Copy this file to the root of BOTH boards (next to code.py).
Steady colors only. No pulsing, no flashing.
"""

# Indicator theme: purple = good, blue = moderate, pink = bad
THEME_GOOD = 0xB000FF      # purple
THEME_OK = 0x0090FF        # sky blue (moderate)
THEME_WARN = 0xFF3CA0      # pink (bad)
THEME_BAD = 0xFF0064       # hot pink (worse)
THEME_WORST = 0xFF0030     # deep pink-red (hazardous)
THEME_NONE = 0x888888

# Light colors (R, G, B). Weather in the purple/blue theme, no white.
# Tuned for NeoPixels (red reads much stronger on LEDs than on a screen).
# Pink is reserved for "at least one reading is bad".
COLORS = {
    "clear": (130, 0, 255),  # vivid purple
    "partly": (80, 30, 255),  # blue-violet
    "cloudy": (50, 60, 210),  # periwinkle
    "fog": (40, 40, 120),  # dim indigo
    "rain": (0, 100, 255),  # sky blue
    "snow": (70, 200, 255),  # icy cyan
    "storm": (40, 0, 160),  # deep indigo
    "air_good": (90, 0, 255),  # purple (air-only mode)
    "air_warn": (255, 0, 120),  # pink: a reading is bad
    "air_bad": (255, 0, 50),  # hot pink: a reading is very bad
    "off": (0, 0, 0),
}

REASON_TEXT = {
    "air_good": "Air: good",
    "air_warn": "Air: fair",
    "air_bad": "Air: poor",
    "off": "Off",
}

# Thresholds
CO2_WARN = 1000
CO2_BAD = 1500
AQI_WARN = 100
AQI_BAD = 150


def wmo_condition(code):
    """Map a WMO weather code (Open-Meteo) to a light condition key."""
    if code is None:
        return None
    if code == 0:
        return "clear"
    if code in (1, 2):
        return "partly"
    if code == 3:
        return "cloudy"
    if code in (45, 48):
        return "fog"
    if 51 <= code <= 67 or 80 <= code <= 82:
        return "rain"
    if 71 <= code <= 77 or code in (85, 86):
        return "snow"
    if code >= 95:
        return "storm"
    return "cloudy"


def condition_text(code):
    """Short human text for a WMO weather code."""
    if code is None:
        return "--"
    if code == 0:
        return "Clear"
    if code == 1:
        return "Mostly clear"
    if code == 2:
        return "Partly cloudy"
    if code == 3:
        return "Overcast"
    if code in (45, 48):
        return "Fog"
    if 51 <= code <= 57:
        return "Drizzle"
    if 61 <= code <= 67:
        return "Rain"
    if 71 <= code <= 77:
        return "Snow"
    if 80 <= code <= 82:
        return "Showers"
    if code in (85, 86):
        return "Snow showers"
    if code >= 95:
        return "Thunderstorm"
    return "Cloudy"


# US EPA PM2.5 breakpoints (2024 revision)
_PM25_BREAKPOINTS = (
    (0.0, 9.0, 0, 50),
    (9.1, 35.4, 51, 100),
    (35.5, 55.4, 101, 150),
    (55.5, 125.4, 151, 200),
    (125.5, 225.4, 201, 300),
    (225.5, 325.4, 301, 500),
)


def pm25_to_aqi(pm25):
    """Convert a PM2.5 concentration (ug/m3) to US AQI."""
    if pm25 is None:
        return None
    pm = int(pm25 * 10) / 10  # EPA truncates to 0.1
    for c_lo, c_hi, a_lo, a_hi in _PM25_BREAKPOINTS:
        if pm <= c_hi:
            if pm < c_lo:
                pm = c_lo
            return round((a_hi - a_lo) / (c_hi - c_lo) * (pm - c_lo) + a_lo)
    return 500


def aqi_label(aqi):
    if aqi is None:
        return "--"
    if aqi <= 50:
        return "Good"
    if aqi <= 100:
        return "Moderate"
    if aqi <= 150:
        return "USG"  # unhealthy for sensitive groups
    if aqi <= 200:
        return "Unhealthy"
    if aqi <= 300:
        return "V.Unhealthy"
    return "Hazardous"


def aqi_color(aqi):
    """Standard AQI color as 0xRRGGBB for screen text."""
    if aqi is None:
        return THEME_NONE
    if aqi <= 50:
        return THEME_GOOD
    if aqi <= 100:
        return THEME_OK
    if aqi <= 150:
        return THEME_WARN
    if aqi <= 200:
        return THEME_BAD
    return THEME_WORST


def co2_label(ppm):
    if ppm is None:
        return "--"
    if ppm < 800:
        return "Fresh"
    if ppm < CO2_WARN:
        return "OK"
    if ppm < CO2_BAD:
        return "Stuffy"
    return "Open a window"


def co2_color(ppm):
    if ppm is None:
        return THEME_NONE
    if ppm < 800:
        return THEME_GOOD
    if ppm < CO2_WARN:
        return THEME_OK
    if ppm < CO2_BAD:
        return THEME_WARN
    return THEME_BAD


def rh_label(rh):
    """Indoor relative humidity, tuned for Florida.

    EPA: keep indoor RH under 60% (ideally 30-50%). Above 60% mold and dust
    mites thrive; above 70% condensation and musty smells start.
    """
    if rh is None:
        return "--"
    if rh < 30:
        return "Too dry"
    if rh < 55:
        return "Comfortable"
    if rh < 60:
        return "Bit humid"
    if rh < 70:
        return "Humid"
    return "Too humid"


def rh_color(rh):
    if rh is None:
        return THEME_NONE
    if rh < 30:
        return THEME_WARN
    if rh < 55:
        return THEME_GOOD
    if rh < 60:
        return THEME_OK
    if rh < 70:
        return THEME_WARN
    return THEME_BAD


def temp_color(temp_f):
    """Indoor temperature: purple comfortable, blue a bit off, pink too cold or too hot."""
    if temp_f is None:
        return THEME_NONE
    if 68 <= temp_f <= 78:
        return THEME_GOOD
    if 65 <= temp_f <= 82:
        return THEME_OK
    return THEME_WARN


def air_level(co2=None, indoor_aqi=None, outdoor_aqi=None):
    """0 = fine, 1 = fair (orange), 2 = poor (red)."""
    level = 0
    if co2 is not None:
        if co2 >= CO2_BAD:
            level = 2
        elif co2 >= CO2_WARN:
            level = max(level, 1)
    for aqi in (indoor_aqi, outdoor_aqi):
        if aqi is None:
            continue
        if aqi > AQI_BAD:
            level = 2
        elif aqi > AQI_WARN:
            level = max(level, 1)
    return level


def normalize_mode(raw):
    """Adafruit IO light-mode feed value -> auto / weather / air / off.

    A dashboard toggle sends ON/OFF: ON = auto.
    """
    if raw is None:
        return "auto"
    mode = str(raw).strip().lower()
    if mode in ("on", "1", "auto", ""):
        return "auto"
    if mode in ("off", "0"):
        return "off"
    if mode in ("weather", "air"):
        return mode
    return "auto"


def pick_color(mode, condition, level):
    """Return (rgb, reason). Air warnings win in auto mode."""
    if mode == "off":
        return COLORS["off"], "off"
    if mode == "air" or (mode == "auto" and level > 0):
        key = ("air_good", "air_warn", "air_bad")[level]
        return COLORS[key], key
    if condition is None:
        return COLORS["cloudy"], "cloudy"
    return COLORS[condition], condition


def reason_text(reason):
    return REASON_TEXT.get(reason, "Weather: " + reason)


def rgb_to_int(rgb):
    return (rgb[0] << 16) | (rgb[1] << 8) | rgb[2]


def severity(color):
    """0 = good/moderate, 1 = bad (pink), 2 = very bad (hot pink and worse)."""
    if color == THEME_WARN:
        return 1
    if color in (THEME_BAD, THEME_WORST):
        return 2
    return 0


def overall_level(co2=None, pm25=None, rh=None, temp_f=None, outdoor_aqi=None):
    """Worst severity across the FunHouse air readings (same tiers as its screen/LEDs).

    Temperature is shown but NOT part of the alert: a warm
    room alone shouldn't turn the strip pink. temp_f is accepted and ignored.
    """
    colors = []
    if co2 is not None:
        colors.append(co2_color(co2))
    if pm25 is not None:
        colors.append(aqi_color(pm25_to_aqi(pm25)))
    if rh is not None:
        colors.append(rh_color(rh))
    if outdoor_aqi is not None:
        colors.append(aqi_color(outdoor_aqi))
    return max([severity(c) for c in colors] + [0])


def temp_gradient(temp_f, cold=50.0, hot=95.0):
    """Sky blue (cold) to pink (hot) for the PyPortal's big temperature."""
    if temp_f is None:
        return THEME_NONE
    t = max(0.0, min(1.0, (temp_f - cold) / (hot - cold)))
    c1, c2 = THEME_OK, THEME_WARN  # sky blue -> pink
    r = round(((c1 >> 16) & 255) + t * (((c2 >> 16) & 255) - ((c1 >> 16) & 255)))
    g = round(((c1 >> 8) & 255) + t * (((c2 >> 8) & 255) - ((c1 >> 8) & 255)))
    b = round((c1 & 255) + t * ((c2 & 255) - (c1 & 255)))
    return (r << 16) | (g << 8) | b


# Screen (TFT) versions of the weather colors: brighter so text reads on black.
SCREEN_WEATHER = {
    "clear": 0xB000FF,  # purple
    "partly": 0x9060FF,  # blue-violet
    "cloudy": 0x8090FF,  # periwinkle
    "fog": 0x9090C0,  # misty lilac
    "rain": 0x0090FF,  # sky blue
    "snow": 0x90E0FF,  # icy cyan
    "storm": 0x7040FF,  # indigo
}


def weather_screen_color(condition):
    return SCREEN_WEATHER.get(condition, THEME_NONE)
