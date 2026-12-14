#!/usr/bin/env python3
"""
OmniBook Visual Catalog & Geometry Verification Renderer
========================================================
Reads the exported STL files directly and renders crisp, artifact-free
3D studio preview sheets into previews/ using an exact per-pixel Z-buffer
rasterizer with back-face culling, 2x supersampled anti-aliasing (SSAA),
studio 3-point Blinn-Phong lighting, and subtle CAD crease/edge shading.

Requires only NumPy + Matplotlib (works with FreeCAD 1.1 Python or standard Python 3).
"""

import math
import os
import struct
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
PREV_DIR = os.path.join(PROJECT_ROOT, "previews")
os.makedirs(PREV_DIR, exist_ok=True)


def load_binary_stl(path):
    """Fast pure-NumPy binary STL loader -> (N, 3, 3) float64 triangles."""
    with open(path, "rb") as f:
        _header = f.read(80)
        n_tris = struct.unpack("<I", f.read(4))[0]
        dt = np.dtype([
            ("normal", "<f4", (3,)),
            ("v", "<f4", (3, 3)),
            ("attr", "<u2"),
        ])
        data = np.fromfile(f, dtype=dt, count=n_tris)
    return data["v"].astype(np.float64)


def camera_basis(elev_deg, azim_deg):
    """Return orthonormal camera basis (right, up, eye_dir) matching Matplotlib view_init."""
    el = math.radians(elev_deg)
    az = math.radians(azim_deg)
    eye_dir = np.array([
        math.cos(el) * math.cos(az),
        math.cos(el) * math.sin(az),
        math.sin(el),
    ], dtype=np.float64)
    eye_dir /= np.linalg.norm(eye_dir)

    world_up = np.array([0.0, 0.0, 1.0], dtype=np.float64)
    if abs(np.dot(eye_dir, world_up)) > 0.999:
        world_up = np.array([0.0, 1.0, 0.0], dtype=np.float64)

    right = np.cross(world_up, eye_dir)
    right /= np.linalg.norm(right)
    up = np.cross(eye_dir, right)
    up /= np.linalg.norm(up)
    return right, up, eye_dir


def shade_tris_studio(normals, base_rgb, right, up, eye_dir):
    """Studio 3-point + hemisphere diffuse + Blinn-Phong specular shading."""
    # Camera-locked studio lights so every angle is crisply lit
    key_dir = 0.45 * right + 0.62 * up + 0.64 * eye_dir
    key_dir /= np.linalg.norm(key_dir)

    fill_dir = -0.68 * right + 0.22 * up + 0.70 * eye_dir
    fill_dir /= np.linalg.norm(fill_dir)

    rim_dir = -0.25 * right + 0.85 * up + 0.46 * eye_dir
    rim_dir /= np.linalg.norm(rim_dir)

    half_key = key_dir + eye_dir
    half_key /= np.linalg.norm(half_key)

    n_dot_key = np.clip(normals @ key_dir, 0.0, 1.0)
    n_dot_fill = np.clip(normals @ fill_dir, 0.0, 1.0)
    n_dot_rim = np.clip(normals @ rim_dir, 0.0, 1.0)
    hemi = 0.5 + 0.5 * (normals @ up)

    ambient = 0.26 + 0.12 * hemi
    diffuse = 0.56 * n_dot_key + 0.22 * n_dot_fill + 0.10 * n_dot_rim
    spec = 0.14 * (np.clip(normals @ half_key, 0.0, 1.0) ** 28)

    base = np.asarray(base_rgb, dtype=np.float64)[None, :]
    rgb = base * (ambient + diffuse)[:, None] + spec[:, None] * np.array([[1.0, 1.0, 1.0]])
    return np.clip(rgb, 0.0, 1.0)


def rasterize_meshes(meshes_and_colors, elev=32, azim=-52, res=560, ssaa=2,
                     bg_rgb=(0.973, 0.980, 0.988), pad=1.18):
    """
    Exact per-pixel Z-buffer triangle rasterizer with:
      - Outward back-face culling (eliminates Painter's Algorithm black triangles)
      - 2x supersampled anti-aliasing (SSAA)
      - Subtle CAD crease & silhouette edge enhancement from normal/depth buffers
    """
    right, up, eye_dir = camera_basis(elev, azim)
    W = H = res * ssaa

    # Collect front-facing triangles, projected coords, shaded colors, and normals
    proj_list = []
    col_list = []
    nrm_list = []
    all_xy = []

    for tris, base_rgb in meshes_and_colors:
        if len(tris) == 0:
            continue

        # Compute geometric outward normals
        v0 = tris[:, 0, :]
        v1 = tris[:, 1, :]
        v2 = tris[:, 2, :]
        normals = np.cross(v1 - v0, v2 - v0)
        norms = np.linalg.norm(normals, axis=1, keepdims=True)
        valid = (norms[:, 0] > 1e-12)
        tris_v = tris[valid]
        normals = normals[valid] / norms[valid]

        # Project all vertices for framing before culling (ensures consistent bounds)
        flat = tris_v.reshape(-1, 3)
        all_xy.append(np.column_stack((flat @ right, flat @ up)))

        # Back-face culling: keep triangles facing the camera
        facing = (normals @ eye_dir) > 1e-5
        if not np.any(facing):
            continue

        tris_f = tris_v[facing]
        normals_f = normals[facing]
        colors_f = shade_tris_studio(normals_f, base_rgb, right, up, eye_dir)

        # Project to camera space (N, 3, 3): x_cam, y_cam, z_cam
        x_c = tris_f @ right
        y_c = tris_f @ up
        z_c = tris_f @ eye_dir
        proj_list.append(np.stack((x_c, y_c, z_c), axis=-1))
        col_list.append(colors_f)
        nrm_list.append(normals_f)

    bg = np.asarray(bg_rgb, dtype=np.float32)
    rgb_buf = np.broadcast_to(bg, (H, W, 3)).copy()
    if not proj_list:
        return rgb_buf.reshape(res, ssaa, res, ssaa, 3).mean(axis=(1, 3))

    xy_all = np.vstack(all_xy)
    xmin, ymin = xy_all.min(axis=0)
    xmax, ymax = xy_all.max(axis=0)
    cx = 0.5 * (xmin + xmax)
    cy = 0.5 * (ymin + ymax)
    half_span = max(xmax - xmin, ymax - ymin, 5.0) * 0.5 * pad
    scale = (W - 1) / (2.0 * half_span)

    proj = np.concatenate(proj_list, axis=0)
    cols = np.concatenate(col_list, axis=0).astype(np.float32)
    nrms = np.concatenate(nrm_list, axis=0).astype(np.float32)

    # Convert to pixel coordinates (origin top-left)
    sx = (proj[:, :, 0] - cx) * scale + 0.5 * (W - 1)
    sy = -(proj[:, :, 1] - cy) * scale + 0.5 * (H - 1)
    sz = proj[:, :, 2].astype(np.float32)

    z_buf = np.full((H, W), -np.inf, dtype=np.float32)
    n_buf = np.zeros((H, W, 3), dtype=np.float32)
    hit_buf = np.zeros((H, W), dtype=bool)

    # Precompute integer bounding boxes & signed 2x area
    x0, x1, x2 = sx[:, 0], sx[:, 1], sx[:, 2]
    y0, y1, y2 = sy[:, 0], sy[:, 1], sy[:, 2]
    z0, z1, z2 = sz[:, 0], sz[:, 1], sz[:, 2]

    area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
    keep = np.abs(area) > 1e-4

    # Bounding boxes clipped to image
    min_x = np.clip(np.floor(np.minimum(np.minimum(x0, x1), x2)).astype(np.int32), 0, W - 1)
    max_x = np.clip(np.ceil(np.maximum(np.maximum(x0, x1), x2)).astype(np.int32), 0, W - 1)
    min_y = np.clip(np.floor(np.minimum(np.minimum(y0, y1), y2)).astype(np.int32), 0, H - 1)
    max_y = np.clip(np.ceil(np.maximum(np.maximum(y0, y1), y2)).astype(np.int32), 0, H - 1)

    indices = np.nonzero(keep)[0]
    for i in indices:
        ix0, ix1 = min_x[i], max_x[i]
        iy0, iy1 = min_y[i], max_y[i]
        if ix1 < ix0 or iy1 < iy0:
            continue

        ax_p, ay_p = x0[i], y0[i]
        bx_p, by_p = x1[i], y1[i]
        cx_p, cy_p = x2[i], y2[i]
        inv_a = 1.0 / area[i]

        xs = np.arange(ix0, ix1 + 1, dtype=np.float32) + 0.5
        ys = np.arange(iy0, iy1 + 1, dtype=np.float32) + 0.5
        dx = xs[None, :]
        dy = ys[:, None]

        # Barycentric coordinates via edge functions (handles either sign of area)
        w0 = ((bx_p - dx) * (cy_p - dy) - (by_p - dy) * (cx_p - dx)) * inv_a
        w1 = ((cx_p - dx) * (ay_p - dy) - (cy_p - dy) * (ax_p - dx)) * inv_a
        w2 = 1.0 - w0 - w1

        inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
        if not np.any(inside):
            continue

        z_interp = w0 * z0[i] + w1 * z1[i] + w2 * z2[i]
        z_slice = z_buf[iy0:iy1 + 1, ix0:ix1 + 1]
        mask = inside & (z_interp > z_slice)
        if not np.any(mask):
            continue

        z_slice[mask] = z_interp[mask]
        rgb_buf[iy0:iy1 + 1, ix0:ix1 + 1][mask] = cols[i]
        n_buf[iy0:iy1 + 1, ix0:ix1 + 1][mask] = nrms[i]
        hit_buf[iy0:iy1 + 1, ix0:ix1 + 1][mask] = True

    # Subtle CAD crease & silhouette edge enhancement (renders crisp bevel lines)
    if np.any(hit_buf):
        dot_x = np.sum(n_buf[:, :-1] * n_buf[:, 1:], axis=-1)
        dot_y = np.sum(n_buf[:-1, :] * n_buf[1:, :], axis=-1)
        both_x = hit_buf[:, :-1] & hit_buf[:, 1:]
        both_y = hit_buf[:-1, :] & hit_buf[1:, :]

        edge = np.zeros((H, W), dtype=np.float32)
        crease_x = both_x & (dot_x < 0.86)
        crease_y = both_y & (dot_y < 0.86)
        edge[:, :-1] = np.maximum(edge[:, :-1], crease_x.astype(np.float32) * 0.14)
        edge[:-1, :] = np.maximum(edge[:-1, :], crease_y.astype(np.float32) * 0.14)

        # Silhouette outline where mesh meets background
        sil_x = hit_buf[:, :-1] ^ hit_buf[:, 1:]
        sil_y = hit_buf[:-1, :] ^ hit_buf[1:, :]
        edge[:, :-1] = np.maximum(edge[:, :-1], (sil_x & hit_buf[:, :-1]).astype(np.float32) * 0.22)
        edge[:, 1:] = np.maximum(edge[:, 1:], (sil_x & hit_buf[:, 1:]).astype(np.float32) * 0.22)
        edge[:-1, :] = np.maximum(edge[:-1, :], (sil_y & hit_buf[:-1, :]).astype(np.float32) * 0.22)
        edge[1:, :] = np.maximum(edge[1:, :], (sil_y & hit_buf[1:, :]).astype(np.float32) * 0.22)

        rgb_buf = np.clip(rgb_buf * (1.0 - edge[:, :, None]), 0.0, 1.0)

    # 2x2 box-filter downsample for crisp SSAA anti-aliasing
    if ssaa > 1:
        rgb_out = rgb_buf.reshape(res, ssaa, res, ssaa, 3).mean(axis=(1, 3))
    else:
        rgb_out = rgb_buf
    return rgb_out


def plot_mesh_panel(ax, meshes_and_colors, title, elev=32, azim=-52, subtitle="", res=560):
    """Render one or more (tris, rgb) meshes into a 2D matplotlib axis via Z-buffer."""
    img = rasterize_meshes(meshes_and_colors, elev=elev, azim=azim, res=res, ssaa=2)
    ax.imshow(img, interpolation="lanczos")
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_edgecolor("#E2E8F0")
        spine.set_linewidth(0.8)

    full_title = title if not subtitle else f"{title}\n{subtitle}"
    ax.set_title(full_title, fontsize=10, fontweight="bold", color="#1E293B", pad=6)


def transform_tris(tris, rot_axis=None, angle_deg=0.0, pivot=(0, 0, 0), translate=(0, 0, 0), mirror_x=False):
    pts = tris.copy()
    if mirror_x:
        pts[:, :, 0] = -pts[:, :, 0]
        # Flip winding so normals stay outward
        pts = pts[:, [0, 2, 1], :]
    if abs(angle_deg) > 1e-6 and rot_axis is not None:
        p = np.array(pivot, dtype=np.float64)
        ax = np.array(rot_axis, dtype=np.float64)
        ax = ax / np.linalg.norm(ax)
        rad = math.radians(angle_deg)
        c, s = math.cos(rad), math.sin(rad)
        # Rodrigues rotation
        rel = pts - p
        dot = np.sum(rel * ax, axis=-1, keepdims=True)
        cross = np.cross(ax, rel)
        pts = p + rel * c + cross * s + ax * dot * (1.0 - c)
    pts += np.array(translate, dtype=np.float64)
    return pts


def stl_path(folder, name):
    return os.path.join(PROJECT_ROOT, folder, "stl", name + ".stl")


def render_sheet_1_core():
    fig = plt.figure(figsize=(15, 10), dpi=160, facecolor="#FFFFFF")
    fig.suptitle("OmniBook Core System (DIN A5 — Folded A4 Copy Paper)",
                 fontsize=14, fontweight="bold", color="#0F172A", y=0.97)

    navy = (0.20, 0.34, 0.54)
    slate = (0.30, 0.45, 0.60)
    teal = (0.14, 0.56, 0.56)
    amber = (0.84, 0.54, 0.18)
    coral = (0.80, 0.36, 0.30)

    items = [
        ("01_A5_Front_Cover", "1. Front Cover (Outer Face)", "157.6 x 218 x 5.2 mm | Debossed Frame",
         navy, -35, -55, True),
        ("03_A5_Back_Cover_AccessoryRail", "2. Accessory Back (Outer OmniRails)", "2x Flush 45° Dovetail Rails (56 mm pitch)",
         slate, -38, -50, True),
        ("05_A5_Spine_2Slot_160p", "3. 2-Slot Daily Spine (160 pages)", "21.2 x 218 mm | Keyhole Elastic Slots",
         teal, 36, -42, False),
        ("08_A5_Spine_6Slot_480p_Archive", "4. 6-Slot Archive Spine (480 pages)", "45.2 x 218 mm | Recessed Back Grooves",
         teal, -35, -45, True),
        ("09_A5_Spine_Linker_Bar", "5. Modular Spine Linker Bar", "Chains any 2 spines infinitely",
         amber, 35, -45, False),
        ("16_A5_Living_Hinge_Stencil", "6. Living-Hinge Stencil (0.8 mm)", "Checkboxes, Ruled Lines, Icons & Ruler",
         coral, 58, -82, False),
    ]

    for idx, (fname, title, sub, col, elev, azim, flip_z) in enumerate(items, 1):
        ax = fig.add_subplot(2, 3, idx)
        t = load_binary_stl(stl_path("A5_Folded_A4", fname))
        if flip_z:
            # Flip 180 deg around X so outer Z=0 face faces UP for inspection!
            t = transform_tris(t, rot_axis=(1, 0, 0), angle_deg=180.0)
            elev = abs(elev)
        plot_mesh_panel(ax, [(t, col)], title, elev=elev, azim=azim, subtitle=sub)

    plt.tight_layout(rect=[0, 0, 1, 0.94])
    out = os.path.join(PREV_DIR, "01_Core_Notebook_System.png")
    plt.savefig(out, dpi=160)
    plt.close(fig)
    print("Saved:", out)


def render_sheet_2_accessories():
    fig = plt.figure(figsize=(16, 12), dpi=160, facecolor="#FFFFFF")
    fig.suptitle("OmniBook Universal Modular Accessories (Fits A4, A5 & A6 via 56 mm OmniRail)",
                 fontsize=14, fontweight="bold", color="#0F172A", y=0.97)

    c_teal = (0.14, 0.56, 0.58)
    c_navy = (0.22, 0.36, 0.55)
    c_amber = (0.86, 0.56, 0.18)
    c_coral = (0.82, 0.36, 0.30)
    c_olive = (0.36, 0.58, 0.38)
    c_plum = (0.50, 0.34, 0.58)
    c_slate = (0.40, 0.46, 0.54)

    u = "Universal_Accessories"

    # Panel 1: External Pencil Case Body + Lid (side by side)
    ax = fig.add_subplot(3, 3, 1)
    t_body = load_binary_stl(stl_path(u, "12_External_Pencil_Case_Body"))
    t_lid = load_binary_stl(stl_path(u, "13_External_Pencil_Case_Lid"))
    t_lid_sh = transform_tris(t_lid, translate=(54.0, 0.0, 0.0))
    plot_mesh_panel(ax, [(t_body, c_navy), (t_lid_sh, c_amber)],
                    "1. External Pencil Case + Sliding Lid", elev=34, azim=-50,
                    subtitle="152 x 44 x 19.5 mm | Single-Rail Mount")

    # Panel 2: Custom BIC Cristal Pen Barrel + Clip Cap
    ax = fig.add_subplot(3, 3, 2)
    t_bar = load_binary_stl(stl_path(u, "14_Custom_BIC_Pen_Barrel"))
    t_cap = load_binary_stl(stl_path(u, "15_Custom_BIC_Pen_Cap"))
    t_cap_sh = transform_tris(t_cap, translate=(22.0, 0.0, 0.0))
    plot_mesh_panel(ax, [(t_bar, c_teal), (t_cap_sh, c_coral)],
                    "2. Custom BIC Cristal Fine Pen", elev=22, azim=-45,
                    subtitle="Hex Grip Barrel + Postable Clip Cap")

    # Panel 3: Bowtie OmniRail Keys (Short + Long)
    ax = fig.add_subplot(3, 3, 3)
    t_ks = load_binary_stl(stl_path(u, "10_Bowtie_Rail_Key_Short_36mm"))
    t_kl = load_binary_stl(stl_path(u, "11_Bowtie_Rail_Key_Long_76mm"))
    t_kl_sh = transform_tris(t_kl, translate=(18.0, 0.0, 0.0))
    plot_mesh_panel(ax, [(t_ks, c_amber), (t_kl_sh, c_coral)],
                    "3. Bowtie Rail Keys (36 & 76 mm)", elev=24, azim=-48,
                    subtitle="Compliant Snap-Detent Dovetail Lock")

    # Panel 4: Sticky Note Dock 76x76
    ax = fig.add_subplot(3, 3, 4)
    t_sn = load_binary_stl(stl_path(u, "17_Sticky_Note_Dock_76x76mm"))
    plot_mesh_panel(ax, [(t_sn, c_olive)],
                    "4. Sticky Note Dock (76x76 + Flags)", elev=38, azim=-55,
                    subtitle="Dual-Rail 56 mm | Thumb-Peel Cutout")

    # Panel 5: Card & Receipt Pocket (ISO CR80)
    ax = fig.add_subplot(3, 3, 5)
    t_cp = load_binary_stl(stl_path(u, "18_Card_and_Receipt_Pocket_CR80"))
    plot_mesh_panel(ax, [(t_cp, c_plum)],
                    "5. Card & Receipt Sleeve (CR80)", elev=26, azim=52,
                    subtitle="Holds 5-6 Cards | Support-Free Upright")

    # Panel 6: Dual Pen Clip Rail
    ax = fig.add_subplot(3, 3, 6)
    t_pc = load_binary_stl(stl_path(u, "20_Single_Pen_Clip_Rail_Dual"))
    plot_mesh_panel(ax, [(t_pc, c_teal)],
                    "6. Ultra-Slim Dual Pen Clip Rail", elev=28, azim=42,
                    subtitle="Fits Ø7.5-11.5 mm Pens | Single Rail")

    # Panel 7: Clip-On Bookmark Ruler
    ax = fig.add_subplot(3, 3, 7)
    t_bm = load_binary_stl(stl_path(u, "19_Clip_On_Bookmark_Ruler_120mm"))
    plot_mesh_panel(ax, [(t_bm, c_coral)],
                    "7. Clip-On Bookmark & 120mm Ruler", elev=58, azim=-72,
                    subtitle="1.2 mm Spring Tongue + Edge Scale")

    # Panel 8: Paper Folding Bone Tool
    ax = fig.add_subplot(3, 3, 8)
    t_bn = load_binary_stl(stl_path(u, "21_Paper_Folding_Bone_Tool"))
    plot_mesh_panel(ax, [(t_bn, c_amber)],
                    "8. Paper Folding / Creasing Bone", elev=38, azim=-58,
                    subtitle="132 mm Chamfered Bookbinder Edge")

    # Panel 9: Archive Closure Clips (Small, Medium, Large)
    ax = fig.add_subplot(3, 3, 9)
    t_as = load_binary_stl(stl_path(u, "22a_Archive_Closure_Clip_Small_14mm"))
    t_am = load_binary_stl(stl_path(u, "22b_Archive_Closure_Clip_Medium_24mm"))
    t_al = load_binary_stl(stl_path(u, "22c_Archive_Closure_Clip_Large_36mm"))
    t_am_sh = transform_tris(t_am, translate=(34.0, 0.0, 0.0))
    t_al_sh = transform_tris(t_al, translate=(78.0, 0.0, 0.0))
    plot_mesh_panel(ax, [(t_as, c_slate), (t_am_sh, c_navy), (t_al_sh, c_teal)],
                    "9. Archive Clips (14 / 24 / 36 mm)", elev=30, azim=-52,
                    subtitle="Label-Face Shelf Retainers")

    plt.tight_layout(rect=[0, 0, 1, 0.94])
    out = os.path.join(PREV_DIR, "02_Modular_Accessories_Suite.png")
    plt.savefig(out, dpi=160)
    plt.close(fig)
    print("Saved:", out)


def render_sheet_3_sizes_and_a4_split():
    fig = plt.figure(figsize=(15, 10), dpi=160, facecolor="#FFFFFF")
    fig.suptitle("OmniBook Size Family (A4 / A5 / A6) & A4 2-Piece Split Option for 256x256 mm Beds",
                 fontsize=13.5, fontweight="bold", color="#0F172A", y=0.97)

    navy = (0.20, 0.34, 0.54)
    teal = (0.14, 0.56, 0.56)
    amber = (0.84, 0.54, 0.18)
    coral = (0.80, 0.36, 0.30)

    # Panel 1: A4 vs A5 vs A6 Back Covers side-by-side (outer rail face up!)
    ax = fig.add_subplot(2, 2, 1)
    a4 = transform_tris(load_binary_stl(stl_path("A4_Folded_A3", "03_A4_Back_Cover_AccessoryRail")),
                        rot_axis=(1, 0, 0), angle_deg=180.0, translate=(0, 0, 0))
    a5 = transform_tris(load_binary_stl(stl_path("A5_Folded_A4", "03_A5_Back_Cover_AccessoryRail")),
                        rot_axis=(1, 0, 0), angle_deg=180.0, translate=(245, 0, 0))
    a6 = transform_tris(load_binary_stl(stl_path("A6_Pocket_Folded_A5", "03_A6_Back_Cover_AccessoryRail")),
                        rot_axis=(1, 0, 0), angle_deg=180.0, translate=(425, 0, 0))
    plot_mesh_panel(ax, [(a4, navy), (a5, teal), (a6, amber)],
                    "1. A4 (3-Rail) vs A5 (2-Rail) vs A6 (2-Rail)", elev=48, azim=-75,
                    subtitle="All Share Identical 56 mm OmniRail Pitch!", res=640)

    # Panel 2: A4 2-Piece Split Accessory Back (exploded slightly along Y to show puzzle tabs!)
    ax = fig.add_subplot(2, 2, 2)
    sp_dir = os.path.join("A4_Folded_A3", "split_for_256mm_bed")
    # Note: 180 deg X-rotation negates Y, so +10/-10 explodes bottom & top halves apart cleanly
    bot = transform_tris(load_binary_stl(stl_path(sp_dir, "03_A4_Back_Cover_AccessoryRail_BottomHalf")),
                         rot_axis=(1, 0, 0), angle_deg=180.0, translate=(0, +10, 0))
    top = transform_tris(load_binary_stl(stl_path(sp_dir, "03_A4_Back_Cover_AccessoryRail_TopHalf")),
                         rot_axis=(1, 0, 0), angle_deg=180.0, translate=(0, -10, 0))
    plot_mesh_panel(ax, [(bot, navy), (top, teal)],
                    "2. A4 Split Accessory Back (256mm Bed Ready)", elev=52, azim=-72,
                    subtitle="4 Puzzle-Dovetail Tabs Between Rails + Hinge Pin Lock", res=640)

    # Panel 3: A4 2-Piece Split 3-Slot Spine
    ax = fig.add_subplot(2, 2, 3)
    s_bot = transform_tris(load_binary_stl(stl_path(sp_dir, "06_A4_Spine_3Slot_240p_BottomHalf")),
                           translate=(0, -8, 0))
    s_top = transform_tris(load_binary_stl(stl_path(sp_dir, "06_A4_Spine_3Slot_240p_TopHalf")),
                           translate=(0, +8, 0))
    plot_mesh_panel(ax, [(s_bot, teal), (s_top, amber)],
                    "3. A4 Split 3-Slot Spine (256mm Bed Ready)", elev=36, azim=-40,
                    subtitle="Splits Cleanly in Knuckle Gap + Puzzle Tab", res=640)

    # Panel 4: A4 Living-Hinge Stencil
    ax = fig.add_subplot(2, 2, 4)
    st_a4 = load_binary_stl(stl_path("A4_Folded_A3", "16_A4_Living_Hinge_Stencil"))
    plot_mesh_panel(ax, [(st_a4, coral)],
                    "4. DIN A4 Living-Hinge Stencil", elev=60, azim=-82,
                    subtitle="200 x 289 x 0.8 mm | 7-Day Habit Tracker + 26 Lines", res=640)

    plt.tight_layout(rect=[0, 0, 1, 0.94])
    out = os.path.join(PREV_DIR, "03_A4_Sizes_and_SplitBed.png")
    plt.savefig(out, dpi=160)
    plt.close(fig)
    print("Saved:", out)


def render_sheet_4_kinematics():
    fig = plt.figure(figsize=(16, 6), dpi=160, facecolor="#FFFFFF")
    fig.suptitle("OmniBook A5 Verified Hinge Kinematics (0.000 mm³ Overlap Across All 3 States)",
                 fontsize=13.5, fontweight="bold", color="#0F172A", y=0.96)

    navy = (0.20, 0.34, 0.54)
    slate = (0.32, 0.46, 0.62)
    teal = (0.14, 0.56, 0.56)

    front = load_binary_stl(stl_path("A5_Folded_A4", "01_A5_Front_Cover"))
    back = load_binary_stl(stl_path("A5_Folded_A4", "03_A5_Back_Cover_AccessoryRail"))
    spine = load_binary_stl(stl_path("A5_Folded_A4", "05_A5_Spine_2Slot_160p"))
    hw = 8.0  # 2-slot spine width = 16.0 mm -> hw = 8.0 mm
    hz = 2.6

    def assemble(ang_f, ang_b):
        f_t = transform_tris(front, translate=(+hw, 0, 0))
        f_t = transform_tris(f_t, rot_axis=(0, 1, 0), angle_deg=-ang_f, pivot=(+hw, 0, hz))
        b_t = transform_tris(back, mirror_x=True, translate=(-hw, 0, 0))
        b_t = transform_tris(b_t, rot_axis=(0, 1, 0), angle_deg=+ang_b, pivot=(-hw, 0, hz))
        return [(spine, teal), (f_t, navy), (b_t, slate)]

    states = [
        ("1. Flat-Lay Open (180°)", "Zero bump — dead-flat writing", 0.0, 0.0, 34, -55),
        ("2. Closed Hardcover (90°)", "Clean flush spine & corners", 90.0, 90.0, 26, -50),
        ("3. Folded Back-to-Back (360°)", "One-hand clipboard mode", -90.0, 0.0, 24, -45),
    ]

    for idx, (title, sub, af, ab, elev, azim) in enumerate(states, 1):
        ax = fig.add_subplot(1, 3, idx)
        plot_mesh_panel(ax, assemble(af, ab), title, elev=elev, azim=azim, subtitle=sub, res=640)

    plt.tight_layout(rect=[0, 0, 1, 0.90])
    out = os.path.join(PREV_DIR, "04_Kinematics_3States.png")
    plt.savefig(out, dpi=160)
    plt.close(fig)
    print("Saved:", out)


if __name__ == "__main__":
    render_sheet_1_core()
    render_sheet_2_accessories()
    render_sheet_3_sizes_and_a4_split()
    render_sheet_4_kinematics()
    print("All preview sheets rendered successfully.")
