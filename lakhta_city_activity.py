"""
Lakhta Center - Living Animated Urban Activity (R <= 2,000 m, Frames 230..1440)
================================================================================
Creates real, articulated, smoothly keyframed animated city life across the entire
2 km St. Petersburg Lakhta surroundings inside collection `"SPB_Living_City_Activity"`
(`stage = 3`, hidden `f = 1..229`, active `f = 230..total_frames`, ZERO `TEX_IMAGE`
nodes, ZERO `None` material slots):

1. Animated 5-Car RZD "Ласточка" (ES2G) Commuter Train (`SPB_Activity_Lastochka_Train`
   + articulated coaches `SPB_Activity_Lastochka_Car_02..05`) following the exact
   Sestroretsk Railway spine through "Лахта" Station (`X=+58..+164`) & Bobylka Rail Bridge.
2. Animated 3-Section "Витязь-М" SPb Tram (`SPB_Activity_Vityaz_Tram`) gliding along
   the Savushkina St. 1.524 m tramway median through Metro Begovaya `(1382.7, 180.3)`.
3. 32 Smooth-Body Road Vehicles (`SPB_Activity_Car_01..26`, `SPB_Activity_Bus_01..06`):
   - 14 cars/buses on ZSD Marine Viaduct & Cable-Stayed Bridges (NB & SB lanes)
   - 10 cars/buses on Primorskoye Shosse / Lakhta Overpass / Three Bridges & Roundabout
   - 8 cars/buses along Savushkina St. passing Metro Begovaya `(1382.7, 180.3)`
4. 4 Cruising Gulf Vessels (`SPB_Activity_Bay_CruiseBoat`, `SPB_Activity_Sailing_Yacht_01..03`)
   with sculpted hulls, cabins/sails, nav lights & trailing white `V`-wake foam ribbons
   on open Gulf water (clear of Peninsula, Breakwater & Park 300 beaches/piers).
5. 70 Animated Strolling Pedestrians (`11` cluster meshes with stride ShapeKeys,
   walking bounce & spline translation) across Lakhta Arch Courtyard & Plaza (`16`),
   Metro Begovaya (`20`), Park 300-letiya (`22`), and Yakhtenny Bridge & Gazprom Arena (`12`),
   strictly clear of `ENT_01` walkthrough rays and `Lakhta_Camera` across `1..1440`.
"""

import math
import os
import json
import bpy
import bmesh
from mathutils import Vector, Matrix


# ==============================================================================
# SURVEYED GEODETIC ALIGNMENTS (North-Up: +X=East, +Y=North, Tower=(0,0))
# ==============================================================================

RAIL_ALIGNMENT = [
    (-1628.0, 919.2), (-1398.0, 830.0), (-1009.0, 683.4), (-640.0, 458.0),
    (-321.8, 308.5), (-185.0, 293.5), (-59.3, 282.0), (23.466, 284.180),
    (43.489, 286.575), (230.0, 316.0), (560.0, 412.0), (960.0, 558.0), (1474.1, 741.9),
]

BEGOVAYA_INTERSECTION_XY = (1382.7, 180.3)
SAVUSHKINA_YAW = math.atan2(156.0 - 201.5, 1476.3 - 1301.2)  # ~ -14.566 deg
SAV_UX = math.cos(SAVUSHKINA_YAW)
SAV_UY = math.sin(SAVUSHKINA_YAW)
SAV_VX = -SAV_UY
SAV_VY = SAV_UX

HWY_MAIN_NORTH = [
    (-1650.0, 893.0), (-1593.0, 873.0), (-1495.1, 833.5), (-1399.2, 777.4),
    (-1348.8, 739.8), (-1291.5, 707.1), (-1158.7, 700.4), (-928.0, 649.6),
    (-809.6, 596.4), (-734.5, 536.4), (-624.8, 429.0), (-533.1, 355.5),
    (-494.1, 333.8), (-426.4, 308.8), (-314.7, 283.9), (-234.0, 270.8),
    (-175.4, 260.5), (-131.4, 256.0), (-81.4, 254.5), (-24.3, 258.1),
    (23.6, 264.1), (53.8, 271.2), (112.5, 287.1), (135.0, 292.6),
    (430.7, 365.0), (439.2, 367.4), (540.5, 392.0), (635.3, 417.6),
    (691.0, 435.1), (719.0, 445.7), (865.1, 502.3), (1007.0, 555.6),
    (1063.5, 574.0), (1118.9, 595.5), (1468.0, 725.4), (1624.9, 782.1),
    (1713.0, 806.1), (1795.3, 815.7), (1863.7, 811.2), (1949.5, 789.3),
    (2035.1, 746.4), (2105.0, 689.8), (2218.6, 565.5),
]

HWY_MAIN_SOUTH = [
    (-1650.0, 879.0), (-1593.0, 859.0), (-1495.1, 819.5), (-1399.2, 763.4),
    (-1348.8, 725.8), (-1291.5, 693.1), (-1158.7, 686.4), (-928.0, 635.6),
    (-809.6, 582.4), (-734.5, 522.4), (-624.8, 415.0), (-533.1, 341.5),
    (-494.1, 320.0), (-426.4, 295.0), (-314.7, 270.0), (-226.0, 257.7),
    (-185.8, 248.6), (-140.7, 242.9), (-105.4, 240.5), (-73.2, 240.6),
    (-38.7, 243.2), (-2.8, 247.5), (26.5, 251.1), (37.7, 253.7),
    (56.7, 258.1), (222.6, 294.4), (336.7, 319.4), (406.3, 330.4),
    (447.7, 335.7), (489.4, 339.4), (529.7, 345.4), (557.9, 350.5),
    (581.5, 355.8), (609.0, 365.0), (643.3, 376.7), (772.9, 427.5),
    (841.2, 457.0), (911.3, 486.6), (988.9, 522.9), (1081.8, 564.7),
    (1170.4, 600.7), (1305.9, 651.6), (1472.7, 712.1), (1622.6, 767.1),
    (1694.8, 788.2), (1740.1, 796.8), (1814.7, 801.3), (1889.7, 793.0),
    (1969.4, 766.6), (2059.6, 713.3), (2125.1, 650.2), (2210.0, 557.3),
]

ZSD_FALLBACK_SPINE = [
    (2647.4, -689.6), (2509.2, -776.8), (2279.2, -899.8), (2176.4, -968.9),
    (2086.9, -1057.2), (2011.7, -1176.0), (1974.8, -1262.1), (1946.5, -1470.2),
    (1979.2, -1641.0), (2068.5, -1859.1), (2105.5, -1999.9),
    (2149.8, -2578.9), (2105.0, -3150.0), (1975.0, -3900.0), (1880.0, -4550.0),
]

YAKHTENNY_FALLBACK_SPINE = [
    (1890.8, -741.9), (1916.4, -876.7), (1958.5, -978.2), (2018.8, -1110.6),
    (2064.1, -1167.0), (2141.5, -1256.5), (2195.7, -1318.8),
]

GAZPROM_ARENA_CENTER = (2359.3, -1559.6)
GAZPROM_ARENA_YAW = math.radians(-15.0)
GULF_WATER_DEFAULT_Z = -0.60


# ==============================================================================
# COLLECTION, MATERIAL, TERRAIN & ACTION HELPERS
# ==============================================================================

def _get_or_create_col(name: str, parent=None):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        target_parent = parent if parent is not None else bpy.context.scene.collection
        target_parent.children.link(col)
    elif parent is not None and col.name not in [c.name for c in parent.children]:
        try:
            parent.children.link(col)
        except RuntimeError:
            pass
    return col


def _resolve_mat(
    mats,
    keys,
    fallback_name: str,
    rgba,
    metallic: float = 0.0,
    roughness: float = 0.45,
    coat: float = 0.0,
    coat_roughness: float = 0.04,
    emission_color=None,
    emission_strength: float = 0.0,
    alpha: float = 1.0,
    transmission: float = 0.0,
    sheen: float = 0.0,
    subsurface: float = 0.0,
    bump_scale: float = 0.0,
    bump_dist: float = 0.001,
):
    if mats:
        for k in keys:
            m = mats.get(k)
            if m is not None:
                return m
    mat = bpy.data.materials.get(fallback_name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(fallback_name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    if "Base Color" in bsdf.inputs:
        bsdf.inputs["Base Color"].default_value = rgba
    if "Metallic" in bsdf.inputs:
        bsdf.inputs["Metallic"].default_value = metallic
    if "Roughness" in bsdf.inputs:
        bsdf.inputs["Roughness"].default_value = roughness
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        if "Coat Roughness" in bsdf.inputs:
            bsdf.inputs["Coat Roughness"].default_value = coat_roughness
        if "Coat IOR" in bsdf.inputs:
            bsdf.inputs["Coat IOR"].default_value = 1.50
    if sheen > 0.0 and "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = sheen
        if "Sheen Roughness" in bsdf.inputs:
            bsdf.inputs["Sheen Roughness"].default_value = 0.55
    if subsurface > 0.0 and "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = subsurface
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.015
    if "Alpha" in bsdf.inputs and alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
    if "Transmission Weight" in bsdf.inputs and transmission > 0.0:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    if emission_color is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = emission_color
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    if bump_scale > 0.0:
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 4.0
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Distance"].default_value = bump_dist
        bump.inputs["Strength"].default_value = 0.45
        nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _build_auto_glass_mat(name: str = "Mat_Activity_Veh_Glass"):
    """Procedural tinted Fresnel automotive safety glass (`0 TEX_IMAGE`): shows sky reflections + dark cabin interior."""
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.34
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (0.16, 0.21, 0.27, 1.0)
    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (0.68, 0.76, 0.86, 1.0)
    glossy.inputs["Roughness"].default_value = 0.025
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Fresnel"], mix_sh.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_pedestrian_apparel_fallback():
    mat = bpy.data.materials.get("Fallback_Pedestrian_Apparel")
    if mat is not None:
        return mat
    mat = bpy.data.materials.new("Fallback_Pedestrian_Apparel")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    obj_info = nt.nodes.new("ShaderNodeObjectInfo")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 1.6
    vor.inputs["Randomness"].default_value = 1.0
    add_n = nt.nodes.new("ShaderNodeMath")
    add_n.operation = "ADD"
    mod_n = nt.nodes.new("ShaderNodeMath")
    mod_n.operation = "WRAP"
    mod_n.inputs[1].default_value = 0.0
    mod_n.inputs[2].default_value = 1.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    elems = ramp.color_ramp.elements
    elems[0].position = 0.0
    elems[0].color = (0.06, 0.11, 0.22, 1.0)
    elems[1].position = 0.85
    elems[1].color = (0.58, 0.44, 0.28, 1.0)
    for pos, col in (
        (0.22, (0.34, 0.09, 0.11, 1.0)),
        (0.45, (0.14, 0.20, 0.14, 1.0)),
        (0.66, (0.20, 0.22, 0.26, 1.0)),
    ):
        e = ramp.color_ramp.elements.new(pos)
        e.color = col
    nt.links.new(geom.outputs["Position"], vor.inputs["Vector"])
    nt.links.new(vor.outputs["Color"], add_n.inputs[0])
    nt.links.new(obj_info.outputs["Random"], add_n.inputs[1])
    nt.links.new(add_n.outputs["Value"], mod_n.inputs[0])
    nt.links.new(mod_n.outputs["Value"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.78
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_wake_foam_fallback():
    mat = bpy.data.materials.get("Fallback_Water_Wake_Foam")
    if mat is not None:
        return mat
    mat = bpy.data.materials.new("Fallback_Water_Wake_Foam")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2.8
    noise.inputs["Detail"].default_value = 5.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.28
    ramp.color_ramp.elements[0].color = (0.62, 0.78, 0.86, 1.0)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = (0.94, 0.97, 0.99, 1.0)
    nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.35
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = 0.82
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _ensure_z_sampler(z_sampler):
    if z_sampler is not None:
        return z_sampler
    try:
        import lakhta_surroundings
        osm_p = getattr(lakhta_surroundings, "OSM_PATH", "")
        wf_p = getattr(lakhta_surroundings, "WATERFRONT_PATH", "")
        if osm_p and os.path.isfile(osm_p):
            with open(osm_p, "r", encoding="utf-8") as f:
                osm_d = json.load(f)
            wf_d = None
            if wf_p and os.path.isfile(wf_p):
                with open(wf_p, "r", encoding="utf-8") as fw:
                    wf_d = json.load(fw)
            return lakhta_surroundings._build_smooth_height_sampler(osm_d, wf_data=wf_d)
    except Exception:
        pass
    return None


def _load_osm_roads():
    try:
        import lakhta_surroundings
        osm_p = getattr(lakhta_surroundings, "OSM_PATH", "")
        if osm_p and os.path.isfile(osm_p):
            with open(osm_p, "r", encoding="utf-8") as f:
                d = json.load(f)
            return {str(r.get("osm_id")): r for r in d.get("roads_bridges", []) if r.get("osm_id")}
    except Exception:
        pass
    return {}


def _terrain_z_at(x: float, y: float, z_sampler) -> float:
    if z_sampler is None:
        return 0.0
    try:
        zv = z_sampler(x, y, exclude_peninsula=True)
    except TypeError:
        zv = z_sampler(x, y)
    return float(zv) if math.isfinite(zv) else 0.0


def _detect_gulf_water_z() -> float:
    w_obj = bpy.data.objects.get("Gulf_Of_Finland_Water")
    if w_obj and w_obj.type == "MESH" and len(w_obj.data.vertices) > 0:
        return float((w_obj.matrix_world @ w_obj.data.vertices[0].co).z)
    return GULF_WATER_DEFAULT_Z


def _get_action_fcurves(action):
    if not action:
        return []
    if hasattr(action, "fcurves"):
        return list(action.fcurves)
    out = []
    if hasattr(action, "layers"):
        for layer in action.layers:
            for strip in layer.strips:
                if hasattr(strip, "channelbags"):
                    for cb in strip.channelbags:
                        out.extend(list(cb.fcurves))
    return out


def _apply_interp(owner, interp: str = "LINEAR", path_filter: str | None = None):
    if not owner or not owner.animation_data or not owner.animation_data.action:
        return
    for fc in _get_action_fcurves(owner.animation_data.action):
        if path_filter and path_filter not in fc.data_path:
            continue
        for kp in fc.keyframe_points:
            kp.interpolation = interp


def _gate_visibility(obj, total_frames: int = 1440, start_frame: int = 230):
    frames = sorted({1, max(1, start_frame - 1), start_frame, total_frames})
    for f in frames:
        vis = f >= start_frame
        obj.hide_viewport = not vis
        obj.hide_render = not vis
        obj.keyframe_insert("hide_viewport", frame=f)
        obj.keyframe_insert("hide_render", frame=f)
    _apply_interp(obj, "CONSTANT", path_filter="hide")
    obj.hide_viewport = True
    obj.hide_render = True


def _finalize_mesh_object(bm, name: str, mesh_name: str, col, mat_list, smooth_mats=None) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if smooth_mats:
        smooth_set = set(smooth_mats)
        for f in bm.faces:
            f.smooth = f.material_index in smooth_set
    mesh = bpy.data.meshes.new(mesh_name)
    bm.to_mesh(mesh)
    bm.free()
    for m in mat_list:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    obj["stage"] = 3
    col.objects.link(obj)
    return obj


# ==============================================================================
# BMESH PRIMITIVE & LOFTING HELPERS (LOCAL SPACE: +X=FWD, +Y=LEFT, +Z=UP)
# ==============================================================================

def _assign_mat_verts(verts, mat_idx: int, smooth: bool = False):
    vset = set(verts)
    seen = set()
    for v in verts:
        for f in v.link_faces:
            if f not in seen and all(fv in vset for fv in f.verts):
                seen.add(f)
                f.material_index = mat_idx
                f.smooth = smooth


def _add_box(bm, center, size_xyz, yaw: float = 0.0, pitch: float = 0.0, roll: float = 0.0, mat_idx: int = 0, smooth: bool = False):
    rot = Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(pitch, 4, "Y") @ Matrix.Rotation(roll, 4, "X")
    mtx = Matrix.Translation(center) @ rot @ Matrix.Diagonal((size_xyz[0], size_xyz[1], size_xyz[2], 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mtx)
    _assign_mat_verts(ret["verts"], mat_idx, smooth=smooth)
    return ret["verts"]


def _add_strut(bm, p0, p1, radius: float = 0.06, r_top: float | None = None, segments: int = 8, mat_idx: int = 0, smooth: bool = True):
    v0, v1 = Vector(p0), Vector(p1)
    dv = v1 - v0
    ln = dv.length
    if ln < 1e-4:
        return
    r2 = radius if r_top is None else r_top
    rot = dv.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    mtx = Matrix.Translation((v0 + v1) * 0.5) @ rot
    ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments, radius1=radius, radius2=r2, depth=ln, matrix=mtx)
    _assign_mat_verts(ret["verts"], mat_idx, smooth=smooth)


def _add_wheel_with_rim(bm, center_xyz, radius: float, width: float, mat_tire: int, mat_rim: int, segments: int = 14, mat_hub: int | None = None):
    """Adds a detailed cylindrical wheel aligned along local Y axle (`yaw=0 -> +X travel`)."""
    cx, cy, cz = center_xyz
    rot = Matrix.Rotation(math.pi * 0.5, 4, "X")
    mtx_tire = Matrix.Translation((cx, cy, cz)) @ rot
    ret_t = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segments,
        radius1=radius, radius2=radius, depth=width, matrix=mtx_tire,
    )
    _assign_mat_verts(ret_t["verts"], mat_tire, smooth=True)
    # Recessed alloy hub / rim cylinder + inner dark brake rotor / hub cap
    mtx_rim = Matrix.Translation((cx, cy, cz)) @ rot
    ret_r = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=max(8, segments - 4),
        radius1=radius * 0.60, radius2=radius * 0.60, depth=width + 0.022, matrix=mtx_rim,
    )
    _assign_mat_verts(ret_r["verts"], mat_rim, smooth=True)
    if mat_hub is not None:
        ret_h = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=max(8, segments - 6),
            radius1=radius * 0.28, radius2=radius * 0.28, depth=width + 0.032, matrix=mtx_rim,
        )
        _assign_mat_verts(ret_h["verts"], mat_hub, smooth=True)


def _loft_closed_sections(bm, stations_yz, mat_body: int, mat_cap: int | None = None, smooth: bool = True):
    """
    Lofts a closed convex/profiled fuselage/carbody along local +X.
    `stations_yz` = list of `(x, [(y0, z0), (y1, z1), ...])` with identical ring length.
    """
    if len(stations_yz) < 2:
        return
    cap_mi = mat_body if mat_cap is None else mat_cap
    rings = []
    for sx, pts_yz in stations_yz:
        rings.append([bm.verts.new((sx, py, pz)) for py, pz in pts_yz])
    n_p = len(rings[0])
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for k in range(n_p):
            kn = (k + 1) % n_p
            try:
                f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
                f.material_index = mat_body
                f.smooth = smooth
            except ValueError:
                pass
    # End caps
    try:
        f_back = bm.faces.new(list(reversed(rings[0])))
        f_back.material_index = cap_mi
    except ValueError:
        pass
    try:
        f_front = bm.faces.new(rings[-1])
        f_front.material_index = cap_mi
    except ValueError:
        pass


def _loft_3d_rings(bm, rings_xyz, mat_idx: int, smooth: bool = True, cap_start: bool = False, cap_end: bool = False):
    """Lofts arbitrary 3D vertex rings of matching vertex count."""
    if len(rings_xyz) < 2:
        return []
    vr = [[bm.verts.new(p) for p in ring] for ring in rings_xyz]
    n_p = len(vr[0])
    all_v = [v for r in vr for v in r]
    for ri in range(len(vr) - 1):
        r0, r1 = vr[ri], vr[ri + 1]
        for k in range(n_p):
            kn = (k + 1) % n_p
            try:
                f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
                f.material_index = mat_idx
                f.smooth = smooth
            except ValueError:
                pass
    if cap_start:
        try:
            f = bm.faces.new(list(reversed(vr[0])))
            f.material_index = mat_idx
            f.smooth = smooth
        except ValueError:
            pass
    if cap_end:
        try:
            f = bm.faces.new(vr[-1])
            f.material_index = mat_idx
            f.smooth = smooth
        except ValueError:
            pass
    return all_v


# ==============================================================================
# 3D SPLINE SAMPLING & CONTINUOUS KEYFRAMING HELPERS
# ==============================================================================

def _polyline_arc_lengths(pts):
    s = [0.0]
    for i in range(1, len(pts)):
        s.append(s[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    return s


def _sample_polyline_at_s(pts, arc_s, s_val: float, closed: bool = False):
    total_l = arc_s[-1]
    if closed and total_l > 1e-6:
        s_c = s_val % total_l
    else:
        s_c = max(0.0, min(total_l, s_val))
    for i in range(len(arc_s) - 1):
        if arc_s[i] <= s_c <= arc_s[i + 1] or i == len(arc_s) - 2:
            seg = max(1e-6, arc_s[i + 1] - arc_s[i])
            t = max(0.0, min(1.0, (s_c - arc_s[i]) / seg))
            ax, ay = pts[i]
            bx, by = pts[i + 1]
            px = ax + t * (bx - ax)
            py = ay + t * (by - ay)
            yaw = math.atan2(by - ay, bx - ax)
            return px, py, yaw
    return pts[0][0], pts[0][1], 0.0


def _sample_polyline_at_x(pts, x_target: float):
    """Samples strictly monotone-X polyline (RAIL_ALIGNMENT / highways) returning `(x, y, yaw_west_to_east)`."""
    for i in range(len(pts) - 1):
        ax, ay = pts[i]
        bx, by = pts[i + 1]
        if (ax <= x_target <= bx) or (bx <= x_target <= ax):
            denom = (bx - ax) if abs(bx - ax) > 1e-6 else 1e-6
            t = (x_target - ax) / denom
            px = ax + t * (bx - ax)
            py = ay + t * (by - ay)
            yaw = math.atan2(by - ay, bx - ax)
            return px, py, yaw
    if x_target <= pts[0][0]:
        return pts[0][0], pts[0][1], math.atan2(pts[1][1] - pts[0][1], pts[1][0] - pts[0][0])
    return pts[-1][0], pts[-1][1], math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0])


def _catmull_rom_polyline(pts, step: float = 3.0, closed: bool = False):
    """Centripetal Catmull-Rom spline (alpha=0.5) producing cusp-free smooth curved polylines."""
    clean = [tuple(pts[0])]
    for p in pts[1:]:
        if math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 0.25:
            clean.append(tuple(p))
    if closed and len(clean) >= 3 and math.hypot(clean[-1][0] - clean[0][0], clean[-1][1] - clean[0][1]) < 0.25:
        clean.pop()
    n = len(clean)
    if n < 3:
        return _resample_polyline(clean, step=step)

    def _tj(ti, p0, p1):
        d = max(1e-3, math.hypot(p1[0] - p0[0], p1[1] - p0[1]))
        return ti + (d ** 0.5)

    out = []
    if closed:
        seg_count = n
    else:
        seg_count = n - 1
    for i in range(seg_count):
        if closed:
            p0 = clean[(i - 1) % n]
            p1 = clean[i % n]
            p2 = clean[(i + 1) % n]
            p3 = clean[(i + 2) % n]
        else:
            p1 = clean[i]
            p2 = clean[i + 1]
            p0 = clean[i - 1] if i > 0 else (2.0 * p1[0] - p2[0], 2.0 * p1[1] - p2[1])
            p3 = clean[i + 2] if (i + 2) < n else (2.0 * p2[0] - p1[0], 2.0 * p2[1] - p1[1])
        t0 = 0.0
        t1 = _tj(t0, p0, p1)
        t2 = _tj(t1, p1, p2)
        t3 = _tj(t2, p2, p3)
        seg_len = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
        steps_s = max(2, int(math.ceil(seg_len / max(0.5, step))))
        for s_i in range(steps_s):
            t = t1 + (t2 - t1) * (s_i / steps_s)
            a1x = (t1 - t) / (t1 - t0) * p0[0] + (t - t0) / (t1 - t0) * p1[0]
            a1y = (t1 - t) / (t1 - t0) * p0[1] + (t - t0) / (t1 - t0) * p1[1]
            a2x = (t2 - t) / (t2 - t1) * p1[0] + (t - t1) / (t2 - t1) * p2[0]
            a2y = (t2 - t) / (t2 - t1) * p1[1] + (t - t1) / (t2 - t1) * p2[1]
            a3x = (t3 - t) / (t3 - t2) * p2[0] + (t - t2) / (t3 - t2) * p3[0]
            a3y = (t3 - t) / (t3 - t2) * p2[1] + (t - t2) / (t3 - t2) * p3[1]
            b1x = (t2 - t) / (t2 - t0) * a1x + (t - t0) / (t2 - t0) * a2x
            b1y = (t2 - t) / (t2 - t0) * a1y + (t - t0) / (t2 - t0) * a2y
            b2x = (t3 - t) / (t3 - t1) * a2x + (t - t1) / (t3 - t1) * a3x
            b2y = (t3 - t) / (t3 - t1) * a2y + (t - t1) / (t3 - t1) * a3y
            cx = (t2 - t) / (t2 - t1) * b1x + (t - t1) / (t2 - t1) * b2x
            cy = (t2 - t) / (t2 - t1) * b1y + (t - t1) / (t2 - t1) * b2y
            out.append((cx, cy))
    out.append(clean[0] if closed else clean[-1])
    return out


def _resample_polyline(pts, step: float = 16.0):
    out = [pts[0]]
    for i in range(len(pts) - 1):
        ax, ay = pts[i]
        bx, by = pts[i + 1]
        d = math.hypot(bx - ax, by - ay)
        n = max(1, int(math.ceil(d / step)))
        for k in range(1, n + 1):
            t = k / n
            out.append((ax + t * (bx - ax), ay + t * (by - ay)))
    return out


def _keyframe_spline_motion(
    obj,
    sample_fn,
    frames_list,
    interp: str = "LINEAR",
):
    """
    Keyframes `obj.location` and `obj.rotation_euler` across `frames_list` using
    continuous yaw angle unwrapping and smooth terrain/bridge pitch.
    `sample_fn(f)` -> `(x, y, z, yaw, pitch, roll)`.
    """
    prev_yaw = None
    for f in frames_list:
        x, y, z, yaw, pitch, roll = sample_fn(f)
        if prev_yaw is not None:
            while yaw - prev_yaw > math.pi:
                yaw -= 2.0 * math.pi
            while yaw - prev_yaw < -math.pi:
                yaw += 2.0 * math.pi
        prev_yaw = yaw
        obj.location = (x, y, z)
        obj.rotation_euler = (roll, pitch, yaw)
        obj.keyframe_insert("location", frame=f)
        obj.keyframe_insert("rotation_euler", frame=f)
    _apply_interp(obj, interp, path_filter="location")
    _apply_interp(obj, interp, path_filter="rotation_euler")


# ==============================================================================
# 1. ANIMATED 5-CAR RZD "ЛАСТОЧКА" (ES2G) COMMUTER TRAIN
# ==============================================================================

def _build_lastochka_car_mesh(car_idx: int, mat_list, has_pantograph: bool, cab_dir: int) -> bpy.types.Mesh:
    """
    Builds one high-detail ES2G Lastochka car in local space (`+X` = Westbound forward,
    `Z = 0.0` = top of steel rail head).
    `cab_dir`: `+1` for Lead Westbound Cab (Car 0), `-1` for Rear Eastbound Cab (Car 4), `0` for mid coaches.
    """
    # mats: [0=silver, 1=red, 2=cabin_glass, 3=dark_steel, 4=wheel_steel, 5=head_white, 6=tail_red]
    bm = bmesh.new()
    car_len = 24.2
    body_start = -12.1 + (2.4 if cab_dir == -1 else 0.0)
    body_end = +12.1 - (2.4 if cab_dir == +1 else 0.0)

    # Rounded-crown ES2G coach cross-section (10-point symmetric profile)
    prof_body = [
        (-1.28, 0.72), (-1.56, 1.05), (-1.56, 3.10), (-1.42, 3.45), (-0.90, 3.74),
        (0.90, 3.74), (1.42, 3.45), (1.56, 3.10), (1.56, 1.05), (1.28, 0.72),
    ]
    _loft_closed_sections(bm, [(body_start, prof_body), (body_end, prof_body)], mat_body=0, mat_cap=3, smooth=True)

    # RZD crimson lower waist belt & upper roof livery stripe
    b_mid = 0.5 * (body_start + body_end)
    b_len = body_end - body_start
    _add_box(bm, (b_mid, 0.0, 0.98), (b_len + 0.02, 3.16, 0.38), mat_idx=1)
    _add_box(bm, (b_mid, 0.0, 3.22), (b_len + 0.02, 3.14, 0.22), mat_idx=1)

    # Warm-lit continuous passenger window bays + dark mullions + sliding doors
    for wi in range(-4, 5):
        wx = b_mid + wi * 2.15
        if abs(wx - b_mid) > b_len * 0.5 - 1.1:
            continue
        if wi in (-2, 2):
            _add_box(bm, (wx, 0.0, 2.02), (1.36, 3.18, 2.12), mat_idx=3)
            _add_box(bm, (wx, 0.0, 2.38), (0.84, 3.21, 1.02), mat_idx=2)
            _add_box(bm, (wx, 0.0, 0.86), (1.40, 3.26, 0.08), mat_idx=4)
        else:
            _add_box(bm, (wx, 0.0, 2.28), (1.66, 3.17, 1.04), mat_idx=2)
            _add_box(bm, (wx, 0.0, 2.28), (0.08, 3.19, 1.06), mat_idx=3)

    # 2 Bogies + 8 flanged cylindrical wheels resting at Z=0.0 (axle at Z=0.42)
    for bx in (-7.6, 7.6):
        _add_box(bm, (bx, 0.0, 0.42), (3.15, 2.04, 0.32), mat_idx=3)
        for ax in (-1.05, 1.05):
            for wy in (-0.76, 0.76):
                _add_wheel_with_rim(bm, (bx + ax, wy, 0.42), radius=0.42, width=0.14, mat_tire=4, mat_rim=3, segments=14)

    # Rooftop HVAC equipment pods
    for hx in (-4.8, 4.8):
        _add_box(bm, (b_mid + hx, 0.0, 3.92), (3.4, 1.88, 0.36), mat_idx=3)

    # Inter-car corrugated gangway bellows on non-cab ends
    if cab_dir != +1:
        _add_box(bm, (12.1 + 0.45, 0.0, 2.18), (0.98, 2.48, 2.68), mat_idx=3)
    if cab_dir != -1:
        _add_box(bm, (-12.1 - 0.45, 0.0, 2.18), (0.98, 2.48, 2.68), mat_idx=3)

    # Curved aerodynamic sculpted cab nosecone (Car 0 front +X, Car 4 rear -X)
    if cab_dir != 0:
        d = float(cab_dir)
        x_base = d * (12.1 - 2.4)
        nose_stations = [
            (x_base, prof_body),
            (x_base + d * 1.10, [
                (-1.20, 0.70), (-1.46, 1.04), (-1.42, 2.72), (-1.22, 3.16), (-0.74, 3.44),
                (0.74, 3.44), (1.22, 3.16), (1.42, 2.72), (1.46, 1.04), (1.20, 0.70),
            ]),
            (x_base + d * 2.10, [
                (-0.98, 0.68), (-1.22, 1.00), (-1.16, 2.02), (-0.98, 2.46), (-0.54, 2.70),
                (0.54, 2.70), (0.98, 2.46), (1.16, 2.02), (1.22, 1.00), (0.98, 0.68),
            ]),
            (x_base + d * 2.75, [
                (-0.62, 0.72), (-0.78, 0.96), (-0.72, 1.48), (-0.56, 1.72), (-0.28, 1.84),
                (0.28, 1.84), (0.56, 1.72), (0.72, 1.48), (0.78, 0.96), (0.62, 0.72),
            ]),
        ]
        if cab_dir < 0:
            nose_stations = list(reversed(nose_stations))
        _loft_closed_sections(bm, nose_stations, mat_body=1, mat_cap=1, smooth=True)
        # Sloped panoramic cab windshield + dark fairing
        _add_box(bm, (x_base + d * 1.45, 0.0, 2.48), (1.45, 2.32, 0.84), pitch=d * 0.44, mat_idx=2)
        # Twin LED headlights (front) or ruby LED taillights (rear) + upper central headlamp
        lt_m = 5 if cab_dir > 0 else 6
        for sy in (-0.78, 0.78):
            _add_box(bm, (x_base + d * 2.72, sy, 1.18), (0.16, 0.34, 0.20), mat_idx=lt_m)
        if cab_dir > 0:
            _add_box(bm, (x_base + d * 1.05, 0.0, 3.30), (0.24, 0.36, 0.16), mat_idx=5)

    # Raised diamond-frame pantograph reaching Z = 5.13m above rail top (matches catenary Z_rail + 5.35m)
    if has_pantograph:
        px = 5.6
        z0, zm, zt = 3.86, 4.56, 5.13
        for sy in (-0.36, 0.36):
            _add_strut(bm, (px - 0.85, sy, z0), (px + 0.35, sy, zm), radius=0.036, segments=6, mat_idx=4)
            _add_strut(bm, (px + 0.35, sy, zm), (px - 0.15, sy, zt), radius=0.032, segments=6, mat_idx=4)
        _add_strut(bm, (px - 0.15, -0.78, zt), (px - 0.15, 0.78, zt), radius=0.045, segments=6, mat_idx=4)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        if f.material_index in (0, 1, 4):
            f.smooth = True
    mesh = bpy.data.meshes.new(f"Mesh_SPB_Activity_Lastochka_Car_{car_idx:02d}")
    bm.to_mesh(mesh)
    bm.free()
    for m in mat_list:
        mesh.materials.append(m)
    return mesh


def _build_animated_lastochka_train(col, mats, total_frames: int, z_sampler) -> list[bpy.types.Object]:
    mat_silver = _resolve_mat(mats, ["rzd_lastochka_silver", "brushed_stainless"], "Fallback_RZD_Silver", (0.76, 0.78, 0.81, 1.0), metallic=0.84, roughness=0.22, coat=0.35)
    mat_red = _resolve_mat(mats, ["rzd_lastochka_red"], "Fallback_RZD_Red", (0.78, 0.06, 0.07, 1.0), metallic=0.18, roughness=0.24, coat=0.65)
    # Sprint 36b (#842): Sleek dark-tinted reflective Siemens Desiro «Ласточка» railway glass
    # (0.0 daytime emission -> crisp dark charcoal-blue mirror reflections of white canopy & sky; warm 1.2 glow at night!)
    mat_glass = _resolve_mat(
        {}, [], "Mat_Activity_Lastochka_TintedGlass",
        (0.015, 0.024, 0.038, 1.0),
        metallic=0.14, roughness=0.045, coat=1.0, coat_roughness=0.015,
        emission_color=(1.0, 0.86, 0.62, 1.0), emission_strength=0.0,
    )
    if mat_glass is not None and mat_glass.node_tree is not None:
        _bsdf_lg = next((n for n in mat_glass.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if _bsdf_lg is not None and "Emission Strength" in _bsdf_lg.inputs:
            _em_lg = _bsdf_lg.inputs["Emission Strength"]
            _em_lg.default_value = 0.0
            _em_lg.keyframe_insert("default_value", frame=1)
            _em_lg.keyframe_insert("default_value", frame=min(1260, total_frames))
            if total_frames >= 1380:
                _em_lg.default_value = 1.2
                _em_lg.keyframe_insert("default_value", frame=1380)
                _em_lg.keyframe_insert("default_value", frame=total_frames)
    mat_dark = _resolve_mat(mats, ["crane_dark", "mullion"], "Mat_Activity_Train_DarkSteel", (0.14, 0.15, 0.17, 1.0), metallic=0.72, roughness=0.42)
    mat_steel = _resolve_mat(mats, ["tram_rails_steel", "steel_columns"], "Mat_Activity_Train_WheelSteel", (0.62, 0.64, 0.68, 1.0), metallic=0.90, roughness=0.22)
    mat_head = _resolve_mat(mats, [], "Mat_Activity_Headlight_White", (1.0, 0.96, 0.88, 1.0), roughness=0.08, emission_color=(1.0, 0.95, 0.85, 1.0), emission_strength=9.0)
    mat_tail = _resolve_mat(mats, [], "Mat_Activity_Taillight_Red", (0.95, 0.04, 0.02, 1.0), roughness=0.10, emission_color=(1.0, 0.05, 0.02, 1.0), emission_strength=7.5)
    mat_list = [mat_silver, mat_red, mat_glass, mat_dark, mat_steel, mat_head, mat_tail]

    def _c1_ramp(u: float) -> float:
        """C1-continuous 20%-60%-20% rounded-shoulder ramp (max slope = 1.25/L, zero cliff steps)."""
        uc = max(0.0, min(1.0, u))
        if uc <= 0.2:
            return 3.125 * uc * uc
        if uc >= 0.8:
            d = 1.0 - uc
            return 1.0 - 3.125 * d * d
        return 0.125 + 1.25 * (uc - 0.2)

    def _rail_top_z(x, y):
        zb = _terrain_z_at(x, y, z_sampler) + 0.95
        # Smooth C1 approach ramps across X=[-56..+22] and [+44..+116] to Bobylka rail bridge (2.35m)
        if -56.0 <= x <= 116.0 and 265.0 <= y <= 315.0:
            if x < 22.0:
                w = _c1_ramp((x - (-56.0)) / 78.0)
            elif x > 44.0:
                w = _c1_ramp((116.0 - x) / 72.0)
            else:
                w = 1.0
            zb = zb * (1.0 - w) + max(zb, 2.35) * w
        return zb + 0.22  # Exact rail head top matching lakhta_peninsula_paving.py

    # Build dense reversed East->West rail spine (`+X -> -X`) with exact arc-length parameter
    rail_ew = list(reversed(RAIL_ALIGNMENT))
    rail_arc = _polyline_arc_lengths(rail_ew)

    def _x_to_s(x_val: float) -> float:
        for i in range(len(rail_ew) - 1):
            ax, _ = rail_ew[i]
            bx, _ = rail_ew[i + 1]
            if bx <= x_val <= ax or ax <= x_val <= bx:
                denom = (bx - ax) if abs(bx - ax) > 1e-6 else 1e-6
                t = (x_val - ax) / denom
                return rail_arc[i] + t * (rail_arc[i + 1] - rail_arc[i])
        return 0.0

    def _lead_x_at_frame(f: int) -> float:
        if f <= 230:
            return 360.0
        if f <= 450:
            u = (f - 230) / 220.0
            ease = 1.0 - (1.0 - u) ** 2.0
            return 360.0 + (110.0 - 360.0) * ease
        if f <= 560:
            return 110.0
        u = min(1.0, (f - 560) / max(1.0, float(total_frames - 560)))
        ease = u ** 1.25
        return 110.0 + (-480.0 - 110.0) * ease

    kf_frames = sorted(set(list(range(230, total_frames + 1, 10)) + [450, 560, total_frames]))
    car_step = 25.1
    created = []
    for ci in range(5):
        cab_dir = +1 if ci == 0 else (-1 if ci == 4 else 0)
        has_panto = ci in (1, 3)
        mesh = _build_lastochka_car_mesh(ci + 1, mat_list, has_panto, cab_dir)
        obj_name = "SPB_Activity_Lastochka_Train" if ci == 0 else f"SPB_Activity_Lastochka_Car_{ci + 1:02d}"
        obj = bpy.data.objects.new(obj_name, mesh)
        obj["stage"] = 3
        col.objects.link(obj)
        _gate_visibility(obj, total_frames, 230)

        def _car_sample(f, car_off=ci * car_step):
            s_lead = _x_to_s(_lead_x_at_frame(f))
            s_c = max(0.0, s_lead - car_off)
            px, py, yaw = _sample_polyline_at_s(rail_ew, rail_arc, s_c)
            # Sample at actual front/rear bogie trucks (+7.6m / -7.6m) so wheels hug smooth bridge ramps
            px_r, py_r, _ = _sample_polyline_at_s(rail_ew, rail_arc, max(0.0, s_c - 7.6))
            px_f, py_f, _ = _sample_polyline_at_s(rail_ew, rail_arc, min(rail_arc[-1], s_c + 7.6))
            zr = _rail_top_z(px_r, py_r)
            zf = _rail_top_z(px_f, py_f)
            pz = 0.5 * (zr + zf)
            ds = max(1e-3, math.hypot(px_f - px_r, py_f - py_r))
            pitch = -math.atan2(zf - zr, ds)
            return (px, py, pz, yaw, pitch, 0.0)

        _keyframe_spline_motion(obj, _car_sample, kf_frames, interp="LINEAR")
        created.append(obj)
    return created


# ==============================================================================
# 2. ANIMATED "ВИТЯЗЬ-М" 3-SECTION ARTICULATED TRAM
# ==============================================================================

def _build_animated_vityaz_tram(col, mats, total_frames: int, z_sampler) -> bpy.types.Object:
    mat_cobalt = _resolve_mat(mats, ["acs_blue", "exhibition_cobalt_blue"], "Fallback_Vityaz_Cobalt", (0.04, 0.24, 0.58, 1.0), metallic=0.30, roughness=0.22, coat=0.55)
    mat_pearl = _resolve_mat(mats, ["visitor_white_sculpt", "podium"], "Fallback_Vityaz_Pearl", (0.88, 0.89, 0.91, 1.0), metallic=0.10, roughness=0.24, coat=0.45)
    mat_glass = _resolve_mat(mats, ["begovaya_metro_glass", "atrium_clear_glass"], "Fallback_Vityaz_Glass", (0.06, 0.11, 0.16, 1.0), roughness=0.05)
    mat_cabin = _resolve_mat(mats, [], "Mat_Activity_Tram_CabinGlow", (1.0, 0.84, 0.56, 1.0), roughness=0.20, emission_color=(1.0, 0.80, 0.46, 1.0), emission_strength=1.8)
    mat_rubber = _resolve_mat(mats, ["visitor_dark_slot"], "Mat_Activity_Tram_Rubber", (0.05, 0.052, 0.058, 1.0), roughness=0.85)
    mat_steel = _resolve_mat(mats, ["tram_rails_steel", "steel_columns"], "Mat_Activity_Tram_Steel", (0.52, 0.55, 0.58, 1.0), metallic=0.88, roughness=0.24)
    mat_head = _resolve_mat(mats, [], "Mat_Activity_Headlight_White", (1.0, 0.96, 0.88, 1.0), roughness=0.08, emission_color=(1.0, 0.95, 0.85, 1.0), emission_strength=9.0)
    mat_tail = _resolve_mat(mats, [], "Mat_Activity_Taillight_Red", (0.95, 0.04, 0.02, 1.0), roughness=0.10, emission_color=(1.0, 0.05, 0.02, 1.0), emission_strength=7.5)
    mat_amber = _resolve_mat(mats, [], "Mat_Activity_Tram_Dest_Amber", (1.0, 0.72, 0.14, 1.0), roughness=0.15, emission_color=(1.0, 0.68, 0.10, 1.0), emission_strength=4.5)
    mat_list = [mat_cobalt, mat_pearl, mat_glass, mat_cabin, mat_rubber, mat_steel, mat_head, mat_tail, mat_amber]

    # Local coords: +X = forward Eastbound along Savushkina, Z=0.0 = top of tram rail
    bm = bmesh.new()
    prof_low = [(-1.14, 0.18), (-1.25, 0.36), (-1.25, 1.08), (1.25, 1.08), (1.25, 0.36), (1.14, 0.18)]
    prof_mid = [(-1.24, 1.08), (-1.22, 2.46), (-0.98, 2.68), (0.98, 2.68), (1.22, 2.46), (1.24, 1.08)]
    prof_roof = [(-1.08, 2.68), (-0.94, 2.94), (0.94, 2.94), (1.08, 2.68)]

    for sec_x, sec_len in ((-9.1, 8.8), (0.0, 7.2), (9.1, 8.8)):
        x0, x1 = sec_x - sec_len * 0.5, sec_x + sec_len * 0.5
        _loft_closed_sections(bm, [(x0, prof_low), (x1, prof_low)], mat_body=0, mat_cap=4, smooth=True)
        _loft_closed_sections(bm, [(x0 + 0.08, prof_mid), (x1 - 0.08, prof_mid)], mat_body=1, mat_cap=4, smooth=True)
        _loft_closed_sections(bm, [(x0 + 0.20, prof_roof), (x1 - 0.20, prof_roof)], mat_body=0, mat_cap=0, smooth=True)
        # Side panoramic tinted glass + illuminated interior passenger band + dark window mullions
        _add_box(bm, (sec_x, 0.0, 1.82), (sec_len - 0.55, 2.52, 1.06), mat_idx=2)
        _add_box(bm, (sec_x, 0.0, 1.78), (sec_len - 0.75, 2.15, 0.90), mat_idx=3)
        n_mull = max(3, int(sec_len / 1.7))
        for mi in range(n_mull + 1):
            mx = sec_x - (sec_len - 0.7) * 0.5 + (sec_len - 0.7) * (mi / n_mull)
            _add_box(bm, (mx, 0.0, 1.82), (0.12, 2.55, 1.10), mat_idx=4)
        # Bogie frame + 4 steel wheels on 1.524m gauge
        for wx_o in (-sec_len * 0.25, sec_len * 0.25):
            _add_box(bm, (sec_x + wx_o, 0.0, 0.16), (1.75, 1.82, 0.22), mat_idx=4)
            for rg in (-0.762, 0.762):
                _add_wheel_with_rim(bm, (sec_x + wx_o, rg, 0.22), radius=0.22, width=0.11, mat_tire=5, mat_rim=4, segments=12)

    # Corrugated articulation bellows (`гармошка`) between the 3 sections
    for bx in (-4.4, 4.4):
        _add_box(bm, (bx, 0.0, 1.48), (1.16, 2.34, 2.42), mat_idx=4)

    # Aerodynamic sloped front (+13.5m) & rear (-13.5m) cab noses, LED headlights, taillights & route board
    for dir_s in (+1.0, -1.0):
        xb = dir_s * 13.5
        nose_s = [
            (xb, prof_low),
            (xb + dir_s * 0.75, [(-0.96, 0.24), (-1.08, 0.42), (-1.04, 1.06), (1.04, 1.06), (1.08, 0.42), (0.96, 0.24)]),
        ]
        if dir_s < 0:
            nose_s = list(reversed(nose_s))
        _loft_closed_sections(bm, nose_s, mat_body=0, mat_cap=0, smooth=True)
        _add_box(bm, (xb + dir_s * 0.22, 0.0, 1.75), (0.38, 2.26, 1.32), pitch=dir_s * 0.20, mat_idx=2)
        _add_box(bm, (xb + dir_s * 0.14, 0.0, 2.50), (0.14, 1.16, 0.22), mat_idx=8)
        lt_idx = 6 if dir_s > 0 else 7
        for ly in (-0.86, 0.86):
            _add_box(bm, (xb + dir_s * 0.76, ly, 0.72), (0.10, 0.32, 0.18), mat_idx=lt_idx)

    # Single-arm raised pantograph reaching local Z = 5.43m (`z_rail_top + 5.43 = z_gnd + 5.65m` wire)
    px = 9.2
    _add_strut(bm, (px, 0.0, 2.94), (px - 1.10, 0.0, 4.20), radius=0.04, segments=6, mat_idx=5)
    _add_strut(bm, (px - 1.10, 0.0, 4.20), (px + 0.15, 0.0, 5.41), radius=0.035, segments=6, mat_idx=5)
    _add_box(bm, (px + 0.15, 0.0, 5.43), (0.28, 1.38, 0.05), mat_idx=5)

    obj = _finalize_mesh_object(
        bm, "SPB_Activity_Vityaz_Tram", "Mesh_SPB_Activity_Vityaz_Tram",
        col, mat_list, smooth_mats=(0, 1, 5),
    )
    _gate_visibility(obj, total_frames, 230)

    # Path along Savushkina Track 1 (`v = +14.5m` from `(1382.7, 180.3)`, heading `SAVUSHKINA_YAW`)
    ox, oy = BEGOVAYA_INTERSECTION_XY
    v_track = 14.5

    def _u_at_frame(f: int) -> float:
        if f <= 230:
            return -228.0
        if f <= 560:
            t = (f - 230) / 330.0
            ease = 1.0 - (1.0 - t) ** 1.8
            return -228.0 + (-26.0 - (-228.0)) * ease
        if f <= 680:
            return -26.0
        t = min(1.0, (f - 680) / max(1.0, float(total_frames - 680)))
        ease = t ** 1.35
        return -26.0 + (260.0 - (-26.0)) * ease

    def _tram_sample(f: int):
        u = _u_at_frame(f)
        tx = ox + u * SAV_UX + v_track * SAV_VX
        ty = oy + u * SAV_UY + v_track * SAV_VY
        tz = _terrain_z_at(tx, ty, z_sampler) + 0.220
        return (tx, ty, tz, SAVUSHKINA_YAW, 0.0, 0.0)

    kf_frames = sorted(set(list(range(230, total_frames + 1, 15)) + [560, 680, total_frames]))
    _keyframe_spline_motion(obj, _tram_sample, kf_frames, interp="LINEAR")
    return obj


# ==============================================================================
# 3. 74 ANIMATED PHOTO-DETAIL ROAD VEHICLES (64 CARS/TAXIS/VANS + 10 BUSES)
# ==============================================================================

def _animate_emission_strength(mat, keyframes_val):
    """Keyframes Principled BSDF Emission Strength across day->dusk->night (`f=1..1440`)."""
    if not mat or not mat.use_nodes or not mat.node_tree:
        return
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None or "Emission Strength" not in bsdf.inputs:
        return
    inp = bsdf.inputs["Emission Strength"]
    if mat.node_tree.animation_data:
        mat.node_tree.animation_data_clear()
    for f, val in keyframes_val:
        inp.default_value = float(val)
        inp.keyframe_insert("default_value", frame=int(f))
    if mat.node_tree.animation_data and mat.node_tree.animation_data.action:
        for fc in _get_action_fcurves(mat.node_tree.animation_data.action):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"


def _add_oriented_beam(bm, p0, p1, w: float, h: float, mat_idx: int, smooth: bool = False):
    """Creates a rectangular structural beam oriented from `p0` to `p1` (pillars, rails, wipers, stanchions)."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    dv = v1 - v0
    ln = max(1e-4, dv.length)
    rot = dv.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    mtx = Matrix.Translation((v0 + v1) * 0.5) @ rot @ Matrix.Diagonal((w, h, ln, 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mtx)
    _assign_mat_verts(ret["verts"], mat_idx, smooth=smooth)
    return ret["verts"]


def _build_clear_lens_mat(name: str = "Mat_Activity_Veh_ClearLens"):
    """Crystal-clear optical headlight outer glass lens (`0 TEX_IMAGE`, `Transmission=0.95, IOR=1.52`)."""
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.98, 0.99, 1.0, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.015
        bsdf.inputs["IOR"].default_value = 1.52
        if "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = 0.95
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 1.0
            bsdf.inputs["Coat Roughness"].default_value = 0.01
    return mat


def _build_ruby_lens_mat(name: str = "Mat_Activity_Veh_RubyLens"):
    """Translucent ruby optical taillight outer glass lens (`0 TEX_IMAGE`, `Transmission=0.82, IOR=1.52`)."""
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.58, 0.010, 0.014, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.025
        bsdf.inputs["IOR"].default_value = 1.52
        if "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = 0.82
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 1.0
            bsdf.inputs["Coat Roughness"].default_value = 0.02
    return mat


def _build_quad_fuselage_bm(
    stations_x_halfprof,
    mat_idx: int,
    crease_u=None,
    crease_ring=None,
    cap_dx_rear: float = 0.048,
    cap_dx_front: float = 0.068,
    cap_scale_rear=(0.86, 0.84),
    cap_scale_front=(0.82, 0.80),
):
    """
    Constructs a 100% pure all-quad closed manifold SubD control cage from longitudinal `(x, half_prof_N)` stations.
    Each half-profile has `N` `(y >= 0, z)` points bottom-to-top; mirrored to `2*N` points around the cross-section
    with smooth rounded pure-quad tapered concentric front & rear caps and selective `crease_edge` weights.
    """
    bm = bmesh.new()
    crease_layer = bm.edges.layers.float.new("crease_edge")
    crease_u = crease_u or {}
    crease_ring = crease_ring or {}

    def _make_ring(x_val, half_prof):
        pts = [(-y, z) for (y, z) in half_prof] + [(+y, z) for (y, z) in reversed(half_prof)]
        return [bm.verts.new((x_val, py, pz)) for (py, pz) in pts]

    x0, hp0 = stations_x_halfprof[0]
    z0_mid = 0.5 * (hp0[0][1] + hp0[-1][1])
    hp_rear_cap = [(y * cap_scale_rear[0], z0_mid + (z - z0_mid) * cap_scale_rear[1]) for (y, z) in hp0]

    xn, hpn = stations_x_halfprof[-1]
    zn_mid = 0.5 * (hpn[0][1] + hpn[-1][1])
    hp_front_cap = [(y * cap_scale_front[0], zn_mid + (z - zn_mid) * cap_scale_front[1]) for (y, z) in hpn]

    all_stations = [(x0 - cap_dx_rear, hp_rear_cap)] + list(stations_x_halfprof) + [(xn + cap_dx_front, hp_front_cap)]
    rings = [_make_ring(xv, hp) for (xv, hp) in all_stations]
    m = len(rings[0])

    for ri in range(len(rings) - 1):
        ra, rb = rings[ri], rings[ri + 1]
        for k in range(m):
            kn = (k + 1) % m
            f = bm.faces.new((ra[k], ra[kn], rb[kn], rb[k]))
            f.material_index = mat_idx
            f.smooth = True

    # Pure-quad front & rear caps (zero triangles, zero N-gons)
    r_rear = rings[0]
    for k in range(m // 2 - 1):
        f = bm.faces.new((r_rear[k], r_rear[k + 1], r_rear[m - 2 - k], r_rear[m - 1 - k]))
        f.material_index = mat_idx
        f.smooth = True
    r_front = rings[-1]
    for k in range(m // 2 - 1):
        f = bm.faces.new((r_front[k], r_front[m - 1 - k], r_front[m - 2 - k], r_front[k + 1]))
        f.material_index = mat_idx
        f.smooth = True

    bm.edges.ensure_lookup_table()
    for ri in range(len(rings)):
        r_cur = rings[ri]
        c_ring_val = crease_ring.get(ri - 1, 0.0)
        if c_ring_val > 0.0:
            for k in range(m):
                e = bm.edges.get((r_cur[k], r_cur[(k + 1) % m]))
                if e is not None:
                    e[crease_layer] = max(e[crease_layer], c_ring_val)
        if ri < len(rings) - 1:
            r_nxt = rings[ri + 1]
            for u_idx, c_val in crease_u.items():
                for ku in (u_idx, m - 1 - u_idx):
                    e = bm.edges.get((r_cur[ku], r_nxt[ku]))
                    if e is not None:
                        e[crease_layer] = max(e[crease_layer], c_val)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _make_rounded_box_cutter_bm(center, size, mat_idx: int, pitch: float = 0.0, yaw: float = 0.0, bevel_w: float = 0.06, segs: int = 3):
    """Creates a clean manifold beveled-box cutter bmesh (prevents jagged Boolean corners on window/grille cutouts)."""
    bm = bmesh.new()
    rot = Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(pitch, 4, "Y")
    mtx = Matrix.Translation(center) @ rot @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mtx)
    if bevel_w > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_w, segments=segs, affect="EDGES", clamp_overlap=True)
    for f in bm.faces:
        f.material_index = mat_idx
        f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _make_contoured_greenhouse_cutter_bm(xz_loop, y_half: float, mat_idx: int, bevel_w: float = 0.045, segs: int = 3):
    """
    Creates a clean manifold contoured aerodynamic side-window (DLO) cutter extruded across `[-y_half, +y_half]`,
    following the exact raked A-pillar, curved roofline cantrail, and fastback C-pillar / Hofmeister kink.
    """
    bm = bmesh.new()
    n = len(xz_loop)
    v_neg = [bm.verts.new((px, -y_half, pz)) for (px, pz) in xz_loop]
    v_pos = [bm.verts.new((px, +y_half, pz)) for (px, pz) in xz_loop]
    bm.faces.new(v_neg)
    bm.faces.new(list(reversed(v_pos)))
    for i in range(n):
        inext = (i + 1) % n
        bm.faces.new((v_neg[i], v_pos[i], v_pos[inext], v_neg[inext]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel_w > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_w, segments=segs, affect="EDGES", clamp_overlap=True)
    for f in bm.faces:
        f.material_index = mat_idx
        f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _bake_subd_with_booleans(bm_cage, mat_list, cutters=(), subsurf_levels: int = 2):
    """
    Runs Blender native `SUBSURF(levels=subsurf_levels)` + sequential non-overlapping `BOOLEAN(DIFFERENCE, EXACT)`
    modifiers on a temporary manifold object and returns a clean evaluated `bmesh` (zero temp debris).
    """
    tmp_objs = []
    tmp_meshes = []
    scene = bpy.context.scene
    try:
        m_body = bpy.data.meshes.new("_Tmp_SubD_Body")
        bm_cage.to_mesh(m_body)
        bm_cage.free()
        for mat in mat_list:
            m_body.materials.append(mat)
        if len(m_body.polygons) > 0:
            m_body.polygons.foreach_set("use_smooth", [True] * len(m_body.polygons))
        o_body = bpy.data.objects.new("_Tmp_SubD_Body", m_body)
        scene.collection.objects.link(o_body)
        tmp_objs.append(o_body)
        tmp_meshes.append(m_body)

        if subsurf_levels > 0:
            mod_s = o_body.modifiers.new("SubD", "SUBSURF")
            mod_s.levels = subsurf_levels
            mod_s.render_levels = subsurf_levels

        for ci, (bm_cut, smooth_cut) in enumerate(cutters):
            m_cut = bpy.data.meshes.new(f"_Tmp_Cut_{ci}")
            bm_cut.to_mesh(m_cut)
            bm_cut.free()
            for mat in mat_list:
                m_cut.materials.append(mat)
            if len(m_cut.polygons) > 0:
                m_cut.polygons.foreach_set("use_smooth", [smooth_cut] * len(m_cut.polygons))
            o_cut = bpy.data.objects.new(f"_Tmp_Cut_{ci}", m_cut)
            scene.collection.objects.link(o_cut)
            tmp_objs.append(o_cut)
            tmp_meshes.append(m_cut)

            mod_b = o_body.modifiers.new(f"Cut_{ci}", "BOOLEAN")
            mod_b.operation = "DIFFERENCE"
            mod_b.solver = "EXACT"
            mod_b.object = o_cut

        dg = bpy.context.evaluated_depsgraph_get()
        eval_obj = o_body.evaluated_get(dg)
        me_eval = bpy.data.meshes.new_from_object(eval_obj)
        bm_out = bmesh.new()
        bm_out.from_mesh(me_eval)
        bpy.data.meshes.remove(me_eval)
        return bm_out
    finally:
        for o in tmp_objs:
            bpy.data.objects.remove(o, do_unlink=True)
        for m in tmp_meshes:
            if m.users == 0:
                bpy.data.meshes.remove(m)


def _merge_bm_into(bm_dst, bm_src):
    """Appends all geometry & material indices from `bm_src` into `bm_dst` and frees `bm_src`."""
    m_tmp = bpy.data.meshes.new("_Tmp_Merge")
    bm_src.to_mesh(m_tmp)
    bm_src.free()
    bm_dst.from_mesh(m_tmp)
    bpy.data.meshes.remove(m_tmp)


def _add_subd_surface_grid(bm_dst, grid_xyz, mat_idx: int, mat_list, levels: int = 2, solidify: float = 0.0, crease_border: float = 0.85):
    """Builds a smooth `SUBSURF(levels)` curved surface (glass pane, aerodynamic HVAC fairing) with optional `SOLIDIFY`."""
    bm_s = bmesh.new()
    cl = bm_s.edges.layers.float.new("crease_edge")
    nu = len(grid_xyz)
    nv = len(grid_xyz[0])
    vgrid = [[bm_s.verts.new(grid_xyz[i][j]) for j in range(nv)] for i in range(nu)]
    for i in range(nu - 1):
        for j in range(nv - 1):
            f = bm_s.faces.new((vgrid[i][j], vgrid[i + 1][j], vgrid[i + 1][j + 1], vgrid[i][j + 1]))
            f.material_index = mat_idx
            f.smooth = True
    if crease_border > 0.0:
        for e in bm_s.edges:
            if len(e.link_faces) == 1:
                e[cl] = crease_border
    bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)

    scene = bpy.context.scene
    m_tmp = bpy.data.meshes.new("_Tmp_Surf")
    bm_s.to_mesh(m_tmp)
    bm_s.free()
    for mat in mat_list:
        m_tmp.materials.append(mat)
    if len(m_tmp.polygons) > 0:
        m_tmp.polygons.foreach_set("use_smooth", [True] * len(m_tmp.polygons))
    o_tmp = bpy.data.objects.new("_Tmp_Surf", m_tmp)
    scene.collection.objects.link(o_tmp)
    try:
        mod_sub = o_tmp.modifiers.new("Sub", "SUBSURF")
        mod_sub.levels = levels
        mod_sub.render_levels = levels
        if solidify > 0.0:
            mod_sol = o_tmp.modifiers.new("Sol", "SOLIDIFY")
            mod_sol.thickness = solidify
            mod_sol.offset = -1.0
        dg = bpy.context.evaluated_depsgraph_get()
        me_eval = bpy.data.meshes.new_from_object(o_tmp.evaluated_get(dg))
        bm_dst.from_mesh(me_eval)
        bpy.data.meshes.remove(me_eval)
    finally:
        bpy.data.objects.remove(o_tmp, do_unlink=True)
        bpy.data.meshes.remove(m_tmp)


def _add_wheel_cutters_bm(wheels, y_outer_fn, well_depth: float, mat_liner: int, segs: int = 48):
    """Creates `4` non-overlapping `48`-seg cylindrical wheel-arch cutters for `BOOLEAN(DIFFERENCE)`."""
    bm = bmesh.new()
    for wx, z_hub, r_arch in wheels:
        y_out = y_outer_fn(wx)
        for side in (-1.0, 1.0):
            y_in = side * (y_out - well_depth)
            y_ext = side * (y_out + 0.30)
            ymid = 0.5 * (y_in + y_ext)
            depth = abs(y_ext - y_in)
            mtx = Matrix.Translation((wx, ymid, z_hub)) @ Matrix.Rotation(math.pi * 0.5, 4, "X")
            ret = bmesh.ops.create_cone(
                bm, cap_ends=True, cap_tris=False, segments=segs,
                radius1=r_arch, radius2=r_arch, depth=depth, matrix=mtx,
            )
            _assign_mat_verts(ret["verts"], mat_liner, smooth=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _add_fender_arch_lip(bm, wx: float, side_sign: float, y_outer: float, z_hub: float, r_arch: float, lip_w: float, lip_out: float, mat_idx: int, segs: int = 32):
    """Adds a smooth `32`-seg rolled semicircular fender flare / matte SUV/van cladding arch around a Boolean wheel cutout."""
    prof = [
        (r_arch - 0.008, y_outer - side_sign * 0.025),
        (r_arch + lip_w * 0.20, y_outer + side_sign * lip_out),
        (r_arch + lip_w * 0.72, y_outer + side_sign * (lip_out * 0.85)),
        (r_arch + lip_w, y_outer - side_sign * 0.006),
    ]
    rings = []
    for rp, yf in prof:
        ring = []
        for i in range(segs + 1):
            a = -0.06 + (math.pi + 0.12) * i / segs
            ring.append(bm.verts.new((wx + rp * math.cos(a), yf, z_hub + rp * math.sin(a))))
        rings.append(ring)
    for ri in range(len(rings) - 1):
        ra, rb = rings[ri], rings[ri + 1]
        for i in range(segs):
            verts = (ra[i], ra[i + 1], rb[i + 1], rb[i]) if side_sign > 0 else (ra[i + 1], ra[i], rb[i], rb[i + 1])
            f = bm.faces.new(verts)
            f.material_index = mat_idx
            f.smooth = True


def _add_cad_wheel(
    bm,
    center,
    r_tire: float,
    w_tire: float,
    side_sign: float,
    mat_tire: int,
    mat_rim: int,
    mat_rotor: int,
    mat_caliper: int,
    mat_piano: int,
    style: str = "y_spoke",
    segs: int = 36,
):
    """Showroom CAD wheel (`~720-900` faces/wheel): 36-seg 10-pt tire + concave 10-spoke Y-alloy / commercial / bus hub + lug nuts + rotor & caliper."""
    cx, cy, cz = center
    hw = 0.5 * w_tire
    r_rim = r_tire * (0.67 if style == "y_spoke" else (0.60 if style == "commercial" else 0.54))
    r_hub = r_rim * 0.28

    tire_prof = [
        (r_rim * 0.96, -hw * 0.74),
        (r_tire * 0.88, -hw * 0.97),
        (r_tire * 0.97, -hw * 0.94),
        (r_tire * 0.998, -hw * 0.72),
        (r_tire, -hw * 0.24),
        (r_tire,  hw * 0.24),
        (r_tire * 0.998, hw * 0.72),
        (r_tire * 0.97, hw * 0.96),
        (r_tire * 0.87, hw * 1.00),
        (r_rim * 0.99, hw * 0.80),
    ]
    tire_rings = []
    for rp, y_off in tire_prof:
        wy = cy + side_sign * y_off
        tire_rings.append([bm.verts.new((cx + rp * math.cos(2.0 * math.pi * i / segs), wy, cz + rp * math.sin(2.0 * math.pi * i / segs))) for i in range(segs)])
    for ri in range(len(tire_rings) - 1):
        ra, rb = tire_rings[ri], tire_rings[ri + 1]
        for i in range(segs):
            inext = (i + 1) % segs
            verts = (ra[i], ra[inext], rb[inext], rb[i]) if side_sign > 0 else (ra[inext], ra[i], rb[i], rb[inext])
            f = bm.faces.new(verts)
            f.material_index = mat_tire
            f.smooth = True

    if style == "bus_rear":
        rim_prof = [
            (r_rim * 0.99, hw * 0.80),
            (r_rim * 0.88, hw * 0.72),
            (r_rim * 0.82, -hw * 0.35),
            (r_hub * 1.25, -hw * 0.32),
            (r_hub * 1.15, hw * 0.28),
            (0.02, hw * 0.32),
        ]
    elif style == "bus_front":
        rim_prof = [
            (r_rim * 0.99, hw * 0.80),
            (r_rim * 0.86, hw * 0.76),
            (r_rim * 0.72, hw * 0.88),
            (r_hub * 1.15, hw * 0.94),
            (0.02, hw * 0.96),
        ]
    else:
        rim_prof = [
            (r_rim * 0.99, hw * 0.80),
            (r_rim * 0.91, hw * 0.76),
            (r_rim * 0.87, hw * 0.14),
            (r_hub * 1.18, hw * 0.18),
        ]

    rim_rings = []
    for rp, y_off in rim_prof:
        wy = cy + side_sign * y_off
        rim_rings.append([bm.verts.new((cx + rp * math.cos(2.0 * math.pi * i / segs), wy, cz + rp * math.sin(2.0 * math.pi * i / segs))) for i in range(segs)])
    for ri in range(len(rim_rings) - 1):
        ra, rb = rim_rings[ri], rim_rings[ri + 1]
        for i in range(segs):
            inext = (i + 1) % segs
            verts = (ra[i], ra[inext], rb[inext], rb[i]) if side_sign > 0 else (ra[inext], ra[i], rb[i], rb[inext])
            f = bm.faces.new(verts)
            f.material_index = mat_rim
            f.smooth = True

    if style == "y_spoke":
        # Showroom 5-spoke split-star machined bright alloy wheel (`car_alloy_wheel`) w/ recessed center hub & 5 chrome lug bolts
        y_hub = cy + side_sign * (hw * 0.42)
        y_mid = cy + side_sign * (hw * 0.64)
        y_out = cy + side_sign * (hw * 0.78)
        for sp in range(5):
            a0 = 2.0 * math.pi * sp / 5.0 + 0.18
            # Primary tapered bright 5-spoke star blade + sleek twin-split outer tips
            p_hub = (cx + r_hub * 0.68 * math.cos(a0), y_hub, cz + r_hub * 0.68 * math.sin(a0))
            p_fork = (cx + r_rim * 0.50 * math.cos(a0), y_mid, cz + r_rim * 0.50 * math.sin(a0))
            _add_oriented_beam(bm, p_hub, p_fork, r_rim * 0.145, 0.028, mat_rim, smooth=True)
            for da in (-0.19, 0.19):
                p_rim = (cx + r_rim * 0.94 * math.cos(a0 + da), y_out, cz + r_rim * 0.94 * math.sin(a0 + da))
                _add_oriented_beam(bm, p_fork, p_rim, r_rim * 0.088, 0.024, mat_rim, smooth=True)
            al = a0 + math.pi / 5.0
            mtx_lug = Matrix.Translation((cx + r_hub * 0.68 * math.cos(al), y_hub + side_sign * 0.018, cz + r_hub * 0.68 * math.sin(al))) @ Matrix.Rotation(math.pi * 0.5, 4, "X")
            _assign_mat_verts(bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.013, radius2=0.011, depth=0.028, matrix=mtx_lug)["verts"], mat_rim)
        mtx_cap_ring = Matrix.Translation((cx, y_hub + side_sign * 0.008, cz)) @ Matrix.Rotation(math.pi * 0.5, 4, "X")
        _assign_mat_verts(bmesh.ops.create_cone(bm, cap_ends=True, segments=18, radius1=r_hub * 0.56, radius2=r_hub * 0.52, depth=0.042, matrix=mtx_cap_ring)["verts"], mat_rim, smooth=True)
        mtx_cap = Matrix.Translation((cx, y_hub + side_sign * 0.018, cz)) @ Matrix.Rotation(math.pi * 0.5, 4, "X")
        _assign_mat_verts(bmesh.ops.create_cone(bm, cap_ends=True, segments=18, radius1=r_hub * 0.44, radius2=r_hub * 0.42, depth=0.036, matrix=mtx_cap)["verts"], mat_piano, smooth=True)
    elif style == "commercial":
        # Heavy-duty 5-spoke machined alloy commercial wheel (`car_alloy_wheel`)
        y_hub = cy + side_sign * (hw * 0.48)
        y_out = cy + side_sign * (hw * 0.77)
        for sp in range(5):
            a = 2.0 * math.pi * sp / 5.0 + 0.15
            _add_oriented_beam(bm, (cx + r_hub * 0.70 * math.cos(a), y_hub, cz + r_hub * 0.70 * math.sin(a)), (cx + r_rim * 0.93 * math.cos(a), y_out, cz + r_rim * 0.93 * math.sin(a)), r_rim * 0.19, 0.034, mat_rim, smooth=True)
            al = a + math.pi / 5.0
            mtx_lug = Matrix.Translation((cx + r_hub * 0.72 * math.cos(al), y_hub + side_sign * 0.022, cz + r_hub * 0.72 * math.sin(al))) @ Matrix.Rotation(math.pi * 0.5, 4, "X")
            _assign_mat_verts(bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.015, radius2=0.013, depth=0.030, matrix=mtx_lug)["verts"], mat_rim)
        mtx_cap = Matrix.Translation((cx, y_hub + side_sign * 0.012, cz)) @ Matrix.Rotation(math.pi * 0.5, 4, "X")
        _assign_mat_verts(bmesh.ops.create_cone(bm, cap_ends=True, segments=18, radius1=r_hub * 0.58, radius2=r_hub * 0.52, depth=0.06, matrix=mtx_cap)["verts"], mat_piano, smooth=True)
    else:
        y_lugs = cy + side_sign * (hw * (0.91 if style == "bus_front" else 0.05))
        r_lug_ring = r_hub * (1.28 if style == "bus_front" else 1.15)
        for sp in range(10):
            a = 2.0 * math.pi * sp / 10.0
            mtx_lug = Matrix.Translation((cx + r_lug_ring * math.cos(a), y_lugs, cz + r_lug_ring * math.sin(a))) @ Matrix.Rotation(math.pi * 0.5, 4, "X")
            _assign_mat_verts(bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.016, radius2=0.014, depth=0.038, matrix=mtx_lug)["verts"], mat_rim)
            if style == "bus_front":
                mtx_sl = Matrix.Translation((cx + r_rim * 0.68 * math.cos(a), cy + side_sign * (hw * 0.85), cz + r_rim * 0.68 * math.sin(a))) @ Matrix.Rotation(math.pi * 0.5, 4, "X")
                _assign_mat_verts(bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.028, radius2=0.028, depth=0.02, matrix=mtx_sl)["verts"], mat_piano)

    if style in ("y_spoke", "commercial"):
        mtx_rot = Matrix.Translation((cx, cy + side_sign * (hw * 0.08), cz)) @ Matrix.Rotation(math.pi * 0.5, 4, "X")
        _assign_mat_verts(bmesh.ops.create_cone(bm, cap_ends=True, segments=28, radius1=r_rim * 0.78, radius2=r_rim * 0.78, depth=0.030, matrix=mtx_rot)["verts"], mat_rotor, smooth=True)
        cal_a = 2.45
        _add_box(bm, (cx + r_rim * 0.60 * math.cos(cal_a), cy + side_sign * (hw * 0.16), cz + r_rim * 0.60 * math.sin(cal_a)), (r_rim * 0.25, 0.062, r_rim * 0.36), pitch=cal_a, mat_idx=mat_caliper, smooth=True)


def _add_car_seat(bm, sx: float, sy: float, z_base: float, width: float, mat_seat: int, back_h: float = 0.56):
    _add_box(bm, (sx + 0.06, sy, z_base + 0.07), (0.45, width, 0.13), pitch=0.06, mat_idx=mat_seat, smooth=True)
    _add_box(bm, (sx - 0.14, sy, z_base + 0.09 + back_h * 0.48), (0.14, width * 0.94, back_h), pitch=-0.22, mat_idx=mat_seat, smooth=True)
    _add_box(bm, (sx - 0.21, sy, z_base + 0.09 + back_h + 0.09), (0.10, width * 0.48, 0.18), pitch=-0.12, mat_idx=mat_seat, smooth=True)


def _add_steering_wheel(bm, sx: float, sy: float, sz: float, radius: float, mat_wheel: int):
    _add_oriented_beam(bm, (sx + 0.18, sy, sz - 0.10), (sx, sy, sz), 0.055, 0.055, mat_wheel, smooth=True)
    rot = Matrix.Translation((sx, sy, sz)) @ Matrix.Rotation(-0.38, 4, "Y")
    segs = 20
    r_in = radius - 0.022
    r_out = radius
    ring_f, ring_b, ring_if, ring_ib = [], [], [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        ring_f.append(bm.verts.new(rot @ Vector((0.015, r_out * ca, r_out * sa))))
        ring_b.append(bm.verts.new(rot @ Vector((-0.015, r_out * ca, r_out * sa))))
        ring_if.append(bm.verts.new(rot @ Vector((0.015, r_in * ca, r_in * sa))))
        ring_ib.append(bm.verts.new(rot @ Vector((-0.015, r_in * ca, r_in * sa))))
    for i in range(segs):
        inext = (i + 1) % segs
        for quad in (
            (ring_f[i], ring_f[inext], ring_b[inext], ring_b[i]),
            (ring_b[i], ring_b[inext], ring_ib[inext], ring_ib[i]),
            (ring_ib[i], ring_ib[inext], ring_if[inext], ring_if[i]),
            (ring_if[i], ring_if[inext], ring_f[inext], ring_f[i]),
        ):
            f = bm.faces.new(quad)
            f.material_index = mat_wheel
            f.smooth = True
    for a_sp in (0.0, math.pi, -math.pi * 0.5):
        p0 = rot @ Vector((0.0, 0.0, 0.0))
        p1 = rot @ Vector((0.0, r_in * math.cos(a_sp), r_in * math.sin(a_sp)))
        _add_oriented_beam(bm, p0, p1, 0.026, 0.022, mat_wheel, smooth=True)


def _add_recessed_multi_slat_grille(
    bm,
    x_front: float,
    z_mid: float,
    w_y: float,
    h_z: float,
    bow_x: float,
    n_slats: int,
    mat_frame: int,
    mat_slat: int,
    mat_emblem: int,
    mat_back: int,
    honeycomb: bool = True,
):
    """Recessed curved automotive grille w/ bright metallic bevel surround, dark diamond-honeycomb lattice & central emblem."""
    segs = 8
    hw = 0.5 * w_y
    hh = 0.5 * h_z
    # Curved matte-dark radiator backing recessed behind mesh
    for i in range(segs):
        t0, t1 = -1.0 + 2.0 * i / segs, -1.0 + 2.0 * (i + 1) / segs
        tm = 0.5 * (t0 + t1)
        xb = x_front + bow_x * (1.0 - tm * tm) - 0.038
        _add_box(bm, (xb, tm * hw, z_mid), (0.036, (w_y / segs) * 1.05, h_z * 0.94), yaw=-tm * 0.24, mat_idx=mat_back)
    if honeycomb:
        # Crisscrossing dark honeycomb diagonal ribs + slim horizontal center accent bar
        n_diag = 9
        for di in range(-n_diag, n_diag + 1):
            y_base = di * (w_y / (n_diag * 1.45))
            for sgn in (-1.0, 1.0):
                y0 = max(-hw * 0.93, min(hw * 0.93, y_base - sgn * hh * 0.85))
                y1 = max(-hw * 0.93, min(hw * 0.93, y_base + sgn * hh * 0.85))
                if abs(y1 - y0) < 0.03:
                    continue
                t0 = y0 / hw
                t1 = y1 / hw
                z0 = z_mid - hh * 0.88 if sgn > 0 else z_mid + hh * 0.88
                z1 = z_mid + hh * 0.88 if sgn > 0 else z_mid - hh * 0.88
                # Clamp z endpoints if y was clamped at grille edge
                if abs(y_base - sgn * hh * 0.85) > hw * 0.93:
                    frac = (y0 - (y_base - sgn * hh * 0.85)) / max(1e-4, 2.0 * sgn * hh * 0.85)
                    z0 = z0 + (z1 - z0) * max(0.0, min(1.0, frac))
                if abs(y_base + sgn * hh * 0.85) > hw * 0.93:
                    frac = ((y_base + sgn * hh * 0.85) - y1) / max(1e-4, 2.0 * sgn * hh * 0.85)
                    z1 = z1 - (z1 - z0) * max(0.0, min(1.0, frac))
                x0 = x_front + bow_x * (1.0 - t0 * t0) - 0.008
                x1 = x_front + bow_x * (1.0 - t1 * t1) - 0.008
                _add_oriented_beam(bm, (x0, y0, z0), (x1, y1, z1), 0.011, 0.018, mat_slat, smooth=False)
        # Subtle bright upper signature wing inside grille
        for i in range(segs):
            t0, t1 = -1.0 + 2.0 * i / segs, -1.0 + 2.0 * (i + 1) / segs
            tm = 0.5 * (t0 + t1)
            xs = x_front + bow_x * (1.0 - tm * tm) + 0.004
            _add_box(bm, (xs, tm * hw * 0.92, z_mid + hh * 0.14), (0.022, (w_y / segs) * 1.02, 0.012), yaw=-tm * 0.24, mat_idx=mat_frame, smooth=True)
    else:
        for si in range(n_slats):
            tz = -0.78 + 1.56 * si / max(1, n_slats - 1)
            zs = z_mid + tz * hh
            for i in range(segs):
                t0, t1 = -1.0 + 2.0 * i / segs, -1.0 + 2.0 * (i + 1) / segs
                tm = 0.5 * (t0 + t1)
                xs = x_front + bow_x * (1.0 - tm * tm)
                _add_box(bm, (xs, tm * hw * 0.94, zs), (0.040, (w_y / segs) * 1.02, 0.015), yaw=-tm * 0.24, mat_idx=mat_slat)
    # Sculpted curved metallic grille surround frame (upper, lower & chamfered hexagonal sides)
    for sz in (-hh, +hh):
        for i in range(segs):
            t0, t1 = -1.0 + 2.0 * i / segs, -1.0 + 2.0 * (i + 1) / segs
            tm = 0.5 * (t0 + t1)
            xs = x_front + bow_x * (1.0 - tm * tm) + 0.008
            _add_box(bm, (xs, tm * hw, z_mid + sz), (0.034, (w_y / segs) * 1.08, 0.022), yaw=-tm * 0.24, mat_idx=mat_frame, smooth=True)
    for sy in (-hw, +hw):
        _add_box(bm, (x_front + 0.004, sy, z_mid), (0.034, 0.022, h_z + 0.018), yaw=-math.copysign(0.24, sy), mat_idx=mat_frame, smooth=True)
    # Central chrome brand medallion ring + dark inner boss
    mtx_e = Matrix.Translation((x_front + bow_x + 0.016, 0.0, z_mid + 0.012)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
    _assign_mat_verts(bmesh.ops.create_cone(bm, cap_ends=True, segments=18, radius1=0.054, radius2=0.050, depth=0.018, matrix=mtx_e)["verts"], mat_emblem, smooth=True)
    mtx_ei = Matrix.Translation((x_front + bow_x + 0.021, 0.0, z_mid + 0.012)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
    _assign_mat_verts(bmesh.ops.create_cone(bm, cap_ends=True, segments=18, radius1=0.038, radius2=0.036, depth=0.014, matrix=mtx_ei)["verts"], mat_slat, smooth=True)


def _add_optical_headlight(bm, x_pos: float, y_pos: float, z_pos: float, w_y: float, h_z: float, yaw: float, mat_bucket: int, mat_rim: int, mat_led: int, mat_amber: int, mat_clear_lens: int, is_vertical: bool = False):
    """Sleek flush-integrated modern dual-projector LED DRL headlamp assembly w/ signature light-guide eyebrow & crystal outer lens."""
    rot = Matrix.Rotation(yaw, 4, "Z")
    c = Vector((x_pos, y_pos, z_pos))
    side = 1.0 if y_pos >= 0.0 else -1.0

    def _p(dx, dy, dz):
        return c + rot @ Vector((dx, dy, dz))

    # Recessed dark optical housing bucket (sits flush inside curved fender corner)
    _add_box(bm, _p(-0.028, 0.0, 0.0), (0.072, w_y, h_z), yaw=yaw, mat_idx=mat_bucket, smooth=True)
    offs = [(0.0, -h_z * 0.22), (0.0, +h_z * 0.22)] if is_vertical else [(-side * w_y * 0.20, 0.008), (+side * w_y * 0.18, 0.010)]
    pr = min(w_y, h_z) * 0.27
    for dy, dz in offs:
        mtx_b = Matrix.Translation(_p(0.004, dy, dz)) @ rot @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
        _assign_mat_verts(bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=pr * 1.18, radius2=pr * 1.06, depth=0.028, matrix=mtx_b)["verts"], mat_rim, smooth=True)
        mtx_l = Matrix.Translation(_p(0.014, dy, dz)) @ rot @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
        _assign_mat_verts(bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=pr * 0.80, radius2=pr * 0.74, depth=0.018, matrix=mtx_l)["verts"], mat_led, smooth=True)
    # Crisp signature LED DRL lower blade + swept upper eyebrow
    _add_box(bm, _p(0.018, 0.0, -h_z * 0.34), (0.014, w_y * 0.90, h_z * 0.16), yaw=yaw, mat_idx=mat_led, smooth=True)
    if not is_vertical:
        _add_box(bm, _p(0.018, side * w_y * 0.12, +h_z * 0.34), (0.014, w_y * 0.66, h_z * 0.13), yaw=yaw, mat_idx=mat_led, smooth=True)
    # Slim outer amber corner signal sliver
    _add_box(bm, _p(0.018, side * w_y * 0.42, 0.0), (0.014, w_y * 0.11, h_z * 0.72), yaw=yaw, mat_idx=mat_amber, smooth=True)
    # Flush crystal-clear polycarbonate outer lens
    _add_box(bm, _p(0.028, 0.0, 0.0), (0.014, w_y * 1.02, h_z * 1.02), yaw=yaw, mat_idx=mat_clear_lens, smooth=True)


def _add_optical_taillight(bm, x_pos: float, y_pos: float, z_pos: float, w_y: float, h_z: float, yaw: float, mat_bucket: int, mat_tail: int, mat_amber: int, mat_ruby_lens: int):
    """Crisp multi-element crimson LED taillight (`car_taillight_red`) w/ dark perimeter housing & flush ruby outer lens."""
    rot = Matrix.Rotation(yaw, 4, "Z")
    c = Vector((x_pos, y_pos, z_pos))

    def _p(dx, dy, dz):
        return c + rot @ Vector((dx, dy, dz))

    _add_box(bm, _p(0.022, 0.0, 0.0), (0.064, w_y * 1.04, h_z * 1.04), yaw=yaw, mat_idx=mat_bucket, smooth=True)
    # Dual high-contrast crimson LED light blades (`mat_tail` = `car_taillight_red`)
    _add_box(bm, _p(-0.014, 0.0, h_z * 0.22), (0.018, w_y * 0.90, h_z * 0.26), yaw=yaw, mat_idx=mat_tail, smooth=True)
    _add_box(bm, _p(-0.014, 0.0, -h_z * 0.08), (0.018, w_y * 0.84, h_z * 0.18), yaw=yaw, mat_idx=mat_tail, smooth=True)
    _add_box(bm, _p(-0.014, 0.0, -h_z * 0.30), (0.016, w_y * 0.68, h_z * 0.14), yaw=yaw, mat_idx=mat_amber, smooth=True)
    _add_box(bm, _p(-0.026, 0.0, 0.0), (0.012, w_y * 1.02, h_z * 1.02), yaw=yaw, mat_idx=mat_ruby_lens, smooth=True)


def _add_teardrop_mirror(bm, base_pt, head_pt, side_sign: float, mat_body: int, mat_black: int, mat_rim: int):
    """Sleek door-mounted aerodynamic wing mirror w/ tapered black pedestal, painted teardrop cap & chrome mirror face."""
    _add_oriented_beam(bm, base_pt, head_pt, 0.036, 0.024, mat_black, smooth=True)
    hx, hy, hz = head_pt
    mtx_m = Matrix.Translation((hx, hy + side_sign * 0.052, hz + 0.018)) @ Matrix.Rotation(-side_sign * 0.16, 4, "Z") @ Matrix.Diagonal((0.088, 0.118, 0.054, 1.0))
    _assign_mat_verts(bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0, matrix=mtx_m)["verts"], mat_body, smooth=True)
    # Lower aerodynamic black skirt + slim LED repeater strip + rear reflective glass
    _add_box(bm, (hx, hy + side_sign * 0.050, hz - 0.012), (0.092, 0.135, 0.020), yaw=-side_sign * 0.16, mat_idx=mat_black, smooth=True)
    _add_box(bm, (hx + 0.052, hy + side_sign * 0.058, hz + 0.016), (0.014, 0.132, 0.012), yaw=-side_sign * 0.16, mat_idx=mat_rim, smooth=True)
    _add_box(bm, (hx - 0.054, hy + side_sign * 0.056, hz + 0.018), (0.012, 0.142, 0.068), yaw=-side_sign * 0.16, mat_idx=mat_rim, smooth=True)


def _add_cowhorn_bus_mirror(bm, anchor_pt, tip_pt, side_sign: float, mat_black: int, mat_rim: int):
    """Authentic Volgabus/LiAZ dual-arm articulated cowhorn bus mirror w/ sculpted main + wide-angle spotter mirror housings."""
    ax, ay, az = anchor_pt
    tx, ty, tz = tip_pt
    elbow_u = (ax + 0.28, ay + side_sign * 0.16, az + 0.10)
    elbow_l = (ax + 0.24, ay + side_sign * 0.14, az - 0.16)
    _add_oriented_beam(bm, anchor_pt, elbow_u, 0.032, 0.032, mat_black, smooth=True)
    _add_oriented_beam(bm, elbow_u, tip_pt, 0.028, 0.028, mat_black, smooth=True)
    _add_oriented_beam(bm, (ax, ay, az - 0.22), elbow_l, 0.026, 0.026, mat_black, smooth=True)
    _add_oriented_beam(bm, elbow_l, (tx, ty, tz - 0.24), 0.024, 0.024, mat_black, smooth=True)
    # Main sculpted vertical aerodynamic mirror head + upper convex spotter hood
    _add_box(bm, (tx, ty, tz - 0.12), (0.115, 0.140, 0.36), mat_idx=mat_black, smooth=True)
    _add_box(bm, (tx - 0.052, ty, tz - 0.12), (0.016, 0.112, 0.30), mat_idx=mat_rim)
    _add_box(bm, (tx + 0.01, ty, tz + 0.11), (0.095, 0.125, 0.11), mat_idx=mat_black, smooth=True)


def _add_bus_amber_route_digits(bm, text: str, center, char_w: float, char_h: float, normal_axis: str, mat_amber: int, pitch: float = 0.0):
    """
    Renders crisp glowing 3D amber LED pixel-stroke route digits (e.g. `№101`, `№112`) on a bus destination board.
    `normal_axis`: `'+X'` (front windshield board facing forward) or `'-Y'` (curb-side destination board).
    """
    # 7-segment & Russian `№` stroke specs in normalized local (u in [-0.5, 0.5], v in [-0.5, 0.5])
    _GLYPHS = {
        "N": [(-0.46, -0.46, -0.46, 0.46), (-0.46, 0.46, 0.06, -0.46), (0.06, -0.46, 0.06, 0.46),
              (0.24, 0.12, 0.46, 0.12), (0.24, 0.42, 0.46, 0.42), (0.24, 0.12, 0.24, 0.42), (0.46, 0.12, 0.46, 0.42),
              (0.22, -0.10, 0.48, -0.10)],
        "0": [(-0.36, -0.46, 0.36, -0.46), (-0.36, 0.46, 0.36, 0.46),
              (-0.36, -0.46, -0.36, 0.46), (0.36, -0.46, 0.36, 0.46)],
        "1": [(0.08, -0.46, 0.08, 0.46), (-0.22, 0.24, 0.08, 0.46), (-0.24, -0.46, 0.34, -0.46)],
        "2": [(-0.36, 0.46, 0.36, 0.46), (0.36, 0.46, 0.36, 0.02), (-0.36, 0.02, 0.36, 0.02),
              (-0.36, 0.02, -0.36, -0.46), (-0.36, -0.46, 0.36, -0.46)],
    }
    cx, cy, cz = center
    n_ch = len(text)
    stride = char_w * 1.28
    u_start = -0.5 * (n_ch - 1) * stride
    stroke_w = max(0.014, char_h * 0.13)
    depth = 0.018
    rot_p = Matrix.Rotation(pitch, 4, "Y") if abs(pitch) > 1e-5 else Matrix.Identity(4)

    for ci, ch in enumerate(text):
        segs = _GLYPHS.get(ch, [])
        u_base = u_start + ci * stride
        for u0, v0, u1, v1 in segs:
            if normal_axis == "+X":
                # Reading left-to-right when viewed from in front (+X looking toward -X): left is -Y, right is +Y!
                p0 = Vector((cx, cy, cz)) + rot_p @ Vector((0.0, +(u_base + u0 * char_w), v0 * char_h))
                p1 = Vector((cx, cy, cz)) + rot_p @ Vector((0.0, +(u_base + u1 * char_w), v1 * char_h))
            else:
                # Curb-side (-Y facing -Y): reading left-to-right when viewed from curb: left is -X, right is +X!
                p0 = Vector((cx + (u_base + u0 * char_w), cy, cz + v0 * char_h))
                p1 = Vector((cx + (u_base + u1 * char_w), cy, cz + v1 * char_h))
            _add_oriented_beam(bm, p0, p1, stroke_w, depth, mat_amber, smooth=False)


def _finalize_vehicle_mesh_weighted(bm, mat_list, tag: str, flat_mats=(8, 9)) -> bpy.types.Mesh:
    """Applies `EDGE_SPLIT(42 deg)` + `WEIGHTED_NORMAL(FACE_AREA_WITH_ANGLE)` and returns final custom-normal Mesh."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = (f.material_index not in flat_mats)

    scene = bpy.context.scene
    m_tmp = bpy.data.meshes.new(f"_Tmp_Fin_{tag}")
    bm.to_mesh(m_tmp)
    bm.free()
    for m in mat_list:
        m_tmp.materials.append(m)

    o_tmp = bpy.data.objects.new(f"_Tmp_Fin_{tag}", m_tmp)
    scene.collection.objects.link(o_tmp)
    try:
        mod_es = o_tmp.modifiers.new("EdgeSplit", "EDGE_SPLIT")
        mod_es.split_angle = math.radians(42.0)
        mod_es.use_edge_angle = True
        mod_wn = o_tmp.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
        mod_wn.mode = "FACE_AREA_WITH_ANGLE"
        mod_wn.weight = 50
        dg = bpy.context.evaluated_depsgraph_get()
        mesh = bpy.data.meshes.new_from_object(o_tmp.evaluated_get(dg))
        mesh.name = f"Mesh_SPB_Activity_{tag}"
        return mesh
    finally:
        bpy.data.objects.remove(o_tmp, do_unlink=True)
        bpy.data.meshes.remove(m_tmp)


def _build_smooth_vehicle_mesh(kind: str, body_mat, mat_shared: dict, tag: str) -> bpy.types.Mesh:
    """
    100% Native Blender Unified All-Quad SubD Unibody (`SUBSURF(levels=2)`) + Sequential `BOOLEAN(DIFFERENCE, EXACT)`
    + `WEIGHTED_NORMAL` Showroom Automotive CAD Pipeline (`~8,000-15,000` smooth polygons per shared archetype, `0 TEX_IMAGE`):
    - `sedan`: 4.85x1.88x1.44m BMW 5 / Kia K5 / Mercedes E seamless unibody fastback
    - `taxi`: White SPb taxi w/ crisp yellow-and-anthracite livery stripe + translucent TAXI roof box
    - `suv`: 4.72x1.94x1.68m Audi Q5 / BMW X5 seamless unibody crossover w/ cladding, roof rails & full LED tailbar
    - `van`: 5.75x2.05x2.48m Mercedes Sprinter / Transit high-roof w/ rounded SubD corners, stamped side panels & step bumper
    - `shuttle`: 8.8x2.42x2.85m authentic St. Petersburg Volgabus/LiAZ midi-bus w/ black-frit panoramic glass & HVAC fairing
    - `bus`: 11.8x2.55x3.05m authentic St. Petersburg Volgabus/LiAZ-5292 low-floor city bus w/ glazed folding curb doors
    """
    mat_list = [
        body_mat,                    # 0 Automotive Clearcoat Metallic Paint
        mat_shared["glass"],         # 1 Dark-Tinted Fresnel Safety Glass
        mat_shared["tire"],          # 2 Matte Radial Rubber Tire
        mat_shared["rim"],           # 3 Machined Alloy Rim / Chrome Trim
        mat_shared["head"],          # 4 Emissive White LED Headlight / DRL
        mat_shared["tail"],          # 5 Emissive Ruby LED Taillight
        mat_shared["amber"],         # 6 Emissive Amber Route Matrix / Turn / TAXI
        mat_shared["accent"],        # 7 White Bus Ribbon & HVAC / Taxi Yellow Livery
        mat_shared["bumper"],        # 8 Matte Dark Bumpers, Liners, Gaskets, Cladding
        mat_shared["plate"],         # 9 White Russian License Plate
        mat_shared["rotor"],         # 10 Ventilated Brushed Steel Brake Rotor
        mat_shared["caliper"],       # 11 Painted Metallic Brake Caliper
        mat_shared["interior"],      # 12 Dark Charcoal Cabin Interior
        mat_shared["piano_black"],   # 13 Glossy Piano-Black Window Frit, B-Pillars & Bezel
        mat_shared["clear_lens"],    # 14 Crystal-Clear Headlight Outer Glass Lens
        mat_shared["ruby_lens"],     # 15 Translucent Ruby Taillight Outer Glass Lens
    ]
    bm = bmesh.new()

    if kind in ("bus", "shuttle"):
        is_bus = (kind == "bus")
        L = 11.80 if is_bus else 8.80
        hx = 0.5 * L
        hw = 1.275 if is_bus else 1.210
        h_roof = 2.94 if is_bus else 2.74
        z_belt = 1.12 if is_bus else 1.06
        r_tire = 0.47 if is_bus else 0.42
        r_arch = r_tire + 0.095
        wx_f = 3.55 if is_bus else 2.65
        wx_r = -3.55 if is_bus else -2.65
        wheels = [(wx_r, r_tire, r_arch), (wx_f, r_tire, r_arch)]

        xs_bus = [
            -hx, -hx + 0.22, -hx + 0.62, wx_r - 0.85, wx_r, wx_r + 0.85,
            -1.4 if is_bus else -1.0, 0.0, 1.4 if is_bus else 1.0,
            wx_f - 0.85, wx_f, wx_f + 0.85, hx - 0.90, hx - 0.40, hx - 0.14, hx,
        ]
        bus_stations = []
        for xv in xs_bus:
            f_t = max(0.0, (xv - (hx - 0.95)) / 0.95)
            r_t = max(0.0, ((-hx + 0.62) - xv) / 0.62)
            # Rounded modern Volgabus / LiAZ aerodynamic front brow & gently tapered corners
            w_s = hw * (1.0 - 0.130 * (f_t ** 2.1) - 0.070 * (r_t ** 2.2))
            z_b = 0.26 + 0.08 * (f_t ** 2.0) + 0.06 * (r_t ** 2.0)
            z_t = h_roof - 0.17 * (f_t ** 1.85) - 0.07 * (r_t ** 2.0)
            hp = [
                (0.18 * w_s, z_b),
                (0.90 * w_s, z_b + 0.05),
                (0.99 * w_s, z_b + 0.28),
                (1.00 * w_s, z_belt),
                (0.99 * w_s, z_belt + 0.48),
                (0.96 * w_s, z_t - 0.24),
                (0.84 * w_s, z_t - 0.02),
                (0.22 * w_s, z_t + 0.06),
            ]
            bus_stations.append((xv, hp))

        bm_cage = _build_quad_fuselage_bm(
            bus_stations,
            mat_idx=0,
            crease_u={2: 0.34, 3: 0.28, 6: 0.36},
            crease_ring={0: 0.28},
            cap_dx_rear=0.055,
            cap_dx_front=0.095,
            cap_scale_rear=(0.86, 0.84),
            cap_scale_front=(0.80, 0.78),
        )
        # Separate non-overlapping cutters for clean EXACT Boolean
        bm_wcut = _add_wheel_cutters_bm(wheels, lambda x: hw, 0.44, mat_liner=8, segs=48)
        bm_cut_side = _make_rounded_box_cutter_bm((-0.18, 0.0, 0.5 * (z_belt + h_roof - 0.22)), (L - 1.38, hw * 2.40, h_roof - z_belt - 0.32), 12, bevel_w=0.055)
        bm_cut_front = _make_rounded_box_cutter_bm((hx - 0.20, 0.0, 0.5 * (z_belt + h_roof - 0.16)), (0.98, hw * 1.68, h_roof - z_belt - 0.28), 12, bevel_w=0.065)
        bm_cut_rear = _make_rounded_box_cutter_bm((-hx + 0.14, 0.0, 0.5 * (z_belt + 0.36 + h_roof - 0.22)), (0.75, hw * 1.54, h_roof - z_belt - 0.58), 12, bevel_w=0.055)
        # Cut open lower curb-side door wells (`-Y`) so glazed double folding doors are genuinely see-through!
        door_xs = (-3.95, 0.10, 4.45) if is_bus else (-1.10, 3.10)
        bm_cut_doors = bmesh.new()
        for dx in door_xs:
            _add_box(bm_cut_doors, (dx, -(hw - 0.04), 1.05), (1.06, 0.40, 1.32), mat_idx=12)
        bmesh.ops.recalc_face_normals(bm_cut_doors, faces=bm_cut_doors.faces)

        bm_baked = _bake_subd_with_booleans(
            bm_cage, mat_list,
            cutters=[(bm_wcut, True), (bm_cut_side, False), (bm_cut_front, False), (bm_cut_rear, False), (bm_cut_doors, False)],
            subsurf_levels=2,
        )
        assert len(bm_baked.faces) > 1500, f"Bus Boolean failed: {len(bm_baked.faces)}"
        _merge_bm_into(bm, bm_baked)

        for wx, z_hub, ra in wheels:
            w_st = "bus_front" if wx > 0 else "bus_rear"
            for side in (-1.0, 1.0):
                _add_fender_arch_lip(bm, wx, side, side * (hw - 0.01), z_hub, ra, 0.048, 0.024, 8, segs=32)
                _add_cad_wheel(bm, (wx, side * (hw - 0.12), z_hub), r_tire, 0.28, side, 2, 3, 10, 11, 13, style=w_st, segs=36)

        # Full dark passenger cabin interior
        _add_box(bm, (0.0, 0.0, 0.42), (L - 0.80, hw * 1.82, 0.08), mat_idx=12)
        _add_box(bm, (hx - 0.78, 0.38, 0.94), (0.64, 1.24, 0.42), mat_idx=12, smooth=True)
        _add_box(bm, (hx - 1.75, 0.42, 1.38), (0.06, 1.02, 1.85), mat_idx=13)
        _add_car_seat(bm, hx - 1.35, 0.68, 0.50, 0.50, 12, back_h=0.62)
        _add_steering_wheel(bm, hx - 0.98, 0.68, 1.12, 0.22, 8)
        seat_xs = [-4.6, -3.5, -2.4, -1.3, -0.2, 0.9, 2.0, 3.1] if is_bus else [-3.3, -2.2, -1.1, 0.0, 1.1]
        for sx in seat_xs:
            _add_car_seat(bm, sx, -(hw - 0.48), 0.52, 0.44, 12, back_h=0.54)
            _add_car_seat(bm, sx, +(hw - 0.48), 0.52, 0.44, 12, back_h=0.54)
        pole_xs = [-4.0, -1.6, 0.8, 3.2] if is_bus else [-2.6, -0.4, 1.8]
        for px in pole_xs:
            for py in (-0.40, 0.40):
                _add_oriented_beam(bm, (px, py, 0.46), (px, py, h_roof - 0.14), 0.034, 0.034, 3, smooth=True)
        for py in (-0.40, 0.40):
            _add_oriented_beam(bm, (seat_xs[0], py, h_roof - 0.42), (seat_xs[-1] + 0.6, py, h_roof - 0.42), 0.030, 0.030, 3, smooth=True)

        # Continuous black-frit panoramic curved glass band + crisp glowing amber LED route sign (`№101` / `№112`)
        _add_box(bm, (-0.18, 0.0, z_belt + 0.04), (L - 1.00, hw * 1.98, 0.09), mat_idx=13)
        _add_box(bm, (-0.18, 0.0, h_roof - 0.19), (L - 1.00, hw * 1.92, 0.11), mat_idx=13)
        for side in (-1.0, 1.0):
            g_grid = [
                [(x_p, side * (hw - 0.02), z_belt + 0.04), (x_p, side * (hw - 0.045), h_roof - 0.18)]
                for x_p in (-hx + 0.56, -hx * 0.35, hx * 0.35, hx - 0.58)
            ]
            _add_subd_surface_grid(bm, g_grid, 1, mat_list, levels=1, solidify=0.010)
            mull_xs = (-4.2, -2.6, -1.0, 0.6, 2.2, 3.8) if is_bus else (-2.8, -1.4, 0.0, 1.4, 2.8)
            for mx in mull_xs:
                _add_box(bm, (mx, side * (hw - 0.015), 0.5 * (z_belt + h_roof - 0.16)), (0.075, 0.04, h_roof - z_belt - 0.24), mat_idx=13)
        # Panoramic curved front windshield wrapping gracefully into the rounded front brow
        wf_grid = [
            [(hx - 0.12 + 0.14 * (1.0 - (y_f ** 2)), y_f * (hw * 0.85), z_belt - 0.06),
             (hx - 0.24 + 0.12 * (1.0 - (y_f ** 2)), y_f * (hw * 0.80), h_roof - 0.18)]
            for y_f in (-1.0, -0.5, 0.0, 0.5, 1.0)
        ]
        _add_subd_surface_grid(bm, wf_grid, 1, mat_list, levels=2, solidify=0.010)
        # Recessed glossy black front & curb-side destination boxes + crisp 3D glowing amber LED route digits (`№101` / `№112`)
        route_str = "N101" if is_bus else "N112"
        _add_box(bm, (hx - 0.16, 0.0, h_roof - 0.32), (0.09, 1.48, 0.28), pitch=-0.08, mat_idx=13)
        _add_bus_amber_route_digits(bm, route_str, (hx - 0.11, 0.0, h_roof - 0.32), 0.19, 0.17, "+X", 6, pitch=-0.08)
        _add_box(bm, (hx - 2.35, -(hw - 0.025), h_roof - 0.36), (0.98, 0.05, 0.22), mat_idx=13)
        _add_bus_amber_route_digits(bm, route_str, (hx - 2.35, -(hw - 0.004), h_roof - 0.36), 0.14, 0.13, "-Y", 6)
        wr_grid = [
            [(-hx + 0.04 - 0.06 * (1.0 - (y_f ** 2)), y_f * (hw * 0.78), z_belt + 0.36),
             (-hx + 0.08 - 0.05 * (1.0 - (y_f ** 2)), y_f * (hw * 0.76), h_roof - 0.22)]
            for y_f in (-1.0, 0.0, 1.0)
        ]
        _add_subd_surface_grid(bm, wr_grid, 1, mat_list, levels=1, solidify=0.010)

        # Open-frame flush glazed double folding curb doors (`-Y`) — slim dark gasket rails + 100% transparent glass
        for dx in door_xs:
            y_d = -(hw - 0.012)
            _add_box(bm, (dx - 0.54, y_d, 1.44), (0.052, 0.048, 2.08), mat_idx=13)
            _add_box(bm, (dx + 0.54, y_d, 1.44), (0.052, 0.048, 2.08), mat_idx=13)
            _add_box(bm, (dx,        y_d, 1.44), (0.042, 0.052, 2.08), mat_idx=8)
            _add_box(bm, (dx,        y_d, 0.42), (1.12,  0.048, 0.07), mat_idx=13)
            _add_box(bm, (dx,        y_d, 2.46), (1.12,  0.048, 0.07), mat_idx=13)
            _add_box(bm, (dx, y_d, 1.44), (1.02, 0.012, 1.98), mat_idx=1)

        # Crisp white decorative side ribbon stripe + aerodynamic SubD sculpted white rooftop HVAC fairing
        _add_box(bm, (-0.25, 0.0, z_belt - 0.10), (L - 1.15, hw * 2.006, 0.11), mat_idx=7)
        hvac_len = 3.8 if is_bus else 2.8
        hvac_grid = []
        for ix in range(5):
            tx = -1.0 + 2.0 * ix / 4.0
            xh = tx * (0.5 * hvac_len)
            zh_edge = h_roof + 0.01
            zh_top = h_roof + (0.12 if is_bus else 0.11) * (1.0 - 0.65 * (tx ** 2))
            wh = (hw * 0.64) * (1.0 - 0.18 * (tx ** 2))
            hvac_grid.append([(xh, -wh, zh_edge), (xh, -wh * 0.72, zh_top), (xh, 0.0, zh_top + 0.02), (xh, wh * 0.72, zh_top), (xh, wh, zh_edge)])
        _add_subd_surface_grid(bm, hvac_grid, 7, mat_list, levels=2, solidify=0.0)

        for side in (-1.0, 1.0):
            # Dual articulated cowhorn side mirrors + twin articulated pantograph windshield wipers
            _add_cowhorn_bus_mirror(bm, (hx - 0.42, side * (hw - 0.06), h_roof - 0.56), (hx + 0.22, side * (hw + 0.16), h_roof - 0.62), side, 8, 3)
            _add_oriented_beam(bm, (hx + 0.01, side * 0.48, z_belt - 0.08), (hx - 0.06, side * 0.22, z_belt + 0.56), 0.026, 0.022, 8)
            _add_oriented_beam(bm, (hx - 0.04, side * 0.22, z_belt + 0.34), (hx - 0.09, side * 0.20, z_belt + 0.88), 0.022, 0.018, 8)
            # Flush curved LED headlamps + tall crimson vertical LED taillight assemblies (`car_taillight_red`)
            _add_optical_headlight(bm, hx + 0.025, side * (hw * 0.68), 0.64, 0.38, 0.15, side * 0.22, 8, 3, 4, 6, 14)
            _add_optical_taillight(bm, -hx - 0.042, side * (hw * 0.78), 0.94, 0.16, 0.56, -side * 0.14, 8, 5, 6, 15)
            # Upper roof clearance LEDs seated flush in rounded front/rear brow (amber front, crimson rear)
            _add_box(bm, (hx - 0.52, side * (hw * 0.72), h_roof - 0.12), (0.10, 0.11, 0.045), mat_idx=6)
            _add_box(bm, (-hx + 0.35, side * (hw * 0.76), h_roof - 0.07), (0.10, 0.11, 0.045), mat_idx=5)
        # Sculpted front honeycomb intake trim, dark lower front/rear bumpers & framed Russian license plates
        _add_recessed_multi_slat_grille(bm, hx + 0.045, 0.64, 1.04, 0.20, 0.065, 3, 3, 13, 3, 8, honeycomb=True)
        _add_box(bm, (hx - 0.02, 0.0, 0.36), (0.20, hw * 1.62, 0.20), mat_idx=13, smooth=True)
        _add_box(bm, (-hx + 0.01, 0.0, 0.36), (0.20, hw * 1.68, 0.22), mat_idx=13, smooth=True)
        _add_box(bm, (hx + 0.09, 0.0, 0.38), (0.03, 0.52, 0.12), mat_idx=9)
        _add_box(bm, (-hx - 0.09, 0.0, 0.56), (0.03, 0.52, 0.12), mat_idx=9)

    elif kind == "van":
        # 5.75x2.05x2.48m Smooth Mercedes Sprinter / Ford Transit High-Roof Commercial Van
        hx = 2.86
        hw = 1.025
        h_roof = 2.48
        r_tire = 0.37
        r_arch = 0.455
        wheels = [(-1.82, r_tire, r_arch), (1.84, r_tire, r_arch)]

        van_xs = [
            -2.86, -2.68, -2.28, -1.82, -1.20, -0.40, 0.35, 0.78,
            1.22, 1.56, 1.88, 2.24, 2.58, 2.84,
        ]
        van_stations = []
        for xv in van_xs:
            r_t = max(0.0, (-2.38 - xv) / 0.48)
            f_t = max(0.0, (xv - 1.94) / 0.90)
            w_s = hw * (1.0 - 0.065 * (r_t ** 2.2) - 0.135 * (f_t ** 2.1))
            z_b = 0.30 + 0.05 * (r_t ** 2) + 0.06 * (f_t ** 2)
            if xv <= 1.24:
                z_top = h_roof - 0.06 * (r_t ** 2) - (0.12 * max(0.0, (xv - 0.68) / 0.56) ** 1.8)
                hp = [
                    (0.18 * w_s, z_b),
                    (0.90 * w_s, z_b + 0.05),
                    (0.99 * w_s, 0.72),
                    (1.00 * w_s, 1.28),
                    (0.98 * w_s, 1.86),
                    (0.94 * w_s, z_top - 0.20),
                    (0.84 * w_s, z_top - 0.02),
                    (0.22 * w_s, z_top + 0.04),
                ]
            elif xv <= 1.88:
                u_w = (xv - 1.24) / 0.64
                z_top = 2.36 * (1.0 - u_w) + 1.32 * u_w
                hp = [
                    (0.18 * w_s, z_b),
                    (0.90 * w_s, z_b + 0.05),
                    (0.99 * w_s, 0.72),
                    (1.00 * w_s, 1.24),
                    (0.96 * w_s, 1.24 + 0.35 * (z_top - 1.24)),
                    (0.90 * w_s, 1.24 + 0.72 * (z_top - 1.24)),
                    (0.84 * w_s, z_top - 0.02),
                    (0.22 * w_s, z_top + 0.04),
                ]
            else:
                u_h = (xv - 1.88) / 0.96
                z_top = 1.32 - 0.14 * u_h - 0.24 * (u_h ** 2.3)
                hp = [
                    (0.18 * w_s, z_b),
                    (0.90 * w_s, z_b + 0.05),
                    (0.98 * w_s, z_b + 0.22),
                    (1.00 * w_s, 0.50 * (z_b + z_top)),
                    (0.97 * w_s, z_b + 0.74 * (z_top - z_b)),
                    (0.91 * w_s, z_top - 0.05),
                    (0.80 * w_s, z_top - 0.01),
                    (0.22 * w_s, z_top + 0.035),
                ]
            van_stations.append((xv, hp))

        bm_cage = _build_quad_fuselage_bm(
            van_stations,
            mat_idx=0,
            crease_u={2: 0.28, 3: 0.24, 6: 0.34},
            crease_ring={0: 0.28},
            cap_dx_rear=0.050,
            cap_dx_front=0.085,
            cap_scale_rear=(0.86, 0.84),
            cap_scale_front=(0.80, 0.78),
        )

        # Strictly separate non-overlapping manifold cutters for 100% reliable EXACT Boolean
        bm_wcut = _add_wheel_cutters_bm(wheels, lambda x: hw, 0.36, mat_liner=8, segs=48)
        bm_c_side = _make_rounded_box_cutter_bm((1.22, 0.0, 1.68), (0.76, hw * 2.35, 0.68), 12, bevel_w=0.06)
        bm_c_wind = _make_rounded_box_cutter_bm((1.68, 0.0, 1.84), (0.52, hw * 1.50, 0.82), 12, pitch=0.58, bevel_w=0.06)
        bm_c_gril = _make_rounded_box_cutter_bm((2.80, 0.0, 0.76), (0.30, 1.04, 0.30), 8, bevel_w=0.03)
        bm_c_stamp = bmesh.new()
        for side in (-1.0, 1.0):
            for px, plen in ((-1.65, 1.62), (-0.05, 1.24)):
                _add_box(bm_c_stamp, (px, side * (hw + 0.025), 1.68), (plen, 0.10, 0.60), mat_idx=0)
        bmesh.ops.recalc_face_normals(bm_c_stamp, faces=bm_c_stamp.faces)

        bm_baked = _bake_subd_with_booleans(
            bm_cage, mat_list,
            cutters=[(bm_wcut, True), (bm_c_side, False), (bm_c_wind, False), (bm_c_gril, False), (bm_c_stamp, False)],
            subsurf_levels=2,
        )
        assert len(bm_baked.faces) > 2000, f"Van Boolean failed: {len(bm_baked.faces)}"
        _merge_bm_into(bm, bm_baked)

        for wx, z_hub, ra in wheels:
            for side in (-1.0, 1.0):
                _add_fender_arch_lip(bm, wx, side, side * (hw - 0.01), z_hub, ra, 0.052, 0.025, 8, segs=32)
                _add_cad_wheel(bm, (wx, side * (hw - 0.09), z_hub), r_tire, 0.24, side, 2, 3, 10, 11, 13, style="commercial", segs=36)

        _add_box(bm, (1.42, 0.0, 0.44), (1.30, 1.76, 0.08), mat_idx=12)
        _add_box(bm, (0.76, 0.0, 1.38), (0.08, 1.88, 1.85), mat_idx=12)
        _add_box(bm, (1.84, 0.0, 1.06), (0.48, 1.72, 0.36), mat_idx=12, smooth=True)
        _add_car_seat(bm, 1.20,  0.48, 0.48, 0.48, 12, back_h=0.60)
        _add_car_seat(bm, 1.20, -0.48, 0.48, 0.48, 12, back_h=0.60)
        _add_steering_wheel(bm, 1.58, 0.48, 1.20, 0.19, 8)

        wf_grid = [
            [(1.84 + 0.06 * (1.0 - yf * yf), yf * 0.80, 1.32),
             (1.28 + 0.05 * (1.0 - yf * yf), yf * 0.76, 2.20)]
            for yf in (-1.0, -0.5, 0.0, 0.5, 1.0)
        ]
        _add_subd_surface_grid(bm, wf_grid, 1, mat_list, levels=2, solidify=0.008)
        for side in (-1.0, 1.0):
            sg_grid = [
                [(0.88, side * 0.96, 1.30), (0.88, side * 0.92, 2.04)],
                [(1.68, side * 0.94, 1.30), (1.30, side * 0.87, 2.06)],
            ]
            _add_subd_surface_grid(bm, sg_grid, 1, mat_list, levels=1, solidify=0.008)
            _add_oriented_beam(bm, (0.85, side * 0.97, 1.26), (0.85, side * 0.93, 2.10), 0.07, 0.05, 8)
            _add_oriented_beam(bm, (1.58, side * 0.98, 1.34), (1.58, side * 1.22, 1.38), 0.030, 0.030, 8)
            _add_oriented_beam(bm, (1.58, side * 0.98, 1.50), (1.58, side * 1.22, 1.52), 0.026, 0.026, 8)
            _add_box(bm, (1.58, side * 1.24, 1.45), (0.09, 0.14, 0.30), mat_idx=8, smooth=True)
            _add_box(bm, (1.02, side * (hw + 0.01), 1.08), (0.15, 0.04, 0.036), mat_idx=8)
        _add_oriented_beam(bm, (-1.82, -(hw + 0.004), 1.26), (0.64, -(hw + 0.004), 1.26), 0.018, 0.028, 8)
        for wy in (-0.34, 0.34):
            _add_oriented_beam(bm, (1.88, wy, 1.32), (1.68, wy * 0.42, 1.72), 0.024, 0.018, 8)

        _add_recessed_multi_slat_grille(bm, 2.81, 0.76, 0.94, 0.27, 0.065, 3, 3, 13, 3, 8, honeycomb=True)
        _add_box(bm, (2.74, 0.0, 0.36), (0.20, 1.52, 0.20), mat_idx=8, smooth=True)
        _add_box(bm, (-2.84, 0.0, 0.38), (0.22, 1.80, 0.22), mat_idx=8, smooth=True)
        _add_box(bm, (-2.94, 0.0, 0.32), (0.18, 1.56, 0.07), mat_idx=8)
        _add_box(bm, (-0.18, 0.0, 0.42), (4.40, hw * 2.008, 0.18), mat_idx=8)
        _add_box(bm, (2.86, 0.0, 0.38), (0.04, 0.52, 0.12), mat_idx=9)
        _add_box(bm, (-2.88, 0.0, 1.44), (0.04, 0.042, 1.84), mat_idx=8)
        for sy in (-0.43, 0.43):
            _add_box(bm, (-2.88, sy, 1.82), (0.05, 0.62, 0.54), mat_idx=8)
            _add_box(bm, (-2.90, sy, 1.82), (0.03, 0.54, 0.46), mat_idx=1)
        _add_box(bm, (-2.89, -0.36, 0.96), (0.04, 0.52, 0.12), mat_idx=9)
        for side in (-1.0, 1.0):
            _add_optical_headlight(bm, 2.85, side * 0.64, 0.80, 0.28, 0.26, side * 0.26, 8, 3, 4, 6, 14, is_vertical=True)
            _add_optical_taillight(bm, -2.89, side * 0.82, 0.92, 0.15, 0.50, -side * 0.14, 8, 5, 6, 15)
        _add_box(bm, (-2.87, 0.0, 2.38), (0.04, 0.38, 0.048), mat_idx=5)

    else:
        # UNIFIED SCULPTED AERODYNAMIC SUBD UNIBODY (`Sedan` 4.85x1.88x1.44m BMW 5 / Mercedes E / Kia K5, `Taxi`, `SUV` 4.72x1.94x1.68m Audi Q5 / BMW X5):
        # Smooth multi-station rounded aerodynamic nose/hood, sculpted haunches, contoured aerodynamic DLO greenhouse
        # (smooth rounded A/B/C pillars), recessed dark honeycomb grille, flush LED DRL headlamps, crimson LED tailbar & 5-spoke bright alloys!
        is_suv = (kind == "suv")
        is_taxi = (kind == "taxi")
        hx = 2.34 if is_suv else 2.40
        hw = 0.97 if is_suv else 0.94
        h_waist = 1.04 if is_suv else 0.92
        h_roof = 1.67 if is_suv else 1.44
        r_tire = 0.37 if is_suv else 0.34
        r_arch = r_tire + 0.078
        wx_r = -1.40 if is_suv else -1.42
        wx_f = 1.42 if is_suv else 1.44
        wheels = [(wx_r, r_tire, r_arch), (wx_f, r_tire, r_arch)]

        x_back = -2.06 if is_suv else -1.88
        x_top_b = -1.48 if is_suv else -0.84
        x_top_f = 0.36
        x_wind = 1.16
        y_top = 0.72 if is_suv else 0.68

        def _car_roof_z_and_y(xv):
            """Returns smooth aerodynamic `(z_top, y_top_at_x)` w/ gently domed hood, taut raked A-pillar & fastback C-pillar."""
            if xv >= x_wind:
                u = (xv - x_wind) / (hx - x_wind)
                # Gently convex sculpted hood flowing smoothly into rounded aerodynamic nose
                z_h = (h_waist + 0.012) - 0.045 * u - 0.195 * (u ** 2.35)
                return z_h, hw * (0.87 - 0.13 * (u ** 2.0))
            elif xv >= x_top_f:
                u = (x_wind - xv) / (x_wind - x_top_f)
                sm = u * u * (3.0 - 2.0 * u)
                # Blend linear taut rake (62%) + smooth header curve (38%) -> sleek modern A-pillar!
                bl = 0.62 * u + 0.38 * sm
                return (h_waist + 0.012) + (h_roof - (h_waist + 0.012)) * bl, hw * 0.85 * (1.0 - bl) + y_top * bl
            elif xv >= x_top_b:
                u = (xv - x_top_b) / (x_top_f - x_top_b)
                arch = 0.036 * math.sin(math.pi * u)
                return h_roof + arch, y_top * (1.0 - 0.035 * ((2.0 * u - 1.0) ** 2))
            elif xv >= x_back:
                u = (x_top_b - xv) / (x_top_b - x_back)
                sm = u * u * (3.0 - 2.0 * u)
                bl = 0.58 * u + 0.42 * sm
                return h_roof * (1.0 - bl) + (h_waist + 0.045) * bl, y_top * (1.0 - bl) + (hw * 0.84) * bl
            else:
                u = (x_back - xv) / (x_back - (-hx))
                return (h_waist + 0.045) - (0.065 if is_suv else 0.11) * (u ** 2.1), hw * (0.84 - 0.11 * (u ** 2.0))

        xs_uni = sorted(set([
            -hx, -hx + 0.16, x_back, wx_r - 0.26, wx_r, x_top_b, -0.55,
            -0.15, x_top_f, 0.76, x_wind - 0.14, x_wind, x_wind + 0.18, wx_f, wx_f + 0.38, hx - 0.36, hx - 0.14, hx,
        ]))
        uni_stations = []
        for xv in xs_uni:
            # Smooth progressive aerodynamic plan-view rounding (eliminates boxy retro wedge corners!)
            r_t = max(0.0, ((-hx + 0.78) - xv) / 0.78)
            f_t = max(0.0, (xv - (hx - 0.95)) / 0.95)
            fender_swell = (
                0.036 * math.exp(-((xv - wx_r) / 0.50) ** 2)
                + 0.030 * math.exp(-((xv - wx_f) / 0.48) ** 2)
            )
            w_s = (hw + fender_swell) * (1.0 - 0.145 * (r_t ** 2.2) - 0.175 * (f_t ** 2.1))
            z_b = (0.24 if is_suv else 0.19) + 0.065 * (r_t ** 2.2) + 0.060 * (f_t ** 2.2)
            z_top, y_roof = _car_roof_z_and_y(xv)
            z_sh = min(z_top - 0.040, h_waist + 0.028 * (x_wind - xv) / 3.0)
            y_roof = min(y_roof, w_s * 0.90)
            # Subtle convex hood power-dome crown forward of cowl
            hood_dome = 0.022 * math.sin(math.pi * max(0.0, min(1.0, (xv - x_wind) / max(0.2, hx - x_wind)))) if xv > x_wind else 0.0
            hp = [
                (0.18 * w_s, z_b),
                (0.84 * w_s, z_b + 0.045),
                (0.96 * w_s, z_b + 0.16),
                (1.00 * w_s, z_b + 0.48 * (z_sh - z_b)),
                (0.985 * w_s, z_sh - 0.055),
                (0.925 * w_s, z_sh),
                (0.52 * (0.91 * w_s) + 0.48 * y_roof, 0.5 * (z_sh + z_top) + 0.018),
                (y_roof, z_top - 0.024),
                (0.55 * y_roof, z_top + 0.014 + 0.7 * hood_dome),
                (0.18 * y_roof, z_top + 0.026 + hood_dome),
            ]
            uni_stations.append((xv, hp))

        bm_cage = _build_quad_fuselage_bm(
            uni_stations,
            mat_idx=0,
            crease_u={2: 0.22, 5: 0.26, 7: 0.20},
            crease_ring={},
            cap_dx_rear=0.065,
            cap_dx_front=0.095,
            cap_scale_rear=(0.78, 0.78),
            cap_scale_front=(0.74, 0.76),
        )

        # Clean sequential non-overlapping Boolean cutters: deeper wheel arches + CONTOURED aerodynamic greenhouse DLO + grille pocket
        bm_wcut = _add_wheel_cutters_bm(wheels, lambda x: hw + 0.038, 0.38, mat_liner=8, segs=48)
        dlo_loop = [
            (x_back + 0.22, h_waist + 0.06),
            (x_wind - 0.16, h_waist + 0.02),
            (x_top_f - 0.02, h_roof - 0.09),
            (0.5 * (x_top_f + x_top_b), h_roof - 0.065),
            (x_top_b + 0.06, h_roof - 0.09),
        ]
        bm_cut_side = _make_contoured_greenhouse_cutter_bm(dlo_loop, hw * 1.24, 12, bevel_w=0.042, segs=3)
        bm_cut_wind = _make_rounded_box_cutter_bm((0.5 * (x_wind + x_top_f) + 0.05, 0.0, 0.5 * (h_waist + h_roof) + 0.02), (0.64, y_top * 1.62, (h_roof - h_waist) + 0.12), 12, pitch=0.88, bevel_w=0.06)
        bm_cut_rear = _make_rounded_box_cutter_bm((0.5 * (x_back + x_top_b) - 0.04, 0.0, 0.5 * (h_waist + h_roof) + 0.04), (0.58, y_top * 1.58, (h_roof - h_waist) + 0.08), 12, pitch=-0.75 if is_suv else -0.96, bevel_w=0.06)
        bm_cut_gril = _make_rounded_box_cutter_bm((hx - 0.01, 0.0, 0.60 if is_suv else 0.54), (0.30, 0.88, 0.24 if is_suv else 0.20), 8, bevel_w=0.035)

        bm_baked = _bake_subd_with_booleans(
            bm_cage, mat_list,
            cutters=[(bm_wcut, True), (bm_cut_side, False), (bm_cut_wind, False), (bm_cut_rear, False), (bm_cut_gril, False)],
            subsurf_levels=2,
        )
        assert len(bm_baked.faces) > 2500, f"Car unibody Boolean failed: {len(bm_baked.faces)}"
        _merge_bm_into(bm, bm_baked)

        # 2) Showroom 5-spoke split-star machined bright alloy wheels (`car_alloy_wheel`) + dark radial tires (`car_rubber_tire`) + rolled fender flares
        flare_mat = 8 if is_suv else 0
        for wx, z_hub, ra in wheels:
            for side in (-1.0, 1.0):
                _add_fender_arch_lip(bm, wx, side, side * (hw + 0.018), z_hub, ra, 0.050 if is_suv else 0.036, 0.026 if is_suv else 0.016, flare_mat, segs=32)
                _add_cad_wheel(bm, (wx, side * (hw - 0.060), z_hub), r_tire, 0.245, side, 2, 3, 10, 11, 13, style="y_spoke", segs=36)

        # 3) Dark cabin interior visible through flush curved Fresnel glass
        _add_box(bm, (-0.18, 0.0, 0.32), (2.30, 1.46, 0.07), mat_idx=12)
        _add_box(bm, (0.90, 0.0, h_waist - 0.10), (0.46, 1.42, 0.30), mat_idx=12, smooth=True)
        _add_box(bm, (0.76, 0.0, h_waist + 0.04), (0.04, 0.28, 0.14), pitch=-0.22, mat_idx=13)
        _add_steering_wheel(bm, 0.68, 0.38, h_waist - 0.01, 0.17, 8)
        _add_car_seat(bm, 0.14,  0.38, 0.35, 0.45, 12, back_h=0.50)
        _add_car_seat(bm, 0.14, -0.38, 0.35, 0.45, 12, back_h=0.50)
        _add_car_seat(bm, -0.82,  0.38, 0.37, 0.45, 12, back_h=0.44)
        _add_car_seat(bm, -0.82, -0.38, 0.37, 0.45, 12, back_h=0.44)

        # 4) Flush inset curved SubD Fresnel glass panes seated seamlessly inside smooth rounded A/C-pillars
        wf_grid = [
            [(x_wind - 0.01 + 0.052 * (1.0 - yf * yf), yf * (hw * 0.73), h_waist - 0.025),
             (x_top_f - 0.01 + 0.038 * (1.0 - yf * yf), yf * (y_top * 0.85), h_roof - 0.034)]
            for yf in (-1.0, -0.5, 0.0, 0.5, 1.0)
        ]
        _add_subd_surface_grid(bm, wf_grid, 1, mat_list, levels=2, solidify=0.008)
        wr_grid = [
            [(x_back + 0.01 - 0.045 * (1.0 - yf * yf), yf * (hw * 0.72), h_waist + 0.00),
             (x_top_b + 0.03 - 0.035 * (1.0 - yf * yf), yf * (y_top * 0.86), h_roof - 0.015)]
            for yf in (-1.0, -0.5, 0.0, 0.5, 1.0)
        ]
        _add_subd_surface_grid(bm, wr_grid, 1, mat_list, levels=2, solidify=0.008)
        for side in (-1.0, 1.0):
            sg_grid = [
                [(x_back + 0.20, side * (hw * 0.83), h_waist + 0.03), (x_top_b + 0.04, side * (y_top * 0.94), h_roof - 0.055)],
                [(-0.18, side * (hw * 0.86), h_waist + 0.02), (-0.20, side * (y_top * 0.96), h_roof - 0.050)],
                [(x_wind - 0.14, side * (hw * 0.83), h_waist + 0.00), (x_top_f - 0.04, side * (y_top * 0.93), h_roof - 0.055)],
            ]
            _add_subd_surface_grid(bm, sg_grid, 1, mat_list, levels=2, solidify=0.008)
            # Glossy piano-black B-pillar divider + rear quarter mullion + bright alloy beltline strip + sleek wing mirrors + flush handles
            _add_oriented_beam(bm, (-0.18, side * (hw * 0.86), h_waist + 0.01), (-0.20, side * (y_top * 0.965), h_roof - 0.050), 0.084, 0.028, 13)
            if is_suv:
                _add_oriented_beam(bm, (-1.02, side * (hw * 0.85), h_waist + 0.025), (-1.06, side * (y_top * 0.955), h_roof - 0.055), 0.052, 0.026, 13)
            _add_oriented_beam(bm, (x_back + 0.22, side * (hw * 0.86), h_waist + 0.03), (x_wind - 0.14, side * (hw * 0.85), h_waist + 0.005), 0.016, 0.018, 3, smooth=True)
            _add_teardrop_mirror(bm, (0.82, side * (hw * 0.85), h_waist - 0.02), (0.78, side * (hw + 0.055), h_waist + 0.045), side, 0, 8, 3)
            for hx_h in (0.04, -0.78):
                _add_box(bm, (hx_h, side * (hw + 0.004), h_waist - 0.10), (0.16, 0.028, 0.026), mat_idx=0 if not is_taxi else 8, smooth=True)
            for sx_d in (0.72, -0.18, -1.04):
                _add_oriented_beam(bm, (sx_d, side * (hw - 0.006), 0.28), (sx_d, side * (hw - 0.038), h_waist - 0.02), 0.008, 0.010, 8)

        # Wiper blades, shark-fin antenna, SUV satin roof rails on stanchions & tailgate spoiler, Taxi SPb livery & glowing roof box
        for wy in (-0.30, 0.30):
            _add_oriented_beam(bm, (x_wind + 0.02, wy, h_waist + 0.015), (x_wind - 0.20, wy * 0.44, h_waist + 0.14), 0.018, 0.014, 8)
        _add_box(bm, (-0.72 if not is_suv else -1.10, 0.0, h_roof + 0.058), (0.16, 0.034, 0.062), mat_idx=13, smooth=True)
        if is_suv:
            for ry in (-0.52, 0.52):
                _add_oriented_beam(bm, (-1.34, ry, h_roof + 0.058), (0.24, ry, h_roof + 0.058), 0.034, 0.036, 3, smooth=True)
                for rx_s in (-1.26, -0.54, 0.18):
                    _add_oriented_beam(bm, (rx_s, ry, h_roof + 0.012), (rx_s, ry, h_roof + 0.056), 0.045, 0.024, 8, smooth=True)
            _add_box(bm, (x_top_b - 0.08, 0.0, h_roof - 0.01), (0.20, 1.22, 0.044), mat_idx=0, smooth=True)
            _add_box(bm, (0.0, 0.0, 0.26), (2.04, hw * 2.005, 0.09), mat_idx=8)
        if is_taxi:
            # Taxi door stripe strictly between wheel arches (zero arch clipping!)
            _add_box(bm, (-0.02, 0.0, 0.58), (2.04, hw * 2.006, 0.22), mat_idx=7)
            _add_box(bm, (-0.02, 0.0, 0.72), (1.96, hw * 2.010, 0.050), mat_idx=13)
            _add_box(bm, (0.04, 0.0, h_roof + 0.056), (0.26, 0.62, 0.038), mat_idx=13, smooth=True)
            _add_box(bm, (0.04, 0.0, h_roof + 0.116), (0.22, 0.56, 0.105), mat_idx=6, smooth=True)

        # 5) Recessed dark honeycomb grille + flush swept-back curved LED DRL headlamps + continuous crimson LED taillight bar (`car_taillight_red`)
        _add_recessed_multi_slat_grille(bm, hx + 0.015, 0.60 if is_suv else 0.54, 0.82, 0.22 if is_suv else 0.19, 0.070, 6, 3, 13, 3, 8, honeycomb=True)
        # Integrated curved lower front intake lip & rear diffuser valance (tucked cleanly inside rounded bumper corners!)
        _add_box(bm, (hx - 0.04, 0.0, 0.28 if is_suv else 0.24), (0.14, 1.18, 0.09), mat_idx=8, smooth=True)
        _add_box(bm, (-hx + 0.04, 0.0, 0.28 if is_suv else 0.25), (0.16, 1.26, 0.12), mat_idx=8, smooth=True)
        if is_suv:
            _add_box(bm, (hx - 0.02, 0.0, 0.23), (0.10, 0.82, 0.044), mat_idx=3, smooth=True)
            _add_box(bm, (-hx + 0.02, 0.0, 0.24), (0.10, 0.86, 0.052), mat_idx=3, smooth=True)
        for ey in (-0.48, 0.48):
            mtx_ex = Matrix.Translation((-hx - 0.025, ey, 0.27)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
            _assign_mat_verts(bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=0.042, radius2=0.040, depth=0.10, matrix=mtx_ex)["verts"], 3, smooth=True)
        # Framed Russian license plates seated cleanly proud on front & rear center bumpers
        _add_box(bm, (hx + 0.068, 0.0, 0.35 if is_suv else 0.32), (0.032, 0.52, 0.115), mat_idx=8)
        _add_box(bm, (hx + 0.080, 0.0, 0.35 if is_suv else 0.32), (0.020, 0.48, 0.10), mat_idx=9)
        _add_box(bm, (-hx - 0.062, 0.0, 0.58 if is_suv else 0.54), (0.032, 0.52, 0.115), mat_idx=8)
        _add_box(bm, (-hx - 0.074, 0.0, 0.58 if is_suv else 0.54), (0.020, 0.48, 0.10), mat_idx=9)
        # Flush swept-back modern dual-projector LED DRL headlamps + subtle lower intake vents + wrap-around crimson LED taillights
        for side in (-1.0, 1.0):
            _add_optical_headlight(bm, hx + 0.052, side * 0.54, 0.665 if is_suv else 0.585, 0.36, 0.120, side * 0.22, 8, 3, 4, 6, 14)
            _add_box(bm, (hx + 0.025, side * 0.54, 0.36 if is_suv else 0.33), (0.040, 0.22, 0.062), yaw=side * 0.22, mat_idx=13, smooth=True)
            _add_optical_taillight(bm, -hx - 0.028, side * 0.56, 0.89 if is_suv else 0.79, 0.38, 0.125, -side * 0.26, 8, 5, 6, 15)
        # Continuous sculpted full-width crimson LED taillight bar (`car_taillight_red`) bridging left & right clusters!
        _add_box(bm, (-hx - 0.068, 0.0, 0.89 if is_suv else 0.79), (0.028, 0.94, 0.046 if is_suv else 0.038), mat_idx=5, smooth=True)
        _add_box(bm, (-hx - 0.080, 0.0, 0.89 if is_suv else 0.79), (0.014, 0.98, 0.060 if is_suv else 0.050), mat_idx=15, smooth=True)

    return _finalize_vehicle_mesh_weighted(bm, mat_list, tag, flat_mats=(8, 9))


def _build_animated_road_vehicles(col, mats, total_frames: int, z_sampler, roads_by_id: dict) -> list[bpy.types.Object]:
    mat_head = _resolve_mat(
        mats, [], "Mat_Activity_Headlight_White", (0.94, 0.96, 1.0, 1.0),
        roughness=0.06, emission_color=(1.0, 0.95, 0.85, 1.0), emission_strength=3.0,
    )
    has_live_tail = bool(mats and mats.get("car_taillight_red") is not None)
    mat_tail = _resolve_mat(
        mats, ["car_taillight_red"], "Mat_Activity_Taillight_Red", (0.32, 0.015, 0.015, 1.0),
        roughness=0.06, coat=0.85, emission_color=(1.0, 0.04, 0.02, 1.0), emission_strength=2.2,
    )
    mat_amber = _resolve_mat(
        mats, [], "Mat_Activity_Tram_Dest_Amber", (0.95, 0.68, 0.10, 1.0),
        roughness=0.14, emission_color=(1.0, 0.68, 0.10, 1.0), emission_strength=2.6,
    )
    _animate_emission_strength(mat_head, [(1, 3.0), (1240, 3.0), (1265, 16.0), (1300, 28.0), (total_frames, 28.0)])
    if not has_live_tail:
        _animate_emission_strength(mat_tail, [(1, 2.2), (1240, 2.2), (1265, 12.0), (1300, 20.0), (total_frames, 20.0)])
    _animate_emission_strength(mat_amber, [(1, 2.6), (1240, 2.6), (1265, 5.5), (1300, 8.5), (total_frames, 8.5)])

    mat_shared = {
        "glass": _build_auto_glass_mat("Mat_Activity_Veh_Glass"),
        "tire": _resolve_mat(mats, ["car_rubber_tire"], "Mat_Activity_Veh_Tire", (0.022, 0.024, 0.028, 1.0), roughness=0.82, bump_scale=320.0, bump_dist=0.0003),
        "rim": _resolve_mat(mats, ["car_alloy_wheel"], "Mat_Activity_Veh_Rim", (0.80, 0.83, 0.87, 1.0), metallic=0.95, roughness=0.14),
        "head": mat_head,
        "tail": mat_tail,
        "amber": mat_amber,
        "accent": _resolve_mat(mats, [], "Mat_Activity_Veh_Accent_TaxiYellow", (0.95, 0.68, 0.03, 1.0), roughness=0.18, coat=0.90, coat_roughness=0.03),
        "bumper": _resolve_mat(mats, [], "Mat_Activity_Veh_Bumper", (0.032, 0.034, 0.038, 1.0), metallic=0.0, roughness=0.66),
        "plate": _resolve_mat(mats, [], "Mat_Activity_Veh_Plate", (0.92, 0.92, 0.93, 1.0), metallic=0.0, roughness=0.28),
        "rotor": _resolve_mat(mats, [], "Mat_Activity_Veh_Rotor", (0.24, 0.25, 0.28, 1.0), metallic=0.85, roughness=0.32),
        "caliper": _resolve_mat(mats, [], "Mat_Activity_Veh_Caliper", (0.58, 0.04, 0.04, 1.0), metallic=0.45, roughness=0.24, coat=0.8),
        "interior": _resolve_mat(mats, [], "Mat_Activity_Veh_Interior", (0.026, 0.028, 0.032, 1.0), metallic=0.0, roughness=0.82),
        "piano_black": _resolve_mat(mats, [], "Mat_Activity_Veh_PianoBlack", (0.010, 0.012, 0.015, 1.0), metallic=0.05, roughness=0.04, coat=1.0, coat_roughness=0.02),
        "clear_lens": _build_clear_lens_mat("Mat_Activity_Veh_ClearLens"),
        "ruby_lens": _build_ruby_lens_mat("Mat_Activity_Veh_RubyLens"),
    }
    paint_specs = [
        ("PearlWhite", (0.84, 0.85, 0.87, 1.0), 0.30, 0.15),
        ("Graphite", (0.07, 0.08, 0.10, 1.0), 0.78, 0.18),
        ("Silver", (0.64, 0.67, 0.72, 1.0), 0.88, 0.14),
        ("ObsidianBlack", (0.018, 0.020, 0.025, 1.0), 0.82, 0.12),
        ("Burgundy", (0.34, 0.030, 0.052, 1.0), 0.70, 0.16),
        ("BalticNavy", (0.025, 0.068, 0.19, 1.0), 0.80, 0.16),
        ("Champagne", (0.64, 0.57, 0.44, 1.0), 0.78, 0.16),
    ]
    car_paints = [
        _resolve_mat(
            mats, [], f"Mat_Activity_Car_{pn}", rgba,
            metallic=met, roughness=rgh, coat=1.0, coat_roughness=0.03, bump_scale=440.0, bump_dist=0.00012,
        )
        for pn, rgba, met, rgh in paint_specs
    ]
    van_paint_specs = [
        ("VanWhite", (0.86, 0.87, 0.88, 1.0), 0.14, 0.18),
        ("VanSilver", (0.64, 0.67, 0.71, 1.0), 0.74, 0.18),
        ("VanLightGrey", (0.48, 0.51, 0.55, 1.0), 0.38, 0.22),
        ("VanBalticBlue", (0.07, 0.20, 0.44, 1.0), 0.50, 0.20),
    ]
    van_paints = [
        _resolve_mat(
            mats, [], f"Mat_Activity_Car_{pn}", rgba,
            metallic=met, roughness=rgh, coat=1.0, coat_roughness=0.04, bump_scale=400.0, bump_dist=0.00012,
        )
        for pn, rgba, met, rgh in van_paint_specs
    ]
    # Authentic St. Petersburg Volgabus/LiAZ Azure `#0082CA` clearcoat metallic + crisp white ribbon/HVAC
    bus_paint = _resolve_mat(
        mats, [], "Mat_Activity_SPb_Bus_Azure", (0.003, 0.195, 0.54, 1.0),
        metallic=0.38, roughness=0.20, coat=1.0, coat_roughness=0.03, bump_scale=400.0, bump_dist=0.00012,
    )
    bus_mat_shared = dict(mat_shared)
    bus_mat_shared["accent"] = _resolve_mat(mats, [], "Mat_Activity_Bus_Roof", (0.90, 0.91, 0.93, 1.0), roughness=0.20, coat=0.80, coat_roughness=0.04)

    def _clone_paint_variants(base_mesh, paints, prefix):
        out = [base_mesh]
        for i in range(1, len(paints)):
            mc = base_mesh.copy()
            mc.name = f"Mesh_SPB_Activity_{prefix}_{i}"
            mc.materials[0] = paints[i]
            out.append(mc)
        return out

    sedan_meshes = _clone_paint_variants(_build_smooth_vehicle_mesh("sedan", car_paints[0], mat_shared, "Sedan_0"), car_paints, "Sedan")
    suv_meshes = _clone_paint_variants(_build_smooth_vehicle_mesh("suv", car_paints[0], mat_shared, "SUV_0"), car_paints, "SUV")
    van_meshes = _clone_paint_variants(_build_smooth_vehicle_mesh("van", van_paints[0], mat_shared, "Van_0"), van_paints, "Van")
    taxi_mesh = _build_smooth_vehicle_mesh("taxi", car_paints[0], mat_shared, "Taxi_SPb")
    bus_mesh = _build_smooth_vehicle_mesh("bus", bus_paint, bus_mat_shared, "CityBus")
    shuttle_mesh = _build_smooth_vehicle_mesh("shuttle", bus_paint, bus_mat_shared, "LakhtaShuttle")

    def _pick_car_mesh(idx: int, style: str | None = None):
        if style == "taxi" or (style is None and idx % 7 == 3):
            return taxi_mesh
        if style == "van" or (style is None and idx % 7 == 5):
            return van_meshes[idx % len(van_paints)]
        if style == "sedan":
            return sedan_meshes[idx % len(car_paints)]
        if style == "suv":
            return suv_meshes[idx % len(car_paints)]
        pool = suv_meshes if (idx % 2 == 0) else sedan_meshes
        return pool[idx % len(car_paints)]

    # 1) ZSD Marine Viaduct & Cable Bridges spline + exact deck Z
    zsd_w = (roads_by_id.get("way/589047648") or {}).get("pts_xy") or ZSD_FALLBACK_SPINE[:11]
    zsd_s = (roads_by_id.get("way/589047643") or {}).get("pts_xy") or ZSD_FALLBACK_SPINE[10:12]
    zsd_raw = list(zsd_w) + list(zsd_s)[1:] + ZSD_FALLBACK_SPINE[12:]
    zsd_pts = _resample_polyline(zsd_raw, step=18.0)
    zsd_arc = _polyline_arc_lengths(zsd_pts)

    def _zsd_z(x, y):
        d_pet = math.hypot(x - 2036.0, y - (-1165.0))
        d_kor = math.hypot(x - 1905.0, y - (-4315.0))
        return 24.5 + 2.8 * math.exp(-(d_pet / 260.0) ** 2) + 8.8 * math.exp(-(d_kor / 360.0) ** 2) + 0.16

    # 2) Primorskoye Shosse N & S splines + exact _hwy_z
    hwy_n_pts = _catmull_rom_polyline(HWY_MAIN_NORTH, step=14.0, closed=False)
    hwy_n_arc = _polyline_arc_lengths(hwy_n_pts)
    hwy_s_pts = _catmull_rom_polyline(HWY_MAIN_SOUTH, step=14.0, closed=False)
    hwy_s_arc = _polyline_arc_lengths(hwy_s_pts)

    def _hwy_z(x, y):
        zb = max(0.18, _terrain_z_at(x, y, z_sampler) + 0.18)
        if -90.0 <= x <= 170.0 and 220.0 <= y <= 315.0:
            t_b = max(0.0, 1.0 - abs(x - 41.0) / 115.0)
            zb = max(zb, 2.25 * (0.5 - 0.5 * math.cos(math.pi * t_b)) + 0.25)
        if 480.0 <= x <= 880.0 and 320.0 <= y <= 465.0:
            t_f = max(0.0, 1.0 - abs(x - 677.0) / 195.0)
            zb = max(zb, 5.40 * (0.5 - 0.5 * math.cos(math.pi * t_f)) + 0.35)
        return zb + 0.006

    # 3) Cape Closed Circuit (`cape_circuit`, ~785m seamless loop s % L):
    #    Roundabout (164.5, 159.25, R=30.2m) -> Vozdushnaya SB (X=124.2) -> Teardrop (Y=-143.4) -> Vozdushnaya NB (X=133.6) -> Roundabout CCW
    cape_circuit_pts = _catmull_rom_polyline([
        (134.5, 156.1), (136.3, 148.2), (141.0, 140.1), (149.6, 132.9),
        (160.4, 121.4), (163.3, 112.9), (160.9, 102.9), (155.6, 95.8),
        (143.2, 82.7), (134.1, 69.7), (125.8, 46.1), (123.5, 33.7),
        (123.7, 7.1), (124.2, -41.1), (124.4, -65.7), (124.5, -77.5),
        (124.7, -106.9), (126.1, -120.3), (130.7, -131.6), (139.8, -141.8),
        (145.2, -143.4), (152.6, -142.3), (159.5, -135.9), (160.8, -126.7),
        (158.0, -117.9), (151.6, -108.3), (140.7, -94.0), (134.9, -77.7),
        (133.3, -64.2), (133.6, 6.9), (133.6, 27.7), (136.5, 43.6),
        (140.6, 56.4), (146.0, 67.8), (152.0, 76.7), (163.1, 89.4),
        (170.8, 100.4), (177.0, 112.8), (173.7, 121.1), (165.9, 129.1),
        (174.2, 130.7), (181.8, 134.5), (188.0, 140.2), (193.8, 152.1),
        (194.7, 158.7), (192.5, 170.5), (185.8, 180.5), (175.8, 187.2),
        (170.0, 188.9), (159.8, 189.0), (150.1, 185.8), (142.0, 179.5),
        (138.9, 175.4), (135.2, 166.8), (134.3, 157.4),
    ], step=3.0, closed=True)
    cape_circuit_arc = _polyline_arc_lengths(cape_circuit_pts)

    def _cape_ground_z(x, y):
        return max(0.080, _terrain_z_at(x, y, z_sampler) + 0.08)

    # 3b) Vysotnaya -> Curved East On-Ramp `way/1093089822` -> 1-st Lakhta Bridge -> Primorskoye EB
    ramp_on_pts = _catmull_rom_polyline([
        (112.1, 157.5), (88.6, 157.2), (67.38, 156.22),
        (37.57, 161.43), (25.67, 165.30), (20.35, 170.09), (15.26, 175.63),
        (12.64, 181.08), (11.15, 187.44), (10.54, 228.31), (12.12, 232.05),
        (14.18, 234.45), (21.33, 242.07), (37.72, 253.73), (56.7, 258.1),
        (222.6, 294.4), (336.7, 319.4), (447.7, 335.7), (581.5, 355.8),
    ], step=3.5, closed=False)
    ramp_on_arc = _polyline_arc_lengths(ramp_on_pts)

    def _ramp_on_z(x, y):
        if x >= 37.7 and y >= 250.0:
            return _hwy_z(x, y)
        if y <= 175.0:
            return _cape_ground_z(x, y)
        z_join = _hwy_z(37.72, 253.73)
        u = max(0.0, min(1.0, (y - 175.0) / (253.73 - 175.0)))
        return 0.080 + (z_join - 0.080) * (0.5 - 0.5 * math.cos(math.pi * u))

    # 3c) Primorskoye -> Curved West Off-Ramp `way/1093089823` + `way/1161207103` -> Vysotnaya (East to Roundabout & West to MFB)
    ramp_off_e_pts = _catmull_rom_polyline([
        (-314.7, 270.0), (-226.0, 257.7),
        (-185.8, 248.6), (-140.7, 242.9), (-105.4, 240.5), (-73.2, 240.6),
        (-38.69, 243.20), (-10.71, 239.26), (-5.07, 236.53), (-1.88, 233.62),
        (2.35, 226.64), (4.70, 216.16), (3.93, 156.04), (3.85, 145.49),
        (21.84, 145.75), (90.28, 146.99), (117.52, 147.31), (133.25, 143.79),
    ], step=3.5, closed=False)
    ramp_off_e_arc = _polyline_arc_lengths(ramp_off_e_pts)

    ramp_off_w_pts = _catmull_rom_polyline([
        (-314.7, 270.0), (-226.0, 257.7), (-185.8, 248.6), (-140.7, 242.9), (-105.4, 240.5),
        (-73.2, 240.6), (-38.69, 243.20), (-10.71, 239.26), (-5.07, 236.53),
        (-1.88, 233.62), (2.35, 226.64), (4.70, 216.16), (3.93, 156.04),
        (-10.16, 155.89), (-118.75, 154.72), (-258.62, 153.52), (-278.26, 155.76),
        (-420.33, 172.40),
    ], step=3.5, closed=False)
    ramp_off_w_arc = _polyline_arc_lengths(ramp_off_w_pts)

    def _ramp_off_z(x, y):
        if y <= 178.0:
            return _cape_ground_z(x, y)
        if y >= 241.0 or x < -38.69:
            return _hwy_z(x, y)
        z_join = _hwy_z(-38.69, 243.20)
        u = max(0.0, min(1.0, (y - 178.0) / (243.20 - 178.0)))
        return 0.080 + (z_join - 0.080) * (0.5 - 0.5 * math.cos(math.pi * u))

    # 3d) Прозрачный & Кристальный Bridges (Roundabout Exit Flares -> Bridge Spans -> Primorskoye)
    round_to_proz_pts = _catmull_rom_polyline([
        (203.78, 180.25), (214.47, 194.46), (221.159, 200.599), (251.922, 225.789),
        (265.481, 234.546), (282.5, 242.5), (306.0, 249.5), (334.0, 252.5),
        (365.0, 250.8), (394.145, 248.116), (409.981, 243.882), (442.938, 238.401),
        (490.192, 241.464), (564.864, 273.094),
    ], step=4.0, closed=False)
    round_to_proz_arc = _polyline_arc_lengths(round_to_proz_pts)

    def _proz_route_z(x, y):
        if x < 170.0:
            return _cape_ground_z(x, y)
        if x < 221.16:
            return 0.080 + (0.35 - 0.080) * max(0.0, min(1.0, (x - 170.0) / 51.16))
        if x <= 411.0:
            t = max(0.0, min(1.0, (x - 216.0) / (411.0 - 216.0)))
            return 0.25 + 3.75 * (math.sin(math.pi * t) ** 0.85) + 0.45 * t + 0.006
        return max(0.18, _terrain_z_at(x, y, z_sampler) + 0.16)

    round_to_kris_pts = _catmull_rom_polyline([
        (195.681, 197.479), (203.91, 203.05), (211.663, 209.957),
        (296.535, 285.862), (327.4, 306.4), (361.0, 323.0), (402.0, 338.0),
        (447.1, 350.0), (536.7, 368.5), (587.6, 380.4), (635.1, 394.3),
        (724.8, 428.0), (786.348, 450.485), (841.673, 473.424),
    ], step=4.0, closed=False)
    round_to_kris_arc = _polyline_arc_lengths(round_to_kris_pts)

    def _kris_route_z(x, y):
        if x < 170.0:
            return _cape_ground_z(x, y)
        if x < 211.66:
            return 0.080 + (0.28 - 0.080) * max(0.0, min(1.0, (x - 170.0) / 41.66))
        t = max(0.0, min(1.0, (x - 211.66) / (841.67 - 211.66)))
        z_end = max(0.25, _terrain_z_at(841.67, 473.42, z_sampler) + 0.25)
        arch = 6.5 * (math.sin(math.pi * t) ** 0.75)
        return 0.28 * (1.0 - t) + z_end * t + arch + 0.006

    # 4) Savushkina St. Carriageways passing Metro Begovaya `(1382.7, 180.3)`
    ox_b, oy_b = BEGOVAYA_INTERSECTION_XY

    def _make_lane_sampler(pts, arc, z_fn, s0: float, s1: float, lat_off: float, forward: bool = True, closed: bool = False):
        total_l = arc[-1]

        def _fn(f: int):
            t = max(0.0, min(1.0, (f - 230) / max(1.0, float(total_frames - 230))))
            sc = s0 + (s1 - s0) * t
            px, py, _ = _sample_polyline_at_s(pts, arc, sc, closed=closed)
            ds_y = 2.0 if forward else -2.0
            sa = (sc - ds_y) % total_l if closed else max(0.0, min(total_l, sc - ds_y))
            sb = (sc + ds_y) % total_l if closed else max(0.0, min(total_l, sc + ds_y))
            p_b = _sample_polyline_at_s(pts, arc, sa, closed=closed)
            p_f = _sample_polyline_at_s(pts, arc, sb, closed=closed)
            yaw_tan = math.atan2(p_f[1] - p_b[1], p_f[0] - p_b[0])
            yaw_fwd = yaw_tan if forward else (yaw_tan + math.pi)
            nx, ny = -math.sin(yaw_fwd), math.cos(yaw_fwd)
            vx = px + nx * lat_off
            vy = py + ny * lat_off
            vz = z_fn(vx, vy)
            # Slope pitch along travel direction
            ds_z = 6.0 if forward else -6.0
            sza = (sc - ds_z) % total_l if closed else max(0.0, min(total_l, sc - ds_z))
            szb = (sc + ds_z) % total_l if closed else max(0.0, min(total_l, sc + ds_z))
            pa, pb, _ = _sample_polyline_at_s(pts, arc, sza, closed=closed)
            pc, pd, _ = _sample_polyline_at_s(pts, arc, szb, closed=closed)
            dz = z_fn(pc + nx * lat_off, pd + ny * lat_off) - z_fn(pa + nx * lat_off, pb + ny * lat_off)
            dist = max(1e-3, math.hypot(pc - pa, pd - pb))
            pitch = -math.atan2(dz, dist)
            return (vx, vy, vz, yaw_tan, pitch, 0.0)
        return _fn

    def _make_savushkina_sampler(u0: float, u1: float, v_lane: float, forward: bool = True):
        def _fn(f: int):
            t = max(0.0, min(1.0, (f - 230) / max(1.0, float(total_frames - 230))))
            u = u0 + (u1 - u0) * t
            vx = ox_b + u * SAV_UX + v_lane * SAV_VX
            vy = oy_b + u * SAV_UY + v_lane * SAV_VY
            vz = max(0.155, _terrain_z_at(vx, vy, z_sampler) + 0.155)
            yaw = SAVUSHKINA_YAW if forward else (SAVUSHKINA_YAW + math.pi)
            return (vx, vy, vz, yaw, 0.0, 0.0)
        return _fn

    # Assemble EXACTLY 64 Cars (`SPB_Activity_Car_01..64`) + 10 Buses (`SPB_Activity_Bus_01..10`) = 74 vehicles
    zsd_len = zsd_arc[-1]
    hwy_n_len = hwy_n_arc[-1]
    hwy_s_len = hwy_s_arc[-1]
    cape_len = cape_circuit_arc[-1]
    ramp_on_len = ramp_on_arc[-1]
    ramp_off_e_len = ramp_off_e_arc[-1]
    ramp_off_w_len = ramp_off_w_arc[-1]
    proz_len = round_to_proz_arc[-1]
    kris_len = round_to_kris_arc[-1]

    # A) Sprint 44: 38 bustling ZSD expressway vehicles (32 cars/SUVs/taxis/vans + 6 buses)
    #    spanning all 6 lanes with strict staggered half-step phasing across adjacent lanes
    #    (>= 0.055 arc ~ 250m longitudinal offset between adjacent lanes -> min_veh_sep >= 7.8m, 0 col!)
    zsd_car_specs = [
        # Southbound Lane 1 (+3.6m): 6 vehicles @ 0.02, 0.16, 0.30, 0.44, 0.58, 0.72
        (0.02, 0.32, +3.6, True, None),
        (0.16, 0.46, +3.6, True, "van"),
        (0.30, 0.60, +3.6, True, None),
        (0.44, 0.74, +3.6, True, "taxi"),
        (0.58, 0.88, +3.6, True, None),
        (0.70, 0.99, +3.6, True, None),
        # Southbound Lane 2 (+7.6m): 5 vehicles strictly mid-gap @ 0.09, 0.23, 0.37, 0.51, 0.65
        (0.09, 0.39, +7.6, True, "taxi"),
        (0.23, 0.53, +7.6, True, None),
        (0.37, 0.67, +7.6, True, "van"),
        (0.51, 0.81, +7.6, True, None),
        (0.65, 0.95, +7.6, True, "taxi"),
        # Southbound Lane 3 (+11.4m): 5 vehicles interleaved with 3 SB buses (min sep >= 0.085)
        (0.05, 0.35, +11.4, True, None),
        (0.27, 0.57, +11.4, True, "taxi"),
        (0.48, 0.78, +11.4, True, None),
        (0.68, 0.98, +11.4, True, None),
        (0.14, 0.44, +11.4, True, "van"),
        # Northbound Lane 1 (-3.6m): 6 vehicles @ 0.32, 0.46, 0.60, 0.74, 0.88, 0.99
        (0.32, 0.02, -3.6, False, None),
        (0.46, 0.16, -3.6, False, "van"),
        (0.60, 0.30, -3.6, False, None),
        (0.74, 0.44, -3.6, False, "taxi"),
        (0.88, 0.58, -3.6, False, None),
        (0.99, 0.69, -3.6, False, None),
        # Northbound Lane 2 (-7.6m): 5 vehicles strictly mid-gap @ 0.39, 0.53, 0.67, 0.81, 0.95
        (0.39, 0.09, -7.6, False, "taxi"),
        (0.53, 0.23, -7.6, False, None),
        (0.67, 0.37, -7.6, False, "van"),
        (0.81, 0.51, -7.6, False, None),
        (0.95, 0.65, -7.6, False, "taxi"),
        # Northbound Lane 3 (-11.4m): 5 vehicles interleaved with 3 NB buses
        (0.35, 0.05, -11.4, False, None),
        (0.57, 0.27, -11.4, False, "van"),
        (0.78, 0.48, -11.4, False, None),
        (0.98, 0.68, -11.4, False, None),
        (0.44, 0.14, -11.4, False, "taxi"),
    ]
    zsd_bus_specs = [
        (0.19, 0.49, +11.4, True),
        (0.40, 0.70, +11.4, True),
        (0.60, 0.90, +11.4, True),
        (0.49, 0.19, -11.4, False),
        (0.70, 0.40, -11.4, False),
        (0.90, 0.60, -11.4, False),
    ]

    # B) 20 Primorskoye Shosse dual-carriageway vehicles (18 cars + 2 buses) across 3+3 lanes
    # Eastbound (`hwy_s`) keeps West [0.10..0.32] & East [0.58..0.90] so ramp_off [0.33..0.415] & ramp_on [0.42..0.57] have >=20m clearance!
    prim_hwy_car_specs = [
        ("hwy_s", 0.12, 0.27, -3.3, True, None),
        ("hwy_s", 0.59, 0.81, -3.3, True, "taxi"),
        ("hwy_s", 0.69, 0.91, -3.3, True, None),
        ("hwy_s", 0.14, 0.29,  0.0, True, "van"),
        ("hwy_s", 0.58, 0.80,  0.0, True, None),
        ("hwy_s", 0.68, 0.90,  0.0, True, "taxi"),
        ("hwy_s", 0.08, 0.22, -2.0, True, None),
        ("hwy_s", 0.60, 0.82, +3.3, True, None),
        ("hwy_s", 0.70, 0.92, +3.3, True, "van"),
        ("hwy_n", 0.73, 0.51, +3.3, False, None),
        ("hwy_n", 0.61, 0.39, +3.3, False, "taxi"),
        ("hwy_n", 0.49, 0.27, +3.3, False, None),
        ("hwy_n", 0.76, 0.54,  0.0, False, None),
        ("hwy_n", 0.65, 0.43,  0.0, False, "van"),
        ("hwy_n", 0.53, 0.31,  0.0, False, None),
        ("hwy_n", 0.72, 0.50, -3.3, False, "taxi"),
        ("hwy_n", 0.60, 0.38, -3.3, False, None),
        ("hwy_n", 0.50, 0.28, -3.3, False, None),
    ]
    prim_hwy_bus_specs = [
        ("hwy_s", 0.64, 0.86, -3.3, True),
        ("hwy_n", 0.66, 0.44, +3.3, False),
    ]

    # C) 10 Cape Closed-Circuit vehicles (`cape_circuit`, ~780m seamless s % L, step=0.10 ~78m: 9 cars + 1 shuttle)
    # Phase phi_cape=0.075 puts 2 vehicles on Vozdushnaya St. (Y=-15..+25) at f=1120 (arch_01/10) while keeping f=471..505 cam_clear >= 8m & ENT_01=0
    phi_cape = 0.075
    cape_car_specs = [
        ((0.00 + phi_cape) % 1.0, 0.90, 0.0, "sedan"),
        ((0.10 + phi_cape) % 1.0, 0.90, 0.0, "taxi"),
        ((0.20 + phi_cape) % 1.0, 0.90, 0.0, "suv"),
        ((0.30 + phi_cape) % 1.0, 0.90, 0.0, "sedan"),
        ((0.40 + phi_cape) % 1.0, 0.90, 0.0, "van"),
        ((0.60 + phi_cape) % 1.0, 0.90, 0.0, "taxi"),
        ((0.70 + phi_cape) % 1.0, 0.90, 0.0, "van"),
        ((0.80 + phi_cape) % 1.0, 0.90, 0.0, "suv"),
        ((0.90 + phi_cape) % 1.0, 0.90, 0.0, "sedan"),
    ]
    cape_bus_specs = [
        ((0.50 + phi_cape) % 1.0, 0.90, 0.0),
    ]

    # D) 9 Twin Interchange Ramp + Vysotnaya vehicles (way/1093089822: 4 cars EB; way/1093089823: 4 cars + 1 bus WB)
    ramp_car_specs = [
        ("ramp_on",    0.00, 0.44, 0.0, True, "van"),
        ("ramp_on",    0.12, 0.56, 0.0, True, None),
        ("ramp_on",    0.24, 0.68, 0.0, True, "taxi"),
        ("ramp_on",    0.36, 0.80, 0.0, True, None),
        ("ramp_off_e", 0.00, 0.42, 0.0, True, None),
        ("ramp_off_e", 0.14, 0.56, 0.0, True, "taxi"),
        ("ramp_off_e", 0.67, 0.99, 0.0, True, "van"),
        ("ramp_off_w", 0.54, 0.98, 0.0, True, None),
    ]
    ramp_bus_specs = [
        ("ramp_off_e", 0.30, 0.72, 0.0, True),
    ]

    # E) 8 Прозрачный & Кристальный Bridge vehicles (3 cars + 1 bus on each bridge, staggered 2-lane echelon >=45m apart)
    bridge_car_specs = [
        ("proz", 0.02, 0.66, -1.6, True, None),
        ("proz", 0.28, 0.92, -1.6, True, "taxi"),
        ("proz", 0.15, 0.79, +1.6, True, "van"),
        ("kris", 0.02, 0.66, -1.8, True, "taxi"),
        ("kris", 0.28, 0.92, -1.8, True, None),
        ("kris", 0.15, 0.79, +1.8, True, "van"),
    ]
    bridge_bus_specs = [
        ("proz", 0.41, 0.99, +1.6, True),
        ("kris", 0.41, 0.99, +1.8, True),
    ]

    # F) 10 Savushkina St. vehicles passing Metro Begovaya (9 cars + 1 bus)
    sav_car_specs = [
        (-310.0,  70.0, -2.9, True, None),
        (-220.0, 160.0, -1.4, True, "taxi"),
        (-140.0, 240.0, -2.9, True, None),
        (-60.0,  310.0, -1.4, True, "van"),
        (20.0,   380.0, -2.9, True, None),
        (300.0,  -80.0, +27.6, False, None),
        (210.0, -170.0, +29.8, False, "taxi"),
        (110.0, -250.0, +27.6, False, None),
        (10.0,  -330.0, +29.8, False, "van"),
    ]
    sav_bus_specs = [
        (250.0, -130.0, +30.2, False),
    ]

    kf_road = sorted(set(list(range(230, total_frames + 1, 20)) + [total_frames]))
    kf_cape = sorted(set(list(range(230, total_frames + 1, 10)) + [total_frames]))
    created = []

    def _spawn_veh(name: str, mesh, sampler, frames_k):
        obj = bpy.data.objects.new(name, mesh)
        obj["stage"] = 3
        col.objects.link(obj)
        _gate_visibility(obj, total_frames, 230)
        _keyframe_spline_motion(obj, sampler, frames_k, interp="LINEAR")
        created.append(obj)

    car_idx = 0
    # 1. ZSD Cars (01..14)
    for f0, f1, lat, fwd, style in zsd_car_specs:
        car_idx += 1
        sampler = _make_lane_sampler(zsd_pts, zsd_arc, _zsd_z, f0 * zsd_len, f1 * zsd_len, lat, forward=fwd)
        _spawn_veh(f"SPB_Activity_Car_{car_idx:02d}", _pick_car_mesh(car_idx, style), sampler, kf_road)

    # 2. Primorskoye Shosse Cars (15..32)
    for kind_r, a0, a1, lat, fwd, style in prim_hwy_car_specs:
        car_idx += 1
        pts_i, arc_i, ln_i = (hwy_s_pts, hwy_s_arc, hwy_s_len) if kind_r == "hwy_s" else (hwy_n_pts, hwy_n_arc, hwy_n_len)
        sampler = _make_lane_sampler(pts_i, arc_i, _hwy_z, a0 * ln_i, a1 * ln_i, lat, forward=fwd)
        _spawn_veh(f"SPB_Activity_Car_{car_idx:02d}", _pick_car_mesh(car_idx, style), sampler, kf_road)

    # 3. Cape Circuit Cars (33..39, seamless closed loop s % L with step=10 keyframes)
    for p0, p_span, lat, style in cape_car_specs:
        car_idx += 1
        sampler = _make_lane_sampler(
            cape_circuit_pts, cape_circuit_arc, _cape_ground_z,
            p0 * cape_len, (p0 + p_span) * cape_len, lat, forward=True, closed=True,
        )
        _spawn_veh(f"SPB_Activity_Car_{car_idx:02d}", _pick_car_mesh(car_idx, style), sampler, kf_cape)

    # 4. Twin Interchange Ramp Cars (40..47, step=10 keyframes)
    for kind_r, a0, a1, lat, fwd, style in ramp_car_specs:
        car_idx += 1
        if kind_r == "ramp_on":
            sampler = _make_lane_sampler(ramp_on_pts, ramp_on_arc, _ramp_on_z, a0 * ramp_on_len, a1 * ramp_on_len, lat, forward=fwd)
        elif kind_r == "ramp_off_e":
            sampler = _make_lane_sampler(ramp_off_e_pts, ramp_off_e_arc, _ramp_off_z, a0 * ramp_off_e_len, a1 * ramp_off_e_len, lat, forward=fwd)
        else:
            sampler = _make_lane_sampler(ramp_off_w_pts, ramp_off_w_arc, _ramp_off_z, a0 * ramp_off_w_len, a1 * ramp_off_w_len, lat, forward=fwd)
        _spawn_veh(f"SPB_Activity_Car_{car_idx:02d}", _pick_car_mesh(car_idx, style), sampler, kf_cape)

    # 5. Прозрачный & Кристальный Bridge Cars (48..53, step=10 keyframes)
    for kind_r, a0, a1, lat, fwd, style in bridge_car_specs:
        car_idx += 1
        if kind_r == "proz":
            sampler = _make_lane_sampler(round_to_proz_pts, round_to_proz_arc, _proz_route_z, a0 * proz_len, a1 * proz_len, lat, forward=fwd)
        else:
            sampler = _make_lane_sampler(round_to_kris_pts, round_to_kris_arc, _kris_route_z, a0 * kris_len, a1 * kris_len, lat, forward=fwd)
        _spawn_veh(f"SPB_Activity_Car_{car_idx:02d}", _pick_car_mesh(car_idx, style), sampler, kf_cape)

    # 6. Savushkina St. Cars (54..62)
    for u0, u1, v_ln, fwd, style in sav_car_specs:
        car_idx += 1
        sampler = _make_savushkina_sampler(u0, u1, v_ln, forward=fwd)
        _spawn_veh(f"SPB_Activity_Car_{car_idx:02d}", _pick_car_mesh(car_idx, style), sampler, kf_road)

    # 7. 10 City Buses (`SPB_Activity_Bus_01..10`)
    bus_idx = 0
    for f0, f1, lat, fwd in zsd_bus_specs:
        bus_idx += 1
        sampler = _make_lane_sampler(zsd_pts, zsd_arc, _zsd_z, f0 * zsd_len, f1 * zsd_len, lat, forward=fwd)
        _spawn_veh(f"SPB_Activity_Bus_{bus_idx:02d}", bus_mesh, sampler, kf_road)

    for kind_r, a0, a1, lat, fwd in prim_hwy_bus_specs:
        bus_idx += 1
        pts_i, arc_i, ln_i = (hwy_s_pts, hwy_s_arc, hwy_s_len) if kind_r == "hwy_s" else (hwy_n_pts, hwy_n_arc, hwy_n_len)
        sampler = _make_lane_sampler(pts_i, arc_i, _hwy_z, a0 * ln_i, a1 * ln_i, lat, forward=fwd)
        _spawn_veh(f"SPB_Activity_Bus_{bus_idx:02d}", bus_mesh, sampler, kf_road)

    for p0, p_span, lat in cape_bus_specs:
        bus_idx += 1
        sampler = _make_lane_sampler(
            cape_circuit_pts, cape_circuit_arc, _cape_ground_z,
            p0 * cape_len, (p0 + p_span) * cape_len, lat, forward=True, closed=True,
        )
        _spawn_veh(f"SPB_Activity_Bus_{bus_idx:02d}", shuttle_mesh, sampler, kf_cape)

    for kind_r, a0, a1, lat, fwd in ramp_bus_specs:
        bus_idx += 1
        sampler = _make_lane_sampler(ramp_off_e_pts, ramp_off_e_arc, _ramp_off_z, a0 * ramp_off_e_len, a1 * ramp_off_e_len, lat, forward=fwd)
        _spawn_veh(f"SPB_Activity_Bus_{bus_idx:02d}", bus_mesh, sampler, kf_cape)

    for kind_r, a0, a1, lat, fwd in bridge_bus_specs:
        bus_idx += 1
        if kind_r == "proz":
            sampler = _make_lane_sampler(round_to_proz_pts, round_to_proz_arc, _proz_route_z, a0 * proz_len, a1 * proz_len, lat, forward=fwd)
        else:
            sampler = _make_lane_sampler(round_to_kris_pts, round_to_kris_arc, _kris_route_z, a0 * kris_len, a1 * kris_len, lat, forward=fwd)
        _spawn_veh(f"SPB_Activity_Bus_{bus_idx:02d}", bus_mesh, sampler, kf_cape)

    for u0, u1, v_ln, fwd in sav_bus_specs:
        bus_idx += 1
        sampler = _make_savushkina_sampler(u0, u1, v_ln, forward=fwd)
        _spawn_veh(f"SPB_Activity_Bus_{bus_idx:02d}", bus_mesh, sampler, kf_road)

    return created


# ==============================================================================
# 4. ANIMATED NEVA BAY CRUISERS & SAILING YACHTS WITH V-WAKES
# ==============================================================================

def _add_v_wake_ribbon(bm, stern_x: float, half_beam: float, wake_len: float, spread_w: float, mat_wake: int):
    """Adds a crisp feathered V-wake + center prop-wash foam ribbon sitting at Z=+0.035m above waterline."""
    n_seg = 10
    z_w = 0.035
    for side in (-1.0, 1.0):
        inner_v = []
        outer_v = []
        for i in range(n_seg + 1):
            t = i / n_seg
            xw = stern_x - t * wake_len
            yc = side * (half_beam * 0.55 + t * spread_w)
            w_band = 0.55 + 1.65 * t
            inner_v.append(bm.verts.new((xw, yc - side * w_band * 0.35, z_w)))
            outer_v.append(bm.verts.new((xw, yc + side * w_band * 0.65, z_w)))
        for i in range(n_seg):
            try:
                f = bm.faces.new((inner_v[i], outer_v[i], outer_v[i + 1], inner_v[i + 1]))
                f.material_index = mat_wake
                f.smooth = True
            except ValueError:
                pass
    # Centerline stern froth trail
    c_l = []
    c_r = []
    for i in range(7):
        t = i / 6.0
        xw = stern_x - t * (wake_len * 0.65)
        hw = half_beam * (0.28 + 0.25 * t)
        c_l.append(bm.verts.new((xw, -hw, z_w)))
        c_r.append(bm.verts.new((xw, hw, z_w)))
    for i in range(6):
        try:
            f = bm.faces.new((c_l[i], c_r[i], c_r[i + 1], c_l[i + 1]))
            f.material_index = mat_wake
            f.smooth = True
        except ValueError:
            pass


def _build_bay_cruise_boat(col, mat_list: list, water_z: float, total_frames: int) -> bpy.types.Object:
    # mats: [0=hull_white, 1=navy, 2=teak, 3=glass, 4=cabin_glow, 5=steel, 6=wake_foam, 7=nav_green, 8=nav_red]
    bm = bmesh.new()
    loa, beam = 32.0, 6.8
    hull_stations = [
        (-15.5, [(-2.4, 0.2), (-2.7, 1.5), (0.0, 1.5), (2.7, 1.5), (2.4, 0.2), (0.0, -0.55)]),
        (-6.0, [(-2.9, -0.1), (-3.3, 1.6), (0.0, 1.65), (3.3, 1.6), (2.9, -0.1), (0.0, -0.75)]),
        (5.5, [(-2.6, -0.1), (-3.1, 1.75), (0.0, 1.8), (3.1, 1.75), (2.6, -0.1), (0.0, -0.65)]),
        (13.0, [(-1.3, 0.0), (-1.8, 2.05), (0.0, 2.1), (1.8, 2.05), (1.3, 0.0), (0.0, -0.35)]),
        (16.2, [(-0.1, 0.4), (-0.15, 2.45), (0.0, 2.5), (0.15, 2.45), (0.1, 0.4), (0.0, 0.15)]),
    ]
    _loft_closed_sections(bm, hull_stations, mat_body=0, mat_cap=1, smooth=True)
    # Navy boot-top sheer stripe
    _add_box(bm, (-0.5, 0.0, 0.55), (26.0, 6.65, 0.42), mat_idx=1, smooth=True)
    # Teak fore/aft decks
    _add_box(bm, (-1.0, 0.0, 1.68), (24.0, 5.6, 0.14), mat_idx=2)
    # Lower panoramic glazed tour saloon + dark mullion pillars + warm interior illumination
    _add_box(bm, (-1.5, 0.0, 2.85), (18.5, 5.1, 2.2), mat_idx=3)
    _add_box(bm, (-1.5, 0.0, 2.80), (17.8, 4.5, 1.9), mat_idx=4)
    for mx in range(-10, 9, 2):
        _add_box(bm, (float(mx), 0.0, 2.85), (0.18, 5.18, 2.24), mat_idx=1)
    # Upper open sky-deck + stainless perimeter guardrail + bridge wheelhouse + radar mast
    _add_box(bm, (-1.5, 0.0, 4.05), (19.6, 5.3, 0.22), mat_idx=0)
    for ry in (-2.55, 2.55):
        _add_strut(bm, (-11.0, ry, 5.05), (7.8, ry, 5.05), radius=0.045, segments=6, mat_idx=5)
        for rx in range(-11, 9, 3):
            _add_strut(bm, (float(rx), ry, 4.15), (float(rx), ry, 5.05), radius=0.035, segments=5, mat_idx=5)
    _add_strut(bm, (-11.0, -2.55, 5.05), (-11.0, 2.55, 5.05), radius=0.045, segments=6, mat_idx=5)
    _add_box(bm, (4.8, 0.0, 4.95), (5.2, 4.1, 1.65), mat_idx=0, smooth=True)
    _add_box(bm, (5.5, 0.0, 5.05), (4.2, 4.16, 0.92), mat_idx=3)
    _add_strut(bm, (4.2, 0.0, 5.75), (3.5, 0.0, 8.6), radius=0.11, r_top=0.06, segments=8, mat_idx=5)
    _add_box(bm, (3.5, 0.0, 8.5), (0.35, 1.85, 0.14), mat_idx=0)
    # Starboard green & port red navigation lights
    _add_box(bm, (4.8, -2.2, 5.4), (0.28, 0.18, 0.22), mat_idx=7)
    _add_box(bm, (4.8, 2.2, 5.4), (0.28, 0.18, 0.22), mat_idx=8)
    # Trailing V-wake foam ribbon
    _add_v_wake_ribbon(bm, stern_x=-15.6, half_beam=3.0, wake_len=48.0, spread_w=12.5, mat_wake=6)

    obj = _finalize_mesh_object(
        bm, "SPB_Activity_Bay_CruiseBoat", "Mesh_SPB_Activity_Bay_CruiseBoat",
        col, mat_list, smooth_mats=(0, 1, 5, 6),
    )
    _gate_visibility(obj, total_frames, 230)

    # Open Gulf fairway clear of Peninsula, NW Breakwater & Park 300 Beach
    boat_pts = [(-480.0, -480.0), (-160.0, -445.0), (160.0, -460.0), (480.0, -560.0), (760.0, -680.0)]
    boat_arc = _polyline_arc_lengths(boat_pts)

    def _boat_sample(f: int):
        t = max(0.0, min(1.0, (f - 230) / max(1.0, float(total_frames - 230))))
        px, py, yaw = _sample_polyline_at_s(boat_pts, boat_arc, t * boat_arc[-1])
        bob = 0.06 * math.sin(f * 0.08)
        roll = 0.012 * math.sin(f * 0.06)
        pitch = 0.008 * math.cos(f * 0.07)
        return (px, py, water_z + bob, yaw, pitch, roll)

    kf = sorted(set(list(range(230, total_frames + 1, 20)) + [total_frames]))
    _keyframe_spline_motion(obj, _boat_sample, kf, interp="LINEAR")
    return obj


def _build_sailing_yacht(idx: int, mat_list: list, col, water_z: float, total_frames: int, path_pts, heel_rad: float) -> bpy.types.Object:
    # mats: [0=hull_white, 1=navy, 2=teak, 3=glass, 4=cabin_glow, 5=steel, 6=wake_foam, 7=nav_green, 8=nav_red, 9=sail_white]
    bm = bmesh.new()
    loa, beam, mast_h = 15.5, 4.1, 18.5
    hull_mi = 1 if (idx % 2 == 0) else 0
    stations = [
        (-0.48 * loa, [(-0.32 * beam, 0.85), (0.0, -0.30), (0.32 * beam, 0.85)]),
        (-0.18 * loa, [(-0.49 * beam, 0.94), (0.0, -0.46), (0.49 * beam, 0.94)]),
        (0.12 * loa, [(-0.46 * beam, 1.02), (0.0, -0.44), (0.46 * beam, 1.02)]),
        (0.36 * loa, [(-0.28 * beam, 1.15), (0.0, -0.28), (0.28 * beam, 1.15)]),
        (0.52 * loa, [(-0.03 * beam, 1.35), (0.0, -0.02), (0.03 * beam, 1.35)]),
    ]
    rings = []
    for sx, pts in stations:
        rings.append([bm.verts.new((sx, py, pz)) for py, pz in pts])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for q, mi in (
            ((r0[0], r1[0], r1[1], r0[1]), hull_mi),
            ((r0[1], r1[1], r1[2], r0[2]), hull_mi),
            ((r0[2], r1[2], r1[0], r0[0]), 2),  # teak deck
        ):
            try:
                f = bm.faces.new(q)
                f.material_index = mi
                f.smooth = True
            except ValueError:
                pass
    try:
        ft = bm.faces.new((rings[0][0], rings[0][1], rings[0][2]))
        ft.material_index = hull_mi
    except ValueError:
        pass

    # Heeled rig group (coachroof, mast, boom, billowing curved triangular mainsail + foresail jib)
    _add_box(bm, (0.2, 0.0, 1.25), (5.2, 2.2, 0.62), mat_idx=0, smooth=True)
    _add_box(bm, (0.4, 0.0, 1.30), (4.6, 2.26, 0.28), mat_idx=3)
    # Tapered mast + boom
    _add_strut(bm, (0.9, 0.0, 1.35), (0.6, 0.0, 1.35 + mast_h), radius=0.11, r_top=0.055, segments=8, mat_idx=5)
    _add_strut(bm, (0.85, 0.0, 2.60), (-5.6, 0.25, 2.55), radius=0.08, segments=6, mat_idx=5)

    # Billowing curved triangular mainsail (7 vertical ribs x belly curve)
    n_s = 7
    luff_vs, leech_vs = [], []
    for si in range(n_s + 1):
        t = si / n_s
        zm = 2.65 + t * (mast_h - 1.55)
        xm_f = 0.85 - t * 0.25
        xm_b = -5.5 + t * 6.05
        belly = 0.72 * math.sin(math.pi * t) + 0.16
        luff_vs.append(bm.verts.new((xm_f, 0.04, zm)))
        leech_vs.append(bm.verts.new((xm_b, belly, zm)))
    for si in range(n_s):
        try:
            f = bm.faces.new((luff_vs[si], leech_vs[si], leech_vs[si + 1], luff_vs[si + 1]))
            f.material_index = 9
            f.smooth = True
        except ValueError:
            pass

    # Billowing foresail / jib from forestay
    jib_luff, jib_leech = [], []
    for si in range(n_s + 1):
        t = si / n_s
        zj = 1.60 + t * (mast_h - 1.20)
        xj_f = 7.75 - t * 7.15
        xj_b = 1.45 - t * 0.85
        belly = 0.52 * math.sin(math.pi * t) + 0.12
        jib_luff.append(bm.verts.new((xj_f, 0.02, zj)))
        jib_leech.append(bm.verts.new((xj_b, belly, zj)))
    for si in range(n_s):
        try:
            f = bm.faces.new((jib_luff[si], jib_leech[si], jib_leech[si + 1], jib_luff[si + 1]))
            f.material_index = 9
            f.smooth = True
        except ValueError:
            pass

    # Trailing V-wake foam ribbon (kept horizontal on water plane, unheeled by pre-rotating or keeping small)
    _add_v_wake_ribbon(bm, stern_x=-0.48 * loa, half_beam=1.6, wake_len=24.0, spread_w=5.8, mat_wake=6)

    obj = _finalize_mesh_object(
        bm, f"SPB_Activity_Sailing_Yacht_{idx:02d}", f"Mesh_SPB_Activity_Sailing_Yacht_{idx:02d}",
        col, mat_list, smooth_mats=(0, 1, 5, 6, 9),
    )
    _gate_visibility(obj, total_frames, 230)

    arc = _polyline_arc_lengths(path_pts)

    def _yacht_sample(f: int):
        t = max(0.0, min(1.0, (f - 230) / max(1.0, float(total_frames - 230))))
        px, py, yaw = _sample_polyline_at_s(path_pts, arc, t * arc[-1])
        bob = 0.05 * math.sin(f * 0.09 + idx * 1.4)
        roll = heel_rad + 0.02 * math.sin(f * 0.07 + idx)
        return (px, py, water_z + bob, yaw, 0.0, roll)

    kf = sorted(set(list(range(230, total_frames + 1, 20)) + [total_frames]))
    _keyframe_spline_motion(obj, _yacht_sample, kf, interp="LINEAR")
    return obj


def _build_animated_water_vessels(col, mats, total_frames: int) -> list[bpy.types.Object]:
    water_z = _detect_gulf_water_z()
    mat_hull_w = _resolve_mat(mats, ["visitor_white_sculpt"], "Mat_Activity_Vessel_HullWhite", (0.90, 0.91, 0.93, 1.0), roughness=0.22, coat=0.55)
    mat_navy = _resolve_mat(mats, ["exhibition_cobalt_blue"], "Mat_Activity_Vessel_Navy", (0.04, 0.11, 0.24, 1.0), metallic=0.20, roughness=0.24, coat=0.55)
    mat_teak = _resolve_mat(mats, ["visitor_wood_slat", "cottage_wall_wood"], "Mat_Activity_Vessel_Teak", (0.44, 0.28, 0.15, 1.0), roughness=0.68)
    mat_glass = _resolve_mat(mats, ["begovaya_metro_glass", "atrium_clear_glass"], "Mat_Activity_Vessel_Glass", (0.05, 0.10, 0.15, 1.0), roughness=0.05)
    mat_cabin = _resolve_mat(mats, [], "Mat_Activity_Boat_CabinGlow", (1.0, 0.84, 0.54, 1.0), roughness=0.20, emission_color=(1.0, 0.80, 0.44, 1.0), emission_strength=2.4)
    mat_steel = _resolve_mat(mats, ["brushed_stainless", "steel_columns"], "Mat_Activity_Vessel_Steel", (0.74, 0.76, 0.80, 1.0), metallic=0.90, roughness=0.20)
    mat_wake = mats.get("water_wake_foam") if mats else None
    if mat_wake is None:
        mat_wake = _build_wake_foam_fallback()
    mat_nav_g = _resolve_mat(mats, [], "Mat_Activity_Boat_NavGreen", (0.08, 0.92, 0.28, 1.0), emission_color=(0.08, 0.92, 0.28, 1.0), emission_strength=6.0)
    mat_nav_r = _resolve_mat(mats, [], "Mat_Activity_Boat_NavRed", (0.95, 0.08, 0.05, 1.0), emission_color=(0.95, 0.08, 0.05, 1.0), emission_strength=6.0)
    mat_sail = _resolve_mat(mats, [], "Mat_Activity_Sail_White", (0.94, 0.95, 0.96, 1.0), roughness=0.58)

    base_mats = [mat_hull_w, mat_navy, mat_teak, mat_glass, mat_cabin, mat_steel, mat_wake, mat_nav_g, mat_nav_r]
    yacht_mats = base_mats + [mat_sail]

    cruise = _build_bay_cruise_boat(col, base_mats, water_z, total_frames)
    # Sprint 44: Vibrant St. Petersburg summer Neva Bay fleet (1 cruise boat + 11 sailing yachts w/ crisp white V-wakes
    # across Lakhta Bay, Flag Piers, Park 300, Yakhtenny Bridge & Krestovsky Channel!)
    yacht_routes = [
        ([(-620.0, -640.0), (-260.0, -595.0), (80.0, -560.0)], math.radians(10.0)),
        ([(980.0, -880.0), (700.0, -795.0), (420.0, -710.0)], math.radians(-11.0)),
        ([(-150.0, -780.0), (190.0, -815.0), (520.0, -840.0)], math.radians(9.0)),
        # New boats right in s44_04 (Yakhtenny/ZSD/Krestovsky channel) & s44_05 (Flag Piers / Lakhta Bay)!
        ([(1680.0, -960.0), (1860.0, -1045.0), (1995.0, -1135.0)], math.radians(8.5)),
        ([(2010.0, -1090.0), (1845.0, -990.0), (1685.0, -905.0)], math.radians(-9.5)),
        ([(1560.0, -875.0), (1765.0, -945.0), (1935.0, -1025.0)], math.radians(10.5)),
        ([(1080.0, -780.0), (1340.0, -840.0), (1620.0, -910.0)], math.radians(-8.0)),
        ([(280.0, -420.0), (490.0, -510.0), (700.0, -620.0)], math.radians(9.5)),
        ([(-280.0, -360.0), (-40.0, -420.0), (210.0, -490.0)], math.radians(-10.0)),
        ([(610.0, -660.0), (860.0, -760.0), (1120.0, -860.0)], math.radians(11.0)),
        ([(1560.0, -1260.0), (1820.0, -1340.0), (2060.0, -1410.0)], math.radians(-7.5)),
    ]
    yachts = [
        _build_sailing_yacht(i + 1, yacht_mats, col, water_z, total_frames, pts, heel)
        for i, (pts, heel) in enumerate(yacht_routes)
    ]
    return [cruise] + yachts


# ==============================================================================
# 5. 100 REAL 3D-SCANNED & MOCAP-POSED PEDESTRIANS (86 WALKING + 14 STANDING)
# ==============================================================================

def _ensure_ped_material_images_packed(mesh_data):
    """Guarantees every `TEX_IMAGE` node inside an imported pedestrian mesh's materials has a valid packed image."""
    def _walk_nt(nt):
        if not nt:
            return
        for node in nt.nodes:
            if node.type == "TEX_IMAGE" and node.image is not None:
                if node.image.packed_file is None:
                    try:
                        node.image.pack()
                    except Exception:
                        pass
            elif node.type == "GROUP" and node.node_tree is not None:
                _walk_nt(node.node_tree)

    for mat in mesh_data.materials:
        if mat is not None and mat.node_tree is not None:
            _walk_nt(mat.node_tree)


def _load_pedestrian_prototypes():
    """
    Loads the 12 upgraded St. Petersburg pedestrian `.blend` meshes (`6` mid-stride `walking` + `6` relaxed `standing`)
    from `assets_3d/manifest.json` ONCE each for zero-overhead mesh-data instancing (`bpy.data.objects.new(name, proto)`).
    """
    base_dir = os.path.dirname(os.path.abspath(__file__))
    manifest_path = os.path.join(base_dir, "assets_3d", "manifest.json")
    if not os.path.isfile(manifest_path):
        raise FileNotFoundError(f"Missing Sprint 21 pedestrian asset manifest: {manifest_path}")
    with open(manifest_path, "r", encoding="utf-8") as fh:
        manifest = json.load(fh)

    walking_protos = []
    standing_protos = []
    for entry in manifest.get("pedestrians", []):
        obj_name = entry["object_name"]
        mesh_name = f"Mesh_SPB_Activity_{obj_name}"
        proto_h = float(entry.get("height_m", 1.75))
        proto_mesh = bpy.data.meshes.get(mesh_name)
        if proto_mesh is None:
            blend_path = os.path.join(base_dir, "assets_3d", entry["file"])
            if not os.path.isfile(blend_path):
                blend_path = entry.get("abs_path", blend_path)
            with bpy.data.libraries.load(blend_path, link=False) as (data_from, data_to):
                if obj_name in data_from.objects:
                    data_to.objects = [obj_name]
                elif data_from.objects:
                    data_to.objects = [data_from.objects[0]]
            appended_obj = data_to.objects[0] if data_to.objects else None
            if appended_obj is None or appended_obj.type != "MESH":
                raise RuntimeError(f"Failed to load mesh object {obj_name} from {blend_path}")
            proto_mesh = appended_obj.data
            proto_mesh.name = mesh_name
            _ensure_ped_material_images_packed(proto_mesh)
            bpy.data.objects.remove(appended_obj, do_unlink=True)
        else:
            _ensure_ped_material_images_packed(proto_mesh)

        rec = (proto_mesh, proto_h, entry.get("key", obj_name))
        if entry.get("pose") == "walking":
            walking_protos.append(rec)
        else:
            standing_protos.append(rec)

    if not walking_protos or not standing_protos:
        raise RuntimeError(f"Incomplete pedestrian library: walk={len(walking_protos)}, stand={len(standing_protos)}")
    return walking_protos, standing_protos


def _build_pedestrian_cluster(
    name: str,
    offsets_xyz_yaw_scale,
    sample_fn,
    col,
    walking_protos: list,
    total_frames: int,
    cycle_offset: int = 0,
    seed_base: int = 0,
    z_fn=None,
) -> list[bpy.types.Object]:
    """
    Creates individual mesh-instanced walking pedestrians along a path using the 6 mid-stride
    walking prototypes from `assets_3d/pedestrians/`. Each person's exact Z is evaluated at
    their own world `(wx, wy)` so staircase steps and ramps have zero floating/sinking feet!
    """
    kf = sorted(set(list(range(230, total_frames + 1, 18)) + [total_frames]))
    group_samples = {f: sample_fn(f) for f in kf}
    created = []
    for idx, (ox, oy, oz, oyaw, sh) in enumerate(offsets_xyz_yaw_scale):
        proto_mesh, proto_h, _ = walking_protos[(seed_base + idx) % len(walking_protos)]
        obj_name = f"{name}_P{idx + 1:02d}"
        obj = bpy.data.objects.new(obj_name, proto_mesh)
        col.objects.link(obj)
        obj["stage"] = 3
        sc = max(0.94, min(1.06, sh / max(1.4, proto_h)))
        obj.scale = (sc, sc, sc)
        _gate_visibility(obj, total_frames, 230)

        phase = 0.85 * idx + cycle_offset * 1.1
        def _person_sample(f: int, _ox=ox, _oy=oy, _oz=oz, _oyaw=oyaw, _ph=phase):
            cx, cy, cz, cyaw, cpitch, croll = group_samples[f]
            ca, sa = math.cos(cyaw), math.sin(cyaw)
            wx = cx + _ox * ca - _oy * sa
            wy = cy + _ox * sa + _oy * ca
            bob = 0.015 * abs(math.sin(f * 0.25 + _ph))
            wz = (z_fn(wx, wy) + _oz + bob) if z_fn is not None else (cz + _oz + bob)
            return (wx, wy, wz, cyaw + _oyaw, 0.0, 0.0)

        _keyframe_spline_motion(obj, _person_sample, kf, interp="LINEAR")
        created.append(obj)
    return created


def _build_standing_pedestrian(
    name: str,
    loc_xyz,
    yaw: float,
    scale_h: float,
    proto_rec,
    col,
    total_frames: int,
) -> bpy.types.Object:
    """Places a single mesh-instanced relaxed standing pedestrian (conversing / phone / waiting) grounded at Z."""
    proto_mesh, proto_h, _ = proto_rec
    obj = bpy.data.objects.new(name, proto_mesh)
    col.objects.link(obj)
    obj["stage"] = 3
    sc = max(0.95, min(1.05, scale_h / max(1.4, proto_h)))
    obj.location = loc_xyz
    obj.rotation_euler = (0.0, 0.0, yaw)
    obj.scale = (sc, sc, sc)
    _gate_visibility(obj, total_frames, 230)
    return obj


def _build_animated_pedestrians(col, mats, total_frames: int, z_sampler, roads_by_id: dict) -> list[bpy.types.Object]:
    walking_protos, standing_protos = _load_pedestrian_prototypes()

    def _make_walk_sampler(pts, z_fn, bounce_seed: float = 0.0):
        arc = _polyline_arc_lengths(pts)
        def _fn(f: int):
            t = max(0.0, min(1.0, (f - 230) / max(1.0, float(total_frames - 230))))
            px, py, yaw = _sample_polyline_at_s(pts, arc, t * arc[-1])
            pz = z_fn(px, py)
            return (px, py, pz, yaw, 0.0, 0.0)
        return _fn

    created = []

    # --- A. LAKHTA ARCH COURTYARD, STAIRS, BUS STOP, ENTRANCE SIDEWALK & EAST QUAY ---
    plaza1_offsets = [
        (-2.8, -1.4, 0.0, 0.12, 1.75), (-2.1, -0.7, 0.0, -0.10, 1.68),
        (-0.4,  1.2, 0.0, 0.06, 1.80), (1.2,  -1.5, 0.0, -0.14, 1.71),
        (2.4,   0.9, 0.0, 0.18, 1.69), (3.3,   0.2, 0.0, -0.05, 1.78),
    ]
    created.extend(_build_pedestrian_cluster(
        "SPB_Activity_Pedestrians_Plaza",
        plaza1_offsets,
        _make_walk_sampler([(65.0, -48.0), (102.0, -48.0)], lambda x, y: 0.432, 0.0),
        col, walking_protos, total_frames, cycle_offset=0, seed_base=0, z_fn=lambda x, y: 0.432,
    ))

    def _east_park_path_z(x, y):
        return max(0.095, _terrain_z_at(x, y, z_sampler) + 0.08)

    plaza2_offsets = [
        (-2.0, -0.9, 0.0, 0.08, 1.74), (-1.4, -0.1, 0.0, -0.12, 1.68),
        (-0.1,  1.0, 0.0, 0.04, 1.80), (0.9,  -1.1, 0.0, -0.08, 1.72),
        (1.8,   0.7, 0.0, 0.14, 1.69), (2.2,   0.0, 0.0, -0.09, 1.77),
    ]
    created.extend(_build_pedestrian_cluster(
        "SPB_Activity_Pedestrians_Plaza_02",
        plaza2_offsets,
        _make_walk_sampler([(152.0, 6.5), (182.0, 6.5)], _east_park_path_z, 0.0),
        col, walking_protos, total_frames, cycle_offset=1, seed_base=6, z_fn=_east_park_path_z,
    ))

    def _passage_ramp_z(xp, _yp=0.0):
        if xp >= 104.0:
            return 0.432
        elif xp >= 70.0:
            sp = (104.0 - xp) / 34.0
            sm = sp * sp * (3.0 - 2.0 * sp)
            return 0.432 + (1.350 - 0.432) * sm
        elif xp >= 68.0:
            return 1.350
        elif xp >= 58.0:
            sp = (xp - 58.0) / 10.0
            sm = sp * sp * (3.0 - 2.0 * sp)
            return 0.432 + (1.350 - 0.432) * sm
        return 0.432

    # Staggered organic pairs walking through covered passage under awning (zero linear queue)
    plaza3_offsets = [
        (-4.6, -1.55, 0.0,  0.14, 1.78), (-3.7, -0.70, 0.0, -0.12, 1.68),
        ( 1.5,  1.35, 0.0, -0.10, 1.82), ( 2.6,  0.50, 0.0,  0.16, 1.70),
    ]
    created.extend(_build_pedestrian_cluster(
        "SPB_Activity_Pedestrians_Plaza_03",
        plaza3_offsets,
        _make_walk_sampler([(104.0, 15.8), (54.0, 15.8), (42.0, 13.5), (35.0, 6.5)], _passage_ramp_z, 2.2),
        col, walking_protos, total_frames, cycle_offset=0, seed_base=14, z_fn=_passage_ramp_z,
    ))

    # 5 people ascending the 22-step Northern Granite Staircase (`Y=+134->+112, X=+16..+44`, exact per-step Z!)
    def _north_stair_step_z(x, y):
        return 0.12 + 2.98 * max(0.0, min(1.0, (136.5 - y) / 23.0)) + 0.015

    north_stairs_offsets = [
        (-0.35, -8.5, 0.0,  0.10, 1.77),
        ( 0.25, -2.0, 0.0, -0.08, 1.68),
        (-0.10, -1.1, 0.0,  0.08, 1.80),
    ]
    created.extend(_build_pedestrian_cluster(
        "SPB_Activity_Pedestrians_NorthStairs",
        north_stairs_offsets,
        _make_walk_sampler([(26.0, 129.0), (26.0, 113.5)], _north_stair_step_z, 1.7),
        col, walking_protos, total_frames, cycle_offset=1, seed_base=16, z_fn=_north_stair_step_z,
    ))

    north_stairs2_offsets = [
        (-0.20, -1.5, 0.0, -0.10, 1.72),
        ( 0.25, +3.8, 0.0,  0.14, 1.70),
    ]
    created.extend(_build_pedestrian_cluster(
        "SPB_Activity_Pedestrians_NorthStairs_02",
        north_stairs2_offsets,
        _make_walk_sampler([(40.0, 134.5), (40.0, 120.5)], _north_stair_step_z, 0.5),
        col, walking_protos, total_frames, cycle_offset=0, seed_base=19, z_fn=_north_stair_step_z,
    ))

    # 3 commuters walking along Vysotnaya sidewalk past bus shelter «Лахта Центр»
    # Centered at Y=137.75 (between stairs Y=136.62 & bench backrest Y=138.77), well-separated silhouettes
    bus_stop_offsets = [
        (-2.2, -0.35, 0.0,  0.08, 1.75),
        (-0.2,  0.45, 0.0, -0.10, 1.68),
        ( 2.5,  0.05, 0.0,  0.04, 1.81),
    ]
    created.extend(_build_pedestrian_cluster(
        "SPB_Activity_Pedestrians_BusStop",
        bus_stop_offsets,
        _make_walk_sampler([(48.0, 137.75), (20.0, 137.75)], lambda x, y: 0.12, 0.9),
        col, walking_protos, total_frames, cycle_offset=0, seed_base=21, z_fn=lambda x, y: 0.12,
    ))

    # 4 visitors along Arch western sidewalk — shifted to `X=119.7` (`local_y in [-0.45..+0.40]`)
    # Guarantees `minX >= 118.95 > 117.5` (ZERO northern stone ramp wedge clip!), `maxX <= 120.55 < 121.5` (clear of carriageway!),
    # and >= 1.0m lateral separation from standing sidewalk pedestrians at `X = 118.2..118.4`.
    ent_sidewalk_offsets = [
        (-2.4, -0.42, 0.0,  0.06, 1.77),
        (-1.2,  0.34, 0.0, -0.08, 1.69),
        ( 1.0, -0.35, 0.0,  0.04, 1.82),
        ( 2.5,  0.38, 0.0, -0.10, 1.71),
    ]
    created.extend(_build_pedestrian_cluster(
        "SPB_Activity_Pedestrians_EntranceSidewalk",
        ent_sidewalk_offsets,
        _make_walk_sampler([(119.7, -34.0), (119.7, 22.0)], lambda x, y: 0.10, 1.3),
        col, walking_protos, total_frames, cycle_offset=1, seed_base=24, z_fn=lambda x, y: 0.10,
    ))

    # 4 strollers along Eastern Coastal Park waterfront quay (`X=203.6, Y=-45->+35, Z=0.08m`)
    east_quay_offsets = [
        (-2.4, -0.65, 0.0,  0.10, 1.73),
        (-0.6,  0.65, 0.0, -0.08, 1.69),
        ( 0.4,  0.10, 0.0,  0.14, 1.80),
        ( 2.3, -0.55, 0.0, -0.06, 1.68),
    ]
    created.extend(_build_pedestrian_cluster(
        "SPB_Activity_Pedestrians_EastQuay",
        east_quay_offsets,
        _make_walk_sampler([(203.6, -45.0), (203.6, 35.0)], lambda x, y: 0.08, 2.1),
        col, walking_protos, total_frames, cycle_offset=0, seed_base=28, z_fn=lambda x, y: 0.08,
    ))

    # --- A2. 14 RELAXED STANDING PEDESTRIANS (Zero overlap with walking lanes, ramps, carriageway, or camera) ---
    standing_specs = [
        # Vysotnaya Bus Stop waiting commuters (`arch_19` / `arch_20` — strictly clear of bench Y=[138.77..140.17], urn & kerb Y=141.73!)
        ("SPB_Activity_Ped_Stand_BusStop_01", (31.05, 139.50, 0.12), -1.35, 1.78, 0),
        ("SPB_Activity_Ped_Stand_BusStop_02", (32.85, 139.30, 0.12), -1.75, 1.69, 3),
        ("SPB_Activity_Ped_Stand_BusStop_03", (37.20, 140.85, 0.12),  2.25, 1.82, 4),
        # Entrance Arch Courtyard conversing pairs (`act_02` / `arch_01`, flat Z=0.432 apron clear of camera & Plaza_03 lane)
        ("SPB_Activity_Ped_Stand_Awning_01",  (104.0, 6.2, 0.432), -0.55, 1.70, 5),
        ("SPB_Activity_Ped_Stand_Awning_02",  (105.1, 5.6, 0.432),  2.55, 1.81, 1),
        ("SPB_Activity_Ped_Stand_Plaza_01",   (81.0, -39.5, 0.432), -0.65, 1.68, 2),
        ("SPB_Activity_Ped_Stand_Plaza_02",   (82.1, -40.2, 0.432),  2.45, 1.79, 0),
        # Entrance West Sidewalk (`arch_21` / `arch_10` — X=118.25..118.40, minX>=117.85>117.5, clear of walkers at 119.7!)
        ("SPB_Activity_Ped_Stand_Sidewalk_01", (118.30, -4.5, 0.10),  0.35, 1.82, 4),
        ("SPB_Activity_Ped_Stand_Sidewalk_02", (118.35,  2.2, 0.10), -0.45, 1.69, 3),
        ("SPB_Activity_Ped_Stand_Sidewalk_03", (118.28,  9.6, 0.10), -1.15, 1.70, 5),
        # East Coastal Park & Waterfront Quay Overlook (clear of Plaza_02 Y=6.5 & EastQuay X=203.6)
        ("SPB_Activity_Ped_Stand_Park_01", (166.5,  9.4, _east_park_path_z(166.5, 9.4)), -0.80, 1.78, 1),
        ("SPB_Activity_Ped_Stand_Park_02", (167.5,  8.9, _east_park_path_z(167.5, 8.9)),  2.25, 1.68, 2),
        ("SPB_Activity_Ped_Stand_Quay_01", (205.6, -12.0, 0.08),  0.05, 1.78, 0),
        ("SPB_Activity_Ped_Stand_Quay_02", (205.7, -10.9, 0.08), -0.25, 1.70, 5),
    ]
    for s_name, s_loc, s_yaw, s_h, s_idx in standing_specs:
        created.append(_build_standing_pedestrian(
            s_name, s_loc, s_yaw, s_h, standing_protos[s_idx % len(standing_protos)], col, total_frames,
        ))

    # --- A3. SPRINT 28 (#726): 14 METRO LINE 3 PASSENGERS & COMMUTERS (0 new textures, 100% packed instancing) ---
    # 5 on Station «Беговая» East platform (Z=-17.40m, X in [1385..1396], Y in [164..192], >=1.2m clear of columns/PSD/benches/walls)
    # 4 on Station «Зенит» West platform (Z=-17.40m, X in [1878.8..1884.0], Y in [-1692..-1660], >=1.2m clear of columns/PSD/right vitrine)
    # 5 on Station «Зенит» dark asphalt surface plaza outside 12 glass doors (Z=0.72m, X in [1862..1876], Y in [-1618..-1598])
    metro_ped_specs = [
        # Station «Беговая» underground platform (metro_02, f=800 — all 5 unoccluded by chrome columns!)
        ("SPB_Activity_Ped_Metro_Beg_01", (1390.52,   191.50, -17.40),  2.85, 1.80, "stand", 4),
        ("SPB_Activity_Ped_Metro_Beg_02", (1393.09,   189.48, -17.40), -1.78, 1.72, "walk",  2),
        ("SPB_Activity_Ped_Metro_Beg_03", (1387.62,   179.54, -17.40), -2.65, 1.70, "stand", 5),
        ("SPB_Activity_Ped_Metro_Beg_04", (1389.65,   176.64, -17.40),  1.30, 1.78, "walk",  0),
        ("SPB_Activity_Ped_Metro_Beg_05", (1385.06,   169.87, -17.40),  2.95, 1.74, "stand", 1),
        # Station «Зенит» underground platform (metro_03, f=800 — unoccluded across PSD & open center concourse, clear of columns & right vitrine!)
        ("SPB_Activity_Ped_Metro_Zen_01", (1881.90, -1665.89, -17.40), -1.65, 1.77, "walk",  3),
        ("SPB_Activity_Ped_Metro_Zen_02", (1879.27, -1667.33, -17.40), -1.35, 1.70, "stand", 3),
        ("SPB_Activity_Ped_Metro_Zen_03", (1879.17, -1675.83, -17.40),  1.75, 1.81, "walk",  0),
        ("SPB_Activity_Ped_Metro_Zen_04", (1881.58, -1682.39, -17.40),  0.25, 1.74, "stand", 4),
        # Station «Зенит» surface dark asphalt plaza outside 12 glass doors (metro_04, f=1120)
        ("SPB_Activity_Ped_Metro_ZenSurf_01", (1864.80, -1613.80, 0.72),  0.28, 1.71, "walk",  3),
        ("SPB_Activity_Ped_Metro_ZenSurf_02", (1868.40, -1610.20, 0.72), -2.75, 1.80, "walk",  0),
        ("SPB_Activity_Ped_Metro_ZenSurf_03", (1870.20, -1614.40, 0.72),  1.15, 1.69, "stand", 3),
        ("SPB_Activity_Ped_Metro_ZenSurf_04", (1872.60, -1607.00, 0.72),  0.10, 1.78, "walk",  1),
        ("SPB_Activity_Ped_Metro_ZenSurf_05", (1873.80, -1605.40, 0.72), -0.12, 1.72, "walk",  5),
    ]
    for m_name, m_loc, m_yaw, m_h, m_pose, m_idx in metro_ped_specs:
        proto_pool = walking_protos if m_pose == "walk" else standing_protos
        created.append(_build_standing_pedestrian(
            m_name, m_loc, m_yaw, m_h, proto_pool[m_idx % len(proto_pool)], col, total_frames,
        ))

    # --- A4. SPRINT 29 (#736 / #739): 4 STANDING COMMUTERS INSIDE «НеВа» CAR #1 SALON ---
    # Parented directly to `SPB_Metro_Line3_Train_Northbound` (exact local Car #1 aisle spots, Z_floor_local=1.048m,
    # >=4.8m ahead of metro_06 camera, clear of split-lyre poles, seats, windscreens & overhead handrails; 0 new textures!)
    nb_train = bpy.data.objects.get("SPB_Metro_Line3_Train_Northbound")
    if nb_train is not None:
        salon_ped_specs = [
            ("SPB_Activity_Ped_Metro_Salon_01", (-0.34, -33.125, 1.048), -0.35, 1.71, 3),
            ("SPB_Activity_Ped_Metro_Salon_02", ( 0.38, -31.275, 1.048),  2.65, 1.77, 4),
            ("SPB_Activity_Ped_Metro_Salon_03", (-0.36, -27.475, 1.048),  0.45, 1.69, 5),
            ("SPB_Activity_Ped_Metro_Salon_04", ( 0.34, -24.925, 1.048), -2.55, 1.76, 0),
        ]
        for s_name, s_loc, s_yaw, s_h, s_idx in salon_ped_specs:
            p_obj = _build_standing_pedestrian(
                s_name, s_loc, s_yaw, s_h, standing_protos[s_idx % len(standing_protos)], col, total_frames,
            )
            p_obj.parent = nb_train
            p_obj.matrix_parent_inverse = Matrix.Identity(4)
            created.append(p_obj)

    # --- B. METRO BEGOVAYA CROSSWALKS & PLAZA (20 commuters: 8 + 6 + 6) ---
    ox_b, oy_b = BEGOVAYA_INTERSECTION_XY
    def _beg_xy(u, v):
        return (ox_b + u * SAV_UX + v * SAV_VX, oy_b + u * SAV_UY + v * SAV_VY)

    beg1_offsets = [
        (-3.9, -1.1, 0.0,  0.10, 1.75), (-2.9, 0.8, 0.0, -0.08, 1.68),
        (-1.4, -0.5, 0.0,  0.12, 1.80), (-0.4, 1.1, 0.0, -0.06, 1.69),
        ( 1.0, -1.2, 0.0,  0.07, 1.72), ( 2.3, 0.6, 0.0, -0.11, 1.78),
        ( 3.1, -0.3, 0.0,  0.05, 1.70), ( 4.2, 1.0, 0.0, -0.09, 1.76),
    ]
    created.extend(_build_pedestrian_cluster(
        "SPB_Activity_Pedestrians_Begovaya",
        beg1_offsets,
        _make_walk_sampler([_beg_xy(-34.0, -8.5), _beg_xy(4.0, -8.5)], lambda x, y: _terrain_z_at(x, y, z_sampler) + 0.145, 0.7),
        col, walking_protos, total_frames, cycle_offset=1, seed_base=32,
        z_fn=lambda x, y: _terrain_z_at(x, y, z_sampler) + 0.145,
    ))

    beg2_offsets = [
        (-2.5, -0.8, 0.0,  0.09, 1.73), (-1.2, 0.9, 0.0, -0.10, 1.68),
        ( 0.0, -0.5, 0.0,  0.04, 1.79), ( 0.9, 1.0, 0.0, -0.06, 1.71),
        ( 2.0, -0.9, 0.0,  0.14, 1.69), ( 2.9, 0.5, 0.0, -0.08, 1.77),
    ]
    created.extend(_build_pedestrian_cluster(
        "SPB_Activity_Pedestrians_Begovaya_02",
        beg2_offsets,
        _make_walk_sampler([_beg_xy(-12.0, -7.2), _beg_xy(14.0, -7.2)], lambda x, y: _terrain_z_at(x, y, z_sampler) + 0.16, 1.8),
        col, walking_protos, total_frames, cycle_offset=0, seed_base=40,
        z_fn=lambda x, y: _terrain_z_at(x, y, z_sampler) + 0.16,
    ))

    created.extend(_build_pedestrian_cluster(
        "SPB_Activity_Pedestrians_Begovaya_03",
        beg2_offsets,
        _make_walk_sampler([_beg_xy(36.0, 36.5), _beg_xy(-2.0, 36.5)], lambda x, y: _terrain_z_at(x, y, z_sampler) + 0.145, 2.9),
        col, walking_protos, total_frames, cycle_offset=1, seed_base=46,
        z_fn=lambda x, y: _terrain_z_at(x, y, z_sampler) + 0.145,
    ))

    # --- C. PARK 300-LETIYA LIGHTHOUSE & BEACH BOARDWALK (22 strollers: 8 + 8 + 6) ---
    created.extend(_build_pedestrian_cluster(
        "SPB_Activity_Pedestrians_Park300",
        beg1_offsets,
        _make_walk_sampler([(1234.0, -430.0), (1256.0, -575.0)], lambda x, y: 0.64, 0.4),
        col, walking_protos, total_frames, cycle_offset=0, seed_base=52, z_fn=lambda x, y: 0.64,
    ))
    created.extend(_build_pedestrian_cluster(
        "SPB_Activity_Pedestrians_Park300_02",
        beg1_offsets,
        _make_walk_sampler([(1195.0, -644.0), (1315.0, -725.0)], lambda x, y: 0.62, 1.6),
        col, walking_protos, total_frames, cycle_offset=1, seed_base=60, z_fn=lambda x, y: 0.62,
    ))
    created.extend(_build_pedestrian_cluster(
        "SPB_Activity_Pedestrians_Park300_03",
        beg2_offsets,
        _make_walk_sampler([(1196.0, -275.0), (1214.0, -362.0)], lambda x, y: 0.64, 2.4),
        col, walking_protos, total_frames, cycle_offset=0, seed_base=68, z_fn=lambda x, y: 0.64,
    ))

    # --- D. YAKHTENNY BRIDGE & GAZPROM ARENA STAIRCASES (12 people: 6 + 6) ---
    y_raw = (roads_by_id.get("way/419266626") or {}).get("pts_xy") or YAKHTENNY_FALLBACK_SPINE[:6]
    y_tail = (roads_by_id.get("way/639145129") or {}).get("pts_xy") or YAKHTENNY_FALLBACK_SPINE[5:]
    yakh_pts = _resample_polyline(list(y_raw) + list(y_tail)[1:], step=14.0)
    yakh_arc = _polyline_arc_lengths(yakh_pts)
    yakh_len = max(1.0, yakh_arc[-1])

    def _yakh_sample(f: int):
        t = max(0.0, min(1.0, (f - 230) / max(1.0, float(total_frames - 230))))
        u = 0.16 + 0.56 * t
        px, py, yaw = _sample_polyline_at_s(yakh_pts, yakh_arc, u * yakh_len)
        nx, ny = -math.sin(yaw), math.cos(yaw)
        vx = px + nx * 2.6
        vy = py + ny * 2.6
        vz = 3.2 + 1.3 * u + 13.7 * (math.sin(math.pi * u) ** 1.15) + 0.12
        return (vx, vy, vz, yaw, 0.0, 0.0)

    created.extend(_build_pedestrian_cluster(
        "SPB_Activity_Pedestrians_Yakhtenny_Arena",
        beg2_offsets,
        _yakh_sample,
        col, walking_protos, total_frames, cycle_offset=0, seed_base=74, z_fn=None,
    ))

    gx, gy = GAZPROM_ARENA_CENTER
    z_arena_gnd = _terrain_z_at(gx, gy, z_sampler) - 0.6
    ang_st = GAZPROM_ARENA_YAW + math.pi
    ca_s, sa_s = math.cos(ang_st), math.sin(ang_st)
    p_foot = (gx + 170.0 * ca_s, gy + 170.0 * sa_s)
    p_top = (gx + 139.0 * ca_s, gy + 139.0 * sa_s)

    def _arena_stair_z(x, y):
        r = math.hypot(x - gx, y - gy)
        step_f = max(0.0, min(9.0, (172.0 - r) / 3.8))
        return z_arena_gnd + 0.6 + step_f * 1.18 + 0.50

    created.extend(_build_pedestrian_cluster(
        "SPB_Activity_Pedestrians_Yakhtenny_Arena_02",
        beg2_offsets,
        _make_walk_sampler([p_foot, p_top], _arena_stair_z, 3.1),
        col, walking_protos, total_frames, cycle_offset=1, seed_base=80, z_fn=_arena_stair_z,
    ))

    # --- E. SPRINT 30 (#747): GAZPROM ARENA PRECINCT & INTERIOR BOWL (24 REAL VISITORS/STEWARDS) ---
    # Dynamic vertical raycast onto real `SPB_Landmark_Gazprom_Arena` & `SPB_Krestovsky_Ground_Surfacing`
    # guarantees exact millimeter grounding across Kirov Square, East Grand Staircase, Concourse & Pitch Apron!
    arena_objs = [
        o for o in bpy.data.objects
        if o.type == "MESH" and o.data is not None and (
            o.name == "SPB_Gazprom_Arena"
            or o.name == "SPB_Krestovsky_Ground_Surfacing"
        )
    ]
    arena_bvhs = []
    if arena_objs:
        from mathutils.bvhtree import BVHTree
        for ao in arena_objs:
            mw = ao.matrix_world
            am = ao.data
            am.calc_loop_triangles()
            # Filter vertices/tris loosely to Gazprom Arena precinct (X in [2050..2750], Y in [-1900..-1250])
            wverts = [mw @ v.co for v in am.vertices]
            tris = []
            for tri in am.loop_triangles:
                v0 = wverts[tri.vertices[0]]
                if 2050.0 <= v0.x <= 2750.0 and -1900.0 <= v0.y <= -1250.0:
                    tris.append((tri.vertices[0], tri.vertices[1], tri.vertices[2]))
            if tris:
                arena_bvhs.append(BVHTree.FromPolygons(wverts, tris))

    def _arena_raycast_z(wx: float, wy: float, z_hi: float, z_lo: float, fallback_z: float) -> float:
        best_z = None
        orig = Vector((wx, wy, z_hi))
        ray_d = Vector((0.0, 0.0, -1.0))
        max_d = max(0.5, z_hi - z_lo)
        for abvh in arena_bvhs:
            hit, _nor, _idx, _dist = abvh.ray_cast(orig, ray_d, max_d)
            if hit is not None and z_lo <= hit.z <= z_hi:
                if best_z is None or hit.z > best_z:
                    best_z = hit.z
        return best_z if best_z is not None else fallback_z

    gx_a, gy_a = (2371.5, -1565.4)  # Exact OSM rel/8841754 Gazprom Arena center (#747)
    yaw_e = math.radians(-5.5)
    ce_a, se_a = math.cos(yaw_e), math.sin(yaw_e)

    def _arena_xy(u: float, v: float):
        return (gx_a + u * ce_a - v * se_a, gy_a + u * se_a + v * ce_a)

    # 24 visitors/spectators/stewards (`SPB_Activity_Ped_Arena_01..24`, 0 new textures!)
    # Format: (name, u, v, z_hi, z_lo, fallback_z, local_yaw, height_m, pose, proto_idx)
    arena_ped_specs = [
        # 1) 8 visitors/fans on Kirov Square & in front of Nikolsky Pavilions / Kirov Monument (`arena_04`)
        ("SPB_Activity_Ped_Arena_01", 204.0,  26.0, 4.0, 0.0, 0.85, -0.55, 1.77, "stand", 0),
        ("SPB_Activity_Ped_Arena_02", 205.3,  25.1, 4.0, 0.0, 0.85,  2.45, 1.69, "stand", 3),
        ("SPB_Activity_Ped_Arena_03", 198.5,  10.0, 4.0, 0.0, 0.85,  3.05, 1.80, "walk",  0),
        ("SPB_Activity_Ped_Arena_04", 201.2,   6.5, 4.0, 0.0, 0.85,  2.95, 1.71, "walk",  2),
        ("SPB_Activity_Ped_Arena_05", 214.0, -14.0, 4.0, 0.0, 0.85,  2.65, 1.75, "walk",  1),
        ("SPB_Activity_Ped_Arena_06", 216.5, -16.8, 4.0, 0.0, 0.85,  2.80, 1.68, "walk",  3),
        ("SPB_Activity_Ped_Arena_07", 232.0, -24.0, 4.0, 0.0, 0.85,  0.45, 1.81, "stand", 4),
        ("SPB_Activity_Ped_Arena_08", 236.0,  15.0, 4.0, 0.0, 0.85, -2.15, 1.70, "stand", 5),
        # 2) 6 visitors on the 45m East Grand Staircase & East upper concourse (`arena_04` & `arena_01`)
        #    Strictly clear of handrails (v=-11, 0, +11) and concourse lamps (R=145.8m)
        ("SPB_Activity_Ped_Arena_09", 169.0,   5.5, 18.0, 1.0,  7.40,  3.14, 1.78, "walk",  4),
        ("SPB_Activity_Ped_Arena_10", 162.0,  -6.2, 18.0, 1.0,  9.60,  3.14, 1.70, "walk",  5),
        ("SPB_Activity_Ped_Arena_11", 156.5,  15.5, 18.0, 1.0, 11.40,  0.00, 1.74, "walk",  1),
        ("SPB_Activity_Ped_Arena_12", 151.5, -15.8, 18.0, 1.0, 13.00,  3.14, 1.81, "walk",  0),
        ("SPB_Activity_Ped_Arena_13", 145.2,   6.8, 17.5, 12.0, 14.00,  0.15, 1.72, "stand", 5),
        ("SPB_Activity_Ped_Arena_14", 144.0,  -7.2, 17.5, 12.0, 14.00,  1.50, 1.79, "walk",  2),
        # 3) 4 visitors on NW/West upper concourse apron near glass escalator portals (`arena_01` & `arena_03`)
        ("SPB_Activity_Ped_Arena_15", -124.0,  32.0, 17.5, 12.0, 14.00, -0.85, 1.76, "walk",  3),
        ("SPB_Activity_Ped_Arena_16", -129.5,  14.0, 17.5, 12.0, 14.00,  1.45, 1.80, "stand", 4),
        ("SPB_Activity_Ped_Arena_17", -130.5, -12.0, 17.5, 12.0, 14.00, -1.35, 1.69, "walk",  5),
        ("SPB_Activity_Ped_Arena_18", -125.0, -34.0, 17.5, 12.0, 14.00,  0.75, 1.75, "stand", 1),
        # 4) 6 touchline coaches/stewards/photographers inside Gazprom Arena bowl (`arena_05` & `arena_07`)
        #    Strictly in technical area (`u=-34.7`, cleanly clear of Sprint 30 curved polycarbonate dugout canopies!)
        #    with `z_hi=14.35` so downward raycast hits ONLY the Z=14.02m pitch apron (never dugout roofs!).
        ("SPB_Activity_Ped_Arena_19", -34.7,  14.5, 14.35, 13.5, 14.02,  0.05, 1.81, "stand", 4),
        ("SPB_Activity_Ped_Arena_20", -34.7, -13.5, 14.35, 13.5, 14.02,  0.20, 1.75, "stand", 0),
        ("SPB_Activity_Ped_Arena_21",  35.6,   3.5, 14.35, 13.5, 14.02,  3.10, 1.78, "stand", 1),
        ("SPB_Activity_Ped_Arena_22",  35.8, -22.0, 14.35, 13.5, 14.02,  2.85, 1.70, "stand", 3),
        ("SPB_Activity_Ped_Arena_23",  12.5,  54.6, 14.35, 13.5, 14.02, -1.65, 1.77, "stand", 2),
        ("SPB_Activity_Ped_Arena_24", -14.0, -54.6, 14.35, 13.5, 14.02,  1.35, 1.72, "stand", 5),
    ]
    for a_name, u_a, v_a, z_hi, z_lo, fb_z, loc_yaw, a_h, a_pose, a_idx in arena_ped_specs:
        wx, wy = _arena_xy(u_a, v_a)
        wz = _arena_raycast_z(wx, wy, z_hi, z_lo, fb_z)
        proto_pool = walking_protos if a_pose == "walk" else standing_protos
        created.append(_build_standing_pedestrian(
            a_name, (wx, wy, wz), yaw_e + loc_yaw, a_h, proto_pool[a_idx % len(proto_pool)], col, total_frames,
        ))

    # --- F. SPRINT 31 (#764): 27 VISITORS, INSPECTORS, STAFF & VIP GUESTS INSIDE GAZPROM ARENA INTERIORS ---
    # Strictly reuses existing packed `assets_3d/pedestrians/` templates (`0` new textures, `ACT_01` compliant).
    # Dynamically raycast-grounded within tight floor windows onto `SPB_Gazprom_Int_*` so zero figures ever
    # land on tables, counters, X-ray belts, or turnstiles!
    int_objs = [
        o for o in bpy.data.objects
        if o.type == "MESH" and o.data is not None and o.name.startswith("SPB_Gazprom_Int_")
    ]
    int_bvhs = []
    if int_objs:
        from mathutils.bvhtree import BVHTree
        for io in int_objs:
            imw = io.matrix_world
            im = io.data
            im.calc_loop_triangles()
            iverts = [imw @ v.co for v in im.vertices]
            itris = [(t.vertices[0], t.vertices[1], t.vertices[2]) for t in im.loop_triangles]
            if itris:
                int_bvhs.append(BVHTree.FromPolygons(iverts, itris))

    def _int_floor_z(wx: float, wy: float, z_exp: float) -> float:
        best_z = None
        orig = Vector((wx, wy, z_exp + 0.35))
        ray_d = Vector((0.0, 0.0, -1.0))
        for ibvh in int_bvhs:
            hit, _nor, _idx, _dist = ibvh.ray_cast(orig, ray_d, 0.80)
            if hit is not None and (z_exp - 0.35) <= hit.z <= (z_exp + 0.25):
                if best_z is None or hit.z > best_z:
                    best_z = hit.z
        return best_z if best_z is not None else z_exp

    def _arena_polar_uv(r_val: float, ang_deg: float):
        ar = math.radians(ang_deg)
        return (r_val * math.cos(ar), r_val * math.sin(ar))

    p19_u, p19_v = _arena_polar_uv(124.8,  76.0)
    p20_u, p20_v = _arena_polar_uv(118.2,  82.8)
    p21_u, p21_v = _arena_polar_uv(124.8,  92.5)
    p22_u, p22_v = _arena_polar_uv(124.5, 107.5)

    # Format: (name, u, v, z_exp, local_yaw, height_m, pose, proto_idx)
    arena_int_ped_specs = [
        # 1) Gate 4 Turnstile Queue (4 fans aligned cleanly inside open queue chutes v=-49.5+k*4.4, facing -u)
        ("SPB_Activity_Ped_ArenaInt_01", 201.40, -45.10,  1.05,  3.10, 1.77, "walk",  0),
        ("SPB_Activity_Ped_ArenaInt_02", 202.80, -40.70,  1.05,  3.05, 1.69, "stand", 3),
        ("SPB_Activity_Ped_ArenaInt_03", 201.00, -36.30,  1.05,  3.16, 1.80, "walk",  2),
        ("SPB_Activity_Ped_ArenaInt_04", 202.50, -31.90,  1.05,  2.98, 1.72, "stand", 1),
        # 2) Gate 4 Security Screening Hall / КПП (2 inspectors + 3 fans clear of detectors, desks & tensabarriers)
        ("SPB_Activity_Ped_ArenaInt_05", 192.40, -41.60,  1.10, -0.25, 1.81, "stand", 4),
        ("SPB_Activity_Ped_ArenaInt_06", 192.40, -35.40,  1.10,  0.35, 1.76, "stand", 0),
        ("SPB_Activity_Ped_ArenaInt_07", 195.50, -41.60,  1.10,  3.14, 1.70, "walk",  3),
        ("SPB_Activity_Ped_ArenaInt_08", 195.40, -35.40,  1.10,  3.10, 1.78, "walk",  1),
        ("SPB_Activity_Ped_ArenaInt_09", 195.60, -29.80,  1.10,  3.05, 1.69, "stand", 5),
        # 3) 2F Main Concourse Foyer (5 fans strolling & chatting on striped porcelain floor toward ST. PETERSBURG portal)
        ("SPB_Activity_Ped_ArenaInt_10",  86.80,  12.20, 14.05, -0.35, 1.78, "stand", 0),
        ("SPB_Activity_Ped_ArenaInt_11",  88.00,  11.40, 14.05,  2.65, 1.69, "stand", 5),
        ("SPB_Activity_Ped_ArenaInt_12",  91.50,   7.60, 14.05,  0.12, 1.75, "walk",  4),
        ("SPB_Activity_Ped_ArenaInt_13",  94.60,  11.00, 14.05, -0.22, 1.71, "walk",  5),
        ("SPB_Activity_Ped_ArenaInt_14",  95.40,   5.20, 14.05,  0.40, 1.80, "stand", 4),
        # 4) 2F Silver Club Food-Court / Buffet (1 server behind counter v=-18.2 + 3 guests clear of high-tops & stools)
        ("SPB_Activity_Ped_ArenaInt_15",  90.20, -18.20, 14.05,  1.57, 1.72, "stand", 5),
        ("SPB_Activity_Ped_ArenaInt_16",  89.80, -15.30, 14.05, -1.55, 1.79, "stand", 1),
        ("SPB_Activity_Ped_ArenaInt_17",  90.50, -11.40, 14.05, -0.85, 1.70, "walk",  2),
        ("SPB_Activity_Ped_ArenaInt_18",  94.80,  -6.20, 14.05, -1.90, 1.76, "stand", 3),
        # 5) 7F Panoramic Concourse & Escalator Atrium (4 fans clear of escalator well & column plinths)
        ("SPB_Activity_Ped_ArenaInt_19",  p19_u,  p19_v, 45.20, math.radians(76.0) - 0.15, 1.78, "stand", 4),
        ("SPB_Activity_Ped_ArenaInt_20",  p20_u,  p20_v, 45.20, math.radians(82.8) + 1.57, 1.71, "walk",  3),
        ("SPB_Activity_Ped_ArenaInt_21",  p21_u,  p21_v, 45.20, math.radians(92.5) + 1.57, 1.76, "walk",  0),
        ("SPB_Activity_Ped_ArenaInt_22",  p22_u,  p22_v, 45.20, math.radians(107.5) + 0.20, 1.69, "stand", 3),
        # 6) VIP Skybox Lounge (2 guests in clear aisles) + Outer VIP Balcony (1 guest clear of balcony chairs)
        ("SPB_Activity_Ped_ArenaInt_23",  69.15,  -4.65, 29.82, -2.45, 1.77, "stand", 4),
        ("SPB_Activity_Ped_ArenaInt_24",  73.65,   1.85, 29.82, -2.85, 1.70, "stand", 5),
        ("SPB_Activity_Ped_ArenaInt_25",  65.85,   2.60, 29.82,  3.14, 1.79, "stand", 0),
        # 7) nOne Player Exit Tunnel (2 figures striding +u toward glazed double doors & green FIFA pitch)
        ("SPB_Activity_Ped_ArenaInt_26", -49.50,  -0.80, 14.02,  0.05, 1.81, "walk",  0),
        ("SPB_Activity_Ped_ArenaInt_27", -44.20,   0.90, 14.02, -0.05, 1.77, "walk",  1),
    ]
    for i_name, u_i, v_i, z_exp, loc_yaw, i_h, i_pose, i_idx in arena_int_ped_specs:
        wx, wy = _arena_xy(u_i, v_i)
        wz = _int_floor_z(wx, wy, z_exp)
        proto_pool = walking_protos if i_pose == "walk" else standing_protos
        created.append(_build_standing_pedestrian(
            i_name, (wx, wy, wz), yaw_e + loc_yaw, i_h, proto_pool[i_idx % len(proto_pool)], col, total_frames,
        ))

    # --- G. SPRINT 32 (#780): 24 WATERFRONT CORRIDOR VISITORS (Piterland Aquapark, Flagstock, Park 300, Yakhtenny Bridge) ---
    # Strictly reuses existing packed `assets_3d/pedestrians/` templates (`0` new textures, `ACT_01` compliant).
    try:
        from lakhta_piterland_flagpoles import PITERLAND_AQUAPARK_FLOOR_ZONES, FLAGSTOCK_FLOOR_ZONES
    except Exception:
        PITERLAND_AQUAPARK_FLOOR_ZONES = {
            "center_xy": (1808.40, -695.96),
            "safe_deck_spots_local": [
                (-28.0, -14.0, 1.44), (-22.0, -24.0, 1.44), (-8.0, -32.0, 1.44),
                (10.0, -31.0, 1.44), (25.0, -22.0, 1.44), (33.0, -6.0, 1.44),
            ],
            "safe_ship_spots_local": [(-10.5, 9.5, 14.08), (-6.0, 7.2, 14.08)],
        }
        FLAGSTOCK_FLOOR_ZONES = {
            "center_xy": (2058.0, -1262.0),
            "yaw_rad": math.radians(-18.0),
            "safe_promenade_spots_local": [
                (-30.0, 14.5, 1.12), (-16.0, 14.8, 1.12), (-2.0, 14.5, 1.12),
                (12.0, 14.8, 1.12), (26.0, 14.5, 1.12), (38.0, 14.2, 1.12),
                (-18.0, -14.5, 1.12), (0.0, -14.5, 1.12), (18.0, -14.5, 1.12),
            ],
        }

    corr_target_names = (
        "SPB_Piterland_Aquapark_Interior",
        "SPB_Flagstock_Waterfront_Space",
        "SPB_Park300_Alleys_And_Plazas",
        "SPB_Park300_Sandy_Beach",
        "SPB_Yakhtenny_Bridge",
    )
    corr_bvhs = {}
    from mathutils.bvhtree import BVHTree as _BVHTreeCorr
    for cname in corr_target_names:
        co = bpy.data.objects.get(cname)
        if co is not None and co.type == "MESH" and co.data is not None:
            cmw = co.matrix_world
            cm = co.data
            cm.calc_loop_triangles()
            cverts = [cmw @ v.co for v in cm.vertices]
            ctris = [(t.vertices[0], t.vertices[1], t.vertices[2]) for t in cm.loop_triangles]
            if ctris:
                corr_bvhs[cname] = _BVHTreeCorr.FromPolygons(cverts, ctris)

    def _corr_ray_z(target_keys, wx: float, wy: float, z_hi: float, z_lo: float, fb_z: float) -> float:
        best_z = None
        orig = Vector((wx, wy, z_hi))
        ray_d = Vector((0.0, 0.0, -1.0))
        max_d = max(0.5, z_hi - z_lo)
        for tk in target_keys:
            tbvh = corr_bvhs.get(tk)
            if tbvh is None:
                continue
            hit, _nor, _idx, _dist = tbvh.ray_cast(orig, ray_d, max_d)
            if hit is not None and z_lo <= hit.z <= z_hi:
                if best_z is None or hit.z > best_z:
                    best_z = hit.z
        return best_z if best_z is not None else fb_z

    # 1) 6 visitors inside Piterland Aquapark (4 cream pool deck Z=1.44m + 2 Pirate Frigate top deck Z=14.08m)
    pl_cx, pl_cy = PITERLAND_AQUAPARK_FLOOR_ZONES["center_xy"]
    pl_deck = PITERLAND_AQUAPARK_FLOOR_ZONES["safe_deck_spots_local"]
    pl_ship = PITERLAND_AQUAPARK_FLOOR_ZONES["safe_ship_spots_local"]
    pl_picks = [
        ("SPB_Activity_Ped_Corridor_01", pl_deck[0],  0.45, 1.76, "stand", 1),
        ("SPB_Activity_Ped_Corridor_02", pl_deck[2],  0.25, 1.69, "walk",  3),
        ("SPB_Activity_Ped_Corridor_03", pl_deck[3],  1.95, 1.80, "stand", 4),
        ("SPB_Activity_Ped_Corridor_04", pl_deck[4],  2.45, 1.72, "walk",  2),
        ("SPB_Activity_Ped_Corridor_05", pl_ship[0], -0.85, 1.77, "stand", 0),
        ("SPB_Activity_Ped_Corridor_06", pl_ship[1], -1.45, 1.70, "stand", 5),
    ]
    for cname, (lx_p, ly_p, lz_p), cyaw, ch, cpose, cidx in pl_picks:
        wx, wy = pl_cx + lx_p, pl_cy + ly_p
        wz = _corr_ray_z(("SPB_Piterland_Aquapark_Interior",), wx, wy, lz_p + 0.45, lz_p - 0.45, lz_p)
        proto_pool = walking_protos if cpose == "walk" else standing_protos
        created.append(_build_standing_pedestrian(
            cname, (wx, wy, wz), cyaw, ch, proto_pool[cidx % len(proto_pool)], col, total_frames,
        ))

    # 2) 6 visitors strolling along Public Space «Флагшток» warm timber boardwalk (Z=1.12m)
    fs_cx, fs_cy = FLAGSTOCK_FLOOR_ZONES["center_xy"]
    fs_yaw = FLAGSTOCK_FLOOR_ZONES["yaw_rad"]
    cfs, sfs = math.cos(fs_yaw), math.sin(fs_yaw)
    fs_spots = FLAGSTOCK_FLOOR_ZONES["safe_promenade_spots_local"]
    fs_picks = [
        ("SPB_Activity_Ped_Corridor_07", fs_spots[1],  0.05, 1.78, "walk",  0),
        ("SPB_Activity_Ped_Corridor_08", fs_spots[2], -1.25, 1.70, "stand", 3),
        ("SPB_Activity_Ped_Corridor_09", fs_spots[3],  3.05, 1.74, "walk",  5),
        ("SPB_Activity_Ped_Corridor_10", fs_spots[4], -1.65, 1.81, "stand", 4),
        ("SPB_Activity_Ped_Corridor_11", fs_spots[7],  0.12, 1.69, "walk",  2),
        ("SPB_Activity_Ped_Corridor_12", fs_spots[8],  1.45, 1.76, "stand", 1),
    ]
    for cname, (fx_l, fy_l, fz_l), dyaw, ch, cpose, cidx in fs_picks:
        wx = fs_cx + fx_l * cfs - fy_l * sfs
        wy = fs_cy + fx_l * sfs + fy_l * cfs
        wz = _corr_ray_z(("SPB_Flagstock_Waterfront_Space",), wx, wy, fz_l + 0.40, fz_l - 0.35, fz_l)
        proto_pool = walking_protos if cpose == "walk" else standing_protos
        created.append(_build_standing_pedestrian(
            cname, (wx, wy, wz), fs_yaw + dyaw, ch, proto_pool[cidx % len(proto_pool)], col, total_frames,
        ))

    # 3) 6 visitors at Park 300-letiya Lighthouse Plaza (strictly outside 34.4x34.4m moat!) & Beach Promenade
    lh_x, lh_y = (1265.5, -613.5)
    lh_yaw = math.radians(-11.0)
    clh, slh = math.cos(lh_yaw), math.sin(lh_yaw)

    def _lhp_xy(lu: float, lv: float):
        return (lh_x + lu * clh - lv * slh, lh_y + lu * slh + lv * clh)

    p300_specs = [
        ("SPB_Activity_Ped_Corridor_13", _lhp_xy( 24.5,  12.0), lh_yaw + 2.85, 1.77, "stand", 4),
        ("SPB_Activity_Ped_Corridor_14", _lhp_xy( 22.0, -16.0), lh_yaw + 2.40, 1.69, "walk",  3),
        ("SPB_Activity_Ped_Corridor_15", _lhp_xy(-24.0,  14.0), lh_yaw - 0.35, 1.80, "walk",  0),
        ("SPB_Activity_Ped_Corridor_16", _lhp_xy(-10.0,  25.0), lh_yaw - 1.55, 1.71, "stand", 5),
        ("SPB_Activity_Ped_Corridor_17", (1271.5, -652.0),     -1.45,          1.76, "walk",  1),
        ("SPB_Activity_Ped_Corridor_18", (1278.0, -664.0),      1.65,          1.72, "stand", 2),
    ]
    for cname, (wx, wy), cyaw, ch, cpose, cidx in p300_specs:
        wz = _corr_ray_z(("SPB_Park300_Alleys_And_Plazas", "SPB_Park300_Sandy_Beach"), wx, wy, 2.0, 0.2, 0.68)
        proto_pool = walking_protos if cpose == "walk" else standing_protos
        created.append(_build_standing_pedestrian(
            cname, (wx, wy, wz), cyaw, ch, proto_pool[cidx % len(proto_pool)], col, total_frames,
        ))

    # 4) 6 pedestrians strolling along Yakhtenny Bridge grey pedestrian deck (strictly clear of -2.2m Jersey barrier & red bike lane!)
    yakh_corr_specs = [
        ("SPB_Activity_Ped_Corridor_19", 0.28, 0.85,  0.00, 1.78, "walk",  0),
        ("SPB_Activity_Ped_Corridor_20", 0.36, 4.10,  3.14, 1.70, "walk",  3),
        ("SPB_Activity_Ped_Corridor_21", 0.45, 0.95,  0.00, 1.75, "stand", 4),
        ("SPB_Activity_Ped_Corridor_22", 0.54, 3.85,  3.14, 1.69, "walk",  5),
        ("SPB_Activity_Ped_Corridor_23", 0.63, 0.90,  0.00, 1.81, "walk",  1),
        ("SPB_Activity_Ped_Corridor_24", 0.76, 3.70,  3.14, 1.73, "stand", 2),
    ]
    for cname, u_yk, lat_off, dir_off, ch, cpose, cidx in yakh_corr_specs:
        px_y, py_y, y_yaw = _sample_polyline_at_s(yakh_pts, yakh_arc, u_yk * yakh_len)
        nx_y, ny_y = -math.sin(y_yaw), math.cos(y_yaw)
        wx = px_y + nx_y * lat_off
        wy = py_y + ny_y * lat_off
        fb_z = 3.2 + 1.3 * u_yk + 13.7 * (math.sin(math.pi * u_yk) ** 1.15) + 0.12
        wz = _corr_ray_z(("SPB_Yakhtenny_Bridge",), wx, wy, fb_z + 2.5, fb_z - 2.5, fb_z)
        proto_pool = walking_protos if cpose == "walk" else standing_protos
        created.append(_build_standing_pedestrian(
            cname, (wx, wy, wz), y_yaw + dir_off, ch, proto_pool[cidx % len(proto_pool)], col, total_frames,
        ))

    # --- H. SPRINT 33 (#787): +90 LIVING CITYSCAPE PEDESTRIANS (Couples, Families, Joggers & Fans -> 283 total!) ---
    # Strictly reuses existing packed `assets_3d/pedestrians/` templates (`0` new textures, `ACT_01` compliant).
    # Dynamically raycast-grounded onto real scene surfaces across all 6 hero zones!
    living_extra_names = (
        "SPB_Waterfront_Piterland_Dome",
        "Lakhta_Promenade_Waterfront_Steps",
        "Lakhta_Promenade_Granite_Banding",
        "SPB_Krestovsky_Ground_Surfacing",
    )
    for ename in living_extra_names:
        if ename in corr_bvhs:
            continue
        eo = bpy.data.objects.get(ename)
        if eo is not None and eo.type == "MESH" and eo.data is not None:
            emw = eo.matrix_world
            em = eo.data
            em.calc_loop_triangles()
            everts = [emw @ v.co for v in em.vertices]
            etris = [(t.vertices[0], t.vertices[1], t.vertices[2]) for t in em.loop_triangles]
            if etris:
                corr_bvhs[ename] = _BVHTreeCorr.FromPolygons(everts, etris)

    # 1) Yakhtenny Bridge Grey Pedestrian Walkway (+12: Living_01..12, strictly clear of -2.2m Jersey barrier & red bike lane!)
    yakh_living_specs = [
        ("SPB_Activity_Ped_Living_01", 0.19, 1.35,  0.00, 1.77, "walk",  0),
        ("SPB_Activity_Ped_Living_02", 0.20, 2.35,  0.05, 1.69, "walk",  3),
        ("SPB_Activity_Ped_Living_03", 0.25, 4.35,  3.14, 1.80, "walk",  4),
        ("SPB_Activity_Ped_Living_04", 0.32, 0.70,  0.00, 1.72, "walk",  2),
        ("SPB_Activity_Ped_Living_05", 0.33, 1.65, -0.05, 1.78, "walk",  1),
        ("SPB_Activity_Ped_Living_06", 0.41, 4.25,  3.10, 1.68, "walk",  5),
        ("SPB_Activity_Ped_Living_07", 0.49, 1.40,  0.08, 1.76, "walk",  0),
        ("SPB_Activity_Ped_Living_08", 0.50, 2.40, -0.06, 1.70, "walk",  2),
        ("SPB_Activity_Ped_Living_09", 0.58, 4.40,  3.14, 1.81, "stand", 4),
        ("SPB_Activity_Ped_Living_10", 0.67, 1.50,  0.00, 1.73, "walk",  3),
        ("SPB_Activity_Ped_Living_11", 0.72, 4.05,  3.14, 1.79, "walk",  1),
        ("SPB_Activity_Ped_Living_12", 0.82, 1.25,  0.00, 1.69, "walk",  5),
    ]
    for lname, u_yk, lat_off, dir_off, lh, lpose, lidx in yakh_living_specs:
        px_y, py_y, y_yaw = _sample_polyline_at_s(yakh_pts, yakh_arc, u_yk * yakh_len)
        nx_y, ny_y = -math.sin(y_yaw), math.cos(y_yaw)
        wx = px_y + nx_y * lat_off
        wy = py_y + ny_y * lat_off
        fb_z = 3.2 + 1.3 * u_yk + 13.7 * (math.sin(math.pi * u_yk) ** 1.15) + 0.12
        wz = _corr_ray_z(("SPB_Yakhtenny_Bridge",), wx, wy, fb_z + 2.5, fb_z - 2.5, fb_z)
        proto_pool = walking_protos if lpose == "walk" else standing_protos
        created.append(_build_standing_pedestrian(
            lname, (wx, wy, wz), y_yaw + dir_off, lh, proto_pool[lidx % len(proto_pool)], col, total_frames,
        ))

    # 2) Park 300-letiya Lighthouse Plaza, Colonnade & Beach Boardwalk (+18: Living_13..30, strictly >=4.3m outside 34.4m moat!)
    p300_living_specs = [
        # Couples & families strolling around the Rapakivi granite fountain terrace & colonnade apron
        ("SPB_Activity_Ped_Living_13", _lhp_xy( 23.0,   4.0), lh_yaw + 3.05, 1.78, "stand", 0),
        ("SPB_Activity_Ped_Living_14", _lhp_xy( 24.2,   2.8), lh_yaw + 2.65, 1.69, "stand", 3),
        ("SPB_Activity_Ped_Living_15", _lhp_xy( 28.5, -10.5), lh_yaw + 1.95, 1.75, "walk",  2),
        ("SPB_Activity_Ped_Living_16", _lhp_xy( 30.0,  -9.2), lh_yaw + 2.05, 1.81, "walk",  4),
        ("SPB_Activity_Ped_Living_17", _lhp_xy( 12.0,  26.5), lh_yaw - 1.45, 1.70, "walk",  5),
        ("SPB_Activity_Ped_Living_18", _lhp_xy( 13.4,  27.4), lh_yaw - 1.60, 1.77, "walk",  1),
        ("SPB_Activity_Ped_Living_19", _lhp_xy( -4.0,  23.5), lh_yaw - 1.55, 1.79, "stand", 4),
        ("SPB_Activity_Ped_Living_20", _lhp_xy(-17.5,  22.5), lh_yaw - 0.95, 1.68, "stand", 5),
        ("SPB_Activity_Ped_Living_21", _lhp_xy(-28.5,   3.5), lh_yaw - 0.15, 1.76, "walk",  0),
        ("SPB_Activity_Ped_Living_22", _lhp_xy(-26.0, -14.5), lh_yaw + 0.45, 1.72, "walk",  3),
        # Beach boardwalk & sandy shoreline families/strollers
        ("SPB_Activity_Ped_Living_23", (1115.0, -653.0), -0.46, 1.78, "walk",  0),
        ("SPB_Activity_Ped_Living_24", (1117.5, -655.2), -0.42, 1.69, "walk",  2),
        ("SPB_Activity_Ped_Living_25", (1168.0, -680.0),  2.65, 1.80, "walk",  1),
        ("SPB_Activity_Ped_Living_26", (1222.0, -708.5), -0.52, 1.71, "walk",  3),
        ("SPB_Activity_Ped_Living_27", (1245.0, -724.0),  2.55, 1.77, "stand", 4),
        ("SPB_Activity_Ped_Living_28", (1288.0, -751.0), -0.55, 1.74, "walk",  5),
        ("SPB_Activity_Ped_Living_29", (1336.0, -781.0),  2.60, 1.68, "walk",  2),
        ("SPB_Activity_Ped_Living_30", (1358.0, -795.0), -0.48, 1.79, "stand", 0),
    ]
    for lname, (wx, wy), lyaw, lh, lpose, lidx in p300_living_specs:
        wz = _corr_ray_z(("SPB_Park300_Alleys_And_Plazas", "SPB_Park300_Sandy_Beach"), wx, wy, 2.2, 0.2, 0.68)
        proto_pool = walking_protos if lpose == "walk" else standing_protos
        created.append(_build_standing_pedestrian(
            lname, (wx, wy, wz), lyaw, lh, proto_pool[lidx % len(proto_pool)], col, total_frames,
        ))

    # 3) Public Space «Флагшток» Evening Waterfront Boardwalk (+14: Living_31..44, beneath fairy-light garlands!)
    fs_living_specs = [
        ("SPB_Activity_Ped_Living_31", (-31.5,  14.2, 1.12),  0.08, 1.79, "walk",  0),
        ("SPB_Activity_Ped_Living_32", (-29.8,  15.1, 1.12),  0.04, 1.69, "walk",  3),
        ("SPB_Activity_Ped_Living_33", (-22.0,  14.0, 1.12), -0.85, 1.77, "stand", 4),
        ("SPB_Activity_Ped_Living_34", (-20.8,  14.5, 1.12),  2.20, 1.70, "stand", 5),
        ("SPB_Activity_Ped_Living_35", ( -9.5,  14.6, 1.12),  3.08, 1.75, "walk",  1),
        ("SPB_Activity_Ped_Living_36", (  4.8,  14.3, 1.12),  0.05, 1.80, "walk",  4),
        ("SPB_Activity_Ped_Living_37", (  6.2,  15.2, 1.12),  0.02, 1.68, "walk",  2),
        ("SPB_Activity_Ped_Living_38", ( 18.8,  14.1, 1.12), -1.35, 1.76, "stand", 0),
        ("SPB_Activity_Ped_Living_39", ( 32.5,  14.4, 1.12),  3.10, 1.72, "walk",  5),
        ("SPB_Activity_Ped_Living_40", (-22.0, -14.2, 1.12),  0.10, 1.78, "walk",  2),
        ("SPB_Activity_Ped_Living_41", (-10.5, -14.8, 1.12),  1.35, 1.70, "stand", 3),
        ("SPB_Activity_Ped_Living_42", (  9.5, -14.2, 1.12),  3.05, 1.81, "walk",  0),
        ("SPB_Activity_Ped_Living_43", ( -3.5, -14.5, 1.12),  1.65, 1.69, "stand", 5),
        ("SPB_Activity_Ped_Living_44", (  4.5, -14.5, 1.12),  2.95, 1.75, "walk",  1),
    ]
    for lname, (fx_l, fy_l, fz_l), dyaw, lh, lpose, lidx in fs_living_specs:
        wx = fs_cx + fx_l * cfs - fy_l * sfs
        wy = fs_cy + fx_l * sfs + fy_l * cfs
        wz = _corr_ray_z(("SPB_Flagstock_Waterfront_Space",), wx, wy, fz_l + 0.40, fz_l - 0.35, fz_l)
        proto_pool = walking_protos if lpose == "walk" else standing_protos
        created.append(_build_standing_pedestrian(
            lname, (wx, wy, wz), fs_yaw + dyaw, lh, proto_pool[lidx % len(proto_pool)], col, total_frames,
        ))

    # 4) Kirov Square, East Grand Staircase & Gate 4 Approach (+18: Living_45..62, match-day fans!)
    kirov_living_specs = [
        # 8 fans streaming across Kirov Square (clear of Nikolsky Pavilions & Kirov Monument at u=286)
        ("SPB_Activity_Ped_Living_45", 197.0,  -4.5, 4.0, 0.0, 0.74,  3.10, 1.78, "walk",  0),
        ("SPB_Activity_Ped_Living_46", 199.2,  -6.2, 4.0, 0.0, 0.74,  3.05, 1.70, "walk",  2),
        ("SPB_Activity_Ped_Living_47", 209.0,  16.5, 4.0, 0.0, 0.74,  2.85, 1.81, "walk",  4),
        ("SPB_Activity_Ped_Living_48", 211.0,  14.8, 4.0, 0.0, 0.74,  2.90, 1.69, "walk",  5),
        ("SPB_Activity_Ped_Living_49", 222.5,  -4.0, 4.0, 0.0, 0.74,  3.12, 1.76, "walk",  1),
        ("SPB_Activity_Ped_Living_50", 224.2,  -5.4, 4.0, 0.0, 0.74,  3.02, 1.71, "walk",  3),
        ("SPB_Activity_Ped_Living_51", 246.0,   9.5, 4.0, 0.0, 0.74, -2.75, 1.79, "stand", 0),
        ("SPB_Activity_Ped_Living_52", 248.0,  -9.0, 4.0, 0.0, 0.74,  2.80, 1.72, "walk",  3),
        # 6 fans climbing/descending the 45m East Grand Staircase (strictly clear of handrails v=-11, 0, +11)
        ("SPB_Activity_Ped_Living_53", 183.5,   4.5, 18.0, 1.0,  3.20,  3.14, 1.77, "walk",  2),
        ("SPB_Activity_Ped_Living_54", 181.5,  -5.5, 18.0, 1.0,  3.80,  3.14, 1.69, "walk",  5),
        ("SPB_Activity_Ped_Living_55", 175.5,  15.2, 18.0, 1.0,  5.60,  3.14, 1.80, "walk",  0),
        ("SPB_Activity_Ped_Living_56", 173.0, -15.5, 18.0, 1.0,  6.40,  0.00, 1.71, "walk",  3),
        ("SPB_Activity_Ped_Living_57", 165.0,  16.0, 18.0, 1.0,  8.80,  3.14, 1.76, "walk",  1),
        ("SPB_Activity_Ped_Living_58", 158.0,  -4.8, 18.0, 1.0, 11.00,  3.14, 1.81, "walk",  4),
        # 4 fans queuing/approaching Gate 4 Turnstile Canopy (`u=205.8..209.5`, `v=-47..-30`)
        ("SPB_Activity_Ped_Living_59", 206.5, -45.5, 3.0, 0.0, 0.74,  3.10, 1.78, "walk",  0),
        ("SPB_Activity_Ped_Living_60", 208.2, -41.0, 3.0, 0.0, 0.74,  3.05, 1.69, "walk",  2),
        ("SPB_Activity_Ped_Living_61", 206.8, -36.0, 3.0, 0.0, 0.74,  3.15, 1.75, "stand", 4),
        ("SPB_Activity_Ped_Living_62", 209.0, -31.5, 3.0, 0.0, 0.74,  2.98, 1.71, "walk",  3),
    ]
    for lname, u_k, v_k, z_hi, z_lo, fb_z, loc_yaw, lh, lpose, lidx in kirov_living_specs:
        wx, wy = _arena_xy(u_k, v_k)
        wz = _arena_raycast_z(wx, wy, z_hi, z_lo, fb_z)
        proto_pool = walking_protos if lpose == "walk" else standing_protos
        created.append(_build_standing_pedestrian(
            lname, (wx, wy, wz), yaw_e + loc_yaw, lh, proto_pool[lidx % len(proto_pool)], col, total_frames,
        ))

    # 5) Lakhta Center Arch Plaza, Eastern Coastal Park & SW Waterfront Swings/Amphitheater (+16: Living_63..78)
    #    Strictly clear of ENT_01 rays, Vozdushnaya carriageway (X=121.5..137.0), ramp wedge & Camera_Lakhta_Cinematic!
    lakhta_living_specs = [
        # 6 visitors on Lakhta Arch Southern Courtyard & Plaza (Z=0.432m, visible in arch_01/arch_03)
        ("SPB_Activity_Ped_Living_63", ( 62.0, -32.0),  0.45, 1.78, "stand", 0, 0.432, None),
        ("SPB_Activity_Ped_Living_64", ( 63.3, -32.8), -2.55, 1.69, "stand", 5, 0.432, None),
        ("SPB_Activity_Ped_Living_65", ( 74.5, -26.5),  0.15, 1.80, "walk",  2, 0.432, None),
        ("SPB_Activity_Ped_Living_66", ( 88.0, -31.0), -0.35, 1.72, "walk",  3, 0.432, None),
        ("SPB_Activity_Ped_Living_67", ( 96.5, -24.5),  2.75, 1.76, "stand", 4, 0.432, None),
        ("SPB_Activity_Ped_Living_68", ( 98.0, -25.4), -0.40, 1.70, "stand", 3, 0.432, None),
        # 4 visitors in Eastern Coastal Park & Quay (visible in arch_03, clear of Plaza_02 Y=6.5 & EastQuay X=203.6)
        ("SPB_Activity_Ped_Living_69", (162.0, -22.0),  0.30, 1.79, "walk",  0, None,  "park"),
        ("SPB_Activity_Ped_Living_70", (176.0, -18.5), -2.65, 1.68, "walk",  5, None,  "park"),
        ("SPB_Activity_Ped_Living_71", (188.0,  18.0), -0.55, 1.77, "stand", 1, None,  "park"),
        ("SPB_Activity_Ped_Living_72", (199.5,  14.5),  0.15, 1.71, "walk",  4, 0.08,  None),
        # 6 visitors along Lakhta SW Waterfront Swings & Amphitheater Promenade (arch_12, raycast onto granite promenade)
        ("SPB_Activity_Ped_Living_73", (-148.0, -112.0),  2.55, 1.78, "walk",  0, 0.12, "swings"),
        ("SPB_Activity_Ped_Living_74", (-150.2, -110.8),  2.48, 1.69, "walk",  3, 0.12, "swings"),
        ("SPB_Activity_Ped_Living_75", (-162.5, -104.5), -0.65, 1.80, "stand", 4, 0.12, "swings"),
        ("SPB_Activity_Ped_Living_76", (-164.0, -103.6),  2.45, 1.70, "stand", 5, 0.12, "swings"),
        ("SPB_Activity_Ped_Living_77", (-176.5,  -97.0), -0.50, 1.75, "walk",  1, 0.12, "swings"),
        ("SPB_Activity_Ped_Living_78", (-188.0,  -91.5),  2.60, 1.72, "walk",  2, 0.12, "swings"),
    ]
    for lname, (wx, wy), lyaw, lh, lpose, lidx, z_fixed, z_mode in lakhta_living_specs:
        if z_mode == "park":
            wz = _east_park_path_z(wx, wy)
        elif z_mode == "swings":
            wz = _corr_ray_z(
                ("Lakhta_Promenade_Waterfront_Steps", "Lakhta_Promenade_Granite_Banding"),
                wx, wy, 2.2, -0.2, max(0.10, _terrain_z_at(wx, wy, z_sampler) + 0.08),
            )
        else:
            wz = z_fixed
        proto_pool = walking_protos if lpose == "walk" else standing_protos
        created.append(_build_standing_pedestrian(
            lname, (wx, wy, wz), lyaw, lh, proto_pool[lidx % len(proto_pool)], col, total_frames,
        ))

    # 6) Piterland Waterfront Boardwalk (+6: Living_79..84, corridor_01) & Aquapark Pool Deck (+6: Living_85..90, corridor_02/03)
    pit_bw_specs = [
        ("SPB_Activity_Ped_Living_79", (1725.0, -750.5), -0.35, 1.78, "walk",  0),
        ("SPB_Activity_Ped_Living_80", (1748.5, -762.5), -0.40, 1.69, "walk",  3),
        ("SPB_Activity_Ped_Living_81", (1758.0, -765.0),  2.65, 1.80, "stand", 4),
        ("SPB_Activity_Ped_Living_82", (1788.0, -772.0), -0.12, 1.71, "walk",  2),
        ("SPB_Activity_Ped_Living_83", (1802.0, -773.5),  3.05, 1.76, "stand", 5),
        ("SPB_Activity_Ped_Living_84", (1842.0, -770.0),  0.42, 1.74, "walk",  1),
    ]
    for lname, (wx, wy), lyaw, lh, lpose, lidx in pit_bw_specs:
        wz = _corr_ray_z(("SPB_Waterfront_Piterland_Dome",), wx, wy, 2.5, 0.5, 1.25)
        proto_pool = walking_protos if lpose == "walk" else standing_protos
        created.append(_build_standing_pedestrian(
            lname, (wx, wy, wz), lyaw, lh, proto_pool[lidx % len(proto_pool)], col, total_frames,
        ))

    # 6 additional Aquapark pool deck guests (using remaining safe_deck_spots_local + companion pair spots)
    pl_extra_spots = [
        ("SPB_Activity_Ped_Living_85", pl_deck[1] if len(pl_deck) > 1 else (-22.0, -24.0, 1.44),  0.75, 1.77, "stand", 0),
        ("SPB_Activity_Ped_Living_86", pl_deck[5] if len(pl_deck) > 5 else ( 33.0,  -6.0, 1.44),  2.85, 1.69, "walk",  3),
        ("SPB_Activity_Ped_Living_87", pl_deck[6] if len(pl_deck) > 6 else ( 30.0,  14.0, 1.44), -2.35, 1.80, "stand", 4),
        ("SPB_Activity_Ped_Living_88", pl_deck[7] if len(pl_deck) > 7 else (-29.0,  10.0, 1.44), -0.45, 1.71, "walk",  5),
        ("SPB_Activity_Ped_Living_89", (-25.8, -15.8, 1.44),  0.55, 1.75, "stand", 3),
        ("SPB_Activity_Ped_Living_90", (  7.5, -31.5, 1.44),  1.75, 1.72, "walk",  1),
    ]
    for lname, (lx_p, ly_p, lz_p), lyaw, lh, lpose, lidx in pl_extra_spots:
        wx, wy = pl_cx + lx_p, pl_cy + ly_p
        wz = _corr_ray_z(("SPB_Piterland_Aquapark_Interior",), wx, wy, lz_p + 0.45, lz_p - 0.45, lz_p)
        proto_pool = walking_protos if lpose == "walk" else standing_protos
        created.append(_build_standing_pedestrian(
            lname, (wx, wy, wz), lyaw, lh, proto_pool[lidx % len(proto_pool)], col, total_frames,
        ))

    # --- I. SPRINT 34 (#806): 26 LAKHTA CENTER INTERIOR VISITORS, TOUR GUIDES & SECURITY ---
    # Strictly reuses existing packed `assets_3d/pedestrians/` templates (`0` new textures, `ACT_01` compliant).
    # Imports verified walkable world floor zones directly from `lakhta_visitor_zones.LAKHTA_INTERIOR_FLOOR_ZONES`,
    # strictly clear of ENT_01 walk-through corridor, shack_intruders, CAM_01..03, benches, counters & seats!
    try:
        from lakhta_visitor_zones import LAKHTA_INTERIOR_FLOOR_ZONES as _LAKHTA_INT_ZONES
    except Exception:
        _LAKHTA_INT_ZONES = {
            "entrance13": {
                "z_floor": 0.44,
                "safe_points": [
                    (61.5, -24.0, 0.44), (66.5, -22.5, 0.44), (69.5, -18.0, 0.44),
                    (60.5, -13.2, 0.44), (65.5, -12.6, 0.44), (68.2, -13.4, 0.44),
                    (54.2, -28.0, 0.44), (59.0, -27.2, 0.44), (72.0, -14.8, 0.44),
                    (63.8, -11.4, 0.44),
                ],
                "facing_target": (64.0, -8.8, 2.6),
            },
            "excursion_3f": {
                "z_floor": 8.425,
                "safe_points": [
                    (3.2, -19.2, 8.425), (4.6, -21.8, 8.425), (8.8, -23.5, 8.425),
                    (10.8, -20.2, 8.425), (9.6, -16.8, 8.425), (6.2, -15.6, 8.425),
                    (4.2, -16.8, 8.425), (11.4, -18.0, 8.425),
                ],
                "facing_target": (7.04, -19.78, 9.8),
            },
            "obs_deck_83f": {
                "z_floor": 344.414,
                "safe_points": [
                    (-9.2, 8.4, 344.414), (-10.6, 7.6, 344.414), (-8.5, 9.6, 344.414),
                    (4.8, 11.4, 344.414), (6.2, 10.8, 344.414), (-10.8, -6.2, 344.414),
                    (12.2, -1.2, 344.414), (11.6, 1.4, 344.414),
                ],
                "facing_target": (-14.5, 12.0, 345.6),
            },
            "planetarium": {
                "z_floor": 17.50,
                "safe_points": [
                    (-89.2, 8.8, 17.50), (-87.4, 9.2, 17.50), (-91.0, 9.2, 17.50),
                    (-89.2, 13.8, 17.88), (-89.2, 15.6, 18.62),
                    (-104.5, 6.2, 0.10), (-98.0, 11.5, 0.10), (-93.5, 18.8, 0.10), (-88.0, 22.5, 0.10),
                ],
                "facing_target": (-89.2, 10.8, 22.5),
            },
        }

    lakhta_int_mesh_names = (
        "Lakhta_Visitor_Entrance13_And_WC",
        "Lakhta_Visitor_Excursion_3F_4F",
        "Lakhta_Observation_Deck_Amenities",
        "Lakhta_MFB_Atrium_And_Planetarium_Interior",
    )
    for iname in lakhta_int_mesh_names:
        if iname in corr_bvhs:
            continue
        io = bpy.data.objects.get(iname)
        if io is not None and io.type == "MESH" and io.data is not None:
            imw = io.matrix_world
            im = io.data
            im.calc_loop_triangles()
            iverts = [imw @ v.co for v in im.vertices]
            itris = [(t.vertices[0], t.vertices[1], t.vertices[2]) for t in im.loop_triangles]
            if itris:
                corr_bvhs[iname] = _BVHTreeCorr.FromPolygons(iverts, itris)

    def _face_yaw(px: float, py: float, tx: float, ty: float) -> float:
        return math.atan2(ty - py, tx - px)

    e13_pts = _LAKHTA_INT_ZONES["entrance13"]["safe_points"]
    e13_z = float(_LAKHTA_INT_ZONES["entrance13"]["z_floor"])
    e13_tgt = _LAKHTA_INT_ZONES["entrance13"]["facing_target"]
    ex3_pts = _LAKHTA_INT_ZONES["excursion_3f"]["safe_points"]
    ex3_tgt = _LAKHTA_INT_ZONES["excursion_3f"]["facing_target"]
    obs_pts = _LAKHTA_INT_ZONES["obs_deck_83f"]["safe_points"]
    pl_pts = _LAKHTA_INT_ZONES["planetarium"]["safe_points"]

    # 1) Zone 1 — Entrance 13 Lobby, Reception, Security Screening & Phytowall Staircase (8 people: LakhtaInt_01..08)
    #    Strictly Y <= -11.5m & X >= 48.5m (100% clear of ENT_01 rays, shack_intruders & CAM_01..03!)
    e13_specs = [
        # 2 visitors checking in at the curved white Corian reception desk (desk front ~ X=47.58, Y=-22.2)
        ("SPB_Activity_Ped_LakhtaInt_01", (49.35, -22.20, e13_z), _face_yaw(49.35, -22.20, 47.0, -22.2), 1.77, "stand", 0),
        ("SPB_Activity_Ped_LakhtaInt_02", (49.45, -23.55, e13_z), _face_yaw(49.45, -23.55, 47.2, -23.2), 1.69, "stand", 3),
        # 2 people at oak-slat security screening / metal detectors / X-ray introscopes (visitor approaching + security officer)
        ("SPB_Activity_Ped_LakhtaInt_03", (59.00, -24.00, e13_z), _face_yaw(59.00, -24.00, 56.2, -24.0), 1.79, "walk",  1),
        ("SPB_Activity_Ped_LakhtaInt_04", e13_pts[7],             _face_yaw(e13_pts[7][0], e13_pts[7][1], 56.2, -25.2), 1.81, "stand", 4),
        # 2 visitors approaching the glass speed-gate turnstiles (X=62.8..67.0, Y=-18.4, framed in s34_prev_ent13_phyto!)
        ("SPB_Activity_Ped_LakhtaInt_05", (64.85, -20.55, e13_z), _face_yaw(64.85, -20.55, 64.85, -18.4), 1.74, "walk", 2),
        ("SPB_Activity_Ped_LakhtaInt_06", e13_pts[1],             _face_yaw(e13_pts[1][0], e13_pts[1][1], 65.5, -18.4), 1.68, "walk", 5),
        # 2 visitors admiring the living diagonal phytowall & Ancient Olive Tree beside the spiral staircase
        ("SPB_Activity_Ped_LakhtaInt_07", e13_pts[3],             _face_yaw(e13_pts[3][0], e13_pts[3][1], e13_tgt[0], e13_tgt[1]), 1.76, "stand", 2),
        ("SPB_Activity_Ped_LakhtaInt_08", e13_pts[4],             _face_yaw(e13_pts[4][0], e13_pts[4][1], e13_tgt[0], e13_tgt[1]), 1.71, "stand", 5),
    ]
    for iname, (wx, wy, fbz), iyaw, ih, ipose, iidx in e13_specs:
        wz = _corr_ray_z(("Lakhta_Visitor_Entrance13_And_WC",), wx, wy, fbz + 0.25, fbz - 0.25, fbz)
        proto_pool = walking_protos if ipose == "walk" else standing_protos
        created.append(_build_standing_pedestrian(
            iname, (wx, wy, wz), iyaw, ih, proto_pool[iidx % len(proto_pool)], col, total_frames,
        ))

    # 2) Zone 2 — 3F Excursion Hall (7 people: LakhtaInt_09..15)
    #    1 tour guide + 4 visitors gathered cleanly outside the barrier stanchions around the glowing
    #    cobalt-cyan Lakhta 1-2-3 scale model table + 2 visitors strolling along the mirror-stainless lace wall corridor!
    ex3_z = float(_LAKHTA_INT_ZONES["excursion_3f"]["z_floor"])
    ex3_specs = [
        # Tour guide presenting the Lakhta 1-2-3 waterfront masterplan plinth (strictly outside +t stanchion belt!)
        ("SPB_Activity_Ped_LakhtaInt_09", (11.55, -20.15, ex3_z), _face_yaw(11.55, -20.15, ex3_tgt[0], ex3_tgt[1]), 1.78, "stand", 0),
        # 4 excursion visitors gathered cleanly outside the barrier stanchions facing Lakhta 1-2-3
        ("SPB_Activity_Ped_LakhtaInt_10", ( 2.65, -20.15, ex3_z), _face_yaw( 2.65, -20.15, ex3_tgt[0], ex3_tgt[1]), 1.70, "stand", 3),
        ("SPB_Activity_Ped_LakhtaInt_11", ( 4.15, -22.85, ex3_z), _face_yaw( 4.15, -22.85, ex3_tgt[0], ex3_tgt[1]), 1.80, "stand", 1),
        ("SPB_Activity_Ped_LakhtaInt_12", ex3_pts[2],             _face_yaw(ex3_pts[2][0], ex3_pts[2][1], ex3_tgt[0], ex3_tgt[1]), 1.68, "stand", 5),
        ("SPB_Activity_Ped_LakhtaInt_13", (10.25, -16.55, ex3_z), _face_yaw(10.25, -16.55, ex3_tgt[0], ex3_tgt[1]), 1.75, "stand", 4),
        # 2 visitors strolling along the curved laser-cut mirror-stainless lace wall corridor (clear of Atrium balustrade!)
        ("SPB_Activity_Ped_LakhtaInt_14", ex3_pts[6],              0.32, 1.77, "walk", 0),
        ("SPB_Activity_Ped_LakhtaInt_15", ( 6.35, -16.40, ex3_z), -2.85, 1.71, "walk", 3),
    ]
    for iname, (wx, wy, fbz), iyaw, ih, ipose, iidx in ex3_specs:
        wz = _corr_ray_z(("Lakhta_Visitor_Excursion_3F_4F",), wx, wy, fbz + 0.25, fbz - 0.25, fbz)
        proto_pool = walking_protos if ipose == "walk" else standing_protos
        created.append(_build_standing_pedestrian(
            iname, (wx, wy, wz), iyaw, ih, proto_pool[iidx % len(proto_pool)], col, total_frames,
        ))

    # 3) Zone 3 — 83-86F Observation Deck (+344.414m, 8 people: LakhtaInt_16..23)
    #    Visitors at the curved «ПОЧТА РОССИИ» mosaic counter, looking through panoramic binoculars
    #    & admiring the 365m panoramic vista over Gazprom Arena, Park 300 & Neva Bay (strictly clear of CAM_03 298..322 deg)!
    obs_z = float(_LAKHTA_INT_ZONES["obs_deck_83f"]["z_floor"])
    obs_specs = [
        # 2 visitors at the curved «ПОЧТА РОССИИ» mosaic counter & royal-blue mailbox (Bay k=1, clear of oak bench!)
        ("SPB_Activity_Ped_LakhtaInt_16", (-8.68,  7.54, obs_z), _face_yaw(-8.68,  7.54, 0.0, 0.0), 1.76, "stand", 3),
        ("SPB_Activity_Ped_LakhtaInt_17", obs_pts[2],            _face_yaw(obs_pts[2][0], obs_pts[2][1], 0.0, 0.0), 1.70, "stand", 5),
        # 1 visitor looking outward through the Bay k=1 brass panoramic binoculars (strictly clear of bench & step-stool!)
        ("SPB_Activity_Ped_LakhtaInt_18", (-10.47,  6.74, obs_z), math.atan2( 6.74, -10.47), 1.79, "stand", 0),
        # 2 visitors in Bay k=0 (NNE vista + panoramic binoculars)
        ("SPB_Activity_Ped_LakhtaInt_19", obs_pts[3], math.atan2(obs_pts[3][1], obs_pts[3][0]), 1.71, "stand", 2),
        ("SPB_Activity_Ped_LakhtaInt_20", obs_pts[4], math.atan2(obs_pts[4][1], obs_pts[4][0]), 1.80, "stand", 4),
        # 1 visitor in Bay k=2 admiring the SW Neva Bay & Gulf of Finland 365m panorama
        ("SPB_Activity_Ped_LakhtaInt_21", obs_pts[5], math.atan2(obs_pts[5][1], obs_pts[5][0]), 1.73, "stand", 1),
        # 2 visitors in Bay k=4 admiring the East Gazprom Arena / Yakhtenny Bridge vista & strolling the gallery
        ("SPB_Activity_Ped_LakhtaInt_22", obs_pts[6], math.atan2(obs_pts[6][1], obs_pts[6][0]), 1.78, "stand", 0),
        ("SPB_Activity_Ped_LakhtaInt_23", obs_pts[7], math.atan2(obs_pts[7][1], obs_pts[7][0]) - 1.35, 1.69, "walk", 4),
    ]
    for iname, (wx, wy, fbz), iyaw, ih, ipose, iidx in obs_specs:
        wz = _corr_ray_z(("Lakhta_Observation_Deck_Amenities",), wx, wy, fbz + 0.25, fbz - 0.25, fbz)
        proto_pool = walking_protos if ipose == "walk" else standing_protos
        created.append(_build_standing_pedestrian(
            iname, (wx, wy, wz), iyaw, ih, proto_pool[iidx % len(proto_pool)], col, total_frames,
        ))

    # 4) Zone 4 — Planetarium Auditorium & MFZ Atrium Walkway (3 people: LakhtaInt_24..26)
    #    1 lecturer/guide beside the Ohira Tech Megastar-IIA optical star-ball stage
    #    + 1 visitor on the front Planetarium walkway apron + 1 visitor strolling the MFZ Atrium below the sphere!
    pl_specs = [
        # Lecturer / guide beside the central Ohira Tech Megastar-IIA star-projector stage facing the tiered seats
        ("SPB_Activity_Ped_LakhtaInt_24", pl_pts[1], _face_yaw(pl_pts[1][0], pl_pts[1][1], -89.2, 14.5), 1.79, "stand", 0),
        # Visitor on the SW Planetarium walkway apron admiring the Ohira Tech Megastar-IIA starball & cosmic dome
        ("SPB_Activity_Ped_LakhtaInt_25", pl_pts[2], _face_yaw(pl_pts[2][0], pl_pts[2][1], -89.2, 10.8), 1.72, "stand", 3),
        # Visitor strolling the MFZ Atrium concourse walkway below the 19m mirrored Planetarium sphere (Z=0.10m)
        ("SPB_Activity_Ped_LakhtaInt_26", pl_pts[6], 0.48, 1.75, "walk", 2),
    ]
    for iname, (wx, wy, fbz), iyaw, ih, ipose, iidx in pl_specs:
        wz = _corr_ray_z(("Lakhta_MFB_Atrium_And_Planetarium_Interior",), wx, wy, fbz + 0.25, fbz - 0.25, fbz)
        proto_pool = walking_protos if ipose == "walk" else standing_protos
        created.append(_build_standing_pedestrian(
            iname, (wx, wy, wz), iyaw, ih, proto_pool[iidx % len(proto_pool)], col, total_frames,
        ))

    # --- J. SPRINT 36 (#837): 24 BLOCK V WESTERN SHORE & URBAN REALISM PEDESTRIANS (BlockV_01..24) ---
    # Strictly reuses existing packed `assets_3d/pedestrians/` templates (`0` new textures, `ACT_01` compliant).
    # Imports verified walkable spots directly from `lakhta_peninsula_paving`, `lakhta_kz2_harbor` & `lakhta_city_landmarks`!
    try:
        from lakhta_peninsula_paving import LAKHTA_STATION_SPOTS as _STATION_SPOTS
    except Exception:
        _STATION_SPOTS = [
            (-276.0, 299.1, 2.15), (-252.0, 297.0, 2.15), (-228.0, 294.8, 2.15), (-204.0, 292.7, 2.15),
            (-180.0, 290.5, 2.15), (-156.0, 288.4, 2.15), (-132.0, 286.2, 2.15), (-108.0, 284.1, 2.15),
            (-48.0, 169.8, 0.22), (-53.5, 169.5, 0.22), (-44.0, 178.0, 0.22), (-40.5, 198.0, 0.22),
            (-44.0, 222.5, 0.22), (-66.5, 221.0, 0.22), (-86.0, 221.0, 0.22), (-102.0, 221.5, 0.22),
        ]
    try:
        from lakhta_kz2_harbor import HERCULES_QUAY_SPOTS as _HERCULES_SPOTS
    except Exception:
        _HERCULES_SPOTS = [
            (-686.0, -225.0, 2.18), (-676.0, -228.0, 2.18), (-664.0, -231.0, 2.18), (-652.0, -233.0, 2.18),
            (-642.0, -236.0, 2.18), (-654.0, -216.0, 2.18), (-656.0, -202.0, 2.18), (-678.0, -193.0, 2.18),
            (-688.0, -184.0, 2.18), (-675.0, -172.0, 2.18), (-662.0, -166.0, 2.18), (-648.0, -224.0, 2.18),
            (-728.0, -164.0, 2.16), (-752.0, -158.0, 2.16), (-778.0, -152.0, 2.16), (-806.0, -145.0, 2.16),
        ]
    try:
        from lakhta_city_landmarks import ATLANTIC_PLAZA_SPOTS as _ATLANTIC_SPOTS
    except Exception:
        _ATLANTIC_SPOTS = [
            (1358.0, -56.0, 0.24, 0.35), (1361.5, -64.0, 0.24, -0.20), (1364.0, -76.0, 0.24, 0.80),
            (1356.0, -86.0, 0.24, 1.45), (1362.0, -40.0, 0.24, -0.60), (1367.0, -28.0, 0.24, 0.15),
            (1368.0, -166.0, 0.24, 0.55), (1372.0, -178.0, 0.24, -0.45), (1365.0, -196.0, 0.24, 1.10),
        ]

    blockv_mesh_names = (
        "Lakhta_Sestroretsk_Railway_And_TPK",
        "Lakhta_NW_Breakwater_Mole",
        "SPB_Hero_Atlantic_And_TriVetra",
    )
    for bname in blockv_mesh_names:
        if bname in corr_bvhs:
            continue
        bo = bpy.data.objects.get(bname)
        if bo is not None and bo.type == "MESH" and bo.data is not None:
            bmw = bo.matrix_world
            bm_obj = bo.data
            bm_obj.calc_loop_triangles()
            bverts = [bmw @ v.co for v in bm_obj.vertices]
            btris = [(t.vertices[0], t.vertices[1], t.vertices[2]) for t in bm_obj.loop_triangles]
            if btris:
                corr_bvhs[bname] = _BVHTreeCorr.FromPolygons(bverts, btris)

    # 1) 8 Commuters (BlockV_01..08) at Ж/д станция «Новая Лахта» (4 platform + 4 South Forecourt plaza)
    #    Strictly south of the yellow tactile line (>= 2.36m south of RAIL_ALIGNMENT, zero Lastochka overlap!)
    station_specs = [
        ("SPB_Activity_Ped_BlockV_01", _STATION_SPOTS[1],   1.48, 1.78, "stand", 0),
        ("SPB_Activity_Ped_BlockV_02", _STATION_SPOTS[3],   1.72, 1.70, "stand", 3),
        ("SPB_Activity_Ped_BlockV_03", _STATION_SPOTS[5],  -0.10, 1.79, "walk",  1),
        ("SPB_Activity_Ped_BlockV_04", _STATION_SPOTS[7],   1.55, 1.72, "stand", 5),
        ("SPB_Activity_Ped_BlockV_05", _STATION_SPOTS[8],  -1.45, 1.76, "stand", 4),
        ("SPB_Activity_Ped_BlockV_06", _STATION_SPOTS[10],  1.55, 1.69, "walk",  2),
        ("SPB_Activity_Ped_BlockV_07", _STATION_SPOTS[12],  3.05, 1.80, "walk",  0),
        ("SPB_Activity_Ped_BlockV_08", _STATION_SPOTS[13],  0.18, 1.73, "walk",  5),
    ]
    for bname, (wx, wy, fbz), byaw, bh, bpose, bidx in station_specs:
        wz = _corr_ray_z(("Lakhta_Sestroretsk_Railway_And_TPK",), wx, wy, fbz + 0.50, fbz - 0.50, fbz)
        proto_pool = walking_protos if bpose == "walk" else standing_protos
        created.append(_build_standing_pedestrian(
            bname, (wx, wy, wz), byaw, bh, proto_pool[bidx % len(proto_pool)], col, total_frames,
        ))

    # 2) 8 Sailors & Visitors (BlockV_09..16) at Яхт-клуб «Геркулес» & KZ-2 Harbor
    #    South-edge spots offset cleanly inland of the 3-tier waterfront seating steps onto the flat striped granite terrace!
    hercules_specs = [
        ("SPB_Activity_Ped_BlockV_09", _HERCULES_SPOTS[6],  -0.25, 1.78, "walk",  0),
        ("SPB_Activity_Ped_BlockV_10", (_HERCULES_SPOTS[2][0],       _HERCULES_SPOTS[2][1] + 7.0, _HERCULES_SPOTS[2][2]), -1.65, 1.70, "stand", 3),
        ("SPB_Activity_Ped_BlockV_11", (_HERCULES_SPOTS[4][0] - 2.0, _HERCULES_SPOTS[4][1] + 6.5, _HERCULES_SPOTS[4][2]), -1.85, 1.81, "stand", 1),
        ("SPB_Activity_Ped_BlockV_12", _HERCULES_SPOTS[5],   2.65, 1.72, "walk",  4),
        ("SPB_Activity_Ped_BlockV_13", _HERCULES_SPOTS[7],  -1.35, 1.76, "walk",  3),
        ("SPB_Activity_Ped_BlockV_14", _HERCULES_SPOTS[11],  1.90, 1.69, "stand", 5),
        ("SPB_Activity_Ped_BlockV_15", _HERCULES_SPOTS[12],  2.88, 1.79, "walk",  1),
        ("SPB_Activity_Ped_BlockV_16", _HERCULES_SPOTS[14], -1.60, 1.74, "stand", 2),
    ]
    for bname, (wx, wy, fbz), byaw, bh, bpose, bidx in hercules_specs:
        wz = _corr_ray_z(("Lakhta_NW_Breakwater_Mole",), wx, wy, max(fbz + 1.80, 3.00), max(0.40, fbz - 0.60), fbz)
        proto_pool = walking_protos if bpose == "walk" else standing_protos
        created.append(_build_standing_pedestrian(
            bname, (wx, wy, wz), byaw, bh, proto_pool[bidx % len(proto_pool)], col, total_frames,
        ))

    # 3) 8 Shoppers & Office Workers (BlockV_17..24) at БЦ «Атлантик Сити» Plaza & Savushkina Bus Shelter
    atlantic_picks = (
        ("SPB_Activity_Ped_BlockV_17", _ATLANTIC_SPOTS[0], 1.78, "walk",  0),
        ("SPB_Activity_Ped_BlockV_18", _ATLANTIC_SPOTS[1], 1.69, "stand", 3),
        ("SPB_Activity_Ped_BlockV_19", _ATLANTIC_SPOTS[2], 1.75, "walk",  2),
        ("SPB_Activity_Ped_BlockV_20", _ATLANTIC_SPOTS[3], 1.81, "walk",  4),
        ("SPB_Activity_Ped_BlockV_21", _ATLANTIC_SPOTS[4], 1.71, "stand", 5),
        ("SPB_Activity_Ped_BlockV_22", _ATLANTIC_SPOTS[6], 1.77, "walk",  1),
        ("SPB_Activity_Ped_BlockV_23", _ATLANTIC_SPOTS[5], 1.70, "stand", 2),
        ("SPB_Activity_Ped_BlockV_24", _ATLANTIC_SPOTS[8], 1.79, "walk",  5),
    )
    for bname, spot_a, bh, bpose, bidx in atlantic_picks:
        wx, wy, fbz, byaw = spot_a[0], spot_a[1], spot_a[2], spot_a[3]
        wz = _corr_ray_z(("SPB_Hero_Atlantic_And_TriVetra",), wx, wy, fbz + 0.50, fbz - 0.50, fbz)
        proto_pool = walking_protos if bpose == "walk" else standing_protos
        created.append(_build_standing_pedestrian(
            bname, (wx, wy, wz), byaw, bh, proto_pool[bidx % len(proto_pool)], col, total_frames,
        ))

    # --- K. SPRINT 37 (#863): 24 BLOCK G PEDESTRIANS (MFB Atrium, Lakhta Waterfront, Lakhta Plaza & Metro Zenit) ---
    # Strictly reuses existing packed `assets_3d/pedestrians/` templates (`0` new textures, `ACT_01` compliant -> 357 total peds!).
    # Imports verified walkable spots directly from `lakhta_interior`, `lakhta_living_details`, `lakhta_city_landmarks` & `lakhta_metro_begovaya`!
    try:
        from lakhta_interior import MFB_ATRIUM_SPOTS as _MFB_SPOTS
    except Exception:
        _MFB_SPOTS = [
            (-106.906, 6.727, 0.108), (-108.057, 9.974, 0.108), (-101.196, 7.771, 0.108),
            (-105.431, 20.579, 0.108), (-95.598, 21.525, 0.108), (-91.404, 19.354, 0.108),
            (-91.869, 26.970, 0.108), (-87.319, 27.246, 0.108),
            (-113.069, 13.711, 15.20), (-103.989, 8.374, 16.00),
            (-102.428, 8.431, 20.60), (-105.019, 18.144, 21.40),
        ]
    try:
        from lakhta_living_details import LAKHTA_WATERFRONT_GARDEN_SPOTS as _WF_GARDEN_SPOTS
    except Exception:
        _WF_GARDEN_SPOTS = [
            (-210.0, -110.5, 0.06), (-195.0, -118.0, 0.06), (-158.0, -108.5, 0.06),
            (-124.0, -109.0, 0.06), (-82.0, -108.0, 0.06), (-15.0, -108.0, 0.16),
            (22.0, -110.5, 0.12), (118.0, -42.0, 0.10), (148.0, -58.0, 0.06), (150.0, 6.0, 0.07),
        ]
    try:
        from lakhta_city_landmarks import LAKHTA_PLAZA_SPOTS as _LPLAZA_SPOTS
    except Exception:
        _LPLAZA_SPOTS = [
            (422.5, 192.0, 0.78), (427.0, 168.0, 0.78), (437.5, 140.0, 0.78),
            (440.5, 112.0, 0.78), (447.0, 74.0, 0.78), (455.5, 36.0, 0.78),
            (466.0, 2.0, 0.78), (512.0, 78.0, 0.30), (574.0, 82.0, 0.30), (622.0, 56.0, 0.30),
        ]
    try:
        from lakhta_metro_begovaya import METRO_ZENIT_PLAZA_SPOTS as _MZENIT_SPOTS
    except Exception:
        _MZENIT_SPOTS = (
            (1877.6, -1609.2, 0.728), (1876.2, -1604.5, 0.728), (1874.5, -1613.8, 0.728),
            (1871.0, -1606.8, 0.728), (1869.2, -1600.4, 0.728), (1866.8, -1612.4, 0.728),
            (1863.5, -1604.2, 0.728), (1860.4, -1615.6, 0.728), (1875.0, -1596.2, 0.728),
            (1867.5, -1618.2, 0.728),
        )

    blockg_mesh_names = (
        "Lakhta_MFB_Atrium_And_Planetarium_Interior",
        "Lakhta_MFB_Atrium_Upgrade",
        "Lakhta_Promenade_Waterfront_Steps",
        "Lakhta_Promenade_Granite_Banding",
        "SPB_Waterfront_Lakhta_Plaza",
        "SPB_Metro_Zenit_Surface_Pavilion",
    )
    for gname in blockg_mesh_names:
        if gname in corr_bvhs:
            continue
        go = bpy.data.objects.get(gname)
        if go is not None and go.type == "MESH" and go.data is not None:
            gmw = go.matrix_world
            gm = go.data
            gm.calc_loop_triangles()
            gverts = [gmw @ v.co for v in gm.vertices]
            gtris = [(t.vertices[0], t.vertices[1], t.vertices[2]) for t in gm.loop_triangles]
            if gtris:
                corr_bvhs[gname] = _BVHTreeCorr.FromPolygons(gverts, gtris)

    # 1) 6 Visitors (BlockG_01..06) in Атриум МФЗ Лахта Центра (4 terrazzo floor + 2 upper cantilevered bridges)
    mfb_specs = [
        ("SPB_Activity_Ped_BlockG_01", _MFB_SPOTS[0],  0.38, 1.78, "walk",  0),
        ("SPB_Activity_Ped_BlockG_02", _MFB_SPOTS[2],  1.15, 1.69, "stand", 3),
        ("SPB_Activity_Ped_BlockG_03", _MFB_SPOTS[4], -2.45, 1.80, "stand", 1),
        ("SPB_Activity_Ped_BlockG_04", _MFB_SPOTS[6], -2.80, 1.72, "walk",  5),
        ("SPB_Activity_Ped_BlockG_05", _MFB_SPOTS[9], -0.95, 1.76, "walk",  2),
        ("SPB_Activity_Ped_BlockG_06", _MFB_SPOTS[11], 2.10, 1.71, "walk",  4),
    ]
    for gname, (wx, wy, fbz), gyaw, gh, gpose, gidx in mfb_specs:
        wz = _corr_ray_z(
            ("Lakhta_MFB_Atrium_And_Planetarium_Interior", "Lakhta_MFB_Atrium_Upgrade"),
            wx, wy, fbz + 0.45, fbz - 0.45, fbz,
        )
        proto_pool = walking_protos if gpose == "walk" else standing_protos
        created.append(_build_standing_pedestrian(
            gname, (wx, wy, wz), gyaw, gh, proto_pool[gidx % len(proto_pool)], col, total_frames,
        ))

    # 2) 6 Visitors (BlockG_07..12) along Набережная Лахта Центра, Амфитеатр, Качели и Восточная Площадь
    wf_specs = [
        ("SPB_Activity_Ped_BlockG_07", _WF_GARDEN_SPOTS[0],  0.22, 1.77, "walk",  1),
        ("SPB_Activity_Ped_BlockG_08", _WF_GARDEN_SPOTS[2], -0.12, 1.69, "walk",  3),
        ("SPB_Activity_Ped_BlockG_09", _WF_GARDEN_SPOTS[4], -1.35, 1.81, "stand", 4),
        ("SPB_Activity_Ped_BlockG_10", _WF_GARDEN_SPOTS[5],  3.05, 1.73, "walk",  0),
        ("SPB_Activity_Ped_BlockG_11", _WF_GARDEN_SPOTS[7],  0.85, 1.78, "walk",  5),
        ("SPB_Activity_Ped_BlockG_12", _WF_GARDEN_SPOTS[9], -2.35, 1.70, "stand", 2),
    ]
    for gname, (wx, wy, fbz), gyaw, gh, gpose, gidx in wf_specs:
        wz = _corr_ray_z(
            ("Lakhta_Promenade_Waterfront_Steps", "Lakhta_Promenade_Granite_Banding"),
            wx, wy, fbz + 0.50, fbz - 0.35, fbz,
        )
        proto_pool = walking_protos if gpose == "walk" else standing_protos
        created.append(_build_standing_pedestrian(
            gname, (wx, wy, wz), gyaw, gh, proto_pool[gidx % len(proto_pool)], col, total_frames,
        ))

    # 3) 6 Residents & Guests (BlockG_13..18) at МФК «Лахта Плаза» Waterfront Promenade & Courtyard
    lplaza_specs = [
        ("SPB_Activity_Ped_BlockG_13", _LPLAZA_SPOTS[3], -1.40, 1.79, "walk",  0),
        ("SPB_Activity_Ped_BlockG_14", _LPLAZA_SPOTS[2],  2.95, 1.70, "stand", 3),
        ("SPB_Activity_Ped_BlockG_15", _LPLAZA_SPOTS[4],  1.75, 1.76, "walk",  4),
        ("SPB_Activity_Ped_BlockG_16", _LPLAZA_SPOTS[6],  1.42, 1.68, "walk",  2),
        ("SPB_Activity_Ped_BlockG_17", _LPLAZA_SPOTS[7], -0.45, 1.80, "walk",  1),
        ("SPB_Activity_Ped_BlockG_18", _LPLAZA_SPOTS[9],  2.45, 1.72, "stand", 5),
    ]
    for gname, (wx, wy, fbz), gyaw, gh, gpose, gidx in lplaza_specs:
        wz = _corr_ray_z(("SPB_Waterfront_Lakhta_Plaza",), wx, wy, fbz + 0.50, fbz - 0.50, fbz)
        proto_pool = walking_protos if gpose == "walk" else standing_protos
        created.append(_build_standing_pedestrian(
            gname, (wx, wy, wz), gyaw, gh, proto_pool[gidx % len(proto_pool)], col, total_frames,
        ))

    # 4) 6 Commuters & Fans (BlockG_19..24) on Метро «Зенит» Landscaped Surface Esplanade
    mzenit_specs = [
        ("SPB_Activity_Ped_BlockG_19", _MZENIT_SPOTS[0],  0.35, 1.78, "walk",  0),
        ("SPB_Activity_Ped_BlockG_20", _MZENIT_SPOTS[2], -2.40, 1.69, "walk",  3),
        ("SPB_Activity_Ped_BlockG_21", _MZENIT_SPOTS[3],  0.75, 1.81, "stand", 4),
        ("SPB_Activity_Ped_BlockG_22", _MZENIT_SPOTS[5],  0.22, 1.72, "walk",  5),
        ("SPB_Activity_Ped_BlockG_23", _MZENIT_SPOTS[6], -0.55, 1.77, "walk",  1),
        ("SPB_Activity_Ped_BlockG_24", _MZENIT_SPOTS[8], -1.45, 1.70, "stand", 2),
    ]
    for gname, (wx, wy, fbz), gyaw, gh, gpose, gidx in mzenit_specs:
        wz = _corr_ray_z(("SPB_Metro_Zenit_Surface_Pavilion",), wx, wy, fbz + 0.45, fbz - 0.45, fbz)
        proto_pool = walking_protos if gpose == "walk" else standing_protos
        created.append(_build_standing_pedestrian(
            gname, (wx, wy, wz), gyaw, gh, proto_pool[gidx % len(proto_pool)], col, total_frames,
        ))

    # --- L. SPRINT 38 (#881): 24 BLOCK D.1 PEDESTRIANS (Tri Vetra, Tinkoff Arena & Primorsky/Savushkina Streetscape) ---
    # Strictly reuses existing packed `assets_3d/pedestrians/` templates (`0` new textures, `ACT_01` compliant -> 381 total peds!).
    # Imports verified walkable spots directly from `lakhta_city_landmarks` & `lakhta_living_details`!
    try:
        from lakhta_city_landmarks import TRI_VETRA_SPOTS as _TV_SPOTS
    except Exception:
        _TV_SPOTS = [
            (1972.0, -626.0, 0.62), (1992.0, -629.0, 0.62), (2014.0, -631.0, 0.62), (2038.0, -630.0, 0.62),
            (2060.0, -627.0, 0.62), (2078.0, -622.0, 0.62), (1996.0, -592.0, 0.42), (2030.0, -590.0, 0.42),
            (2062.0, -590.0, 0.42), (2028.0, -558.0, 0.42),
        ]
    try:
        from lakhta_city_landmarks import TINKOFF_ARENA_SPOTS as _TA_SPOTS
    except Exception:
        _TA_SPOTS = [
            (548.0, 184.0, 0.34), (556.0, 180.0, 0.34), (566.0, 177.0, 0.34), (575.0, 176.0, 0.34),
            (584.0, 177.0, 0.34), (594.0, 180.0, 0.34), (603.0, 184.0, 0.34), (562.0, 171.0, 0.34),
            (578.0, 170.0, 0.34), (592.0, 172.0, 0.34),
        ]
    try:
        from lakhta_living_details import PRIMORSKY_STREETSCAPE_SPOTS as _PS_SPOTS
    except Exception:
        _PS_SPOTS = [
            (1562.5, -340.5, 0.36), (1556.0, -338.8, 0.36), (1534.5, -335.2, 0.36), (1557.5, -363.2, 0.36),
            (1564.5, -365.0, 0.36), (1348.0, -285.5, 0.36), (1757.0, -415.0, 0.36), (1576.8, 140.0, 0.38),
            (1579.2, 149.3, 0.38), (1577.3, 118.0, 0.39),
        ]

    blockd1_mesh_names = (
        "SPB_Hero_Atlantic_And_TriVetra",
        "SPB_Waterfront_Tinkoff_Arena",
        "SPB_Living_Primorsky_Streetscape",
    )
    for dname in blockd1_mesh_names:
        if dname in corr_bvhs:
            continue
        do = bpy.data.objects.get(dname)
        if do is not None and do.type == "MESH" and do.data is not None:
            dmw = do.matrix_world
            dm = do.data
            dm.calc_loop_triangles()
            dverts = [dmw @ v.co for v in dm.vertices]
            dtris = [(t.vertices[0], t.vertices[1], t.vertices[2]) for t in dm.loop_triangles]
            if dtris:
                corr_bvhs[dname] = _BVHTreeCorr.FromPolygons(dverts, dtris)

    # 1) 8 Residents & Strollers (BlockD1_01..08) at ЖК «Три ветра» waterfront gabion promenade & birch courtyards
    tv_specs = [
        ("SPB_Activity_Ped_BlockD1_01", _TV_SPOTS[0], -0.12, 1.78, "walk",  0),
        ("SPB_Activity_Ped_BlockD1_02", _TV_SPOTS[1], -1.65, 1.69, "stand", 3),
        ("SPB_Activity_Ped_BlockD1_03", _TV_SPOTS[2],  3.05, 1.80, "walk",  2),
        ("SPB_Activity_Ped_BlockD1_04", _TV_SPOTS[3],  0.08, 1.72, "walk",  5),
        ("SPB_Activity_Ped_BlockD1_05", _TV_SPOTS[4], -1.45, 1.76, "stand", 4),
        ("SPB_Activity_Ped_BlockD1_06", _TV_SPOTS[5], -2.95, 1.70, "walk",  1),
        ("SPB_Activity_Ped_BlockD1_07", _TV_SPOTS[6],  0.55, 1.79, "walk",  4),
        ("SPB_Activity_Ped_BlockD1_08", _TV_SPOTS[8], -2.10, 1.71, "stand", 2),
    ]
    for dname, (wx, wy, fbz), dyaw, dh, dpose, didx in tv_specs:
        wz = _corr_ray_z(("SPB_Hero_Atlantic_And_TriVetra",), wx, wy, fbz + 0.50, fbz - 0.50, fbz)
        proto_pool = walking_protos if dpose == "walk" else standing_protos
        created.append(_build_standing_pedestrian(
            dname, (wx, wy, wz), dyaw, dh, proto_pool[didx % len(proto_pool)], col, total_frames,
        ))

    # 2) 8 Concert Visitors (BlockD1_09..16) on «Тинькофф Арена / Лахта Холл» forecourt plaza
    ta_specs = [
        ("SPB_Activity_Ped_BlockD1_09", _TA_SPOTS[0], 0.95, 1.77, "walk",  0),
        ("SPB_Activity_Ped_BlockD1_10", _TA_SPOTS[1], 1.25, 1.69, "walk",  3),
        ("SPB_Activity_Ped_BlockD1_11", _TA_SPOTS[2], 1.55, 1.81, "stand", 1),
        ("SPB_Activity_Ped_BlockD1_12", _TA_SPOTS[3], 1.60, 1.73, "walk",  2),
        ("SPB_Activity_Ped_BlockD1_13", _TA_SPOTS[4], 2.05, 1.70, "stand", 5),
        ("SPB_Activity_Ped_BlockD1_14", _TA_SPOTS[5], 1.95, 1.78, "walk",  4),
        ("SPB_Activity_Ped_BlockD1_15", _TA_SPOTS[7], 1.42, 1.75, "walk",  1),
        ("SPB_Activity_Ped_BlockD1_16", _TA_SPOTS[8], 1.72, 1.68, "stand", 0),
    ]
    for dname, (wx, wy, fbz), dyaw, dh, dpose, didx in ta_specs:
        wz = _corr_ray_z(("SPB_Waterfront_Tinkoff_Arena",), wx, wy, fbz + 0.50, fbz - 0.50, fbz)
        proto_pool = walking_protos if dpose == "walk" else standing_protos
        created.append(_build_standing_pedestrian(
            dname, (wx, wy, wz), dyaw, dh, proto_pool[didx % len(proto_pool)], col, total_frames,
        ))

    # 3) 8 Commuters & Pedestrians (BlockD1_17..24) along Приморский проспект & ул. Савушкина
    #    Strictly clear of ALL vehicle lanes, Savushkina Vityaz-M tram envelope, X-railings & shelter walls!
    ps_specs = [
        ("SPB_Activity_Ped_BlockD1_17", _PS_SPOTS[0], -1.80, 1.78, "stand", 0),
        ("SPB_Activity_Ped_BlockD1_18", _PS_SPOTS[1], -0.25, 1.69, "walk",  3),
        ("SPB_Activity_Ped_BlockD1_19", (_PS_SPOTS[2][0] + 3.2, _PS_SPOTS[2][1] - 0.8, _PS_SPOTS[2][2]), -1.75, 1.80, "stand", 4),
        ("SPB_Activity_Ped_BlockD1_20", _PS_SPOTS[3],  1.35, 1.72, "stand", 2),
        ("SPB_Activity_Ped_BlockD1_21", _PS_SPOTS[4],  2.88, 1.76, "walk",  5),
        ("SPB_Activity_Ped_BlockD1_22", _PS_SPOTS[7],  1.55, 1.79, "stand", 1),
        ("SPB_Activity_Ped_BlockD1_23", (_PS_SPOTS[8][0] + 2.6, _PS_SPOTS[8][1], _PS_SPOTS[8][2]), -1.55, 1.70, "stand", 5),
        ("SPB_Activity_Ped_BlockD1_24", _PS_SPOTS[9],  0.15, 1.74, "walk",  2),
    ]
    for dname, (wx, wy, fbz), dyaw, dh, dpose, didx in ps_specs:
        wz = _corr_ray_z(("SPB_Living_Primorsky_Streetscape",), wx, wy, fbz + 0.45, fbz - 0.45, fbz)
        proto_pool = walking_protos if dpose == "walk" else standing_protos
        created.append(_build_standing_pedestrian(
            dname, (wx, wy, wz), dyaw, dh, proto_pool[didx % len(proto_pool)], col, total_frames,
        ))

    # --- M. SPRINT 39 (#895): 24 BLOCK D.2 PEDESTRIANS (Victory Park, Batareynaya Alley, Fountain Plaza & Martynova) ---
    # Strictly reuses existing packed `assets_3d/pedestrians/` templates (`0` new textures, `ACT_01` compliant -> 405 total peds!).
    # Imports verified walkable spots directly from `lakhta_city_landmarks` & `lakhta_living_details`!
    try:
        from lakhta_city_landmarks import KRESTOVSKY_ALLEY_SPOTS as _KA_SPOTS
    except Exception:
        _KA_SPOTS = [
            (2710.4, -1593.5, 0.84), (2764.4, -1606.7, 0.84), (2824.8, -1605.0, 0.84), (2868.9, -1616.3, 0.84),
            (2943.6, -1604.4, 0.84), (2911.1, -1601.3, 0.84), (2914.2, -1633.7, 0.84), (2946.7, -1636.8, 0.84),
            (2991.0, -1621.5, 0.84), (1816.8, -1649.0, 1.00), (1820.3, -1376.1, 1.00), (2265.0, -1223.5, 1.00),
        ]
    try:
        from lakhta_living_details import VICTORY_PARK_PONDS_SPOTS as _VP_SPOTS
    except Exception:
        _VP_SPOTS = [
            (3070.6, -1483.0, 1.26), (3124.9, -1482.2, 1.26), (3154.1, -1419.7, 1.26), (3116.1, -1397.0, 1.26),
            (3026.9, -1415.5, 1.26), (2916.3, -1833.8, 1.28), (2916.3, -1917.2, 1.26), (2995.1, -1870.6, 1.26),
            (2835.9, -1280.6, 1.38), (2895.7, -1286.3, 1.38), (2955.4, -1292.1, 1.38), (3074.8, -1303.6, 1.38),
        ]

    blockd2_mesh_names = (
        "SPB_Krestovsky_Ground_Surfacing",
        "SPB_Living_Victory_Park_Ponds_And_Martynova",
    )
    for dname in blockd2_mesh_names:
        if dname in corr_bvhs:
            continue
        do = bpy.data.objects.get(dname)
        if do is not None and do.type == "MESH" and do.data is not None:
            dmw = do.matrix_world
            dm = do.data
            dm.calc_loop_triangles()
            dverts = [dmw @ v.co for v in dm.vertices]
            dtris = [(t.vertices[0], t.vertices[1], t.vertices[2]) for t in dm.loop_triangles]
            if dtris:
                corr_bvhs[dname] = _BVHTreeCorr.FromPolygons(dverts, dtris)

    # 1) 12 Park & Seawall Visitors (BlockD2_01..12) along Batareynaya Alley, Fountain Plaza & Krestovsky Seawall
    ka_specs = [
        ("SPB_Activity_Ped_BlockD2_01", _KA_SPOTS[0],   3.05, 1.78, "walk",  0),
        ("SPB_Activity_Ped_BlockD2_02", _KA_SPOTS[1],  -0.10, 1.70, "walk",  3),
        ("SPB_Activity_Ped_BlockD2_03", _KA_SPOTS[2],   3.04, 1.81, "walk",  1),
        ("SPB_Activity_Ped_BlockD2_04", _KA_SPOTS[3],  -0.08, 1.72, "walk",  4),
        ("SPB_Activity_Ped_BlockD2_05", _KA_SPOTS[4],  -2.45, 1.76, "stand", 0),
        ("SPB_Activity_Ped_BlockD2_06", _KA_SPOTS[5],  -0.78, 1.69, "stand", 3),
        ("SPB_Activity_Ped_BlockD2_07", _KA_SPOTS[6],   0.45, 1.79, "walk",  2),
        ("SPB_Activity_Ped_BlockD2_08", _KA_SPOTS[7],   2.35, 1.71, "stand", 5),
        ("SPB_Activity_Ped_BlockD2_09", _KA_SPOTS[8],   3.02, 1.75, "walk",  5),
        ("SPB_Activity_Ped_BlockD2_10", _KA_SPOTS[9],   1.55, 1.80, "walk",  0),
        ("SPB_Activity_Ped_BlockD2_11", _KA_SPOTS[10],  2.95, 1.68, "stand", 2),
        ("SPB_Activity_Ped_BlockD2_12", _KA_SPOTS[11],  3.08, 1.77, "walk",  1),
    ]
    for dname, (wx, wy, fbz), dyaw, dh, dpose, didx in ka_specs:
        wz = _corr_ray_z(("SPB_Krestovsky_Ground_Surfacing",), wx, wy, fbz + 0.45, fbz - 0.45, fbz)
        proto_pool = walking_protos if dpose == "walk" else standing_protos
        created.append(_build_standing_pedestrian(
            dname, (wx, wy, wz), dyaw, dh, proto_pool[didx % len(proto_pool)], col, total_frames,
        ))

    # 2) 12 Lakeside & Embankment Visitors (BlockD2_13..24) at Lebyazhy Pond, South Pond & Martynova Embankment
    #    Strictly dry lakeside granite promenades / timber viewing deck / sandy towpath (zero feet in pond water!)
    vp_specs = [
        ("SPB_Activity_Ped_BlockD2_13", _VP_SPOTS[0],                0.35, 1.78, "walk",  0),
        ("SPB_Activity_Ped_BlockD2_14", (3108.3, -1487.7, 1.26),     1.65, 1.69, "stand", 3),
        ("SPB_Activity_Ped_BlockD2_15", (3170.2, -1429.3, 1.26),     1.85, 1.80, "walk",  2),
        ("SPB_Activity_Ped_BlockD2_16", (3100.1, -1385.4, 1.26),    -1.45, 1.72, "stand", 4),
        ("SPB_Activity_Ped_BlockD2_17", (3003.6, -1427.4, 1.26),    -1.30, 1.76, "walk",  5),
        ("SPB_Activity_Ped_BlockD2_18", _VP_SPOTS[5],               -1.55, 1.70, "stand", 1),
        ("SPB_Activity_Ped_BlockD2_19", _VP_SPOTS[6],                0.15, 1.79, "walk",  4),
        ("SPB_Activity_Ped_BlockD2_20", (3017.2, -1870.7, 1.26),     3.02, 1.71, "walk",  1),
        ("SPB_Activity_Ped_BlockD2_21", _VP_SPOTS[8],               -0.10, 1.77, "walk",  3),
        ("SPB_Activity_Ped_BlockD2_22", _VP_SPOTS[9],                1.48, 1.68, "stand", 5),
        ("SPB_Activity_Ped_BlockD2_23", _VP_SPOTS[10],               3.04, 1.81, "walk",  0),
        ("SPB_Activity_Ped_BlockD2_24", _VP_SPOTS[11],               1.55, 1.73, "stand", 2),
    ]
    for dname, (wx, wy, fbz), dyaw, dh, dpose, didx in vp_specs:
        wz = _corr_ray_z(("SPB_Living_Victory_Park_Ponds_And_Martynova",), wx, wy, fbz + 0.45, fbz - 0.45, fbz)
        proto_pool = walking_protos if dpose == "walk" else standing_protos
        created.append(_build_standing_pedestrian(
            dname, (wx, wy, wz), dyaw, dh, proto_pool[didx % len(proto_pool)], col, total_frames,
        ))

    # --- N. SPRINT 40 (#910): 24 BLOCK D.3 PEDESTRIANS (Passage PA PA POWER COFFEE & Panoramic Tower Offices F20/F42/F68) ---
    # Strictly reuses existing packed `assets_3d/pedestrians/` templates (`0` new textures, `ACT_01` compliant -> 429 total peds!).
    # Imports verified walkable spots directly from `lakhta_visitor_zones` & `lakhta_interior`!
    try:
        from lakhta_visitor_zones import TOWER_PASSAGE_CAFE_SPOTS as _CAFE_SPOTS
    except Exception:
        _CAFE_SPOTS = [
            (74.4, -3.55, 0.446), (79.8, 0.65, 0.446), (77.0, -2.75, 0.446),
            (71.6, -2.45, 0.446), (66.2, -1.65, 0.446), (64.8, 1.25, 0.446),
            (63.5, -2.85, 4.650), (69.5, -3.15, 4.650), (76.2, -3.55, 4.650), (82.5, -3.25, 4.650),
        ]
    try:
        from lakhta_interior import TOWER_OFFICE_SPOTS as _OFFICE_SPOTS
    except Exception:
        _OFFICE_SPOTS = [
            (15.98, 0.72, 84.015), (13.38, 9.09, 84.015), (26.47, 7.80, 84.015),
            (4.78, 15.48, 84.015), (0.88, 27.59, 84.015),
            (15.27, 5.42, 176.415), (10.30, 12.76, 176.415), (21.30, 13.09, 176.415),
            (0.05, 16.20, 176.415), (-8.90, 19.90, 176.415),
            (10.89, 9.42, 285.615), (5.56, 14.15, 285.615), (-3.83, 13.88, 285.615), (-14.70, 5.21, 285.615),
        ]

    blockd3_mesh_names = (
        "Lakhta_Visitor_Entrance13_And_WC",
        "Lakhta_Tower_Office_F20_OpenPlan",
        "Lakhta_Tower_Office_F42_Boardroom_Lounge",
        "Lakhta_Tower_Office_F68_SkyOffice",
    )
    for dname in blockd3_mesh_names:
        if dname in corr_bvhs:
            continue
        do = bpy.data.objects.get(dname)
        if do is not None and do.type == "MESH" and do.data is not None:
            dmw = do.matrix_world
            dm = do.data
            dm.calc_loop_triangles()
            dverts = [dmw @ v.co for v in dm.vertices]
            dtris = [(t.vertices[0], t.vertices[1], t.vertices[2]) for t in dm.loop_triangles]
            if dtris:
                corr_bvhs[dname] = _BVHTreeCorr.FromPolygons(dverts, dtris)

    # 1) 10 Café Guests & 2F Gallery Visitors (BlockD3_01..10) in 2-Story Entrance 13 Passage & «PA PA POWER COFFEE» Lounge
    cafe_specs = [
        ("SPB_Activity_Ped_BlockD3_01", _CAFE_SPOTS[0],  1.15, 1.78, "walk",  0),
        ("SPB_Activity_Ped_BlockD3_02", _CAFE_SPOTS[1],  2.65, 1.70, "stand", 3),
        ("SPB_Activity_Ped_BlockD3_03", _CAFE_SPOTS[2],  1.45, 1.76, "stand", 4),
        ("SPB_Activity_Ped_BlockD3_04", _CAFE_SPOTS[3],  0.35, 1.80, "walk",  2),
        ("SPB_Activity_Ped_BlockD3_05", _CAFE_SPOTS[4], -0.85, 1.69, "stand", 5),
        ("SPB_Activity_Ped_BlockD3_06", _CAFE_SPOTS[5], -0.15, 1.74, "walk",  1),
        ("SPB_Activity_Ped_BlockD3_07", _CAFE_SPOTS[6],  0.10, 1.77, "walk",  4),
        ("SPB_Activity_Ped_BlockD3_08", _CAFE_SPOTS[7],  1.35, 1.71, "stand", 2),
        ("SPB_Activity_Ped_BlockD3_09", _CAFE_SPOTS[8],  1.55, 1.79, "stand", 0),
        ("SPB_Activity_Ped_BlockD3_10", _CAFE_SPOTS[9],  2.95, 1.68, "walk",  3),
    ]
    for dname, (wx, wy, fbz), dyaw, dh, dpose, didx in cafe_specs:
        wz = _corr_ray_z(("Lakhta_Visitor_Entrance13_And_WC",), wx, wy, fbz + 0.25, fbz - 0.25, fbz)
        proto_pool = walking_protos if dpose == "walk" else standing_protos
        created.append(_build_standing_pedestrian(
            dname, (wx, wy, wz), dyaw, dh, proto_pool[didx % len(proto_pool)], col, total_frames,
        ))

    # 2) 14 Office Professionals (BlockD3_11..24) across F20 Open-Plan HQ, F42 Executive Lounge/Boardroom & F68 Sky-Office
    #    Strictly clear of FM core partitions, Ficus planters, desks, chairs & curved glass facade!
    office_meta = [
        # (name, spot_override_or_idx, yaw_off_from_radial_out, height, pose, proto_idx, floor_mesh)
        ("SPB_Activity_Ped_BlockD3_11",  0,                      0.35, 1.79, "walk",  0, "Lakhta_Tower_Office_F20_OpenPlan"),
        ("SPB_Activity_Ped_BlockD3_12",  1,                     -2.59, 1.70, "walk",  3, "Lakhta_Tower_Office_F20_OpenPlan"),
        ("SPB_Activity_Ped_BlockD3_13",  2,                      0.00, 1.81, "stand", 1, "Lakhta_Tower_Office_F20_OpenPlan"),
        ("SPB_Activity_Ped_BlockD3_14", (-2.20, 25.80, 84.015), -0.45, 1.72, "walk",  5, "Lakhta_Tower_Office_F20_OpenPlan"),
        ("SPB_Activity_Ped_BlockD3_15",  4,                      1.25, 1.76, "walk",  2, "Lakhta_Tower_Office_F20_OpenPlan"),
        ("SPB_Activity_Ped_BlockD3_16",  5,                      0.40, 1.78, "walk",  4, "Lakhta_Tower_Office_F42_Boardroom_Lounge"),
        ("SPB_Activity_Ped_BlockD3_17", (21.40, 10.60, 176.415), 0.15, 1.69, "stand", 3, "Lakhta_Tower_Office_F42_Boardroom_Lounge"),
        ("SPB_Activity_Ped_BlockD3_18",  7,                      0.00, 1.80, "stand", 0, "Lakhta_Tower_Office_F42_Boardroom_Lounge"),
        ("SPB_Activity_Ped_BlockD3_19",  8,                      0.30, 1.74, "walk",  1, "Lakhta_Tower_Office_F42_Boardroom_Lounge"),
        ("SPB_Activity_Ped_BlockD3_20",  9,                     -2.69, 1.71, "stand", 5, "Lakhta_Tower_Office_F42_Boardroom_Lounge"),
        ("SPB_Activity_Ped_BlockD3_21", 10,                      0.00, 1.77, "stand", 4, "Lakhta_Tower_Office_F68_SkyOffice"),
        ("SPB_Activity_Ped_BlockD3_22", (12.80, 11.40, 285.615),-1.35, 1.68, "walk",  2, "Lakhta_Tower_Office_F68_SkyOffice"),
        ("SPB_Activity_Ped_BlockD3_23", 12,                      0.50, 1.80, "walk",  0, "Lakhta_Tower_Office_F68_SkyOffice"),
        ("SPB_Activity_Ped_BlockD3_24", 13,                      0.00, 1.73, "stand", 2, "Lakhta_Tower_Office_F68_SkyOffice"),
    ]
    for dname, s_spec, y_off, dh, dpose, didx, fmesh in office_meta:
        wx, wy, fbz = _OFFICE_SPOTS[s_spec] if isinstance(s_spec, int) else s_spec
        dyaw = math.atan2(wy, wx) + y_off
        wz = _corr_ray_z((fmesh,), wx, wy, fbz + 0.25, fbz - 0.25, fbz)
        proto_pool = walking_protos if dpose == "walk" else standing_protos
        created.append(_build_standing_pedestrian(
            dname, (wx, wy, wz), dyaw, dh, proto_pool[didx % len(proto_pool)], col, total_frames,
        ))

    # ==========================================================================
    # 3) SPRINT 44: VIBRANT LIVING CITY CROWDS (+148 Real Instanced 3D Humans!)
    #    Zero .blend mesh bloat (shares 12 loaded assets_3d/pedestrians/ meshes!).
    #    Populates Lakhta Amphitheater & Granite Plaza (s42_08), Yakhtenny Bridge (s42_09),
    #    Park 300-letiya & Flag Piers (s43_05) and Primorsky / Namyv VO Boulevards!
    # ==========================================================================
    s44_mesh_names = (
        "Lakhta_Promenade_Amphitheater",
        "Lakhta_Plaza_Pit_Cap",
        "Lakhta_Promenade_Granite",
        "SPB_Yakhtenny_Bridge",
    )
    for s44_m in s44_mesh_names:
        if s44_m in corr_bvhs:
            continue
        so = bpy.data.objects.get(s44_m)
        if so is not None and so.type == "MESH" and so.data is not None:
            smw = so.matrix_world
            sm = so.data
            sm.calc_loop_triangles()
            sv = [smw @ v.co for v in sm.vertices]
            st = [(t.vertices[0], t.vertices[1], t.vertices[2]) for t in sm.loop_triangles]
            if st:
                corr_bvhs[s44_m] = _BVHTreeCorr.FromPolygons(sv, st)

    s44_idx = 0

    def _add_s44_person(wx, wy, wz, yaw, h_m, is_walk):
        nonlocal s44_idx
        s44_idx += 1
        pool = walking_protos if is_walk else standing_protos
        created.append(_build_standing_pedestrian(
            f"SPB_Activity_Ped_S44_{s44_idx:03d}",
            (wx, wy, wz), yaw, h_m, pool[s44_idx % len(pool)], col, total_frames,
        ))

    # 3A) 48 Visitors across Lakhta Waterfront Amphitheater stepped tiers & circular stage (s42_08!)
    #     Exact Amphitheater math: am_cx=-12, am_cy=-106, tier=0..9, r0=20+tier*2.2, zt=0.25+tier*0.55
    am_cx, am_cy = -12.0, -106.0
    for tier in range(10):
        r_walk = 20.0 + tier * 2.2 + 1.48  # Cleanly behind timber bench (r0+0.24..0.80) on granite step tread!
        zt_tier = 0.25 + tier * 0.55
        n_on_tier = 4 if tier % 2 == 0 else 5
        for ki in range(n_on_tier):
            deg_a = 28.0 + (124.0 / max(1, n_on_tier - 1)) * ki + ((tier * 13 + ki * 7) % 9 - 4.0)
            rad_a = math.radians(deg_a)
            px = am_cx + r_walk * math.cos(rad_a)
            py = am_cy + r_walk * math.sin(rad_a)
            pz = _corr_ray_z(("Lakhta_Promenade_Amphitheater",), px, py, zt_tier + 0.45, zt_tier - 0.35, zt_tier)
            # Face either toward the bay/stage (-rad_a + pi) or conversing with neighbor
            pyaw = rad_a + math.pi + (((tier + ki) % 3 - 1) * 0.45)
            _add_s44_person(px, py, pz, pyaw, 1.67 + ((tier * 3 + ki) % 5) * 0.032, (ki % 3 == 0))
    # 6 Visitors strolling/chatting on the Amphitheater lower circular stage plaza (z=0.16)
    for si, (sx, sy, syaw) in enumerate((
        (-19.5, -110.5, 0.65), (-17.8, -111.2, -2.35), (-8.5, -112.0, 1.25),
        (-6.8, -111.4, -1.85), (-14.0, -114.5, 0.20), (-2.5, -109.5, 2.40),
    )):
        sz = _corr_ray_z(("Lakhta_Promenade_Amphitheater",), sx, sy, 0.65, -0.10, 0.16)
        _add_s44_person(sx, sy, sz, syaw, 1.69 + (si % 4) * 0.035, (si % 2 == 0))

    # 3B) 34 Visitors strolling, photographing the tower & enjoying café terraces on Lakhta Granite Plaza (s42_08!)
    plaza_people = [
        # West MFB Café Terrace & promenade guests
        (-54.5, -62.5, 0.8), (-48.0, -64.5, -1.9), (-43.5, -66.8, 0.4), (-52.5, -54.8, 2.1), (-45.0, -56.5, -0.7),
        (-39.0, -62.0, 1.4), (-33.0, -59.5, -2.2), (-61.0, -66.0, 0.5),
        # Central sunlit Granite Plaza between Amphitheater & Tower Base (strictly clear of Beat 12 camera at Y=-145!)
        (-28.0, -55.0, 1.2), (-25.8, -54.2, -1.9), (-16.5, -54.5, 1.5), (-14.2, -55.8, -1.5),
        (-7.0, -53.5, 1.6), (2.5, -54.5, 1.8), (5.0, -55.2, -1.3), (12.5, -56.0, 2.1),
        (-22.0, -45.0, 0.9), (-10.0, -43.0, 1.6), (4.0, -44.5, 2.2), (18.5, -48.0, 2.5),
        (-35.0, -46.0, 0.6), (-32.8, -45.2, -2.4), (24.0, -52.0, -0.8), (26.4, -51.5, 2.3),
        # East Café Terrace & Arch approach guests
        (37.5, -64.5, -1.2), (44.5, -62.5, 1.8), (51.5, -60.5, -0.5), (41.5, -54.8, 2.4),
        (49.0, -52.5, -1.6), (57.0, -59.0, 0.9), (62.0, -53.0, 2.7), (32.0, -68.0, 1.1),
        (-48.0, -76.0, 0.3), (28.0, -74.0, 2.6),
    ]
    for pi, (px, py, pyaw) in enumerate(plaza_people):
        pz = _corr_ray_z(("Lakhta_Plaza_Pit_Cap", "Lakhta_Promenade_Granite", "Lakhta_Promenade_Amphitheater"), px, py, 1.5, -0.2, 0.43)
        _add_s44_person(px, py, pz, pyaw, 1.66 + (pi % 5) * 0.036, (pi % 2 == 0))

    # 3C) 24 Strollers & Joggers visibly crossing Yakhtenny Pedestrian Bridge (exact spine + BVH raycast — zero floating!)
    yakh_s44_pts = _resample_polyline(list(YAKHTENNY_FALLBACK_SPINE), step=14.0)
    yakh_s44_arc = _polyline_arc_lengths(yakh_s44_pts)
    yakh_s44_len = max(1.0, yakh_s44_arc[-1])
    for yi in range(24):
        tu = 0.08 + 0.84 * (yi / 23.0)
        bx, by, y_yaw = _sample_polyline_at_s(yakh_s44_pts, yakh_s44_arc, tu * yakh_s44_len)
        y_nx, y_ny = -math.sin(y_yaw), math.cos(y_yaw)
        # Keep pedestrians strictly on the grey asphalt pedestrian walkway (+1.0..+4.6m east side, clear of red bike lane!)
        lat = (1.4 if yi % 2 == 0 else 3.8) + ((yi % 3) - 1) * 0.45
        px = bx + y_nx * lat
        py = by + y_ny * lat
        z_est = 3.2 + 1.3 * tu + 13.7 * (math.sin(math.pi * tu) ** 1.15) + 0.08
        pz = _corr_ray_z(("SPB_Yakhtenny_Bridge",), px, py, z_est + 4.0, z_est - 4.0, z_est)
        _add_s44_person(px, py, pz, y_yaw + (0.0 if yi % 2 == 0 else math.pi), 1.68 + (yi % 4) * 0.035, True)

    # 3D) 24 Strollers along Park 300-letiya circular avenues, beach boardwalk & Flag Piers (s43_05, s42_09!)
    park300_people = [
        (1258.0, -565.0), (1262.0, -563.0), (1278.0, -578.0), (1240.0, -582.0),
        (1210.0, -545.0), (1295.0, -540.0), (1330.0, -585.0), (1365.0, -610.0),
        (1170.0, -595.0), (1120.0, -612.0), (1085.0, -600.0), (1050.0, -575.0),
        (1415.0, -625.0), (1460.0, -645.0), (1520.0, -660.0), (1580.0, -675.0),
        (1650.0, -695.0), (1710.0, -720.0), (1765.0, -745.0), (1815.0, -765.0),
        (865.0, -542.0), (885.0, -552.0), (945.0, -572.0), (975.0, -582.0),
    ]
    for ki, (px, py) in enumerate(park300_people):
        pz = max(0.55, float(z_sampler(px, py)))
        _add_s44_person(px, py, pz, (ki * 0.85) % (2.0 * math.pi), 1.67 + (ki % 5) * 0.032, (ki % 3 != 0))

    # 3E) 16 Residents strolling along Primorsky & Namyv VO Boulevards (s43_03, s43_04!)
    district_people = [
        (2065.0, 210.0), (2082.0, 212.0), (2195.0, 335.0), (2215.0, 338.0),
        (2325.0, 215.0), (2355.0, 460.0), (2455.0, 340.0), (2590.0, 220.0),
        (2330.0, -2260.0), (2345.0, -2258.0), (2445.0, -2375.0), (2560.0, -2265.0),
        (2320.0, -2490.0), (2440.0, -2610.0), (2565.0, -2495.0), (2680.0, -2380.0),
    ]
    for di, (px, py) in enumerate(district_people):
        pz = max(0.45, float(z_sampler(px, py)) + 0.25)
        _add_s44_person(px, py, pz, (di * 1.1) % (2.0 * math.pi), 1.68 + (di % 4) * 0.035, (di % 2 == 0))

    return created


def _build_arena_rooftop_parked_cars(col, total_frames: int, z_sampler) -> list[bpy.types.Object]:
    """
    Sprint 30 (#747): Places 21 native procedural SubD parked cars (`SPB_Activity_ParkedCar_Arena_01..21`,
    0 new textures, >= 10,436 polys each) neatly aligned in rooftop stalls across all 7 Gazprom Arena
    West Parking Decks (3 cars per deck, dynamically raycasted onto deck asphalt roof).
    """
    car_meshes = sorted([
        m for m in bpy.data.meshes
        if m.name.startswith(("Mesh_SPB_Activity_Sedan_", "Mesh_SPB_Activity_SUV_"))
    ], key=lambda m: m.name)
    if not car_meshes:
        return []

    arena_obj = bpy.data.objects.get("SPB_Gazprom_Arena")
    arena_bvh = None
    if arena_obj is not None and arena_obj.type == "MESH" and arena_obj.data is not None:
        from mathutils.bvhtree import BVHTree
        mw = arena_obj.matrix_world
        am = arena_obj.data
        am.calc_loop_triangles()
        wverts = [mw @ v.co for v in am.vertices]
        tris = [
            (tri.vertices[0], tri.vertices[1], tri.vertices[2])
            for tri in am.loop_triangles
            if 2090.0 <= wverts[tri.vertices[0]].x <= 2400.0 and -1820.0 <= wverts[tri.vertices[0]].y <= -1300.0
        ]
        if tris:
            arena_bvh = BVHTree.FromPolygons(wverts, tris)

    def _deck_roof_z(wx: float, wy: float, fallback_z: float) -> float:
        if arena_bvh is None:
            return fallback_z
        # Cast from Z=11.0m down to Z=5.5m (below light-pole heads, strictly catching rooftop asphalt slab!)
        hit, _nor, _idx, _dist = arena_bvh.ray_cast(Vector((wx, wy, 11.0)), Vector((0.0, 0.0, -1.0)), 5.5)
        if hit is not None and 5.5 <= hit.z <= 10.6:
            return hit.z
        return fallback_z

    gx, gy = (2371.5, -1565.4)  # Exact OSM rel/8841754 Gazprom Arena center (#747)
    yaw_e = math.radians(-5.5)
    ce_a, se_a = math.cos(yaw_e), math.sin(yaw_e)

    def _p_xy(r_val: float, ang_rad: float):
        u_v = r_val * math.cos(ang_rad)
        v_v = r_val * math.sin(ang_rad)
        return (gx + u_v * ce_a - v_v * se_a, gy + u_v * se_a + v_v * ce_a)

    parking_angles_deg = (114.0, 132.0, 154.0, 174.0, -168.0, -148.0, -128.0)
    r_park = 228.0
    h_park = 6.8
    # 3 well-separated stall-center offsets (row_r, st_t, flip_yaw) per deck — exact stall centers between painted lines!
    deck_stall_patterns = [
        [(-7.2, -10.4, 0.0), (-7.2,   0.0, math.pi), ( 7.2,  -5.2, 0.0)],
        [(-7.2,  -5.2, math.pi), ( 7.2, -10.4, 0.0), ( 7.2,  +5.2, math.pi)],
        [(-7.2,  +5.2, 0.0), ( 7.2,   0.0, math.pi), ( 7.2, +10.4, 0.0)],
    ]

    created = []
    car_idx = 0
    for d_i, p_deg in enumerate(parking_angles_deg):
        ang = math.radians(p_deg)
        p_ctr_x, p_ctr_y = _p_xy(r_park, ang)
        r_eff = r_park - max(0.0, 2124.0 - p_ctr_x)
        zb_p = max(0.74, _terrain_z_at(p_ctr_x, p_ctr_y, z_sampler) + 0.12)
        fb_roof_z = zb_p + h_park + 0.41
        stalls = deck_stall_patterns[d_i % len(deck_stall_patterns)]
        for row_r, st_t, flip_yaw in stalls:
            car_idx += 1
            u_c = (r_eff + row_r) * math.cos(ang) - st_t * math.sin(ang)
            v_c = (r_eff + row_r) * math.sin(ang) + st_t * math.cos(ang)
            wx = gx + u_c * ce_a - v_c * se_a
            wy = gy + u_c * se_a + v_c * ce_a
            wz = _deck_roof_z(wx, wy, fb_roof_z)
            mesh_pick = car_meshes[(car_idx * 3 + d_i) % len(car_meshes)]
            obj = bpy.data.objects.new(f"SPB_Activity_ParkedCar_Arena_{car_idx:02d}", mesh_pick)
            col.objects.link(obj)
            obj["stage"] = 3
            obj.location = (wx, wy, wz)
            obj.rotation_euler = (0.0, 0.0, yaw_e + ang + flip_yaw)
            _gate_visibility(obj, total_frames, 230)
            created.append(obj)

    return created


# ==============================================================================
# PUBLIC ENTRY POINT
# ==============================================================================

def build_living_city_activity(
    parent_col=None,
    mats=None,
    total_frames: int = 1440,
    z_sampler=None,
) -> list[bpy.types.Object]:
    """
    Constructs all living animated urban activity actors inside collection
    `"SPB_Living_City_Activity"` (`stage = 3`, visible `f = 230..total_frames`,
    ZERO `TEX_IMAGE` nodes, ZERO `None` material slots).
    """
    z_samp = _ensure_z_sampler(z_sampler)
    roads_by_id = _load_osm_roads()
    col = _get_or_create_col("SPB_Living_City_Activity", parent=parent_col)

    created = []
    created.extend(_build_animated_lastochka_train(col, mats, total_frames, z_samp))
    created.append(_build_animated_vityaz_tram(col, mats, total_frames, z_samp))
    created.extend(_build_animated_road_vehicles(col, mats, total_frames, z_samp, roads_by_id))
    created.extend(_build_animated_water_vessels(col, mats, total_frames))
    peds = _build_animated_pedestrians(col, mats, total_frames, z_samp, roads_by_id)
    created.extend(peds)
    parked_cars = _build_arena_rooftop_parked_cars(col, total_frames, z_samp)
    created.extend(parked_cars)

    print(
        f"[lakhta_city_activity] Built {len(created)} living animated objects "
        f"(train=5, tram=1, vehicles=74, parked_arena={len(parked_cars)}, vessels=4, pedestrians={len(peds)} [86 walking + 14 standing + {len(peds) - 100} metro/arena]) across f=230..{total_frames}."
    )
    return created
