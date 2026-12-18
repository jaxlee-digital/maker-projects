# Jaxlee box

Hinged storage box with bow-tie latch clips and the Jaxlee Digital logo + name debossed in the
lid. Rebuilt larger from the box Sheehan liked (2026-12-18), sized for the A1 mini.

## What it is

- Body 160 x 120 x 60 mm outer (131.5 deep with hinge and latch pads), lid 25 mm.
- Knuckle hinge on the back (7 knuckles), pin = 1.75 mm filament (140 mm piece).
- 2 bow-tie latch clips on the front (catalog #14), sitting in pockets in raised pads.
- Body lip (inner half of the wall) slides inside the lid skirt (outer half) to line up.
- Logo 82 x 69 mm, flush with the lid top in a second color (first 0.6 mm of the print).
- All sizes are constants at the top of `generate.py` (W, D, HB, HL, LOGO_W ...).

## Files

| File | Print |
|---|---|
| jaxlee-box-body.stl | upright, open side up, no supports |
| jaxlee-box-lid-2color.3mf | top face down, no supports. Lid + logo as 2 parts of one object: set the logo part to the second color |
| jaxlee-box-lid.stl | single-color lid, flat top, no logo |
| jaxlee-box-clips.stl | flat, 4 clips (2 spare) |
| test-latch.stl | print first: pocket block + 1 clip (~10 min) |
| test-hinge.stl | print first: 2 hinge pieces, test with a filament pin (~10 min) |

## Common commands

```bash
cd ~/.openclaw/workspace/hardware/jaxlee-box
python3 generate.py          # writes all STLs (~3 s), checks they fit the 180 mm bed
python3 render.py            # render-front/back/lid-top/open.png (~2 min, needs Pillow)
```

Tuning after the test prints:
- Clip too loose / too tight: `CLIP_BUMP` (0.35; interference = CLIP_BUMP - PCLR).
- Hinge stiff: `SEG_GAP` (0.4) or `PIN_R` (1.0).
- Bigger/smaller box: `W`, `D`, `HB`, `HL` (asserts stop anything over the bed).

## Assembly

1. Push a 140 mm length of 1.75 mm filament through the knuckles. Melt or bend both ends.
2. Close the lid, press each clip into its pocket (neck on the seam). Pop out with a fingernail
   in the notch under the clip.

## Decisions / history

- 2026-12-18: first version. Original model file wasn't on this machine, so rebuilt from the
  photos rather than scaled (scaling would thicken the clips and walls too). Raised logo isn't
  printable on a lid that prints face down, so it's debossed; the inlay part gives a 2-color
  version if the AMS is used. Not test-printed.
- 2026-12-18: Sheehan didn't want the visible cutout. Lid top is now flat: the logo is a second
  part in the first 0.6 mm, shipped as a pre-aligned 2-part 3MF. Single-color STL has no logo.
