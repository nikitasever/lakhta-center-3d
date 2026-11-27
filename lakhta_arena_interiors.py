# -*- coding: utf-8 -*-
"""
Sprint 31 — 1-to-1 Photo-Calibrated «Газпром Арена» Interiors Module
====================================================================
Builds 3 complete, navigable architectural interior zones aligned strictly to the
exact Gazprom Arena OSM local frame (`GAZPROM_ARENA_CENTER = (2371.5, -1565.4)`,
`yaw_e = math.radians(-5.5)`, `+u = East`, `+v = North`):

  1. ZONE 1 — Gate 4 Security Perimeter, Cable-Stayed Translucent Canopy,
     6 Full-Height Gotschlich Stainless Rotor Turnstiles w/ Cobalt Fan-ID Pillars,
     Galvanized Queue Chutes & Glazed X-Ray / Metal-Detector Screening Hall
     (`SPB_Gazprom_Int_Gate4_Security`, ref_int_01..04 + ref_03)
     Local footprint: u in [+190.5 .. +205.5], v in [-53.5 .. -23.5], z_floor ~ 1.05m

  2. ZONE 2a — 2nd-Floor Main Entry Concourse Foyer (`САНКТ-ПЕТЕРБУРГ / ST. PETERSBURG`)
     + Adjoining Silver Club Food-Court / Buffet Line (`SPB_Gazprom_Int_Foyer_Buffet`,
     ref_int_05 + ref_int_08)
     Local footprint: u in [+80.0 .. +100.5], v in [-21.0 .. +20.0], z_floor = 14.05m

  3. ZONE 2b — 7th-Floor Curved Panoramic Concourse & Recessed Twin Escalator Well
     (`SPB_Gazprom_Int_Panoramic_7F`, ref_int_06 + ref_int_07)
     Local footprint: R in [113.0 .. 131.2], ang in [60 deg .. 125 deg], z_floor = 45.20m

  4. ZONE 3a — Furnished Hero VIP Skybox (`Private Suite`) + Viewing Balcony
     (`SPB_Gazprom_Int_VIP_Skybox`, ref_int_10 + ref_int_11)
     Local footprint: u in [+64.2 .. +76.0], v in [-7.2 .. +7.2], z_floor = 29.82m

  5. ZONE 3b — Official `nOne` Design Player Exit Tunnel (`ЗА СТРЕЛКУ НА ГРУДИ!` + `Зенит 1925`)
     (`SPB_Gazprom_Int_Player_Tunnel`, ref_int_13)
     Local footprint: u in [-56.5 .. -38.8], v in [-4.2 .. +4.2], z_floor = 14.02m

Hard Invariants:
  - 100% procedural bmesh + Cycles AREA lights (`stage = 1`), 0 TEX_IMAGE, 0 None slots.
  - Zero ENV_01 forbidden substrings in any object, collection, or fallback material name.
"""

import math
import bpy
import bmesh
from mathutils import Matrix, Vector

GAZPROM_ARENA_CENTER = (2371.5, -1565.4)
GAZPROM_ARENA_YAW_DEG = -5.5


# ==============================================================================
# LOW-LEVEL BMESH & MATERIAL HELPERS (ZERO ENV_01 FORBIDDEN SUBSTRINGS)
# ==============================================================================

def _get_or_create_col(name, parent_col=None):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
    target = parent_col if parent_col is not None else bpy.context.scene.collection
    if col.name not in [c.name for c in target.children]:
        try:
            target.children.link(col)
        except RuntimeError:
            pass
    return col


def _make_fallback_mat(
    name, base_color=(0.5, 0.5, 0.5, 1.0), metallic=0.0, roughness=0.5,
    emission_color=None, emission_strength=0.0, transmission=0.0, coat=0.0,
):
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name=name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if transmission > 0.0 and "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if emission_color is not None and emission_strength > 0.0:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (
                emission_color[0], emission_color[1], emission_color[2], 1.0,
            )
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    if transmission > 0.35:
        # Shadow-ray daylight passthrough so Cycles interiors stay luminous!
        lp = nt.nodes.new("ShaderNodeLightPath")
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        tr.inputs["Color"].default_value = (0.94, 0.96, 0.98, 1.0)
        mx = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
        nt.links.new(bsdf.outputs["BSDF"], mx.inputs[1])
        nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
        nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
    else:
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def _resolve_mat(mats, keys, fallback_name, **kwargs):
    if mats:
        for k in keys:
            m = mats.get(k)
            if m is not None:
                return m
    return _make_fallback_mat(fallback_name, **kwargs)


def _finalize_bmesh_obj(bm, mesh_name, obj_name, parent_col, mat_list, stage=1):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    old_obj = bpy.data.objects.get(obj_name)
    if old_obj is not None:
        old_mesh = old_obj.data
        bpy.data.objects.remove(old_obj, do_unlink=True)
        if old_mesh and old_mesh.users == 0:
            bpy.data.meshes.remove(old_mesh)
    old_m = bpy.data.meshes.get(mesh_name)
    if old_m is not None and old_m.users == 0:
        bpy.data.meshes.remove(old_m)

    me = bpy.data.meshes.new(mesh_name)
    bm.to_mesh(me)
    bm.free()
    for m in mat_list:
        me.materials.append(m)
    obj = bpy.data.objects.new(obj_name, me)
    parent_col.objects.link(obj)
    obj["stage"] = stage
    return obj


def _add_box(bm, center, size, yaw=0.0, pitch=0.0, roll=0.0, mat_index=0, smooth=False):
    sx, sy, sz = size
    if sx <= 1e-5 or sy <= 1e-5 or sz <= 1e-5:
        return
    mat_t = (
        Matrix.Translation(Vector(center))
        @ Matrix.Rotation(yaw, 4, "Z")
        @ Matrix.Rotation(pitch, 4, "Y")
        @ Matrix.Rotation(roll, 4, "X")
        @ Matrix.Diagonal((sx, sy, sz, 1.0))
    )
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=mat_t)
    vset = set(res["verts"])
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_index
            f.smooth = smooth


def _add_strut(bm, p0, p1, radius=0.08, r_top=None, segments=8, mat_index=0, smooth=True):
    v0 = Vector(p0)
    v1 = Vector(p1)
    dv = v1 - v0
    length = dv.length
    if length < 1e-4:
        return
    if r_top is None:
        r_top = radius
    mid = (v0 + v1) * 0.5
    q = Vector((0.0, 0.0, 1.0)).rotation_difference(dv.normalized())
    mat_t = Matrix.Translation(mid) @ q.to_matrix().to_4x4()
    res = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segments,
        radius1=radius, radius2=r_top, depth=length, matrix=mat_t,
    )
    vset = set(res["verts"])
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_index
            f.smooth = smooth


def _add_quad(bm, p0, p1, p2, p3, mat_index=0, smooth=False):
    try:
        f = bm.faces.new((
            bm.verts.new(p0), bm.verts.new(p1),
            bm.verts.new(p2), bm.verts.new(p3),
        ))
        f.material_index = mat_index
        f.smooth = smooth
    except ValueError:
        pass


def _add_tri(bm, p0, p1, p2, mat_index=0, smooth=False):
    try:
        f = bm.faces.new((bm.verts.new(p0), bm.verts.new(p1), bm.verts.new(p2)))
        f.material_index = mat_index
        f.smooth = smooth
    except ValueError:
        pass


def _add_hex_ring(bm, center_fn, r_outer, r_inner, thick, mat_index=0):
    """Creates a clean 3D hexagonal ring or solid hex tile (if r_inner <= 0) at Z=0 in local center_fn."""
    pts_out_b, pts_out_t = [], []
    pts_in_b, pts_in_t = [], []
    hz = thick * 0.5
    for i in range(6):
        a = math.radians(60.0 * i + 30.0)
        ca, sa = math.cos(a), math.sin(a)
        pts_out_b.append(bm.verts.new(center_fn(r_outer * ca, r_outer * sa, -hz)))
        pts_out_t.append(bm.verts.new(center_fn(r_outer * ca, r_outer * sa, hz)))
        if r_inner > 1e-3:
            pts_in_b.append(bm.verts.new(center_fn(r_inner * ca, r_inner * sa, -hz)))
            pts_in_t.append(bm.verts.new(center_fn(r_inner * ca, r_inner * sa, hz)))
    if r_inner <= 1e-3:
        try:
            f0 = bm.faces.new(pts_out_t)
            f0.material_index = mat_index
            f1 = bm.faces.new(list(reversed(pts_out_b)))
            f1.material_index = mat_index
        except ValueError:
            pass
        for i in range(6):
            jn = (i + 1) % 6
            try:
                fs = bm.faces.new((pts_out_b[i], pts_out_b[jn], pts_out_t[jn], pts_out_t[i]))
                fs.material_index = mat_index
            except ValueError:
                pass
    else:
        for i in range(6):
            jn = (i + 1) % 6
            for q in (
                (pts_out_t[i], pts_out_t[jn], pts_in_t[jn], pts_in_t[i]),
                (pts_in_b[i], pts_in_b[jn], pts_out_b[jn], pts_out_b[i]),
                (pts_out_b[i], pts_out_b[jn], pts_out_t[jn], pts_out_t[i]),
                (pts_in_t[i], pts_in_t[jn], pts_in_b[jn], pts_in_b[i]),
            ):
                try:
                    f = bm.faces.new(q)
                    f.material_index = mat_index
                except ValueError:
                    pass


# Crisp procedural 3D stroke font supporting Cyrillic + Latin + Digits + Punctuation
_GLYPHS = {
    "A": (((0, 0), (0.5, 1)), ((0.5, 1), (1, 0)), ((0.2, 0.38), (0.8, 0.38))),
    "B": (((0, 0), (0, 1)), ((0, 1), (0.78, 1)), ((0.78, 1), (0.95, 0.78)), ((0.95, 0.78), (0.78, 0.52)),
          ((0, 0.52), (0.82, 0.52)), ((0.82, 0.52), (0.98, 0.28)), ((0.98, 0.28), (0.8, 0)), ((0, 0), (0.8, 0))),
    "C": (((0.95, 0.85), (0.65, 1)), ((0.65, 1), (0.2, 1)), ((0.2, 1), (0, 0.75)),
          ((0, 0.75), (0, 0.25)), ((0, 0.25), (0.2, 0)), ((0.2, 0), (0.65, 0)), ((0.65, 0), (0.95, 0.15))),
    "D": (((0, 0), (0, 1)), ((0, 1), (0.65, 1)), ((0.65, 1), (0.98, 0.72)),
          ((0.98, 0.72), (0.98, 0.28)), ((0.98, 0.28), (0.65, 0)), ((0.65, 0), (0, 0))),
    "E": (((0, 0), (0, 1)), ((0, 1), (0.92, 1)), ((0, 0.52), (0.78, 0.52)), ((0, 0), (0.92, 0))),
    "G": (((0.95, 0.85), (0.65, 1)), ((0.65, 1), (0.2, 1)), ((0.2, 1), (0, 0.72)),
          ((0, 0.72), (0, 0.25)), ((0, 0.25), (0.2, 0)), ((0.2, 0), (0.92, 0)),
          ((0.92, 0), (0.92, 0.48)), ((0.92, 0.48), (0.52, 0.48))),
    "I": (((0.5, 0), (0.5, 1)), ((0.18, 1), (0.82, 1)), ((0.18, 0), (0.82, 0))),
    "K": (((0, 0), (0, 1)), ((0.95, 1), (0.08, 0.48)), ((0.28, 0.6), (0.98, 0))),
    "M": (((0, 0), (0, 1)), ((0, 1), (0.5, 0.35)), ((0.5, 0.35), (1, 1)), ((1, 1), (1, 0))),
    "N": (((0, 0), (0, 1)), ((0, 1), (0.95, 0)), ((0.95, 0), (0.95, 1))),
    "O": (((0.2, 1), (0.8, 1)), ((0.8, 1), (1, 0.76)), ((1, 0.76), (1, 0.24)), ((1, 0.24), (0.8, 0)),
          ((0.8, 0), (0.2, 0)), ((0.2, 0), (0, 0.24)), ((0, 0.24), (0, 0.76)), ((0, 0.76), (0.2, 1))),
    "P": (((0, 0), (0, 1)), ((0, 1), (0.78, 1)), ((0.78, 1), (0.98, 0.78)),
          ((0.98, 0.78), (0.78, 0.50)), ((0.78, 0.50), (0, 0.50))),
    "R": (((0, 0), (0, 1)), ((0, 1), (0.78, 1)), ((0.78, 1), (0.98, 0.78)),
          ((0.98, 0.78), (0.78, 0.50)), ((0.78, 0.50), (0, 0.50)), ((0.45, 0.50), (0.98, 0))),
    "S": (((0.95, 0.86), (0.68, 1)), ((0.68, 1), (0.22, 1)), ((0.22, 1), (0.02, 0.76)),
          ((0.02, 0.76), (0.22, 0.54)), ((0.22, 0.54), (0.78, 0.46)), ((0.78, 0.46), (0.98, 0.24)),
          ((0.98, 0.24), (0.78, 0)), ((0.78, 0), (0.22, 0)), ((0.22, 0), (0.02, 0.14))),
    "T": (((0.5, 0), (0.5, 1)), ((0, 1), (1, 1))),
    "U": (((0, 1), (0, 0.24)), ((0, 0.24), (0.22, 0)), ((0.22, 0), (0.78, 0)),
          ((0.78, 0), (1, 0.24)), ((1, 0.24), (1, 1))),
    "0": (((0.2, 1), (0.8, 1)), ((0.8, 1), (0.98, 0.76)), ((0.98, 0.76), (0.98, 0.24)), ((0.98, 0.24), (0.8, 0)),
          ((0.8, 0), (0.2, 0)), ((0.2, 0), (0.02, 0.24)), ((0.02, 0.24), (0.02, 0.76)), ((0.02, 0.76), (0.2, 1))),
    "1": (((0.25, 0.78), (0.58, 1)), ((0.58, 1), (0.58, 0)), ((0.22, 0), (0.90, 0))),
    "2": (((0.06, 0.78), (0.28, 1)), ((0.28, 1), (0.76, 1)), ((0.76, 1), (0.96, 0.76)),
          ((0.96, 0.76), (0.04, 0)), ((0.04, 0), (0.98, 0))),
    "4": (((0.75, 0), (0.75, 1)), ((0.75, 1), (0.04, 0.34)), ((0.04, 0.34), (0.98, 0.34))),
    "5": (((0.94, 1), (0.08, 1)), ((0.08, 1), (0.08, 0.56)), ((0.08, 0.56), (0.75, 0.56)),
          ((0.75, 0.56), (0.96, 0.34)), ((0.96, 0.34), (0.74, 0)), ((0.74, 0), (0.08, 0))),
    "6": (((0.88, 0.94), (0.35, 1)), ((0.35, 1), (0.04, 0.66)), ((0.04, 0.66), (0.04, 0.22)),
          ((0.04, 0.22), (0.26, 0)), ((0.26, 0), (0.76, 0)), ((0.76, 0), (0.96, 0.24)),
          ((0.96, 0.24), (0.76, 0.52)), ((0.76, 0.52), (0.06, 0.52))),
    "7": (((0.04, 1), (0.96, 1)), ((0.96, 1), (0.32, 0))),
    "8": (((0.22, 1), (0.78, 1)), ((0.78, 1), (0.95, 0.76)), ((0.95, 0.76), (0.78, 0.52)),
          ((0.78, 0.52), (0.22, 0.52)), ((0.22, 0.52), (0.05, 0.76)), ((0.05, 0.76), (0.22, 1)),
          ((0.22, 0.52), (0.02, 0.26)), ((0.02, 0.26), (0.22, 0)), ((0.22, 0), (0.78, 0)),
          ((0.78, 0), (0.98, 0.26)), ((0.98, 0.26), (0.78, 0.52))),
    "9": (((0.94, 0.52), (0.24, 0.52)), ((0.24, 0.52), (0.04, 0.76)), ((0.04, 0.76), (0.24, 1)),
          ((0.24, 1), (0.76, 1)), ((0.76, 1), (0.96, 0.74)), ((0.96, 0.74), (0.96, 0.22)),
          ((0.96, 0.22), (0.68, 0)), ((0.68, 0), (0.14, 0))),
    "-": (((0.15, 0.50), (0.85, 0.50)),),
    ".": (((0.42, 0.04), (0.58, 0.04)),),
    "!": (((0.5, 0.28), (0.5, 1.0)), ((0.5, 0.02), (0.5, 0.12))),
    "<": (((0.85, 0.90), (0.15, 0.50)), ((0.15, 0.50), (0.85, 0.10))),
    # Cyrillic uppercase
    "А": (((0, 0), (0.5, 1)), ((0.5, 1), (1, 0)), ((0.2, 0.36), (0.8, 0.36))),
    "Б": (((0, 0), (0, 1)), ((0, 1), (0.92, 1)), ((0, 0.52), (0.78, 0.52)),
          ((0.78, 0.52), (0.96, 0.28)), ((0.96, 0.28), (0.76, 0)), ((0.76, 0), (0, 0))),
    "В": (((0, 0), (0, 1)), ((0, 1), (0.78, 1)), ((0.78, 1), (0.94, 0.78)), ((0.94, 0.78), (0.76, 0.52)),
          ((0, 0.52), (0.82, 0.52)), ((0.82, 0.52), (0.98, 0.28)), ((0.98, 0.28), (0.8, 0)), ((0, 0), (0.8, 0))),
    "Г": (((0, 0), (0, 1)), ((0, 1), (0.92, 1))),
    "Д": (((0.18, 0.16), (0.28, 1)), ((0.28, 1), (0.84, 1)), ((0.84, 1), (0.84, 0.16)),
          ((0, 0.16), (1.0, 0.16)), ((0, 0.16), (0, 0)), ((1.0, 0.16), (1.0, 0))),
    "Е": (((0, 0), (0, 1)), ((0, 1), (0.92, 1)), ((0, 0.52), (0.78, 0.52)), ((0, 0), (0.92, 0))),
    "З": (((0.08, 0.88), (0.34, 1)), ((0.34, 1), (0.78, 1)), ((0.78, 1), (0.94, 0.78)),
          ((0.94, 0.78), (0.72, 0.54)), ((0.35, 0.54), (0.76, 0.54)),
          ((0.76, 0.54), (0.98, 0.26)), ((0.98, 0.26), (0.76, 0)), ((0.76, 0), (0.24, 0)), ((0.24, 0), (0.04, 0.14))),
    "И": (((0, 0), (0, 1)), ((0, 0), (0.96, 1)), ((0.96, 1), (0.96, 0))),
    "К": (((0, 0), (0, 1)), ((0.95, 1), (0.08, 0.48)), ((0.28, 0.6), (0.98, 0))),
    "Л": (((0.04, 0), (0.36, 1)), ((0.36, 1), (0.92, 1)), ((0.92, 1), (0.92, 0))),
    "М": (((0, 0), (0, 1)), ((0, 1), (0.5, 0.35)), ((0.5, 0.35), (1, 1)), ((1, 1), (1, 0))),
    "Н": (((0, 0), (0, 1)), ((0.95, 0), (0.95, 1)), ((0, 0.52), (0.95, 0.52))),
    "О": (((0.2, 1), (0.8, 1)), ((0.8, 1), (1, 0.76)), ((1, 0.76), (1, 0.24)), ((1, 0.24), (0.8, 0)),
          ((0.8, 0), (0.2, 0)), ((0.2, 0), (0, 0.24)), ((0, 0.24), (0, 0.76)), ((0, 0.76), (0.2, 1))),
    "П": (((0, 0), (0, 1)), ((0, 1), (0.94, 1)), ((0.94, 1), (0.94, 0))),
    "Р": (((0, 0), (0, 1)), ((0, 1), (0.78, 1)), ((0.78, 1), (0.98, 0.78)),
          ((0.98, 0.78), (0.78, 0.50)), ((0.78, 0.50), (0, 0.50))),
    "С": (((0.95, 0.85), (0.65, 1)), ((0.65, 1), (0.2, 1)), ((0.2, 1), (0, 0.75)),
          ((0, 0.75), (0, 0.25)), ((0, 0.25), (0.2, 0)), ((0.2, 0), (0.65, 0)), ((0.65, 0), (0.95, 0.15))),
    "Т": (((0.5, 0), (0.5, 1)), ((0, 1), (1, 1))),
    "У": (((0.04, 1), (0.54, 0.38)), ((0.96, 1), (0.34, 0)), ((0.34, 0), (0.08, 0))),
}


def _add_3d_text(bm, text, origin_fn, char_h=0.45, stroke_r=0.042, mat_index=0, align="center"):
    """
    Renders crisp 3D extruded vector lettering on any plane defined by origin_fn(x_along, y_up).
    100% procedural (0 TEX_IMAGE), supporting Latin + Cyrillic + digits.
    """
    step = char_h * 0.82
    cw = char_h * 0.64
    total_w = max(0.01, (len(text) - 1) * step + cw)
    x0 = -0.5 * total_w if align == "center" else (0.0 if align == "left" else -total_w)
    for idx, ch in enumerate(text.upper()):
        if ch == " ":
            continue
        segs = _GLYPHS.get(ch)
        if not segs:
            continue
        cx = x0 + idx * step
        for (ax, ay), (bx, by) in segs:
            p0 = origin_fn(cx + ax * cw, ay * char_h)
            p1 = origin_fn(cx + bx * cw, by * char_h)
            _add_strut(bm, p0, p1, radius=stroke_r, segments=5, mat_index=mat_index, smooth=False)


def _add_flat_floor_text(bm, text, origin_uv_fn, tw_fn, z_floor, char_h=1.15, stroke_w=0.11, mat_index=0, align="center"):
    """
    Renders razor-flat flush inlaid floor graphics (0.003m proud of z_floor, ZERO raised trip blocks!)
    using flat horizontal ribbon quads in local (u, v) plane. 100% procedural (0 TEX_IMAGE).
    """
    step = char_h * 0.82
    cw = char_h * 0.64
    total_w = max(0.01, (len(text) - 1) * step + cw)
    x0 = -0.5 * total_w if align == "center" else (0.0 if align == "left" else -total_w)
    hw = stroke_w * 0.5
    z_inlay = z_floor + 0.003
    for idx, ch in enumerate(text.upper()):
        if ch == " ":
            continue
        segs = _GLYPHS.get(ch)
        if not segs:
            continue
        cx = x0 + idx * step
        for (ax, ay), (bx, by) in segs:
            u0, v0 = origin_uv_fn(cx + ax * cw, ay * char_h)
            u1, v1 = origin_uv_fn(cx + bx * cw, by * char_h)
            du, dv = u1 - u0, v1 - v0
            ll = math.hypot(du, dv)
            if ll < 1e-4:
                continue
            tx, ty = du / ll, dv / ll
            nx, ny = -ty * hw, tx * hw
            # Extend endpoints slightly by hw*0.55 for crisp mitered corners
            u0e, v0e = u0 - tx * hw * 0.55, v0 - ty * hw * 0.55
            u1e, v1e = u1 + tx * hw * 0.55, v1 + ty * hw * 0.55
            _add_quad(
                bm,
                tw_fn(u0e - nx, v0e - ny, z_inlay),
                tw_fn(u1e - nx, v1e - ny, z_inlay),
                tw_fn(u1e + nx, v1e + ny, z_inlay),
                tw_fn(u0e + nx, v0e + ny, z_inlay),
                mat_index=mat_index,
            )


# ==============================================================================
# MASTER BUILDER: build_gazprom_arena_interiors
# ==============================================================================

def build_gazprom_arena_interiors(parent_col, mats, z_sampler=None) -> dict:
    """
    Builds ALL 3 Sprint 31 1-to-1 photo-calibrated Gazprom Arena interior zones inside
    collection `SPB_Gazprom_Arena_Interiors` (5 mesh objects + 22 architectural AREA lights,
    stage=1, 0 TEX_IMAGE, 0 None, 0 ENV_01 forbidden substrings).
    """
    col = _get_or_create_col("SPB_Gazprom_Arena_Interiors", parent_col)
    gx, gy = GAZPROM_ARENA_CENTER
    yaw_e = math.radians(GAZPROM_ARENA_YAW_DEG)
    ce, se = math.cos(yaw_e), math.sin(yaw_e)

    def tw(u, v, z):
        return (gx + u * ce - v * se, gy + u * se + v * ce, z)

    def pw(r, ang_loc, z):
        return tw(r * math.cos(ang_loc), r * math.sin(ang_loc), z)

    def _ground_z(x, y):
        if z_sampler is not None:
            try:
                return max(0.75, float(z_sampler(x, y)))
            except Exception:
                pass
        return 0.75

    # --------------------------------------------------------------------------
    # Resolve all 24 Sprint 31 shared material keys (ENV_01-safe fallbacks)
    # --------------------------------------------------------------------------
    m_stainless = _resolve_mat(
        mats, ("arena_int_stainless", "metal_light"), "ArenaInt_Fallback_Stainless",
        base_color=(0.76, 0.79, 0.82, 1.0), metallic=0.92, roughness=0.25,
    )
    m_canopy_gl = _resolve_mat(
        mats, ("arena_int_canopy_glass", "gazprom_etfe_membrane"), "ArenaInt_Fallback_CanopyGl",
        base_color=(0.86, 0.90, 0.93, 1.0), roughness=0.28, transmission=0.52,
    )
    m_clear_gl = _resolve_mat(
        mats, ("arena_int_clear_glass", "gazprom_dugout_glass"), "ArenaInt_Fallback_ClearGl",
        base_color=(0.82, 0.90, 0.94, 1.0), roughness=0.04, transmission=0.88,
    )
    m_fanid_b = _resolve_mat(
        mats, ("arena_int_fanid_blue", "gazprom_sign_blue"), "ArenaInt_Fallback_FanIdBlue",
        base_color=(0.04, 0.24, 0.68, 1.0), roughness=0.26, coat=0.6,
    )
    m_xray = _resolve_mat(
        mats, ("arena_int_xray_body", "metal_dark"), "ArenaInt_Fallback_XrayBody",
        base_color=(0.11, 0.13, 0.16, 1.0), metallic=0.45, roughness=0.42,
    )
    m_det_grey = _resolve_mat(
        mats, ("arena_int_detector_grey", "concrete_light"), "ArenaInt_Fallback_DetGrey",
        base_color=(0.78, 0.80, 0.82, 1.0), roughness=0.36,
    )
    m_foyer_navy = _resolve_mat(
        mats, ("arena_int_foyer_navy",), "ArenaInt_Fallback_FoyerNavy",
        base_color=(0.07, 0.22, 0.42, 1.0), roughness=0.62,
    )
    m_foyer_tile = _resolve_mat(
        mats, ("arena_int_foyer_tile", "concrete_light"), "ArenaInt_Fallback_FoyerTile",
        base_color=(0.74, 0.73, 0.70, 1.0), roughness=0.24,
    )
    m_slate_tile = _resolve_mat(
        mats, ("arena_int_slate_tile", "granite_dark"), "ArenaInt_Fallback_SlateTile",
        base_color=(0.24, 0.26, 0.29, 1.0), roughness=0.22,
    )
    m_tactile_o = _resolve_mat(
        mats, ("arena_int_tactile_orange",), "ArenaInt_Fallback_TactileOrg",
        base_color=(0.80, 0.36, 0.04, 1.0), roughness=0.55,
    )
    m_subway_b = _resolve_mat(
        mats, ("arena_int_subway_cobalt",), "ArenaInt_Fallback_SubwayBlue",
        base_color=(0.03, 0.11, 0.38, 1.0), roughness=0.08, coat=0.92,
    )
    m_buffet_res = _resolve_mat(
        mats, ("arena_int_buffet_resin",), "ArenaInt_Fallback_BuffetResin",
        base_color=(0.04, 0.23, 0.58, 1.0), roughness=0.16, coat=0.75,
    )
    m_gril_w = _resolve_mat(
        mats, ("arena_int_grilyato_white", "concrete_light"), "ArenaInt_Fallback_GrilWhite",
        base_color=(0.82, 0.84, 0.87, 1.0), roughness=0.55,
    )
    m_gril_b = _resolve_mat(
        mats, ("arena_int_grilyato_black", "metal_dark"), "ArenaInt_Fallback_GrilBlack",
        base_color=(0.06, 0.07, 0.08, 1.0), roughness=0.65,
    )
    m_walnut = _resolve_mat(
        mats, ("arena_int_vip_walnut", "tree_bark"), "ArenaInt_Fallback_Walnut",
        base_color=(0.28, 0.18, 0.12, 1.0), roughness=0.34,
    )
    m_velvet = _resolve_mat(
        mats, ("arena_int_vip_velvet",), "ArenaInt_Fallback_Velvet",
        base_color=(0.025, 0.09, 0.34, 1.0), roughness=0.84,
    )
    m_carpet = _resolve_mat(
        mats, ("arena_int_vip_carpet",), "ArenaInt_Fallback_Carpet",
        base_color=(0.12, 0.26, 0.42, 1.0), roughness=0.88,
    )
    m_wall_grey = _resolve_mat(
        mats, ("arena_int_vip_wall_grey", "concrete_light"), "ArenaInt_Fallback_WallGrey",
        base_color=(0.56, 0.58, 0.61, 1.0), roughness=0.72,
    )
    m_tun_teal = _resolve_mat(
        mats, ("arena_int_tunnel_teal",), "ArenaInt_Fallback_TunTeal",
        base_color=(0.06, 0.36, 0.54, 1.0), metallic=0.15, roughness=0.46,
    )
    m_tun_floor = _resolve_mat(
        mats, ("arena_int_tunnel_floor", "concrete_light"), "ArenaInt_Fallback_TunFloor",
        base_color=(0.76, 0.77, 0.79, 1.0), roughness=0.30,
    )
    m_led_w = _resolve_mat(
        mats, ("arena_int_led_white", "gazprom_sign_white_glow"), "ArenaInt_Fallback_LedW",
        base_color=(0.96, 0.98, 1.0, 1.0), roughness=0.18,
        emission_color=(0.96, 0.98, 1.0), emission_strength=5.2,
    )
    m_led_blue = _resolve_mat(
        mats, ("arena_int_led_sign_blue", "gazprom_led_ribbon"), "ArenaInt_Fallback_LedBlue",
        base_color=(0.03, 0.38, 0.92, 1.0), roughness=0.22,
        emission_color=(0.04, 0.44, 0.98), emission_strength=2.8,
    )
    m_led_g = _resolve_mat(
        mats, ("arena_int_led_green",), "ArenaInt_Fallback_LedGreen",
        base_color=(0.08, 0.92, 0.25, 1.0), roughness=0.20,
        emission_color=(0.08, 0.92, 0.25), emission_strength=5.0,
    )
    m_led_r = _resolve_mat(
        mats, ("arena_int_led_red", "aviation_red"), "ArenaInt_Fallback_LedRed",
        base_color=(0.95, 0.10, 0.08, 1.0), roughness=0.20,
        emission_color=(0.95, 0.10, 0.08), emission_strength=5.0,
    )
    m_stone = _resolve_mat(
        mats, ("concrete_light", "promenade_granite"), "ArenaInt_Fallback_Stone",
        base_color=(0.68, 0.68, 0.66, 1.0), roughness=0.68,
    )
    m_foliage = _resolve_mat(
        mats, ("baltic_birch_foliage", "park_grass"), "ArenaInt_Fallback_Leaf",
        base_color=(0.12, 0.34, 0.10, 1.0), roughness=0.78,
    )

    MAT_LIST = [
        m_stainless, m_canopy_gl, m_clear_gl, m_fanid_b, m_xray, m_det_grey,
        m_foyer_navy, m_foyer_tile, m_slate_tile, m_tactile_o, m_subway_b, m_buffet_res,
        m_gril_w, m_gril_b, m_walnut, m_velvet, m_carpet, m_wall_grey,
        m_tun_teal, m_tun_floor, m_led_w, m_led_blue, m_led_g, m_led_r, m_stone, m_foliage,
    ]
    (
        M_STEEL, M_CANOPY, M_GLASS, M_FANID, M_XRAY, M_GREY,
        M_NAVY, M_FTILE, M_SLATE, M_ORANGE, M_SUBWAY, M_RESIN,
        M_GRILW, M_GRILB, M_WALNUT, M_VELVET, M_CARPET, M_WGREY,
        M_TEAL, M_TFLOOR, M_LEDW, M_LEDB, M_LEDG, M_LEDR, M_STONE, M_LEAF,
    ) = range(len(MAT_LIST))

    created_objs = []
    created_lights = []

    def _spawn_area_light(lname, pos_uvz, tgt_uvz, size_x, size_y, color, energy, spread_deg=115.0):
        old = bpy.data.objects.get(lname)
        if old is not None:
            od = old.data
            bpy.data.objects.remove(old, do_unlink=True)
            if od and od.users == 0:
                bpy.data.lights.remove(od)
        ld = bpy.data.lights.new(name=f"Data_{lname}", type="AREA")
        ld.shape = "RECTANGLE"
        ld.size = size_x
        ld.size_y = size_y
        ld.color = color
        ld.energy = energy
        if hasattr(ld, "spread"):
            ld.spread = math.radians(spread_deg)
        lo = bpy.data.objects.new(lname, ld)
        col.objects.link(lo)
        p = Vector(tw(*pos_uvz))
        t = Vector(tw(*tgt_uvz))
        lo.location = p
        lo.rotation_euler = (t - p).to_track_quat("-Z", "Y").to_euler()
        lo["stage"] = 1
        created_lights.append(lo)
        return lo

    # ==========================================================================
    # ZONE 1 — GATE 4 SECURITY PERIMETER, CABLE-STAYED CANOPY, 6 GOTSCHLICH
    #          ROTOR TURNSTILES & GLAZED X-RAY SCREENING HALL (ref_int_01..04)
    # Local footprint: u in [+190.5 .. +205.5], v in [-53.5 .. -23.5], Z_floor=1.05m
    # ==========================================================================
    bm1 = bmesh.new()
    w_ctr1 = tw(198.0, -38.5, 0.0)
    z0_g4 = _ground_z(w_ctr1[0], w_ctr1[1])
    zf_g4 = z0_g4 + 0.30  # Raised stepped granite plinth top (~1.05m)

    # 1a) Two-step granite entrance plinth (cleanly above Kirov Square granite at Z=0.74m)
    _add_box(bm1, tw(198.0, -38.5, z0_g4 + 0.08), (15.4, 30.8, 0.22), yaw=yaw_e, mat_index=M_STONE)
    _add_box(bm1, tw(197.8, -38.5, z0_g4 + 0.22), (14.4, 29.8, 0.18), yaw=yaw_e, mat_index=M_SLATE)

    # 1b) Cable-Stayed Translucent Glass Canopy (30m x 13.8m, H=4.65m above plinth, ref_int_01/02)
    z_can = zf_g4 + 4.55
    u_c0, u_c1 = 191.0, 204.8
    v_c0, v_c1 = -53.5, -23.5
    # Perimeter fascia beams & 12x6 waffle steel skylight ceiling grid
    _add_box(bm1, tw(u_c0, -38.5, z_can), (0.28, 30.2, 0.32), yaw=yaw_e, mat_index=M_GREY)
    _add_box(bm1, tw(u_c1, -38.5, z_can), (0.28, 30.2, 0.32), yaw=yaw_e, mat_index=M_GREY)
    _add_box(bm1, tw(197.9, v_c0, z_can), (14.0, 0.28, 0.32), yaw=yaw_e, mat_index=M_GREY)
    _add_box(bm1, tw(197.9, v_c1, z_can), (14.0, 0.28, 0.32), yaw=yaw_e, mat_index=M_GREY)
    for ui in range(1, 6):
        u_b = u_c0 + (u_c1 - u_c0) * (ui / 6.0)
        _add_box(bm1, tw(u_b, -38.5, z_can), (0.14, 30.0, 0.22), yaw=yaw_e, mat_index=M_GREY)
    for vi in range(1, 12):
        v_b = v_c0 + (v_c1 - v_c0) * (vi / 12.0)
        _add_box(bm1, tw(197.9, v_b, z_can), (13.8, 0.14, 0.22), yaw=yaw_e, mat_index=M_GREY)
    # Frosted translucent laminated glass canopy roof skin + 12 linear 5000K LED battens underneath
    _add_quad(
        bm1,
        tw(u_c0, v_c0, z_can + 0.14), tw(u_c1, v_c0, z_can + 0.14),
        tw(u_c1, v_c1, z_can + 0.14), tw(u_c0, v_c1, z_can + 0.14),
        mat_index=M_CANOPY,
    )
    for vi in range(6):
        v_l = -51.0 + vi * 5.0
        _add_box(bm1, tw(199.6, v_l, z_can - 0.15), (0.18, 2.8, 0.08), yaw=yaw_e, mat_index=M_LEDW)
        _add_box(bm1, tw(194.4, v_l, z_can - 0.15), (0.18, 2.8, 0.08), yaw=yaw_e, mat_index=M_LEDW)

    # 6 Tall White Tubular Steel Mast Columns (Ø0.42m) + Top Cable Saddles + Diagonal Tension Rods (ref_int_01)
    u_mast = 200.2
    for mi in range(6):
        vm = -51.2 + mi * 5.08
        _add_strut(bm1, tw(u_mast, vm, zf_g4), tw(u_mast, vm, z_can + 2.25),
                   radius=0.21, r_top=0.20, segments=14, mat_index=M_GREY, smooth=True)
        # Base flange plate & top machined cable saddle cap
        _add_box(bm1, tw(u_mast, vm, zf_g4 + 0.04), (0.64, 0.64, 0.08), yaw=yaw_e, mat_index=M_STEEL)
        _add_box(bm1, tw(u_mast, vm, z_can + 2.25), (0.72, 0.34, 0.36), yaw=yaw_e, mat_index=M_GREY)
        # 4 diagonal stainless tension stay rods fanning fore/aft from mast saddle to canopy beams
        for u_anc in (u_c1 - 0.35, u_c0 + 0.45):
            for dv_a in (-1.3, 1.3):
                _add_strut(bm1, tw(u_mast, vm, z_can + 2.18), tw(u_anc, vm + dv_a, z_can + 0.18),
                           radius=0.025, segments=5, mat_index=M_STEEL, smooth=True)
        if mi < 5:
            _add_strut(bm1, tw(u_mast, vm, z_can + 2.18), tw(u_mast, vm + 5.08, z_can + 2.18),
                       radius=0.022, segments=5, mat_index=M_STEEL)

    # Overhead Backlit Cobalt-Blue Gate 4 Fascia Sign facing East approach (+u, ref_03)
    _add_box(bm1, tw(u_c1 + 0.14, -38.5, z_can + 0.38), (0.28, 11.5, 0.82), yaw=yaw_e, mat_index=M_FANID)
    _add_3d_text(
        bm1, "GATE 4  ДОСМОТР",
        lambda x_a, y_u: tw(u_c1 + 0.32, -38.5 + x_a, z_can + 0.14 + y_u),
        char_h=0.46, stroke_r=0.036, mat_index=M_LEDW,
    )

    # 1c) Row of 6 Full-Height Gotschlich Stainless Rotor Turnstiles + Cobalt Fan-ID Pillars + Queue Chutes
    u_turn = 198.4
    for ti in range(6):
        vt = -49.5 + ti * 4.4
        # Central vertical stainless rotor column (H=2.25m)
        _add_strut(bm1, tw(u_turn, vt, zf_g4), tw(u_turn, vt, zf_g4 + 2.24),
                   radius=0.075, segments=10, mat_index=M_STEEL, smooth=True)
        # 3 rotor wings x 10 horizontal stainless steel bars (ref_int_02 signature!)
        for w_ang_deg in (0.0, 120.0, 240.0):
            wa = math.radians(w_ang_deg)
            for bi in range(10):
                zb = zf_g4 + 0.24 + bi * 0.195
                _add_strut(bm1, tw(u_turn, vt, zb),
                           tw(u_turn + 0.68 * math.cos(wa), vt + 0.68 * math.sin(wa), zb),
                           radius=0.022, segments=5, mat_index=M_STEEL, smooth=True)
        # Outer stainless curved privacy cage (9 vertical bars on North side) & solid stainless cheek box (South side)
        for ci in range(9):
            ca_t = math.radians(-10.0 + ci * 22.5)
            _add_strut(bm1, tw(u_turn + 0.78 * math.cos(ca_t), vt + 0.78 * math.sin(ca_t), zf_g4),
                       tw(u_turn + 0.78 * math.cos(ca_t), vt + 0.78 * math.sin(ca_t), zf_g4 + 2.24),
                       radius=0.024, segments=5, mat_index=M_STEEL)
        _add_box(bm1, tw(u_turn, vt - 0.88, zf_g4 + 1.12), (1.42, 0.34, 2.24), yaw=yaw_e, mat_index=M_STEEL)
        # Flat stainless canopy headbox w/ glowing green pass-arrow & red stop status LEDs
        _add_box(bm1, tw(u_turn, vt - 0.10, zf_g4 + 2.34), (1.58, 1.88, 0.22), yaw=yaw_e, mat_index=M_STEEL)
        _add_box(bm1, tw(u_turn + 0.80, vt + 0.15, zf_g4 + 2.34), (0.05, 0.22, 0.14), yaw=yaw_e, mat_index=M_LEDG)
        _add_box(bm1, tw(u_turn + 0.80, vt - 0.35, zf_g4 + 2.34), (0.05, 0.16, 0.12), yaw=yaw_e, mat_index=M_LEDR)
        # Cobalt-blue Fan-ID / QR Scanner Pillar beside each turnstile entrance (ref_03!)
        _add_box(bm1, tw(u_turn + 1.15, vt - 0.72, zf_g4 + 0.68), (0.36, 0.38, 1.36), yaw=yaw_e, mat_index=M_FANID)
        _add_box(bm1, tw(u_turn + 1.34, vt - 0.72, zf_g4 + 1.12), (0.04, 0.26, 0.26), yaw=yaw_e, mat_index=M_LEDB)
        _add_box(bm1, tw(u_turn + 1.34, vt - 0.72, zf_g4 + 1.30), (0.04, 0.28, 0.06), yaw=yaw_e, mat_index=M_LEDG)

    # Galvanized Tubular Queue-Chute Divider Fences (H=1.10m, ref_int_02/03 signature!)
    for qi in range(7):
        vq = -51.7 + qi * 4.4
        for qx in (200.6, 202.2, 203.8):
            _add_strut(bm1, tw(qx, vq, zf_g4), tw(qx, vq, zf_g4 + 1.12),
                       radius=0.032, segments=6, mat_index=M_STEEL, smooth=True)
            _add_box(bm1, tw(qx, vq, zf_g4 + 0.02), (0.16, 0.16, 0.04), yaw=yaw_e, mat_index=M_STEEL)
        _add_strut(bm1, tw(200.6, vq, zf_g4 + 1.10), tw(203.8, vq, zf_g4 + 1.10), radius=0.034, segments=6, mat_index=M_STEEL)
        _add_strut(bm1, tw(200.6, vq, zf_g4 + 0.74), tw(203.8, vq, zf_g4 + 0.74), radius=0.028, segments=6, mat_index=M_STEEL)

    # 1d) Glazed Security Screening Hall (КПП / Пост досмотра, u=191.2..197.4, v=-52.5..-24.5, H=3.35m, ref_int_01/04)
    u_s0, u_s1 = 191.2, 197.4
    v_s0, v_s1 = -52.5, -24.5
    z_sc = zf_g4 + 3.35
    # Crisp interior light-grey tile floor & flat acoustic ceiling slab
    _add_box(bm1, tw(194.3, -38.5, zf_g4 + 0.02), (6.2, 28.0, 0.05), yaw=yaw_e, mat_index=M_TFLOOR)
    _add_box(bm1, tw(194.3, -38.5, z_sc + 0.08), (6.4, 28.4, 0.18), yaw=yaw_e, mat_index=M_GRILW)
    # Full-height clear glass walls w/ satin silver aluminum mullions & double entry doors (East & West sides)
    for us_w in (u_s0, u_s1):
        _add_box(bm1, tw(us_w, -38.5, zf_g4 + 0.12), (0.14, 28.2, 0.24), yaw=yaw_e, mat_index=M_GREY)
        _add_box(bm1, tw(us_w, -38.5, z_sc - 0.10), (0.16, 28.2, 0.22), yaw=yaw_e, mat_index=M_GREY)
        _add_box(bm1, tw(us_w, -38.5, zf_g4 + 2.28), (0.12, 28.2, 0.10), yaw=yaw_e, mat_index=M_GREY)
        for bi in range(15):
            vb = v_s0 + 28.0 * (bi / 14.0)
            _add_box(bm1, tw(us_w, vb, zf_g4 + 1.68), (0.14, 0.12, 3.35), yaw=yaw_e, mat_index=M_GREY)
            if bi < 14:
                vm_b = v_s0 + 28.0 * ((bi + 0.5) / 14.0)
                # Leave 3 clean open entry/exit doorway bays for direct camera & visitor flow!
                if bi not in (3, 7, 10):
                    _add_quad(
                        bm1,
                        tw(us_w, vb + 0.08, zf_g4 + 0.24), tw(us_w, vb + 1.92, zf_g4 + 0.24),
                        tw(us_w, vb + 1.92, z_sc - 0.20), tw(us_w, vb + 0.08, z_sc - 0.20),
                        mat_index=M_GLASS,
                    )
                else:
                    # Upper transom glass above open entry door
                    _add_quad(
                        bm1,
                        tw(us_w, vb + 0.08, zf_g4 + 2.34), tw(us_w, vb + 1.92, zf_g4 + 2.34),
                        tw(us_w, vb + 1.92, z_sc - 0.20), tw(us_w, vb + 0.08, z_sc - 0.20),
                        mat_index=M_GLASS,
                    )
    # North & South end clear glass walls
    for vs_w in (v_s0, v_s1):
        _add_box(bm1, tw(194.3, vs_w, z_sc - 0.10), (6.4, 0.16, 0.22), yaw=yaw_e, mat_index=M_GREY)
        for ui in range(4):
            ub = u_s0 + 6.2 * (ui / 3.0)
            _add_box(bm1, tw(ub, vs_w, zf_g4 + 1.68), (0.12, 0.14, 3.35), yaw=yaw_e, mat_index=M_GREY)
        _add_quad(
            bm1,
            tw(u_s0 + 0.1, vs_w, zf_g4 + 0.20), tw(u_s1 - 0.1, vs_w, zf_g4 + 0.20),
            tw(u_s1 - 0.1, vs_w, z_sc - 0.20), tw(u_s0 + 0.1, vs_w, z_sc - 0.20),
            mat_index=M_GLASS,
        )

    # 1e) Screening Hall Interior Equipment (ref_int_04!):
    #     4 Arched Walk-Through Metal Detectors + 2 Industrial X-Ray Introscopes + Roller Tables + Trays + Operator Desk + Tensabarriers
    det_vs = (-47.2, -41.6, -35.4, -29.8)
    for vd in det_vs:
        # Left & right satin light-grey detector side panels (2.22m H x 0.58m D)
        for dv_p in (-0.44, 0.44):
            _add_box(bm1, tw(194.5, vd + dv_p, zf_g4 + 1.11), (0.58, 0.10, 2.22), yaw=yaw_e, mat_index=M_GREY)
            # Side green/red LED zone indicator strip
            _add_box(bm1, tw(194.81, vd + dv_p, zf_g4 + 1.45), (0.03, 0.04, 1.10), yaw=yaw_e, mat_index=M_LEDG)
        # Top control bridge w/ green READY indicator
        _add_box(bm1, tw(194.5, vd, zf_g4 + 2.16), (0.60, 0.98, 0.22), yaw=yaw_e, mat_index=M_GREY)
        _add_box(bm1, tw(194.81, vd, zf_g4 + 2.16), (0.04, 0.34, 0.09), yaw=yaw_e, mat_index=M_LEDG)

    # 2 Industrial X-Ray Luggage Introscopes w/ Stainless Roller Conveyor Tables, Leaded Curtains, Trays & Operator Desks
    for vx in (-44.4, -32.6):
        # Chamfered dark-charcoal main X-ray tunnel body (1.45m long along u, 0.96m wide, 1.32m tall)
        _add_box(bm1, tw(194.4, vx, zf_g4 + 0.68), (1.45, 0.96, 1.24), yaw=yaw_e, mat_index=M_XRAY)
        _add_box(bm1, tw(194.4, vx, zf_g4 + 1.32), (1.18, 0.86, 0.14), yaw=yaw_e, mat_index=M_XRAY)
        # Stainless steel tunnel shroud trim + red E-stop button + warning plate
        _add_box(bm1, tw(194.4, vx, zf_g4 + 0.92), (1.52, 0.78, 0.62), yaw=yaw_e, mat_index=M_STEEL)
        _add_box(bm1, tw(194.95, vx - 0.49, zf_g4 + 1.12), (0.09, 0.04, 0.09), yaw=yaw_e, mat_index=M_LEDR)
        # Dark tunnel throat + hanging leaded rubber strip curtains at both mouths
        for du_m in (-0.78, 0.78):
            _add_box(bm1, tw(194.4 + du_m, vx, zf_g4 + 0.92), (0.08, 0.66, 0.56), yaw=yaw_e, mat_index=M_GRILB)
        # Stainless entry (+u) & exit (-u) roller conveyor tables (1.35m each w/ 9 individual rollers!)
        for sg_r in (-1.0, 1.0):
            u_tbl = 194.4 + sg_r * 1.42
            # Conveyor frame rails & 4 adjustable steel legs
            for dy_r in (-0.36, 0.36):
                _add_box(bm1, tw(u_tbl, vx + dy_r, zf_g4 + 0.66), (1.36, 0.06, 0.08), yaw=yaw_e, mat_index=M_XRAY)
                for dx_l in (-0.56, 0.56):
                    _add_strut(bm1, tw(u_tbl + dx_l, vx + dy_r, zf_g4), tw(u_tbl + dx_l, vx + dy_r, zf_g4 + 0.66),
                               radius=0.025, segments=5, mat_index=M_XRAY)
            for ri_r in range(9):
                ur = u_tbl - 0.56 + ri_r * 0.14
                _add_strut(bm1, tw(ur, vx - 0.34, zf_g4 + 0.68), tw(ur, vx + 0.34, zf_g4 + 0.68),
                           radius=0.024, segments=6, mat_index=M_STEEL, smooth=True)
        # Plastic screening trays on conveyor + stacked beside entry
        _add_box(bm1, tw(195.85, vx, zf_g4 + 0.75), (0.56, 0.42, 0.11), yaw=yaw_e, mat_index=M_FANID)
        _add_box(bm1, tw(193.05, vx, zf_g4 + 0.75), (0.56, 0.42, 0.11), yaw=yaw_e, mat_index=M_GREY)
        for st_t in range(4):
            _add_box(bm1, tw(196.1, vx + 0.85, zf_g4 + 0.76 + st_t * 0.07), (0.52, 0.38, 0.06), yaw=yaw_e, mat_index=M_FANID)
        # Security operator console desk + dual glowing X-ray monitors beside each introscope
        _add_box(bm1, tw(193.6, vx - 1.15, zf_g4 + 0.42), (1.35, 0.65, 0.84), yaw=yaw_e, mat_index=M_GREY)
        for dm in (-0.30, 0.30):
            _add_box(bm1, tw(193.6 + dm, vx - 1.18, zf_g4 + 1.12), (0.52, 0.05, 0.34), yaw=yaw_e, mat_index=M_XRAY)
            _add_box(bm1, tw(193.6 + dm, vx - 1.15, zf_g4 + 1.12), (0.48, 0.03, 0.30), yaw=yaw_e, mat_index=M_LEDB)
            _add_strut(bm1, tw(193.6 + dm, vx - 1.18, zf_g4 + 0.84), tw(193.6 + dm, vx - 1.18, zf_g4 + 0.98),
                       radius=0.025, segments=5, mat_index=M_XRAY)
        # Stainless bag-check inspection table
        _add_box(bm1, tw(192.6, vx + 1.15, zf_g4 + 0.82), (1.40, 0.72, 0.06), yaw=yaw_e, mat_index=M_STEEL)
        for dx_t in (-0.62, 0.62):
            for dy_t in (-0.30, 0.30):
                _add_strut(bm1, tw(192.6 + dx_t, vx + 1.15 + dy_t, zf_g4),
                           tw(192.6 + dx_t, vx + 1.15 + dy_t, zf_g4 + 0.82),
                           radius=0.025, segments=5, mat_index=M_STEEL)

    # 8 Chrome Tensabarrier Queue Stanchions w/ Stretched Cobalt-Blue Retractable Belts (ref_int_04!)
    tb_pts = [
        (196.2, -50.2), (196.2, -48.2), (196.2, -46.2), (196.2, -40.2),
        (196.2, -38.2), (196.2, -36.2), (196.2, -28.6), (196.2, -26.6),
    ]
    for ti_b, (tu_b, tv_b) in enumerate(tb_pts):
        _add_strut(bm1, tw(tu_b, tv_b, zf_g4), tw(tu_b, tv_b, zf_g4 + 0.03),
                   radius=0.16, r_top=0.15, segments=12, mat_index=M_STEEL, smooth=True)
        _add_strut(bm1, tw(tu_b, tv_b, zf_g4 + 0.03), tw(tu_b, tv_b, zf_g4 + 0.94),
                   radius=0.032, segments=8, mat_index=M_STEEL, smooth=True)
        if ti_b in (0, 1, 3, 4, 6):
            nu_b, nv_b = tb_pts[ti_b + 1]
            _add_box(bm1, tw(0.5 * (tu_b + nu_b), 0.5 * (tv_b + nv_b), zf_g4 + 0.86),
                     (0.02, abs(nv_b - tv_b), 0.075), yaw=yaw_e, mat_index=M_FANID)

    # 4 Overhead 5000K Linear Ceiling LED Fixtures inside Screening Hall
    for vl_g in (-48.5, -42.0, -35.0, -28.5):
        _add_box(bm1, tw(194.3, vl_g, z_sc - 0.03), (0.32, 3.6, 0.06), yaw=yaw_e, mat_index=M_LEDW)
        _spawn_area_light(
            f"SPB_Gazprom_Int_Light_Gate4_{int(abs(vl_g))}",
            (194.3, vl_g, z_sc - 0.14), (194.3, vl_g, zf_g4),
            size_x=0.45, size_y=3.4, color=(0.94, 0.97, 1.0), energy=130.0,
        )

    obj_z1 = _finalize_bmesh_obj(
        bm1, "Mesh_SPB_Gazprom_Int_Gate4_Security", "SPB_Gazprom_Int_Gate4_Security",
        col, MAT_LIST, stage=1,
    )
    created_objs.append(obj_z1)

    # ==========================================================================
    # ZONE 2a — 2ND-FLOOR MAIN CONCOURSE FOYER & SILVER CLUB FOOD-COURT BUFFET
    # Local footprint: u in [+80.0 .. +100.5], v in [-21.0 .. +20.0], Z_floor=14.05m
    # Strictly inside hollow under-stand drum (max R = 102.7m < 105.5m) — ZERO poke-through!
    # ==========================================================================
    bm2a = bmesh.new()
    zf_2f = 14.05
    zc_foy = zf_2f + 4.80  # 18.85m
    zc_buf = zf_2f + 4.35  # 18.40m

    # --- 2a-1) Main Entry Concourse Foyer (u=80..100.5, v=-2.0..+20.0, ref_int_05) ---
    # Alternating striped cream/charcoal 600x600mm satin porcelain floor (arena_int_foyer_tile)
    _add_box(bm2a, tw(90.25, 9.0, zf_2f - 0.12), (20.8, 22.4, 0.24), yaw=yaw_e, mat_index=M_FTILE)

    # Outer enclosing navy perimeter walls (West u=80.0, North v=+20.0, East rear portal u=100.4)
    _add_box(bm2a, tw(80.0, 9.0, zf_2f + 2.55), (0.35, 22.4, 5.10), yaw=yaw_e, mat_index=M_NAVY)
    _add_box(bm2a, tw(90.25, 20.0, zf_2f + 2.55), (20.8, 0.35, 5.10), yaw=yaw_e, mat_index=M_NAVY)
    # Divider wall between Main Foyer & Silver Club Buffet with wide 12m open connecting portal!
    _add_box(bm2a, tw(82.5, -2.0, zf_2f + 2.55), (5.0, 0.38, 5.10), yaw=yaw_e, mat_index=M_NAVY)
    _add_box(bm2a, tw(98.0, -2.0, zf_2f + 2.55), (5.0, 0.38, 5.10), yaw=yaw_e, mat_index=M_NAVY)
    _add_box(bm2a, tw(90.25, -2.0, zc_buf + 0.30), (11.0, 0.38, 0.85), yaw=yaw_e, mat_index=M_NAVY)

    # Rear East Portal Wall (u=100.3) w/ 3D White "САНКТ-ПЕТЕРБУРГ  ST. PETERSBURG" + 4 Glazed Double Doors (ref_int_05!)
    _add_box(bm2a, tw(100.35, 9.0, zf_2f + 3.85), (0.32, 22.0, 2.30), yaw=yaw_e, mat_index=M_NAVY)
    for pi_d in range(5):
        vd = 1.0 + pi_d * 4.0
        _add_box(bm2a, tw(100.35, vd, zf_2f + 1.38), (0.34, 0.72, 2.76), yaw=yaw_e, mat_index=M_NAVY)
        if pi_d < 4:
            vm_d = vd + 2.0
            # Stainless-framed clear glazed double entry doors
            _add_box(bm2a, tw(100.30, vm_d, zf_2f + 2.68), (0.14, 3.28, 0.14), yaw=yaw_e, mat_index=M_STEEL)
            _add_box(bm2a, tw(100.30, vm_d, zf_2f + 1.34), (0.12, 0.08, 2.68), yaw=yaw_e, mat_index=M_STEEL)
            _add_quad(
                bm2a,
                tw(100.30, vm_d - 1.56, zf_2f + 0.08), tw(100.30, vm_d + 1.56, zf_2f + 0.08),
                tw(100.30, vm_d + 1.56, zf_2f + 2.60), tw(100.30, vm_d - 1.56, zf_2f + 2.60),
                mat_index=M_GLASS,
            )
    # 3D extruded crisp white signage directly above the entry doors (facing -u into Foyer!)
    _add_3d_text(
        bm2a, "САНКТ-ПЕТЕРБУРГ",
        lambda x_a, y_u: tw(100.12, 13.4 - x_a, zf_2f + 3.22 + y_u),
        char_h=0.52, stroke_r=0.040, mat_index=M_LEDW,
    )
    _add_3d_text(
        bm2a, "ST. PETERSBURG",
        lambda x_a, y_u: tw(100.12, 4.6 - x_a, zf_2f + 3.22 + y_u),
        char_h=0.52, stroke_r=0.040, mat_index=M_LEDW,
    )
    # City Coat-of-Arms red/white/blue backlit badge centered between the Russian & English titles (ref_int_05)
    _add_box(bm2a, tw(100.14, 9.0, zf_2f + 3.48), (0.08, 0.88, 1.05), yaw=yaw_e, mat_index=M_LEDR)
    _add_box(bm2a, tw(100.10, 9.0, zf_2f + 3.48), (0.05, 0.54, 0.68), yaw=yaw_e, mat_index=M_LEDW)

    # 6 Bold Zenit-Navy Structural Piers flanking the Main Foyer + Framed Tall Vertical Light-Panels (ref_int_05!)
    for u_p in (85.5, 92.5, 97.8):
        for v_p, sg_v in ((17.4, -1.0), (0.6, 1.0)):
            _add_box(bm2a, tw(u_p, v_p, zf_2f + 2.40), (2.4, 2.4, 4.80), yaw=yaw_e, mat_index=M_NAVY)
            if u_p < 95.0:
                # Tall backlit framed poster/light-panel on inner pier face (ref_int_05)
                _add_box(bm2a, tw(u_p, v_p + sg_v * 1.24, zf_2f + 2.35), (1.85, 0.08, 3.30), yaw=yaw_e, mat_index=M_XRAY)
                _add_box(bm2a, tw(u_p, v_p + sg_v * 1.28, zf_2f + 2.35), (1.68, 0.04, 3.12), yaw=yaw_e, mat_index=M_LEDB)

    # 3D Gridded White Grilyato Lattice Ceiling (Z=18.85m) + Dark Plenum + 18 Glowing 600x600mm Square LED Panels!
    _add_box(bm2a, tw(90.25, 9.0, zc_foy + 0.35), (20.8, 22.4, 0.16), yaw=yaw_e, mat_index=M_GRILB)
    for gi_u in range(21):
        ug = 80.2 + gi_u * 1.0
        _add_box(bm2a, tw(ug, 9.0, zc_foy), (0.05, 22.0, 0.14), yaw=yaw_e, mat_index=M_GRILW)
    for gi_v in range(23):
        vg = -2.0 + gi_v * 1.0
        _add_box(bm2a, tw(90.25, vg, zc_foy), (20.2, 0.05, 0.14), yaw=yaw_e, mat_index=M_GRILW)
    for lu_i in (83.5, 88.5, 93.5, 97.5):
        for lv_i in (3.0, 9.0, 15.0):
            _add_box(bm2a, tw(lu_i, lv_i, zc_foy - 0.04), (0.72, 0.72, 0.06), yaw=yaw_e, mat_index=M_LEDW)
    for idx_fl, (lu_f, lv_f) in enumerate(((85.5, 6.0), (85.5, 12.0), (91.5, 6.0), (91.5, 12.0), (96.5, 9.0))):
        _spawn_area_light(
            f"SPB_Gazprom_Int_Light_Foyer_{idx_fl + 1:02d}",
            (lu_f, lv_f, zc_foy - 0.18), (lu_f, lv_f, zf_2f),
            size_x=1.6, size_y=1.6, color=(0.95, 0.97, 1.0), energy=220.0,
        )

    # --- 2a-2) Adjoining Silver Club Food-Court / Buffet Hall (u=80..100.5, v=-21.0..-2.0, ref_int_08!) ---
    # Glossy Zenit-Blue Epoxy Resin Floor w/ crisp curved/linear white floor branding stripes
    _add_box(bm2a, tw(90.25, -11.5, zf_2f - 0.12), (20.8, 19.2, 0.24), yaw=yaw_e, mat_index=M_RESIN)
    _add_box(bm2a, tw(90.25, -10.8, zf_2f + 0.005), (16.0, 0.36, 0.008), yaw=yaw_e, mat_index=M_GREY)
    _add_box(bm2a, tw(90.25, -11.6, zf_2f + 0.005), (16.0, 0.18, 0.008), yaw=yaw_e, mat_index=M_ORANGE)

    # Enclosing walls: Glossy Deep-Cobalt Vertical Ceramic Subway-Tile Backsplash Wall along South (v=-20.6) + West/East
    _add_box(bm2a, tw(90.25, -20.8, zf_2f + 2.25), (20.8, 0.36, 4.55), yaw=yaw_e, mat_index=M_SUBWAY)
    _add_box(bm2a, tw(80.0, -11.5, zf_2f + 2.25), (0.35, 19.2, 4.55), yaw=yaw_e, mat_index=M_WGREY)
    _add_box(bm2a, tw(100.35, -11.5, zf_2f + 2.25), (0.35, 19.2, 4.55), yaw=yaw_e, mat_index=M_SUBWAY)
    # Grey concrete architectural pilasters along the cobalt subway-tile wall (ref_int_08)
    for u_bp in (84.0, 90.0, 96.0):
        _add_box(bm2a, tw(u_bp, -20.35, zf_2f + 2.20), (0.85, 0.65, 4.40), yaw=yaw_e, mat_index=M_WGREY)

    # 13m Brushed-Stainless Buffet Serving Counter w/ White Solid-Surface Top, Raised Shelf & Foot Rail (ref_int_08!)
    u_bc_mid = 90.5
    v_bc = -16.8
    _add_box(bm2a, tw(u_bc_mid, v_bc, zf_2f + 0.45), (13.4, 0.92, 0.90), yaw=yaw_e, mat_index=M_STEEL)
    _add_box(bm2a, tw(u_bc_mid, v_bc, zf_2f + 0.93), (13.6, 1.04, 0.06), yaw=yaw_e, mat_index=M_GREY)
    _add_box(bm2a, tw(u_bc_mid + 1.8, v_bc - 0.15, zf_2f + 1.12), (4.6, 0.48, 0.34), yaw=yaw_e, mat_index=M_STEEL)
    # Full-length stainless tubular foot rail along customer side (+v)
    _add_strut(bm2a, tw(u_bc_mid - 6.6, v_bc + 0.62, zf_2f + 0.14), tw(u_bc_mid + 6.6, v_bc + 0.62, zf_2f + 0.14),
               radius=0.025, segments=6, mat_index=M_STEEL, smooth=True)
    # 4 Brushed-Stainless Chafing Warmers w/ Food Trays, Plate Stacks & Decorative Foliage Vases (ref_int_08)
    for u_ch in (85.2, 87.0, 94.0, 95.8):
        _add_box(bm2a, tw(u_ch, v_bc, zf_2f + 1.16), (0.68, 0.46, 0.16), yaw=yaw_e, mat_index=M_STEEL)
        _add_box(bm2a, tw(u_ch, v_bc, zf_2f + 1.24), (0.58, 0.38, 0.04), yaw=yaw_e, mat_index=M_ORANGE)
        for dx_c in (-0.30, 0.30):
            for dy_c in (-0.18, 0.18):
                _add_strut(bm2a, tw(u_ch + dx_c, v_bc + dy_c, zf_2f + 0.96), tw(u_ch + dx_c, v_bc + dy_c, zf_2f + 1.16),
                           radius=0.018, segments=5, mat_index=M_STEEL)
    # Stacked porcelain dinner plates + wooden carving boards + tall sage vases w/ multi-stem eucalyptus sprigs
    for u_pl in (84.2, 89.2, 92.6):
        _add_strut(bm2a, tw(u_pl, v_bc + 0.12, zf_2f + 0.96), tw(u_pl, v_bc + 0.12, zf_2f + 1.24),
                   radius=0.14, r_top=0.14, segments=14, mat_index=M_GREY, smooth=True)
    for u_vs in (88.2, 93.2):
        _add_strut(bm2a, tw(u_vs, v_bc, zf_2f + 0.96), tw(u_vs, v_bc, zf_2f + 1.44),
                   radius=0.075, r_top=0.055, segments=12, mat_index=M_WGREY, smooth=True)
        for st_a in range(6):
            aa_s = math.radians(st_a * 60.0 + 18.0)
            p_tip = tw(u_vs + 0.22 * math.cos(aa_s), v_bc + 0.22 * math.sin(aa_s), zf_2f + 1.88 + 0.08 * (st_a % 2))
            _add_strut(bm2a, tw(u_vs, v_bc, zf_2f + 1.42), p_tip, radius=0.008, segments=4, mat_index=M_LEAF)
            for frac_lf in (0.55, 0.80, 1.0):
                p_lf = tw(u_vs + 0.22 * frac_lf * math.cos(aa_s), v_bc + 0.22 * frac_lf * math.sin(aa_s), zf_2f + 1.42 + 0.48 * frac_lf)
                _add_box(bm2a, p_lf, (0.09, 0.05, 0.02), yaw=yaw_e + aa_s, pitch=0.35, mat_index=M_LEAF)

    # Commercial Stainless Double-Door Refrigerator & Rear Prep Station against Cobalt Subway-Tile Wall (ref_int_08)
    _add_box(bm2a, tw(85.8, -19.65, zf_2f + 1.05), (1.38, 0.86, 2.10), yaw=yaw_e, mat_index=M_STEEL)
    _add_box(bm2a, tw(85.8, -19.20, zf_2f + 1.95), (1.32, 0.05, 0.20), yaw=yaw_e, mat_index=M_XRAY)
    _add_box(bm2a, tw(85.8, -19.18, zf_2f + 1.95), (0.28, 0.03, 0.08), yaw=yaw_e, mat_index=M_LEDR)
    _add_box(bm2a, tw(88.6, -19.65, zf_2f + 0.48), (2.4, 0.78, 0.96), yaw=yaw_e, mat_index=M_XRAY)
    _add_box(bm2a, tw(93.8, -19.65, zf_2f + 0.48), (3.4, 0.78, 0.96), yaw=yaw_e, mat_index=M_STEEL)

    # Dark Ceiling w/ 3500K Track Spot Canisters & 4 Glowing White Circular LED Halo Rings (ref_int_08)
    _add_box(bm2a, tw(90.25, -11.5, zc_buf + 0.12), (20.8, 19.2, 0.22), yaw=yaw_e, mat_index=M_GRILB)
    _add_box(bm2a, tw(90.5, -16.6, zc_buf - 0.18), (14.0, 0.12, 0.08), yaw=yaw_e, mat_index=M_XRAY)
    for ti_s in range(10):
        u_sp = 84.2 + ti_s * 1.4
        _add_strut(bm2a, tw(u_sp, -16.6, zc_buf - 0.18), tw(u_sp, -16.8, zc_buf - 0.42),
                   radius=0.06, r_top=0.05, segments=8, mat_index=M_XRAY, smooth=True)
        _add_strut(bm2a, tw(u_sp, -16.8, zc_buf - 0.41), tw(u_sp, -16.8, zc_buf - 0.44),
                   radius=0.05, segments=8, mat_index=M_LEDW)
    # 4 Glowing Circular White LED Halo Rings (Ø1.6m) over the Bistro High-Top Dining Zone
    for u_hr in (84.5, 88.5, 92.5, 96.5):
        for seg_h in range(18):
            a0 = 2.0 * math.pi * seg_h / 18.0
            a1 = 2.0 * math.pi * ((seg_h + 1) % 18) / 18.0
            _add_strut(bm2a, tw(u_hr + 0.80 * math.cos(a0), -9.2 + 0.80 * math.sin(a0), zc_buf - 0.25),
                       tw(u_hr + 0.80 * math.cos(a1), -9.2 + 0.80 * math.sin(a1), zc_buf - 0.25),
                       radius=0.036, segments=5, mat_index=M_LEDW)

    # 6 White Bistro High-Top Tables + 18 Modern Bar Stools
    for t_idx, (tu_b, tv_b) in enumerate((
        (84.5, -8.5), (88.5, -8.5), (92.5, -8.5),
        (96.5, -8.5), (86.5, -12.6), (94.5, -12.6),
    )):
        _add_strut(bm2a, tw(tu_b, tv_b, zf_2f), tw(tu_b, tv_b, zf_2f + 1.06),
                   radius=0.045, segments=8, mat_index=M_FANID, smooth=True)
        _add_strut(bm2a, tw(tu_b, tv_b, zf_2f), tw(tu_b, tv_b, zf_2f + 0.04),
                   radius=0.28, r_top=0.24, segments=12, mat_index=M_STEEL, smooth=True)
        _add_strut(bm2a, tw(tu_b, tv_b, zf_2f + 1.04), tw(tu_b, tv_b, zf_2f + 1.09),
                   radius=0.44, r_top=0.44, segments=16, mat_index=M_GREY, smooth=True)
        for st_k in range(3):
            a_st = math.radians(st_k * 120.0 + t_idx * 25.0)
            su_s = tu_b + 0.68 * math.cos(a_st)
            sv_s = tv_b + 0.68 * math.sin(a_st)
            _add_strut(bm2a, tw(su_s, sv_s, zf_2f), tw(su_s, sv_s, zf_2f + 0.74),
                       radius=0.025, segments=6, mat_index=M_STEEL)
            _add_strut(bm2a, tw(su_s, sv_s, zf_2f + 0.73), tw(su_s, sv_s, zf_2f + 0.79),
                       radius=0.18, r_top=0.18, segments=10, mat_index=M_VELVET, smooth=True)

    # 4 Warm 3500K Buffet & Bistro AREA Lights + 2 Grazing Cobalt Subway-Tile Wall Washers (ref_int_08!)
    for idx_bl, (bu_l, bv_l) in enumerate(((86.5, -16.6), (94.5, -16.6), (87.5, -9.5), (94.5, -9.5))):
        _spawn_area_light(
            f"SPB_Gazprom_Int_Light_Buffet_{idx_bl + 1:02d}",
            (bu_l, bv_l, zc_buf - 0.25), (bu_l, bv_l, zf_2f),
            size_x=3.2, size_y=0.9, color=(1.0, 0.90, 0.76), energy=240.0,
        )
    for idx_bw, bu_w in enumerate((87.0, 94.0)):
        _spawn_area_light(
            f"SPB_Gazprom_Int_Light_BuffetWall_{idx_bw + 1:02d}",
            (bu_w, -18.2, zc_buf - 0.35), (bu_w, -20.6, zf_2f + 1.8),
            size_x=4.5, size_y=0.6, color=(0.96, 0.96, 1.0), energy=260.0,
        )

    obj_z2a = _finalize_bmesh_obj(
        bm2a, "Mesh_SPB_Gazprom_Int_Foyer_Buffet", "SPB_Gazprom_Int_Foyer_Buffet",
        col, MAT_LIST, stage=1,
    )
    created_objs.append(obj_z2a)

    # ==========================================================================
    # ZONE 2b — 7TH-FLOOR CURVED PANORAMIC CONCOURSE & RECESSED TWIN ESCALATOR
    # Local footprint: R in [113.0 .. 131.2m], ang in [59.5 .. 125.5 deg], Z = 45.20..52.55m
    # Replaces opaque 4a glass ribbon across [59.5..125.5 deg] w/ true 16 deg sloped clear glazing!
    # ==========================================================================
    bm2b = bmesh.new()
    zf_7f = 45.20
    zc_7f = 52.35
    deg_a0, deg_a1 = 59.5, 125.5
    n_pseg = 24
    r_in_7 = 113.2
    r_out_bot = 129.2   # 16 deg outward slope: dr=+2.0m over dz=+7.35m (atan(2.0/7.35) = 15.2 deg!)
    r_out_top = 131.2

    # 2b-1) Curved Semi-Gloss Dark-Slate Porcelain Floor Slab w/ Recessed Escalator Well Cutout (ang=86..98, R=116.5..119.5)
    r_rings_f = (r_in_7, 116.5, 119.5, r_out_bot)
    for ir in range(len(r_rings_f) - 1):
        ra, rb = r_rings_f[ir], r_rings_f[ir + 1]
        for iseg in range(n_pseg):
            d0 = deg_a0 + (deg_a1 - deg_a0) * (iseg / n_pseg)
            d1 = deg_a0 + (deg_a1 - deg_a0) * ((iseg + 1) / n_pseg)
            dmid = 0.5 * (d0 + d1)
            if ir == 1 and (86.0 <= dmid <= 98.5):
                continue  # Clean recessed escalator stairwell opening!
            a0, a1 = math.radians(d0), math.radians(d1)
            _add_quad(bm2b, pw(ra, a0, zf_7f), pw(rb, a0, zf_7f), pw(rb, a1, zf_7f), pw(ra, a1, zf_7f), mat_index=M_SLATE)
            _add_quad(bm2b, pw(rb, a0, zf_7f - 0.35), pw(ra, a0, zf_7f - 0.35), pw(ra, a1, zf_7f - 0.35), pw(rb, a1, zf_7f - 0.35), mat_index=M_XRAY)

    # Inner curved light-grey concourse wall (R=113.2) + end closure bulkheads + dark exposed overhead ceiling deck
    for iseg in range(n_pseg):
        a0 = math.radians(deg_a0 + (deg_a1 - deg_a0) * (iseg / n_pseg))
        a1 = math.radians(deg_a0 + (deg_a1 - deg_a0) * ((iseg + 1) / n_pseg))
        _add_quad(bm2b, pw(r_in_7, a0, zf_7f), pw(r_in_7, a1, zf_7f), pw(r_in_7, a1, zc_7f), pw(r_in_7, a0, zc_7f), mat_index=M_WGREY)
        _add_quad(bm2b, pw(r_in_7, a0, zc_7f), pw(r_in_7, a1, zc_7f), pw(r_out_top, a1, zc_7f + 0.2), pw(r_out_top, a0, zc_7f + 0.2), mat_index=M_GRILB)
    for d_end in (deg_a0, deg_a1):
        ae = math.radians(d_end)
        _add_quad(bm2b, pw(r_in_7, ae, zf_7f), pw(r_out_bot, ae, zf_7f), pw(r_out_top, ae, zc_7f), pw(r_in_7, ae, zc_7f), mat_index=M_WGREY)

    # 2b-2) 16 deg Outward-Sloped Clear Panoramic Curtain Wall + Satin-Silver Sloped Mullions + Transoms (ref_int_06/07!)
    for iseg in range(n_pseg):
        a0 = math.radians(deg_a0 + (deg_a1 - deg_a0) * (iseg / n_pseg))
        a1 = math.radians(deg_a0 + (deg_a1 - deg_a0) * ((iseg + 1) / n_pseg))
        # Low dark-grey perimeter curb sill (H=0.45m)
        _add_quad(bm2b, pw(r_out_bot - 0.15, a0, zf_7f), pw(r_out_bot - 0.15, a1, zf_7f),
                  pw(r_out_bot + 0.10, a1, zf_7f + 0.45), pw(r_out_bot + 0.10, a0, zf_7f + 0.45), mat_index=M_XRAY)
        # Single crisp clear outward-sloped panoramic glazing sheet (R=129.3 -> 131.2m, Z=45.65..52.55m)
        _add_quad(bm2b, pw(r_out_bot + 0.12, a0, zf_7f + 0.45), pw(r_out_bot + 0.12, a1, zf_7f + 0.45),
                  pw(r_out_top, a1, 52.55), pw(r_out_top, a0, 52.55), mat_index=M_GLASS)
        # Sloped satin-silver aluminum vertical curtain-wall mullions
        _add_strut(bm2b, pw(r_out_bot + 0.06, a0, zf_7f + 0.40), pw(r_out_top - 0.04, a0, 52.55),
                   radius=0.11, segments=6, mat_index=M_STEEL, smooth=False)
        # 3 Horizontal satin-silver transoms along sloped glazing
        for frac_z in (0.30, 0.62, 0.94):
            rz = (r_out_bot + 0.10) * (1.0 - frac_z) + r_out_top * frac_z
            zz = (zf_7f + 0.45) * (1.0 - frac_z) + 52.55 * frac_z
            _add_strut(bm2b, pw(rz, a0, zz), pw(rz, a1, zz), radius=0.075, segments=5, mat_index=M_STEEL)

    # 2b-3) Vertical Triangular Dark-Steel Structural Lattice Trusses + X-Brace Bay (ref_int_06/07 signature!)
    for it in range(12):
        at = math.radians(deg_a0 + 3.0 + (deg_a1 - deg_a0 - 6.0) * (it / 11.0))
        r_tc = 127.6
        # 3 vertical chords forming a crisp triangular dark-steel lattice column (Z=45.2..52.35m)
        c_pts = (
            (r_tc, at - 0.0022),
            (r_tc, at + 0.0022),
            (r_tc + 0.42, at),
        )
        for rc_p, ac_p in c_pts:
            _add_strut(bm2b, pw(rc_p, ac_p, zf_7f), pw(rc_p, ac_p, zc_7f), radius=0.045, segments=5, mat_index=M_XRAY)
        for kz in range(9):
            z0_k = zf_7f + kz * 0.78
            z1_k = zf_7f + (kz + 1) * 0.78
            _add_strut(bm2b, pw(c_pts[0][0], c_pts[0][1], z0_k), pw(c_pts[1][0], c_pts[1][1], z1_k), radius=0.028, segments=4, mat_index=M_XRAY)
            _add_strut(bm2b, pw(c_pts[1][0], c_pts[1][1], z0_k), pw(c_pts[2][0], c_pts[2][1], z1_k), radius=0.028, segments=4, mat_index=M_XRAY)
            _add_strut(bm2b, pw(c_pts[2][0], c_pts[2][1], z0_k), pw(c_pts[0][0], c_pts[0][1], z1_k), radius=0.028, segments=4, mat_index=M_XRAY)
        # Signature diagonal X-brace wind-truss bay across bay #5 (ref_int_07!)
        if it == 5:
            at_next = math.radians(deg_a0 + 3.0 + (deg_a1 - deg_a0 - 6.0) * (6 / 11.0))
            _add_strut(bm2b, pw(r_tc + 0.18, at, zf_7f + 0.3), pw(r_tc + 0.18, at_next, zc_7f - 0.3), radius=0.08, segments=5, mat_index=M_XRAY)
            _add_strut(bm2b, pw(r_tc + 0.18, at, zc_7f - 0.3), pw(r_tc + 0.18, at_next, zf_7f + 0.3), radius=0.08, segments=5, mat_index=M_XRAY)

    # 2b-4) Continuous H=1.10m Stainless Tubular Perimeter Balustrade along Window Wall (ref_int_06!)
    r_bal = 127.95
    for iseg in range(n_pseg):
        a0 = math.radians(deg_a0 + (deg_a1 - deg_a0) * (iseg / n_pseg))
        a1 = math.radians(deg_a0 + (deg_a1 - deg_a0) * ((iseg + 1) / n_pseg))
        for zr_b, rr_b in ((zf_7f + 1.10, 0.036), (zf_7f + 0.72, 0.022), (zf_7f + 0.36, 0.022)):
            _add_strut(bm2b, pw(r_bal, a0, zr_b), pw(r_bal, a1, zr_b), radius=rr_b, segments=6, mat_index=M_STEEL, smooth=True)
        _add_strut(bm2b, pw(r_bal, a0, zf_7f), pw(r_bal, a0, zf_7f + 1.10), radius=0.030, segments=6, mat_index=M_STEEL)

    # 2b-5) 4 Round Exposed-Concrete Columns (Ø0.80m) on Stepped Light-Grey Tiled Planter Plinths (ref_int_07!)
    for d_col in (68.0, 84.0, 100.0, 116.0):
        ac = math.radians(d_col)
        pc = pw(121.8, ac, zf_7f)
        _add_box(bm2b, (pc[0], pc[1], zf_7f + 0.22), (3.10, 3.10, 0.44), yaw=yaw_e + ac, mat_index=M_GREY)
        _add_box(bm2b, (pc[0], pc[1], zf_7f + 0.56), (2.30, 2.30, 0.34), yaw=yaw_e + ac, mat_index=M_GREY)
        _add_box(bm2b, (pc[0], pc[1], zf_7f + 0.74), (1.95, 1.95, 0.06), yaw=yaw_e + ac, mat_index=M_XRAY)
        _add_strut(bm2b, (pc[0], pc[1], zf_7f + 0.72), (pc[0], pc[1], zc_7f),
                   radius=0.40, r_top=0.40, segments=16, mat_index=M_WGREY, smooth=True)

    # 2b-6) Recessed Twin Escalator Well w/ Vertical-Picket Stainless Guardrails + Bright Orange Tactile Mat (ref_int_07!)
    ang_e0, ang_e1 = math.radians(86.2), math.radians(98.2)
    r_e0, r_e1 = 116.45, 119.55
    # Recessed sloped escalator pit trough + twin ribbed metallic flights + black moving handrails
    n_efl = 16
    for ie in range(n_efl):
        t0_e = ie / n_efl
        t1_e = (ie + 1) / n_efl
        ae_m = ang_e0 + (ang_e1 - ang_e0) * (0.5 * (t0_e + t1_e))
        ze_s = zf_7f - 0.10 - 3.8 * t0_e
        for r_tr_e in (117.25, 118.75):
            _add_box(bm2b, pw(r_tr_e, ae_m, ze_s), (1.15, 0.92, 0.22), yaw=yaw_e + ae_m, mat_index=M_STEEL)
    # 3 Stainless balustrade skirts & black rubber moving handrails descending down the twin escalator well
    for r_sk in (116.65, 118.00, 119.35):
        _add_strut(bm2b, pw(r_sk, ang_e0 + 0.015, zf_7f + 0.92), pw(r_sk, ang_e1 - 0.01, zf_7f - 3.0),
                   radius=0.055, segments=6, mat_index=M_XRAY, smooth=True)
        _add_strut(bm2b, pw(r_sk, ang_e0 + 0.015, zf_7f + 0.45), pw(r_sk, ang_e1 - 0.01, zf_7f - 3.5),
                   radius=0.09, segments=5, mat_index=M_STEEL)
    # Stainless comb landing plate + signature Bright Safety-Orange Tactile Warning Mat at landing (ref_int_07!)
    _add_box(bm2b, pw(118.0, ang_e0 - 0.008, zf_7f + 0.012), (2.95, 1.55, 0.02), yaw=yaw_e + ang_e0, mat_index=M_STEEL)
    _add_box(bm2b, pw(118.0, ang_e0 - 0.022, zf_7f + 0.016), (2.30, 0.92, 0.024), yaw=yaw_e + ang_e0, mat_index=M_ORANGE)
    # Full perimeter Vertical-Picket Stainless Guardrail around Escalator Well (3 closed sides, open entry at ang_e0!)
    for r_g in (r_e0, r_e1):
        _add_strut(bm2b, pw(r_g, ang_e0, zf_7f + 1.15), pw(r_g, ang_e1, zf_7f + 1.15), radius=0.036, segments=6, mat_index=M_STEEL)
        _add_strut(bm2b, pw(r_g, ang_e0, zf_7f + 0.12), pw(r_g, ang_e1, zf_7f + 0.12), radius=0.028, segments=5, mat_index=M_STEEL)
        for pk in range(36):
            ap = ang_e0 + (ang_e1 - ang_e0) * (pk / 35.0)
            _add_strut(bm2b, pw(r_g, ap, zf_7f), pw(r_g, ap, zf_7f + 1.15), radius=0.016, segments=4, mat_index=M_STEEL)
    # Back end vertical-picket fence at ang_e1
    _add_strut(bm2b, pw(r_e0, ang_e1, zf_7f + 1.15), pw(r_e1, ang_e1, zf_7f + 1.15), radius=0.036, segments=6, mat_index=M_STEEL)
    for pk in range(11):
        rp = r_e0 + (r_e1 - r_e0) * (pk / 10.0)
        _add_strut(bm2b, pw(rp, ang_e1, zf_7f), pw(rp, ang_e1, zf_7f + 1.15), radius=0.016, segments=4, mat_index=M_STEEL)

    # 2b-7) Exposed Overhead Structural Steel I-Beams, Twin Cylindrical Galvanized HVAC Ducts & Suspended Sector Lightboxes!
    for iseg in range(n_pseg):
        a0 = math.radians(deg_a0 + (deg_a1 - deg_a0) * (iseg / n_pseg))
        a1 = math.radians(deg_a0 + (deg_a1 - deg_a0) * ((iseg + 1) / n_pseg))
        for r_duct in (116.5, 119.2):
            _add_strut(bm2b, pw(r_duct, a0, zc_7f - 0.72), pw(r_duct, a1, zc_7f - 0.72),
                       radius=0.34, segments=10, mat_index=M_STEEL, smooth=True)
        if iseg % 2 == 0:
            _add_strut(bm2b, pw(r_in_7, a0, zc_7f - 0.25), pw(r_out_top, a0, zc_7f - 0.15),
                       radius=0.18, segments=5, mat_index=M_XRAY)
    # 3 Suspended Cobalt-Blue Backlit Sector Navigation Lightboxes (ref_int_06/07: "< C 208-C 209", "< A 206-A 207")
    for d_sg, txt_sg in ((74.0, "< A 206-A 207"), (91.5, "< C 208-C 209"), (109.0, "< C 206-C 207")):
        asg = math.radians(d_sg)
        r_sg = 125.0
        z_sg = zf_7f + 4.35
        _add_box(bm2b, pw(r_sg, asg, z_sg), (2.45, 0.16, 0.62), yaw=yaw_e + asg, mat_index=M_FANID)
        _add_box(bm2b, pw(r_sg, asg, z_sg), (2.36, 0.18, 0.54), yaw=yaw_e + asg, mat_index=M_LEDB)
        # Suspension rods to ceiling
        for dr_s in (-0.95, 0.95):
            _add_strut(bm2b, pw(r_sg + dr_s, asg, z_sg + 0.30), pw(r_sg + dr_s, asg, zc_7f),
                       radius=0.02, segments=4, mat_index=M_XRAY)
        # 3D crisp white text proud +-0.12m outside BOTH faces of suspended sector lightbox
        _add_3d_text(
            bm2b, txt_sg,
            lambda x_a, y_u, _a=asg, _r=r_sg, _z=z_sg: pw(_r + x_a, _a - 0.00105, _z - 0.15 + y_u),
            char_h=0.27, stroke_r=0.024, mat_index=M_LEDW,
        )
        _add_3d_text(
            bm2b, txt_sg,
            lambda x_a, y_u, _a=asg, _r=r_sg, _z=z_sg: pw(_r - x_a, _a + 0.00105, _z - 0.15 + y_u),
            char_h=0.27, stroke_r=0.024, mat_index=M_LEDW,
        )

    # Sprint 31b: Bright, airy daytime 5200K architectural ceiling lighting along 7F Panoramic Concourse (ref_int_06/07!)
    # Strictly centered between columns (68/84/100/116 deg) to eliminate any near-column specular hot-spotting!
    for idx_7, d_l7 in enumerate((64.0, 72.0, 80.0, 88.0, 96.0, 104.0, 112.0, 120.0)):
        a7 = math.radians(d_l7)
        u7, v7 = 120.0 * math.cos(a7), 120.0 * math.sin(a7)
        _add_box(bm2b, pw(120.5, a7, zc_7f - 0.32), (3.8, 0.22, 0.08), yaw=yaw_e + a7, mat_index=M_LEDW)
        _spawn_area_light(
            f"SPB_Gazprom_Int_Light_Pan7F_{idx_7 + 1:02d}",
            (u7, v7, zc_7f - 0.55), (u7, v7, zf_7f),
            size_x=7.2, size_y=4.8, color=(0.94, 0.97, 1.0), energy=1_950.0, spread_deg=142.0,
        )
    for idx_w7, d_w7 in enumerate((76.0, 92.0, 108.0)):
        aw7 = math.radians(d_w7)
        uw7, vw7 = 123.5 * math.cos(aw7), 123.5 * math.sin(aw7)
        tw7_u, tw7_v = 114.0 * math.cos(aw7), 114.0 * math.sin(aw7)
        _spawn_area_light(
            f"SPB_Gazprom_Int_Light_Pan7F_Fill_{idx_w7 + 1:02d}",
            (uw7, vw7, zc_7f - 1.05), (tw7_u, tw7_v, zf_7f + 1.4),
            size_x=6.4, size_y=2.6, color=(0.95, 0.98, 1.0), energy=880.0, spread_deg=138.0,
        )

    obj_z2b = _finalize_bmesh_obj(
        bm2b, "Mesh_SPB_Gazprom_Int_Panoramic_7F", "SPB_Gazprom_Int_Panoramic_7F",
        col, MAT_LIST, stage=1,
    )
    created_objs.append(obj_z2b)

    # ==========================================================================
    # ZONE 3a — FURNISHED HERO VIP SKYBOX (`Private Suite`) + VIEWING BALCONY
    # Local footprint: u in [+64.2 .. +76.0], v in [-7.2 .. +7.2], Z_floor=29.82m
    # Sits flush inside the East VIP Skybox cutout looking straight West (-u) onto bowl & pitch!
    # ==========================================================================
    bm3a = bmesh.new()
    zf_vip = 29.82
    zc_vip = 34.08
    u_v0, u_v1 = 66.20, 76.00
    v_v0, v_v1 = -7.20, 7.20

    # 3a-1) Slate-Blue Woven Luxury Carpet Floor + Matte-Black Grilyato Ceiling + Acoustic Plenum
    _add_box(bm3a, tw(71.10, 0.0, zf_vip - 0.08), (9.9, 14.5, 0.16), yaw=yaw_e, mat_index=M_CARPET)
    _add_box(bm3a, tw(71.10, 0.0, zc_vip + 0.28), (10.0, 14.6, 0.14), yaw=yaw_e, mat_index=M_GRILB)
    # 3D Matte-Black Grilyato Ceiling Grid (Z=34.08m, ref_int_10/11!)
    for gu in range(15):
        ug = u_v0 + 0.2 + gu * 0.68
        _add_box(bm3a, tw(ug, 0.0, zc_vip), (0.035, 14.3, 0.10), yaw=yaw_e, mat_index=M_GRILB)
    for gv in range(21):
        vg = v_v0 + 0.2 + gv * 0.70
        _add_box(bm3a, tw(71.10, vg, zc_vip), (9.7, 0.035, 0.10), yaw=yaw_e, mat_index=M_GRILB)

    # 7 Glowing White Hexagonal LED Rings (Ø0.90m) + 10 Navy Acoustic Hex Ceiling Pods + 2 Linear LED Blades (ref_int_10/11!)
    hex_lights = (
        (69.2, -3.2), (71.5, -1.8), (69.6, 0.2), (72.2, 1.4),
        (70.0, 3.4), (73.4, -0.4), (73.2, 3.8),
    )
    for hu, hv in hex_lights:
        _add_hex_ring(bm3a, lambda dx, dy, dz, _u=hu, _v=hv: tw(_u + dx, _v + dy, zc_vip - 0.10 + dz),
                      r_outer=0.48, r_inner=0.39, thick=0.07, mat_index=M_LEDW)
    hex_pods = (
        (68.4, -1.6), (70.4, -4.4), (72.6, -3.2), (70.8, -0.4), (68.6, 1.8),
        (72.0, 2.8), (74.2, 1.2), (74.0, -2.0), (71.2, 4.8), (69.0, 4.8),
    )
    for pu, pv in hex_pods:
        _add_hex_ring(bm3a, lambda dx, dy, dz, _u=pu, _v=pv: tw(_u + dx, _v + dy, zc_vip - 0.12 + dz),
                      r_outer=0.45, r_inner=0.0, thick=0.09, mat_index=M_NAVY)
    for v_lb in (-5.6, 5.8):
        _add_box(bm3a, tw(71.5, v_lb, zc_vip - 0.06), (4.2, 0.09, 0.05), yaw=yaw_e, mat_index=M_LEDW)

    # 3a-2) Faceted Two-Tone Architectural Grey End & Rear Walls + 85" Zenit Blue OLED TV + Backlit Branding (ref_int_10/11!)
    _add_box(bm3a, tw(u_v1, 0.0, zf_vip + 2.22), (0.28, 14.5, 4.44), yaw=yaw_e, mat_index=M_WGREY)
    _add_box(bm3a, tw(71.10, v_v0, zf_vip + 2.22), (9.9, 0.28, 4.44), yaw=yaw_e, mat_index=M_WGREY)
    _add_box(bm3a, tw(71.10, v_v1, zf_vip + 2.22), (9.9, 0.28, 4.44), yaw=yaw_e, mat_index=M_WGREY)
    # Two-tone diagonal light-grey accent triangle on North TV wall (ref_int_10 signature!)
    _add_tri(bm3a, tw(u_v0 + 0.1, v_v1 - 0.16, zf_vip), tw(u_v1 - 0.1, v_v1 - 0.16, zf_vip),
             tw(u_v0 + 0.1, v_v1 - 0.16, zc_vip), mat_index=M_GREY)
    # 85" Ultra-Slim Wall OLED TV on North wall (facing -v into lounge!)
    _add_box(bm3a, tw(71.2, v_v1 - 0.20, zf_vip + 2.15), (2.05, 0.08, 1.18), yaw=yaw_e, mat_index=M_XRAY)
    _add_box(bm3a, tw(71.2, v_v1 - 0.25, zf_vip + 2.15), (1.96, 0.03, 1.09), yaw=yaw_e, mat_index=M_LEDB)
    _add_3d_text(
        bm3a, "ЗЕНИТ 1925",
        lambda x_a, y_u: tw(71.2 + x_a, v_v1 - 0.28, zf_vip + 2.02 + y_u),
        char_h=0.22, stroke_r=0.018, mat_index=M_LEDW,
    )
    # Rear branding wall backlit "ГАЗПРОМ АРЕНА" emblem (ref_int_11b)
    _add_box(bm3a, tw(u_v1 - 0.18, 0.0, zf_vip + 2.35), (0.06, 5.6, 1.10), yaw=yaw_e, mat_index=M_NAVY)
    _add_3d_text(
        bm3a, "ГАЗПРОМ АРЕНА",
        lambda x_a, y_u: tw(u_v1 - 0.23, -x_a, zf_vip + 2.18 + y_u),
        char_h=0.34, stroke_r=0.026, mat_index=M_LEDW,
    )

    # 3a-3) Full-Height Charcoal-Framed Clear Sliding Glass Wall (u=66.25m, looking straight West onto bowl & pitch!)
    _add_box(bm3a, tw(u_v0 + 0.05, 0.0, zf_vip + 0.06), (0.14, 14.4, 0.12), yaw=yaw_e, mat_index=M_XRAY)
    _add_box(bm3a, tw(u_v0 + 0.05, 0.0, zc_vip + 0.08), (0.16, 14.4, 0.18), yaw=yaw_e, mat_index=M_XRAY)
    _add_box(bm3a, tw(u_v0 + 0.05, 0.0, zf_vip + 2.48), (0.10, 14.4, 0.09), yaw=yaw_e, mat_index=M_XRAY)
    n_vg = 9
    for vi_g in range(n_vg + 1):
        vg = v_v0 + 14.4 * (vi_g / n_vg)
        _add_box(bm3a, tw(u_v0 + 0.05, vg, zf_vip + 2.16), (0.12, 0.10, 4.32), yaw=yaw_e, mat_index=M_XRAY)
    _add_quad(
        bm3a,
        tw(u_v0 + 0.05, v_v0 + 0.08, zf_vip + 0.12), tw(u_v0 + 0.05, v_v1 - 0.08, zf_vip + 0.12),
        tw(u_v0 + 0.05, v_v1 - 0.08, zc_vip), tw(u_v0 + 0.05, v_v0 + 0.08, zc_vip),
        mat_index=M_GLASS,
    )

    # 3a-4) Outer VIP Viewing Balcony (u=64.25..66.20m) w/ 10 Padded Royal-Blue VIP Stadium Chairs & Glass Rail!
    _add_box(bm3a, tw(65.25, 0.0, zf_vip - 0.08), (2.0, 14.2, 0.16), yaw=yaw_e, mat_index=M_SLATE)
    _add_quad(
        bm3a,
        tw(64.28, v_v0 + 0.2, zf_vip), tw(64.28, v_v1 - 0.2, zf_vip),
        tw(64.28, v_v1 - 0.2, zf_vip + 1.02), tw(64.28, v_v0 + 0.2, zf_vip + 1.02),
        mat_index=M_GLASS,
    )
    _add_strut(bm3a, tw(64.28, v_v0 + 0.2, zf_vip + 1.04), tw(64.28, v_v1 - 0.2, zf_vip + 1.04),
               radius=0.032, segments=6, mat_index=M_STEEL)
    for bi_s in range(10):
        vs_b = -5.85 + bi_s * 1.30
        _add_box(bm3a, tw(65.15, vs_b, zf_vip + 0.44), (0.56, 0.62, 0.14), yaw=yaw_e, mat_index=M_VELVET)
        _add_box(bm3a, tw(65.42, vs_b, zf_vip + 0.84), (0.14, 0.60, 0.78), yaw=yaw_e, mat_index=M_VELVET)
        for dv_a in (-0.30, 0.30):
            _add_box(bm3a, tw(65.15, vs_b + dv_a, zf_vip + 0.64), (0.48, 0.07, 0.10), yaw=yaw_e, mat_index=M_VELVET)
        _add_strut(bm3a, tw(65.20, vs_b, zf_vip), tw(65.20, vs_b, zf_vip + 0.40), radius=0.04, segments=6, mat_index=M_XRAY)

    # 3a-5) Helper for Sculpted Deep Royal-Blue Velvet Luxury Armchair (ref_int_10/11)
    def _add_vip_armchair(cu, cv, yaw_c):
        ca_c, sa_c = math.cos(yaw_c), math.sin(yaw_c)

        def _cp(lx, ly, lz):
            return tw(cu + lx * ca_c - ly * sa_c, cv + lx * sa_c + ly * ca_c, zf_vip + lz)

        # 4 Tapered dark walnut legs
        for lx in (-0.23, 0.23):
            for ly in (-0.23, 0.23):
                _add_strut(bm3a, _cp(lx * 1.12, ly * 1.12, 0.0), _cp(lx, ly, 0.43),
                           radius=0.024, r_top=0.028, segments=6, mat_index=M_WALNUT, smooth=True)
        # Plush seat cushion, curved tub backrest & swept side armrests (M_VELVET)
        _add_box(bm3a, _cp(0.0, 0.0, 0.47), (0.54, 0.56, 0.13), yaw=yaw_e + yaw_c, mat_index=M_VELVET)
        _add_box(bm3a, _cp(-0.24, 0.0, 0.72), (0.11, 0.56, 0.46), yaw=yaw_e + yaw_c, mat_index=M_VELVET)
        for sy_a in (-0.26, 0.26):
            _add_box(bm3a, _cp(-0.04, sy_a, 0.62), (0.48, 0.09, 0.24), yaw=yaw_e + yaw_c, mat_index=M_VELVET)

    # Main Grand Dark Oiled-Walnut Dining Table (4.4m x 1.38m x 0.76m) + 10 Sculpted Velvet Armchairs + Fine Tableware!
    tu_m, tv_m = 71.15, -1.35
    _add_box(bm3a, tw(tu_m, tv_m, zf_vip + 0.74), (1.38, 4.45, 0.07), yaw=yaw_e, mat_index=M_WALNUT)
    for dy_l in (-1.65, 0.0, 1.65):
        _add_box(bm3a, tw(tu_m, tv_m + dy_l, zf_vip + 0.36), (0.98, 0.10, 0.72), yaw=yaw_e, mat_index=M_XRAY)
    # 8 Side armchairs + 2 head armchairs = 10 chairs around main table
    for ci_v in range(4):
        vc = tv_m - 1.56 + ci_v * 1.04
        _add_vip_armchair(tu_m - 0.88, vc, 0.0)
        _add_vip_armchair(tu_m + 0.88, vc, math.pi)
        # Fine dining place settings on BOTH sides: placemat, porcelain plate, linen napkin, crystal wine glass, blue menu card!
        for sx_p in (-0.42, 0.42):
            _add_box(bm3a, tw(tu_m + sx_p, vc, zf_vip + 0.780), (0.34, 0.44, 0.008), yaw=yaw_e, mat_index=M_XRAY)
            _add_strut(bm3a, tw(tu_m + sx_p, vc, zf_vip + 0.784), tw(tu_m + sx_p, vc, zf_vip + 0.805),
                       radius=0.135, r_top=0.145, segments=14, mat_index=M_GREY, smooth=True)
            # Folded white linen napkin on plate
            _add_box(bm3a, tw(tu_m + sx_p, vc, zf_vip + 0.822), (0.10, 0.22, 0.032), yaw=yaw_e, mat_index=M_LEDW)
            # Crystal wine glass (stem + goblet bowl, M_GLASS)
            gx_w = tu_m + sx_p * 0.56
            gy_w = vc + 0.18
            _add_strut(bm3a, tw(gx_w, gy_w, zf_vip + 0.78), tw(gx_w, gy_w, zf_vip + 0.90), radius=0.008, segments=6, mat_index=M_GLASS)
            _add_strut(bm3a, tw(gx_w, gy_w, zf_vip + 0.90), tw(gx_w, gy_w, zf_vip + 1.01), radius=0.028, r_top=0.040, segments=10, mat_index=M_GLASS, smooth=True)
            # Upright cobalt-blue "Private Suite" menu tent card (ref_int_10 signature!)
            _add_box(bm3a, tw(tu_m + sx_p * 0.48, vc - 0.18, zf_vip + 0.89), (0.04, 0.11, 0.22), yaw=yaw_e, mat_index=M_FANID)
    _add_vip_armchair(tu_m, tv_m - 2.52, 0.5 * math.pi)
    _add_vip_armchair(tu_m, tv_m + 2.52, -0.5 * math.pi)
    # 2 Floral centerpiece glass vases w/ delicate multi-stem white & Zenit-blue floral bouquets (ref_int_10)
    for v_fl in (tv_m - 0.75, tv_m + 0.75):
        _add_strut(bm3a, tw(tu_m, v_fl, zf_vip + 0.78), tw(tu_m, v_fl, zf_vip + 0.96), radius=0.055, r_top=0.068, segments=12, mat_index=M_GLASS, smooth=True)
        for fi_b in range(7):
            af_b = math.radians(fi_b * 51.4)
            rr_f = 0.09 if fi_b < 5 else 0.04
            zf_f = zf_vip + (1.06 if fi_b < 5 else 1.13)
            pf_t = tw(tu_m + rr_f * math.cos(af_b), v_fl + rr_f * math.sin(af_b), zf_f)
            _add_strut(bm3a, tw(tu_m, v_fl, zf_vip + 0.90), pf_t, radius=0.007, segments=4, mat_index=M_LEAF)
            _add_box(bm3a, pf_t, (0.065, 0.065, 0.045), yaw=yaw_e + af_b, mat_index=(M_GREY if fi_b % 2 == 0 else M_FANID))
            _add_box(bm3a, tw(tu_m + rr_f * 1.15 * math.cos(af_b + 0.3), v_fl + rr_f * 1.15 * math.sin(af_b + 0.3), zf_f - 0.04),
                     (0.07, 0.04, 0.018), yaw=yaw_e + af_b, mat_index=M_LEAF)

    # Secondary Walnut Dining Table (North end, ref_int_10/11) + 4 Velvet Armchairs
    tu_s, tv_s = 71.3, 4.15
    _add_box(bm3a, tw(tu_s, tv_s, zf_vip + 0.74), (1.30, 2.50, 0.07), yaw=yaw_e, mat_index=M_WALNUT)
    for dy_l in (-0.95, 0.95):
        _add_box(bm3a, tw(tu_s, tv_s + dy_l, zf_vip + 0.36), (0.90, 0.09, 0.72), yaw=yaw_e, mat_index=M_XRAY)
    for vc_s in (tv_s - 0.62, tv_s + 0.62):
        _add_vip_armchair(tu_s - 0.84, vc_s, 0.0)
        _add_vip_armchair(tu_s + 0.84, vc_s, math.pi)

    # Window-Side Walnut Console Bar Counter + 4 Royal-Blue Velvet High Bar Stools (ref_int_11!)
    _add_box(bm3a, tw(67.25, -2.6, zf_vip + 1.06), (0.58, 5.4, 0.06), yaw=yaw_e, mat_index=M_WALNUT)
    for vy_b in (-5.1, -2.6, -0.1):
        _add_box(bm3a, tw(67.25, vy_b, zf_vip + 0.52), (0.50, 0.06, 1.04), yaw=yaw_e, mat_index=M_XRAY)
    for vs_h in (-4.4, -3.2, -2.0, -0.8):
        _add_box(bm3a, tw(67.85, vs_h, zf_vip + 0.74), (0.44, 0.44, 0.10), yaw=yaw_e, mat_index=M_VELVET)
        _add_box(bm3a, tw(68.05, vs_h, zf_vip + 0.98), (0.09, 0.44, 0.40), yaw=yaw_e, mat_index=M_VELVET)
        for lx in (-0.18, 0.18):
            for ly in (-0.18, 0.18):
                _add_strut(bm3a, tw(67.85 + lx, vs_h + ly, zf_vip), tw(67.85 + lx, vs_h + ly, zf_vip + 0.72),
                           radius=0.018, segments=5, mat_index=M_XRAY)

    # 4 Soft 4000K Hospitality Ceiling AREA Lights inside VIP Skybox
    for idx_v, (vu_l, vv_l) in enumerate(((69.8, -2.6), (72.4, -0.6), (70.4, 2.6), (73.0, 3.8))):
        _spawn_area_light(
            f"SPB_Gazprom_Int_Light_VIP_{idx_v + 1:02d}",
            (vu_l, vv_l, zc_vip - 0.24), (vu_l, vv_l, zf_vip),
            size_x=1.8, size_y=1.8, color=(1.0, 0.93, 0.84), energy=115.0,
        )

    obj_z3a = _finalize_bmesh_obj(
        bm3a, "Mesh_SPB_Gazprom_Int_VIP_Skybox", "SPB_Gazprom_Int_VIP_Skybox",
        col, MAT_LIST, stage=1,
    )
    created_objs.append(obj_z3a)

    # ==========================================================================
    # ZONE 3b — OFFICIAL `nOne` DESIGN PLAYER EXIT TUNNEL (ref_int_13!)
    # Local footprint: u in [-56.5 .. -38.8], v in [-4.2 .. +4.2], Z_floor=14.02m
    # Opens straight East (+u) onto the green FIFA pitch between the 2 polycarbonate dugouts!
    # ==========================================================================
    bm3b = bmesh.new()
    zf_t = 14.02
    zc_t = 17.85
    u_t0, u_t1 = -56.2, -39.0

    # 3b-1) Satin Light-Grey Non-Slip Tunnel Floor + Razor-Flat Flush Inlaid Sky-Blue "ЗЕНИТ 1925" Arrow Emblem (ref_int_13!)
    _add_box(bm3b, tw(-47.6, 0.0, zf_t - 0.12), (17.6, 8.6, 0.24), yaw=yaw_e, mat_index=M_TFLOOR)
    # Flush inlaid (+0.002m) sky-blue Zenit arrow stripe + razor-flat flush "ЗЕНИТ 1925" floor graphic (ZERO raised trip blocks!)
    _add_tri(bm3b, tw(-53.5, 1.85, zf_t + 0.002), tw(-53.5, 1.35, zf_t + 0.002),
             tw(-46.8, -1.65, zf_t + 0.002), mat_index=M_FANID)
    _add_tri(bm3b, tw(-53.5, 1.85, zf_t + 0.002), tw(-46.8, -1.65, zf_t + 0.002),
             tw(-48.4, -1.65, zf_t + 0.002), mat_index=M_FANID)
    _add_flat_floor_text(
        bm3b, "ЗЕНИТ",
        lambda x_a, y_u: (-50.8 + y_u * 1.15, -x_a * 0.92),
        tw, zf_t, char_h=1.15, stroke_w=0.12, mat_index=M_FANID,
    )
    _add_flat_floor_text(
        bm3b, "1925",
        lambda x_a, y_u: (-52.4 + y_u * 0.95, -1.85 - x_a * 0.72),
        tw, zf_t, char_h=0.58, stroke_w=0.075, mat_index=M_FANID,
    )

    # Rear closing wall (-u end) & dark structural plenum ceiling above diagonal walnut beams
    _add_box(bm3b, tw(u_t0, 0.0, zf_t + 2.05), (0.35, 8.6, 4.10), yaw=yaw_e, mat_index=M_TEAL)
    _add_box(bm3b, tw(-47.6, 0.0, zc_t + 0.35), (17.6, 8.6, 0.24), yaw=yaw_e, mat_index=M_GRILB)

    # 3b-2) Sculpted Faceted Zenit Teal/Sky-Blue Origami Left Wall (+v) & Angled Faceted Ceiling Soffit (ref_int_13!)
    # Narrowing dynamically from v=+4.0m (rear) to v=+3.05m (exit doors) with crisp geometric facets!
    lp_bot = [(-56.0, 4.05, zf_t), (-51.8, 3.85, zf_t), (-47.2, 3.45, zf_t), (-42.8, 3.18, zf_t), (-39.1, 3.08, zf_t)]
    lp_mid = [(-56.0, 3.85, zf_t + 1.95), (-50.5, 3.25, zf_t + 2.15), (-46.0, 3.12, zf_t + 1.75), (-42.0, 3.05, zf_t + 1.90), (-39.1, 3.08, zf_t + 1.75)]
    lp_top = [(-56.0, 3.85, zc_t), (-51.2, 3.40, zc_t - 0.15), (-46.5, 3.15, zc_t - 0.40), (-42.4, 3.05, zc_t - 0.55), (-39.1, 3.05, zc_t - 0.60)]
    for fi in range(len(lp_bot) - 1):
        _add_tri(bm3b, tw(*lp_bot[fi]), tw(*lp_bot[fi + 1]), tw(*lp_mid[fi]), mat_index=M_TEAL)
        _add_tri(bm3b, tw(*lp_bot[fi + 1]), tw(*lp_mid[fi + 1]), tw(*lp_mid[fi]), mat_index=M_TEAL)
        _add_tri(bm3b, tw(*lp_mid[fi]), tw(*lp_mid[fi + 1]), tw(*lp_top[fi]), mat_index=M_TEAL)
        _add_tri(bm3b, tw(*lp_mid[fi + 1]), tw(*lp_top[fi + 1]), tw(*lp_top[fi]), mat_index=M_TEAL)
    # Angled faceted teal ceiling soffit canopy spanning from u=-49.5 to u=-39.1 (ref_int_13!)
    cp_l = [(-49.8, 3.35, zc_t - 0.20), (-45.5, 3.12, zc_t - 0.45), (-39.1, 3.05, zc_t - 0.60)]
    cp_m = [(-49.2, 0.25, zc_t - 0.55), (-44.8, -0.15, zc_t - 0.30), (-39.1, 0.0, zc_t - 0.58)]
    cp_r = [(-49.8, -3.25, zc_t - 0.35), (-45.5, -3.15, zc_t - 0.48), (-39.1, -3.05, zc_t - 0.60)]
    for ci_f in range(2):
        _add_tri(bm3b, tw(*cp_l[ci_f]), tw(*cp_m[ci_f]), tw(*cp_l[ci_f + 1]), mat_index=M_TEAL)
        _add_tri(bm3b, tw(*cp_m[ci_f]), tw(*cp_m[ci_f + 1]), tw(*cp_l[ci_f + 1]), mat_index=M_TEAL)
        _add_tri(bm3b, tw(*cp_m[ci_f]), tw(*cp_r[ci_f]), tw(*cp_m[ci_f + 1]), mat_index=M_TEAL)
        _add_tri(bm3b, tw(*cp_r[ci_f]), tw(*cp_r[ci_f + 1]), tw(*cp_m[ci_f + 1]), mat_index=M_TEAL)

    # 3b-3) Signature Diagonal Dark Oiled-Walnut Ceiling Beams inset w/ Blazing White Linear LED Blades (ref_int_13 top!)
    for bi_w, (u_b0, v_b0, u_b1, v_b1) in enumerate((
        (-55.6, 3.9, -51.4, -3.9),
        (-53.4, 3.9, -49.2, -3.9),
        (-51.2, 3.9, -47.0, -3.9),
        (-55.2, -2.5, -49.6, 3.8),
        (-53.2, -3.8, -48.6, 1.5),
    )):
        du_w, dv_w = u_b1 - u_b0, v_b1 - v_b0
        len_w = math.hypot(du_w, dv_w)
        ang_w = math.atan2(dv_w, du_w)
        um_w, vm_w = 0.5 * (u_b0 + u_b1), 0.5 * (v_b0 + v_b1)
        _add_box(bm3b, tw(um_w, vm_w, zc_t - 0.14), (len_w, 0.34, 0.52), yaw=yaw_e + ang_w, mat_index=M_WALNUT)
        # Crisp blazing white 4500K linear LED blade flush on underside of walnut beam
        _add_box(bm3b, tw(um_w, vm_w, zc_t - 0.42), (len_w - 0.12, 0.11, 0.05), yaw=yaw_e + ang_w, mat_index=M_LEDW)

    # 3b-4) Right-Side Glowing Cyan/Blue LED Media Wall (-v) w/ 3D White "ЗА СТРЕЛКУ / НА ГРУДИ!" + Walnut Side Portals!
    _add_box(bm3b, tw(-47.6, -3.45, zf_t + 1.85), (17.4, 0.34, 3.85), yaw=yaw_e, mat_index=M_TEAL)
    # Glowing LED media wall panel (u=-49.8 .. -39.6, Z=14.05..17.25)
    _add_box(bm3b, tw(-44.7, -3.22, zf_t + 1.62), (10.2, 0.10, 3.16), yaw=yaw_e, mat_index=M_LEDB)
    # Raised crisp 3D backlit white lettering facing +v across tunnel (reads LEFT-TO-RIGHT facing -v wall! ref_int_13!)
    _add_3d_text(
        bm3b, "ЗА СТРЕЛКУ",
        lambda x_a, y_u: tw(-45.4 - x_a, -3.12, zf_t + 2.02 + y_u),
        char_h=0.58, stroke_r=0.048, mat_index=M_LEDW,
    )
    _add_3d_text(
        bm3b, "НА ГРУДИ!",
        lambda x_a, y_u: tw(-45.8 - x_a, -3.12, zf_t + 1.24 + y_u),
        char_h=0.58, stroke_r=0.048, mat_index=M_LEDW,
    )
    # Sculpted walnut angled side locker-room entry portal frames at rear left & right (ref_int_13 foreground!)
    for sv_p in (-1.0, 1.0):
        _add_box(bm3b, tw(-53.2, sv_p * 3.55, zf_t + 1.62), (3.4, 0.36, 3.25), yaw=yaw_e, mat_index=M_WALNUT)
        _add_box(bm3b, tw(-53.2, sv_p * 3.36, zf_t + 1.48), (2.2, 0.08, 2.80), yaw=yaw_e, mat_index=M_WGREY)
        _add_box(bm3b, tw(-53.2, sv_p * 3.34, zf_t + 2.94), (2.5, 0.08, 0.08), yaw=yaw_e, mat_index=M_LEDW)

    # 3b-5) Glazed Double Exit Doors + Vertical Illuminated White Light-Slat Sidelights Opening onto Green Pitch (u=-39.1m)!
    u_ex = -39.10
    _add_box(bm3b, tw(u_ex, 0.0, zf_t + 3.16), (0.20, 6.20, 0.22), yaw=yaw_e, mat_index=M_XRAY)
    # Central clear glazed double exit doors (v in [-1.55 .. +1.55], transparent straight onto green FIFA pitch!)
    for vd_e in (-1.55, 0.0, 1.55):
        _add_box(bm3b, tw(u_ex, vd_e, zf_t + 1.56), (0.14, 0.12, 3.12), yaw=yaw_e, mat_index=M_XRAY)
    _add_box(bm3b, tw(u_ex, 0.0, zf_t + 1.05), (0.14, 3.10, 0.06), yaw=yaw_e, mat_index=M_STEEL)
    _add_quad(
        bm3b,
        tw(u_ex, -1.48, zf_t + 0.06), tw(u_ex, 1.48, zf_t + 0.06),
        tw(u_ex, 1.48, zf_t + 3.04), tw(u_ex, -1.48, zf_t + 3.04),
        mat_index=M_GLASS,
    )
    # Flanking Left & Right Vertical Glowing White LED Light-Slat Sidelight Columns (5 slats each side, ref_int_13!)
    for sg_sl in (-1.0, 1.0):
        for ks in range(5):
            vs_l = sg_sl * (1.82 + ks * 0.28)
            _add_box(bm3b, tw(u_ex, vs_l, zf_t + 1.56), (0.09, 0.10, 3.02), yaw=yaw_e, mat_index=M_LEDW)
            _add_box(bm3b, tw(u_ex, vs_l + sg_sl * 0.14, zf_t + 1.56), (0.11, 0.07, 3.06), yaw=yaw_e, mat_index=M_XRAY)

    # 4 Crisp 4500K Linear Tunnel Ceiling AREA Lights + Subtle Cyan Media-Wall Bounce
    for idx_t, ut_l in enumerate((-53.5, -49.5, -45.5, -41.5)):
        _spawn_area_light(
            f"SPB_Gazprom_Int_Light_Tunnel_{idx_t + 1:02d}",
            (ut_l, 0.0, zc_t - 0.55), (ut_l, 0.0, zf_t),
            size_x=2.6, size_y=0.45, color=(0.94, 0.98, 1.0), energy=135.0,
        )
    _spawn_area_light(
        "SPB_Gazprom_Int_Light_Tunnel_WallGlow",
        (-45.2, -2.90, zf_t + 1.75), (-45.2, 2.50, zf_t + 1.20),
        size_x=7.5, size_y=2.2, color=(0.18, 0.68, 1.0), energy=85.0,
    )

    obj_z3b = _finalize_bmesh_obj(
        bm3b, "Mesh_SPB_Gazprom_Int_Player_Tunnel", "SPB_Gazprom_Int_Player_Tunnel",
        col, MAT_LIST, stage=1,
    )
    created_objs.append(obj_z3b)

    return {
        "collection": col,
        "gate4_security": obj_z1,
        "foyer_buffet": obj_z2a,
        "panoramic_7f": obj_z2b,
        "vip_skybox": obj_z3a,
        "player_tunnel": obj_z3b,
        "lights": created_lights,
        "objects": created_objs + created_lights,
        "floor_zones_uvz": {
            "gate4_turnstiles_queue": {"u": (199.5, 204.2), "v": (-51.0, -26.0), "z": round(zf_g4, 3)},
            "gate4_screening_hall": {"u": (191.8, 196.8), "v": (-51.5, -25.5), "z": round(zf_g4 + 0.05, 3)},
            "concourse_foyer_2f": {"u": (82.0, 98.5), "v": (1.5, 16.5), "z": zf_2f},
            "foodcourt_buffet_2f": {"u": (82.0, 98.5), "v": (-15.5, -4.5), "z": zf_2f},
            "panoramic_concourse_7f": {"r": (114.2, 127.0), "ang_deg": (63.0, 122.0), "z": zf_7f},
            "vip_skybox_lounge": {"u": (66.8, 75.2), "v": (-6.6, 6.6), "z": zf_vip},
            "vip_skybox_balcony": {"u": (64.5, 65.8), "v": (-6.4, 6.4), "z": zf_vip},
            "player_exit_tunnel": {"u": (-55.0, -40.0), "v": (-2.6, 2.6), "z": zf_t},
        },
    }
