# Dog-door step brackets

Two printed brackets hold a wooden step in front of the dog door, so a short dog climbs about 95 mm instead of 190 mm in one go.

## Design (v1, 2026-12-22)
- Side profile: back plate against the dog-door trim, shelf at 76 mm, front leg down to the floor, 45 deg gussets under the shelf. 30 mm wide.
- Weight path: dog > board > shelf > back plate and front leg > floor. The frame carries no load.
- Board: 1x6 (19 x 140 mm actual). Shelf top 76 mm + 19 mm board = 95 mm step.
- Board to bracket: 2 wood screws per bracket from underneath, 4.5 mm square holes (#8 or 4 mm screws, 25 to 30 mm long). Screws because it's load-bearing (3d-print-design rule).
- Bracket to door: open-top slot (4.5 mm wide, 150 to 178 mm from the floor) in the back plate, thinned to 3 mm there. Loosen the existing frame screw, drop the bracket down over it, tighten. Locator only.
- Back plate top at 178 mm, below the trim top (~190), so the flap still clears.
- Brackets go at the two frame screws. Board length: screw spacing + 30 mm or longer.

## Measurements used (from photos, about +/- 5 mm)
- Threshold to trim top: ~190 mm (7.5 in)
- Trim bottom edge: ~137 mm
- Frame screw: ~32 mm below trim top (~158 mm from the floor), head ~7.5 mm

## Print
- PETG, 4 walls, 40% gyroid, 0.2 mm layers. About 115 g per bracket.
- Lay it on its side (profile flat on the bed). No supports. Print 2.
- Felt or rubber pads under the feet.

## Files
- `generate.js`: parameters at the top. `node generate.js` rewrites the STL.
- `dog-step-bracket.stl`: v1 (188 triangles, every edge closed).

## Open questions
- Dog weight (design assumes a small dog, under ~15 kg).
- Step on the floor or on the threshold? The slot range (150 to 178) absorbs about 20 mm of difference.
- Frame screw long enough to clamp an extra 3 mm? If not, one about 1/4 in longer.
- Door swing: if the door opens, the step has to come off first.

## Test-print results
| Date | Result | Change |
|---|---|---|
| | | |
