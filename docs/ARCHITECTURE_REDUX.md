# Architecture Redux: Modular Track Segments

> Status: proposed direction, with Milestone 1 implemented and validated.
> Date: 2026-06-19.

## 1. Why this document exists

The project set out to generate 3D-printable marble tracks. Linear tracks print
fine; **serpentine tracks break**. Investigation (see §3) shows the breakage is
not a tuning problem — it is structural to the "one global spline, swept whole"
model. This document records the diagnosis and proposes a redesign centred on a
shared **interface contract** that makes connectable, printable segments the
primary artifact.

The new requirement that drives the redesign: track segments must **connect to
each other**, with interfaces that are

- planar faces, normals at **right angles or 45°**, and
- at **defined grades** (flat, or a small fixed grade).

That requirement is incompatible with a freeform global spline (a spline crosses
any cut plane at an arbitrary angle and grade) and is the defining property of a
**modular kit-of-parts** system.

## 2. The architecture today (before the redux)

```
curve_generator.py          definition.py            generation.py
(waypoint synthesis)   →    (one global B-spline)  →  (loft a U-channel
 SERPENTINE/SPIRAL/...      splprep through ALL        through ~100 oriented
 → control points           waypoints, 500 samples)    cross-sections)
```

- **Stage 1** synthesises waypoints for the *whole* run and fits a single
  B-spline through them.
- **Stage 4** sweeps one profile down the entire spline by lofting ~100
  cross-sections, each oriented by `world_z × tangent` and then re-rotated for
  banking.
- **Stages 5–9** (supports, and crucially **segmentation with registration
  features**) are stubs. `printing/` is empty — the part that would create
  connectable interfaces was never built.

## 3. Diagnosis: why serpentine fails (with evidence)

Running `examples/tracks/serpentine_demo.py` exposes three independent failures
that all trigger on curvature:

1. **The path generator cannot honour `min_radius` on serpentines.** A demo
   asking for `min_radius=80 mm` produces an **8.9 mm** min radius — the
   waypoints fold back on themselves. The "physics fix" just deletes control
   points (7 → 4) until it stumbles onto 51.5 mm, still below target, discarding
   the requested curve detail. A straight line has infinite radius, so linear
   never trips this.

2. **The sweep frame is not parallel-transported, and banking adds twist.** Each
   loft section is oriented from `world_z × tangent` (`generation.py:379`), then
   re-rotated per section for banking (`:416`). On a straight track the tangent
   is constant → sections are parallel → clean loft. On a serpentine the frame
   swings and twists section-to-section, so the loft through 100+ sections is
   fragile. OCCT reports "success" with no exception even when the result is
   geometrically degenerate; a mesh can be edge-watertight yet self-intersecting,
   which is **unprintable**.

3. **The FLAT serpentine is literally a straight stick.** The flat demo passes
   `physics_sim=None`, but the banking-summary block dereferences
   `physics_sim.physics_points` unconditionally (`:433`) → `NoneType` exception
   → silent **fallback to linear extrusion along Z** (`:475`). The exported
   `serpentine_demo_track_FLAT.stl` is a 418 mm straight extrusion, not a
   serpentine.

   ```
   ⚠️  Spline sweep failed: 'NoneType' object has no attribute 'physics_points'
   🔄 Falling back to linear extrusion...
   Linear extrusion: 417.8mm
   ```

The freeform "generate serpentine, sweep it whole" model fights us on three
fronts at once.

## 4. The redesign: one contract, two front ends, one back end

```
            ┌─────────────────────────────────────────────┐
            │   INTERFACE CONTRACT  (track/interface.py)   │
            │   Heading(8 @ 45°)  ·  Grade(flat|small)     │
            │   Port(pos, heading, grade)                  │
            │   Segment(solid, entry_port, exit_port)      │
            │   mate(A,B) · place() · Track assembly        │
            └───────────────▲─────────────────▲─────────────┘
       emits segments       │                 │      emits segments
   ┌────────────────────────┴───┐   ┌─────────┴──────────────────────┐
   │ FRONT END A: KIT COMPOSER  │   │ FRONT END B: HYBRID SLICER     │
   │ primitives.py              │   │ slicer.py (planned)            │
   │ straight/curve45/curve90/  │   │ freeform spline → robust sweep │
   │ grade-transition           │   │ → snap tangents to legal       │
   │ serpentine = curve L/R seq │   │   headings/grades at stations  │
   │                            │   │ → cut at vertical planes       │
   └────────────────────────────┘   └────────────────────────────────┘
                         │                       │
            ┌────────────▼───────────────────────▼────────────┐
            │  BACK END (shared, planned)                      │
            │  registration features (keyed faces)             │
            │  per-segment physics validation                  │
            │  assembly: compose port transforms → preview     │
            │  export: per-segment STL + assembly STEP/3MF +   │
            │          connection manifest                     │
            └──────────────────────────────────────────────────┘
```

A `Segment` is the **same object** whether it came from composing primitives or
from slicing a freeform sweep. Registration, validation, assembly, and export
are written once. The user gets both the robust kit option *and* the organic
hybrid option without two parallel codebases.

### 4.1 The contract

- **Heading**: 8 unit vectors at 45° increments → right angles *and* 45s
  natively. (`Heading` enum.)
- **Grade**: enumerated channel pitch `{FLAT, DOWN_SMALL, UP_SMALL}` — a fixed
  small pitch. (`Grade` enum.)
- **Port** `(position, heading, grade)`, where `heading` is the **outward face
  normal** (direction of travel leaving the segment through that face). Mating
  face is a **vertical plane** normal to the heading — so interfaces are
  literally square/45° in plan, easy to key, easy to print against the bed. Two
  ports mate iff positions coincide, headings are opposed, and grades cancel
  (`pitch(A) + pitch(B) == 0`).
- **Lattice** (planned for the composer): straights snap to a square grid
  cleanly (axial straights move `U`, diagonal straights move `(U, U)`). **Curves
  do not snap so easily** — see the open question in §4.4; resolving curve/grid
  registration is a prerequisite for the integer cell-occupancy collision scheme,
  not a settled detail. Once it is resolved, independently printed segments line
  up and collision detection becomes integer cell-occupancy instead of 3D
  booleans.

### 4.2 Why this kills the serpentine failures

| Today's failure | Under this model |
|---|---|
| min-radius collapses to 9 mm | each curve is a fixed arc of a radius you choose (≥ min by construction) |
| 100-section loft twists / self-intersects | each primitive is **one** revolve/extrude with a locked up vector |
| FLAT path → `None` bug → straight stick | no global sweep; flat is just a segment with `Grade.FLAT` |
| can't make connectable interfaces | square interfaces are the primitive's *output*, not an afterthought |

Serpentine becomes `straight · curve90L · straight · curve90R · straight …` — a
composition, not a wild spline.

### 4.3 Geometry strategy (the robustness win)

Every primitive is a **single, well-behaved operation** instead of a multi-
section loft:

- `straight` → **extrude** the U-channel profile along its normal.
- `curve` (flat 45°/90°) → **revolve** the U-channel profile about a *vertical*
  axis through the arc centre. Revolving about Z is exact, twist-free, and keeps
  the channel opening pointed at +Z for the whole arc — the exact property the
  loft failed to maintain.

### 4.4 Deliberate simplifications / open questions

- **Banking.** At the demo's 1.2 m/s / 1.6 g, banking is marginal. Keep joints
  flat so interfaces stay square; if wanted later, bank only the *interior* of a
  curve and ramp back to 0 at the ports. (Not in M1.)
- **Grade convention.** `Port.grade` is the pitch measured along the port's own
  heading. Because a mating face is shared by two opposed headings, a continuing
  descent reads as `exit=DOWN_SMALL` on one side and `entry=UP_SMALL` on the
  other (they sum to zero). Correct, but worth a second look for ergonomics.
- **45° lattice snapping — known blocker (must resolve before M2).** A 90° turn
  exits at `(R, R)`, which lands on a grid for `R = k·U`. A 45° turn exits at
  `(R·sin45°, R·(1−cos45°)) = (0.707R, 0.293R)`; the ratio `1 + √2 ≈ 2.414` is
  irrational, so **no radius makes both components integer multiples of one unit**
  — a 45° curve cannot register on a single-unit square lattice, and the cell-
  occupancy collision plan depends on it. Candidate resolutions: (a) a two-scale
  lattice (axial `U`, diagonal `U·√2`) with the 45° radius chosen to span one
  diagonal cell; (b) treat 45° turns as a *compound macro* (e.g. a pair) that
  returns to the grid; or (c) drop hard snapping and rely on float port-mating
  with a separate 3D collision pass.

  **DECIDED (2026-06-19): option (c).** Ports already mate float-exact (~1e-13),
  so the grid was only ever buying collision detection — which a direct 3D pass
  provides without constraining geometry. The grid is dropped; 45° turns "just
  work". The collision pass is implemented (`Track.collisions()` /
  `solids_overlap()`, §8). The composer (M2) places primitives by port-mating and
  validates the whole assembly with the collision pass.
- **Grade is currently flat-curves-only; placement carries no pitch.** `place()`
  rotates only about Z, and revolve-about-Z produces constant-elevation curves —
  so today elevation changes only on straights and the `Grade` machinery, though
  present in the contract, is not yet exercised by any primitive. A graded/helical
  *curve* needs a richer transform (yaw + pitch, i.e. a full rigid transform) and
  a sweep that is no longer a plain Z-revolve. Treat the placement transform and
  the grade convention as **provisional** until a non-flat segment round-trips
  through build → mate → assemble.
- **Cut-face orientation on grades.** A *vertical* cut face is simplest to
  mate/key/print, but a vertical plane through a pitched channel is an ellipse:
  two graded ports only join slope-continuously if they share pitch and floor
  height (`mates_with` currently checks neither). The alternative — face ⟂ tangent
  — is the geometrically correct seam. Likely answer: **ramp grade to flat at every
  interface** so all seams are flat-on-flat, and reserve pitch for segment
  interiors. To decide with `grade-transition` (M2).

## 5. What to keep / replace / add

- **Keep**: `core/physics.py`, `path/physics_sim.py` (now per-segment),
  `path/definition.py` spline (curve interiors + the hybrid slicer),
  `TrackProfile`, the project/seed/export plumbing.
- **Replace**: `generation.py`'s loft-of-many-sections → robust single-op sweep
  used per segment. `curve_generator`'s freeform-only output → a composer; its
  serpentine/spiral "intents" become composer macros.
- **Add**: `track/interface.py` (contract ✅), `track/primitives.py` (kit ✅),
  `track/composer.py` (front end A), `track/slicer.py` (front end B),
  `track/registration.py` (keyed faces), `printing/assembly.py` (the long-empty
  Stage 9).

## 6. Milestones

1. **Prove the spine** — `interface.py` + robust `straight` and `curve90`
   (single-op, locked up) + mate two + export pieces + assembly + input
   validation + unit tests. ✅ **Done** (see §7, §8).
2. Curve/lattice blocker **resolved** (float-mating + 3D collision pass, §4.4);
   collision pass + serpentine-as-composition **done** (§8). **The headline of M2
   is sloped, space-filling track generation** — see the full plan in §9.
3. Registration features (keyed/twin-pin faces) + assembly manifest +
   manifold/printability gate.
4. Hybrid slicer reusing the same contract.
5. Supports (original Stages 5–8) per segment.

## 7. Milestone 1 results

`examples/tracks/modular_demo.py` builds a 120 mm straight + an 80 mm-radius
90° left curve, mates them, and exports.

- Pieces mate exactly: straight `exit=(120,0,0) E` ↔ curve `entry W`; assembled
  open cursor lands at `(200, 80, 0) N` (matches `(L+R, R)` by hand).
- Each exported piece is a **watertight single manifold** (`euler=2`,
  `winding_consistent=True`) — printable as-is.
- The assembly STL is intentionally two touching bodies (`euler=89`,
  non-watertight as a single mesh) because pieces print separately and snap
  together.

This validates the geometry path on exactly the case (a curve) where the old
loft path is fragile.

## 8. Review findings & follow-ups (2026-06-19)

A multi-agent review (geometry-correctness, design, runtime-adversarial,
code-quality) plus a reflection gate audited the M1 code and this doc. Verdict:
*solid spine, honest diagnosis, real watertight geometry — but the
implementation didn't defend its own contract.* An independent agent confirmed
the positive result: a 5-piece serpentine (`straight·curve90L·straight·curve90R·
straight`) chains correctly, every joint mates at 0.0 mm, the union is a single
watertight body, and L+R cancels back to heading E.

**Fixed in this pass:**

- `make_curve` now rejects `turn_deg` that is not in `{45, 90, 135, 180}` (the
  old code silently snapped e.g. 30° to a 45° heading, making the exit port lie
  about the geometry and kinking the marble path) and rejects radii below the
  channel half-width (was an opaque OCCT error / silent mirror on negatives).
- `ChannelProfile` validates on construction that the channel mouth is narrower
  than the marble (the old default-but-tunable `retention` could silently build a
  profile the marble falls out of) plus basic positivity checks.
- `make_straight` rejects non-positive length.
- `place()` is now genuinely CAD-free for `solid=None` (pure graph/validation),
  and `Track.append` validates the joint *before* building geometry.
- Added `tests/track/` — pure-algebra tests (mate rules, `place()` round-trips,
  exit-coordinate formulas, heading snapping) run without the CAD backend;
  geometry/validation tests are gated on build123d. `uv run --extra dev pytest`.

**Added after the review (M2 groundwork, per the float-mating decision):**

- `Track.collisions()` + `solids_overlap()` — the 3D collision pass. AABB
  pre-filter then boolean-intersection volume; mated neighbours (shared planar
  face, ~0 volume) are not flagged. Tested both ways: a serpentine reports no
  collision; a 360° loop that retraces its first leg is caught.
- `examples/tracks/modular_serpentine.py` — the marquee case the old loft
  pipeline could not build: `straight·curve90L·straight·curve90R·straight`,
  assembled by port-mating, asserted collision-free, exported as 5 printable
  pieces + 1 assembly.

**Still open (tracked above, not yet fixed):**

- The §4.4 **curve/lattice blocker** — must be resolved before the composer (M2).
- **Grade is decorative** until a primitive emits a non-FLAT port and the
  placement transform gains a pitch term (§4.4). The grade sign convention needs
  an explicit invariant + an end-to-end graded round-trip test before first use.
- **Graded-seam continuity** — `mates_with` checks grade-sum but not floor-Z or
  pitch phase; decide vertical-face-with-flat-ramp vs face-⟂-tangent (§4.4).
- **Contract gaps for deferred stages** — `Port` has no roll/key polarity for M3
  registration; `Segment` has exactly two ports (no junctions/merges/loops);
  `mates_with` tolerance ignores real print-fit clearance; `Track.append` has no
  3D collision check. Revisit the contract as each stage lands.
- **Legacy/modular API coexistence** — `generation.py`'s loft path and
  `TrackProfile` are still exported alongside the modular API with no deprecation
  signal, and `TrackProfile` vs `ChannelProfile` is a confusing near-collision.
  Decide the legacy path's fate (deprecate / move to `track.legacy`).

## 9. M2 plan: sloped, space-filling track generation

### 9.1 Motivation

Tracks today are flat (§4.4: grade is decorative; revolve-about-Z makes constant-
elevation curves). M2's goal is **descending tracks generated from space-filling
curves**, which pack maximal track length and height drop into a compact
footprint — exactly what a gravity-driven marble run wants. The space-filling
curve routes the track in plan (XY); **Z descends monotonically with arc length**
so the marble always rolls downhill while the track snakes back and forth.

Key physical constraint: a uniformly *tilted flat* curve does **not** make the
marble follow the path — it rolls down the plane's gradient, cutting across the
channel. The channel floor must descend **along its own travel direction
everywhere**: ramps for straights, **helical** arcs for curves.

### 9.2 The 60°/90° problem → discrete heading families + adapters

A **Gosper (flowsnake)** curve turns 60° (hexagonal); **Hilbert / Moore / Peano**
turn 90° (square). Our `Heading` is the 45° family (8 dirs), so 90° fits but 60°
does not.

**Update (implemented): `Heading` is now a value object carrying any angle** (like
`Grade`), so hex 60°/120° turns are native and exact — no snapping, no separate
enum. A standalone Gosper track lives entirely on the hex rail and needs no
adapters. The **±15° adapter** is still the plan for *mixing* a hex (Gosper) block
with a square (45°) section in one track (not yet implemented).

Original resolution (still the model for mixed-rail tracks):

- `Heading` becomes an angle drawn from a named family: **square** {0,45,…,315}
  and **hex** {0,60,…,300}.
- A Gosper curve lives entirely on the hex rail (60° turns, internally
  consistent — the spike confirmed 60° arcs are watertight).
- An **adapter** primitive — a small **±15°** curve — bridges the rails: the
  nearest square heading to each hex heading is 15° away (60→45, 120→135,
  240→225, 300→315; 0 and 180 already coincide). One adapter (L/R, 15°) snaps any
  hex heading back onto the 45° grid where a Gosper block meets straights or
  another block.
- This mirrors physical track kits (which ship transition/adapter pieces) and
  keeps mating verifiable on discrete headings.

### 9.3 Geometry feasibility (spike, 2026-06-19)

- ✅ arbitrary-angle **flat** revolve curves (60°, 90°) — watertight, euler 2.
- ✅ **ramp** straight (flat profile tilted by grade) — watertight.
- ✅ **helical** (sloped) curve — **resolved**. The degenerate sliver was a
  profile-framing bug; building each cross-section directly on its computed helix
  frame yields watertight curves (euler 2, ~matching the flat-curve volume) via
  either a world-up-locked loft or a frenet sweep. The locked-up loft is used (it
  keeps the channel opening world-up by construction).

### 9.4 M2 work breakdown (the "M2 parts")

- **M2.1 — Pitched placement.** ✅ **Done, and simpler than planned** — a *full*
  rigid frame transform proved unnecessary. Each graded piece bakes a fixed pitch
  (the Grade magnitude) into its geometry and carries UP-entry / DOWN-exit ports,
  so the existing yaw-about-Z + 3D-translate `place()` mates two graded pieces
  slope-continuously, and the grade-sum gate still refuses flat-meets-sloped. No
  `interface.py` change. (The `Heading` hex-family generalization for Gosper is
  tracked under M2.2.)
- **M2.2 — Graded + hex primitives.** `make_ramp` ✅ and `make_helix_curve` ✅
  (watertight; both descend at a fixed grade, and a ramp + helix at the same grade
  join with no kink because the helix tangent pitch is held exactly equal). Still
  to do: the **±15° adapter** curve, 60° hex curves + the hex heading family, and
  the seam-policy decision (perpendicular cut faces — which the graded primitives
  already produce — vs ramp-to-flat at joints; revisit the §4.4 V-notch finding).
- **M2.3 — Space-filling generator** (`track/spacefill.py`). ✅ **Hilbert done.**
  An L-system engine (expand → turtle edge-headings → straight runs + 90° turns →
  emit ramp/helix or flat straight/curve) driven by `SpaceFillingConfig(order,
  radius, straight, grade, profile)`. Every piece descends at a fixed grade; the
  ramp slant is pre-divided by cos(pitch) so the XY footprint matches the flat grid
  exactly and only Z descends. Assembled into a `Track` and validated with the
  collision pass. **Height-drop programmable** (✅): `Grade` is now a value object
  carrying any pitch, so `SpaceFillingConfig(height_drop=…)` solves
  `pitch = atan(drop / plan_length)` to hit a target descent exactly (every piece
  drops `plan_length·tan(pitch)`). **Gosper done** (✅): `generate_gosper` runs the
  hex L-system (60°/120° turns) on the hex rail, reusing the same piece factories;
  the fillet length generalises to `R·tan(δ/2)` (which is `R` at 90°, matching
  Hilbert). Still to do: Moore (closed 90°) and the ±15° hex↔square adapters (only
  needed to splice a Gosper block into a 45° section; a standalone Gosper needs
  none — see §9.2).
- **M2.4 — Composer.** The general kit composer; the space-filling generator is
  one front-end producing its spec.

### 9.5 Suggested sequencing

M2.1 (pitched placement) → M2.2 ramp + helix curve (de-risk the sweep first) →
M2.3 Hilbert (square, simplest to validate slope end-to-end) → Gosper (hex) +
adapters. Each step keeps the M1 test suite green and adds tests.

### 9.6 M2.1 results

`tests/track/test_graded.py`: a ramp descends with run = L·cos θ and drop = L·sin θ;
a 90° helix curve turns and descends; both are watertight single manifolds
(euler 2). A `ramp · helix90L · ramp` chain mates at every joint, descends
monotonically (0 → −16.7 → −34.4 → −51.1 mm), and is collision-free. A flat
straight is refused against a sloped exit. **44 tests pass.**

### 9.7 M2.3 results (Hilbert)

`generate_hilbert` + `tests/track/test_spacefill.py` + `examples/tracks/hilbert_demo.py`:

- Order 1 expands to a 3-edge ⊐ (5 pieces); an order-n Hilbert has 4ⁿ − 1 edges.
- **Order-2, graded: 25 pieces, 144×144 mm footprint, descends 91 mm
  monotonically, every joint mates, collision-free** — exports 25 printable
  pieces + an assembly.
- The flat layout has zero descent at the same footprint, confirming slope is the
  only difference. **52 tests pass.**

This is the first compact, sloped, space-filling marble track produced by the
framework — the original goal of "tracks that slope."

### 9.8 M2.3 results (Gosper / flowsnake)

`generate_gosper` + `tests/track/test_gosper.py` + `examples/tracks/gosper_demo.py`:

- Order 1 is the 7-segment flowsnake base (`[0,5,3,4,0,0,1]` hex headings, 11
  pieces, mixed 60°/120° L/R turns); an order-n Gosper has 7ⁿ edges.
- **Order-2, graded: 83 pieces, collision-free, every joint mates, monotone
  descent**; height-drop solves exactly (target 100 → 100.0 mm). The plan view is
  a recognisable hexagonal flowsnake.
- Enabled by promoting `Heading` to a value object (any angle, exact), which also
  let `make_curve`/`make_helix_curve` drop the 45°-multiple restriction.

### 9.9 Vertical stacking (volume-filling) — `generate_stacked`

**Finding:** a *planar* space-filling track can't pack tighter by overlapping,
because a turn's horizontal span is fixed at `2R` regardless of descent — and with
non-pinching curves (`R ≥ min_curve_radius ≈ 19.5 mm` ≫ track width 23 mm),
adjacent passes are always ≥ 2R apart and never overlap. The footprint is
**radius-limited, not collision-limited.** (Verified: min non-adjacent pass gap
stays positive.)

**To use the Z axis, stack the curve into layers.** `generate_stacked` repeats a
**Moore** (closed-loop) layer N times. Each loop descends exactly
`layer_spacing = track_height + clearance`, so loop k+1 lands directly below loop k
(a short straight connector returns the path to the start XY between loops). Passes
overlay freely in XY and clear vertically by exactly `clearance`; the existing 3D
collision pass verifies it. The marble rolls at one gentle pitch throughout
(momentum), and the footprint stays at **one layer** while track length ×= N — i.e.
it fills a *volume*, the densest a gravity track can be.

The clearance solves trivially: `pitch = atan(layer_spacing / loop_plan_length)`.
Verified: 3 stacked Moore order-1 loops align with **zero XY drift** (all loop-
starts at the same point), descend monotonically, and are collision-free with the
requested clearance.

Still to do: the **mirrored-boustrophedon** stacking option (flip alternate layers
so open Hilbert/Gosper layers stack without the closed-loop connector) — to test
against the Moore approach; and a precise clearance-margin verifier (currently the
gap is exact by construction and checked for non-interpenetration).

## 10. Backlog / open TODOs

Consolidated list of agreed-but-unbuilt work (newest at top):

1. ~~**Random descending track generator (option).**~~ ✅ **Done** —
   `generate_random` / `RandomWalkConfig`: a seeded self-avoiding walk on the 90°
   grid from a fixed start cell to a fixed end cell, descending; self-avoidance
   guarantees collision-free. (`examples/random_demo.py`.) Possible follow-ups:
   45° diagonal moves; allowing XY revisits cleared by descent (denser).
2. ~~**Pack the Gosper (flowsnake) tighter.**~~ ✅ **Mostly done** — Gosper now
   defaults `step` to the *tightest legal value* (largest per-cell fillet demand
   over the runs, ~`2.31R` for order 2), cutting the footprint ~43% (579×540 →
   332×312) with the pass-gap dropping from ~55 mm to ~22 mm (near Hilbert's 16).
   Remaining gaps are inherent to the flowsnake (the 120° fillet `R·tan60°` is
   unavoidably larger than Hilbert's `R`; reducing the radius would re-pinch).
   Further density would need a fundamentally different hex packing.
3. ~~**Per-layer variation in stacking.**~~ ✅ **Done** (with item 5) —
   `generate_stacked_varied`: each layer is rotated `vary_turn` from the last, so
   passes cross at varying path-distances. It builds the layout flat, finds the
   tightest crossing (`crossing_separation`), solves the uniform pitch
   `asin((loaded_height + clearance) / separation)` so even that crossing clears,
   and rebuilds descending. Verified collision-free with the requested headroom
   (e.g. 3 rotated layers, solved pitch 9.4°, 6.3 mm headroom, 0 collisions).
   The earlier finding stands: varying breaks the *free* uniform clearance of
   identical layers, so it costs a steeper descent.
4. **Mirrored-boustrophedon stacking** (open Hilbert/Gosper layers) — test vs the
   Moore closed-loop approach (§9.9).
5. ~~**Precise clearance-margin verifier.**~~ ✅ **Done** —
   `Track.crossing_clearance(width, min_path_gap)` reports the true min vertical gap
   between passes that cross in XY but are far apart on the path (subtract
   `loaded_height` for marble headroom); `Track.crossing_separation(...)` gives the
   tightest crossing's path-distance for the descent solve. Backed by a per-segment
   `centerline` carried through placement. Follow-up: a fully general verifier for
   arbitrary (non-stacked) tracks tuning `min_path_gap` automatically.
6. **Fill-a-target-footprint helper** — pick the densest order + scale to fill a
   given footprint (started, then deferred for the stacking/clearance work).
7. **±15° hex↔square adapters** — only needed to splice a Gosper block into a 45°
   section (§9.2); standalone Gosper needs none.
8. **Registration features (M3)** — keyed/pin mating faces so printed pieces lock
   together; resolve the `Port` roll/key-polarity question.
9. **Supports (M5)** — original Stages 5–8, per segment.
10. **Legacy API cleanup** — deprecate / move `generation.py`'s loft path; resolve
    the `TrackProfile` vs `ChannelProfile` near-collision (§8).
11. **Optional support structures** (revives the original Stages 5–8). ✅ **Done** —
    two generators in `track.supports`: `generate_supports` (tapered **posts** from a
    base plate up to grid points, keep-out drops posts that hit the track — best for
    single-layer tracks) and `generate_tree_supports` (**space colonization**: roots
    on the bbox perimeter grow branches toward attachment-point attractors; growth
    that enters the channel volume is rejected, so branches route *around* the track
    and reach in from below — works on stacked tracks). `examples/tracks/all_supports.py`
    writes a `<name>_supported.png/.stl` for every track style.
    - **Perimeter trunks (tall-stack reach)** ✅ — a stacked track *fills its column*
      and the inter-pass gaps are smaller than the channel keep-out, so a tree from the
      base can't thread up the middle and used to stall low. Fix: build **explicit
      vertical trunks** up each clear rail line (corners just outside the footprint),
      then let space colonization sprout branches from the trunk nodes inward to the
      track attractors. Explicit trunks (vs ladder *attractors*, which climb weakly when
      sparse and grow an un-printable forest when dense) guarantee full-height reach at a
      printable piece count — a 4-layer / 117 mm stack reaches the top with ~76 solids.
      `n_rail` / `climb_step` tune the trunk count and rung spacing.
    **Remaining:** deep *interior* attractors at high levels are still hard (no clear
    vertical corridor through a dense stack) — only their outer passes + the perimeter
    trunks are reached; fine for stability, not 100% coverage.
12. ~~**Long variable sweeps & twists.**~~ ✅ **Done** — two styles:
    `generate_stacked_random` (sprawling organic descent — per-layer random loops +
    twist) and `generate_stacked_dense` (compact: one tabu random walk that
    re-crosses its own footprint, descent solved for clearance). Both collision-free.
    Tuning notes: **`tabu` sets the pitch** (re-crossing spacing); **`n_steps` sets the
    fill** (≈3× grid cells → a full ~3-layer stack; the old default 80 only reached
    ~1.5 layers); **`grid` sets the footprint**. The walk is now a **backtracking DFS
    with Warnsdorff ordering** (`_backtrack_walk_headings`) instead of a greedy
    random walk — it reaches the target length without dead-ending, which unlocks the
    gentle-descent end: high `tabu` no longer starves the walk, so the default aims for
    a ~5° descent (8×8 / n=200 → ~90 pieces, **4.9° pitch**, 6.2 mm headroom, ~3 layers,
    still 203×203). Backtracking lives in the *search* only — the emitted path is a
    single continuous track.
13. **`Track.collisions()` is O(n²) booleans** → OOMs/hangs past ~90 pieces. Fine for
    small tracks, but the long generators (dense/varied/random) are collision-free *by
    construction* (the clearance solver), so verify them with the fast geometric
    `crossing_clearance` instead. TODO: a spatial-hash / AABB broad-phase so
    `collisions()` scales to large assemblies.
14. **Fluid (non-blocky) tracks** ✅ — every square-grid generator only turned 90°, so
    the tracks read as blocky. `generate_fluid` walks an **8-connected** grid (45°
    headings) with the same backtracking DFS, emitting 45°/90° turns (Gosper-style
    per-turn fillets `R·tan(δ/2)`), so the path flows diagonally. Re-crosses + solves
    the descent like the dense walk. Done since:
    - **45° bias** — a `gentle` weight prefers 45° turns over straights over 90° (a
      tunable secondary to Warnsdorff); default 3.0 ⇒ ~80% of turns are 45° (was ~36%),
      a markedly smoother flow.
    - **Fluid by default for the walk generators** — `generate_stacked_dense(fluid=True)`
      (delegates to `generate_fluid`) and `RandomWalkConfig.fluid=True`/`generate_random`
      (8-connected self-avoiding walk via `_one_fluid_path`, which **forbids the diagonal
      X-crossing** so the single pass stays planar; step widened to `1.45·width` so
      diagonal passes clear orthogonal ones). `fluid=False` restores the 90° grid.
    - **L-system corner-rounding** — `SpaceFillingConfig.chamfer` rounds each 90° corner
      into two 45° turns + a `chamfer`-long diagonal (`_chamfered_pieces_from_headings`),
      so Hilbert/Moore flow too. Each corner now projects `R + 0.707·chamfer` onto its
      leg, so both adjacent straights shrink by `0.707·chamfer` — keeping every run on
      its original grid line (no drift → still collision-free). Needs `straight ≥ √2·chamfer`
      (so it trades against the tightest packing). hilbert_demo defaults to it.
    Every generator can now flow; the only pure-90° layouts left are the *tightest-packed*
    ones (straight=0 leaves no room for the chamfer).
