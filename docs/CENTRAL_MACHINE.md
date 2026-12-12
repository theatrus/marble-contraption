# Central hand lift · prototype 1

For continuous rotation, see the [three-lane screw lift](SCREW_LIFT.md).
It uses the same six track joints.

This bench model takes one 16 mm marble at a time. Three lower lanes
feed a sliding piston. Its sloped top sends the marble toward the handle
when it reaches the distributor. You choose the outlet before loading.
The short catch replaces one future track. The other two outlets are open.
The model has no motor, automatic gate or outer runs.

![Central lift with the handle partway up](../examples/tracks/outputs/central/Central.png)

## Print and check the joint first

Open [Joint.3mf](../examples/tracks/outputs/central/Joint.3mf) in Bambu Studio.
Keep four separate objects at 100% scale in their supplied orientations.
Choose the H3C and your filament. The plate carries geometry only. The colors
in SolidCraft identify parts and have no nozzle assignments.

1. Lay the distributor and catch on a flat table, lanes up. Butt the open
   end of the catch against one arm. Press a two-pin key into each side
   from above. The table sets the floor height. The keys hold the parts
   together in plan.
2. Run a fingertip along the joint. Both floors should meet without a step.
   Release a marble about 20 mm out from the center, on the chosen arm.
   It should cross the seam and stop in the catch. Repeat on all three arms.
3. If the pins bind, first check for a flared print edge. The 4.8 mm pins
   have 5.3 mm sockets. To try more space, regenerate with
   `--fit 0.30` (radial mm). Use the same setting for both plates.

## Assemble the lift

![Cutaway with the piston down, return at left and catch at upper right](../examples/tracks/outputs/central/Section.png)

Print [Lift.3mf](../examples/tracks/outputs/central/Lift.3mf) for the seven remaining
pieces. [H3C.3mf](../examples/tracks/outputs/central/H3C.3mf) includes **all 11**
if you prefer one print. Use [Assembly.3mf](../examples/tracks/outputs/central/Assembly.3mf)
only to inspect the assembled positions.

1. Stand the three-arm collector on a level surface. Inspect the bore and
   arches for strings. Check that the piston slides freely, flat end down.
   The piston has 0.4 mm radial clearance in its guide.
2. With the piston at the bottom, align its side hole with the slot facing
   the desired outlet. Push the handle rod through that slot into the hole.
   Leave about 2 mm between the grip and the tower. If the piston spins,
   take the cap off and turn the piston until the hole lines up.
3. Insert the three long dowels into the top of the tower. Lower the
   distributor over them. Its arms should line up with the handle slots,
   halfway between the returns. Center the cap so the piston slides across
   the joint without catching. Test the full stroke slowly with no marble.
4. Set the hollow stand on its foot under the chosen outlet, with the
   40 mm side along the track. Rest the catch on it. Fit both keys as in
   the bench test. The stand carries the load. Keep its foot level with
   the tower base.
5. Put a tray under the machine during testing. Lower the handle fully.
   Roll **one** marble down a return and let it settle. Hold the base and
   raise the handle slowly until the marble leaves. Never force a jam.
   Check that the marble enters the catch. Remove it before lowering the
   handle. A second marble can wedge against the piston.
6. Test each return. To switch outlets, remove the marble and handle,
   turn the piston by 120°, and move the handle, stand, catch and keys
   together to the new outlet. Repeat for all nine combinations. Record
   stalls, wrong exits, joint bumps or loose fits before adding longer runs.

## Change the design

Run from the repo root with `solidcraft-cli` on PATH.

```sh
uv run python examples/tracks/central_machine.py
uv run python examples/tracks/central_machine.py --stroke 135 --fit 0.30 --out build/short
```

The default folder is `examples/tracks/outputs/central`. Open `Central.sc`
in SolidCraft. Change `Travel` from 0 to `Stroke` to inspect the moving
parts. The generator supports 100–240 mm of stroke and 0.10–0.45 mm of radial
pin clearance. Keep the other dimensions fixed for this revision. Rebuild
from Python to update all plates and the port list together. `Central.step`
is the CAD exchange copy.

## Attach larger runs

[ports.json](../examples/tracks/outputs/central/ports.json) records six local
port frames for a single tower. Use `Port.transformed` to rotate and translate
an entire set, and qualify port IDs by tower when linking several machines.
An external segment must mate with the opposite heading and grade.

- The first version uses 18 mm open lanes with a flat rolling surface.
  The port datum sits on that surface at the vertical mating face. The old
  round groove uses a datum under its floor and needs a transition piece.
- At 180 mm stroke, the outlets start at Z 210 and the returns end at Z 53.
  Each outside run has 157 mm of drop. All six ports sit at radius 75 mm
  with a 12% slope. The keys sit 13.5 mm either side of the lane center.
- Keep outside runs and supports out of the central 40 mm radius. Also
  reserve the actual arm volumes, handle access and space to lift the keys.
  The catch and its stand come off when an outside module takes their place.
  Each module needs its own support up to the joint.

## Checks and limits

The generator checks SolidCraft sketches and solid intersections at zero,
half and full lift. It reloads the 3MF files to check named closed parts,
plate spacing, bounds and volumes. It samples nominal marble positions against
the fixed surfaces with 0.015 mm mesh chord tolerance and 0.001 mm numerical
allowance. Contact with a wall or floor is expected. This check does not
predict bounce, friction, off-axis motion or misalignment after printing.

Bambu Studio 02.09.02.62 sliced the default three print files with the
H3C 0.4 mm nozzle, 0.20 mm Standard and PLA Basic presets without a plate
warning. Allow roughly 2 hours for the joint and 6 hours 25 minutes for
the lift using those settings. Check your slicer preview and pin adhesion.
No physical print or marble trial has taken place.
