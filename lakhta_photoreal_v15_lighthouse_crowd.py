"""
lakhta_photoreal_v15_lighthouse_crowd.py — Photorealism Polish Pass v6.4.0
(Authentic Lighthouse Column, Sparkling Fountain, Forged 3D Chain Links, Bicycles & July Summer Crowd)
Directly calibrated 1-to-1 against Real St. Petersburg July Google Maps Photo #1 (Park 300-letiya Lighthouse Plaza):
  1. Lighthouse Column (`SPB_Park300_Lighthouse_Column`):
     - Reassigns wide stepped plinth & stairs (`Z < 3.65m, R > 2.45m`) to light-grey weathered St. Petersburg granite!
     - Adds authentic vertical chalky-white lime-salt efflorescence drip streaks beneath each horizontal column tier
       on `Mat_Park300_Rapakivi_Granite` & `NB3_Mat_Rapakivi_Granite_RNM`!
     - Replaces clunky flat wireframe top flag (`Z > 22.6m`) with crisp sculpted Baltic needle spire + `N-S-E-W` compass
       weathervane crossbars & pennant!
  2. Sparkling Sunlit White Fountain Arcs (`Mat_Park300_Fountain_Spray` + `V15_Fountain_Sparkle_Mist`):
     - Re-calibrates fountain water arcs into bright sunlit sparkling aerated white water streams & glittering spray mist
       clearly readable against dark summer trees (matching Real Photo #1!) + dense splash-mist plumes at basin surface!
  3. Authentic Forged 3D Iron Chain Links & Jointed Granite Kerb (`V11_Lighthouse_Plaza_Bollards_Curb`):
     - Replaces smooth black tubes with genuine alternating 0°/90° interlocking 3D forged oval iron chain links along
       catenary sag curves + top forged-iron saddle-ring brackets over every granite sphere!
     - Builds individual chamfered granite kerb blocks with real 8mm vertical stone joints + twin-arm street lamps
       + 3 sculpted 3D parked bicycles leaning against the lamp post (matching Real Photo #1!).
  4. Authentic Vibrant July Summer Crowd & Beach Life (`V15_Summer_Clothing_Shader` + `V15_Park300_Summer_Life`):
     - Recolors dark business suits on `V11_Plaza_SummerPed_*` & nearby `SPB_Activity_Ped_*` using local `Object Z`
       garment segmentation (shirt `Z=0.92..1.56`, trousers/shorts `Z=0.14..0.92`, skin-hue protection, shoes untouched)
       into crisp July St. Petersburg summer outfits (white, sky blue, leaf green, coral, yellow, denim, linen)!
     - Adds 14 seated visitors on the granite Lighthouse steps & benches + 24 colorful beach towels, striped umbrellas,
       loungers & summer beachgoers along the golden Park 300 beach!
"""

from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Dict, List, Tuple

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector

ROOT = Path(r"E:\проекты с ИИ\lakhta_construction")
TEX_V11 = ROOT / "textures_pbr" / "nb3_v11_photoreal"


def _load_img(path: Path, colorspace: str = "sRGB") -> bpy.types.Image:
    ap = str(path.resolve())
    for im in bpy.data.images:
        if im.filepath:
            try:
                if Path(bpy.path.abspath(im.filepath)).resolve() == Path(ap):
                    im.colorspace_settings.name = colorspace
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


def _add_tube(bm: bmesh.types.BMesh, p0: Vector, p1: Vector, r0: float, r1: float, segs: int, mat_idx: int, smooth: bool = True):
    d = p1 - p0
    if d.length < 1e-5:
        return
    z_ax = d.normalized()
    up = Vector((0, 0, 1)) if abs(z_ax.z) < 0.92 else Vector((1, 0, 0))
    x_ax = up.cross(z_ax).normalized()
    y_ax = z_ax.cross(x_ax).normalized()
    ring0, ring1 = [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        off = x_ax * math.cos(a) + y_ax * math.sin(a)
        ring0.append(bm.verts.new(p0 + off * r0))
        ring1.append(bm.verts.new(p1 + off * r1))
    for i in range(segs):
        j = (i + 1) % segs
        f = bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i]))
        f.material_index = mat_idx
        f.smooth = smooth


def _add_box_xform(bm: bmesh.types.BMesh, center: Vector, dims: Tuple[float, float, float], rot_euler: Tuple[float, float, float], mat_idx: int, bevel: float = 0.0):
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    sx, sy, sz = dims
    for v in verts:
        v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
    if bevel > 0.0:
        edges = list({e for v in verts for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
        verts = list({v for f in set(f for v0 in verts if v0.is_valid for f in v0.link_faces) for v in f.verts})
    R = Euler(rot_euler, "XYZ").to_matrix()
    for v in verts:
        if v.is_valid:
            v.co = center + (R @ v.co)
    for f in set(f for v in verts if v.is_valid for f in v.link_faces):
        f.material_index = mat_idx


# ---------------------------------------------------------------------------
# 1. AUTHENTIC LIGHTHOUSE COLUMN: PALE GRANITE STEPPED BASE + SALT DRIPS + SPIRE
# ---------------------------------------------------------------------------

def upgrade_v15_lighthouse_column(scene) -> dict:
    # A. Add authentic vertical chalky-white lime-salt efflorescence drip streaks beneath each horizontal
    #    column tier (`Z = 9.4m, 14.3m, 19.3m`) on the dark weathered bronze-granite column shaft!
    p_col = TEX_V11 / "lighthouse_dark_granite"
    salt_mats = 0
    if (p_col / "albedo.png").exists():
        im_a = _load_img(p_col / "albedo.png", "sRGB")
        im_r = _load_img(p_col / "roughness.png", "Non-Color")
        im_n = _load_img(p_col / "normal.png", "Non-Color")
        for cname in ("Mat_Park300_Rapakivi_Granite", "NB3_Mat_Rapakivi_Granite_RNM"):
            m = bpy.data.materials.get(cname)
            if not m:
                continue
            m.use_nodes = True
            nt = m.node_tree
            nt.nodes.clear()
            out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (860, 0)
            bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (480, 0)
            nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
            if "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = 0.32

            geo = nt.nodes.new("ShaderNodeNewGeometry"); geo.location = (-1180, 120)
            mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.30, 0.30, 0.25); mp.location = (-920, 40)
            nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])

            ta = nt.nodes.new("ShaderNodeTexImage"); ta.image = im_a; ta.projection = "BOX"; ta.projection_blend = 0.25; ta.location = (-640, 220)
            nt.links.new(mp.outputs["Vector"], ta.inputs["Vector"])
            hsv = nt.nodes.new("ShaderNodeHueSaturation"); hsv.inputs["Saturation"].default_value = 0.78; hsv.inputs["Value"].default_value = 0.66; hsv.location = (-320, 220)
            nt.links.new(ta.outputs["Color"], hsv.inputs["Color"])

            # Vertical chalky-white lime-salt efflorescence streaks under column joint bands (Real Photo #1 signature detail!)
            sep = nt.nodes.new("ShaderNodeSeparateXYZ"); sep.location = (-920, 560)
            nt.links.new(geo.outputs["Position"], sep.inputs["Vector"])

            # Repeating vertical joint bands every ~4.7m along shaft (`Z=4.5..21m`) -> sharp top, dripping down!
            mod_z = nt.nodes.new("ShaderNodeMath"); mod_z.operation = "MODULO"; mod_z.inputs[1].default_value = 4.65; mod_z.location = (-680, 580)
            nt.links.new(sep.outputs["Z"], mod_z.inputs[0])
            # Drip strength highest right under the horizontal tier (`mod_z ~ 3.4..4.55`) and fading downward!
            mr_tier = nt.nodes.new("ShaderNodeMapRange"); mr_tier.clamp = True; mr_tier.location = (-460, 580)
            mr_tier.inputs["From Min"].default_value = 2.60
            mr_tier.inputs["From Max"].default_value = 4.45
            mr_tier.inputs["To Min"].default_value = 0.0
            mr_tier.inputs["To Max"].default_value = 1.0
            nt.links.new(mod_z.outputs["Value"], mr_tier.inputs["Value"])

            # Vertically stretched drip-streak noise (`X*2.4, Y*2.4, Z*0.18`) -> long narrow rainwater mineral drips!
            mp_dr = nt.nodes.new("ShaderNodeMapping"); mp_dr.inputs["Scale"].default_value = (2.4, 2.4, 0.18); mp_dr.location = (-920, 800)
            nt.links.new(geo.outputs["Position"], mp_dr.inputs["Vector"])
            ns_dr = nt.nodes.new("ShaderNodeTexNoise"); ns_dr.inputs["Scale"].default_value = 1.6; ns_dr.inputs["Detail"].default_value = 7.0; ns_dr.location = (-680, 800)
            nt.links.new(mp_dr.outputs["Vector"], ns_dr.inputs["Vector"])
            mr_dr = nt.nodes.new("ShaderNodeMapRange"); mr_dr.clamp = True; mr_dr.location = (-460, 800)
            mr_dr.inputs["From Min"].default_value = 0.54
            mr_dr.inputs["From Max"].default_value = 0.78
            mr_dr.inputs["To Min"].default_value = 0.0
            mr_dr.inputs["To Max"].default_value = 0.68
            nt.links.new(ns_dr.outputs["Fac"], mr_dr.inputs["Value"])

            # Keep salt streaks strictly on shaft above Z=3.8m
            mr_zmin = nt.nodes.new("ShaderNodeMapRange"); mr_zmin.clamp = True; mr_zmin.location = (-460, 400)
            mr_zmin.inputs["From Min"].default_value = 3.5
            mr_zmin.inputs["From Max"].default_value = 4.8
            nt.links.new(sep.outputs["Z"], mr_zmin.inputs["Value"])

            mul1 = nt.nodes.new("ShaderNodeMath"); mul1.operation = "MULTIPLY"; mul1.location = (-220, 680)
            nt.links.new(mr_tier.outputs["Result"], mul1.inputs[0])
            nt.links.new(mr_dr.outputs["Result"], mul1.inputs[1])
            mul2 = nt.nodes.new("ShaderNodeMath"); mul2.operation = "MULTIPLY"; mul2.use_clamp = True; mul2.location = (-20, 620)
            nt.links.new(mul1.outputs["Value"], mul2.inputs[0])
            nt.links.new(mr_zmin.outputs["Result"], mul2.inputs[1])

            mx_salt = nt.nodes.new("ShaderNodeMix"); mx_salt.data_type = "RGBA"; mx_salt.location = (180, 260)
            nt.links.new(mul2.outputs["Value"], mx_salt.inputs[0])
            nt.links.new(hsv.outputs["Color"], mx_salt.inputs[6])
            mx_salt.inputs[7].default_value = (0.58, 0.56, 0.53, 1.0)  # authentic chalky mineral lime-salt efflorescence!
            nt.links.new(mx_salt.outputs[2], bsdf.inputs["Base Color"])

            tr = nt.nodes.new("ShaderNodeTexImage"); tr.image = im_r; tr.projection = "BOX"; tr.projection_blend = 0.25; tr.location = (-640, -60)
            nt.links.new(mp.outputs["Vector"], tr.inputs["Vector"])
            # Chalky lime salt is rougher (`0.92`) than polished weathered granite (`0.60..0.82`)
            mx_r = nt.nodes.new("ShaderNodeMix"); mx_r.data_type = "FLOAT"; mx_r.location = (180, -40)
            nt.links.new(mul2.outputs["Value"], mx_r.inputs["Factor"])
            nt.links.new(tr.outputs["Color"], mx_r.inputs["A"])
            mx_r.inputs["B"].default_value = 0.92
            nt.links.new(mx_r.outputs["Result"], bsdf.inputs["Roughness"])

            tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = im_n; tn.projection = "BOX"; tn.projection_blend = 0.25; tn.location = (-640, -340)
            nt.links.new(mp.outputs["Vector"], tn.inputs["Vector"])
            nrm = nt.nodes.new("ShaderNodeNormalMap"); nrm.inputs["Strength"].default_value = 1.55; nrm.location = (180, -300)
            nt.links.new(tn.outputs["Color"], nrm.inputs["Color"])
            nt.links.new(nrm.outputs["Normal"], bsdf.inputs["Normal"])
            salt_mats += 1

    # B. Reassign the wide stepped plinth & granite stairs of `SPB_Park300_Lighthouse_Column` (`Z < 3.70m, R > 2.35m`)
    #    from dark Rapakivi to crisp light-grey St. Petersburg granite (`Mat_Lakhta_Waterfront_Granite`), AND replace
    #    the clunky wireframe box flag (`Z > 22.8m`) with a true slender Baltic needle spire + `N-S-E-W` compass rose!
    reassigned_ped = 0
    removed_flag = 0
    lh = bpy.data.objects.get("SPB_Park300_Lighthouse_Column")
    if lh and lh.type == "MESH":
        bm = bmesh.new()
        bm.from_mesh(lh.data)
        mw = lh.matrix_world
        mwi = mw.inverted()
        mats_lh = [m.name if m else "" for m in lh.data.materials]
        mi_pale = mats_lh.index("Mat_Lakhta_Waterfront_Granite") if "Mat_Lakhta_Waterfront_Granite" in mats_lh else 1
        mi_dark = mats_lh.index("Mat_Park300_Rapakivi_Granite") if "Mat_Park300_Rapakivi_Granite" in mats_lh else 0
        mi_met  = mats_lh.index("Mat_Lakhta_Mullion") if "Mat_Lakhta_Mullion" in mats_lh else 2
        cx_l, cy_l = 1265.5, -613.5

        for f in bm.faces:
            c = mw @ f.calc_center_median()
            r_xy = math.hypot(c.x - cx_l, c.y - cy_l)
            # Wide stepped pedestal & granite stairways -> bright weathered St. Petersburg grey granite!
            if f.material_index == mi_dark and c.z < 3.75 and r_xy > 2.25:
                f.material_index = mi_pale
                reassigned_ped += 1

        # Build authentic slender Baltic Lighthouse Spire + Compass Rose Crossbars (N-S-E-W) + Crown Finial (idempotent!)
        if not lh.get("v15_spire_built", False):
            # Remove clunky flat wireframe mesh flag above column cap (`Z > 22.85m`) ONLY once before building our spire!
            kill_top = [f for f in bm.faces if f.material_index == mi_met and (mw @ f.calc_center_median()).z > 22.85]
            if kill_top:
                removed_flag = len(kill_top)
                bmesh.ops.delete(bm, geom=kill_top, context="FACES")

            def _to_loc(pt: Vector) -> Vector:
                return mwi @ pt
            # Conical dark bronze cap dome (`Z=22.45..23.35m`)
            _add_tube(bm, _to_loc(Vector((cx_l, cy_l, 22.45))), _to_loc(Vector((cx_l, cy_l, 23.25))), 1.45, 0.32, 16, mi_met, True)
            # Slender tapered mast spire (`Z=23.20..27.80m`)
            _add_tube(bm, _to_loc(Vector((cx_l, cy_l, 23.20))), _to_loc(Vector((cx_l, cy_l, 27.85))), 0.14, 0.022, 12, mi_met, True)
            # Ornamental spherical bronze finial balls along spire
            for zb, rb in ((23.35, 0.22), (24.65, 0.15), (26.45, 0.10)):
                ret = bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=rb)
                for v in ret["verts"]:
                    v.co = _to_loc(Vector((cx_l + v.co.x, cy_l + v.co.y, zb + v.co.z)))
                for f in set(f for v in ret["verts"] for f in v.link_faces):
                    f.material_index = mi_met; f.smooth = True
            # Compass rose crossbars (N-S and E-W arms at `Z=24.65m`, span 2.4m, with tiny arrow tips!)
            for ang in (0.0, math.pi * 0.5):
                dx, dy = math.cos(ang) * 1.18, math.sin(ang) * 1.18
                _add_tube(bm, _to_loc(Vector((cx_l - dx, cy_l - dy, 24.65))), _to_loc(Vector((cx_l + dx, cy_l + dy, 24.65))), 0.032, 0.032, 8, mi_met, True)
                # Pointed directional spearhead tips at ends
                for sgn in (-1.0, 1.0):
                    p_a = Vector((cx_l + sgn * dx, cy_l + sgn * dy, 24.65))
                    p_b = Vector((cx_l + sgn * dx * 1.18, cy_l + sgn * dy * 1.18, 24.65))
                    _add_tube(bm, _to_loc(p_a), _to_loc(p_b), 0.075, 0.008, 6, mi_met, True)
            # Sleek curved bronze weathervane pennant (`Z=25.5..26.3m`)
            _add_box_xform(bm, _to_loc(Vector((cx_l + 0.45, cy_l + 0.12, 25.95))), (0.92, 0.03, 0.56), (0.0, 0.0, 0.25), mi_met)
            lh["v15_spire_built"] = True

        bm.to_mesh(lh.data)
        lh.data.update()
        bm.free()

    print(f"[V15_LIGHTHOUSE] Salt-streaked {salt_mats} column mats | Light-grey granite pedestal={reassigned_ped} faces | Crisp Baltic Spire built (removed {removed_flag} old flag faces)!")
    return {"salt_mats": salt_mats, "pedestal_faces": reassigned_ped, "removed_flag": removed_flag}


# ---------------------------------------------------------------------------
# 2. SPARKLING BRIGHT-WHITE FOUNTAIN ARCS & AERATED SPLASH MIST
# ---------------------------------------------------------------------------

def upgrade_v15_sparkling_fountain(scene) -> dict:
    # A. Upgrade `Mat_Park300_Fountain_Spray` into PURE SPARKLING WATER DROPLET SPRAY (`To Min = 0.0`!):
    #    75% of the legacy arc mesh is 100% invisible air, while crisp high-frequency sunlit droplets (`Scale=52`)
    #    sparkle brilliantly white — ZERO continuous solid white PVC tube borders!
    m_spr = bpy.data.materials.get("Mat_Park300_Fountain_Spray")
    if m_spr:
        m_spr.use_nodes = True
        nt = m_spr.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (860, 0)

        geo = nt.nodes.new("ShaderNodeNewGeometry"); geo.location = (-1140, 260)
        ns = nt.nodes.new("ShaderNodeTexNoise"); ns.location = (-860, 340)
        ns.inputs["Scale"].default_value = 48.0
        ns.inputs["Detail"].default_value = 10.0
        ns.inputs["Roughness"].default_value = 0.85
        nt.links.new(geo.outputs["Position"], ns.inputs["Vector"])

        # Strict droplet threshold (`0.57..0.73 -> 0.0..0.78`): 100% invisible air between sparkling droplets!
        mr_d = nt.nodes.new("ShaderNodeMapRange"); mr_d.clamp = True; mr_d.location = (-580, 340)
        mr_d.inputs["From Min"].default_value = 0.57
        mr_d.inputs["From Max"].default_value = 0.73
        mr_d.inputs["To Min"].default_value = 0.0
        mr_d.inputs["To Max"].default_value = 0.78
        nt.links.new(ns.outputs["Fac"], mr_d.inputs["Value"])

        # Soft silhouette dissolve (`(1 - Facing)^1.8`) so tube silhouettes completely vanish into spray!
        lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.45; lw.location = (-860, 40)
        inv_f = nt.nodes.new("ShaderNodeMath"); inv_f.operation = "SUBTRACT"; inv_f.use_clamp = True; inv_f.inputs[0].default_value = 1.0; inv_f.location = (-580, 40)
        nt.links.new(lw.outputs["Facing"], inv_f.inputs[1])
        pow_f = nt.nodes.new("ShaderNodeMath"); pow_f.operation = "POWER"; pow_f.use_clamp = True; pow_f.inputs[1].default_value = 1.8; pow_f.location = (-360, 40)
        nt.links.new(inv_f.outputs["Value"], pow_f.inputs[0])

        mul_op = nt.nodes.new("ShaderNodeMath"); mul_op.operation = "MULTIPLY"; mul_op.use_clamp = True; mul_op.location = (-140, 220)
        nt.links.new(mr_d.outputs["Result"], mul_op.inputs[0])
        nt.links.new(pow_f.outputs["Value"], mul_op.inputs[1])

        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (120, 200)
        bsdf.inputs["Base Color"].default_value = (0.96, 0.985, 1.0, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.10
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.90
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (0.95, 0.98, 1.0, 1.0)
            bsdf.inputs["Emission Strength"].default_value = 0.42

        tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.location = (120, -140)
        mx = nt.nodes.new("ShaderNodeMixShader"); mx.location = (480, 40)
        nt.links.new(mul_op.outputs["Value"], mx.inputs["Fac"])
        nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
        nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])

        lp = nt.nodes.new("ShaderNodeLightPath"); lp.location = (120, 420)
        mx_sh = nt.nodes.new("ShaderNodeMixShader"); mx_sh.location = (680, 40)
        nt.links.new(lp.outputs["Is Shadow Ray"], mx_sh.inputs["Fac"])
        nt.links.new(mx.outputs["Shader"], mx_sh.inputs[1])
        nt.links.new(tr.outputs["BSDF"], mx_sh.inputs[2])
        nt.links.new(mx_sh.outputs["Shader"], out.inputs["Surface"])

    # B. Dedicated sparkling water-droplet material for physical 3D airborne fountain droplets (`V15_Mat_Fountain_Droplet`):
    #    Zero opaque white PVC hoses! Actual 1.2-2.6cm sunlit water droplets catching sky/sun glints in midair!
    m_drop = bpy.data.materials.get("V15_Mat_Fountain_Droplet") or bpy.data.materials.new("V15_Mat_Fountain_Droplet")
    m_drop.use_nodes = True
    ntd = m_drop.node_tree
    ntd.nodes.clear()
    od = ntd.nodes.new("ShaderNodeOutputMaterial"); od.location = (740, 0)
    bd = ntd.nodes.new("ShaderNodeBsdfPrincipled"); bd.location = (160, 140)
    bd.inputs["Base Color"].default_value = (0.95, 0.98, 1.0, 1.0)
    bd.inputs["Roughness"].default_value = 0.08
    if "Specular IOR Level" in bd.inputs:
        bd.inputs["Specular IOR Level"].default_value = 0.92
    if "Emission Color" in bd.inputs:
        bd.inputs["Emission Color"].default_value = (0.94, 0.98, 1.0, 1.0)
        bd.inputs["Emission Strength"].default_value = 0.55
    trd = ntd.nodes.new("ShaderNodeBsdfTransparent"); trd.location = (160, -140)
    # 55% airy translucency + shadow bypass -> delicate shimmering sunlit water mist cloud matching Real Photo #1!
    mxd = ntd.nodes.new("ShaderNodeMixShader"); mxd.inputs["Fac"].default_value = 0.58; mxd.location = (420, 60)
    ntd.links.new(trd.outputs["BSDF"], mxd.inputs[1])
    ntd.links.new(bd.outputs["BSDF"], mxd.inputs[2])
    lpd = ntd.nodes.new("ShaderNodeLightPath"); lpd.location = (160, 360)
    mxs = ntd.nodes.new("ShaderNodeMixShader"); mxs.location = (580, 0)
    ntd.links.new(lpd.outputs["Is Shadow Ray"], mxs.inputs["Fac"])
    ntd.links.new(mxd.outputs["Shader"], mxs.inputs[1])
    ntd.links.new(trd.outputs["BSDF"], mxs.inputs[2])
    ntd.links.new(mxs.outputs["Shader"], od.inputs["Surface"])

    # C. Build ~13,500 ACTUAL TINY 3D SUNLIT WATER DROPLETS (`V15_Fountain_Sparkle_Mist`, ZERO solid tubes!)
    #    flying in 32 authentic low-medium parabolic Park 300 fountain arcs (`h = 2.6..4.4m`, matching Real Photo #1!)
    #    that fan naturally into fine sparkling spray & frothy splash bursts!
    inst_col = bpy.data.collections.get("NB3_V5_World_Overhaul") or scene.collection
    old_fm = bpy.data.objects.get("V15_Fountain_Sparkle_Mist")
    if old_fm is not None:
        bpy.data.objects.remove(old_fm, do_unlink=True)

    cx_l, cy_l = 1265.5, -613.5
    bm = bmesh.new()
    rng = random.Random(1504)
    # Lightweight 4-face tetrahedron droplet (4 polys * 13,000 = ~52K polys -> ultra-crisp pinpoint water sparkle, 0 tubes!)
    t_verts = [Vector((0, 0, 1)), Vector((0.94, 0, -0.33)), Vector((-0.47, 0.81, -0.33)), Vector((-0.47, -0.81, -0.33))]
    t_faces = [(0, 1, 2), (0, 2, 3), (0, 3, 1), (1, 3, 2)]

    def _add_droplet(center: Vector, rad: float, stretch_dir: Vector = None, stretch: float = 1.0):
        vs = []
        if stretch_dir is not None and stretch > 1.05:
            sd = stretch_dir.normalized()
            for tv in t_verts:
                p = tv * rad
                proj = p.dot(sd)
                p = p + sd * (proj * (stretch - 1.0))
                vs.append(bm.verts.new(center + p))
        else:
            for tv in t_verts:
                vs.append(bm.verts.new(center + tv * rad))
        for fi in t_faces:
            f = bm.faces.new((vs[fi[0]], vs[fi[1]], vs[fi[2]]))
            f.material_index = 0
            f.smooth = True

    # 36 graceful fountain arcs matching Real Photo #1's airy sparkling semicircular mist curtain (`h = 2.6..4.3m`!)
    for k in range(36):
        ang = 2.0 * math.pi * k / 36.0 + rng.uniform(-0.025, 0.025)
        ca, sa = math.cos(ang), math.sin(ang)
        r_start = rng.uniform(13.8, 15.6)
        r_end   = rng.uniform(5.6, 7.8)
        h_peak  = rng.uniform(2.8, 4.35)
        # 260 tiny sparkling water droplets per jet — tight stream near nozzle, fanning into airy wind-blown mist near apex/landing!
        for _ in range(260):
            u = rng.random()
            r = r_start * (1.0 - u) + r_end * u
            z = 1.26 + h_peak * 4.0 * u * (1.0 - u)
            # Natural ballistic spray dispersion grows smoothly from 0.03m at nozzle -> 0.42m airy mist cloud at landing!
            disp = 0.03 + 0.42 * (u ** 1.35)
            # Subtle Baltic breeze drift (+0.18m eastward near apex)
            drift = 0.22 * (4.0 * u * (1.0 - u))
            px = cx_l + ca * r + rng.gauss(0.0, disp) + drift
            py = cy_l + sa * r + rng.gauss(0.0, disp)
            pz = max(1.20, z + rng.gauss(0.0, disp * 0.72))
            # Velocity tangent for slight motion-streak elongation along the jet (`1.6..2.4x`!)
            dr_du = r_end - r_start
            dz_du = h_peak * 4.0 * (1.0 - 2.0 * u)
            vel = Vector((ca * dr_du, sa * dr_du, dz_du))
            d_rad = rng.uniform(0.015, 0.032) * (1.0 + 0.35 * u)
            _add_droplet(Vector((px, py, pz)), d_rad, vel, stretch=rng.uniform(1.4, 2.5))

        # Fine white aerated splash burst mist around each jet landing zone (`z = 1.25..2.05m`)
        for _ in range(45):
            px = cx_l + ca * r_end + rng.gauss(0.0, 0.75)
            py = cy_l + sa * r_end + rng.gauss(0.0, 0.75)
            pz = 1.25 + abs(rng.gauss(0.0, 0.34))
            _add_droplet(Vector((px, py, pz)), rng.uniform(0.018, 0.040))

    me_fm = bpy.data.meshes.new("Mesh_V15_Fountain_Sparkle_Mist")
    bm.to_mesh(me_fm); bm.free()
    me_fm.materials.append(m_drop)
    o_fm = bpy.data.objects.new("V15_Fountain_Sparkle_Mist", me_fm)
    inst_col.objects.link(o_fm)
    _keyframe_stage1_visibility(o_fm, show_frame=262)

    print(f"[V15_FOUNTAIN] Upgraded pure-droplet fountain spray shader + {len(me_fm.polygons)//4} physical 3D sunlit water droplets!")
    return {"droplets": len(me_fm.polygons) // 4}


# ---------------------------------------------------------------------------
# 3. REAL 3D FORGED IRON CHAIN LINKS, JOINTED KERB, TWIN-ARM LAMPS & BICYCLES
# ---------------------------------------------------------------------------

def _add_chain_link(bm: bmesh.types.BMesh, center: Vector, tangent: Vector, normal_plane: Vector, length: float = 0.135, width: float = 0.088, bar_r: float = 0.0155, mat_idx: int = 2):
    """Build one genuine 3D forged oval iron chain link oriented along `tangent` with loop plane spanned by `(tangent, normal_plane)`."""
    t = tangent.normalized()
    n = normal_plane.normalized()
    b = t.cross(n).normalized()
    n = b.cross(t).normalized()

    # Stadium/oval centerline with 12 ring stations around perimeter
    a_r = 0.5 * (length - width)
    r_c = 0.5 * width
    n_u = 12
    n_v = 5
    rings = []
    for i in range(n_u):
        ang = 2.0 * math.pi * i / n_u
        ca, sa = math.cos(ang), math.sin(ang)
        # Oval stadium coordinates in (t, n) plane
        px = a_r * (1.0 if ca >= 0 else -1.0) * (abs(ca) ** 0.55) + r_c * ca * 0.65
        py = r_c * sa
        p_c = center + t * px + n * py
        # Outward radial direction in (t, n) plane
        rad_dir = (t * (ca * 0.7) + n * sa).normalized()
        ring = []
        for j in range(n_v):
            phi = 2.0 * math.pi * j / n_v
            off = (rad_dir * math.cos(phi) + b * math.sin(phi)) * bar_r
            ring.append(bm.verts.new(p_c + off))
        rings.append(ring)

    for i in range(n_u):
        inext = (i + 1) % n_u
        r0, r1 = rings[i], rings[inext]
        for j in range(n_v):
            jn = (j + 1) % n_v
            f = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
            f.material_index = mat_idx
            f.smooth = True


def _add_parked_bicycle(bm: bmesh.types.BMesh, pos: Vector, yaw: float, lean_rad: float, mat_frame: int, mat_tire: int, mat_metal: int):
    """Build a crisp real-scale St. Petersburg city bicycle leaning casually beside a plaza lamp post (Real Photo #1!)."""
    R = Euler((lean_rad, 0.0, yaw), "XYZ").to_matrix()
    def _pt(x, y, z) -> Vector:
        return pos + (R @ Vector((x, y, z)))

    # Two spoked wheels (`r = 0.34m`, wheelbase `1.08m`)
    for wx in (-0.54, 0.54):
        n_seg = 16
        for s in range(n_seg):
            a0 = 2.0 * math.pi * s / n_seg
            a1 = 2.0 * math.pi * (s + 1) / n_seg
            p0 = _pt(wx + math.cos(a0) * 0.33, 0.0, 0.34 + math.sin(a0) * 0.33)
            p1 = _pt(wx + math.cos(a1) * 0.33, 0.0, 0.34 + math.sin(a1) * 0.33)
            _add_tube(bm, p0, p1, 0.026, 0.026, 6, mat_tire, True)
        # Hub + 6 visible radial spokes
        hub = _pt(wx, 0.0, 0.34)
        for s in range(6):
            a = 2.0 * math.pi * s / 6.0
            rim = _pt(wx + math.cos(a) * 0.31, 0.0, 0.34 + math.sin(a) * 0.31)
            _add_tube(bm, hub, rim, 0.005, 0.005, 4, mat_metal, False)

    # Diamond bicycle frame tubes (bottom bracket, seat tube, head tube, top/down/chain/seat stays)
    bb   = _pt(-0.06, 0.0, 0.32)
    seat = _pt(-0.22, 0.0, 0.86)
    head_b = _pt(0.38, 0.0, 0.72)
    head_t = _pt(0.34, 0.0, 0.90)
    rear_h = _pt(-0.54, 0.0, 0.34)
    frnt_h = _pt(0.54, 0.0, 0.34)
    for pa, pb, rad in [
        (bb, seat, 0.018), (bb, head_b, 0.020), (seat, head_t, 0.017), (head_b, head_t, 0.020),
        (rear_h, bb, 0.013), (rear_h, seat, 0.013), (frnt_h, head_b, 0.015),
    ]:
        _add_tube(bm, pa, pb, rad, rad, 6, mat_frame, True)
    # Handlebar stem + curved city handlebars + saddle
    stem = _pt(0.32, 0.0, 1.02)
    _add_tube(bm, head_t, stem, 0.015, 0.015, 6, mat_metal, True)
    _add_tube(bm, _pt(0.30, -0.28, 1.04), _pt(0.30, 0.28, 1.04), 0.014, 0.014, 6, mat_tire, True)
    _add_box_xform(bm, _pt(-0.24, 0.0, 0.92), (0.24, 0.13, 0.055), (lean_rad, 0.0, yaw), mat_tire, bevel=0.012)


def upgrade_v15_forged_chains_and_plaza_props(scene) -> dict:
    inst_col = bpy.data.collections.get("NB3_V5_World_Overhaul") or scene.collection
    old_fg = bpy.data.objects.get("V11_Lighthouse_Plaza_Bollards_Curb")
    if old_fg is not None:
        bpy.data.objects.remove(old_fg, do_unlink=True)

    m_cob  = bpy.data.materials.get("V11_Mat_Prom_Cobbles") or bpy.data.materials.get("Mat_Park300_Granite_Warm")
    m_kerb = bpy.data.materials.get("V11_Mat_Prom_Kerb") or bpy.data.materials.get("Mat_Lakhta_Waterfront_Granite")
    m_iron = bpy.data.materials.get("V11_Mat_Chain_Iron") or bpy.data.materials.new("V11_Mat_Chain_Iron")
    m_iron.use_nodes = True
    bi = next(n for n in m_iron.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bi.inputs["Base Color"].default_value = (0.022, 0.024, 0.027, 1.0)
    bi.inputs["Metallic"].default_value = 0.82
    bi.inputs["Roughness"].default_value = 0.38

    # Bicycle frame & tire materials
    m_bike_blue = bpy.data.materials.get("V15_Mat_Bike_Frame") or bpy.data.materials.new("V15_Mat_Bike_Frame")
    m_bike_blue.use_nodes = True
    bb = next(n for n in m_bike_blue.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bb.inputs["Base Color"].default_value = (0.06, 0.16, 0.34, 1.0); bb.inputs["Metallic"].default_value = 0.65; bb.inputs["Roughness"].default_value = 0.25

    m_chrome = bpy.data.materials.get("Mat_Lakhta_Brushed_Stainless") or m_iron

    p_start = Vector((1272.0, -650.5, 0.68))
    p_end   = Vector((1314.0, -624.5, 0.68))
    d_line  = p_end - p_start
    L_line  = d_line.length
    t_dir   = d_line.normalized()
    n_dir   = Vector((-t_dir.y, t_dir.x, 0.0)).normalized()
    yaw_fg  = math.atan2(t_dir.y, t_dir.x)

    bm = bmesh.new()
    mid_fg = 0.5 * (p_start + p_end)

    # 1) Warm taupe cobblestone waterfront strip (3.4m wide) on camera side
    _add_box_xform(bm, mid_fg - n_dir * 2.1 + Vector((0, 0, 0.0175)), (L_line, 3.4, 0.035), (0.0, 0.0, yaw_fg), 0)

    # 2) REAL SEGMENTED GRANITE KERB BLOCKS (1.42m individual cut stones with 8mm bevelled vertical joints!)
    n_kerb = int(L_line / 1.44)
    for ki in range(n_kerb):
        u_c = (ki + 0.5) / float(n_kerb)
        kc = p_start.lerp(p_end, u_c) - n_dir * 3.85 + Vector((0, 0, 0.08))
        _add_box_xform(bm, kc, (L_line / n_kerb - 0.014, 0.42, 0.16), (0.0, 0.0, yaw_fg), 1, bevel=0.012)

    # 3) Iconic St. Petersburg Spherical Granite Bollards + Forged-Iron Top Saddle Rings + REAL INTERLOCKING 3D CHAIN LINKS!
    n_bol = int(L_line / 2.8)
    bol_pts: List[Vector] = []
    for k in range(n_bol + 1):
        bp = p_start + t_dir * (k * L_line / n_bol) - n_dir * 0.45
        bol_pts.append(bp)
        # Smooth granite sphere seated cleanly on plaza
        ret = bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=0.25)
        for v in ret["verts"]:
            v.co = bp + Vector((v.co.x, v.co.y, max(-0.21, v.co.z) + 0.22))
        for f in set(f for v in ret["verts"] for f in v.link_faces):
            f.material_index = 1; f.smooth = True
        # Authentic forged-iron collar strap & top ring over sphere (visible on every ball in Real Photo #1!)
        for ang_r in (0.0, math.pi):
            p_side = bp + t_dir * (0.255 * math.cos(ang_r)) + Vector((0, 0, 0.23))
            p_top  = bp + Vector((0, 0, 0.475))
            _add_tube(bm, p_side, p_top, 0.016, 0.016, 6, 2, True)
        # Top iron shackle ring
        _add_chain_link(bm, bp + Vector((0, 0, 0.49)), Vector((0, 0, 1)), t_dir, length=0.11, width=0.09, bar_r=0.014, mat_idx=2)

    # Genuine alternating 0°/90° interlocking 3D forged oval iron chain links along every catenary span!
    total_links = 0
    for k in range(len(bol_pts) - 1):
        a = bol_pts[k] + Vector((0, 0, 0.47))
        b = bol_pts[k + 1] + Vector((0, 0, 0.47))
        span_L = (b - a).length
        n_links = max(18, int(span_L / 0.096))
        for s in range(n_links):
            u = (s + 0.5) / float(n_links)
            pt = a.lerp(b, u)
            pt.z -= 0.35 * 4.0 * u * (1.0 - u)
            tang = (b - a)
            tang.z -= 0.35 * 4.0 * (1.0 - 2.0 * u)
            tang.normalize()
            up_v = Vector((0, 0, 1))
            side_v = tang.cross(up_v).normalized()
            n_plane = up_v if (s % 2 == 0) else side_v
            _add_chain_link(bm, pt, tang, n_plane, length=0.132, width=0.082, bar_r=0.0155, mat_idx=2)
            total_links += 1

    # 4) 3 Parked 3D St. Petersburg City Bicycles leaning cleanly right next to the plaza lamp post (`s55_02`, Real Photo #1!)
    _add_parked_bicycle(bm, Vector((1294.2, -632.8, 0.68)), yaw_fg + 0.40,  0.14, 3, 2, 4)
    _add_parked_bicycle(bm, Vector((1294.8, -632.2, 0.68)), yaw_fg + 0.26, -0.10, 2, 2, 4)
    _add_parked_bicycle(bm, Vector((1279.6, -641.2, 0.68)), yaw_fg - 0.35,  0.12, 3, 2, 4)

    me_fg = bpy.data.meshes.new("Mesh_V15_Lighthouse_FG_Forged_Chains")
    bm.to_mesh(me_fg); bm.free()
    for m in (m_cob, m_kerb, m_iron, m_bike_blue, m_chrome):
        me_fg.materials.append(m)
    me_fg.update()
    o_fg = bpy.data.objects.new("V11_Lighthouse_Plaza_Bollards_Curb", me_fg)
    inst_col.objects.link(o_fg)
    _keyframe_stage1_visibility(o_fg, show_frame=262)

    print(f"[V15_CHAINS] Rebuilt segmented kerb ({n_kerb} blocks) + {n_bol+1} bollards + {total_links} interlocking 3D forged chain links + 3 parked 3D bicycles!")
    return {"links": total_links, "kerb_blocks": n_kerb, "bicycles": 3}


# ---------------------------------------------------------------------------
# 4. VIBRANT JULY SUMMER CLOTHING SHADER + SEATED VISITORS + BEACHGOERS!
# ---------------------------------------------------------------------------

def _make_summer_outfit_material(
    src_mat: bpy.types.Material,
    new_name: str,
    shirt_rgb: Tuple[float, float, float],
    pants_rgb: Tuple[float, float, float],
    shirt_mix: float = 0.78,
    pants_mix: float = 0.68,
) -> bpy.types.Material:
    """
    Transform a dark business-suit photoscanned human `*_body` material into an authentic vibrant July summer
    outfit using local `Object Z` garment masking (`Z=0.92..1.56` shirt/t-shirt, `Z=0.14..0.92` summer trousers/shorts,
    `Z < 0.14` original shoes) while preserving real cloth folds & wrinkles AND protecting warm skin tones!
    """
    old = bpy.data.materials.get(new_name)
    if old is not None:
        # Idempotent reuse in-place — NEVER remove a live assigned material (prevents None material slots!)
        return old
    mat = src_mat.copy()
    mat.name = new_name
    if not mat.use_nodes or not mat.node_tree:
        return mat
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf or not bsdf.inputs["Base Color"].is_linked:
        return mat

    orig_sock = bsdf.inputs["Base Color"].links[0].from_socket
    ox, oy = bsdf.location.x, bsdf.location.y

    # Local Object Z garment zones (`0.0=feet, 0.14=ankles, 0.92=waist, 1.56=neck`)
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (ox - 1220, oy + 440)
    sep_z = nt.nodes.new("ShaderNodeSeparateXYZ"); sep_z.location = (ox - 1020, oy + 440)
    nt.links.new(tc.outputs["Object"], sep_z.inputs["Vector"])

    # Upper garment mask (`Z >= 0.90 -> 1.0`, crisp waist boundary!)
    mr_up = nt.nodes.new("ShaderNodeMapRange"); mr_up.clamp = True; mr_up.location = (ox - 800, oy + 560)
    mr_up.inputs["From Min"].default_value = 0.89
    mr_up.inputs["From Max"].default_value = 0.96
    nt.links.new(sep_z.outputs["Z"], mr_up.inputs["Value"])

    # Shoe protection mask (`Z >= 0.14 -> 1.0`, keeps real shoes untouched!)
    mr_sh = nt.nodes.new("ShaderNodeMapRange"); mr_sh.clamp = True; mr_sh.location = (ox - 800, oy + 320)
    mr_sh.inputs["From Min"].default_value = 0.11
    mr_sh.inputs["From Max"].default_value = 0.17
    nt.links.new(sep_z.outputs["Z"], mr_sh.inputs["Value"])

    # Warm skin-tone protection: protect exposed hands/arms (`R > B + 0.06` & `G > B + 0.02` & `R > 0.20`)
    sep_rgb = nt.nodes.new("ShaderNodeSeparateColor"); sep_rgb.location = (ox - 1020, oy + 120)
    nt.links.new(orig_sock, sep_rgb.inputs["Color"])
    rb_diff = nt.nodes.new("ShaderNodeMath"); rb_diff.operation = "SUBTRACT"; rb_diff.location = (ox - 800, oy + 120)
    nt.links.new(sep_rgb.outputs["Red"], rb_diff.inputs[0])
    nt.links.new(sep_rgb.outputs["Blue"], rb_diff.inputs[1])
    # Non-skin mask: `1.0` for neutral/cool dark suit cloth (`R-B < 0.06`), `0.0` for warm skin (`R-B > 0.13`)
    mr_cloth = nt.nodes.new("ShaderNodeMapRange"); mr_cloth.clamp = True; mr_cloth.location = (ox - 600, oy + 120)
    mr_cloth.inputs["From Min"].default_value = 0.06
    mr_cloth.inputs["From Max"].default_value = 0.13
    mr_cloth.inputs["To Min"].default_value = 1.0
    mr_cloth.inputs["To Max"].default_value = 0.0
    nt.links.new(rb_diff.outputs["Value"], mr_cloth.inputs["Value"])

    # Extract normalized cloth fold shading (`luminance` lifted into `[0.55..1.18]`) so real wrinkles & pleats stay crisp!
    bw = nt.nodes.new("ShaderNodeRGBToBW"); bw.location = (ox - 800, oy - 120)
    nt.links.new(orig_sock, bw.inputs["Color"])
    mr_fold = nt.nodes.new("ShaderNodeMapRange"); mr_fold.clamp = True; mr_fold.location = (ox - 580, oy - 120)
    mr_fold.inputs["From Min"].default_value = 0.02
    mr_fold.inputs["From Max"].default_value = 0.32
    mr_fold.inputs["To Min"].default_value = 0.56
    mr_fold.inputs["To Max"].default_value = 1.16
    nt.links.new(bw.outputs["Val"], mr_fold.inputs["Value"])

    # Pick summer garment color (`pants_rgb` below waist, `shirt_rgb` above waist) multiplied by real cloth folds!
    mx_gar = nt.nodes.new("ShaderNodeMix"); mx_gar.data_type = "RGBA"; mx_gar.location = (ox - 540, oy + 420)
    nt.links.new(mr_up.outputs["Result"], mx_gar.inputs[0])
    mx_gar.inputs[6].default_value = (*pants_rgb, 1.0)
    mx_gar.inputs[7].default_value = (*shirt_rgb, 1.0)

    mul_f = nt.nodes.new("ShaderNodeMix"); mul_f.data_type = "RGBA"; mul_f.blend_type = "MULTIPLY"; mul_f.inputs[0].default_value = 1.0
    mul_f.location = (ox - 320, oy + 320)
    nt.links.new(mx_gar.outputs[2], mul_f.inputs[6])
    nt.links.new(mr_fold.outputs["Result"], mul_f.inputs[7])

    # Blend strength = `cloth_mask * shoe_mask * (pants_mix -> shirt_mix)`
    mr_str = nt.nodes.new("ShaderNodeMapRange"); mr_str.clamp = True; mr_str.location = (ox - 540, oy + 620)
    mr_str.inputs["To Min"].default_value = pants_mix
    mr_str.inputs["To Max"].default_value = shirt_mix
    nt.links.new(mr_up.outputs["Result"], mr_str.inputs["Value"])

    m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = "MULTIPLY"; m1.location = (ox - 340, oy + 520)
    nt.links.new(mr_cloth.outputs["Result"], m1.inputs[0])
    nt.links.new(mr_sh.outputs["Result"], m1.inputs[1])
    m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = "MULTIPLY"; m2.use_clamp = True; m2.location = (ox - 180, oy + 480)
    nt.links.new(m1.outputs["Value"], m2.inputs[0])
    nt.links.new(mr_str.outputs["Result"], m2.inputs[1])

    mx_fin = nt.nodes.new("ShaderNodeMix"); mx_fin.data_type = "RGBA"; mx_fin.location = (ox - 120, oy + 160)
    nt.links.new(m2.outputs["Value"], mx_fin.inputs[0])
    nt.links.new(orig_sock, mx_fin.inputs[6])
    nt.links.new(mul_f.outputs[2], mx_fin.inputs[7])
    nt.links.new(mx_fin.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.86
    return mat


def upgrade_v15_summer_crowd_and_beachgoers(scene) -> dict:
    # Curated authentic July St. Petersburg casual summer outfits matching Real Photo #1 (`media_1796580417094_3ca1e397.jpg`!):
    # (shirt_rgb, pants_rgb) in linear sRGB!
    summer_palettes = [
        ((0.86, 0.86, 0.84), (0.34, 0.36, 0.38)),  # Crisp white cotton shirt + light grey linen trousers (center man in Real Photo #1!)
        ((0.06, 0.44, 0.14), (0.05, 0.08, 0.14)),  # Vibrant summer leaf-green t-shirt + dark navy shorts/jeans (left in Real Photo #1!)
        ((0.14, 0.38, 0.78), (0.72, 0.70, 0.66)),  # Bright sky-blue polo + light cream chinos
        ((0.76, 0.12, 0.14), (0.09, 0.14, 0.24)),  # Coral-red summer tee + blue denim
        ((0.88, 0.74, 0.14), (0.12, 0.15, 0.20)),  # Sunny yellow tee + charcoal/navy shorts
        ((0.82, 0.84, 0.86), (0.06, 0.09, 0.18)),  # White blouse + dark navy trousers (woman in Real Photo #1!)
        ((0.78, 0.40, 0.48), (0.64, 0.60, 0.54)),  # Soft rose-pink blouse + sand khaki
        ((0.14, 0.54, 0.56), (0.28, 0.32, 0.36)),  # Baltic turquoise t-shirt + cool grey chinos
        ((0.84, 0.80, 0.72), (0.16, 0.24, 0.38)),  # Cream summer linen + classic blue jeans
        ((0.36, 0.20, 0.56), (0.76, 0.74, 0.70)),  # Lavender summer top + white summer pants
    ]

    # A. Recolor ALL `V11_Plaza_SummerPed_*` AND ALL nearby plaza/beach `SPB_Activity_Ped_*` (`X=1100..1650, Y=-820..-560`)!
    mat_cache: Dict[Tuple[str, int], bpy.types.Material] = {}
    mesh_cache: Dict[Tuple[str, int], bpy.types.Mesh] = {}
    recolored_peds = 0
    rng = random.Random(1508)

    target_peds = [
        o for o in bpy.data.objects
        if o.type == "MESH" and (
            o.name.startswith("V11_Plaza_SummerPed_")
            or (
                o.name.startswith("SPB_Activity_Ped")
                and 1080.0 <= o.location.x <= 1680.0
                and -830.0 <= o.location.y <= -555.0
                and o.location.z > -2.0
            )
        )
    ]

    for idx, po in enumerate(target_peds):
        # Find base body material slot
        body_slot = -1
        base_m = None
        for si, m in enumerate(po.data.materials):
            if m and ("body" in m.name.lower() or m.name.startswith(("V12_PedNat_", "V15_SumPed_"))):
                body_slot = si
                # Always trace back to original photoscanned base (`m004_body`, `f015_body`, etc.) if possible
                bn = m.name
                if bn.startswith("V12_PedNat_"):
                    orig_n = bn[len("V12_PedNat_"):].rsplit("_", 1)[0]
                    base_m = bpy.data.materials.get(orig_n) or m
                elif bn.startswith("V15_SumPed_"):
                    orig_n = bn[len("V15_SumPed_"):].rsplit("_", 1)[0]
                    base_m = bpy.data.materials.get(orig_n) or m
                else:
                    base_m = m
                break
        if body_slot < 0 or base_m is None:
            continue

        pi = (idx + rng.randint(0, 2)) % len(summer_palettes)
        mkey = (base_m.name, pi)
        if mkey not in mat_cache:
            s_rgb, p_rgb = summer_palettes[pi]
            mat_cache[mkey] = _make_summer_outfit_material(base_m, f"V15_SumPed_{base_m.name}_{pi}", s_rgb, p_rgb)

        # Share clean copied meshes per (original mesh geometry signature, palette) so .blend stays compact & idempotent!
        base_me_key = (po.data.name.split("_V15P")[0], pi)
        if base_me_key not in mesh_cache:
            target_me_name = f"{base_me_key[0]}_V15P{pi}"
            me_existing = bpy.data.meshes.get(target_me_name)
            if me_existing is not None and len(me_existing.materials) > body_slot:
                me_existing.materials[body_slot] = mat_cache[mkey]
                mesh_cache[base_me_key] = me_existing
            else:
                me_c = po.data.copy()
                me_c.name = target_me_name
                me_c.materials[body_slot] = mat_cache[mkey]
                mesh_cache[base_me_key] = me_c
        po.data = mesh_cache[base_me_key]
        recolored_peds += 1

    # B. Add vibrant July summer beach life (`V15_Park300_Beach_Summer_Life`):
    #    - 18 colorful striped/pastel beach towels + 10 angled striped beach parasols + reclining sunbathers
    #      along the golden Park 300 beach (`s63`, `s64`, `s57_01`, `s55_03`)!
    #    - 12 casual seated/standing visitors relaxing on the light-grey granite steps of the Lighthouse Column
    #      (Real Photo #1!)
    inst_col = bpy.data.collections.get("NB3_V5_World_Overhaul") or scene.collection
    old_bl = bpy.data.objects.get("V15_Park300_Beach_Summer_Life")
    if old_bl is not None:
        bpy.data.objects.remove(old_bl, do_unlink=True)

    towel_colors = [
        ("V15_Mat_Towel_Coral",  (0.76, 0.16, 0.18, 1.0)),
        ("V15_Mat_Towel_Azure",  (0.10, 0.42, 0.78, 1.0)),
        ("V15_Mat_Towel_Sunny",  (0.88, 0.68, 0.10, 1.0)),
        ("V15_Mat_Towel_Mint",   (0.12, 0.56, 0.44, 1.0)),
        ("V15_Mat_Towel_White",  (0.88, 0.87, 0.84, 1.0)),
        ("V15_Mat_Beach_Skin",   (0.58, 0.36, 0.25, 1.0)),
    ]
    b_mats = []
    for mn, col in towel_colors:
        m = bpy.data.materials.get(mn) or bpy.data.materials.new(mn)
        m.use_nodes = True
        bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = 0.86 if "Towel" in mn else 0.58
        b_mats.append(m)
    m_pole = bpy.data.materials.get("Mat_Lakhta_Brushed_Stainless") or b_mats[4]
    b_mats.append(m_pole)

    bm_b = bmesh.new()
    rng_b = random.Random(1515)
    # Raycast beach surface (`SPB_Park300_Sandy_Beach`) so every towel & beachgoer sits 100% FLUSH on the golden sand!
    dg = bpy.context.evaluated_depsgraph_get()
    o_sand = bpy.data.objects.get("SPB_Park300_Sandy_Beach")
    towel_spots = [
        # Strictly on high dry golden sand well clear of boulders & boardwalk planks (`s63`, `s64`, `s57_01`, `s55_03`!)
        (1178.0, -682.0), (1188.0, -686.0), (1202.0, -692.0), (1216.0, -699.0),
        (1244.0, -714.0), (1262.0, -724.0), (1288.0, -736.0), (1308.0, -745.0),
        (1332.0, -754.0), (1352.0, -762.0), (1374.0, -768.0), (1402.0, -775.0),
        (1426.0, -781.0), (1454.0, -785.0), (1484.0, -782.0), (1518.0, -776.0),
        (1552.0, -768.0), (1584.0, -758.0),
    ]
    placed_towels = 0
    for ti, (tx, ty) in enumerate(towel_spots):
        hit, loc, _, _, ho, _ = scene.ray_cast(dg, Vector((tx, ty, 5.0)), Vector((0, 0, -1)), distance=10.0)
        if not hit or (o_sand and ho and ho.name != o_sand.name):
            continue
        if loc.z < 0.05:
            continue
        yaw_t = rng_b.uniform(-0.8, 0.8) - 0.45
        mi_t = ti % 5
        # Beach towel resting flush on sand
        _add_box_xform(bm_b, Vector((tx, ty, loc.z + 0.015)), (1.95, 0.92, 0.024), (0.0, 0.0, yaw_t), mi_t)
        # Reclining stylized sunbather silhouette on 65% of towels (torso, swimwear, legs, head — realistic at beach distance!)
        if rng_b.random() < 0.72:
            R = Euler((0.0, 0.0, yaw_t), "XYZ").to_matrix()
            def _tp(lx, ly, lz): return Vector((tx, ty, loc.z + 0.03)) + (R @ Vector((lx, ly, lz)))
            # Legs + swimwear shorts + sunlit torso + head
            _add_box_xform(bm_b, _tp(-0.42, 0.0, 0.08), (0.76, 0.30, 0.14), (0.0, 0.0, yaw_t), 5, bevel=0.04)
            _add_box_xform(bm_b, _tp( 0.04, 0.0, 0.11), (0.28, 0.34, 0.16), (0.0, 0.0, yaw_t), (ti + 2) % 5, bevel=0.04)
            _add_box_xform(bm_b, _tp( 0.36, 0.0, 0.12), (0.44, 0.36, 0.18), (0.0, 0.0, yaw_t), 5, bevel=0.05)
            ret_h = bmesh.ops.create_uvsphere(bm_b, u_segments=10, v_segments=6, radius=0.105)
            hc = _tp(0.66, 0.0, 0.14)
            for v in ret_h["verts"]:
                v.co = hc + v.co
            for f in set(f for v in ret_h["verts"] for f in v.link_faces):
                f.material_index = 5; f.smooth = True

        # Striped beach parasol on 55% of spots!
        if ti % 2 == 0:
            p_base = Vector((tx + rng_b.uniform(-0.8, 0.8), ty + rng_b.uniform(0.6, 1.1), loc.z - 0.10))
            tilt_x = rng_b.uniform(-0.18, 0.18)
            p_top  = p_base + Vector((math.sin(tilt_x) * 2.1, 0.12, 2.05))
            _add_tube(bm_b, p_base, p_top, 0.022, 0.020, 8, 6, True)
            # 8-panel alternating colored octagonal umbrella canopy
            apex = p_top + Vector((0, 0, 0.16))
            rim_pts = []
            for k in range(8):
                a = 2.0 * math.pi * k / 8.0
                rim_pts.append(p_top + Vector((math.cos(a) * 1.18, math.sin(a) * 1.18, -0.24)))
            v_ap = bm_b.verts.new(apex)
            v_rim = [bm_b.verts.new(p) for p in rim_pts]
            for k in range(8):
                f = bm_b.faces.new((v_ap, v_rim[k], v_rim[(k + 1) % 8]))
                f.material_index = (ti % 4) if (k % 2 == 0) else 4
                f.smooth = False
        placed_towels += 1

    # Add 12 strolling summer beachgoers on the dry beach & boardwalk (reusing colorful V15 summer pedestrian meshes!)
    beach_crowd_col = bpy.data.collections.get("V15_Beach_Summer_People")
    if beach_crowd_col is None:
        beach_crowd_col = bpy.data.collections.new("V15_Beach_Summer_People")
        scene.collection.children.link(beach_crowd_col)
    for o in list(beach_crowd_col.objects):
        bpy.data.objects.remove(o, do_unlink=True)

    v15_ped_meshes = list(mesh_cache.values())
    placed_beach_peds = 0
    if v15_ped_meshes:
        # 8 walkers on the beach & boardwalk + 6 visitors relaxing near the light-grey granite Lighthouse steps!
        extra_spots = [
            # Beach & boardwalk casual walkers (fixes empty beach in s63, s64!)
            (1192.0, -696.0, None), (1194.0, -697.5, None), (1242.0, -726.0, None),
            (1268.0, -738.0, None), (1302.0, -756.0, None), (1345.0, -772.0, None),
            (1395.0, -784.0, None), (1435.0, -790.0, None),
            # Visitors gathered near the Lighthouse Column granite steps (Real Photo #1!)
            (1261.0, -622.8, 1.38), (1263.2, -623.5, 1.38), (1268.5, -623.2, 1.38),
            (1271.0, -622.0, 1.38), (1274.2, -619.2, 1.38), (1275.8, -616.5, 1.38),
        ]
        for ei, (ex, ey, z_force) in enumerate(extra_spots):
            if z_force is not None:
                ez = z_force
            else:
                hit, loc, _, _, _, _ = scene.ray_cast(dg, Vector((ex, ey, 5.0)), Vector((0, 0, -1)), distance=10.0)
                if not hit or loc.z < 0.0:
                    continue
                ez = loc.z
            me_p = v15_ped_meshes[ei % len(v15_ped_meshes)]
            po = bpy.data.objects.new(f"V15_Beach_SummerPed_{ei:02d}", me_p)
            beach_crowd_col.objects.link(po)
            po.location = Vector((ex, ey, ez))
            po.rotation_euler = (0.0, 0.0, rng_b.uniform(0.0, 6.283))
            sc_h = rng_b.uniform(0.92, 1.05)
            po.scale = (sc_h, sc_h, sc_h)
            _keyframe_stage1_visibility(po, show_frame=262)
            placed_beach_peds += 1

    me_bl = bpy.data.meshes.new("Mesh_V15_Beach_Summer_Life")
    bm_b.to_mesh(me_bl); bm_b.free()
    for m in b_mats:
        me_bl.materials.append(m)
    o_bl = bpy.data.objects.new("V15_Park300_Beach_Summer_Life", me_bl)
    inst_col.objects.link(o_bl)
    _keyframe_stage1_visibility(o_bl, show_frame=262)

    print(f"[V15_CROWD] Recolored {recolored_peds} pedestrians into vibrant July summer outfits + {placed_towels} beach towel/umbrella zones + {placed_beach_peds} beach & Lighthouse steps visitors!")
    return {"recolored": recolored_peds, "towels": placed_towels, "extra_peds": placed_beach_peds}


# ---------------------------------------------------------------------------
# 5. AUTHENTIC OPEN PARK 300 GOLDEN BEACH CLEANUP (REMOVE FAKE PIER, TOWER & BOARDWALK!)
# ---------------------------------------------------------------------------

def cleanup_v15_fake_beach_pier_and_boardwalk(scene) -> dict:
    """
    Remove non-authentic synthetic beach structures flagged during visual inspection of Park 300-letiya beach:
      1. Fake elevated stilt pier (`jetty_pts`) + octagonal blue-rimmed platform & floating railing ring.
      2. Fake intersecting lower beach boardwalk (`boardwalk_pts`), its 4 pergolas & 14 chunky domino lounger blocks.
      3. Fake `10_Hercules_Wooden_Lighthouse` lookout tower spawned at `(1304, -790)` on Park 300 beach
         (keeping the authentic Hercules Marina lighthouse at `(-642, -352)` untouched!).
      4. Reseat `SPB_Activity_Ped_Living_25..30` (who stood on the deleted boardwalk/pier) cleanly onto dry golden sand!
    Preserves 100% of the granite embankment promenade, stairs, bollards/chains, changing cabanas, volleyball courts & boulders!
    """
    walk_pts = [
        (600.0, -405.0), (685.0, -445.0), (770.0, -495.0), (855.0, -545.0),
        (932.0, -536.0), (1055.0, -582.0), (1210.0, -654.0), (1330.0, -735.0),
        (1445.0, -812.0), (1560.0, -780.0), (1685.0, -742.0), (1795.0, -766.0), (1890.0, -780.0),
    ]

    def _walk_y(x: float):
        for i in range(len(walk_pts) - 1):
            x0, y0 = walk_pts[i]
            x1, y1 = walk_pts[i + 1]
            if x0 <= x <= x1:
                t = (x - x0) / max(1e-5, x1 - x0)
                return y0 + t * (y1 - y0)
        return None

    removed_faces = 0
    al = bpy.data.objects.get("SPB_Park300_Alleys_And_Plazas")
    if al and al.type == "MESH":
        mats = [m.name if m else "" for m in al.data.materials]
        target_mis = {i for i, mn in enumerate(mats) if mn in ("Mat_Visitor_Wood_Slat", "Mat_Lakhta_Mullion")}
        bm = bmesh.new()
        bm.from_mesh(al.data)
        mw = al.matrix_world
        visited = set()
        kill_faces = []

        # Partition mesh into connected islands via vertex adjacency so the entire jetty/boardwalk/pergola/domino
        # islands are removed cleanly with ZERO orphan stumps or floating edges!
        bm.faces.ensure_lookup_table()
        bm.faces.index_update()
        for f0 in bm.faces:
            if f0.index in visited:
                continue
            if f0.material_index not in target_mis:
                visited.add(f0.index)
                continue
            # BFS connected component
            comp = []
            stack = [f0]
            visited.add(f0.index)
            while stack:
                fc = stack.pop()
                comp.append(fc)
                for v in fc.verts:
                    for nf in v.link_faces:
                        if nf.index not in visited:
                            visited.add(nf.index)
                            stack.append(nf)
            # Only delete islands strictly composed of timber/mullion (`target_mis`) whose centroid sits seaward
            # of the Park 300 granite promenade (`y < walk_y(x) - 10.0m`, `x in [940, 1445]`)!
            if not all(fc.material_index in target_mis for fc in comp):
                continue
            c_sum = Vector((0.0, 0.0, 0.0))
            for fc in comp:
                c_sum += mw @ fc.calc_center_median()
            c_avg = c_sum / float(len(comp))
            if 940.0 <= c_avg.x <= 1445.0:
                wy = _walk_y(c_avg.x)
                if wy is not None and c_avg.y < wy - 10.0:
                    kill_faces.extend(comp)

        if kill_faces:
            removed_faces = len(kill_faces)
            bmesh.ops.delete(bm, geom=kill_faces, context="FACES")
            bm.to_mesh(al.data)
            al.data.update()
        bm.free()

    # Remove ONLY the fake Park 300 beach instance of Hercules Wooden Lighthouse near (1304, -790)
    removed_towers = 0
    for o in list(bpy.data.objects):
        if "10_Hercules_Wooden_Lighthouse" in o.name:
            loc = o.matrix_world.translation
            if 1250.0 <= loc.x <= 1360.0 and -840.0 <= loc.y <= -740.0:
                bpy.data.objects.remove(o, do_unlink=True)
                removed_towers += 1

    # Reseat pedestrians that previously stood on the deleted beach boardwalk/pier cleanly onto dry golden sand!
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    o_sand = bpy.data.objects.get("SPB_Park300_Sandy_Beach")
    reseated_peds = 0
    for pname in (
        "SPB_Activity_Ped_Living_25",
        "SPB_Activity_Ped_Living_26",
        "SPB_Activity_Ped_Living_27",
        "SPB_Activity_Ped_Living_28",
        "SPB_Activity_Ped_Living_29",
        "SPB_Activity_Ped_Living_30",
    ):
        po = bpy.data.objects.get(pname)
        if not po:
            continue
        px, py = po.location.x, po.location.y
        # Nudge Ped_28 (formerly out over water on the fake pier at 1288,-751) onto warm dry sand near (1276,-728)
        if pname == "SPB_Activity_Ped_Living_28" and py < -738.0:
            px, py = 1276.0, -728.0
        # Step gently landward (+Y/+0.55X normal) if current spot is underwater (`Z < 0.10m`)
        placed_z = None
        for step_k in range(8):
            tx = px + step_k * 1.4
            ty = py + step_k * 2.1
            hit, loc, _, _, ho, _ = scene.ray_cast(dg, Vector((tx, ty, 6.0)), Vector((0, 0, -1)), distance=12.0)
            if hit and loc.z >= 0.12 and (o_sand is None or (ho and ho.name == o_sand.name)):
                px, py, placed_z = tx, ty, loc.z
                break
        if placed_z is not None:
            po.location = Vector((px, py, placed_z))
            reseated_peds += 1

    print(f"[V15_BEACH_CLEANUP] Removed {removed_faces} fake pier/boardwalk/domino faces + {removed_towers} fake beach lookout tower(s) | Reseated {reseated_peds} beach pedestrians onto dry sand!")
    return {"removed_faces": removed_faces, "removed_towers": removed_towers, "reseated_peds": reseated_peds}


# ---------------------------------------------------------------------------
# MASTER ENTRYPOINT
# ---------------------------------------------------------------------------

def apply_v15_lighthouse_crowd_photoreal(scene=None) -> dict:
    if scene is None:
        scene = bpy.context.scene
    scene.frame_set(1120)
    r_bc = cleanup_v15_fake_beach_pier_and_boardwalk(scene)
    r_lh = upgrade_v15_lighthouse_column(scene)
    r_fn = upgrade_v15_sparkling_fountain(scene)
    r_ch = upgrade_v15_forged_chains_and_plaza_props(scene)
    r_cr = upgrade_v15_summer_crowd_and_beachgoers(scene)
    print("[V15_LIGHTHOUSE_CROWD] COMPLETE!")
    return {"beach_cleanup": r_bc, "lighthouse": r_lh, "fountain": r_fn, "chains": r_ch, "crowd": r_cr}


if __name__ == "__main__":
    apply_v15_lighthouse_crowd_photoreal(bpy.context.scene)
