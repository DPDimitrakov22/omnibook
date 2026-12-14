<div align="center">

# OmniBook

### Parametric 3D-Printable Infinite Notebook & Modular Accessory System

[![CAD: FreeCAD 1.1](https://img.shields.io/badge/CAD-FreeCAD_1.1-CB333B?style=for-the-badge&logo=freecad&logoColor=white)](scripts/build_omnibook.py)
[![Print: 100% Support-Free](https://img.shields.io/badge/Supports-None_(Z%3D0)-2EA043?style=for-the-badge)](#recommended-slicer-settings)
[![Audit: 56/56 Watertight](https://img.shields.io/badge/Solids-56%2F56_Watertight-1F6FEB?style=for-the-badge)](build_audit.json)
[![Kinematics: 0.000 mm³ Overlap](https://img.shields.io/badge/Collisions-0.000_mm%C2%B3-8957E5?style=for-the-badge)](build_audit.json)
[![Sizes: A4 · A5 · A6](https://img.shields.io/badge/DIN_Sizes-A4_%C2%B7_A5_%C2%B7_A6-D29922?style=for-the-badge)](#complete-parts-catalog)
[![License: MIT](https://img.shields.io/badge/License-MIT-6E7681?style=for-the-badge)](LICENSE)

[Starter Kit](#start-here-a5-starter-kit) ·
[Visual Gallery](#visual-gallery) ·
[Print Settings](#recommended-slicer-settings) ·
[Paper Templates](#printable-paper-templates) ·
[Assembly](#quick-assembly-guide) ·
[Parts Catalog](#complete-parts-catalog) ·
[Showcase Deck](OmniBook_Showcase.pdf) ·
[PDF Manual](OmniBook_Instructions_Manual.pdf)

<br />

<img src="previews/04_Kinematics_3States.png" alt="OmniBook 3-State Hinge Kinematics: 180° Flat-Lay, 0° Closed Hardcover, 360° Back-to-Back Clipboard" width="100%" />

</div>

---

An original, fully parametric, **100% support-free** 3D-printable refillable notebook ecosystem built in **FreeCAD 1.1 (OpenCASCADE B-Rep)** — inspired by the modular rubber-band + filament-hinge infinite notebook concept.

| Zero Special Hardware | Verified 3-State Hinge | Universal 56 mm OmniRail | 56/56 Audited Solids |
| :--- | :--- | :--- | :--- |
| Uses ordinary folded copy paper (`A3→A4`, `A4→A5`, `A5→A6`), household rubber bands, and `1.75 mm` filament hinge pins. No punching, coils, or glue. | **0.000 mm³ overlap** across 36 kinematic states: opens **180° dead-flat**, closes flush, and folds **360° back-to-back** for clipboard mode. | Flush 45° dovetail tracks stay **100% flat** when bare and slide-swap 14 modular accessories interchangeably across **A4, A5, and A6**. | **112 CAD files** (`.stl` + `.step`), every part pre-oriented on `Z = 0` for support-free FDM printing — including **256×256 mm split-bed A4** parts. |

---

## Start Here: A5 Starter Kit

> [!TIP]
> **First time printing OmniBook?** Start with the **DIN A5 Daily Carry** setup (uses standard folded A4 copy paper and fits any 220×220 mm+ printer). Print just **3 core files** from [`A5_Folded_A4/stl/`](A5_Folded_A4/stl/):
> 1. `01_A5_Front_Cover.stl` — Debossed hardcover front
> 2. `03_A5_Back_Cover_AccessoryRail.stl` — Flush 2-rail OmniRail back *(or `02_A5_Back_Cover_Minimal.stl` for a smooth back)*
> 3. `05_A5_Spine_2Slot_160p.stl` — 2-signature spine (**160 pages**)
>
> Add two `216 mm` lengths of `1.75 mm` filament and two `#62/#64` rubber bands — you're ready to write. For the full illustrated walkthrough, open **[OmniBook_Instructions_Manual.pdf](OmniBook_Instructions_Manual.pdf)**.

---

## Visual Gallery

<table>
  <tr>
    <td align="center" width="50%">
      <a href="previews/01_Core_Notebook_System.png">
        <img src="previews/01_Core_Notebook_System.png" alt="OmniBook Core Notebook System (DIN A5)" width="100%" />
      </a>
      <br />
      <b>Core Notebook System (DIN A5)</b><br />
      <sub>Front cover, OmniRail back, 2- & 6-slot spines, linker bar & living-hinge stencil</sub>
    </td>
    <td align="center" width="50%">
      <a href="previews/02_Modular_Accessories_Suite.png">
        <img src="previews/02_Modular_Accessories_Suite.png" alt="OmniBook Universal Modular Accessories" width="100%" />
      </a>
      <br />
      <b>14 Universal OmniRail Accessories</b><br />
      <sub>Pencil case, custom BIC pen, bowtie keys, sticky dock, card sleeve, ruler & clips</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <a href="previews/03_A4_Sizes_and_SplitBed.png">
        <img src="previews/03_A4_Sizes_and_SplitBed.png" alt="OmniBook Size Family and A4 Split-Bed Option" width="100%" />
      </a>
      <br />
      <b>A4 / A5 / A6 Family & 256 mm Split-Bed A4</b><br />
      <sub>Shared 56 mm OmniRail pitch + puzzle-dovetail 2-piece A4 covers & spines</sub>
    </td>
    <td align="center" width="50%">
      <a href="previews/04_Kinematics_3States.png">
        <img src="previews/04_Kinematics_3States.png" alt="OmniBook 3-State Verified Hinge Kinematics" width="100%" />
      </a>
      <br />
      <b>Verified 3-State Hinge Kinematics</b><br />
      <sub>180° flat-lay writing, flush closed hardcover & 360° clipboard fold</sub>
    </td>
  </tr>
</table>

---

## Recommended Slicer Settings

Every one of the 56 parts is pre-oriented on `Z = 0` with ≤ 45° overhangs — **zero supports required**.

| Setting | Recommendation | Notes |
| :--- | :--- | :--- |
| **Material** | PLA, Matte PLA, or PETG | Use **PETG** for extra durability on `10/11` Bowtie Keys, `16` Stencil, `20` Pen Clip, and `22` Archive Clips. |
| **Nozzle / Layer Height** | `0.4 mm` nozzle / **`0.20 mm`** layers | Use `0.16 mm` for `14/15` Custom BIC Pen for an extra-crisp cap click. |
| **Perimeters / Walls** | `3` walls | Use `2` walls for `16` Living-Hinge Stencil and `19` Bookmark Ruler. |
| **Infill** | `15–20%` Gyroid or Grid | Strong, lightweight hardcover feel. |
| **Supports** | **OFF** | Support-free across all 56 parts. |
| **Brim** | Off *(4–5 mm outer brim for tall parts)* | Recommended only for upright parts: `10/11` Bowtie Keys and `14/15` BIC Pen Barrel & Cap. |

> [!TIP]
> Print covers **outer-face down on a textured PEI sheet** for an authentic matte hardcover book texture.

---

## Non-Printed Hardware Needed

| Item | Specification |
| :--- | :--- |
| **Hinge Pins (×2)** | Straight `1.75 mm` PLA/PETG filament cut ~2 mm shorter than cover height (`305 mm` A4 · `216 mm` A5 · `154 mm` A6). |
| **Binding Rubber Bands** | Household rubber bands (or `1.5–2.0 mm` elastic cord tied in a loop): **A6** `#32/#33` (`60–75 mm`) · **A5** `#62/#64` (`90–110 mm`) · **A4** `#82/#84` (`130–160 mm`). |
| **Copy Paper** | Standard 80 gsm sheets folded in half (`10–20` sheets = `40–80` pages per spine slot) — use blank paper or print our ready-made **[Paper Templates](#printable-paper-templates)**. |
| **Pen Refill *(Optional)*** | Pull the ink tube + brass tip straight out of any standard **BIC Cristal** or **BIC Cristal Fine** and press into `14_Custom_BIC_Pen_Barrel`. |

---

## Printable Paper Templates

Don't want blank pages? [`Paper_Templates/`](Paper_Templates/) includes **21 ready-to-print, black-only (DeviceGray) vector PDFs** engineered specifically for folded OmniBook signatures — with safe outer margins (`8–10 mm`), center binding gutters (`12–15 mm`) clear of the rubber band, and fold tick marks.

| Size Folder | Paper to Load | Included Layouts (7 PDFs per Size) |
| :--- | :--- | :--- |
| [`A5_Print_on_A4/`](Paper_Templates/A5_Print_on_A4/) | Ordinary **A4** (Landscape) | `01` **5 mm Math Grid** · `02` **7 mm Lined** · `03` **5 mm Dot Grid** · `04` **5 mm Isometric** |
| [`A4_Print_on_A3/`](Paper_Templates/A4_Print_on_A3/) | **A3** (Landscape) | `05` **Hybrid** (Left Math Grid / Right Lined) · `06` **Cornell Notes** |
| [`A6_Print_2Up_on_A4/`](Paper_Templates/A6_Print_2Up_on_A4/) | Ordinary **A4** (Portrait, cut once in half) | `07` **Dark Underlay Guide Sheet** *(Zero-ink option — print once, slip behind blank 80 gsm paper)* |

### Step-by-Step Home Printing Settings (Works on Any Printer)

1. **Set Scale to `Actual Size` (`100%`)** — **Never** use *Fit to Page* or *Shrink to Printable Area* (that shrinks a `5 mm` math grid). Measure the tiny `Scale 50mm` bar in the bottom margin of templates `05`–`07` to confirm.
2. **Set Color to `Grayscale / Black Ink Only`** — Uses only black ink/toner for razor-sharp lines.
3. **Inkjet vs. Laser:**
   - **Inkjet:** Choose **Quality = `Normal / Standard`** (not `Draft` and not `Photo/Best`). If flipping manually, wait **30 seconds** before feeding Side 2 so ink doesn't smudge.
   - **Laser:** Choose **Plain Paper** (or **Heavy/Thick** if printing on `100–120 gsm` paper).
4. **Double-Sided Printing:**
   - **Automatic Duplex Printer:** Turn **Print on Both Sides** ON → pick **`Flip on Short Edge`** for **A5/A4** (Landscape), or **`Flip on Long Edge`** for **A6 2-Up** (Portrait).
   - **Single-Sided Printer (Manual Flip):** Print **1 test sheet** first, pencil a tiny `TOP ↑` arrow on the printed side, flip it left-to-right like turning a book page, and put it back in the tray (**printed-side UP** if your printer outputs face-down, or **printed-side DOWN** if it outputs face-up). Print Side 2 on that test sheet and hold it up to a light — if the back is upside-down, rotate 180° next time. *(Bonus: Templates `01`–`04` are 100% symmetrical, so they work even if flipped upside-down!)*
5. **Fold & Load:** For A6, cut once along the dashed horizontal line first. Then stack 10–15 sheets, align the center fold ticks, crease with `21_Paper_Folding_Bone_Tool`, and slide under a spine rubber band.

> [!TIP]
> **Zero-Ink Trick:** Print **1 copy** of `07_Underlay_Guide_Sheet_Dark.pdf` (single-sided at `100%`), cut it down the center dashed line, and slip the dark Grid or Lined card behind blank 80 gsm paper while writing. Full walkthrough & troubleshooting: **[Paper_Templates/PRINTING_GUIDE.md](Paper_Templates/PRINTING_GUIDE.md)**.

To customize grid spacing (`--grid`), line height (`--lined`), or line darkness (`--darkness`), run the zero-dependency generator:

```powershell
python scripts/generate_paper_templates.py --grid 5.0 --lined 7.0 --darkness 0.76
```

---

## Quick Assembly Guide

1. **Hinge the Covers & Spine:** Interleave the Front Cover, Spine, and Back Cover knuckles flat on your desk. Push a straight piece of `1.75 mm` filament through each hinge channel — the outermost `3.5 mm` of the top and bottom spine knuckles are intentionally `0.22 mm` tighter for a self-retaining friction grip. Trim flush or slightly recessed. *(To swap spines later, push the pin out using another strand of filament.)*
2. **Install Binding Bands:** Hook one rubber band per signature slot into the top and bottom keyhole notches on the spine; seat the outer strand flush in the spine's recessed back groove.
3. **Load Folded Paper:** Crease 15–20 sheets cleanly in half with `21_Paper_Folding_Bone_Tool`, open to the centerfold, and slide under the taut inner elastic strand.
4. **Attach OmniRail Accessories:** Press 1 or 2 **Bowtie Rail Keys** (`10` or `11`) into the bottom dovetail track(s) of any accessory (e.g., `12` Pencil Case or `17` Sticky Note Dock), then slide down from the top edge of `03_Back_Cover_AccessoryRail` until it clicks into a detent or seats on the bottom stop.
5. **Tuck the Living-Hinge Stencil:** Slide the left tab of `16_*_Living_Hinge_Stencil` under the spine elastic band or between the back cover and pages so it folds out over any page on demand.

---

## Complete Parts Catalog

> [!IMPORTANT]
> **Printing A4 on a 256×256 mm bed?** Use [`A4_Folded_A3/split_for_256mm_bed/`](A4_Folded_A3/split_for_256mm_bed/) — every cover and 2/3/4-slot spine splits cleanly in the knuckle gap (`220.6 × 171.2 mm` bottom + `220.6 × 143.2 mm` top) with 4 interlocking puzzle-dovetail tabs clear of the 3 OmniRails, locked rigid by the continuous `1.75 mm` hinge pins.

<details open>
<summary><b>Core Notebook Parts — DIN A4, A5 & A6 (10 parts per size)</b></summary>
<br />

| File | Function | A4 Dims (mm) | A5 Dims (mm) | A6 Dims (mm) |
| :--- | :--- | :---: | :---: | :---: |
| `01_*_Front_Cover` | Hardcover w/ debossed frame, closure notches & Phase-B knuckles | `220.6 × 307.0` | `157.6 × 218.0` | `114.6 × 156.0` |
| `02_*_Back_Cover_Minimal` | Sleek flat back w/ recessed band groove & interior anchor cleats | `220.6 × 307.0` | `157.6 × 218.0` | `114.6 × 156.0` |
| `03_*_Back_Cover_AccessoryRail` | Flush OmniRail back (`3` rails on A4, `2` on A5/A6; `56 mm` pitch) | `220.6 × 307.0` | `157.6 × 218.0` | `114.6 × 156.0` |
| `04_*_Spine_1Slot_80p` | 1 signature slot (~20 folded sheets = **80 pages**) | `15.2 × 307.0` | `15.2 × 218.0` | `15.2 × 156.0` |
| `05_*_Spine_2Slot_160p` | 2 signature slots (**160 pages**) — ideal daily carry | `21.2 × 307.0` | `21.2 × 218.0` | `21.2 × 156.0` |
| `06_*_Spine_3Slot_240p` | 3 signature slots (**240 pages**) | `27.2 × 307.0` | `27.2 × 218.0` | `27.2 × 156.0` |
| `07_*_Spine_4Slot_320p_Archive` | 4 signature slots (**320 pages**) | `33.2 × 307.0` | `33.2 × 218.0` | `33.2 × 156.0` |
| `08_*_Spine_6Slot_480p_Archive` | 6 signature slots (**480 pages**) — shelf archive volume | `45.2 × 307.0` | `45.2 × 218.0` | `45.2 × 156.0` |
| `09_*_Spine_Linker_Bar` | Phase-B double hinge coupler — chains ANY two spines infinitely | `14.2 × 306.6` | `14.2 × 217.6` | `14.2 × 155.6` |
| `16_*_Living_Hinge_Stencil` | `0.8 mm` flex-hinge stencil (checkboxes, lines, icons, cm ruler) | `200 × 289 × 0.8` | `138 × 202 × 0.8` | `95 × 140 × 0.8` |

</details>

<details>
<summary><b>Universal Modular Accessories — Fits A4, A5 & A6 (14 parts in <code>Universal_Accessories/</code>)</b></summary>
<br />

| File | Function | Print Orientation | Est. PLA |
| :--- | :--- | :--- | :---: |
| `10_Bowtie_Rail_Key_Short_36mm` | Double-dovetail OmniRail lock key w/ compliant click detent | Upright on end | `0.4 g` |
| `11_Bowtie_Rail_Key_Long_76mm` | Full-length OmniRail lock key (for Pencil Case / Sticky Dock) | Upright on end | `0.9 g` |
| `12_External_Pencil_Case_Body` | External single-rail pencil case (`152 × 44 × 19.5 mm`, holds 3 pens) | Flat bottom down | `23.4 g` |
| `13_External_Pencil_Case_Lid` | 45° bevel sliding lid w/ grip ridges & side friction bumps | Flat underside down | `11.9 g` |
| `14_Custom_BIC_Pen_Barrel` | Hex-grip pen engineered for a **BIC Cristal / Cristal Fine** refill | Upright on tail | `4.2 g` |
| `15_Custom_BIC_Pen_Cap` | Postable hex clip cap w/ 45° printable pocket clip | Upright on closed top | `0.9 g` |
| `17_Sticky_Note_Dock_76x76mm` | Dual-rail tray for `76 × 76 mm` (3×3") Post-its + page-flag slot | Flat bottom down | `23.7 g` |
| `18_Card_and_Receipt_Pocket_CR80` | Dual-rail sleeve for 5–6 ISO CR80 ID/transit/business cards | Upright on bottom | `19.4 g` |
| `19_Clip_On_Bookmark_Ruler_120mm` | `1.2 mm` spring-tongue page clip + `120 mm` graduated ruler | Flat | `2.7 g` |
| `20_Single_Pen_Clip_Rail_Dual` | Ultra-slim single-rail spring C-clamp for 2 pens (`Ø7.5–11.5 mm`) | Upright on end | `6.7 g` |
| `21_Paper_Folding_Bone_Tool` | Ergonomic `132 mm` chamfered bookbinder paper creasing bone | Flat | `11.2 g` |
| `22a/b/c_Archive_Closure_Clip_*` | Snap-on spring C-clamps (`14 / 24 / 36 mm`) w/ recessed label face | Upright on end | `4.4–5.6 g` |

</details>

<details>
<summary><b>Repository Folder Map</b></summary>
<br />

```text
omnibook/
├── A4_Folded_A3/                  # DIN A4 notebook (folded A3 paper, 210 × 297 mm pages)
│   ├── stl/ & step/               # 1-piece covers (220.6 × 307 mm, 3-rail OmniRail), spines 1–6, linker, stencil
│   └── split_for_256mm_bed/       # 2-piece puzzle-dovetail A4 covers & spines (max 220.6 × 171.2 mm)
├── A5_Folded_A4/                  # DIN A5 standard notebook (folded A4 copy paper, 148 × 210 mm pages)
│   └── stl/ & step/               # Covers (157.6 × 218 mm, fits 220×220+ beds), spines 1–6, linker, stencil
├── A6_Pocket_Folded_A5/           # DIN A6 pocket notebook (folded A5 / half-A4 paper, 105 × 148 mm pages)
│   └── stl/ & step/               # Covers (114.6 × 156 mm, fits Prusa MINI / Bambu A1 Mini), spines 1–6, linker, stencil
├── Universal_Accessories/         # 14 cross-compatible accessories (fit A4, A5 & A6)
│   └── stl/ & step/               # Pencil Case + Lid, Custom BIC Pen + Cap, Rail Keys, Sticky Notes, Cards, Clips, Bone Folder
├── Paper_Templates/               # 21 black-only vector PDF templates (A4 on A3, A5 on A4, A6 2-up on A4) + PRINTING_GUIDE.md
├── previews/                      # High-res shaded 3D verification sheets (4 PNGs)
├── scripts/
│   ├── build_omnibook.py          # Master parametric FreeCAD 1.1 CAD generator (also supports US_HALF preset)
│   ├── generate_manual_pdf.py     # 7-page illustrated assembly & printing manual PDF generator
│   ├── generate_paper_templates.py # Zero-dependency parametric vector PDF paper template generator
│   ├── generate_showcase_pdf.py   # 4-slide widescreen non-technical showcase brochure generator
│   └── render_catalog.py          # Multi-angle Z-buffered STL visual preview renderer
├── OmniBook_Showcase.pdf          # 4-slide visual overview brochure (easy to share!)
├── OmniBook_Instructions_Manual.pdf
└── build_audit.json               # Automated B-Rep, watertight mesh & 36-state kinematic collision audit
```

</details>

---

## Parametric Customization (FreeCAD 1.1)

Edit `PAPER_PRESETS` or tolerances at the top of [`scripts/build_omnibook.py`](scripts/build_omnibook.py) (e.g., to add `US_HALF` or tune hinge clearance) and regenerate from the repository root:

```powershell
& "C:\Program Files\FreeCAD 1.1\bin\freecadcmd.exe" -c "import sys; sys.path.insert(0, r'$PWD\scripts'); import build_omnibook; build_omnibook.main(['A4','A5','A6','US_HALF'])"
```

After regenerating, check [`build_audit.json`](build_audit.json) to confirm `0.000 mm³` kinematic overlap and `100%` watertight solids.
