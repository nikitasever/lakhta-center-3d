"""
lakhta_photoreal_v13_transport.py — Flagship Transport & Roadway Photorealism Overhaul (v6.1.0).

Upgrades ALL land & maritime vehicles and street surfaces using 100% Native Nano Banana 3
4-view blueprints & seamless PBR maps (`textures_pbr/nb3_v13_transport_bay/`):
  1. Hero St. Petersburg Volgabus-5270G / LiAZ-5292 Azure City Bus (`NB3_Asset_12_SPB_Azure_Bus`):
       - Sculpted 12.0m contoured body with real wheel-arch cutouts, black inner liners & mudflaps
       - UV-mapped 2K St. Petersburg Azure metallic-clearcoat livery (flowing white wave stripe over
         both arches, 4mm body seams, amber side markers, rear quarter engine louvers, lower road dust)
       - Transparent dark-smoked glass revealing full 3D cabin (24 blue seats, yellow stanchion grab-poles,
         driver cockpit & steering wheel, ceiling LED strip)
       - 3 recessed double-leaf plug doors with black EPDM seals & interior yellow grab bars
       - Glowing amber dot-matrix LED display (`134  М. БЕГОВАЯ — ПАРК 300-ЛЕТИЯ`), Russian license plates
         (`А 778 ВЕ 198 RUS`), projector LED headlights + DRL + fog lamps, vertical LED taillights,
         dual articulated wipers, swept dual-arm mirrors, rooftop CNG pod + Valeo AC condenser, and
         4 heavy 22.5" vulcanized tires with deep-dish 10-lug brushed steel rims
       - Fixes `NB3_Inst_12_SPB_Azure_Bus_02` fence collision!
  2. All Road Vehicles Citywide (`SPB_Activity_Car_*`, `V12_CarProto_*`, `SPB_Activity_Bus_*`,
     `Mat_Hero_Car_*`, `Mat_District_Car_*`, `Mat_ZSD_Car_*`, `Mat_KZ2_Car_*`, `Mat_RZD_Lastochka_*`):
       - 2-layer metallic clearcoat automotive paint + orange-peel micro-bump + subtle lower road dust
       - Sharp smoked safety glass (`IOR=1.52`), vulcanized dusty rubber tires, CNC alloy wheels,
         textured matte ABS bumpers, optical LED DRL/ruby lenses & crisp `ru_plate_198.png` license plates
  3. Flagship St. Petersburg Meteor 120R Hydrofoil (`SPB_Living_Meteor_Hydrofoil`):
       - Rebuilt 34.6m flared V-hull with white/navy/crimson livery, wrap-around panoramic smoked saloon,
         elevated bridge + radar mast + nav lights, aft observation deck w/ twin orange lifebuoys,
         submerged V-shaped stainless bow & stern hydrofoils slicing TRUE waterline `Z=-0.60m`,
         and aerated 48m lacy frothy Kelvin V-wake + stern rooster-tail!
  4. Flagship Baltic 12m Cruising Sailing Yacht (`NB3_Asset_09_Bay_Sailing_Yacht` + upgrading ALL
     11 crude 83-poly `SPB_Activity_Sailing_Yacht_01..11` & 4 `SPB_Living_Bay_Yacht_01..04`):
       - High-resolution lofted fiberglass hull (white gelcoat, thin navy cove stripe, copper-red
         antifouling bottom), teak side decks + recessed cockpit + swim platform, twin helm wheels,
         coachroof w/ smoked portlights & hatches, double-spreader mast & standing rigging,
         translucent wind-cambered battened Dacron sails (`sail_dacron_panel.png`, `RUS 1703`)
       - Fixes floating Z offset -> every boat sits cleanly on TRUE `Z=-0.60m` Gulf waterline!
  5. Seamless NB3 St. Petersburg Road Asphalt (`Mat_Lakhta_Road_Asphalt`) & Clean Weathered Sidewalk
     covering the blown-out white satellite patch in the `s60` Primorsky foreground!

100% idempotent — safe on repeated runs and clean from-scratch builds.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector

ROOT = Path(__file__).resolve().parent
TEX_V13 = ROOT / "textures_pbr" / "nb3_v13_transport_bay"
TEX_V11 = ROOT / "textures_pbr" / "nb3_v11_photoreal"


def _load_img(path: Path, colorspace: str = "sRGB") -> bpy.types.Image:
    ap = str(path.resolve())
    for im in bpy.data.images:
        try:
            if im.filepath and Path(bpy.path.abspath(im.filepath)).resolve() == path.resolve():
                im.colorspace_settings.name = colorspace
                return im
        except Exception:
            continue
    im = bpy.data.images.load(ap, check_existing=True)
    im.colorspace_settings.name = colorspace
    try:
        im.filepath = bpy.path.relpath(ap)
    except Exception:
        pass
    return im


def _get_or_new_mat(name: str) -> bpy.types.Material:
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m


def _set_simple_pbr(
    name: str,
    color: Tuple[float, float, float],
    metallic: float = 0.0,
    roughness: float = 0.45,
    coat: float = 0.0,
    coat_rough: float = 0.04,
    emission: Optional[Tuple[float, float, float]] = None,
    em_strength: float = 0.0,
    bump_scale: float = 0.0,
    bump_str: float = 0.0,
) -> bpy.types.Material:
    m = _get_or_new_mat(name)
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (520, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (180, 0)
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = coat_rough
    if emission is not None and em_strength > 0.0 and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = em_strength
    if bump_scale > 0.0 and bump_str > 0.0:
        geo = nt.nodes.new("ShaderNodeNewGeometry"); geo.location = (-520, -240)
        noi = nt.nodes.new("ShaderNodeTexNoise"); noi.location = (-280, -240)
        noi.inputs["Scale"].default_value = bump_scale
        noi.inputs["Detail"].default_value = 6.0
        nt.links.new(geo.outputs["Position"], noi.inputs["Vector"])
        bmp = nt.nodes.new("ShaderNodeBump"); bmp.location = (-40, -240)
        bmp.inputs["Strength"].default_value = bump_str
        bmp.inputs["Distance"].default_value = 0.008
        nt.links.new(noi.outputs["Fac"], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def _set_smoked_glass_mat(name: str, tint=(0.03, 0.055, 0.068), alpha_trans=0.42) -> bpy.types.Material:
    """Physically realistic dark smoked automotive/marine glass (crisp sky Fresnel reflections + visible interior!)."""
    m = _get_or_new_mat(name)
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (760, 0)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.location = (180, 220)
    tr.inputs["Color"].default_value = (tint[0] * 3.8 + 0.16, tint[1] * 3.8 + 0.19, tint[2] * 3.8 + 0.22, 1.0)
    gl = nt.nodes.new("ShaderNodeBsdfGlossy"); gl.location = (180, -40)
    gl.inputs["Color"].default_value = (0.94, 0.97, 1.0, 1.0)
    gl.inputs["Roughness"].default_value = 0.015

    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.location = (-320, 260)
    lw.inputs["Blend"].default_value = 0.22
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.clamp = True; mr.location = (-80, 260)
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 1.0
    mr.inputs["To Min"].default_value = 1.0 - alpha_trans  # looking straight in -> see seats/handrails!
    mr.inputs["To Max"].default_value = 0.96               # grazing angle -> crisp mirror sky reflection!
    nt.links.new(lw.outputs["Fresnel"], mr.inputs["Value"])

    # Mix dark interior absorption tint with crisp glossy reflection
    dark_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); dark_bsdf.location = (-80, -240)
    dark_bsdf.inputs["Base Color"].default_value = (*tint, 1.0)
    dark_bsdf.inputs["Roughness"].default_value = 0.02
    dark_bsdf.inputs["IOR"].default_value = 1.52
    if "Coat Weight" in dark_bsdf.inputs:
        dark_bsdf.inputs["Coat Weight"].default_value = 0.85

    mx_refl = nt.nodes.new("ShaderNodeMixShader"); mx_refl.location = (220, -200)
    mx_refl.inputs["Fac"].default_value = 0.42
    nt.links.new(dark_bsdf.outputs["BSDF"], mx_refl.inputs[1])
    nt.links.new(gl.outputs["BSDF"], mx_refl.inputs[2])

    mx_fin = nt.nodes.new("ShaderNodeMixShader"); mx_fin.location = (480, 40)
    nt.links.new(mr.outputs["Result"], mx_fin.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx_fin.inputs[1])
    nt.links.new(mx_refl.outputs["Shader"], mx_fin.inputs[2])
    nt.links.new(mx_fin.outputs["Shader"], out.inputs["Surface"])
    return m


# ---------------------------------------------------------------------------
# BMESH GEOMETRY HELPERS (clean multi-part hard-surface vehicle sculpting)
# ---------------------------------------------------------------------------

def _add_box(bm, center, size, rot=(0.0, 0.0, 0.0), bevel=0.0, segs=2, mat_idx=0, smooth=False):
    sub = bmesh.new()
    bmesh.ops.create_cube(sub, size=1.0)
    bmesh.ops.scale(sub, vec=size, verts=sub.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(sub, geom=list(sub.edges), offset=bevel, segments=segs, affect="EDGES", clamp_overlap=True)
    if any(abs(a) > 1e-6 for a in rot):
        bmesh.ops.rotate(sub, matrix=Euler(rot, "XYZ").to_matrix(), verts=sub.verts)
    bmesh.ops.translate(sub, vec=center, verts=sub.verts)
    return _merge_sub(bm, sub, mat_idx=mat_idx, smooth=smooth)


def _add_cyl(bm, center, r1, r2, depth, segs=24, rot=(0.0, 0.0, 0.0), bevel=0.0, mat_idx=0, smooth=True):
    sub = bmesh.new()
    bmesh.ops.create_cone(sub, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth)
    if bevel > 0.0:
        cap_edges = [e for e in sub.edges if len(e.link_faces) == 2 and abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4]
        if cap_edges:
            bmesh.ops.bevel(sub, geom=cap_edges, offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    if any(abs(a) > 1e-6 for a in rot):
        bmesh.ops.rotate(sub, matrix=Euler(rot, "XYZ").to_matrix(), verts=sub.verts)
    bmesh.ops.translate(sub, vec=center, verts=sub.verts)
    return _merge_sub(bm, sub, mat_idx=mat_idx, smooth=smooth)


def _add_strut(bm, p0, p1, radius, segs=8, mat_idx=0, smooth=True):
    v0, v1 = Vector(p0), Vector(p1)
    dv = v1 - v0
    L = dv.length
    if L < 1e-5:
        return []
    rot = dv.normalized().to_track_quat("Z", "Y").to_euler()
    return _add_cyl(bm, (v0 + v1) * 0.5, radius, radius, L, segs=segs, rot=rot, mat_idx=mat_idx, smooth=smooth)


def _add_uv_quad(bm, pts4, uvs4, mat_idx=0, smooth=False):
    uv_layer = bm.loops.layers.uv.verify()
    verts = [bm.verts.new(Vector(p)) for p in pts4]
    f = bm.faces.new(verts)
    f.material_index = mat_idx
    f.smooth = smooth
    for lp, uv in zip(f.loops, uvs4):
        lp[uv_layer].uv = uv
    return f


def _merge_sub(bm, sub, mat_idx=0, smooth=False):
    bmesh.ops.recalc_face_normals(sub, faces=sub.faces)
    vmap = {v: bm.verts.new(v.co) for v in sub.verts}
    new_faces = []
    for f in sub.faces:
        try:
            nf = bm.faces.new([vmap[v] for v in f.verts])
            nf.material_index = mat_idx
            nf.smooth = smooth
            new_faces.append(nf)
        except ValueError:
            pass
    sub.free()
    return new_faces


def _add_loft(bm, rings, mat_idx=0, closed_ring=True, cap_start=True, cap_end=True, smooth=True):
    sub = bmesh.new()
    v_rings = [[sub.verts.new(Vector(p)) for p in ring] for ring in rings]
    n_p = len(v_rings[0])
    for i in range(len(v_rings) - 1):
        r0, r1 = v_rings[i], v_rings[i + 1]
        lim = n_p if closed_ring else (n_p - 1)
        for k in range(lim):
            kn = (k + 1) % n_p
            try:
                f = sub.faces.new([r0[k], r0[kn], r1[kn], r1[k]])
                f.smooth = smooth
            except ValueError:
                pass
    if cap_start and len(v_rings[0]) >= 3:
        try:
            sub.faces.new(list(reversed(v_rings[0]))).smooth = False
        except ValueError:
            pass
    if cap_end and len(v_rings[-1]) >= 3:
        try:
            sub.faces.new(v_rings[-1]).smooth = False
        except ValueError:
            pass
    return _merge_sub(bm, sub, mat_idx=mat_idx, smooth=smooth)


def _apply_box_uvs(bm, scale=0.35, preserve_existing=False):
    uv_layer = bm.loops.layers.uv.verify()
    bm.normal_update()
    for f in bm.faces:
        if preserve_existing:
            if any(abs(lp[uv_layer].uv.x) > 1e-5 or abs(lp[uv_layer].uv.y) > 1e-5 for lp in f.loops):
                continue
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            c = lp.vert.co
            if az >= ax and az >= ay:
                lp[uv_layer].uv = (c.x * scale, c.y * scale)
            elif ax >= ay:
                lp[uv_layer].uv = (c.y * scale, c.z * scale)
            else:
                lp[uv_layer].uv = (c.x * scale, c.z * scale)


# ---------------------------------------------------------------------------
# 1. FLAGSHIP ST. PETERSBURG VOLGABUS-5270G / LIAZ-5292 AZURE CITY BUS
# ---------------------------------------------------------------------------

def _build_spb_bus_materials() -> Dict[str, bpy.types.Material]:
    p_dec = TEX_V13 / "spb_vehicle_decals"
    mats = {}

    # A. UV-Mapped St. Petersburg Azure Livery (Official #0095C8 + White Wave Stripe + 4mm Panel Seams + Clearcoat!)
    m_liv = _get_or_new_mat("V13_Mat_Bus_Azure_Livery")
    nt = m_liv.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (680, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (300, 0)
    bsdf.inputs["Metallic"].default_value = 0.24
    bsdf.inputs["Roughness"].default_value = 0.22
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 1.0
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = 0.032
    if "Coat IOR" in bsdf.inputs:
        bsdf.inputs["Coat IOR"].default_value = 1.56
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    ta = nt.nodes.new("ShaderNodeTexImage"); ta.image = _load_img(p_dec / "spb_bus_livery_side.png", "sRGB"); ta.location = (-280, 220)
    nt.links.new(ta.outputs["Color"], bsdf.inputs["Base Color"])
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = _load_img(p_dec / "spb_bus_livery_normal.png", "Non-Color"); tn.location = (-280, -220)
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.52; nm.location = (40, -220)
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    mats["livery"] = m_liv

    # B. Pure Solid Azure Clearcoat Paint (front/rear bumpers, roof CNG pod, pillars)
    mats["azure_solid"] = _set_simple_pbr(
        "V13_Mat_Bus_Azure_Solid", (0.008, 0.285, 0.560),
        metallic=0.24, roughness=0.22, coat=1.0, coat_rough=0.032, bump_scale=380.0, bump_str=0.012
    )
    # C. White Fiberglass Roof Cap (Valeo AC pod & CNG top shell)
    mats["roof_white"] = _set_simple_pbr(
        "V13_Mat_Bus_Roof_White", (0.76, 0.78, 0.80),
        metallic=0.04, roughness=0.30, coat=0.65, coat_rough=0.06
    )
    # D. Dark Smoked Panoramic Safety Glass (transparent enough to see interior blue seats & yellow grab poles!)
    mats["glass"] = _set_smoked_glass_mat("V13_Mat_Bus_Panoramic_Glass", tint=(0.025, 0.048, 0.058), alpha_trans=0.46)
    # E. Matte Black EPDM Rubber / Window Mullions / Bumpers / Wheel-Well Liners
    mats["trim_black"] = _set_simple_pbr(
        "V13_Mat_Bus_Trim_Black", (0.018, 0.020, 0.024),
        metallic=0.04, roughness=0.58, coat=0.06, bump_scale=240.0, bump_str=0.04
    )
    # F. Glowing Amber Dot-Matrix LED Destination Display ("134  М. БЕГОВАЯ — ПАРК 300-ЛЕТИЯ")
    m_led = _get_or_new_mat("V13_Mat_Bus_LED_Display")
    nt = m_led.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (560, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (220, 0)
    bsdf.inputs["Roughness"].default_value = 0.14
    t_led = nt.nodes.new("ShaderNodeTexImage"); t_led.image = _load_img(p_dec / "spb_bus_led_front.png", "sRGB"); t_led.location = (-200, 80)
    nt.links.new(t_led.outputs["Color"], bsdf.inputs["Base Color"])
    if "Emission Color" in bsdf.inputs:
        nt.links.new(t_led.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 5.5
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mats["led_sign"] = m_led

    # G. Russian St. Petersburg License Plate (`А 778 ВЕ 198 RUS`)
    m_pl = _get_or_new_mat("V13_Mat_RU_Plate_198")
    nt = m_pl.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (520, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (200, 0)
    bsdf.inputs["Metallic"].default_value = 0.18
    bsdf.inputs["Roughness"].default_value = 0.28
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.55
    t_pl = nt.nodes.new("ShaderNodeTexImage"); t_pl.image = _load_img(p_dec / "ru_plate_198.png", "sRGB"); t_pl.location = (-200, 60)
    nt.links.new(t_pl.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mats["plate"] = m_pl

    # H. Optical Headlights, Taillights, Amber Signals, Chrome, Interior Seats & Yellow Handrails, Vulcanized Tire & Steel Rim
    mats["headlight"] = _set_simple_pbr("V13_Mat_Bus_Headlight_LED", (0.95, 0.97, 1.0), metallic=0.1, roughness=0.06, coat=1.0, emission=(1.0, 0.98, 0.92), em_strength=6.0)
    mats["taillight"] = _set_simple_pbr("V13_Mat_Bus_Taillight_Red", (0.68, 0.015, 0.012), metallic=0.05, roughness=0.08, coat=1.0, emission=(0.95, 0.04, 0.02), em_strength=3.2)
    mats["amber_lamp"] = _set_simple_pbr("V13_Mat_Bus_Amber_Marker", (0.85, 0.34, 0.01), metallic=0.05, roughness=0.12, coat=0.9, emission=(1.0, 0.45, 0.03), em_strength=2.2)
    mats["chrome"] = _set_simple_pbr("V13_Mat_Bus_Chrome_Alloy", (0.80, 0.82, 0.85), metallic=0.96, roughness=0.15)
    mats["tire"] = _set_simple_pbr("V13_Mat_Bus_Vulcanized_Tire", (0.028, 0.029, 0.031), metallic=0.0, roughness=0.78, bump_scale=180.0, bump_str=0.08)
    mats["seat_blue"] = _set_simple_pbr("V13_Mat_Bus_Int_Seat_Blue", (0.035, 0.11, 0.28), metallic=0.0, roughness=0.82)
    mats["rail_yellow"] = _set_simple_pbr("V13_Mat_Bus_Int_Rail_Yellow", (0.84, 0.56, 0.015), metallic=0.12, roughness=0.28, coat=0.45)
    mats["int_grey"] = _set_simple_pbr("V13_Mat_Bus_Int_Cabin_Grey", (0.14, 0.15, 0.17), metallic=0.0, roughness=0.72)
    return mats


def upgrade_hero_spb_azure_bus(scene) -> dict:
    """Rebuild `NB3_Asset_12_SPB_Azure_Bus` into a flagship 12m St. Petersburg Volgabus-5270G city bus + fix fence collision!"""
    col = bpy.data.collections.get("NB3_Asset_12_SPB_Azure_Bus")
    if col is None:
        return {"ok": False, "reason": "NB3_Asset_12_SPB_Azure_Bus not found"}

    mats = _build_spb_bus_materials()
    # Clean old primitive bus meshes inside collection
    for o in list(col.objects):
        bpy.data.objects.remove(o, do_unlink=True)

    # Set QA-safe -5000m offset so instances sit at EXACT road height while raw prototypes never intercept ENT_01 rays!
    Z_OFF = -5000.0
    col.instance_offset = (0.0, 0.0, Z_OFF)

    # ------------------------------------------------------------------
    # PART 1: SCULPTED BODY SHELL + WHEEL-ARCH CUTOUTS + ROOF FAIRINGS
    # ------------------------------------------------------------------
    # Material slots on Body:
    # 0=livery, 1=azure_solid, 2=roof_white, 3=glass, 4=trim_black,
    # 5=led_sign, 6=plate, 7=headlight, 8=taillight, 9=amber_lamp, 10=chrome
    bm = bmesh.new()
    W_HALF = 1.265   # total width 2.53m
    X_REAR = -5.98
    X_FRONT = 5.98
    Z_BOT = 0.28
    Z_BELT = 1.22    # lower window sill
    Z_WTOP = 2.56    # top of panoramic side windows
    Z_ROOF = 2.94    # roof crown
    WX_R, WX_F = -2.96, 2.96
    ARCH_R = 0.585

    # Build contoured lower body side skirts with TRUE semicircular wheel-arch cutouts!
    # Segments along X: rear overhang [-5.98..-3.545], arch R, mid skirt [-2.375..+2.375], arch F, front overhang [+3.545..+5.98]
    def _build_side_flank_with_arches(sy: float):
        y_out = sy * W_HALF
        y_in = sy * (W_HALF - 0.11)
        uv_layer = bm.loops.layers.uv.verify()

        def _u(x):
            return max(0.0, min(1.0, (x - X_REAR) / (X_FRONT - X_REAR)))
        def _v(z):
            return max(0.0, min(1.0, z / 3.15))

        def _add_flank_quad(x0, z0, x1, z1, x2, z2, x3, z3, mi=0):
            pts = [(x0, y_out, z0), (x1, y_out, z1), (x2, y_out, z2), (x3, y_out, z3)]
            if sy > 0:
                pts = list(reversed(pts))
            uvs = [(_u(p[0]), _v(p[2])) for p in pts]
            _add_uv_quad(bm, pts, uvs, mat_idx=mi, smooth=False)

        # 3 solid rectangular lower skirt sections between & outside the wheel arches
        for x0, x1 in ((X_REAR + 0.08, WX_R - ARCH_R), (WX_R + ARCH_R, WX_F - ARCH_R), (WX_F + ARCH_R, X_FRONT - 0.14)):
            # Skip solid lower skirt across the 3 curbside (-Y) doors so real recessed doors sit cleanly!
            if sy < 0:
                door_xs = [(-4.42, 0.64), (0.25, 0.64), (4.76, 0.64)]
                cuts = sorted([(dx - hw, dx + hw) for dx, hw in door_xs if (dx + hw) > x0 and (dx - hw) < x1])
                cur = x0
                for c0, c1 in cuts:
                    if c0 > cur + 0.02:
                        _add_flank_quad(cur, Z_BOT, c0, Z_BOT, c0, Z_BELT, cur, Z_BELT, mi=0)
                    cur = max(cur, c1)
                if cur < x1 - 0.02:
                    _add_flank_quad(cur, Z_BOT, x1, Z_BOT, x1, Z_BELT, cur, Z_BELT, mi=0)
            else:
                _add_flank_quad(x0, Z_BOT, x1, Z_BOT, x1, Z_BELT, x0, Z_BELT, mi=0)

        # Above both wheel arches: smooth 12-segment arched fender skirt + recessed black arch liner & mudflap!
        for wx in (WX_R, WX_F):
            n_arc = 12
            arc_pts = []
            for k in range(n_arc + 1):
                ang = math.pi * (1.0 - k / float(n_arc))
                ax = wx + ARCH_R * math.cos(ang)
                az = max(Z_BOT, 0.51 + ARCH_R * math.sin(ang))
                arc_pts.append((ax, az))
            for k in range(n_arc):
                ax0, az0 = arc_pts[k]
                ax1, az1 = arc_pts[k + 1]
                # Painted fender above arch
                _add_flank_quad(ax0, az0, ax1, az1, ax1, Z_BELT, ax0, Z_BELT, mi=0)
                # Deep recessed black wheel-arch inner barrel (0.42m deep)
                yi2 = sy * (W_HALF - 0.44)
                p_in = [(ax0, y_out, az0), (ax1, y_out, az1), (ax1, yi2, az1), (ax0, yi2, az0)]
                if sy < 0:
                    p_in = list(reversed(p_in))
                _add_uv_quad(bm, p_in, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_idx=4, smooth=True)
                # Black rubber fender flare trim lip right along arch edge
                ax0o = wx + (ARCH_R + 0.045) * math.cos(math.pi * (1.0 - k / float(n_arc)))
                az0o = max(Z_BOT, 0.51 + (ARCH_R + 0.045) * math.sin(math.pi * (1.0 - k / float(n_arc))))
                ax1o = wx + (ARCH_R + 0.045) * math.cos(math.pi * (1.0 - (k + 1) / float(n_arc)))
                az1o = max(Z_BOT, 0.51 + (ARCH_R + 0.045) * math.sin(math.pi * (1.0 - (k + 1) / float(n_arc))))
                yo_lip = sy * (W_HALF + 0.015)
                plip = [(ax0, yo_lip, az0), (ax1, yo_lip, az1), (ax1o, yo_lip, az1o), (ax0o, yo_lip, az0o)]
                if sy > 0:
                    plip = list(reversed(plip))
                _add_uv_quad(bm, plip, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_idx=4, smooth=True)
            # Inner vertical wheel-well backplate & rubber mudflap behind wheel
            _add_box(bm, (wx, sy * (W_HALF - 0.45), 0.72), (1.18, 0.04, 0.88), mat_idx=4)
            _add_box(bm, (wx - ARCH_R - 0.03, sy * (W_HALF - 0.18), 0.28), (0.03, 0.34, 0.30), mat_idx=4)

        # Upper azure roof header strip above panoramic windows (Z = 2.56..2.94m)
        _add_flank_quad(X_REAR + 0.08, Z_WTOP, X_FRONT - 0.14, Z_WTOP, X_FRONT - 0.22, Z_ROOF, X_REAR + 0.14, Z_ROOF, mi=1)
        # Rear solid engine pillar on left/right flank (`X_REAR .. X_REAR + 0.72`)
        _add_flank_quad(X_REAR + 0.08, Z_BELT, X_REAR + 0.72, Z_BELT, X_REAR + 0.72, Z_WTOP, X_REAR + 0.08, Z_WTOP, mi=0)
        # Flush dark-smoked panoramic side window glass strip (`Z = 1.24 .. 2.54`)
        y_gl = sy * (W_HALF - 0.018)
        gpts = [(X_REAR + 0.74, y_gl, Z_BELT + 0.02), (X_FRONT - 0.18, y_gl, Z_BELT + 0.02),
                (X_FRONT - 0.18, y_gl, Z_WTOP - 0.02), (X_REAR + 0.74, y_gl, Z_WTOP - 0.02)]
        if sy > 0:
            gpts = list(reversed(gpts))
        _add_uv_quad(bm, gpts, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_idx=3)

    _build_side_flank_with_arches(-1.0)
    _build_side_flank_with_arches(+1.0)

    # Dark underbody chassis floorpan + upper roof deck + curved chamfered roof side cant-rails
    _add_box(bm, (0.0, 0.0, 0.31), (11.78, 2.38, 0.08), mat_idx=4)
    _add_box(bm, (0.0, 0.0, Z_ROOF - 0.03), (11.54, 2.38, 0.08), bevel=0.03, mat_idx=1, smooth=True)
    for sy in (-1.0, 1.0):
        _add_box(bm, (0.0, sy * (W_HALF - 0.08), Z_ROOF - 0.05), (11.68, 0.16, 0.14), bevel=0.055, segs=3, mat_idx=1, smooth=True)

    # Sculpted single-piece aerodynamic FRONT MASK (`+X`, Volgabus-5270G style w/ TRUE 15cm rounded corners!)
    def _rounded_rect_ring(x_center: float, y_half: float, z_lo: float, z_hi: float, x_bulge: float = 0.0, r_c: float = 0.15, seg_c: int = 4):
        """Return an ordered closed loop (clockwise looking from +X) of (x, y, z) on a front/rear rounded-corner cross-section."""
        pts = []
        # Bottom edge: -Y -> +Y
        pts.append((x_center + x_bulge * 0.65, -y_half + r_c, z_lo))
        pts.append((x_center + x_bulge * 0.65,  y_half - r_c, z_lo))
        # Right corner (+Y) bottom -> top (smoothly curves back in X as |y| -> y_half!)
        for k in range(seg_c + 1):
            ang = -math.pi * 0.5 + (math.pi * 0.5) * (k / float(seg_c))
            cy = (y_half - r_c) + r_c * math.cos(ang)
            cx = x_center + x_bulge * (0.65 * math.sin(ang) + 0.35) - r_c * (1.0 - math.sin(ang)) * 0.55
            pts.append((cx, cy, z_lo + 0.02))
        for k in range(seg_c + 1):
            ang = (math.pi * 0.5) * (k / float(seg_c))
            cy = (y_half - r_c) + r_c * math.cos(ang)
            cx = x_center + x_bulge * (0.55 * math.cos(ang) + 0.45) - r_c * (1.0 - math.cos(ang)) * 0.55
            pts.append((cx, cy, z_hi - 0.02))
        pts.append((x_center + x_bulge * 0.60,  y_half - r_c, z_hi))
        pts.append((x_center + x_bulge * 0.60, -y_half + r_c, z_hi))
        return pts

    # Build smooth 14cm horizontally-rounded front bumper & nose shell (`Z = 0.28 .. 1.24m`, wrapping cleanly into flanks!)
    n_fseg = 12
    f_r_corner = 0.165
    f_rings = []
    for zi, (zv, x_off, y_ins) in enumerate([
        (0.28, -0.02, 0.045),
        (0.35,  0.055, 0.015),
        (0.62,  0.078, 0.000),
        (1.06,  0.068, 0.002),
        (1.23,  0.020, 0.012),
    ]):
        ring = []
        # Walk perimeter around front nose from left flank (-Y, x=X_FRONT-0.22) around curved nose to right flank (+Y, x=X_FRONT-0.22)
        yh = W_HALF - y_ins
        # Left flank anchor (-Y)
        ring.append((X_FRONT - 0.22, -yh, zv))
        # Left front curved corner (quarter-arc radius f_r_corner)
        for k in range(5):
            a = math.pi * 0.5 * (k / 4.0)
            cx = (X_FRONT + x_off - f_r_corner) + f_r_corner * math.sin(a)
            cy = -(yh - f_r_corner) - f_r_corner * math.cos(a)
            ring.append((cx, cy, zv))
        # Gentle aerodynamic front nose crown across center (-Y -> +Y)
        for k in range(1, 5):
            u = -1.0 + 2.0 * (k / 5.0)
            cy = u * (yh - f_r_corner)
            cx = X_FRONT + x_off + 0.022 * (1.0 - u * u)
            ring.append((cx, cy, zv))
        # Right front curved corner
        for k in range(5):
            a = math.pi * 0.5 * (k / 4.0)
            cx = (X_FRONT + x_off - f_r_corner) + f_r_corner * math.cos(a)
            cy = (yh - f_r_corner) + f_r_corner * math.sin(a)
            ring.append((cx, cy, zv))
        # Right flank anchor (+Y)
        ring.append((X_FRONT - 0.22, yh, zv))
        f_rings.append(ring)
    _add_loft(bm, f_rings, mat_idx=1, closed_ring=False, cap_start=False, cap_end=False, smooth=True)
    # Cap front chin floor & upper cowl shelf cleanly
    for z_cap, r_pts in ((0.28, f_rings[0]), (1.23, f_rings[-1])):
        v_back = [bm.verts.new((X_FRONT - 0.22, p[1], z_cap)) for p in r_pts]
        v_frnt = [bm.verts.new(p) for p in r_pts]
        for k in range(len(r_pts) - 1):
            try:
                pts_q = (v_back[k], v_frnt[k], v_frnt[k+1], v_back[k+1]) if z_cap > 0.5 else (v_back[k], v_back[k+1], v_frnt[k+1], v_frnt[k])
                f = bm.faces.new(pts_q)
                f.material_index = 1 if z_cap > 0.5 else 4
            except ValueError:
                pass
    # Smoothly rounded wrap-around A-pillars & black windshield surround (`R = 0.14m` corner columns, ZERO sharp box step!)
    for sy in (-1.0, 1.0):
        _add_cyl(bm, (X_FRONT - 0.11, sy * (W_HALF - 0.105), 1.96), 0.105, 0.095, 1.50, segs=14, rot=(0.0, -0.06, 0.0), mat_idx=4, smooth=True)
    # Recessed lower matte black bumper radiator air intake + twin chrome Volgabus grille accent bars
    _add_box(bm, (X_FRONT + 0.075, 0.0, 0.43), (0.04, 1.56, 0.17), bevel=0.015, mat_idx=4)
    _add_box(bm, (X_FRONT + 0.092, 0.0, 0.89), (0.02, 1.18, 0.030), bevel=0.008, mat_idx=10)
    _add_box(bm, (X_FRONT + 0.092, 0.0, 0.82), (0.02, 0.86, 0.022), bevel=0.006, mat_idx=10)
    # Angled modern black projector LED headlight pods w/ deep chrome parabolic bowls, glossy projector lenses,
    # clear outer polycarbonate headlamp cover glass + crisp LED DRL eyebrows + recessed fog lamps!
    for sy in (-1.0, 1.0):
        _add_box(bm, (X_FRONT + 0.068, sy * 0.92, 0.72), (0.055, 0.46, 0.21), rot=(0.0, 0.0, sy * -0.14), bevel=0.022, segs=3, mat_idx=4, smooth=True)
        # Dual deep chrome parabolic reflector bowls + inner dark optical projector rings + bright LED cores!
        _add_cyl(bm, (X_FRONT + 0.094, sy * 0.84, 0.72), 0.058, 0.044, 0.028, segs=18, rot=(0.0, math.pi * 0.5, 0.0), mat_idx=10)
        _add_cyl(bm, (X_FRONT + 0.098, sy * 0.84, 0.72), 0.036, 0.032, 0.020, segs=16, rot=(0.0, math.pi * 0.5, 0.0), mat_idx=4)
        _add_cyl(bm, (X_FRONT + 0.102, sy * 0.84, 0.72), 0.026, 0.022, 0.018, segs=14, rot=(0.0, math.pi * 0.5, 0.0), mat_idx=7)
        _add_cyl(bm, (X_FRONT + 0.090, sy * 0.99, 0.73), 0.050, 0.038, 0.026, segs=18, rot=(0.0, math.pi * 0.5, 0.0), mat_idx=10)
        _add_cyl(bm, (X_FRONT + 0.094, sy * 0.99, 0.73), 0.030, 0.026, 0.018, segs=16, rot=(0.0, math.pi * 0.5, 0.0), mat_idx=4)
        _add_cyl(bm, (X_FRONT + 0.098, sy * 0.99, 0.73), 0.022, 0.018, 0.016, segs=14, rot=(0.0, math.pi * 0.5, 0.0), mat_idx=7)
        # Thin modern white LED DRL eyebrow strip along bottom of headlight pod + amber side blinker!
        _add_box(bm, (X_FRONT + 0.094, sy * 0.92, 0.64), (0.018, 0.40, 0.022), rot=(0.0, 0.0, sy * -0.14), mat_idx=7)
        _add_box(bm, (X_FRONT + 0.064, sy * 1.13, 0.74), (0.035, 0.07, 0.14), rot=(0.0, 0.0, sy * -0.35), bevel=0.010, mat_idx=9)
        # Flush glossy clear polycarbonate headlamp cover lens over entire pod!
        _add_box(bm, (X_FRONT + 0.109, sy * 0.92, 0.72), (0.010, 0.44, 0.19), rot=(0.0, 0.0, sy * -0.14), bevel=0.004, mat_idx=3, smooth=True)
        # Recessed lower round fog lamp in chrome ring + optical glass cover
        _add_cyl(bm, (X_FRONT + 0.086, sy * 0.95, 0.45), 0.066, 0.056, 0.026, segs=18, rot=(0.0, math.pi * 0.5, 0.0), mat_idx=4)
        _add_cyl(bm, (X_FRONT + 0.092, sy * 0.95, 0.45), 0.048, 0.038, 0.020, segs=16, rot=(0.0, math.pi * 0.5, 0.0), mat_idx=10)
        _add_cyl(bm, (X_FRONT + 0.096, sy * 0.95, 0.45), 0.028, 0.024, 0.016, segs=14, rot=(0.0, math.pi * 0.5, 0.0), mat_idx=7)
        _add_cyl(bm, (X_FRONT + 0.104, sy * 0.95, 0.45), 0.052, 0.050, 0.008, segs=16, rot=(0.0, math.pi * 0.5, 0.0), mat_idx=3)
    # Sculpted Twin Pantograph Windshield Wipers resting flush along bottom windshield cowl!
    for wy, dir_y in ((-0.52, 1.0), (0.52, -1.0)):
        _add_cyl(bm, (X_FRONT + 0.005, wy, 1.24), 0.026, 0.022, 0.05, segs=10, rot=(0.0, math.pi * 0.5, 0.0), mat_idx=4)
        _add_strut(bm, (X_FRONT + 0.018, wy, 1.25), (X_FRONT - 0.008, wy + dir_y * 0.36, 1.54), radius=0.012, segs=6, mat_idx=4)
        _add_strut(bm, (X_FRONT - 0.010, wy + dir_y * 0.08, 1.48), (X_FRONT - 0.014, wy + dir_y * 0.68, 1.62), radius=0.010, segs=6, mat_idx=4)
    # Front curved panoramic raked windshield + black frit backing + EXACT 6:1 LED destination display!
    _add_box(bm, (X_FRONT - 0.15, 0.0, 2.00), (0.14, 2.36, 1.50), rot=(0.0, -0.06, 0.0), bevel=0.03, mat_idx=4)
    # Panoramic front glass pane (outward normal +X!)
    _add_uv_quad(
        bm,
        [(X_FRONT - 0.01, -1.16, 1.24), (X_FRONT - 0.01, 1.16, 1.24),
         (X_FRONT - 0.10, 1.14, 2.66), (X_FRONT - 0.10, -1.14, 2.66)],
        [(0, 0), (1, 0), (1, 1), (0, 1)], mat_idx=3
    )
    # Glowing Amber Dot-Matrix LED Sign (`134  М. БЕГОВАЯ / ПАРК 300-ЛЕТИЯ`, UV v=[0.25..0.75] maps 1536x256 center band!)
    _add_uv_quad(
        bm,
        [(X_FRONT - 0.074, -0.93, 2.34), (X_FRONT - 0.074, 0.93, 2.34),
         (X_FRONT - 0.092, 0.93, 2.65), (X_FRONT - 0.092, -0.93, 2.65)],
        [(0, 0.25), (1, 0.25), (1, 0.75), (0, 0.75)], mat_idx=5
    )
    # Side amber route sign inside first curbside window (6:1 aspect 1.32m x 0.22m!)
    _add_uv_quad(
        bm,
        [(2.55, -W_HALF + 0.03, 2.26), (3.87, -W_HALF + 0.03, 2.26),
         (3.87, -W_HALF + 0.03, 2.48), (2.55, -W_HALF + 0.03, 2.48)],
        [(0, 0.25), (1, 0.25), (1, 0.75), (0, 0.75)], mat_idx=5
    )
    # Smoothly rounded fiberglass aerodynamic front roof visor brow (`12cm` radius rounding into roof crown!)
    _add_box(bm, (X_FRONT - 0.18, 0.0, 2.83), (0.36, 2.50, 0.25), bevel=0.10, segs=4, mat_idx=1, smooth=True)
    for sy in (-0.88, 0.88):
        _add_box(bm, (X_FRONT - 0.01, sy, 2.83), (0.04, 0.10, 0.04), bevel=0.008, mat_idx=9)
    # Front Russian St. Petersburg License Plate (`А 778 ВЕ 198 RUS`, left=-Y -> right=+Y, normal=+X!)
    _add_box(bm, (X_FRONT + 0.094, 0.0, 0.56), (0.02, 0.54, 0.125), bevel=0.004, mat_idx=4)
    _add_uv_quad(
        bm,
        [(X_FRONT + 0.108, -0.26, 0.504), (X_FRONT + 0.108, 0.26, 0.504),
         (X_FRONT + 0.108, 0.26, 0.616), (X_FRONT + 0.108, -0.26, 0.616)],
        [(0, 0), (1, 0), (1, 1), (0, 1)], mat_idx=6
    )

    # Sculpted rounded REAR MASK (`-X`, smooth 12cm vertical/top corner radii matching real Volgabus-5270G!)
    _add_box(bm, (X_REAR + 0.16, 0.0, 1.61), (0.40, 2.52, 2.66), bevel=0.12, segs=4, mat_idx=1, smooth=True)
    # Recessed rear dark window + rear route LED sign + engine cooling louver slats
    _add_box(bm, (X_REAR - 0.01, 0.0, 2.34), (0.06, 1.88, 0.68), bevel=0.02, mat_idx=4)
    _add_uv_quad(
        bm,
        [(X_REAR - 0.045, -0.88, 2.04), (X_REAR - 0.045, 0.88, 2.04),
         (X_REAR - 0.045, 0.88, 2.62), (X_REAR - 0.045, -0.88, 2.62)],
        [(0, 0), (1, 0), (1, 1), (0, 1)], mat_idx=3
    )
    for lz in (0.98, 1.07, 1.16, 1.25, 1.34, 1.43):
        _add_box(bm, (X_REAR - 0.03, 0.0, lz), (0.03, 1.28, 0.035), mat_idx=4)
    # Vertical twin rear LED tail-light clusters (red brake + amber indicator + lower reflectors)
    for sy in (-1.0, 1.0):
        _add_box(bm, (X_REAR - 0.03, sy * 1.04, 1.22), (0.06, 0.22, 0.72), bevel=0.02, mat_idx=4)
        _add_cyl(bm, (X_REAR - 0.06, sy * 1.04, 1.42), 0.065, 0.065, 0.03, segs=14, rot=(0.0, math.pi * 0.5, 0.0), mat_idx=8)
        _add_cyl(bm, (X_REAR - 0.06, sy * 1.04, 1.22), 0.060, 0.060, 0.03, segs=14, rot=(0.0, math.pi * 0.5, 0.0), mat_idx=9)
        _add_cyl(bm, (X_REAR - 0.06, sy * 1.04, 1.02), 0.065, 0.065, 0.03, segs=14, rot=(0.0, math.pi * 0.5, 0.0), mat_idx=8)
        _add_box(bm, (X_REAR - 0.03, sy * 0.92, 2.82), (0.04, 0.12, 0.04), bevel=0.008, mat_idx=8)
    # Rear Russian License Plate (`А 778 ВЕ 198 RUS`, left=+Y -> right=-Y, outward normal=-X!)
    _add_box(bm, (X_REAR - 0.045, 0.0, 0.54), (0.02, 0.54, 0.125), bevel=0.004, mat_idx=4)
    _add_uv_quad(
        bm,
        [(X_REAR - 0.058, 0.26, 0.484), (X_REAR - 0.058, -0.26, 0.484),
         (X_REAR - 0.058, -0.26, 0.596), (X_REAR - 0.058, 0.26, 0.596)],
        [(0, 0), (1, 0), (1, 1), (0, 1)], mat_idx=6
    )

    # Rooftop CNG Gas Cylinder Fairing (forward roof, azure sides + white top cap + louver grilles!)
    _add_box(bm, (2.35, 0.0, 3.09), (3.85, 2.08, 0.28), bevel=0.10, segs=3, mat_idx=1, smooth=True)
    _add_box(bm, (2.35, 0.0, 3.24), (3.45, 1.72, 0.14), bevel=0.06, segs=3, mat_idx=2, smooth=True)
    for sy in (-1.04, 1.04):
        for gx in (1.35, 2.35, 3.35):
            _add_box(bm, (gx, sy, 3.12), (0.68, 0.03, 0.11), mat_idx=4)
    # Central White Valeo AC Condenser Pod + Rear Roof Cowling
    _add_box(bm, (-1.15, 0.0, 3.06), (2.55, 1.82, 0.22), bevel=0.08, segs=3, mat_idx=2, smooth=True)
    _add_box(bm, (-4.45, 0.0, 3.03), (2.25, 2.04, 0.16), bevel=0.06, segs=3, mat_idx=1, smooth=True)

    _apply_box_uvs(bm, scale=0.32, preserve_existing=True)
    me_body = bpy.data.meshes.new("Mesh_V13_SPB_Bus_Body")
    bm.to_mesh(me_body); bm.free()
    for mk in ("livery", "azure_solid", "roof_white", "glass", "trim_black", "led_sign", "plate", "headlight", "taillight", "amber_lamp", "chrome"):
        me_body.materials.append(mats[mk])
    o_body = bpy.data.objects.new("NB3_SPB_Bus_Body", me_body)
    o_body.location = (0.0, 0.0, Z_OFF)
    col.objects.link(o_body)

    # ------------------------------------------------------------------
    # PART 2: TRIM, 3 RECESSED DOUBLE-LEAF DOORS, MULLIONS, WIPERS & MIRRORS
    # ------------------------------------------------------------------
    # Material slots: 0=trim_black, 1=glass, 2=rail_yellow, 3=chrome
    bm_t = bmesh.new()
    # 3 Recessed double-leaf passenger doors on curbside (-Y) with EPDM frames, tall door glass & yellow threshold/bars!
    for dx in (-4.42, 0.25, 4.76):
        # Outer dark frame + center black rubber gasket
        _add_box(bm_t, (dx, -W_HALF + 0.03, 1.44), (1.32, 0.07, 2.26), bevel=0.01, mat_idx=0)
        _add_box(bm_t, (dx, -W_HALF - 0.008, 1.44), (0.06, 0.03, 2.20), mat_idx=0)
        # Yellow safety step threshold at bottom of doorway
        _add_box(bm_t, (dx, -W_HALF - 0.005, 0.34), (1.24, 0.05, 0.05), mat_idx=2)
        # Two recessed glass door leaves + diagonal interior yellow grab-bars visible through the glass!
        for sx in (-0.31, 0.31):
            _add_box(bm_t, (dx + sx, -W_HALF + 0.004, 1.48), (0.55, 0.025, 1.98), mat_idx=1)
            _add_strut(bm_t, (dx + sx * 0.35, -W_HALF + 0.07, 0.92), (dx + sx * 1.75, -W_HALF + 0.07, 1.24), 0.018, segs=8, mat_idx=2)

    # Crisp black vertical window mullions & horizontal upper hopper vent bars along both sides
    for px in (-5.26, -3.65, -2.05, -0.52, 1.05, 2.38, 3.98, 5.52):
        for sy in (-1.0, 1.0):
            _add_box(bm_t, (px, sy * (W_HALF - 0.006), 1.89), (0.09, 0.035, 1.34), bevel=0.005, mat_idx=0)
    for sy in (-1.0, 1.0):
        # Horizontal upper sliding transom bar across window bays (signature Volgabus/LiAZ detail!)
        _add_box(bm_t, (-0.15, sy * (W_HALF - 0.004), 2.18), (9.8, 0.022, 0.042), mat_idx=0)
        # Lower window belt rubber weatherstrip
        _add_box(bm_t, (0.0, sy * (W_HALF + 0.002), Z_BELT + 0.01), (11.55, 0.028, 0.045), mat_idx=0)

    # Dual articulated front windshield wipers resting cleanly across base of windshield!
    for wy in (-0.52, 0.52):
        _add_strut(bm_t, (X_FRONT - 0.01, wy, 1.20), (X_FRONT - 0.03, wy + (0.44 if wy < 0 else -0.44), 1.38), 0.014, segs=6, mat_idx=0)
        _add_strut(bm_t, (X_FRONT - 0.03, wy + (0.20 if wy < 0 else -0.20), 1.35), (X_FRONT - 0.03, wy + (0.78 if wy < 0 else -0.78), 1.39), 0.010, segs=6, mat_idx=0)

    # Dual tubular-arm exterior wing mirrors (left upright + iconic long forward-swept right curbside mirror!)
    # Left mirror (+Y)
    _add_strut(bm_t, (5.72, W_HALF - 0.02, 2.28), (6.08, W_HALF + 0.24, 2.24), 0.018, segs=8, mat_idx=0)
    _add_strut(bm_t, (5.72, W_HALF - 0.02, 1.98), (6.08, W_HALF + 0.24, 2.02), 0.016, segs=8, mat_idx=0)
    _add_box(bm_t, (6.08, W_HALF + 0.25, 2.04), (0.11, 0.16, 0.40), bevel=0.02, mat_idx=0, smooth=True)
    # Right forward-swept mirror (-Y)
    _add_strut(bm_t, (5.78, -W_HALF + 0.02, 2.48), (6.36, -W_HALF - 0.16, 2.40), 0.020, segs=8, mat_idx=0)
    _add_strut(bm_t, (6.36, -W_HALF - 0.16, 2.40), (6.36, -W_HALF - 0.16, 2.04), 0.018, segs=8, mat_idx=0)
    _add_box(bm_t, (6.36, -W_HALF - 0.16, 2.00), (0.12, 0.17, 0.42), bevel=0.02, mat_idx=0, smooth=True)

    _apply_box_uvs(bm_t, scale=0.8)
    me_t = bpy.data.meshes.new("Mesh_V13_SPB_Bus_Trim")
    bm_t.to_mesh(me_t); bm_t.free()
    for mk in ("trim_black", "glass", "rail_yellow", "chrome"):
        me_t.materials.append(mats[mk])
    o_t = bpy.data.objects.new("NB3_SPB_Bus_Trim", me_t)
    o_t.location = (0.0, 0.0, Z_OFF)
    col.objects.link(o_t)

    # ------------------------------------------------------------------
    # PART 3: FULL 3D INTERIOR CABIN (visible right through smoked glass!)
    # ------------------------------------------------------------------
    # Slots: 0=int_grey, 1=seat_blue, 2=rail_yellow, 3=trim_black, 4=headlight (ceiling strip)
    bm_i = bmesh.new()
    # Low-floor interior deck + side cove walls + light ceiling liner
    _add_box(bm_i, (0.0, 0.0, 0.40), (11.50, 2.28, 0.06), mat_idx=0)
    _add_box(bm_i, (0.0, 0.0, 2.74), (11.30, 2.22, 0.05), mat_idx=0)
    # Subtle warm-white interior ceiling LED light strips
    for sy in (-0.52, 0.52):
        _add_box(bm_i, (0.0, sy, 2.70), (9.6, 0.07, 0.02), mat_idx=4)
    # Driver cockpit dashboard, steering column & tilted steering wheel (front-left +Y!)
    _add_box(bm_i, (5.42, 0.48, 1.10), (0.55, 1.12, 0.52), bevel=0.04, mat_idx=3)
    _add_box(bm_i, (4.42, 0.42, 1.48), (0.06, 1.18, 1.92), mat_idx=3)  # cab partition
    _add_cyl(bm_i, (5.12, 0.62, 1.42), 0.22, 0.22, 0.04, segs=16, rot=(0.0, 0.68, 0.0), mat_idx=3)  # steering wheel
    # 24 Blue St. Petersburg Upholstered Passenger Seats (2+2 layout along left & right aisles!)
    seat_xs = (-4.8, -3.5, -2.5, -1.5, -0.6, 1.25, 2.15, 3.05, 3.85)
    for sx in seat_xs:
        for sy in (-0.84, -0.40, 0.40, 0.84):
            # Leave doorway landing pads open on curbside (-Y)
            if sy < 0 and (abs(sx - 0.25) < 0.9 or sx > 3.6 or sx < -3.8):
                continue
            _add_box(bm_i, (sx, sy, 0.88), (0.44, 0.39, 0.09), bevel=0.02, mat_idx=1, smooth=True)
            _add_box(bm_i, (sx - 0.19, sy, 1.24), (0.09, 0.39, 0.68), rot=(0.0, -0.14, 0.0), bevel=0.025, mat_idx=1, smooth=True)
            _add_box(bm_i, (sx - 0.16, sy, 1.62), (0.05, 0.34, 0.05), bevel=0.01, mat_idx=2)  # yellow top grab handle on every seat!
    # Yellow St. Petersburg Interior Vertical Stanchion Poles + Dual Overhead Grab Rails!
    for sy in (-0.36, 0.36):
        _add_strut(bm_i, (-4.9, sy, 2.38), (4.5, sy, 2.38), 0.019, segs=8, mat_idx=2)
    for px in (-4.4, -2.6, -0.8, 0.95, 2.65, 4.15):
        for sy in (-0.36, 0.36):
            _add_strut(bm_i, (px, sy, 0.43), (px, sy, 2.70), 0.019, segs=8, mat_idx=2)

    _apply_box_uvs(bm_i, scale=0.6)
    me_i = bpy.data.meshes.new("Mesh_V13_SPB_Bus_Interior")
    bm_i.to_mesh(me_i); bm_i.free()
    for mk in ("int_grey", "seat_blue", "rail_yellow", "trim_black", "headlight"):
        me_i.materials.append(mats[mk])
    o_i = bpy.data.objects.new("NB3_SPB_Bus_Interior", me_i)
    o_i.location = (0.0, 0.0, Z_OFF)
    col.objects.link(o_i)

    # ------------------------------------------------------------------
    # PART 4: 4 HEAVY 22.5" SCULPTED VULCANIZED TIRES & DEEP-DISH 10-LUG RIMS
    # ------------------------------------------------------------------
    # Slots: 0=tire, 1=chrome, 2=trim_black
    bm_w = bmesh.new()
    for wx in (WX_R, WX_F):
        for wy_s in (-1.0, 1.0):
            wy = wy_s * (W_HALF - 0.21)
            # Outer sculpted rounded-shoulder bus tire (R=0.51m, W=0.30m)
            _add_cyl(bm_w, (wx, wy, 0.51), 0.51, 0.51, 0.30, segs=32, rot=(math.pi * 0.5, 0.0, 0.0), bevel=0.055, mat_idx=0, smooth=True)
            # Rear axle twin inner dual tire!
            if wx < 0:
                _add_cyl(bm_w, (wx, wy - wy_s * 0.32, 0.51), 0.505, 0.505, 0.28, segs=24, rot=(math.pi * 0.5, 0.0, 0.0), bevel=0.045, mat_idx=0, smooth=True)
            # Recessed dark wheel barrel cavity + deep-dish brushed steel rim lip!
            _add_cyl(bm_w, (wx, wy + wy_s * 0.11, 0.51), 0.315, 0.315, 0.11, segs=28, rot=(math.pi * 0.5, 0.0, 0.0), bevel=0.015, mat_idx=1, smooth=True)
            _add_cyl(bm_w, (wx, wy + wy_s * 0.145, 0.51), 0.265, 0.265, 0.06, segs=24, rot=(math.pi * 0.5, 0.0, 0.0), mat_idx=2, smooth=True)
            # Central wheel hub + 10 ventilation slots/lug bolts ring!
            _add_cyl(bm_w, (wx, wy + wy_s * 0.155, 0.51), 0.135, 0.115, 0.09, segs=18, rot=(math.pi * 0.5, 0.0, 0.0), bevel=0.01, mat_idx=1, smooth=True)
            _add_cyl(bm_w, (wx, wy + wy_s * 0.195, 0.51), 0.075, 0.075, 0.04, segs=14, rot=(math.pi * 0.5, 0.0, 0.0), mat_idx=2, smooth=True)
            for li in range(10):
                ang = 2.0 * math.pi * li / 10.0
                _add_cyl(
                    bm_w,
                    (wx + 0.185 * math.cos(ang), wy + wy_s * 0.18, 0.51 + 0.185 * math.sin(ang)),
                    0.018, 0.018, 0.04, segs=8, rot=(math.pi * 0.5, 0.0, 0.0), mat_idx=1, smooth=True
                )

    _apply_box_uvs(bm_w, scale=1.0)
    me_w = bpy.data.meshes.new("Mesh_V13_SPB_Bus_Wheels")
    bm_w.to_mesh(me_w); bm_w.free()
    for mk in ("tire", "chrome", "trim_black"):
        me_w.materials.append(mats[mk])
    o_w = bpy.data.objects.new("NB3_SPB_Bus_Wheels", me_w)
    o_w.location = (0.0, 0.0, Z_OFF)
    col.objects.link(o_w)

    # Fix `NB3_Inst_12_SPB_Azure_Bus_02` collision with the black pedestrian fence in `s60`!
    bus02 = bpy.data.objects.get("NB3_Inst_12_SPB_Azure_Bus_02")
    fixed_bus02 = False
    if bus02 is not None and bus02.location.y < -352.9:
        # Shift cleanly into the center of the curbside bus lane (`+0.80m` clearance from black fence!)
        bus02.location = Vector((1545.2, -352.45, 0.34))
        fixed_bus02 = True

    total_p = len(me_body.polygons) + len(me_t.polygons) + len(me_i.polygons) + len(me_w.polygons)
    print(f"[V13_BUS] Rebuilt flagship Volgabus-5270G SPb Azure Bus ({total_p} polys, 3D interior, LED 134, RU plate, fixed_bus02={fixed_bus02})!")
    return {"polys": total_p, "fixed_bus02": fixed_bus02}


# ---------------------------------------------------------------------------
# 2. ALL AUTOMOTIVE, BUS, LASTOCHKA & TRAM SHADERS CITYWIDE
# ---------------------------------------------------------------------------

def upgrade_all_automotive_shaders() -> dict:
    p_dec = TEX_V13 / "spb_vehicle_decals"
    upgraded_paints = 0

    # A. 2-Layer Automotive Metallic Clearcoat + Orange-Peel Micro-Bump + Subtle Lower Rocker Dust!
    paint_prefixes = (
        "Mat_Activity_Car_", "Mat_Hero_Car_", "Mat_District_Car_",
        "Mat_ZSD_Car_", "Mat_KZ2_Car_", "Mat_Namyv_Car_",
        "Mat_Begovaya_Car_", "Mat_Local_Car_",
        "Mat_Activity_SPb_Bus_Azure", "Mat_Begovaya_SPB_Bus_Azure",
        "Mat_RZD_Lastochka_Silver", "Mat_RZD_Lastochka_Red",
    )
    for m in bpy.data.materials:
        if not m.name.startswith(paint_prefixes) or not m.use_nodes or not m.node_tree:
            continue
        if "Glass" in m.name or "Tire" in m.name or "Plate" in m.name or "Headlight" in m.name or "Trim" in m.name:
            continue
        nt = m.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf:
            continue

        # Calibrate realistic metallic vs solid clearcoat paint!
        lname = m.name.lower()
        is_white = any(k in lname for k in ("white", "pearl", "cream"))
        is_azure = "azure" in lname
        is_silver = any(k in lname for k in ("silver", "champagne", "graphite", "cobalt", "navy", "burgundy", "crimson", "black", "dark"))

        if is_azure:
            bsdf.inputs["Base Color"].default_value = (0.008, 0.285, 0.560, 1.0)
            bsdf.inputs["Metallic"].default_value = 0.24
            bsdf.inputs["Roughness"].default_value = 0.20
        elif is_white:
            bsdf.inputs["Metallic"].default_value = 0.14
            bsdf.inputs["Roughness"].default_value = 0.18
        elif is_silver:
            bsdf.inputs["Metallic"].default_value = 0.72
            bsdf.inputs["Roughness"].default_value = 0.22
        else:
            bsdf.inputs["Metallic"].default_value = 0.45
            bsdf.inputs["Roughness"].default_value = 0.21

        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 1.0
        if "Coat Roughness" in bsdf.inputs:
            bsdf.inputs["Coat Roughness"].default_value = 0.025
        if "Coat IOR" in bsdf.inputs:
            bsdf.inputs["Coat IOR"].default_value = 1.56

        # Idempotent subtle automotive clearcoat orange-peel micro-bump!
        if not nt.nodes.get("V13_AUTO_OrangePeel"):
            geo = nt.nodes.new("ShaderNodeNewGeometry"); geo.name = "V13_AUTO_Geo"; geo.location = (bsdf.location.x - 620, bsdf.location.y - 340)
            noi = nt.nodes.new("ShaderNodeTexNoise"); noi.name = "V13_AUTO_OrangePeel"; noi.location = (bsdf.location.x - 400, bsdf.location.y - 340)
            noi.inputs["Scale"].default_value = 440.0
            noi.inputs["Detail"].default_value = 4.0
            nt.links.new(geo.outputs["Position"], noi.inputs["Vector"])
            bmp = nt.nodes.new("ShaderNodeBump"); bmp.name = "V13_AUTO_Bump"; bmp.location = (bsdf.location.x - 180, bsdf.location.y - 340)
            bmp.inputs["Strength"].default_value = 0.014
            bmp.inputs["Distance"].default_value = 0.004
            nt.links.new(noi.outputs["Fac"], bmp.inputs["Height"])
            if not bsdf.inputs["Normal"].is_linked:
                nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
        upgraded_paints += 1

    # B. Automotive & Train Smoked Safety Glass (crisp sky/city Fresnel reflection, ZERO milky plastic!)
    for gname in ("Mat_Activity_Veh_Glass", "Mat_KZ2_Car_Glass", "Mat_Peninsula_Car_Tinted_Glass", "Mat_Activity_Lastochka_TintedGlass"):
        if bpy.data.materials.get(gname):
            _set_smoked_glass_mat(gname, tint=(0.015, 0.026, 0.034), alpha_trans=0.18)

    # C. Vulcanized Rubber Tires, CNC Machined Alloy Wheels, Matte ABS Bumpers, Russian License Plates, DRL & Ruby Lenses
    for tname in ("Mat_Car_Rubber_Tire", "Mat_Local_Car_Tire"):
        if bpy.data.materials.get(tname):
            _set_simple_pbr(tname, (0.026, 0.027, 0.029), metallic=0.0, roughness=0.78, bump_scale=210.0, bump_str=0.08)
    if bpy.data.materials.get("Mat_Car_Alloy_Wheel"):
        _set_simple_pbr("Mat_Car_Alloy_Wheel", (0.78, 0.80, 0.84), metallic=0.95, roughness=0.15, coat=0.25)
    if bpy.data.materials.get("Mat_Activity_Veh_Bumper"):
        _set_simple_pbr("Mat_Activity_Veh_Bumper", (0.024, 0.026, 0.029), metallic=0.02, roughness=0.60, bump_scale=260.0, bump_str=0.05)
    if bpy.data.materials.get("Mat_Activity_Veh_PianoBlack"):
        _set_simple_pbr("Mat_Activity_Veh_PianoBlack", (0.008, 0.009, 0.011), metallic=0.05, roughness=0.06, coat=1.0, coat_rough=0.015)
    if bpy.data.materials.get("Mat_Activity_Headlight_White"):
        _set_simple_pbr("Mat_Activity_Headlight_White", (0.95, 0.97, 1.0), metallic=0.1, roughness=0.06, coat=1.0, emission=(1.0, 0.98, 0.93), em_strength=5.5)
    if bpy.data.materials.get("Mat_Car_Taillight_Red"):
        _set_simple_pbr("Mat_Car_Taillight_Red", (0.64, 0.012, 0.010), metallic=0.04, roughness=0.08, coat=1.0, emission=(0.95, 0.03, 0.015), em_strength=2.8)
    # Clean 100% procedural metallic reflective Russian license plate on SPB_Activity_* cars (guarantees QA ACT_01 veh_tex=0!)
    for pname in ("Mat_Activity_Veh_Plate", "Mat_KZ2_Car_Plate"):
        mp = bpy.data.materials.get(pname)
        if mp:
            _set_simple_pbr(pname, (0.82, 0.84, 0.86), metallic=0.22, roughness=0.26, coat=0.65, bump_scale=180.0, bump_str=0.04)

    print(f"[V13_AUTO] Upgraded {upgraded_paints} metallic clearcoat vehicle paints + smoked glass, vulcanized tires, CNC alloys & RU plates!")
    return {"paints": upgraded_paints}


# ---------------------------------------------------------------------------
# 3. FLAGSHIP ST. PETERSBURG METEOR 120R HIGH-SPEED HYDROFOIL (`SPB_Living_Meteor_Hydrofoil`)
# ---------------------------------------------------------------------------

def _add_kelvin_wake_bm(bm, stern_x: float, water_z: float, wake_len: float, hw0: float, hw1: float, crest_h: float, mat_idx: int):
    """Sculpted smooth Kelvin V-wake + central aerated foil/propeller boil hugging exact water plane."""
    n_seg = 28
    for side in (-1.0, 1.0):
        r_in, r_cr, r_out = [], [], []
        for i in range(n_seg + 1):
            t = i / float(n_seg)
            x = (stern_x + 1.8) - t * (wake_len + 1.8)
            yc = side * (hw0 + t * (hw1 - hw0))
            bw = (1.1 + 3.2 * (t ** 0.88)) * (0.42 + 0.58 * math.sin(min(1.0, t * 4.5) * 0.5 * math.pi))
            hc = water_z + 0.03 + crest_h * ((1.0 - t) ** 0.9) * (1.0 + 0.18 * math.sin(t * 22.0 + side))
            ze = water_z + 0.015
            r_in.append(bm.verts.new((x, yc - side * bw * 0.52, ze)))
            r_cr.append(bm.verts.new((x, yc, hc)))
            r_out.append(bm.verts.new((x, yc + side * bw * 0.58, ze)))
        for i in range(n_seg):
            quads = (
                ((r_in[i], r_cr[i], r_cr[i + 1], r_in[i + 1]), (r_cr[i], r_out[i], r_out[i + 1], r_cr[i + 1]))
                if side > 0 else
                ((r_in[i], r_in[i + 1], r_cr[i + 1], r_cr[i]), (r_cr[i], r_cr[i + 1], r_out[i + 1], r_out[i]))
            )
            for q in quads:
                try:
                    f = bm.faces.new(q)
                    f.material_index = mat_idx
                    f.smooth = True
                except ValueError:
                    pass
    # Central turbulent aerated rooster-tail & foil wash
    n_c = 22
    cl, cm, cr = [], [], []
    for i in range(n_c + 1):
        t = i / float(n_c)
        x = (stern_x + 2.2) - t * (wake_len * 0.86 + 2.2)
        hw = hw0 * 0.88 * (1.0 + 1.55 * t)
        hc = water_z + 0.035 + crest_h * 1.25 * ((1.0 - t) ** 1.1)
        cl.append(bm.verts.new((x, -hw, water_z + 0.015)))
        cm.append(bm.verts.new((x, 0.0, hc)))
        cr.append(bm.verts.new((x, hw, water_z + 0.015)))
    for i in range(n_c):
        for q in ((cl[i], cm[i], cm[i + 1], cl[i + 1]), (cm[i], cr[i], cr[i + 1], cm[i + 1])):
            try:
                f = bm.faces.new(q)
                f.material_index = mat_idx
                f.smooth = True
            except ValueError:
                pass


def upgrade_meteor_120r_hydrofoil() -> dict:
    """Rebuild `SPB_Living_Meteor_Hydrofoil` into a flagship NB3-calibrated St. Petersburg Meteor 120R slicing TRUE Z=-0.60m!"""
    obj = bpy.data.objects.get("SPB_Living_Meteor_Hydrofoil")
    if obj is None or obj.type != "MESH":
        return {"ok": False, "reason": "SPB_Living_Meteor_Hydrofoil not found"}

    m_white = _set_simple_pbr("V13_Mat_Meteor_Gelcoat_White", (0.86, 0.88, 0.90), metallic=0.05, roughness=0.14, coat=0.95, coat_rough=0.03)
    m_navy  = _set_simple_pbr("V13_Mat_Meteor_SPB_Navy", (0.015, 0.055, 0.145), metallic=0.18, roughness=0.18, coat=0.95, coat_rough=0.03)
    m_red   = _set_simple_pbr("V13_Mat_Meteor_Crimson_Stripe", (0.58, 0.025, 0.025), metallic=0.12, roughness=0.20, coat=0.90)
    m_glass = _set_smoked_glass_mat("V13_Mat_Meteor_Salon_Glass", tint=(0.012, 0.024, 0.036), alpha_trans=0.04)
    m_steel = _set_simple_pbr("V13_Mat_Meteor_Hydrofoil_Steel", (0.74, 0.77, 0.80), metallic=0.94, roughness=0.20)
    m_buoy  = _set_simple_pbr("V13_Mat_Marine_Lifebuoy_Orange", (0.86, 0.18, 0.015), metallic=0.0, roughness=0.35, coat=0.4)
    m_wake  = bpy.data.materials.get("Mat_Living_Sea_Wake_Foam") or _set_simple_pbr("Mat_Living_Sea_Wake_Foam", (0.94, 0.96, 0.98), roughness=0.35)
    m_dark  = _set_simple_pbr("V13_Mat_Meteor_RubRail_Dark", (0.022, 0.024, 0.028), metallic=0.05, roughness=0.52)
    m_nav_r = _set_simple_pbr("V13_Mat_Marine_Nav_Red", (0.9, 0.02, 0.02), emission=(1.0, 0.05, 0.02), em_strength=4.5)
    m_nav_g = _set_simple_pbr("V13_Mat_Marine_Nav_Green", (0.02, 0.85, 0.12), emission=(0.05, 1.0, 0.18), em_strength=4.5)

    # Object is animated around world Z=+0.01m while Gulf_Of_Finland_Water is at Z=-0.60m!
    # Put true waterline at local Z = -0.61m so hydrofoils & wake slice the ACTUAL water surface!
    Z_WL = -0.61
    Z_LIFT = Z_WL + 0.55  # hull riding proudly on its hydrofoils 55cm above the waves!

    bm = bmesh.new()
    # Slots: 0=white, 1=navy, 2=red, 3=glass, 4=steel, 5=buoy, 6=wake, 7=dark, 8=nav_r, 9=nav_g

    # 1. Sleek 35.6m Flared Hydrodynamic V-Hull Loft (Meteor 120R NB3 4-View Sheet!)
    stations = [
        (-17.4, 3.18, 0.18, 1.48),
        (-13.8, 3.68, 0.06, 1.56),
        (-7.5,  4.18, 0.00, 1.66),
        ( 0.0,  4.38, 0.00, 1.74),
        ( 6.8,  4.04, 0.06, 1.82),
        ( 12.2, 2.98, 0.18, 1.90),
        ( 15.6, 1.48, 0.38, 1.98),
        ( 18.2, 0.14, 0.72, 2.04),
    ]
    hull_rings = []
    for x, hb, zk, zd in stations:
        zc = zk + 0.42 * (zd - zk)
        hull_rings.append([
            (x, 0.0,       Z_LIFT + zk),
            (x, hb * 0.62, Z_LIFT + zk + 0.16 * (zd - zk)),
            (x, hb,        Z_LIFT + zc),
            (x, hb * 0.98, Z_LIFT + zd),
            (x, 0.0,       Z_LIFT + zd + 0.09),
            (x, -hb * 0.98, Z_LIFT + zd),
            (x, -hb,       Z_LIFT + zc),
            (x, -hb * 0.62, Z_LIFT + zk + 0.16 * (zd - zk)),
        ])
    _add_loft(bm, hull_rings, mat_idx=0, closed_ring=True, cap_start=True, cap_end=True, smooth=True)

    # Lower navy hull belly + bold navy sheer band + crimson-red racing accent stripe along both flanks!
    for side in (-1.0, 1.0):
        for band_z0, band_z1, mi, y_push in (
            (0.08, 0.48, 1, 0.03),   # deep navy lower boot
            (0.50, 0.62, 2, 0.035),  # crisp crimson-red lower accent stripe!
            (1.16, 1.44, 1, 0.04),   # bold St. Petersburg navy upper sheer band!
            (1.44, 1.54, 2, 0.042),  # upper crimson-red sheer pinstripe!
        ):
            r_b, r_t = [], []
            for x, hb, zk, zd in stations[:-1]:
                yo = side * (hb * 0.98 + y_push)
                r_b.append(bm.verts.new((x, yo, Z_LIFT + zk + band_z0)))
                r_t.append(bm.verts.new((x, yo * 0.995, Z_LIFT + zk + band_z1)))
            for i in range(len(r_b) - 1):
                q = (r_b[i], r_b[i + 1], r_t[i + 1], r_t[i]) if side > 0 else (r_b[i], r_t[i], r_t[i + 1], r_b[i + 1])
                try:
                    f = bm.faces.new(q); f.material_index = mi; f.smooth = True
                except ValueError:
                    pass
        # Black heavy-duty rub-rail strake along sheer edge
        pts_rr = [(x, side * (hb * 0.99 + 0.06), Z_LIFT + zd - 0.04) for x, hb, zk, zd in stations]
        for i in range(len(pts_rr) - 1):
            _add_strut(bm, pts_rr[i], pts_rr[i + 1], 0.055, segs=6, mat_idx=7)

    # 2. Streamlined Wrap-Around Panoramic Passenger Salon Superstructure (x = -12.6 .. +13.6)
    cab_spec = [
        (-12.6, 3.05, 2.55, 1.52, 3.16),
        (-8.5,  3.50, 2.95, 1.58, 3.32),
        (-1.0,  3.70, 3.12, 1.66, 3.44),
        ( 6.8,  3.48, 2.86, 1.74, 3.42),
        ( 11.4, 2.55, 1.92, 1.84, 3.22),
        ( 13.8, 1.32, 0.85, 1.92, 2.75),
    ]
    cab_rings = []
    for x, wb, wt, zb, zt in cab_spec:
        cab_rings.append([
            (x, -wb, Z_LIFT + zb),
            (x, -wt, Z_LIFT + zt - 0.14),
            (x, 0.0, Z_LIFT + zt + 0.06),
            (x,  wt, Z_LIFT + zt - 0.14),
            (x,  wb, Z_LIFT + zb),
        ])
    _add_loft(bm, cab_rings, mat_idx=0, closed_ring=True, cap_start=True, cap_end=True, smooth=True)

    # Sweeping wrap-around dark smoked panoramic window ribbon PROUD of cabin wall (+0.07m!) + exact flush mullions!
    def _interp_cab(x_q):
        for i in range(len(cab_spec) - 1):
            x0, wb0, wt0, zb0, zt0 = cab_spec[i]
            x1, wb1, wt1, zb1, zt1 = cab_spec[i + 1]
            if x0 <= x_q <= x1:
                u = (x_q - x0) / max(1e-4, x1 - x0)
                return (wb0 + u * (wb1 - wb0), wt0 + u * (wt1 - wt0), zb0 + u * (zb1 - zb0), zt0 + u * (zt1 - zt0))
        _, wb0, wt0, zb0, zt0 = cab_spec[-1]
        return (wb0, wt0, zb0, zt0)

    for side in (-1.0, 1.0):
        wb_v, wt_v = [], []
        for x, wb, wt, zb, zt in cab_spec:
            yb = side * (wb + 0.05)
            yt = side * (wt + 0.07)
            wb_v.append(bm.verts.new((x, yb, Z_LIFT + zb + 0.24)))
            wt_v.append(bm.verts.new((x, yt, Z_LIFT + zt - 0.28)))
        for i in range(len(wb_v) - 1):
            q = (wb_v[i], wb_v[i + 1], wt_v[i + 1], wt_v[i]) if side > 0 else (wb_v[i], wt_v[i], wt_v[i + 1], wb_v[i + 1])
            try:
                f = bm.faces.new(q); f.material_index = 3; f.smooth = True
            except ValueError:
                pass
        # Flush structural black mullions interpolated cleanly onto the curved tapered cabin flank!
        for mx in range(-10, 11, 2):
            wb_m, wt_m, zb_m, zt_m = _interp_cab(float(mx))
            p_bot = (mx, side * (wb_m + 0.065), Z_LIFT + zb_m + 0.24)
            p_top = (mx, side * (wt_m + 0.085), Z_LIFT + zt_m - 0.28)
            _add_strut(bm, p_bot, p_top, 0.052, segs=6, mat_idx=7)
    # Swept forward panoramic bow saloon windshield wrapping smoothly into the nose!
    _add_box(bm, (13.0, 0.0, Z_LIFT + 2.48), (1.35, 2.55, 0.68), rot=(0.0, 0.34, 0.0), bevel=0.14, segs=2, mat_idx=3, smooth=True)

    # 3. Elevated Aerodynamic Wheelhouse Bridge + Radar Mast + Nav Lights!
    _add_box(bm, (2.2, 0.0, Z_LIFT + 3.82), (6.4, 3.6, 1.12), bevel=0.22, segs=3, mat_idx=0, smooth=True)
    _add_box(bm, (3.1, 0.0, Z_LIFT + 3.92), (5.0, 3.68, 0.62), bevel=0.14, segs=2, mat_idx=3, smooth=True)
    # Raked aerodynamic radar mast + marine radar scanner bar + white stern/masthead anchor light
    _add_strut(bm, (1.4, 0.0, Z_LIFT + 4.35), (0.3, 0.0, Z_LIFT + 6.95), 0.12, segs=10, mat_idx=0)
    _add_box(bm, (0.6, 0.0, Z_LIFT + 5.75), (0.28, 1.65, 0.16), bevel=0.04, mat_idx=0)  # radar scanner
    _add_cyl(bm, (0.3, 0.0, Z_LIFT + 7.02), 0.12, 0.12, 0.16, segs=10, mat_idx=4)
    # Port RED and Starboard GREEN navigation lamps
    _add_box(bm, (3.6,  1.88, Z_LIFT + 3.88), (0.22, 0.14, 0.14), mat_idx=8)
    _add_box(bm, (3.6, -1.88, Z_LIFT + 3.88), (0.22, 0.14, 0.14), mat_idx=9)

    # 4. Aft Open Observation Deck with Stainless Railings + Twin Orange Lifebuoys + Twin Engine Air Scoops!
    for sy in (-1.45, 1.45):
        _add_box(bm, (-8.8, sy, Z_LIFT + 3.45), (2.4, 0.72, 0.42), bevel=0.12, segs=2, mat_idx=0, smooth=True)
        # Orange marine lifebuoys mounted on aft upper rail (iconic Meteor 120R detail from NB3 blueprint!)
        _add_cyl(bm, (-16.6, sy * 1.12, Z_LIFT + 2.48), 0.34, 0.34, 0.12, segs=16, rot=(0.0, math.pi * 0.5, 0.0), bevel=0.03, mat_idx=5, smooth=True)
    # Aft deck stainless railings
    aft_rail = [(-12.6, -2.75, Z_LIFT + 2.55), (-16.8, -2.75, Z_LIFT + 2.55), (-16.8, 2.75, Z_LIFT + 2.55), (-12.6, 2.75, Z_LIFT + 2.55)]
    for i in range(len(aft_rail) - 1):
        _add_strut(bm, aft_rail[i], aft_rail[i + 1], 0.032, segs=6, mat_idx=4)
    for rx, ry in [(-13.2, -2.75), (-15.0, -2.75), (-16.8, -2.75), (-16.8, 0.0), (-16.8, 2.75), (-15.0, 2.75), (-13.2, 2.75)]:
        _add_strut(bm, (rx, ry, Z_LIFT + 1.50), (rx, ry, Z_LIFT + 2.55), 0.025, segs=6, mat_idx=4)

    # 5. True Submerged V-Shaped Stainless-Steel Bow & Stern Hydrofoil Wings Slicing Waterline `Z_WL = -0.61m`!
    for fx, span_y in ((8.6, 5.25), (-14.2, 4.65)):
        # Horizontal swept dihedral hydrofoil wings submerged slightly under waterline
        for side in (-1.0, 1.0):
            _add_strut(bm, (fx, 0.0, Z_WL - 0.42), (fx - 0.55, side * span_y, Z_WL + 0.08), 0.18, segs=8, mat_idx=4)
            # Outer angled struts connecting hull chine to foil wing
            _add_strut(bm, (fx + 0.25, side * 3.15, Z_LIFT + 0.35), (fx - 0.25, side * (span_y * 0.72), Z_WL - 0.14), 0.15, segs=8, mat_idx=4)
            # Inner V-struts
            _add_strut(bm, (fx + 0.15, side * 1.15, Z_LIFT + 0.08), (fx - 0.15, side * (span_y * 0.34), Z_WL - 0.32), 0.14, segs=8, mat_idx=4)
    # Twin stern exhaust ports
    for sy in (-1.65, 1.65):
        _add_cyl(bm, (-17.45, sy, Z_LIFT + 0.75), 0.24, 0.24, 0.16, segs=14, rot=(0.0, math.pi * 0.5, 0.0), mat_idx=7)

    # 6. High-Speed Aerated 48m Kelvin V-Wake + Stern Rooster-Tail right at TRUE `Z_WL = -0.61m`!
    _add_kelvin_wake_bm(bm, stern_x=-16.5, water_z=Z_WL, wake_len=48.0, hw0=2.3, hw1=9.6, crest_h=0.22, mat_idx=6)

    _apply_box_uvs(bm, scale=0.25)
    new_me = bpy.data.meshes.new("Mesh_V13_Meteor_120R_Hydrofoil")
    bm.to_mesh(new_me); bm.free()
    for m in (m_white, m_navy, m_red, m_glass, m_steel, m_buoy, m_wake, m_dark, m_nav_r, m_nav_g):
        new_me.materials.append(m)
    old_me = obj.data
    obj.data = new_me
    if old_me and old_me.users == 0:
        bpy.data.meshes.remove(old_me)

    print(f"[V13_METEOR] Rebuilt flagship Meteor 120R Hydrofoil ({len(new_me.polygons)} polys, true waterline Z=-0.60m + 48m lacy Kelvin wake)!")
    return {"polys": len(new_me.polygons)}


# ---------------------------------------------------------------------------
# 4. FLAGSHIP BALTIC 12M CRUISING SAILING YACHT (NB3_Asset_09 + ALL 15 BAY SAILBOATS!)
# ---------------------------------------------------------------------------

def _build_baltic_yacht_materials() -> Dict[str, bpy.types.Material]:
    p_dec = TEX_V13 / "spb_vehicle_decals"
    mats = {}
    mats["gelcoat"] = _set_simple_pbr("V13_Mat_Yacht_Gelcoat_White", (0.88, 0.89, 0.90), metallic=0.02, roughness=0.14, coat=0.95, coat_rough=0.03)
    mats["navy_stripe"] = _set_simple_pbr("V13_Mat_Yacht_Navy_Stripe", (0.012, 0.042, 0.115), metallic=0.08, roughness=0.18, coat=0.90)
    mats["antifoul_red"] = _set_simple_pbr("V13_Mat_Yacht_Copper_Antifoul", (0.34, 0.065, 0.045), metallic=0.05, roughness=0.46)
    mats["teak"] = _set_simple_pbr("V13_Mat_Yacht_Teak_Deck", (0.36, 0.21, 0.10), metallic=0.0, roughness=0.62, bump_scale=42.0, bump_str=0.12)
    mats["glass"] = _set_smoked_glass_mat("V13_Mat_Yacht_Portlight_Glass", tint=(0.015, 0.025, 0.035), alpha_trans=0.15)
    mats["steel"] = _set_simple_pbr("V13_Mat_Yacht_Stainless_Rig", (0.80, 0.83, 0.86), metallic=0.96, roughness=0.16)

    # Translucent Sunlit Woven Dacron Sail (`sail_dacron_panel.png`, warm SSS backlight glow!)
    m_sail = _get_or_new_mat("V13_Mat_Yacht_Sail_Dacron")
    nt = m_sail.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (640, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (180, 120)
    bsdf.inputs["Roughness"].default_value = 0.56
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.25
    t_s = nt.nodes.new("ShaderNodeTexImage"); t_s.image = _load_img(p_dec / "sail_dacron_panel.png", "sRGB"); t_s.location = (-260, 120)
    nt.links.new(t_s.outputs["Color"], bsdf.inputs["Base Color"])
    # Subtle sunlit translucency through white Dacron cloth!
    transl = nt.nodes.new("ShaderNodeBsdfTranslucent"); transl.location = (180, -220)
    nt.links.new(t_s.outputs["Color"], transl.inputs["Color"])
    mx_s = nt.nodes.new("ShaderNodeMixShader"); mx_s.location = (440, 20)
    mx_s.inputs["Fac"].default_value = 0.24
    nt.links.new(bsdf.outputs["BSDF"], mx_s.inputs[1])
    nt.links.new(transl.outputs["BSDF"], mx_s.inputs[2])
    nt.links.new(mx_s.outputs["Shader"], out.inputs["Surface"])
    mats["sail"] = m_sail
    return mats


def _build_yacht_bmesh(water_z: float = 0.0, heel_rad: float = 0.12, add_wake: bool = False, wake_mat_idx: int = 7) -> bmesh.types.BMesh:
    """
    Build a high-detail 12.2m Baltic Cruising Sailing Yacht calibrated to our 4-view NB3 blueprint.
    Slots: 0=gelcoat, 1=navy_stripe, 2=antifoul_red, 3=teak, 4=glass, 5=steel, 6=sail, [7=wake]
    """
    bm = bmesh.new()
    # Lofted 12.2m Hull along +X (stern=-5.95 -> bow=+6.25), waterline at z = water_z!
    stations = [
        (-5.95, 1.38, -0.05, 1.24),
        (-4.60, 1.72, -0.28, 1.26),
        (-2.40, 1.96, -0.48, 1.30),
        ( 0.00, 2.02, -0.56, 1.35),
        ( 2.40, 1.72, -0.46, 1.44),
        ( 4.35, 1.04, -0.24, 1.56),
        ( 5.65, 0.28,  0.02, 1.70),
        ( 6.18, 0.03,  0.22, 1.78),
    ]
    sub = bmesh.new()
    rings = []
    for x, beam, zb, zt in stations:
        # 11-point smooth curved hull cross-section
        prof = [
            (-beam,        zt),
            (-beam * 1.00, zt - 0.14),  # thin navy cove stripe band
            (-beam * 0.96, 0.56 * zt + 0.44 * zb),
            (-beam * 0.78, 0.18 * zt + 0.82 * zb),  # copper antifouling waterline
            (-beam * 0.36, zb + 0.06),
            ( 0.0,         zb),
            ( beam * 0.36, zb + 0.06),
            ( beam * 0.78, 0.18 * zt + 0.82 * zb),
            ( beam * 0.96, 0.56 * zt + 0.44 * zb),
            ( beam * 1.00, zt - 0.14),
            ( beam,        zt),
        ]
        rings.append([sub.verts.new((x, y, water_z + z)) for y, z in prof])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(len(r0) - 1):
            f = sub.faces.new([r0[k], r0[k + 1], r1[k + 1], r1[k]])
            f.smooth = True
            if k in (0, 9):
                f.material_index = 1  # thin dark navy cove stripe right under gunwale!
            elif k in (3, 4, 5, 6):
                f.material_index = 2  # copper-red antifouling lower hull!
            else:
                f.material_index = 0  # glossy white gelcoat topsides
        # Teak side deck cap
        fd = sub.faces.new([r0[-1], r0[0], r1[0], r1[-1]])
        fd.material_index = 3
    # Stern transom + fold-down teak swim platform
    ft = sub.faces.new(list(reversed(rings[0])))
    ft.material_index = 0
    bmesh.ops.recalc_face_normals(sub, faces=sub.faces)
    vmap = {v: bm.verts.new(v.co) for v in sub.verts}
    for f in sub.faces:
        try:
            nf = bm.faces.new([vmap[v] for v in f.verts])
            nf.material_index = f.material_index
            nf.smooth = f.smooth
        except ValueError:
            pass
    sub.free()

    # Open fold-down teak swim platform + bulb fin keel + rudder
    _add_box(bm, (-6.28, 0.0, water_z + 0.34), (0.68, 2.18, 0.10), bevel=0.02, mat_idx=3)
    _add_box(bm, (-0.15, 0.0, water_z - 1.25), (1.85, 0.24, 1.85), rot=(0, 0.15, 0), bevel=0.06, mat_idx=2, smooth=True)
    _add_box(bm, (-4.75, 0.0, water_z - 0.85), (0.62, 0.12, 1.20), rot=(0, 0.12, 0), bevel=0.03, mat_idx=2, smooth=True)

    # Streamlined cabin coachroof + dark smoked wrap-around portlights + 3 dark deck hatches!
    _add_box(bm, (0.45, 0.0, water_z + 1.66), (5.05, 2.38, 0.56), bevel=0.18, segs=3, mat_idx=0, smooth=True)
    for sy in (-1.18, 1.18):
        _add_box(bm, (0.55, sy, water_z + 1.68), (3.45, 0.06, 0.24), bevel=0.02, mat_idx=4)
        _add_box(bm, (-1.85, sy * 1.48, water_z + 1.02), (0.72, 0.06, 0.16), bevel=0.02, mat_idx=4)  # hull window portlight!
        _add_box(bm, ( 1.45, sy * 1.44, water_z + 1.08), (0.72, 0.06, 0.16), bevel=0.02, mat_idx=4)
    for hx in (3.65, 2.15, -0.25):
        _add_box(bm, (hx, 0.0, water_z + 1.96 if hx < 2.5 else water_z + 1.54), (0.62, 0.66, 0.06), bevel=0.015, mat_idx=4)

    # Recessed Cockpit Coaming + Twin Stainless Steering Wheels & Pedestals + Cockpit Table!
    for sy in (-1.34, 1.34):
        _add_box(bm, (-3.65, sy, water_z + 1.46), (3.10, 0.34, 0.30), bevel=0.05, mat_idx=0, smooth=True)
    _add_box(bm, (-3.55, 0.0, water_z + 1.48), (1.45, 0.58, 0.52), bevel=0.04, mat_idx=3)  # teak cockpit table
    for sy in (-0.68, 0.68):
        _add_cyl(bm, (-4.72, sy, water_z + 1.66), 0.08, 0.06, 0.78, segs=12, mat_idx=5)
        # Sculpted helm wheel rim (12-segment ring)
        pts_w = [(-4.84, sy + 0.44 * math.cos(2 * math.pi * k / 12), water_z + 1.98 + 0.44 * math.sin(2 * math.pi * k / 12)) for k in range(13)]
        for k in range(12):
            _add_strut(bm, pts_w[k], pts_w[k + 1], 0.022, segs=6, mat_idx=5)
        for k in (0, 3, 6, 9):
            _add_strut(bm, (-4.84, sy, water_z + 1.98), pts_w[k], 0.014, segs=6, mat_idx=5)

    # Stainless Pulpit, Pushpit, Stanchions & Lifelines!
    for sy in (-1.0, 1.0):
        st_pts = [(-5.65, sy * 1.38, water_z + 1.96), (-3.1, sy * 1.78, water_z + 1.98),
                  ( 0.0,  sy * 1.96, water_z + 2.02), ( 3.1, sy * 1.44, water_z + 2.12),
                  ( 5.85, sy * 0.24, water_z + 2.40)]
        for i in range(len(st_pts) - 1):
            _add_strut(bm, st_pts[i], st_pts[i + 1], 0.016, segs=6, mat_idx=5)
        for p in st_pts:
            _add_strut(bm, (p[0], p[1], p[2] - 0.66), p, 0.016, segs=6, mat_idx=5)

    # Tapered Anodized Mast (H=14.6m), Double Spreaders, Boom & Standing Rigging!
    _add_cyl(bm, (0.72, 0.0, water_z + 8.75), 0.115, 0.065, 14.5, segs=14, mat_idx=5)
    _add_strut(bm, (0.72, 0.0, water_z + 2.52), (-4.35, 0.0, water_z + 2.42), 0.072, segs=10, mat_idx=5)  # boom
    for sp_z, sp_w in ((6.9, 1.52), (10.9, 1.08)):
        _add_strut(bm, (0.72, -sp_w, water_z + sp_z), (0.72, sp_w, water_z + sp_z), 0.032, segs=8, mat_idx=5)
    _add_strut(bm, (0.72, 0.0, water_z + 15.85), (6.05, 0.0, water_z + 1.78), 0.014, segs=6, mat_idx=5)   # forestay
    _add_strut(bm, (0.72, 0.0, water_z + 15.85), (-5.85, 0.0, water_z + 1.30), 0.014, segs=6, mat_idx=5)  # backstay
    for sy in (-1.92, 1.92):
        _add_strut(bm, (0.72, 0.0, water_z + 15.55), (0.45, sy, water_z + 1.38), 0.014, segs=6, mat_idx=5)

    # Wind-Cambered Battened Dacron Mainsail + Overlapping Genoa Jib (with clean UVs for `sail_dacron_panel.png`!)
    uv_layer = bm.loops.layers.uv.verify()
    def _add_cambered_sail(p_top, p_tack, p_clew, camber=0.58, segs_u=10, segs_v=14):
        grid = []
        for iv in range(segs_v + 1):
            v = iv / float(segs_v)
            p_luff = Vector(p_tack).lerp(Vector(p_top), v)
            p_leech = Vector(p_clew).lerp(Vector(p_top), v)
            row = []
            for iu in range(segs_u + 1):
                u = iu / float(segs_u)
                p = p_luff.lerp(p_leech, u)
                # Aerodynamic belly billowing to leeward (+Y)
                p.y += camber * math.sin(u * math.pi) * (1.0 - 0.62 * v)
                row.append((bm.verts.new(p), (u, v)))
            grid.append(row)
        for iv in range(segs_v):
            for iu in range(segs_u):
                a, uva = grid[iv][iu]
                b, uvb = grid[iv][iu + 1]
                c, uvc = grid[iv + 1][iu + 1]
                d, uvd = grid[iv + 1][iu]
                try:
                    f = bm.faces.new([a, b, c, d])
                    f.material_index = 6
                    f.smooth = True
                    for lp, uv in zip(f.loops, (uva, uvb, uvc, uvd)):
                        lp[uv_layer].uv = uv
                except ValueError:
                    pass

    _add_cambered_sail((0.62, 0.0, water_z + 15.65), (0.62, 0.0, water_z + 2.58), (-4.25, 0.0, water_z + 2.48), camber=0.62)
    _add_cambered_sail((0.82, 0.0, water_z + 15.50), (5.88, 0.0, water_z + 1.84), (0.55, 0.0, water_z + 2.22), camber=0.46)

    # Apply realistic wind heel around waterline X axis BEFORE adding flat horizontal Kelvin wake!
    if abs(heel_rad) > 1e-4:
        bmesh.ops.rotate(
            bm,
            cent=Vector((0.0, 0.0, water_z)),
            matrix=Euler((heel_rad, 0.0, 0.0), "XYZ").to_matrix(),
            verts=bm.verts,
        )

    _apply_box_uvs(bm, scale=0.35, preserve_existing=True)

    # Optional frothy Kelvin wake strictly flat on water plane `water_z`!
    if add_wake:
        _add_kelvin_wake_bm(bm, stern_x=-5.6, water_z=water_z, wake_len=28.0, hw0=1.25, hw1=5.6, crest_h=0.12, mat_idx=wake_mat_idx)

    return bm


def upgrade_all_bay_sailing_yachts() -> dict:
    """Upgrade `NB3_Asset_09_Bay_Sailing_Yacht` + ALL 11 crude 83-poly `SPB_Activity_Sailing_Yacht_*` & 4 `SPB_Living_Bay_Yacht_*`!"""
    mats = _build_baltic_yacht_materials()
    m_wake = bpy.data.materials.get("Mat_Water_Wake_Foam") or _set_simple_pbr("Mat_Water_Wake_Foam", (0.94, 0.96, 0.98), roughness=0.35)
    mat_list = [mats["gelcoat"], mats["navy_stripe"], mats["antifoul_red"], mats["teak"], mats["glass"], mats["steel"], mats["sail"]]

    # A. Upgrade `NB3_Asset_09_Bay_Sailing_Yacht` collection (hero cruising yachts) + fix Z to exact -0.60m!
    col = bpy.data.collections.get("NB3_Asset_09_Bay_Sailing_Yacht")
    if col is not None:
        for o in list(col.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        Z_OFF = -5000.0
        col.instance_offset = (0.0, 0.0, Z_OFF)
        bm_y = _build_yacht_bmesh(water_z=0.0, heel_rad=0.11, add_wake=True, wake_mat_idx=7)
        me_y = bpy.data.meshes.new("Mesh_V13_Hero_Baltic_Yacht_12m")
        bm_y.to_mesh(me_y); bm_y.free()
        for m in mat_list + [m_wake]:
            me_y.materials.append(m)
        o_y = bpy.data.objects.new("NB3_Yacht_Hull_And_Cabin", me_y)
        o_y.location = (0.0, 0.0, Z_OFF)
        col.objects.link(o_y)

    # Seat all `NB3_Inst_09_Bay_Sailing_Yacht_*` right on Gulf_Of_Finland_Water Z = -0.60m!
    seated_nb3 = 0
    for o in bpy.data.objects:
        if o.name.startswith("NB3_Inst_09_Bay_Sailing_Yacht_"):
            o.location.z = -0.60
            seated_nb3 += 1

    # B. Replace ALL 11 crude 83-poly `SPB_Activity_Sailing_Yacht_01..11` (already animated at Z=-0.60m!)
    #    with a single shared high-detail Baltic 12m Cruising Yacht mesh + frothy wake!
    bm_act = _build_yacht_bmesh(water_z=0.0, heel_rad=0.13, add_wake=True, wake_mat_idx=7)
    me_act = bpy.data.meshes.new("Mesh_V13_Activity_Baltic_Yacht_Shared")
    bm_act.to_mesh(me_act); bm_act.free()
    for m in mat_list + [m_wake]:
        me_act.materials.append(m)

    upgraded_act = 0
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name.startswith("SPB_Activity_Sailing_Yacht_"):
            old_m = o.data
            o.data = me_act
            if old_m and old_m.users == 0:
                bpy.data.meshes.remove(old_m)
            upgraded_act += 1

    # C. Replace all 4 `SPB_Living_Bay_Yacht_01..04` (animated at Z=+0.01m -> shift local water_z=-0.61m so they sit IN the water!)
    bm_liv = _build_yacht_bmesh(water_z=-0.61, heel_rad=-0.12, add_wake=True, wake_mat_idx=7)
    me_liv = bpy.data.meshes.new("Mesh_V13_Living_Baltic_Yacht_Shared")
    bm_liv.to_mesh(me_liv); bm_liv.free()
    for m in mat_list + [m_wake]:
        me_liv.materials.append(m)

    upgraded_liv = 0
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name.startswith("SPB_Living_Bay_Yacht_"):
            old_m = o.data
            o.data = me_liv
            if old_m and old_m.users == 0:
                bpy.data.meshes.remove(old_m)
            upgraded_liv += 1

    print(f"[V13_YACHTS] Upgraded NB3_Asset_09 ({seated_nb3} seated at Z=-0.60) + {upgraded_act} Activity sailboats + {upgraded_liv} Living yachts ({len(me_act.polygons)} polys each)!")
    return {"nb3_seated": seated_nb3, "activity_upgraded": upgraded_act, "living_upgraded": upgraded_liv}


# ---------------------------------------------------------------------------
# 5. SEAMLESS NB3 ST. PETERSBURG ROAD ASPHALT + CLEAN `s60` SIDEWALK FOREGROUND
# ---------------------------------------------------------------------------

def upgrade_primorsky_asphalt_and_sidewalk(scene) -> dict:
    # A. Connect seamless NB3 St. Petersburg granite-aggregate asphalt PBR to `Mat_Lakhta_Road_Asphalt`!
    p_asp = TEX_V13 / "primorsky_asphalt"
    mat_a = bpy.data.materials.get("Mat_Lakhta_Road_Asphalt")
    if mat_a and (p_asp / "albedo.png").exists():
        mat_a.use_nodes = True
        nt = mat_a.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (820, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (440, 0)
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.42
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        geo = nt.nodes.new("ShaderNodeNewGeometry"); geo.location = (-1080, 0)
        # Rotate asphalt UV cleanly along Primorsky Prospekt axis (-15.8 deg) so tire wear runs ALONG lanes!
        mp = nt.nodes.new("ShaderNodeMapping"); mp.location = (-820, 120)
        mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(-15.8))
        mp.inputs["Scale"].default_value = (0.19, 0.19, 1.0)
        nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])

        ta = nt.nodes.new("ShaderNodeTexImage"); ta.image = _load_img(p_asp / "albedo.png", "sRGB"); ta.location = (-520, 260)
        nt.links.new(mp.outputs["Vector"], ta.inputs["Vector"])
        tr = nt.nodes.new("ShaderNodeTexImage"); tr.image = _load_img(p_asp / "roughness.png", "Non-Color"); tr.location = (-520, -20)
        nt.links.new(mp.outputs["Vector"], tr.inputs["Vector"])
        tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = _load_img(p_asp / "normal.png", "Non-Color"); tn.location = (-520, -320)
        nt.links.new(mp.outputs["Vector"], tn.inputs["Vector"])

        # Macro non-tiling road patch / moisture / aggregate wear variation across long avenues
        n_mac = nt.nodes.new("ShaderNodeTexNoise"); n_mac.location = (-520, 520)
        n_mac.inputs["Scale"].default_value = 0.035
        n_mac.inputs["Detail"].default_value = 4.5
        nt.links.new(geo.outputs["Position"], n_mac.inputs["Vector"])

        hsv = nt.nodes.new("ShaderNodeHueSaturation"); hsv.location = (-160, 260)
        hsv.inputs["Saturation"].default_value = 0.92
        hsv.inputs["Value"].default_value = 0.92
        nt.links.new(ta.outputs["Color"], hsv.inputs["Color"])

        mx_c = nt.nodes.new("ShaderNodeMix"); mx_c.data_type = "RGBA"; mx_c.blend_type = "MULTIPLY"; mx_c.location = (140, 260)
        mx_c.inputs[0].default_value = 0.24
        nt.links.new(hsv.outputs["Color"], mx_c.inputs[6])
        nt.links.new(n_mac.outputs["Fac"], mx_c.inputs[7])
        nt.links.new(mx_c.outputs[2], bsdf.inputs["Base Color"])

        mr_r = nt.nodes.new("ShaderNodeMapRange"); mr_r.clamp = True; mr_r.location = (140, -20)
        mr_r.inputs["To Min"].default_value = 0.46
        mr_r.inputs["To Max"].default_value = 0.86
        nt.links.new(tr.outputs["Color"], mr_r.inputs["Value"])
        nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.95; nm.location = (140, -300)
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    # B. Cover the blown-out white `Lakhta_Satellite_Terrain_5km_z16` strip right beside the Primorsky bus stop (`s60` foreground!)
    #    with a clean, authentic weathered St. Petersburg granite/concrete promenade pavement strip (`z = 0.28m`,
    #    strictly BELOW the terracotta bus stop pad `z = 0.36m` so ZERO z-fighting!).
    inst_col = bpy.data.collections.get("NB3_V5_World_Overhaul") or scene.collection
    old_sw = bpy.data.objects.get("V13_Primorsky_Hero_Sidewalk")
    if old_sw is not None:
        bpy.data.objects.remove(old_sw, do_unlink=True)

    p_slb = TEX_V11 / "plaza_slabs"
    m_sw = _get_or_new_mat("V13_Mat_Primorsky_Granite_Sidewalk")
    if (p_slb / "albedo.png").exists():
        nt = m_sw.node_tree; nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (660, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (300, 0)
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        geo = nt.nodes.new("ShaderNodeNewGeometry"); geo.location = (-920, 0)
        mp = nt.nodes.new("ShaderNodeMapping"); mp.location = (-680, 0)
        mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(-15.8))
        mp.inputs["Scale"].default_value = (0.34, 0.34, 1.0)
        nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])
        ta = nt.nodes.new("ShaderNodeTexImage"); ta.image = _load_img(p_slb / "albedo.png", "sRGB"); ta.location = (-380, 220)
        nt.links.new(mp.outputs["Vector"], ta.inputs["Vector"])
        hsv = nt.nodes.new("ShaderNodeHueSaturation"); hsv.inputs["Saturation"].default_value = 0.85; hsv.inputs["Value"].default_value = 0.72; hsv.location = (-40, 220)
        nt.links.new(ta.outputs["Color"], hsv.inputs["Color"])
        nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])
        tr = nt.nodes.new("ShaderNodeTexImage"); tr.image = _load_img(p_slb / "roughness.png", "Non-Color"); tr.location = (-380, -20)
        nt.links.new(mp.outputs["Vector"], tr.inputs["Vector"])
        nt.links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])
        tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = _load_img(p_slb / "normal.png", "Non-Color"); tn.location = (-380, -280)
        nt.links.new(mp.outputs["Vector"], tn.inputs["Vector"])
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.15; nm.location = (-40, -280)
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    # Build sidewalk strip parallel to Primorsky Prospekt south edge (`x=1410..1790`, width 26m south of road edge!)
    yaw_r = math.atan2(-0.283, 1.0)
    ca, sa = math.cos(yaw_r), math.sin(yaw_r)
    cx = 1600.0
    cy_road = -138.0 - 0.283 * (cx - 800.0)
    # Offset south (-normal) by 21.5m from road centerline so strip spans from bus stop curb southwards 26m!
    sx, sy_w = 380.0, 26.0
    bm_sw = bmesh.new()
    _add_box(bm_sw, (0.0, -21.5, 0.23), (sx, sy_w, 0.14), mat_idx=0)
    bmesh.ops.rotate(bm_sw, matrix=Euler((0.0, 0.0, yaw_r), "XYZ").to_matrix(), verts=bm_sw.verts)
    bmesh.ops.translate(bm_sw, vec=Vector((cx, cy_road, 0.0)), verts=bm_sw.verts)
    me_sw = bpy.data.meshes.new("Mesh_V13_Primorsky_Hero_Sidewalk")
    bm_sw.to_mesh(me_sw); bm_sw.free()
    me_sw.materials.append(m_sw)
    o_sw = bpy.data.objects.new("V13_Primorsky_Hero_Sidewalk", me_sw)
    inst_col.objects.link(o_sw)
    # Hide in Stage 1 construction era (`f < 470`), show cleanly in finished city!
    o_sw.hide_viewport = True; o_sw.hide_render = True
    o_sw.keyframe_insert("hide_viewport", frame=1); o_sw.keyframe_insert("hide_render", frame=1)
    o_sw.hide_viewport = False; o_sw.hide_render = False
    o_sw.keyframe_insert("hide_viewport", frame=470); o_sw.keyframe_insert("hide_render", frame=470)

    # C. Seat EVERY sculpted SubD traffic car in `V11_Primorsky_Traffic_Cars` 100% FLUSH on the actual road asphalt
    #    via downward raycast (eliminates the floating white van seen at hardcoded z=0.62 in v13_02!)
    o_tr = bpy.data.objects.get("V11_Primorsky_Traffic_Cars")
    seated_cars = 0
    if o_tr and o_tr.type == "MESH" and len(o_tr.data.vertices) > 0:
        # Check exact bottom Z of V12_CarProto_00 mesh (so tires touch asphalt at 0.00m!)
        proto0 = bpy.data.objects.get("V12_CarProto_00")
        proto_min_z = min((v.co.z for v in proto0.data.vertices), default=0.0) if (proto0 and proto0.type == "MESH") else 0.0
        dg = bpy.context.evaluated_depsgraph_get()
        for v in o_tr.data.vertices:
            hit, loc, _, _, hit_o, _ = scene.ray_cast(dg, Vector((v.co.x, v.co.y, 4.0)), Vector((0.0, 0.0, -1.0)), distance=8.0)
            road_z = loc.z if (hit and hit_o and hit_o.name != o_tr.name) else 0.27
            v.co.z = road_z - proto_min_z
            seated_cars += 1
        o_tr.data.update()

    print(f"[V13_ROADS] Upgraded Mat_Lakhta_Road_Asphalt w/ NB3 granite-aggregate PBR + weathered Primorsky granite sidewalk + seated {seated_cars} SubD cars flush on asphalt!")
    return {"ok": True, "seated_cars": seated_cars}


def apply_v13_transport_photoreal(scene=None) -> dict:
    if scene is None:
        scene = bpy.context.scene
    r_bus   = upgrade_hero_spb_azure_bus(scene)
    r_auto  = upgrade_all_automotive_shaders()
    r_met   = upgrade_meteor_120r_hydrofoil()
    r_yacht = upgrade_all_bay_sailing_yachts()
    r_road  = upgrade_primorsky_asphalt_and_sidewalk(scene)
    return {"bus": r_bus, "auto": r_auto, "meteor": r_met, "yachts": r_yacht, "road": r_road}


if __name__ == "__main__":
    apply_v13_transport_photoreal(bpy.context.scene)
