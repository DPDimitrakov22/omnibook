#!/usr/bin/env python3
"""
OmniBook — Non-Technical Friends & Showcase Presentation PDF Generator
======================================================================
Generates a sleek, zero-jargon 4-slide 16:9 widescreen PDF brochure:
    OmniBook_Showcase.pdf

Designed to be shared directly over WhatsApp, Messenger, Discord, or email
with friends who aren't into CAD or 3D-printing jargon.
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
OUT_PDF = os.path.join(PROJECT_ROOT, "OmniBook_Showcase.pdf")

# Clean Modern Presentation Palette
C_NAVY = "#0F172A"
C_NAVY_MID = "#1E3A5F"
C_SLATE = "#334155"
C_MUTED = "#64748B"
C_TEAL = "#0D9488"
C_TEAL_BG = "#F0FDFA"
C_AMBER = "#D97706"
C_AMBER_BG = "#FFFBEB"
C_BG_LIGHT = "#F8FAFC"
C_BORDER = "#E2E8F0"
C_WHITE = "#FFFFFF"

# 16:9 Widescreen Slide (13.333 x 7.5 inches -> coordinate space 160 x 90)
SLIDE_W, SLIDE_H = 13.333, 7.5


def new_slide(slide_num, total_slides=4, dark_header=False, header_title=""):
    fig = plt.figure(figsize=(SLIDE_W, SLIDE_H), dpi=180, facecolor=C_WHITE)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 160)
    ax.set_ylim(0, 90)
    ax.set_axis_off()

    if dark_header:
        ax.add_patch(patches.Rectangle((0, 78.5), 160, 11.5, facecolor=C_NAVY, edgecolor="none"))
        ax.add_patch(patches.Rectangle((0, 77.7), 160, 0.8, facecolor=C_AMBER, edgecolor="none"))
        ax.text(6.0, 84.3, header_title, fontsize=17, fontweight="bold", color=C_WHITE, va="center")
        ax.text(154.0, 84.3, "OMNIBOOK", fontsize=10, fontweight="bold", color="#94A3B8", va="center", ha="right")

    # Subtle bottom bar
    ax.text(6.0, 2.8, "OmniBook  •  Reusable Modular Notebook System  •  github.com/DPDimitrakov22/omnibook",
            fontsize=8.0, color=C_MUTED, va="center")
    ax.text(154.0, 2.8, f"{slide_num} / {total_slides}",
            fontsize=8.5, fontweight="bold", color=C_NAVY_MID, va="center", ha="right")
    return fig, ax


def draw_card(ax, x, y, w, h, facecolor=C_BG_LIGHT, edgecolor=C_BORDER, lw=1.0, radius=1.8):
    box = patches.FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0,rounding_size={radius}",
        facecolor=facecolor, edgecolor=edgecolor, linewidth=lw
    )
    ax.add_patch(box)


def draw_pill(ax, x, y, text, bg=C_TEAL, fg=C_WHITE, w=None, h=4.6, fontsize=8.5):
    if w is None:
        w = max(14.0, len(text) * 1.15 + 4.5)
    box = patches.FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0,rounding_size=1.4",
        facecolor=bg, edgecolor="none"
    )
    ax.add_patch(box)
    ax.text(x + w / 2.0, y + h / 2.0, text, fontsize=fontsize,
            fontweight="bold", color=fg, ha="center", va="center")


def embed_image(ax, img_path, x, y, w, h, border=True):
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
        draw_card(ax, x, y, w, h, facecolor=C_WHITE, edgecolor=C_BORDER, lw=1.0, radius=1.5)
    ax.imshow(np.asarray(im), extent=[ox + 0.6, ox + dw - 0.6, oy + 0.6, oy + dh - 0.6],
              aspect="auto", zorder=3)


# ---------------------------------------------------------------------------
# SLIDE 1: Hero Cover — What Is OmniBook?
# ---------------------------------------------------------------------------
def build_slide_1(pdf):
    fig, ax = new_slide(1)

    # Top Hero Banner
    ax.add_patch(patches.Rectangle((0, 62.0), 160, 28.0, facecolor=C_NAVY, edgecolor="none"))
    ax.add_patch(patches.Rectangle((0, 61.1), 160, 0.9, facecolor=C_AMBER, edgecolor="none"))

    draw_pill(ax, 6.0, 81.2, "MEET OMNIBOOK", bg=C_TEAL, w=26.0, h=4.4, fontsize=8.8)
    ax.text(6.0, 73.6, "The Last Notebook You'll Ever Need.",
            fontsize=27, fontweight="bold", color=C_WHITE, va="center")
    ax.text(6.0, 66.4,
            "A reusable, 3D-printed hardcover notebook that turns ordinary printer paper into a sleek, customizable notebook — for life.",
            fontsize=11.5, color="#CBD5E1", va="center")

    # Hero Visual: 3-State Folding Showcase
    embed_image(ax, os.path.join(PREV_DIR, "04_Kinematics_3States.png"), 6.0, 23.0, 148.0, 35.5)

    # 3 Simple Plain-English Feature Cards
    cards = [
        ("Uses Ordinary Paper",
         "Just fold regular copy paper in half.\nBlank, lined, or math grid — no\nexpensive branded refills ever again.",
         C_TEAL),
        ("Opens Flat & Folds Back",
         "Lays 100% flat on your desk for\neasy writing, or folds all the way\nback to use one-handed like a clipboard.",
         C_NAVY_MID),
        ("Endless & Reusable",
         "Held together with simple rubber\nbands — no rings, glue, or hole-punch.\nSwap full pages out in seconds!",
         C_AMBER),
    ]
    cx = 6.0
    for title, body, accent in cards:
        draw_card(ax, cx, 6.2, 47.2, 14.5, facecolor=C_BG_LIGHT, edgecolor=C_BORDER, lw=0.9)
        ax.add_patch(patches.Rectangle((cx, 6.2), 1.4, 14.5, facecolor=accent, edgecolor="none"))
        ax.text(cx + 3.4, 17.6, title, fontsize=10.5, fontweight="bold", color=C_NAVY, va="center")
        ax.text(cx + 3.4, 14.8, body, fontsize=8.5, color=C_SLATE, va="top", linespacing=1.35)
        cx += 50.4

    pdf.savefig(fig)
    plt.close(fig)


# ---------------------------------------------------------------------------
# SLIDE 2: Pick Your Size & Paper Style
# ---------------------------------------------------------------------------
def build_slide_2(pdf):
    fig, ax = new_slide(2, dark_header=True, header_title="Pick Your Size, Thickness & Paper Style")

    # Left: Core System Visual
    embed_image(ax, os.path.join(PREV_DIR, "01_Core_Notebook_System.png"), 6.0, 8.0, 92.0, 66.5)

    # Right: Friendly Size Cards
    ax.text(102.0, 72.5, "3 Everyday Sizes", fontsize=13.5, fontweight="bold", color=C_NAVY, va="center")

    sizes = [
        ("Pocket Size (A6)", "Fits in a jacket pocket or small bag.\nCut normal A4 paper in half & fold!", C_AMBER, 57.0),
        ("Everyday Journal (A5)", "The classic daily notebook size.\nJust fold normal A4 printer paper in half!", C_TEAL, 41.5),
        ("Full Desk Size (A4)", "Big notebook for studying or sketching.\nUses folded A3 paper.", C_NAVY_MID, 26.0),
    ]
    for title, desc, col, sy in sizes:
        draw_card(ax, 102.0, sy, 52.0, 13.0, facecolor=C_BG_LIGHT, edgecolor=C_BORDER)
        draw_pill(ax, 104.2, sy + 7.4, title, bg=col, w=28.0, h=3.8, fontsize=8.2)
        ax.text(104.2, sy + 5.8, desc, fontsize=8.5, color=C_SLATE, va="top", linespacing=1.35)

    # Bottom Right: Paper Templates Callout
    draw_card(ax, 102.0, 8.0, 52.0, 15.5, facecolor=C_TEAL_BG, edgecolor=C_TEAL, lw=1.0)
    ax.text(104.2, 20.6, "Not Just Blank Paper!", fontsize=10.5, fontweight="bold", color=C_NAVY, va="center")
    ax.text(104.2, 17.8,
            "Includes free printable PDF templates for:\n"
            "• 5 mm Math Grids & 7 mm Lined Pages\n"
            "• Bullet-Journal Dot Grids & Cornell Notes\n"
            "• Zero-ink dark guide card for blank paper!",
            fontsize=8.4, color=C_SLATE, va="top", linespacing=1.35)

    pdf.savefig(fig)
    plt.close(fig)


# ---------------------------------------------------------------------------
# SLIDE 3: Snap-On Modular Accessories
# ---------------------------------------------------------------------------
def build_slide_3(pdf):
    fig, ax = new_slide(3, dark_header=True, header_title="Snap-On Accessories — Take Only What You Need")

    # Left: Accessories Visual Suite
    embed_image(ax, os.path.join(PREV_DIR, "02_Modular_Accessories_Suite.png"), 6.0, 8.0, 86.0, 66.5)

    # Right: Plain-English Accessory Highlights
    ax.text(96.0, 72.0, "Slide-On Back Cover System", fontsize=13.5, fontweight="bold", color=C_NAVY, va="center")
    ax.text(96.0, 67.2,
            "Hidden flush tracks on the back cover let you snap on\n"
            "accessories — and stay 100% flat when you take them off!",
            fontsize=9.2, color=C_SLATE, va="top", linespacing=1.35)

    addons = [
        ("Clip-On Pencil Case", "Holds 3 pens on the outside of your notebook with a smooth sliding lid."),
        ("Custom Everyday Pen", "Pop the ink tube out of any cheap BIC pen into a sleek custom body."),
        ("Sticky Note & Card Docks", "Carry 3×3\" Post-its, page flags, and up to 6 ID or transit cards."),
        ("Bookmark Ruler & Stencil", "Clip-on 12 cm ruler, flexible layout stencil, and a paper-folding tool."),
        ("Mix & Match Across Sizes", "Every accessory fits A4, A5, and A6 notebooks interchangeably!"),
    ]
    ay = 57.5
    for title, desc in addons:
        draw_card(ax, 96.0, ay - 7.8, 58.0, 8.8, facecolor=C_BG_LIGHT, edgecolor=C_BORDER, lw=0.8, radius=1.2)
        ax.text(98.2, ay - 1.2, "• " + title, fontsize=9.2, fontweight="bold", color=C_NAVY, va="center")
        ax.text(99.8, ay - 3.6, desc, fontsize=8.0, color=C_SLATE, va="top", linespacing=1.28)
        ay -= 10.2

    pdf.savefig(fig)
    plt.close(fig)


# ---------------------------------------------------------------------------
# SLIDE 4: How It Works in 3 Easy Steps + Shareable Link
# ---------------------------------------------------------------------------
def build_slide_4(pdf):
    fig, ax = new_slide(4, dark_header=True, header_title="How It Works — Ready in 3 Simple Steps")

    steps = [
        ("STEP 1", "Pick Your Colors & Print",
         "3D-print the front cover, back cover,\n"
         "a spine (80 to 480 pages), and any\n"
         "snap-on accessories you want.\n\n"
         "Mix & match cover and spine colors\n"
         "to make it completely yours!",
         C_NAVY_MID),
        ("STEP 2", "Fold Ordinary Paper",
         "Grab regular copy paper — or print\n"
         "our included math grids, lined pages,\n"
         "dot grids, or Cornell note templates\n"
         "on any home printer.\n\n"
         "Fold in half and slip under the band!",
         C_TEAL),
        ("STEP 3", "Write, Swap & Reuse",
         "When a section fills up, simply slide\n"
         "the old pages out to archive and pop\n"
         "in fresh paper.\n\n"
         "One durable hardcover that adapts\n"
         "to school, work, and daily life.",
         C_AMBER),
    ]

    sx = 6.0
    for badge, title, body, col in steps:
        draw_card(ax, sx, 30.0, 47.2, 43.0, facecolor=C_BG_LIGHT, edgecolor=C_BORDER, lw=1.0)
        draw_pill(ax, sx + 3.0, 65.5, badge, bg=col, w=15.0, h=4.4, fontsize=8.8)
        ax.text(sx + 3.0, 60.2, title, fontsize=12.0, fontweight="bold", color=C_NAVY, va="center")
        ax.plot([sx + 3.0, sx + 44.2], [56.8, 56.8], color=C_BORDER, lw=0.8)
        ax.text(sx + 3.0, 54.0, body, fontsize=9.2, color=C_SLATE, va="top", linespacing=1.45)
        sx += 50.4

    # Bottom Call-To-Action Card
    draw_card(ax, 6.0, 8.0, 148.0, 18.0, facecolor=C_NAVY, edgecolor="none", radius=2.0)
    ax.text(10.5, 20.4, "100% Free & Open Source — Everything Included",
            fontsize=14.0, fontweight="bold", color=C_WHITE, va="center")
    ax.text(10.5, 14.2,
            "Download all 3D print files, printable math/lined paper templates, and the step-by-step illustrated guide:",
            fontsize=9.5, color="#CBD5E1", va="center")
    draw_pill(ax, 102.0, 12.2, "github.com/DPDimitrakov22/omnibook", bg=C_AMBER, fg=C_WHITE, w=48.0, h=7.5, fontsize=9.8)

    pdf.savefig(fig)
    plt.close(fig)


def main():
    with PdfPages(OUT_PDF) as pdf:
        d = pdf.infodict()
        d["Title"] = "Meet OmniBook — Reusable Modular Notebook Showcase"
        d["Author"] = "OmniBook"
        d["Subject"] = "Visual Overview of the OmniBook Modular Notebook System"

        build_slide_1(pdf)
        build_slide_2(pdf)
        build_slide_3(pdf)
        build_slide_4(pdf)

    size_kb = os.path.getsize(OUT_PDF) / 1024.0
    print(f"Showcase PDF generated: {OUT_PDF} ({size_kb:.1f} KB, 4 slides)")


if __name__ == "__main__":
    main()
