"""
Lakhta Center - Production Blender-to-Three.js Asset & Manifest Exporter
========================================================================
Exports the complete Lakhta Center scene (`lakhta_center_construction.blend`)
into web-optimized, Draco-compressed glTF 2.0 (.glb) chunks, downscaled Radiance
HDRIs, georeferenced satellite ortho & baked procedural PBR textures, instanced
shaft-rail transforms, and Y-up spatial metadata (`manifest.json`).

Run via:
  "E:\\Program Files\\Blender\\blender.exe" -b "E:\\проекты с ИИ\\lakhta_construction\\lakhta_center_construction.blend" --python export_web_assets.py
"""

import json
import math
import os
import shutil
import sys
import time

import bmesh
import bpy
import numpy as np
import OpenImageIO as oiio
from mathutils import Matrix, Vector

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)

ASSETS_DIR = os.path.join(PROJECT_DIR, "web_viewer", "public", "assets")
CHUNKS_DIR = os.path.join(ASSETS_DIR, "chunks")
ENV_DIR = os.path.join(ASSETS_DIR, "env")
TEX_DIR = os.path.join(ASSETS_DIR, "textures")

DATA_DIR = os.path.join(PROJECT_DIR, "3dgs_данные")
ORTHO_DIR = os.path.join(DATA_DIR, "01_спутник_и_рельеф")
HDRI_SRC_DIR = os.path.join(DATA_DIR, "04_панорамы_и_hdri")
GEOREF_PATH = os.path.join(ORTHO_DIR, "ortho_georef.json")

FLOOR_HEIGHT = 4.20

# Chunk -> Blender collection names
CHUNK_COLLECTIONS = {
    "chunk_01_tower_exterior": [
        "Lakhta_Foundation",
        "Lakhta_Core",
        "Lakhta_Slabs",
        "Lakhta_Columns",
        "Lakhta_Facade",
        "Lakhta_Facade_Lighting",
        "Lakhta_Outriggers",
        "Lakhta_Spire",
        "Lakhta_Crown_Machines",
        "Lakhta_Cranes",
        "Lakhta_Crane_TieIns",
    ],
    "chunk_02_complex_peninsula": [
        "Lakhta_Podium_Complex",
        "Lakhta_Promenade_Public",
        "Lakhta_Peninsula_Paving_And_Roads",
        "Lakhta_KZ2_And_Harbor",
        "Lakhta_Environment",
        "Lakhta_Construction_Camp",
    ],
    "chunk_03_city_desktop": [
        "Lakhta_Real_Surroundings",
        "Lakhta_City_And_Landmarks",
        "SPB_Metro_Begovaya",
        "SPB_Living_City_Activity",
    ],
    "chunk_04_interior_public_mfb": [
        "Lakhta_Visitor_Entrance_WC",
        "Lakhta_Visitor_Excursion_3F_4F",
        "Lakhta_MFB_Atrium_Planetarium_Interior",
        "Lakhta_Interior_Atrium",
    ],
    "chunk_05_interior_tower_obs": [
        "Lakhta_Interior_Observation",
        "Lakhta_Interior_Spire",
        "Lakhta_Interior_Structural_Belts",
        "Lakhta_Interior_Beams",
        "Lakhta_FM_Foundation_Box",
        "Lakhta_FM_Gartner_Facade_Brackets",
        "Lakhta_FM_HISTAR_Structural_Mounts",
        "Lakhta_FM_Floor_Zones",
        "Lakhta_FM_Outrigger_MEP",
        "Lakhta_FM_Special_And_Spire_Zones",
        "Lakhta_Interior_Realism_Upgrades",
    ],
    "chunk_06_core_shafts_lifts": [
        "Lakhta_Interior_Core_Slabs",
        "Lakhta_Interior_Core_Partitions",
        "Lakhta_Interior_Elevator_Shafts",
        "Lakhta_Interior_Stairs",
        "Lakhta_Shafts_Cabs_And_Counterweights",
        "Lakhta_Shafts_Hoist_Ropes",
        "Lakhta_Shafts_MachineRooms",
        "Lakhta_Interior_Elevators",
        "Lakhta_Shafts_Hardware",  # Excludes F01..F34 (instanced via template)
    ],
}


def ensure_dirs():
    for d in (ASSETS_DIR, CHUNKS_DIR, ENV_DIR, TEX_DIR):
        os.makedirs(d, exist_ok=True)


def b2three_pos(vec):
    """Converts Blender Z-up (x, y, z) -> Three.js Y-up [x, z, -y]."""
    return [round(float(vec[0]), 4), round(float(vec[2]), 4), round(float(-vec[1]), 4)]


# ==============================================================================
# 1. HDRI DOWNSCALING (4K -> 2K Desktop + 1K Mobile Radiance .hdr)
# ==============================================================================

def export_web_hdris():
    """Copies 4K HDRIs and downscales to 2K (desktop fallback) and 1K (mobile) Radiance .hdr."""
    print("\n[export] 1/6 Exporting web Radiance .hdr environments (4K + 2K + 1K)...")
    hdri_map = {
        "day": "kloofendal_48d_partly_cloudy_puresky_4k.hdr",
        "sunset": "belfast_sunset_puresky_4k.hdr",
        "bluehour": "kloppenheim_06_puresky_4k.hdr",
        "night": "moonless_golf_4k.hdr",
    }
    env_manifest = {}
    for mode, src_name in hdri_map.items():
        src_path = os.path.join(HDRI_SRC_DIR, src_name)
        stem = src_name.replace("_4k.hdr", "")
        if not os.path.isfile(src_path):
            print(f"  [WARN] Missing source HDRI: {src_path}")
            continue

        out_4k = os.path.join(ENV_DIR, src_name)
        if not os.path.isfile(out_4k) or os.path.getsize(out_4k) != os.path.getsize(src_path):
            shutil.copy2(src_path, out_4k)
        sz_4k_kb = os.path.getsize(out_4k) // 1024
        print(f"  HDRI {src_name} (4K native): {sz_4k_kb} KB")

        buf = oiio.ImageBuf(src_path)
        entry = {
            "4k": f"assets/env/{src_name}",
            "desktop": f"assets/env/{src_name}",
        }
        for tag, w, h in (("2k", 2048, 1024), ("1k", 1024, 512)):
            out_name = f"{stem}_{tag}.hdr"
            out_path = os.path.join(ENV_DIR, out_name)
            if not os.path.isfile(out_path) or os.path.getsize(out_path) == 0:
                resized = oiio.ImageBufAlgo.resize(buf, roi=oiio.ROI(0, w, 0, h))
                ok = resized.write(out_path)
            else:
                ok = True
            sz_kb = os.path.getsize(out_path) // 1024 if ok and os.path.exists(out_path) else 0
            print(f"  HDRI {out_name} ({w}x{h}): ok={ok}, {sz_kb} KB")
            entry[tag] = f"assets/env/{out_name}"
            if tag == "1k":
                entry["mobile"] = f"assets/env/{out_name}"
        env_manifest[mode] = entry
    return env_manifest


# ==============================================================================
# 2. ORTHO SATELLITE & REGIONAL BIOME TEXTURES
# ==============================================================================

def _oiio_read_rgb_u8(path):
    buf = oiio.ImageBuf(path)
    arr = buf.get_pixels(oiio.UINT8)
    if arr.shape[2] >= 3:
        return arr[:, :, :3]
    return np.repeat(arr[:, :, :1], 3, axis=2)


def _oiio_write_jpg(rgb_arr, out_path, quality=86):
    h, w, c = rgb_arr.shape
    spec = oiio.ImageSpec(w, h, c, oiio.UINT8)
    spec.attribute("CompressionQuality", quality)
    out = oiio.ImageBuf(spec)
    out.set_pixels(oiio.ROI(0, w, 0, h), rgb_arr)
    out.write(out_path)


def _oiio_resize_jpg(src_path, out_path, w, h, quality=86):
    buf = oiio.ImageBuf(src_path)
    if buf.spec().nchannels > 3:
        buf = oiio.ImageBufAlgo.channels(buf, (0, 1, 2))
    resized = oiio.ImageBufAlgo.resize(buf, roi=oiio.ROI(0, w, 0, h))
    spec = resized.spec()
    spec.attribute("CompressionQuality", quality)
    arr = resized.get_pixels(oiio.UINT8)
    _oiio_write_jpg(arr[:, :, :3], out_path, quality=quality)


def build_ortho_and_biome_textures():
    """Generates web-sized JPEG satellite orthos and 32km regional biome map."""
    print("\n[export] 2/6 Building georeferenced ortho & regional biome textures...")
    with open(GEOREF_PATH, "r", encoding="utf-8") as f:
        georef = json.load(f)

    orthos_by_z = {o["zoom"]: o for o in georef["orthos"]}
    tex_paths = {}

    # 1. z16 Macro 5km (4096px 4K desktop + 1024px mobile)
    z16_src = os.path.join(ORTHO_DIR, orthos_by_z[16]["file"])
    z16_4k = os.path.join(TEX_DIR, "lakhta_ortho_z16_macro.jpg")
    z16_1k = os.path.join(TEX_DIR, "lakhta_ortho_z16_macro_1k.jpg")
    _oiio_resize_jpg(z16_src, z16_4k, 4096, 4096, quality=88)
    _oiio_resize_jpg(z16_src, z16_1k, 1024, 1024, quality=82)
    tex_paths["z16_desktop"] = z16_4k
    tex_paths["z16_mobile"] = z16_1k
    print(f"  Saved z16 macro: {os.path.getsize(z16_4k)//1024} KB (4k), {os.path.getsize(z16_1k)//1024} KB (1k)")

    # 2. z19 Plaza 15cm standalone (3328px full res) + composite onto z18 Peninsula 30cm (4096px 4K)
    z18_meta = orthos_by_z[18]
    z19_meta = orthos_by_z[19]
    z18_src = os.path.join(ORTHO_DIR, z18_meta["file"])
    z19_src = os.path.join(ORTHO_DIR, z19_meta["file"])

    z19_full = os.path.join(TEX_DIR, "lakhta_ortho_z19_plaza.jpg")
    _oiio_resize_jpg(z19_src, z19_full, 3328, 3328, quality=90)
    tex_paths["z19_plaza"] = z19_full

    # Composite crisp z19 plaza into 4096x4096 z18 peninsula ortho so both peninsula & site ground align seamlessly
    desk_sz = 4096
    buf18 = oiio.ImageBufAlgo.resize(oiio.ImageBuf(z18_src), roi=oiio.ROI(0, desk_sz, 0, desk_sz))
    if buf18.spec().nchannels > 3:
        buf18 = oiio.ImageBufAlgo.channels(buf18, (0, 1, 2))
    arr18 = buf18.get_pixels(oiio.UINT8).copy()

    b18 = z18_meta["blender_bounds_m"]
    b19 = z19_meta["blender_bounds_m"]
    # Image row 0 = North (y_max), row H-1 = South (y_min)
    px0 = int(round((b19["x_min"] - b18["x_min"]) / (b18["x_max"] - b18["x_min"]) * desk_sz))
    px1 = int(round((b19["x_max"] - b18["x_min"]) / (b18["x_max"] - b18["x_min"]) * desk_sz))
    py0 = int(round((b18["y_max"] - b19["y_max"]) / (b18["y_max"] - b18["y_min"]) * desk_sz))
    py1 = int(round((b18["y_max"] - b19["y_min"]) / (b18["y_max"] - b18["y_min"]) * desk_sz))
    cw, ch = max(1, px1 - px0), max(1, py1 - py0)
    buf19 = oiio.ImageBufAlgo.resize(oiio.ImageBuf(z19_src), roi=oiio.ROI(0, cw, 0, ch))
    if buf19.spec().nchannels > 3:
        buf19 = oiio.ImageBufAlgo.channels(buf19, (0, 1, 2))
    arr19 = buf19.get_pixels(oiio.UINT8)
    cx0, cy0 = max(0, px0), max(0, py0)
    cx1, cy1 = min(desk_sz, px1), min(desk_sz, py1)
    sx0, sy0 = cx0 - px0, cy0 - py0
    sx1, sy1 = sx0 + (cx1 - cx0), sy0 + (cy1 - cy0)
    if cx1 > cx0 and cy1 > cy0:
        arr18[cy0:cy1, cx0:cx1, :3] = arr19[sy0:sy1, sx0:sx1, :3]

    z18_4k = os.path.join(TEX_DIR, "lakhta_ortho_z18_peninsula.jpg")
    _oiio_write_jpg(arr18, z18_4k, quality=89)
    z18_1k = os.path.join(TEX_DIR, "lakhta_ortho_z18_peninsula_1k.jpg")
    _oiio_resize_jpg(z18_4k, z18_1k, 1024, 1024, quality=84)
    tex_paths["z18_desktop"] = z18_4k
    tex_paths["z18_mobile"] = z18_1k
    print(f"  Saved z18+z19 peninsula: {os.path.getsize(z18_4k)//1024} KB (4k), {os.path.getsize(z18_1k)//1024} KB (1k)")

    # 3. 32km Regional Mainland Biome texture from BiomeMask vertex colors
    reg_obj = bpy.data.objects.get("Lakhta_Regional_Mainland_32km")
    reg_tex_path = os.path.join(TEX_DIR, "lakhta_regional_32km_biome.jpg")
    if reg_obj and reg_obj.type == "MESH":
        mesh = reg_obj.data
        n_verts = len(mesh.vertices)
        # Ensure UVMap on [-16000, +16000]^2
        if not mesh.uv_layers:
            mesh.uv_layers.new(name="UVMap")
        uv_layer = mesh.uv_layers[0].data
        vert_coords = np.empty(n_verts * 3, dtype=np.float32)
        mesh.vertices.foreach_get("co", vert_coords)
        vert_coords = vert_coords.reshape((n_verts, 3))

        # Assign planar UVs to all loops
        loop_vidx = np.empty(len(mesh.loops), dtype=np.int32)
        mesh.loops.foreach_get("vertex_index", loop_vidx)
        u_vals = (vert_coords[loop_vidx, 0] + 16000.0) / 32000.0
        v_vals = (vert_coords[loop_vidx, 1] + 16000.0) / 32000.0
        uv_flat = np.column_stack([u_vals, v_vals]).astype(np.float32).ravel()
        uv_layer.foreach_set("uv", uv_flat)

        # Sample BiomeMask onto a 512x512 grid via scatter/splat + box filter
        sz = 512
        biome_attr = mesh.color_attributes.get("BiomeMask")
        if biome_attr:
            bm_raw = np.empty(n_verts * 4, dtype=np.float32)
            biome_attr.data.foreach_get("color", bm_raw)
            bm_raw = bm_raw.reshape((n_verts, 4))
        else:
            bm_raw = np.zeros((n_verts, 4), dtype=np.float32)

        # Grid accumulates weighted BiomeMask + elevation
        acc_w = np.zeros((sz, sz), dtype=np.float32)
        acc_b = np.zeros((sz, sz, 4), dtype=np.float32)
        gx = np.clip(((vert_coords[:, 0] + 16000.0) / 32000.0 * (sz - 1)).astype(np.int32), 0, sz - 1)
        gy = np.clip(((16000.0 - vert_coords[:, 1]) / 32000.0 * (sz - 1)).astype(np.int32), 0, sz - 1)
        np.add.at(acc_w, (gy, gx), 1.0)
        for ch in range(3):
            np.add.at(acc_b[:, :, ch], (gy, gx), bm_raw[:, ch])
        np.add.at(acc_b[:, :, 3], (gy, gx), vert_coords[:, 2])

        # Iterative neighbor fill for empty cells due to non-uniform grid density
        for _ in range(8):
            empty = acc_w < 1e-4
            if not np.any(empty):
                break
            nw = np.zeros_like(acc_w)
            nb = np.zeros_like(acc_b)
            for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                sw = np.roll(acc_w, (dy, dx), axis=(0, 1))
                sb = np.roll(acc_b, (dy, dx), axis=(0, 1))
                nw += sw
                nb += sb
            mask_fill = empty & (nw > 1e-4)
            acc_w[mask_fill] = nw[mask_fill]
            acc_b[mask_fill] = nb[mask_fill]

        inv_w = np.where(acc_w > 1e-4, 1.0 / np.maximum(acc_w, 1e-4), 0.0)
        r_m = acc_b[:, :, 0] * inv_w
        g_m = acc_b[:, :, 1] * inv_w
        b_m = acc_b[:, :, 2] * inv_w
        z_m = acc_b[:, :, 3] * inv_w

        # Replicate exact biome linear palette -> sRGB uint8
        # Grass, Forest, Sand, Urban, Wet silt
        col_grass = np.array([0.082, 0.138, 0.042], dtype=np.float32)
        col_forest = np.array([0.045, 0.072, 0.024], dtype=np.float32)
        col_sand = np.array([0.330, 0.290, 0.215], dtype=np.float32)
        col_urban = np.array([0.155, 0.156, 0.152], dtype=np.float32)
        col_wet = np.array([0.032, 0.042, 0.032], dtype=np.float32)

        # Subtle deterministic macro variation
        yy, xx = np.mgrid[0:sz, 0:sz]
        macro = 0.88 + 0.24 * (0.5 + 0.5 * np.sin(xx * 0.13) * np.cos(yy * 0.17))

        rgb = col_grass[None, None, :] * (1.0 - g_m[:, :, None]) + col_forest[None, None, :] * g_m[:, :, None]
        rgb = rgb * (1.0 - b_m[:, :, None]) + col_sand[None, None, :] * b_m[:, :, None]
        rgb = rgb * (1.0 - r_m[:, :, None]) + col_urban[None, None, :] * r_m[:, :, None]
        rgb *= macro[:, :, None]

        wet_f = np.clip((-0.05 - z_m) / 0.55, 0.0, 1.0)
        rgb = rgb * (1.0 - wet_f[:, :, None]) + col_wet[None, None, :] * wet_f[:, :, None]

        # Linear to sRGB
        rgb = np.clip(rgb, 0.0, 1.0)
        srgb = np.where(rgb <= 0.0031308, rgb * 12.92, 1.055 * np.power(rgb, 1.0 / 2.4) - 0.055)
        u8 = np.clip(np.round(srgb * 255.0), 0, 255).astype(np.uint8)
        _oiio_write_jpg(u8, reg_tex_path, quality=85)
        tex_paths["regional_32km"] = reg_tex_path
        print(f"  Saved regional 32km biome: {os.path.getsize(reg_tex_path)//1024} KB")

    # 4. Assign planar UVs to Lakhta_Site_Ground mapped to z18+z19 bounds
    site_obj = bpy.data.objects.get("Lakhta_Site_Ground")
    if site_obj and site_obj.type == "MESH":
        b18 = orthos_by_z[18]["blender_bounds_m"]
        sm = site_obj.data
        if not sm.uv_layers:
            sm.uv_layers.new(name="UVMap")
        uv_d = sm.uv_layers[0].data
        for poly in sm.polygons:
            for li in poly.loop_indices:
                v = sm.vertices[sm.loops[li].vertex_index].co
                u = (v.x - b18["x_min"]) / (b18["x_max"] - b18["x_min"])
                vv = (v.y - b18["y_min"]) / (b18["y_max"] - b18["y_min"])
                uv_d[li].uv = (u, vv)

    return tex_paths, georef


# ==============================================================================
# 3. PROCEDURAL MATERIAL CONVERSION & HERO TEXTURE BAKING
# ==============================================================================

# Materials already upgraded procedurally by Three.js MaterialsUpgrade.js
THREE_UPGRADED_PREFIXES = (
    "Mat_Lakhta_Water",
    "Mat_Gulf_Water",
    "Mat_Razliv_Water",
    "Mat_Lakhta_Curved_Glass",
    "Mat_Lakhta_Outrigger_Glass",
    "Mat_KZ2_Curtain_Wall",
    "Mat_Lakhta_Structural_Glass_Fin",
    "Mat_Lakhta_Atrium_Clear_Glass",
    "Mat_Interior_Glass_Partition",
    "Mat_Lakhta_ETFE_Atrium",
    "Mat_Lakhta_Plaza_Prism_Skylight",
    "Mat_KZ2_Diagrid_Skylight",
    "Mat_Lakhta_Spire_Louver_Glass",
    "Mat_Lakhta_Planetarium_Mirror",
)

# Fixed calibrated PBR fallbacks for glass/water/beacons/LEDs before Three.js upgrade
EXPLICIT_PBR_OVERRIDES = {
    "Mat_Lakhta_Curved_Glass": {"base": (0.34, 0.58, 0.78, 1.0), "met": 0.18, "rgh": 0.06, "alpha": 0.64},
    "Mat_Lakhta_Outrigger_Glass": {"base": (0.20, 0.40, 0.62, 1.0), "met": 0.20, "rgh": 0.08, "alpha": 0.72},
    "Mat_KZ2_Curtain_Wall": {"base": (0.26, 0.48, 0.68, 1.0), "met": 0.16, "rgh": 0.07, "alpha": 0.68},
    "Mat_Lakhta_Structural_Glass_Fin": {"base": (0.52, 0.74, 0.84, 1.0), "met": 0.08, "rgh": 0.05, "alpha": 0.52},
    "Mat_Lakhta_Atrium_Clear_Glass": {"base": (0.72, 0.86, 0.94, 1.0), "met": 0.05, "rgh": 0.05, "alpha": 0.44},
    "Mat_Interior_Glass_Partition": {"base": (0.76, 0.88, 0.94, 1.0), "met": 0.05, "rgh": 0.06, "alpha": 0.36},
    "Mat_Lakhta_ETFE_Atrium": {"base": (0.78, 0.88, 0.95, 1.0), "met": 0.04, "rgh": 0.12, "alpha": 0.48},
    "Mat_Lakhta_Plaza_Prism_Skylight": {"base": (0.68, 0.84, 0.94, 1.0), "met": 0.12, "rgh": 0.06, "alpha": 0.52},
    "Mat_KZ2_Diagrid_Skylight": {"base": (0.52, 0.72, 0.88, 1.0), "met": 0.14, "rgh": 0.08, "alpha": 0.56},
    "Mat_Lakhta_Spire_Louver_Glass": {"base": (0.58, 0.78, 0.92, 1.0), "met": 0.16, "rgh": 0.14, "alpha": 0.56},
    "Mat_Lakhta_Planetarium_Mirror": {"base": (0.86, 0.89, 0.92, 1.0), "met": 0.96, "rgh": 0.05, "alpha": 1.0},
    "Mat_Lakhta_Water_Gulf": {"base": (0.015, 0.045, 0.065, 1.0), "met": 0.15, "rgh": 0.06, "alpha": 1.0},
    "Mat_Gulf_Water": {"base": (0.015, 0.045, 0.065, 1.0), "met": 0.15, "rgh": 0.06, "alpha": 1.0},
    "Mat_Razliv_Water": {"base": (0.015, 0.040, 0.052, 1.0), "met": 0.12, "rgh": 0.05, "alpha": 1.0},
    # Emissive LEDs & beacons (export both baseColor & emissive so Three.js animates cleanly)
    "Mat_Lakhta_Aviation_Beacon": {"base": (1.0, 0.12, 0.06, 1.0), "met": 0.0, "rgh": 0.3, "em_col": (1.0, 0.12, 0.06), "em_str": 2.5},
    "Mat_Lakhta_Spire_Beacon": {"base": (1.0, 0.06, 0.06, 1.0), "met": 0.0, "rgh": 0.3, "em_col": (1.0, 0.06, 0.06), "em_str": 3.0},
    "Mat_Lakhta_LED_Rib": {"base": (0.16, 0.22, 0.28, 1.0), "met": 0.45, "rgh": 0.25, "em_col": (0.45, 0.78, 1.0), "em_str": 1.0},
    "Mat_Lakhta_Valley_LEDs": {"base": (0.16, 0.22, 0.28, 1.0), "met": 0.45, "rgh": 0.25, "em_col": (0.50, 0.80, 1.0), "em_str": 1.0},
    "Mat_Lakhta_Transom_Pixel_Bars": {"base": (0.18, 0.24, 0.30, 1.0), "met": 0.40, "rgh": 0.25, "em_col": (0.55, 0.84, 1.0), "em_str": 1.0},
    "Mat_Lakhta_Glass_Wash": {"base": (0.20, 0.32, 0.45, 1.0), "met": 0.20, "rgh": 0.20, "alpha": 0.45, "em_col": (0.42, 0.74, 1.0), "em_str": 1.0},
    "Mat_Lakhta_Spire_Glow": {"base": (0.20, 0.28, 0.38, 1.0), "met": 0.45, "rgh": 0.22, "em_col": (0.48, 0.82, 1.0), "em_str": 1.2},
    "Mat_Lakhta_Spire_Openwork_Glow": {"base": (0.20, 0.28, 0.38, 1.0), "met": 0.45, "rgh": 0.22, "em_col": (0.48, 0.82, 1.0), "em_str": 1.2},
    "Mat_Lakhta_Complex_Cornices": {"base": (0.14, 0.17, 0.21, 1.0), "met": 0.45, "rgh": 0.28, "em_col": (0.35, 0.72, 1.0), "em_str": 1.0},
    "Mat_Promenade_Blue_Accent_LED": {"base": (0.14, 0.17, 0.21, 1.0), "met": 0.45, "rgh": 0.28, "em_col": (0.20, 0.65, 1.0), "em_str": 1.0},
    "Mat_Waterfront_Step_Cove_LED": {"base": (0.18, 0.16, 0.14, 1.0), "met": 0.20, "rgh": 0.30, "em_col": (1.0, 0.80, 0.52), "em_str": 1.0},
    "Mat_Lakhta_Tower_Warm_Office": {"base": (0.38, 0.34, 0.28, 1.0), "met": 0.0, "rgh": 0.35, "alpha": 0.55, "em_col": (1.0, 0.76, 0.45), "em_str": 0.8},
    "Mat_Interior_Warm_Light": {"base": (0.92, 0.82, 0.65, 1.0), "met": 0.0, "rgh": 0.25, "em_col": (1.0, 0.84, 0.60), "em_str": 1.5},
    "Mat_Interior_Warm_3200K": {"base": (0.95, 0.82, 0.60, 1.0), "met": 0.0, "rgh": 0.20, "em_col": (1.0, 0.84, 0.58), "em_str": 1.8},
    "Mat_Interior_Elevator_Cab_Light": {"base": (0.95, 0.94, 0.90, 1.0), "met": 0.0, "rgh": 0.20, "em_col": (0.95, 0.94, 0.90), "em_str": 2.0},
    "Mat_Interior_Stair_Blue_LED": {"base": (0.06, 0.58, 1.0, 1.0), "met": 0.0, "rgh": 0.20, "em_col": (0.08, 0.62, 1.0), "em_str": 1.8},
    "Mat_Lakhta_Schindler_PORT": {"base": (0.02, 0.06, 0.12, 1.0), "met": 0.15, "rgh": 0.08, "em_col": (0.12, 0.78, 1.0), "em_str": 1.8},
    "Mat_Lakhta_Exit_Sign_Green": {"base": (0.04, 0.72, 0.24, 1.0), "met": 0.0, "rgh": 0.22, "em_col": (0.06, 0.88, 0.30), "em_str": 2.0},
    "Mat_Lakhta_Spire_Perforated_Mesh": {"base": (0.64, 0.67, 0.72, 1.0), "met": 0.88, "rgh": 0.28, "alpha": 0.78},
    "Mat_Visitor_Silver_Origami": {"base": (0.68, 0.70, 0.74, 1.0), "met": 0.78, "rgh": 0.26, "alpha": 1.0},
    "Mat_Highway_Acoustic_Screen": {"base": (0.58, 0.72, 0.78, 1.0), "met": 0.08, "rgh": 0.14, "alpha": 0.48},
    "Mat_Interior_Glass": {"base": (0.78, 0.88, 0.94, 1.0), "met": 0.0, "rgh": 0.05, "alpha": 0.35},
    "Mat_Visitor_Frosted_Glass": {"base": (0.84, 0.90, 0.92, 1.0), "met": 0.0, "rgh": 0.36, "alpha": 0.52},
    "Mat_Nav_Beacon_Red": {"base": (0.95, 0.06, 0.05, 1.0), "met": 0.0, "rgh": 0.35, "em_col": (0.95, 0.06, 0.05), "em_str": 2.2},
    "Mat_Spire_Beacon_Slit": {"base": (1.0, 0.92, 0.85, 1.0), "met": 0.0, "rgh": 0.20, "em_col": (1.0, 0.88, 0.75), "em_str": 2.0},
}


def _eval_socket(socket, depth=0):
    """Recursively approximates average RGBA/scalar value of a Blender procedural node socket."""
    if depth > 18 or socket is None:
        return None
    if not socket.is_linked:
        dv = getattr(socket, "default_value", None)
        if dv is None:
            return None
        if isinstance(dv, (int, float)):
            return float(dv)
        try:
            return tuple(float(x) for x in dv)
        except Exception:
            return None

    link = socket.links[0]
    node = link.from_node
    out_sock = link.from_socket
    ntype = node.type

    if ntype == "RGB":
        return tuple(node.outputs[0].default_value)
    if ntype == "VALUE":
        return float(node.outputs[0].default_value)
    if ntype == "TEX_NOISE":
        return (0.5, 0.5, 0.5, 1.0) if out_sock.name == "Color" else 0.5
    if ntype == "TEX_WHITE_NOISE":
        return (0.5, 0.5, 0.5, 1.0) if out_sock.name == "Color" else 0.5
    if ntype == "TEX_VORONOI":
        return (0.45, 0.45, 0.45, 1.0) if out_sock.name == "Color" else 0.38
    if ntype == "TEX_WAVE":
        return (0.5, 0.5, 0.5, 1.0) if out_sock.name == "Color" else 0.5
    if ntype == "LAYER_WEIGHT":
        return 0.25
    if ntype == "TEX_BRICK":
        c1 = _eval_socket(node.inputs["Color1"], depth + 1) or (0.5, 0.5, 0.5, 1.0)
        c2 = _eval_socket(node.inputs["Color2"], depth + 1) or (0.5, 0.5, 0.5, 1.0)
        if out_sock.name == "Fac":
            return 0.08
        return tuple(0.5 * c1[i] + 0.5 * c2[i] for i in range(4))
    if ntype == "VALTORGB":
        fac = _eval_socket(node.inputs["Fac"], depth + 1)
        fval = float(fac[0] if isinstance(fac, tuple) else (fac if fac is not None else 0.5))
        fval = max(0.0, min(1.0, fval))
        col = node.color_ramp.evaluate(fval)
        return tuple(col)
    if ntype == "MIX":
        dtype = getattr(node, "data_type", "FLOAT")
        fac = _eval_socket(node.inputs[0], depth + 1)
        t = float(fac[0] if isinstance(fac, tuple) else (fac if fac is not None else 0.5))
        t = max(0.0, min(1.0, t))
        if dtype == "RGBA":
            a = _eval_socket(node.inputs[6], depth + 1)
            b = _eval_socket(node.inputs[7], depth + 1)
            if isinstance(a, (int, float)):
                a = (a, a, a, 1.0)
            if isinstance(b, (int, float)):
                b = (b, b, b, 1.0)
            if a and b:
                return tuple(a[i] * (1.0 - t) + b[i] * t for i in range(min(len(a), len(b))))
            return a or b
        else:
            a = _eval_socket(node.inputs[2], depth + 1)
            b = _eval_socket(node.inputs[3], depth + 1)
            if isinstance(a, tuple):
                a = a[0]
            if isinstance(b, tuple):
                b = b[0]
            if a is not None and b is not None:
                return float(a) * (1.0 - t) + float(b) * t
            return a if a is not None else b
    if ntype == "MAP_RANGE":
        val = _eval_socket(node.inputs["Value"], depth + 1)
        v = float(val[0] if isinstance(val, tuple) else (val if val is not None else 0.5))
        fmin = float(node.inputs["From Min"].default_value)
        fmax = float(node.inputs["From Max"].default_value)
        tmin = float(node.inputs["To Min"].default_value)
        tmax = float(node.inputs["To Max"].default_value)
        denom = fmax - fmin
        u = (v - fmin) / denom if abs(denom) > 1e-6 else 0.5
        if node.clamp:
            u = max(0.0, min(1.0, u))
        return tmin + u * (tmax - tmin)
    if ntype == "MATH":
        a = _eval_socket(node.inputs[0], depth + 1)
        b = _eval_socket(node.inputs[1], depth + 1) if len(node.inputs) > 1 else 0.0
        va = float(a[0] if isinstance(a, tuple) else (a if a is not None else 0.5))
        vb = float(b[0] if isinstance(b, tuple) else (b if b is not None else 0.5))
        op = node.operation
        if op == "ADD":
            res = va + vb
        elif op == "SUBTRACT":
            res = va - vb
        elif op == "MULTIPLY":
            res = va * vb
        elif op == "DIVIDE":
            res = va / vb if abs(vb) > 1e-6 else va
        elif op == "MINIMUM":
            res = min(va, vb)
        elif op == "MAXIMUM":
            res = max(va, vb)
        else:
            res = va
        if node.use_clamp:
            res = max(0.0, min(1.0, res))
        return res
    if ntype == "SEPARATE_COLOR":
        c = _eval_socket(node.inputs[0], depth + 1)
        if isinstance(c, tuple):
            idx = {"Red": 0, "Green": 1, "Blue": 2}.get(out_sock.name, 0)
            return c[idx]
        return 0.5
    return None


def _bake_material_to_image(mat, out_path, width=256, height=256, plane_size=4.0, vertical_xz=True, use_uv=False):
    """Bakes a procedural material's diffuse/base color cleanly using Cycles 1-sample COLOR bake."""
    scene = bpy.context.scene
    prev_engine = scene.render.engine
    prev_samples = scene.cycles.samples
    prev_device = scene.cycles.device

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 1
    scene.cycles.use_denoising = False

    # Build temporary UV quad
    bm = bmesh.new()
    if use_uv:
        # Standard UV plane matching flag/object UV [0..1]^2
        v0 = bm.verts.new((0.0, 0.0, 0.0))
        v1 = bm.verts.new((1.5, 0.0, 0.0))
        v2 = bm.verts.new((1.5, 0.0, 1.0))
        v3 = bm.verts.new((0.0, 0.0, 1.0))
    elif vertical_xz:
        hs = plane_size * 0.5
        v0 = bm.verts.new((-hs, 0.0, 0.0))
        v1 = bm.verts.new((hs, 0.0, 0.0))
        v2 = bm.verts.new((hs, 0.0, plane_size))
        v3 = bm.verts.new((-hs, 0.0, plane_size))
    else:
        hs = plane_size * 0.5
        v0 = bm.verts.new((-hs, -hs, 0.0))
        v1 = bm.verts.new((hs, -hs, 0.0))
        v2 = bm.verts.new((hs, hs, 0.0))
        v3 = bm.verts.new((-hs, hs, 0.0))

    face = bm.faces.new((v0, v1, v2, v3))
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for loop, uv in zip(face.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_layer].uv = uv

    mesh = bpy.data.meshes.new("_BakeTempMesh")
    bm.to_mesh(mesh)
    bm.free()

    # Clone material so we don't mutate original yet, and add active TEX_IMAGE target node
    mat_copy = mat.copy()
    mesh.materials.append(mat_copy)

    img = bpy.data.images.new(name=os.path.basename(out_path), width=width, height=height, alpha=False)
    img.filepath_raw = out_path
    img.file_format = "PNG" if out_path.lower().endswith(".png") else "JPEG"

    nt = mat_copy.node_tree
    tex_node = nt.nodes.new("ShaderNodeTexImage")
    tex_node.image = img
    nt.nodes.active = tex_node

    # If material is MIX_SHADER (like flags with Translucent), ensure Principled BSDF is readable in DIFFUSE Color pass
    if use_uv:
        out_node = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        bsdf_node = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if out_node and bsdf_node:
            nt.links.new(bsdf_node.outputs["BSDF"], out_node.inputs["Surface"])

    obj = bpy.data.objects.new("_BakeTempObj", mesh)
    scene.collection.objects.link(obj)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    scene.view_layers[0].objects.active = obj

    try:
        bpy.ops.object.bake(
            type="DIFFUSE",
            pass_filter={"COLOR"},
            use_clear=True,
            margin=2,
        )
        img.save()
    finally:
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.meshes.remove(mesh)
        bpy.data.materials.remove(mat_copy)
        bpy.data.images.remove(img)
        scene.render.engine = prev_engine
        scene.cycles.samples = prev_samples
        scene.cycles.device = prev_device


def _assign_metric_box_uvs_to_material_meshes(mat_name, tile_size_m=4.0):
    """Assigns clean metric triplanar/box UVs to meshes using `mat_name` that lack UVs."""
    inv = 1.0 / max(0.1, tile_size_m)
    for obj in bpy.data.objects:
        if obj.type != "MESH" or not obj.data or not obj.data.materials:
            continue
        mat_indices = {i for i, m in enumerate(obj.data.materials) if m and m.name == mat_name}
        if not mat_indices:
            continue
        mesh = obj.data
        if mesh.uv_layers:
            continue
        mesh.uv_layers.new(name="UVMap")
        uv_d = mesh.uv_layers[0].data
        verts = mesh.vertices
        loops = mesh.loops
        for poly in mesh.polygons:
            if poly.material_index not in mat_indices:
                continue
            n = poly.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for li in poly.loop_indices:
                co = verts[loops[li].vertex_index].co
                if az >= ax and az >= ay:
                    uv_d[li].uv = (co.x * inv, co.y * inv)
                elif ax >= ay:
                    uv_d[li].uv = (co.y * inv, co.z * inv)
                else:
                    uv_d[li].uv = (co.x * inv, co.z * inv)


def _set_clean_principled_material(mat, base_col, met=0.0, rgh=0.5, alpha=1.0, em_col=None, em_str=0.0, img_path=None):
    """Rebuilds a material's node tree to pure glTF-exportable ShaderNodeBsdfPrincipled."""
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (400, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (100, 0)

    bsdf.inputs["Base Color"].default_value = (
        float(base_col[0]),
        float(base_col[1]),
        float(base_col[2]),
        float(base_col[3]) if len(base_col) > 3 else 1.0,
    )
    bsdf.inputs["Metallic"].default_value = max(0.0, min(1.0, float(met)))
    bsdf.inputs["Roughness"].default_value = max(0.02, min(1.0, float(rgh)))
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = max(0.0, min(1.0, float(alpha)))
        if alpha < 0.99:
            mat.blend_method = "BLEND" if hasattr(mat, "blend_method") else mat.blend_method

    if em_col is not None and em_str > 0.0:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (em_col[0], em_col[1], em_col[2], 1.0)
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = float(em_str)

    if img_path and os.path.isfile(img_path):
        tex = nodes.new("ShaderNodeTexImage")
        tex.location = (-260, 120)
        tex.image = bpy.data.images.load(img_path, check_existing=True)
        links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


def convert_all_materials_for_gltf(tex_paths, reuse_bakes=False):
    """
    Converts all 160 procedural materials into authentic, non-grey glTF PBR materials:
    - Real ortho textures on terrain meshes
    - Baked UV textures on flags + key architectural patterns
    - Recursive node evaluation for every remaining procedural material
    """
    print("\n[export] 3/6 Baking hero patterns & converting 160 materials to glTF PBR...")
    t0 = time.time()

    # A. Bake UV-mapped flags (preserving exact USSR Hammer, Sickle & Star + stripes)
    flag_bakes = [
        ("Mat_Flag_Russia_Tricolor", os.path.join(TEX_DIR, "flag_russia.png"), (0.5, 0.5, 0.5, 1.0)),
        ("Mat_Flag_Empire_Tricolor", os.path.join(TEX_DIR, "flag_empire.png"), (0.5, 0.5, 0.5, 1.0)),
        ("Mat_Flag_USSR_Emblem", os.path.join(TEX_DIR, "flag_ussr.png"), (0.64, 0.03, 0.03, 1.0)),
    ]
    for mname, fpath, fallback_c in flag_bakes:
        mat = bpy.data.materials.get(mname)
        if mat and mat.node_tree:
            try:
                if not (reuse_bakes and os.path.isfile(fpath)):
                    _bake_material_to_image(mat, fpath, width=512, height=340, use_uv=True)
                _set_clean_principled_material(mat, fallback_c, met=0.0, rgh=0.58, img_path=fpath)
                print(f"  Baked flag texture: {os.path.basename(fpath)}")
            except Exception as e:
                print(f"  [WARN] Flag bake failed {mname}: {e}")

    # B. Bake seamless tileable architectural textures (2048px for hero granite/terrazzo/podium/marble/concrete, 1024px auxiliary)
    tile_bakes = [
        ("Mat_Lakhta_Podium", "tile_podium_cassette.jpg", 4.0, True, 0.65, 0.28, 2048),
        ("Mat_Primorsky_Brick_Warm", "tile_brick_warm.jpg", 4.0, True, 0.0, 0.78, 2048),
        ("Mat_Visitor_WC_Beige_Tile", "tile_wc_beige.jpg", 3.0, True, 0.0, 0.42, 1024),
        ("Mat_Visitor_Wood_Slat", "tile_wood_slat.jpg", 3.0, True, 0.0, 0.52, 2048),
        ("Mat_Visitor_Oak_Treads", "tile_oak_treads.jpg", 3.0, False, 0.0, 0.46, 2048),
        ("Mat_Visitor_Voronoi_Wall", "tile_voronoi_wall.jpg", 4.0, True, 0.45, 0.34, 2048),
        ("Mat_Lakhta_Plaza_Granite_Radial", "tile_granite_radial.jpg", 6.0, False, 0.0, 0.65, 2048),
        ("Mat_Lakhta_Waterfront_Granite", "tile_granite_waterfront.jpg", 6.0, False, 0.0, 0.68, 2048),
        ("Mat_Promenade_Granite_Light", "tile_granite_light.jpg", 6.0, False, 0.0, 0.64, 2048),
        ("Mat_Lakhta_Concrete_Core", "tile_concrete_core.jpg", 6.0, True, 0.0, 0.76, 2048),
        ("Mat_Lakhta_Concrete_Slab", "tile_concrete_slab.jpg", 6.0, False, 0.0, 0.80, 2048),
        ("Mat_Lakhta_Tunnel_Concrete", "tile_concrete_tunnel.jpg", 6.0, True, 0.0, 0.82, 1024),
        ("Mat_Liebherr_Hazard_Stripe", "tile_hazard_stripe.jpg", 2.0, True, 0.22, 0.40, 1024),
        ("Mat_Visitor_Light_Terrazzo", "tile_terrazzo.jpg", 4.0, False, 0.0, 0.32, 2048),
        ("Mat_Visitor_Dark_Marble", "tile_dark_marble.jpg", 4.0, False, 0.0, 0.16, 2048),
    ]
    for mname, fname, tile_m, vert_xz, met_val, rgh_val, bake_res in tile_bakes:
        mat = bpy.data.materials.get(mname)
        if not mat or not mat.node_tree:
            continue
        out_p = os.path.join(TEX_DIR, fname)
        try:
            if not (reuse_bakes and os.path.isfile(out_p)):
                _bake_material_to_image(mat, out_p, width=bake_res, height=bake_res, plane_size=tile_m, vertical_xz=vert_xz, use_uv=False)
            _assign_metric_box_uvs_to_material_meshes(mname, tile_size_m=tile_m)
            _set_clean_principled_material(mat, (0.5, 0.5, 0.5, 1.0), met=met_val, rgh=rgh_val, img_path=out_p)
            tex_paths[mname] = out_p
            if not reuse_bakes:
                print(f"  Baked {fname} ({bake_res}x{bake_res}): {os.path.getsize(out_p)//1024} KB")
        except Exception as e:
            print(f"  [WARN] Tile bake failed {mname}: {e}")

    # C. Ortho Terrain Materials
    ortho_mat_map = {
        "Mat_Satellite_Ortho_z18": (tex_paths.get("z18_desktop"), 0.88),
        "Mat_Satellite_Ortho_z16": (tex_paths.get("z16_desktop"), 0.90),
        "Mat_Regional_Mainland_32km": (tex_paths.get("regional_32km"), 0.92),
    }
    for mname, (tpath, rgh) in ortho_mat_map.items():
        mat = bpy.data.materials.get(mname)
        if mat and tpath and os.path.isfile(tpath):
            _set_clean_principled_material(mat, (0.4, 0.45, 0.4, 1.0), met=0.0, rgh=rgh, img_path=tpath)

    # Dedicated ortho material for Lakhta_Site_Ground so it shows crisp z19+z18 satellite under plaza
    site_obj = bpy.data.objects.get("Lakhta_Site_Ground")
    if site_obj and tex_paths.get("z18_desktop"):
        site_mat = bpy.data.materials.get("Mat_Satellite_Ortho_z19") or bpy.data.materials.new("Mat_Satellite_Ortho_z19")
        site_mat.use_nodes = True
        _set_clean_principled_material(site_mat, (0.35, 0.38, 0.35, 1.0), met=0.0, rgh=0.88, img_path=tex_paths["z18_desktop"])
        site_obj.data.materials.clear()
        site_obj.data.materials.append(site_mat)

    # D. Convert all remaining materials cleanly (explicit overrides or recursive node evaluation)
    baked_or_ortho_names = (
        {x[0] for x in flag_bakes}
        | {x[0] for x in tile_bakes}
        | set(ortho_mat_map.keys())
        | {"Mat_Satellite_Ortho_z19"}
    )
    converted_count = 0
    for mat in bpy.data.materials:
        if mat.name.startswith("Mat_HUD") or mat.name in baked_or_ortho_names:
            continue
        if not mat.node_tree:
            continue

        if mat.name in EXPLICIT_PBR_OVERRIDES:
            cfg = EXPLICIT_PBR_OVERRIDES[mat.name]
            _set_clean_principled_material(
                mat,
                cfg["base"],
                met=cfg.get("met", 0.0),
                rgh=cfg.get("rgh", 0.5),
                alpha=cfg.get("alpha", 1.0),
                em_col=cfg.get("em_col"),
                em_str=cfg.get("em_str", 0.0),
            )
            converted_count += 1
            continue

        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf:
            # Fallback if non-Principled shader
            em = next((n for n in nt.nodes if n.type == "EMISSION"), None)
            if em:
                col = tuple(em.inputs["Color"].default_value)
                st = float(em.inputs["Strength"].default_value)
                _set_clean_principled_material(mat, col, met=0.0, rgh=0.3, em_col=col[:3], em_str=min(3.0, st))
                converted_count += 1
            continue

        # Check if any socket is linked (to procedural nodes)
        has_links = any(inp.is_linked for inp in bsdf.inputs)
        if not has_links:
            continue

        bc = _eval_socket(bsdf.inputs["Base Color"]) or tuple(bsdf.inputs["Base Color"].default_value)
        if isinstance(bc, (int, float)):
            bc = (bc, bc, bc, 1.0)
        elif len(bc) == 3:
            bc = (bc[0], bc[1], bc[2], 1.0)

        met = _eval_socket(bsdf.inputs["Metallic"]) if "Metallic" in bsdf.inputs else 0.0
        rgh = _eval_socket(bsdf.inputs["Roughness"]) if "Roughness" in bsdf.inputs else 0.5
        alp = _eval_socket(bsdf.inputs["Alpha"]) if "Alpha" in bsdf.inputs else 1.0
        if isinstance(met, tuple):
            met = met[0]
        if isinstance(rgh, tuple):
            rgh = rgh[0]
        if isinstance(alp, tuple):
            alp = alp[0]

        em_col = None
        em_str = 0.0
        if "Emission Strength" in bsdf.inputs:
            es = _eval_socket(bsdf.inputs["Emission Strength"])
            em_str = float(es[0] if isinstance(es, tuple) else (es or 0.0))
        if em_str > 0.01 and "Emission Color" in bsdf.inputs:
            ec = _eval_socket(bsdf.inputs["Emission Color"])
            if isinstance(ec, tuple) and len(ec) >= 3:
                em_col = ec[:3]

        _set_clean_principled_material(
            mat, bc, met=met or 0.0, rgh=rgh if rgh is not None else 0.5,
            alpha=alp if alp is not None else 1.0, em_col=em_col, em_str=em_str
        )
        converted_count += 1

    print(f"  Converted {converted_count} procedural materials + baked {len(flag_bakes)+len(tile_bakes)} textures in {time.time()-t0:.1f}s.")


# ==============================================================================
# 4. SCENE PREPARATION, MODIFIER CLEANUP, AND INSTANCED SHAFTS
# ==============================================================================

def sample_living_city_activity_tracks():
    """Samples Stage 5 animated transforms of SPB_Living_City_Activity (frames 480..1440) before clearing actions."""
    col = bpy.data.collections.get("SPB_Living_City_Activity")
    if not col:
        return {}
    tracks = {}
    scene = bpy.context.scene
    rx_neg = Matrix.Rotation(-math.pi * 0.5, 4, "X")
    rx_pos = Matrix.Rotation(math.pi * 0.5, 4, "X")
    frames = list(range(480, 1441, 20))
    objs = [
        o for o in col.all_objects
        if o.type == "MESH" and o.animation_data and o.animation_data.action
    ]
    if not objs:
        return {}
    for o in objs:
        tracks[o.name] = []
    for f in frames:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        for o in objs:
            mw = rx_neg @ o.matrix_world @ rx_pos
            loc = mw.translation
            q = mw.to_quaternion()
            tracks[o.name].append([
                round(float(loc.x), 2),
                round(float(loc.y), 2),
                round(float(loc.z), 2),
                round(float(q.x), 4),
                round(float(q.y), 4),
                round(float(q.z), 4),
                round(float(q.w), 4),
            ])
    print(f"  Sampled {len(tracks)} Living City activity tracks ({len(frames)} keyframes each).")
    return tracks


def prepare_scene_for_export():
    """
    Sets pose frame to 330 (all 4 Liebherr cranes & ACS rig poised near upper tower,
    foundation bottom slab at z=0), strips BUILD modifiers so complete geometry exports,
    clears animation hide flags, and returns world-space bounds metadata.
    """
    print("\n[export] 4/6 Preparing scene geometry & removing BUILD modifiers...")
    scene = bpy.context.scene
    scene.frame_set(330)
    bpy.context.view_layer.update()

    # Freeze animated transforms at frame 330 cleanly before clearing actions
    # Also convert non-HUD entrance FONT signage objects into meshes so glTF exports them
    bpy.ops.object.select_all(action="DESELECT")
    font_converted = []
    for obj in list(bpy.data.objects):
        if obj.type == "FONT" and not obj.name.startswith("HUD_"):
            obj.hide_viewport = False
            obj.hide_set(False)
            obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
            try:
                bpy.ops.object.convert(target="MESH")
                font_converted.append(obj.name)
            except Exception:
                pass
            obj.select_set(False)
    if font_converted:
        print(f"  Converted {len(font_converted)} 3D FONT signs to MESH: {font_converted}")

    for obj in bpy.data.objects:
        if obj.name.startswith("HUD_") or obj.type in ("CAMERA", "LIGHT", "FONT", "POINTCLOUD"):
            continue
        # Remove BUILD modifiers so completed geometry exports cleanly
        for mod in list(obj.modifiers):
            if mod.type == "BUILD":
                obj.modifiers.remove(mod)

        # Ensure foundation bottom slab is at finished z=0
        if obj.name == "Lakhta_Bottom_Foundation_Slab_3600mm":
            obj.location.z = 0.0

        # Evaluate world matrix at frame 330 and clear action so visibility keyframes don't interfere
        if obj.animation_data:
            mat_local = obj.matrix_basis.copy()
            obj.animation_data_clear()
            obj.matrix_basis = mat_local

        obj.hide_viewport = False
        obj.hide_render = False
        obj.hide_set(False)

    bpy.context.view_layer.update()


def classify_object_stage_and_xray(obj_name, col_names):
    """Assigns construction stage (1..5), optional stage_end, and xrayGroup."""
    n = obj_name.lower()
    cols = set(col_names)

    # X-Ray group
    if "Lakhta_Facade" in cols or "Lakhta_Facade_Lighting" in cols or "facade" in n or "spandrel" in n or "fluted_corner" in n:
        xray = "facade"
    elif "Lakhta_Core" in cols or ("core" in n and "shaft" not in n and "stair" not in n):
        xray = "core"
    elif "Lakhta_Slabs" in cols or "Lakhta_Interior_Beams" in cols or "slab" in n or "beam" in n:
        xray = "slabs"
    elif any(c in cols for c in ("Lakhta_Shafts_Hardware", "Lakhta_Shafts_MachineRooms", "Lakhta_Shafts_Cabs_And_Counterweights", "Lakhta_Shafts_Hoist_Ropes", "Lakhta_Interior_Elevator_Shafts", "Lakhta_Interior_Elevators", "Lakhta_Interior_Stairs")):
        xray = "shafts"
    else:
        xray = "architecture"

    # Stage assignment
    stage = 3
    stage_end = None

    if "Lakhta_Foundation" in cols or "Lakhta_FM_Foundation_Box" in cols or "Lakhta_Environment" in cols or "Lakhta_Real_Surroundings" in cols:
        stage = 1
        if "rebar" in n:
            stage_end = 1
    elif "Lakhta_Construction_Camp" in cols:
        stage = 1
        stage_end = 4
    elif "Lakhta_Cranes" in cols or "Lakhta_Crane_TieIns" in cols or "acs" in n:
        stage = 2
        stage_end = 4
    elif "basement" in n or "pit_buffers" in n:
        stage = 1
    elif "Lakhta_Core" in cols or "Lakhta_Slabs" in cols or "Lakhta_Interior_Core_" in "".join(cols) or "Lakhta_Interior_Stairs" in cols or "Lakhta_Interior_Elevator_Shafts" in cols or "Lakhta_Interior_Beams" in cols or "Lakhta_Shafts_Hardware" in cols:
        # Extract floor number if present
        fl = None
        for tag in ("_F", "_L"):
            if tag in obj_name:
                tail = obj_name.split(tag)[-1][:2]
                if tail.isdigit():
                    fl = int(tail)
                    break
        if "l87" in n or "spire_maintenance" in n or "spire_hoist" in n:
            stage = 4
        elif fl is not None:
            stage = 2 if fl <= 45 else 3
        else:
            stage = 2
    elif "Lakhta_Columns" in cols:
        stage = 2
    elif "Lakhta_Outriggers" in cols:
        stage = 2 if ("17" in n or "33" in n) else 3
    elif "Lakhta_Facade" in cols:
        stage = 3
    elif "Lakhta_Spire" in cols or "Lakhta_Crown_Machines" in cols or "Lakhta_Interior_Observation" in cols or "Lakhta_Interior_Spire" in cols or "park300" in n:
        stage = 4
    elif "Lakhta_Facade_Lighting" in cols or "SPB_Metro_Begovaya" in cols or "SPB_Living_City_Activity" in cols or "beacon" in n or "cornice_lights" in n or "realism_upgrades" in n or "begovaya" in n or "activity_" in n:
        stage = 5
    elif "gazprom_arena" in n:
        stage = 2
    elif "waterfront_" in n or "kz2" in n or "harbor" in n or "podium" in n or "mfb" in n or "planetarium" in n or "entrance" in n or "visitor" in n or "promenade" in n or "amphitheater" in n:
        stage = 3

    return stage, stage_end, xray


def export_instanced_shafts():
    """Exports `chunk_shaft_rail_template.glb` (F01) + `instanced_shafts.json` (34 floors F01..F34)."""
    print("\n[export] Exporting instanced shaft-rail template (F01) + 34-floor instanced_shafts.json...")
    f01 = bpy.data.objects.get("Lakhta_Shafts_Rails_Brackets_F01")
    if not f01:
        raise RuntimeError("Missing Lakhta_Shafts_Rails_Brackets_F01 in blend!")

    bpy.ops.object.select_all(action="DESELECT")
    f01.select_set(True)
    bpy.context.view_layer.objects.active = f01

    tmpl_path = os.path.join(CHUNKS_DIR, "chunk_shaft_rail_template.glb")
    bpy.ops.export_scene.gltf(
        filepath=tmpl_path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_materials="EXPORT",
        export_texcoords=True,
        export_normals=True,
        export_animations=False,
        export_cameras=False,
        export_lights=False,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
    )

    # Collect F01..F34 exact floor transforms in Three.js Y-up
    instances = []
    for fl in range(1, 35):
        obj_name = f"Lakhta_Shafts_Rails_Brackets_F{fl:02d}"
        obj = bpy.data.objects.get(obj_name)
        if not obj:
            continue
        y_up = round(float(obj.location.z), 4)
        instances.append({
            "floor": fl,
            "name": obj_name,
            "y": y_up,
            "pos": [0.0, y_up, 0.0],
            "rot": [0.0, 0.0, 0.0],
            "scale": [1.0, 1.0, 1.0],
            "stage": 2,
        })

    shafts_json = {
        "templateChunk": "chunk_shaft_rail_template",
        "templateFile": "assets/chunks/chunk_shaft_rail_template.glb",
        "floorHeight": FLOOR_HEIGHT,
        "count": len(instances),
        "instances": instances,
    }
    json_path = os.path.join(ASSETS_DIR, "instanced_shafts.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(shafts_json, f, indent=2)

    sz_kb = os.path.getsize(tmpl_path) // 1024
    print(f"  Exported chunk_shaft_rail_template.glb ({sz_kb} KB) + {len(instances)} floor instances.")
    return sz_kb


def _gather_collection_objects(col_names, exclude_names=None):
    """Collects unique MESH and EMPTY objects in the specified collections + their parents."""
    exclude = set(exclude_names or ())
    objs = []
    seen = set()
    for cname in col_names:
        col = bpy.data.collections.get(cname)
        if not col:
            print(f"  [WARN] Collection not found: {cname}")
            continue
        for o in col.all_objects:
            if o.name in seen or o.name in exclude:
                continue
            if o.type in ("MESH", "EMPTY"):
                objs.append(o)
                seen.add(o.name)
    # Include parent empties if any child mesh depends on them
    extra = []
    for o in objs:
        p = o.parent
        while p is not None:
            if p.name not in seen and p.name not in exclude:
                extra.append(p)
                seen.add(p.name)
            p = p.parent
    objs.extend(extra)
    return objs


def export_glb_chunk(chunk_name, objs, record_objects_meta):
    """Selects `objs` and exports a Draco-compressed GLB chunk."""
    bpy.ops.object.select_all(action="DESELECT")
    mesh_count = 0
    tri_count = 0
    for o in objs:
        o.select_set(True)
        if o.type == "MESH" and o.data:
            mesh_count += 1
            tri_count += sum(max(1, len(p.vertices) - 2) for p in o.data.polygons)
            if chunk_name != "chunk_03_city_mobile":
                # Record object metadata in manifest
                col_names = [c.name for c in o.users_collection]
                stage, stage_end, xray = classify_object_stage_and_xray(o.name, col_names)
                bbox_world = [o.matrix_world @ Vector(corner) for corner in o.bound_box]
                y_min = round(min(v.z for v in bbox_world), 3)
                y_max = round(max(v.z for v in bbox_world), 3)
                entry = {
                    "chunk": chunk_name,
                    "y_min": y_min,
                    "y_max": y_max,
                    "stage": stage,
                    "xrayGroup": xray,
                }
                if stage_end is not None:
                    entry["stage_end"] = stage_end
                record_objects_meta[o.name] = entry

    if objs:
        bpy.context.view_layer.objects.active = objs[0]

    out_path = os.path.join(CHUNKS_DIR, f"{chunk_name}.glb")
    t0 = time.time()
    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        export_image_format="AUTO",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_materials="EXPORT",
        export_texcoords=True,
        export_normals=True,
        export_animations=False,
        export_cameras=False,
        export_lights=False,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
    )
    sz_bytes = os.path.getsize(out_path)
    print(f"  Exported {chunk_name}.glb: {mesh_count} meshes, ~{tri_count:,} tris, {sz_bytes/1024:.1f} KB ({time.time()-t0:.1f}s)")
    return {
        "file": f"{chunk_name}.glb",
        "url": f"assets/chunks/{chunk_name}.glb",
        "objectsCount": mesh_count,
        "triangles": tri_count,
        "bytes": sz_bytes,
    }


def export_city_mobile_chunk(city_objs, tex_paths):
    """Creates decimated mobile city chunk (<= 120k polys) with 1K ortho textures."""
    print("\n[export] Exporting decimated mobile city chunk (<= 120k polys)...")
    # Swap z16/z18 materials temporarily to 1K mobile JPEGs
    swaps = [
        ("Mat_Satellite_Ortho_z18", tex_paths.get("z18_mobile")),
        ("Mat_Satellite_Ortho_z16", tex_paths.get("z16_mobile")),
    ]
    orig_imgs = {}
    for mname, mob_path in swaps:
        mat = bpy.data.materials.get(mname)
        if mat and mat.node_tree and mob_path and os.path.isfile(mob_path):
            tex = next((n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE"), None)
            if tex:
                orig_imgs[mname] = tex.image
                tex.image = bpy.data.images.load(mob_path, check_existing=True)

    # Exclude redundant flat ground overlays & excess distant traffic clutter on mobile
    mobile_skip_names = {
        "SPB_Olgino_Village_Plots_And_Lanes",
        "SPB_Primorsky_Courtyards_And_Drives",
        "SPB_Park300_Beach_Lamps",
    }
    mobile_keep_cars = {f"SPB_Activity_Car_{i:02d}" for i in range(1, 17)}
    mobile_keep_buses = {f"SPB_Activity_Bus_{i:02d}" for i in range(1, 5)}
    mobile_skip_peds = {
        "SPB_Activity_Pedestrians_Plaza_02",
        "SPB_Activity_Pedestrians_Plaza_03",
        "SPB_Activity_Pedestrians_NorthStairs_02",
        "SPB_Activity_Pedestrians_Begovaya_02",
        "SPB_Activity_Pedestrians_Begovaya_03",
        "SPB_Activity_Pedestrians_Park300_02",
        "SPB_Activity_Pedestrians_Park300_03",
        "SPB_Activity_Pedestrians_Yakhtenny_Arena",
        "SPB_Activity_Pedestrians_Yakhtenny_Arena_02",
    }
    mobile_objs = []
    for o in city_objs:
        if o.name in mobile_skip_names or o.name in mobile_skip_peds:
            continue
        if o.name.startswith("SPB_Activity_Car_") and o.name not in mobile_keep_cars:
            continue
        if o.name.startswith("SPB_Activity_Bus_") and o.name not in mobile_keep_buses:
            continue
        mobile_objs.append(o)

    # Weld vertices on dense multi-island city districts so DECIMATE collapses buildings cleanly
    weld_thresholds = {
        "SPB_Primorsky_Residential_District": 2.2,
        "SPB_Olgino_Lakhta_Cottages": 2.5,
        "Lakhta_Yuntolovo_Olgino_Forests": 4.0,
        "SPB_Coastal_Park_Landscaping": 2.5,
        "SPB_Park300_Trees": 1.8,
        "SPB_City_Horizon_Skyline": 2.0,
    }

    # Decimate heavy city objects temporarily via explicit + automatic ratio by triangle budget
    decimate_ratios = {
        "SPB_Primorsky_Residential_District": 0.03,   # welded -> ~15-25k tris
        "SPB_Olgino_Lakhta_Cottages": 0.03,           # welded -> ~10-18k tris
        "Lakhta_Yuntolovo_Olgino_Forests": 0.03,      # welded -> ~6k tris
        "SPB_Coastal_Park_Landscaping": 0.04,         # welded -> ~5k tris
        "SPB_City_Horizon_Skyline": 0.08,             # ~5k tris
        "Lakhta_Regional_Mainland_32km": 0.05,        # ~4k tris
        "Lakhta_Local_OSM_Streets": 0.06,             # ~4.6k tris
        "Lakhta_Primorskoye_Shosse_And_Barriers": 0.08, # ~4.4k tris
        "Lakhta_Sestroretsk_Railway_And_TPK": 0.08,   # ~4.9k tris
        "Lakhta_Satellite_Terrain_5km_z16": 0.12,     # ~4k tris
        "Lakhta_Satellite_Peninsula_30cm_z18": 0.20,  # ~6.6k tris
        "SPB_Park300_Flag_Islands_And_Piers": 0.10,   # ~4.5k tris
        "SPB_Park300_Trees": 0.08,                    # ~4k tris
        "SPB_ZSD_Marine_Viaduct": 0.08,               # ~5.6k tris
        "SPB_ZSD_Nav_And_Street_Lights": 0.18,        # ~2.3k tris
        "SPB_Metro_Begovaya_LED_Signage": 0.08,       # ~3.8k tris
        "SPB_Gazprom_Arena": 0.25,                    # ~6.5k tris
        "SPB_Waterfront_Piterland_Dome": 0.20,        # ~5.2k tris
        "SPB_Waterfront_Lakhta_Plaza": 0.15,          # ~5.0k tris
        "SPB_Hero_Atlantic_And_TriVetra": 0.22,       # ~4.6k tris
    }
    added_mods = []
    for o in mobile_objs:
        if o.type != "MESH" or not o.data:
            continue
        if o.name.startswith("SPB_Activity_"):
            continue
        if o.name in weld_thresholds:
            wmod = o.modifiers.new("_MobileWeld", "WELD")
            wmod.merge_threshold = weld_thresholds[o.name]
            added_mods.append((o, wmod))
        tris = sum(max(1, len(p.vertices) - 2) for p in o.data.polygons)
        ratio = decimate_ratios.get(o.name)
        if ratio is None and tris > 1800:
            ratio = min(0.55, max(0.05, 1400.0 / tris))
        if ratio is not None and ratio < 0.99:
            mod = o.modifiers.new("_MobileDecimate", "DECIMATE")
            mod.decimate_type = "COLLAPSE"
            mod.ratio = float(ratio)
            added_mods.append((o, mod))

    # Compute post-decimate poly estimate via evaluated depsgraph
    deps = bpy.context.evaluated_depsgraph_get()
    est_tris = 0
    for o in mobile_objs:
        if o.type == "MESH":
            eo = o.evaluated_get(deps)
            m_eval = eo.to_mesh()
            est_tris += sum(max(1, len(p.vertices) - 2) for p in m_eval.polygons)
            eo.to_mesh_clear()

    dummy_meta = {}
    info = export_glb_chunk("chunk_03_city_mobile", mobile_objs, dummy_meta)
    info["triangles"] = est_tris
    print(f"  Mobile city evaluated triangles: {est_tris:,}")

    # Remove temporary decimate modifiers and restore 2K textures
    for o, mod in added_mods:
        o.modifiers.remove(mod)
    for mname, img in orig_imgs.items():
        mat = bpy.data.materials.get(mname)
        if mat and mat.node_tree:
            tex = next((n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE"), None)
            if tex:
                tex.image = img

    return info


# ==============================================================================
# 5. MANIFEST.JSON GENERATION (Y-UP SHAFTS, CRANES, BEACONS, STAGES, PRESETS)
# ==============================================================================

def build_manifest(chunks_info, env_manifest, tex_paths, objects_meta, activity_tracks=None):
    print("\n[export] 5/6 Building manifest.json in Three.js Y-up coordinates...")

    # 1. Zoned Shafts metadata
    shafts_meta = []
    try:
        import lakhta_shafts_and_lifts as lsl
        for sh in lsl.get_zoned_shafts():
            sid = sh["id"] + 1
            cos_r = math.cos(lsl.PLAN_ROT_RAD)
            sin_r = math.sin(lsl.PLAN_ROT_RAD)
            wx = sh["cx"] * cos_r - sh["cy"] * sin_r
            wy = sh["cx"] * sin_r + sh["cy"] * cos_r
            # Find matching cab/cwt/rope names
            cab_matches = [k for k in objects_meta if (k.startswith(f"Lakhta_Elevator_Car_{sid:02d}_") or k.startswith(f"Lakhta_Shafts_Cab_{sid:02d}_"))]
            cwt_matches = [k for k in objects_meta if k.startswith(f"Lakhta_Shafts_Counterweight_{sid:02d}_")]
            shafts_meta.append({
                "id": sid,
                "zone": sh["zone"],
                "schindler_zone": sh["schindler_zone"],
                "cabName": cab_matches[0] if cab_matches else None,
                "cwtName": cwt_matches[0] if cwt_matches else None,
                "ropeCabName": f"Lakhta_Shafts_CarHoistRopes_{sid:02d}",
                "ropeCwtName": f"Lakhta_Shafts_CwtHoistRopes_{sid:02d}",
                "cab_name": cab_matches[0] if cab_matches else None,
                "cwt_name": cwt_matches[0] if cwt_matches else None,
                "car_rope_name": f"Lakhta_Shafts_CarHoistRopes_{sid:02d}",
                "cwt_rope_name": f"Lakhta_Shafts_CwtHoistRopes_{sid:02d}",
                "y_min": round(float(sh["z_travel_min"]), 3),
                "y_max": round(float(sh["z_travel_max"]), 3),
                "machine_room_fl": sh["machine_room_fl"],
                "machine_y": round(float(sh["machine_room_fl"] * FLOOR_HEIGHT), 3),
                "machine_room_y": round(float(sh["machine_room_fl"] * FLOOR_HEIGHT), 3),
                "pos": b2three_pos((wx, wy, sh["z_travel_min"])),
            })
    except Exception as e:
        print(f"  [WARN] Could not load lakhta_shafts_and_lifts: {e}")

    # 2. Cranes metadata
    cranes_meta = []
    for i in range(1, 5):
        prefix = f"Lakhta_Crane_{i}_Liebherr" if i < 4 else "Lakhta_Crane_4_Liebherr_Internal"
        root = bpy.data.objects.get(f"{prefix}_Root")
        slew = bpy.data.objects.get(f"{prefix}_Slew_Deck")
        boom = bpy.data.objects.get(f"{prefix}_Boom")
        if root:
            cranes_meta.append({
                "id": i,
                "rootName": root.name,
                "slewName": slew.name if slew else None,
                "boomName": boom.name if boom else None,
                "pos": b2three_pos(root.matrix_world.translation),
                "topY": round(float(root.matrix_world.translation.z), 3),
            })

    # 3. Beacons metadata
    beacons_meta = []
    for bname in ("Lakhta_Spire_Aviation_Beacon", "Lakhta_Aviation_Obstruction_Beacons", "Lakhta_Spire_Crown_Beacon_Slits"):
        bo = bpy.data.objects.get(bname)
        if bo:
            beacons_meta.append({
                "name": bo.name,
                "pos": b2three_pos(bo.matrix_world.translation),
            })

    # 4. Stages matching lakhta_animation.py
    stages = [
        {"stage": 1, "year": "2012–2015", "label": "Фундамент и свайное поле (264 сваи)", "progressRange": [0.0, 0.20], "frameRange": [1, 90]},
        {"stage": 2, "year": "2015–2016", "label": "Ядро B80, 15 колонн и краны Liebherr", "progressRange": [0.20, 0.45], "frameRange": [91, 210]},
        {"stage": 3, "year": "2016–2017", "label": "Фасад, аутригеры, МФЗ и набережная", "progressRange": [0.45, 0.72], "frameRange": [211, 350]},
        {"stage": 4, "year": "2017–2018", "label": "Корона L87–90 и 118-м шпиль (+462 м)", "progressRange": [0.72, 0.88], "frameRange": [351, 470]},
        {"stage": 5, "year": "2018–2025", "label": "Завершение комплекса, КЗ-2 и подсветка", "progressRange": [0.88, 1.0], "frameRange": [471, 1440]},
    ]

    # 5. Curated collision-verified presets converted from Blender Z-up -> Three.js Y-up
    presets = [
        {
            "id": "overview_bay", "category": "exterior", "label": "Общий вид с залива",
            "pos": b2three_pos((410.0, -540.0, 175.0)), "target": b2three_pos((0.0, 0.0, 155.0)),
            "fov": 45, "stage": 1.0, "time": "day", "xray": "none",
            "chunks": ["chunk_01_tower_exterior", "chunk_02_complex_peninsula"],
        },
        {
            "id": "stage1_foundation", "category": "exterior", "label": "Котлован и фундамент (Этап 1)",
            "pos": b2three_pos((148.0, -112.0, 45.0)), "target": b2three_pos((0.0, 0.0, -4.0)),
            "fov": 44, "stage": 0.12, "time": "day", "xray": "none",
            "chunks": ["chunk_01_tower_exterior", "chunk_02_complex_peninsula"],
        },
        {
            "id": "stage2_core_cranes", "category": "exterior", "label": "Рост ядра и краны (Этап 2)",
            "pos": b2three_pos((195.0, -165.0, 138.0)), "target": b2three_pos((0.0, 0.0, 85.0)),
            "fov": 44, "stage": 0.36, "time": "day", "xray": "none",
            "chunks": ["chunk_01_tower_exterior", "chunk_02_complex_peninsula"],
        },
        {
            "id": "stage3_facade_outriggers", "category": "exterior", "label": "Монтаж фасада и аутригеров (Этап 3)",
            "pos": b2three_pos((-112.0, -145.0, 152.0)), "target": b2three_pos((0.0, 0.0, 135.0)),
            "fov": 46, "stage": 0.62, "time": "day", "xray": "none",
            "chunks": ["chunk_01_tower_exterior", "chunk_02_complex_peninsula"],
        },
        {
            "id": "stage4_crown_spire", "category": "exterior", "label": "Корона и шпиль +462 м (Этап 4)",
            "pos": b2three_pos((-202.0, -200.0, 392.0)), "target": b2three_pos((0.0, 0.0, 365.0)),
            "fov": 45, "stage": 0.84, "time": "sunset", "xray": "none",
            "chunks": ["chunk_01_tower_exterior"],
        },
        {
            "id": "stage5_marina_kz2", "category": "exterior", "label": "Завершённый комплекс и марина КЗ-2 (Этап 5)",
            "pos": b2three_pos((-165.0, -280.0, 115.0)), "target": b2three_pos((-95.0, -20.0, 42.0)),
            "fov": 48, "stage": 1.0, "time": "bluehour", "xray": "none",
            "chunks": ["chunk_01_tower_exterior", "chunk_02_complex_peninsula"],
        },
        {
            "id": "arch_entrance13", "category": "passages", "label": "Арка и Вход №13",
            "pos": b2three_pos((76.5, -4.5, 3.0)), "target": b2three_pos((73.0, 20.0, 3.2)),
            "fov": 58, "stage": 1.0, "xray": "none",
            "chunks": ["chunk_02_complex_peninsula", "chunk_04_interior_public_mfb"],
        },
        {
            "id": "excursion_3f_4f", "category": "passages", "label": "Экскурсионный зал 3F–4F (макет)",
            "pos": b2three_pos((10.1, -22.6, 10.8)), "target": b2three_pos((5.2, -16.5, 10.2)),
            "fov": 56, "stage": 1.0, "xray": "none",
            "chunks": ["chunk_04_interior_public_mfb"],
        },
        {
            "id": "mfb_atrium_planetarium", "category": "passages", "label": "Атриум МФЗ и Планетарий Ø19 м",
            "pos": b2three_pos((-111.5, 8.0, 4.2)), "target": b2three_pos((-93.0, 18.5, 16.5)),
            "fov": 60, "stage": 1.0, "xray": "none",
            "chunks": ["chunk_04_interior_public_mfb"],
        },
        {
            "id": "transformer_hall", "category": "passages", "label": "Зал-трансформер (494 места)",
            "pos": b2three_pos((-172.0, -33.0, 12.0)), "target": b2three_pos((-153.0, -22.0, 12.3)),
            "fov": 62, "stage": 1.0, "xray": "none",
            "chunks": ["chunk_04_interior_public_mfb"],
        },
        {
            "id": "underground_tunnel", "category": "passages", "label": "Подземный тоннель -1",
            "pos": b2three_pos((-94.65, 16.23, -6.4)), "target": b2three_pos((-108.44, 10.7, -7.2)),
            "fov": 60, "stage": 1.0, "xray": "none",
            "chunks": ["chunk_04_interior_public_mfb"],
        },
        {
            "id": "obs_deck_l83", "category": "tower_shafts", "label": "Смотровая площадка L83 (+346 м)",
            "pos": b2three_pos((7.1, -8.7, 346.1)), "target": b2three_pos((11.4, -4.5, 345.4)),
            "fov": 56, "stage": 1.0, "xray": "none",
            "chunks": ["chunk_05_interior_tower_obs"],
        },
        {
            "id": "restaurant_l75", "category": "tower_shafts", "label": "Ресторан L75 (+315 м)",
            "pos": b2three_pos((7.34, 9.74, 312.45)), "target": b2three_pos((5.3, 14.24, 312.0)),
            "fov": 56, "stage": 1.0, "xray": "none",
            "chunks": ["chunk_05_interior_tower_obs"],
        },
        {
            "id": "core_lift_lobby_shafts", "category": "tower_shafts", "label": "Лифтовой холл и шахты ядра",
            "pos": b2three_pos((-26.0, -19.5, 134.5)), "target": b2three_pos((0.0, 0.0, 132.0)),
            "fov": 52, "stage": 1.0, "xray": "core",
            "chunks": ["chunk_05_interior_tower_obs", "chunk_06_core_shafts_lifts", "chunk_shaft_rail_template"],
        },
        {
            "id": "machine_room_l49", "category": "tower_shafts", "label": "Машинное отделение L49 / Аутригер",
            "pos": b2three_pos((-25.3, -25.6, 211.0)), "target": b2three_pos((0.0, 0.0, 209.0)),
            "fov": 54, "stage": 1.0, "xray": "facade",
            "chunks": ["chunk_05_interior_tower_obs", "chunk_06_core_shafts_lifts", "chunk_shaft_rail_template"],
        },
        {
            "id": "spire_spiral_l89", "category": "tower_shafts", "label": "Спиральная лестница шпиля L89",
            "pos": b2three_pos((-13.5, -12.5, 381.5)), "target": b2three_pos((0.0, 0.0, 379.0)),
            "fov": 58, "stage": 1.0, "xray": "none",
            "chunks": ["chunk_05_interior_tower_obs"],
        },
        {
            "id": "metro_begovaya", "category": "exterior", "label": "Метро «Беговая» и Приморский пр.",
            "pos": b2three_pos((1335.0, 145.0, 16.0)), "target": b2three_pos((1385.0, 192.0, 4.0)),
            "fov": 52, "stage": 1.0, "time": "day", "xray": "none",
            "chunks": ["chunk_02_complex_peninsula", "chunk_03_city_desktop"],
        },
        {
            "id": "promenade_waterfront", "category": "passages", "label": "Входная площадь и променад",
            "pos": b2three_pos((136.0, -14.0, 3.0)), "target": b2three_pos((38.0, -14.0, 6.0)),
            "fov": 52, "stage": 1.0, "time": "day", "xray": "none",
            "chunks": ["chunk_01_tower_exterior", "chunk_02_complex_peninsula"],
        },
    ]

    manifest = {
        "version": "1.0.0",
        "coordinateSystem": "three-y-up",
        "floorHeight": FLOOR_HEIGHT,
        "towerHeight": 462.0,
        "chunks": chunks_info,
        "instanced_shafts": "assets/instanced_shafts.json",
        "env": env_manifest,
        "textures": {k: f"assets/textures/{os.path.basename(v)}" for k, v in tex_paths.items() if isinstance(v, str)},
        "stages": stages,
        "shafts": shafts_meta,
        "cranes": cranes_meta,
        "beacons": beacons_meta,
        "presets": presets,
        "objects": objects_meta,
        "activityTracks": activity_tracks or {},
    }
    manifest_path = os.path.join(ASSETS_DIR, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(f"  Saved manifest.json ({os.path.getsize(manifest_path)//1024} KB): {len(objects_meta)} objects, {len(shafts_meta)} shafts, {len(presets)} presets.")
    return manifest


def main():
    t_start = time.time()
    city_mobile_only = "--city-mobile-only" in sys.argv
    print("======================================================================")
    print("LAKHTA CENTER - WEB ASSETS & DRACO GLB EXPORTER")
    print("======================================================================")
    ensure_dirs()

    if city_mobile_only:
        z16_1k = os.path.join(TEX_DIR, "lakhta_ortho_z16_macro_1k.jpg")
        z18_1k = os.path.join(TEX_DIR, "lakhta_ortho_z18_peninsula_1k.jpg")
        reg_tex = os.path.join(TEX_DIR, "lakhta_regional_32km_biome.jpg")
        tex_paths = {
            "z16_mobile": z16_1k,
            "z18_mobile": z18_1k,
            "z16_desktop": os.path.join(TEX_DIR, "lakhta_ortho_z16_macro.jpg"),
            "z18_desktop": os.path.join(TEX_DIR, "lakhta_ortho_z18_peninsula.jpg"),
            "regional_32km": reg_tex,
        }
        convert_all_materials_for_gltf(tex_paths, reuse_bakes=True)
        prepare_scene_for_export()
        city_objs = _gather_collection_objects(CHUNK_COLLECTIONS["chunk_03_city_desktop"])
        mob_info = export_city_mobile_chunk(city_objs, tex_paths)
        manifest_path = os.path.join(ASSETS_DIR, "manifest.json")
        if os.path.isfile(manifest_path):
            with open(manifest_path, "r", encoding="utf-8") as f:
                m = json.load(f)
            m.setdefault("chunks", {})["chunk_03_city_mobile"] = mob_info
            with open(manifest_path, "w", encoding="utf-8") as f:
                json.dump(m, f, ensure_ascii=False, indent=2)
            print(f"  Updated chunk_03_city_mobile in {manifest_path}")
        print(f"\n[SUCCESS] Mobile city fast export finished in {time.time()-t_start:.1f}s")
        return

    env_manifest = export_web_hdris()
    tex_paths, _ = build_ortho_and_biome_textures()
    convert_all_materials_for_gltf(tex_paths)
    activity_tracks = sample_living_city_activity_tracks()
    prepare_scene_for_export()

    print("\n[export] 5/6 Exporting Draco GLB chunks...")
    objects_meta = {}
    chunks_info = {}

    # Instanced shaft rails F01..F34
    tmpl_kb = export_instanced_shafts()
    chunks_info["chunk_shaft_rail_template"] = {
        "file": "chunk_shaft_rail_template.glb",
        "url": "assets/chunks/chunk_shaft_rail_template.glb",
        "objectsCount": 1,
        "triangles": 30240,
        "bytes": os.path.getsize(os.path.join(CHUNKS_DIR, "chunk_shaft_rail_template.glb")),
    }

    # Exclusion set for chunk_06 (F01..F34 rails are handled by instanced_shafts)
    f01_f34_rails = {f"Lakhta_Shafts_Rails_Brackets_F{fl:02d}" for fl in range(1, 35)}

    for cname, cols in CHUNK_COLLECTIONS.items():
        excludes = f01_f34_rails if cname == "chunk_06_core_shafts_lifts" else None
        objs = _gather_collection_objects(cols, exclude_names=excludes)
        # Also attach scene-root Lakhta_Spire_Aviation_Beacon to chunk_01
        if cname == "chunk_01_tower_exterior":
            b_obj = bpy.data.objects.get("Lakhta_Spire_Aviation_Beacon")
            if b_obj and b_obj not in objs:
                objs.append(b_obj)
        chunks_info[cname] = export_glb_chunk(cname, objs, objects_meta)

    # Decimated mobile city chunk
    city_objs = _gather_collection_objects(CHUNK_COLLECTIONS["chunk_03_city_desktop"])
    chunks_info["chunk_03_city_mobile"] = export_city_mobile_chunk(city_objs, tex_paths)

    build_manifest(chunks_info, env_manifest, tex_paths, objects_meta, activity_tracks=activity_tracks)

    print(f"\n[SUCCESS] Full export finished in {time.time()-t_start:.1f}s -> {ASSETS_DIR}")


if __name__ == "__main__":
    main()
