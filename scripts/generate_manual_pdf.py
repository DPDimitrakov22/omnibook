#!/usr/bin/env python3
"""
OmniBook — Illustrated Assembly & Printing Instructions PDF Generator
=====================================================================
Generates a clean, 7-page A4 illustrated instruction manual PDF:
    OmniBook_Instructions_Manual.pdf

Uses matplotlib PdfPages (100% vector text, vector diagrams, and embedded
high-resolution 3D preview renders from previews/).
"""

import os
import textwrap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.backends.backend_pdf import PdfPages
from PIL import Image
import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
PREV_DIR = os.path.join(PROJECT_ROOT, "previews")
OUT_PDF = os.path.join(PROJECT_ROOT, "OmniBook_Instructions_Manual.pdf")

# Color Palette (Clean Industrial Design)
C_NAVY = "#1B365D"
C_SLATE = "#334155"
C_MUTED = "#64748B"
C_TEAL = "#0F766E"
C_AMBER = "#D97706"
C_CORAL = "#C2410C"
C_BG_LIGHT = "#F8FAFC"
C_BG_CARD = "#F1F5F9"
C_BORDER = "#CBD5E1"
C_WHITE = "#FFFFFF"
C_TEAL_LIGHT = "#CCFBF1"
C_AMBER_LIGHT = "#FEF3C7"

A4_W, A4_H = 8.27, 11.69  # Inches (DIN A4 portrait)


def new_page(page_num, total_pages=7, section_title=""):
    fig = plt.figure(figsize=(A4_W, A4_H), dpi=200, facecolor=C_WHITE)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 141.4)  # Exact A4 aspect ratio (100 x 141.4)
    ax.set_axis_off()

    if page_num > 1:
        # Clean running header
        ax.add_patch(patches.Rectangle((0, 134.8), 100, 6.6, facecolor=C_NAVY, edgecolor="none"))
        ax.text(5.0, 138.1, "OMNIBOOK  |  INFINITE NOTEBOOK MANUAL",
                fontsize=8.5, fontweight="bold", color="#94A3B8", va="center")
        ax.text(95.0, 138.1, section_title.upper(),
                fontsize=8.5, fontweight="bold", color=C_WHITE, va="center", ha="right")

    # Running footer
    ax.plot([5, 95], [6.2, 6.2], color=C_BORDER, lw=0.7)
    ax.text(5.0, 3.8, "OmniBook Parametric 3D-Printable Infinite Notebook  •  Support-Free FDM Design",
            fontsize=7.2, color=C_MUTED, va="center")
    ax.text(95.0, 3.8, f"Page {page_num} of {total_pages}",
            fontsize=7.5, fontweight="bold", color=C_NAVY, va="center", ha="right")
    return fig, ax


def draw_card(ax, x, y, w, h, facecolor=C_BG_LIGHT, edgecolor=C_BORDER, lw=0.8, radius=1.2):
    box = patches.FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0,rounding_size={radius}",
        facecolor=facecolor, edgecolor=edgecolor, linewidth=lw
    )
    ax.add_patch(box)


def draw_badge(ax, x, y, text, bg=C_TEAL, fg=C_WHITE, w=None, h=3.4, fontsize=7.5):
    if w is None:
        w = max(8.0, len(text) * 1.15 + 3.0)
    box = patches.FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0,rounding_size=0.9",
        facecolor=bg, edgecolor="none"
    )
    ax.add_patch(box)
    ax.text(x + w / 2.0, y + h / 2.0, text, fontsize=fontsize,
            fontweight="bold", color=fg, ha="center", va="center")


def embed_image(ax, img_path, x, y, w, h, border=True):
    """Embed a PNG image cleanly inside box [x, x+w] x [y, y+h] preserving aspect ratio."""
    im = Image.open(img_path)
    iw, ih = im.size
    aspect_img = iw / float(ih)
    aspect_box = w / float(h)
    if aspect_img > aspect_box:
        dw = w
        dh = w / aspect_img
        ox = x
        oy = y + (h - dh) / 2.0
    else:
        dh = h
        dw = h * aspect_img
        ox = x + (w - dw) / 2.0
        oy = y

    if border:
        draw_card(ax, x, y, w, h, facecolor=C_WHITE, edgecolor=C_BORDER, lw=0.7, radius=0.8)
    ax.imshow(np.asarray(im), extent=[ox + 0.4, ox + dw - 0.4, oy + 0.4, oy + dh - 0.4],
              aspect="auto", zorder=3)


def draw_table(ax, x, y_top, col_widths, headers, rows, row_h=4.2, hdr_h=4.8, fontsize=7.4):
    """Draw a crisp vector table starting at y_top going downward."""
    total_w = sum(col_widths)
    # Header
    ax.add_patch(patches.Rectangle((x, y_top - hdr_h), total_w, hdr_h, facecolor=C_NAVY, edgecolor="none"))
    cx = x
    for w, htext in zip(col_widths, headers):
        ax.text(cx + 1.2, y_top - hdr_h / 2.0, htext, fontsize=fontsize,
                fontweight="bold", color=C_WHITE, va="center")
        cx += w

    # Rows
    cy = y_top - hdr_h
    for r_idx, row in enumerate(rows):
        bg = C_WHITE if r_idx % 2 == 0 else C_BG_LIGHT
        ax.add_patch(patches.Rectangle((x, cy - row_h), total_w, row_h, facecolor=bg, edgecolor="none"))
        ax.plot([x, x + total_w], [cy - row_h, cy - row_h], color=C_BORDER, lw=0.4)
        cx = x
        for c_idx, (w, val) in enumerate(zip(col_widths, row)):
            fw = "bold" if c_idx == 0 else "normal"
            col = C_NAVY if c_idx == 0 else C_SLATE
            ax.text(cx + 1.2, cy - row_h / 2.0, val, fontsize=fontsize - 0.2,
                    fontweight=fw, color=col, va="center")
            cx += w
        cy -= row_h
    # Outer border
    ax.add_patch(patches.Rectangle((x, cy), total_w, y_top - cy, fill=False, edgecolor=C_BORDER, lw=0.7))
    return cy


# ---------------------------------------------------------------------------
# PAGE 1: Cover, Concept & Hardware Checklist
# ---------------------------------------------------------------------------
def build_page_1(pdf):
    fig, ax = new_page(1)

    # Hero Banner
    ax.add_patch(patches.Rectangle((0, 111.0), 100, 30.4, facecolor=C_NAVY, edgecolor="none"))
    ax.add_patch(patches.Rectangle((0, 110.2), 100, 0.8, facecolor=C_AMBER, edgecolor="none"))

    draw_badge(ax, 5.0, 132.0, "3D-PRINTABLE MODULAR NOTEBOOK SYSTEM", bg=C_TEAL, w=46.0, h=3.6, fontsize=7.6)
    ax.text(5.0, 125.2, "OMNIBOOK", fontsize=28, fontweight="bold", color=C_WHITE, va="center")
    ax.text(5.0, 118.2, "Printing, Assembly & Accessory Guide", fontsize=13.5, color="#CBD5E1", va="center")
    ax.text(5.0, 113.5, "DIN A4 (Folded A3)  •  DIN A5 (Folded A4)  •  DIN A6 Pocket (Folded A5)  •  56 mm Universal OmniRail",
            fontsize=8.0, color="#94A3B8", va="center")

    # 4 Key Feature Pills
    pills = [
        ("ZERO SUPPORTS", "All 56 parts print flat\non Z = 0"),
        ("PLAIN PAPER", "Fold standard copy paper\nNo hole-punch needed"),
        ("180° & 360° FOLD", "Lays dead-flat or folds\nback-to-back"),
        ("MODULAR BACK", "Flush 56 mm OmniRail\nfits A4, A5 & A6"),
    ]
    px = 5.0
    for title, desc in pills:
        draw_card(ax, px, 96.5, 21.5, 11.2, facecolor=C_BG_CARD, edgecolor=C_BORDER, lw=0.7)
        ax.text(px + 10.75, 104.7, title, fontsize=7.6, fontweight="bold", color=C_NAVY, ha="center", va="center")
        ax.text(px + 10.75, 100.0, desc, fontsize=6.8, color=C_SLATE, ha="center", va="center", linespacing=1.35)
        px += 22.83

    # Embedded Kinematics Showcase Image
    ax.text(5.0, 93.2, "HOW IT WORKS — VERIFIED 3-STATE HINGE KINEMATICS",
            fontsize=9.5, fontweight="bold", color=C_NAVY)
    embed_image(ax, os.path.join(PREV_DIR, "04_Kinematics_3States.png"), 5.0, 58.0, 90.0, 33.8)

    # What You Need (Non-Printed Hardware)
    ax.text(5.0, 54.0, "WHAT YOU NEED (NON-PRINTED HARDWARE)", fontsize=9.5, fontweight="bold", color=C_NAVY)
    draw_card(ax, 5.0, 31.0, 90.0, 21.6, facecolor=C_BG_LIGHT, edgecolor=C_BORDER)

    hw_items = [
        ("1. Hinge Pins:", "Two straight pieces of standard 1.75 mm PLA/PETG filament cut 2 mm shorter than the cover height (A4: 305 mm, A5: 216 mm, A6: 154 mm)."),
        ("2. Copy Paper:", "Standard 80 gsm copy paper folded in half (15–20 sheets = 60–80 pages per spine slot). Use A3 for A4, A4 for A5, A5 for A6."),
        ("3. Rubber Bands:", "1 household rubber band per spine slot + 1 optional outer closure band (or 1.5–2.0 mm round elastic shock cord tied in a loop)."),
        ("4. Pen Refill (Opt.):", "Pull the ink tube + brass tip out of any standard BIC Cristal / BIC Cristal Fine pen to assemble the custom 3D-printed pen."),
    ]
    hy = 50.0
    for label, text in hw_items:
        ax.text(7.0, hy, label, fontsize=7.6, fontweight="bold", color=C_TEAL, va="top")
        wrapped = textwrap.fill(text, width=78)
        ax.text(23.2, hy, wrapped, fontsize=7.1, color=C_SLATE, va="top", linespacing=1.3)
        hy -= 5.1

    # Rubber Band & Paper Quick Reference Table
    ax.text(5.0, 27.6, "PAPER & RUBBER BAND SIZING CHART", fontsize=9.0, fontweight="bold", color=C_NAVY)
    draw_table(
        ax, 5.0, 26.2,
        [14, 20, 19, 37],
        ["Notebook Size", "Sheet to Fold", "Cover Dims (mm)", "Recommended Rubber Band"],
        [
            ["DIN A4", "DIN A3 (297 × 420)", "220.6 × 307.0", "#82 / #84 (130–160 mm flat) or 2 mm shock cord"],
            ["DIN A5", "DIN A4 (210 × 297)", "157.6 × 218.0", "#62 / #64 (90–110 mm flat) or 1.5–2 mm elastic"],
            ["DIN A6 Pocket", "DIN A5 (148 × 210)", "114.6 × 156.0", "#32 / #33 (60–75 mm flat) or 1.5 mm elastic"],
        ],
        row_h=4.3, hdr_h=4.6, fontsize=7.1
    )

    pdf.savefig(fig)
    plt.close(fig)


# ---------------------------------------------------------------------------
# PAGE 2: Choosing Size & 3D Printing Guide
# ---------------------------------------------------------------------------
def build_page_2(pdf):
    fig, ax = new_page(2, section_title="Choosing Your Size & 3D Printing Guide")

    ax.text(5.0, 130.5, "1. SIZE FAMILY & 256×256 MM SPLIT-BED OPTION FOR A4",
            fontsize=10.0, fontweight="bold", color=C_NAVY)
    embed_image(ax, os.path.join(PREV_DIR, "03_A4_Sizes_and_SplitBed.png"), 5.0, 74.0, 90.0, 55.0)

    # Slicer Settings Card
    ax.text(5.0, 69.8, "2. RECOMMENDED SLICER SETTINGS (100% SUPPORT-FREE)",
            fontsize=10.0, fontweight="bold", color=C_NAVY)
    draw_table(
        ax, 5.0, 68.3,
        [20, 22, 48],
        ["Setting", "Recommended Value", "Why / Pro Tip"],
        [
            ["Supports", "OFF (Disabled)", "Every STL is pre-oriented on Z = 0 with ≤ 45° overhangs."],
            ["Layer Height", "0.20 mm (0.16 mm Pen)", "0.20 mm for covers/spines; 0.16 mm for crisp BIC pen cap."],
            ["Walls / Perimeters", "3 walls (2 for Stencil)", "Gives strong hinge knuckles, spring clips, and rigid covers."],
            ["Infill", "15–20% Gyroid / Grid", "Balanced stiffness without unnecessary weight."],
            ["Material", "PLA / Matte PLA / PETG", "PETG is extra durable for Rail Keys, Stencil, and Clips."],
            ["Brim", "4–5 mm on tall parts", "Use a brim ONLY on Bowtie Keys (10/11) and BIC Pen (14/15)."],
            ["Build Plate", "Textured PEI Sheet", "Covers print outer-face down for a matte book texture!"],
        ],
        row_h=4.5, hdr_h=4.8, fontsize=7.1
    )

    # Printer Bed Compatibility Box
    draw_card(ax, 5.0, 10.0, 90.0, 20.5, facecolor=C_AMBER_LIGHT, edgecolor=C_AMBER, lw=0.9)
    ax.text(7.2, 27.6, "PRINTER BED SIZE COMPATIBILITY", fontsize=8.8, fontweight="bold", color=C_CORAL)
    bed_lines = [
        "•  180 × 180 mm beds (Prusa MINI, Bambu A1 Mini): Print DIN A6 Pocket + ALL Universal Accessories.",
        "•  220 × 220 mm & 256 × 256 mm beds (Bambu A1/P1S/X1C, Prusa MK4, Ender 3): Print DIN A5, DIN A6, ALL",
        "   Accessories, AND DIN A4 using A4_Folded_A3/split_for_256mm_bed/ (max piece is 220.6 × 171.2 mm!).",
        "•  320 × 320 mm+ beds (Voron 350, Prusa XL, Neptune 4 Plus/Max, K2 Plus): Print full 1-piece DIN A4 covers.",
    ]
    by = 23.8
    for line in bed_lines:
        ax.text(7.2, by, line, fontsize=7.5, color=C_SLATE, va="top")
        by -= 3.4

    pdf.savefig(fig)
    plt.close(fig)


# ---------------------------------------------------------------------------
# PAGE 3: Core Notebook Parts & Steps 1-4 Assembly
# ---------------------------------------------------------------------------
def build_page_3(pdf):
    fig, ax = new_page(3, section_title="Core Notebook Assembly (Steps 1 – 4)")

    ax.text(5.0, 130.5, "CORE NOTEBOOK COMPONENTS (EXAMPLE: DIN A5)",
            fontsize=9.8, fontweight="bold", color=C_NAVY)
    embed_image(ax, os.path.join(PREV_DIR, "01_Core_Notebook_System.png"), 5.0, 77.5, 90.0, 51.5)

    # 4 Step-by-Step Illustrated Assembly Cards (2x2 Grid)
    steps = [
        ("STEP 1", "Hinge Covers & Spine",
         "1. Lay Front Cover, Spine, and Back Cover flat on a desk\n"
         "   (outer textured face down) and interleave the knuckles.\n"
         "2. Push a straight piece of 1.75 mm filament through each\n"
         "   hinge bore. The outer 3.5 mm of the top & bottom spine\n"
         "   knuckles are 0.22 mm tighter to grip the pin naturally.\n"
         "3. Cut flush/2 mm recessed so no ends poke out.",
         C_NAVY),
        ("STEP 2", "Hook Binding Rubber Bands",
         "1. Choose a spine size: 1-Slot (80p), 2-Slot (160p),\n"
         "   3-Slot (240p), 4-Slot (320p), or 6-Slot (480p).\n"
         "2. Slip 1 rubber band per slot into the top & bottom\n"
         "   keyhole notches on the spine.\n"
         "3. Seat the outer half of the band into the recessed\n"
         "   groove on the back of the spine so it sits flush.",
         C_TEAL),
        ("STEP 3", "Fold & Load Copy Paper",
         "1. Fold 15–20 sheets of copy paper in half (fold 3–5\n"
         "   sheets at a time and crease crisp with Tool #21).\n"
         "2. Nest the folded sheets together into a neat booklet\n"
         "   (signature) and open it to the centerfold.\n"
         "3. Slide the centerfold straight under the taut inner\n"
         "   rubber band strand. Repeat for each spine slot!",
         C_AMBER),
        ("STEP 4", "Close, Swap & Archive",
         "1. Optional: Wrap a vertical rubber band around the\n"
         "   fore-edge notches to keep the book shut in a bag.\n"
         "2. To swap spines or archive: push the hinge pins out\n"
         "   using another piece of 1.75 mm filament!\n"
         "3. Chain any two spines together using Linker Bar #09\n"
         "   or snap Archive Clips #22 onto shelved spines.",
         C_CORAL),
    ]

    coords = [(5.0, 42.5), (51.5, 42.5), (5.0, 9.5), (51.5, 9.5)]
    for (sx, sy), (badge, title, body, col) in zip(coords, steps):
        draw_card(ax, sx, sy, 43.5, 30.8, facecolor=C_BG_LIGHT, edgecolor=C_BORDER, lw=0.8)
        draw_badge(ax, sx + 2.0, sy + 25.4, badge, bg=col, w=11.0, h=3.4, fontsize=7.4)
        ax.text(sx + 14.4, sy + 27.1, title, fontsize=7.9, fontweight="bold", color=C_NAVY, va="center")
        ax.plot([sx + 2.0, sx + 41.5], [sy + 23.6, sy + 23.6], color=C_BORDER, lw=0.5)
        ax.text(sx + 2.2, sy + 22.0, body, fontsize=7.0, color=C_SLATE, va="top", linespacing=1.42)

    pdf.savefig(fig)
    plt.close(fig)


# ---------------------------------------------------------------------------
# PAGE 4: OmniRail Cross-Section Diagram & Steps 5-7
# ---------------------------------------------------------------------------
def build_page_4(pdf):
    fig, ax = new_page(4, section_title="OmniRail Accessories, Custom Pen & A4 Split")

    # Vector Cross-Section Diagram of the Flush OmniRail + Bowtie Rail Key!
    ax.text(5.0, 130.5, "HOW THE FLUSH 56 MM OMNIRAIL SYSTEM LOCKS ACCESSORIES",
            fontsize=9.8, fontweight="bold", color=C_NAVY)
    draw_card(ax, 5.0, 94.0, 90.0, 35.0, facecolor=C_WHITE, edgecolor=C_BORDER, lw=0.9)

    # Left half of diagram: Cross-section schematic
    # Back Cover (bottom, gray-navy)
    ax.add_patch(patches.Polygon(
        [(9, 98), (47, 98), (47, 108), (34, 108), (36.5, 102.5), (19.5, 102.5), (22, 108), (9, 108)],
        facecolor="#CBD5E1", edgecolor=C_NAVY, lw=1.2
    ))
    ax.text(10.5, 100.0, "Accessory Back Cover (3.2 mm)", fontsize=6.8, fontweight="bold", color=C_NAVY)

    # Accessory Base (top, teal-light)
    ax.add_patch(patches.Polygon(
        [(9, 111.5), (22, 111.5), (19.5, 117.0), (36.5, 117.0), (34, 111.5), (47, 111.5), (47, 122), (9, 122)],
        facecolor=C_TEAL_LIGHT, edgecolor=C_TEAL, lw=1.2
    ))
    ax.text(10.5, 119.3, "Any OmniRail Accessory Base", fontsize=6.8, fontweight="bold", color=C_TEAL)

    # Bowtie Rail Key (center, amber)
    ax.add_patch(patches.Polygon(
        [(20.8, 103.3), (35.2, 103.3), (32.8, 109.75), (35.2, 116.2), (20.8, 116.2), (23.2, 109.75)],
        facecolor=C_AMBER, edgecolor="#92400E", lw=1.2
    ))
    ax.text(28.0, 109.75, "BOWTIE\nKEY", fontsize=6.2, fontweight="bold", color=C_WHITE, ha="center", va="center")

    # Callout arrows on right half of diagram
    ax.annotate("45° Dovetail Walls\n(100% Support-Free!)", xy=(35.5, 105.0), xytext=(51.0, 101.0),
                arrowprops=dict(arrowstyle="->", color=C_NAVY, lw=1.0),
                fontsize=7.3, fontweight="bold", color=C_NAVY, va="center")
    ax.annotate("Flush Flat Outer Face\n(Zero bump when bare!)", xy=(47.0, 108.0), xytext=(51.0, 109.5),
                arrowprops=dict(arrowstyle="->", color=C_TEAL, lw=1.0),
                fontsize=7.3, fontweight="bold", color=C_TEAL, va="center")
    ax.annotate("Press Key into Accessory,\nthen slide down from TOP\nof Back Cover until click!",
                xy=(35.2, 115.0), xytext=(51.0, 119.5),
                arrowprops=dict(arrowstyle="->", color=C_CORAL, lw=1.0),
                fontsize=7.3, fontweight="bold", color=C_CORAL, va="center")

    # Steps 5, 6, 7 Cards
    s567 = [
        ("STEP 5", "Mounting Any OmniRail Accessory (Pencil Case, Sticky Notes, Cards, Pen Clip)",
         "1. Print 2–4 Bowtie Rail Keys (#10 Short 36 mm or #11 Long 76 mm) standing UPRIGHT on end with a 4 mm brim.\n"
         "2. Slide 1 Bowtie Key into the bottom dovetail slot of a single-rail accessory (#12 Pencil Case or #20 Dual Pen Clip),\n"
         "   or 2 Bowtie Keys into a dual-rail accessory (#17 Sticky Note Dock or #18 Card & Receipt Pocket).\n"
         "3. Align the protruding half of the Bowtie Key(s) with the open TOP entry of the Accessory Back Cover (#03) and slide\n"
         "   the accessory straight down until it clicks into a height detent or rests firmly against the solid bottom stop.\n"
         "   • On A4 (3 rails), you can mount a dual-rail accessory AND the single-rail Pencil Case side-by-side!",
         C_TEAL, 63.5, 27.5),
        ("STEP 6", "Assembling the Custom BIC Cristal Pen (#14 Barrel + #15 Cap)",
         "1. Print #14_Custom_BIC_Pen_Barrel (upright on tail) and #15_Custom_BIC_Pen_Cap (upright on closed top) at 0.16 mm\n"
         "   layer height with a 4–5 mm outer brim and zero supports.\n"
         "2. Take any standard BIC Cristal or BIC Cristal Fine ballpoint pen and pull the brass tip + plastic collar + ink tube\n"
         "   straight out of the clear plastic body (use pliers gently on the plastic collar if tight).\n"
         "3. Drop the ink tube into the nose of #14 Barrel and press the collar firmly until it seats flush. Click #15 Cap onto\n"
         "   the front snap ring (or post it on the tail while writing!).",
         C_NAVY, 36.0, 25.0),
        ("STEP 7", "Assembling the A4 2-Piece Split Version (for 256×256 mm Printers)",
         "1. Print the matching _BottomHalf and _TopHalf pair from A4_Folded_A3/split_for_256mm_bed/stl/.\n"
         "2. Lay both halves flat on a smooth table and press the 4 interlocking puzzle-dovetail tabs cleanly together.\n"
         "   (Optional: add a tiny drop of CA superglue in the seam for a permanent 1-piece feel.)\n"
         "3. Push the full-length 305 mm piece of 1.75 mm filament straight through ALL hinge knuckles — the continuous\n"
         "   filament pin bridges the seam and locks both halves into one rigid unit.",
         C_AMBER, 9.5, 24.0),
    ]

    for badge, title, body, col, sy, sh in s567:
        draw_card(ax, 5.0, sy, 90.0, sh, facecolor=C_BG_LIGHT, edgecolor=C_BORDER, lw=0.8)
        draw_badge(ax, 7.0, sy + sh - 5.2, badge, bg=col, w=12.5, h=3.4, fontsize=7.6)
        ax.text(21.2, sy + sh - 3.5, title, fontsize=8.4, fontweight="bold", color=C_NAVY, va="center")
        ax.plot([7.0, 93.0], [sy + sh - 6.8, sy + sh - 6.8], color=C_BORDER, lw=0.5)
        ax.text(7.2, sy + sh - 8.2, body, fontsize=7.3, color=C_SLATE, va="top", linespacing=1.42)

    pdf.savefig(fig)
    plt.close(fig)


# ---------------------------------------------------------------------------
# PAGE 5: Complete Visual Accessory Catalog
# ---------------------------------------------------------------------------
def build_page_5(pdf):
    fig, ax = new_page(5, section_title="Complete Modular Accessory Catalog")

    ax.text(5.0, 130.5, "ALL UNIVERSAL MODULAR ACCESSORIES (CROSS-COMPATIBLE A4 / A5 / A6)",
            fontsize=9.5, fontweight="bold", color=C_NAVY)
    embed_image(ax, os.path.join(PREV_DIR, "02_Modular_Accessories_Suite.png"), 5.0, 62.5, 90.0, 66.5)

    draw_table(
        ax, 5.0, 60.0,
        [22, 13, 55],
        ["Accessory Part", "Mount", "What It Does & How to Use It"],
        [
            ["10/11 Bowtie Rail Keys", "OmniRail Lock", "Double-dovetail keys w/ snap detent; lock rail accessories onto Back #03."],
            ["12/13 External Pencil Case", "1× OmniRail", "Holds 2–3 pens on the outside back; smooth 45° sliding lid; sits flat on desk."],
            ["14/15 Custom BIC Pen", "Fits Case/Clip", "Hexagonal grip barrel + postable clip cap for a BIC Cristal Fine refill."],
            ["16 Living-Hinge Stencil", "Tucks in Spine", "0.8 mm flex stencil (A4/A5/A6): checkboxes, ruled lines, icons & cm ruler."],
            ["17 Sticky Note Dock", "2× OmniRail", "Holds a 76 × 76 mm (3×3\") Post-it pad + page-flag slot w/ thumb cutouts."],
            ["18 Card & Receipt Sleeve", "2× OmniRail", "Hard-shell pocket for 5–6 ISO CR80 ID/transit/business cards & receipts."],
            ["19 Bookmark & Ruler", "Clips to Page", "1.2 mm spring-tongue page marker w/ top tab + 120 mm graduated ruler."],
            ["20 Dual Pen Clip Rail", "1× OmniRail", "Ultra-slim twin C-clamps gripping Ø7.5–11.5 mm pens on the back cover."],
            ["21 Paper Folding Bone", "Desk Tool", "Chamfered bookbinder's creasing tool for razor-flat folded signatures."],
            ["22a/b/c Archive Clips", "Fore-Edge", "Spring C-clamps (14 / 24 / 36 mm) w/ label face for shelving filled spines."],
        ],
        row_h=4.6, hdr_h=4.8, fontsize=6.9
    )

    pdf.savefig(fig)
    plt.close(fig)


# ---------------------------------------------------------------------------
# PAGE 6: Troubleshooting, Pro Tips & Parametric Customization
# ---------------------------------------------------------------------------
def build_page_6(pdf):
    fig, ax = new_page(6, section_title="Troubleshooting, Pro Tips & Customization")

    ax.text(5.0, 130.5, "1. QUICK TROUBLESHOOTING & FIT TUNING", fontsize=9.8, fontweight="bold", color=C_NAVY)
    draw_table(
        ax, 5.0, 128.8,
        [24, 30, 36],
        ["Symptom", "Likely Cause", "Quick 30-Second Fix"],
        [
            ["Filament pin is tight\nin hinge bore", "Slight over-extrusion or\nelephant's foot on Z = 0", "Twist a 2.0 mm drill bit by hand through the bore, or\nuse straight (unbent) filament with a beveled tip."],
            ["Bowtie Key feels too\ntight or too loose", "Printer flow / horizontal\nexpansion variance", "Adjust X-Y Contour Compensation by ±0.05 mm ONLY\non the tiny Bowtie Key (prints in 2 minutes!)."],
            ["Pencil Case lid slides\ntoo stiffly", "Slight seam blob on the\n45° sliding groove", "Slide the lid back and forth 5–6 times to burnish\nthe 45° bevels, or lightly sand the lid side edges."],
            ["BIC refill collar won't\nseat fully", "Minor bore shrinkage at\n0.20 mm layer height", "Re-print barrel at 0.16 mm or gently ream the top\n6 mm nose socket with a 4.2 mm drill bit."],
            ["Living-hinge stencil\nfeels stiff", "Printed with > 0.8 mm\ntotal thickness", "Verify 0.20 mm layer height (exact 4 layers = 0.8 mm)\nand flex gently back and forth 3 times after printing."],
        ],
        row_h=9.0, hdr_h=4.8, fontsize=7.3
    )

    # Pro Tips Card
    ax.text(5.0, 74.0, "2. PRO TIPS FOR THE BEST RESULTS", fontsize=9.8, fontweight="bold", color=C_NAVY)
    draw_card(ax, 5.0, 44.5, 90.0, 28.0, facecolor=C_TEAL_LIGHT, edgecolor=C_TEAL, lw=0.8)
    tips = [
        ("Two-Tone Designer Look:", "Print the Front & Back Covers in matte charcoal/navy PLA and the Spine, Bowtie Keys, and Pencil Case Lid in a contrasting accent color (amber, teal, or terracotta)."),
        ("Crisp Bookbinding Folds:", "Instead of folding 20 sheets all at once (which makes inner pages creep out), fold 4–5 sheets at a time using Tool #21, then nest them together!"),
        ("Long-Life Binding Bands:", "If ordinary office rubber bands dry out after a year, tie a loop of 1.5 mm or 2.0 mm braided elastic shock cord (bungee cord) — it lasts for decades and comes in great colors!"),
        ("Instant Multi-Subject Book:", "Use a 3-Slot Spine with 3 separate 15-sheet booklets: Slot 1 = Daily Tasks, Slot 2 = Class/Project Notes, Slot 3 = Sketches. Swap any subject independently!"),
    ]
    ty = 70.2
    for hdr, txt in tips:
        ax.text(7.0, ty, "• " + hdr, fontsize=7.4, fontweight="bold", color=C_NAVY, va="top")
        wrapped = textwrap.fill(txt, width=68)
        ax.text(29.5, ty, wrapped, fontsize=7.0, color=C_SLATE, va="top", linespacing=1.35)
        ty -= 6.5

    # Parametric Customization Card
    ax.text(5.0, 39.5, "3. PARAMETRIC CUSTOMIZATION (FREECAD 1.1)", fontsize=9.8, fontweight="bold", color=C_NAVY)
    draw_card(ax, 5.0, 10.5, 90.0, 27.5, facecolor=C_BG_CARD, edgecolor=C_BORDER, lw=0.8)
    ax.text(7.2, 35.2, "Need US Half Letter, custom margins, or looser/tighter clearances?",
            fontsize=8.2, fontweight="bold", color=C_NAVY)
    ax.text(7.2, 31.2,
            "Every part in this system is generated from a single clean Python script: scripts/build_omnibook.py.\n"
            "You can edit PAPER_PRESETS, PIN_BORE_R, KEY_WAIST, or SPINE_SLOT_COUNTS at the top of the file\n"
            "and regenerate all STL + STEP files automatically with FreeCAD 1.1:",
            fontsize=7.4, color=C_SLATE, va="top", linespacing=1.45)
    # Code box
    draw_card(ax, 7.2, 13.0, 85.6, 8.8, facecolor="#0F172A", edgecolor="none", radius=0.8)
    ax.text(9.0, 17.4,
            '& "C:\\Program Files\\FreeCAD 1.1\\bin\\freecadcmd.exe" -c `\n'
            '  "import sys; sys.path.insert(0, r\'$PWD\\scripts\');\n'
            '   import build_omnibook; build_omnibook.main([\'A4\',\'A5\',\'A6\',\'US_HALF\'])"',
            fontsize=6.5, family="monospace", color="#E2E8F0", va="center", linespacing=1.4)

    pdf.savefig(fig)
    plt.close(fig)


# ---------------------------------------------------------------------------
# PAGE 7: Printable Paper Templates & Foolproof Home Printing Guide
# ---------------------------------------------------------------------------
def build_page_7(pdf):
    fig, ax = new_page(7, section_title="Printable Paper Templates & Home Printing Guide")

    # 1. Template Pack Overview Table
    ax.text(5.0, 130.5, "1. READY-TO-PRINT VECTOR PAPER TEMPLATES (Paper_Templates/)",
            fontsize=9.6, fontweight="bold", color=C_NAVY)
    ax.text(5.0, 127.6,
            "All 21 PDFs are pure black-only (DeviceGray) vector files with safe 8–10 mm outer margins, 12–15 mm binding gutters, and center fold ticks.",
            fontsize=7.0, color=C_SLATE)

    draw_table(
        ax, 5.0, 125.6,
        [24, 21, 45],
        ["Size Folder", "Paper to Load", "7 Layouts Included in Every Size Folder"],
        [
            ["A5_Print_on_A4/", "A4 (Landscape)", "01 Math Grid 5 mm  •  02 Lined 7 mm  •  03 Dot Grid 5 mm (all flip-proof)"],
            ["A4_Print_on_A3/", "A3 (Landscape)", "04 Isometric 5 mm  •  05 Hybrid (Left Grid / Right Lined)  •  06 Cornell"],
            ["A6_Print_2Up_on_A4/", "A4 (Portrait, cut 1×)", "07 Dark Underlay Guide Sheet (Zero-Ink: print once, slip behind blank paper)"],
        ],
        row_h=4.6, hdr_h=4.8, fontsize=6.9
    )

    # 2. The 3 Golden Print Settings + Inkjet vs Laser
    ax.text(5.0, 102.8, "2. THE 3 GOLDEN PRINT SETTINGS (DO NOT SKIP!)",
            fontsize=9.6, fontweight="bold", color=C_NAVY)
    draw_card(ax, 5.0, 74.0, 90.0, 27.4, facecolor=C_AMBER_LIGHT, edgecolor=C_AMBER, lw=0.9)

    golden = [
        ("1. Scale = Actual Size (100%):",
         "NEVER pick 'Fit to Page' or 'Shrink to Printable Area' (that shrinks a 5 mm math grid to ~4.7 mm). Check the tiny 'Scale 50mm' bar on templates 05–07 with a ruler!"),
        ("2. Color = Black & White / Grayscale:",
         "Select Grayscale / Black Ink Only in your print dialog so color printers never waste color ink and lines print razor-sharp."),
        ("3. Orientation & Printer Type:",
         "A5/A4 PDFs are Landscape; A6 2-Up is Portrait. Inkjet: Quality = Normal (not Draft/Photo), wait 30 sec before manual flip. Laser: Plain Paper (or Heavy for 100+ gsm)."),
        ("4. Paper Weight & Folding:",
         "Standard 80 gsm copy paper works great (90–100 gsm reduces bleed-through with gel/fountain pens). For A6, cut the dashed horizontal center line first, then fold along ticks."),
    ]
    gy = 99.6
    for lbl, txt in golden:
        ax.text(7.0, gy, lbl, fontsize=7.3, fontweight="bold", color=C_CORAL, va="top")
        wrapped = textwrap.fill(txt, width=70)
        ax.text(33.8, gy, wrapped, fontsize=6.9, color=C_SLATE, va="top", linespacing=1.32)
        gy -= 6.5

    # 3. Double-Sided Printing: Auto Duplex vs Single-Sided Manual Flip (2 Side-by-Side Cards)
    ax.text(5.0, 70.0, "3. DOUBLE-SIDED PRINTING (AUTOMATIC OR SINGLE-SIDED PRINTERS)",
            fontsize=9.6, fontweight="bold", color=C_NAVY)

    # Left Card: Automatic Duplex
    draw_card(ax, 5.0, 35.0, 43.5, 33.4, facecolor=C_BG_LIGHT, edgecolor=C_BORDER, lw=0.8)
    draw_badge(ax, 7.0, 63.0, "AUTO DUPLEX", bg=C_NAVY, w=17.0, h=3.4, fontsize=7.2)
    ax.text(25.2, 64.7, "Automatic 2-Sided", fontsize=8.0, fontweight="bold", color=C_NAVY, va="center")
    ax.plot([7.0, 46.5], [61.2, 61.2], color=C_BORDER, lw=0.5)
    duplex_txt = (
        "Turn 'Print on Both Sides' ON, then pick:\n\n"
        "• A5 on A4 (Landscape):\n"
        "   -> Flip on SHORT Edge\n\n"
        "• A4 on A3 (Landscape):\n"
        "   -> Flip on SHORT Edge\n\n"
        "• A6 2-Up on A4 (Portrait):\n"
        "   -> Flip on LONG Edge\n\n"
        "Tip: Always print 1 test sheet & fold it\n"
        "before printing a full 15-sheet stack!"
    )
    ax.text(7.2, 59.5, duplex_txt, fontsize=7.0, color=C_SLATE, va="top", linespacing=1.35)

    # Right Card: Single-Sided Manual Flip
    draw_card(ax, 51.5, 35.0, 43.5, 33.4, facecolor=C_BG_LIGHT, edgecolor=C_BORDER, lw=0.8)
    draw_badge(ax, 53.5, 63.0, "SINGLE-SIDED", bg=C_TEAL, w=17.5, h=3.4, fontsize=7.2)
    ax.text(72.2, 64.7, "Manual Flip Test", fontsize=8.0, fontweight="bold", color=C_NAVY, va="center")
    ax.plot([53.5, 93.0], [61.2, 61.2], color=C_BORDER, lw=0.5)
    manual_txt = (
        "Do this 30-second test with 1 sheet first:\n"
        "1. Print 1 copy (Side 1). Draw a pencil 'TOP ^'\n"
        "   arrow on the printed face.\n"
        "2. Flip it left-to-right like turning a book\n"
        "   page & reload into the paper tray:\n"
        "   • Output tray Face-DOWN -> reload Face-UP.\n"
        "   • Output tray Face-UP -> reload Face-DOWN.\n"
        "3. Print Side 2 & hold to a light. If upside-\n"
        "   down, rotate 180 deg next time!\n\n"
        "Shortcut: Templates 01–04 are 100%\n"
        "symmetrical — they work either way!"
    )
    ax.text(53.7, 59.5, manual_txt, fontsize=6.85, color=C_SLATE, va="top", linespacing=1.33)

    # 4. Zero-Ink Underlay Card & Custom Generator
    draw_card(ax, 5.0, 9.5, 90.0, 22.8, facecolor=C_TEAL_LIGHT, edgecolor=C_TEAL, lw=0.8)
    draw_badge(ax, 7.0, 27.4, "ZERO-INK OPTION", bg=C_TEAL, w=20.0, h=3.3, fontsize=7.2)
    ax.text(28.5, 29.0, "Underlay Guide Sheet (07_Underlay_Guide_Sheet_Dark.pdf) & Customizer",
            fontsize=8.0, fontweight="bold", color=C_NAVY, va="center")
    ax.text(7.2, 25.4,
            "• Print JUST 1 SHEET of 07_Underlay_Guide_Sheet_Dark.pdf (single-sided at 100%), cut it in half along the center dashed line,\n"
            "  and slip the dark 5 mm Grid or 7 mm Lined card behind blank 80 gsm copy paper — lines show clearly through with zero ink per page!\n"
            "• Want custom grid spacing (e.g. 4 mm) or darker lines? Run the zero-dependency Python generator from the repo root:",
            fontsize=6.9, color=C_SLATE, va="top", linespacing=1.38)
    draw_card(ax, 7.2, 11.2, 85.6, 5.2, facecolor="#0F172A", edgecolor="none", radius=0.7)
    ax.text(9.0, 13.8,
            "python scripts/generate_paper_templates.py --grid 5.0 --lined 7.0 --darkness 0.76",
            fontsize=7.2, family="monospace", color="#E2E8F0", va="center")

    pdf.savefig(fig)
    plt.close(fig)


def main():
    with PdfPages(OUT_PDF) as pdf:
        d = pdf.infodict()
        d["Title"] = "OmniBook — 3D-Printable Infinite Notebook Printing & Assembly Manual"
        d["Author"] = "OmniBook Parametric CAD System"
        d["Subject"] = "3D Printing, Assembly, Modular Accessories & Printable Paper Guide (A4, A5, A6)"

        build_page_1(pdf)
        build_page_2(pdf)
        build_page_3(pdf)
        build_page_4(pdf)
        build_page_5(pdf)
        build_page_6(pdf)
        build_page_7(pdf)

    size_kb = os.path.getsize(OUT_PDF) / 1024.0
    print(f"PDF generated successfully: {OUT_PDF} ({size_kb:.1f} KB, 7 pages)")


if __name__ == "__main__":
    main()
