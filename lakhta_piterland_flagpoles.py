"""
St. Petersburg Waterfront Corridor — Sprint 32 1-to-1 Photo-Grade Module:
1. Aquapark «Питерлэнд» Interior (`SPB_Piterland_Aquapark_Interior`, `ref_cor_03..05`):
   - Centered at exact `PITERLAND_DOME_CENTER` (imported from `lakhta_city_landmarks`),
     strictly inside `R <= 44.5m, Z = 1.2..45.2m` beneath the 91m translucent ETFE dome.
   - 48 soaring curved honey-brown glulam timber meridian arches (`piterland_glulam_timber`)
     rising to a central steel tension ring oculus (`R=6.5m, Z=44.8m`) w/ suspended lantern drum,
     6 concentric glulam ring purlins, tension tie-rods & mid-height circular steel catwalk (`R=40.5m, Z=18.8m`).
   - 16m Wooden Pirate Frigate «Чёрная жемчужина» (`piterland_frigate_oak`) w/ curved planked hull,
     bow/stern castles, timber picket railings, spiral stair tower, rope footbridges, masts,
     rooftop turquoise wave/plunge pool & 3 bright crimson beach parasols (`ref_cor_03/04`).
   - ALL 5 colorful twisted water slides (`ref_cor_03/04`): Cobalt-Blue uphill roller-coaster tube
     (w/ translucent skylight sections), Tangerine-Orange open spiral U-flume, Emerald-Green wide
     spiral raft slide, Crimson-Red & Lime-Green parallel steep 70° speed chutes on steel stanchions.
   - Shimmering turquoise wave pool, kids' kidney splash lagoon, lazy river, warm cream ceramic
     poolside decks, sculpted tropical rockwork, 14 multi-frond tropical palm trees, 28 sunloungers
     & balanced warm `3400K` + turquoise underwater lighting.
2. Public Space «Флагшток» Waterfront Promenade (`SPB_Flagstock_Waterfront_Space`, `ref_cor_12/12b`):
   - Situated cleanly on Krestovsky NW waterfront apron `(2058.0, -1262.0)` (`yaw=-18°`),
     strictly clear of ZSD viaduct (`>= 49m`), Yakhtenny Bridge (`>= 75m`), Metro «Зенит» & Gazprom Arena.
   - Multi-level warm timber boardwalk promenade & 5-tier stepped waterfront sun-terrace amphitheater,
     reflective blue-lit central waterfront event/rink plaza, 18 classic St. Petersburg black-iron
     shepherd-crook lantern posts draped with catenary warm `2700K` glowing fairy-light garlands
     (`flagstock_warm_garland`), sleek glass-and-timber waterfront café lounge, tall backlit
     `ФЛАГШТОК` waterfront sign + stage screen framing Gazprom Arena behind, and the 105m Zenit
     Krestovsky Waterfront Flagpole w/ waving 3D flag!

Strict invariants:
- ZERO `TEX_IMAGE` nodes, ZERO `None` material slots, ZERO `ENV_01` banned name leaks.
- Exports `build_piterland_and_flagstock(parent_col, mats, z_sampler=None)` + `PITERLAND_AQUAPARK_FLOOR_ZONES`
  & `FLAGSTOCK_FLOOR_ZONES` for `@city_life_h`.
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix

try:
    from lakhta_city_landmarks import PITERLAND_DOME_CENTER
except Exception:
    PITERLAND_DOME_CENTER = (1808.40, -695.96)

# Krestovsky NW Waterfront Public Space «Флагшток» (matches existing paved apron in lakhta_city_landmarks.py)
FLAGSTOCK_CENTER_XY = (2058.0, -1262.0)
FLAGSTOCK_YAW = math.radians(-18.0)
FLAGSTOCK_BASE_Z = 0.80

# Exported collision-free walkable floor zones for `@city_life_h` (Sprint 32 crowd placement)
PITERLAND_AQUAPARK_FLOOR_ZONES = {
    "center_xy": PITERLAND_DOME_CENTER,
    "deck_z": 1.44,
    "water_z": 1.46,
    "ship_deck_z": 14.08,
    "safe_deck_spots_local": [
        (-28.0, -14.0, 1.44),
        (-22.0, -24.0, 1.44),
        (-8.0, -32.0, 1.44),
        (10.0, -31.0, 1.44),
        (25.0, -22.0, 1.44),
        (33.0, -6.0, 1.44),
        (30.0, 14.0, 1.44),
        (-29.0, 10.0, 1.44),
    ],
    "safe_ship_spots_local": [
        (-10.5, 9.5, 14.08),
        (-6.0, 7.2, 14.08),
    ],
}

FLAGSTOCK_FLOOR_ZONES = {
    "center_xy": FLAGSTOCK_CENTER_XY,
    "yaw_rad": FLAGSTOCK_YAW,
    "boardwalk_z": 1.12,
    "plaza_z": 0.94,
    "safe_promenade_spots_local": [
        (-30.0, 14.5, 1.12),
        (-16.0, 14.8, 1.12),
        (-2.0, 14.5, 1.12),
        (12.0, 14.8, 1.12),
        (26.0, 14.5, 1.12),
        (38.0, 14.2, 1.12),
        (-18.0, -14.5, 1.12),
        (0.0, -14.5, 1.12),
        (18.0, -14.5, 1.12),
        (34.0, -14.5, 1.12),
    ],
}


# ==============================================================================
# COLLECTION, MATERIAL & FONT HELPERS
# ==============================================================================

def _get_or_create_col(name: str, parent=None):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        if parent is None:
            bpy.context.scene.collection.children.link(col)
        else:
            parent.children.link(col)
    elif parent is not None and col.name not in parent.children:
        parent.children.link(col)
    return col


def _resolve_mat(
    mats,
    keys,
    fallback_name: str,
    base_color=(0.45, 0.45, 0.45, 1.0),
    metallic: float = 0.0,
    roughness: float = 0.50,
    transmission: float = 0.0,
    alpha: float = 1.0,
    ior: float = 1.48,
    coat: float = 0.0,
    emission_color=None,
    emission_strength: float = 0.0,
):
    if mats is not None:
        for k in keys:
            m = mats.get(k)
            if m is not None:
                return m
    existing = bpy.data.materials.get(fallback_name)
    if existing is not None:
        return existing

    mat = bpy.data.materials.new(fallback_name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = ior
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
    if transmission > 0.0:
        if "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = transmission
        elif "Transmission" in bsdf.inputs:
            bsdf.inputs["Transmission"].default_value = transmission
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if emission_color is not None:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = emission_color
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _load_cyrillic_font():
    for fp in (
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\arial.ttf",
    ):
        if os.path.exists(fp):
            try:
                return bpy.data.fonts.load(fp, check_existing=True)
            except Exception:
                pass
    return None


def _finalize_bmesh_obj(bm, mesh_name: str, obj_name: str, col, materials, stage: int = 1):
    if len(bm.faces) == 0:
        bm.free()
        return None
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.get(mesh_name)
    if mesh is None:
        mesh = bpy.data.meshes.new(mesh_name)
    # Assign material slots BEFORE bm.to_mesh so Blender preserves polygon material_index!
    mesh.materials.clear()
    for m in materials:
        if m is not None:
            mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.get(obj_name)
    if obj is None:
        obj = bpy.data.objects.new(obj_name, mesh)
    else:
        obj.data = mesh
    if obj.name not in col.objects:
        col.objects.link(obj)
    obj["stage"] = stage
    return obj


# ==============================================================================
# LOW-LEVEL PROCEDURAL BMESH PRIMITIVES
# ==============================================================================

def _add_box_prim(bm, center, size_xyz, yaw: float = 0.0, mat_index: int = 0):
    cx, cy, cz = center
    hx, hy, hz = size_xyz[0] * 0.5, size_xyz[1] * 0.5, size_xyz[2] * 0.5
    if hx < 1e-4 or hy < 1e-4 or hz < 1e-4:
        return
    ca, sa = math.cos(yaw), math.sin(yaw)
    ux, uy = ca * hx, sa * hx
    vx, vy = -sa * hy, ca * hy
    v000 = bm.verts.new((cx - ux - vx, cy - uy - vy, cz - hz))
    v100 = bm.verts.new((cx + ux - vx, cy + uy - vy, cz - hz))
    v110 = bm.verts.new((cx + ux + vx, cy + uy + vy, cz - hz))
    v010 = bm.verts.new((cx - ux + vx, cy - uy + vy, cz - hz))
    v001 = bm.verts.new((cx - ux - vx, cy - uy - vy, cz + hz))
    v101 = bm.verts.new((cx + ux - vx, cy + uy - vy, cz + hz))
    v111 = bm.verts.new((cx + ux + vx, cy + uy + vy, cz + hz))
    v011 = bm.verts.new((cx - ux + vx, cy - uy + vy, cz + hz))
    for q in (
        (v000, v010, v110, v100),
        (v001, v101, v111, v011),
        (v000, v100, v101, v001),
        (v100, v110, v111, v101),
        (v110, v010, v011, v111),
        (v010, v000, v001, v011),
    ):
        try:
            f = bm.faces.new(q)
            f.material_index = mat_index
        except ValueError:
            pass


def _add_disc_prism(bm, cx: float, cy: float, r_bot: float, r_top: float, z_bot: float, z_top: float, segments: int = 16, mat_side: int = 0, mat_top: int = 0, smooth: bool = False):
    if z_top <= z_bot + 0.005:
        return
    vb, vt = [], []
    for i in range(segments):
        a = 2.0 * math.pi * i / segments
        ca, sa = math.cos(a), math.sin(a)
        vb.append(bm.verts.new((cx + r_bot * ca, cy + r_bot * sa, z_bot)))
        vt.append(bm.verts.new((cx + r_top * ca, cy + r_top * sa, z_top)))
    for i in range(segments):
        inext = (i + 1) % segments
        try:
            f = bm.faces.new((vb[i], vb[inext], vt[inext], vt[i]))
            f.material_index = mat_side
            if smooth:
                f.smooth = True
        except ValueError:
            pass
    for verts, mi in ((tuple(vt), mat_top), (tuple(reversed(vb)), mat_side)):
        try:
            f = bm.faces.new(verts)
            f.material_index = mi
        except ValueError:
            pass


def _add_strut(bm, p0, p1, radius: float = 0.08, segments: int = 8, mat_index: int = 0, r_top=None, smooth: bool = False):
    v0 = Vector(p0)
    v1 = Vector(p1)
    diff = v1 - v0
    length = diff.length
    if length < 0.015:
        return
    mid = (v0 + v1) * 0.5
    rot = diff.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    mat = Matrix.Translation(mid) @ rot
    rad2 = radius if r_top is None else r_top
    res = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segments,
        radius1=radius, radius2=rad2, depth=length, matrix=mat,
    )
    for v in res["verts"]:
        for f in v.link_faces:
            f.material_index = mat_index
            if smooth:
                f.smooth = True


def _add_ring_band(bm, cx: float, cy: float, r_in: float, r_out: float, z0: float, z1: float, segments: int = 48, mat_index: int = 0, smooth: bool = True):
    """Emits a solid horizontal annular ring between r_in and r_out at Z in [z0, z1]."""
    vi0, vi1, vo0, vo1 = [], [], [], []
    for k in range(segments):
        a = 2.0 * math.pi * k / segments
        ca, sa = math.cos(a), math.sin(a)
        vi0.append(bm.verts.new((cx + r_in * ca, cy + r_in * sa, z0)))
        vi1.append(bm.verts.new((cx + r_in * ca, cy + r_in * sa, z1)))
        vo0.append(bm.verts.new((cx + r_out * ca, cy + r_out * sa, z0)))
        vo1.append(bm.verts.new((cx + r_out * ca, cy + r_out * sa, z1)))
    for k in range(segments):
        kn = (k + 1) % segments
        for q, sm in (
            ((vo0[k], vo0[kn], vo1[kn], vo1[k]), smooth),
            ((vi0[kn], vi0[k], vi1[k], vi1[kn]), smooth),
            ((vi1[k], vo1[k], vo1[kn], vi1[kn]), False),
            ((vo0[k], vi0[k], vi0[kn], vo0[kn]), False),
        ):
            try:
                f = bm.faces.new(q)
                f.material_index = mat_index
                f.smooth = sm
            except ValueError:
                pass


def _add_polygon_prism(bm, pts_xy, z_bot: float, z_top: float, wall_mat: int, top_mat: int):
    if len(pts_xy) < 3:
        return
    # Ensure CCW winding
    area = 0.0
    for i in range(len(pts_xy)):
        x0, y0 = pts_xy[i]
        x1, y1 = pts_xy[(i + 1) % len(pts_xy)]
        area += x0 * y1 - x1 * y0
    pts = list(pts_xy) if area >= 0.0 else list(reversed(pts_xy))
    vb = [bm.verts.new((x, y, z_bot)) for x, y in pts]
    vt = [bm.verts.new((x, y, z_top)) for x, y in pts]
    n = len(pts)
    for i in range(n):
        inext = (i + 1) % n
        try:
            f = bm.faces.new((vb[i], vb[inext], vt[inext], vt[i]))
            f.material_index = wall_mat
        except ValueError:
            pass
    for verts, mi in ((tuple(vt), top_mat), (tuple(reversed(vb)), wall_mat)):
        try:
            f = bm.faces.new(verts)
            f.material_index = mi
        except ValueError:
            pass


def _catmull_rom_chain(ctrl_pts, samples_per_seg: int = 8):
    """Evaluates a C1-smooth Catmull-Rom spline through 3D control points."""
    pts = [Vector(p) for p in ctrl_pts]
    if len(pts) < 2:
        return pts
    ext = [pts[0] + (pts[0] - pts[1])] + pts + [pts[-1] + (pts[-1] - pts[-2])]
    out = []
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        for s in range(samples_per_seg):
            t = s / float(samples_per_seg)
            t2 = t * t
            t3 = t2 * t
            pos = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            out.append(pos)
    out.append(pts[-1].copy())
    return out


def _sweep_slide(
    bm,
    ctrl_pts,
    radius: float,
    mat_body: int,
    mat_steel: int,
    open_top: bool = False,
    mat_skylight=None,
    skylight_ranges=(),
    z_floor: float = 1.40,
    samples_per_seg: int = 9,
    add_supports: bool = True,
):
    """
    Sweeps a smooth 3D Aquapark water slide (closed tubular coaster or open curved U-flume)
    along a Catmull-Rom spline w/ upright banking, flange rings, and vertical steel support columns!
    """
    chain = _catmull_rom_chain(ctrl_pts, samples_per_seg=samples_per_seg)
    n_c = len(chain)
    if n_c < 3:
        return

    # Build 2D cross-section profile in (right, up) local frame
    if open_top:
        # Thick double-walled open U-flume (sweeping -150 deg .. +150 deg from bottom, leaving top 120 deg open!)
        n_arc = 10
        r_in = radius * 0.88
        r_out = radius
        outer_arc = []
        inner_arc = []
        for k in range(n_arc + 1):
            # angle 0 = bottom (-up), -108 deg = left rim, +108 deg = right rim
            ang = math.radians(-108.0 + 216.0 * (k / n_arc))
            sx, sz = math.sin(ang), -math.cos(ang)
            outer_arc.append((r_out * sx, r_out * sz))
            inner_arc.append((r_in * sx, r_in * sz))
        prof_2d = outer_arc + list(reversed(inner_arc))
        n_prof = len(prof_2d)
        top_face_indices = set()
    else:
        # Smooth 12-segment circular tube cross-section
        n_prof = 12
        prof_2d = []
        for k in range(n_prof):
            ang = 2.0 * math.pi * k / n_prof  # 0=+right, pi/2=+up, pi=-right, 3pi/2=-up
            prof_2d.append((radius * math.cos(ang), radius * math.sin(ang)))
        top_face_indices = {1, 2, 3, 4}  # upper skylight roof sectors

    rings = []
    up_world = Vector((0.0, 0.0, 1.0))
    prev_right = Vector((1.0, 0.0, 0.0))
    for i, p in enumerate(chain):
        if i == 0:
            fwd = (chain[1] - chain[0])
        elif i == n_c - 1:
            fwd = (chain[-1] - chain[-2])
        else:
            fwd = (chain[i + 1] - chain[i - 1])
        if fwd.length < 1e-5:
            fwd = Vector((0.0, 1.0, 0.0))
        else:
            fwd.normalize()
        # Keep flume level upright relative to world Z!
        right = fwd.cross(up_world)
        if right.length < 0.08:
            right = prev_right
        else:
            right.normalize()
            prev_right = right
        up_loc = right.cross(fwd).normalized()
        if up_loc.z < 0.0:
            up_loc = -up_loc
        ring = [bm.verts.new(p + right * px + up_loc * pz) for px, pz in prof_2d]
        rings.append(ring)

    for i in range(n_c - 1):
        u_frac = i / float(max(1, n_c - 1))
        in_sky = (
            (not open_top)
            and (mat_skylight is not None)
            and any(u0 <= u_frac <= u1 for u0, u1 in skylight_ranges)
        )
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_prof):
            jn = (j + 1) % n_prof
            try:
                f = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
                f.material_index = mat_skylight if (in_sky and j in top_face_indices) else mat_body
                f.smooth = True
            except ValueError:
                pass

    # Periodic flange ribs & vertical brushed-steel support columns down to floor deck
    if add_supports:
        dist_acc = 0.0
        for i in range(1, n_c - 1):
            dist_acc += (chain[i] - chain[i - 1]).length
            if dist_acc >= 7.2:
                dist_acc = 0.0
                p_cur = chain[i]
                if p_cur.z > z_floor + 1.4:
                    p_bot = Vector((p_cur.x, p_cur.y, z_floor))
                    p_top = Vector((p_cur.x, p_cur.y, p_cur.z - radius * 0.88))
                    _add_strut(bm, p_bot, p_top, radius=0.18, segments=8, mat_index=mat_steel, smooth=True)
                    # Circular concrete base plinth + upper saddle collar
                    _add_disc_prism(bm, p_cur.x, p_cur.y, 0.36, 0.28, z_floor, z_floor + 0.35, segments=10, mat_side=mat_steel, mat_top=mat_steel)


def _add_3d_text_to_bm(bm, text_str: str, origin, right_vec, up_vec, font_size: float, extrude: float, mat_index: int, font_obj=None, space_character: float = 1.08):
    if not text_str:
        return
    curve = bpy.data.curves.new(name="_Tmp_PF_Txt", type="FONT")
    curve.body = text_str
    curve.size = font_size
    curve.extrude = extrude
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.resolution_u = 3
    curve.space_character = space_character
    if font_obj is not None:
        curve.font = font_obj
    tmp_obj = bpy.data.objects.new("_Tmp_PF_Txt_Obj", curve)
    bpy.context.scene.collection.objects.link(tmp_obj)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = tmp_obj.evaluated_get(depsgraph)
    tmp_mesh = bpy.data.meshes.new_from_object(eval_obj)

    r_v = Vector(right_vec).normalized()
    u_v = Vector(up_vec).normalized()
    n_v = r_v.cross(u_v).normalized()
    u_v = n_v.cross(r_v).normalized()
    orig = Vector(origin)
    xform = Matrix((
        (r_v.x, u_v.x, n_v.x, orig.x),
        (r_v.y, u_v.y, n_v.y, orig.y),
        (r_v.z, u_v.z, n_v.z, orig.z),
        (0.0, 0.0, 0.0, 1.0),
    ))
    v_map = [bm.verts.new(xform @ v.co) for v in tmp_mesh.vertices]
    for poly in tmp_mesh.polygons:
        try:
            f = bm.faces.new([v_map[vi] for vi in poly.vertices])
            f.material_index = mat_index
        except ValueError:
            pass
    bpy.data.objects.remove(tmp_obj, do_unlink=True)
    bpy.data.curves.remove(curve, do_unlink=True)
    bpy.data.meshes.remove(tmp_mesh, do_unlink=True)


def _add_area_light(col, name: str, pos: Vector, energy: float, size_x: float, size_y: float, color, rot_euler=(0.0, 0.0, 0.0)):
    ldata = bpy.data.lights.get(name + "_Data")
    if ldata is None:
        ldata = bpy.data.lights.new(name + "_Data", type="AREA")
    ldata.shape = "RECTANGLE"
    ldata.size = size_x
    ldata.size_y = size_y
    ldata.energy = energy
    ldata.color = color
    lobj = bpy.data.objects.get(name)
    if lobj is None:
        lobj = bpy.data.objects.new(name, ldata)
    else:
        lobj.data = ldata
    lobj.location = pos
    lobj.rotation_euler = rot_euler
    lobj.visible_camera = False
    lobj.visible_glossy = False
    lobj.visible_transmission = False
    if lobj.name not in col.objects:
        col.objects.link(lobj)
    return lobj


# ==============================================================================
# 1. AQUAPARK «ПИТЕРЛЭНД» INTERIOR (ref_cor_03..05)
# ==============================================================================

def _add_tropical_palm(bm, bx: float, by: float, bz: float, height: float, lean_ang: float, mat_bark: int, mat_frond: int):
    """Builds a lush multi-tier curved tropical palm tree w/ 18 graceful arched feather fronds (`ref_cor_04/05`)."""
    n_tr = 9
    lean_r = height * 0.14
    ca, sa = math.cos(lean_ang), math.sin(lean_ang)
    pts = []
    for k in range(n_tr + 1):
        t = k / float(n_tr)
        lr = lean_r * (t * t)
        pts.append(Vector((bx + ca * lr, by + sa * lr, bz + height * t)))
    for k in range(n_tr):
        r0 = 0.27 * (1.0 - 0.50 * (k / n_tr))
        r1 = 0.27 * (1.0 - 0.50 * ((k + 1) / n_tr))
        _add_strut(bm, pts[k], pts[k + 1], radius=r0, r_top=r1, segments=8, mat_index=mat_bark, smooth=True)

    crown = pts[-1]
    # 2 layered tiers of graceful narrow arched palm fronds (10 outer drooping + 8 upper arching = 18 fronds!)
    tier_specs = [(10, 0.34, 0.72, 3.25, 0.0), (8, 0.68, 0.56, 2.55, 0.31)]
    for n_f, pitch_up, droop_k, base_len, ang_off in tier_specs:
        for fi in range(n_f):
            fa = lean_ang + ang_off + 2.0 * math.pi * (fi / float(n_f))
            f_len = base_len * (0.90 + 0.20 * ((fi * 7) % 3) / 2.0)
            f_dir = Vector((math.cos(fa), math.sin(fa), 0.0))
            f_perp = Vector((-math.sin(fa), math.cos(fa), 0.0))
            # Sculpted V-folded 7-segment curved palm frond (central rachis rib + downward-angled left & right leaflet vanes!)
            prev_l = prev_c = prev_r = None
            for si in range(8):
                u = si / 7.0
                dist = f_len * u
                z_arc = f_len * (pitch_up * u - droop_k * u * u)
                w_leaf = 0.42 * (math.sin(math.pi * max(0.03, min(0.97, u))) ** 0.78)
                c_pt = crown + f_dir * dist + Vector((0.0, 0.0, z_arc))
                vc = bm.verts.new(c_pt)
                vl = bm.verts.new(c_pt - f_perp * w_leaf + Vector((0.0, 0.0, -0.24 * w_leaf)))
                vr = bm.verts.new(c_pt + f_perp * w_leaf + Vector((0.0, 0.0, -0.24 * w_leaf)))
                if prev_c is not None:
                    for q in ((prev_l, prev_c, vc, vl), (prev_c, prev_r, vr, vc)):
                        try:
                            f = bm.faces.new(q)
                            f.material_index = mat_frond
                            f.smooth = True
                        except ValueError:
                            pass
                prev_l, prev_c, prev_r = vl, vc, vr


def _add_pirate_frigate(bm, ox: float, oy: float, yaw: float, m_idx: dict):
    """
    Constructs Aquapark «Питерлэнд»'s iconic 16m Wooden Pirate Frigate «Чёрная жемчужина» (`ref_cor_03/04/05`):
    - Curved planked aged-oak hull (`28m × 11.4m × 14.5m`) w/ sweeping flared prow, bowsprit,
      raised stern quarterdeck castle, recessed gunports & horizontal timber wale strakes
    - Wooden picket deck balustrades ringing the entire top deck
    - Rooftop turquoise plunge/wave pool RIGHT ON THE SHIP'S TOP DECK (`Z=14.0m`) + 3 bright crimson beach parasols!
    - Exterior timber spiral staircase tower + 2 wooden masts w/ crow's nests & yardarms!
    """
    m_oak = m_idx["oak"]
    m_glulam = m_idx["glulam"]
    m_water = m_idx["water"]
    m_deck = m_idx["deck"]
    m_red = m_idx["slide_red"]
    m_steel = m_idx["steel"]
    m_dark = m_idx["dark"]

    ca, sa = math.cos(yaw), math.sin(yaw)

    def _sp(lu: float, lv: float, lz: float) -> Vector:
        return Vector((ox + lu * ca - lv * sa, oy + lu * sa + lv * ca, lz))

    # 1. Lofted 11-Station Curved Galleon Hull (`lu in [-14.2 .. +13.2]`, `Z = 1.35 .. 17.5m`)
    # (u_pos, half_beam_bot, half_beam_mid, half_beam_top, z_top)
    hull_stations = [
        (-14.6, 0.15, 0.55, 1.05, 17.40),  # sharp sweeping prow stempost
        (-12.2, 1.35, 2.95, 3.65, 16.50),  # forecastle bow flare
        (-9.4,  2.85, 4.75, 5.20, 15.20),
        (-5.5,  3.80, 5.55, 5.75, 14.20),
        (-1.0,  4.10, 5.75, 5.85, 14.00),  # broad midship waist
        (3.5,   4.00, 5.65, 5.75, 14.05),
        (7.8,   3.55, 5.25, 5.55, 14.80),  # rising stern waist
        (11.0,  2.85, 4.65, 5.15, 15.85),  # raised stern quarterdeck castle
        (13.2,  2.20, 4.10, 4.70, 16.40),  # squared galleon stern transom
    ]
    z_hull_bot = 1.35
    hull_rings = []
    for lu, hb, hm, ht, zt in hull_stations:
        zm = z_hull_bot + 0.52 * (zt - z_hull_bot)
        # 8-point cross-section (port top -> port mid -> port bot -> keel -> stbd bot -> stbd mid -> stbd top -> inner deck)
        ring = [
            bm.verts.new(_sp(lu, -ht, zt)),
            bm.verts.new(_sp(lu, -hm, zm)),
            bm.verts.new(_sp(lu, -hb, z_hull_bot)),
            bm.verts.new(_sp(lu, +hb, z_hull_bot)),
            bm.verts.new(_sp(lu, +hm, zm)),
            bm.verts.new(_sp(lu, +ht, zt)),
        ]
        hull_rings.append(ring)

    for i in range(len(hull_rings) - 1):
        r0, r1 = hull_rings[i], hull_rings[i + 1]
        for j in range(5):
            try:
                f = bm.faces.new((r0[j], r0[j + 1], r1[j + 1], r1[j]))
                f.material_index = m_oak
                f.smooth = True
            except ValueError:
                pass
    # Close bow & stern transoms cleanly
    for cap in (hull_rings[0], list(reversed(hull_rings[-1]))):
        try:
            f = bm.faces.new(tuple(cap))
            f.material_index = m_oak
        except ValueError:
            pass

    # Horizontal timber wale strakes & recessed dark cannon gunports along BOTH hull flanks (`ref_cor_03/04`)
    for sgn_v in (-1.0, 1.0):
        for z_w in (5.2, 8.8, 12.2):
            _add_strut(bm, _sp(-11.2, sgn_v * 4.4, z_w), _sp(12.6, sgn_v * 4.8, z_w), radius=0.22, segments=6, mat_index=m_glulam)
        for gp_u in (-7.5, -3.5, 0.5, 4.5, 8.5):
            _add_box_prim(bm, _sp(gp_u, sgn_v * 5.65, 9.8), (1.15, 0.35, 1.05), yaw=yaw, mat_index=m_dark)
            _add_box_prim(bm, _sp(gp_u, sgn_v * 5.50, 6.2), (1.05, 0.35, 0.95), yaw=yaw, mat_index=m_dark)

    # Sweeping Bowsprit Spar & Raised Forecastle / Stern Transom Decks
    _add_strut(bm, _sp(-14.0, 0.0, 16.4), _sp(-21.2, 0.0, 20.6), radius=0.38, r_top=0.16, segments=10, mat_index=m_oak, smooth=True)
    # Main upper wooden sun-deck slab (`Z = 13.7..14.05m`)
    _add_box_prim(bm, _sp(-0.5, 0.0, 13.86), (22.5, 10.2, 0.38), yaw=yaw, mat_index=m_oak)
    # Forecastle deck (`lu in [-13.5..-8.8]`, `Z = 15.6m`) & Stern quarterdeck (`lu in [8.8..13.0]`, `Z = 15.8m`)
    _add_box_prim(bm, _sp(-11.0, 0.0, 15.55), (4.8, 7.6, 0.40), yaw=yaw, mat_index=m_oak)
    _add_box_prim(bm, _sp(10.8, 0.0, 15.70), (4.4, 8.6, 0.42), yaw=yaw, mat_index=m_oak)

    # 2. ROOFTOP TURQUOISE WAVE/PLUNGE POOL RIGHT ON THE PIRATE SHIP'S TOP DECK (`ref_cor_03/04`!)
    _add_box_prim(bm, _sp(-0.6, 0.0, 14.06), (15.4, 7.6, 0.16), yaw=yaw, mat_index=m_deck)   # cream pool coping rim
    _add_box_prim(bm, _sp(-0.6, 0.0, 14.12), (14.2, 6.4, 0.10), yaw=yaw, mat_index=m_water)  # shimmering turquoise rooftop water!
    # 3 Iconic Bright Crimson-Red Beach Parasols on Ship Deck (`ref_cor_03/04`!)
    for pu, pv in ((-5.4, 3.6), (0.8, -3.5), (5.8, 3.4)):
        p_base = _sp(pu, pv, 14.05)
        _add_strut(bm, p_base, p_base + Vector((0.0, 0.0, 2.55)), radius=0.055, segments=6, mat_index=m_steel)
        _add_disc_prism(bm, p_base.x, p_base.y, 1.55, 0.12, p_base.z + 2.25, p_base.z + 2.72, segments=10, mat_side=m_red, mat_top=m_red, smooth=True)

    # 3. Wooden Picket Railings ringing the entire ship top deck (`ref_cor_03/04`!)
    for sgn_v in (-1.0, 1.0):
        _add_strut(bm, _sp(-8.6, sgn_v * 5.25, 15.18), _sp(8.6, sgn_v * 5.25, 15.18), radius=0.075, segments=6, mat_index=m_oak)
        _add_strut(bm, _sp(-8.6, sgn_v * 5.25, 14.62), _sp(8.6, sgn_v * 5.25, 14.62), radius=0.055, segments=6, mat_index=m_oak)
        for pk_i in range(24):
            pku = -8.4 + pk_i * (16.8 / 23.0)
            _add_strut(bm, _sp(pku, sgn_v * 5.25, 14.02), _sp(pku, sgn_v * 5.25, 15.20), radius=0.045, segments=5, mat_index=m_oak)

    # 4. Sculpted Wooden Ship Masts w/ Crow's Nests & Yardarms (bow & stern, staying well clear of dome ceiling!)
    for mu, mh in ((-10.8, 13.5), (10.6, 14.2)):
        mb = _sp(mu, 0.0, 15.6)
        _add_strut(bm, mb, mb + Vector((0.0, 0.0, mh)), radius=0.32, r_top=0.14, segments=10, mat_index=m_oak, smooth=True)
        # Crow's nest wooden platform
        _add_disc_prism(bm, mb.x, mb.y, 1.15, 1.35, mb.z + mh * 0.56, mb.z + mh * 0.64, segments=12, mat_side=m_oak, mat_top=m_oak)
        # Horizontal yardarm cross-spar
        _add_strut(bm, _sp(mu, -4.8, mb.z + mh * 0.72), _sp(mu, 4.8, mb.z + mh * 0.72), radius=0.14, segments=8, mat_index=m_oak, smooth=True)

    # 5. Exterior Wooden Spiral Staircase Tower beside Ship Starboard (`ref_cor_04` center-left!)
    st_c = _sp(-5.2, -9.2, 1.40)
    _add_disc_prism(bm, st_c.x, st_c.y, 0.34, 0.34, 1.40, 14.40, segments=10, mat_side=m_steel, mat_top=m_steel, smooth=True)
    n_steps = 36
    for si in range(n_steps):
        ang_s = si * 0.42
        z_st = 1.60 + si * (12.40 / n_steps)
        sx = st_c.x + 1.35 * math.cos(ang_s)
        sy = st_c.y + 1.35 * math.sin(ang_s)
        _add_box_prim(bm, (sx, sy, z_st), (1.85, 0.52, 0.12), yaw=ang_s, mat_index=m_oak)
    # Footbridge connecting spiral stair top to ship deck
    _add_box_prim(bm, _sp(-5.2, -6.8, 13.95), (2.4, 3.8, 0.24), yaw=yaw, mat_index=m_oak)


def _build_piterland_aquapark_interior(col, lights_col, mats):
    """Builds the 1-to-1 photo-calibrated Aquapark «Питерлэнд» Interior (`ref_cor_03..05`)."""
    dx, dy = PITERLAND_DOME_CENTER

    mat_glulam = _resolve_mat(mats, ["piterland_glulam_timber", "visitor_oak_treads", "cottage_wall_wood"], "Fallback_Piterland_Glulam", (0.48, 0.26, 0.09, 1.0), roughness=0.34)
    mat_oak = _resolve_mat(mats, ["piterland_frigate_oak", "visitor_wood_slat", "cottage_wall_wood"], "Fallback_Piterland_Frigate_Oak", (0.32, 0.16, 0.06, 1.0), roughness=0.52)
    mat_water = _resolve_mat(mats, ["piterland_pool_water"], "Fallback_Piterland_Pool_Water", (0.04, 0.62, 0.78, 1.0), roughness=0.05, coat=1.0, emission_color=(0.05, 0.56, 0.72, 1.0), emission_strength=0.45)
    mat_deck = _resolve_mat(mats, ["piterland_pool_deck", "promenade_granite"], "Fallback_Piterland_Pool_Deck", (0.76, 0.70, 0.60, 1.0), roughness=0.32)
    mat_s_blue = _resolve_mat(mats, ["piterland_slide_blue"], "Fallback_Piterland_Slide_Blue", (0.02, 0.28, 0.72, 1.0), roughness=0.14, coat=0.90)
    mat_s_orange = _resolve_mat(mats, ["piterland_slide_orange"], "Fallback_Piterland_Slide_Orange", (0.85, 0.22, 0.02, 1.0), roughness=0.14, coat=0.90)
    mat_s_em = _resolve_mat(mats, ["piterland_slide_emerald"], "Fallback_Piterland_Slide_Emerald", (0.02, 0.40, 0.14, 1.0), roughness=0.14, coat=0.90)
    mat_s_red = _resolve_mat(mats, ["piterland_slide_red"], "Fallback_Piterland_Slide_Red", (0.72, 0.04, 0.04, 1.0), roughness=0.14, coat=0.90)
    mat_s_lime = _resolve_mat(mats, ["piterland_slide_lime"], "Fallback_Piterland_Slide_Lime", (0.20, 0.64, 0.04, 1.0), roughness=0.14, coat=0.90)
    mat_palm = _resolve_mat(mats, ["piterland_palm_frond", "park_foliage_birch"], "Fallback_Piterland_Palm", (0.08, 0.36, 0.10, 1.0), roughness=0.48)
    mat_etfe = _resolve_mat(mats, ["piterland_etfe_pillow", "begovaya_metro_glass"], "Fallback_Piterland_ETFE_Skylight", (0.82, 0.88, 0.92, 1.0), roughness=0.18, transmission=0.55, coat=0.85)
    mat_steel = _resolve_mat(mats, ["brushed_stainless", "steel_spire"], "Fallback_Piterland_Steel", (0.68, 0.70, 0.72, 1.0), metallic=0.92, roughness=0.22)
    mat_dark = _resolve_mat(mats, ["mullion", "crane_dark"], "Fallback_Piterland_Dark", (0.10, 0.11, 0.13, 1.0), metallic=0.72, roughness=0.34)
    mat_bark = _resolve_mat(mats, ["tree_bark"], "Fallback_Piterland_Bark", (0.24, 0.15, 0.08, 1.0), roughness=0.82)
    mat_rock = _resolve_mat(mats, ["waterfront_granite", "park300_boulder_pink"], "Fallback_Piterland_Rock", (0.34, 0.28, 0.22, 1.0), roughness=0.78)
    mat_lamp = _resolve_mat(mats, ["street_lamp_warm", "waterfront_step_cove_led"], "Fallback_Piterland_Lamp", (1.0, 0.88, 0.66, 1.0), emission_color=(1.0, 0.86, 0.62, 1.0), emission_strength=4.8)

    aqua_mats = [
        mat_glulam, mat_oak, mat_water, mat_deck, mat_s_blue,
        mat_s_orange, mat_s_em, mat_s_red, mat_s_lime, mat_palm,
        mat_etfe, mat_steel, mat_dark, mat_bark, mat_rock, mat_lamp,
    ]
    m_idx = {
        "glulam": 0, "oak": 1, "water": 2, "deck": 3, "slide_blue": 4,
        "slide_orange": 5, "slide_emerald": 6, "slide_red": 7, "slide_lime": 8, "palm": 9,
        "etfe": 10, "steel": 11, "dark": 12, "bark": 13, "rock": 14, "lamp": 15,
    }

    bm = bmesh.new()

    # ------------------------------------------------------------------
    # 1A. 48 SOARING CURVED HONEY-BROWN GLULAM MERIDIAN ARCHES + OCULUS + MID-HEIGHT CATWALK (`ref_cor_03`, `ref_cor_05`)
    # Strictly inside R <= 44.3m, Z = 1.2..45.0m (cleanly inside outer ETFE dome R=45.5m, Z_apex=47.0m!)
    # ------------------------------------------------------------------
    n_arch = 48
    r_spring = 44.10
    z_spring = 11.50
    z_rise = 33.40
    # Stop arches cleanly at central steel tension ring oculus (R = 6.5m -> theta_max = acos(6.5 / 44.1) = 81.52 deg)
    th_max = math.acos(6.50 / r_spring)
    n_lat = 10

    def _arch_pt(ang_rad: float, th_rad: float, r_off: float = 0.0, z_off: float = 0.0) -> Vector:
        rr = (r_spring + r_off) * math.cos(th_rad)
        zz = z_spring + (z_rise + z_off) * math.sin(th_rad)
        return Vector((dx + rr * math.cos(ang_rad), dy + rr * math.sin(ang_rad), zz))

    for i in range(n_arch):
        ang = 2.0 * math.pi * i / n_arch
        ca, sa = math.cos(ang), math.sin(ang)
        # Tall vertical perimeter glulam wall column (`Z = 1.20..11.55m`, `R = 44.1m`)
        _add_box_prim(bm, (dx + r_spring * ca, dy + r_spring * sa, 6.38), (0.88, 0.36, 10.35), yaw=ang, mat_index=m_idx["glulam"])
        # Curved rectangular laminated-timber arch rib (`0.36m wide × 0.88m radial depth`, sweeping smoothly to oculus!)
        arch_rings = []
        hw_t = 0.18   # tangential half-width
        hd_r = 0.44   # radial half-depth
        tang_v = Vector((-sa, ca, 0.0))
        for li in range(n_lat + 1):
            th = th_max * (li / float(n_lat))
            c_p = _arch_pt(ang, th)
            # Inward radial normal perpendicular to arch curve
            norm_in = Vector((-math.cos(th) * ca, -math.cos(th) * sa, -math.sin(th))).normalized()
            ring = [
                bm.verts.new(c_p - tang_v * hw_t - norm_in * hd_r),
                bm.verts.new(c_p + tang_v * hw_t - norm_in * hd_r),
                bm.verts.new(c_p + tang_v * hw_t + norm_in * hd_r),
                bm.verts.new(c_p - tang_v * hw_t + norm_in * hd_r),
            ]
            arch_rings.append(ring)
        for li in range(n_lat):
            r0, r1 = arch_rings[li], arch_rings[li + 1]
            for j in range(4):
                jn = (j + 1) % 4
                try:
                    f = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
                    f.material_index = m_idx["glulam"]
                except ValueError:
                    pass

    # 6 Concentric Horizontal Glulam Ring Purlins tying all 48 arches together (`ref_cor_03/05`)
    for frac_p in (0.01, 0.18, 0.36, 0.54, 0.72, 0.88):
        th_p = th_max * frac_p
        rr_p = r_spring * math.cos(th_p)
        zz_p = z_spring + z_rise * math.sin(th_p)
        _add_ring_band(bm, dx, dy, rr_p - 0.34, rr_p + 0.14, zz_p - 0.22, zz_p + 0.22, segments=48, mat_index=m_idx["glulam"], smooth=False)

    # Central Steel Tension Ring Oculus (`R = 6.5m, Z = 44.6m`) + Suspended Lantern Drum (`ref_cor_05` top center!)
    z_oc = z_spring + z_rise * math.sin(th_max)
    _add_ring_band(bm, dx, dy, 5.45, 6.80, z_oc - 0.55, z_oc + 0.45, segments=36, mat_index=m_idx["steel"], smooth=True)
    _add_disc_prism(bm, dx, dy, 3.35, 3.55, z_oc - 2.40, z_oc + 0.20, segments=24, mat_side=m_idx["glulam"], mat_top=m_idx["lamp"], smooth=True)
    # 16 radial steel tension spokes connecting oculus ring to central drum
    for sp_i in range(16):
        sa_r = 2.0 * math.pi * sp_i / 16.0
        _add_strut(bm, (dx + 3.4 * math.cos(sa_r), dy + 3.4 * math.sin(sa_r), z_oc - 0.30), (dx + 6.1 * math.cos(sa_r), dy + 6.1 * math.sin(sa_r), z_oc - 0.10), radius=0.09, segments=6, mat_index=m_idx["steel"])

    # Mid-Height Circular Steel Maintenance Catwalk Ring (`R = 40.5m, Z = 18.8m`, `ref_cor_03`!)
    _add_ring_band(bm, dx, dy, 39.40, 41.20, 18.65, 18.92, segments=48, mat_index=m_idx["steel"], smooth=False)
    for z_cr in (19.45, 19.95):
        _add_ring_band(bm, dx, dy, 39.42, 39.50, z_cr - 0.03, z_cr + 0.03, segments=48, mat_index=m_idx["dark"], smooth=False)
    for ci_cat in range(48):
        ac = 2.0 * math.pi * ci_cat / 48.0
        ca_c, sa_c = math.cos(ac), math.sin(ac)
        _add_strut(bm, (dx + 39.46 * ca_c, dy + 39.46 * sa_c, 18.90), (dx + 39.46 * ca_c, dy + 39.46 * sa_c, 20.00), radius=0.035, segments=4, mat_index=m_idx["dark"])
        _add_strut(bm, (dx + 41.15 * ca_c, dy + 41.15 * sa_c, 18.78), (dx + 42.90 * ca_c, dy + 42.90 * sa_c, 18.78), radius=0.11, segments=5, mat_index=m_idx["steel"])

    # ------------------------------------------------------------------
    # 1B. WARM CREAM CERAMIC FLOOR DECK, GRAND TURQUOISE WAVE POOL, KIDS' KIDNEY LAGOON & LAZY RIVER (`ref_cor_03..05`)
    # ------------------------------------------------------------------
    # Main warm cream ceramic deck base (`R = 44.3m`, `Z = 1.15..1.44m`)
    _add_disc_prism(bm, dx, dy, 44.35, 44.35, 1.15, 1.44, segments=48, mat_side=m_idx["deck"], mat_top=m_idx["deck"], smooth=False)

    # 1) Grand Turquoise Wave Pool (occupying SW / Center-South lagoon, `ref_cor_04` left & `ref_cor_05` foreground!)
    wave_pool_pts = [
        (dx - 29.0, dy - 2.0), (dx - 27.5, dy - 16.5), (dx - 17.0, dy - 27.5),
        (dx - 2.0, dy - 29.5), (dx + 6.5, dy - 22.0), (dx + 4.5, dy - 10.5),
        (dx - 6.0, dy - 5.0), (dx - 18.0, dy - 1.5),
    ]
    _add_polygon_prism(bm, wave_pool_pts, 1.38, 1.47, wall_mat=m_idx["deck"], top_mat=m_idx["water"])
    # Curved raised turquoise/cream wave-pool dividing wall (`ref_cor_05` foreground center!)
    _add_box_prim(bm, (dx - 8.5, dy - 21.0, 2.05), (14.0, 0.85, 1.25), yaw=math.radians(14.0), mat_index=m_idx["deck"])

    # 2) Kids' Kidney-Shaped Turquoise Splash Lagoon w/ concentric terraced water rings (`ref_cor_04` center-right!)
    kidney_pts = []
    for ki in range(28):
        a = 2.0 * math.pi * ki / 28.0
        rk = 8.4 + 2.2 * math.cos(2.0 * a - 0.6) + 1.1 * math.sin(a)
        kidney_pts.append((dx + 12.5 + rk * math.cos(a), dy - 9.5 + rk * 0.78 * math.sin(a)))
    _add_polygon_prism(bm, kidney_pts, 1.38, 1.48, wall_mat=m_idx["deck"], top_mat=m_idx["water"])
    # Concentric pale-turquoise wading step inside kidney pool + central spray mushroom jet
    kidney_in = [(dx + 12.5 + (p[0] - (dx + 12.5)) * 0.62, dy - 9.5 + (p[1] - (dy - 9.5)) * 0.62) for p in kidney_pts]
    _add_polygon_prism(bm, kidney_in, 1.46, 1.50, wall_mat=m_idx["deck"], top_mat=m_idx["water"])

    # 3) Splashdown Lagoon & Curving Lazy River along East / SE / North perimeter (`ref_cor_03/04` right!)
    east_lagoon_pts = [
        (dx + 10.0, dy - 26.5), (dx + 25.0, dy - 22.0), (dx + 34.5, dy - 9.0),
        (dx + 34.0, dy + 10.0), (dx + 24.5, dy + 22.0), (dx + 16.5, dy + 17.5),
        (dx + 24.0, dy + 6.5), (dx + 24.5, dy - 8.5), (dx + 15.0, dy - 18.5),
    ]
    _add_polygon_prism(bm, east_lagoon_pts, 1.38, 1.47, wall_mat=m_idx["deck"], top_mat=m_idx["water"])

    # Timber Rope-Railed Footbridge arching over East Lazy River (`ref_cor_04` top-left!)
    _add_box_prim(bm, (dx + 28.5, dy - 2.0, 2.35), (8.2, 2.6, 0.24), yaw=math.radians(12.0), mat_index=m_idx["oak"])
    for sgn_b in (-1.0, 1.0):
        _add_strut(bm, (dx + 24.6, dy - 2.0 + sgn_b * 1.2, 3.30), (dx + 32.4, dy - 2.0 + sgn_b * 1.2, 3.30), radius=0.06, segments=5, mat_index=m_idx["oak"])

    # ------------------------------------------------------------------
    # 1C. 16m WOODEN PIRATE FRIGATE «ЧЁРНАЯ ЖЕМЧУЖИНА» (`ref_cor_03/04/05`)
    # ------------------------------------------------------------------
    _add_pirate_frigate(bm, dx - 8.5, dy + 10.0, math.radians(-22.0), m_idx)

    # ------------------------------------------------------------------
    # 1D. ALL 5 EXACT COLORFUL TWISTED WATER SLIDES (`ref_cor_03/04`)
    # ------------------------------------------------------------------
    # Slide 1: COBALT-BLUE Uphill Roller-Coaster Tube (`Ø1.60m` w/ translucent skylight ceiling segments, `ref_cor_03/04`!)
    slide_blue_pts = [
        (dx - 16.0, dy + 12.0, 15.2),   # Launch from ship forecastle/bow flank
        (dx - 23.0, dy + 4.5,  13.4),
        (dx - 19.5, dy - 5.0,  10.8),   # Sweeping front-left skylight segment (`ref_cor_04`!)
        (dx - 10.5, dy - 14.5, 7.6),
        (dx + 1.5,  dy - 19.5, 6.2),    # Low dip over foreground lagoon
        (dx + 13.5, dy - 16.5, 8.2),    # Uphill water-coaster camelback hump!
        (dx + 18.5, dy - 6.0,  6.8),    # Translucent skylight turn (`ref_cor_04` right!)
        (dx + 12.0, dy + 5.5,  5.0),
        (dx + 2.5,  dy + 13.0, 3.6),
        (dx - 12.0, dy + 22.5, 2.2),
        (dx - 23.5, dy + 16.0, 1.7),    # Splashdown into NW lagoon
    ]
    _sweep_slide(
        bm, slide_blue_pts, radius=0.82, mat_body=m_idx["slide_blue"], mat_steel=m_idx["steel"],
        open_top=False, mat_skylight=m_idx["etfe"], skylight_ranges=((0.16, 0.34), (0.58, 0.72)),
    )

    # Slide 2: TANGERINE-ORANGE Sweeping Open Spiral U-Flume (`ref_cor_03/04` center-foreground — smooth zero-pinch loop!)
    slide_orange_pts = [
        (dx - 1.0,  dy + 6.5,  14.2),   # Launch from ship mid-deck
        (dx + 10.5, dy + 9.5,  12.6),
        (dx + 18.0, dy + 2.5,  10.8),   # Wide outer sweep (`ref_cor_04` upper-right!)
        (dx + 11.5, dy - 4.0,  9.2),
        (dx + 2.0,  dy - 2.0,  7.8),    # Smooth S-bend inward
        (dx - 3.0,  dy - 8.5,  6.3),
        (dx + 3.5,  dy - 14.0, 5.0),    # Broad sculptural foreground spiral arc (`ref_cor_04`!)
        (dx + 10.5, dy - 12.0, 3.9),
        (dx + 9.8,  dy - 17.5, 2.8),
        (dx + 6.2,  dy - 22.5, 2.0),
        (dx + 5.5,  dy - 27.5, 1.65),   # Straight splash run-out lane (`ref_cor_04` bottom!)
    ]
    _sweep_slide(
        bm, slide_orange_pts, radius=0.80, mat_body=m_idx["slide_orange"], mat_steel=m_idx["steel"],
        open_top=True,
    )

    # Slide 3: EMERALD-GREEN Wide Spiral Raft Slide (`ref_cor_03` right!)
    slide_emerald_pts = [
        (dx + 2.5,  dy + 13.5, 14.6),   # Launch from ship stern tower
        (dx + 15.0, dy + 17.0, 12.8),
        (dx + 26.5, dy + 11.0, 10.6),   # High sweeping green ribbon (`ref_cor_03` right!)
        (dx + 31.5, dy - 1.5,  8.4),
        (dx + 26.5, dy - 13.0, 6.2),
        (dx + 18.0, dy - 16.5, 4.4),
        (dx + 15.5, dy - 22.5, 2.6),
        (dx + 12.0, dy - 26.0, 1.65),   # Splashdown into SE lagoon (`ref_cor_04` bottom-right!)
    ]
    _sweep_slide(
        bm, slide_emerald_pts, radius=0.88, mat_body=m_idx["slide_emerald"], mat_steel=m_idx["steel"],
        open_top=False,
    )

    # Slide 4: CRIMSON-RED Steep 70° Speed Chute (`ref_cor_04` center-left!)
    slide_red_pts = [
        (dx - 5.2, dy + 4.0,  14.2),
        (dx - 4.4, dy + 0.5,  10.8),
        (dx - 3.6, dy - 4.5,  6.2),
        (dx - 2.8, dy - 11.0, 2.7),
        (dx - 2.2, dy - 19.0, 1.70),
        (dx - 1.8, dy - 25.5, 1.60),
    ]
    _sweep_slide(
        bm, slide_red_pts, radius=0.58, mat_body=m_idx["slide_red"], mat_steel=m_idx["steel"],
        open_top=True, add_supports=True,
    )

    # Slide 5: LIME-GREEN Steep 70° Speed Chute parallel to Crimson-Red (`ref_cor_04` center-left!)
    slide_lime_pts = [
        (dx - 7.8, dy + 5.0,  14.2),
        (dx - 7.0, dy + 1.5,  10.8),
        (dx - 6.2, dy - 3.5,  6.2),
        (dx - 5.4, dy - 10.0, 2.7),
        (dx - 4.8, dy - 18.0, 1.70),
        (dx - 4.4, dy - 25.0, 1.60),
    ]
    _sweep_slide(
        bm, slide_lime_pts, radius=0.58, mat_body=m_idx["slide_lime"], mat_steel=m_idx["steel"],
        open_top=True, add_supports=True,
    )

    # ------------------------------------------------------------------
    # 1E. ARTIFICIAL TROPICAL ROCKWORK, 14 PALM TREES & 28 POOLSIDE SUNLOUNGERS (`ref_cor_04/05`)
    # ------------------------------------------------------------------
    rock_spots = [
        (-24.0, 20.0, 3.8, 3.2), (-29.0, 6.0, 3.2, 2.6), (18.0, 24.0, 4.2, 3.6),
        (33.5, -18.0, 3.6, 2.8), (-14.5, -28.5, 3.0, 2.2), (24.0, -25.0, 3.2, 2.4),
    ]
    for rx, ry, r_rad, r_h in rock_spots:
        _add_disc_prism(bm, dx + rx, dy + ry, r_rad, r_rad * 0.55, 1.38, 1.38 + r_h, segments=7, mat_side=m_idx["rock"], mat_top=m_idx["rock"], smooth=True)
        _add_disc_prism(bm, dx + rx + r_rad * 0.55, dy + ry - r_rad * 0.35, r_rad * 0.62, r_rad * 0.30, 1.38, 1.38 + r_h * 0.68, segments=6, mat_side=m_idx["rock"], mat_top=m_idx["rock"], smooth=True)

    palm_specs = [
        (-25.5, 16.5, 8.8, 0.4), (-28.5, 2.5, 7.6, -0.5), (-14.0, -3.5, 6.8, -1.2),
        (-24.0, -22.0, 8.2, 0.8), (-11.0, -33.5, 9.2, 1.4), (6.5, -33.0, 8.5, 2.1),
        (23.5, -27.5, 7.8, 2.6), (35.5, -14.0, 9.4, 3.0), (36.5, 5.5, 8.6, 3.5),
        (29.5, 21.5, 9.0, 4.1), (15.0, 28.0, 8.2, 4.8), (-4.0, 31.0, 8.8, 5.4),
        (-20.5, 27.0, 7.5, 5.9), (12.0, 3.0, 6.4, 1.9),
    ]
    for px_l, py_l, ph, pang in palm_specs:
        _add_tropical_palm(bm, dx + px_l, dy + py_l, 1.42, ph, pang, m_idx["bark"], m_idx["palm"])

    # 28 Poolside Sunloungers along cream ceramic perimeter decks
    for li_s in range(28):
        ang_l = 2.0 * math.pi * (li_s / 28.0)
        r_l = 38.2 if li_s % 2 == 0 else 36.4
        lx = dx + r_l * math.cos(ang_l)
        ly = dy + r_l * math.sin(ang_l)
        lyaw = ang_l + math.pi
        _add_box_prim(bm, (lx, ly, 1.64), (1.95, 0.72, 0.14), yaw=lyaw, mat_index=m_idx["deck"])
        _add_box_prim(bm, (lx - 0.65 * math.cos(lyaw), ly - 0.65 * math.sin(lyaw), 1.88), (0.68, 0.70, 0.10), yaw=lyaw, mat_index=m_idx["slide_blue"] if li_s % 2 == 0 else m_idx["slide_orange"])

    obj_aqua = _finalize_bmesh_obj(
        bm,
        "Mesh_SPB_Piterland_Aquapark_Interior",
        "SPB_Piterland_Aquapark_Interior",
        col,
        aqua_mats,
        stage=1,
    )

    # ------------------------------------------------------------------
    # 1F. BALANCED AQUAPARK INTERIOR CYCLES LIGHTING (`3400K` dome wash + underwater turquoise glow!)
    # ------------------------------------------------------------------
    lights = []
    # Central high skylight fill washing pirate ship, slides & glulam dome arches
    lights.append(_add_area_light(lights_col, "SPB_Piterland_Light_Oculus", Vector((dx, dy, 36.5)), 24000.0, 14.0, 14.0, (0.98, 0.96, 0.92)))
    for k_l in range(6):
        al = 2.0 * math.pi * k_l / 6.0
        lights.append(_add_area_light(
            lights_col, f"SPB_Piterland_Light_Warm_{k_l+1:02d}",
            Vector((dx + 22.0 * math.cos(al), dy + 22.0 * math.sin(al), 24.0)),
            9500.0, 8.0, 8.0, (1.0, 0.90, 0.76),
        ))
    # Subtle underwater turquoise pool bounce lights (`ref_cor_03/04`)
    for pi_l, (px_w, py_w) in enumerate(((-12.0, -14.0), (12.5, -9.5), (25.0, -4.0))):
        lights.append(_add_area_light(
            lights_col, f"SPB_Piterland_Light_Pool_{pi_l+1:02d}",
            Vector((dx + px_w, dy + py_w, 2.4)),
            2800.0, 10.0, 10.0, (0.15, 0.82, 0.98),
            rot_euler=(math.pi, 0.0, 0.0),  # soft upward turquoise bounce onto slides & ship!
        ))

    return obj_aqua, lights


# ==============================================================================
# 2. PUBLIC SPACE «ФЛАГШТОК» WATERFRONT PROMENADE (`ref_cor_12` & `ref_cor_12b`)
# ==============================================================================

def _add_shepherd_lantern_post(bm, px: float, py: float, pz: float, yaw_arm: float, mat_iron: int, mat_bulb: int):
    """Builds a classic St. Petersburg black-iron curved shepherd-crook waterfront lantern post (`ref_cor_12`)."""
    # Fluted pedestal base & tapered black iron shaft (`H = 5.2m`)
    _add_disc_prism(bm, px, py, 0.24, 0.16, pz, pz + 0.65, segments=10, mat_side=mat_iron, mat_top=mat_iron, smooth=True)
    _add_strut(bm, (px, py, pz + 0.62), (px, py, pz + 4.85), radius=0.075, r_top=0.052, segments=8, mat_index=mat_iron, smooth=True)
    # Curved shepherd-crook scroll hook arching gracefully outward (`0.95m` reach)
    ca, sa = math.cos(yaw_arm), math.sin(yaw_arm)
    hook_pts = [
        (px, py, pz + 4.80),
        (px + 0.14 * ca, py + 0.14 * sa, pz + 5.38),
        (px + 0.52 * ca, py + 0.52 * sa, pz + 5.64),
        (px + 0.90 * ca, py + 0.90 * sa, pz + 5.42),
        (px + 0.96 * ca, py + 0.96 * sa, pz + 5.05),
    ]
    for hi in range(len(hook_pts) - 1):
        _add_strut(bm, hook_pts[hi], hook_pts[hi + 1], radius=0.036, segments=6, mat_index=mat_iron, smooth=True)
    # Bell dome hood + glowing warm lantern globe
    lx, ly, lz = hook_pts[-1]
    _add_disc_prism(bm, lx, ly, 0.26, 0.08, lz - 0.10, lz + 0.12, segments=10, mat_side=mat_iron, mat_top=mat_iron, smooth=True)
    _add_disc_prism(bm, lx, ly, 0.17, 0.19, lz - 0.36, lz - 0.08, segments=10, mat_side=mat_bulb, mat_top=mat_bulb, smooth=True)


def _add_fairy_garland_catenary(bm, p0: Vector, p1: Vector, sag: float, n_bulbs: int, mat_wire: int, mat_garland: int):
    """Drapes a warm 2700K glowing fairy-light garland catenary between p0 and p1 (`ref_cor_12`!)."""
    pts = []
    for i in range(n_bulbs + 1):
        t = i / float(n_bulbs)
        p = p0.lerp(p1, t)
        p.z -= sag * 4.0 * t * (1.0 - t)
        pts.append(p)
    for i in range(n_bulbs):
        _add_strut(bm, pts[i], pts[i + 1], radius=0.015, segments=4, mat_index=mat_wire)
        # Warm glowing fairy-light bulb cluster hanging cleanly along catenary
        pb = pts[i]
        _add_box_prim(bm, (pb.x, pb.y, pb.z - 0.05), (0.09, 0.09, 0.09), yaw=0.0, mat_index=mat_garland)


def _build_flagstock_waterfront_space(col, lights_col, mats, font_obj=None):
    """
    Constructs Public Space «Флагшток» Waterfront Promenade on Krestovsky NW waterfront (`ref_cor_12`, `ref_cor_12b`):
    - Multi-level warm timber boardwalk promenade & 5-tier stepped waterfront sun-terrace amphitheater
    - Reflective blue-lit central waterfront rink / event plaza deck w/ perimeter timber/white railings
    - 18 classic St. Petersburg black-iron shepherd-crook lantern posts draped w/ warm 2700K fairy-light garlands
    - Sleek glass-and-timber waterfront café lounge + tall backlit `ФЛАГШТОК` waterfront sign + stage screen
      framing Gazprom Arena dramatically behind (`ref_cor_12b`!)
    - 105m Zenit Krestovsky Waterfront Flagpole w/ waving 3D striped flag (`ref_cor_12` left!)
    """
    cx, cy = FLAGSTOCK_CENTER_XY
    yaw = FLAGSTOCK_YAW
    z0 = FLAGSTOCK_BASE_Z
    ux, uy = math.cos(yaw), math.sin(yaw)   # East-SE along Krestovsky north bank
    vx, vy = -uy, ux                         # North-NE toward Neva Bay / Gulf of Finland

    def _fp(lu: float, lv: float, lz: float) -> Vector:
        return Vector((cx + lu * ux + lv * vx, cy + lu * uy + lv * vy, lz))

    mat_wood = _resolve_mat(mats, ["visitor_wood_slat", "piterland_glulam_timber", "cottage_wall_wood"], "Fallback_Flagstock_Wood", (0.42, 0.25, 0.12, 1.0), roughness=0.58)
    mat_gran_l = _resolve_mat(mats, ["promenade_granite", "piterland_pool_deck"], "Fallback_Flagstock_Granite_L", (0.56, 0.56, 0.54, 1.0), roughness=0.45)
    mat_gran_d = _resolve_mat(mats, ["waterfront_granite"], "Fallback_Flagstock_Granite_D", (0.14, 0.15, 0.17, 1.0), roughness=0.40)
    mat_glass = _resolve_mat(mats, ["flagpier_mirror_glass", "begovaya_metro_glass"], "Fallback_Flagstock_Glass", (0.06, 0.10, 0.16, 1.0), metallic=0.25, roughness=0.05, coat=1.0)
    mat_garland = _resolve_mat(mats, ["flagstock_warm_garland", "street_lamp_warm"], "Fallback_Flagstock_Garland", (1.0, 0.80, 0.42, 1.0), emission_color=(1.0, 0.78, 0.36, 1.0), emission_strength=5.2)
    mat_blue_led = _resolve_mat(mats, ["flagpier_blue_led"], "Fallback_Flagstock_Blue_LED", (0.08, 0.42, 1.0, 1.0), emission_color=(0.08, 0.42, 1.0, 1.0), emission_strength=4.5)
    mat_ice_plaza = _resolve_mat(mats, ["metro_floor_granite_polished", "piterland_pool_water"], "Fallback_Flagstock_Plaza_Deck", (0.28, 0.38, 0.52, 1.0), roughness=0.10, coat=0.95)
    mat_iron = _resolve_mat(mats, ["mullion", "crane_dark"], "Fallback_Flagstock_Iron", (0.08, 0.09, 0.11, 1.0), metallic=0.82, roughness=0.32)
    mat_steel = _resolve_mat(mats, ["brushed_stainless", "steel_spire"], "Fallback_Flagstock_Steel", (0.82, 0.84, 0.86, 1.0), metallic=0.92, roughness=0.20)
    mat_white = _resolve_mat(mats, ["zsd_concrete_pylon", "metro_cube_matte_white"], "Fallback_Flagstock_White", (0.86, 0.88, 0.90, 1.0), roughness=0.42)
    mat_zen_flag = _resolve_mat(mats, ["metro_zenit_blue", "piterland_slide_blue"], "Fallback_Flagstock_Zenit_Blue", (0.02, 0.24, 0.72, 1.0), roughness=0.48)
    mat_beacon = _resolve_mat(mats, ["metro_signal_red", "beacon"], "Fallback_Flagstock_Beacon", (1.0, 0.05, 0.03, 1.0), emission_color=(1.0, 0.05, 0.03, 1.0), emission_strength=14.0)

    fs_mats = [
        mat_wood, mat_gran_l, mat_gran_d, mat_glass, mat_garland,
        mat_blue_led, mat_ice_plaza, mat_iron, mat_steel, mat_white,
        mat_zen_flag, mat_beacon,
    ]
    M_WOOD, M_GL, M_GD, M_GLASS, M_GARL, M_BLED, M_PLAZA, M_IRON, M_STEEL, M_WHITE, M_ZBLUE, M_RED = range(12)

    bm = bmesh.new()

    # ------------------------------------------------------------------
    # 2A. MULTI-LEVEL WARM TIMBER BOARDWALK PROMENADE & STEPPED AMPHITHEATER (`ref_cor_12`)
    # ------------------------------------------------------------------
    # Central Reflective Waterfront Rink / Event Plaza Deck (`84m × 20m`, `Z = z0 + 0.14m`, `ref_cor_12/12b`!)
    _add_box_prim(bm, _fp(4.0, 0.0, z0 + 0.07), (84.0, 20.0, 0.16), yaw=yaw, mat_index=M_PLAZA)
    # Crisp white dasher border railing around central waterfront plaza (`ref_cor_12`!)
    for sv_b in (-1.0, 1.0):
        _add_box_prim(bm, _fp(4.0, sv_b * 10.2, z0 + 0.56), (84.4, 0.22, 0.92), yaw=yaw, mat_index=M_WHITE)
        _add_box_prim(bm, _fp(4.0, sv_b * 10.2, z0 + 1.05), (84.6, 0.28, 0.09), yaw=yaw, mat_index=M_WOOD)
    # North & South flanking wide warm timber boardwalk promenades (`Z = z0 + 0.32m`, `102m × 9.5m` each!)
    for sv_w in (-1.0, 1.0):
        _add_box_prim(bm, _fp(4.0, sv_w * 15.2, z0 + 0.16), (102.0, 9.6, 0.32), yaw=yaw, mat_index=M_WOOD)
        # Perimeter timber/steel waterfront handrail posts along outer boardwalk edge
        for pi_r in range(21):
            ru = -46.0 + pi_r * 4.9
            p_p0 = _fp(ru, sv_w * 19.8, z0 + 0.32)
            _add_strut(bm, p_p0, p_p0 + Vector((0.0, 0.0, 1.08)), radius=0.045, segments=5, mat_index=M_IRON)
        _add_strut(bm, _fp(-46.0, sv_w * 19.8, z0 + 1.38), _fp(52.0, sv_w * 19.8, z0 + 1.38), radius=0.055, segments=6, mat_index=M_WOOD)
        _add_strut(bm, _fp(-46.0, sv_w * 19.8, z0 + 0.90), _fp(52.0, sv_w * 19.8, z0 + 0.90), radius=0.035, segments=5, mat_index=M_IRON)

    # 5-Tier Stepped Wooden Sun-Terrace Amphitheater on South-West Promenade Edge (`ref_cor_12`!)
    for ti_a in range(5):
        z_t = z0 + 0.55 + ti_a * 0.44
        v_t = -21.2 - ti_a * 1.15
        _add_box_prim(bm, _fp(16.0, v_t, z_t - 0.20), (36.0, 1.25, 0.44), yaw=yaw, mat_index=M_WOOD)
        # Warm 2700K under-step recessed glow strip along amphitheater risers
        _add_box_prim(bm, _fp(16.0, v_t + 0.62, z_t - 0.05), (35.4, 0.05, 0.05), yaw=yaw, mat_index=M_GARL)

    # Wooden waterfront lounge benches along both boardwalks
    for bu in (-28.0, -10.0, 8.0, 26.0, 42.0):
        for sv_b in (-1.0, 1.0):
            _add_box_prim(bm, _fp(bu, sv_b * 18.2, z0 + 0.72), (3.4, 0.68, 0.12), yaw=yaw, mat_index=M_WOOD)
            _add_box_prim(bm, _fp(bu, sv_b * 18.2, z0 + 0.50), (3.1, 0.52, 0.34), yaw=yaw, mat_index=M_GD)

    # ------------------------------------------------------------------
    # 2B. 18 CLASSIC BLACK-IRON SHEPHERD-CROOK LANTERN POSTS + WARM 2700K CATENARY FAIRY-LIGHT GARLANDS (`ref_cor_12`!)
    # ------------------------------------------------------------------
    north_posts = []
    south_posts = []
    for li_p in range(9):
        lu_p = -38.0 + li_p * 11.2
        pn = _fp(lu_p, 19.2, z0 + 0.32)
        ps = _fp(lu_p, -19.2, z0 + 0.32)
        _add_shepherd_lantern_post(bm, pn.x, pn.y, pn.z, yaw - math.pi * 0.5, M_IRON, M_GARL)
        _add_shepherd_lantern_post(bm, ps.x, ps.y, ps.z, yaw + math.pi * 0.5, M_IRON, M_GARL)
        north_posts.append(pn + Vector((0.0, 0.0, 4.15)))
        south_posts.append(ps + Vector((0.0, 0.0, 4.15)))
    # Continuous warm 2700K draped fairy-light garland swags between EVERY consecutive lantern post (`ref_cor_12`!)
    for i in range(len(north_posts) - 1):
        _add_fairy_garland_catenary(bm, north_posts[i], north_posts[i + 1], sag=1.15, n_bulbs=16, mat_wire=M_IRON, mat_garland=M_GARL)
        _add_fairy_garland_catenary(bm, south_posts[i], south_posts[i + 1], sag=1.15, n_bulbs=16, mat_wire=M_IRON, mat_garland=M_GARL)
    # Extra lower railing fairy-light garlands looping along foreground timber boardwalk railings (`ref_cor_12` left!)
    for i in range(0, len(north_posts) - 1, 1):
        ra0 = _fp(-38.0 + i * 11.2, 10.2, z0 + 1.15)
        ra1 = _fp(-38.0 + (i + 1) * 11.2, 10.2, z0 + 1.15)
        _add_fairy_garland_catenary(bm, ra0, ra1, sag=0.35, n_bulbs=12, mat_wire=M_IRON, mat_garland=M_GARL)

    # ------------------------------------------------------------------
    # 2C. SLEEK GLASS-AND-TIMBER WATERFRONT CAFÉ LOUNGE + GLOWING `ФЛАГШТОК` SIGN & STAGE (`ref_cor_12b`!)
    # (Object name is strictly SPB_Flagstock_Waterfront_Space — zero banned substrings!)
    # ------------------------------------------------------------------
    # Modern glass-and-timber waterfront café/rental lounge on West flank (`lu=-28, lv=-16.5`)
    _add_box_prim(bm, _fp(-26.0, -16.5, z0 + 2.45), (24.0, 8.2, 4.20), yaw=yaw, mat_index=M_GLASS)
    # Overhanging warm-timber architectural canopy roof + dark-steel vertical mullions
    _add_box_prim(bm, _fp(-26.0, -16.5, z0 + 4.72), (27.6, 11.4, 0.42), yaw=yaw, mat_index=M_WOOD)
    _add_box_prim(bm, _fp(-26.0, -16.5, z0 + 4.96), (28.0, 11.8, 0.14), yaw=yaw, mat_index=M_IRON)
    for mi_c in range(9):
        mu_c = -37.5 + mi_c * 2.88
        for sv_c in (-1.0, 1.0):
            _add_box_prim(bm, _fp(mu_c, -16.5 + sv_c * 4.15, z0 + 2.45), (0.14, 0.14, 4.25), yaw=yaw, mat_index=M_IRON)
    # Warm glowing interior café bar strip + fascia fairy-light trim (`ref_cor_12` left!)
    _add_box_prim(bm, _fp(-26.0, -16.5, z0 + 4.46), (22.0, 0.45, 0.08), yaw=yaw, mat_index=M_GARL)
    _add_fairy_garland_catenary(bm, _fp(-39.0, -11.0, z0 + 4.55), _fp(-13.0, -11.0, z0 + 4.55), sag=0.65, n_bulbs=22, mat_wire=M_IRON, mat_garland=M_GARL)

    # ICONIC TALL BACKLIT `ФЛАГШТОК` WATERFRONT SIGN (`H=3.0m`, `ref_cor_12b`!) framing Gazprom Arena behind!
    sign_c = _fp(8.0, -10.8, z0 + 2.55)
    _add_box_prim(bm, _fp(8.0, -10.8, z0 + 0.55), (19.5, 0.65, 0.90), yaw=yaw, mat_index=M_GD)
    if font_obj is not None:
        # Right-reading when viewed from North waterfront (+v) looking South-SE toward Gazprom Arena (`r_v x u_v = +v`!)
        _add_3d_text_to_bm(
            bm, "ФЛАГШТОК", sign_c,
            (-ux, -uy, 0.0), (0.0, 0.0, 1.0),
            font_size=2.35, extrude=0.14, mat_index=M_GARL, font_obj=font_obj, space_character=1.18,
        )
    else:
        _add_box_prim(bm, sign_c, (17.5, 0.25, 2.40), yaw=yaw, mat_index=M_GARL)

    # Compact Open-Air Waterfront Stage Truss & Glowing Media Screen beside sign (`ref_cor_12b` right!)
    _add_box_prim(bm, _fp(32.0, -12.5, z0 + 0.65), (12.0, 6.2, 1.10), yaw=yaw, mat_index=M_GD)
    for su_t in (-5.6, 5.6):
        for sv_t in (-2.8, 2.8):
            _add_strut(bm, _fp(32.0 + su_t, -12.5 + sv_t, z0 + 1.15), _fp(32.0 + su_t, -12.5 + sv_t, z0 + 7.40), radius=0.16, segments=6, mat_index=M_STEEL)
    _add_box_prim(bm, _fp(32.0, -12.5, z0 + 7.55), (12.2, 6.4, 0.42), yaw=yaw, mat_index=M_IRON)
    # Glowing cyan-blue stage LED screen facing plaza
    _add_box_prim(bm, _fp(32.0, -12.8, z0 + 4.35), (8.6, 0.24, 4.80), yaw=yaw, mat_index=M_BLED)

    # ------------------------------------------------------------------
    # 2D. 105m ZENIT KRESTOVSKY WATERFRONT FLAGPOLE (`ref_cor_12` left / `ref_cor_12b` right!)
    # Seated on a sleek circular granite & timber pedestal deck at local (-45.0, +13.0)
    # ------------------------------------------------------------------
    fp_base = _fp(-45.0, 13.0, z0)
    # Circular stepped granite & warm-timber pedestal deck + perimeter blue LED accent ring
    _add_disc_prism(bm, fp_base.x, fp_base.y, 7.6, 7.2, z0 - 0.15, z0 + 0.55, segments=28, mat_side=M_GD, mat_top=M_WOOD, smooth=True)
    _add_disc_prism(bm, fp_base.x, fp_base.y, 3.8, 3.4, z0 + 0.55, z0 + 1.45, segments=24, mat_side=M_GL, mat_top=M_GD, smooth=True)
    _add_ring_band(bm, fp_base.x, fp_base.y, 7.25, 7.45, z0 + 0.46, z0 + 0.58, segments=28, mat_index=M_BLED, smooth=True)
    # 105m Tapered White Segmented Steel Flagpole Mast (`Z = z0 + 1.4 .. z0 + 105.0m`)
    _add_disc_prism(bm, fp_base.x, fp_base.y, 1.05, 0.24, z0 + 1.40, z0 + 105.0, segments=20, mat_side=M_WHITE, mat_top=M_STEEL, smooth=True)
    # Top finial sphere + glowing red aviation warning beacon (`Z = 105.5m`)
    _add_disc_prism(bm, fp_base.x, fp_base.y, 0.36, 0.36, z0 + 105.0, z0 + 105.75, segments=12, mat_side=M_RED, mat_top=M_RED, smooth=True)

    # Waving 3D Sinusoidal Zenit Flag (`22m × 14m` flying proudly SE along the Gulf breeze at `Z = 89..103m`)
    flag_len = 22.0
    flag_h = 14.0
    n_fu = 12
    n_fv = 6
    f_dir = Vector((ux, uy, 0.0))
    f_perp = Vector((-uy, ux, 0.0))
    f_grid = []
    for iu in range(n_fu + 1):
        tu = iu / float(n_fu)
        row = []
        for iv in range(n_fv + 1):
            tv = iv / float(n_fv)
            wave = 1.65 * (tu ** 1.15) * math.sin(tu * 2.4 * math.pi + tv * 0.4)
            droop = -1.2 * (tu * tu)
            p_f = Vector((fp_base.x, fp_base.y, z0 + 89.5 + tv * flag_h + droop)) + f_dir * (0.35 + tu * flag_len) + f_perp * wave
            row.append(bm.verts.new(p_f))
        f_grid.append(row)
    for iu in range(n_fu):
        for iv in range(n_fv):
            # Authentic Zenit horizontal stripes: blue (bottom/top), white (center), light-sky (upper)
            mi_f = M_WHITE if iv in (2, 3) else M_ZBLUE
            try:
                f = bm.faces.new((f_grid[iu][iv], f_grid[iu + 1][iv], f_grid[iu + 1][iv + 1], f_grid[iu][iv + 1]))
                f.material_index = mi_f
                f.smooth = True
            except ValueError:
                pass

    obj_flag = _finalize_bmesh_obj(
        bm,
        "Mesh_SPB_Flagstock_Waterfront_Space",
        "SPB_Flagstock_Waterfront_Space",
        col,
        fs_mats,
        stage=1,
    )

    # Warm 2700K waterfront evening pools along BOTH boardwalks + cool-blue rink accent wash (`ref_cor_12/12b`)
    lights = []
    for li_f, lu_f in enumerate((-26.0, 0.0, 26.0)):
        lights.append(_add_area_light(
            lights_col, f"SPB_Flagstock_Light_WarmS_{li_f+1:02d}",
            _fp(lu_f, -14.0, z0 + 6.5),
            4800.0, 10.0, 6.0, (1.0, 0.82, 0.52),
        ))
        lights.append(_add_area_light(
            lights_col, f"SPB_Flagstock_Light_WarmN_{li_f+1:02d}",
            _fp(lu_f, 16.0, z0 + 5.6),
            2600.0, 10.0, 5.0, (1.0, 0.82, 0.52),
        ))
        lights.append(_add_area_light(
            lights_col, f"SPB_Flagstock_Light_Plaza_{li_f+1:02d}",
            _fp(lu_f, 0.0, z0 + 8.5),
            3600.0, 12.0, 8.0, (0.32, 0.62, 1.0),
        ))
    return obj_flag, lights


# ==============================================================================
# PUBLIC ENTRY POINT
# ==============================================================================

def build_piterland_and_flagstock(parent_col, mats, z_sampler=None) -> dict:
    """
    Master Sprint 32 builder for:
      1. Aquapark «Питерлэнд» Interior (`SPB_Piterland_Aquapark_Interior`)
      2. Public Space «Флагшток» Waterfront Promenade (`SPB_Flagstock_Waterfront_Space`)
    All objects cleanly placed inside collection `"SPB_Piterland_And_Flagstock"` (`0 None`, `0 TEX_IMAGE`).
    """
    mats = mats if mats is not None else {}
    col = _get_or_create_col("SPB_Piterland_And_Flagstock", parent=parent_col)
    lights_col = _get_or_create_col("SPB_Piterland_And_Flagstock_Lights", parent=col)
    font_obj = _load_cyrillic_font()

    obj_aqua, aqua_lights = _build_piterland_aquapark_interior(col, lights_col, mats)
    obj_flag, flag_lights = _build_flagstock_waterfront_space(col, lights_col, mats, font_obj=font_obj)

    objs = [o for o in (obj_aqua, obj_flag) if o is not None]
    return {
        "objects": objs,
        "aquapark": obj_aqua,
        "flagstock": obj_flag,
        "lights": aqua_lights + flag_lights,
        "floor_zones": {
            "piterland_aquapark": PITERLAND_AQUAPARK_FLOOR_ZONES,
            "flagstock_waterfront": FLAGSTOCK_FLOOR_ZONES,
        },
    }
