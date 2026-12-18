# Jaxlee box

Hinged storage box with bow-tie latch clips and the Jaxlee Digital logo + name debossed in the
lid. Rebuilt larger from the box Sheehan liked (2026-12-18), sized for the A1 mini.

## What it is

- Body 160 x 120 x 60 mm outer (131.5 deep with hinge and latch pads), lid 25 mm.
- Snap hinge on the back (7 knuckles), no pin: cone pins on the lid knuckles click into cone
  sockets in the body knuckles. The lid drops straight down; ramped grooves guide the pins in.
- 2 bow-tie latch clips on the front (catalog #14): 4.2 mm thick, in 4.6 mm deep pockets in
  5 mm pads. Teeth in the pocket walls click into V-notches on the clip's spring tines.
- Body lip (inner half of the wall) slides inside the lid skirt (outer half) to line up.
- Logo 82 x 69 mm as a separate badge (backing grown 4 mm around the art so it's one piece,
  raised logo on top). The lid top is flat.
- All sizes are constants at the top of `generate.py` (W, D, HB, HL, LOGO_W ...).

## Files

| File | Print |
|---|---|
| jaxlee-box-body.stl | upright, open side up, no supports |
| jaxlee-box-lid.stl | top face down, no supports. Flat top: no logo, no cutout |
| jaxlee-box-logo-badge.3mf | logo as its own piece, face up. Backing + raised logo as 2 parts: give the logo part the second color. Glue or tape onto the lid |
| jaxlee-box-logo-badge.stl | same badge, single color |
| jaxlee-box-clips.stl | flat, 4 clips (2 spare) |
| test-latch.stl | print first: pocket block + 1 clip (~10 min) |
| test-hinge.stl | print first: 2 hinge pieces, press together to test the snap (~10 min) |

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

1. Set the lid straight down on the body and press over the hinge until all pins click in.
2. Close the lid, press each clip into its pocket (neck on the seam). Pop out with a fingernail
   in the notch under the clip.

## Decisions / history

- 2026-12-18: first version. Original model file wasn't on this machine, so rebuilt from the
  photos rather than scaled (scaling would thicken the clips and walls too). Raised logo isn't
  printable on a lid that prints face down, so it's debossed; the inlay part gives a 2-color
  version if the AMS is used. Not test-printed.
- 2026-12-18: Sheehan didn't want the visible cutout. Lid top is now flat: the logo is a second
  part in the first 0.6 mm, shipped as a pre-aligned 2-part 3MF. Single-color STL has no logo.
- 2026-12-18 15:40: per Sheehan's photos of the original: latches deeper (pad 5, pocket 4.6,
  clip 4.2) with tooth/notch click; hinge is now snap-together (cone pins + ramped sockets), no
  filament rod. Tune: `SNAP_H` (pin engagement), `RAMP_T`, `TOOTH`. Not test-printed.
- 2026-12-18 15:45: Sheehan wants the logo as a separate piece and a lid with no embossing.
  Lid top is plain; logo is a badge (0.8 mm backing + 1.0 mm raised logo). 2-color lid 3MF dropped.
