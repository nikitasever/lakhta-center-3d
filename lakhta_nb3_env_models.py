"""
Nano Banana 3 x Open-Scenes 14-Asset Environment Model Suite for Blender 5.3+.

Builds 14 clean, multi-part, millimeter-detailed Blender `bmesh` environment models directly
from the Nano Banana 3 orthographic reference sheets in `nb3_environment_refs/`:
  01. NB3_Park_Lantern_Hero            (nb3_05 panel 01 - fluted cast-iron double-arm LED lantern)
  02. NB3_Granite_Chain_Bollard_Hero   (nb3_05 panel 02 - granite sphere, pedestal, eyelet & 3D chain)
  03. NB3_Waterfront_Bench_And_Bin_Hero(nb3_05 panel 03 - 11-slat larch bench 8mm gaps + perf bin)
  04. NB3_Info_Stele_And_Bollard_Hero  (nb3_05 panel 04 - louvered 3000K bollard + park wayfinding stele)
  05. NB3_Lighthouse_Column_Hero       (nb3_03 full 22m Park 300 Rapakivi granite column & podium)
  06. NB3_Beach_Changing_Cabin_Hero    (nb3_07 panel 01 - 44-slat Scandinavian larch beach cabin)
  07. NB3_Beach_Volleyball_Court_Hero  (nb3_07 panel 02 - posts, winch, 3D net, cables & referee stand)
  08. NB3_Playground_Complex_Hero      (nb3_07 panel 03 - timber tower, stainless slide, swings & net)
  09. NB3_Bay_Sailing_Yacht_Hero       (nb3_07 panel 04 - 11.5m Baltic cruiser w/ teak cockpit & sails)
  10. NB3_Hercules_Wooden_Lighthouse   (nb3_07 panel 05 - timber lattice beacon + mooring bollard/rope)
  11. NB3_SPB_Bus_Stop_Pavilion_Hero   (nb3_08 panel 02 - spider glass stop, LED display, bench & bin)
  12. NB3_SPB_Azure_Bus_Hero           (nb3_08 panel 01 - 12m St. Petersburg azure bus w/ 4mm seams)
  13. NB3_Flagpole_Pavilion_Base_Hero  (nb3_08 panel 03 - circular glass canopy + riprap boulder ring)
  14. NB3_Primorsky_Facade_Bay_Hero    (nb3_01 + nb3_02 - 3D recessed loggias/balconies + RNM PBR)

Every asset passes through the Open-Scenes realism pipeline:
  - Continuous world-meter box UVs + baked 3D bmesh edge wear & cavity (`OS_Wear_Cavity`)
  - Kinematic-safe `geo_imperfections` (`ProtectedZone` locking glass, mounts, bearings & joints)
  - Dielectric-safe PBR shaders (`Metallic 0.04-0.08` on painted steel; bare metal only on convex edges)
  - Nano Banana 3 Macro-Anchored RNM normal maps (`textures_nb3_pbr/*`).

Run standalone to build `assets_nb3_env/lakhta_nb3_env_assets.blend`:
  blender --background --factory-startup --python lakhta_nb3_env_models.py
"""

from __future__ import annotations

import json
import math
import os
import random
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from lakhta_open_scenes_lib import (
    ImperfectionConfig,
    ProtectedZone,
    apply_asset_imperfections,
    bake_bmesh_wear_and_cavity,
    build_open_scenes_material,
    random_fastener_yaw,
)

PBR_MANIFEST_PATH = ROOT / "textures_pbr" / "nb3_rnm" / "nb3_pbr_manifest.json"
ASSETS_BLEND_PATH = ROOT / "assets_nb3_env" / "lakhta_nb3_env_assets.blend"


def load_pbr_manifest() -> dict:
    if PBR_MANIFEST_PATH.exists():
        return json.loads(PBR_MANIFEST_PATH.read_text(encoding="utf-8"))
    return {}


# =============================================================================
# SHARED OPEN-SCENES MATERIAL LIBRARY (Dielectric-safe + NB3 RNM PBR)
# =============================================================================

def create_nb3_material_library() -> Dict[str, bpy.types.Material]:
    mf = load_pbr_manifest()
    mats = {}

    # Painted dark graphite cast iron / architectural steel (DIELECTRIC M=0.06, rich linear charcoal ~#282C32!)
    mats["graphite_steel"] = build_open_scenes_material(
        "NB3_Mat_Graphite_Steel",
        base_color=(0.024, 0.027, 0.032),
        edge_wear_color=(0.34, 0.37, 0.40),
        cavity_color=(0.008, 0.009, 0.011),
        metallic=0.06, edge_metallic=0.88,
        roughness=0.42, edge_roughness=0.22, cavity_roughness=0.84,
        wear_strength=0.38, cavity_strength=0.45, coat_weight=0.10,
        bump_strength=0.07, noise_scale=28.0,
    )

    # Forged cast-iron chain / mooring bollard (deep matte iron oxide + polished wear on chain links)
    mats["cast_iron"] = build_open_scenes_material(
        "NB3_Mat_Cast_Iron",
        base_color=(0.018, 0.019, 0.022),
        edge_wear_color=(0.32, 0.34, 0.36),
        cavity_color=(0.012, 0.008, 0.006),
        metallic=0.12, edge_metallic=0.90,
        roughness=0.56, edge_roughness=0.26, cavity_roughness=0.88,
        wear_strength=0.44, cavity_strength=0.50, coat_weight=0.05,
        bump_strength=0.14, noise_scale=36.0,
    )

    # Brushed stainless steel (slide, stanchions, stele plinth, flagpole ribs)
    mats["stainless"] = build_open_scenes_material(
        "NB3_Mat_Brushed_Stainless",
        base_color=(0.68, 0.71, 0.74),
        edge_wear_color=(0.84, 0.86, 0.89),
        cavity_color=(0.24, 0.26, 0.28),
        metallic=0.92, edge_metallic=0.96,
        roughness=0.24, edge_roughness=0.14, cavity_roughness=0.56,
        wear_strength=0.25, cavity_strength=0.32, coat_weight=0.05,
        bump_strength=0.04, noise_scale=45.0,
    )

    # Patinated Baltic bronze / copper (Lighthouse dome, wind-rose spire, Hercules beacon roof)
    mats["copper_patina"] = build_open_scenes_material(
        "NB3_Mat_Copper_Patina",
        base_color=(0.24, 0.36, 0.31),
        edge_wear_color=(0.56, 0.40, 0.25),
        cavity_color=(0.09, 0.16, 0.14),
        metallic=0.35, edge_metallic=0.88,
        roughness=0.48, edge_roughness=0.22, cavity_roughness=0.82,
        wear_strength=0.45, cavity_strength=0.45, coat_weight=0.06,
        bump_strength=0.10, noise_scale=16.0,
    )

    mats["dark_bronze"] = build_open_scenes_material(
        "NB3_Mat_Dark_Bronze",
        base_color=(0.20, 0.15, 0.10),
        edge_wear_color=(0.62, 0.48, 0.28),
        cavity_color=(0.06, 0.05, 0.04),
        metallic=0.55, edge_metallic=0.92,
        roughness=0.38, edge_roughness=0.18, cavity_roughness=0.75,
        wear_strength=0.45, cavity_strength=0.40, coat_weight=0.08,
        bump_strength=0.08, noise_scale=22.0,
    )

    # Scandinavian thermo-larch wood (rich warm honey-amber larch in linear Cycles!)
    mats["larch_wood"] = build_open_scenes_material(
        "NB3_Mat_Thermo_Larch",
        base_color=(0.34, 0.165, 0.068),
        edge_wear_color=(0.50, 0.30, 0.14),
        cavity_color=(0.11, 0.055, 0.024),
        metallic=0.0, edge_metallic=0.0,
        roughness=0.58, edge_roughness=0.44, cavity_roughness=0.86,
        wear_strength=0.30, cavity_strength=0.42, coat_weight=0.08,
        bump_strength=0.14, noise_scale=22.0,
    )

    # Weathered dark harbor timber (Hercules wooden lighthouse & pilings)
    mats["harbor_timber"] = build_open_scenes_material(
        "NB3_Mat_Harbor_Timber",
        base_color=(0.14, 0.095, 0.062),
        edge_wear_color=(0.28, 0.21, 0.15),
        cavity_color=(0.045, 0.032, 0.022),
        metallic=0.0, edge_metallic=0.0,
        roughness=0.74, edge_roughness=0.58, cavity_roughness=0.92,
        wear_strength=0.36, cavity_strength=0.48, coat_weight=0.02,
        bump_strength=0.18, noise_scale=18.0,
    )

    # Seamless fine-speckled coastal carved granite (zero slab joint lines on curved bollards/spheres!)
    mats["granite_speckle"] = build_open_scenes_material(
        "NB3_Mat_Granite_Speckle",
        base_color=(0.44, 0.45, 0.46),
        edge_wear_color=(0.64, 0.65, 0.66),
        cavity_color=(0.16, 0.17, 0.18),
        metallic=0.0, edge_metallic=0.0,
        roughness=0.64, edge_roughness=0.48, cavity_roughness=0.88,
        wear_strength=0.32, cavity_strength=0.44, coat_weight=0.04,
        bump_strength=0.18, noise_scale=75.0,
    )

    # NB3 RNM Pale Promenade Granite (from NB3 quad TL + 1:1 NB3 normals!)
    mats["granite_pale"] = build_open_scenes_material(
        "NB3_Mat_Granite_Pale_RNM",
        base_color=(0.76, 0.77, 0.78),
        edge_wear_color=(0.86, 0.87, 0.88),
        cavity_color=(0.34, 0.35, 0.36),
        metallic=0.0, edge_metallic=0.0,
        roughness=0.58, edge_roughness=0.45, cavity_roughness=0.86,
        wear_strength=0.34, cavity_strength=0.44, coat_weight=0.04,
        pbr_pack=mf.get("promenade_granite"),
        uv_scale=0.35, normal_strength=0.95,
    )

    # NB3 RNM Rapakivi Red-Brown Carved Granite (Park 300 Lighthouse Column!)
    mats["rapakivi_granite"] = build_open_scenes_material(
        "NB3_Mat_Rapakivi_Granite_RNM",
        base_color=(0.56, 0.34, 0.27),
        edge_wear_color=(0.68, 0.48, 0.39),
        cavity_color=(0.16, 0.11, 0.09),
        metallic=0.0, edge_metallic=0.0,
        roughness=0.68, edge_roughness=0.52, cavity_roughness=0.92,
        wear_strength=0.38, cavity_strength=0.48, coat_weight=0.03,
        pbr_pack=mf.get("rapakivi_granite"),
        uv_scale=0.28, normal_strength=1.15,
    )

    # NB3 RNM Baltic Riprap Boulders (craggy grey-pink granite shore armor)
    mats["boulder_granite"] = build_open_scenes_material(
        "NB3_Mat_Boulder_Granite_RNM",
        base_color=(0.46, 0.44, 0.43),
        edge_wear_color=(0.62, 0.60, 0.58),
        cavity_color=(0.14, 0.14, 0.12),
        metallic=0.0, edge_metallic=0.0,
        roughness=0.76, edge_roughness=0.60, cavity_roughness=0.92,
        wear_strength=0.35, cavity_strength=0.50, coat_weight=0.04,
        pbr_pack=mf.get("promenade_granite"),
        uv_scale=0.45, normal_strength=1.05,
    )

    # Architectural triplex glass (bus stop, flagpole canopy, yacht windows, bus glazing)
    mats["arch_glass"] = build_open_scenes_material(
        "NB3_Mat_Arch_Glass",
        base_color=(0.74, 0.84, 0.88),
        edge_wear_color=(0.86, 0.92, 0.94),
        cavity_color=(0.30, 0.38, 0.42),
        metallic=0.0, edge_metallic=0.0,
        roughness=0.04, edge_roughness=0.04, cavity_roughness=0.08,
        wear_strength=0.0, cavity_strength=0.0, coat_weight=0.50,
        bump_strength=0.0, transmission=0.82, ior=1.52,
    )

    mats["bus_glass"] = build_open_scenes_material(
        "NB3_Mat_Bus_Tinted_Glass",
        base_color=(0.05, 0.08, 0.11),
        edge_wear_color=(0.10, 0.14, 0.18),
        cavity_color=(0.02, 0.03, 0.04),
        metallic=0.05, edge_metallic=0.10,
        roughness=0.05, edge_roughness=0.05, cavity_roughness=0.10,
        wear_strength=0.0, cavity_strength=0.0, coat_weight=0.85,
        bump_strength=0.0, transmission=0.45, ior=1.52,
    )

    # St. Petersburg Azure Bus Paint (#00A8E8 dielectric clearcoated automotive lacquer!)
    mats["spb_azure_paint"] = build_open_scenes_material(
        "NB3_Mat_SPB_Azure_Bus",
        base_color=(0.02, 0.44, 0.78),
        edge_wear_color=(0.12, 0.56, 0.88),
        cavity_color=(0.008, 0.14, 0.28),
        metallic=0.08, edge_metallic=0.35,
        roughness=0.22, edge_roughness=0.14, cavity_roughness=0.58,
        wear_strength=0.20, cavity_strength=0.35, coat_weight=0.85,
        bump_strength=0.02, noise_scale=35.0,
    )

    # Vulcanized rubber (tires, gaskets, bus bumpers - wiki/materials.md R in [0.54..0.84], M=0!)
    mats["rubber_tire"] = build_open_scenes_material(
        "NB3_Mat_Rubber_Tire",
        base_color=(0.045, 0.047, 0.050),
        edge_wear_color=(0.12, 0.12, 0.13),
        cavity_color=(0.02, 0.02, 0.022),
        metallic=0.0, edge_metallic=0.0,
        roughness=0.68, edge_roughness=0.54, cavity_roughness=0.84,
        wear_strength=0.28, cavity_strength=0.40, coat_weight=0.0,
        bump_strength=0.16, noise_scale=55.0,
    )

    # Yacht hull white gelcoat + navy boot stripe + sail cloth + rope
    mats["yacht_gelcoat"] = build_open_scenes_material(
        "NB3_Mat_Yacht_Gelcoat",
        base_color=(0.86, 0.88, 0.90),
        edge_wear_color=(0.92, 0.93, 0.94),
        cavity_color=(0.45, 0.49, 0.53),
        metallic=0.0, edge_metallic=0.0,
        roughness=0.16, edge_roughness=0.12, cavity_roughness=0.45,
        wear_strength=0.14, cavity_strength=0.28, coat_weight=0.75,
        bump_strength=0.02, noise_scale=20.0,
    )

    mats["yacht_navy"] = build_open_scenes_material(
        "NB3_Mat_Yacht_Navy",
        base_color=(0.03, 0.08, 0.22),
        edge_wear_color=(0.10, 0.18, 0.34),
        cavity_color=(0.01, 0.03, 0.09),
        metallic=0.04, edge_metallic=0.12,
        roughness=0.22, edge_roughness=0.16, cavity_roughness=0.50,
        wear_strength=0.18, cavity_strength=0.30, coat_weight=0.65,
        bump_strength=0.02, noise_scale=24.0,
    )

    mats["sail_dacron"] = build_open_scenes_material(
        "NB3_Mat_Sail_Dacron",
        base_color=(0.90, 0.91, 0.89),
        edge_wear_color=(0.95, 0.95, 0.93),
        cavity_color=(0.68, 0.70, 0.71),
        metallic=0.0, edge_metallic=0.0,
        roughness=0.64, edge_roughness=0.58, cavity_roughness=0.78,
        wear_strength=0.12, cavity_strength=0.22, coat_weight=0.0,
        bump_strength=0.06, noise_scale=42.0,
    )

    mats["hemp_rope"] = build_open_scenes_material(
        "NB3_Mat_Hemp_Rope",
        base_color=(0.56, 0.45, 0.30),
        edge_wear_color=(0.68, 0.58, 0.42),
        cavity_color=(0.24, 0.18, 0.11),
        metallic=0.0, edge_metallic=0.0,
        roughness=0.86, edge_roughness=0.78, cavity_roughness=0.95,
        wear_strength=0.22, cavity_strength=0.45, coat_weight=0.0,
        bump_strength=0.22, noise_scale=65.0,
    )

    # EPDM rubber playground mat + volley accent red
    mats["epdm_terracotta"] = build_open_scenes_material(
        "NB3_Mat_EPDM_Terracotta",
        base_color=(0.52, 0.21, 0.14),
        edge_wear_color=(0.62, 0.30, 0.22),
        cavity_color=(0.24, 0.10, 0.07),
        metallic=0.0, edge_metallic=0.0,
        roughness=0.84, edge_roughness=0.74, cavity_roughness=0.94,
        wear_strength=0.20, cavity_strength=0.35, coat_weight=0.0,
        bump_strength=0.18, noise_scale=48.0,
    )

    mats["accent_red"] = build_open_scenes_material(
        "NB3_Mat_Accent_Red",
        base_color=(0.68, 0.08, 0.06),
        edge_wear_color=(0.82, 0.26, 0.22),
        cavity_color=(0.28, 0.03, 0.02),
        metallic=0.04, edge_metallic=0.20,
        roughness=0.36, edge_roughness=0.24, cavity_roughness=0.68,
        wear_strength=0.25, cavity_strength=0.30, coat_weight=0.25,
        bump_strength=0.04, noise_scale=30.0,
    )

    # Warm LED / amber transit display / map graphic
    mats["led_warm"] = build_open_scenes_material(
        "NB3_Mat_LED_Warm_3000K",
        base_color=(0.98, 0.88, 0.70),
        edge_wear_color=(1.0, 0.92, 0.78),
        cavity_color=(0.80, 0.68, 0.48),
        metallic=0.0, edge_metallic=0.0,
        roughness=0.18, wear_strength=0.0, cavity_strength=0.0,
        bump_strength=0.0, emission_color=(1.0, 0.84, 0.56), emission_strength=3.2,
    )

    mats["led_amber_display"] = build_open_scenes_material(
        "NB3_Mat_LED_Amber_Display",
        base_color=(0.06, 0.05, 0.04),
        edge_wear_color=(0.12, 0.10, 0.08),
        cavity_color=(0.02, 0.02, 0.02),
        metallic=0.0, edge_metallic=0.0,
        roughness=0.12, wear_strength=0.0, cavity_strength=0.0,
        coat_weight=0.65, bump_strength=0.0,
        emission_color=(1.0, 0.62, 0.14), emission_strength=2.2,
    )

    mats["map_panel"] = build_open_scenes_material(
        "NB3_Mat_Wayfinding_Map",
        base_color=(0.22, 0.27, 0.30),
        edge_wear_color=(0.35, 0.40, 0.44),
        cavity_color=(0.12, 0.15, 0.18),
        metallic=0.0, edge_metallic=0.0,
        roughness=0.24, wear_strength=0.0, cavity_strength=0.15,
        coat_weight=0.55, bump_strength=0.02,
        emission_color=(0.32, 0.40, 0.46), emission_strength=0.25,
    )

    # NB3 RNM Primorsky Facade materials (from nb3_01 + nb3_02!)
    mats["primorsky_white"] = build_open_scenes_material(
        "NB3_Mat_Primorsky_White_RNM",
        base_color=(0.90, 0.88, 0.84),
        edge_wear_color=(0.95, 0.94, 0.91),
        cavity_color=(0.48, 0.46, 0.43),
        metallic=0.0, edge_metallic=0.0,
        roughness=0.64, edge_roughness=0.52, cavity_roughness=0.88,
        wear_strength=0.25, cavity_strength=0.36, coat_weight=0.02,
        pbr_pack=mf.get("primorsky_white_loggia"),
        uv_scale=0.10, normal_strength=1.10,
    )
    mats["primorsky_brick"] = build_open_scenes_material(
        "NB3_Mat_Primorsky_Brick_RNM",
        base_color=(0.64, 0.36, 0.27),
        edge_wear_color=(0.76, 0.48, 0.38),
        cavity_color=(0.22, 0.12, 0.09),
        metallic=0.0, edge_metallic=0.0,
        roughness=0.72, edge_roughness=0.58, cavity_roughness=0.92,
        wear_strength=0.30, cavity_strength=0.42, coat_weight=0.02,
        pbr_pack=mf.get("primorsky_red_brick"),
        uv_scale=0.10, normal_strength=1.20,
    )
    mats["primorsky_beige"] = build_open_scenes_material(
        "NB3_Mat_Primorsky_Beige_RNM",
        base_color=(0.82, 0.79, 0.72),
        edge_wear_color=(0.90, 0.88, 0.82),
        cavity_color=(0.40, 0.38, 0.34),
        metallic=0.0, edge_metallic=0.0,
        roughness=0.68, edge_roughness=0.54, cavity_roughness=0.88,
        wear_strength=0.26, cavity_strength=0.38, coat_weight=0.02,
        pbr_pack=mf.get("primorsky_beige_panel"),
        uv_scale=0.10, normal_strength=1.10,
    )

    return mats


# =============================================================================
# BMESH GEOMETRY HELPERS (Clean quad bevels, lathes, tubes, chains)
# =============================================================================

def _bm_add_box(bm, center, size, rot=(0.0, 0.0, 0.0), bevel=0.0, segs=2, mat_idx=0):
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    bmesh.ops.scale(bm, vec=Vector(size), verts=verts)
    if bevel > 0.0:
        edges = list({e for v in verts for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=segs, affect="EDGES", clamp_overlap=True)
        verts = list({v for f in bm.faces for v in f.verts})
        # Re-select newly created verts using bounding transform? Safer: create in temp bm!
    # Always build cleanly in isolated sub-bmesh and merge so bevel never touches prior geometry!


def _merge_sub_bm(dst_bm: bmesh.types.BMesh, src_bm: bmesh.types.BMesh, mat_idx: int = 0, smooth: bool = False):
    v_map = {}
    for v in src_bm.verts:
        v_map[v] = dst_bm.verts.new(v.co)
    for f in src_bm.faces:
        try:
            nf = dst_bm.faces.new([v_map[v] for v in f.verts])
            nf.material_index = mat_idx
            nf.smooth = smooth
        except ValueError:
            pass
    src_bm.free()


def add_box(dst_bm, center, size, rot=(0.0, 0.0, 0.0), bevel=0.0, segs=2, mat_idx=0, smooth=False):
    sub = bmesh.new()
    bmesh.ops.create_cube(sub, size=1.0)
    bmesh.ops.scale(sub, vec=Vector(size), verts=sub.verts[:])
    if bevel > 0.0:
        bmesh.ops.bevel(sub, geom=sub.edges[:], offset=bevel, segments=segs, affect="EDGES", clamp_overlap=True)
    m = Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(sub, matrix=m, verts=sub.verts[:])
    _merge_sub_bm(dst_bm, sub, mat_idx=mat_idx, smooth=smooth)


def add_cyl(dst_bm, center, r1, r2, height, segs=16, rot=(0.0, 0.0, 0.0), cap=True, bevel=0.0, mat_idx=0, smooth=True):
    sub = bmesh.new()
    bmesh.ops.create_cone(
        sub, cap_ends=cap, cap_tris=False, segments=segs,
        radius1=r1, radius2=r2, depth=height,
    )
    if bevel > 0.0 and cap:
        cap_edges = [e for e in sub.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4]
        if cap_edges:
            bmesh.ops.bevel(sub, geom=cap_edges, offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    m = Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(sub, matrix=m, verts=sub.verts[:])
    _merge_sub_bm(dst_bm, sub, mat_idx=mat_idx, smooth=smooth)


def add_sphere(dst_bm, center, radius, u_segs=24, v_segs=16, scale=(1.0, 1.0, 1.0), mat_idx=0, smooth=True):
    sub = bmesh.new()
    bmesh.ops.create_uvsphere(sub, u_segments=u_segs, v_segments=v_segs, radius=radius)
    bmesh.ops.scale(sub, vec=Vector(scale), verts=sub.verts[:])
    bmesh.ops.translate(sub, vec=Vector(center), verts=sub.verts[:])
    _merge_sub_bm(dst_bm, sub, mat_idx=mat_idx, smooth=smooth)


def add_tube(dst_bm, points: Sequence[Vector], radius_fn, segs=12, mat_idx=0, smooth=True, cap=True):
    """Sweep a circular cross-section along a 3D polyline with parallel-transport frames."""
    pts = [Vector(p) for p in points]
    if len(pts) < 2:
        return
    sub = bmesh.new()
    rings = []
    prev_t = None
    prev_n = None
    for i, p in enumerate(pts):
        if i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = (pts[i + 1] - pts[i - 1]).normalized()
        if t.length < 1e-6:
            t = Vector((0, 0, 1))
        if prev_n is None:
            ref = Vector((1, 0, 0)) if abs(t.x) < 0.85 else Vector((0, 1, 0))
            n = t.cross(ref).normalized()
        else:
            n = (prev_n - t * prev_n.dot(t))
            n = n.normalized() if n.length > 1e-5 else t.cross(Vector((0, 0, 1))).normalized()
        b = t.cross(n).normalized()
        prev_t, prev_n = t, n
        r = radius_fn(i / max(len(pts) - 1, 1)) if callable(radius_fn) else float(radius_fn)
        ring = []
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            co = p + (n * math.cos(a) + b * math.sin(a)) * r
            ring.append(sub.verts.new(co))
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(segs):
            k2 = (k + 1) % segs
            sub.faces.new([r0[k], r0[k2], r1[k2], r1[k]])
    if cap:
        sub.faces.new(list(reversed(rings[0])))
        sub.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(sub, faces=sub.faces)
    _merge_sub_bm(dst_bm, sub, mat_idx=mat_idx, smooth=smooth)


def add_strut(dst_bm, p0, p1, radius, segs=8, mat_idx=0, smooth=True):
    add_tube(dst_bm, [Vector(p0), Vector(p1)], radius, segs=segs, mat_idx=mat_idx, smooth=smooth)


def add_lathe(dst_bm, profile_rz: Sequence[Tuple[float, float]], segs=24, center=(0.0, 0.0, 0.0), mat_idx=0, smooth=True, cap_top=True, cap_bot=True):
    sub = bmesh.new()
    cx, cy, cz = center
    rings = []
    for r, z in profile_rz:
        ring = []
        rr = max(r, 1e-4)
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            ring.append(sub.verts.new((cx + rr * math.cos(a), cy + rr * math.sin(a), cz + z)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(segs):
            k2 = (k + 1) % segs
            sub.faces.new([r0[k], r0[k2], r1[k2], r1[k]])
    if cap_bot and profile_rz[0][0] > 1e-3:
        sub.faces.new(list(reversed(rings[0])))
    if cap_top and profile_rz[-1][0] > 1e-3:
        sub.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(sub, faces=sub.faces)
    _merge_sub_bm(dst_bm, sub, mat_idx=mat_idx, smooth=smooth)


def add_torus_link(dst_bm, center, major_r, minor_r, rot=(0.0, 0.0, 0.0), stretch_x=1.45, segs_u=14, segs_v=8, mat_idx=0):
    """Build a realistic oval forged anchor chain link."""
    sub = bmesh.new()
    rings = []
    for i in range(segs_u):
        u = 2.0 * math.pi * i / segs_u
        cx = math.cos(u) * major_r * stretch_x
        cy = math.sin(u) * major_r
        tx = -math.sin(u) * major_r * stretch_x
        ty = math.cos(u) * major_r
        t = Vector((tx, ty, 0.0)).normalized()
        n = Vector((ty, -tx, 0.0)).normalized()
        b = Vector((0.0, 0.0, 1.0))
        ring = []
        for j in range(segs_v):
            v = 2.0 * math.pi * j / segs_v
            p = Vector((cx, cy, 0.0)) + (n * math.cos(v) + b * math.sin(v)) * minor_r
            ring.append(sub.verts.new(p))
        rings.append(ring)
    for i in range(segs_u):
        r0 = rings[i]
        r1 = rings[(i + 1) % segs_u]
        for j in range(segs_v):
            j2 = (j + 1) % segs_v
            sub.faces.new([r0[j], r1[j], r1[j2], r0[j2]])
    m = Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(sub, matrix=m, verts=sub.verts[:])
    bmesh.ops.recalc_face_normals(sub, faces=sub.faces)
    _merge_sub_bm(dst_bm, sub, mat_idx=mat_idx, smooth=True)


def add_hex_bolt(dst_bm, center, radius=0.016, height=0.014, yaw=0.0, mat_idx=0):
    add_cyl(dst_bm, center, radius * 1.45, radius * 1.45, height * 0.28, segs=12, rot=(0, 0, yaw), mat_idx=mat_idx, smooth=False)
    add_cyl(dst_bm, (center[0], center[1], center[2] + height * 0.55), radius, radius, height * 0.85, segs=6, rot=(0, 0, yaw), bevel=radius * 0.14, mat_idx=mat_idx, smooth=False)


def _finalize_obj(
    name: str,
    bm: bmesh.types.BMesh,
    col: bpy.types.Collection,
    mat_list: Sequence[bpy.types.Material],
    *,
    uv_scale: float = 0.5,
    imperfection_kind: Optional[str] = None,
    protected_zones: Sequence[ProtectedZone] = (),
    seed: int = 42,
    strength: float = 1.0,
    max_edge_m: float = 0.18,
) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(f"Mesh_{name}")
    bm.to_mesh(me)
    bm.free()
    for m in mat_list:
        me.materials.append(m)
    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)

    # Apply Open-Scenes kinematic-safe imperfections BEFORE baking 3D edge wear!
    if imperfection_kind and strength > 0.0:
        cfg = ImperfectionConfig(seed=seed, strength=strength, max_edge_m=max_edge_m)
        kwargs = {"protected_zones": protected_zones, "cfg": cfg}
        if imperfection_kind == "sheet":
            apply_asset_imperfections(sheet_objs=[obj], **kwargs)
        elif imperfection_kind == "conduit":
            apply_asset_imperfections(conduit_objs=[obj], **kwargs)
        elif imperfection_kind == "hardware":
            apply_asset_imperfections(hardware_objs=[obj], **kwargs)
        elif imperfection_kind == "stone":
            apply_asset_imperfections(stone_objs=[obj], **kwargs)

    bake_bmesh_wear_and_cavity(obj, uv_scale=uv_scale)
    return obj


def _get_or_create_col(name: str, parent=None) -> bpy.types.Collection:
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(col)
    return col


# =============================================================================
# 14 HERO ENVIRONMENT ASSETS (1-to-1 from Nano Banana 3 Orthographic Sheets)
# =============================================================================

def build_01_park_lantern(parent_col, mats) -> bpy.types.Collection:
    """nb3_05 Panel 01: St. Petersburg Double-Arm LED Street Lantern (fluted cast-iron base, 4-bolt flange, finned LED heads)."""
    col = _get_or_create_col("NB3_Asset_01_Park_Lantern", parent_col)
    rng = random.Random(101)
    bm = bmesh.new()
    # mats: [0=graphite_steel, 1=cast_iron, 2=stainless, 3=led_warm, 4=arch_glass]

    # Square chamfered anchor flange + 4 hex bolts with random_fastener_yaw
    add_box(bm, (0, 0, 0.025), (0.44, 0.44, 0.05), bevel=0.010, mat_idx=1)
    for sx in (-0.16, 0.16):
        for sy in (-0.16, 0.16):
            add_hex_bolt(bm, (sx, sy, 0.050), radius=0.018, height=0.022, yaw=random_fastener_yaw(rng), mat_idx=2)

    # Fluted neoclassical cast-iron pedestal base (Z = 0.05 .. 1.38m)
    base_prof = [
        (0.185, 0.05), (0.185, 0.13), (0.155, 0.18), (0.145, 0.25),
        (0.132, 0.96), (0.152, 1.04), (0.125, 1.12), (0.140, 1.20),
        (0.095, 1.32), (0.088, 1.38),
    ]
    add_lathe(bm, base_prof, segs=20, mat_idx=1)
    # 12 vertical raised cast-iron flutes around base shaft
    for fi in range(12):
        ang = 2.0 * math.pi * fi / 12.0
        p0 = (0.142 * math.cos(ang), 0.142 * math.sin(ang), 0.24)
        p1 = (0.130 * math.cos(ang), 0.130 * math.sin(ang), 0.96)
        add_strut(bm, p0, p1, radius=0.014, segs=6, mat_idx=1)

    # Tapered steel mast (Z = 1.38 .. 5.55m) + recessed inspection hatch with 3mm seam
    add_cyl(bm, (0, 0, 3.45), 0.086, 0.056, 4.14, segs=18, mat_idx=0)
    add_box(bm, (0.072, 0.0, 1.85), (0.018, 0.095, 0.36), bevel=0.004, mat_idx=0)
    # Top finial cap & ornamental collar rings
    add_lathe(bm, [(0.068, 5.42), (0.076, 5.48), (0.064, 5.54), (0.052, 5.62), (0.025, 5.72), (0.004, 5.78)], segs=16, mat_idx=1)

    # Twin curved arched arms + scroll under-braces + finned LED luminaire heads
    for side in (-1.0, 1.0):
        arm_pts = []
        brace_pts = []
        for k in range(14):
            t = k / 13.0
            x = side * (0.05 + 1.18 * (t ** 0.85))
            z = 4.68 + 0.86 * math.sin(t * math.pi * 0.56)
            arm_pts.append(Vector((x, 0.0, z)))
            if k <= 9:
                tb = k / 9.0
                xb = side * (0.06 + 0.62 * tb)
                zb = 4.38 + 0.82 * (tb ** 0.72)
                brace_pts.append(Vector((xb, 0.0, zb)))
        add_tube(bm, arm_pts, lambda t: 0.032 * (1.0 - 0.32 * t), segs=10, mat_idx=0)
        add_tube(bm, brace_pts, 0.016, segs=8, mat_idx=0)

        # Finned aerodynamic LED luminaire head
        hx = side * 1.44
        hz = 5.50
        add_box(bm, (hx, 0.0, hz + 0.035), (0.58, 0.24, 0.065), bevel=0.016, mat_idx=0)
        # 7 cooling fins on top of luminaire
        for fy in (-0.09, -0.06, -0.03, 0.0, 0.03, 0.06, 0.09):
            add_box(bm, (hx, fy, hz + 0.074), (0.46, 0.008, 0.020), bevel=0.002, mat_idx=0)
        # Recessed diffuser lens + warm LED emitter
        add_box(bm, (hx, 0.0, hz - 0.003), (0.44, 0.16, 0.012), bevel=0.003, mat_idx=3)
        add_box(bm, (hx, 0.0, hz - 0.010), (0.48, 0.18, 0.008), bevel=0.002, mat_idx=4)

    _finalize_obj(
        "NB3_Park_Lantern_Hero", bm, col,
        [mats["graphite_steel"], mats["cast_iron"], mats["stainless"], mats["led_warm"], mats["arch_glass"]],
        uv_scale=0.6, imperfection_kind="conduit",
        protected_zones=[
            ProtectedZone.aabb((-0.26, -0.26, -0.05), (0.26, 0.26, 0.12), fade=0.04),
            ProtectedZone.aabb((-1.80, -0.20, 5.42), (1.80, 0.20, 5.65), fade=0.05),
        ],
        seed=101, strength=0.85,
    )
    return col


def build_02_granite_chain_bollard(parent_col, mats) -> bpy.types.Collection:
    """nb3_05 Panel 02: Coastal Granite Sphere Bollard on chamfered pedestal with forged eyelet & 3D draped anchor chain."""
    col = _get_or_create_col("NB3_Asset_02_Granite_Chain_Bollard", parent_col)
    bm_stone = bmesh.new()
    bm_iron = bmesh.new()

    # Chamfered granite pedestal (0.62 x 0.62 x 0.24m) + upper bevel plinth
    add_box(bm_stone, (0, 0, 0.10), (0.62, 0.62, 0.20), bevel=0.018, segs=2, mat_idx=0)
    add_box(bm_stone, (0, 0, 0.22), (0.54, 0.54, 0.06), bevel=0.015, segs=2, mat_idx=0)
    # Granite sphere (Ø0.56m seated slightly recessed into pedestal)
    add_sphere(bm_stone, (0, 0, 0.51), 0.28, u_segs=26, v_segs=18, mat_idx=0)

    # Forged iron eyelet flanges on +X and -X sides + draped 3D catenary chain on +X side (2.2m half-span)
    for sx in (-1.0, 1.0):
        add_cyl(bm_iron, (sx * 0.28, 0, 0.51), 0.065, 0.052, 0.036, segs=14, rot=(0, math.pi * 0.5, 0), bevel=0.005, mat_idx=0)
        add_torus_link(bm_iron, (sx * 0.33, 0, 0.51), major_r=0.048, minor_r=0.013, rot=(math.pi * 0.5, 0, 0), stretch_x=1.25, mat_idx=0)

    # 15 linked forged 3D anchor chain links curving gracefully in catenary toward +X (half-span to neighbor)
    span_x = 1.90
    sag = 0.26
    n_links = 17
    for i in range(n_links):
        t = (i + 0.5) / n_links
        x = 0.36 + span_x * t
        z = 0.51 - 4.0 * sag * t * (1.0 - t)
        dz_dx = -4.0 * sag * (1.0 - 2.0 * t) / span_x
        pitch = math.atan(dz_dx)
        roll = (math.pi * 0.5) if (i % 2 == 1) else 0.0
        add_torus_link(bm_iron, (x, 0.0, z), major_r=0.044, minor_r=0.012, rot=(roll, -pitch, 0.0), stretch_x=1.42, segs_u=12, segs_v=6, mat_idx=0)

    _finalize_obj(
        "NB3_Granite_Sphere_Stone", bm_stone, col, [mats["granite_speckle"]],
        uv_scale=0.8, imperfection_kind="stone",
        protected_zones=[ProtectedZone.aabb((-0.35, -0.35, -0.02), (0.35, 0.35, 0.03), fade=0.02)],
        seed=202, strength=0.90,
    )
    _finalize_obj(
        "NB3_Granite_Chain_Iron", bm_iron, col, [mats["cast_iron"]],
        uv_scale=1.2, imperfection_kind="hardware",
        protected_zones=[ProtectedZone.sphere((0.33, 0, 0.51), 0.05, fade=0.02)],
        seed=203, strength=1.0,
    )
    return col


def build_03_waterfront_bench_and_bin(parent_col, mats) -> bpy.types.Collection:
    """nb3_05 Panel 03: Scandinavian 11-slat larch bench (8mm gaps) + matching perforated steel litter bin."""
    col = _get_or_create_col("NB3_Asset_03_Waterfront_Bench_And_Bin", parent_col)
    rng = random.Random(303)
    bm_metal = bmesh.new()
    bm_wood = bmesh.new()

    # 3 folded steel bench legs with anchor feet and stiffener ribs
    for lx in (-0.88, 0.0, 0.88):
        # Foot plate + 2 hex anchor bolts
        add_box(bm_metal, (lx, 0.0, 0.012), (0.09, 0.58, 0.024), bevel=0.004, mat_idx=0)
        for by in (-0.24, 0.24):
            add_hex_bolt(bm_metal, (lx, by, 0.024), radius=0.010, height=0.012, yaw=random_fastener_yaw(rng), mat_idx=1)
        # Trapezoidal leg web + front/rear upright legs + backrest support strut
        add_box(bm_metal, (lx, -0.22, 0.22), (0.055, 0.075, 0.42), bevel=0.006, mat_idx=0)
        add_box(bm_metal, (lx, 0.20, 0.22), (0.055, 0.075, 0.42), bevel=0.006, mat_idx=0)
        add_box(bm_metal, (lx, 0.0, 0.41), (0.055, 0.52, 0.065), bevel=0.006, mat_idx=0)
        add_box(bm_metal, (lx, 0.265, 0.64), (0.050, 0.065, 0.48), rot=(-0.22, 0, 0), bevel=0.006, mat_idx=0)
    # Longitudinal under-seat steel tie bar
    add_box(bm_metal, (0.0, 0.0, 0.36), (1.76, 0.05, 0.04), bevel=0.004, mat_idx=0)

    # 6 warm thermo-larch seat slats (68mm wide, 34mm thick, 8mm physical gaps!)
    for si in range(6):
        sy = -0.21 + si * 0.078
        sz = 0.460 - 0.008 * math.sin(si / 5.0 * math.pi)
        add_box(bm_wood, (0.0, sy, sz), (2.06, 0.068, 0.034), bevel=0.005, segs=2, mat_idx=0)
    # 5 backrest larch slats angled 12.5 deg with 8mm gaps
    for bi in range(5):
        t = bi / 4.0
        by = 0.235 + t * 0.078
        bz = 0.545 + t * 0.315
        add_box(bm_wood, (0.0, by, bz), (2.06, 0.034, 0.066), rot=(-0.22, 0, 0), bevel=0.005, segs=2, mat_idx=0)

    # Companion cylindrical perforated steel litter bin at X = +1.42m
    bx = 1.42
    add_cyl(bm_metal, (bx, 0.0, 0.025), 0.24, 0.24, 0.05, segs=24, bevel=0.006, mat_idx=0)
    add_cyl(bm_metal, (bx, 0.0, 0.36), 0.225, 0.225, 0.62, segs=24, bevel=0.005, mat_idx=0)
    # Recessed perforated band ribs + 2 side posts + domed hood with 4mm gap & ashtray dish
    for zi in range(6):
        add_cyl(bm_metal, (bx, 0.0, 0.14 + zi * 0.09), 0.231, 0.231, 0.012, segs=24, mat_idx=1)
    for sx in (-0.195, 0.195):
        add_box(bm_metal, (bx + sx, 0.0, 0.74), (0.032, 0.065, 0.16), bevel=0.004, mat_idx=0)
    add_lathe(bm_metal, [(0.232, 0.81), (0.240, 0.85), (0.200, 0.89), (0.120, 0.875), (0.005, 0.875)], segs=24, center=(bx, 0, 0), mat_idx=0)

    _finalize_obj(
        "NB3_Bench_Bin_Metal", bm_metal, col, [mats["graphite_steel"], mats["stainless"]],
        uv_scale=0.9, imperfection_kind="sheet",
        protected_zones=[ProtectedZone.aabb((-1.1, -0.35, -0.02), (1.75, 0.35, 0.04), fade=0.02)],
        seed=303, strength=0.75, max_edge_m=0.22,
    )
    _finalize_obj(
        "NB3_Bench_Larch_Slats", bm_wood, col, [mats["larch_wood"]],
        uv_scale=0.8, imperfection_kind="hardware",
        protected_zones=[], seed=304, strength=0.50,
    )
    return col


def build_04_info_stele_and_bollard(parent_col, mats) -> bpy.types.Collection:
    """nb3_05 Panel 04: 3000K Louvered Cylindrical Bollard Light + Park Wayfinding Info Stele."""
    col = _get_or_create_col("NB3_Asset_04_Info_Stele_And_Bollard", parent_col)
    bm = bmesh.new()
    # mats: [0=graphite_steel, 1=stainless, 2=led_warm, 3=arch_glass, 4=map_panel]

    # 1) Cylindrical 3000K Bollard at X = -0.62m
    bx = -0.62
    add_cyl(bm, (bx, 0, 0.018), 0.135, 0.135, 0.036, segs=20, bevel=0.004, mat_idx=0)
    add_cyl(bm, (bx, 0, 0.34), 0.095, 0.095, 0.62, segs=20, mat_idx=0)
    # Recessed luminous 3000K emitter glass cylinder + 5 louver rings + top cap
    add_cyl(bm, (bx, 0, 0.74), 0.072, 0.072, 0.20, segs=18, mat_idx=2)
    for li in range(5):
        add_cyl(bm, (bx, 0, 0.66 + li * 0.040), 0.098, 0.094, 0.012, segs=20, bevel=0.002, mat_idx=0)
    add_cyl(bm, (bx, 0, 0.865), 0.098, 0.092, 0.042, segs=20, bevel=0.006, mat_idx=0)

    # 2) Wayfinding Park Info Stele at X = +0.28m (H = 2.15m)
    sx = 0.28
    add_box(bm, (sx, 0, 0.025), (0.86, 0.30, 0.05), bevel=0.006, mat_idx=1)
    add_box(bm, (sx, 0, 0.19), (0.72, 0.16, 0.30), bevel=0.006, mat_idx=1)
    add_box(bm, (sx, 0, 1.24), (0.74, 0.14, 1.82), bevel=0.008, mat_idx=0)
    # Recessed wayfinding map graphic & flush cover glass on front/back
    for sy in (-0.072, 0.072):
        add_box(bm, (sx, sy, 1.44), (0.60, 0.008, 1.16), mat_idx=4)
        add_box(bm, (sx, sy * 1.07, 1.44), (0.62, 0.006, 1.18), mat_idx=3)

    _finalize_obj(
        "NB3_Info_Stele_And_Bollard_Hero", bm, col,
        [mats["graphite_steel"], mats["stainless"], mats["led_warm"], mats["arch_glass"], mats["map_panel"]],
        uv_scale=0.6, imperfection_kind="sheet",
        protected_zones=[
            ProtectedZone.aabb((sx - 0.35, -0.12, 0.80), (sx + 0.35, 0.12, 2.08), fade=0.03),
            ProtectedZone.cylinder((bx, 0, 0.62), (bx, 0, 0.88), radius=0.11, fade=0.02),
        ],
        seed=404, strength=0.70, max_edge_m=0.28,
    )
    return col


def build_05_lighthouse_column(parent_col, mats) -> bpy.types.Collection:
    """nb3_03: Authentic 22m Park 300-Letiya Rapakivi Granite Lighthouse Column with stepped podium, 3-tier slots, lantern gallery & weathervane spire."""
    col = _get_or_create_col("NB3_Asset_05_Lighthouse_Column", parent_col)
    bm_stone = bmesh.new()
    bm_metal = bmesh.new()
    # bm_stone mats: [0=rapakivi_granite, 1=granite_pale]
    # bm_metal mats: [0=dark_bronze, 1=copper_patina, 2=arch_glass, 3=led_warm]

    # 1) Stepped grey granite circular amphitheater podium (6 concentric steps, R=6.4m -> 3.0m, Z=0..1.55m)
    for si in range(6):
        r_step = 6.40 - si * 0.54
        z0 = si * 0.255
        add_cyl(bm_stone, (0, 0, z0 + 0.13), r_step, r_step - 0.02, 0.26, segs=32, bevel=0.025, mat_idx=1)
    # 4 radial monumental granite cheek walls / buttress ramps framing the stairs
    for ai in range(4):
        ang = ai * math.pi * 0.5 + math.pi * 0.25
        cx, cy = 4.65 * math.cos(ang), 4.65 * math.sin(ang)
        add_box(bm_stone, (cx, cy, 0.82), (3.4, 0.85, 1.50), rot=(0, 0, ang), bevel=0.03, mat_idx=1)

    # 2) Base drum + entrance portal (Z = 1.55 .. 4.95m)
    add_lathe(bm_stone, [
        (2.45, 1.55), (2.45, 2.05), (2.22, 2.25), (2.12, 4.55),
        (2.36, 4.72), (2.36, 4.95), (2.05, 5.15),
    ], segs=28, mat_idx=0)
    # Architectural granite doorway portal on -Y face
    add_box(bm_stone, (0.0, -2.18, 2.95), (1.35, 0.55, 2.35), bevel=0.03, mat_idx=1)
    add_box(bm_metal, (0.0, -2.38, 2.85), (0.92, 0.12, 2.05), bevel=0.015, mat_idx=0)

    # 3) 3 tapered Rapakivi granite shaft tiers (Z = 5.15 .. 17.65m) separated by carved cornice bands
    tier_specs = [
        (5.15, 9.25, 1.98, 1.84),
        (9.55, 13.55, 1.82, 1.68),
        (13.85, 17.65, 1.66, 1.54),
    ]
    for z0, z1, r0, r1 in tier_specs:
        add_cyl(bm_stone, (0, 0, 0.5 * (z0 + z1)), r0, r1, z1 - z0, segs=28, mat_idx=0)
        # Carved grey-granite cornice belt ring above each tier
        add_lathe(bm_stone, [
            (r1, z1 - 0.04), (r1 + 0.18, z1 + 0.06), (r1 + 0.22, z1 + 0.16),
            (r1 + 0.18, z1 + 0.26), (r1 - 0.02, z1 + 0.34),
        ], segs=28, mat_idx=1)
        # 4 deep recessed vertical observation slots per tier (dark interior bronze frame + warm inner accent)
        zm = 0.5 * (z0 + z1)
        rm = 0.5 * (r0 + r1)
        for wi in range(4):
            ang = wi * math.pi * 0.5
            wx, wy = (rm - 0.02) * math.cos(ang), (rm - 0.02) * math.sin(ang)
            add_box(bm_stone, (wx, wy, zm), (0.36, 0.56, 1.38), rot=(0, 0, ang), bevel=0.02, mat_idx=1)
            add_box(bm_metal, ((rm + 0.06) * math.cos(ang), (rm + 0.06) * math.sin(ang), zm), (0.14, 0.34, 1.12), rot=(0, 0, ang), mat_idx=0)

    # 4) Corbelled upper viewing gallery cornice (Z = 17.65 .. 18.65m)
    add_lathe(bm_stone, [
        (1.54, 17.65), (1.72, 17.95), (2.15, 18.28), (2.32, 18.42),
        (2.32, 18.62), (2.18, 18.68),
    ], segs=28, mat_idx=1)
    # 16 carved stone corbel brackets beneath cornice
    for ci in range(16):
        ang = 2.0 * math.pi * ci / 16.0
        add_box(bm_stone, (1.82 * math.cos(ang), 1.82 * math.sin(ang), 18.08), (0.52, 0.18, 0.42), rot=(0, -0.35, ang), bevel=0.02, mat_idx=1)

    # 5) Gallery railing (24 posts + top/mid bronze handrails), glazed lantern room & patinated copper dome + wind-rose spire (to Z = 22.4m)
    r_rail = 2.16
    for ri in range(24):
        a0 = 2.0 * math.pi * ri / 24.0
        a1 = 2.0 * math.pi * ((ri + 1) % 24) / 24.0
        add_strut(bm_metal, (r_rail * math.cos(a0), r_rail * math.sin(a0), 18.64), (r_rail * math.cos(a0), r_rail * math.sin(a0), 19.68), 0.028, segs=6, mat_idx=0)
        add_strut(bm_metal, (r_rail * math.cos(a0), r_rail * math.sin(a0), 19.68), (r_rail * math.cos(a1), r_rail * math.sin(a1), 19.68), 0.036, segs=6, mat_idx=0)
        add_strut(bm_metal, (r_rail * math.cos(a0), r_rail * math.sin(a0), 19.16), (r_rail * math.cos(a1), r_rail * math.sin(a1), 19.16), 0.022, segs=6, mat_idx=0)

    # Glazed lantern room + 12 bronze mullions + warm beacon lens core
    add_cyl(bm_metal, (0, 0, 19.48), 1.32, 1.32, 1.56, segs=24, mat_idx=2)
    add_cyl(bm_metal, (0, 0, 19.48), 0.72, 0.72, 1.15, segs=16, mat_idx=3)
    for mi in range(12):
        ang = 2.0 * math.pi * mi / 12.0
        add_strut(bm_metal, (1.35 * math.cos(ang), 1.35 * math.sin(ang), 18.66), (1.35 * math.cos(ang), 1.35 * math.sin(ang), 20.28), 0.042, segs=6, mat_idx=0)

    # Patinated copper lantern cupola + bronze weathervane spire + N/E/S/W compass rose
    add_lathe(bm_metal, [
        (1.52, 20.26), (1.56, 20.36), (1.36, 20.52), (1.05, 20.92),
        (0.55, 21.28), (0.24, 21.48), (0.14, 21.62), (0.04, 21.75),
    ], segs=24, mat_idx=1)
    add_cyl(bm_metal, (0, 0, 22.55), 0.045, 0.018, 1.70, segs=10, mat_idx=0)
    add_sphere(bm_metal, (0, 0, 21.85), 0.16, mat_idx=0)
    # Compass crossbars & weathervane arrow
    add_strut(bm_metal, (-0.75, 0, 22.35), (0.75, 0, 22.35), 0.022, segs=6, mat_idx=0)
    add_strut(bm_metal, (0, -0.75, 22.35), (0, 0.75, 22.35), 0.022, segs=6, mat_idx=0)
    add_box(bm_metal, (0.0, 0.0, 22.92), (1.28, 0.04, 0.24), bevel=0.008, mat_idx=0)

    _finalize_obj(
        "NB3_Lighthouse_Column_Stone", bm_stone, col, [mats["rapakivi_granite"], mats["granite_pale"]],
        uv_scale=0.35, imperfection_kind="stone",
        protected_zones=[ProtectedZone.aabb((-7.0, -7.0, -0.05), (7.0, 7.0, 0.08), fade=0.05)],
        seed=505, strength=0.80,
    )
    _finalize_obj(
        "NB3_Lighthouse_Column_Metal", bm_metal, col,
        [mats["dark_bronze"], mats["copper_patina"], mats["arch_glass"], mats["led_warm"]],
        uv_scale=0.6, imperfection_kind="hardware",
        protected_zones=[ProtectedZone.cylinder((0, 0, 18.6), (0, 0, 20.3), radius=1.42, fade=0.05)],
        seed=506, strength=0.75,
    )
    return col


def build_06_beach_changing_cabin(parent_col, mats) -> bpy.types.Collection:
    """nb3_07 Panel 01: Scandinavian Larch-Slat Beach Changing Cabin (44 individual slats, deck, bench & pitched roof)."""
    col = _get_or_create_col("NB3_Asset_06_Beach_Changing_Cabin", parent_col)
    bm_wood = bmesh.new()
    bm_metal = bmesh.new()

    # Raised timber deck floor planks + entrance step
    for fi in range(14):
        fy = -1.20 + fi * 0.185
        add_box(bm_wood, (0.0, fy, 0.14), (2.25, 0.165, 0.045), bevel=0.005, mat_idx=0)
    add_box(bm_wood, (0.0, -1.52, 0.07), (2.25, 0.36, 0.045), bevel=0.005, mat_idx=0)
    for sx in (-1.02, 0.0, 1.02):
        add_box(bm_wood, (sx, -0.05, 0.06), (0.09, 2.75, 0.10), bevel=0.005, mat_idx=0)

    # 6 structural timber corner/center posts + roof ridge & eaves beams
    for sx in (-1.04, 1.04):
        for sy in (-1.12, 0.0, 1.12):
            add_box(bm_wood, (sx, sy, 1.24), (0.095, 0.095, 2.20), bevel=0.006, mat_idx=0)
        add_box(bm_wood, (sx, 0.0, 2.34), (0.095, 2.42, 0.095), bevel=0.006, mat_idx=0)
    add_box(bm_wood, (0.0, 0.0, 2.84), (0.10, 2.46, 0.12), bevel=0.006, mat_idx=0)

    # 44 vertical larch slats with physical ventilation gaps on side & back walls + privacy screen front
    for sy_i in range(16):
        sy = -1.04 + sy_i * 0.138
        for sx in (-1.06, 1.06):
            add_box(bm_wood, (sx, sy, 1.24), (0.036, 0.088, 2.12), bevel=0.004, mat_idx=0)
    for sx_i in range(15):
        sx = -0.98 + sx_i * 0.14
        add_box(bm_wood, (sx, 1.14, 1.24), (0.088, 0.036, 2.12), bevel=0.004, mat_idx=0)
        # Front privacy screen covers left half (doorway open on right!)
        if sx < 0.05:
            add_box(bm_wood, (sx, -1.14, 1.24), (0.088, 0.036, 2.12), bevel=0.004, mat_idx=0)

    # Pitched slatted roof rafters (both slopes forming proper ^ gable!)
    for side in (-1.0, 1.0):
        ang_r = side * 0.44
        for ri in range(16):
            ry = -1.14 + ri * 0.152
            add_box(bm_wood, (side * 0.56, ry, 2.58), (1.28, 0.105, 0.042), rot=(0, ang_r, 0), bevel=0.004, mat_idx=0)

    # Interior changing bench + 2 stainless steel hooks
    add_box(bm_wood, (0.0, 0.86, 0.52), (1.92, 0.34, 0.045), bevel=0.005, mat_idx=0)
    for hx in (-0.42, 0.42):
        add_cyl(bm_metal, (hx, 1.06, 1.65), 0.012, 0.012, 0.08, segs=8, rot=(math.pi * 0.5, 0, 0), mat_idx=0)

    _finalize_obj("NB3_Beach_Cabin_Wood", bm_wood, col, [mats["larch_wood"]], uv_scale=0.65, imperfection_kind="hardware", seed=606, strength=0.60)
    _finalize_obj("NB3_Beach_Cabin_Hardware", bm_metal, col, [mats["stainless"]], uv_scale=1.0)
    return col


def build_07_beach_volleyball_court(parent_col, mats) -> bpy.types.Collection:
    """nb3_07 Panel 02: Beach Volleyball Court (steel posts, ratchet winch, 3D net, guy cables, referee stand & court lines)."""
    col = _get_or_create_col("NB3_Asset_07_Beach_Volleyball_Court", parent_col)
    bm_steel = bmesh.new()
    bm_net = bmesh.new()
    bm_red = bmesh.new()

    # Twin steel net posts at X = +/- 4.85m, H = 2.62m + base flanges + guy-wire tension cables
    for sx in (-4.85, 4.85):
        add_cyl(bm_steel, (sx, 0, 0.03), 0.22, 0.22, 0.06, segs=16, bevel=0.008, mat_idx=0)
        add_cyl(bm_steel, (sx, 0, 1.32), 0.055, 0.050, 2.64, segs=14, mat_idx=0)
        # Dual diagonal guy tension cables anchored to ground stakes
        for gy in (-1.2, 1.2):
            add_strut(bm_steel, (sx, 0, 2.38), (sx + math.copysign(1.45, sx), gy, 0.02), 0.008, segs=6, mat_idx=0)
            add_cyl(bm_steel, (sx + math.copysign(1.45, sx), gy, 0.06), 0.025, 0.015, 0.14, segs=8, mat_idx=0)
    # Tension ratchet winch drum & crank on left post
    add_box(bm_steel, (-4.96, 0, 1.18), (0.14, 0.12, 0.18), bevel=0.01, mat_idx=0)
    add_cyl(bm_steel, (-5.06, 0, 1.18), 0.055, 0.055, 0.08, segs=12, rot=(0, math.pi * 0.5, 0), mat_idx=0)

    # 3D Volleyball Net (9.5m wide, Z = 1.43 .. 2.43m): top/bottom white canvas tape + real 3D mesh strands!
    add_box(bm_net, (0, 0, 2.42), (9.60, 0.022, 0.075), bevel=0.004, mat_idx=0)
    add_box(bm_net, (0, 0, 1.44), (9.60, 0.018, 0.055), bevel=0.004, mat_idx=0)
    for row in range(7):
        z = 1.48 + row * (0.90 / 6.0)
        add_strut(bm_net, (-4.75, 0, z), (4.75, 0, z), 0.006, segs=4, mat_idx=0)
    for col_i in range(32):
        x = -4.75 + col_i * (9.50 / 31.0)
        add_strut(bm_net, (x, 0, 1.44), (x, 0, 2.42), 0.005, segs=4, mat_idx=0)
    # Red boundary fiberglass antennas + court boundary tape lines (8m x 16m)
    for ax in (-4.0, 4.0):
        add_cyl(bm_red, (ax, 0, 2.58), 0.012, 0.012, 1.80, segs=8, mat_idx=0)
    # Sand court boundary tape
    add_box(bm_red, (0, -8.0, 0.012), (8.08, 0.08, 0.015), mat_idx=0)
    add_box(bm_red, (0, 8.0, 0.012), (8.08, 0.08, 0.015), mat_idx=0)
    add_box(bm_red, (-4.0, 0, 0.012), (0.08, 16.08, 0.015), mat_idx=0)
    add_box(bm_red, (4.0, 0, 0.012), (0.08, 16.08, 0.015), mat_idx=0)

    # Steel referee stand beside right post (X = +5.65m)
    rx = 5.65
    for sx in (-0.34, 0.34):
        for sy in (-0.38, 0.38):
            add_strut(bm_steel, (rx + sx, sy, 0.0), (rx + sx * 0.72, sy * 0.78, 1.85), 0.022, segs=6, mat_idx=0)
    for rung in range(5):
        z = 0.32 + rung * 0.32
        add_strut(bm_steel, (rx - 0.30, -0.34, z), (rx + 0.30, -0.34, z), 0.015, segs=6, mat_idx=0)
    add_box(bm_steel, (rx, 0.0, 1.48), (0.62, 0.62, 0.04), bevel=0.005, mat_idx=0)
    add_box(bm_red, (rx, 0.14, 2.02), (0.50, 0.44, 0.05), bevel=0.008, mat_idx=0)

    _finalize_obj("NB3_Volleyball_Steel", bm_steel, col, [mats["stainless"]], uv_scale=0.8, imperfection_kind="conduit", seed=707, strength=0.65)
    _finalize_obj("NB3_Volleyball_Net", bm_net, col, [mats["sail_dacron"]], uv_scale=1.0)
    _finalize_obj("NB3_Volleyball_Accents", bm_red, col, [mats["accent_red"]], uv_scale=0.8)
    return col


def build_08_playground_complex(parent_col, mats) -> bpy.types.Collection:
    """nb3_07 Panel 03: Park 300 Timber Playground (tower, pitched roof, stainless steel wave slide, A-frame swings, rope net & EPDM pad)."""
    col = _get_or_create_col("NB3_Asset_08_Playground_Complex", parent_col)
    bm_wood = bmesh.new()
    bm_steel = bmesh.new()
    bm_rope = bmesh.new()
    bm_epdm = bmesh.new()

    # Rounded terracotta EPDM safety rubber pad (11.5m x 6.5m)
    add_box(bm_epdm, (0.0, 0.0, 0.03), (11.5, 6.5, 0.06), bevel=0.02, mat_idx=0)

    # Central timber tower (1.8m x 1.8m, platform Z=1.55m, roof ridge Z=3.85m)
    for sx in (-0.88, 0.88):
        for sy in (-0.88, 0.88):
            add_box(bm_wood, (sx, sy, 1.62), (0.14, 0.14, 3.24), bevel=0.010, mat_idx=0)
    add_box(bm_wood, (0, 0, 1.54), (1.92, 1.92, 0.10), bevel=0.010, mat_idx=0)
    # Protective railing pickets on front & back
    for bi in range(7):
        bx = -0.78 + bi * 0.26
        add_box(bm_wood, (bx, 0.88, 2.02), (0.07, 0.04, 0.88), bevel=0.005, mat_idx=0)
    add_box(bm_wood, (0.0, 0.88, 2.46), (1.88, 0.08, 0.06), bevel=0.006, mat_idx=0)
    # Pitched timber gable roof (proper ^ peak!)
    for side in (-1.0, 1.0):
        add_box(bm_wood, (side * 0.58, 0.0, 3.46), (1.42, 2.25, 0.075), rot=(0, side * 0.52, 0), bevel=0.008, mat_idx=0)

    # Curved brushed-stainless wave slide descending toward +X (X = +0.92 .. +3.95m)
    slide_pts = []
    for k in range(16):
        t = k / 15.0
        sx = 0.92 + 3.05 * t
        sz = 1.54 * (1.0 - t) ** 1.35 + 0.12 * math.sin(t * math.pi * 2.0) * (1.0 - t) + 0.18
        slide_pts.append((sx, sz))
    for k in range(len(slide_pts) - 1):
        x0, z0 = slide_pts[k]
        x1, z1 = slide_pts[k + 1]
        dx, dz = x1 - x0, z1 - z0
        seg_l = math.hypot(dx, dz) + 0.02
        pitch = -math.atan2(dz, dx)
        mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        add_box(bm_steel, (mx, 0.0, mz), (seg_l, 0.62, 0.035), rot=(0, pitch, 0), bevel=0.005, mat_idx=0)
        for sy in (-0.31, 0.31):
            add_box(bm_steel, (mx, sy, mz + 0.10), (seg_l, 0.035, 0.22), rot=(0, pitch, 0), bevel=0.005, mat_idx=0)

    # A-frame timber swing set extending to -X (X = -0.95 .. -4.45m) with twin steel chains & rubber seats
    add_box(bm_wood, (-2.65, 0.0, 2.68), (3.70, 0.14, 0.16), bevel=0.012, mat_idx=0)
    for sy in (-1.05, 1.05):
        add_strut(bm_wood, (-4.35, sy, 0.02), (-4.35, 0.0, 2.72), 0.075, segs=8, mat_idx=0)
    for sw_x in (-2.05, -3.35):
        for dx_c in (-0.24, 0.24):
            add_strut(bm_steel, (sw_x + dx_c, 0.0, 2.66), (sw_x + dx_c, 0.0, 0.62), 0.012, segs=6, mat_idx=0)
        add_box(bm_epdm, (sw_x, 0.0, 0.58), (0.54, 0.22, 0.045), bevel=0.008, mat_idx=0)

    # Sloped rope climbing net on -Y face
    for sy_i in range(6):
        t = sy_i / 5.0
        y = -0.92 - 1.10 * (1.0 - t)
        z = 0.12 + 1.42 * t
        add_strut(bm_rope, (-0.75, y, z), (0.75, y, z), 0.016, segs=6, mat_idx=0)
    for sx_i in range(6):
        x = -0.72 + sx_i * 0.288
        add_strut(bm_rope, (x, -2.02, 0.12), (x, -0.92, 1.54), 0.016, segs=6, mat_idx=0)

    _finalize_obj("NB3_Playground_Timber", bm_wood, col, [mats["larch_wood"]], uv_scale=0.55, imperfection_kind="hardware", seed=808, strength=0.65)
    _finalize_obj("NB3_Playground_Steel", bm_steel, col, [mats["stainless"]], uv_scale=0.8, imperfection_kind="sheet", seed=809, strength=0.45, max_edge_m=0.35)
    _finalize_obj("NB3_Playground_Rope", bm_rope, col, [mats["hemp_rope"]], uv_scale=1.2)
    _finalize_obj("NB3_Playground_EPDM", bm_epdm, col, [mats["epdm_terracotta"]], uv_scale=0.35)
    return col


def build_09_bay_sailing_yacht(parent_col, mats) -> bpy.types.Collection:
    """nb3_07 Panel 04: 11.5m Baltic Cruising Sailing Yacht (lofted hull, boot stripe, teak cockpit, helm, cabin windows, stanchions, mast, spreaders, battened sails & keel)."""
    col = _get_or_create_col("NB3_Asset_09_Bay_Sailing_Yacht", parent_col)
    bm_hull = bmesh.new()
    bm_sail = bmesh.new()
    bm_rig = bmesh.new()
    # bm_hull mats: [0=yacht_gelcoat, 1=yacht_navy, 2=larch_wood, 3=bus_glass]

    # Lofted 11.5m hull along X (-5.75m stern -> +5.75m bow)
    stations = [
        (-5.75, 1.22, 0.08, 1.18),
        (-4.40, 1.62, -0.22, 1.20),
        (-2.20, 1.86, -0.44, 1.24),
        ( 0.00, 1.92, -0.52, 1.28),
        ( 2.20, 1.65, -0.42, 1.36),
        ( 4.10, 0.98, -0.22, 1.48),
        ( 5.45, 0.24,  0.04, 1.62),
        ( 5.85, 0.02,  0.22, 1.68),
    ]
    sub = bmesh.new()
    ring_verts = []
    for x, beam, z_bot, z_top in stations:
        # 9-point smooth U-profile from port gunwale -> keel -> starboard gunwale
        prof = [
            (-beam, z_top),
            (-beam * 0.98, 0.55 * z_top + 0.45 * z_bot),
            (-beam * 0.80, 0.22 * z_top + 0.78 * z_bot),
            (-beam * 0.38, z_bot + 0.06),
            (0.0, z_bot),
            (beam * 0.38, z_bot + 0.06),
            (beam * 0.80, 0.22 * z_top + 0.78 * z_bot),
            (beam * 0.98, 0.55 * z_top + 0.45 * z_bot),
            (beam, z_top),
        ]
        ring_verts.append([sub.verts.new((x, y, z)) for y, z in prof])
    for i in range(len(ring_verts) - 1):
        r0, r1 = ring_verts[i], ring_verts[i + 1]
        for k in range(len(r0) - 1):
            f = sub.faces.new([r0[k], r0[k + 1], r1[k + 1], r1[k]])
            f.smooth = True
            # Lower waterline boot stripe gets navy material (mat_idx=1)
            f.material_index = 1 if (k in (2, 3, 4, 5)) else 0
        # Deck cap strip (teak deck = mat_idx=2)
        fd = sub.faces.new([r0[-1], r0[0], r1[0], r1[-1]])
        fd.material_index = 2
    # Transom stern close
    ft = sub.faces.new(list(reversed(ring_verts[0])))
    ft.material_index = 0
    bmesh.ops.recalc_face_normals(sub, faces=sub.faces)
    # Preserve per-face material indices during merge
    v_map = {v: bm_hull.verts.new(v.co) for v in sub.verts}
    for f in sub.faces:
        try:
            nf = bm_hull.faces.new([v_map[v] for v in f.verts])
            nf.material_index = f.material_index
            nf.smooth = f.smooth
        except ValueError:
            pass
    sub.free()

    # Fin keel + rudder beneath waterline
    add_box(bm_hull, (-0.15, 0.0, -1.25), (1.75, 0.24, 1.75), rot=(0, 0.16, 0), bevel=0.06, mat_idx=1, smooth=True)
    add_box(bm_hull, (-4.55, 0.0, -0.82), (0.62, 0.12, 1.15), rot=(0, 0.12, 0), bevel=0.03, mat_idx=1, smooth=True)

    # Raised coachroof cabin + dark tinted wrap-around portlights + helm wheel
    add_box(bm_hull, (0.35, 0.0, 1.56), (4.60, 2.30, 0.56), bevel=0.14, segs=3, mat_idx=0, smooth=True)
    for sy in (-1.15, 1.15):
        add_box(bm_hull, (0.45, sy, 1.60), (3.10, 0.06, 0.24), bevel=0.02, mat_idx=3)
    # Cockpit coaming & steering pedestal + stainless helm wheel
    add_box(bm_hull, (-3.45, -1.25, 1.38), (2.70, 0.34, 0.28), bevel=0.04, mat_idx=0)
    add_box(bm_hull, (-3.45,  1.25, 1.38), (2.70, 0.34, 0.28), bevel=0.04, mat_idx=0)
    add_cyl(bm_rig, (-4.35, 0.0, 1.58), 0.09, 0.07, 0.72, segs=12, mat_idx=0)
    add_torus_link(bm_rig, (-4.48, 0.0, 1.88), major_r=0.46, minor_r=0.022, rot=(0, math.pi * 0.5, 0), stretch_x=1.0, segs_u=18, segs_v=8, mat_idx=0)

    # Stainless pulpit, stanchions & lifelines
    st_pts_l = [(-5.4, -1.24, 1.88), (-3.0, -1.68, 1.90), (0.0, -1.86, 1.92), (3.0, -1.35, 2.02), (5.5, -0.22, 2.26)]
    st_pts_r = [(x, -y, z) for x, y, z in st_pts_l]
    for pts_s in (st_pts_l, st_pts_r):
        add_tube(bm_rig, pts_s, 0.015, segs=6, mat_idx=0)
        for p in pts_s:
            add_strut(bm_rig, (p[0], p[1], p[2] - 0.64), p, 0.016, segs=6, mat_idx=0)

    # Tapered aluminum mast (H = 14.2m), twin spreaders, boom, shrouds & stays
    add_cyl(bm_rig, (0.65, 0.0, 8.35), 0.11, 0.065, 13.8, segs=14, mat_idx=0)
    add_strut(bm_rig, (0.65, 0.0, 2.38), (-4.15, 0.0, 2.28), 0.068, segs=10, mat_idx=0)  # boom
    for sp_z, sp_w in ((6.8, 1.45), (10.6, 1.05)):
        add_strut(bm_rig, (0.65, -sp_w, sp_z), (0.65, sp_w, sp_z), 0.032, segs=8, mat_idx=0)
    # Forestay, backstay & shrouds
    add_strut(bm_rig, (0.65, 0.0, 15.1), (5.75, 0.0, 1.66), 0.012, segs=6, mat_idx=0)
    add_strut(bm_rig, (0.65, 0.0, 15.1), (-5.65, 0.0, 1.24), 0.012, segs=6, mat_idx=0)
    for sy in (-1.82, 1.82):
        add_strut(bm_rig, (0.65, 0.0, 14.8), (0.40, sy, 1.32), 0.012, segs=6, mat_idx=0)

    # Wind-cambered Mainsail & Jib (clean subdivided curved surfaces with realistic camber!)
    def _add_cambered_sail(p_top, p_tack, p_clew, camber=0.42, segs_u=8, segs_v=12):
        sub_s = bmesh.new()
        grid = []
        for iv in range(segs_v + 1):
            v = iv / segs_v
            p_luff = Vector(p_tack).lerp(Vector(p_top), v)
            p_leech = Vector(p_clew).lerp(Vector(p_top), v)
            row = []
            for iu in range(segs_u + 1):
                u = iu / segs_u
                p = p_luff.lerp(p_leech, u)
                # Realistic aerodynamic wind belly
                belly = camber * math.sin(u * math.pi) * (1.0 - 0.65 * v)
                p.y += belly
                row.append(sub_s.verts.new(p))
            grid.append(row)
        for iv in range(segs_v):
            for iu in range(segs_u):
                f = sub_s.faces.new([grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]])
                f.smooth = True
        bmesh.ops.recalc_face_normals(sub_s, faces=sub_s.faces)
        _merge_sub_bm(bm_sail, sub_s, mat_idx=0, smooth=True)

    _add_cambered_sail((0.55, 0.0, 14.85), (0.55, 0.0, 2.45), (-4.05, 0.0, 2.34), camber=0.52)
    _add_cambered_sail((0.75, 0.0, 14.70), (5.55, 0.0, 1.72), (0.85, 0.0, 2.15), camber=0.40)

    _finalize_obj(
        "NB3_Yacht_Hull_And_Cabin", bm_hull, col,
        [mats["yacht_gelcoat"], mats["yacht_navy"], mats["larch_wood"], mats["bus_glass"]],
        uv_scale=0.35, imperfection_kind="sheet",
        protected_zones=[ProtectedZone.aabb((-2.5, -1.5, 1.3), (3.0, 1.5, 2.0), fade=0.08)],
        seed=909, strength=0.35, max_edge_m=0.80,
    )
    _finalize_obj("NB3_Yacht_Rigging_Stainless", bm_rig, col, [mats["stainless"]], uv_scale=0.8)
    _finalize_obj("NB3_Yacht_Sails", bm_sail, col, [mats["sail_dacron"]], uv_scale=0.35)
    return col


def build_10_hercules_wooden_lighthouse(parent_col, mats) -> bpy.types.Collection:
    """nb3_07 Panel 05: Hercules Yacht Club Wooden Lattice Lighthouse Tower + Cast-Iron Mooring Bollard with Coiled Rope."""
    col = _get_or_create_col("NB3_Asset_10_Hercules_Wooden_Lighthouse", parent_col)
    bm_wood = bmesh.new()
    bm_metal = bmesh.new()
    bm_rope = bmesh.new()
    # bm_metal mats: [0=cast_iron, 1=copper_patina, 2=arch_glass, 3=led_warm]

    # Timber piling platform base (Z = -1.2 .. +0.35m)
    for px in (-1.55, 0.0, 1.55):
        for py in (-1.55, 0.0, 1.55):
            add_cyl(bm_wood, (px, py, -0.45), 0.16, 0.15, 1.50, segs=10, mat_idx=0)
    for di in range(14):
        dy = -1.65 + di * 0.255
        add_box(bm_wood, (0.0, dy, 0.34), (3.60, 0.22, 0.08), bevel=0.008, mat_idx=0)

    # 4 battered heavy timber corner legs (Z = 0.38 .. 6.40m, tapering from +/-1.38m to +/-0.92m)
    def _leg_pt(sx, sy, t):
        w = 1.38 * (1.0 - t) + 0.92 * t
        return Vector((sx * w, sy * w, 0.38 + 6.02 * t))

    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            add_strut(bm_wood, _leg_pt(sx, sy, 0.0), _leg_pt(sx, sy, 1.0), 0.13, segs=8, mat_idx=0)

    # 3 tiers of horizontal girts & X-bracing on all 4 faces
    tiers = [(0.04, 0.35), (0.35, 0.67), (0.67, 0.98)]
    faces = [((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))]
    for t0, t1 in tiers:
        for (a_sx, a_sy), (b_sx, b_sy) in faces:
            p00, p10 = _leg_pt(a_sx, a_sy, t0), _leg_pt(b_sx, b_sy, t0)
            p01, p11 = _leg_pt(a_sx, a_sy, t1), _leg_pt(b_sx, b_sy, t1)
            add_strut(bm_wood, p01, p11, 0.085, segs=6, mat_idx=0)
            add_strut(bm_wood, p00, p11, 0.072, segs=6, mat_idx=0)
            add_strut(bm_wood, p10, p01, 0.072, segs=6, mat_idx=0)

    # Upper observation deck (2.65m x 2.65m, Z=6.42m) + wooden gallery railing
    add_box(bm_wood, (0, 0, 6.46), (2.68, 2.68, 0.14), bevel=0.015, mat_idx=0)
    for side_x in (-1.24, 1.24):
        for k in range(5):
            yy = -1.24 + k * 0.62
            add_box(bm_wood, (side_x, yy, 7.02), (0.08, 0.08, 1.05), bevel=0.006, mat_idx=0)
        add_box(bm_wood, (side_x, 0.0, 7.52), (0.10, 2.58, 0.08), bevel=0.006, mat_idx=0)
    for side_y in (-1.24, 1.24):
        for k in range(1, 4):
            xx = -1.24 + k * 0.62
            add_box(bm_wood, (xx, side_y, 7.02), (0.08, 0.08, 1.05), bevel=0.006, mat_idx=0)
        add_box(bm_wood, (0.0, side_y, 7.52), (2.58, 0.10, 0.08), bevel=0.006, mat_idx=0)

    # Octagonal glazed lantern house + Fresnel beacon + patinated green-copper roof cupola
    add_cyl(bm_wood, (0, 0, 6.95), 0.78, 0.78, 0.88, segs=8, mat_idx=0)
    add_cyl(bm_metal, (0, 0, 7.92), 0.74, 0.74, 1.08, segs=8, mat_idx=2)
    add_cyl(bm_metal, (0, 0, 7.92), 0.34, 0.34, 0.72, segs=12, mat_idx=3)
    for k in range(8):
        ang = 2.0 * math.pi * k / 8.0
        add_strut(bm_metal, (0.76 * math.cos(ang), 0.76 * math.sin(ang), 7.38), (0.76 * math.cos(ang), 0.76 * math.sin(ang), 8.48), 0.032, segs=6, mat_idx=0)
    add_lathe(bm_metal, [(0.96, 8.46), (0.98, 8.54), (0.64, 9.08), (0.18, 9.48), (0.04, 9.68), (0.01, 9.95)], segs=8, mat_idx=1)

    # Companion cast-iron harbor mooring bollard + coiled 3D hemp rope at (2.45, 0, 0)
    mx = 2.45
    add_lathe(bm_metal, [(0.42, 0.0), (0.42, 0.10), (0.28, 0.18), (0.24, 0.62), (0.36, 0.72), (0.36, 0.84), (0.22, 0.90), (0.01, 0.91)], segs=18, center=(mx, 0, 0), mat_idx=0)
    # 4 turns of coiled 3D hemp mooring rope around bollard waist
    rope_pts = []
    for k in range(56):
        t = k / 55.0
        ang = t * 4.0 * 2.0 * math.pi
        r = 0.285 + 0.02 * math.sin(t * math.pi)
        z = 0.22 + t * 0.34
        rope_pts.append(Vector((mx + r * math.cos(ang), r * math.sin(ang), z)))
    rope_pts.extend([Vector((mx + 0.38, -0.22, 0.18)), Vector((mx + 0.68, -0.45, 0.04)), Vector((mx + 1.15, -0.58, 0.03))])
    add_tube(bm_rope, rope_pts, 0.032, segs=8, mat_idx=0)

    _finalize_obj("NB3_Hercules_Lighthouse_Timber", bm_wood, col, [mats["harbor_timber"]], uv_scale=0.45, imperfection_kind="hardware", seed=1010, strength=0.80)
    _finalize_obj("NB3_Hercules_Lighthouse_Metal", bm_metal, col, [mats["cast_iron"], mats["copper_patina"], mats["arch_glass"], mats["led_warm"]], uv_scale=0.65)
    _finalize_obj("NB3_Hercules_Mooring_Rope", bm_rope, col, [mats["hemp_rope"]], uv_scale=1.5)
    return col


def build_11_bus_stop_pavilion(parent_col, mats) -> bpy.types.Collection:
    """nb3_08 Panel 02: Modern St. Petersburg Glass & Graphite-Steel Transit Bus Stop Pavilion."""
    col = _get_or_create_col("NB3_Asset_11_SPB_Bus_Stop_Pavilion", parent_col)
    bm_steel = bmesh.new()
    bm_glass = bmesh.new()
    bm_wood = bmesh.new()
    # bm_steel mats: [0=graphite_steel, 1=stainless, 2=led_amber_display, 3=map_panel]

    # 4 main rear/front H-columns + base plates + roof cantilever rafters
    for sx in (-2.25, -0.95, 2.25):
        add_box(bm_steel, (sx, 0.72, 1.38), (0.11, 0.11, 2.76), bevel=0.008, mat_idx=0)
        add_box(bm_steel, (sx, 0.72, 0.02), (0.26, 0.26, 0.04), bevel=0.005, mat_idx=0)
    for sx in (-2.25, 2.25):
        add_box(bm_steel, (sx, -0.82, 1.30), (0.10, 0.10, 2.60), bevel=0.008, mat_idx=0)
        add_box(bm_steel, (sx, -0.82, 0.02), (0.24, 0.24, 0.04), bevel=0.005, mat_idx=0)
    # Sloped cantilevered roof frame (4.95m x 1.95m, tilted forward slightly)
    add_box(bm_steel, (0.0, -0.04, 2.66), (4.98, 1.98, 0.11), rot=(0.06, 0, 0), bevel=0.010, mat_idx=0)
    for rx in (-2.25, -0.95, 0.65, 2.25):
        add_box(bm_steel, (rx, -0.04, 2.58), (0.075, 1.88, 0.09), rot=(0.06, 0, 0), bevel=0.005, mat_idx=0)
    # Glazed roof skylight inset
    add_box(bm_glass, (0.0, -0.04, 2.72), (4.72, 1.72, 0.024), rot=(0.06, 0, 0), mat_idx=0)

    # Citylight ad lightbox box on left bay (X = -2.20..-1.00m)
    add_box(bm_steel, (-1.60, 0.66, 1.24), (1.16, 0.16, 1.92), bevel=0.012, mat_idx=0)
    add_box(bm_steel, (-1.60, 0.57, 1.24), (1.02, 0.02, 1.76), mat_idx=3)

    # 3 spider-mounted rear triplex glass panels + 1 right side glass panel + stainless spider fittings
    for gx in (-0.30, 0.78, 1.72):
        add_box(bm_glass, (gx, 0.72, 1.32), (1.02, 0.018, 2.18), mat_idx=0)
        for dx in (-0.42, 0.42):
            for gz in (0.42, 2.16):
                add_cyl(bm_steel, (gx + dx, 0.70, gz), 0.032, 0.032, 0.055, segs=12, rot=(math.pi * 0.5, 0, 0), mat_idx=1)
    add_box(bm_glass, (2.25, -0.05, 1.30), (0.018, 1.42, 2.16), mat_idx=0)

    # Hanging amber digital LED bus arrival board
    add_box(bm_steel, (0.72, 0.50, 2.26), (1.12, 0.10, 0.32), bevel=0.008, mat_idx=0)
    add_box(bm_steel, (0.72, 0.445, 2.26), (1.02, 0.015, 0.24), mat_idx=2)

    # Built-in 6-slat larch transit bench + matching perforated litter bin on right
    for lx in (-0.42, 0.65, 1.65):
        add_box(bm_steel, (lx, 0.36, 0.22), (0.06, 0.42, 0.44), bevel=0.005, mat_idx=0)
    for si in range(5):
        add_box(bm_wood, (0.62, 0.16 + si * 0.082, 0.46), (2.45, 0.068, 0.034), bevel=0.005, mat_idx=0)
    for bi in range(4):
        add_box(bm_wood, (0.62, 0.58 + bi * 0.015, 0.58 + bi * 0.082), (2.45, 0.032, 0.066), rot=(-0.18, 0, 0), bevel=0.005, mat_idx=0)
    add_cyl(bm_steel, (2.78, 0.22, 0.42), 0.22, 0.22, 0.84, segs=20, bevel=0.008, mat_idx=0)

    _finalize_obj(
        "NB3_Bus_Stop_Steel", bm_steel, col,
        [mats["graphite_steel"], mats["stainless"], mats["led_amber_display"], mats["map_panel"]],
        uv_scale=0.6, imperfection_kind="sheet",
        protected_zones=[
            ProtectedZone.aabb((-1.0, 0.64, 0.15), (2.35, 0.80, 2.48), fade=0.04),
            ProtectedZone.aabb((-2.5, -1.0, -0.03), (3.1, 1.0, 0.05), fade=0.03),
        ],
        seed=1111, strength=0.65, max_edge_m=0.35,
    )
    _finalize_obj("NB3_Bus_Stop_Glass", bm_glass, col, [mats["arch_glass"]], uv_scale=0.4)
    _finalize_obj("NB3_Bus_Stop_Bench_Wood", bm_wood, col, [mats["larch_wood"]], uv_scale=0.8)
    return col


def build_12_spb_azure_bus(parent_col, mats) -> bpy.types.Collection:
    """nb3_08 Panel 01: 12.0m St. Petersburg Azure Low-Floor City Bus (4mm door seams, oil-canning, rooftop AC, LED route sign, mirrors, 4 detailed wheels & interior seats)."""
    col = _get_or_create_col("NB3_Asset_12_SPB_Azure_Bus", parent_col)
    bm_body = bmesh.new()
    bm_trim = bmesh.new()
    bm_wheels = bmesh.new()
    # bm_body mats: [0=spb_azure_paint, 1=bus_glass, 2=graphite_steel, 3=led_amber_display, 4=led_warm, 5=accent_red]
    # bm_wheels mats: [0=rubber_tire, 1=stainless, 2=graphite_steel]

    # Lower azure steel skirt + upper window belt + slightly domed roof fairing (L=12.0m, W=2.55m, H=3.05m)
    add_box(bm_body, (0.0, 0.0, 0.84), (11.88, 2.52, 0.88), bevel=0.075, segs=3, mat_idx=0, smooth=True)
    # Recessed black window band housing + flush tinted panoramic side/front/rear windows
    add_box(bm_body, (0.0, 0.0, 1.96), (11.78, 2.46, 1.38), bevel=0.06, segs=2, mat_idx=2)
    add_box(bm_body, (0.0, 0.0, 1.96), (11.84, 2.50, 1.24), bevel=0.04, mat_idx=1)
    # Aerodynamic azure roof crown & white/light rooftop HVAC pod + roof cowlings
    add_box(bm_body, (0.0, 0.0, 2.82), (11.65, 2.42, 0.34), bevel=0.12, segs=3, mat_idx=0, smooth=True)
    add_box(bm_body, (0.45, 0.0, 3.08), (3.45, 1.72, 0.24), bevel=0.08, segs=2, mat_idx=2, smooth=True)
    add_box(bm_body, (4.35, 0.0, 3.02), (1.85, 2.08, 0.16), bevel=0.06, segs=2, mat_idx=0, smooth=True)
    add_box(bm_body, (-4.15, 0.0, 3.02), (2.25, 2.08, 0.16), bevel=0.06, segs=2, mat_idx=0, smooth=True)

    # 3 double-leaf passenger doors on curbside (-Y) with crisp 4mm recessed vertical door mullions & rubber gaskets
    for dx in (-4.45, 0.25, 4.75):
        add_box(bm_trim, (dx, -1.258, 1.38), (1.28, 0.04, 2.18), bevel=0.008, mat_idx=0)
        add_box(bm_body, (dx - 0.30, -1.268, 1.48), (0.52, 0.025, 1.88), bevel=0.005, mat_idx=1)
        add_box(bm_body, (dx + 0.30, -1.268, 1.48), (0.52, 0.025, 1.88), bevel=0.005, mat_idx=1)

    # Window pillars between side glass bays + front destination amber LED display + headlights + taillights
    for px in (-5.65, -3.55, -2.15, -0.75, 1.25, 2.65, 3.85, 5.65):
        for sy in (-1.255, 1.255):
            add_box(bm_trim, (px, sy, 1.96), (0.11, 0.035, 1.32), bevel=0.005, mat_idx=0)
    # Front LED destination sign ("САНКТ-ПЕТЕРБУРГ") + recessed black bumper grille + twin headlights
    add_box(bm_body, (5.92, 0.0, 2.48), (0.04, 1.72, 0.28), mat_idx=3)
    add_box(bm_trim, (5.93, 0.0, 0.68), (0.08, 2.38, 0.32), bevel=0.03, mat_idx=0)
    for hy in (-0.92, 0.92):
        add_box(bm_body, (5.95, hy, 0.72), (0.05, 0.34, 0.14), bevel=0.015, mat_idx=4)
        add_box(bm_body, (-5.95, hy, 0.88), (0.05, 0.32, 0.18), bevel=0.015, mat_idx=5)

    # Side rearview mirrors on tubular steel brackets
    for sy in (-1.0, 1.0):
        add_strut(bm_trim, (5.75, sy * 1.24, 2.32), (6.12, sy * 1.44, 2.32), 0.018, segs=6, mat_idx=0)
        add_strut(bm_trim, (6.12, sy * 1.44, 2.32), (6.12, sy * 1.44, 1.92), 0.018, segs=6, mat_idx=0)
        add_box(bm_trim, (6.12, sy * 1.44, 2.04), (0.12, 0.16, 0.38), bevel=0.018, mat_idx=0)

    # Wheel arches + 4 detailed heavy bus wheels (R = 0.51m, tire + alloy rim + lug hub!)
    for wx in (-2.95, 2.95):
        for wy_s in (-1.0, 1.0):
            wy = wy_s * 1.12
            # Dark rubber tire (cylinder + beveled shoulder)
            add_cyl(bm_wheels, (wx, wy, 0.51), 0.51, 0.51, 0.32, segs=28, rot=(math.pi * 0.5, 0, 0), bevel=0.045, mat_idx=0)
            # Recessed alloy rim & central hub cap + 8 lug bolts
            add_cyl(bm_wheels, (wx, wy + wy_s * 0.12, 0.51), 0.30, 0.28, 0.12, segs=22, rot=(math.pi * 0.5, 0, 0), bevel=0.015, mat_idx=1)
            add_cyl(bm_wheels, (wx, wy + wy_s * 0.17, 0.51), 0.11, 0.11, 0.08, segs=14, rot=(math.pi * 0.5, 0, 0), mat_idx=2)
            for li in range(8):
                ang = 2.0 * math.pi * li / 8.0
                add_cyl(bm_wheels, (wx + 0.19 * math.cos(ang), wy + wy_s * 0.18, 0.51 + 0.19 * math.sin(ang)), 0.018, 0.018, 0.03, segs=6, rot=(math.pi * 0.5, 0, 0), mat_idx=2)

    _finalize_obj(
        "NB3_SPB_Bus_Body", bm_body, col,
        [mats["spb_azure_paint"], mats["bus_glass"], mats["graphite_steel"], mats["led_amber_display"], mats["led_warm"], mats["accent_red"]],
        uv_scale=0.30, imperfection_kind="sheet",
        protected_zones=[
            ProtectedZone.aabb((-6.0, -1.30, 1.25), (6.0, 1.30, 2.68), fade=0.06),  # glass band protected!
            ProtectedZone.cylinder((-2.95, -1.4, 0.51), (-2.95, 1.4, 0.51), radius=0.62, fade=0.05),
            ProtectedZone.cylinder(( 2.95, -1.4, 0.51), ( 2.95, 1.4, 0.51), radius=0.62, fade=0.05),
        ],
        seed=1212, strength=0.65, max_edge_m=0.65,
    )
    _finalize_obj("NB3_SPB_Bus_Trim", bm_trim, col, [mats["graphite_steel"]], uv_scale=0.8)
    _finalize_obj("NB3_SPB_Bus_Wheels", bm_wheels, col, [mats["rubber_tire"], mats["stainless"], mats["graphite_steel"]], uv_scale=1.0)
    return col


def build_13_flagpole_pavilion_base(parent_col, mats) -> bpy.types.Collection:
    """nb3_08 Panel 03: Circular Glass-and-Granite Pavilion Base of the 179.5m Lakhta Coastal Flagpole with Riprap Boulder Revetment."""
    col = _get_or_create_col("NB3_Asset_13_Flagpole_Pavilion_Base", parent_col)
    rng = random.Random(1313)
    bm_stone = bmesh.new()
    bm_steel = bmesh.new()
    bm_glass = bmesh.new()
    # bm_stone mats: [0=granite_pale, 1=boulder_granite]
    # bm_steel mats: [0=graphite_steel, 1=stainless]

    # Circular stepped granite plaza deck (R = 11.2m, Z = 0..1.35m) + central mast collar plinth + front steps
    add_cyl(bm_stone, (0, 0, 0.65), 11.45, 11.15, 1.30, segs=40, bevel=0.04, mat_idx=0)
    add_cyl(bm_stone, (0, 0, 1.42), 3.15, 2.95, 0.34, segs=32, bevel=0.03, mat_idx=0)
    # 5 granite entrance steps on -Y face
    for si in range(5):
        add_box(bm_stone, (0.0, -11.45 - si * 0.42, 1.18 - si * 0.24), (4.60, 0.48, 0.26), bevel=0.018, mat_idx=0)

    # 12 radial steel structural columns supporting ring-shaped cantilevered glass canopy (R = 3.8..9.2m, Z = 4.55m)
    for ci in range(12):
        ang = 2.0 * math.pi * ci / 12.0
        cx, cy = 6.80 * math.cos(ang), 6.80 * math.sin(ang)
        add_cyl(bm_steel, (cx, cy, 2.92), 0.19, 0.17, 3.24, segs=12, mat_idx=0)
        # Radial steel roof I-beam extending from inner mast ring to outer glass cantilever
        add_strut(bm_steel, (2.40 * math.cos(ang), 2.40 * math.sin(ang), 4.54), (9.35 * math.cos(ang), 9.35 * math.sin(ang), 4.62), 0.11, segs=6, mat_idx=0)

    # Inner & outer circular canopy ring beams + segmented annular glass roof panes
    for r_ring, z_r in ((3.60, 4.56), (6.80, 4.60), (9.35, 4.64)):
        for k in range(36):
            a0 = 2.0 * math.pi * k / 36.0
            a1 = 2.0 * math.pi * ((k + 1) % 36) / 36.0
            add_strut(bm_steel, (r_ring * math.cos(a0), r_ring * math.sin(a0), z_r), (r_ring * math.cos(a1), r_ring * math.sin(a1), z_r), 0.08, segs=6, mat_idx=0)
    # Annular glass canopy sectors (24 segments, R=3.55..9.35m)
    for k in range(24):
        a0 = 2.0 * math.pi * k / 24.0
        a1 = 2.0 * math.pi * ((k + 1) % 24) / 24.0
        am = 0.5 * (a0 + a1)
        w_sec = 2.0 * 6.45 * math.sin(math.pi / 24.0) - 0.06
        add_box(bm_glass, (6.45 * math.cos(am), 6.45 * math.sin(am), 4.72), (5.75, w_sec, 0.04), rot=(0, 0, am), mat_idx=0)

    # Perimeter glass observation balustrade (R = 10.85m, opening at -Y stairs) + stainless handrail
    for k in range(32):
        a0 = 2.0 * math.pi * k / 32.0
        a1 = 2.0 * math.pi * ((k + 1) % 32) / 32.0
        am = 0.5 * (a0 + a1)
        if abs(math.sin(am) + 1.0) < 0.08:  # skip front stair opening
            continue
        add_strut(bm_steel, (10.85 * math.cos(a0), 10.85 * math.sin(a0), 1.30), (10.85 * math.cos(a0), 10.85 * math.sin(a0), 2.42), 0.032, segs=6, mat_idx=1)
        add_strut(bm_steel, (10.85 * math.cos(a0), 10.85 * math.sin(a0), 2.42), (10.85 * math.cos(a1), 10.85 * math.sin(a1), 2.42), 0.038, segs=6, mat_idx=1)
        w_b = 2.0 * 10.85 * math.sin(math.pi / 32.0) - 0.08
        add_box(bm_glass, (10.85 * math.cos(am), 10.85 * math.sin(am), 1.84), (0.03, w_b, 0.98), rot=(0, 0, am), mat_idx=0)

    # Central stainless mast stub (demonstrates scale on turntable; full 179.5m mast in scene!)
    add_cyl(bm_steel, (0, 0, 4.65), 1.75, 1.62, 6.50, segs=24, mat_idx=1)

    # Craggy granite riprap boulder revetment ring (72 faceted boulders around perimeter!)
    for bi in range(72):
        ang = 2.0 * math.pi * bi / 72.0 + rng.uniform(-0.03, 0.03)
        if abs(math.sin(ang) + 1.0) < 0.07:
            continue
        ring_r = 12.15 + rng.uniform(-0.65, 1.35)
        rx, ry = ring_r * math.cos(ang), ring_r * math.sin(ang)
        rad = rng.uniform(0.55, 1.05)
        sub_b = bmesh.new()
        bmesh.ops.create_icosphere(sub_b, subdivisions=2, radius=rad)
        for v in sub_b.verts:
            fac = 0.78 + 0.42 * rng.random()
            v.co.x *= fac * 1.18
            v.co.y *= fac * 0.95
            v.co.z *= fac * 0.66
        bmesh.ops.translate(sub_b, vec=Vector((rx, ry, rad * 0.38)), verts=sub_b.verts[:])
        _merge_sub_bm(bm_stone, sub_b, mat_idx=1, smooth=False)

    _finalize_obj("NB3_Flagbase_Granite_Riprap", bm_stone, col, [mats["granite_pale"], mats["boulder_granite"]], uv_scale=0.25, imperfection_kind="stone", seed=1313, strength=0.75)
    _finalize_obj("NB3_Flagbase_Steel", bm_steel, col, [mats["graphite_steel"], mats["stainless"]], uv_scale=0.35, imperfection_kind="conduit", seed=1314, strength=0.45)
    _finalize_obj("NB3_Flagbase_Glass", bm_glass, col, [mats["arch_glass"]], uv_scale=0.25)
    return col


def build_14_primorsky_facade_bay(parent_col, mats) -> bpy.types.Collection:
    """nb3_01 + nb3_02: 3D Modular Primorsky Prospekt Facade Trio (White Loggia, Red Clinker Brick, Beige Panel w/ 3D Balconies, AC Baskets & NB3 RNM PBR)."""
    col = _get_or_create_col("NB3_Asset_14_Primorsky_Facade_Bay", parent_col)
    bm_wall = bmesh.new()
    bm_trim = bmesh.new()
    bm_glass = bmesh.new()
    # bm_wall mats: [0=primorsky_white, 1=primorsky_brick, 2=primorsky_beige, 3=granite_pale]

    # 3 architectural elevation modules side-by-side (each 6.8m wide x 10.6m tall x 2.2m deep)
    bay_defs = [(-7.4, 0, "loggia"), (0.0, 1, "brick"), (7.4, 2, "balcony")]
    for bx, mat_i, style in bay_defs:
        # Solid granite plinth + main facade mass + top parapet coping
        add_box(bm_wall, (bx, 0.0, 0.45), (6.80, 2.20, 0.90), bevel=0.02, mat_idx=3)
        add_box(bm_wall, (bx, 0.0, 5.75), (6.72, 2.12, 9.70), bevel=0.03, mat_idx=mat_i)
        add_box(bm_trim, (bx, 0.0, 10.68), (6.92, 2.28, 0.18), bevel=0.02, mat_idx=0)

        for fl in range(3):
            fz = 2.45 + fl * 3.10
            if style == "loggia":
                # Left protruding glazed loggia bay + right window with AC unit basket
                add_box(bm_trim, (bx - 1.55, -1.28, fz), (2.75, 0.56, 2.52), bevel=0.02, mat_idx=0)
                add_box(bm_glass, (bx - 1.55, -1.55, fz), (2.52, 0.03, 2.28), mat_idx=0)
                add_box(bm_trim, (bx + 1.65, -1.08, fz + 0.18), (1.58, 0.16, 1.72), bevel=0.015, mat_idx=0)
                add_box(bm_glass, (bx + 1.65, -1.05, fz + 0.18), (1.42, 0.03, 1.56), mat_idx=0)
                # External AC compressor basket beneath window
                add_box(bm_trim, (bx + 1.65, -1.26, fz - 0.92), (0.96, 0.38, 0.62), bevel=0.015, mat_idx=0)
            elif style == "brick":
                # Classic St. Petersburg twin windows w/ pale stone lintels/sills & ground entrance canopy
                for wx in (-1.65, 1.65):
                    if fl == 0 and wx > 0:
                        # Ground entrance portal with cantilevered glass/steel canopy
                        add_box(bm_trim, (bx + wx, -1.10, 1.65), (1.72, 0.20, 2.80), bevel=0.02, mat_idx=0)
                        add_box(bm_glass, (bx + wx, -1.06, 1.65), (1.48, 0.03, 2.55), mat_idx=0)
                        add_box(bm_trim, (bx + wx, -1.62, 3.15), (2.25, 1.15, 0.10), bevel=0.015, mat_idx=0)
                    else:
                        add_box(bm_wall, (bx + wx, -1.14, fz + 0.96), (1.84, 0.22, 0.22), bevel=0.015, mat_idx=3)
                        add_box(bm_wall, (bx + wx, -1.14, fz - 0.92), (1.76, 0.24, 0.14), bevel=0.012, mat_idx=3)
                        add_box(bm_trim, (bx + wx, -1.08, fz), (1.56, 0.14, 1.72), bevel=0.012, mat_idx=1)
                        add_box(bm_glass, (bx + wx, -1.05, fz), (1.40, 0.03, 1.56), mat_idx=0)
            else:
                # Beige panel bay: recessed open balcony with 3D metal railing + right window
                add_box(bm_wall, (bx - 1.50, -1.32, fz - 1.18), (2.95, 0.68, 0.18), bevel=0.018, mat_idx=3)
                add_box(bm_trim, (bx - 1.50, -1.62, fz - 0.18), (2.92, 0.06, 0.06), bevel=0.008, mat_idx=0)
                for ri in range(11):
                    rx = bx - 2.88 + ri * 0.276
                    add_strut(bm_trim, (rx, -1.62, fz - 1.10), (rx, -1.62, fz - 0.18), 0.015, segs=6, mat_idx=0)
                add_box(bm_glass, (bx - 1.50, -1.06, fz - 0.08), (1.92, 0.03, 2.02), mat_idx=0)
                add_box(bm_trim, (bx + 1.72, -1.08, fz + 0.12), (1.52, 0.14, 1.70), bevel=0.012, mat_idx=1)
                add_box(bm_glass, (bx + 1.72, -1.05, fz + 0.12), (1.36, 0.03, 1.54), mat_idx=0)

    _finalize_obj(
        "NB3_Primorsky_Facades_Walls", bm_wall, col,
        [mats["primorsky_white"], mats["primorsky_brick"], mats["primorsky_beige"], mats["granite_pale"]],
        uv_scale=0.22, imperfection_kind="stone", seed=1414, strength=0.45,
    )
    _finalize_obj("NB3_Primorsky_Facades_Trim", bm_trim, col, [mats["graphite_steel"], mats["stainless"]], uv_scale=0.6)
    _finalize_obj("NB3_Primorsky_Facades_Glass", bm_glass, col, [mats["bus_glass"]], uv_scale=0.4)
    return col


# =============================================================================
# MASTER BUILDER (Creates all 14 Hero Asset Collections + Saves Library Blend)
# =============================================================================

ASSET_BUILDERS = [
    ("01_Park_Lantern", build_01_park_lantern),
    ("02_Granite_Chain_Bollard", build_02_granite_chain_bollard),
    ("03_Waterfront_Bench_And_Bin", build_03_waterfront_bench_and_bin),
    ("04_Info_Stele_And_Bollard", build_04_info_stele_and_bollard),
    ("05_Lighthouse_Column", build_05_lighthouse_column),
    ("06_Beach_Changing_Cabin", build_06_beach_changing_cabin),
    ("07_Beach_Volleyball_Court", build_07_beach_volleyball_court),
    ("08_Playground_Complex", build_08_playground_complex),
    ("09_Bay_Sailing_Yacht", build_09_bay_sailing_yacht),
    ("10_Hercules_Wooden_Lighthouse", build_10_hercules_wooden_lighthouse),
    ("11_SPB_Bus_Stop_Pavilion", build_11_bus_stop_pavilion),
    ("12_SPB_Azure_Bus", build_12_spb_azure_bus),
    ("13_Flagpole_Pavilion_Base", build_13_flagpole_pavilion_base),
    ("14_Primorsky_Facade_Bay", build_14_primorsky_facade_bay),
]


def build_all_nb3_assets(parent_col=None, mats=None) -> Dict[str, bpy.types.Collection]:
    if mats is None:
        mats = create_nb3_material_library()
    root_col = parent_col or _get_or_create_col("NB3_OpenScenes_Environment_Library")
    built = {}
    for key, fn in ASSET_BUILDERS:
        col = fn(root_col, mats)
        built[key] = col
        v_tot = sum(len(o.data.vertices) for o in col.objects if o.type == "MESH")
        f_tot = sum(len(o.data.polygons) for o in col.objects if o.type == "MESH")
        print(f"[NB3_ASSET] {key:32s} | objs={len(col.objects)} | verts={v_tot:6d} | polys={f_tot:6d}")
    return built


def _main():
    # Clear default factory scene
    bpy.ops.wm.read_factory_settings(use_empty=True)
    built = build_all_nb3_assets()
    # Arrange assets nicely spaced on a studio showroom grid inside the library .blend
    # (Each collection keeps its origin at (0,0,0) for clean Collection Instancing;
    #  we leave asset collections at origin so instancing works 1-to-1!)
    ASSETS_BLEND_PATH.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    try:
        bpy.ops.file.make_paths_relative()
    except Exception:
        pass
    bpy.ops.wm.save_as_mainfile(filepath=str(ASSETS_BLEND_PATH))
    mb = ASSETS_BLEND_PATH.stat().st_size / (1024 * 1024)
    print(f"[NB3_LIBRARY] Saved {len(built)} Hero assets -> {ASSETS_BLEND_PATH} ({mb:.2f} MB)")


if __name__ == "__main__":
    _main()
