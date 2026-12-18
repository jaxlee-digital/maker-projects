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

A Florida-coastal house. The FunHouse is the main house with its screen flush to the
front, set into the wall like a recessed front door. The 5 roof LEDs show through open
round "attic window" cutouts. A one-story wing on the left with a 45 degree hip roof holds
the PMSA003I behind two shuttered windows; the SCD-30 sits behind the FunHouse with its
sensor facing out the back. About 126 x 94 x 23 mm, stands on its own. The front yard is
engraved: ground line, a paver sidewalk whose open paver is the reset button, a mailbox
(USB-C sits behind it), grass and shrubs. The USB-C cable enters through a long two-pane
window on the main house's right side.

- [funhouse-shell.stl](enclosure/funhouse-shell.stl): front, walls and roofs. Print face down,
  as exported.
- [funhouse-back.stl](enclosure/funhouse-back.stl): back wall + sensor mounts. Print flat, pads up.
- [funhouse-roof-caps.stl](enclosure/funhouse-roof-caps.stl): glue-on roof caps that give both
  roofs a 1.5 mm front overhang (the shell prints face down, so overhangs are separate).
  White or a roof color.
- [funhouse-shutters.stl](enclosure/funhouse-shutters.stl): 5 Bahama shutters (2 wing front,
  3 side windows). Print separately in a second color, glue the tab above each window.

Hardware (M2.5 nylon standoff kit):

- FunHouse: 4x M2.5 x 8 screws from the front through the shell posts and board, 4 nuts.
- SCD-30: 4x M2.5 6+6 male-female standoffs (x6 screws on the sensor side, nuts outside the back wall).
- PMSA003I: 4x M2.5 x 12 screws through the board, back-wall pads and wall, nuts outside.
- Back wall: 4x M2.5 x 8 screws into nuts dropped in the hex pockets in the shell: two in the
  wing's bottom corners, two in buttresses on the main house's right wall. All four sit outside
  the FunHouse outline so the board drops in from the back (`generate.py` checks this).
- USB-C: a straight cable goes in through the main house's right side window.

0.2 mm layers, no supports. `generate.py` rebuilds the STLs and `render.py` draws the
previews, both plain Python (Pillow for the renders). PMSA003I height is measured
(15 mm). First test print (2026-12-12) found the old back-wall screw bosses blocked the
FunHouse from going in; moved outside the board outline, reprint pending.

### Clip version (no screws)

`python3 generate.py clip` writes the `-clip` files. Not test-printed yet.

- [funhouse-shell-clip.stl](enclosure/funhouse-shell-clip.stl): no front screw holes. The
  front posts end in pegs that locate the FunHouse.
- [funhouse-back-clip.stl](enclosure/funhouse-back-clip.stl): the back is a plug that sits
  inside the walls plus a flange on the rim. Two rigid hooks go into windows in the wing's left
  wall first, then press the right side: two flex arms cut into the plate click into windows
  in the right wall. Four tubes on the back clamp the FunHouse at its mounting holes. The
  sensors press onto pegs. To open, push the two right-side bumps in through their windows.
- [funhouse-roof-caps-clip.stl](enclosure/funhouse-roof-caps-clip.stl): same caps, 2.4 mm
  longer to match the deeper shell. Shutters are unchanged.
- [clip-test.stl](enclosure/clip-test.stl): print first (~15 min). A small rim and back with the
  same hooks, arm and bumps, plus a peg gauge (2.2 to 2.7 mm, the notch marks the small end).
  Try the gauge pegs in the sensor boards' holes and set `PEG_PRESS` in `generate.py` to the
  snug one.

![Clip version from the back](enclosure/render-back-clip.png)

![Front](enclosure/render-front.png)

## License

MIT
