# Three-lane screw lift

Turn the orange wheel clockwise as seen from above. A right-hand screw
lifts 16 mm marbles. Three fixed slots stop the marbles from spinning
with it. Each slot twists 60° clockwise from its return to its outlet.
The raised rim keeps the marble near the shaft. At the top, a cone pushes
it over the rim and onto the downhill track.

![Climb only, with transparent walls](../examples/tracks/outputs/auger/Climb.gif)

The wheel turns in one direction with no return stroke. With a steady
supply, each lane has one place per turn. The three lanes reach their
outlets 120° apart. At 10 rpm that would mean one marble every two seconds
after the lift fills. The animation shows the climb, not how a queue feeds.
The screw rises 35 mm per turn. A marble rises about 33.4 mm per turn in
the full tower's twisted section because it also moves around the shaft.

## Print and assemble

Choose the [full plate](../examples/tracks/outputs/auger/H3C.3mf) for the
270 mm tower or the [short plate](../examples/tracks/outputs/auger/short/H3C.3mf)
for the 200 mm tower. Both use six objects. To change height, swap only
the screw and guide. The [assembly](../examples/tracks/outputs/auger/Assembly.3mf)
shows where the parts go. Don't print it in place.

1. Keep the parts upright at 100% scale. Assign filaments by object in
   Bambu Studio. The 3MF has no printer or nozzle assignments. Review the
   start of the spiral, slot roofs and the tall screw in the layer preview.
   Leave the slots free of trapped support. Consider a brim for the screw.
2. Clean strings from the guide and bearings. Set the three lower ramps
   on a flat surface. Seat the guide on the three pins, then the outlet
   block on the guide. Check that the slots meet at both joints. The
   upper arms must sit between the lower arms when viewed from above.
3. Lower the screw, round end first, into the bottom bearing. Fit the cap
   over the shaft and onto the upper pins. Slide the wheel over the square
   end. The wheel rests on the shaft shoulder, 2 mm above the cap.
   Keep the stack upright. The pins locate parts but do not lock them.
4. Hold the base and turn the wheel slowly. Check for rubbing through
   several turns. The design allows 0.4 mm radial play at the bearings
   and 0.8 mm between the flight and the bore. Check the fit before
   adding marbles. If the wheel binds, stop and lift out the screw.

![Section through a return and an outlet](../examples/tracks/outputs/auger/Section.png)

## Test the feed

Place a tray beneath each open outlet. Start with one ball on the lower
ramp. Let it wait for a gap between turns. Check that it climbs and
leaves through the outlet 60° clockwise from that return. Repeat for
each lane. Next try two balls on one ramp, then all three lanes. Watch
for a second ball wedging at the inlet or a ball riding past the exit.
Stop turning at the first sign of resistance. Remove the wheel and cap
to clear the tower. Don't force it.

The six ports match the [piston lift](CENTRAL_MACHINE.md) at the same
stroke setting. The full tower keeps the outlet floors at Z 210 and
the returns at Z 53. Use [ports.json](../examples/tracks/outputs/auger/ports.json)
for the lane pairs, keys and port angles. Keep a 40 mm radius free around
the axis, plus the arms and room above to remove the screw. This module
has no outer tracks, gate or motor.

## Rebuild and check

With solidcraft-cli on PATH, run from the repo root:

    uv run python examples/tracks/screw_lift.py --motion
    uv run python examples/tracks/screw_lift.py --stroke 110 --out examples/tracks/outputs/auger/short

Choose 110, 145, 180 or 215 mm for the original stroke setting. Each
35 mm step adds one turn. Use --fit for pin and wheel socket clearance
per side, in mm. In [SolidCraft](../examples/tracks/outputs/auger/Auger.sc)
set Turn in degrees to inspect the wheel and screw. Regenerate from
Python to update all files together.

SolidCraft checks for intersections. The generator reloads the 3MF
parts, checks the plate and samples 936 ball positions per size against
the fixed and rotating surfaces. It assumes an open gap at entry and
slow turning at release. The tests check geometry, not friction, wear,
print errors, or the motion of a waiting queue.

Bambu Studio 02.09.02.62 sliced both sizes without plate warnings on the
H3C 0.4 mm, 0.20 mm Standard and PLA Basic presets. It estimated 9 h 52 min
for the full plate and 8 h 5 min for the short one. No physical print
or continuous feed trial has taken place.
