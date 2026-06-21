"""Space-filling track generators (M2.3) — Front End A's flagship.

A space-filling curve packs a long, descending track into a compact footprint:
the curve routes in plan (XY) while every segment descends at a fixed grade, so
the marble always rolls downhill and the track snakes back and forth without the
passes colliding (adjacent passes are one grid cell apart, wider than the track).

This module implements an L-system engine and a **Hilbert** generator (90° turns,
square rail — fits the existing heading family directly). A Gosper generator
(60° hex turns + ±15° adapters) will live here too; see ARCHITECTURE_REDUX §9.

Pipeline: expand the L-system → turtle-walk to edge headings → group into
straight runs + 90° turns → emit ramp/helix (or flat straight/curve) primitives
→ assemble into a Track → validate with the collision pass.
"""

from __future__ import annotations

import math
import random
from collections import deque
from dataclasses import dataclass, field, replace
from typing import List, Optional, Tuple

from .interface import Grade, Track
from .primitives import (
    ChannelProfile,
    make_curve,
    make_helix_curve,
    make_ramp,
    make_straight,
)

# Standard Hilbert curve L-system. A and B are recursive placeholders (they draw
# nothing); F = forward, + = turn left 90°, - = turn right 90°.
_HILBERT_RULES = {"A": "-BF+AFA+FB-", "B": "+AF-BFB-FA+"}


def expand_lsystem(axiom: str, rules: dict, order: int) -> str:
    """Expand an L-system ``order`` times."""
    s = axiom
    for _ in range(order):
        s = "".join(rules.get(c, c) for c in s)
    return s


def edge_headings(commands: str) -> List[int]:
    """Turtle-walk an L-system string into a list of per-edge headings.

    Heading is in units of 90° (0=E, 1=N, 2=W, 3=S). Each ``F`` emits one edge at
    the current heading; ``+``/``-`` rotate; A/B are ignored.
    """
    heading = 0
    headings: List[int] = []
    for c in commands:
        if c == "F":
            headings.append(heading % 4)
        elif c == "+":
            heading += 1
        elif c == "-":
            heading -= 1
    return headings


def runs_and_turns(headings: List[int]) -> Tuple[List[int], List[str]]:
    """Collapse edge headings into maximal straight runs (lengths in cells) and
    the L/R turns between them."""
    if not headings:
        return [], []
    runs: List[Tuple[int, int]] = []
    i = 0
    while i < len(headings):
        h = headings[i]
        count = 0
        while i < len(headings) and headings[i] == h:
            count += 1
            i += 1
        runs.append((h, count))

    turns: List[str] = []
    for (h0, _), (h1, _) in zip(runs[:-1], runs[1:]):
        d = (h1 - h0) % 4
        if d == 1:
            turns.append("L")
        elif d == 3:
            turns.append("R")
        else:  # pragma: no cover - Hilbert never turns 0° or 180° at a vertex
            raise ValueError(f"unexpected turn of {d * 90}° between runs")
    return [c for _, c in runs], turns


@dataclass
class SpaceFillingConfig:
    order: int = 2
    radius: Optional[float] = None   # default: profile.min_curve_radius (a clean turn)
    straight: float = 20.0           # nominal straight (in plan) between two turns
    grade: Grade = Grade.DOWN_SMALL  # fixed pitch; use Grade.FLAT for a level layout
    height_drop: Optional[float] = None  # if set, overrides grade to hit this exact drop (mm)
    profile: ChannelProfile = field(default_factory=ChannelProfile)
    chamfer: float = 0.0             # >0: round each 90° corner into two 45° turns +
                                     # a diagonal of this length (flowing, not blocky)

    def __post_init__(self):
        if self.radius is None:
            # Tie the corner radius to the channel so the inner wall never pinches.
            self.radius = self.profile.min_curve_radius

    @property
    def cell(self) -> float:
        return self.straight + 2.0 * self.radius


def _plan_length(runs, turns, cell, radius) -> float:
    """Total in-plan path length (straight runs + curve arcs).

    Every piece descends by ``its plan length × tan(pitch)``, so the total drop is
    ``plan_length × tan(pitch)`` — which lets us solve for the pitch that hits a
    target height drop exactly.
    """
    n = len(runs)
    straight = sum(
        count * cell - (radius if j > 0 else 0.0) - (radius if j < n - 1 else 0.0)
        for j, count in enumerate(runs)
    )
    curve = len(turns) * radius * (math.pi / 2.0)  # each turn is a 90° arc
    return straight + curve


def _pitch_cos(grade: Grade) -> float:
    return math.cos(math.radians(abs(grade.pitch_deg)))


def _straight_piece(profile, plan_length, grade, name):
    # A ramp's plan (horizontal) run is slant·cos(pitch); pre-divide so the XY
    # footprint matches the flat grid exactly and only Z descends.
    if grade == Grade.FLAT:
        return make_straight(profile, plan_length, name=name)
    return make_ramp(profile, plan_length / _pitch_cos(grade), grade=grade, name=name)


def _turn_piece(profile, radius, hand, grade, name, turn_deg=90.0):
    if grade == Grade.FLAT:
        return make_curve(profile, radius, turn_deg=turn_deg, hand=hand, name=name)
    return make_helix_curve(profile, radius, turn_deg=turn_deg, hand=hand, grade=grade, name=name)


# Moore curve: a *closed-loop* Hilbert variant (start and end adjacent) — ideal for
# stacking, since each repeated loop lands directly below the previous one.
_MOORE_AXIOM = "LFL+F+LFL"
_MOORE_RULES = {"L": "-RF+LFL+FR-", "R": "+LF-RFR-FL+"}


def _square_segments(axiom: str, rules: dict, config: "SpaceFillingConfig"):
    """Build Segment primitives for a square-rail (90°-turn) L-system curve.

    Shared by Hilbert and Moore; they differ only in axiom/rules.
    """
    if config.order < 1:
        raise ValueError("order must be >= 1")
    if config.straight < 0:
        raise ValueError("straight must be >= 0")
    if config.radius < config.profile.min_curve_radius:
        raise ValueError(
            f"radius {config.radius} too small for the channel; need "
            f">= {config.profile.min_curve_radius:.2f}"
        )

    headings = edge_headings(expand_lsystem(axiom, rules, config.order))
    return _square_pieces_from_headings(headings, config)


def _chamfered_pieces_from_headings(headings: List[int], config, diag: float):
    """Like :func:`_square_pieces_from_headings`, but each 90° corner becomes two 45°
    turns with a ``diag``-long diagonal straight cutting across it (so the track
    flows). The corner now projects ``R + 0.707·diag`` onto each leg (vs ``R`` for a
    90° arc), so both adjacent straights are shortened by ``0.707·diag`` — which keeps
    every run on its original grid line (no drift). Needs ``straight`` ≥ √2·diag."""
    runs, turns = runs_and_turns(headings)
    R, cell, p = config.radius, config.cell, config.profile
    consume = R + diag * _SQRT2 / 2.0  # the corner's projection onto each leg
    n = len(runs)

    lens = [count * cell - (consume if j > 0 else 0.0) - (consume if j < n - 1 else 0.0)
            for j, count in enumerate(runs)]
    if config.height_drop is not None:
        arc = len(turns) * 2.0 * R * math.radians(45.0)  # two 45° arcs per corner
        plan = sum(max(0.0, L) for L in lens) + len(turns) * diag + arc
        grade = Grade(-math.degrees(math.atan2(config.height_drop, plan)))
    else:
        grade = config.grade

    pieces = []
    for j, L_s in enumerate(lens):
        if L_s < -1e-6:
            raise ValueError(
                f"run {j} too short to chamfer (diag={diag:.1f}); reduce chamfer or raise straight"
            )
        if L_s > 1e-6:
            pieces.append(_straight_piece(p, L_s, grade, f"s{j}"))
        if j < n - 1:
            hand = turns[j]
            pieces.append(_turn_piece(p, R, hand, grade, f"c{j}a", turn_deg=45.0))
            if diag > 1e-6:
                pieces.append(_straight_piece(p, diag, grade, f"d{j}"))
            pieces.append(_turn_piece(p, R, hand, grade, f"c{j}b", turn_deg=45.0))
    return pieces


def _square_pieces_from_headings(headings: List[int], config):
    """Turn a sequence of 90°-grid edge headings into descending Segment pieces.

    Shared by the L-system curves (Hilbert/Moore) and the random-walk generator —
    anything that produces a square-grid heading list. ``config`` needs ``radius``,
    ``cell``, ``profile``, ``grade``, ``height_drop``. With ``config.chamfer > 0`` the
    90° corners are rounded into flowing 45° pairs.
    """
    if getattr(config, "chamfer", 0.0) > 0.0:
        return _chamfered_pieces_from_headings(headings, config, config.chamfer)
    runs, turns = runs_and_turns(headings)

    R, cell, p = config.radius, config.cell, config.profile
    if config.height_drop is not None:
        # total drop = plan_length × tan(pitch) ⇒ solve for the exact pitch.
        pitch = math.degrees(math.atan2(config.height_drop, _plan_length(runs, turns, cell, R)))
        grade = Grade(-pitch)
    else:
        grade = config.grade
    pieces = []
    n_runs = len(runs)
    for j, count in enumerate(runs):
        before = j > 0
        after = j < n_runs - 1
        plan_len = count * cell - (R if before else 0.0) - (R if after else 0.0)
        if plan_len < -1e-6:
            raise ValueError(
                f"run {j} straight is negative ({plan_len:.2f}); increase 'straight' or 'radius'"
            )
        if plan_len > 1e-6:  # straight=0 packs to the 2R limit: curves chain directly
            pieces.append(_straight_piece(p, plan_len, grade, f"s{j}"))
        if after:
            pieces.append(_turn_piece(p, R, turns[j], grade, f"c{j}{turns[j]}"))
    return pieces


def hilbert_segments(config: SpaceFillingConfig):
    """Build the ordered Segment primitives for a Hilbert curve."""
    return _square_segments("A", _HILBERT_RULES, config)


def moore_segments(config: SpaceFillingConfig):
    """Build the ordered Segment primitives for a Moore (closed-loop) curve."""
    return _square_segments(_MOORE_AXIOM, _MOORE_RULES, config)


def generate_hilbert(config: SpaceFillingConfig | None = None, **kwargs) -> Track:
    """Generate a Hilbert space-filling track, assembled and ready to validate.

    Returns a :class:`Track`; call ``track.collisions()`` to verify it does not
    self-intersect and ``track.compound()`` / export to get geometry.
    """
    if config is None:
        config = SpaceFillingConfig(**kwargs)
    pieces = hilbert_segments(config)
    return Track(pieces[0]).extend(pieces[1:])


def generate_moore(config: SpaceFillingConfig | None = None, **kwargs) -> Track:
    """Generate a single Moore (closed-loop) space-filling layer."""
    if config is None:
        config = SpaceFillingConfig(**kwargs)
    pieces = moore_segments(config)
    return Track(pieces[0]).extend(pieces[1:])


def _varied_stacked_pieces(base_config, n_layers, grade, vary_turn, vary_hand):
    """Stack Moore loops, rotating each successive layer by ``vary_turn`` (a turn
    connector) so the layers differ — at a single uniform ``grade``."""
    from dataclasses import replace
    p, R = base_config.profile, base_config.radius
    cfg = replace(base_config, grade=grade, height_drop=None)
    loop = moore_segments(cfg)
    pieces = list(loop)
    for layer in range(1, n_layers):
        pieces.append(_turn_piece(p, R, vary_hand, grade, f"rot{layer}", turn_deg=vary_turn))
        pieces.extend(loop)
    return pieces


def generate_stacked_varied(
    base_config: SpaceFillingConfig,
    n_layers: int,
    clearance: float = 8.0,
    vary_turn: float = 90.0,
    vary_hand: str = "L",
) -> Track:
    """Stack *rotated* (varied) Moore layers, solving the descent so every crossing
    clears by ``clearance``.

    Unlike :func:`generate_stacked` (identical layers, uniform free clearance),
    here each layer is rotated ``vary_turn`` from the last, so passes cross at
    varying path-distances. We build the layout flat to find the tightest crossing
    (``crossing_separation``), then solve the uniform pitch
    ``asin((loaded_height + clearance) / separation)`` so even that crossing clears,
    and rebuild descending at that pitch. Validate with ``track.collisions()``.
    """
    if n_layers < 1:
        raise ValueError("n_layers must be >= 1")
    p = base_config.profile
    width = p.total_width
    min_path_gap = 3.0 * base_config.cell  # skip the continuous local track

    # 1. flat layout -> tightest different-pass crossing (XY is grade-independent)
    flat = _varied_stacked_pieces(base_config, n_layers, Grade.FLAT, vary_turn, vary_hand)
    sep = Track(flat[0]).extend(flat[1:]).crossing_separation(width, min_path_gap)

    # 2. solve the uniform pitch that clears the tightest crossing
    needed = p.loaded_height + clearance
    if sep == math.inf:
        pitch = abs(Grade.DOWN_SMALL.pitch_deg)  # no crossings -> a gentle default
    else:
        ratio = needed / sep
        if ratio >= 1.0:
            raise ValueError(
                f"tightest crossing ({sep:.0f}mm apart) cannot clear {needed:.0f}mm; "
                f"use fewer layers, a higher order (longer loops), or less clearance"
            )
        pitch = math.degrees(math.asin(ratio))

    # 3. rebuild descending at the solved pitch
    graded = _varied_stacked_pieces(base_config, n_layers, Grade(-pitch), vary_turn, vary_hand)
    return Track(graded[0]).extend(graded[1:])


def _stacked_random_pieces(walk_cfg, n_layers, grade, vary_turn, seed0):
    """Per-layer *random* loops (variable-length sweeps) chained with a twist
    between layers, all at one ``grade``."""
    p, R = walk_cfg.profile, walk_cfg.radius
    pieces = []
    for layer in range(n_layers):
        cfg = replace(walk_cfg, seed=seed0 + layer, grade=grade, height_drop=None)
        loop = random_walk_segments(cfg)
        if layer > 0:
            pieces.append(_turn_piece(p, R, "L", grade, f"twist{layer}", turn_deg=vary_turn))
        pieces.extend(loop)
    return pieces


def generate_stacked_random(
    walk_cfg: "RandomWalkConfig",
    n_layers: int,
    clearance: float = 8.0,
    vary_turn: float = 90.0,
    seed0: int = 0,
) -> Track:
    """Long, organic descending track: stack a *different* random loop per layer
    (variable-length sweeps), twisting ``vary_turn`` between layers, with the
    descent solved so every crossing clears by ``clearance``.

    Each layer is a seeded self-avoiding walk (so it never overlaps *itself*); the
    solver raises the uniform pitch until the tightest cross-layer crossing clears.
    """
    if n_layers < 1:
        raise ValueError("n_layers must be >= 1")
    p = walk_cfg.profile
    width = p.total_width
    min_path_gap = 3.0 * walk_cfg.cell

    flat = _stacked_random_pieces(walk_cfg, n_layers, Grade.FLAT, vary_turn, seed0)
    sep = Track(flat[0]).extend(flat[1:]).crossing_separation(width, min_path_gap)

    needed = p.loaded_height + clearance
    if sep == math.inf:
        pitch = abs(Grade.DOWN_SMALL.pitch_deg)
    else:
        ratio = needed / sep
        if ratio >= 1.0:
            raise ValueError(
                f"tightest crossing ({sep:.0f}mm apart) cannot clear {needed:.0f}mm; "
                f"use fewer layers, a bigger grid (longer sweeps), or less clearance"
            )
        pitch = math.degrees(math.asin(ratio))

    graded = _stacked_random_pieces(walk_cfg, n_layers, Grade(-pitch), vary_turn, seed0)
    return Track(graded[0]).extend(graded[1:])


def generate_stacked(
    base_config: SpaceFillingConfig,
    n_layers: int,
    clearance: float = 8.0,
    segments_fn=moore_segments,
) -> Track:
    """Stack a closed-loop (Moore) layer ``n_layers`` times into a volume-filling
    track with a gentle continuous descent.

    Each loop descends exactly ``layer_spacing = loaded_height + clearance`` so the
    layer below sits one clear gap under the one above. ``clearance`` is the real
    headroom between a *seated marble* in the lower layer and the floor above (the
    marble protrudes above the channel walls). A short straight connector returns
    to the start XY — one layer down — between loops. The marble keeps rolling at a
    single gentle pitch throughout. Validate with ``track.collisions()``.
    """
    if n_layers < 1:
        raise ValueError("n_layers must be >= 1")
    p = base_config.profile
    layer_spacing = p.loaded_height + clearance  # clear the protruding marble, not just walls
    cfg = replace(base_config, height_drop=layer_spacing)  # solve per-loop pitch
    loop = segments_fn(cfg)
    grade = loop[0].exit.grade  # the DOWN grade at the solved per-loop pitch

    track = Track(loop[0]).extend(loop[1:])
    start = track.placed[0].entry.position
    for layer in range(1, n_layers):
        cur = track.cursor
        dist = math.hypot(start[0] - cur.position[0], start[1] - cur.position[1])
        if dist > 1e-6:  # return to the start XY, one layer down, before repeating
            track.append(_straight_piece(p, dist, grade, f"link{layer}"))
        track.extend(loop)
    return track


# --------------------------------------------------------------------------- #
# Random descending track — a seeded self-avoiding walk on the 90° grid
# --------------------------------------------------------------------------- #
_MOVES = {0: (1, 0), 1: (0, 1), 2: (-1, 0), 3: (0, -1)}  # heading -> grid step (E,N,W,S)
_STEP_HEADING = {v: k for k, v in _MOVES.items()}


@dataclass
class RandomWalkConfig:
    """A randomised descending track on the square grid, with fixed end cells.

    A seeded self-avoiding walk visits distinct grid cells (so the track never
    overlaps itself in XY → collision-free), then descends along it at a grade /
    target ``height_drop``. ``start`` and ``end`` are fixed grid cells; the path
    between them is random per ``seed``.
    """

    grid: Tuple[int, int] = (6, 6)
    seed: int = 0
    start: Optional[Tuple[int, int]] = None   # default: a corner
    end: Optional[Tuple[int, int]] = None     # default: the opposite corner
    tries: int = 12                            # keep the longest of this many random paths
    radius: Optional[float] = None
    straight: float = 0.0                      # tight by default (cell = 2R)
    grade: Grade = Grade.DOWN_SMALL
    height_drop: Optional[float] = None
    profile: ChannelProfile = field(default_factory=ChannelProfile)
    fluid: bool = True                         # 8-connected (45°) walk -> flowing turns

    def __post_init__(self):
        if self.radius is None:
            self.radius = self.profile.min_curve_radius
        if self.start is None:
            self.start = (0, 0)
        if self.end is None:
            self.end = (self.grid[0] - 1, self.grid[1] - 1)

    @property
    def cell(self) -> float:
        return self.straight + 2.0 * self.radius


def _one_random_path(w, h, start, end, rng):
    """One random self-avoiding 4-connected path from start to end (or None)."""
    visited = {start}
    path = [start]

    def rec(cell):
        if cell == end:
            return True
        nbrs = [(cell[0] + dx, cell[1] + dy) for dx, dy in _MOVES.values()]
        nbrs = [n for n in nbrs if 0 <= n[0] < w and 0 <= n[1] < h and n not in visited]
        rng.shuffle(nbrs)
        for n in nbrs:
            visited.add(n)
            path.append(n)
            if rec(n):
                return True
            visited.discard(n)
            path.pop()
        return False

    return list(path) if rec(start) else None


def random_walk_headings(config: RandomWalkConfig) -> List[int]:
    """Seeded self-avoiding walk from ``start`` to ``end`` → grid edge headings.

    Keeps the longest of ``tries`` random paths (longer = more winding / fuller).
    """
    w, h = config.grid
    rng = random.Random(config.seed)
    best = None
    for _ in range(max(1, config.tries)):
        path = _one_random_path(w, h, config.start, config.end, rng)
        if path and (best is None or len(path) > len(best)):
            best = path
    if best is None or len(best) < 2:
        raise ValueError(f"no self-avoiding path from {config.start} to {config.end} on {config.grid}")
    return [_STEP_HEADING[(b[0] - a[0], b[1] - a[1])] for a, b in zip(best[:-1], best[1:])]


def _one_fluid_path(w, h, start, end, rng):
    """One self-avoiding **8-connected** path from start to end (or None), restricted
    to gentle turns (straight, ±45°, ±90° — no 135° kinks) so it flows. Diagonal
    moves that would form an X-crossing with an already-used diagonal are forbidden,
    so the path stays planar (never crosses itself) even with diagonals."""
    visited = {start}
    path = [start]
    diag_edges = set()

    def rec(cell, heading):
        if cell == end:
            return True
        cands = []
        for hh, (dx, dy) in enumerate(_DIR8):
            if heading is not None and (hh - heading) % 8 not in (0, 1, 2, 6, 7):
                continue  # only straight / ±45° / ±90°
            n = (cell[0] + dx, cell[1] + dy)
            if not (0 <= n[0] < w and 0 <= n[1] < h) or n in visited:
                continue
            if dx != 0 and dy != 0:  # diagonal -> reject if it crosses a used diagonal
                cross = frozenset(((cell[0] + dx, cell[1]), (cell[0], cell[1] + dy)))
                if cross in diag_edges:
                    continue
            cands.append((hh, n, dx, dy))
        rng.shuffle(cands)
        if heading is not None:  # bias the search toward 45° turns (flow over right angles)
            cands.sort(key=lambda c: _TURN_PREF[min((c[0] - heading) % 8, 8 - (c[0] - heading) % 8)],
                       reverse=True)
        for hh, n, dx, dy in cands:
            visited.add(n)
            path.append(n)
            de = frozenset((cell, n)) if (dx and dy) else None
            if de:
                diag_edges.add(de)
            if rec(n, hh):
                return True
            visited.discard(n)
            path.pop()
            if de:
                diag_edges.discard(de)
        return False

    return list(path) if rec(start, None) else None


def fluid_random_walk_headings(config: RandomWalkConfig) -> List[int]:
    """Seeded self-avoiding **8-connected** walk start→end → 45°-grid edge headings."""
    w, h = config.grid
    rng = random.Random(config.seed)
    best = None
    for _ in range(max(1, config.tries)):
        path = _one_fluid_path(w, h, config.start, config.end, rng)
        if path and (best is None or len(path) > len(best)):
            best = path
    if best is None or len(best) < 2:
        raise ValueError(f"no fluid path from {config.start} to {config.end} on {config.grid}")
    inv = {v: k for k, v in enumerate(_DIR8)}
    return [inv[(b[0] - a[0], b[1] - a[1])] for a, b in zip(best[:-1], best[1:])]


def random_walk_segments(config: RandomWalkConfig):
    """Build the ordered Segment primitives for a random descending track."""
    if config.straight < 0:
        raise ValueError("straight must be >= 0")
    if config.radius < config.profile.min_curve_radius:
        raise ValueError(
            f"radius {config.radius} too small; need >= {config.profile.min_curve_radius:.2f}"
        )
    if config.fluid:
        # 8-connected flowing walk; step a touch wider than 2R so diagonal passes
        # keep clear of orthogonal ones (a diagonal centre passes ~0.71·step from an
        # adjacent cell centre, which must stay > the track width).
        step = max(2.0 * config.radius, 1.45 * config.profile.total_width)
        return _fluid_pieces_from_headings(fluid_random_walk_headings(config), config, step)
    return _square_pieces_from_headings(random_walk_headings(config), config)


def generate_random(config: Optional[RandomWalkConfig] = None, **kwargs) -> Track:
    """Generate a random descending track on the grid (fixed start/end cells)."""
    if config is None:
        config = RandomWalkConfig(**kwargs)
    pieces = random_walk_segments(config)
    return Track(pieces[0]).extend(pieces[1:])


def _tabu_walk_headings(w, h, rng, n_steps, tabu_k, start=(0, 0), heading0=0):
    """Random grid walk that avoids cells visited in the last ``tabu_k`` steps but
    may revisit older cells. Recent-avoidance keeps re-crossings far enough apart on
    the path that the descent can clear them; older revisits stack into new layers.
    """
    moves = {0: (1, 0), 1: (0, 1), 2: (-1, 0), 3: (0, -1)}
    pos, heading = start, heading0
    recent = deque([start], maxlen=tabu_k)
    headings = []
    for _ in range(n_steps):
        recent_set = set(recent)
        cands = []
        for hh in (heading, (heading + 1) % 4, (heading - 1) % 4):  # straight/L/R, no reversal
            dx, dy = moves[hh]
            nb = (pos[0] + dx, pos[1] + dy)
            if 0 <= nb[0] < w and 0 <= nb[1] < h and nb not in recent_set:
                cands.append((hh, nb))
        if not cands:
            break
        hh, nb = rng.choice(cands)
        headings.append(hh)
        recent.append(nb)
        pos, heading = nb, hh
    return headings


_MOVES4 = {0: (1, 0), 1: (0, 1), 2: (-1, 0), 3: (0, -1)}


def _backtrack_walk_headings(w, h, tabu_k, target, rng, start=(0, 0), max_expansions=400_000):
    """Find a long grid walk that never revisits a cell within ``tabu_k`` steps,
    via depth-first search with **backtracking** and **Warnsdorff** ordering (step
    toward the most-constrained cell first). The backtracking happens only in the
    *search* — the returned heading sequence is a single continuous path (the track
    never retraces). Far more reliable than the greedy walk, which dead-ends and
    leaves the footprint half-filled; this lets ``tabu_k`` go high (gentle descent)
    without starving the walk. Returns the longest heading sequence found.
    """
    def candidates(path, heading):
        recent = set(path[-tabu_k:])
        cur = path[-1]
        order = (heading, (heading + 1) % 4, (heading - 1) % 4) if heading is not None else (0, 1, 2, 3)
        opts = []
        for hh in order:
            dx, dy = _MOVES4[hh]
            nb = (cur[0] + dx, cur[1] + dy)
            if 0 <= nb[0] < w and 0 <= nb[1] < h and nb not in recent:
                # Warnsdorff score: how many onward moves remain from nb
                r2 = set((path + [nb])[-tabu_k:])
                onward = 0
                for d in _MOVES4.values():
                    x = (nb[0] + d[0], nb[1] + d[1])
                    if 0 <= x[0] < w and 0 <= x[1] < h and x not in r2:
                        onward += 1
                opts.append((onward, hh, nb))
        rng.shuffle(opts)
        opts.sort(key=lambda o: o[0], reverse=True)  # popped from the end -> fewest-onward first
        return [(hh, nb) for _, hh, nb in opts]

    path = [start]
    heads = []
    best = []
    stack = [candidates(path, None)]
    exp = 0
    while stack and exp < max_expansions:
        if len(heads) > len(best):
            best = heads[:]
            if len(best) >= target:
                break
        opts = stack[-1]
        if not opts:
            stack.pop()
            if heads:
                heads.pop()
                path.pop()
            continue
        hh, nb = opts.pop()
        exp += 1
        path.append(nb)
        heads.append(hh)
        stack.append(candidates(path, hh))
    return best


def generate_stacked_dense(
    walk_cfg: RandomWalkConfig,
    n_steps: int = 80,
    tabu: Optional[int] = None,
    clearance: float = 6.0,
    seed: int = 0,
    tries: int = 16,
    fluid: bool = True,
) -> Track:
    """Compact, varied, stacked track from a single *tabu* random walk.

    The walk wanders one ``grid`` footprint with variable-length sweeps, re-crossing
    its own footprint at lower levels (the "stack"). ``tabu`` recently-visited cells
    are off-limits so re-crossings are far apart on the path; the descent is then
    solved (flat layout → tightest crossing → pitch) so every re-crossing clears by
    ``clearance``. Compact (one footprint) + variable + collision-free.

    ``fluid`` (default) routes through the 8-connected :func:`generate_fluid` walk so
    the track flows with 45°/90° turns; ``fluid=False`` keeps the original 90°-only
    square grid.
    """
    if fluid:
        return generate_fluid(walk_cfg, n_steps=n_steps, tabu=tabu, clearance=clearance,
                              seed=seed, tries=tries)
    p = walk_cfg.profile
    w, h = walk_cfg.grid
    if tabu is None:
        # Backtracking fills reliably even at high tabu, so we can aim for a gentle
        # ~5° descent (the geometric crossing is tighter than this cell estimate, so
        # the solved pitch lands a little steeper). Bump tabu for a gentler descent.
        gap = (p.loaded_height + clearance) / (walk_cfg.cell * math.tan(math.radians(5.0)))
        tabu = max(6, int(math.ceil(gap)))
    # Backtracking DFS reaches the target length without dead-ending; a few random
    # restarts pick the longest/best-filling path.
    headings = max((_backtrack_walk_headings(w, h, tabu, n_steps, random.Random(seed + k))
                    for k in range(max(1, min(tries, 4)))), key=len)
    if len(headings) < 4:
        raise ValueError("walk too short; use a larger grid or smaller tabu")

    width = p.total_width
    min_path_gap = 3.0 * walk_cfg.cell
    flat = _square_pieces_from_headings(headings, replace(walk_cfg, grade=Grade.FLAT, height_drop=None))
    sep = Track(flat[0]).extend(flat[1:]).crossing_separation(width, min_path_gap)

    needed = p.loaded_height + clearance
    if sep == math.inf:
        pitch = abs(Grade.DOWN_SMALL.pitch_deg)
    else:
        ratio = needed / sep
        if ratio >= 1.0:
            raise ValueError(
                f"tightest re-crossing ({sep:.0f}mm apart) can't clear {needed:.0f}mm; "
                f"raise tabu (spread re-crossings) or lower clearance"
            )
        pitch = math.degrees(math.asin(ratio))

    graded = _square_pieces_from_headings(headings, replace(walk_cfg, grade=Grade(-pitch), height_drop=None))
    return Track(graded[0]).extend(graded[1:])


# --------------------------------------------------------------------------- #
# Fluid walk — 8-connected grid (45° headings) so the track flows diagonally
# with 45°/90° turns instead of only rigid 90° corners.
# --------------------------------------------------------------------------- #
# Headings 0..7 at 45° each: E, NE, N, NW, W, SW, S, SE.
_DIR8 = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
_SQRT2 = math.sqrt(2.0)


def _runs_and_turns_8(headings):
    """Collapse 45°-grid headings into straight runs ``(heading, count)`` and the
    ``(turn_deg, hand)`` turns between them (45°, 90° or 135°)."""
    groups = []
    i = 0
    while i < len(headings):
        h = headings[i]
        c = 0
        while i < len(headings) and headings[i] == h:
            c += 1
            i += 1
        groups.append((h, c))
    turns = []
    for (h0, _), (h1, _) in zip(groups[:-1], groups[1:]):
        d = (h1 - h0) % 8
        if 1 <= d <= 3:
            turns.append((d * 45.0, "L"))
        elif 5 <= d <= 7:
            turns.append(((8 - d) * 45.0, "R"))
        else:  # pragma: no cover - the walk never turns 0° or 180° at a vertex
            raise ValueError(f"unexpected turn of {d * 45}°")
    return groups, turns


def _fluid_pieces_from_headings(headings, config, step):
    """Emit Segment pieces for an 8-connected (45°) heading list. Diagonal runs are
    ``√2`` longer per cell; each turn eats a fillet ``R·tan(δ/2)`` at both ends (the
    same construction the Gosper generator uses for non-90° turns)."""
    runs, turns = _runs_and_turns_8(headings)
    R, p = config.radius, config.profile
    n = len(runs)

    def fillet(td):
        return R * math.tan(math.radians(td) / 2.0)

    def run_len(h, c):
        return c * step * (_SQRT2 if h % 2 else 1.0)

    plans = []
    for j, (h, c) in enumerate(runs):
        d_before = fillet(turns[j - 1][0]) if j > 0 else 0.0
        d_after = fillet(turns[j][0]) if j < n - 1 else 0.0
        plan = run_len(h, c) - d_before - d_after
        if plan < -1e-6:
            raise ValueError(f"run {j} straight is negative ({plan:.2f}); increase step or radius")
        plans.append(max(plan, 0.0))

    if config.height_drop is not None:
        curve_plan = sum(R * math.radians(td) for td, _ in turns)
        L_plan = sum(plans) + curve_plan
        grade = Grade(-math.degrees(math.atan2(config.height_drop, L_plan)))
    else:
        grade = config.grade

    pieces = []
    for j, plan in enumerate(plans):
        if plan > 1e-6:
            pieces.append(_straight_piece(p, plan, grade, f"s{j}"))
        if j < n - 1:
            td, hand = turns[j]
            pieces.append(_turn_piece(p, R, hand, grade, f"c{j}{hand}", turn_deg=td))
    return pieces


_TURN_PREF = {1: 2.0, 0: 1.0, 2: 0.0}  # 45° turn > straight > 90° turn (higher = preferred)


def _backtrack_walk8_headings(w, h, tabu_k, target, rng, start=(0, 0), gentle=3.0, max_expansions=400_000):
    """Backtracking DFS on the 8-connected grid, restricted to gentle turns
    (straight, ±45°, ±90° — no 135° kinks, no reversal) so the path flows. Search is
    Warnsdorff-ordered (move to the most-constrained cell first, to fill), with a
    ``gentle`` bias that prefers 45° turns over straights over 90° corners — higher
    ``gentle`` ⇒ smoother/more-diagonal flow (fewer right angles). Returns the
    longest heading list."""
    def candidates(path, heading):
        recent = set(path[-tabu_k:])
        cur = path[-1]
        order = list(range(8)) if heading is None else [(heading + d) % 8 for d in (0, 1, 7, 2, 6)]
        opts = []
        for hh in order:
            dx, dy = _DIR8[hh]
            nb = (cur[0] + dx, cur[1] + dy)
            if 0 <= nb[0] < w and 0 <= nb[1] < h and nb not in recent:
                r2 = set((path + [nb])[-tabu_k:])
                onward = 0
                for d2 in _DIR8:
                    x = (nb[0] + d2[0], nb[1] + d2[1])
                    if 0 <= x[0] < w and 0 <= x[1] < h and x not in r2:
                        onward += 1
                if heading is None:
                    pref = 0.0
                else:
                    delta = (hh - heading) % 8
                    pref = _TURN_PREF[min(delta, 8 - delta)]
                # higher score tried first (popped from the end): Warnsdorff (low
                # onward) primary, 45°-preference as the gentle bias.
                score = (8 - onward) + gentle * pref
                opts.append((score, hh, nb))
        rng.shuffle(opts)
        opts.sort(key=lambda o: o[0])  # ascending; pop() takes the highest score
        return [(hh, nb) for _, hh, nb in opts]

    path = [start]
    heads = []
    best = []
    stack = [candidates(path, None)]
    exp = 0
    while stack and exp < max_expansions:
        if len(heads) > len(best):
            best = heads[:]
            if len(best) >= target:
                break
        opts = stack[-1]
        if not opts:
            stack.pop()
            if heads:
                heads.pop()
                path.pop()
            continue
        hh, nb = opts.pop()
        exp += 1
        path.append(nb)
        heads.append(hh)
        stack.append(candidates(path, hh))
    return best


def generate_fluid(
    walk_cfg: RandomWalkConfig,
    n_steps: int = 70,
    tabu: Optional[int] = None,
    clearance: float = 6.0,
    seed: int = 0,
    tries: int = 4,
) -> Track:
    """Fluid descending track: an 8-connected backtracking walk that flows
    diagonally with 45°/90° turns instead of only 90° corners. Like
    :func:`generate_stacked_dense` it re-crosses its footprint and the descent is
    solved (flat layout → tightest crossing → pitch) so every crossing clears.
    """
    p = walk_cfg.profile
    w, h = walk_cfg.grid
    step = 2.0 * walk_cfg.radius  # cell at the corner-radius limit
    if tabu is None:
        gap = (p.loaded_height + clearance) / (step * math.tan(math.radians(5.0)))
        tabu = max(6, int(math.ceil(gap)))
    headings = max((_backtrack_walk8_headings(w, h, tabu, n_steps, random.Random(seed + k))
                    for k in range(max(1, min(tries, 4)))), key=len)
    if len(headings) < 4:
        raise ValueError("walk too short; use a larger grid or smaller tabu")

    width = p.total_width
    min_path_gap = 3.0 * step
    flat_cfg = replace(walk_cfg, grade=Grade.FLAT, height_drop=None)
    flat = _fluid_pieces_from_headings(headings, flat_cfg, step)
    sep = Track(flat[0]).extend(flat[1:]).crossing_separation(width, min_path_gap)

    needed = p.loaded_height + clearance
    if sep == math.inf:
        pitch = abs(Grade.DOWN_SMALL.pitch_deg)
    else:
        ratio = needed / sep
        if ratio >= 1.0:
            raise ValueError(
                f"tightest re-crossing ({sep:.0f}mm apart) can't clear {needed:.0f}mm; "
                f"raise tabu or lower clearance"
            )
        pitch = math.degrees(math.asin(ratio))

    graded = _fluid_pieces_from_headings(headings, replace(walk_cfg, grade=Grade(-pitch), height_drop=None), step)
    return Track(graded[0]).extend(graded[1:])


# --------------------------------------------------------------------------- #
# Gosper (flowsnake) — hexagonal space-filling curve, 60°/120° turns (hex rail)
# --------------------------------------------------------------------------- #
_GOSPER_RULES = {"A": "A-B--B+A++AA+B-", "B": "+A-BB--B-A++A+B"}


def gosper_edge_headings(commands: str) -> List[int]:
    """Turtle-walk a Gosper string into per-edge headings in units of 60° (0..5).

    Both A and B draw a forward edge (unlike Hilbert, where they only recurse);
    ``+``/``-`` turn ±60°.
    """
    heading = 0
    out: List[int] = []
    for c in commands:
        if c in "AB":
            out.append(heading % 6)
        elif c == "+":
            heading += 1
        elif c == "-":
            heading -= 1
    return out


def gosper_runs_and_turns(headings: List[int]):
    """Collapse hex edge headings into straight runs (counts) and the
    ``(turn_deg, hand)`` turns between them (±60° or ±120°)."""
    if not headings:
        return [], []
    groups = []
    i = 0
    while i < len(headings):
        h = headings[i]
        c = 0
        while i < len(headings) and headings[i] == h:
            c += 1
            i += 1
        groups.append((h, c))
    runs = [c for _, c in groups]
    turns = []
    for (h0, _), (h1, _) in zip(groups[:-1], groups[1:]):
        d = (h1 - h0) % 6
        if d == 1:
            turns.append((60.0, "L"))
        elif d == 5:
            turns.append((60.0, "R"))
        elif d == 2:
            turns.append((120.0, "L"))
        elif d == 4:
            turns.append((120.0, "R"))
        else:  # pragma: no cover - Gosper never turns 0° or 180° at a vertex
            raise ValueError(f"unexpected hex turn of {d * 60}°")
    return runs, turns


@dataclass
class GosperConfig:
    order: int = 2
    radius: Optional[float] = None       # default: profile.min_curve_radius
    step: Optional[float] = None         # turtle edge length; default scales with radius
    grade: Grade = Grade.DOWN_SMALL
    height_drop: Optional[float] = None  # if set, overrides grade to hit this drop (mm)
    profile: ChannelProfile = field(default_factory=ChannelProfile)

    def __post_init__(self):
        if self.radius is None:
            self.radius = self.profile.min_curve_radius
        # step left None => gosper_segments picks the tightest legal step (the
        # largest per-cell fillet demand over all runs), which packs the flowsnake
        # as densely as the hex turns allow. Set step explicitly for a looser track.


def gosper_segments(config: GosperConfig):
    """Build the ordered Segment primitives for a Gosper (flowsnake) curve."""
    if config.order < 1:
        raise ValueError("order must be >= 1")
    if config.radius < config.profile.min_curve_radius:
        raise ValueError(
            f"radius {config.radius} too small; need >= {config.profile.min_curve_radius:.2f}"
        )

    headings = gosper_edge_headings(expand_lsystem("A", _GOSPER_RULES, config.order))
    runs, turns = gosper_runs_and_turns(headings)
    R, p = config.radius, config.profile
    n = len(runs)

    def fillet(turn_deg):
        # Distance from a corner vertex to the arc's tangent point: R·tan(δ/2).
        # (At 90° this is R — the same value the Hilbert generator subtracts.)
        return R * math.tan(math.radians(turn_deg) / 2.0)

    if config.step is not None:
        step = config.step
    else:
        # Tightest legal step: the largest per-cell fillet demand over all runs, so
        # the binding run's straight is ~0 (its curves chain directly).
        step = max(
            ((fillet(turns[j - 1][0]) if j > 0 else 0.0)
             + (fillet(turns[j][0]) if j < n - 1 else 0.0)) / count
            for j, count in enumerate(runs)
        )

    plans = []
    for j, count in enumerate(runs):
        d_before = fillet(turns[j - 1][0]) if j > 0 else 0.0
        d_after = fillet(turns[j][0]) if j < n - 1 else 0.0
        plan = count * step - d_before - d_after
        if plan < -1e-6:
            raise ValueError(
                f"run {j} straight is negative ({plan:.2f}); increase 'step' or 'radius'"
            )
        plans.append(max(plan, 0.0))

    if config.height_drop is not None:
        curve_plan = sum(R * math.radians(td) for td, _ in turns)
        L_plan = sum(plans) + curve_plan
        grade = Grade(-math.degrees(math.atan2(config.height_drop, L_plan)))
    else:
        grade = config.grade

    pieces = []
    for j, plan in enumerate(plans):
        if plan > 1e-6:  # step at the limit packs tight: curves chain directly
            pieces.append(_straight_piece(p, plan, grade, f"s{j}"))
        if j < n - 1:
            td, hand = turns[j]
            pieces.append(_turn_piece(p, R, hand, grade, f"c{j}{hand}", turn_deg=td))
    return pieces


def generate_gosper(config: Optional[GosperConfig] = None, **kwargs) -> Track:
    """Generate a Gosper (flowsnake) space-filling track, assembled and ready to
    validate with ``track.collisions()``."""
    if config is None:
        config = GosperConfig(**kwargs)
    pieces = gosper_segments(config)
    return Track(pieces[0]).extend(pieces[1:])


def track_stats(track: Track) -> dict:
    """Footprint, descent and piece count for a generated track."""
    xs = [ps.entry.position[0] for ps in track.placed] + [track.cursor.position[0]]
    ys = [ps.entry.position[1] for ps in track.placed] + [track.cursor.position[1]]
    zs = [ps.entry.position[2] for ps in track.placed] + [track.cursor.position[2]]
    return {
        "pieces": len(track.placed),
        "footprint_mm": (max(xs) - min(xs), max(ys) - min(ys)),
        "total_drop_mm": max(zs) - min(zs),
        "descends_monotonically": all(a >= b for a, b in zip(zs, zs[1:])),
    }
