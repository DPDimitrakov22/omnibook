#!/usr/bin/env python3
"""
OmniBook — Parametric Infinite Notebook & Modular Accessory CAD System
======================================================================
Original clean-room CAD implementation inspired by the modular rubber-band +
filament-hinge infinite notebook concept.

Run with FreeCAD 1.1 headless interpreter:
    "C:\\Program Files\\FreeCAD 1.1\\bin\\freecadcmd.exe" -c "import sys; sys.path.insert(0, r'...\\scripts'); import build_omnibook; build_omnibook.main()"

Generates:
  - A4_Folded_A3/          (DIN A4 notebook using folded DIN A3 paper + 2-piece 256mm-bed split covers/spines!)
  - A5_Folded_A4/          (DIN A5 notebook using folded DIN A4 copy paper)
  - A6_Pocket_Folded_A5/   (DIN A6 pocket notebook using folded DIN A5 paper)
  - Universal_Accessories/ (Cross-compatible OmniRail 56 mm accessories)
"""

import json
import math
import os
import sys
import traceback

import FreeCAD as App
import Mesh
import MeshPart
import Part

# ---------------------------------------------------------------------------
# Output Root & Presets
# ---------------------------------------------------------------------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)

PAPER_PRESETS = {
    "A4": {
        "folder": "A4_Folded_A3",
        "label": "DIN A4 (Folded A3 Paper, 210 x 297 mm)",
        "paper_w": 210.0,
        "paper_h": 297.0,
        "margin_top": 5.0,
        "margin_bot": 5.0,
        "margin_fore": 5.0,
        "hinge_segs": 15,  # Must be odd so spine owns both top & bottom ends
        "rail_count": 3,   # 3 parallel 56 mm OmniRails -> side-by-side accessories!
        "export_split_256": True,
    },
    "A5": {
        "folder": "A5_Folded_A4",
        "label": "DIN A5 (Folded A4 Paper, 148 x 210 mm)",
        "paper_w": 148.0,
        "paper_h": 210.0,
        "margin_top": 4.0,
        "margin_bot": 4.0,
        "margin_fore": 4.0,
        "hinge_segs": 11,
        "rail_count": 2,
        "export_split_256": False,
    },
    "A6": {
        "folder": "A6_Pocket_Folded_A5",
        "label": "DIN A6 Pocket (Folded A5 Paper, 105 x 148 mm)",
        "paper_w": 105.0,
        "paper_h": 148.0,
        "margin_top": 4.0,
        "margin_bot": 4.0,
        "margin_fore": 4.0,
        "hinge_segs": 9,
        "rail_count": 2,
        "export_split_256": False,
    },
    "US_HALF": {
        "folder": "US_Half_Letter",
        "label": "US Half Letter (Folded US Letter, 139.7 x 215.9 mm)",
        "paper_w": 139.7,
        "paper_h": 215.9,
        "margin_top": 4.0,
        "margin_bot": 4.0,
        "margin_fore": 4.0,
        "hinge_segs": 11,
        "rail_count": 2,
        "export_split_256": False,
    },
}

# ---------------------------------------------------------------------------
# Master Mechanical Constants (0.4 mm nozzle / 0.2 mm layer FDM tuned)
# ---------------------------------------------------------------------------
COVER_T = 2.6            # Standard cover & spine wall thickness (mm)
ACC_COVER_T = 3.2        # Accessory Back Cover main panel thickness (mm)
CORNER_R = 6.0           # Fore-edge rounded corner radius (mm)

# Hinge parameters (1.75 mm filament pin)
HINGE_R = 2.6            # Knuckle outer radius (Z = 0 .. 5.2, pin center Z = 2.6)
HINGE_Z = 2.6            # Pin axis Z height (aligns with inner cover face!)
PIN_BORE_R = 1.10        # Main Ø2.20 mm bore for 1.75 mm filament
PIN_GRIP_R = 0.99        # End-knuckle Ø1.98 mm gentle friction grip (outer 3.5 mm)
HINGE_Y_GAP = 0.20       # Trim each mating side -> 0.40 mm total axial gap
HINGE_RAD_CLEAR = 0.45   # Radial clearance between knuckle & mating plate
HINGE_BAY_OFFSET = HINGE_R + HINGE_RAD_CLEAR  # 3.05 mm from pin axis

# Modular spine parameters
SLOT_PITCH = 6.0         # mm per 20-sheet (80-page) 80gsm folded signature
SPINE_END_PAD = 4.0      # Total extra spine width -> 5.0 mm pin-to-outer-slot
SPINE_SLOT_COUNTS = [1, 2, 3, 4, 6]

# OmniRail Universal Modular Dovetail Interface (cross-compatible A4, A5 & A6!)
RAIL_PITCH = 56.0        # Center-to-center distance between rails (mm)
RAIL_SLOT_OPEN = 6.0     # Female dovetail opening width at Z=0 (mm)
RAIL_SLOT_DEPTH = 1.6    # Female dovetail depth (45-deg flare -> 9.2 mm inner)
RAIL_SLOT_TOP = RAIL_SLOT_OPEN + 2.0 * RAIL_SLOT_DEPTH  # 9.2 mm

# Bowtie Male Key tolerances (printed vertically on end -> crisp & strong)
KEY_WAIST = 5.4          # 0.30 mm clearance each side to 6.0 mm throat
KEY_HALF_H = 1.45        # Total height 2.90 mm (0.30 mm snug pull-in play)
KEY_FLARE_W = KEY_WAIST + 2.0 * KEY_HALF_H  # 8.30 mm (< 9.2 mm)


# ---------------------------------------------------------------------------
# Geometry Helpers
# ---------------------------------------------------------------------------
def V(x, y, z):
    return App.Vector(float(x), float(y), float(z))


def make_extruded_poly_xy(pts, z0, height):
    """Create a solid prism by extruding a closed 2D XY polygon along +Z."""
    vecs = [V(x, y, z0) for (x, y) in pts]
    if (vecs[0] - vecs[-1]).Length > 1e-6:
        vecs.append(vecs[0])
    wire = Part.makePolygon(vecs)
    face = Part.Face(wire)
    solid = face.extrude(V(0, 0, height))
    if solid.Volume < 0:
        solid.reverse()
    return solid


def make_extruded_poly_xz(pts, y0, length_y):
    """Create a solid prism by extruding a closed 2D XZ polygon along +Y."""
    vecs = [V(x, y0, z) for (x, z) in pts]
    if (vecs[0] - vecs[-1]).Length > 1e-6:
        vecs.append(vecs[0])
    wire = Part.makePolygon(vecs)
    face = Part.Face(wire)
    solid = face.extrude(V(0, length_y, 0))
    if solid.Volume < 0:
        solid.reverse()
    return solid


def make_rounded_rect_plate(x0, x1, y0, y1, z0, thickness, r_right=0.0, r_left=0.0):
    """Create a horizontal plate on [x0,x1] x [y0,y1] x [z0,z0+t] with rounded corners."""
    box = Part.makeBox(x1 - x0, y1 - y0, thickness, V(x0, y0, z0))
    if r_right <= 0 and r_left <= 0:
        return box

    def _round_corner(shape, cx, cy, sx, sy, r):
        bx = cx if sx > 0 else cx - r
        by = cy if sy > 0 else cy - r
        corner_box = Part.makeBox(
            r + 0.05, r + 0.05, thickness + 0.2,
            V(bx - (0.05 if sx < 0 else 0.0),
              by - (0.05 if sy < 0 else 0.0),
              z0 - 0.1)
        )
        cyl = Part.makeCylinder(r, thickness + 0.4, V(cx, cy, z0 - 0.2), V(0, 0, 1))
        cutter = corner_box.cut(cyl)
        return shape.cut(cutter)

    res = box
    if r_right > 0:
        res = _round_corner(res, x1 - r_right, y1 - r_right, +1, +1, r_right)
        res = _round_corner(res, x1 - r_right, y0 + r_right, +1, -1, r_right)
    if r_left > 0:
        res = _round_corner(res, x0 + r_left, y1 - r_left, -1, +1, r_left)
        res = _round_corner(res, x0 + r_left, y0 + r_left, -1, -1, r_left)
    return res


def make_teardrop_bore_y(x_c, z_c, r, y0, length_y):
    """Horizontal Y-axis bore with 45-degree printable teardrop top apex."""
    cyl = Part.makeCylinder(r, length_y, V(x_c, y0, z_c), V(0, 1, 0))
    s = r / math.sqrt(2.0)
    apex = r * math.sqrt(2.0)
    tri = make_extruded_poly_xz(
        [(x_c - s, z_c + s), (x_c + s, z_c + s), (x_c, z_c + apex)],
        y0, length_y,
    )
    return cyl.fuse(tri)


def make_knuckle_barrel_y(x_pin, y0, length_y, bridge_dir, bridge_x_end,
                          end_grip_low=False, end_grip_high=False):
    """Support-free hinge knuckle along Y=[y0, y0+length_y] centered at (x_pin, HINGE_Z)."""
    cyl = Part.makeCylinder(HINGE_R, length_y, V(x_pin, y0, HINGE_Z), V(0, 1, 0))
    bx0 = min(x_pin, bridge_x_end)
    bx1 = max(x_pin, bridge_x_end)
    bridge = Part.makeBox(bx1 - bx0, length_y, COVER_T, V(bx0, y0, 0.0))
    knuckle = cyl.fuse(bridge)

    grip_len = min(3.5, length_y * 0.35)
    y_main_0 = y0 + (grip_len if end_grip_low else 0.0)
    y_main_1 = y0 + length_y - (grip_len if end_grip_high else 0.0)

    if y_main_1 > y_main_0 + 0.1:
        bore_main = make_teardrop_bore_y(x_pin, HINGE_Z, PIN_BORE_R, y_main_0 - 0.1,
                                         (y_main_1 - y_main_0) + 0.2)
        knuckle = knuckle.cut(bore_main)

    if end_grip_low:
        bore_lo = make_teardrop_bore_y(x_pin, HINGE_Z, PIN_GRIP_R, y0 - 0.2, grip_len + 0.3)
        knuckle = knuckle.cut(bore_lo)
    if end_grip_high:
        bore_hi = make_teardrop_bore_y(x_pin, HINGE_Z, PIN_GRIP_R,
                                       y0 + length_y - grip_len - 0.1, grip_len + 0.3)
        knuckle = knuckle.cut(bore_hi)

    return knuckle


def hinge_segments(cover_h, n_segs):
    """Return (phase_a_list, phase_b_list) along [-H/2, +H/2]."""
    assert n_segs % 2 == 1, "n_segs must be odd"
    seg_len = cover_h / float(n_segs)
    y_base = -cover_h / 2.0
    phase_a, phase_b = [], []
    for i in range(n_segs):
        ys = y_base + i * seg_len
        ye = ys + seg_len
        if i % 2 == 0:
            a0 = ys if i == 0 else ys + HINGE_Y_GAP
            a1 = ye if i == n_segs - 1 else ye - HINGE_Y_GAP
            phase_a.append((a0, a1 - a0, i == 0, i == n_segs - 1))
        else:
            b0 = ys + HINGE_Y_GAP
            b1 = ye - HINGE_Y_GAP
            phase_b.append((b0, b1 - b0))
    return phase_a, phase_b


def make_female_dovetail_cutter_y(x_c, y0, y1, z_base=0.0, depth=RAIL_SLOT_DEPTH,
                                  w_open=RAIL_SLOT_OPEN, open_top_chamfer=False,
                                  detent_ys=None):
    """Female 45-deg dovetail slot cutter along Y=[y0, y1] on Z=z_base (support-free!)."""
    hw0 = w_open / 2.0
    hw1 = hw0 + depth
    pts = [
        (x_c - hw0, z_base - 0.15),
        (x_c + hw0, z_base - 0.15),
        (x_c + hw0, z_base),
        (x_c + hw1, z_base + depth),
        (x_c - hw1, z_base + depth),
        (x_c - hw0, z_base),
    ]
    slot = make_extruded_poly_xz(pts, y0, y1 - y0)

    if open_top_chamfer:
        flare = make_extruded_poly_xz(
            [
                (x_c - hw0 - 0.8, z_base - 0.15),
                (x_c + hw0 + 0.8, z_base - 0.15),
                (x_c + hw1 + 0.8, z_base + depth),
                (x_c - hw1 - 0.8, z_base + depth),
            ],
            y1 - 1.5, 2.0,
        )
        slot = slot.fuse(flare)

    if detent_ys:
        for dy in detent_ys:
            if y0 + 4.0 < dy < y1 - 4.0:
                d_box = Part.makeBox(w_open + 2.0 * depth + 1.0, 3.6, 0.7,
                                     V(x_c - hw1 - 0.5, dy - 1.8, z_base + depth - 0.7))
                slot = slot.fuse(d_box)

    return slot


def make_female_dovetail_cutter_z(x_c, y_face, z0, z1, normal_dir=+1,
                                  depth=RAIL_SLOT_DEPTH, w_open=RAIL_SLOT_OPEN):
    """Vertical female 45-deg dovetail slot along Z=[z0, z1] into face Y=y_face."""
    hw0 = w_open / 2.0
    hw1 = hw0 + depth
    y_out = y_face - normal_dir * 0.2
    y_in = y_face + normal_dir * depth
    pts = [
        (x_c - hw0, y_out),
        (x_c + hw0, y_out),
        (x_c + hw0, y_face),
        (x_c + hw1, y_in),
        (x_c - hw1, y_in),
        (x_c - hw0, y_face),
    ]
    return make_extruded_poly_xy(pts, z0, z1 - z0)


def split_shape_with_puzzle_seam(shape, y_split, tab_xs, tab_w=14.0, tab_depth=7.5, clear=0.18):
    """
    Split a flat-lying plate/spine cleanly at Y = y_split into (Bottom_Half, Top_Half)
    joined by interlocking flat puzzle-dovetail tabs (0.18 mm snug FDM press-fit, 0 supports!).
    """
    bb = shape.BoundBox
    x0, x1 = bb.XMin - 5.0, bb.XMax + 5.0
    y0, y1 = bb.YMin - 5.0, bb.YMax + 5.0
    z0, z1 = bb.ZMin - 2.0, bb.ZMax + 2.0
    zh = z1 - z0

    # Bottom mask: everything below y_split PLUS protruding dovetail tongues upward
    bot_mask = Part.makeBox(x1 - x0, y_split - y0, zh, V(x0, y0, z0))
    # Top mask: everything above y_split MINUS clearance-expanded dovetail pockets
    top_mask = Part.makeBox(x1 - x0, y1 - y_split, zh, V(x0, y_split, z0))

    hw_neck = tab_w * 0.36
    hw_head = tab_w * 0.56
    for tx in tab_xs:
        # Male tongue on Bottom Half
        pts_m = [
            (tx - hw_neck, y_split - 0.5),
            (tx + hw_neck, y_split - 0.5),
            (tx + hw_head, y_split + tab_depth),
            (tx - hw_head, y_split + tab_depth),
        ]
        tongue_m = make_extruded_poly_xy(pts_m, z0, zh)
        bot_mask = bot_mask.fuse(tongue_m)

        # Slightly larger female pocket cut from Top Half (with 0.18 mm clearance)
        pts_f = [
            (tx - hw_neck - clear, y_split - 0.5),
            (tx + hw_neck + clear, y_split - 0.5),
            (tx + hw_head + clear, y_split + tab_depth + clear),
            (tx - hw_head - clear, y_split + tab_depth + clear),
        ]
        pocket_f = make_extruded_poly_xy(pts_f, z0, zh)
        top_mask = top_mask.cut(pocket_f)

    # Also trim a tiny 0.12 mm seam clearance along the straight Y=y_split edge of Top Half
    seam_trim = Part.makeBox(x1 - x0, 0.12, zh, V(x0, y_split - 0.02, z0))
    top_mask = top_mask.cut(seam_trim)

    bot_half = shape.common(bot_mask).removeSplitter()
    top_half = shape.common(top_mask).removeSplitter()
    return bot_half, top_half


# ---------------------------------------------------------------------------
# 1. CORE NOTEBOOK PARTS (Per Paper Size)
# ---------------------------------------------------------------------------
def build_front_cover(cfg):
    """01_Front_Cover: Sleek hardcover, Phase B knuckles, closure notches & debossed accent."""
    cover_h = cfg["paper_h"] + cfg["margin_top"] + cfg["margin_bot"]
    cover_w = cfg["paper_w"] + cfg["margin_fore"] + 3.0
    _, phase_b = hinge_segments(cover_h, cfg["hinge_segs"])

    plate = make_rounded_rect_plate(
        HINGE_BAY_OFFSET, cover_w, -cover_h / 2.0, cover_h / 2.0, 0.0, COVER_T,
        r_right=CORNER_R, r_left=0.0
    )

    for (ys, lseg) in phase_b:
        kn = make_knuckle_barrel_y(0.0, ys, lseg, bridge_dir=+1, bridge_x_end=HINGE_BAY_OFFSET + 0.6)
        plate = plate.fuse(kn)

    # Subtle minimalist debossed border accent on outer face (Z = 0 .. 0.4 mm, 1.2 mm wide)
    m = 9.0
    outer_groove = make_rounded_rect_plate(
        HINGE_BAY_OFFSET + m, cover_w - m,
        -cover_h / 2.0 + m, cover_h / 2.0 - m,
        -0.05, 0.45, r_right=max(2.0, CORNER_R - 2.0), r_left=1.5
    )
    inner_island = make_rounded_rect_plate(
        HINGE_BAY_OFFSET + m + 1.2, cover_w - m - 1.2,
        -cover_h / 2.0 + m + 1.2, cover_h / 2.0 - m - 1.2,
        -0.1, 0.6, r_right=max(1.0, CORNER_R - 3.2), r_left=1.0
    )
    plate = plate.cut(outer_groove.cut(inner_island))

    # Minimalist geometric brand mark (3 crisp horizontal bars near bottom-right corner)
    cutters = []
    for k, bw in enumerate([16.0, 11.0, 6.0]):
        cutters.append(Part.makeBox(bw, 1.4, 0.45,
                       V(cover_w - m - 4.0 - bw, -cover_h / 2.0 + m + 4.5 + k * 3.0, -0.05)))

    # Top & Bottom fore-edge closure elastic notches
    band_x = cover_w - 15.0
    for sy in (-1.0, +1.0):
        y_edge = sy * cover_h / 2.0
        n_y0 = y_edge - 2.0 if sy > 0 else y_edge - 0.2
        cutters.append(Part.makeBox(4.5, 2.2, COVER_T + 0.4, V(band_x - 2.25, n_y0, -0.2)))

    plate = plate.cut(Part.makeCompound(cutters))
    return plate.removeSplitter()


def build_back_cover_minimal(cfg):
    """02_Back_Cover_Minimal: Sleek flat back cover with closure notches & interior elastic cleats."""
    cover_h = cfg["paper_h"] + cfg["margin_top"] + cfg["margin_bot"]
    cover_w = cfg["paper_w"] + cfg["margin_fore"] + 3.0
    _, phase_b = hinge_segments(cover_h, cfg["hinge_segs"])

    plate = make_rounded_rect_plate(
        HINGE_BAY_OFFSET, cover_w, -cover_h / 2.0, cover_h / 2.0, 0.0, COVER_T,
        r_right=CORNER_R, r_left=0.0
    )

    for (ys, lseg) in phase_b:
        kn = make_knuckle_barrel_y(0.0, ys, lseg, bridge_dir=+1, bridge_x_end=HINGE_BAY_OFFSET + 0.6)
        plate = plate.fuse(kn)

    band_x = cover_w - 15.0
    cutters = []
    for sy in (-1.0, +1.0):
        y_edge = sy * cover_h / 2.0
        n_y0 = y_edge - 2.2 if sy > 0 else y_edge - 0.2
        cutters.append(Part.makeBox(4.5, 2.4, COVER_T + 0.4, V(band_x - 2.25, n_y0, -0.2)))
    cutters.append(Part.makeBox(4.5, cover_h + 0.4, 0.85, V(band_x - 2.25, -cover_h / 2.0 - 0.2, -0.05)))
    plate = plate.cut(Part.makeCompound(cutters))

    # Interior rubber-band retention cleats (support-free 45-deg tapered cap)
    for sy in (-1.0, +1.0):
        cy = sy * (cover_h / 2.0 - 14.0)
        stem = Part.makeCylinder(2.2, 1.4, V(22.0, cy, COVER_T - 0.1), V(0, 0, 1))
        cone = Part.makeCone(2.2, 3.2, 0.8, V(22.0, cy, COVER_T + 0.5), V(0, 0, 1))
        cap = Part.makeCylinder(3.2, 0.8, V(22.0, cy, COVER_T + 1.1), V(0, 0, 1))
        plate = plate.fuse(stem).fuse(cone).fuse(cap)

    return plate.removeSplitter()


def build_back_cover_accessory_rail(cfg):
    """
    03_Back_Cover_AccessoryRail: Upgraded V4.4-style Modular Accessory Back Cover.
    Features 2 (A5/A6) or 3 (A4) recessed flush OmniRail female dovetail tracks (56 mm pitch).
    Stays 100% flat on a desk when bare and prints 100% support-free!
    """
    cover_h = cfg["paper_h"] + cfg["margin_top"] + cfg["margin_bot"]
    cover_w = cfg["paper_w"] + cfg["margin_fore"] + 3.0
    _, phase_b = hinge_segments(cover_h, cfg["hinge_segs"])

    hinge_strip = Part.makeBox(9.0 - HINGE_BAY_OFFSET + 0.5, cover_h, COVER_T,
                               V(HINGE_BAY_OFFSET, -cover_h / 2.0, 0.0))
    main_panel = make_rounded_rect_plate(
        8.5, cover_w, -cover_h / 2.0, cover_h / 2.0, 0.0, ACC_COVER_T,
        r_right=CORNER_R, r_left=0.0
    )
    plate = hinge_strip.fuse(main_panel)

    for (ys, lseg) in phase_b:
        kn = make_knuckle_barrel_y(0.0, ys, lseg, bridge_dir=+1, bridge_x_end=HINGE_BAY_OFFSET + 0.6)
        plate = plate.fuse(kn)

    # Parallel OmniRail female dovetail tracks (56.0 mm pitch, centered on main panel)
    x_center = (cover_w + 8.5) / 2.0
    n_rails = cfg.get("rail_count", 2)
    rail_xs = [x_center + (i - (n_rails - 1) / 2.0) * RAIL_PITCH for i in range(n_rails)]

    y_bot_stop = -cover_h / 2.0 + 12.0
    y_top_open = cover_h / 2.0 + 0.2

    detents = []
    y_d = y_bot_stop + 20.0
    while y_d < cover_h / 2.0 - 15.0:
        detents.append(y_d)
        y_d += 30.0

    for rx in rail_xs:
        cutter = make_female_dovetail_cutter_y(
            rx, y_bot_stop, y_top_open, z_base=0.0,
            depth=RAIL_SLOT_DEPTH, w_open=RAIL_SLOT_OPEN,
            open_top_chamfer=True, detent_ys=detents
        )
        plate = plate.cut(cutter)

    # Fore-edge elastic closure notches
    band_x = cover_w - 11.0
    notches = []
    for sy in (-1.0, +1.0):
        y_edge = sy * cover_h / 2.0
        n_y0 = y_edge - 2.2 if sy > 0 else y_edge - 0.2
        notches.append(Part.makeBox(4.2, 2.4, ACC_COVER_T + 0.4, V(band_x - 2.1, n_y0, -0.2)))
    plate = plate.cut(Part.makeCompound(notches))

    return plate.removeSplitter()


def build_spine(cfg, n_slots):
    """Modular Spine (N = 1, 2, 3, 4, 6 signature slots) with Phase A knuckles & keyhole slots."""
    cover_h = cfg["paper_h"] + cfg["margin_top"] + cfg["margin_bot"]
    w_spine = n_slots * SLOT_PITCH + SPINE_END_PAD
    hw = w_spine / 2.0
    phase_a, _ = hinge_segments(cover_h, cfg["hinge_segs"])

    web_hw = hw - HINGE_BAY_OFFSET
    spine = Part.makeBox(2.0 * web_hw, cover_h, COVER_T, V(-web_hw, -cover_h / 2.0, 0.0))

    for (ys, lseg, is_lo, is_hi) in phase_a:
        kn_l = make_knuckle_barrel_y(
            -hw, ys, lseg, bridge_dir=+1, bridge_x_end=-web_hw + 0.6,
            end_grip_low=is_lo, end_grip_high=is_hi
        )
        kn_r = make_knuckle_barrel_y(
            +hw, ys, lseg, bridge_dir=-1, bridge_x_end=+web_hw - 0.6,
            end_grip_low=is_lo, end_grip_high=is_hi
        )
        spine = spine.fuse(kn_l).fuse(kn_r)

    lane_xs = [(i - (n_slots - 1) / 2.0) * SLOT_PITCH for i in range(n_slots)]
    cutters = []
    for lx in lane_xs:
        cutters.append(Part.makeBox(2.2, cover_h + 0.4, 1.10, V(lx - 1.1, -cover_h / 2.0 - 0.2, -0.05)))
        for sy in (-1.0, +1.0):
            y_end = sy * cover_h / 2.0
            slit_y0 = y_end - 5.5 if sy > 0 else y_end - 0.2
            cutters.append(Part.makeBox(1.8, 5.7, COVER_T + 0.4, V(lx - 0.9, slit_y0, -0.2)))
            hole_y = y_end - sy * 5.8
            cutters.append(Part.makeCylinder(1.5, COVER_T + 0.4, V(lx, hole_y, -0.2), V(0, 0, 1)))
            mouth_y0 = y_end - 1.2 if sy > 0 else y_end - 0.2
            cutters.append(Part.makeBox(3.0, 1.4, COVER_T + 0.4, V(lx - 1.5, mouth_y0, -0.2)))
    spine = spine.cut(Part.makeCompound(cutters))

    for i in range(n_slots - 1):
        rx = (lane_xs[i] + lane_xs[i + 1]) / 2.0
        rib = Part.makeBox(1.0, cover_h - 24.0, 1.2, V(rx - 0.5, -(cover_h - 24.0) / 2.0, COVER_T - 0.1))
        spine = spine.fuse(rib)

    return spine.removeSplitter()


def build_spine_linker_bar(cfg):
    """09_Spine_Linker_Bar: Double-sided Phase B hinge coupler (W = 9.0 mm pin-to-pin)."""
    cover_h = cfg["paper_h"] + cfg["margin_top"] + cfg["margin_bot"]
    _, phase_b = hinge_segments(cover_h, cfg["hinge_segs"])

    pin_x = 4.5
    web_hw = pin_x - HINGE_BAY_OFFSET
    bar = Part.makeBox(2.0 * web_hw, cover_h - 2.0 * HINGE_Y_GAP, COVER_T,
                       V(-web_hw, -(cover_h - 2.0 * HINGE_Y_GAP) / 2.0, 0.0))

    for (ys, lseg) in phase_b:
        kn_l = make_knuckle_barrel_y(-pin_x, ys, lseg, bridge_dir=+1, bridge_x_end=-web_hw + 0.5)
        kn_r = make_knuckle_barrel_y(+pin_x, ys, lseg, bridge_dir=-1, bridge_x_end=+web_hw - 0.5)
        bar = bar.fuse(kn_l).fuse(kn_r)

    return bar.removeSplitter()


def build_living_hinge_stencil(cfg):
    """
    16_Living_Hinge_Stencil: 0.8 mm thin flexible bookmark-stencil with spine-tuck living hinge,
    checkboxes, ruled writing lines, bullet-journal icons & cm ruler ticks!
    """
    t = 0.8
    st_h = cfg["paper_h"] - 8.0
    st_w = cfg["paper_w"] - 10.0
    tab_w = 14.0
    hinge_w = 6.0

    plate = make_rounded_rect_plate(0.0, st_w, -st_h / 2.0, st_h / 2.0, 0.0, t,
                                    r_right=4.0, r_left=2.0)

    cutters = []

    # Living hinge alternating slits
    col_xs = [tab_w + 1.2, tab_w + 3.0, tab_w + 4.8]
    slit_w = 0.85
    slit_len = 14.0
    bridge_len = 3.2
    step = slit_len + bridge_len
    for ci, cx in enumerate(col_xs):
        y_off = (step / 2.0) if (ci % 2 == 1) else 0.0
        y = -st_h / 2.0 + 4.0 + y_off
        while y + slit_len < st_h / 2.0 - 4.0:
            cutters.append(Part.makeBox(slit_w, slit_len, t + 0.4, V(cx - slit_w / 2.0, y, -0.2)))
            y += step

    x_work = tab_w + hinge_w + 5.0
    work_w = st_w - x_work - 7.0

    # Top header banner box & mini habit tracker
    y_top = st_h / 2.0 - 12.0
    hdr_w = min(72.0, work_w * 0.55)
    cutters.append(Part.makeBox(hdr_w, 8.0, t + 0.4, V(x_work, y_top - 4.0, -0.2)))

    if work_w - hdr_w > 22.0:
        px0 = x_work + hdr_w + 5.0
        pw = work_w - hdr_w - 5.0
        n_sq = 7 if work_w > 120.0 else 5
        sq_pitch = min(6.5, pw / float(n_sq))
        for k in range(n_sq):
            cutters.append(Part.makeBox(4.0, 4.0, t + 0.4, V(px0 + k * sq_pitch, y_top - 2.0, -0.2)))

    # Icons row: Circle, Triangle, Diamond, Arrow
    y_icon = y_top - 15.0
    cutters.append(Part.makeCylinder(4.5, t + 0.4, V(x_work + 5.0, y_icon, -0.2), V(0, 0, 1)))
    tri_x = x_work + 18.0
    cutters.append(make_extruded_poly_xy(
        [(tri_x, y_icon - 4.2), (tri_x + 9.0, y_icon - 4.2), (tri_x + 4.5, y_icon + 4.2)],
        -0.2, t + 0.4
    ))
    dia_x = x_work + 34.0
    cutters.append(make_extruded_poly_xy(
        [(dia_x, y_icon), (dia_x + 4.5, y_icon + 4.5), (dia_x + 9.0, y_icon), (dia_x + 4.5, y_icon - 4.5)],
        -0.2, t + 0.4
    ))
    arr_x = x_work + 49.0
    if arr_x + 14.0 < x_work + work_w:
        cutters.append(make_extruded_poly_xy(
            [
                (arr_x, y_icon - 2.0), (arr_x + 7.5, y_icon - 2.0),
                (arr_x + 7.5, y_icon - 4.2), (arr_x + 13.5, y_icon),
                (arr_x + 7.5, y_icon + 4.2), (arr_x + 7.5, y_icon + 2.0),
                (arr_x, y_icon + 2.0),
            ],
            -0.2, t + 0.4
        ))

    # To-Do Checkboxes + Ruled Writing Line Slots (8 mm spacing)
    line_pitch = 8.0
    y_line = y_icon - 14.0
    y_min_cut = -st_h / 2.0 + 10.0
    while y_line > y_min_cut:
        cutters.append(Part.makeBox(4.0, 4.0, t + 0.4, V(x_work, y_line - 2.0, -0.2)))
        cutters.append(Part.makeBox(work_w - 8.0, 1.4, t + 0.4, V(x_work + 7.5, y_line - 0.7, -0.2)))
        y_line -= line_pitch

    # Graduated cm / 5 mm ruler notches along fore-edge
    ruler_len = int((st_h - 16.0) // 10) * 10
    y_r0 = -ruler_len / 2.0
    for mm in range(0, ruler_len + 1, 5):
        depth = 4.5 if (mm % 10 == 0) else 2.6
        nw = 1.1 if (mm % 10 == 0) else 0.8
        cutters.append(Part.makeBox(depth + 0.3, nw, t + 0.4, V(st_w - depth, y_r0 + mm - nw / 2.0, -0.2)))

    plate = plate.cut(Part.makeCompound(cutters))
    return plate.removeSplitter()


# ---------------------------------------------------------------------------
# 2. UNIVERSAL MODULAR ACCESSORIES (Cross-Compatible with A4, A5 & A6!)
# ---------------------------------------------------------------------------
def build_bowtie_rail_key(length=36.0):
    """
    10/11_Bowtie_Rail_Key: Double-sided 45-deg dovetail connector key.
    Printed STANDING UPRIGHT on end (Z = 0 .. length) -> 100% support-free, 1 solid!
    """
    hw_waist = KEY_WAIST / 2.0       # 2.70 mm
    hw_flare = KEY_FLARE_W / 2.0     # 4.15 mm
    hh = KEY_HALF_H                  # 1.45 mm (total thickness 2.90 mm)

    pts = [
        (-hw_flare, -hh),
        (+hw_flare, -hh),
        (+hw_waist, 0.0),
        (+hw_flare, +hh),
        (-hw_flare, +hh),
        (-hw_waist, 0.0),
    ]
    key = make_extruded_poly_xy(pts, 0.0, length)

    # Compliant detent nubs anchored solidly into the flared outer edge (1 single watertight solid!)
    z_mid = length / 2.0
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            # Near outer flange (|y| in [0.95, 1.45]), bowtie width reaches hw_flare = 4.15 mm.
            # Anchor inner X well inside at hw_waist (2.70 mm) so fuse() merges cleanly!
            y0 = 0.90 if sy > 0 else -hh
            y_len = hh - 0.90  # 0.55 mm thick flange tip
            x_in = sx * (hw_waist + 0.2)
            x_out = sx * (hw_flare + 0.28)
            nub_pts = [
                (x_in, z_mid - 2.4),
                (x_out, z_mid - 0.7),
                (x_out, z_mid + 0.7),
                (x_in, z_mid + 2.4),
            ]
            nub = make_extruded_poly_xz(nub_pts, y0, y_len)
            key = key.fuse(nub)

    # Center compliant flex slot along Z (lets the flared wings flex gently to click in!)
    slot_len = length * 0.55
    slot_z0 = (length - slot_len) / 2.0
    flex_slot = Part.makeBox(1.3, 2.0 * hh + 0.4, slot_len, V(-0.65, -hh - 0.2, slot_z0))
    key = key.cut(flex_slot)

    return key.removeSplitter()


def build_external_pencil_case():
    """
    12_External_Pencil_Case_Body & 13_External_Pencil_Case_Lid:
    Sleek external slide-on pencil case (152 x 44 x 19.5 mm outer, 145 x 39.2 x 15 mm inside).
    Mounts on ANY single OmniRail track (fits A4, A5 & A6!), 100% watertight & support-free!
    """
    L = 152.0
    W = 44.0
    H = 19.5
    wall = 2.4
    base_t = 3.2

    body = make_rounded_rect_plate(-W / 2.0, W / 2.0, -L / 2.0, L / 2.0, 0.0, H,
                                   r_right=4.0, r_left=4.0)

    # Clean rectangular cavity (avoids grazing tangency with linear lid tracks -> 100% watertight mesh!)
    cav_w = W - 2.0 * wall
    cav_l = L - 7.0
    cavity = Part.makeBox(cav_w, cav_l, H - base_t + 0.5, V(-cav_w / 2.0, -cav_l / 2.0, base_t))
    body = body.cut(cavity)

    # 45-deg self-supporting sliding lid tracks along top interior walls (Z = H - 3.4 .. H - 1.4)
    groove_z0 = H - 3.4
    groove_h = 2.0
    groove_d = 1.4
    for sx in (-1.0, +1.0):
        x_in = sx * (cav_w / 2.0 - 1.0)  # Overlap 1.0 mm into cavity -> zero coplanar sliver!
        x_out = sx * (cav_w / 2.0 + groove_d)
        pts = [
            (x_in, groove_z0),
            (x_out, groove_z0),
            (x_out, groove_z0 + groove_h),
            (x_in, groove_z0 + groove_h + groove_d + 1.0),
        ]
        gr = make_extruded_poly_xz(pts, -cav_l / 2.0 + 1.0, cav_l + 5.0)
        body = body.cut(gr)

    # Open front lip above lid track so lid slides straight in from Y = +L/2
    lid_entry = Part.makeBox(cav_w + 2.0 * groove_d, 6.0, H - groove_z0 + 0.5,
                             V(-(cav_w / 2.0 + groove_d), cav_l / 2.0 - 1.0, groove_z0))
    body = body.cut(lid_entry)

    # Recessed OmniRail female dovetail track on flat bottom (Z = 0 .. 1.6 mm)
    rail_entry = make_female_dovetail_cutter_y(
        0.0, -L / 2.0 + 10.0, L / 2.0 + 0.3, z_base=0.0,
        depth=RAIL_SLOT_DEPTH, w_open=RAIL_SLOT_OPEN, open_top_chamfer=True
    )
    body = body.cut(rail_entry)

    # --- Matching Sliding Lid (printed flat on Z = 0, top face up) ---
    lid_clear = 0.28
    lid_w_top = cav_w - 2.0 * lid_clear
    lid_w_edge = cav_w + 2.0 * (groove_d - lid_clear)
    lid_l = L - 4.2
    lid_t = groove_h - 0.25

    lid_pts = [
        (-lid_w_edge / 2.0, 0.0),
        (+lid_w_edge / 2.0, 0.0),
        (+lid_w_edge / 2.0, lid_t),
        (+lid_w_top / 2.0, lid_t + (groove_d - lid_clear)),
        (-lid_w_top / 2.0, lid_t + (groove_d - lid_clear)),
        (-lid_w_edge / 2.0, lid_t),
    ]
    lid = make_extruded_poly_xz(lid_pts, -lid_l / 2.0, lid_l)

    z_lid_top = lid_t + (groove_d - lid_clear)
    for k in range(4):
        ry = lid_l / 2.0 - 16.0 + k * 3.0
        ridge = Part.makeBox(16.0, 1.2, 0.8, V(-8.0, ry, z_lid_top - 0.1))
        lid = lid.fuse(ridge)

    for sx in (-1.0, +1.0):
        bump = Part.makeCylinder(1.2, lid_t, V(sx * (lid_w_edge / 2.0 - 0.85), lid_l / 2.0 - 10.0, 0.0),
                                 V(0, 0, 1))
        lid = lid.fuse(bump)

    return body.removeSplitter(), lid.removeSplitter()


def build_custom_bic_pen():
    """
    14_Custom_BIC_Pen_Barrel & 15_Custom_BIC_Pen_Cap:
    Ergonomic hexagonal 3D-printable pen around standard BIC Cristal / Cristal Fine refill.
    Both parts print UPRIGHT on Z=0 with 0 supports!
    """
    L_barrel = 124.0
    R_hex = 5.0
    z_step = 104.0
    z_cone = 113.0
    R_cap_step = 3.85
    R_tip_outer = 2.65

    tail_cyl = Part.makeCylinder(R_cap_step, 9.2, V(0, 0, 0), V(0, 0, 1))
    trans_tail = Part.makeCone(R_cap_step, R_hex * 0.866, 1.2, V(0, 0, 8.8), V(0, 0, 1))
    hex_pts = [(R_hex * math.cos(i * math.pi / 3.0), R_hex * math.sin(i * math.pi / 3.0))
               for i in range(6)]
    hex_body = make_extruded_poly_xy(hex_pts, 9.8, z_step - 9.8)
    grip_cyl = Part.makeCylinder(4.78, z_step - 9.8, V(0, 0, 9.8), V(0, 0, 1))
    hex_body = hex_body.common(grip_cyl)

    cap_step = Part.makeCylinder(R_cap_step, z_cone - z_step + 0.2, V(0, 0, z_step - 0.2), V(0, 0, 1))
    snap_ring = Part.makeCone(R_cap_step, R_cap_step + 0.16, 0.8, V(0, 0, z_step + 3.0), V(0, 0, 1))
    snap_ring2 = Part.makeCone(R_cap_step + 0.16, R_cap_step, 0.8, V(0, 0, z_step + 3.8), V(0, 0, 1))
    nose = Part.makeCone(R_cap_step, R_tip_outer, L_barrel - z_cone, V(0, 0, z_cone), V(0, 0, 1))

    barrel = tail_cyl.fuse(trans_tail).fuse(hex_body).fuse(cap_step).fuse(snap_ring).fuse(snap_ring2).fuse(nose)

    bore_tube = Part.makeCylinder(1.70, L_barrel - 9.0, V(0, 0, 4.0), V(0, 0, 1))
    bore_cone = Part.makeCone(1.70, 2.14, 1.0, V(0, 0, L_barrel - 6.8), V(0, 0, 1))
    bore_collar = Part.makeCylinder(2.14, 6.5, V(0, 0, L_barrel - 5.9), V(0, 0, 1))
    vent = Part.makeCylinder(0.65, 5.2, V(0, 0, -0.2), V(0, 0, 1))
    barrel = barrel.cut(bore_tube).cut(bore_cone).cut(bore_collar).cut(vent)

    # --- Matching Hexagonal Clip Cap (closed crown at Z=0, open mouth at Z=34 mm) ---
    L_cap = 34.0
    R_cap_out = 5.35
    cap_hex_pts = [(R_cap_out * math.cos(i * math.pi / 3.0), R_cap_out * math.sin(i * math.pi / 3.0))
                   for i in range(6)]
    cap_body = make_extruded_poly_xy(cap_hex_pts, 0.0, L_cap)
    cap_round = Part.makeCylinder(5.12, L_cap, V(0, 0, 0.0), V(0, 0, 1))
    cap = cap_body.common(cap_round)

    # Clean non-self-intersecting 45-deg printable pocket clip anchored deep in solid cap crown (Z=1.0..4.5)
    clip_pts = [
        (3.2, 1.0),
        (5.2, 1.0),
        (8.0, 4.0),
        (8.0, 30.0),
        (6.4, 31.8),
        (5.6, 30.8),
        (6.2, 29.2),
        (6.2, 5.2),
        (4.2, 3.8),
        (3.2, 3.8),
    ]
    clip_arm = make_extruded_poly_xz(clip_pts, -1.6, 3.2)
    cap = cap.fuse(clip_arm)

    # Internal bore cut AFTER fusing clip so bore stays 100% unobstructed!
    cap_tip_void = Part.makeCone(2.6, 4.02, 10.0, V(0, 0, 4.2), V(0, 0, 1))
    cap_main_void = Part.makeCylinder(4.02, L_cap - 13.0, V(0, 0, 13.8), V(0, 0, 1))
    cap_lead = Part.makeCone(4.02, 4.40, 1.2, V(0, 0, L_cap - 1.0), V(0, 0, 1))
    cap = cap.cut(cap_tip_void).cut(cap_main_void).cut(cap_lead)

    return barrel.removeSplitter(), cap.removeSplitter()


def build_sticky_note_dock():
    """17_Sticky_Note_Dock: Slide-on OmniRail holder for 76x76 mm sticky notes + page flags."""
    pad_w = 78.5
    pad_h = 78.5
    flag_w = 21.0
    wall = 2.4
    div = 1.8
    base_t = 3.2
    cav_d = 9.0
    total_h = base_t + cav_d

    W = wall + pad_w + div + flag_w + wall
    H = wall + pad_h + wall

    dock = make_rounded_rect_plate(-W / 2.0, W / 2.0, -H / 2.0, H / 2.0, 0.0, total_h,
                                   r_right=4.0, r_left=4.0)

    x_pad0 = -W / 2.0 + wall
    pad_cav = Part.makeBox(pad_w, pad_h, cav_d + 0.5, V(x_pad0, -pad_h / 2.0, base_t))
    x_flg0 = x_pad0 + pad_w + div
    flg_cav = Part.makeBox(flag_w, pad_h, cav_d + 0.5, V(x_flg0, -pad_h / 2.0, base_t))
    thumb_pad = Part.makeCylinder(14.0, total_h + 0.4,
                                  V(x_pad0 + pad_w / 2.0, -H / 2.0 - 4.0, base_t + 1.2), V(0, 0, 1))
    thumb_flg = Part.makeCylinder(6.5, total_h + 0.4,
                                  V(x_flg0 + flag_w / 2.0, -H / 2.0 - 1.0, base_t + 1.2), V(0, 0, 1))
    dock = dock.cut(pad_cav).cut(flg_cav).cut(thumb_pad).cut(thumb_flg)

    for sx in (-1.0, +1.0):
        rx = sx * RAIL_PITCH / 2.0
        rail = make_female_dovetail_cutter_y(
            rx, -H / 2.0 + 8.0, H / 2.0 + 0.3, z_base=0.0,
            depth=RAIL_SLOT_DEPTH, w_open=RAIL_SLOT_OPEN, open_top_chamfer=True
        )
        dock = dock.cut(rail)

    return dock.removeSplitter()


def build_card_and_receipt_pocket():
    """18_Card_and_Receipt_Pocket: Upright support-free ISO CR80 card & receipt sleeve."""
    card_w = 88.5
    card_h = 56.0
    card_d = 5.4
    side_w = 2.6
    back_t = 3.2
    front_t = 1.8
    bot_t = 2.6

    W = card_w + 2.0 * side_w
    D = back_t + card_d + front_t
    H = bot_t + card_h

    pocket = Part.makeBox(W, D, H, V(-W / 2.0, 0.0, 0.0))
    cav = Part.makeBox(card_w, card_d, card_h + 0.6, V(-card_w / 2.0, back_t, bot_t))
    thumb_v = make_extruded_poly_xz(
        [
            (-16.0, H + 0.4), (+16.0, H + 0.4),
            (+16.0, H - 2.0), (+4.0, H - 14.0),
            (-4.0, H - 14.0), (-16.0, H - 2.0),
        ],
        back_t + card_d - 0.4, front_t + 0.8,
    )
    pocket = pocket.cut(cav).cut(thumb_v)

    for sx in (-1.0, +1.0):
        rx = sx * RAIL_PITCH / 2.0
        rail = make_female_dovetail_cutter_z(
            rx, y_face=0.0, z0=6.0, z1=H + 0.3, normal_dir=+1,
            depth=RAIL_SLOT_DEPTH, w_open=RAIL_SLOT_OPEN
        )
        pocket = pocket.cut(rail)

    return pocket.removeSplitter()


def build_clip_on_bookmark_ruler():
    """19_Clip_On_Bookmark_Ruler: 1.2 mm spring-tongue page marker + 120 mm ruler."""
    L = 136.0
    W = 26.0
    t = 1.2

    bm = make_rounded_rect_plate(-W / 2.0, W / 2.0, 0.0, L, 0.0, t, r_right=4.0, r_left=4.0)
    tab = make_rounded_rect_plate(-8.0, 8.0, L - 3.0, L + 9.0, 0.0, t, r_right=5.0, r_left=5.0)
    bm = bm.fuse(tab)

    cutters = []
    slit_w = 1.4
    tongue_w = 10.0
    y_bot, y_top = 26.0, 110.0
    cutters.append(Part.makeBox(slit_w, y_top - y_bot, t + 0.4, V(-tongue_w / 2.0 - slit_w, y_bot, -0.2)))
    cutters.append(Part.makeBox(slit_w, y_top - y_bot, t + 0.4, V(+tongue_w / 2.0, y_bot, -0.2)))
    cutters.append(Part.makeBox(tongue_w + 2.0 * slit_w, slit_w, t + 0.4, V(-tongue_w / 2.0 - slit_w, y_bot, -0.2)))
    cutters.append(Part.makeCylinder(2.2, t + 0.4, V(0.0, L + 2.5, -0.2), V(0, 0, 1)))

    for mm in range(0, 121, 5):
        depth = 4.0 if (mm % 10 == 0) else 2.3
        nw = 1.0 if (mm % 10 == 0) else 0.75
        cutters.append(Part.makeBox(depth + 0.3, nw, t + 0.4, V(W / 2.0 - depth, 8.0 + mm - nw / 2.0, -0.2)))

    bm = bm.cut(Part.makeCompound(cutters))
    return bm.removeSplitter()


def build_single_pen_clip_rail():
    """20_Single_Pen_Clip_Rail: Upright single-rail dual compliant C-clamp pen holder."""
    H = 56.0
    base_w = 29.0
    base_t = 3.4
    plate = Part.makeBox(base_w, base_t, H, V(-base_w / 2.0, 0.0, 0.0))

    r_in = 4.6
    wall_c = 1.9
    r_out = r_in + wall_c
    y_c = base_t + r_in + 0.8

    for sx in (-1.0, +1.0):
        cx = sx * 7.2
        outer_cyl = Part.makeCylinder(r_out, H, V(cx, y_c, 0.0), V(0, 0, 1))
        neck = Part.makeBox(6.0, y_c - base_t + 1.0, H, V(cx - 3.0, base_t - 0.5, 0.0))
        loop = outer_cyl.fuse(neck)
        inner_cyl = Part.makeCylinder(r_in, H + 0.4, V(cx, y_c, -0.2), V(0, 0, 1))
        mouth = make_extruded_poly_xy(
            [
                (cx - 3.2, y_c + 1.5), (cx + 3.2, y_c + 1.5),
                (cx + 4.8, y_c + r_out + 1.5), (cx - 4.8, y_c + r_out + 1.5),
            ],
            -0.2, H + 0.4
        )
        loop = loop.cut(inner_cyl).cut(mouth)
        plate = plate.fuse(loop)

    rail = make_female_dovetail_cutter_z(
        0.0, y_face=0.0, z0=-0.2, z1=H + 0.2, normal_dir=+1,
        depth=RAIL_SLOT_DEPTH, w_open=RAIL_SLOT_OPEN
    )
    plate = plate.cut(rail)
    return plate.removeSplitter()


def build_paper_folding_bone():
    """21_Paper_Folding_Bone: Ergonomic bookbinder's creasing bone tool."""
    L, W, T = 132.0, 26.0, 6.0
    pts = [
        (8.0, -W / 2.0), (85.0, -W / 2.0 + 1.0), (124.0, -7.0), (132.0, 0.0),
        (124.0, +7.0), (85.0, +W / 2.0 - 1.0), (8.0, +W / 2.0),
        (0.0, +W / 2.0 - 7.0), (0.0, -W / 2.0 + 7.0),
    ]
    bone = make_extruded_poly_xy(pts, 0.0, T)
    try:
        top_edges = [e for e in bone.Edges if abs(e.CenterOfMass.z - T) < 0.05]
        bone = bone.makeChamfer(2.0, top_edges)
    except Exception:
        pass
    hole = Part.makeCylinder(3.2, T + 0.4, V(14.0, 0.0, -0.2), V(0, 0, 1))
    bone = bone.cut(hole)
    return bone.removeSplitter()


def build_archive_closure_clip(inner_span_mm):
    """22_Archive_Closure_Clip: Upright spring C-clamp binder clip with recessed label face."""
    H = 38.0
    arm_len = 24.0
    wall = 2.6
    pinch = 1.2

    hw_back = inner_span_mm / 2.0
    hw_out = hw_back + wall
    hw_tip = max(2.0, hw_back - pinch)

    pts = [
        (-hw_out, 0.0), (+hw_out, 0.0), (+hw_tip + wall, arm_len),
        (+hw_tip + wall + 1.5, arm_len + 2.8), (+hw_tip + 0.4, arm_len + 2.8),
        (+hw_tip, arm_len), (+hw_back, wall), (-hw_back, wall),
        (-hw_tip, arm_len), (-hw_tip - 0.4, arm_len + 2.8),
        (-hw_tip - wall - 1.5, arm_len + 2.8), (-hw_tip - wall, arm_len),
    ]
    clip = make_extruded_poly_xy(pts, 0.0, H)
    if inner_span_mm >= 12.0:
        lbl = Part.makeBox(inner_span_mm - 2.0, 0.65, H - 8.0,
                           V(-(inner_span_mm - 2.0) / 2.0, -0.05, 4.0))
        clip = clip.cut(lbl)
    return clip.removeSplitter()


# ---------------------------------------------------------------------------
# Verification, Kinematic Audit & Export
# ---------------------------------------------------------------------------
def verify_solid(name, shape):
    """Strict engineering audit of a B-Rep solid before export."""
    bb = shape.BoundBox
    vol_cm3 = shape.Volume / 1000.0
    is_valid = shape.isValid()
    solids = shape.Solids
    n_solids = len(solids)
    all_closed = all(s.isClosed() for s in solids) if solids else False
    z_min_ok = abs(bb.ZMin) < 0.05

    status = "PASS" if (is_valid and n_solids == 1 and all_closed and vol_cm3 > 0.05 and z_min_ok) else "FAIL"
    return {
        "name": name,
        "status": status,
        "valid": is_valid,
        "solids": n_solids,
        "closed": all_closed,
        "z_min": round(bb.ZMin, 3),
        "dims_mm": [round(bb.XLength, 2), round(bb.YLength, 2), round(bb.ZLength, 2)],
        "volume_cm3": round(vol_cm3, 2),
        "est_pla_g": round(vol_cm3 * 1.24 * 0.55, 1),
    }


def kinematic_clearance_check(front, back, spine, w_spine):
    """Verify ZERO overlap in open_180_flat, closed_book (+90), and folded_360 (-90)."""
    hw = w_spine / 2.0
    results = {}

    def _transform_cover(cov, side, angle_deg):
        sh = cov.copy()
        if side < 0:
            m = App.Matrix()
            m.scale(-1.0, 1.0, 1.0)
            sh = sh.transformGeometry(m)
            sh.translate(V(-hw, 0.0, 0.0))
            sh.rotate(V(-hw, 0.0, HINGE_Z), V(0, 1, 0), +angle_deg)
        else:
            sh.translate(V(+hw, 0.0, 0.0))
            sh.rotate(V(+hw, 0.0, HINGE_Z), V(0, 1, 0), -angle_deg)
        return sh

    for state_name, ang_f, ang_b in [
        ("open_180_flat", 0.0, 0.0),
        ("closed_book", 90.0, 90.0),
        ("folded_360_front_behind", -90.0, 0.0),
    ]:
        f_sh = _transform_cover(front, +1, ang_f)
        b_sh = _transform_cover(back, -1, ang_b)
        v_fs = f_sh.common(spine).Volume
        v_bs = b_sh.common(spine).Volume
        v_fb = f_sh.common(b_sh).Volume
        max_ov = max(v_fs, v_bs, v_fb)
        results[state_name] = {
            "front_spine_ov_mm3": round(v_fs, 4),
            "back_spine_ov_mm3": round(v_bs, 4),
            "front_back_ov_mm3": round(v_fb, 4),
            "status": "PASS" if max_ov < 0.01 else "COLLISION",
        }
    return results


def export_part(shape, stl_dir, step_dir, filename_base):
    os.makedirs(stl_dir, exist_ok=True)
    os.makedirs(step_dir, exist_ok=True)

    stl_path = os.path.join(stl_dir, filename_base + ".stl")
    step_path = os.path.join(step_dir, filename_base + ".step")

    shape.exportStep(step_path)

    mesh = MeshPart.meshFromShape(
        Shape=shape,
        LinearDeflection=0.06,
        AngularDeflection=0.20,
        Relative=False,
    )
    mesh.write(stl_path)

    mesh_ok = mesh.isSolid() and mesh.CountFacets > 0
    return stl_path, step_path, mesh_ok, mesh.CountFacets


# ---------------------------------------------------------------------------
# Main Build Entry Point
# ---------------------------------------------------------------------------
def main(size_list=None):
    if size_list is None:
        req_sizes = [a.upper() for a in sys.argv[1:] if a.upper() in PAPER_PRESETS]
        if not req_sizes:
            req_sizes = ["A4", "A5", "A6"]
    else:
        req_sizes = size_list

    report = {"sizes": {}, "split_256": {}, "universal": [], "kinematics": {}}
    all_ok = True

    print("=" * 72)
    print("OmniBook — Parametric Infinite Notebook CAD Generator (FreeCAD 1.1)")
    print("Sizes:", ", ".join(req_sizes))
    print("Output Root:", PROJECT_ROOT)
    print("=" * 72)

    # 1. Size-specific notebook suites
    for size_key in req_sizes:
        cfg = PAPER_PRESETS[size_key]
        out_dir = os.path.join(PROJECT_ROOT, cfg["folder"])
        stl_dir = os.path.join(out_dir, "stl")
        step_dir = os.path.join(out_dir, "step")
        print(f"\n>>> Building {size_key}: {cfg['label']}")

        front = build_front_cover(cfg)
        back_min = build_back_cover_minimal(cfg)
        back_acc = build_back_cover_accessory_rail(cfg)
        linker = build_spine_linker_bar(cfg)
        stencil = build_living_hinge_stencil(cfg)
        spines = {n: build_spine(cfg, n) for n in SPINE_SLOT_COUNTS}

        size_parts = [
            (f"01_{size_key}_Front_Cover", front),
            (f"02_{size_key}_Back_Cover_Minimal", back_min),
            (f"03_{size_key}_Back_Cover_AccessoryRail", back_acc),
            (f"04_{size_key}_Spine_1Slot_80p", spines[1]),
            (f"05_{size_key}_Spine_2Slot_160p", spines[2]),
            (f"06_{size_key}_Spine_3Slot_240p", spines[3]),
            (f"07_{size_key}_Spine_4Slot_320p_Archive", spines[4]),
            (f"08_{size_key}_Spine_6Slot_480p_Archive", spines[6]),
            (f"09_{size_key}_Spine_Linker_Bar", linker),
            (f"16_{size_key}_Living_Hinge_Stencil", stencil),
        ]

        size_audit = []
        for pname, sh in size_parts:
            info = verify_solid(pname, sh)
            _, _, mesh_ok, facets = export_part(sh, stl_dir, step_dir, pname)
            info["mesh_watertight"] = mesh_ok
            info["facets"] = facets
            if info["status"] != "PASS" or not mesh_ok:
                all_ok = False
                info["status"] = "FAIL"
            size_audit.append(info)
            print(f"  [{info['status']}] {pname:44s} dims={info['dims_mm']} mm | {info['est_pla_g']:5.1f} g | ok={mesh_ok}")

        # Split-bed 256 mm versions for A4! (Seam cleanly between hinge segments #7 and #8!)
        if cfg.get("export_split_256"):
            print(f"  >>> Generating 2-piece puzzle-split {size_key} parts (fits standard 256x256 mm beds!)")
            cover_h = cfg["paper_h"] + cfg["margin_top"] + cfg["margin_bot"]
            seg_len = cover_h / float(cfg["hinge_segs"])
            # Midpoint between knuckle #7 (index 7, centered at Y=0) and knuckle #8 -> y_split = +seg_len/2!
            y_split = seg_len / 2.0
            sp_stl = os.path.join(out_dir, "split_for_256mm_bed", "stl")
            sp_step = os.path.join(out_dir, "split_for_256mm_bed", "step")

            # Tabs positioned cleanly AWAY from the 3 OmniRails (57.25, 113.25, 169.25 mm)!
            cover_tabs = [30.0, 85.0, 141.0, 194.0]
            split_items = [
                (f"01_{size_key}_Front_Cover", front, cover_tabs, 14.0, 7.5),
                (f"02_{size_key}_Back_Cover_Minimal", back_min, cover_tabs, 14.0, 7.5),
                (f"03_{size_key}_Back_Cover_AccessoryRail", back_acc, cover_tabs, 14.0, 7.5),
                (f"05_{size_key}_Spine_2Slot_160p", spines[2], [0.0], 6.0, 5.0),
                (f"06_{size_key}_Spine_3Slot_240p", spines[3], [0.0], 8.0, 5.5),
                (f"07_{size_key}_Spine_4Slot_320p", spines[4], [-5.5, +5.5], 6.0, 5.0),
            ]
            split_audit = []
            for base_name, sh, txs, tw, td in split_items:
                bot_h, top_h = split_shape_with_puzzle_seam(sh, y_split, txs, tab_w=tw, tab_depth=td)
                for suf, half in [("_BottomHalf", bot_h), ("_TopHalf", top_h)]:
                    pname = base_name + suf
                    info = verify_solid(pname, half)
                    _, _, mesh_ok, facets = export_part(half, sp_stl, sp_step, pname)
                    info["mesh_watertight"] = mesh_ok
                    info["facets"] = facets
                    if info["status"] != "PASS" or not mesh_ok:
                        all_ok = False
                        info["status"] = "FAIL"
                    split_audit.append(info)
                    print(f"    [{info['status']}] {pname:48s} dims={info['dims_mm']} mm | ok={mesh_ok}")
            report["split_256"][size_key] = split_audit

        # Kinematics check (1-slot tightest & 2-slot)
        for n_chk in (1, 2):
            w_sp = n_chk * SLOT_PITCH + SPINE_END_PAD
            kin_min = kinematic_clearance_check(front, back_min, spines[n_chk], w_sp)
            kin_acc = kinematic_clearance_check(front, back_acc, spines[n_chk], w_sp)
            report["kinematics"][f"{size_key}_spine{n_chk}_minimal"] = kin_min
            report["kinematics"][f"{size_key}_spine{n_chk}_accessory"] = kin_acc
            for tag, kres in [("Minimal", kin_min), ("AccessoryRail", kin_acc)]:
                for st_name, st_val in kres.items():
                    if st_val["status"] != "PASS":
                        all_ok = False
                    ov = max(st_val["front_spine_ov_mm3"], st_val["back_spine_ov_mm3"], st_val["front_back_ov_mm3"])
                    print(f"    Kinematics [{st_val['status']}] {size_key} {n_chk}-Slot + {tag:13s} @ {st_name}: ov={ov} mm3")

        report["sizes"][size_key] = size_audit

    # 2. Universal Cross-Compatible Accessories (56 mm OmniRail -> fits A4, A5 & A6!)
    print("\n>>> Building Universal Cross-Compatible Accessories (fits A4, A5 & A6)")
    univ_dir = os.path.join(PROJECT_ROOT, "Universal_Accessories")
    u_stl = os.path.join(univ_dir, "stl")
    u_step = os.path.join(univ_dir, "step")

    key_short = build_bowtie_rail_key(36.0)
    key_long = build_bowtie_rail_key(76.0)
    pen_case_body, pen_case_lid = build_external_pencil_case()
    bic_barrel, bic_cap = build_custom_bic_pen()
    sticky_dock = build_sticky_note_dock()
    card_pocket = build_card_and_receipt_pocket()
    bookmark = build_clip_on_bookmark_ruler()
    pen_clip = build_single_pen_clip_rail()
    bone_folder = build_paper_folding_bone()
    arch_s = build_archive_closure_clip(14.0)
    arch_m = build_archive_closure_clip(24.0)
    arch_l = build_archive_closure_clip(36.0)

    univ_parts = [
        ("10_Bowtie_Rail_Key_Short_36mm", key_short),
        ("11_Bowtie_Rail_Key_Long_76mm", key_long),
        ("12_External_Pencil_Case_Body", pen_case_body),
        ("13_External_Pencil_Case_Lid", pen_case_lid),
        ("14_Custom_BIC_Pen_Barrel", bic_barrel),
        ("15_Custom_BIC_Pen_Cap", bic_cap),
        ("17_Sticky_Note_Dock_76x76mm", sticky_dock),
        ("18_Card_and_Receipt_Pocket_CR80", card_pocket),
        ("19_Clip_On_Bookmark_Ruler_120mm", bookmark),
        ("20_Single_Pen_Clip_Rail_Dual", pen_clip),
        ("21_Paper_Folding_Bone_Tool", bone_folder),
        ("22a_Archive_Closure_Clip_Small_14mm", arch_s),
        ("22b_Archive_Closure_Clip_Medium_24mm", arch_m),
        ("22c_Archive_Closure_Clip_Large_36mm", arch_l),
    ]

    for pname, sh in univ_parts:
        info = verify_solid(pname, sh)
        _, _, mesh_ok, facets = export_part(sh, u_stl, u_step, pname)
        info["mesh_watertight"] = mesh_ok
        info["facets"] = facets
        if info["status"] != "PASS" or not mesh_ok:
            all_ok = False
            info["status"] = "FAIL"
        report["universal"].append(info)
        print(f"  [{info['status']}] {pname:44s} dims={info['dims_mm']} mm | {info['est_pla_g']:5.1f} g | ok={mesh_ok}")

    audit_path = os.path.join(PROJECT_ROOT, "build_audit.json")
    with open(audit_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print("\n" + "=" * 72)
    print("OVERALL BUILD & VERIFICATION STATUS:", "ALL PASS" if all_ok else "ISSUES DETECTED")
    print("Audit report saved to:", audit_path)
    print("=" * 72)
    if not all_ok:
        sys.exit(2)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
