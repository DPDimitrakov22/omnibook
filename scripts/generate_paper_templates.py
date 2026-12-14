#!/usr/bin/env python3
"""
OmniBook — Parametric Printable Paper Template & Underlay Generator
===================================================================
Pure-Python, zero-dependency vector PDF 1.4 generator for OmniBook folded
paper signatures (DIN A4 on A3, DIN A5 on A4, DIN A6 2-up on A4).

All coordinates are exact in millimeters (converted to PDF points via 72/25.4),
with generous outer margins (>= 8-10 mm) and inner fold gutters (12-15 mm)
so prints never clip on home printers and stay clear of the binding elastic.

Usage:
    python scripts/generate_paper_templates.py
    python scripts/generate_paper_templates.py --grid 5.0 --lined 7.0 --darkness 0.78
"""

import argparse
import math
import os
import zlib

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
OUT_ROOT = os.path.join(PROJECT_ROOT, "Paper_Templates")

MM_TO_PT = 72.0 / 25.4


# =============================================================================
# Parametric Presets (Exact DIN Dimensions in mm)
# =============================================================================
PAPER_PRESETS = {
    "A4_Print_on_A3": {
        "label": "OmniBook A4 (Folded A3)",
        "sheet_w": 420.0,
        "sheet_h": 297.0,
        "rows": 1,               # 1 landscape spread per A3 sheet
        "outer_margin": 10.0,
        "gutter_margin": 15.0,
        "tb_margin": 11.0,       # usable = 185 x 275 mm (37 x 55 @ 5mm)
        "duplex_note": "Print at Actual Size (100%) | Duplex: Flip on Short Edge (Landscape A3)",
    },
    "A5_Print_on_A4": {
        "label": "OmniBook A5 (Folded A4)",
        "sheet_w": 297.0,
        "sheet_h": 210.0,
        "rows": 1,               # 1 landscape spread per A4 sheet
        "outer_margin": 10.0,
        "gutter_margin": 13.5,
        "tb_margin": 10.0,       # usable = 125 x 190 mm (25 x 38 @ 5mm)
        "duplex_note": "Print at Actual Size (100%) | Duplex: Flip on Short Edge (Landscape A4)",
    },
    "A6_Print_2Up_on_A4": {
        "label": "OmniBook A6 Pocket (2-Up on A4)",
        "sheet_w": 210.0,
        "sheet_h": 297.0,
        "rows": 2,               # 2 spreads stacked on portrait A4 -> cut horizontally in half
        "outer_margin": 8.0,
        "gutter_margin": 12.0,
        "tb_margin": 9.25,       # usable = 85 x 130 mm (17 x 26 @ 5mm)
        "duplex_note": "Print at Actual Size (100%) | Duplex: Flip on Long Edge (Portrait A4) | Cut center dashed line",
    },
}


# =============================================================================
# Minimal Pure-Python Vector PDF 1.4 Writer
# =============================================================================
def _pt(mm_val):
    return mm_val * MM_TO_PT


def _pdf_escape(text):
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


class VectorPDF:
    """Lightweight single-page exact-millimeter vector PDF 1.4 builder."""

    def __init__(self, width_mm, height_mm):
        self.w_pt = _pt(width_mm)
        self.h_pt = _pt(height_mm)
        self.cmds = []

    def set_stroke(self, r, g, b, lw_pt=0.30, dash=None):
        if abs(r - g) < 1e-6 and abs(g - b) < 1e-6:
            self.cmds.append(f"{r:.3f} G {lw_pt:.3f} w")
        else:
            self.cmds.append(f"{r:.3f} {g:.3f} {b:.3f} RG {lw_pt:.3f} w")
        if dash:
            d_str = " ".join(f"{d:.2f}" for d in dash)
            self.cmds.append(f"[{d_str}] 0 d")
        else:
            self.cmds.append("[] 0 d")

    def set_fill(self, r, g, b):
        if abs(r - g) < 1e-6 and abs(g - b) < 1e-6:
            self.cmds.append(f"{r:.3f} g")
        else:
            self.cmds.append(f"{r:.3f} {g:.3f} {b:.3f} rg")

    def line(self, x1, y1, x2, y2):
        self.cmds.append(f"{_pt(x1):.3f} {_pt(y1):.3f} m {_pt(x2):.3f} {_pt(y2):.3f} l S")

    def rect(self, x, y, w, h, stroke=True, fill=False):
        op = "B" if (stroke and fill) else ("f" if fill else "S")
        self.cmds.append(f"{_pt(x):.3f} {_pt(y):.3f} {_pt(w):.3f} {_pt(h):.3f} re {op}")

    def circle_fill(self, cx, cy, r_mm):
        """Approximate a crisp vector circle using 4 cubic Bezier segments."""
        cx_p, cy_p, r = _pt(cx), _pt(cy), _pt(r_mm)
        k = 0.5522847498 * r
        self.cmds.append(
            f"{cx_p + r:.3f} {cy_p:.3f} m "
            f"{cx_p + r:.3f} {cy_p + k:.3f} {cx_p + k:.3f} {cy_p + r:.3f} {cx_p:.3f} {cy_p + r:.3f} c "
            f"{cx_p - k:.3f} {cy_p + r:.3f} {cx_p - r:.3f} {cy_p + k:.3f} {cx_p - r:.3f} {cy_p:.3f} c "
            f"{cx_p - r:.3f} {cy_p - k:.3f} {cx_p - k:.3f} {cy_p - r:.3f} {cx_p:.3f} {cy_p - r:.3f} c "
            f"{cx_p + k:.3f} {cy_p - r:.3f} {cx_p + r:.3f} {cy_p - k:.3f} {cx_p + r:.3f} {cy_p:.3f} c f"
        )

    def clip_rect_start(self, x, y, w, h):
        self.cmds.append(f"q {_pt(x):.3f} {_pt(y):.3f} {_pt(w):.3f} {_pt(h):.3f} re W n")

    def clip_rect_end(self):
        self.cmds.append("Q")

    def text(self, x, y, s, size_pt=6.0, rgb=(0.55, 0.55, 0.55), bold=False):
        font = "/F2" if bold else "/F1"
        esc = _pdf_escape(s)
        if abs(rgb[0] - rgb[1]) < 1e-6 and abs(rgb[1] - rgb[2]) < 1e-6:
            col_cmd = f"{rgb[0]:.3f} g"
        else:
            col_cmd = f"{rgb[0]:.3f} {rgb[1]:.3f} {rgb[2]:.3f} rg"
        self.cmds.append(
            f"BT {font} {size_pt:.2f} Tf {col_cmd} "
            f"{_pt(x):.3f} {_pt(y):.3f} Td ({esc}) Tj ET"
        )

    def save(self, path):
        stream_bytes = ("\n".join(self.cmds) + "\n").encode("ascii")
        compressed = zlib.compress(stream_bytes, level=9)

        objects = []
        objects.append(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
        objects.append(b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n")
        objects.append(
            f"3 0 obj\n<< /Type /Page /Parent 2 0 R "
            f"/MediaBox [0 0 {self.w_pt:.3f} {self.h_pt:.3f}] "
            f"/Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> "
            f"/Contents 6 0 R >>\nendobj\n".encode("ascii")
        )
        objects.append(b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n")
        objects.append(b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>\nendobj\n")
        objects.append(
            f"6 0 obj\n<< /Length {len(compressed)} /Filter /FlateDecode >>\nstream\n".encode("ascii")
            + compressed
            + b"\nendstream\nendobj\n"
        )

        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = [0]
        for obj in objects:
            offsets.append(len(out))
            out.extend(obj)

        xref_pos = len(out)
        out.extend(f"xref\n0 {len(offsets)}\n".encode("ascii"))
        out.extend(b"0000000000 65535 f \n")
        for off in offsets[1:]:
            out.extend(f"{off:010d} 00000 n \n".encode("ascii"))

        out.extend(
            f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n".encode("ascii")
        )

        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(out)


# =============================================================================
# Page Drawing Primitives
# =============================================================================
def page_boxes(preset):
    """Return list of (side, x0, y0, w, h, row_y0, row_h) for all pages on the sheet."""
    sw = preset["sheet_w"]
    sh = preset["sheet_h"]
    rows = preset["rows"]
    row_h = sh / rows
    half_w = sw / 2.0
    om = preset["outer_margin"]
    gm = preset["gutter_margin"]
    tb = preset["tb_margin"]

    boxes = []
    for r in range(rows):
        ry0 = r * row_h
        # Left page: outer margin on left, gutter margin on right (next to fold)
        lx0 = om
        lw = half_w - om - gm
        # Right page: gutter margin on left (next to fold), outer margin on right
        rx0 = half_w + gm
        rw = half_w - om - gm
        py0 = ry0 + tb
        ph = row_h - 2.0 * tb
        boxes.append(("left", lx0, py0, lw, ph, ry0, row_h))
        boxes.append(("right", rx0, py0, rw, ph, ry0, row_h))
    return boxes


def draw_fold_and_cut_guides(pdf, preset):
    """Draw unobtrusive center fold ticks and (for A6 2-up) horizontal cut line."""
    sw = preset["sheet_w"]
    sh = preset["sheet_h"]
    rows = preset["rows"]
    row_h = sh / rows
    mid_x = sw / 2.0

    # Fold tick marks at top & bottom of each spread
    pdf.set_stroke(0.55, 0.55, 0.55, lw_pt=0.45)
    tick = 3.5
    for r in range(rows):
        ry0 = r * row_h
        ry1 = (r + 1) * row_h
        pdf.line(mid_x, ry0 + 1.5, mid_x, ry0 + 1.5 + tick)
        pdf.line(mid_x, ry1 - 1.5 - tick, mid_x, ry1 - 1.5)

    # Horizontal dashed cut line for 2-up A6 on A4
    if rows == 2:
        cut_y = sh / 2.0
        pdf.set_stroke(0.55, 0.55, 0.55, lw_pt=0.45, dash=[4.0, 3.0])
        pdf.line(3.0, cut_y, sw - 3.0, cut_y)


def draw_math_grid(pdf, x0, y0, w, h, step=5.0, line_rgb=(0.76, 0.76, 0.76),
                   border_rgb=(0.66, 0.66, 0.66), lw=0.30, major_every=None,
                   major_rgb=(0.0, 0.0, 0.0), major_lw=0.80):
    nx = int(round(w / step))
    ny = int(round(h / step))
    gw = nx * step
    gh = ny * step
    gx0 = x0 + (w - gw) / 2.0
    gy0 = y0 + (h - gh) / 2.0

    # Minor lines
    pdf.set_stroke(*line_rgb, lw_pt=lw)
    for i in range(1, nx):
        if major_every and i % major_every == 0:
            continue
        x = gx0 + i * step
        pdf.line(x, gy0, x, gy0 + gh)
    for j in range(1, ny):
        if major_every and j % major_every == 0:
            continue
        y = gy0 + j * step
        pdf.line(gx0, y, gx0 + gw, y)

    # Optional major lines (used on high-contrast underlay guide sheet)
    if major_every:
        pdf.set_stroke(*major_rgb, lw_pt=major_lw)
        for i in range(major_every, nx, major_every):
            x = gx0 + i * step
            pdf.line(x, gy0, x, gy0 + gh)
        for j in range(major_every, ny, major_every):
            y = gy0 + j * step
            pdf.line(gx0, y, gx0 + gw, y)

    # Clean outer border
    pdf.set_stroke(*border_rgb, lw_pt=max(lw + 0.15, major_lw if major_every else 0.45))
    pdf.rect(gx0, gy0, gw, gh, stroke=True, fill=False)


def draw_lined(pdf, x0, y0, w, h, step=7.0, line_rgb=(0.76, 0.76, 0.76), lw=0.35):
    ny = int(math.floor(h / step))
    lh = ny * step
    ly0 = y0 + (h - lh) / 2.0
    pdf.set_stroke(*line_rgb, lw_pt=lw)
    for j in range(ny + 1):
        y = ly0 + j * step
        pdf.line(x0, y, x0 + w, y)


def draw_dot_grid(pdf, x0, y0, w, h, step=5.0, dot_rgb=(0.68, 0.68, 0.68), radius_mm=0.28):
    nx = int(round(w / step))
    ny = int(round(h / step))
    gw = nx * step
    gh = ny * step
    gx0 = x0 + (w - gw) / 2.0
    gy0 = y0 + (h - gh) / 2.0

    pdf.set_fill(*dot_rgb)
    for i in range(nx + 1):
        cx = gx0 + i * step
        for j in range(ny + 1):
            cy = gy0 + j * step
            pdf.circle_fill(cx, cy, radius_mm)


def draw_isometric(pdf, x0, y0, w, h, step=5.0, line_rgb=(0.76, 0.76, 0.76),
                   border_rgb=(0.66, 0.66, 0.66), lw=0.28):
    dx = step * math.cos(math.radians(30.0))  # horizontal spacing between vertical lines
    tan30 = math.tan(math.radians(30.0))

    pdf.clip_rect_start(x0, y0, w, h)
    pdf.set_stroke(*line_rgb, lw_pt=lw)

    # Vertical lines centered in box
    cx = x0 + w / 2.0
    k_max = int(math.ceil((w / 2.0) / dx)) + 1
    for k in range(-k_max, k_max + 1):
        x = cx + k * dx
        if x0 - 0.1 <= x <= x0 + w + 0.1:
            pdf.line(x, y0, x, y0 + h)

    # +30 deg and -30 deg diagonal families
    diag_span = w * tan30
    y_start = y0 - diag_span - step
    y_end = y0 + h + diag_span + step
    n_diag = int(math.ceil((y_end - y_start) / step))
    for i in range(n_diag + 1):
        yi = y_start + i * step
        pdf.line(x0, yi, x0 + w, yi + diag_span)
        pdf.line(x0, yi, x0 + w, yi - diag_span)

    pdf.clip_rect_end()
    pdf.set_stroke(*border_rgb, lw_pt=0.45)
    pdf.rect(x0, y0, w, h, stroke=True, fill=False)


def draw_cornell(pdf, x0, y0, w, h, line_step=7.0, line_rgb=(0.76, 0.76, 0.76),
                 struct_rgb=(0.55, 0.55, 0.55)):
    header_h = max(14.0, h * 0.085)
    summary_h = max(24.0, h * 0.175)
    cue_w = w * 0.28

    y_summary_top = y0 + summary_h
    y_header_bot = y0 + h - header_h
    x_cue_div = x0 + cue_w

    # Horizontal ruled lines inside Notes area (right of cue divider)
    notes_h = y_header_bot - y_summary_top
    n_lines = int(math.floor(notes_h / line_step))
    pdf.set_stroke(*line_rgb, lw_pt=0.32)
    for j in range(1, n_lines):
        y = y_header_bot - j * line_step
        if y > y_summary_top + 2.0:
            pdf.line(x_cue_div + 2.0, y, x0 + w, y)

    # Horizontal ruled lines inside Summary area
    n_sum = int(math.floor((summary_h - 4.0) / line_step))
    for j in range(1, n_sum):
        y = y_summary_top - j * line_step
        if y > y0 + 2.0:
            pdf.line(x0, y, x0 + w, y)

    # Structural dividers
    pdf.set_stroke(*struct_rgb, lw_pt=0.60)
    pdf.rect(x0, y0, w, h, stroke=True, fill=False)
    pdf.line(x0, y_header_bot, x0 + w, y_header_bot)
    pdf.line(x0, y_summary_top, x0 + w, y_summary_top)
    pdf.line(x_cue_div, y_summary_top, x_cue_div, y_header_bot)

    # Subtle labels
    lbl_sz = 5.5 if w < 100 else 6.5
    pdf.text(x0 + 2.0, y_header_bot + 3.2, "TOPIC / TITLE", size_pt=lbl_sz, rgb=struct_rgb, bold=True)
    pdf.text(x0 + w - (22.0 if w < 100 else 28.0), y_header_bot + 3.2, "DATE:", size_pt=lbl_sz, rgb=struct_rgb, bold=True)
    pdf.text(x0 + 2.0, y_header_bot - 4.5, "CUES", size_pt=lbl_sz, rgb=struct_rgb, bold=True)
    pdf.text(x_cue_div + 2.5, y_header_bot - 4.5, "NOTES", size_pt=lbl_sz, rgb=struct_rgb, bold=True)
    pdf.text(x0 + 2.0, y_summary_top - 4.5, "SUMMARY", size_pt=lbl_sz, rgb=struct_rgb, bold=True)


def draw_calibration_footer(pdf, preset, note_text):
    """Tiny footer outside the grid with a 50 mm scale check bar (verifies 100% print scale)."""
    sw = preset["sheet_w"]
    y_txt = 3.2
    pdf.text(preset["outer_margin"], y_txt, note_text, size_pt=5.5, rgb=(0.55, 0.55, 0.55))

    # 50 mm calibration bar on bottom-right margin (30 mm for narrow A6)
    cal_len = 30.0 if sw <= 215.0 else 50.0
    x_end = sw - preset["outer_margin"]
    x_start = x_end - cal_len
    y_bar = 4.0
    pdf.set_stroke(0.55, 0.55, 0.55, lw_pt=0.45)
    pdf.line(x_start, y_bar, x_end, y_bar)
    pdf.line(x_start, y_bar - 1.0, x_start, y_bar + 1.0)
    pdf.line(x_end, y_bar - 1.0, x_end, y_bar + 1.0)
    pdf.text(x_start - 17.5, y_txt, f"Scale {int(cal_len)}mm:", size_pt=5.2, rgb=(0.55, 0.55, 0.55))


# =============================================================================
# Template Suite Builder
# =============================================================================
def generate_all(grid_mm=5.0, lined_mm=7.0, darkness=0.76):
    # Pure neutral grayscale (DeviceGray K-only) for crisp monochrome & color printing
    line_rgb = (darkness, darkness, darkness)
    b_val = max(darkness - 0.10, 0.45)
    border_rgb = (b_val, b_val, b_val)
    d_val = max(darkness - 0.08, 0.45)
    dot_rgb = (d_val, d_val, d_val)

    generated = []

    for folder, preset in PAPER_PRESETS.items():
        out_dir = os.path.join(OUT_ROOT, folder)
        sw, sh = preset["sheet_w"], preset["sheet_h"]
        boxes = page_boxes(preset)

        # 1. 5mm Math Grid (100% symmetrical)
        pdf = VectorPDF(sw, sh)
        draw_fold_and_cut_guides(pdf, preset)
        for _side, x0, y0, w, h, _, _ in boxes:
            draw_math_grid(pdf, x0, y0, w, h, step=grid_mm, line_rgb=line_rgb, border_rgb=border_rgb)
        p = os.path.join(out_dir, f"01_Math_Grid_{int(grid_mm)}mm.pdf")
        pdf.save(p)
        generated.append(p)

        # 2. 7mm College-Ruled Lined (100% symmetrical)
        pdf = VectorPDF(sw, sh)
        draw_fold_and_cut_guides(pdf, preset)
        for _side, x0, y0, w, h, _, _ in boxes:
            draw_lined(pdf, x0, y0, w, h, step=lined_mm, line_rgb=line_rgb)
        p = os.path.join(out_dir, f"02_Lined_{int(lined_mm)}mm_College.pdf")
        pdf.save(p)
        generated.append(p)

        # 3. 5mm Dot Grid (100% symmetrical)
        pdf = VectorPDF(sw, sh)
        draw_fold_and_cut_guides(pdf, preset)
        for _side, x0, y0, w, h, _, _ in boxes:
            draw_dot_grid(pdf, x0, y0, w, h, step=grid_mm, dot_rgb=dot_rgb)
        p = os.path.join(out_dir, f"03_Dot_Grid_{int(grid_mm)}mm.pdf")
        pdf.save(p)
        generated.append(p)

        # 4. 5mm Isometric Grid (100% symmetrical)
        pdf = VectorPDF(sw, sh)
        draw_fold_and_cut_guides(pdf, preset)
        for _side, x0, y0, w, h, _, _ in boxes:
            draw_isometric(pdf, x0, y0, w, h, step=grid_mm, line_rgb=line_rgb, border_rgb=border_rgb)
        p = os.path.join(out_dir, f"04_Isometric_Grid_{int(grid_mm)}mm.pdf")
        pdf.save(p)
        generated.append(p)

        # 5. Hybrid Spread: Left = Math Grid, Right = College-Ruled Lined
        pdf = VectorPDF(sw, sh)
        draw_fold_and_cut_guides(pdf, preset)
        for side, x0, y0, w, h, _, _ in boxes:
            if side == "left":
                draw_math_grid(pdf, x0, y0, w, h, step=grid_mm, line_rgb=line_rgb, border_rgb=border_rgb)
            else:
                draw_lined(pdf, x0, y0, w, h, step=lined_mm, line_rgb=line_rgb)
        draw_calibration_footer(pdf, preset, f"OmniBook Hybrid (Left {int(grid_mm)}mm Grid / Right {int(lined_mm)}mm Lined) | {preset['duplex_note']}")
        p = os.path.join(out_dir, "05_Hybrid_MathGrid_and_Lined.pdf")
        pdf.save(p)
        generated.append(p)

        # 6. Cornell Notes (Left & Right)
        pdf = VectorPDF(sw, sh)
        draw_fold_and_cut_guides(pdf, preset)
        for _side, x0, y0, w, h, _, _ in boxes:
            draw_cornell(pdf, x0, y0, w, h, line_step=lined_mm, line_rgb=line_rgb)
        draw_calibration_footer(pdf, preset, f"OmniBook Cornell Notes | {preset['duplex_note']}")
        p = os.path.join(out_dir, "06_Cornell_Notes.pdf")
        pdf.save(p)
        generated.append(p)

        # 7. Bonus Option D: High-Contrast Dark Underlay Guide Sheet ("Shitajiki")
        #    Print ONCE, cut in half along center fold, slip behind blank 80 gsm paper!
        pdf = VectorPDF(sw, sh)
        draw_fold_and_cut_guides(pdf, preset)
        # Draw dashed center cut guide for the underlay sheet
        mid_x = sw / 2.0
        pdf.set_stroke(0.35, 0.35, 0.35, lw_pt=0.50, dash=[4.0, 3.0])
        pdf.line(mid_x, 6.0, mid_x, sh - 6.0)
        for side, x0, y0, w, h, _, _ in boxes:
            if side == "left":
                draw_math_grid(
                    pdf, x0, y0, w, h, step=grid_mm,
                    line_rgb=(0.22, 0.22, 0.22), border_rgb=(0.0, 0.0, 0.0),
                    lw=0.55, major_every=5, major_rgb=(0.0, 0.0, 0.0), major_lw=0.95,
                )
            else:
                draw_lined(pdf, x0, y0, w, h, step=lined_mm, line_rgb=(0.08, 0.08, 0.08), lw=0.70)
        draw_calibration_footer(
            pdf, preset,
            f"UNDERLAY GUIDE SHEET (Print ONCE at 100%, cut in half & slip behind blank 80gsm paper - Left: {int(grid_mm)}mm Grid, Right: {int(lined_mm)}mm Lined)"
        )
        p = os.path.join(out_dir, "07_Underlay_Guide_Sheet_Dark.pdf")
        pdf.save(p)
        generated.append(p)

    return generated


def main():
    parser = argparse.ArgumentParser(description="Generate OmniBook printable paper template PDFs.")
    parser.add_argument("--grid", type=float, default=5.0, help="Math/dot/isometric grid spacing in mm (default: 5.0)")
    parser.add_argument("--lined", type=float, default=7.0, help="College-ruled line spacing in mm (default: 7.0)")
    parser.add_argument("--darkness", type=float, default=0.76, help="Line brightness 0.0 (black) to 0.90 (very faint), default: 0.76")
    args = parser.parse_args()

    files = generate_all(grid_mm=args.grid, lined_mm=args.lined, darkness=args.darkness)
    print(f"Generated {len(files)} vector PDF templates in {OUT_ROOT}")
    for f in files:
        size_kb = os.path.getsize(f) / 1024.0
        print(f"  - {os.path.relpath(f, PROJECT_ROOT)} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
