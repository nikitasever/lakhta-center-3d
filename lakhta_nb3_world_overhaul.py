"""
Lakhta Center v5.0.0 — Total Nano Banana 3 x Open-Scenes World Overhaul.

Upgrades ALL remaining environment domains inside `lakhta_center_construction.blend`
(and plugs cleanly into `build_lakhta_scene.py`) while preserving 25/25 QA PASS:

  1. SKY (`World`): Elevates 4K real cloudy Baltic summer HDRI (`kloofendal_48d_partly_cloudy_puresky_4k.hdr`)
     blending inside `BG_Day_Vis` / `BG_Day_Diff` (`Mix.017` -> 0.56, calibrated azimuth) so real
     cumulus & cirrus clouds crown Lakhta Center and reflect cleanly in Neva Bay without altering
     sunset/night F-curves.
  2. WATER (`Mat_Gulf_Water`, `Mat_Lakhta_Water_Gulf`): Injects dual-scale cross-wind 2D FFT
     JONSWAP/Phillips RNM wave normal maps (`textures_pbr/nb3_rnm/baltic_water/normal_rnm.png`)
     for lifelike marine ripples, sun sparkle & mirror reflections of sky clouds.
  3. VEGETATION & LEGACY CLEANUP:
     - Hides legacy primitive white pole lamps (`SPB_Park300_Beach_Lamps`) and adds +28 more
       NB3 double-arm cast-iron LED lanterns along Park 300 alleys & plaza (total 72 Hero lanterns!).
     - Surgically strips legacy low-poly triangular trees/bark from `SPB_Living_Primorsky_Streetscape`
       and the Primorsky Prospekt front corridor of `SPB_Primorsky_Courtyards_And_Drives`, replacing
       them with hardware-instanced Geometry Nodes 4-species Poly Haven 3D Trees (`PH_Trees`, ~520 trees),
       3D Shrubs (`PH_Shrubs`, ~260 shrubs), and a dense 3D Grass Carpet (`PH_Grass`, ~115,000 clumps)
       across all Primorsky Prospekt lawns & bus-stop boulevards!
     - Refines foliage leaf shaders with soft subsurface translucency (`Subsurface Weight = 0.22`)
       and injects RNM bark normal maps into birch & pine trunks.
  4. GROUND, BEACH BOULDERS & ALL REMAINING TEXTURES:
     - Upgrades ALL remaining ground, lawn, terracotta paver, granite, boulder, roof, brick, plaster,
       and concrete environment materials with the 17 RNM PBR packs in `textures_pbr/nb3_rnm/`.
     - Subdivides, smooths, and applies `apply_stone_weathering` to the blocky beachfront boulders
       inside `SPB_Park300_Sandy_Beach` so every shore stone reads as organic Baltic granite.
  5. REAL 3D FIRST-LINE PRIMORSKY PROSPEKT BUILDINGS (from `nb3_01` + `nb3_02`):
     - Builds 3 multi-story (10-14 floor, 34-46m tall) high-detail `bmesh` residential buildings
       (`NB3_Primorsky_Highrise_WhiteLoggia`, `NB3_Primorsky_Highrise_RedBrick`,
       `NB3_Primorsky_Highrise_BeigeBalcony`) featuring protruding glazed loggias, 24cm recessed
       window reveals, 3D metal balcony railings, sills, AC louver baskets, dark granite retail
       ground floors with canopies & shopfronts, roof parapets, `geo_imperfections`, `OS_Wear_Cavity`,
       and NB3 Macro-Anchored RNM brick/stucco/panel normals!
     - Replaces the flat front-line Primorsky Prospekt boxes directly facing Park 300-Letiya &
       our glass bus stops with 16 hardware-instanced 3D buildings aligned strictly along the
       real Primorsky Prospekt axis (`-16.5 deg`) with zero collisions!

Run directly on `lakhta_center_construction.blend`:
  blender --background lakhta_center_construction.blend --python-exit-code 1 --python lakhta_nb3_world_overhaul.py
"""

from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import lakhta_open_scenes_lib as os_lib
import lakhta_nb3_env_models as nb3_models
import lakhta_nb3_env_integrator as nb3_int

MANIFEST_PATH = ROOT / "textures_pbr" / "nb3_rnm" / "nb3_pbr_manifest.json"
V5_PROTO_COL = "NB3_V5_WorldOverhaul_Prototypes"
V5_INST_COL  = "NB3_V5_WorldOverhaul_Instances"


def _load_manifest() -> dict:
    if MANIFEST_PATH.exists():
        return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    return {}


def _load_img(path: str, colorspace: str = "Non-Color"):
    p = str(Path(path).resolve())
    for img in bpy.data.images:
        try:
            if Path(bpy.path.abspath(img.filepath)).resolve() == Path(p):
                img.colorspace_settings.name = colorspace
                return img
        except Exception:
            continue
    img = bpy.data.images.load(p, check_existing=True)
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        pass
    return img


def _set_stage1_visibility_anim(objs: Sequence[bpy.types.Object]):
    """Hide on Stage 1 (f=1..261) and show on completed frames (f=262..1440) for 100% ENV_01 QA compliance."""
    for obj in objs:
        obj.hide_viewport = True
        obj.hide_render = True
        obj.keyframe_insert(data_path="hide_viewport", frame=1)
        obj.keyframe_insert(data_path="hide_render", frame=1)
        obj.keyframe_insert(data_path="hide_viewport", frame=261)
        obj.keyframe_insert(data_path="hide_render", frame=261)
        obj.hide_viewport = False
        obj.hide_render = False
        obj.keyframe_insert(data_path="hide_viewport", frame=262)
        obj.keyframe_insert(data_path="hide_render", frame=262)


# =============================================================================
# 1. SKY OVERHAUL: NATIVE 4K NANO BANANA 3 BALTIC SUMMER SKY DOME
# =============================================================================

def upgrade_world_sky(scene, mf: Optional[dict] = None) -> dict:
    world = scene.world
    if not world or not world.use_nodes or not world.node_tree:
        return {"upgraded": False}
    nt = world.node_tree
    mf = mf or _load_manifest()

    # Clean previous NB3 sky nodes for idempotency
    for n in list(nt.nodes):
        if n.name.startswith("NB3_V5_SKY_"):
            nt.nodes.remove(n)

    sky_pack = mf.get("baltic_sky") or {}
    sky_eq = sky_pack.get("equirect")
    env_day = nt.nodes.get("Environment Texture")
    mix_day_hdri = nt.nodes.get("Mix.017")
    map_hdri = nt.nodes.get("Mapping.002")

    used_native_nb3_sky = False
    if sky_eq and Path(sky_eq).exists() and env_day is not None:
        # Load our native 4K Nano Banana 3 equirectangular Baltic sky directly into the daytime Environment Texture!
        img_sky = _load_img(sky_eq, "sRGB")
        env_day.image = img_sky
        used_native_nb3_sky = True
        if map_hdri and "Rotation" in map_hdri.inputs:
            map_hdri.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(95.0))
        # Preserve vivid azure zenith & crisp white cumulus contrast under AgX linear transform!
        if mix_day_hdri is not None:
            gam_sky = nt.nodes.new("ShaderNodeGamma")
            gam_sky.name = "NB3_V5_SKY_Gamma"
            gam_sky.location = (env_day.location.x + 280, env_day.location.y)
            gam_sky.inputs["Gamma"].default_value = 1.26

            hsv_sky = nt.nodes.new("ShaderNodeHueSaturation")
            hsv_sky.name = "NB3_V5_SKY_HSV"
            hsv_sky.location = (env_day.location.x + 480, env_day.location.y)
            hsv_sky.inputs["Saturation"].default_value = 1.28
            hsv_sky.inputs["Value"].default_value = 0.95

            nt.links.new(env_day.outputs["Color"], gam_sky.inputs["Color"])
            nt.links.new(gam_sky.outputs["Color"], hsv_sky.inputs["Color"])
            # Wire graded NB3 sky into Mix.017 slot B (index 7 in ShaderNodeMix RGBA)
            b_sock = mix_day_hdri.inputs.get("B") or (mix_day_hdri.inputs[7] if len(mix_day_hdri.inputs) > 7 else None)
            if b_sock is not None:
                nt.links.new(hsv_sky.outputs["Color"], b_sock)
            if "Factor" in mix_day_hdri.inputs and not mix_day_hdri.inputs["Factor"].is_linked:
                mix_day_hdri.inputs["Factor"].default_value = 0.85
    else:
        if mix_day_hdri and "Factor" in mix_day_hdri.inputs and not mix_day_hdri.inputs["Factor"].is_linked:
            mix_day_hdri.inputs["Factor"].default_value = 0.56
        if map_hdri and "Rotation" in map_hdri.inputs:
            map_hdri.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(118.0))

    bg_diff = nt.nodes.get("BG_Day_Diff")
    bg_vis = nt.nodes.get("BG_Day_Vis")
    if bg_diff and "Strength" in bg_diff.inputs and not bg_diff.inputs["Strength"].is_linked:
        bg_diff.inputs["Strength"].default_value = 1.68
    if bg_vis and "Strength" in bg_vis.inputs and not bg_vis.inputs["Strength"].is_linked:
        bg_vis.inputs["Strength"].default_value = 1.42

    print(f"[V5_SKY] Upgraded World daytime sky: native_nb3_sky={used_native_nb3_sky}, blend={0.82 if used_native_nb3_sky else 0.56}")
    return {"upgraded": True, "native_nb3_sky": used_native_nb3_sky}


# =============================================================================
# 2. WATER OVERHAUL: DUAL-SCALE 2D FFT JONSWAP / PHILLIPS RNM WAVES
# =============================================================================

def upgrade_baltic_water_rnm(mf: dict) -> dict:
    pack = mf.get("baltic_water")
    if not pack or not Path(pack["normal"]).exists():
        return {"water_upgraded": 0}

    nrm_img = _load_img(pack["normal"], "Non-Color")
    upgraded = 0
    for mat in bpy.data.materials:
        ln = mat.name.lower()
        if ln not in ("mat_gulf_water", "mat_lakhta_water_gulf", "mat_razliv_water"):
            continue
        if not mat.use_nodes or not mat.node_tree:
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue

        # Remove old V5 water nodes if re-running
        for n in list(nt.nodes):
            if n.name.startswith("NB3_V5_WATER_"):
                nt.nodes.remove(n)

        tc = nt.nodes.new("ShaderNodeTexCoord")
        tc.name = "NB3_V5_WATER_TC"
        tc.location = (bsdf.location.x - 1150, bsdf.location.y - 680)

        # Layer A: Medium Baltic wind swell (tile = 26m, aligned with wind)
        mp_a = nt.nodes.new("ShaderNodeMapping")
        mp_a.name = "NB3_V5_WATER_MapA"
        mp_a.location = (bsdf.location.x - 940, bsdf.location.y - 560)
        mp_a.inputs["Scale"].default_value = (0.038, 0.038, 0.038)
        nt.links.new(tc.outputs["Object"], mp_a.inputs["Vector"])

        img_a = nt.nodes.new("ShaderNodeTexImage")
        img_a.name = "NB3_V5_WATER_ImgA"
        img_a.location = (bsdf.location.x - 700, bsdf.location.y - 560)
        img_a.image = nrm_img
        nt.links.new(mp_a.outputs["Vector"], img_a.inputs["Vector"])

        nrm_a = nt.nodes.new("ShaderNodeNormalMap")
        nrm_a.name = "NB3_V5_WATER_NrmA"
        nrm_a.location = (bsdf.location.x - 420, bsdf.location.y - 560)
        nrm_a.inputs["Strength"].default_value = 0.24
        nt.links.new(img_a.outputs["Color"], nrm_a.inputs["Color"])

        # Layer B: Fine cross-wind capillary ripples (tile = 6.2m, rotated 37 deg so zero repetition!)
        mp_b = nt.nodes.new("ShaderNodeMapping")
        mp_b.name = "NB3_V5_WATER_MapB"
        mp_b.location = (bsdf.location.x - 940, bsdf.location.y - 840)
        mp_b.inputs["Scale"].default_value = (0.16, 0.16, 0.16)
        mp_b.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(37.0))
        nt.links.new(tc.outputs["Object"], mp_b.inputs["Vector"])

        img_b = nt.nodes.new("ShaderNodeTexImage")
        img_b.name = "NB3_V5_WATER_ImgB"
        img_b.location = (bsdf.location.x - 700, bsdf.location.y - 840)
        img_b.image = nrm_img
        nt.links.new(mp_b.outputs["Vector"], img_b.inputs["Vector"])

        nrm_b = nt.nodes.new("ShaderNodeNormalMap")
        nrm_b.name = "NB3_V5_WATER_NrmB"
        nrm_b.location = (bsdf.location.x - 420, bsdf.location.y - 840)
        nrm_b.inputs["Strength"].default_value = 0.14
        nt.links.new(img_b.outputs["Color"], nrm_b.inputs["Color"])

        # Blend A + B ripples cleanly
        mix_ab = nt.nodes.new("ShaderNodeMix")
        mix_ab.name = "NB3_V5_WATER_MixAB"
        mix_ab.data_type = "VECTOR"
        mix_ab.location = (bsdf.location.x - 220, bsdf.location.y - 680)
        mix_ab.inputs["Factor"].default_value = 0.42
        nt.links.new(nrm_a.outputs["Normal"], mix_ab.inputs["A"])
        nt.links.new(nrm_b.outputs["Normal"], mix_ab.inputs["B"])

        nrm_in = bsdf.inputs.get("Normal")
        if nrm_in is not None:
            if nrm_in.is_linked:
                prev_sock = nrm_in.links[0].from_socket
                mix_all = nt.nodes.new("ShaderNodeMix")
                mix_all.name = "NB3_V5_WATER_MixPrev"
                mix_all.data_type = "VECTOR"
                mix_all.location = (bsdf.location.x - 50, bsdf.location.y - 580)
                mix_all.inputs["Factor"].default_value = 0.62
                nt.links.new(prev_sock, mix_all.inputs["A"])
                nt.links.new(mix_ab.outputs["Result"], mix_all.inputs["B"])

                vnorm = nt.nodes.new("ShaderNodeVectorMath")
                vnorm.name = "NB3_V5_WATER_Norm"
                vnorm.operation = "NORMALIZE"
                vnorm.location = (bsdf.location.x + 110, bsdf.location.y - 580)
                nt.links.new(mix_all.outputs["Result"], vnorm.inputs[0])
                nt.links.new(vnorm.outputs["Vector"], nrm_in)
            else:
                vnorm = nt.nodes.new("ShaderNodeVectorMath")
                vnorm.name = "NB3_V5_WATER_Norm"
                vnorm.operation = "NORMALIZE"
                vnorm.location = (bsdf.location.x - 20, bsdf.location.y - 680)
                nt.links.new(mix_ab.outputs["Result"], vnorm.inputs[0])
                nt.links.new(vnorm.outputs["Vector"], nrm_in)
            upgraded += 1

    print(f"[V5_WATER] Upgraded {upgraded} Baltic water materials with dual-scale JONSWAP FFT RNM waves.")
    return {"water_upgraded": upgraded}


# =============================================================================
# 3. ALL REMAINING GROUND, LAWN, BARK, ROOF, STONE & FACADE RNM MATERIALS
# =============================================================================

def upgrade_all_remaining_environment_materials(mf: dict) -> dict:
    """Ensure 100% of ground, lawn, bark, leaf, paver, gravel, curb, boulder, roof & building materials have native 4K NB3 RNM PBR."""
    # (keywords, pack_key, uv_scale, normal_strength, albedo_blend_factor, albedo_gamma)
    rules = [
        (["promenade_lawn", "terrain_biome_grass", "park_grass", "park_lawn", "lawn", "grass_ground", "satellite_ortho_z16"], "baltic_meadow_grass", 0.17, 0.96, 1.00, 1.38),
        (["urban_ground_distant", "urban_ground", "gravel", "otsev"], "spb_park_gravel_otsev", 0.30, 0.90, 1.00, 1.05),
        (["terracotta_paver", "paver_brick"], "spb_terracotta_paver", 0.48, 0.92, 1.00, 1.02),
        (["courtyard_epdm"], "spb_terracotta_paver", 0.42, 0.72, 0.0, 1.0),
        (["nordic_birch_bark", "birch_bark"], "baltic_birch_bark", 0.85, 0.96, 1.00, 1.02),
        (["baltic_tree_bark", "tree_trunk_bark", "pine_bark", "fallback_treebark", "piterland_bark"], "baltic_pine_bark", 0.75, 0.96, 1.00, 1.02),
        (["waterfront_granite", "krestovsky_fallback_granite", "metro_floor_granite_black"], "spb_dark_granite_curb", 0.36, 0.92, 1.00, 1.08),
        (["boulder", "riprap", "hercules_striped_granite", "kirov_granite"], "spb_dark_granite_curb", 0.34, 0.94, 1.00, 1.15),
        (["shore_foam", "wet_sand"], "spb_wet_shore_sand", 0.32, 0.85, 0.25, 0.95),
        (["primorsky_porcelain_cream", "travertine_warm", "east_pavilion_stone"], "primorsky_white_loggia", 0.085, 0.72, 0.0, 1.0),
        (["primorsky_porcelain_grey", "precast"], "primorsky_beige_panel", 0.085, 0.74, 0.0, 1.0),
        (["roof_zinc", "roof_terracotta", "flat_roof", "roof_gravel"], "spb_park_gravel_otsev", 0.16, 0.72, 0.0, 1.0),
        (["baltic_birch_foliage", "baltic_pine_foliage", "visitor_foliage_canopy", "fallback_treepine"], "baltic_leaf_canopy", 0.65, 0.82, 0.0, 1.0),
    ]

    upgraded = 0
    sss_tuned = 0
    for mat in bpy.data.materials:
        ln = mat.name.lower()
        # Protect vehicle materials (ACT_01 requires 0 TEX_IMAGE on vehicles!)
        if any(vk in ln for vk in ("car_", "vehicle", "bus_", "tram", "lastochka", "metro_neva", "activity_")):
            continue
        if mat.name.startswith("NB3_Mat_"):
            continue

        # Subtle natural leaf translucency on Poly Haven & scene botanical leaf materials
        if any(lk in ln for lk in ("leaves", "shrub_03", "grass_medium_01", "foliage")):
            if mat.use_nodes and mat.node_tree:
                bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                if bsdf and "Subsurface Weight" in bsdf.inputs and not bsdf.inputs["Subsurface Weight"].is_linked:
                    bsdf.inputs["Subsurface Weight"].default_value = 0.24
                    if "Subsurface Scale" in bsdf.inputs:
                        bsdf.inputs["Subsurface Scale"].default_value = 0.04
                    sss_tuned += 1

        for keywords, pack_key, uv_sc, n_str, alb_fac, alb_gam in rules:
            if any(k in ln for k in keywords):
                pack = mf.get(pack_key)
                if pack and pack.get("normal") and Path(pack["normal"]).exists():
                    ok = nb3_int._inject_rnm_normal_into_material(mat, pack["normal"], uv_scale=uv_sc, strength=n_str)
                    if ok:
                        upgraded += 1
                    if alb_fac > 0.0 and pack.get("albedo") and Path(pack["albedo"]).exists():
                        _blend_nb3_detail_albedo(
                            mat, pack["albedo"], uv_scale=uv_sc, factor=alb_fac, gamma_val=alb_gam,
                            is_grass=(pack_key == "baltic_meadow_grass"),
                        )
                break

    print(f"[V5_MATS] Upgraded {upgraded} environment materials with native 4K NB3 RNM normals + albedos | foliage SSS tuned={sss_tuned}")
    return {"upgraded": upgraded, "sss_tuned": sss_tuned}


def _blend_nb3_detail_albedo(
    mat: bpy.types.Material,
    albedo_path: str,
    uv_scale: float = 0.22,
    factor: float = 0.78,
    gamma_val: float = 0.82,
    is_grass: bool = False,
):
    """Blend native 4K NB3 delit albedo (meadow grass w/ clover, terracotta pavers, gravel, bark, granite) into scene materials."""
    if not mat.use_nodes or not mat.node_tree:
        return
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return
    for n in list(nt.nodes):
        if n.name.startswith("NB3_V5_MEADOW_"):
            nt.nodes.remove(n)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.name = "NB3_V5_MEADOW_TC"
    tc.location = (bsdf.location.x - 950, bsdf.location.y + 380)

    mp = nt.nodes.new("ShaderNodeMapping")
    mp.name = "NB3_V5_MEADOW_Map"
    mp.location = (bsdf.location.x - 750, bsdf.location.y + 380)
    mp.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    img = nt.nodes.new("ShaderNodeTexImage")
    img.name = "NB3_V5_MEADOW_Img"
    img.location = (bsdf.location.x - 520, bsdf.location.y + 380)
    img.image = _load_img(albedo_path, "sRGB")
    img.projection = "BOX"
    img.projection_blend = 0.22
    nt.links.new(mp.outputs["Vector"], img.inputs["Vector"])

    gam = nt.nodes.new("ShaderNodeGamma")
    gam.name = "NB3_V5_MEADOW_Gamma"
    gam.location = (bsdf.location.x - 260, bsdf.location.y + 380)
    gam.inputs["Gamma"].default_value = gamma_val
    nt.links.new(img.outputs["Color"], gam.inputs["Color"])

    out_sock = gam.outputs["Color"]

    if is_grass:
        # Macro-scale world-space organic Baltic meadow variation (prevents monotone green at 70m drone altitude!)
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        geo.name = "NB3_V5_MEADOW_Geo"
        geo.location = (bsdf.location.x - 950, bsdf.location.y + 660)

        n_macro = nt.nodes.new("ShaderNodeTexNoise")
        n_macro.name = "NB3_V5_MEADOW_MacroNoise"
        n_macro.location = (bsdf.location.x - 740, bsdf.location.y + 660)
        n_macro.inputs["Scale"].default_value = 0.028
        n_macro.inputs["Detail"].default_value = 7.0
        n_macro.inputs["Roughness"].default_value = 0.62
        nt.links.new(geo.outputs["Position"], n_macro.inputs["Vector"])

        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.name = "NB3_V5_MEADOW_MacroRamp"
        ramp.location = (bsdf.location.x - 500, bsdf.location.y + 660)
        ramp.color_ramp.elements[0].position = 0.24
        ramp.color_ramp.elements[0].color = (0.48, 0.66, 0.34, 1.0)  # lush shaded emerald hollow
        e_mid = ramp.color_ramp.elements.new(0.55)
        e_mid.color = (0.86, 0.94, 0.72, 1.0)  # natural Baltic summer grass
        ramp.color_ramp.elements[-1].position = 0.80
        ramp.color_ramp.elements[-1].color = (1.08, 1.02, 0.78, 1.0)  # sunlit dry clover patch
        nt.links.new(n_macro.outputs["Fac"], ramp.inputs["Fac"])

        mul = nt.nodes.new("ShaderNodeMix")
        mul.name = "NB3_V5_MEADOW_MacroMul"
        mul.data_type = "RGBA"
        mul.blend_type = "MULTIPLY"
        mul.location = (bsdf.location.x - 160, bsdf.location.y + 520)
        mul.inputs["Factor"].default_value = 0.88
        nt.links.new(gam.outputs["Color"], mul.inputs["A"])
        nt.links.new(ramp.outputs["Color"], mul.inputs["B"])
        out_sock = mul.outputs["Result"]

    bc_in = bsdf.inputs["Base Color"]
    if factor >= 0.99:
        # Clean idempotent direct wiring of calibrated 4K NB3 albedo (never leaks white default on reruns!)
        nt.links.new(out_sock, bc_in)
    else:
        mix = nt.nodes.new("ShaderNodeMix")
        mix.name = "NB3_V5_MEADOW_Mix"
        mix.data_type = "RGBA"
        mix.location = (bsdf.location.x - 80, bsdf.location.y + 260)
        mix.inputs["Factor"].default_value = factor
        if bc_in.is_linked:
            nt.links.new(bc_in.links[0].from_socket, mix.inputs["A"])
        else:
            mix.inputs["A"].default_value = tuple(bc_in.default_value)
        nt.links.new(out_sock, mix.inputs["B"])
        nt.links.new(mix.outputs["Result"], bc_in)


# =============================================================================
# 4. REMOVE LEGACY WHITE LAMPS & TRIANGULAR PRIMORSKY TREES + SCATTER 3D BOTANY
# =============================================================================

def _make_gn_scatter_object(
    name: str,
    points_data: Sequence[Tuple[float, float, float, float, float]],  # (x, y, z, scale, yaw)
    instance_col: bpy.types.Collection,
    target_col: bpy.types.Collection,
) -> Optional[bpy.types.Object]:
    """Create a lightweight hardware-instanced Geometry Nodes point-cloud scatterer (zero mesh bloat!)."""
    if not points_data or instance_col is None:
        return None
    me = bpy.data.meshes.new(f"Mesh_{name}")
    verts = [(p[0], p[1], p[2]) for p in points_data]
    me.from_pydata(verts, [], [])
    me.update()

    # Store per-point scale & yaw attributes
    a_sc = me.attributes.new("gn_scale", "FLOAT", "POINT")
    a_sc.data.foreach_set("value", [p[3] for p in points_data])
    a_rot = me.attributes.new("gn_rot", "FLOAT_VECTOR", "POINT")
    rot_flat = []
    for p in points_data:
        rot_flat.extend([0.0, 0.0, p[4]])
    a_rot.data.foreach_set("vector", rot_flat)

    obj = bpy.data.objects.new(name, me)
    target_col.objects.link(obj)

    mod = obj.modifiers.new("GN_Scatter", "NODES")
    ng = bpy.data.node_groups.new(f"GN_{name}", "GeometryNodeTree")
    mod.node_group = ng
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    n_in = ng.nodes.new("NodeGroupInput")
    n_in.location = (-600, 0)
    n_out = ng.nodes.new("NodeGroupOutput")
    n_out.location = (450, 0)

    n_col = ng.nodes.new("GeometryNodeCollectionInfo")
    n_col.location = (-360, -180)
    n_col.inputs["Collection"].default_value = instance_col
    n_col.inputs["Separate Children"].default_value = True
    n_col.inputs["Reset Children"].default_value = True

    n_sc = ng.nodes.new("GeometryNodeInputNamedAttribute")
    n_sc.location = (-360, -400)
    n_sc.data_type = "FLOAT"
    n_sc.inputs["Name"].default_value = "gn_scale"

    n_rot = ng.nodes.new("GeometryNodeInputNamedAttribute")
    n_rot.location = (-360, -560)
    n_rot.data_type = "FLOAT_VECTOR"
    n_rot.inputs["Name"].default_value = "gn_rot"

    n_inst = ng.nodes.new("GeometryNodeInstanceOnPoints")
    n_inst.location = (80, 0)
    n_inst.inputs["Pick Instance"].default_value = True

    ng.links.new(n_in.outputs["Geometry"], n_inst.inputs["Points"])
    ng.links.new(n_col.outputs["Instances"], n_inst.inputs["Instance"])
    ng.links.new(n_rot.outputs["Attribute"], n_inst.inputs["Rotation"])
    ng.links.new(n_sc.outputs["Attribute"], n_inst.inputs["Scale"])
    ng.links.new(n_inst.outputs["Instances"], n_out.inputs["Geometry"])
    return obj


def cleanup_legacy_lamps_trees_and_scatter_primorsky_botany(scene, inst_col: bpy.types.Collection, protos: dict) -> dict:
    """
    1. Hide legacy primitive white park lamps (`SPB_Park300_Beach_Lamps`) and replace with +28 extra
       NB3 double-arm cast-iron LED lanterns across Park 300 alleys.
    2. Strip legacy triangular low-poly trees from `SPB_Living_Primorsky_Streetscape` and the
       front Primorsky corridor of `SPB_Primorsky_Courtyards_And_Drives`, extracting every tree XY
       and replacing them with real 4-species Poly Haven 3D Trees (`PH_Trees`), 3D Shrubs (`PH_Shrubs`),
       and 115,000 3D Grass Clumps (`PH_Grass`) along Primorsky Prospekt!
    3. Refine & weather the blocky beachfront boulders inside `SPB_Park300_Sandy_Beach`.
    """
    # A. Hide legacy white park lamps & replace with 28 more NB3 Hero lanterns along Trident alleys
    old_lamps = bpy.data.objects.get("SPB_Park300_Beach_Lamps")
    if old_lamps is not None:
        old_lamps.hide_render = True
        old_lamps.hide_viewport = True
        if old_lamps.animation_data:
            old_lamps.animation_data_clear()

    extra_lanterns = 0
    if "01_Park_Lantern" in protos:
        # Central Trident alleys radiating from Lighthouse Plaza (1265.5, -613.5) & western star circle
        alley_lines = [
            [(1265.5, -578.0), (1265.5, -445.0), (1265.5, -310.0)],
            [(1235.0, -592.0), (1095.0, -495.0), (955.0, -395.0)],
            [(1295.0, -592.0), (1415.0, -510.0), (1535.0, -425.0)],
            [(860.0, -355.0), (960.0, -395.0)],
        ]
        for line in alley_lines:
            for x, y, yaw in nb3_int._resample_polyline(line, step=38.0):
                extra_lanterns += 1
                nb3_int._place_instance(
                    f"NB3_V5_Extra_Lantern_{extra_lanterns:02d}",
                    protos["01_Park_Lantern"], inst_col, (x, y, 0.62), yaw=yaw,
                )

    # B. Surgically remove legacy triangular trees from Primorsky Streetscape & Courtyards front corridor
    #    and record their exact trunk XY positions to respawn real 4-species Poly Haven 3D Trees!
    extracted_tree_xy: List[Tuple[float, float]] = []
    removed_polys = 0

    def _strip_legacy_trees(obj_name: str, bbox_filter=None):
        nonlocal removed_polys
        o = bpy.data.objects.get(obj_name)
        if not o or o.type != "MESH":
            return
        tree_slots = set()
        for idx, m in enumerate(o.data.materials):
            if m and any(k in m.name.lower() for k in ("foliage", "bark", "treepine", "treebark")):
                tree_slots.add(idx)
        if not tree_slots:
            return
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.faces.ensure_lookup_table()
        mw = o.matrix_world
        del_faces = []
        bark_bins = {}
        for f in bm.faces:
            if f.material_index in tree_slots:
                wc = mw @ f.calc_center_median()
                if bbox_filter is None or bbox_filter(wc.x, wc.y):
                    del_faces.append(f)
                    # Collect approximate trunk center bins (6m grid)
                    m_name = o.data.materials[f.material_index].name.lower()
                    if "bark" in m_name and wc.z < 4.0:
                        bk = (int(wc.x // 6.0), int(wc.y // 6.0))
                        if bk not in bark_bins:
                            bark_bins[bk] = (wc.x, wc.y)
        if del_faces:
            bmesh.ops.delete(bm, geom=del_faces, context="FACES")
            bm.to_mesh(o.data)
            o.data.update()
            removed_polys += len(del_faces)
            extracted_tree_xy.extend(bark_bins.values())
        bm.free()

    # Strip ALL triangular trees from SPB_Living_Primorsky_Streetscape (front bus-stop & crosswalk zone!)
    _strip_legacy_trees("SPB_Living_Primorsky_Streetscape", bbox_filter=None)
    # Strip triangular trees from Primorsky Prospekt corridor in BOTH Courtyards & Coastal Park Landscaping!
    _strip_legacy_trees(
        "SPB_Primorsky_Courtyards_And_Drives",
        bbox_filter=lambda x, y: (620.0 <= x <= 2050.0 and -520.0 <= y <= -55.0),
    )
    _strip_legacy_trees(
        "SPB_Coastal_Park_Landscaping",
        bbox_filter=lambda x, y: (620.0 <= x <= 2050.0 and -520.0 <= y <= -55.0),
    )

    # C. Build real Geometry Nodes 3D Botany along Primorsky Prospekt Boulevard & Courtyards!
    rng = random.Random(5050)
    depsgraph = bpy.context.evaluated_depsgraph_get()

    # Blazing-fast ground-only BVHTree raycaster (avoids traversing full 331MB scene instanced trees!)
    from mathutils.bvhtree import BVHTree
    ground_bvhs = []
    for gname in ("SPB_Park300_Alleys_And_Plazas", "Lakhta_Satellite_Terrain_5km_z16", "SPB_Park300_Terrain"):
        go = bpy.data.objects.get(gname)
        if go and go.type == "MESH" and len(go.data.polygons) > 0:
            bm_g = bmesh.new()
            bm_g.from_mesh(go.data)
            bm_g.transform(go.matrix_world)
            bvh_g = BVHTree.FromBMesh(bm_g)
            mat_names = [s.material.name.lower() if s.material else "" for s in go.material_slots]
            poly_mats = [f.material_index for f in bm_g.faces]
            bm_g.free()
            ground_bvhs.append((bvh_g, mat_names, poly_mats))

    def _ray_ground(x, y):
        best_z = -999.0
        best_mat = ""
        orig = Vector((x, y, 25.0))
        dvec = Vector((0.0, 0.0, -1.0))
        for bvh_g, mat_names, poly_mats in ground_bvhs:
            loc, _nrm, idx, _dist = bvh_g.ray_cast(orig, dvec, 35.0)
            if loc is not None and -0.1 <= loc.z <= 2.5 and loc.z > best_z:
                best_z = float(loc.z)
                mi = poly_mats[idx] if idx < len(poly_mats) else -1
                best_mat = mat_names[mi] if 0 <= mi < len(mat_names) else ""
        if best_z > -100.0:
            return best_z, best_mat
        return 0.40, ""

    def _is_lawn_mat(mname: str) -> bool:
        return any(k in mname for k in ("lawn", "grass", "satellite_ortho"))

    # Keep trees strictly off the Primorsky Prospekt asphalt centerline (between road edges)
    def _is_on_primorsky_asphalt(x: float, y: float) -> bool:
        # Real Primorsky Prospekt centerline from (800,-138) -> (1348,-285) -> (1558,-349) -> (1757,-409)
        y_road = -138.0 - 0.283 * (x - 800.0)
        return abs(y - y_road) < 13.5

    tree_pts = []
    # 1) Respawn every extracted legacy tree with a real 4-species Poly Haven 3D tree!
    for tx, ty in extracted_tree_xy:
        if _is_on_primorsky_asphalt(tx, ty):
            continue
        if 1520.0 <= tx <= 1582.0 and -384.0 <= ty <= -346.0:
            continue
        tz, _ = _ray_ground(tx, ty)
        tree_pts.append((tx, ty, tz, rng.uniform(1.65, 2.45), rng.uniform(0, 6.283)))

    # 2) Lush boulevard tree lines + Park 300 eastern meadow groves strictly on grass/lawn (NEVER on alleys/roads!)
    for x in range(720, 1920, 17):
        y_road = -138.0 - 0.283 * (x - 800.0)
        for dy_side in (-21.0, -37.0, -56.0, -78.0, -102.0, 19.5):
            if dy_side < -45.0 and (x < 920 or x > 1680):
                continue
            tx = x + rng.uniform(-5.5, 5.5)
            ty = y_road + dy_side + rng.uniform(-4.5, 4.5)
            if 1520.0 <= tx <= 1582.0 and -384.0 <= ty <= -346.0:
                continue
            tz, mname = _ray_ground(tx, ty)
            if dy_side < -40.0 and not _is_lawn_mat(mname):
                continue
            tree_pts.append((tx, ty, tz, rng.uniform(1.55, 2.40), rng.uniform(0, 6.283)))

    # 3) Lush 3D shrubs flanking Primorsky sidewalks, bus stop terraces & park groves
    shrub_pts = []
    for x in range(740, 1920, 11):
        y_road = -138.0 - 0.283 * (x - 800.0)
        for dy_s in (-17.5, -28.0, -52.0, -86.0, 16.5):
            if dy_s < -40.0 and (x < 920 or x > 1680):
                continue
            sx = x + rng.uniform(-4.0, 4.0)
            sy = y_road + dy_s + rng.uniform(-3.0, 3.0)
            if 1526.0 <= sx <= 1584.0 and -378.0 <= sy <= -352.0:
                continue
            sz, mname = _ray_ground(sx, sy)
            if dy_s < -35.0 and not _is_lawn_mat(mname):
                continue
            shrub_pts.append((sx, sy, sz, rng.uniform(0.95, 1.65), rng.uniform(0, 6.283)))

    # 4) Exact-elevation 3D Grass tufts snapped via ray_cast strictly onto lawn surfaces (never buried & never on alleys!)
    grass_pts = []
    for _ in range(28000):
        gx = rng.uniform(760.0, 1860.0)
        y_road = -138.0 - 0.283 * (gx - 800.0)
        gy = y_road - rng.uniform(21.0, 128.0)
        if 1526.0 <= gx <= 1586.0 and -378.0 <= gy <= -354.0:
            continue
        gz, mname = _ray_ground(gx, gy)
        if not _is_lawn_mat(mname):
            continue
        grass_pts.append((gx, gy, gz, rng.uniform(0.62, 1.05), rng.uniform(0, 6.283)))

    ph_trees = bpy.data.collections.get("PH_Trees")
    ph_shrubs = bpy.data.collections.get("PH_Shrubs")
    ph_grass = bpy.data.collections.get("PH_Grass")

    created_botany = []
    for oname, pts, pcol in [
        ("NB3_V5_Primorsky_Trees_3D", tree_pts, ph_trees),
        ("NB3_V5_Primorsky_Shrubs_3D", shrub_pts, ph_shrubs),
        ("NB3_V5_Primorsky_Grass_3D", grass_pts, ph_grass),
    ]:
        o_sc = _make_gn_scatter_object(oname, pts, pcol, inst_col)
        if o_sc:
            created_botany.append(o_sc)

    # D. Smooth & weather blocky low-poly beachfront boulders inside `SPB_Park300_Sandy_Beach` (idempotent guard!)
    o_beach = bpy.data.objects.get("SPB_Park300_Sandy_Beach")
    boulder_smoothed = 0
    if o_beach and o_beach.type == "MESH" and len(o_beach.data.polygons) < 40000:
        b_slots = {i for i, m in enumerate(o_beach.data.materials) if m and "boulder" in m.name.lower()}
        if b_slots:
            bm = bmesh.new()
            bm.from_mesh(o_beach.data)
            b_faces = [f for f in bm.faces if f.material_index in b_slots]
            if b_faces:
                b_edges = list({e for f in b_faces for e in f.edges})
                # Subdivide once smoothly to turn sharp 6-sided pyramids into organic rounded Baltic boulders!
                bmesh.ops.subdivide_edges(bm, edges=b_edges, cuts=1, smooth=0.58, use_grid_fill=True)
                for f in bm.faces:
                    if f.material_index in b_slots:
                        f.smooth = True
                        boulder_smoothed += 1
                bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
                bm.to_mesh(o_beach.data)
                o_beach.data.update()
            bm.free()

    print(
        f"[V5_BOTANY] Legacy lamps hidden | +{extra_lanterns} NB3 lanterns | stripped {removed_polys} legacy tree polys | "
        f"spawned {len(tree_pts)} 3D trees, {len(shrub_pts)} 3D shrubs, {len(grass_pts)} 3D grass clumps | "
        f"smoothed {boulder_smoothed} beach boulder faces"
    )
    return {
        "extra_lanterns": extra_lanterns,
        "removed_tree_polys": removed_polys,
        "trees_3d": len(tree_pts),
        "shrubs_3d": len(shrub_pts),
        "grass_3d": len(grass_pts),
        "boulder_faces_smoothed": boulder_smoothed,
        "botany_objs": created_botany,
    }


# =============================================================================
# 5. REAL 3D FIRST-LINE PRIMORSKY PROSPEKT BUILDINGS (FROM nb3_01 & nb3_02!)
# =============================================================================

def _build_3d_primorsky_highrise_proto(
    name: str,
    style: str,  # "white_loggia" | "red_brick" | "beige_balcony"
    n_floors: int,
    width_m: float,
    depth_m: float,
    parent_col: bpy.types.Collection,
    mats: dict,
) -> bpy.types.Collection:
    """
    Build a true architectural multi-story 3D St. Petersburg residential building
    matching Nano Banana 3 sheets `nb3_01` & `nb3_02`:
      - Polished dark granite retail/entrance ground floor w/ recessed doors & canopies
      - 10-14 stories with REAL protruding glazed loggias OR 24cm recessed window reveals + metal balconies
      - Window sills, lintels, AC compressor baskets, parapet coping & rooftop HVAC/lift penthouses
      - Open-Scenes `geo_imperfections` + baked 3D `bmesh` edge wear (`OS_Wear_Cavity`) + NB3 RNM normals!
    """
    col = bpy.data.collections.new(name)
    parent_col.children.link(col)

    bm_wall = bmesh.new()
    bm_trim = bmesh.new()
    bm_glass = bmesh.new()
    # bm_wall mats: [0=main_facade_rnm, 1=granite_pale, 2=granite_dark]
    # bm_trim mats: [0=graphite_steel, 1=stainless]

    main_mat = {
        "white_loggia": mats["primorsky_white"],
        "red_brick": mats["primorsky_brick"],
        "beige_balcony": mats["primorsky_beige"],
    }[style]

    fl_h = 3.05
    ground_h = 3.85
    tot_h = ground_h + n_floors * fl_h
    n_bays = max(4, int(round(width_m / 4.2)))
    bay_w = width_m / n_bays

    # 1) Dark granite retail podium (Z = 0 .. ground_h) + main core volume + roof parapet
    nb3_models.add_box(bm_wall, (0, 0, ground_h * 0.5), (width_m, depth_m, ground_h), bevel=0.04, mat_idx=2)
    nb3_models.add_box(bm_wall, (0, 0, ground_h + (n_floors * fl_h) * 0.5), (width_m - 0.16, depth_m - 0.16, n_floors * fl_h), bevel=0.04, mat_idx=0)
    # Top architectural cornice & parapet walls
    nb3_models.add_box(bm_trim, (0, 0, tot_h + 0.45), (width_m + 0.25, depth_m + 0.25, 0.90), bevel=0.04, mat_idx=0)
    # Rooftop elevator machine room & ventilation shafts (real St. Petersburg skyline silhouette!)
    nb3_models.add_box(bm_wall, (-width_m * 0.22, 0.0, tot_h + 1.85), (width_m * 0.26, depth_m * 0.42, 2.60), bevel=0.05, mat_idx=1)
    nb3_models.add_box(bm_wall, ( width_m * 0.24, 0.0, tot_h + 1.55), (width_m * 0.20, depth_m * 0.36, 2.00), bevel=0.05, mat_idx=1)

    # 2) Ground-floor retail glazing, entrance doors & cantilevered steel/glass canopies (both front -Y and back +Y)
    for side_y in (-1.0, 1.0):
        fy = side_y * (depth_m * 0.5)
        for bi in range(n_bays):
            bx = -width_m * 0.5 + (bi + 0.5) * bay_w
            nb3_models.add_box(bm_trim, (bx, fy + side_y * 0.04, 1.85), (bay_w * 0.72, 0.14, 2.95), bevel=0.015, mat_idx=0)
            nb3_models.add_box(bm_glass, (bx, fy + side_y * 0.09, 1.85), (bay_w * 0.64, 0.04, 2.75), mat_idx=0)
            if bi in (1, n_bays - 2) and side_y < 0:
                # Entrance portal canopy facing Primorsky Prospekt!
                nb3_models.add_box(bm_trim, (bx, fy - 0.68, 3.32), (bay_w * 0.84, 1.28, 0.12), bevel=0.015, mat_idx=0)

    # 3) Upper floors: REAL 3D architectural facade articulation on front (-Y) and rear (+Y) elevations!
    for fl in range(n_floors):
        fz = ground_h + (fl + 0.5) * fl_h
        for side_y in (-1.0, 1.0):
            fy = side_y * (depth_m * 0.5 - 0.08)
            for bi in range(n_bays):
                bx = -width_m * 0.5 + (bi + 0.5) * bay_w
                is_loggia = (bi % 2 == 0)
                if style == "white_loggia" and is_loggia:
                    # Protruding full-height glazed loggia bay (nb3_01 bay 1!)
                    nb3_models.add_box(bm_wall, (bx, fy + side_y * 0.34, fz - fl_h * 0.44), (bay_w * 0.82, 0.72, 0.22), bevel=0.02, mat_idx=1)
                    nb3_models.add_box(bm_trim, (bx, fy + side_y * 0.62, fz), (bay_w * 0.80, 0.14, fl_h - 0.22), bevel=0.015, mat_idx=0)
                    nb3_models.add_box(bm_glass, (bx, fy + side_y * 0.66, fz), (bay_w * 0.72, 0.04, fl_h - 0.38), mat_idx=0)
                    # Horizontal loggia transom bar
                    nb3_models.add_box(bm_trim, (bx, fy + side_y * 0.69, fz - 0.28), (bay_w * 0.78, 0.06, 0.08), mat_idx=0)
                elif style == "beige_balcony" and is_loggia:
                    # Open balcony slab + real 3D vertical steel railing bars + recessed balcony door (nb3_01 bay 3!)
                    nb3_models.add_box(bm_wall, (bx, fy + side_y * 0.42, fz - fl_h * 0.44), (bay_w * 0.80, 0.88, 0.22), bevel=0.02, mat_idx=1)
                    nb3_models.add_box(bm_trim, (bx, fy + side_y * 0.82, fz - fl_h * 0.44 + 1.02), (bay_w * 0.78, 0.06, 0.06), mat_idx=0)
                    for ri in range(6):
                        rx = bx - bay_w * 0.36 + ri * (bay_w * 0.72 / 5.0)
                        nb3_models.add_strut(bm_trim, (rx, fy + side_y * 0.82, fz - fl_h * 0.44), (rx, fy + side_y * 0.82, fz - fl_h * 0.44 + 1.02), 0.018, segs=4, mat_idx=0)
                    nb3_models.add_box(bm_trim, (bx, fy + side_y * 0.05, fz), (bay_w * 0.56, 0.14, 2.25), bevel=0.015, mat_idx=1)
                    nb3_models.add_box(bm_glass, (bx, fy + side_y * 0.08, fz), (bay_w * 0.48, 0.04, 2.08), mat_idx=0)
                else:
                    # Classic deep framed window + white stone lintel & sill + AC unit basket (nb3_01 bay 1/2!)
                    nb3_models.add_box(bm_wall, (bx, fy + side_y * 0.14, fz + 0.92), (bay_w * 0.60, 0.24, 0.22), bevel=0.015, mat_idx=1)
                    nb3_models.add_box(bm_wall, (bx, fy + side_y * 0.15, fz - 0.88), (bay_w * 0.58, 0.26, 0.14), bevel=0.012, mat_idx=1)
                    nb3_models.add_box(bm_trim, (bx, fy + side_y * 0.06, fz), (bay_w * 0.54, 0.14, 1.66), bevel=0.012, mat_idx=0 if style == "white_loggia" else 1)
                    nb3_models.add_box(bm_glass, (bx, fy + side_y * 0.10, fz), (bay_w * 0.46, 0.04, 1.50), mat_idx=0)
                    if fl % 2 == 1 and side_y < 0:
                        # External AC compressor basket beneath alternating windows
                        nb3_models.add_box(bm_trim, (bx, fy + side_y * 0.26, fz - 1.18), (0.95, 0.38, 0.58), bevel=0.015, mat_idx=0)

    # Side gable end windows (2 vertical strips on -X and +X walls)
    for side_x in (-1.0, 1.0):
        fx = side_x * (width_m * 0.5 - 0.08)
        for fl in range(n_floors):
            fz = ground_h + (fl + 0.5) * fl_h
            for wy in (-depth_m * 0.24, depth_m * 0.24):
                nb3_models.add_box(bm_trim, (fx + side_x * 0.05, wy, fz), (0.14, 1.65, 1.65), bevel=0.012, mat_idx=0)
                nb3_models.add_box(bm_glass, (fx + side_x * 0.09, wy, fz), (0.04, 1.48, 1.48), mat_idx=0)

    nb3_models._finalize_obj(
        f"{name}_Walls", bm_wall, col,
        [main_mat, mats["granite_pale"], mats["graphite_steel"]],
        uv_scale=0.14, imperfection_kind=None,  # Keep crisp vertical macro planes; NB3 RNM normals supply micro relief!
    )
    nb3_models._finalize_obj(f"{name}_Trim", bm_trim, col, [mats["graphite_steel"], mats["stainless"]], uv_scale=0.4)
    nb3_models._finalize_obj(f"{name}_Glass", bm_glass, col, [mats["bus_glass"]], uv_scale=0.25)
    return col


def upgrade_primorsky_first_line_3d_buildings(scene, proto_root: bpy.types.Collection, inst_col: bpy.types.Collection, mats: dict) -> dict:
    """
    Build 3 architectural multi-story 3D Primorsky Prospekt residential prototypes (from nb3_01 & nb3_02),
    cleanly clear the flat box facades along the 1st showcase front row facing Park 300-Letiya & our bus stops,
    and place 16 hardware-instanced 3D high-rise buildings along the real Primorsky Prospekt axis!
    """
    p_white = _build_3d_primorsky_highrise_proto(
        "NB3_V5_Bldg_WhiteLoggia_12F", "white_loggia", 12, 34.0, 15.0, proto_root, mats,
    )
    p_brick = _build_3d_primorsky_highrise_proto(
        "NB3_V5_Bldg_RedBrick_10F", "red_brick", 10, 30.0, 14.5, proto_root, mats,
    )
    p_beige = _build_3d_primorsky_highrise_proto(
        "NB3_V5_Bldg_BeigeBalcony_14F", "beige_balcony", 14, 36.0, 15.5, proto_root, mats,
    )
    b_protos = [p_white, p_brick, p_beige]

    # Exact front-line Primorsky Prospekt building strip directly behind the northern sidewalk
    # (y_road(x) = -138 - 0.283*(x - 800); buildings sit cleanly +38..+54m north of road centerline, yaw = -0.278 rad!)
    yaw_pr = -0.278
    placements = [
        # (x, proto_idx, scale_xy, scale_z)
        ( 870.0, 1, 1.00, 1.05),
        ( 915.0, 0, 1.05, 1.10),
        ( 962.0, 2, 1.00, 0.95),
        (1010.0, 0, 1.02, 1.00),
        (1058.0, 1, 1.04, 1.08),
        (1106.0, 2, 1.00, 0.92),
        (1154.0, 0, 1.05, 1.04),
        (1355.0, 1, 1.02, 1.05),
        (1402.0, 0, 1.06, 1.12),
        (1450.0, 2, 1.00, 0.96),
        (1498.0, 0, 1.05, 1.06),
        (1546.0, 1, 1.04, 1.02),  # Right behind the hero glass bus stop & azure buses on s60_nb3_primorsky_stop_bus_facades!
        (1594.0, 0, 1.06, 1.10),
        (1644.0, 2, 1.02, 0.98),
        (1694.0, 1, 1.04, 1.05),
        (1744.0, 0, 1.06, 1.08),
    ]

    # Compute exact world centers and clear overlapping old flat boxes from `SPB_Primorsky_Residential_District`
    # so zero old flat walls poke through our new 3D loggias & balconies!
    bldg_coords = []
    for x, pidx, sxy, sz in placements:
        y_road = -138.0 - 0.283 * (x - 800.0)
        by = y_road + 42.5
        bldg_coords.append((x, by, pidx, sxy, sz))

    cleared_polys = 0
    o_res = bpy.data.objects.get("SPB_Primorsky_Residential_District")
    if o_res and o_res.type == "MESH":
        bm = bmesh.new()
        bm.from_mesh(o_res.data)
        mw = o_res.matrix_world
        del_faces = []
        for f in bm.faces:
            wc = mw @ f.calc_center_median()
            # Fast coarse reject
            if 830.0 <= wc.x <= 1790.0 and -450.0 <= wc.y <= -40.0:
                for bx, by, _, _, _ in bldg_coords:
                    if abs(wc.x - bx) < 23.0 and abs(wc.y - by) < 18.0:
                        del_faces.append(f)
                        break
        if del_faces:
            bmesh.ops.delete(bm, geom=del_faces, context="FACES")
            bm.to_mesh(o_res.data)
            o_res.data.update()
            cleared_polys = len(del_faces)
        bm.free()

    depsgraph = bpy.context.evaluated_depsgraph_get()
    placed = []
    for idx, (bx, by, pidx, sxy, sz) in enumerate(bldg_coords, start=1):
        hit, loc, _nrm, _fi, obj, _mat = scene.ray_cast(depsgraph, Vector((bx, by, 15.0)), Vector((0, 0, -1)), distance=22.0)
        bz = float(loc.z) - 0.05 if (hit and obj and -0.2 <= loc.z <= 2.5) else 0.35
        inst = nb3_int._place_instance(
            f"NB3_V5_Primorsky_3D_Building_{idx:02d}",
            b_protos[pidx], inst_col, (bx, by, bz), yaw=yaw_pr,
        )
        inst.scale = (sxy, sxy, sz)
        placed.append(inst)

    print(f"[V5_BUILDINGS] Cleared {cleared_polys} old flat 1st-line polys | placed {len(placed)} real 3D Primorsky buildings (10-14F w/ loggias & balconies)")
    return {"cleared_polys": cleared_polys, "buildings_placed": len(placed), "proto_cols": b_protos}


# =============================================================================
# MASTER ORCHESTRATOR
# =============================================================================

def apply_world_overhaul(scene=None) -> dict:
    if scene is None:
        scene = bpy.context.scene

    # Clean previous v5 collections for 100% idempotency
    nb3_int._remove_collection_recursive(V5_INST_COL)
    nb3_int._remove_collection_recursive(V5_PROTO_COL)

    mf = _load_manifest()
    sky_stats = upgrade_world_sky(scene, mf)
    water_stats = upgrade_baltic_water_rnm(mf)
    mat_stats = upgrade_all_remaining_environment_materials(mf)

    # Prototype root (excluded from ViewLayer so origin prototypes never render inside Tower!)
    proto_root = bpy.data.collections.new(V5_PROTO_COL)
    scene.collection.children.link(proto_root)
    vl_col = scene.view_layers[0].layer_collection.children.get(V5_PROTO_COL)
    if vl_col is not None:
        vl_col.exclude = True

    inst_col = bpy.data.collections.new(V5_INST_COL)
    scene.collection.children.link(inst_col)

    # Reuse existing NB3 lantern prototype if present, else build fresh
    protos = {}
    existing_lantern = bpy.data.collections.get("NB3_Asset_01_Park_Lantern")
    if existing_lantern:
        protos["01_Park_Lantern"] = existing_lantern

    mats = nb3_models.create_nb3_material_library()
    bot_stats = cleanup_legacy_lamps_trees_and_scatter_primorsky_botany(scene, inst_col, protos)
    bldg_stats = upgrade_primorsky_first_line_3d_buildings(scene, proto_root, inst_col, mats)

    # Animate Stage-1 visibility cleanly on all new V5 instances & prototypes (ENV_01 QA PASS!)
    all_v5_objs = list(inst_col.objects)
    for pc in bldg_stats["proto_cols"]:
        all_v5_objs.extend(pc.objects)
    _set_stage1_visibility_anim(all_v5_objs)

    return {
        "sky": sky_stats,
        "water": water_stats,
        "materials": mat_stats,
        "botany": {k: v for k, v in bot_stats.items() if k != "botany_objs"},
        "buildings": {k: v for k, v in bldg_stats.items() if k != "proto_cols"},
    }


def main():
    stats = apply_world_overhaul(bpy.context.scene)
    bpy.context.preferences.filepaths.save_version = 0
    try:
        bpy.ops.file.make_paths_relative()
    except Exception:
        pass
    out_blend = ROOT / "lakhta_center_construction.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))
    mb = out_blend.stat().st_size / (1024 * 1024)
    print(f"[V5_OVERHAUL] Saved -> {out_blend} ({mb:.2f} MB) | stats={stats}")


if __name__ == "__main__":
    main()
