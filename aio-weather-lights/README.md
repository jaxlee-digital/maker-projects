# AIO Weather Lights

A desk weather display, an indoor air-quality hub and an LED strip that glows with the
weather, all in CircuitPython, tied together with Adafruit IO.

Write-up: *link coming with the blog post*

## What it does

- **PyPortal**: weather with a drawn weather icon, outdoor AQI, indoor air (from
  Adafruit IO) and a garden page with today's rain. Tap to switch pages.
- **FunHouse**: the air hub. Reads a PMSA003I (PM2.5/PM10) and an SCD-30 (CO2,
  temperature, humidity) over STEMMA QT, logs everything to Adafruit IO, shows it on its
  screen and lights its 5 roof LEDs per reading. Serves `http://<funhouse-ip>/status` on
  your home network.
- **Sparkle Motion Mini**: drives a 4 m NeoPixel strip. One steady color: the weather,
  unless any air reading is bad, then pink. It gets its color from the FunHouse.

Color theme everywhere: **purple = good, blue = moderate, pink = bad.**

## Parts

- [Adafruit PyPortal](https://www.adafruit.com/product/4116)
- [Adafruit FunHouse](https://www.adafruit.com/product/4985)
- [Sparkle Motion Mini](https://www.adafruit.com/product/6160)
- [PMSA003I air quality sensor](https://www.adafruit.com/product/4632)
- [SCD-30 CO2 sensor](https://www.adafruit.com/product/4867)
- [NeoPixel strip, 60 LED/m, 4 m](https://www.adafruit.com/product/1461)
- STEMMA QT cables, a 5V 3A USB-C supply for the strip

## Layout

```
 PMSA003I + SCD-30 --QT--> FunHouse --HTTPS--> Adafruit IO <--HTTPS-- PyPortal
                              |  ^                (feeds, dashboard)      ^
              /status (LAN)   |  | light-mode / light-brightness          |
                              v                                     Open-Meteo
                    Sparkle Motion Mini --> NeoPixel strip          (weather, AQI)
```

The Sparkle Motion Mini uses an original ESP32 with no PSRAM. It can't hold an HTTPS
connection to Adafruit IO, so the FunHouse (ESP32-S2 with PSRAM) does that and hands the
strip its color over plain HTTP on the local network.

## Files

| Folder | What |
|---|---|
| `shared/weather_common.py` | colors, thresholds, AQI math. Copy to every board. |
| `pyportal/` | PyPortal `code.py` + `settings.toml.example` |
| `funhouse/` | FunHouse `code.py` + `settings.toml.example` |
| `sparkle-motion-mini/` | Sparkle Motion Mini `code.py` + `settings.toml.example` |
| `enclosure/` | 3D-printable house enclosure for the FunHouse (STL + generator) |
| `tools/` | `upload_repl.py`: copy files to a board with no USB drive (classic ESP32) |

## Setup

1. Install CircuitPython 11 on each board.
2. Copy `shared/weather_common.py` and the board's `code.py` to it.
3. Copy `settings.toml.example` to `settings.toml` and fill in your Wi-Fi, Adafruit IO
   key and coordinates. Never commit the real file.
4. Install libraries with `circup install --auto`.
5. Sparkle Motion Mini: set `FUNHOUSE_URL` to the address shown on the FunHouse screen.
   Reserve that address in your router so it doesn't change.

## Adafruit IO feeds

`indoor-pm25`, `indoor-pm10`, `indoor-co2`, `indoor-temp`, `indoor-humidity`,
`outdoor-temp`, `outdoor-aqi` (logged by the FunHouse, one batched request every 2
minutes), plus `light-mode` (toggle) and `light-brightness` (slider) for the dashboard.

## Enclosure

A Florida-coastal house. The FunHouse is the front; the PMSA003I and SCD-30 sit inside,
behind it, on the back wall. Side windows, foundation vents and an open window grid on the
back keep room air moving past the sensors. Stands on its own flat bottom.

- [funhouse-shell.stl](enclosure/funhouse-shell.stl): front, walls and roof. Print face down,
  as exported. 0.8 mm skin over the LEDs: white filament glows best.
- [funhouse-back.stl](enclosure/funhouse-back.stl): back wall + sensor mount. Print flat.
- [funhouse-shutters.stl](enclosure/funhouse-shutters.stl): 8 Bahama shutters. Print
  separately in a second color, glue the tab to the wall above each side window.

Hardware (any M2.5 nylon standoff kit):

- FunHouse: 4x M2.5 x 10 mm screws from the front through the shell posts and board, 4 nuts behind.
- Sensors: 8x M2.5 6+6 mm male-female standoffs through the back wall (nuts outside),
  8x M2.5 x 6 mm screws. Sensors face forward; STEMMA QT cables run inside.
- Back wall: 3x M2.5 x 10 mm screws into the shell's pilot holes.

0.2 mm layers, no supports. `generate.py` rebuilds the STLs and `render.py` draws the
previews, both plain Python (Pillow for the renders). Not test-printed yet.

![Front](enclosure/render-front-left.png)

## License

MIT
