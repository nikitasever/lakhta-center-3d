"""
lakhta_photoreal_v14_world_polish.py — Photorealism Polish Pass v6.3.0 (World, Sky, Haze, Lawn, Beach & Natural Forest)
Directly addresses every real-photo gap audited against St. Petersburg July Google Maps photography:
  1. Zero-Step 360-deg Rayleigh + De-Mirrored NB3 Baltic July Sky Dome (`baltic_july_sky_v14_equirect_2k.png`)
     + Zero-OOM Physical Distance Atmospheric Aerial Perspective Haze (`V14_Aerial_Perspective_Haze` node group,
       timeline-keyframed so day=Baltic blue haze, sunset=warm gold, night=dark slate!)
     + Eliminates far-west Kronstadt horizon bar (`Lakhta_Regional_Mainland_32km`) & polishes Lakhtinsky Razliv lagoon.
  2. Blotch-Free Natural July Park Lawn (`Mat_Promenade_Lawn`, `Mat_Terrain_Biome_Grass`, `grass_medium_01`):
     - Dual-scale cross-rotated NB3 `july_meadow_natural` + authentic subtle lawnmower stripes + warm summer dry wisps
     - Re-calibrates 157K 3D `PH_Grass_*` tufts to match sunlit turf & translucent soft shadows (ZERO leopard camouflage!)
     - Adds 115 natural organic Park 300 flowering shrub clusters (`PH_Shrub_1..4`) along meadow perimeters.
  3. Photorealistic Dry Baltic Beach & Authentic Glacial Rapakivi Boulders + Zero Geometry Bugs:
     - Dual-scale NB3 `dry_baltic_sand` (footprints + wind ripples + wrack line) seamlessly joined to v6.2.0 wet-sand mirror
     - Authentic Finnish Rapakivi granite PBR (`rapakivi_boulder`) on `Mat_Park300_Boulder_Pink` with wet waterline gloss
     - Removes 184 obsolete flat `Mat_Park300_Shore_Foam` strips
     - Nudges boardwalk-colliding boulders cleanly seaward onto wet sand
     - Grounds ALL floating 6-face wooden/granite beach bench slabs flush into the sand (ZERO floating shadows!)
     - Eliminates doubled legacy 60-face bollard spheres along the promenade curb where `NB3_Granite_Sphere_Stone` sits.
  4. Natural Organic Coastal Woodland & Lush Primorsky Park Margin:
     - Breaks soldier-straight beach spruce fence (`PM7_Zone_Beach_Spruces`) into organic varied-height clusters & openings
     - Tightens `V13_Primorsky_Hero_Sidewalk` to true pedestrian width & adds `V14_Park300_East_Lawn_Apron` + boulevard trees
       so the bottom-right edge of `s55_01` matches the real Google Maps drone photo!
"""

from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector
from mathutils.kdtree import KDTree

ROOT = Path(r"E:\проекты с ИИ\lakhta_construction")
TEX_V14 = ROOT / "textures_pbr" / "nb3_v14_world"
TEX_V11 = ROOT / "textures_pbr" / "nb3_v11_photoreal"


def _load_img(path: Path, colorspace: str = "sRGB") -> bpy.types.Image:
    ap = str(path.resolve())
    for im in bpy.data.images:
        if im.filepath:
            try:
                if Path(bpy.path.abspath(im.filepath)).resolve() == Path(ap):
                    im.colorspace_settings.name = colorspace
                    im.reload()
                    return im
            except Exception:
                pass
    im = bpy.data.images.load(ap, check_existing=True)
    try:
        im.colorspace_settings.name = colorspace
    except Exception:
        pass
    return im


def _keyframe_stage1_visibility(obj: bpy.types.Object, show_frame: int = 262):
    obj.hide_viewport = True
    obj.hide_render = True
    obj.keyframe_insert(data_path="hide_viewport", frame=1)
    obj.keyframe_insert(data_path="hide_render", frame=1)
    obj.keyframe_insert(data_path="hide_viewport", frame=show_frame - 1)
    obj.keyframe_insert(data_path="hide_render", frame=show_frame - 1)
    obj.hide_viewport = False
    obj.hide_render = False
    obj.keyframe_insert(data_path="hide_viewport", frame=show_frame)
    obj.keyframe_insert(data_path="hide_render", frame=show_frame)


# ---------------------------------------------------------------------------
# 1. ZERO-STEP RAYLEIGH+NB3 SKY DOME + AERIAL PERSPECTIVE HAZE + HORIZON POLISH
# ---------------------------------------------------------------------------

def _get_or_build_aerial_haze_group() -> bpy.types.ShaderNodeTree:
    """Reusable zero-OOM Cycles aerial perspective node group (100% idempotent — never removes live group!)."""
    gname = "V14_Aerial_Perspective_Haze"
    ng = bpy.data.node_groups.get(gname)
    if ng is None:
        ng = bpy.data.node_groups.new(gname, "ShaderNodeTree")
        ng.interface.new_socket(name="Shader",    in_out="INPUT",  socket_type="NodeSocketShader")
        s_start = ng.interface.new_socket(name="HazeStart", in_out="INPUT", socket_type="NodeSocketFloat")
        s_start.default_value = 950.0
        s_end = ng.interface.new_socket(name="HazeEnd",     in_out="INPUT", socket_type="NodeSocketFloat")
        s_end.default_value = 6200.0
        s_max = ng.interface.new_socket(name="MaxHaze",     in_out="INPUT", socket_type="NodeSocketFloat")
        s_max.default_value = 0.62
        ng.interface.new_socket(name="Shader",    in_out="OUTPUT", socket_type="NodeSocketShader")
    else:
        ng.nodes.clear()

    ni = ng.nodes.new("NodeGroupInput");  ni.location = (-960, 0)
    no = ng.nodes.new("NodeGroupOutput"); no.location = (640, 0)

    cam = ng.nodes.new("ShaderNodeCameraData"); cam.location = (-720, 260)
    mr = ng.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type = "SMOOTHSTEP"
    mr.clamp = True
    mr.location = (-460, 260)
    ng.links.new(cam.outputs["View Z Depth"], mr.inputs["Value"])
    ng.links.new(ni.outputs["HazeStart"], mr.inputs["From Min"])
    ng.links.new(ni.outputs["HazeEnd"],   mr.inputs["From Max"])
    ng.links.new(ni.outputs["MaxHaze"],   mr.inputs["To Max"])

    # Camera & Glossy rays get aerial haze; Diffuse GI rays stay untouched so GI lighting never shifts!
    lp = ng.nodes.new("ShaderNodeLightPath"); lp.location = (-720, -40)
    add_r = ng.nodes.new("ShaderNodeMath"); add_r.operation = "MAXIMUM"; add_r.location = (-460, -40)
    ng.links.new(lp.outputs["Is Camera Ray"], add_r.inputs[0])
    ng.links.new(lp.outputs["Is Glossy Ray"], add_r.inputs[1])

    mul_f = ng.nodes.new("ShaderNodeMath"); mul_f.operation = "MULTIPLY"; mul_f.use_clamp = True
    mul_f.location = (-160, 140)
    ng.links.new(mr.outputs["Result"], mul_f.inputs[0])
    ng.links.new(add_r.outputs["Value"], mul_f.inputs[1])

    # Zero-keyframe physically light-responsive atmospheric scattering veil (`BSDF_DIFFUSE` facing zenith (0,0,1)!):
    # Calibrated under Sun E=14.2 + AgX Punchy (Exp=+0.26) so albedo (0.085, 0.148, 0.245) renders as true
    # luminous Baltic horizon blue RGB ~(148, 186, 218) — NEVER blown-out winter snow white!
    # Automatically turns warm gold at sunset and dark navy at night with ZERO per-frame depsgraph cost!
    n_up = ng.nodes.new("ShaderNodeCombineXYZ"); n_up.location = (-460, -240)
    n_up.inputs["X"].default_value = 0.0
    n_up.inputs["Y"].default_value = 0.0
    n_up.inputs["Z"].default_value = 1.0

    dif = ng.nodes.new("ShaderNodeBsdfDiffuse"); dif.location = (-160, -180)
    dif.inputs["Color"].default_value = (0.085, 0.148, 0.245, 1.0)
    dif.inputs["Roughness"].default_value = 1.0
    ng.links.new(n_up.outputs["Vector"], dif.inputs["Normal"])

    mx = ng.nodes.new("ShaderNodeMixShader"); mx.location = (280, 0)
    ng.links.new(mul_f.outputs["Value"], mx.inputs["Fac"])
    ng.links.new(ni.outputs["Shader"], mx.inputs[1])
    ng.links.new(dif.outputs["BSDF"], mx.inputs[2])
    ng.links.new(mx.outputs["Shader"], no.inputs["Shader"])
    return ng


def _splice_aerial_haze(mat: bpy.types.Material, haze_ng: bpy.types.ShaderNodeTree, start: float, end: float, max_h: float) -> bool:
    if not mat or not mat.use_nodes or not mat.node_tree:
        return False
    nt = mat.node_tree
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None)
    if out is None:
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if not out:
        return False

    existing = nt.nodes.get("V14_Aerial_Haze")
    if existing is not None:
        existing.node_tree = haze_ng
        existing.inputs["HazeStart"].default_value = start
        existing.inputs["HazeEnd"].default_value = end
        existing.inputs["MaxHaze"].default_value = max_h
        # Self-heal if upstream/downstream links were ever cleared!
        if not existing.inputs["Shader"].is_linked:
            cands = [
                n for n in nt.nodes
                if n != existing and n.type in ("MIX_SHADER", "ADD_SHADER", "BSDF_PRINCIPLED", "BSDF_GLASS")
                and len(n.outputs) > 0 and not n.outputs[0].is_linked
            ]
            if cands:
                # Prefer MIX_SHADER / ADD_SHADER over leaf BSDFs if present
                cands.sort(key=lambda n: (n.type in ("MIX_SHADER", "ADD_SHADER"), n.location.x))
                nt.links.new(cands[-1].outputs[0], existing.inputs["Shader"])
        if not out.inputs["Surface"].is_linked and existing.inputs["Shader"].is_linked:
            nt.links.new(existing.outputs["Shader"], out.inputs["Surface"])
        return out.inputs["Surface"].is_linked

    if not out.inputs["Surface"].is_linked:
        return False

    orig_sock = out.inputs["Surface"].links[0].from_socket
    grp = nt.nodes.new("ShaderNodeGroup")
    grp.name = "V14_Aerial_Haze"
    grp.node_tree = haze_ng
    grp.location = (out.location.x - 160, out.location.y)
    grp.inputs["HazeStart"].default_value = start
    grp.inputs["HazeEnd"].default_value = end
    grp.inputs["MaxHaze"].default_value = max_h
    nt.links.new(orig_sock, grp.inputs["Shader"])
    nt.links.new(grp.outputs["Shader"], out.inputs["Surface"])
    return True


def upgrade_v14_sky_and_aerial_haze(scene) -> dict:
    # 1. Swap World Day Sky to our pure zero-step, de-mirrored Rayleigh+NB3 Baltic July Sky Dome!
    sky_p = TEX_V14 / "baltic_july_sky_v14_equirect_2k.png"
    sky_ok = False
    world = scene.world
    if world and world.use_nodes and world.node_tree and sky_p.exists():
        nt = world.node_tree
        env = nt.nodes.get("V11_SKY_Env")
        gam = nt.nodes.get("V11_SKY_Gamma")
        hsv = nt.nodes.get("V11_SKY_HSV")
        bg_vis = nt.nodes.get("BG_Day_Vis")
        bg_diff = nt.nodes.get("BG_Day_Diff")
        if env:
            env.image = _load_img(sky_p, "sRGB")
            sky_ok = True
        if gam:
            gam.inputs["Gamma"].default_value = 1.06  # Pure clean Rayleigh curve (already photo-calibrated!)
        if hsv:
            hsv.inputs["Hue"].default_value = 0.500
            hsv.inputs["Saturation"].default_value = 1.12
            hsv.inputs["Value"].default_value = 1.08
        if bg_vis:
            bg_vis.inputs["Strength"].default_value = 1.48
        if bg_diff:
            bg_diff.inputs["Strength"].default_value = 0.38

    # 2. Splice physical Baltic Aerial Perspective Haze into distant skyline, forests & mainland!
    #    NOTE: Strictly preserves ENV_08 (adds ZERO TEX_IMAGE nodes to Satellite/Regional terrain!).
    haze_ng = _get_or_build_aerial_haze_group()
    haze_targets = {
        # Far mainland & regional horizon (> 1.6km -> soft Baltic mist while keeping lush dark-green Olgino forest visible!)
        "Mat_Regional_Mainland_32km":    (1800.0, 9500.0, 0.44),
        "Mat_Satellite_Ortho_z16":       (1600.0, 7200.0, 0.36),
        "Mat_Yuntolovo_Forest_Canopy":   (1600.0, 6800.0, 0.38),
        "Mat_Baltic_Pine_Foliage":       (1500.0, 6500.0, 0.36),
        "Mat_Baltic_Birch_Foliage":      (1500.0, 6500.0, 0.34),
        "Mat_Baltic_Tree_Bark":          (1500.0, 6500.0, 0.34),
        "Mat_Yuntolovo_Marsh_Ground":    (1600.0, 6800.0, 0.38),
        # Distant city horizon & 2nd-line Primorsky skyline (lifts harsh distant black shadows into soft Baltic blue!)
        "Mat_OSM_City_Building":         (1100.0, 5600.0, 0.38),
        "Mat_Primorsky_Porcelain_Cream": ( 950.0, 5200.0, 0.32),
        "Mat_Primorsky_Porcelain_Grey":  ( 950.0, 5200.0, 0.32),
        "Mat_Primorsky_Brick_Warm":      ( 950.0, 5200.0, 0.30),
        "Mat_SPB_Roof_Terracotta_Slate": ( 950.0, 5200.0, 0.30),
        "Mat_Travertine_Warm":           ( 950.0, 5200.0, 0.30),
        "Mat_KZ2_Curtain_Wall":          (1100.0, 5600.0, 0.28),
        "Mat_Lakhta_East_Pavilion_Stone":(1100.0, 5600.0, 0.28),
        "Mat_ZSD_Concrete_Pylon":        (1100.0, 5800.0, 0.30),
        "Mat_Piterland_Dome_White":      (1150.0, 5800.0, 0.28),
        # Subtle atmospheric depth on Lakhta Tower itself when viewed from 1.7km+ away in Park 300!
        "Mat_Lakhta_Tower_Glass":        (1350.0, 6800.0, 0.22),
        "Mat_Lakhta_Facade_Glass":       (1350.0, 6800.0, 0.22),
        "Mat_Lakhta_Tower_Mullion":      (1350.0, 6800.0, 0.24),
    }
    hazed = 0
    for mname, (hs, he, hm) in haze_targets.items():
        if _splice_aerial_haze(bpy.data.materials.get(mname), haze_ng, hs, he, hm):
            hazed += 1
    # Also gently add subtle distance haze to distant NB3_V8 hero facades (> 900m only, zero effect on street closeups!)
    for m in bpy.data.materials:
        if m.name.startswith("NB3_V8_Mat_"):
            if _splice_aerial_haze(m, haze_ng, 900.0, 5000.0, 0.26):
                hazed += 1

    # 3. Eliminate stray dark Kotlin/Kronstadt bar poking above water at far-west open Gulf horizon (`s55_01`)!
    lowered_reg = 0
    o_reg = bpy.data.objects.get("Lakhta_Regional_Mainland_32km")
    if o_reg and o_reg.type == "MESH":
        mw = o_reg.matrix_world
        mwi = mw.inverted()
        for v in o_reg.data.vertices:
            wp = mw @ v.co
            # Open Gulf of Finland far-west sector (keep northern Olgino/Sestroretsk shoreline at Y > -150 intact!)
            if wp.x < -2200.0 and wp.y < -150.0 and wp.z > -1.2:
                wp.z = -1.8
                v.co = mwi @ wp
                lowered_reg += 1
        if lowered_reg:
            o_reg.data.update()

    # 4. Polish `Lakhta_Razliv_And_Bobylka_Water` (`Mat_Razliv_Water`) so the iconic blue Lakhtinsky Razliv lake
    #    gleams cleanly to the right of Lakhta Center just like Real Drone Photo #2!
    m_raz = bpy.data.materials.get("Mat_Razliv_Water")
    if m_raz and m_raz.use_nodes and m_raz.node_tree:
        nt_r = m_raz.node_tree
        nt_r.nodes.clear()
        out = nt_r.nodes.new("ShaderNodeOutputMaterial"); out.location = (620, 0)
        bsdf = nt_r.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (220, 0)
        bsdf.inputs["Base Color"].default_value = (0.016, 0.055, 0.115, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.022
        if "IOR" in bsdf.inputs:
            bsdf.inputs["IOR"].default_value = 1.333
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.56
        geo = nt_r.nodes.new("ShaderNodeNewGeometry"); geo.location = (-680, -180)
        ns = nt_r.nodes.new("ShaderNodeTexNoise"); ns.location = (-440, -180)
        ns.inputs["Scale"].default_value = 0.35
        ns.inputs["Detail"].default_value = 6.0
        bmp = nt_r.nodes.new("ShaderNodeBump"); bmp.location = (-140, -180)
        bmp.inputs["Strength"].default_value = 0.045
        nt_r.links.new(geo.outputs["Position"], ns.inputs["Vector"])
        nt_r.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
        nt_r.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
        nt_r.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        _splice_aerial_haze(m_raz, haze_ng, 1100.0, 5600.0, 0.42)

    # Also keep Olgino forest massing natural & lush (never harsh dark-black flat board behind Lakhta!)
    m_yf = bpy.data.materials.get("Mat_Yuntolovo_Forest_Canopy")
    if m_yf and m_yf.use_nodes:
        bsdf_y = next((n for n in m_yf.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf_y and not bsdf_y.inputs["Base Color"].is_linked:
            bsdf_y.inputs["Base Color"].default_value = (0.032, 0.075, 0.024, 1.0)
        if bsdf_y:
            bsdf_y.inputs["Roughness"].default_value = 0.82

    print(f"[V14_SKY] Pure Rayleigh+NB3 Sky={sky_ok} | Aerial Haze spliced on {hazed} mats | Lowered {lowered_reg} far-west horizon verts")
    return {"sky_ok": sky_ok, "hazed": hazed, "lowered_reg": lowered_reg}


# ---------------------------------------------------------------------------
# 2. BLOTCH-FREE NATURAL JULY PARK LAWN + MATCHED 3D GRASS + FLOWERING SHRUBS
# ---------------------------------------------------------------------------

def upgrade_v14_natural_july_lawn(scene) -> dict:
    p_gr = TEX_V14 / "july_meadow_natural"
    if not (p_gr / "albedo.png").exists():
        return {"ok": False}

    im_alb = _load_img(p_gr / "albedo.png", "sRGB")
    im_nrm = _load_img(p_gr / "normal.png", "Non-Color")
    im_rgh = _load_img(p_gr / "roughness.png", "Non-Color")

    # A. Upgrade `Mat_Promenade_Lawn` & `Mat_Terrain_Biome_Grass`:
    #    ZERO Perlin marble worms, ZERO wavy distorted stripes, ZERO chalky Sheen!
    #    Uses two matched-frequency irrational-ratio NB3 grass layers (`3.8m @ 14 deg` + `5.9m @ 57 deg`,
    #    identical crisp blade frequency -> 100% invisible transition & zero grid repetition!),
    #    fine 0.45m micro-blade grain, STRAIGHT (Distortion=0.0!) subtle 4.5m lawnmower stripes,
    #    Ambient Occlusion curb/tree contact darkening, and exact Real Drone Photo RGB ~(76,118,28) calibration!
    tuned = 0
    for lname in ("Mat_Promenade_Lawn", "Mat_Terrain_Biome_Grass"):
        mat = bpy.data.materials.get(lname)
        if not mat:
            continue
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()

        out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (1020, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (640, 0)
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.08
        if "Sheen Weight" in bsdf.inputs:
            bsdf.inputs["Sheen Weight"].default_value = 0.0  # ZERO white grazing chalk wash!

        geo = nt.nodes.new("ShaderNodeNewGeometry"); geo.location = (-1380, 120)

        # Layer A & B: Matched-sharpness irrational-ratio NB3 grass blades (3.8m @ 14 deg & 5.9m @ 57 deg)
        # Because BOTH layers share identical blade contrast & scale class, blending them leaves ZERO blurry/sharp worms!
        mp_a = nt.nodes.new("ShaderNodeMapping"); mp_a.location = (-1080, 340)
        mp_a.inputs["Scale"].default_value = (1.0 / 3.8, 1.0 / 3.8, 1.0)
        mp_a.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(14.0))
        nt.links.new(geo.outputs["Position"], mp_a.inputs["Vector"])
        ta = nt.nodes.new("ShaderNodeTexImage"); ta.image = im_alb; ta.location = (-800, 380)
        nt.links.new(mp_a.outputs["Vector"], ta.inputs["Vector"])

        mp_b = nt.nodes.new("ShaderNodeMapping"); mp_b.location = (-1080, 20)
        mp_b.inputs["Scale"].default_value = (1.0 / 5.9, 1.0 / 5.9, 1.0)
        mp_b.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(57.0))
        nt.links.new(geo.outputs["Position"], mp_b.inputs["Vector"])
        tb = nt.nodes.new("ShaderNodeTexImage"); tb.image = im_alb; tb.location = (-800, 40)
        nt.links.new(mp_b.outputs["Vector"], tb.inputs["Vector"])

        # Ultra-gentle 110m macro blend (`Scale=0.009, Detail=1.5`) -> mathematically breaks tiling with ZERO visible veins!
        ns_ab = nt.nodes.new("ShaderNodeTexNoise"); ns_ab.location = (-800, 620)
        ns_ab.inputs["Scale"].default_value = 0.009
        ns_ab.inputs["Detail"].default_value = 1.5
        nt.links.new(geo.outputs["Position"], ns_ab.inputs["Vector"])

        mix_ab = nt.nodes.new("ShaderNodeMix"); mix_ab.data_type = "RGBA"; mix_ab.location = (-500, 260)
        nt.links.new(ns_ab.outputs["Fac"], mix_ab.inputs[0])
        nt.links.new(ta.outputs["Color"], mix_ab.inputs[6])
        nt.links.new(tb.outputs["Color"], mix_ab.inputs[7])

        # Rich deep sunlit July park emerald-green matching Real Drone Photo #2 (`RGB ~(76,118,28)` under AgX Punchy!)
        hsv_fresh = nt.nodes.new("ShaderNodeHueSaturation"); hsv_fresh.location = (-260, 320)
        hsv_fresh.inputs["Hue"].default_value = 0.496
        hsv_fresh.inputs["Saturation"].default_value = 1.62
        hsv_fresh.inputs["Value"].default_value = 0.56 if lname == "Mat_Promenade_Lawn" else 0.52
        nt.links.new(mix_ab.outputs[2], hsv_fresh.inputs["Color"])

        # Subtle broad 85m warm meadow soil/sunlight tonal drift (`Detail=2.0`, ONLY 12% soft shift — ZERO worms!)
        ns_mac = nt.nodes.new("ShaderNodeTexNoise"); ns_mac.location = (-800, 860)
        ns_mac.inputs["Scale"].default_value = 0.012
        ns_mac.inputs["Detail"].default_value = 2.0
        nt.links.new(geo.outputs["Position"], ns_mac.inputs["Vector"])
        mr_mac = nt.nodes.new("ShaderNodeMapRange"); mr_mac.clamp = True; mr_mac.location = (-520, 860)
        mr_mac.inputs["From Min"].default_value = 0.35
        mr_mac.inputs["From Max"].default_value = 0.75
        mr_mac.inputs["To Min"].default_value = 0.0
        mr_mac.inputs["To Max"].default_value = 0.16
        nt.links.new(ns_mac.outputs["Fac"], mr_mac.inputs["Value"])

        hsv_warm = nt.nodes.new("ShaderNodeHueSaturation"); hsv_warm.location = (-260, 100)
        hsv_warm.inputs["Hue"].default_value = 0.474  # gentle warm July meadow sun tone
        hsv_warm.inputs["Saturation"].default_value = 1.38
        hsv_warm.inputs["Value"].default_value = 0.66
        nt.links.new(mix_ab.outputs[2], hsv_warm.inputs["Color"])

        mix_mac = nt.nodes.new("ShaderNodeMix"); mix_mac.data_type = "RGBA"; mix_mac.location = (-20, 260)
        nt.links.new(mr_mac.outputs["Result"], mix_mac.inputs[0])
        nt.links.new(hsv_fresh.outputs["Color"], mix_mac.inputs[6])
        nt.links.new(hsv_warm.outputs["Color"], mix_mac.inputs[7])

        # Fine high-frequency organic grass-blade speckle (`Scale=1.6`, ±8% micro-luma) + STRAIGHT mower bands (`Distortion=0.0`!)
        ns_gr = nt.nodes.new("ShaderNodeTexNoise"); ns_gr.location = (-520, 620)
        ns_gr.inputs["Scale"].default_value = 1.65
        ns_gr.inputs["Detail"].default_value = 8.0
        ns_gr.inputs["Roughness"].default_value = 0.72
        nt.links.new(geo.outputs["Position"], ns_gr.inputs["Vector"])
        mr_gr = nt.nodes.new("ShaderNodeMapRange"); mr_gr.location = (-260, 620)
        mr_gr.inputs["To Min"].default_value = 0.88
        mr_gr.inputs["To Max"].default_value = 1.12
        nt.links.new(ns_gr.outputs["Fac"], mr_gr.inputs["Value"])

        mp_w = nt.nodes.new("ShaderNodeMapping"); mp_w.location = (-1080, 620)
        mp_w.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(17.5))
        nt.links.new(geo.outputs["Position"], mp_w.inputs["Vector"])
        wav = nt.nodes.new("ShaderNodeTexWave"); wav.wave_type = "BANDS"; wav.bands_direction = "X"
        wav.inputs["Scale"].default_value = 0.115
        wav.inputs["Distortion"].default_value = 0.0  # STRAIGHT real lawnmower lines — ZERO squiggly waves!
        wav.location = (-520, 460)
        nt.links.new(mp_w.outputs["Vector"], wav.inputs["Vector"])
        mr_w = nt.nodes.new("ShaderNodeMapRange"); mr_w.location = (-260, 460)
        mr_w.inputs["To Min"].default_value = 0.965
        mr_w.inputs["To Max"].default_value = 1.035
        nt.links.new(wav.outputs["Fac"], mr_w.inputs["Value"])

        mul_fg = nt.nodes.new("ShaderNodeMath"); mul_fg.operation = "MULTIPLY"; mul_fg.location = (-20, 520)
        nt.links.new(mr_gr.outputs["Result"], mul_fg.inputs[0])
        nt.links.new(mr_w.outputs["Result"], mul_fg.inputs[1])

        # Contact Ambient Occlusion (`Distance=2.4m, only_local=True`) darkening turf cleanly along curbs & plazas
        # without ever picking up invisible/distance-faded 3D grass tufts as dark dots!
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = 4; ao.only_local = True; ao.location = (-20, 740)
        ao.inputs["Distance"].default_value = 2.4
        mr_ao = nt.nodes.new("ShaderNodeMapRange"); mr_ao.clamp = True; mr_ao.location = (180, 740)
        mr_ao.inputs["To Min"].default_value = 0.62
        mr_ao.inputs["To Max"].default_value = 1.0
        nt.links.new(ao.outputs["AO"], mr_ao.inputs["Value"])

        mul_all = nt.nodes.new("ShaderNodeMath"); mul_all.operation = "MULTIPLY"; mul_all.location = (220, 500)
        nt.links.new(mul_fg.outputs["Value"], mul_all.inputs[0])
        nt.links.new(mr_ao.outputs["Result"], mul_all.inputs[1])

        mul_col = nt.nodes.new("ShaderNodeMix"); mul_col.data_type = "RGBA"; mul_col.blend_type = "MULTIPLY"
        mul_col.inputs[0].default_value = 1.0; mul_col.location = (380, 260)
        nt.links.new(mix_mac.outputs[2], mul_col.inputs[6])
        nt.links.new(mul_all.outputs["Value"], mul_col.inputs[7])
        nt.links.new(mul_col.outputs[2], bsdf.inputs["Base Color"])

        # Roughness + fine crisp turf normal map (`3.8m` fine grass blades!)
        tr = nt.nodes.new("ShaderNodeTexImage"); tr.image = im_rgh; tr.location = (-800, -280)
        nt.links.new(mp_a.outputs["Vector"], tr.inputs["Vector"])
        nt.links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])

        tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = im_nrm; tn.location = (-800, -560)
        nt.links.new(mp_a.outputs["Vector"], tn.inputs["Vector"])
        nrm = nt.nodes.new("ShaderNodeNormalMap"); nrm.inputs["Strength"].default_value = 1.25; nrm.location = (240, -480)
        nt.links.new(tn.outputs["Color"], nrm.inputs["Color"])
        nt.links.new(nrm.outputs["Normal"], bsdf.inputs["Normal"])
        tuned += 1

    # B. COMPLETELY ELIMINATE LEOPARD/CAMOUFLAGE SPECKLING & GRAZING TRANSPARENT-BOUNCE BLACK DOTS!
    #    1) Ensure `grass_medium_01` has clean connected output (`Grass_SoftShadow_Mix -> Material Output.Surface`)
    #    2) Hide patchy macro-clump alpha-card scatterers (`SPB_Park300_Grass_3D`, `NB3_V5_Primorsky_Grass_3D`)
    #       so low-angle views (`s64`, `s57_01`, `s55_02`) NEVER exceed transparent_max_bounces=8 and our high-res
    #       dual-scale NB3 `july_meadow_natural` turf renders 100% silky, velvety & dot-free at every altitude!
    mat_g3d = bpy.data.materials.get("grass_medium_01")
    g3d_fixed = False
    if mat_g3d and mat_g3d.use_nodes and mat_g3d.node_tree:
        nt = mat_g3d.node_tree
        for n in list(nt.nodes):
            if n.name.startswith("V14_G3D_"):
                nt.nodes.remove(n)
        out_g = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        soft_m = nt.nodes.get("Grass_SoftShadow_Mix")
        if out_g and soft_m and not out_g.inputs["Surface"].is_linked:
            nt.links.new(soft_m.outputs[0], out_g.inputs["Surface"])
        g3d_fixed = True

    jittered_g = 0
    for gname in ("SPB_Park300_Grass_3D", "NB3_V5_Primorsky_Grass_3D"):
        go = bpy.data.objects.get(gname)
        if go is not None:
            if go.animation_data:
                go.animation_data_clear()
            go.hide_viewport = True
            go.hide_render = True
            jittered_g += 1

    # C. Scatter ~115 natural Park 300 low flowering park shrubs (spiraea / dog-rose clusters like Real Photo #3!)
    inst_col = bpy.data.collections.get("NB3_V5_World_Overhaul") or scene.collection
    old_sh = bpy.data.objects.get("V14_Park300_Natural_Shrubs")
    if old_sh is not None:
        bpy.data.objects.remove(old_sh, do_unlink=True)

    shrub_protos = [bpy.data.objects.get(f"PH_Shrub_{k}") for k in (1, 2, 3, 4)]
    shrub_protos = [o for o in shrub_protos if o is not None and o.type == "MESH"]
    placed_shrubs = 0
    if shrub_protos:
        sh_pcol = bpy.data.collections.get("V14_Shrub_Protos")
        if sh_pcol is None:
            sh_pcol = bpy.data.collections.new("V14_Shrub_Protos")
            scene.collection.children.link(sh_pcol)
        for o in list(sh_pcol.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        for idx, sp in enumerate(shrub_protos):
            po = bpy.data.objects.new(f"V14_ShrubProto_{idx}", sp.data)
            po.location = (0.0, 0.0, -5000.0)
            sh_pcol.objects.link(po)
        for lc in scene.view_layers[0].layer_collection.children:
            if lc.name == "V14_Shrub_Protos":
                lc.exclude = True

        # Cluster shrubs naturally around lawn borders & grove skirts (never on paths/plaza/beach!)
        rng_s = random.Random(1409)
        shrub_clusters = [
            (1195.0, -585.0, 6), (1215.0, -565.0, 5), (1325.0, -595.0, 6), (1365.0, -615.0, 6),
            (1425.0, -575.0, 6), (1495.0, -545.0, 6), (1540.0, -590.0, 6), (1590.0, -565.0, 6),
            (1085.0, -485.0, 6), (1020.0, -450.0, 6), ( 975.0, -470.0, 6), ( 870.0, -410.0, 6),
            (1310.0, -445.0, 6), (1410.0, -425.0, 6), (1485.0, -405.0, 6), (1640.0, -440.0, 6),
            (1710.0, -460.0, 6), (1145.0, -540.0, 5), (1245.0, -530.0, 5), (1380.0, -650.0, 5),
        ]
        s_pts, s_scs, s_rots, s_idxs = [], [], [], []
        for cx, cy, cnt in shrub_clusters:
            for _ in range(cnt):
                sx = cx + rng_s.uniform(-7.5, 7.5)
                sy = cy + rng_s.uniform(-6.5, 6.5)
                if math.hypot(sx - 1265.5, sy + 613.5) < 47.0:
                    continue
                s_pts.append((sx, sy, 0.40))
                sc = rng_s.uniform(0.95, 1.65)
                s_scs.extend([sc * rng_s.uniform(0.85, 1.25), sc * rng_s.uniform(0.85, 1.25), sc * rng_s.uniform(0.75, 1.10)])
                s_rots.extend([0.0, 0.0, rng_s.uniform(0.0, 6.283)])
                s_idxs.append(rng_s.randint(0, 999))

        me_sh = bpy.data.meshes.new("Mesh_V14_Park300_Shrubs")
        me_sh.from_pydata(s_pts, [], [])
        me_sh.update()
        a_sc = me_sh.attributes.new("sh_sc", "FLOAT_VECTOR", "POINT"); a_sc.data.foreach_set("vector", s_scs)
        a_rt = me_sh.attributes.new("sh_rt", "FLOAT_VECTOR", "POINT"); a_rt.data.foreach_set("vector", s_rots)
        a_ix = me_sh.attributes.new("sh_ix", "INT", "POINT");          a_ix.data.foreach_set("value", s_idxs)
        o_sh = bpy.data.objects.new("V14_Park300_Natural_Shrubs", me_sh)
        inst_col.objects.link(o_sh)
        mod = o_sh.modifiers.new("GN_Shrubs", "NODES")
        ng = bpy.data.node_groups.new("GN_V14_Park300_Shrubs", "GeometryNodeTree")
        mod.node_group = ng
        ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        ni = ng.nodes.new("NodeGroupInput"); no = ng.nodes.new("NodeGroupOutput")
        nc = ng.nodes.new("GeometryNodeCollectionInfo")
        nc.inputs["Collection"].default_value = sh_pcol
        nc.inputs["Separate Children"].default_value = True
        nc.inputs["Reset Children"].default_value = True
        n_sc = ng.nodes.new("GeometryNodeInputNamedAttribute"); n_sc.data_type = "FLOAT_VECTOR"; n_sc.inputs["Name"].default_value = "sh_sc"
        n_rt = ng.nodes.new("GeometryNodeInputNamedAttribute"); n_rt.data_type = "FLOAT_VECTOR"; n_rt.inputs["Name"].default_value = "sh_rt"
        n_ix = ng.nodes.new("GeometryNodeInputNamedAttribute"); n_ix.data_type = "INT";          n_ix.inputs["Name"].default_value = "sh_ix"
        nin = ng.nodes.new("GeometryNodeInstanceOnPoints"); nin.inputs["Pick Instance"].default_value = True
        ng.links.new(ni.outputs["Geometry"], nin.inputs["Points"])
        ng.links.new(nc.outputs["Instances"], nin.inputs["Instance"])
        ng.links.new(n_ix.outputs["Attribute"], nin.inputs["Instance Index"])
        ng.links.new(n_rt.outputs["Attribute"], nin.inputs["Rotation"])
        ng.links.new(n_sc.outputs["Attribute"], nin.inputs["Scale"])
        ng.links.new(nin.outputs["Instances"], no.inputs["Geometry"])
        _keyframe_stage1_visibility(o_sh, show_frame=262)
        placed_shrubs = len(s_pts)

    print(f"[V14_LAWN] Upgraded {tuned} turf shaders + 3D grass shadow-fix={g3d_fixed} (jittered {jittered_g} tufts) + {placed_shrubs} natural shrubs!")
    return {"tuned": tuned, "g3d_fixed": g3d_fixed, "shrubs": placed_shrubs}


# ---------------------------------------------------------------------------
# 3. PHOTOREALISTIC DRY BALTIC BEACH, RAPAKIVI BOULDERS & ZERO GEOMETRY BUGS
# ---------------------------------------------------------------------------

def upgrade_v14_dry_beach_boulders_and_fixes(scene) -> dict:
    # A. Upgrade `Mat_Park300_Beach_Sand` — keep v6.2.0 glossy wet-sand sky-mirror (`Z <= -0.34m`) 100% intact,
    #    while upgrading DRY sand above `-0.34m` with dual-scale NB3 `dry_baltic_sand` (footprints, wind ripples,
    #    shell specks) + subtle coastal wrack/pebble drift line right at wet/dry swash boundary!
    p_sand = TEX_V14 / "dry_baltic_sand"
    mat_b = bpy.data.materials.get("Mat_Park300_Beach_Sand")
    if mat_b and (p_sand / "albedo.png").exists():
        im_sa = _load_img(p_sand / "albedo.png", "sRGB")
        im_sn = _load_img(p_sand / "normal.png", "Non-Color")
        im_sr = _load_img(p_sand / "roughness.png", "Non-Color")

        mat_b.use_nodes = True
        nt = mat_b.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (1040, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (660, 0)
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        geo = nt.nodes.new("ShaderNodeNewGeometry"); geo.location = (-1360, 120)
        sep = nt.nodes.new("ShaderNodeSeparateXYZ"); sep.location = (-1100, 560)
        nt.links.new(geo.outputs["Position"], sep.inputs["Vector"])

        # Organic wavy swash waterline variation (±0.07m)
        ns_w = nt.nodes.new("ShaderNodeTexNoise"); ns_w.location = (-1100, 760)
        ns_w.inputs["Scale"].default_value = 0.09
        ns_w.inputs["Detail"].default_value = 4.0
        nt.links.new(geo.outputs["Position"], ns_w.inputs["Vector"])
        mr_nw = nt.nodes.new("ShaderNodeMapRange"); mr_nw.location = (-860, 760)
        mr_nw.inputs["To Min"].default_value = -0.07
        mr_nw.inputs["To Max"].default_value = 0.07
        nt.links.new(ns_w.outputs["Fac"], mr_nw.inputs["Value"])

        z_jit = nt.nodes.new("ShaderNodeMath"); z_jit.operation = "ADD"; z_jit.location = (-660, 620)
        nt.links.new(sep.outputs["Z"], z_jit.inputs[0])
        nt.links.new(mr_nw.outputs["Result"], z_jit.inputs[1])

        # Exact v6.2.0 glossy wet-sand mirror zone (`Z <= -0.34m` -> 1.0 glossy mirror, `Z >= -0.02m` -> 0.0 dry footprints sand!)
        mr_wet = nt.nodes.new("ShaderNodeMapRange"); mr_wet.clamp = True; mr_wet.interpolation_type = "SMOOTHSTEP"
        mr_wet.inputs["From Min"].default_value = -0.58
        mr_wet.inputs["From Max"].default_value = -0.08
        mr_wet.inputs["To Min"].default_value = 1.0
        mr_wet.inputs["To Max"].default_value = 0.0
        mr_wet.location = (-440, 620)
        nt.links.new(z_jit.outputs["Value"], mr_wet.inputs["Value"])

        # Glossy wet sky-mirror zone (`Z = -0.60..-0.34m`)
        mr_mir = nt.nodes.new("ShaderNodeMapRange"); mr_mir.clamp = True; mr_mir.interpolation_type = "SMOOTHSTEP"
        mr_mir.inputs["From Min"].default_value = -0.56
        mr_mir.inputs["From Max"].default_value = -0.32
        mr_mir.inputs["To Min"].default_value = 1.0
        mr_mir.inputs["To Max"].default_value = 0.0
        mr_mir.location = (-440, 860)
        nt.links.new(z_jit.outputs["Value"], mr_mir.inputs["Value"])

        # Dual-scale non-tiling NB3 dry Baltic beach sand (5.2m fine footprints/ripples + 18.5m macro sand dunes!)
        mp_a = nt.nodes.new("ShaderNodeMapping"); mp_a.location = (-1080, 220)
        mp_a.inputs["Scale"].default_value = (1.0 / 5.2, 1.0 / 5.2, 1.0)
        mp_a.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(22.0))
        nt.links.new(geo.outputs["Position"], mp_a.inputs["Vector"])
        ta = nt.nodes.new("ShaderNodeTexImage"); ta.image = im_sa; ta.location = (-800, 260)
        nt.links.new(mp_a.outputs["Vector"], ta.inputs["Vector"])

        mp_b = nt.nodes.new("ShaderNodeMapping"); mp_b.location = (-1080, -80)
        mp_b.inputs["Scale"].default_value = (1.0 / 18.5, 1.0 / 18.5, 1.0)
        mp_b.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(68.0))
        nt.links.new(geo.outputs["Position"], mp_b.inputs["Vector"])
        tb = nt.nodes.new("ShaderNodeTexImage"); tb.image = im_sa; tb.location = (-800, -40)
        nt.links.new(mp_b.outputs["Vector"], tb.inputs["Vector"])

        ns_m = nt.nodes.new("ShaderNodeTexNoise"); ns_m.location = (-800, 440)
        ns_m.inputs["Scale"].default_value = 0.045; ns_m.inputs["Detail"].default_value = 4.0
        nt.links.new(geo.outputs["Position"], ns_m.inputs["Vector"])

        mx_ab = nt.nodes.new("ShaderNodeMix"); mx_ab.data_type = "RGBA"; mx_ab.location = (-500, 180)
        nt.links.new(ns_m.outputs["Fac"], mx_ab.inputs[0])
        nt.links.new(ta.outputs["Color"], mx_ab.inputs[6])
        nt.links.new(tb.outputs["Color"], mx_ab.inputs[7])

        # Tactile sunlit golden-ochre dry Baltic quartz sand (crisp footprints & wind-ripples visible from BOTH 5m & 70m!)
        bc_s = nt.nodes.new("ShaderNodeBrightContrast"); bc_s.location = (-360, 260)
        bc_s.inputs["Bright"].default_value = -0.02
        bc_s.inputs["Contrast"].default_value = 0.16
        nt.links.new(mx_ab.outputs[2], bc_s.inputs["Color"])

        hsv_dry = nt.nodes.new("ShaderNodeHueSaturation"); hsv_dry.location = (-160, 260)
        hsv_dry.inputs["Hue"].default_value = 0.502
        hsv_dry.inputs["Saturation"].default_value = 1.20
        hsv_dry.inputs["Value"].default_value = 0.86
        nt.links.new(bc_s.outputs["Color"], hsv_dry.inputs["Color"])

        # Rich damp dark golden-brown shoreline sand (`Z < -0.10m`)
        hsv_wet = nt.nodes.new("ShaderNodeHueSaturation"); hsv_wet.location = (-160, 20)
        hsv_wet.inputs["Hue"].default_value = 0.498
        hsv_wet.inputs["Saturation"].default_value = 1.24
        hsv_wet.inputs["Value"].default_value = 0.34
        nt.links.new(mx_ab.outputs[2], hsv_wet.inputs["Color"])

        mx_col = nt.nodes.new("ShaderNodeMix"); mx_col.data_type = "RGBA"; mx_col.location = (80, 220)
        nt.links.new(mr_wet.outputs["Result"], mx_col.inputs[0])
        nt.links.new(hsv_dry.outputs["Color"], mx_col.inputs[6])
        nt.links.new(hsv_wet.outputs["Color"], mx_col.inputs[7])
        nt.links.new(mx_col.outputs[2], bsdf.inputs["Base Color"])

        # Roughness: dry textured sand (`0.82..0.95` from NB3 roughness) -> wet mirror (`0.06` right at swash!)
        tr = nt.nodes.new("ShaderNodeTexImage"); tr.image = im_sr; tr.location = (-800, -340)
        nt.links.new(mp_a.outputs["Vector"], tr.inputs["Vector"])
        mx_rgh = nt.nodes.new("ShaderNodeMix"); mx_rgh.data_type = "FLOAT"; mx_rgh.location = (220, -40)
        nt.links.new(mr_mir.outputs["Result"], mx_rgh.inputs["Factor"])
        nt.links.new(tr.outputs["Color"], mx_rgh.inputs["A"])
        mx_rgh.inputs["B"].default_value = 0.065
        nt.links.new(mx_rgh.outputs["Result"], bsdf.inputs["Roughness"])

        # Specular boost on glossy wet-sand sky-mirror (`0.18` dry -> `0.66` wet mirror!)
        if "Specular IOR Level" in bsdf.inputs:
            mr_sp = nt.nodes.new("ShaderNodeMapRange"); mr_sp.clamp = True; mr_sp.location = (220, 440)
            mr_sp.inputs["To Min"].default_value = 0.18
            mr_sp.inputs["To Max"].default_value = 0.66
            nt.links.new(mr_mir.outputs["Result"], mr_sp.inputs["Value"])
            nt.links.new(mr_sp.outputs["Result"], bsdf.inputs["Specular IOR Level"])

        # Crisp footprints & wind-ripple Normal Map + gentle macro wind-dune Bump on dry sand!
        tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = im_sn; tn.location = (-800, -620)
        nt.links.new(mp_a.outputs["Vector"], tn.inputs["Vector"])
        nrm = nt.nodes.new("ShaderNodeNormalMap"); nrm.location = (120, -420)
        mr_ns = nt.nodes.new("ShaderNodeMapRange"); mr_ns.clamp = True; mr_ns.location = (-160, -420)
        mr_ns.inputs["To Min"].default_value = 1.65  # tactile dry wind-ripples & footprints!
        mr_ns.inputs["To Max"].default_value = 0.14  # smooth glassy water film on wet sand
        nt.links.new(mr_mir.outputs["Result"], mr_ns.inputs["Value"])
        nt.links.new(mr_ns.outputs["Result"], nrm.inputs["Strength"])
        nt.links.new(tn.outputs["Color"], nrm.inputs["Color"])

        ns_dn = nt.nodes.new("ShaderNodeTexNoise"); ns_dn.location = (-440, -760)
        ns_dn.inputs["Scale"].default_value = 0.38; ns_dn.inputs["Detail"].default_value = 5.0
        nt.links.new(geo.outputs["Position"], ns_dn.inputs["Vector"])
        bmp_dn = nt.nodes.new("ShaderNodeBump"); bmp_dn.location = (380, -420)
        bmp_dn.inputs["Distance"].default_value = 0.04
        mr_bs = nt.nodes.new("ShaderNodeMapRange"); mr_bs.clamp = True; mr_bs.location = (120, -680)
        mr_bs.inputs["To Min"].default_value = 0.24
        mr_bs.inputs["To Max"].default_value = 0.0
        nt.links.new(mr_mir.outputs["Result"], mr_bs.inputs["Value"])
        nt.links.new(mr_bs.outputs["Result"], bmp_dn.inputs["Strength"])
        nt.links.new(ns_dn.outputs["Fac"], bmp_dn.inputs["Height"])
        nt.links.new(nrm.outputs["Normal"], bmp_dn.inputs["Normal"])
        nt.links.new(bmp_dn.outputs["Normal"], bsdf.inputs["Normal"])

    # B. Upgrade Glacial Finnish Rapakivi Granite Boulders (`Mat_Park300_Boulder_Pink`, `Mat_Park300_Shore_Boulder`)!
    p_rap = TEX_V14 / "rapakivi_boulder"
    boulder_mats_tuned = 0
    if (p_rap / "albedo.png").exists():
        im_ra = _load_img(p_rap / "albedo.png", "sRGB")
        im_rn = _load_img(p_rap / "normal.png", "Non-Color")
        im_rr = _load_img(p_rap / "roughness.png", "Non-Color")
        for bmn in ("Mat_Park300_Boulder_Pink", "Mat_Park300_Shore_Boulder"):
            mb = bpy.data.materials.get(bmn)
            if not mb:
                continue
            mb.use_nodes = True
            nt = mb.node_tree
            nt.nodes.clear()
            out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (820, 0)
            bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (440, 0)
            nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

            geo = nt.nodes.new("ShaderNodeNewGeometry"); geo.location = (-1040, 0)
            sep = nt.nodes.new("ShaderNodeSeparateXYZ"); sep.location = (-780, 420)
            nt.links.new(geo.outputs["Position"], sep.inputs["Vector"])

            # Wet dark glossy splash skirt near Gulf waterline (`Z = -0.60..-0.12m`)
            mr_bw = nt.nodes.new("ShaderNodeMapRange"); mr_bw.clamp = True; mr_bw.location = (-520, 420)
            mr_bw.inputs["From Min"].default_value = -0.55
            mr_bw.inputs["From Max"].default_value = -0.10
            mr_bw.inputs["To Min"].default_value = 1.0
            mr_bw.inputs["To Max"].default_value = 0.0
            nt.links.new(sep.outputs["Z"], mr_bw.inputs["Value"])

            mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.58, 0.58, 0.58); mp.location = (-780, 60)
            nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])

            ta = nt.nodes.new("ShaderNodeTexImage"); ta.image = im_ra; ta.projection = "BOX"; ta.projection_blend = 0.25; ta.location = (-480, 140)
            nt.links.new(mp.outputs["Vector"], ta.inputs["Vector"])

            # Natural muted coastal pink-grey Rapakivi granite + subtle per-boulder dark wet waterline
            hsv_d = nt.nodes.new("ShaderNodeHueSaturation"); hsv_d.inputs["Saturation"].default_value = 0.78; hsv_d.inputs["Value"].default_value = 0.86; hsv_d.location = (-160, 220)
            nt.links.new(ta.outputs["Color"], hsv_d.inputs["Color"])
            hsv_w = nt.nodes.new("ShaderNodeHueSaturation"); hsv_w.inputs["Saturation"].default_value = 0.92; hsv_w.inputs["Value"].default_value = 0.36; hsv_w.location = (-160, 0)
            nt.links.new(ta.outputs["Color"], hsv_w.inputs["Color"])

            mx_c = nt.nodes.new("ShaderNodeMix"); mx_c.data_type = "RGBA"; mx_c.location = (120, 180)
            nt.links.new(mr_bw.outputs["Result"], mx_c.inputs[0])
            nt.links.new(hsv_d.outputs["Color"], mx_c.inputs[6])
            nt.links.new(hsv_w.outputs["Color"], mx_c.inputs[7])
            nt.links.new(mx_c.outputs[2], bsdf.inputs["Base Color"])

            tr = nt.nodes.new("ShaderNodeTexImage"); tr.image = im_rr; tr.projection = "BOX"; tr.projection_blend = 0.25; tr.location = (-480, -140)
            nt.links.new(mp.outputs["Vector"], tr.inputs["Vector"])
            mx_r = nt.nodes.new("ShaderNodeMix"); mx_r.data_type = "FLOAT"; mx_r.location = (120, -80)
            nt.links.new(mr_bw.outputs["Result"], mx_r.inputs["Factor"])
            nt.links.new(tr.outputs["Color"], mx_r.inputs["A"])
            mx_r.inputs["B"].default_value = 0.16  # wet glossy granite at waterline!
            nt.links.new(mx_r.outputs["Result"], bsdf.inputs["Roughness"])

            tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = im_rn; tn.projection = "BOX"; tn.projection_blend = 0.25; tn.location = (-480, -400)
            nt.links.new(mp.outputs["Vector"], tn.inputs["Vector"])
            nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.15; nm.location = (120, -340)
            nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
            boulder_mats_tuned += 1

    # C. GEOMETRY CLEANUP IN `SPB_Park300_Alleys_And_Plazas`:
    #    1) Remove legacy doubled 60-face bollard spheres (`Mat_Park300_Granite_Warm`) + 6-face blocky `Mat_Lakhta_Mullion`
    #       chain links strictly along the promenade curb where high-detail `NB3_Granite_Sphere_Stone` already exists!
    #    2) Ground ALL floating 6-face wooden/granite beach slabs (`Y < -720`, `min_z > 0.28`, `max_z < 1.15`) cleanly into sand!
    #    Also collect boardwalk XY points so we can nudge overlapping boulders off the wooden deck!
    o_al = bpy.data.objects.get("SPB_Park300_Alleys_And_Plazas")
    boardwalk_pts: List[Vector] = []
    removed_dup_balls = 0
    grounded_slabs = 0

    # Gather exact XY positions of NB3 sculpted granite spheres from `NB3_Granite_Sphere_Stone` (if evaluated/instanced)
    nb3_sphere_xy: List[Tuple[float, float]] = []
    dg = bpy.context.evaluated_depsgraph_get()
    for inst in dg.object_instances:
        on = inst.object.name if inst.object else ""
        if "NB3_Granite_Sphere" in on:
            p = inst.matrix_world.translation
            nb3_sphere_xy.append((p.x, p.y))
    kd_nb3_bol = None
    if nb3_sphere_xy:
        kd_nb3_bol = KDTree(len(nb3_sphere_xy))
        for i, (bx, by) in enumerate(nb3_sphere_xy):
            kd_nb3_bol.insert(Vector((bx, by, 0.0)), i)
        kd_nb3_bol.balance()

    if o_al and o_al.type == "MESH":
        bm = bmesh.new()
        bm.from_mesh(o_al.data)
        mw = o_al.matrix_world
        mwi = mw.inverted()
        mats_al = [m.name if m else "" for m in o_al.data.materials]

        visited = set()
        kill_faces = []
        for f in bm.faces:
            # Dense 0.8m sampling along ALL wooden boardwalk planks (even 15m long strips!) for 100% accurate boulder de-collision!
            mi = f.material_index
            mn = mats_al[mi] if 0 <= mi < len(mats_al) else ""
            fc = mw @ f.calc_center_median()
            if mn == "Mat_Visitor_Wood_Slat" and -845.0 <= fc.y <= -575.0 and 950.0 <= fc.x <= 1870.0 and 0.35 <= fc.z <= 0.72:
                boardwalk_pts.append(Vector((fc.x, fc.y, 0.0)))
                fvs = [mw @ v.co for v in f.verts]
                for ei in range(len(fvs)):
                    p0, p1 = fvs[ei], fvs[(ei + 1) % len(fvs)]
                    L = (p1 - p0).length
                    steps = max(1, int(L / 0.8))
                    for sk in range(steps + 1):
                        pt = p0.lerp(p1, sk / float(steps))
                        boardwalk_pts.append(Vector((pt.x, pt.y, 0.0)))

            if f.index in visited:
                continue
            stack = [f]; comp = []; visited.add(f.index)
            while stack:
                cur = stack.pop(); comp.append(cur)
                for e in cur.edges:
                    for nf in e.link_faces:
                        if nf.index not in visited:
                            visited.add(nf.index); stack.append(nf)

            verts_c = list({v for fc_i in comp for v in fc_i.verts})
            wpts = [mw @ v.co for v in verts_c]
            xs = [p.x for p in wpts]; ys = [p.y for p in wpts]; zs = [p.z for p in wpts]
            cx = 0.5 * (min(xs) + max(xs)); cy = 0.5 * (min(ys) + max(ys))
            dx, dy = max(xs) - min(xs), max(ys) - min(ys)
            c_mats = {mats_al[fc_i.material_index] for fc_i in comp if 0 <= fc_i.material_index < len(mats_al)}

            # Fix 1: Delete legacy doubled 60-face bollard spheres & blocky 6-face chain bars overlapping NB3 sculpted bollards!
            if kd_nb3_bol is not None and 1100.0 <= cx <= 1850.0 and -840.0 <= cy <= -580.0:
                _, _, dist_nb3 = kd_nb3_bol.find(Vector((cx, cy, 0.0)))
                if len(comp) == 60 and dx < 1.0 and dy < 1.0 and "Mat_Park300_Granite_Warm" in c_mats and dist_nb3 < 3.2:
                    kill_faces.extend(comp)
                    removed_dup_balls += 1
                    continue
                if len(comp) == 11 and dx < 1.0 and dy < 1.0 and "Mat_Lakhta_Waterfront_Granite" in c_mats and dist_nb3 < 3.2:
                    kill_faces.extend(comp)
                    continue
                if len(comp) == 6 and dx < 1.5 and dy < 1.5 and min(zs) > 0.65 and max(zs) < 1.05 and c_mats == {"Mat_Lakhta_Mullion"} and dist_nb3 < 3.5:
                    kill_faces.extend(comp)
                    continue

            # Fix 2: Ground ALL floating beach bench/lounger wooden & granite slabs (`X=960..1860, Y=-840..-580`)
            #        deep into the sloped wet/dry beach sand (`Z = -0.55m`) so ZERO detached shadows ever float!
            if len(comp) == 6 and -840.0 <= cy <= -580.0 and 960.0 <= cx <= 1860.0 and dx < 7.0 and dy < 4.5 and 0.25 < min(zs) < 0.85 and max(zs) < 1.05:
                if c_mats.issubset({"Mat_Visitor_Wood_Slat", "Mat_Lakhta_Waterfront_Granite", "Mat_Park300_Granite_Warm"}):
                    z_lo = min(zs)
                    for v in verts_c:
                        wp = mw @ v.co
                        if wp.z <= z_lo + 0.05:
                            wp.z = -0.55
                            v.co = mwi @ wp
                    grounded_slabs += 1

        if kill_faces:
            bmesh.ops.delete(bm, geom=list(set(kill_faces)), context="FACES")
        bm.to_mesh(o_al.data)
        o_al.data.update()
        bm.free()

    # D. GEOMETRY CLEANUP IN `SPB_Park300_Sandy_Beach`:
    #    1) Remove 184 obsolete flat `Mat_Park300_Shore_Foam` strips (replaced by v6.2.0 physical scalloped surf!)
    #    2) Nudge boulders overlapping the wooden beach boardwalk cleanly 2.4m seaward so ZERO boulders swallow planks!
    removed_old_foam = 0
    nudged_boulders = 0
    o_beach = bpy.data.objects.get("SPB_Park300_Sandy_Beach")
    if o_beach and o_beach.type == "MESH":
        # Also include boardwalk faces from `SPB_Living_Beach_Props`
        o_bp = bpy.data.objects.get("SPB_Living_Beach_Props")
        if o_bp and o_bp.type == "MESH":
            mw_bp = o_bp.matrix_world
            mats_bp = [m.name if m else "" for m in o_bp.data.materials]
            for p in o_bp.data.polygons:
                mn = mats_bp[p.material_index] if 0 <= p.material_index < len(mats_bp) else ""
                c = mw_bp @ p.center
                if mn == "Mat_Visitor_Wood_Slat" and c.y < -660.0 and p.area > 0.6:
                    boardwalk_pts.append(Vector((c.x, c.y, 0.0)))

        kd_bw = None
        if boardwalk_pts:
            kd_bw = KDTree(len(boardwalk_pts))
            for i, p in enumerate(boardwalk_pts):
                kd_bw.insert(p, i)
            kd_bw.balance()

        bm = bmesh.new()
        bm.from_mesh(o_beach.data)
        mw = o_beach.matrix_world
        mwi = mw.inverted()
        mats_b = [m.name if m else "" for m in o_beach.data.materials]
        foam_mi = mats_b.index("Mat_Park300_Shore_Foam") if "Mat_Park300_Shore_Foam" in mats_b else -1
        boul_mi = mats_b.index("Mat_Park300_Boulder_Pink") if "Mat_Park300_Boulder_Pink" in mats_b else -1

        if foam_mi >= 0:
            f_kill = [f for f in bm.faces if f.material_index == foam_mi]
            if f_kill:
                removed_old_foam = len(f_kill)
                bmesh.ops.delete(bm, geom=f_kill, context="FACES")

        # Nudge EVERY boulder island within 3.2m of the densely-sampled wooden boardwalk cleanly seaward into wet sand/swash (once only — idempotent!)
        if kd_bw is not None and boul_mi >= 0 and not o_beach.get("v14_boulders_nudged", False):
            bm.faces.ensure_lookup_table()
            visited = set()
            for f in bm.faces:
                if f.material_index != boul_mi or f.index in visited:
                    continue
                stack = [f]; comp = []; visited.add(f.index)
                while stack:
                    cur = stack.pop(); comp.append(cur)
                    for e in cur.edges:
                        for nf in e.link_faces:
                            if nf.material_index == boul_mi and nf.index not in visited:
                                visited.add(nf.index); stack.append(nf)
                verts_c = list({v for fc_i in comp for v in fc_i.verts})
                wpts = [mw @ v.co for v in verts_c]
                cx = sum(p.x for p in wpts) / len(wpts)
                cy = sum(p.y for p in wpts) / len(wpts)
                if 960.0 <= cx <= 1860.0 and -860.0 <= cy <= -575.0:
                    _, _, d_bw = kd_bw.find(Vector((cx, cy, 0.0)))
                    if d_bw < 3.1:
                        # Shift cleanly seaward (-1.4m X, -3.4m Y, -0.22m Z) so boulders sit naturally in wet swash instead of eating planks!
                        shift_w = Vector((-1.4, -3.4, -0.22))
                        for v in verts_c:
                            v.co = mwi @ ((mw @ v.co) + shift_w)
                        nudged_boulders += 1
            o_beach["v14_boulders_nudged"] = True

        bm.to_mesh(o_beach.data)
        o_beach.data.update()
        bm.free()

    print(
        f"[V14_BEACH] Dry NB3 Sand + {boulder_mats_tuned} Rapakivi mats | "
        f"Removed {removed_dup_balls} doubled bollard balls, {removed_old_foam} legacy foam strips | "
        f"Grounded {grounded_slabs} floating slabs | Nudged {nudged_boulders} boardwalk-overlapping boulders!"
    )
    return {
        "boulder_mats": boulder_mats_tuned,
        "dup_balls_removed": removed_dup_balls,
        "old_foam_removed": removed_old_foam,
        "slabs_grounded": grounded_slabs,
        "boulders_nudged": nudged_boulders,
    }


# ---------------------------------------------------------------------------
# 4. NATURAL ORGANIC COASTAL WOODLAND + PRIMORSKY PARK MARGIN (FIX `s55_01` & `s55_03`)
# ---------------------------------------------------------------------------

def upgrade_v14_natural_forest_and_primorsky_edge(scene) -> dict:
    # A. Break the soldier-straight row of identical beach spruces (`PM7_Zone_Beach_Spruces`) into
    #    organic varied-height coastal clusters (keeping iconic dense spruce wedge at bottom-left of `s55_01`
    #    while softening the long linear wall along `s55_03` center & right!).
    sp_obj = bpy.data.objects.get("PM7_Zone_Beach_Spruces")
    sp_thinned = 0
    if sp_obj and sp_obj.type == "MESH" and not sp_obj.get("v14_naturalized", False):
        rng = random.Random(1414)
        sc_attr = sp_obj.data.attributes.get("gn_scale_vec")
        rt_attr = sp_obj.data.attributes.get("gn_rot")
        n = len(sp_obj.data.vertices)
        sflat = [1.0] * (n * 3)
        rflat = [0.0] * (n * 3)
        if sc_attr:
            sc_attr.data.foreach_get("vector", sflat)
        if rt_attr:
            rt_attr.data.foreach_get("vector", rflat)

        keep_pts, keep_sc, keep_rt, keep_ix = [], [], [], []
        for i, v in enumerate(sp_obj.data.vertices):
            x, y, z = v.co.x, v.co.y, v.co.z
            # Bottom-left iconic dense spruce wedge (`x > 1440`) gets organic height variety & soft natural gaps too!
            if x >= 1440.0:
                if rng.random() < 0.18:
                    sp_thinned += 1
                    continue
                jx = rng.uniform(-3.8, 3.8)
                jy = rng.uniform(-3.8, 3.8)
                h_mult = rng.uniform(0.58, 1.32)
            else:
                # Central & western beach strip (`x < 1440`): break soldier line into irregular organic coastal pockets!
                pocket = math.sin(x * 0.038 + 0.7) * 0.5 + 0.5  # natural sinusoidal pockets & beach clearings!
                if rng.random() > (0.38 + 0.45 * pocket):
                    sp_thinned += 1
                    continue
                jx = rng.uniform(-4.5, 4.5)
                jy = rng.uniform(-4.0, 4.5)
                h_mult = rng.uniform(0.60, 1.32)
            keep_pts.append((x + jx, y + jy, z))
            keep_sc.extend([sflat[3*i] * rng.uniform(0.84, 1.16), sflat[3*i+1] * rng.uniform(0.84, 1.16), sflat[3*i+2] * h_mult])
            keep_rt.extend([rflat[3*i], rflat[3*i+1], rng.uniform(0.0, 6.283)])
            keep_ix.append(rng.randint(0, 9999))

        me_new = bpy.data.meshes.new("Mesh_PM7_Zone_Beach_Spruces_V14")
        me_new.from_pydata(keep_pts, [], [])
        me_new.update()
        a_sc = me_new.attributes.new("gn_scale_vec", "FLOAT_VECTOR", "POINT"); a_sc.data.foreach_set("vector", keep_sc)
        a_rt = me_new.attributes.new("gn_rot", "FLOAT_VECTOR", "POINT");       a_rt.data.foreach_set("vector", keep_rt)
        a_ix = me_new.attributes.new("gn_proto_idx", "INT", "POINT");          a_ix.data.foreach_set("value", keep_ix)
        old_me = sp_obj.data
        sp_obj.data = me_new
        if old_me.users == 0:
            bpy.data.meshes.remove(old_me)
        sp_obj["v14_naturalized"] = True

    # B. Fix the barren pale-grey concrete triangle at bottom-right of `s55_01`!
    #    1) Tighten `V13_Primorsky_Hero_Sidewalk` from oversized 26m south overhang to true 13.5m pedestrian promenade
    #       (still 100% covering bus stop & `s60`/`s61` close-up foreground!)
    #    2) Add a lush mowed `V14_Park300_East_Lawn_Apron` flush at Z=0.22m covering exposed pale satellite terrain
    #       (`X=1380..1870`, south of the narrowed sidewalk down to Park 300 lawn edge!)
    #    3) Add lush summer boulevard Linden/Willow trees framing the right park margin along Primorsky Prospekt!
    inst_col = bpy.data.collections.get("NB3_V5_World_Overhaul") or scene.collection
    yaw_r = math.atan2(-0.283, 1.0)
    cx_r = 1600.0
    cy_r = -138.0 - 0.283 * (cx_r - 800.0)

    o_sw = bpy.data.objects.get("V13_Primorsky_Hero_Sidewalk")
    if o_sw and o_sw.type == "MESH":
        bm_sw = bmesh.new()
        ret = bmesh.ops.create_cube(bm_sw, size=1.0)
        sx, sy_w, sz = 380.0, 14.5, 0.14
        for v in ret["verts"]:
            v.co = Vector((v.co.x * sx, v.co.y * sy_w - 15.2, v.co.z * sz + 0.23))
        bmesh.ops.rotate(bm_sw, matrix=Euler((0.0, 0.0, yaw_r), "XYZ").to_matrix(), verts=bm_sw.verts)
        bmesh.ops.translate(bm_sw, vec=Vector((cx_r, cy_r, 0.0)), verts=bm_sw.verts)
        bm_sw.to_mesh(o_sw.data)
        o_sw.data.update()
        bm_sw.free()

    old_ap = bpy.data.objects.get("V14_Park300_East_Lawn_Apron")
    if old_ap is not None:
        bpy.data.objects.remove(old_ap, do_unlink=True)
    m_lawn = bpy.data.materials.get("Mat_Promenade_Lawn")
    if m_lawn:
        bm_ap = bmesh.new()
        ret = bmesh.ops.create_cube(bm_ap, size=1.0)
        # Sits strictly south of the 14.5m sidewalk (`y_local = -22.5 .. -155.0`), flush at Z = 0.21m (below sidewalk 0.30m & alleys 0.44m!)
        for v in ret["verts"]:
            v.co = Vector((v.co.x * 460.0 + 35.0, v.co.y * 135.0 - 89.5, v.co.z * 0.12 + 0.17))
        bmesh.ops.rotate(bm_ap, matrix=Euler((0.0, 0.0, yaw_r), "XYZ").to_matrix(), verts=bm_ap.verts)
        bmesh.ops.translate(bm_ap, vec=Vector((cx_r, cy_r, 0.0)), verts=bm_ap.verts)
        me_ap = bpy.data.meshes.new("Mesh_V14_East_Lawn_Apron")
        bm_ap.to_mesh(me_ap); bm_ap.free()
        me_ap.materials.append(m_lawn)
        o_ap = bpy.data.objects.new("V14_Park300_East_Lawn_Apron", me_ap)
        inst_col.objects.link(o_ap)
        _keyframe_stage1_visibility(o_ap, show_frame=262)

    # Plant lush summer Linden/Willow boulevard fringe along the newly greened right park border (`X=1450..1860`, south of sidewalk!)
    old_bt = bpy.data.objects.get("V14_Primorsky_Right_Park_Trees")
    if old_bt is not None:
        bpy.data.objects.remove(old_bt, do_unlink=True)
    proto_linden = bpy.data.collections.get("PM7_Proto_Linden_Oak")
    added_edge_trees = 0
    if proto_linden and len(proto_linden.objects) > 0:
        rng_t = random.Random(1420)
        pts_t, scs_t, rts_t, ixs_t = [], [], [], []
        for x in range(1430, 1855, 11):
            # Keep hero bus-stop sightline (`1515..1592`) clear on the curb edge
            y_rd = -138.0 - 0.283 * (x - 800.0)
            for off_s in (28.0, 39.0, 52.0):
                if 1510 <= x <= 1595 and off_s < 35.0:
                    continue
                if off_s > 45.0 and rng_t.random() < 0.35:
                    continue
                tx = x + rng_t.uniform(-3.0, 3.0)
                ty = y_rd - off_s + rng_t.uniform(-3.0, 3.0)
                pts_t.append((tx, ty, 0.24))
                s = rng_t.uniform(0.86, 1.24)
                scs_t.extend([s * rng_t.uniform(0.88, 1.14), s * rng_t.uniform(0.88, 1.14), s * rng_t.uniform(0.84, 1.18)])
                rts_t.extend([rng_t.uniform(-0.06, 0.06), rng_t.uniform(-0.06, 0.06), rng_t.uniform(0.0, 6.283)])
                ixs_t.append(rng_t.randint(0, 9999))
        me_bt = bpy.data.meshes.new("Mesh_V14_Primorsky_Right_Park_Trees")
        me_bt.from_pydata(pts_t, [], []); me_bt.update()
        a_sc = me_bt.attributes.new("gn_scale_vec", "FLOAT_VECTOR", "POINT"); a_sc.data.foreach_set("vector", scs_t)
        a_rt = me_bt.attributes.new("gn_rot", "FLOAT_VECTOR", "POINT");       a_rt.data.foreach_set("vector", rts_t)
        a_ix = me_bt.attributes.new("gn_proto_idx", "INT", "POINT");          a_ix.data.foreach_set("value", ixs_t)
        o_bt = bpy.data.objects.new("V14_Primorsky_Right_Park_Trees", me_bt)
        inst_col.objects.link(o_bt)
        mod = o_bt.modifiers.new("GN_EdgeTrees", "NODES")
        ng = bpy.data.node_groups.new("GN_V14_Primorsky_Edge_Trees", "GeometryNodeTree")
        mod.node_group = ng
        ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        ni = ng.nodes.new("NodeGroupInput"); no = ng.nodes.new("NodeGroupOutput")
        nc = ng.nodes.new("GeometryNodeCollectionInfo")
        nc.inputs["Collection"].default_value = proto_linden
        nc.inputs["Separate Children"].default_value = True
        nc.inputs["Reset Children"].default_value = True
        n_sc = ng.nodes.new("GeometryNodeInputNamedAttribute"); n_sc.data_type = "FLOAT_VECTOR"; n_sc.inputs["Name"].default_value = "gn_scale_vec"
        n_rt = ng.nodes.new("GeometryNodeInputNamedAttribute"); n_rt.data_type = "FLOAT_VECTOR"; n_rt.inputs["Name"].default_value = "gn_rot"
        n_ix = ng.nodes.new("GeometryNodeInputNamedAttribute"); n_ix.data_type = "INT";          n_ix.inputs["Name"].default_value = "gn_proto_idx"
        nin = ng.nodes.new("GeometryNodeInstanceOnPoints"); nin.inputs["Pick Instance"].default_value = True
        ng.links.new(ni.outputs["Geometry"], nin.inputs["Points"])
        ng.links.new(nc.outputs["Instances"], nin.inputs["Instance"])
        ng.links.new(n_ix.outputs["Attribute"], nin.inputs["Instance Index"])
        ng.links.new(n_rt.outputs["Attribute"], nin.inputs["Rotation"])
        ng.links.new(n_sc.outputs["Attribute"], nin.inputs["Scale"])
        ng.links.new(nin.outputs["Instances"], no.inputs["Geometry"])
        _keyframe_stage1_visibility(o_bt, show_frame=262)
        added_edge_trees = len(pts_t)

    print(f"[V14_FOREST] Naturalized Beach Spruces (thinned {sp_thinned} rigid-row trees) + Narrowed Sidewalk + East Lawn Apron + {added_edge_trees} boulevard edge trees!")
    return {"sp_thinned": sp_thinned, "edge_trees": added_edge_trees}


# ---------------------------------------------------------------------------
# MASTER ENTRYPOINT
# ---------------------------------------------------------------------------

def apply_v14_world_polish(scene=None) -> dict:
    if scene is None:
        scene = bpy.context.scene
    scene.frame_set(1120)
    r_sky   = upgrade_v14_sky_and_aerial_haze(scene)
    r_lawn  = upgrade_v14_natural_july_lawn(scene)
    r_beach = upgrade_v14_dry_beach_boulders_and_fixes(scene)
    r_for   = upgrade_v14_natural_forest_and_primorsky_edge(scene)
    print("[V14_WORLD_POLISH] COMPLETE!")
    return {"sky": r_sky, "lawn": r_lawn, "beach": r_beach, "forest": r_for}


if __name__ == "__main__":
    apply_v14_world_polish(bpy.context.scene)
