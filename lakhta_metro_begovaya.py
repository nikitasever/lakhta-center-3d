"""
Lakhta Center Surroundings — St. Petersburg Metro Station "Begovaya" (Line 3)
=============================================================================
Constructs a flagship-detail 3D architectural ensemble for Saint Petersburg Metro
Station "Беговая" (Nevsko-Vasileostrovskaya Line 3, opened 26 May 2018) at the
exact surveyed OSM intersection of Ulitsa Savushkina x Turistskaya Ulitsa
(1382.7, 180.3), aligned along Savushkina's -14.57 deg azimuth:

1. Two Modern Glazed Ground Vestibule Pavilions (SW Pavilion #1 & NE Pavilion #2):
   - Stepped honed granite plinths, ADA ramps with stainless handrails.
   - Canted cantilevered titanium/dark-aluminum overhanging fascia roofs with
     brushed stainless trim ribs and recessed warm soffit LED cove lighting.
   - Frameless curtain glass walls (`begovaya_metro_glass`), aluminum mullions,
     interior structural glass wind-bracing fins, and 6 glass doors (3 IN, 3 OUT)
     with stainless push bars and backlit `ВХОД` / `ВЫХОД` transoms.
   - Full-width backlit Line 3 Emerald (`#009A49`) `"М  БЕГОВАЯ"` header friezes
     with extruded 3D glowing white Cyrillic typography on front & rear facades.
   - Rich visible interiors: honed granite lobby floors, tactile guidance strips,
     7-unit brushed-stainless & glass turnstile bank (`турникеты`), descending
     escalator pit with 3 parallel stepped escalators, ribbed aluminum combs,
     illuminated balustrades, and Begovaya's signature aviation "propeller"
     (`пропеллеры`) circular + radial blade pendant luminaires.
2. Four Underground Passageway Granite Staircase Portals (`сходы`):
   - Placed at exact OSM step coordinates around (1368.7, 175.9), (1363.4, 224.3),
     (1406.9, 213.1), and (1399.8, 185.7), clear of all vehicle carriageways.
   - 18 granite stair treads, cheek walls, 3 continuous stainless double handrails,
     tactile warning paving, and modern arched glazed steel-and-glass canopies.
3. Three Iconic Glowing Emerald `"М"` Totem Pylons (`5.8m` tall, Line 3),
   Two Modern Glass Savushkina Transit Stops (`остановки`), Three Illuminated
   Wayfinding Steles (`ПАРК 300-ЛЕТИЯ 450 М`, `ЛАХТА ЦЕНТР`, `ЯХТЕННЫЙ МОСТ`),
   and Granite Metro Plaza + South Pedestrian Avenue down to Y ~ +35m toward
   Park 300-letiya's north Trident entrance.

Exports:
    build_begovaya_metro_complex(parent_col, mats, z_sampler=None) -> list[bpy.types.Object]
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix


# ==============================================================================
# SURVEYED GEODETIC CONSTANTS (North-Up: +X=East, +Y=North, Tower=(0,0))
# ==============================================================================

BEGOVAYA_INTERSECTION_XY = (1382.7, 180.3)

# Savushkina St. alignment: (1301.2, 201.5) -> (1382.7, 180.3) -> (1476.3, 156.0)
SAVUSHKINA_YAW = math.atan2(156.0 - 201.5, 1476.3 - 1301.2)  # ~ -14.566 deg
SAV_UX = math.cos(SAVUSHKINA_YAW)
SAV_UY = math.sin(SAVUSHKINA_YAW)
SAV_VX = -SAV_UY
SAV_VY = SAV_UX

# Exact OSM staircase portal polylines (entry/top -> descent direction along Savushkina)
PORTAL_SPECS = [
    ("SW", (1352.12, 180.18), (1368.74, 175.91)),
    ("NW", (1363.38, 224.25), (1380.72, 219.82)),
    ("NE", (1427.61, 207.82), (1406.86, 213.12)),
    ("SE", (1419.95, 180.53), (1399.84, 185.68)),
]

# Pavilion centers (clear of Savushkina S/N carriageways, Turistskaya, and OSM blocks)
PAVILION_SPECS = [
    # (tag, center_xy, length_u, width_v, door_side_sign_v)
    # Pav 1 faces North (+v) toward Savushkina & Portal SW, and West/South plaza
    ("Pav1_SW", (1353.0, 158.0), 22.0, 11.5, +1.0),
    # Pav 2 faces South (-v) toward Savushkina & Portal NE
    ("Pav2_NE", (1416.0, 225.5), 22.0, 11.5, -1.0),
]

TOTEM_SPECS = [
    ("SW_Corner", (1365.5, 166.5), SAVUSHKINA_YAW),
    ("NE_Corner", (1402.0, 219.0), SAVUSHKINA_YAW),
    ("South_Approach", (1351.8, 98.0), SAVUSHKINA_YAW + math.pi * 0.5),
]

TRANSIT_STOP_SPECS = [
    # (tag, center_xy, yaw, face_sign_v)
    ("Savushkina_South", (1338.0, 184.8), SAVUSHKINA_YAW, +1.0),
    ("Savushkina_North", (1442.0, 201.5), SAVUSHKINA_YAW, -1.0),
]

STELE_SPECS = [
    ("SW_Plaza", (1358.5, 169.0), SAVUSHKINA_YAW),
    ("NE_Plaza", (1400.5, 216.0), SAVUSHKINA_YAW),
    ("South_Ave", (1346.5, 65.0), SAVUSHKINA_YAW + math.pi * 0.5),
]

WINDOWS_FONT_CANDIDATES = (
    r"C:\Windows\Fonts\segoeuib.ttf",
    r"C:\Windows\Fonts\arialbd.ttf",
    r"C:\Windows\Fonts\arial.ttf",
    r"C:\Windows\Fonts\calibrib.ttf",
)


# ==============================================================================
# COLLECTION, MATERIAL & TERRAIN HELPERS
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


def _terrain_z_at(x: float, y: float, z_sampler) -> float:
    if z_sampler is None:
        return 0.14
    try:
        z_val = z_sampler(x, y, exclude_peninsula=True)
    except TypeError:
        z_val = z_sampler(x, y)
    return float(z_val)


def _resolve_mat(
    mats,
    keys,
    fallback_name: str,
    base_color=(0.35, 0.36, 0.38, 1.0),
    metallic: float = 0.0,
    roughness: float = 0.55,
    transmission: float = 0.0,
    alpha: float = 1.0,
    ior: float = 1.45,
    coat: float = 0.0,
    emission_color=None,
    emission_strength: float = 0.0,
    register_key: str | None = None,
):
    """Safely resolves a procedural material from `mats` or builds a clean Principled BSDF fallback."""
    if mats is not None:
        for k in keys:
            m = mats.get(k)
            if m is not None:
                return m
    existing = bpy.data.materials.get(fallback_name)
    if existing is not None:
        if mats is not None and register_key and register_key not in mats:
            mats[register_key] = existing
        return existing

    mat = bpy.data.materials.new(fallback_name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (360, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (60, 0)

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
    if coat > 0.0:
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = coat
    if emission_color is not None:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = emission_color
        elif "Emission" in bsdf.inputs:
            bsdf.inputs["Emission"].default_value = emission_color
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission_strength

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    if mats is not None and register_key:
        mats[register_key] = mat
    return mat


def _finalize_bmesh_obj(bm, mesh_name: str, obj_name: str, col, materials, stage: int = 2):
    if len(bm.faces) == 0:
        bm.free()
        return None
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.get(mesh_name)
    if mesh is None:
        mesh = bpy.data.meshes.new(mesh_name)

    # Populate material slots BEFORE bm.to_mesh(mesh); calling materials.clear()
    # after bm.to_mesh resets every polygon's material_index to 0 in Blender!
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
# LOW-LEVEL BMESH GEOMETRY PRIMITIVES
# ==============================================================================

def _to_world(origin, ux, uy, vx, vy, lu, lv, lz):
    return (origin[0] + lu * ux + lv * vx, origin[1] + lu * uy + lv * vy, lz)


def _add_box_prim(bm, center, size_xyz, yaw=0.0, mat_index=0):
    """Emits an oriented rectangular prism directly into `bm`."""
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


def _add_tapered_prism(bm, center_xy, z0, z1, size_bot_xy, size_top_xy, yaw=0.0, mat_index=0, mat_top=None):
    """Emits a chamfered/canted tapered prism (e.g. overhanging sloped fascia roof or plinth)."""
    cx, cy = center_xy
    ca, sa = math.cos(yaw), math.sin(yaw)
    hxb, hyb = size_bot_xy[0] * 0.5, size_bot_xy[1] * 0.5
    hxt, hyt = size_top_xy[0] * 0.5, size_top_xy[1] * 0.5
    ux, uy = ca, sa
    vx, vy = -sa, ca
    vb = [
        bm.verts.new((cx - hxb * ux - hyb * vx, cy - hxb * uy - hyb * vy, z0)),
        bm.verts.new((cx + hxb * ux - hyb * vx, cy + hxb * uy - hyb * vy, z0)),
        bm.verts.new((cx + hxb * ux + hyb * vx, cy + hxb * uy + hyb * vy, z0)),
        bm.verts.new((cx - hxb * ux + hyb * vx, cy - hxb * uy + hyb * vy, z0)),
    ]
    vt = [
        bm.verts.new((cx - hxt * ux - hyt * vx, cy - hxt * uy - hyt * vy, z1)),
        bm.verts.new((cx + hxt * ux - hyt * vx, cy + hxt * uy - hyt * vy, z1)),
        bm.verts.new((cx + hxt * ux + hyt * vx, cy + hxt * uy + hyt * vy, z1)),
        bm.verts.new((cx - hxt * ux + hyt * vx, cy - hxt * uy + hyt * vy, z1)),
    ]
    t_idx = mat_index if mat_top is None else mat_top
    for i in range(4):
        inext = (i + 1) % 4
        try:
            f = bm.faces.new((vb[i], vb[inext], vt[inext], vt[i]))
            f.material_index = mat_index
        except ValueError:
            pass
    for verts, m_idx in ((tuple(vt), t_idx), (tuple(reversed(vb)), mat_index)):
        try:
            f = bm.faces.new(verts)
            f.material_index = m_idx
        except ValueError:
            pass


def _add_strut(bm, p0, p1, radius=0.06, segments=8, mat_index=0, r_top=None, smooth=False):
    """O(1) direct BMesh cylinder/frustum emitter (avoids O(N^2) bmesh.ops.create_cone scans)."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    diff = v1 - v0
    length = diff.length
    if length < 0.015:
        return
    axis = diff / length
    # Orthonormal basis (u_ax, v_ax) perpendicular to cylinder axis
    ref = Vector((0.0, 0.0, 1.0)) if abs(axis.z) < 0.92 else Vector((1.0, 0.0, 0.0))
    u_ax = axis.cross(ref).normalized()
    v_ax = axis.cross(u_ax).normalized()
    rad1 = float(radius)
    rad2 = rad1 if r_top is None else float(r_top)
    segs = max(3, int(segments))

    ring0 = []
    ring1 = []
    two_pi_n = (2.0 * math.pi) / segs
    for i in range(segs):
        ang = i * two_pi_n
        ca = math.cos(ang)
        sa = math.sin(ang)
        dx = u_ax.x * ca + v_ax.x * sa
        dy = u_ax.y * ca + v_ax.y * sa
        dz = u_ax.z * ca + v_ax.z * sa
        ring0.append(bm.verts.new((v0.x + dx * rad1, v0.y + dy * rad1, v0.z + dz * rad1)))
        ring1.append(bm.verts.new((v1.x + dx * rad2, v1.y + dy * rad2, v1.z + dz * rad2)))

    for i in range(segs):
        inext = (i + 1) % segs
        try:
            f = bm.faces.new((ring0[i], ring0[inext], ring1[inext], ring1[i]))
            f.material_index = mat_index
            if smooth:
                f.smooth = True
        except ValueError:
            pass
    # Cap both ends cleanly with outward-facing winding
    if rad1 > 1e-6:
        try:
            fb = bm.faces.new(tuple(reversed(ring0)))
            fb.material_index = mat_index
        except ValueError:
            pass
    if rad2 > 1e-6:
        try:
            ft = bm.faces.new(tuple(ring1))
            ft.material_index = mat_index
        except ValueError:
            pass


def _add_disc_prism(bm, cx, cy, r_bot, r_top, z_bot, z_top, segments=16, mat_side=0, mat_top=0, smooth=False):
    if z_top <= z_bot + 0.005:
        return
    vb = []
    vt = []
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
    for verts, m_idx in ((tuple(vt), mat_top), (tuple(reversed(vb)), mat_side)):
        try:
            f = bm.faces.new(verts)
            f.material_index = m_idx
        except ValueError:
            pass


def _add_extruded_strip(bm, pts, half_w, z_top_fn, z_bot_fn, mat_index=0, cap_ends=True):
    if len(pts) < 2:
        return
    left_top, right_top = [], []
    left_bot, right_bot = [], []
    n = len(pts)
    for i in range(n):
        x, y = pts[i]
        if i == 0:
            dx, dy = pts[1][0] - x, pts[1][1] - y
        elif i == n - 1:
            dx, dy = x - pts[n - 2][0], y - pts[n - 2][1]
        else:
            dx, dy = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1]
        ln = max(1e-4, math.hypot(dx, dy))
        nx, ny = (-dy / ln) * half_w, (dx / ln) * half_w
        zt = z_top_fn(x, y)
        zb = z_bot_fn(x, y, zt)
        left_top.append(bm.verts.new((x + nx, y + ny, zt)))
        right_top.append(bm.verts.new((x - nx, y - ny, zt)))
        left_bot.append(bm.verts.new((x + nx, y + ny, zb)))
        right_bot.append(bm.verts.new((x - nx, y - ny, zb)))

    for i in range(n - 1):
        for q in (
            (right_top[i], right_top[i + 1], left_top[i + 1], left_top[i]),
            (left_bot[i], left_bot[i + 1], left_top[i + 1], left_top[i]),
            (right_top[i], right_top[i + 1], right_bot[i + 1], right_bot[i]),
        ):
            try:
                f = bm.faces.new(q)
                f.material_index = mat_index
            except ValueError:
                pass
    if cap_ends:
        for cap in (
            (left_bot[0], left_top[0], right_top[0], right_bot[0]),
            (right_bot[-1], right_top[-1], left_top[-1], left_bot[-1]),
        ):
            try:
                f = bm.faces.new(cap)
                f.material_index = mat_index
            except ValueError:
                pass


def _load_cyrillic_font():
    for path in WINDOWS_FONT_CANDIDATES:
        if os.path.exists(path):
            try:
                return bpy.data.fonts.load(path, check_existing=True)
            except Exception:
                pass
    return None


def _add_3d_text_to_bm(
    bm,
    text_str: str,
    center_xyz,
    right_vec,
    up_vec,
    font_size: float = 0.55,
    extrude: float = 0.025,
    mat_index: int = 0,
    font_obj=None,
    align_x: str = "CENTER",
    align_y: str = "CENTER",
    space_character: float = 1.0,
):
    """Renders crisp 3D extruded Cyrillic/Latin typography into `bm` with zero leftover datablocks."""
    r_v = Vector(right_vec).normalized()
    u_v = Vector(up_vec).normalized()
    n_v = r_v.cross(u_v).normalized()
    u_v = n_v.cross(r_v).normalized()

    rot_mat = Matrix((
        (r_v.x, u_v.x, n_v.x, center_xyz[0]),
        (r_v.y, u_v.y, n_v.y, center_xyz[1]),
        (r_v.z, u_v.z, n_v.z, center_xyz[2]),
        (0.0, 0.0, 0.0, 1.0),
    ))

    curve = bpy.data.curves.new("_TmpBegovayaTextCurve", type="FONT")
    curve.body = text_str
    curve.size = font_size
    curve.extrude = extrude
    curve.resolution_u = 3
    curve.align_x = align_x
    curve.align_y = align_y
    curve.space_character = space_character
    if font_obj is not None:
        curve.font = font_obj

    tmp_obj = bpy.data.objects.new("_TmpBegovayaTextObj", curve)
    bpy.context.scene.collection.objects.link(tmp_obj)
    tmp_mesh = None
    try:
        depsgraph = bpy.context.evaluated_depsgraph_get()
        tmp_mesh = bpy.data.meshes.new_from_object(tmp_obj.evaluated_get(depsgraph))
        if tmp_mesh and len(tmp_mesh.polygons) > 0:
            bm_tmp = bmesh.new()
            bm_tmp.from_mesh(tmp_mesh)
            bmesh.ops.transform(bm_tmp, matrix=rot_mat, verts=bm_tmp.verts)
            vert_map = {}
            for v in bm_tmp.verts:
                vert_map[v.index] = bm.verts.new(v.co)
            for f in bm_tmp.faces:
                try:
                    nf = bm.faces.new([vert_map[v.index] for v in f.verts])
                    nf.material_index = mat_index
                except ValueError:
                    pass
            bm_tmp.free()
    finally:
        bpy.data.objects.remove(tmp_obj, do_unlink=True)
        bpy.data.curves.remove(curve)
        if tmp_mesh is not None:
            bpy.data.meshes.remove(tmp_mesh)


# ==============================================================================
# ARCHITECTURAL COMPONENT BUILDERS
# ==============================================================================

def _build_pavilion(
    tag: str,
    center_xy,
    length_u: float,
    width_v: float,
    door_side_v: float,
    z_gnd: float,
    bm_struct,
    bm_glass,
    bm_led,
    font_obj,
    mat_struct_idx: dict,
    mat_glass_idx: dict,
    mat_led_idx: dict,
):
    """
    Builds one complete Metro "Begovaya" Ground Vestibule Pavilion:
    - Stepped granite plinth + ADA ramp & stainless rails
    - Frameless curtain glazing + aluminum mullions + structural glass fins
    - 6 entrance/exit glass doors (3 IN, 3 OUT) with stainless push bars
    - Canted overhanging titanium-aluminum fascia roof + warm soffit cove LEDs
    - Full-width backlit Line 3 Emerald `"М  БЕГОВАЯ"` frieze (front & rear)
    - Detailed interior: honed granite floor, tactile strip, 7 turnstiles,
      descending 3-lane escalator tunnel w/ steps & combs, and 6 aviation
      "propeller" (`пропеллеры`) pendant luminaires.
    """
    cx, cy = center_xy
    ux, uy = SAV_UX, SAV_UY
    vx, vy = SAV_VX, SAV_VY
    yaw = SAVUSHKINA_YAW

    m_gran_dark = mat_struct_idx["granite_dark"]
    m_gran_light = mat_struct_idx["granite_light"]
    m_mullion = mat_struct_idx["mullion"]
    m_steel = mat_struct_idx["steel"]
    m_rubber = mat_struct_idx["rubber"]
    m_tactile = mat_struct_idx["tactile"]

    m_glass = mat_glass_idx["glass"]

    m_green = mat_led_idx["green_led"]
    m_sign_bg = mat_led_idx["sign_bg"]
    m_white = mat_led_idx["white_led"]
    m_cove = mat_led_idx["cove_led"]
    m_prop = mat_led_idx["prop_led"]

    z_plaza = z_gnd + 0.105
    z_floor = z_gnd + 0.42  # Vestibule interior honed granite floor (+0.315m above plaza)

    # 1. Stepped Granite Plinth & Entry Steps + ADA Ramp
    _add_tapered_prism(
        bm_struct,
        (cx, cy),
        z_gnd - 0.15,
        z_floor,
        (length_u + 1.4, width_v + 1.4),
        (length_u + 0.5, width_v + 0.5),
        yaw=yaw,
        mat_index=m_gran_dark,
        mat_top=m_gran_light,
    )
    # Two broad entry steps on the main facade (`door_side_v`)
    for step_i, (s_off, s_h) in enumerate(((width_v * 0.5 + 0.72, 0.16), (width_v * 0.5 + 0.42, 0.30))):
        sx, sy, _ = _to_world((cx, cy), ux, uy, vx, vy, 0.0, door_side_v * s_off, 0.0)
        _add_box_prim(bm_struct, (sx, sy, z_plaza + s_h * 0.5), (14.4, 0.55, s_h), yaw=yaw, mat_index=m_gran_light)

    # Side dark polished granite triangular wedge plinth cheek walls framing front facade (`ref_g_06`!)
    for su_w in (-1.0, 1.0):
        wx_p, wy_p, _ = _to_world((cx, cy), ux, uy, vx, vy, su_w * (length_u * 0.5 + 0.16), door_side_v * (width_v * 0.15), 0.0)
        _add_box_prim(bm_struct, (wx_p, wy_p, z_floor + 0.92), (0.36, width_v * 0.76, 1.84), yaw=yaw, mat_index=m_gran_dark)
        _add_box_prim(bm_struct, (wx_p, wy_p, z_floor + 1.86), (0.42, width_v * 0.78, 0.08), yaw=yaw, mat_index=m_steel)
        # Flanking granite cube trash bins beside entry threshold (`ref_g_06`!)
        tbx, tby, _ = _to_world((cx, cy), ux, uy, vx, vy, su_w * 7.25, door_side_v * (width_v * 0.5 + 0.52), 0.0)
        _add_box_prim(bm_struct, (tbx, tby, z_plaza + 0.42), (0.52, 0.52, 0.84), yaw=yaw, mat_index=m_gran_dark)
        _add_box_prim(bm_struct, (tbx, tby, z_plaza + 0.85), (0.46, 0.46, 0.04), yaw=yaw, mat_index=m_steel)

    # Side ADA wheelchair ramp along West end (`u = -length_u*0.5 - 0.85`)
    ramp_u = -length_u * 0.5 - 0.85
    for ri in range(6):
        t0 = ri / 6.0
        rv = door_side_v * (width_v * 0.5 - 0.5 - t0 * 4.5)
        rx, ry, _ = _to_world((cx, cy), ux, uy, vx, vy, ramp_u, rv, 0.0)
        rz_top = z_plaza + 0.04 + t0 * (z_floor - z_plaza - 0.04)
        _add_box_prim(bm_struct, (rx, ry, 0.5 * (z_plaza + rz_top)), (1.35, 0.80, rz_top - z_plaza), yaw=yaw, mat_index=m_gran_light)
    # Stainless ADA ramp railing
    r_p0 = _to_world((cx, cy), ux, uy, vx, vy, ramp_u - 0.58, door_side_v * (width_v * 0.5 - 0.4), z_plaza + 0.92)
    r_p1 = _to_world((cx, cy), ux, uy, vx, vy, ramp_u - 0.58, door_side_v * (width_v * 0.5 - 5.0), z_floor + 0.92)
    _add_strut(bm_struct, r_p0, r_p1, radius=0.032, segments=8, mat_index=m_steel)
    for k in range(4):
        tk = k / 3.0
        px = r_p0[0] + tk * (r_p1[0] - r_p0[0])
        py = r_p0[1] + tk * (r_p1[1] - r_p0[1])
        pz = r_p0[2] + tk * (r_p1[2] - r_p0[2])
        _add_strut(bm_struct, (px, py, pz - 0.92), (px, py, pz), radius=0.025, segments=6, mat_index=m_steel)

    # 2. Interior Honed Granite Floor, Tactile Path & Recessed Escalator Tunnel Pit
    # Front vestibule zone (`v` toward `door_side_v`), turnstile line at `v = -0.4 * door_side_v`,
    # Escalator descent pit in rear half (`v` toward `-door_side_v * 2.5`)
    pit_cx, pit_cy, _ = _to_world((cx, cy), ux, uy, vx, vy, 0.0, -door_side_v * 2.5, 0.0)
    pit_len_u = 10.6
    pit_wid_v = 4.6
    # Granite floor border & tactile guidance strip from doors to turnstiles
    tact_x, tact_y, _ = _to_world((cx, cy), ux, uy, vx, vy, 0.0, door_side_v * 3.1, 0.0)
    _add_box_prim(bm_struct, (tact_x, tact_y, z_floor + 0.012), (10.5, 0.45, 0.024), yaw=yaw, mat_index=m_tactile)
    # Dark granite curb framing escalator pit
    _add_box_prim(bm_struct, (pit_cx, pit_cy, z_floor + 0.02), (pit_len_u + 0.6, pit_wid_v + 0.6, 0.05), yaw=yaw, mat_index=m_gran_dark)
    # Dark descending tunnel well walls (opening seamlessly down into Z=-5.5m underground concourse)
    for s_side in (-1.0, 1.0):
        wx, wy, _ = _to_world((pit_cx, pit_cy), ux, uy, vx, vy, s_side * (pit_len_u * 0.5 + 0.15), 0.0, 0.0)
        _add_box_prim(bm_struct, (wx, wy, 0.5 * (z_floor - 5.50)), (0.28, pit_wid_v + 0.4, z_floor + 5.50), yaw=yaw, mat_index=m_gran_dark)
    bx, by, _ = _to_world((pit_cx, pit_cy), ux, uy, vx, vy, 0.0, -door_side_v * (pit_wid_v * 0.5 + 0.15), 0.0)
    _add_box_prim(bm_struct, (bx, by, 0.5 * (z_floor - 5.50)), (pit_len_u + 0.6, 0.28, z_floor + 5.50), yaw=yaw, mat_index=m_gran_dark)

    # 3 Parallel Descending Escalators inside pit descending directly into Z=-5.5m concourse
    esc_u0 = 4.0
    esc_u1 = -4.5
    esc_z0 = z_floor + 0.04
    esc_z1 = -5.45
    esc_lanes_v = (-1.45, 0.0, 1.45)
    for lv in esc_lanes_v:
        # Sloped escalator truss spine & ribbed comb plates at top/bottom
        p_top = _to_world((pit_cx, pit_cy), ux, uy, vx, vy, esc_u0, lv, esc_z0 - 0.18)
        p_bot = _to_world((pit_cx, pit_cy), ux, uy, vx, vy, esc_u1, lv, esc_z1 - 0.18)
        _add_strut(bm_struct, p_top, p_bot, radius=0.38, segments=4, mat_index=m_mullion)
        # Top & bottom ribbed aluminum comb plates
        comb_tx, comb_ty, _ = _to_world((pit_cx, pit_cy), ux, uy, vx, vy, esc_u0 + 0.55, lv, esc_z0 + 0.015)
        _add_box_prim(bm_struct, (comb_tx, comb_ty, esc_z0 + 0.015), (0.95, 1.02, 0.03), yaw=yaw, mat_index=m_steel)
        for rib in range(-4, 5):
            rx, ry, _ = _to_world((comb_tx, comb_ty), ux, uy, vx, vy, 0.0, rib * 0.10, 0.0)
            _add_box_prim(bm_struct, (rx, ry, esc_z0 + 0.032), (0.75, 0.025, 0.014), yaw=yaw, mat_index=m_mullion)
        # 26 individual stepped aluminum escalator treads descending cleanly
        n_steps = 26
        for si in range(n_steps):
            ts = (si + 0.5) / n_steps
            su = esc_u0 + ts * (esc_u1 - esc_u0)
            sz = esc_z0 + ts * (esc_z1 - esc_z0)
            sx_s, sy_s, _ = _to_world((pit_cx, pit_cy), ux, uy, vx, vy, su, lv, sz)
            _add_box_prim(bm_struct, (sx_s, sy_s, sz), (0.31, 0.96, 0.14), yaw=yaw, mat_index=m_steel)

    # 4 Escalator Balustrade Dividers (brushed stainless deck + glass skirt + black handrail + cove LED)
    for bv in (-2.08, -0.725, 0.725, 2.08):
        p_b0 = _to_world((pit_cx, pit_cy), ux, uy, vx, vy, esc_u0 + 0.9, bv, esc_z0 + 0.96)
        p_b1 = _to_world((pit_cx, pit_cy), ux, uy, vx, vy, esc_u1 - 0.5, bv, esc_z1 + 0.96)
        # Brushed stainless lower balustrade skirt
        _add_strut(
            bm_struct,
            (p_b0[0], p_b0[1], p_b0[2] - 0.65),
            (p_b1[0], p_b1[1], p_b1[2] - 0.65),
            radius=0.11,
            segments=6,
            mat_index=m_steel,
        )
        # Black rubber moving handrail
        _add_strut(bm_struct, p_b0, p_b1, radius=0.055, segments=8, mat_index=m_rubber)
        # Glass balustrade panel between skirt & handrail
        _add_strut(
            bm_glass,
            (p_b0[0], p_b0[1], p_b0[2] - 0.30),
            (p_b1[0], p_b1[1], p_b1[2] - 0.30),
            radius=0.025,
            segments=4,
            mat_index=m_glass,
        )
        # Glowing emerald/warm handrail cove strip
        _add_strut(
            bm_led,
            (p_b0[0], p_b0[1], p_b0[2] - 0.12),
            (p_b1[0], p_b1[1], p_b1[2] - 0.12),
            radius=0.018,
            segments=4,
            mat_index=m_green,
        )

    # 3. Turnstile Bank (`турникеты`, 7 brushed-stainless & glass-paddle units)
    turn_v = door_side_v * 1.15
    for ti in range(7):
        tu = -4.2 + ti * 1.40
        tx, ty, _ = _to_world((cx, cy), ux, uy, vx, vy, tu, turn_v, 0.0)
        # Stainless rounded housing
        _add_box_prim(bm_struct, (tx, ty, z_floor + 0.50), (0.24, 1.18, 1.00), yaw=yaw, mat_index=m_steel)
        # Dark top card-reader deck
        _add_box_prim(bm_struct, (tx, ty, z_floor + 1.02), (0.22, 1.10, 0.04), yaw=yaw, mat_index=m_mullion)
        # Glowing green LED status indicator pad
        gx, gy, _ = _to_world((tx, ty), ux, uy, vx, vy, 0.0, door_side_v * 0.44, 0.0)
        _add_box_prim(bm_led, (gx, gy, z_floor + 1.045), (0.14, 0.16, 0.02), yaw=yaw, mat_index=m_green)
        # Glass swing barrier paddles between housings
        if ti < 6:
            px, py, _ = _to_world((cx, cy), ux, uy, vx, vy, tu + 0.70, turn_v, 0.0)
            _add_box_prim(bm_glass, (px, py, z_floor + 0.58), (1.08, 0.025, 0.72), yaw=yaw, mat_index=m_glass)

    # 4. Curtain Glass Facade, Aluminum Mullions, Glass Fins & 6 Glass Entrance/Exit Doors
    h_wall_back = 4.85
    h_wall_front = 5.25  # Slightly canted higher on the main entrance side
    z_mull_top = z_floor + 4.90

    # Vertical perimeter aluminum mullions around pavilion perimeter
    half_u = length_u * 0.5
    half_v = width_v * 0.5
    # Back wall (`-door_side_v * half_v`): glazed bays between structural mullions
    n_u_bays = 10
    for i in range(n_u_bays + 1):
        lu = -half_u + i * (length_u / n_u_bays)
        # Back wall mullion + glass fin
        mx_b, my_b, _ = _to_world((cx, cy), ux, uy, vx, vy, lu, -door_side_v * half_v, 0.0)
        _add_box_prim(bm_struct, (mx_b, my_b, z_floor + h_wall_back * 0.5), (0.14, 0.22, h_wall_back), yaw=yaw, mat_index=m_mullion)
        if 1 <= i <= n_u_bays - 1:
            fx_b, fy_b, _ = _to_world((cx, cy), ux, uy, vx, vy, lu, -door_side_v * (half_v - 0.35), 0.0)
            _add_box_prim(bm_glass, (fx_b, fy_b, z_floor + h_wall_back * 0.5), (0.04, 0.45, h_wall_back - 0.1), yaw=yaw, mat_index=m_glass)

    # Back wall glass panels + horizontal transom
    gx_bk, gy_bk, _ = _to_world((cx, cy), ux, uy, vx, vy, 0.0, -door_side_v * half_v, 0.0)
    _add_box_prim(bm_glass, (gx_bk, gy_bk, z_floor + h_wall_back * 0.5), (length_u - 0.2, 0.04, h_wall_back - 0.1), yaw=yaw, mat_index=m_glass)
    _add_box_prim(bm_struct, (gx_bk, gy_bk, z_floor + 3.10), (length_u, 0.18, 0.12), yaw=yaw, mat_index=m_mullion)

    # Side walls (`±half_u`)
    n_v_bays = 5
    for su in (-1.0, 1.0):
        sx_w, sy_w, _ = _to_world((cx, cy), ux, uy, vx, vy, su * half_u, 0.0, 0.0)
        _add_box_prim(bm_glass, (sx_w, sy_w, z_floor + 2.50), (0.04, width_v - 0.2, 4.90), yaw=yaw, mat_index=m_glass)
        _add_box_prim(bm_struct, (sx_w, sy_w, z_floor + 3.10), (0.18, width_v, 0.12), yaw=yaw, mat_index=m_mullion)
        for j in range(1, n_v_bays):
            lv = -half_v + j * (width_v / n_v_bays)
            mx_s, my_s, _ = _to_world((cx, cy), ux, uy, vx, vy, su * half_u, lv, 0.0)
            _add_box_prim(bm_struct, (mx_s, my_s, z_floor + 2.50), (0.22, 0.14, 5.0), yaw=yaw, mat_index=m_mullion)

    # Front Entrance Wall (`+door_side_v * half_v`):
    # Center 12.6m bay houses 6 Glass Doors (3 IN `ВХОД` + 3 OUT `ВЫХОД`) + stainless portal;
    # Left & Right 4.7m wing bays are full-height curtain glass!
    for wing_u in (-half_u + 2.35, half_u - 2.35):
        wx_f, wy_f, _ = _to_world((cx, cy), ux, uy, vx, vy, wing_u, door_side_v * half_v, 0.0)
        _add_box_prim(bm_glass, (wx_f, wy_f, z_floor + h_wall_front * 0.5), (4.60, 0.04, h_wall_front - 0.1), yaw=yaw, mat_index=m_glass)
        _add_box_prim(bm_struct, (wx_f, wy_f, z_floor + 3.10), (4.70, 0.18, 0.12), yaw=yaw, mat_index=m_mullion)

    # Central 6-door vestibule portal frame (`u in [-6.3, +6.3]`)
    door_bay_w = 12.6
    door_h = 2.48
    # Upper transom glazing above doors (`z_floor + 2.55` to `z_floor + h_wall_front`)
    dx_tr, dy_tr, _ = _to_world((cx, cy), ux, uy, vx, vy, 0.0, door_side_v * half_v, 0.0)
    _add_box_prim(bm_glass, (dx_tr, dy_tr, z_floor + 3.85), (door_bay_w, 0.04, h_wall_front - 2.65), yaw=yaw, mat_index=m_glass)
    # Brushed stainless door header transom beam
    _add_box_prim(bm_struct, (dx_tr, dy_tr, z_floor + door_h + 0.10), (door_bay_w + 0.3, 0.24, 0.22), yaw=yaw, mat_index=m_steel)

    # 6 Individual Glass Doors (3 left = ВЫХОД, 3 right = ВХОД) with stainless stiles & push bars
    for di in range(7):
        du = -6.3 + di * 2.1
        mx_d, my_d, _ = _to_world((cx, cy), ux, uy, vx, vy, du, door_side_v * half_v, 0.0)
        _add_box_prim(bm_struct, (mx_d, my_d, z_floor + h_wall_front * 0.5), (0.14, 0.24, h_wall_front), yaw=yaw, mat_index=m_steel)
        if di < 6:
            leaf_u = du + 1.05
            # Slightly crack open door #4 (`di == 3`) by 10 deg for architectural liveliness
            leaf_yaw = yaw + (math.radians(10.0) if di == 3 else 0.0)
            lx_d, ly_d, _ = _to_world((cx, cy), ux, uy, vx, vy, leaf_u, door_side_v * half_v, 0.0)
            # Glass leaf
            _add_box_prim(bm_glass, (lx_d, ly_d, z_floor + door_h * 0.5 + 0.08), (1.88, 0.035, door_h - 0.22), yaw=leaf_yaw, mat_index=m_glass)
            # Stainless top/bottom rails
            _add_box_prim(bm_struct, (lx_d, ly_d, z_floor + 0.09), (1.90, 0.07, 0.16), yaw=leaf_yaw, mat_index=m_steel)
            _add_box_prim(bm_struct, (lx_d, ly_d, z_floor + door_h - 0.04), (1.90, 0.07, 0.10), yaw=leaf_yaw, mat_index=m_steel)
            # Brushed stainless horizontal push bar (both sides of door)
            for p_side in (-0.065, 0.065):
                pb_x = lx_d - math.sin(leaf_yaw) * p_side
                pb_y = ly_d + math.cos(leaf_yaw) * p_side
                _add_box_prim(bm_struct, (pb_x, pb_y, z_floor + 1.08), (1.58, 0.04, 0.04), yaw=leaf_yaw, mat_index=m_steel)
            # Crisp bright yellow horizontal safety bar across every entry glass door (`ref_g_06`!)
            yb_x = lx_d + door_side_v * vx * 0.025
            yb_y = ly_d + door_side_v * vy * 0.025
            _add_box_prim(bm_struct, (yb_x, yb_y, z_floor + 1.24), (1.66, 0.028, 0.14), yaw=leaf_yaw, mat_index=m_tactile)

    # Cantilevered Structural Glass Entrance Awning on Brushed-Stainless Outrigger Brackets (`ref_g_06`!)
    awn_d = 2.15
    awn_w = door_bay_w + 1.2
    z_awn = z_floor + door_h + 0.68
    ax_c, ay_c, _ = _to_world((cx, cy), ux, uy, vx, vy, 0.0, door_side_v * (half_v + awn_d * 0.5), 0.0)
    _add_box_prim(bm_glass, (ax_c, ay_c, z_awn), (awn_w, awn_d, 0.045), yaw=yaw, mat_index=m_glass)
    _add_box_prim(bm_struct, (ax_c, ay_c, z_awn - 0.04), (awn_w + 0.12, 0.10, 0.09), yaw=yaw, mat_index=m_steel)
    # Front fascia lip of glass awning
    af_x, af_y, _ = _to_world((cx, cy), ux, uy, vx, vy, 0.0, door_side_v * (half_v + awn_d), 0.0)
    _add_box_prim(bm_struct, (af_x, af_y, z_awn), (awn_w + 0.14, 0.10, 0.11), yaw=yaw, mat_index=m_steel)
    # 4 Brushed-Stainless Cantilever Outrigger Brackets + Diagonal Tension Tie-Rods (`ref_g_06`!)
    for bu_a in (-5.8, -2.0, 2.0, 5.8):
        p_w0 = _to_world((cx, cy), ux, uy, vx, vy, bu_a, door_side_v * half_v, z_awn - 0.04)
        p_w1 = _to_world((cx, cy), ux, uy, vx, vy, bu_a, door_side_v * (half_v + awn_d), z_awn - 0.04)
        p_tie = _to_world((cx, cy), ux, uy, vx, vy, bu_a, door_side_v * half_v, z_awn + 1.18)
        _add_strut(bm_struct, p_w0, p_w1, radius=0.048, segments=6, mat_index=m_steel)
        _add_strut(bm_struct, p_tie, p_w1, radius=0.022, segments=6, mat_index=m_steel)
    # Under-awning twin CCTV security cameras
    for cu_b in (-6.1, 6.1):
        c_top = _to_world((cx, cy), ux, uy, vx, vy, cu_b, door_side_v * (half_v + 1.55), z_awn - 0.06)
        c_bot = _to_world((cx, cy), ux, uy, vx, vy, cu_b, door_side_v * (half_v + 1.55), z_awn - 0.42)
        _add_strut(bm_struct, c_top, c_bot, radius=0.018, segments=6, mat_index=m_steel)
        _add_box_prim(bm_struct, c_bot, (0.12, 0.30, 0.11), yaw=yaw, mat_index=m_gran_light)
    # Compact white square SPb Metro "M" cube mounted cleanly above cantilevered awning (`ref_g_06`!)
    mc_x, mc_y, _ = _to_world((cx, cy), ux, uy, vx, vy, 0.0, door_side_v * (half_v + 0.42), 0.0)
    z_mc = z_awn + 0.92
    _add_box_prim(bm_struct, (mc_x, mc_y, z_mc), (0.86, 0.86, 0.86), yaw=yaw, mat_index=m_gran_light)
    if font_obj is not None:
        r_vec_m = (-door_side_v * ux, -door_side_v * uy, 0.0)
        _add_3d_text_to_bm(
            bm_led,
            "М",
            (mc_x + door_side_v * vx * 0.45, mc_y + door_side_v * vy * 0.45, z_mc),
            r_vec_m,
            (0.0, 0.0, 1.0),
            font_size=0.52,
            extrude=0.018,
            mat_index=m_sign_bg,
            font_obj=font_obj,
        )

    # Rounded БЕГОВАЯ / BEGOVAYA green-accented header pill + ВХОД / ВЫХОД transom bars (`ref_g_06`!)
    for grp_u, grp_label, bg_col, txt_col in (
        (-4.20, "ВЫХОД", m_sign_bg, m_white),
        (0.00, "БЕГОВАЯ • BEGOVAYA", m_sign_bg, m_white),
        (4.20, "ВХОД", m_sign_bg, m_white),
    ):
        bw_g = 4.6 if grp_u == 0.0 else 3.2
        px_g, py_g, _ = _to_world((cx, cy), ux, uy, vx, vy, grp_u, door_side_v * (half_v + 0.13), 0.0)
        _add_box_prim(bm_led, (px_g, py_g, z_floor + door_h + 0.14), (bw_g, 0.06, 0.30), yaw=yaw, mat_index=bg_col)
        _add_box_prim(bm_led, (px_g, py_g, z_floor + door_h + 0.30), (bw_g, 0.065, 0.035), yaw=yaw, mat_index=m_green)
        if font_obj is not None:
            r_vec = (-door_side_v * ux, -door_side_v * uy, 0.0)
            _add_3d_text_to_bm(
                bm_led,
                grp_label,
                (px_g + door_side_v * vx * 0.048, py_g + door_side_v * vy * 0.048, z_floor + door_h + 0.14),
                r_vec,
                (0.0, 0.0, 1.0),
                font_size=0.16 if grp_u == 0.0 else 0.18,
                extrude=0.016,
                mat_index=txt_col,
                font_obj=font_obj,
            )

    # 5. Begovaya's Signature Aviation "Propeller" (`пропеллеры`) Ceiling Pendant Lights
    # 3 x 2 grid suspended inside pavilion ceiling (`z = z_floor + 4.35..4.68`)
    for pu in (-6.8, 0.0, 6.8):
        for pv in (-2.4, 2.4):
            px_p, py_p, _ = _to_world((cx, cy), ux, uy, vx, vy, pu, pv, 0.0)
            z_hub = z_floor + 4.38
            # Central brushed stainless drum hub + suspension rods
            _add_disc_prism(bm_struct, px_p, py_p, 0.38, 0.34, z_hub, z_hub + 0.22, segments=16, mat_side=m_steel, mat_top=m_mullion)
            _add_strut(bm_struct, (px_p, py_p, z_hub + 0.20), (px_p, py_p, z_floor + 5.05), radius=0.025, segments=6, mat_index=m_steel)
            # Outer circular brushed aluminum ring (`R=1.18m`, 16 chord segments)
            ring_r = 1.18
            n_seg = 16
            for si in range(n_seg):
                a0 = 2.0 * math.pi * si / n_seg
                a1 = 2.0 * math.pi * ((si + 1) % n_seg) / n_seg
                p0 = (px_p + ring_r * math.cos(a0), py_p + ring_r * math.sin(a0), z_hub + 0.08)
                p1 = (px_p + ring_r * math.cos(a1), py_p + ring_r * math.sin(a1), z_hub + 0.08)
                _add_strut(bm_struct, p0, p1, radius=0.045, segments=6, mat_index=m_steel)
                # Glowing circular luminaire underside diffuser ring
                _add_strut(bm_led, (p0[0], p0[1], z_hub + 0.02), (p1[0], p1[1], z_hub + 0.02), radius=0.032, segments=5, mat_index=m_prop)
            # 3 Swept Aerodynamic Propeller Blades radiating from hub
            for bi in range(3):
                ang_b = yaw + bi * (2.0 * math.pi / 3.0) + 0.35
                bx_m = px_p + 0.68 * math.cos(ang_b)
                by_m = py_p + 0.68 * math.sin(ang_b)
                _add_box_prim(bm_struct, (bx_m, by_m, z_hub + 0.09), (0.98, 0.22, 0.055), yaw=ang_b, mat_index=m_steel)
                _add_box_prim(bm_led, (bx_m, by_m, z_hub + 0.045), (0.94, 0.17, 0.035), yaw=ang_b, mat_index=m_prop)

    # 6. Canted Cantilevered Titanium-Aluminum Roof & Backlit "М  БЕГОВАЯ" Header Frieze
    roof_u = length_u + 3.4   # 25.4m
    roof_v = width_v + 3.6    # 15.1m (2.0m overhang on front/back)
    z_roof_bot = z_floor + 4.92
    z_roof_top = z_floor + 6.18
    # Main overhanging fascia deck (tapered outward upward silhouette!)
    _add_tapered_prism(
        bm_struct,
        (cx, cy),
        z_roof_bot,
        z_roof_top,
        (roof_u - 0.8, roof_v - 0.8),
        (roof_u, roof_v),
        yaw=yaw,
        mat_index=m_mullion,
        mat_top=m_gran_dark,
    )
    # Brushed stainless roof edge perimeter ribs + sculpted clerestory louver crown
    for rz in (z_roof_bot + 0.06, z_roof_top - 0.06):
        for sv_e in (-1.0, 1.0):
            ex, ey, _ = _to_world((cx, cy), ux, uy, vx, vy, 0.0, sv_e * (roof_v * 0.5 - 0.15), 0.0)
            _add_box_prim(bm_struct, (ex, ey, rz), (roof_u + 0.08, 0.12, 0.09), yaw=yaw, mat_index=m_steel)
        for su_e in (-1.0, 1.0):
            ex, ey, _ = _to_world((cx, cy), ux, uy, vx, vy, su_e * (roof_u * 0.5 - 0.15), 0.0, 0.0)
            _add_box_prim(bm_struct, (ex, ey, rz), (0.12, roof_v + 0.08, 0.09), yaw=yaw, mat_index=m_steel)
    # Recessed rooftop architectural skylight monitor & transverse titanium ribs
    _add_tapered_prism(
        bm_struct, (cx, cy), z_roof_top, z_roof_top + 0.34,
        (14.8, 5.4), (14.2, 4.8), yaw=yaw, mat_index=m_mullion, mat_top=m_steel,
    )
    _add_box_prim(bm_glass, (cx, cy, z_roof_top + 0.18), (14.4, 5.0, 0.24), yaw=yaw, mat_index=m_glass)
    for rib_u in (-10.0, -6.5, -3.2, 0.0, 3.2, 6.5, 10.0):
        rx_r, ry_r, _ = _to_world((cx, cy), ux, uy, vx, vy, rib_u, 0.0, 0.0)
        _add_box_prim(bm_struct, (rx_r, ry_r, z_roof_top + 0.04), (0.18, roof_v - 0.4, 0.08), yaw=yaw, mat_index=m_steel)

    # Recessed Warm Soffit LED Strip Lights around underside of roof overhang
    for sv_c in (-1.0, 1.0):
        sx_c, sy_c, _ = _to_world((cx, cy), ux, uy, vx, vy, 0.0, sv_c * (half_v + 1.05), 0.0)
        _add_box_prim(bm_led, (sx_c, sy_c, z_roof_bot - 0.015), (roof_u - 1.4, 0.14, 0.04), yaw=yaw, mat_index=m_cove)
    for su_c in (-1.0, 1.0):
        sx_c, sy_c, _ = _to_world((cx, cy), ux, uy, vx, vy, su_c * (half_u + 1.05), 0.0, 0.0)
        _add_box_prim(bm_led, (sx_c, sy_c, z_roof_bot - 0.015), (0.14, roof_v - 1.4, 0.04), yaw=yaw, mat_index=m_cove)

    # Backlit "М  БЕГОВАЯ" Architectural Header Frieze (Deep Line 3 Emerald backing + crisp glowing white 3D text + glowing accent edge)
    z_frieze = 0.5 * (z_roof_bot + z_roof_top)
    for f_sign in (-1.0, 1.0):
        fx_b, fy_b, _ = _to_world((cx, cy), ux, uy, vx, vy, 0.0, f_sign * (roof_v * 0.5 - 0.04), 0.0)
        # Deep rich Line-3 emerald backing band (zero twilight washout!)
        _add_box_prim(bm_led, (fx_b, fy_b, z_frieze), (roof_u - 1.2, 0.14, 0.78), yaw=yaw, mat_index=m_sign_bg)
        # Sleek glowing emerald accent trim bars above & below backing
        _add_box_prim(bm_led, (fx_b, fy_b, z_frieze + 0.37), (roof_u - 1.2, 0.15, 0.055), yaw=yaw, mat_index=m_green)
        _add_box_prim(bm_led, (fx_b, fy_b, z_frieze - 0.37), (roof_u - 1.2, 0.15, 0.055), yaw=yaw, mat_index=m_green)
        # Stainless frame around frieze
        _add_box_prim(bm_struct, (fx_b, fy_b, z_frieze + 0.43), (roof_u - 1.1, 0.18, 0.06), yaw=yaw, mat_index=m_steel)
        _add_box_prim(bm_struct, (fx_b, fy_b, z_frieze - 0.43), (roof_u - 1.1, 0.18, 0.06), yaw=yaw, mat_index=m_steel)
        # 3D Glowing White "М  БЕГОВАЯ" text on the frieze (right-reading from outside!)
        if font_obj is not None:
            r_vec = (-f_sign * ux, -f_sign * uy, 0.0)
            tx_pos = (
                fx_b + f_sign * vx * 0.10,
                fy_b + f_sign * vy * 0.10,
                z_frieze,
            )
            _add_3d_text_to_bm(
                bm_led,
                "М   БЕГОВАЯ",
                tx_pos,
                r_vec,
                (0.0, 0.0, 1.0),
                font_size=0.72,
                extrude=0.032,
                mat_index=m_white,
                font_obj=font_obj,
            )


def _build_passage_portal(
    tag: str,
    p_top,
    p_bot,
    z_gnd: float,
    bm_portal,
    bm_glass,
    bm_led,
    font_obj,
    mat_portal_idx: dict,
    mat_glass_idx: dict,
    mat_led_idx: dict,
):
    """
    Builds one Underground Passageway Granite Staircase Portal (`сход подземного перехода`)
    matching exact OSM steps coordinates, with 18 granite treads, cheek walls, 3 stainless
    double handrails, tactile paving, and a sleek glazed steel-and-glass canopy roof.
    """
    dx = p_bot[0] - p_top[0]
    dy = p_bot[1] - p_top[1]
    total_len = max(12.0, math.hypot(dx, dy))
    ux, uy = dx / total_len, dy / total_len
    vx, vy = -uy, ux
    yaw = math.atan2(uy, ux)

    m_gran_dark = mat_portal_idx["granite_dark"]
    m_gran_light = mat_portal_idx["granite_light"]
    m_mullion = mat_portal_idx["mullion"]
    m_steel = mat_portal_idx["steel"]
    m_tactile = mat_portal_idx["tactile"]

    m_glass = mat_glass_idx["glass"]

    m_green = mat_led_idx["green_led"]
    m_sign_bg = mat_led_idx["sign_bg"]
    m_white = mat_led_idx["white_led"]
    m_cove = mat_led_idx["cove_led"]

    z_plaza = z_gnd + 0.105
    stair_w = 4.20
    wall_t = 0.36
    # Reserve first 2.5m from `p_top` for top entry landing + tactile pad, then 18 stair treads over 7.6m,
    # then subterranean underpass throat enclosure over remaining length.
    landing_len = 2.6
    stair_run = 7.4
    n_steps = 18
    depth_drop = 2.75

    # Tactile yellow warning strip at top landing entrance
    tx, ty = p_top[0] + ux * 0.85, p_top[1] + uy * 0.85
    _add_box_prim(bm_portal, (tx, ty, z_plaza + 0.015), (0.80, stair_w, 0.03), yaw=yaw, mat_index=m_tactile)

    # Top granite entry pad
    lx, ly = p_top[0] + ux * (landing_len * 0.5), p_top[1] + uy * (landing_len * 0.5)
    _add_box_prim(bm_portal, (lx, ly, z_plaza - 0.05), (landing_len, stair_w + wall_t * 2, 0.12), yaw=yaw, mat_index=m_gran_light)

    # 18 Stepped Granite Stair Treads descending down into subterranean throat
    step_d = stair_run / n_steps
    step_h = depth_drop / n_steps
    for si in range(n_steps):
        su = landing_len + (si + 0.5) * step_d
        sz = z_plaza - (si + 0.5) * step_h
        sx, sy = p_top[0] + ux * su, p_top[1] + uy * su
        _add_box_prim(bm_portal, (sx, sy, sz - 0.10), (step_d + 0.04, stair_w, step_h + 0.20), yaw=yaw, mat_index=m_gran_light)

    # Subterranean passage floor & dark throat end wall
    rem_len = max(3.5, total_len - landing_len - stair_run)
    rx, ry = p_top[0] + ux * (landing_len + stair_run + rem_len * 0.5), p_top[1] + uy * (landing_len + stair_run + rem_len * 0.5)
    _add_box_prim(bm_portal, (rx, ry, z_plaza - depth_drop - 0.12), (rem_len, stair_w + wall_t * 2, 0.24), yaw=yaw, mat_index=m_gran_dark)
    ex, ey = p_top[0] + ux * (total_len - 0.18), p_top[1] + uy * (total_len - 0.18)
    _add_box_prim(bm_portal, (ex, ey, z_plaza - depth_drop * 0.5 + 0.5), (0.36, stair_w + wall_t * 2, depth_drop + 1.2), yaw=yaw, mat_index=m_gran_dark)

    # Granite Parapet Cheek Walls (left & right along stairs + subterranean throat)
    wall_len = total_len - 1.2
    wcx, wcy = p_top[0] + ux * (1.2 + wall_len * 0.5), p_top[1] + uy * (1.2 + wall_len * 0.5)
    for sv in (-1.0, 1.0):
        px_w = wcx + sv * (stair_w * 0.5 + wall_t * 0.5) * vx
        py_w = wcy + sv * (stair_w * 0.5 + wall_t * 0.5) * vy
        _add_box_prim(bm_portal, (px_w, py_w, z_plaza + 0.52), (wall_len, wall_t, 1.15), yaw=yaw, mat_index=m_gran_dark)
        # Beveled light granite coping cap
        _add_box_prim(bm_portal, (px_w, py_w, z_plaza + 1.12), (wall_len + 0.08, wall_t + 0.06, 0.09), yaw=yaw, mat_index=m_gran_light)

    # 3 Continuous Brushed-Stainless Double Handrails (left, center divider, right)
    for hv in (-stair_w * 0.44, 0.0, stair_w * 0.44):
        for h_off in (0.76, 0.94):
            p_h0 = (p_top[0] + ux * (landing_len - 0.3) + hv * vx, p_top[1] + uy * (landing_len - 0.3) + hv * vy, z_plaza + h_off)
            p_h1 = (p_top[0] + ux * (landing_len + stair_run + 0.3) + hv * vx, p_top[1] + uy * (landing_len + stair_run + 0.3) + hv * vy, z_plaza - depth_drop + h_off)
            _add_strut(bm_portal, p_h0, p_h1, radius=0.028, segments=6, mat_index=m_steel)
        for pi in range(5):
            tp = pi / 4.0
            pu = landing_len - 0.2 + tp * (stair_run + 0.4)
            pz = z_plaza - tp * depth_drop
            px_p = p_top[0] + ux * pu + hv * vx
            py_p = p_top[1] + uy * pu + hv * vy
            _add_strut(bm_portal, (px_p, py_p, pz), (px_p, py_p, pz + 0.94), radius=0.024, segments=6, mat_index=m_steel)

    # Modern Arched Glazed Canopy Roof over Stairwell (`canopy_len ~ total_len - 1.5`)
    can_len = max(10.5, total_len - 1.5)
    can_w = stair_w + wall_t * 2 + 0.70
    can_cx = p_top[0] + ux * (1.2 + can_len * 0.5)
    can_cy = p_top[1] + uy * (1.2 + can_len * 0.5)
    z_eave = z_plaza + 2.85
    z_ridge = z_plaza + 3.45

    # 6 Structural dark-aluminum portal arch frames supporting glazed canopy
    n_ribs = 6
    for ri in range(n_ribs):
        tu = ri / (n_ribs - 1) - 0.5
        ru = tu * (can_len - 0.4)
        rx_c, ry_c = can_cx + ux * ru, can_cy + uy * ru
        for sv in (-1.0, 1.0):
            col_x = rx_c + sv * (can_w * 0.5 - 0.18) * vx
            col_y = ry_c + sv * (can_w * 0.5 - 0.18) * vy
            _add_strut(bm_portal, (col_x, col_y, z_plaza + 1.12), (col_x, col_y, z_eave), radius=0.075, segments=6, mat_index=m_mullion)
        # Pitched roof arch rafter from left eave -> center ridge -> right eave
        p_l = (rx_c - (can_w * 0.5) * vx, ry_c - (can_w * 0.5) * vy, z_eave)
        p_m = (rx_c, ry_c, z_ridge)
        p_r = (rx_c + (can_w * 0.5) * vx, ry_c + (can_w * 0.5) * vy, z_eave)
        _add_strut(bm_portal, p_l, p_m, radius=0.07, segments=6, mat_index=m_mullion)
        _add_strut(bm_portal, p_m, p_r, radius=0.07, segments=6, mat_index=m_mullion)

    # Side & sloped roof glass panels + longitudinal ridge purlin
    _add_box_prim(bm_portal, (can_cx, can_cy, z_ridge), (can_len, 0.16, 0.14), yaw=yaw, mat_index=m_mullion)
    for sv in (-1.0, 1.0):
        # Glazed side windscreens above granite cheek walls
        sx_g, sy_g = can_cx + sv * (can_w * 0.5 - 0.18) * vx, can_cy + sv * (can_w * 0.5 - 0.18) * vy
        _add_box_prim(bm_glass, (sx_g, sy_g, 0.5 * (z_plaza + 1.15 + z_eave)), (can_len - 0.4, 0.035, z_eave - z_plaza - 1.18), yaw=yaw, mat_index=m_glass)
        # Sloped roof glass panel (left & right pitches)
        pitch_w = math.hypot(can_w * 0.5, z_ridge - z_eave)
        pitch_ang = sv * math.atan2(z_ridge - z_eave, can_w * 0.5)
        rx_g = can_cx + sv * (can_w * 0.25) * vx
        ry_g = can_cy + sv * (can_w * 0.25) * vy
        rz_g = 0.5 * (z_eave + z_ridge) + 0.03
        # Build sloped glass quad directly in `bm_glass`
        p00 = (can_cx - ux * (can_len * 0.5), can_cy - uy * (can_len * 0.5), z_ridge + 0.03)
        p10 = (can_cx + ux * (can_len * 0.5), can_cy + uy * (can_len * 0.5), z_ridge + 0.03)
        p11 = (can_cx + ux * (can_len * 0.5) + sv * (can_w * 0.5) * vx, can_cy + uy * (can_len * 0.5) + sv * (can_w * 0.5) * vy, z_eave + 0.03)
        p01 = (can_cx - ux * (can_len * 0.5) + sv * (can_w * 0.5) * vx, can_cy - uy * (can_len * 0.5) + sv * (can_w * 0.5) * vy, z_eave + 0.03)
        v_list = [bm_glass.verts.new(pt) for pt in (p00, p10, p11, p01)]
        try:
            f = bm_glass.faces.new(v_list if sv > 0 else list(reversed(v_list)))
            f.material_index = m_glass
        except ValueError:
            pass

    # Front portal header beam (`М  БЕГОВАЯ • ПОДЗЕМНЫЙ ПЕРЕХОД`) + warm soffit LED strip
    fx_p, fy_p = p_top[0] + ux * 1.22, p_top[1] + uy * 1.22
    _add_box_prim(bm_portal, (fx_p, fy_p, z_eave + 0.14), (0.28, can_w, 0.36), yaw=yaw, mat_index=m_mullion)
    _add_box_prim(bm_led, (fx_p - ux * 0.12, fy_p - uy * 0.12, z_eave + 0.14), (0.08, can_w - 0.4, 0.24), yaw=yaw, mat_index=m_sign_bg)
    _add_box_prim(bm_led, (fx_p - ux * 0.125, fy_p - uy * 0.125, z_eave + 0.27), (0.08, can_w - 0.4, 0.03), yaw=yaw, mat_index=m_green)
    _add_box_prim(bm_led, (can_cx, can_cy, z_ridge - 0.10), (can_len - 0.8, 0.10, 0.05), yaw=yaw, mat_index=m_cove)
    if font_obj is not None:
        _add_3d_text_to_bm(
            bm_led,
            "М   БЕГОВАЯ",
            (fx_p - ux * 0.19, fy_p - uy * 0.19, z_eave + 0.14),
            (-vx, -vy, 0.0),
            (0.0, 0.0, 1.0),
            font_size=0.21,
            extrude=0.018,
            mat_index=m_white,
            font_obj=font_obj,
        )


def _build_metro_totem(
    center_xy,
    yaw: float,
    z_gnd: float,
    bm_struct,
    bm_led,
    font_obj,
    mat_struct_idx: dict,
    mat_led_idx: dict,
):
    """Builds a 5.8m St. Petersburg Metro Line-3 Emerald `"М"` Totem Pylon."""
    cx, cy = center_xy
    ux, uy = math.cos(yaw), math.sin(yaw)
    vx, vy = -uy, ux
    z0 = z_gnd + 0.105

    m_gran_dark = mat_struct_idx["granite_dark"]
    m_mullion = mat_struct_idx["mullion"]
    m_steel = mat_struct_idx["steel"]
    m_green = mat_led_idx["green_led"]
    m_sign_bg = mat_led_idx["sign_bg"]
    m_white = mat_led_idx["white_led"]

    # Granite base plinth (0.95 x 0.50 x 0.48m)
    _add_tapered_prism(bm_struct, (cx, cy), z0 - 0.08, z0 + 0.48, (0.98, 0.54), (0.86, 0.44), yaw=yaw, mat_index=m_gran_dark, mat_top=m_gran_dark)
    # Dark slate anodized pylon shaft (`0.72 x 0.30`, +0.48m to +4.25m)
    _add_box_prim(bm_struct, (cx, cy, z0 + 2.36), (0.72, 0.30, 3.78), yaw=yaw, mat_index=m_mullion)
    # Brushed stainless vertical edge reveals
    for su in (-0.37, 0.37):
        rx, ry = cx + su * ux, cy + su * uy
        _add_box_prim(bm_struct, (rx, ry, z0 + 2.95), (0.045, 0.32, 4.95), yaw=yaw, mat_index=m_steel)
    # Upper Emerald Green Line 3 Crown (+4.25m to +5.80m) with deep emerald backing + glowing edge bands
    _add_box_prim(bm_led, (cx, cy, z0 + 5.02), (0.78, 0.34, 1.54), yaw=yaw, mat_index=m_sign_bg)
    _add_box_prim(bm_led, (cx, cy, z0 + 5.75), (0.80, 0.35, 0.08), yaw=yaw, mat_index=m_green)
    _add_box_prim(bm_led, (cx, cy, z0 + 4.29), (0.80, 0.35, 0.08), yaw=yaw, mat_index=m_green)
    _add_box_prim(bm_struct, (cx, cy, z0 + 5.83), (0.84, 0.38, 0.08), yaw=yaw, mat_index=m_steel)

    # Front & Back glowing white `"М"` crest medallion + `БЕГОВАЯ` + `3` badge
    for s_face in (-1.0, 1.0):
        # White circular/ring medallion frame + 3D "М" + "БЕГОВАЯ"
        fx, fy = cx + s_face * 0.19 * vx, cy + s_face * 0.19 * vy
        if font_obj is not None:
            r_vec = (-s_face * ux, -s_face * uy, 0.0)
            _add_3d_text_to_bm(
                bm_led,
                "М",
                (fx, fy, z0 + 5.26),
                r_vec,
                (0.0, 0.0, 1.0),
                font_size=0.48,
                extrude=0.02,
                mat_index=m_white,
                font_obj=font_obj,
            )
            _add_3d_text_to_bm(
                bm_led,
                "БЕГОВАЯ",
                (fx, fy, z0 + 4.58),
                r_vec,
                (0.0, 0.0, 1.0),
                font_size=0.13,
                extrude=0.015,
                mat_index=m_white,
                font_obj=font_obj,
            )


def _build_transit_stop(
    center_xy,
    yaw: float,
    face_v: float,
    z_gnd: float,
    bm_struct,
    bm_glass,
    bm_led,
    font_obj,
    mat_struct_idx: dict,
    mat_glass_idx: dict,
    mat_led_idx: dict,
):
    """Builds a modern glass Savushkina transit shelter (`остановка`) with lightbox & bench."""
    cx, cy = center_xy
    ux, uy = math.cos(yaw), math.sin(yaw)
    vx, vy = -uy, ux
    z0 = z_gnd + 0.105

    m_mullion = mat_struct_idx["mullion"]
    m_steel = mat_struct_idx["steel"]
    m_wood = mat_struct_idx["wood"]
    m_glass = mat_glass_idx["glass"]
    m_green = mat_led_idx["green_led"]
    m_sign_bg = mat_led_idx["sign_bg"]
    m_white = mat_led_idx["white_led"]
    m_cove = mat_led_idx["cove_led"]

    stop_l = 6.2
    stop_w = 1.75
    roof_h = 2.68

    # 4 vertical structural steel posts along rear edge (`-face_v * 0.65`)
    rear_v = -face_v * (stop_w * 0.42)
    for pu in (-2.9, -1.0, 1.0, 2.9):
        px, py = cx + pu * ux + rear_v * vx, cy + pu * uy + rear_v * vy
        _add_box_prim(bm_struct, (px, py, z0 + roof_h * 0.5), (0.10, 0.10, roof_h), yaw=yaw, mat_index=m_mullion)

    # Rear glass windscreen + citylight lightbox (`u in [1.4, 2.9]`)
    rx_g, ry_g = cx - 0.8 * ux + rear_v * vx, cy - 0.8 * uy + rear_v * vy
    _add_box_prim(bm_glass, (rx_g, ry_g, z0 + 1.32), (4.1, 0.03, 2.35), yaw=yaw, mat_index=m_glass)
    # Glowing route-map citylight box on one end
    lx_b, ly_b = cx + 2.2 * ux, cy + 2.2 * uy
    _add_box_prim(bm_struct, (lx_b, ly_b, z0 + 1.32), (0.14, stop_w * 0.85, 2.40), yaw=yaw, mat_index=m_mullion)
    _add_box_prim(bm_led, (lx_b - 0.08 * ux, ly_b - 0.08 * uy, z0 + 1.32), (0.04, stop_w * 0.72, 1.85), yaw=yaw, mat_index=m_white)

    # Cantilevered roof canopy + warm soffit LED + `"М. БЕГОВАЯ"` emerald fascia
    _add_box_prim(bm_struct, (cx, cy, z0 + roof_h + 0.09), (stop_l, stop_w, 0.18), yaw=yaw, mat_index=m_mullion)
    _add_box_prim(bm_led, (cx, cy, z0 + roof_h - 0.01), (stop_l - 0.6, 0.12, 0.035), yaw=yaw, mat_index=m_cove)
    fx_s, fy_s = cx + face_v * (stop_w * 0.5 + 0.01) * vx, cy + face_v * (stop_w * 0.5 + 0.01) * vy
    _add_box_prim(bm_led, (fx_s, fy_s, z0 + roof_h + 0.09), (stop_l - 0.4, 0.04, 0.12), yaw=yaw, mat_index=m_green)

    # Timber & steel passenger bench
    bx, by = cx - 0.8 * ux + (rear_v + face_v * 0.35) * vx, cy - 0.8 * uy + (rear_v + face_v * 0.35) * vy
    _add_box_prim(bm_struct, (bx, by, z0 + 0.44), (3.2, 0.46, 0.07), yaw=yaw, mat_index=m_wood)
    for leg_u in (-1.3, 0.0, 1.3):
        lx_l, ly_l = bx + leg_u * ux, by + leg_u * uy
        _add_box_prim(bm_struct, (lx_l, ly_l, z0 + 0.21), (0.08, 0.42, 0.42), yaw=yaw, mat_index=m_steel)


def _build_wayfinding_stele(
    center_xy,
    yaw: float,
    z_gnd: float,
    bm_struct,
    bm_led,
    font_obj,
    mat_struct_idx: dict,
    mat_led_idx: dict,
):
    """Builds an illuminated architectural wayfinding stele (`ПАРК 300-ЛЕТИЯ 450 М`, etc.)."""
    cx, cy = center_xy
    ux, uy = math.cos(yaw), math.sin(yaw)
    vx, vy = -uy, ux
    z0 = z_gnd + 0.105

    m_gran_dark = mat_struct_idx["granite_dark"]
    m_mullion = mat_struct_idx["mullion"]
    m_steel = mat_struct_idx["steel"]
    m_green = mat_led_idx["green_led"]
    m_sign_bg = mat_led_idx["sign_bg"]
    m_white = mat_led_idx["white_led"]

    _add_box_prim(bm_struct, (cx, cy, z0 + 0.10), (1.36, 0.34, 0.20), yaw=yaw, mat_index=m_gran_dark)
    _add_box_prim(bm_struct, (cx, cy, z0 + 1.48), (1.22, 0.22, 2.56), yaw=yaw, mat_index=m_mullion)
    _add_box_prim(bm_struct, (cx, cy, z0 + 2.78), (1.26, 0.25, 0.06), yaw=yaw, mat_index=m_steel)
    # Emerald Line 3 top header bar (deep emerald backing + slim glowing top strip)
    _add_box_prim(bm_led, (cx, cy, z0 + 2.58), (1.18, 0.24, 0.24), yaw=yaw, mat_index=m_sign_bg)
    _add_box_prim(bm_led, (cx, cy, z0 + 2.70), (1.18, 0.245, 0.03), yaw=yaw, mat_index=m_green)

    for s_face in (-1.0, 1.0):
        fx, fy = cx + s_face * 0.125 * vx, cy + s_face * 0.125 * vy
        # Luminous route map insert
        _add_box_prim(bm_led, (fx, fy, z0 + 1.05), (1.00, 0.02, 0.90), yaw=yaw, mat_index=m_white)
        if font_obj is not None:
            r_vec = (-s_face * ux, -s_face * uy, 0.0)
            for txt, z_off, sz in (
                ("М  БЕГОВАЯ", 2.58, 0.11),
                ("ПАРК 300-ЛЕТИЯ  450 М", 2.22, 0.072),
                ("ЛАХТА ЦЕНТР", 2.00, 0.072),
                ("ЯХТЕННЫЙ МОСТ", 1.78, 0.072),
            ):
                _add_3d_text_to_bm(
                    bm_led,
                    txt,
                    (fx + s_face * 0.018 * vx, fy + s_face * 0.018 * vy, z0 + z_off),
                    r_vec,
                    (0.0, 0.0, 1.0),
                    font_size=sz,
                    extrude=0.012,
                    mat_index=m_white,
                    font_obj=font_obj,
                )


def _add_botanical_leaf_spray(bm, center_xyz, scale: float, seed: float, mat_foliage: int):
    """Emits a lush 5-blade multi-angle crossed 5-vertex botanical ovate leaf-fan sprig (ZERO spheres!)."""
    cx, cy, cz = center_xyz
    for bi in range(5):
        ang = seed * 6.283 + bi * 1.2566 + 0.25 * math.sin(seed * 5.0 + bi)
        cd, sd = math.cos(ang), math.sin(ang)
        nx, ny = -sd, cd
        pitch = 0.34 + 0.36 * math.sin(seed * 7.3 + bi * 1.9)
        blen = (0.58 + 0.16 * (bi % 2)) * scale
        bw = 0.34 * scale
        lift = (0.18 if bi % 2 == 0 else -0.10) * scale
        v0 = bm.verts.new((cx, cy, cz))
        v1 = bm.verts.new((cx + cd * blen * 0.35 + nx * bw * 0.85, cy + sd * blen * 0.35 + ny * bw * 0.85, cz + blen * 0.35 * pitch + lift + 0.14 * scale))
        v2 = bm.verts.new((cx + cd * blen * 0.72 + nx * bw, cy + sd * blen * 0.72 + ny * bw, cz + blen * 0.50 * pitch + lift + 0.08 * scale))
        v3 = bm.verts.new((cx + cd * blen, cy + sd * blen, cz + blen * 0.32 * pitch + lift - 0.05 * scale))
        v4 = bm.verts.new((cx + cd * blen * 0.52 - nx * bw * 0.92, cy + sd * blen * 0.52 - ny * bw * 0.92, cz + blen * 0.42 * pitch + lift - 0.10 * scale))
        try:
            f = bm.faces.new((v0, v1, v2, v3, v4))
            f.material_index = mat_foliage
            f.smooth = False
        except ValueError:
            pass


def _add_botanical_shrub(bm, base_xyz, radius: float, height: float, mat_bark: int, mat_foliage: int, seed: float = 0.0):
    """Multi-stemmed woody botanical ornamental shrub w/ layered crossed leaf-fan sprays (ZERO icospheres!)."""
    bx, by, bz = base_xyz
    for si in range(5):
        ang = seed * 3.7 + si * (2.0 * math.pi / 5.0)
        r_tip = radius * (0.48 + 0.32 * ((si % 2) * 0.6 + 0.4))
        h_tip = height * (0.68 + 0.30 * ((si + 1) % 2))
        p_mid = (bx + r_tip * 0.45 * math.cos(ang), by + r_tip * 0.45 * math.sin(ang), bz + h_tip * 0.48)
        p_tip = (bx + r_tip * math.cos(ang), by + r_tip * math.sin(ang), bz + h_tip)
        _add_strut(bm, (bx, by, bz), p_mid, radius=0.022, r_top=0.014, segments=5, mat_index=mat_bark)
        _add_strut(bm, p_mid, p_tip, radius=0.014, r_top=0.008, segments=4, mat_index=mat_bark)
        _add_botanical_leaf_spray(bm, p_mid, scale=radius * 0.72, seed=seed + si * 1.13, mat_foliage=mat_foliage)
        _add_botanical_leaf_spray(bm, p_tip, scale=radius * 0.85, seed=seed + si * 2.41 + 0.5, mat_foliage=mat_foliage)
        # Outer sub-twig foliage puff
        p_out = (p_tip[0] + 0.18 * radius * math.cos(ang + 0.6), p_tip[1] + 0.18 * radius * math.sin(ang + 0.6), p_tip[2] - 0.12 * height)
        _add_botanical_leaf_spray(bm, p_out, scale=radius * 0.66, seed=seed + si * 3.17, mat_foliage=mat_foliage)
    # Central crown leaf spray
    _add_botanical_leaf_spray(bm, (bx, by, bz + height * 0.86), scale=radius * 0.80, seed=seed + 4.9, mat_foliage=mat_foliage)


def _add_botanical_nordic_tree(bm, base_xyz, height: float, mat_bark: int, mat_foliage: int, seed: float = 0.0):
    """
    Branching Nordic Silver Birch / Coastal Maple tree (`nordic_birch_bark` + backlit leaf sprays, ZERO spheres!):
    Flared tapered trunk + 5 ascending primary limbs + 10 secondary forks + 48 airy crossed botanical leaf fans.
    """
    bx, by, bz = base_xyz
    lean_x = 0.16 * math.sin(seed * 4.3)
    lean_y = 0.16 * math.cos(seed * 3.1)
    r_base = max(0.085, height * 0.024)
    p0 = (bx, by, bz - 0.06)
    p1 = (bx + lean_x * 0.35, by + lean_y * 0.35, bz + height * 0.34)
    p2 = (bx + lean_x * 0.75, by + lean_y * 0.75, bz + height * 0.66)
    p3 = (bx + lean_x, by + lean_y, bz + height * 0.88)
    _add_strut(bm, p0, p1, radius=r_base, r_top=r_base * 0.72, segments=7, mat_index=mat_bark)
    _add_strut(bm, p1, p2, radius=r_base * 0.72, r_top=r_base * 0.44, segments=6, mat_index=mat_bark)
    _add_strut(bm, p2, p3, radius=r_base * 0.44, r_top=r_base * 0.18, segments=5, mat_index=mat_bark)

    canopy_r = height * 0.34
    for li in range(5):
        ang = seed * 2.7 + li * (2.0 * math.pi / 5.0)
        frac_h = 0.38 + (li / 4.0) * 0.34
        trunk_pt = (
            bx + lean_x * frac_h,
            by + lean_y * frac_h,
            bz + height * frac_h,
        )
        reach = canopy_r * (0.72 + 0.28 * ((li + 1) % 2))
        bough_end = (
            trunk_pt[0] + reach * math.cos(ang),
            trunk_pt[1] + reach * math.sin(ang),
            trunk_pt[2] + height * (0.16 + 0.06 * (li % 2)),
        )
        _add_strut(bm, trunk_pt, bough_end, radius=r_base * 0.36, r_top=r_base * 0.14, segments=5, mat_index=mat_bark)
        _add_botanical_leaf_spray(bm, bough_end, scale=height * 0.24, seed=seed + li * 1.7, mat_foliage=mat_foliage)
        # 2 outer secondary forks per primary limb
        for fi, d_ang in enumerate((-0.52, 0.52)):
            a2 = ang + d_ang
            p_mid = (
                0.55 * trunk_pt[0] + 0.45 * bough_end[0],
                0.55 * trunk_pt[1] + 0.45 * bough_end[1],
                0.55 * trunk_pt[2] + 0.45 * bough_end[2],
            )
            twig_end = (
                p_mid[0] + reach * 0.62 * math.cos(a2),
                p_mid[1] + reach * 0.62 * math.sin(a2),
                p_mid[2] + height * (0.10 + 0.05 * fi),
            )
            _add_strut(bm, p_mid, twig_end, radius=r_base * 0.16, r_top=r_base * 0.07, segments=4, mat_index=mat_bark)
            _add_botanical_leaf_spray(bm, twig_end, scale=height * 0.21, seed=seed + li * 3.1 + fi * 1.9, mat_foliage=mat_foliage)
            p_sub = (
                0.5 * p_mid[0] + 0.5 * twig_end[0],
                0.5 * p_mid[1] + 0.5 * twig_end[1],
                0.5 * p_mid[2] + 0.5 * twig_end[2] + 0.18,
            )
            _add_botanical_leaf_spray(bm, p_sub, scale=height * 0.19, seed=seed + li * 4.3 + fi * 2.7, mat_foliage=mat_foliage)
    # Upper sunlit leader crown sprays
    for ci_t in range(4):
        ca_t = seed + ci_t * 1.57
        pt_top = (p3[0] + 0.45 * math.cos(ca_t), p3[1] + 0.45 * math.sin(ca_t), p3[2] + 0.20 + 0.18 * (ci_t % 2))
        _add_botanical_leaf_spray(bm, pt_top, scale=height * 0.22, seed=seed + 7.1 + ci_t * 1.3, mat_foliage=mat_foliage)


def _build_plaza_and_south_avenue(
    z_sampler,
    bm_plaza,
    bm_led,
    mat_plaza_idx: dict,
    mat_led_idx: dict,
):
    """
    Constructs granite Metro Plaza aprons around SW & NE vestibules + South
    Pedestrian Avenue & Atlantic City Plaza apron down to Y ~ +35m toward
    Park 300-letiya's north Trident entrance (strictly clear of vehicle roads).
    """
    m_gran_light = mat_plaza_idx["granite_light"]
    m_gran_dark = mat_plaza_idx["granite_dark"]
    m_tactile = mat_plaza_idx["tactile"]
    m_steel = mat_plaza_idx["steel"]
    m_mullion = mat_plaza_idx["mullion"]
    m_wood = mat_plaza_idx["wood"]
    m_foliage = mat_plaza_idx["foliage"]
    m_bark = mat_plaza_idx.get("birch_bark", m_wood)
    m_lamp = mat_led_idx["lamp"]
    m_cove = mat_led_idx["cove_led"]

    def z_plaza_fn(x, y):
        return _terrain_z_at(x, y, z_sampler) + 0.105

    # 1. SW Metro Plaza Apron (surrounds Pav 1 & Portal SW, strictly South of sav_s and West of tur)
    z_sw = z_plaza_fn(1353.0, 160.0)
    _add_box_prim(bm_plaza, (1353.2, 162.8, z_sw - 0.08), (28.0, 26.5, 0.16), yaw=SAVUSHKINA_YAW, mat_index=m_gran_light)
    # Dark granite geometric border bands on SW Plaza
    for du in (-13.6, 13.6):
        bx, by = 1353.2 + du * SAV_UX, 162.8 + du * SAV_UY
        _add_box_prim(bm_plaza, (bx, by, z_sw - 0.07), (0.65, 26.5, 0.18), yaw=SAVUSHKINA_YAW, mat_index=m_gran_dark)
    # Tactile walkway linking Portal SW (`1352..1368, 176..180`) to Pav 1 front doors (`1354, 164`)
    _add_extruded_strip(
        bm_plaza,
        [(1361.0, 176.2), (1357.5, 169.5), (1354.5, 164.0)],
        0.45,
        z_top_fn=lambda x, y: z_plaza_fn(x, y) + 0.012,
        z_bot_fn=lambda x, y, zt: zt - 0.04,
        mat_index=m_tactile,
    )

    # 2. NE Metro Plaza Apron (surrounds Pav 2 & Portal NE, strictly North of sav_n and East of tur)
    z_ne = z_plaza_fn(1416.0, 224.0)
    _add_box_prim(bm_plaza, (1416.2, 223.0, z_ne - 0.08), (30.0, 24.5, 0.16), yaw=SAVUSHKINA_YAW, mat_index=m_gran_light)
    for du in (-14.6, 14.6):
        bx, by = 1416.2 + du * SAV_UX, 223.0 + du * SAV_UY
        _add_box_prim(bm_plaza, (bx, by, z_ne - 0.07), (0.65, 24.5, 0.18), yaw=SAVUSHKINA_YAW, mat_index=m_gran_dark)
    _add_extruded_strip(
        bm_plaza,
        [(1417.0, 213.0), (1415.5, 217.0), (1414.5, 220.0)],
        0.45,
        z_top_fn=lambda x, y: z_plaza_fn(x, y) + 0.012,
        z_bot_fn=lambda x, y, zt: zt - 0.04,
        mat_index=m_tactile,
    )

    # 3. South Pedestrian Avenue (West of Turistskaya, East of way/591585501, connecting Pav 1 to Y = +35m)
    ave_pts = [
        (1361.5, 152.0),
        (1359.5, 132.0),
        (1352.0, 110.0),
        (1341.5, 80.0),
        (1331.0, 52.0),
        (1324.5, 34.0),
    ]
    _add_extruded_strip(
        bm_plaza,
        ave_pts,
        4.6,
        z_top_fn=z_plaza_fn,
        z_bot_fn=lambda x, y, zt: zt - 0.18,
        mat_index=m_gran_light,
    )
    # Dark granite central runner & tactile line along South Avenue
    _add_extruded_strip(
        bm_plaza,
        ave_pts,
        0.90,
        z_top_fn=lambda x, y: z_plaza_fn(x, y) + 0.006,
        z_bot_fn=lambda x, y, zt: zt - 0.04,
        mat_index=m_gran_dark,
    )
    _add_extruded_strip(
        bm_plaza,
        [(p[0] + 1.6, p[1] - 0.4) for p in ave_pts],
        0.26,
        z_top_fn=lambda x, y: z_plaza_fn(x, y) + 0.010,
        z_bot_fn=lambda x, y, zt: zt - 0.04,
        mat_index=m_tactile,
    )

    # 4. East-side Atlantic City North Plaza Forecourt (Y ~ 42..98m, West of Atlantic City, East of Turistskaya)
    z_ac = z_plaza_fn(1396.0, 72.0)
    _add_box_prim(bm_plaza, (1396.0, 70.0, z_ac - 0.08), (22.0, 42.0, 0.16), yaw=SAVUSHKINA_YAW + math.pi * 0.5, mat_index=m_gran_light)
    _add_box_prim(bm_plaza, (1396.0, 70.0, z_ac - 0.07), (14.0, 32.0, 0.17), yaw=SAVUSHKINA_YAW + math.pi * 0.5, mat_index=m_gran_dark)
    # Crosswalk pedestrian apron linking West South Avenue <-> Atlantic City Forecourt across Y=62..72
    _add_extruded_strip(
        bm_plaza,
        [(1341.0, 72.0), (1388.0, 60.0)],
        2.2,
        z_top_fn=lambda x, y: z_plaza_fn(x, y) - 0.01,
        z_bot_fn=lambda x, y, zt: zt - 0.12,
        mat_index=m_gran_dark,
    )

    # 5. Street Furniture: Granite Planters w/ Organic Multi-Lobe Shrubs, Timber Benches, Bollards & Modern Plaza Lamps
    # Positioned strictly on plaza flanks (never blocking pavilion entry steps or doors!)
    furn_specs = [
        (1341.5, 169.5, SAVUSHKINA_YAW),
        (1364.5, 163.5, SAVUSHKINA_YAW),
        (1405.5, 217.5, SAVUSHKINA_YAW),
        (1427.5, 212.5, SAVUSHKINA_YAW),
        (1352.5, 114.0, SAVUSHKINA_YAW + math.pi * 0.5),
        (1342.0, 82.0, SAVUSHKINA_YAW + math.pi * 0.5),
        (1331.5, 50.0, SAVUSHKINA_YAW + math.pi * 0.5),
        (1391.0, 68.0, SAVUSHKINA_YAW + math.pi * 0.5),
    ]
    for f_i, (fx, fy, fyaw) in enumerate(furn_specs):
        zf = z_plaza_fn(fx, fy)
        fux, fuy = math.cos(fyaw), math.sin(fyaw)
        fvx, fvy = -fuy, fux
        # Architectural granite bench (steel legs + timber slats)
        bx, by = fx + 1.8 * fux, fy + 1.8 * fuy
        _add_box_prim(bm_plaza, (bx, by, zf + 0.24), (2.2, 0.58, 0.44), yaw=fyaw, mat_index=m_gran_dark)
        _add_box_prim(bm_plaza, (bx, by, zf + 0.48), (2.25, 0.62, 0.07), yaw=fyaw, mat_index=m_wood)
        # Raised granite square planter with crisp botanical Nordic birch tree or multi-leaf shrub (ZERO icospheres!)
        px, py = fx - 1.8 * fux, fy - 1.8 * fuy
        _add_box_prim(bm_plaza, (px, py, zf + 0.28), (1.75, 1.75, 0.56), yaw=fyaw, mat_index=m_gran_dark)
        _add_box_prim(bm_plaza, (px, py, zf + 0.58), (1.45, 1.45, 0.05), yaw=fyaw, mat_index=m_gran_light)
        if f_i % 2 == 0:
            _add_botanical_nordic_tree(bm_plaza, (px, py, zf + 0.60), height=4.4 + 0.45 * (f_i % 3), mat_bark=m_bark, mat_foliage=m_foliage, seed=f_i * 1.37 + 0.4)
        else:
            _add_botanical_shrub(bm_plaza, (px, py, zf + 0.60), radius=0.68, height=0.92, mat_bark=m_bark, mat_foliage=m_foliage, seed=f_i * 2.13 + 0.9)
        # Modern slim plaza LED streetlamp pole + warm glowing head
        lx, ly = fx + 0.2 * fvx, fy + 0.2 * fvy
        _add_strut(bm_plaza, (lx, ly, zf), (lx, ly, zf + 5.2), radius=0.075, segments=8, mat_index=m_mullion, r_top=0.055)
        _add_box_prim(bm_plaza, (lx + 0.35 * fvx, ly + 0.35 * fvy, zf + 5.22), (0.28, 0.88, 0.10), yaw=fyaw, mat_index=m_mullion)
        _add_box_prim(bm_led, (lx + 0.42 * fvx, ly + 0.42 * fvy, zf + 5.15), (0.22, 0.65, 0.04), yaw=fyaw, mat_index=m_lamp)
        # Stainless security bollards flanking plaza edge
        for sb in (-3.2, 3.2):
            blx, bly = fx + sb * fux - 1.2 * fvx, fy + sb * fuy - 1.2 * fvy
            _add_disc_prism(bm_plaza, blx, bly, 0.09, 0.08, zf, zf + 0.85, segments=10, mat_side=m_steel, mat_top=m_steel)
            _add_disc_prism(bm_led, blx, bly, 0.085, 0.085, zf + 0.74, zf + 0.80, segments=10, mat_side=m_cove, mat_top=m_cove)


def _add_wheel(bm, center_xyz, yaw: float, radius: float, width: float, mat_tire: int, mat_rim: int | None = None):
    """Emits a 12-segment cylindrical wheel oriented with axle along vehicle lateral axis (O(1) direct BMesh)."""
    cx, cy, cz = center_xyz
    ax_x, ax_y = -math.sin(yaw), math.cos(yaw)
    hw = width * 0.5
    p0 = (cx - ax_x * hw, cy - ax_y * hw, cz)
    p1 = (cx + ax_x * hw, cy + ax_y * hw, cz)
    _add_strut(bm, p0, p1, radius=radius, segments=12, mat_index=mat_tire)
    if mat_rim is not None:
        hw_r = hw + 0.01
        pr0 = (cx - ax_x * hw_r, cy - ax_y * hw_r, cz)
        pr1 = (cx + ax_x * hw_r, cy + ax_y * hw_r, cz)
        _add_strut(bm, pr0, pr1, radius=radius * 0.56, segments=10, mat_index=mat_rim)


def _uv_to_inter_xy(u: float, v: float):
    """Maps local Savushkina-aligned (u, v) meters from (1382.7, 180.3) to world (x, y)."""
    ox, oy = BEGOVAYA_INTERSECTION_XY
    return (ox + u * SAV_UX + v * SAV_VX, oy + u * SAV_UY + v * SAV_VY)


def _add_lane_arrow(bm, u: float, v: float, yaw: float, z_paint: float, mat_idx: int, turn_dir: int = 0):
    """Emits a road-surface directional lane arrow (turn_dir: 0=straight, +1=left, -1=right)."""
    cx, cy = _uv_to_inter_xy(u, v)
    ux_a, uy_a = math.cos(yaw), math.sin(yaw)
    vx_a, vy_a = -uy_a, ux_a
    # Shaft
    _add_box_prim(bm, (cx, cy, z_paint), (3.4, 0.24, 0.014), yaw=yaw, mat_index=mat_idx)
    # Arrowhead triangle (3-segment stepped wedge)
    tip_x, tip_y = cx + 1.85 * ux_a, cy + 1.85 * uy_a
    _add_box_prim(bm, (tip_x - 0.35 * ux_a, tip_y - 0.35 * uy_a, z_paint), (0.75, 0.72, 0.014), yaw=yaw, mat_index=mat_idx)
    _add_box_prim(bm, (tip_x, tip_y, z_paint), (0.50, 0.34, 0.014), yaw=yaw, mat_index=mat_idx)
    if turn_dir != 0:
        bx = cx + 0.35 * ux_a + turn_dir * 0.55 * vx_a
        by = cy + 0.35 * uy_a + turn_dir * 0.55 * vy_a
        _add_box_prim(bm, (bx, by, z_paint), (0.24, 1.05, 0.014), yaw=yaw, mat_index=mat_idx)


def _build_intersection_streetscape(
    z_sampler,
    bm_street,
    bm_vehicles,
    bm_glass,
    bm_led,
    mat_street_idx: dict,
    mat_veh_idx: dict,
    mat_glass_idx: dict,
    mat_led_idx: dict,
):
    """
    Populates the Savushkina x Turistskaya Metro Intersection (1382.7, 180.3):
    - 4 Zebra Crosswalks, stop lines, directional lane arrows & 8 tactile curb ramps
    - 4 Cantilevered steel intersection traffic-light gantries w/ tricolor & pedestrian signals
    - Twin 1.524m Russian-gauge steel tramway tracks along Savushkina median + 6 catenary H-poles & wires
    - Silver pedestrian intersection guardrails at all 4 corners + median tram crossing
    - Curved steel bike racks & cylindrical waste bins at pavilions, stops & portals
    - Parked Azure-blue SPb city bus at Savushkina_South stop + 2 off-lane curb-parked cars
      (leaving all driving lanes & tramway tracks 100% clear for animated traffic!)
    """
    ox, oy = BEGOVAYA_INTERSECTION_XY
    z_gnd = _terrain_z_at(ox, oy, z_sampler)
    z_asph = z_gnd + 0.135     # exact asphalt top matching lakhta_surroundings.py
    z_paint = z_gnd + 0.156    # flush road markings cleanly above 0.150 center stripe
    z_rail_top = z_gnd + 0.220
    z_walk = z_gnd + 0.105

    m_paint = mat_street_idx["paint"]
    m_rail = mat_street_idx["rail"]
    m_mullion = mat_street_idx["mullion"]
    m_steel = mat_street_idx["steel"]
    m_gran_dark = mat_street_idx["granite_dark"]
    m_gran_light = mat_street_idx["granite_light"]
    m_tactile = mat_street_idx["tactile"]
    m_rubber = mat_street_idx["rubber"]

    m_cobalt = mat_veh_idx["cobalt"]
    m_azure = mat_veh_idx["azure"]
    m_pearl = mat_veh_idx["pearl"]
    m_silver = mat_veh_idx["silver"]
    m_dark = mat_veh_idx["dark"]
    m_crimson = mat_veh_idx["crimson"]
    m_veh_steel = mat_veh_idx["steel"]
    m_veh_rubber = mat_veh_idx["rubber"]

    m_glass = mat_glass_idx["glass"]
    m_green = mat_led_idx["green_led"]
    m_white = mat_led_idx["white_led"]
    m_sig_red = mat_led_idx["sig_red"]
    m_sig_amber = mat_led_idx["sig_amber"]
    m_cabin = mat_led_idx["cabin_warm"]

    # 1. ZEBRA CROSSWALKS, STOP LINES & DIRECTIONAL LANE ARROWS
    # 1A. Savushkina West & East crosswalks across BOTH Sav_S (v in [-4,4]) and Sav_N (v in [24,32])
    for u_cw in (-7.2, 7.2):
        for v_c in (0.0, 28.0):
            for k in range(-4, 5):
                vx_s = v_c + k * 0.90
                px, py = _uv_to_inter_xy(u_cw, vx_s)
                _add_box_prim(bm_street, (px, py, z_paint), (3.20, 0.45, 0.016), yaw=SAVUSHKINA_YAW, mat_index=m_paint)
    # 1B. Turistskaya South (v=-7.2) & North (v=35.2) crosswalks across Turistskaya (u in [-3.2, 3.2])
    for v_cw in (-7.2, 35.2):
        for k in range(-3, 4):
            ux_s = k * 0.90
            px, py = _uv_to_inter_xy(ux_s, v_cw)
            _add_box_prim(bm_street, (px, py, z_paint), (0.45, 3.20, 0.016), yaw=SAVUSHKINA_YAW, mat_index=m_paint)

    # Stop lines across all 4 approach arms
    for su, sv, sw, sl in (
        (-10.5, -2.0, 0.38, 3.9),   # Sav_S Eastbound
        (10.5, 30.0, 0.38, 3.9),    # Sav_N Westbound
        (1.6, -10.5, 3.1, 0.38),    # Tur_S Northbound
        (-1.6, 38.5, 3.1, 0.38),    # Tur_N Southbound
    ):
        px, py = _uv_to_inter_xy(su, sv)
        _add_box_prim(bm_street, (px, py, z_paint), (sw, sl, 0.016), yaw=SAVUSHKINA_YAW, mat_index=m_paint)

    # Directional lane arrows on all 4 arms
    for au, av, ayaw, tdir in (
        (-15.5, -1.1, SAVUSHKINA_YAW, +1),
        (-15.5, -2.9, SAVUSHKINA_YAW, 0),
        (-28.0, -2.0, SAVUSHKINA_YAW, 0),
        (15.5, 29.1, SAVUSHKINA_YAW + math.pi, +1),
        (15.5, 30.9, SAVUSHKINA_YAW + math.pi, 0),
        (28.0, 30.0, SAVUSHKINA_YAW + math.pi, 0),
        (1.6, -15.5, SAVUSHKINA_YAW + math.pi * 0.5, 0),
        (-1.6, 43.5, SAVUSHKINA_YAW - math.pi * 0.5, 0),
    ):
        _add_lane_arrow(bm_street, au, av, ayaw, z_paint, m_paint, turn_dir=tdir)

    # 2. TWIN 1.524m RUSSIAN-GAUGE TRAMWAY TRACKS + CATENARY H-POLES & WIRES
    # Centered at v = +16.2m (Track 1 Eastbound v=+14.5m, Track 2 Westbound v=+17.9m)
    tram_u0, tram_u1 = -84.0, 84.0
    tram_len = tram_u1 - tram_u0
    v_tr1, v_tr2 = 14.5, 17.9
    gauge_half = 1.524 * 0.5
    # Ballast bed + Turistskaya flush level-crossing apron
    p_bed_x, p_bed_y = _uv_to_inter_xy(0.0, 16.2)
    _add_box_prim(bm_street, (p_bed_x, p_bed_y, z_gnd + 0.08), (tram_len, 6.2, 0.16), yaw=SAVUSHKINA_YAW, mat_index=m_gran_dark)
    # Flush crossing slab across Turistskaya (u in [-5.4, 5.4])
    _add_box_prim(bm_street, (p_bed_x, p_bed_y, z_asph + 0.005), (10.8, 6.4, 0.14), yaw=SAVUSHKINA_YAW, mat_index=m_rubber)

    # Concrete sleepers every 0.72m outside level crossing
    u_sl = tram_u0 + 0.6
    while u_sl <= tram_u1 - 0.6:
        if abs(u_sl) > 5.2:
            for vc in (v_tr1, v_tr2):
                sx, sy = _uv_to_inter_xy(u_sl, vc)
                _add_box_prim(bm_street, (sx, sy, z_gnd + 0.145), (0.22, 2.35, 0.10), yaw=SAVUSHKINA_YAW, mat_index=m_gran_dark)
        u_sl += 0.72

    # 4 Continuous steel tramway rails (1.524m gauge on both tracks)
    for vc in (v_tr1, v_tr2):
        for rg in (-gauge_half, gauge_half):
            rx, ry = _uv_to_inter_xy(0.0, vc + rg)
            _add_box_prim(bm_street, (rx, ry, z_rail_top - 0.03), (tram_len, 0.075, 0.075), yaw=SAVUSHKINA_YAW, mat_index=m_rail)

    # 6 Steel Catenary H-Poles straddling twin tramway + overhead contact/messenger wires
    pole_us = (-72.0, -42.0, -10.5, 10.5, 42.0, 72.0)
    z_wire = z_gnd + 5.65
    z_mess = z_gnd + 6.25
    for pu in pole_us:
        for pv in (12.6, 19.8):
            px, py = _uv_to_inter_xy(pu, pv)
            _add_strut(bm_street, (px, py, z_gnd), (px, py, z_mess + 0.45), radius=0.11, segments=8, mat_index=m_mullion, r_top=0.085)
        # Crossbeam bridge spanning across both tracks
        p_l = _uv_to_inter_xy(pu, 12.5)
        p_r = _uv_to_inter_xy(pu, 19.9)
        _add_strut(bm_street, (p_l[0], p_l[1], z_mess + 0.25), (p_r[0], p_r[1], z_mess + 0.25), radius=0.075, segments=6, mat_index=m_mullion)
        for vc in (v_tr1, v_tr2):
            dx_d, dy_d = _uv_to_inter_xy(pu, vc)
            _add_strut(bm_street, (dx_d, dy_d, z_wire), (dx_d, dy_d, z_mess + 0.25), radius=0.03, segments=4, mat_index=m_steel)
    # Continuous overhead contact & messenger wires
    for vc in (v_tr1, v_tr2):
        w0 = _uv_to_inter_xy(tram_u0, vc)
        w1 = _uv_to_inter_xy(tram_u1, vc)
        _add_strut(bm_street, (w0[0], w0[1], z_wire), (w1[0], w1[1], z_wire), radius=0.018, segments=4, mat_index=m_steel)
        _add_strut(bm_street, (w0[0], w0[1], z_mess), (w1[0], w1[1], z_mess), radius=0.014, segments=4, mat_index=m_steel)

    # 3. 4 CANTILEVERED TRAFFIC-LIGHT GANTRIES (`светофоры`)
    gantry_specs = [
        # (pole_u, pole_v, arm_dir_yaw, active_green_savushkina)
        (-6.2, -5.6, SAVUSHKINA_YAW + math.pi * 0.5, True),    # SW corner -> arm North over Sav_S
        (6.2, -5.6, SAVUSHKINA_YAW + math.pi, False),           # SE corner -> arm West over Tur_S
        (6.2, 33.6, SAVUSHKINA_YAW - math.pi * 0.5, True),    # NE corner -> arm South over Sav_N
        (-6.2, 33.6, SAVUSHKINA_YAW, False),                    # NW corner -> arm East over Tur_N
    ]
    for gu, gv, arm_yaw, is_green_phase in gantry_specs:
        px, py = _uv_to_inter_xy(gu, gv)
        ax, ay = math.cos(arm_yaw), math.sin(arm_yaw)
        # Vertical tapered steel mast + pedestrian signal box at Z=+2.6m
        _add_strut(bm_street, (px, py, z_gnd + 0.05), (px, py, z_gnd + 6.15), radius=0.14, segments=8, mat_index=m_mullion, r_top=0.10)
        _add_box_prim(bm_street, (px + 0.18 * ax, py + 0.18 * ay, z_gnd + 2.65), (0.20, 0.24, 0.56), yaw=arm_yaw, mat_index=m_mullion)
        _add_box_prim(bm_led, (px + 0.29 * ax, py + 0.29 * ay, z_gnd + 2.78), (0.04, 0.16, 0.16), yaw=arm_yaw, mat_index=m_sig_red if is_green_phase else m_green)
        _add_box_prim(bm_led, (px + 0.29 * ax, py + 0.29 * ay, z_gnd + 2.52), (0.04, 0.16, 0.16), yaw=arm_yaw, mat_index=m_green if is_green_phase else m_sig_red)
        # Sweeping horizontal cantilever arm (`5.8m` reach at Z=+5.65m)
        arm_end = (px + 5.8 * ax, py + 5.8 * ay, z_gnd + 5.75)
        _add_strut(bm_street, (px, py, z_gnd + 5.55), arm_end, radius=0.085, segments=6, mat_index=m_mullion, r_top=0.055)
        # 2 Overhead tricolor traffic signal heads hanging from cantilever arm
        for reach in (2.9, 5.1):
            hx, hy = px + reach * ax, py + reach * ay
            _add_box_prim(bm_street, (hx, hy, z_gnd + 5.15), (0.34, 0.30, 0.96), yaw=arm_yaw, mat_index=m_mullion)
            for l_off, l_mat in ((0.28, m_sig_red), (0.0, m_sig_amber), (-0.28, m_green)):
                # Only illuminate active lens brightly (`red` on Turistskaya, `green` on Savushkina)
                is_lit = (is_green_phase and l_mat == m_green) or ((not is_green_phase) and l_mat == m_sig_red)
                if is_lit:
                    _add_box_prim(bm_led, (hx, hy, z_gnd + 5.15 + l_off), (0.36, 0.16, 0.16), yaw=arm_yaw, mat_index=l_mat)
                else:
                    _add_box_prim(bm_street, (hx, hy, z_gnd + 5.15 + l_off), (0.35, 0.14, 0.14), yaw=arm_yaw, mat_index=m_rubber)

    # 4. FINE STREET FURNITURE: SILVER GUARDRAILS, TACTILE CURB RAMPS, BIKE RACKS & WASTE BINS
    # 4A. Tactile yellow curb ramps at all 8 crosswalk curb approaches
    curb_ramps = [
        (-7.2, -4.6, SAVUSHKINA_YAW),
        (7.2, -4.6, SAVUSHKINA_YAW),
        (-7.2, 32.6, SAVUSHKINA_YAW),
        (7.2, 32.6, SAVUSHKINA_YAW),
        (-3.8, -7.2, SAVUSHKINA_YAW + math.pi * 0.5),
        (3.8, -7.2, SAVUSHKINA_YAW + math.pi * 0.5),
        (-3.8, 35.2, SAVUSHKINA_YAW + math.pi * 0.5),
        (3.8, 35.2, SAVUSHKINA_YAW + math.pi * 0.5),
    ]
    for ru, rv, ryaw in curb_ramps:
        rx, ry = _uv_to_inter_xy(ru, rv)
        _add_box_prim(bm_street, (rx, ry, z_walk + 0.012), (2.90, 0.85, 0.04), yaw=ryaw, mat_index=m_gran_light)
        _add_box_prim(bm_street, (rx, ry, z_walk + 0.036), (2.70, 0.55, 0.018), yaw=ryaw, mat_index=m_tactile)

    # 4B. Silver pedestrian intersection guardrails (`пешеходные перильные ограждения`)
    rail_runs = [
        # (u0, v0, u1, v1) cleanly set back behind curbs & gapped at crosswalks/portals
        (-11.8, -4.85, -9.2, -4.85),    # SW Sav_S
        (-4.15, -15.8, -4.15, -9.2),    # SW Tur_S
        (9.2, -4.85, 16.4, -4.85),      # SE Sav_S
        (4.15, -15.8, 4.15, -9.2),      # SE Tur_S
        (9.2, 32.85, 14.8, 32.85),      # NE Sav_N
        (4.15, 37.2, 4.15, 44.0),       # NE Tur_N
        (-11.6, 32.85, -9.2, 32.85),    # NW Sav_N
        (-4.15, 37.2, -4.15, 44.0),     # NW Tur_N
        (-8.6, 12.2, -5.6, 12.2),       # Median West South
        (-8.6, 19.8, -5.6, 19.8),       # Median West North
        (5.6, 12.2, 8.6, 12.2),         # Median East South
        (5.6, 19.8, 8.6, 19.8),         # Median East North
    ]
    for u0, v0, u1, v1 in rail_runs:
        p0 = _uv_to_inter_xy(u0, v0)
        p1 = _uv_to_inter_xy(u1, v1)
        seg_len = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        # Top & bottom horizontal brushed-stainless rails (`z=+0.95m` and `z=+0.18m`)
        _add_strut(bm_street, (p0[0], p0[1], z_walk + 0.96), (p1[0], p1[1], z_walk + 0.96), radius=0.032, segments=6, mat_index=m_steel)
        _add_strut(bm_street, (p0[0], p0[1], z_walk + 0.18), (p1[0], p1[1], z_walk + 0.18), radius=0.026, segments=6, mat_index=m_steel)
        # End posts & infill vertical pickets every ~0.48m
        n_pickets = max(2, int(round(seg_len / 0.48)))
        for pi in range(n_pickets + 1):
            tp = pi / n_pickets
            px = p0[0] + tp * (p1[0] - p0[0])
            py = p0[1] + tp * (p1[1] - p0[1])
            is_end = (pi == 0 or pi == n_pickets or pi % 3 == 0)
            _add_strut(
                bm_street,
                (px, py, z_walk + (0.0 if is_end else 0.18)),
                (px, py, z_walk + (1.02 if is_end else 0.96)),
                radius=0.036 if is_end else 0.016,
                segments=6 if is_end else 4,
                mat_index=m_steel,
            )

    # 4C. Curved Steel Bike Racks (`велопарковки`, 5 brushed-stainless inverted-U hoops each)
    for bru, brv in ((-10.5, -21.5), (8.5, 44.5)):
        bx_r, by_r = _uv_to_inter_xy(bru, brv)
        _add_box_prim(bm_street, (bx_r, by_r, z_walk + 0.02), (3.8, 1.35, 0.05), yaw=SAVUSHKINA_YAW, mat_index=m_gran_dark)
        for hi in range(-2, 3):
            hx_r, hy_r = _uv_to_inter_xy(bru + hi * 0.72, brv)
            l_p0 = (hx_r - 0.36 * SAV_VX, hy_r - 0.36 * SAV_VY, z_walk + 0.04)
            l_p1 = (hx_r - 0.36 * SAV_VX, hy_r - 0.36 * SAV_VY, z_walk + 0.78)
            r_p0 = (hx_r + 0.36 * SAV_VX, hy_r + 0.36 * SAV_VY, z_walk + 0.04)
            r_p1 = (hx_r + 0.36 * SAV_VX, hy_r + 0.36 * SAV_VY, z_walk + 0.78)
            m_pt = (hx_r, hy_r, z_walk + 0.86)
            _add_strut(bm_street, l_p0, l_p1, radius=0.026, segments=6, mat_index=m_steel)
            _add_strut(bm_street, r_p0, r_p1, radius=0.026, segments=6, mat_index=m_steel)
            _add_strut(bm_street, l_p1, m_pt, radius=0.026, segments=6, mat_index=m_steel)
            _add_strut(bm_street, m_pt, r_p1, radius=0.026, segments=6, mat_index=m_steel)

    # 4D. 8 Cylindrical Brushed-Stainless & Dark-Slate Waste Bins (`урны`)
    for wbu, wbv in (
        (-13.8, -21.5), (-32.2, -21.5), (11.8, 44.5), (29.8, 44.5),
        (-47.8, -6.8), (55.5, 35.4), (-31.5, -7.8), (38.5, 37.8),
    ):
        wx_b, wy_b = _uv_to_inter_xy(wbu, wbv)
        _add_disc_prism(bm_street, wx_b, wy_b, 0.21, 0.21, z_walk, z_walk + 0.76, segments=10, mat_side=m_mullion, mat_top=m_steel)
        _add_disc_prism(bm_street, wx_b, wy_b, 0.23, 0.19, z_walk + 0.76, z_walk + 0.88, segments=10, mat_side=m_steel, mat_top=m_steel)

    # 5. PARKED AZURE-BLUE SPb CITY BUS AT SAVUSHKINA_SOUTH STOP 1 + 2 OFF-LANE CURB-PARKED CARS
    # Dedicated bus lay-by apron along Savushkina_South Stop 1 (`u=-44.4, v=-4.4`, clear of moving traffic!)
    bay_x, bay_y = _uv_to_inter_xy(-44.4, -4.4)
    _add_box_prim(bm_street, (bay_x, bay_y, z_asph - 0.04), (16.5, 3.2, 0.08), yaw=SAVUSHKINA_YAW, mat_index=m_rubber)
    bus_x, bus_y = _uv_to_inter_xy(-44.4, -4.3)
    _add_box_prim(bm_vehicles, (bus_x, bus_y, z_asph + 1.52), (11.8, 2.52, 2.68), yaw=SAVUSHKINA_YAW, mat_index=m_azure)
    _add_box_prim(bm_vehicles, (bus_x, bus_y, z_asph + 2.92), (11.2, 2.34, 0.24), yaw=SAVUSHKINA_YAW, mat_index=m_pearl)
    _add_box_prim(bm_glass, (bus_x, bus_y, z_asph + 1.82), (11.84, 2.54, 1.12), yaw=SAVUSHKINA_YAW, mat_index=m_glass)
    _add_box_prim(bm_led, (bus_x + 5.91 * SAV_UX, bus_y + 5.91 * SAV_UY, z_asph + 2.52), (0.04, 1.35, 0.22), yaw=SAVUSHKINA_YAW, mat_index=m_sig_amber)
    for lv in (-0.95, 0.95):
        _add_box_prim(bm_led, (bus_x + 5.92 * SAV_UX + lv * SAV_VX, bus_y + 5.92 * SAV_UY + lv * SAV_VY, z_asph + 0.72), (0.05, 0.34, 0.18), yaw=SAVUSHKINA_YAW, mat_index=m_white)
    for ax_u in (-3.6, 3.6):
        for ax_v in (-1.22, 1.22):
            wx, wy = _uv_to_inter_xy(-44.4 + ax_u, -4.3 + ax_v)
            _add_wheel(bm_vehicles, (wx, wy, z_asph + 0.44), SAVUSHKINA_YAW, radius=0.44, width=0.26, mat_tire=m_veh_rubber, mat_rim=m_veh_steel)

    # 2 Curb-Parked Cars strictly outside all driving lanes & tramway tracks
    car_specs = [
        # (u, v, yaw, body_mat_idx)
        (41.5, 34.4, SAVUSHKINA_YAW + math.pi, m_silver),   # North curb pocket east of Portal NE
        (-40.5, -12.8, SAVUSHKINA_YAW, m_pearl),           # Off-lane pocket west of Pavilion 1
    ]
    for cu, cv, cyaw, cmat in car_specs:
        cx_c, cy_c = _uv_to_inter_xy(cu, cv)
        cux, cuy = math.cos(cyaw), math.sin(cyaw)
        cvx, cvy = -cuy, cux
        _add_box_prim(bm_vehicles, (cx_c, cy_c, z_asph + 0.56), (4.48, 1.84, 0.72), yaw=cyaw, mat_index=cmat)
        _add_tapered_prism(
            bm_vehicles,
            (cx_c - 0.22 * cux, cy_c - 0.22 * cuy),
            z_asph + 0.90,
            z_asph + 1.46,
            (2.55, 1.66),
            (1.92, 1.38),
            yaw=cyaw,
            mat_index=cmat,
            mat_top=cmat,
        )
        _add_box_prim(bm_glass, (cx_c - 0.22 * cux, cy_c - 0.22 * cuy, z_asph + 1.16), (2.32, 1.56, 0.44), yaw=cyaw, mat_index=m_glass)
        for wu in (-1.35, 1.35):
            for wv in (-0.90, 0.90):
                wx = cx_c + wu * cux + wv * cvx
                wy = cy_c + wu * cuy + wv * cvy
                _add_wheel(bm_vehicles, (wx, wy, z_asph + 0.30), cyaw, radius=0.30, width=0.20, mat_tire=m_veh_rubber, mat_rim=m_veh_steel)
        for wv in (-0.64, 0.64):
            hx = cx_c + 2.25 * cux + wv * cvx
            hy = cy_c + 2.25 * cuy + wv * cvy
            _add_box_prim(bm_led, (hx, hy, z_asph + 0.58), (0.04, 0.30, 0.14), yaw=cyaw, mat_index=m_white)
            tx = cx_c - 2.25 * cux + wv * cvx
            ty = cy_c - 2.25 * cuy + wv * cvy
            _add_box_prim(bm_led, (tx, ty, z_asph + 0.60), (0.04, 0.30, 0.14), yaw=cyaw, mat_index=m_sig_red)


# ==============================================================================
# PUBLIC ENTRY POINT
# ==============================================================================

def build_begovaya_metro_complex(parent_col, mats, z_sampler=None) -> list:
    """
    Builds the complete St. Petersburg Metro Station "Беговая" complex inside
    collection `"SPB_Metro_Begovaya"` (stage=2, zero TEX_IMAGE, zero None slots).
    Returns list of created bpy.types.Object meshes.
    """
    mats = mats if mats is not None else {}
    col = _get_or_create_col("SPB_Metro_Begovaya", parent=parent_col)

    # Resolve all procedural PBR materials with clean fallbacks (0 TEX_IMAGE nodes)
    mat_glass = _resolve_mat(
        mats,
        ["metro_green_glass", "begovaya_metro_glass", "atrium_clear_glass", "glass"],
        "Fallback_Begovaya_Glass",
        base_color=(0.16, 0.40, 0.42, 1.0),
        metallic=0.12,
        roughness=0.05,
        transmission=0.52,
        alpha=0.55,
        ior=1.51,
        coat=0.80,
        register_key="begovaya_metro_glass",
    )
    mat_green_led = _resolve_mat(
        mats,
        ["begovaya_metro_green_led", "exit_sign_green"],
        "Fallback_Begovaya_Green_LED",
        base_color=(0.0, 0.323, 0.067, 1.0),
        metallic=0.0,
        roughness=0.22,
        emission_color=(0.0, 0.323, 0.067, 1.0),
        emission_strength=1.4,
        register_key="begovaya_metro_green_led",
    )
    mat_sign_bg = _resolve_mat(
        mats,
        ["begovaya_sign_bg_emerald"],
        "Fallback_Begovaya_Sign_BG_Emerald",
        base_color=(0.0, 0.22, 0.05, 1.0),
        metallic=0.0,
        roughness=0.28,
        emission_color=(0.0, 0.22, 0.05, 1.0),
        emission_strength=0.28,
        register_key="begovaya_sign_bg_emerald",
    )
    mat_white_led = _resolve_mat(
        mats,
        [],
        "Mat_Begovaya_White_Sign_LED",
        base_color=(0.98, 0.99, 1.0, 1.0),
        metallic=0.0,
        roughness=0.16,
        emission_color=(0.96, 0.99, 1.0, 1.0),
        emission_strength=2.2,
    )
    mat_prop_led = _resolve_mat(
        mats,
        [],
        "Mat_Begovaya_Propeller_LED",
        base_color=(0.96, 0.98, 1.0, 1.0),
        metallic=0.0,
        roughness=0.16,
        emission_color=(0.92, 0.97, 1.0, 1.0),
        emission_strength=6.5,
    )
    mat_cove_led = _resolve_mat(
        mats,
        ["waterfront_step_cove_led", "plaza_warm_led"],
        "Fallback_Begovaya_Cove_LED",
        base_color=(1.0, 0.84, 0.56, 1.0),
        roughness=0.20,
        emission_color=(1.0, 0.78, 0.42, 1.0),
        emission_strength=3.2,
    )
    mat_lamp = _resolve_mat(
        mats,
        ["street_lamp_warm"],
        "Fallback_Begovaya_Lamp_Warm",
        base_color=(1.0, 0.82, 0.48, 1.0),
        roughness=0.20,
        emission_color=(1.0, 0.76, 0.36, 1.0),
        emission_strength=8.0,
    )
    mat_granite_dark = _resolve_mat(
        mats,
        ["metro_floor_granite_black", "waterfront_granite", "embankment"],
        "Fallback_Begovaya_Granite_Dark",
        base_color=(0.10, 0.11, 0.12, 1.0),
        roughness=0.28,
        coat=0.65,
    )
    mat_granite_light = _resolve_mat(
        mats,
        ["promenade_granite", "plaza_granite_radial", "park300_granite_warm"],
        "Fallback_Begovaya_Granite_Light",
        base_color=(0.52, 0.50, 0.48, 1.0),
        roughness=0.46,
    )
    mat_steel = _resolve_mat(
        mats,
        ["brushed_stainless", "steel_spire"],
        "Fallback_Begovaya_Stainless",
        base_color=(0.76, 0.78, 0.80, 1.0),
        metallic=0.92,
        roughness=0.24,
    )
    mat_mullion = _resolve_mat(
        mats,
        ["mullion", "crane_dark"],
        "Fallback_Begovaya_Mullion",
        base_color=(0.11, 0.12, 0.14, 1.0),
        metallic=0.82,
        roughness=0.30,
    )
    mat_rubber = _resolve_mat(
        mats,
        ["road_asphalt"],
        "Fallback_Begovaya_Rubber",
        base_color=(0.06, 0.065, 0.07, 1.0),
        roughness=0.78,
    )
    mat_tactile = _resolve_mat(
        mats,
        ["visitor_tactile_yellow"],
        "Fallback_Begovaya_Tactile",
        base_color=(0.90, 0.72, 0.08, 1.0),
        roughness=0.55,
    )
    mat_wood = _resolve_mat(
        mats,
        ["visitor_oak_treads", "cottage_wall_wood"],
        "Fallback_Begovaya_Wood",
        base_color=(0.42, 0.28, 0.16, 1.0),
        roughness=0.62,
    )
    mat_foliage = _resolve_mat(
        mats,
        ["baltic_birch_foliage", "visitor_foliage_canopy", "baltic_pine_foliage"],
        "Fallback_Begovaya_Foliage",
        base_color=(0.10, 0.26, 0.08, 1.0),
        roughness=0.68,
    )
    mat_birch_bark = _resolve_mat(
        mats,
        ["nordic_birch_bark", "tree_trunk_bark"],
        "Fallback_Begovaya_Nordic_Birch_Bark",
        base_color=(0.82, 0.81, 0.78, 1.0),
        roughness=0.76,
    )
    mat_paint_white = _resolve_mat(
        mats,
        ["crosswalk_white_paint", "visitor_white_sculpt"],
        "Fallback_Crosswalk_White_Paint",
        base_color=(0.88, 0.89, 0.89, 1.0),
        roughness=0.68,
        register_key="crosswalk_white_paint",
    )
    mat_tram_rail = _resolve_mat(
        mats,
        ["tram_rails_steel", "brushed_stainless"],
        "Fallback_Tram_Rails_Steel",
        base_color=(0.56, 0.58, 0.60, 1.0),
        metallic=0.92,
        roughness=0.24,
        register_key="tram_rails_steel",
    )
    mat_transit_cobalt = _resolve_mat(
        mats,
        ["exhibition_cobalt_blue"],
        "Mat_Begovaya_SPB_Transit_Cobalt",
        base_color=(0.025, 0.145, 0.48, 1.0),
        metallic=0.35,
        roughness=0.26,
        coat=0.65,
    )
    mat_transit_azure = _resolve_mat(
        mats,
        [],
        "Mat_Begovaya_SPB_Bus_Azure",
        base_color=(0.04, 0.42, 0.72, 1.0),
        metallic=0.30,
        roughness=0.28,
        coat=0.60,
    )
    mat_car_pearl = _resolve_mat(
        mats,
        [],
        "Mat_Begovaya_Car_Pearl",
        base_color=(0.84, 0.84, 0.82, 1.0),
        metallic=0.30,
        roughness=0.22,
        coat=0.80,
    )
    mat_car_silver = _resolve_mat(
        mats,
        [],
        "Mat_Begovaya_Car_Silver",
        base_color=(0.64, 0.66, 0.69, 1.0),
        metallic=0.78,
        roughness=0.24,
        coat=0.75,
    )
    mat_car_dark = _resolve_mat(
        mats,
        [],
        "Mat_Begovaya_Car_Graphite",
        base_color=(0.12, 0.13, 0.15, 1.0),
        metallic=0.72,
        roughness=0.26,
        coat=0.75,
    )
    mat_car_crimson = _resolve_mat(
        mats,
        [],
        "Mat_Begovaya_Car_Crimson",
        base_color=(0.48, 0.05, 0.06, 1.0),
        metallic=0.65,
        roughness=0.26,
        coat=0.75,
    )
    mat_sig_red = _resolve_mat(
        mats,
        ["beacon"],
        "Mat_Begovaya_Signal_Red_LED",
        base_color=(0.95, 0.05, 0.04, 1.0),
        roughness=0.20,
        emission_color=(1.0, 0.05, 0.03, 1.0),
        emission_strength=9.0,
    )
    mat_sig_amber = _resolve_mat(
        mats,
        [],
        "Mat_Begovaya_Signal_Amber_LED",
        base_color=(1.0, 0.62, 0.04, 1.0),
        roughness=0.20,
        emission_color=(1.0, 0.56, 0.04, 1.0),
        emission_strength=7.0,
    )
    mat_cabin_warm = _resolve_mat(
        mats,
        [],
        "Mat_Begovaya_Tram_Cabin_Warm_LED",
        base_color=(1.0, 0.90, 0.72, 1.0),
        roughness=0.18,
        emission_color=(1.0, 0.86, 0.60, 1.0),
        emission_strength=3.8,
    )

    font_obj = _load_cyrillic_font()

    # Dedicated BMesh builders mapped cleanly to 8 named objects (`>= 4` objects, `Glass` & `LED` separated for animation)
    bm_plaza = bmesh.new()
    plaza_mats = [mat_granite_light, mat_granite_dark, mat_tactile, mat_steel, mat_mullion, mat_wood, mat_foliage, mat_birch_bark]
    plaza_idx = {
        "granite_light": 0, "granite_dark": 1, "tactile": 2, "steel": 3,
        "mullion": 4, "wood": 5, "foliage": 6, "birch_bark": 7,
    }

    bm_pav_struct = bmesh.new()
    pav_mats = [mat_granite_dark, mat_granite_light, mat_mullion, mat_steel, mat_rubber, mat_tactile]
    pav_idx = {
        "granite_dark": 0, "granite_light": 1, "mullion": 2, "steel": 3, "rubber": 4, "tactile": 5,
    }

    bm_glass = bmesh.new()
    glass_mats = [mat_glass]
    glass_idx = {"glass": 0}

    bm_portals = bmesh.new()
    portal_mats = [mat_granite_dark, mat_granite_light, mat_mullion, mat_steel, mat_tactile]
    portal_idx = {
        "granite_dark": 0, "granite_light": 1, "mullion": 2, "steel": 3, "tactile": 4,
    }

    bm_totems = bmesh.new()
    totem_mats = [mat_granite_dark, mat_mullion, mat_steel, mat_wood]
    totem_idx = {"granite_dark": 0, "mullion": 1, "steel": 2, "wood": 3}

    bm_street = bmesh.new()
    street_mats = [mat_paint_white, mat_tram_rail, mat_mullion, mat_steel, mat_granite_dark, mat_rubber, mat_granite_light, mat_tactile]
    street_idx = {
        "paint": 0, "rail": 1, "mullion": 2, "steel": 3,
        "granite_dark": 4, "rubber": 5, "granite_light": 6, "tactile": 7,
    }

    bm_vehicles = bmesh.new()
    veh_mats = [mat_transit_cobalt, mat_transit_azure, mat_car_pearl, mat_car_silver, mat_car_dark, mat_car_crimson, mat_steel, mat_rubber]
    veh_idx = {
        "cobalt": 0, "azure": 1, "pearl": 2, "silver": 3,
        "dark": 4, "crimson": 5, "steel": 6, "rubber": 7,
    }

    bm_led = bmesh.new()
    led_mats = [mat_green_led, mat_sign_bg, mat_white_led, mat_cove_led, mat_prop_led, mat_lamp, mat_sig_red, mat_sig_amber, mat_cabin_warm]
    led_idx = {
        "green_led": 0, "sign_bg": 1, "white_led": 2, "cove_led": 3,
        "prop_led": 4, "lamp": 5, "sig_red": 6, "sig_amber": 7, "cabin_warm": 8,
    }

    # Build Plaza & South Pedestrian Avenue
    _build_plaza_and_south_avenue(z_sampler, bm_plaza, bm_led, plaza_idx, led_idx)

    # Build Intersection Streetscape (Crosswalks, Traffic Lights, Tramway + Витязь-М Tram, Bus & 8 Cars)
    _build_intersection_streetscape(
        z_sampler, bm_street, bm_vehicles, bm_glass, bm_led,
        street_idx, veh_idx, glass_idx, led_idx,
    )

    # Build Pavilion No. 1 (SW) & Pavilion No. 2 (NE)
    for tag, c_xy, lu, lv, d_sign in PAVILION_SPECS:
        z_g = _terrain_z_at(c_xy[0], c_xy[1], z_sampler)
        _build_pavilion(
            tag, c_xy, lu, lv, d_sign, z_g,
            bm_pav_struct, bm_glass, bm_led, font_obj,
            pav_idx, glass_idx, led_idx,
        )

    # Build 4 OSM Underground Passageway Granite Staircase Portals
    for tag, p_top, p_bot in PORTAL_SPECS:
        z_g = _terrain_z_at(p_top[0], p_top[1], z_sampler)
        _build_passage_portal(
            tag, p_top, p_bot, z_g,
            bm_portals, bm_glass, bm_led, font_obj,
            portal_idx, glass_idx, led_idx,
        )

    # Build 3 Line-3 Glowing Emerald "М" Totem Pylons
    for tag, t_xy, t_yaw in TOTEM_SPECS:
        z_g = _terrain_z_at(t_xy[0], t_xy[1], z_sampler)
        _build_metro_totem(t_xy, t_yaw, z_g, bm_totems, bm_led, font_obj, totem_idx, led_idx)

    # Build 2 Modern Glass Savushkina Transit Stops
    for tag, s_xy, s_yaw, f_sign in TRANSIT_STOP_SPECS:
        z_g = _terrain_z_at(s_xy[0], s_xy[1], z_sampler)
        _build_transit_stop(
            s_xy, s_yaw, f_sign, z_g,
            bm_totems, bm_glass, bm_led, font_obj,
            totem_idx, glass_idx, led_idx,
        )

    # Build 3 Illuminated Wayfinding Steles
    for tag, w_xy, w_yaw in STELE_SPECS:
        z_g = _terrain_z_at(w_xy[0], w_xy[1], z_sampler)
        _build_wayfinding_stele(w_xy, w_yaw, z_g, bm_totems, bm_led, font_obj, totem_idx, led_idx)

    # Finalize all 8 objects cleanly inside "SPB_Metro_Begovaya" (stage=2)
    created = []
    specs = [
        (bm_plaza, "Mesh_SPB_Metro_Begovaya_Plaza_And_Avenue", "SPB_Metro_Begovaya_Plaza_And_Avenue", plaza_mats),
        (bm_pav_struct, "Mesh_SPB_Metro_Begovaya_Pavilions_Structure", "SPB_Metro_Begovaya_Pavilions_Structure", pav_mats),
        (bm_glass, "Mesh_SPB_Metro_Begovaya_Pavilions_Glass", "SPB_Metro_Begovaya_Pavilions_Glass", glass_mats),
        (bm_portals, "Mesh_SPB_Metro_Begovaya_Passage_Portals", "SPB_Metro_Begovaya_Passage_Portals", portal_mats),
        (bm_totems, "Mesh_SPB_Metro_Begovaya_Totems_And_Stops", "SPB_Metro_Begovaya_Totems_And_Stops", totem_mats),
        (bm_street, "Mesh_SPB_Metro_Begovaya_Street_Markings_And_Tramway", "SPB_Metro_Begovaya_Street_Markings_And_Tramway", street_mats),
        (bm_vehicles, "Mesh_SPB_Metro_Begovaya_Traffic_And_Transit_Vehicles", "SPB_Metro_Begovaya_Traffic_And_Transit_Vehicles", veh_mats),
        (bm_led, "Mesh_SPB_Metro_Begovaya_LED_Signage", "SPB_Metro_Begovaya_LED_Signage", led_mats),
    ]
    for bm, m_name, o_name, m_list in specs:
        obj = _finalize_bmesh_obj(bm, m_name, o_name, col, m_list, stage=2)
        if obj is not None:
            created.append(obj)

    # Sprint 26: Build real St. Petersburg Metro Line 3 10.3m Double-Track Undersea TBM Tunnel
    # («Надежда»), Underground Station «Беговая», Underground & Surface Station «Зенит»,
    # 2 Animated 6-Car «НеВа» Trains, and Underground Cycles Lighting in sibling collection
    # "SPB_Metro_Line3_Tunnel_And_Stations".
    line3_objs = _build_metro_line3_undersea_tunnel_and_stations(
        parent_col=parent_col,
        mats=mats,
        z_sampler=z_sampler,
        font_obj=font_obj,
    )
    created.extend(line3_objs)

    return created


# ==============================================================================
# SPRINT 26 — ST. PETERSBURG METRO LINE 3:
# 10.3m DOUBLE-TRACK UNDERSEA TBM TUNNEL («НАДЕЖДА»), UNDERGROUND STATIONS
# «БЕГОВАЯ» & «ЗЕНИТ», & 2 ANIMATED 6-CAR «НЕВА» (81-556.2) TRAINS
# ==============================================================================

ZENIT_PLATFORM_XY = (1886.5, -1677.0)
ZENIT_AZIMUTH_NORTH = math.radians(88.7)
ZENIT_NORTH_DIR = (math.cos(ZENIT_AZIMUTH_NORTH), math.sin(ZENIT_AZIMUTH_NORTH))
ZENIT_PAV_NORTH_XY = (1889.4, -1607.5)
ZENIT_PAV_SOUTH_XY = (1886.2, -1744.9)

# Sprint 37 (Block G): 10 verified walkable world (x, y, z) spots on the Metro «Зенит»
# North Surface Esplanade (`Z = 0.728m`, strictly >= 2.2m clear of pavilion doors,
# bollards, benches, bike racks, totems, lamps, manholes & `metro_04` camera (1848,-1622,3.6))
# exported for `@city_life_h`!
METRO_ZENIT_PLAZA_SPOTS = (
    (1877.6, -1609.2, 0.728),
    (1876.2, -1604.5, 0.728),
    (1874.5, -1613.8, 0.728),
    (1871.0, -1606.8, 0.728),
    (1869.2, -1600.4, 0.728),
    (1866.8, -1612.4, 0.728),
    (1863.5, -1604.2, 0.728),
    (1860.4, -1615.6, 0.728),
    (1875.0, -1596.2, 0.728),
    (1867.5, -1618.2, 0.728),
)

BEG_NORTH_DIR = (0.25126, 0.96792)  # Turistskaya Street South->North unit vector

METRO_STATION_LEN = 162.0
METRO_STATION_RAIL_Z = -18.50
METRO_STATION_CENTER_Z = -15.85     # Z_rail = Z_center - 2.65
METRO_STATION_PLAT_Z = -17.40       # Z_rail + 1.10
METRO_TUNNEL_DEEP_CENTER_Z = -25.50 # Z_crown = -20.35 (18.15m below Z_seabed = -2.20m)
METRO_TUNNEL_R_INNER = 4.70
METRO_TUNNEL_R_OUTER = 5.15
METRO_TRACK_HALF_SEP = 1.85         # Twin 1.524m tracks at +-1.85m (3.70m centers)
METRO_GAUGE_HALF = 1.524 * 0.5      # 0.762m


class _Line3Spline:
    """
    Continuous C2-smooth 3D centerline spline for St. Petersburg Metro Line 3:
    - [0 .. 300 m]: North tail tunnel along Turistskaya toward «Богатырская»
    - [300 .. 462 m]: Station «Беговая» (center s=381 m, Z_rail=-18.50 m)
    - [462 .. 2270.6 m]: Undersea 10.3m TBM Tunnel «Надежда» (deepest Z_center=-25.50 m at s=1366.3 m)
    - [2270.6 .. 2432.6 m]: Station «Зенит» (center s=2351.6 m, Z_rail=-18.50 m)
    - [2432.6 .. 2612.6 m]: South tail tunnel curving SE toward «Приморская»
    """

    def __init__(self):
        self.s_beg_start = 300.0
        self.s_beg_mid = 381.0
        self.s_beg_end = 462.0

        bx, by = BEGOVAYA_INTERSECTION_XY
        bnx, bny = BEG_NORTH_DIR
        zx, zy = ZENIT_PLATFORM_XY
        znx, zny = ZENIT_NORTH_DIR

        self.beg_n_portal = (bx + 81.0 * bnx, by + 81.0 * bny)
        self.beg_s_portal = (bx - 81.0 * bnx, by - 81.0 * bny)
        self.zen_n_portal = (zx + 81.0 * znx, zy + 81.0 * zny)
        self.zen_s_portal = (zx - 81.0 * znx, zy - 81.0 * zny)

        chord = math.hypot(
            self.zen_n_portal[0] - self.beg_s_portal[0],
            self.zen_n_portal[1] - self.beg_s_portal[1],
        )
        scale = chord * 0.92
        t0 = (-bnx * scale, -bny * scale)
        t1 = (-znx * scale, -zny * scale)

        # Build dense arc-length table across the undersea Hermite segment
        n_sub = 320
        raw_pts = []
        for i in range(n_sub + 1):
            u = i / n_sub
            u2 = u * u
            u3 = u2 * u
            h00 = 2.0 * u3 - 3.0 * u2 + 1.0
            h10 = u3 - 2.0 * u2 + u
            h01 = -2.0 * u3 + 3.0 * u2
            h11 = u3 - u2
            px = h00 * self.beg_s_portal[0] + h10 * t0[0] + h01 * self.zen_n_portal[0] + h11 * t1[0]
            py = h00 * self.beg_s_portal[1] + h10 * t0[1] + h01 * self.zen_n_portal[1] + h11 * t1[1]
            raw_pts.append((px, py))

        self._sea_pts = raw_pts
        self._sea_s = [0.0]
        for i in range(1, len(raw_pts)):
            d = math.hypot(raw_pts[i][0] - raw_pts[i - 1][0], raw_pts[i][1] - raw_pts[i - 1][1])
            self._sea_s.append(self._sea_s[-1] + d)
        self.undersea_len = self._sea_s[-1]

        self.s_zen_start = self.s_beg_end + self.undersea_len
        self.s_zen_mid = self.s_zen_start + 81.0
        self.s_zen_end = self.s_zen_start + METRO_STATION_LEN
        self.s_deep_mid = self.s_beg_end + 0.5 * self.undersea_len
        self.s_total = self.s_zen_end + 180.0

    def _xy_z_at(self, s: float):
        s_clamped = max(0.0, min(self.s_total, s))
        bnx, bny = BEG_NORTH_DIR
        znx, zny = ZENIT_NORTH_DIR

        if s_clamped <= self.s_beg_end:
            # North tail + Station Begovaya straight along -BEG_NORTH_DIR
            dist_from_n = s_clamped - self.s_beg_start
            px = self.beg_n_portal[0] - dist_from_n * bnx
            py = self.beg_n_portal[1] - dist_from_n * bny
            zc = METRO_STATION_CENTER_Z
            return px, py, zc

        if s_clamped <= self.s_zen_start:
            s_rel = s_clamped - self.s_beg_end
            # Binary search in _sea_s
            lo, hi = 0, len(self._sea_s) - 1
            while lo + 1 < hi:
                mid = (lo + hi) // 2
                if self._sea_s[mid] <= s_rel:
                    lo = mid
                else:
                    hi = mid
            s0, s1 = self._sea_s[lo], self._sea_s[hi]
            frac = (s_rel - s0) / max(1e-6, s1 - s0)
            p0, p1 = self._sea_pts[lo], self._sea_pts[hi]
            px = p0[0] + frac * (p1[0] - p0[0])
            py = p0[1] + frac * (p1[1] - p0[1])
            u = s_rel / max(1e-6, self.undersea_len)
            # Smooth C1 ramp down into deep -25.5m undersea channel (Z_crown <= -16.5m across entire Neva Bay!)
            ramp_u = 0.15
            if u < ramp_u:
                t = u / ramp_u
                dip = t * t * (3.0 - 2.0 * t)
            elif u > 1.0 - ramp_u:
                t = (1.0 - u) / ramp_u
                dip = t * t * (3.0 - 2.0 * t)
            else:
                dip = 1.0
            zc = METRO_STATION_CENTER_Z + (METRO_TUNNEL_DEEP_CENTER_Z - METRO_STATION_CENTER_Z) * dip
            return px, py, zc

        if s_clamped <= self.s_zen_end:
            dist_from_zn = s_clamped - self.s_zen_start
            px = self.zen_n_portal[0] - dist_from_zn * znx
            py = self.zen_n_portal[1] - dist_from_zn * zny
            return px, py, METRO_STATION_CENTER_Z

        # South tail curving gently SE toward Primorskaya (R ~ 950 m)
        ds = s_clamped - self.s_zen_end
        ang0 = ZENIT_AZIMUTH_NORTH + math.pi  # pointing South (-91.3 deg)
        # Gentle curve eastward (+angle)
        k_curv = 0.00095
        ang = ang0 + 0.5 * k_curv * ds
        px = self.zen_s_portal[0] + ds * math.cos(ang)
        py = self.zen_s_portal[1] + ds * math.sin(ang)
        zc = METRO_STATION_CENTER_Z - 1.35 * (ds / 180.0) ** 1.5
        return px, py, zc

    def sample(self, s: float):
        """Returns (center_vec, fwd_vec, right_vec, up_vec, z_rail)."""
        p = Vector(self._xy_z_at(s))
        ds = 0.40
        p_prev = Vector(self._xy_z_at(max(0.0, s - ds)))
        p_next = Vector(self._xy_z_at(min(self.s_total, s + ds)))
        fwd = (p_next - p_prev)
        if fwd.length < 1e-6:
            fwd = Vector((0.0, -1.0, 0.0))
        else:
            fwd.normalize()
        # Horizontal right-hand vector when facing South (+fwd): (fwd.y, -fwd.x, 0)
        right = Vector((fwd.y, -fwd.x, 0.0))
        if right.length < 1e-6:
            right = Vector((-1.0, 0.0, 0.0))
        else:
            right.normalize()
        up = right.cross(fwd).normalized()
        return p, fwd, right, up, p.z - 2.65

    def world_pt(self, s: float, lat: float, z_rel: float) -> Vector:
        """Maps tunnel-local (s, lateral along +right, z relative to Z_center) to world Vector."""
        p, _fwd, right, _up, _zr = self.sample(s)
        return Vector((p.x + right.x * lat, p.y + right.y * lat, p.z + z_rel))


def _sweep_profile_along_s(bm, spline: _Line3Spline, s_vals, profile_2d, closed: bool, mat_index: int, smooth: bool = False):
    """Sweeps a 2D (lat, z_rel) cross-section profile cleanly along `s_vals` into `bm`."""
    if len(s_vals) < 2 or len(profile_2d) < 2:
        return
    rings = []
    for s in s_vals:
        p, _fwd, right, _up, _zr = spline.sample(s)
        ring = [bm.verts.new((p.x + right.x * lx, p.y + right.y * lx, p.z + lz)) for lx, lz in profile_2d]
        rings.append(ring)
    n_p = len(profile_2d)
    n_seg = n_p if closed else (n_p - 1)
    for i in range(len(rings) - 1):
        r0 = rings[i]
        r1 = rings[i + 1]
        for j in range(n_seg):
            jn = (j + 1) % n_p
            try:
                f = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
                f.material_index = mat_index
                if smooth:
                    f.smooth = True
            except ValueError:
                pass


def _add_oriented_box(bm, center_vec: Vector, right_v: Vector, fwd_v: Vector, up_v: Vector, size_rfu, mat_index: int):
    """Emits a 3D box aligned to arbitrary orthonormal frame (right, fwd, up)."""
    hx, hy, hz = size_rfu[0] * 0.5, size_rfu[1] * 0.5, size_rfu[2] * 0.5
    if hx < 1e-4 or hy < 1e-4 or hz < 1e-4:
        return
    rx, ry, rz = right_v.x * hx, right_v.y * hx, right_v.z * hx
    fx, fy, fz = fwd_v.x * hy, fwd_v.y * hy, fwd_v.z * hy
    ux, uy, uz = up_v.x * hz, up_v.y * hz, up_v.z * hz
    cx, cy, cz = center_vec.x, center_vec.y, center_vec.z
    v000 = bm.verts.new((cx - rx - fx - ux, cy - ry - fy - uy, cz - rz - fz - uz))
    v100 = bm.verts.new((cx + rx - fx - ux, cy + ry - fy - uy, cz + rz - fz - uz))
    v110 = bm.verts.new((cx + rx + fx - ux, cy + ry + fy - uy, cz + rz + fz - uz))
    v010 = bm.verts.new((cx - rx + fx - ux, cy - ry + fy - uy, cz - rz + fz - uz))
    v001 = bm.verts.new((cx - rx - fx + ux, cy - ry - fy + uy, cz - rz - fz + uz))
    v101 = bm.verts.new((cx + rx - fx + ux, cy + ry - fy + uy, cz + rz - fz + uz))
    v111 = bm.verts.new((cx + rx + fx + ux, cy + ry + fy + uy, cz + rz + fz + uz))
    v011 = bm.verts.new((cx - rx + fx + ux, cy - ry + fy + uy, cz - rz + fz + uz))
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


def _add_torus_ring(bm, cx: float, cy: float, cz: float, major_r: float, minor_r: float, seg_maj: int = 28, seg_min: int = 8, mat_index: int = 0, smooth: bool = True):
    """Emits a smooth horizontal circular torus ring centered at (cx, cy, cz)."""
    rings = []
    for i in range(seg_maj):
        th = 2.0 * math.pi * i / seg_maj
        ct, st = math.cos(th), math.sin(th)
        ring = []
        for j in range(seg_min):
            ph = 2.0 * math.pi * j / seg_min
            cp, sp = math.cos(ph), math.sin(ph)
            r_cur = major_r + minor_r * cp
            ring.append(bm.verts.new((cx + r_cur * ct, cy + r_cur * st, cz + minor_r * sp)))
        rings.append(ring)
    for i in range(seg_maj):
        r0 = rings[i]
        r1 = rings[(i + 1) % seg_maj]
        for j in range(seg_min):
            jn = (j + 1) % seg_min
            try:
                f = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
                f.material_index = mat_index
                f.smooth = smooth
            except ValueError:
                pass


def _add_propeller_blade(bm_st, bm_led, col_pt: Vector, b_dir: Vector, b_perp: Vector, up_h: Vector, z_prop: float, mat_chrome: int, mat_led: int):
    """
    Lofts one smoothly curved 3D teardrop/airfoil mirror-chrome Begovaya aviation propeller blade
    (`mref_03`, `bp_02b`) curving gracefully upward/outward with a flush recessed circular LED spotlight
    nestled inside its concave underside belly.
    """
    # 9 longitudinal stations from column collar (r=0.45) out to sleek tip (r=1.78)
    # (r_dist, z_lift, half_width, half_thick_top, half_thick_bot)
    stations = [
        (0.45, 0.00, 0.085, 0.055, 0.050),
        (0.62, 0.06, 0.130, 0.072, 0.062),
        (0.80, 0.15, 0.185, 0.088, 0.072),
        (1.00, 0.25, 0.215, 0.095, 0.075),
        (1.20, 0.36, 0.220, 0.092, 0.072),
        (1.40, 0.45, 0.195, 0.078, 0.060),
        (1.58, 0.52, 0.145, 0.058, 0.045),
        (1.72, 0.56, 0.082, 0.036, 0.028),
        (1.80, 0.58, 0.024, 0.014, 0.012),
    ]
    n_prof = 12
    rings = []
    for r_d, z_l, hw, ht, hb in stations:
        c = Vector((col_pt.x + b_dir.x * r_d, col_pt.y + b_dir.y * r_d, z_prop + z_l))
        ring = []
        for k in range(n_prof):
            a = 2.0 * math.pi * k / n_prof
            ca, sa = math.cos(a), math.sin(a)
            # Sleek rounded airfoil/spoon cross-section (slightly fuller top dome, flatter recessed belly)
            tz = ht * sa if sa >= 0.0 else hb * sa * 0.85
            p = c + b_perp * (hw * ca) + up_h * tz
            ring.append(bm_st.verts.new(p))
        rings.append(ring)

    for i in range(len(rings) - 1):
        r0 = rings[i]
        r1 = rings[i + 1]
        for k in range(n_prof):
            kn = (k + 1) % n_prof
            try:
                f = bm_st.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
                f.material_index = mat_chrome
                f.smooth = True
            except ValueError:
                pass
    # Cap tip & root cleanly
    for cap_verts in (tuple(reversed(rings[0])), tuple(rings[-1])):
        try:
            f = bm_st.faces.new(cap_verts)
            f.material_index = mat_chrome
            f.smooth = True
        except ValueError:
            pass

    # Flush circular recessed warm-white LED spotlight embedded in blade's underside belly (r=1.08m)
    dl_r = 1.08
    dl_z = z_prop + 0.22
    dl_c = Vector((col_pt.x + b_dir.x * dl_r, col_pt.y + b_dir.y * dl_r, dl_z))
    _add_disc_prism(bm_led, dl_c.x, dl_c.y, 0.135, 0.135, dl_c.z - 0.022, dl_c.z + 0.022, segments=16, mat_side=mat_led, mat_top=mat_led, smooth=True)


def _add_trophy_cup(bm_st, base_pt: Vector, mat_chrome: int, mat_gold: int, scale: float = 1.0):
    """Builds a sculpted 3D UEFA/Super Cup football trophy on a display plinth (`bp_03b` right)."""
    cx, cy, z0 = base_pt.x, base_pt.y, base_pt.z
    # Stepped plinth + gold collar + stem + flared goblet bowl + rim + twin curved handles
    _add_disc_prism(bm_st, cx, cy, 0.14 * scale, 0.12 * scale, z0, z0 + 0.10 * scale, segments=16, mat_side=mat_gold, mat_top=mat_gold, smooth=True)
    _add_disc_prism(bm_st, cx, cy, 0.09 * scale, 0.045 * scale, z0 + 0.10 * scale, z0 + 0.28 * scale, segments=16, mat_side=mat_chrome, mat_top=mat_chrome, smooth=True)
    _add_disc_prism(bm_st, cx, cy, 0.045 * scale, 0.13 * scale, z0 + 0.28 * scale, z0 + 0.44 * scale, segments=18, mat_side=mat_chrome, mat_top=mat_chrome, smooth=True)
    _add_disc_prism(bm_st, cx, cy, 0.13 * scale, 0.21 * scale, z0 + 0.44 * scale, z0 + 0.72 * scale, segments=18, mat_side=mat_chrome, mat_top=mat_chrome, smooth=True)
    _add_disc_prism(bm_st, cx, cy, 0.21 * scale, 0.24 * scale, z0 + 0.72 * scale, z0 + 0.80 * scale, segments=18, mat_side=mat_chrome, mat_top=mat_chrome, smooth=True)
    # Twin sculptural trophy ear handles
    for sgn in (-1.0, 1.0):
        p0 = Vector((cx + sgn * 0.14 * scale, cy, z0 + 0.48 * scale))
        p1 = Vector((cx + sgn * 0.29 * scale, cy, z0 + 0.58 * scale))
        p2 = Vector((cx + sgn * 0.27 * scale, cy, z0 + 0.74 * scale))
        p3 = Vector((cx + sgn * 0.20 * scale, cy, z0 + 0.76 * scale))
        _add_strut(bm_st, p0, p1, radius=0.018 * scale, segments=6, mat_index=mat_chrome, smooth=True)
        _add_strut(bm_st, p1, p2, radius=0.018 * scale, segments=6, mat_index=mat_chrome, smooth=True)
        _add_strut(bm_st, p2, p3, radius=0.016 * scale, segments=6, mat_index=mat_chrome, smooth=True)


def _sweep_sagging_cable(bm, spline: _Line3Spline, s_racks, sgn: float, cz_base: float, radius: float, sag_amp: float, mat_index: int):
    """Sweeps a cylindrical black cable with organic catenary sag between wall ladder racks (`mref_01`, `mref_02`)."""
    if len(s_racks) < 2:
        return
    lat_base = math.sqrt(max(1.0, (METRO_TUNNEL_R_INNER - 0.15) ** 2 - cz_base * cz_base))
    n_seg = 6
    rings = []
    for idx in range(len(s_racks)):
        s0 = s_racks[idx]
        # Rack clamp point (zero sag)
        p, _f, right, _u, _zr = spline.sample(s0)
        cl = sgn * lat_base
        rings.append([
            bm.verts.new((
                p.x + right.x * (cl + radius * math.cos(2.0 * math.pi * k / n_seg)),
                p.y + right.y * (cl + radius * math.cos(2.0 * math.pi * k / n_seg)),
                p.z + cz_base + radius * math.sin(2.0 * math.pi * k / n_seg),
            ))
            for k in range(n_seg)
        ])
        if idx + 1 < len(s_racks):
            s1 = s_racks[idx + 1]
            # Mid-span catenary sag point for close-up hero realism
            if s1 - s0 <= 9.0:
                sm = 0.5 * (s0 + s1)
                pm, _fm, rm, _um, _zrm = spline.sample(sm)
                z_sag = cz_base - sag_amp * (0.85 + 0.25 * math.sin(sm * 0.37 + cz_base * 4.1))
                lat_m = math.sqrt(max(1.0, (METRO_TUNNEL_R_INNER - 0.16) ** 2 - z_sag * z_sag))
                clm = sgn * lat_m
                rings.append([
                    bm.verts.new((
                        pm.x + rm.x * (clm + radius * math.cos(2.0 * math.pi * k / n_seg)),
                        pm.y + rm.y * (clm + radius * math.cos(2.0 * math.pi * k / n_seg)),
                        pm.z + z_sag + radius * math.sin(2.0 * math.pi * k / n_seg),
                    ))
                    for k in range(n_seg)
                ])
    for i in range(len(rings) - 1):
        r0 = rings[i]
        r1 = rings[i + 1]
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            try:
                f = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
                f.material_index = mat_index
                f.smooth = True
            except ValueError:
                pass


def _build_line3_tunnel_geometry(
    spline: _Line3Spline,
    bm_struct,
    bm_sys,
    bm_led,
    s_idx: dict,
    sys_idx: dict,
    l_idx: dict,
):
    """
    Constructs the Sprint 28 photo-calibrated 10.3m Double-Track Undersea TBM Tunnel («Надежда»):
    - 3 separate tunnel intervals (North tail [0..300], Undersea [462..2270.6], South tail [2432.6..2612.6])
    - 24-segment circular precast tubbing shell (R_in=4.70m, R_out=5.15m) + 1.8m 3D ring seam ribs & bolt pockets
    - Upper flat smoke-exhaust ventilation ceiling slab (Z_vent=+2.35m) w/ transverse precast joints,
      beveled 45° triangular wall corbels, overhead steel cable ladder trays & angled 45° caged LED battens
    - Open U-channel concrete LVT invert bed w/ shallow reflective wet puddle floor (`z=-3.25..-3.22`)
      and UNBURIED twin glossy red Ø160mm fire pipes cleanly `+0.26m` ABOVE the wet trough (`z=-2.96`)
      with steel support saddles & bolted red flange couplings every 6m (`mref_02`)!
    - 7-segment curved black U-shaped third-rail C-brackets (`bp_01`, `bp_05`) + ribbed orange-yellow shroud
    - 12 organic sagging wall cables w/ varied diameters (Ø24–56mm) on curved ladder racks + conduit drops
    - Twin 1.524m steel rails, LVT concrete sleepers + black rubber boots + twin Pandrol clips,
      blue SCБ cabinets, emergency exit signs, trackside signals & undersea watertight pump niche!
    """
    m_tub = s_idx["tubbing"]
    m_bed = s_idx["bed"]
    m_mull = s_idx["mullion"]
    m_steel = s_idx["steel"]
    m_wet = s_idx["wet_invert"]

    m_rail = sys_idx["rail"]
    m_bed_sys = sys_idx["bed"]
    m_third = sys_idx["third_rail"]
    m_fire = sys_idx["fire_pipe"]
    m_cable = sys_idx["cable"]
    m_steel_sys = sys_idx["steel"]
    m_mull_sys = sys_idx["mullion"]
    m_cab_blue = sys_idx["cabinet_blue"]

    m_led_white = l_idx["tunnel_led"]
    m_led_exit = l_idx["exit_green"]
    m_sig_g = l_idx["sig_green"]
    m_sig_a = l_idx["sig_amber"]
    m_sig_r = l_idx["sig_red"]

    # Tunnel intervals (stations Begovaya [300..462] and Zenit [2270.6..2432.6] are station halls)
    intervals = [
        (0.0, spline.s_beg_start),
        (spline.s_beg_end, spline.s_zen_start),
        (spline.s_zen_end, spline.s_total),
    ]

    # Prebuild 24-point circular inner & outer cross-section profiles
    n_circ = 24
    prof_inner = [
        (METRO_TUNNEL_R_INNER * math.cos(2.0 * math.pi * k / n_circ),
         METRO_TUNNEL_R_INNER * math.sin(2.0 * math.pi * k / n_circ))
        for k in range(n_circ)
    ]
    prof_outer = [
        (METRO_TUNNEL_R_OUTER * math.cos(2.0 * math.pi * k / n_circ),
         METRO_TUNNEL_R_OUTER * math.sin(2.0 * math.pi * k / n_circ))
        for k in range(n_circ)
    ]
    # Flat upper smoke-exhaust ventilation ceiling slab (Z_vent=+2.35..+2.75, chord half_w=4.07m)
    prof_vent_slab = [
        (-4.07, 2.35), (4.07, 2.35), (3.85, 2.75), (-3.85, 2.75),
    ]
    # Concrete LVT invert bed with raised side walkways (`банкетки`) AND true OPEN recessed central trough (`z=-3.26`, `mref_02`!)
    prof_invert_bed = [
        (-4.65, -2.20), (-3.68, -2.20), (-3.68, -2.92), (-0.56, -2.92),
        (-0.56, -3.26), (0.56, -3.26), (0.56, -2.92), (3.68, -2.92),
        (3.68, -2.20), (4.65, -2.20), (4.45, -3.65), (-4.45, -3.65),
    ]
    # Thin wet reflective puddle sheet ONLY at bottom of open central trough (`z=-3.25..-3.22`) — NEVER covers red pipes!
    prof_wet_trough = [
        (-0.53, -3.22), (0.53, -3.22), (0.53, -3.25), (-0.53, -3.25),
    ]
    # Wet reflective side drainage gutters along walkway edges (bp_01!)
    prof_side_gutter_w = [(-3.66, -2.91), (-3.44, -2.91), (-3.44, -2.95), (-3.66, -2.95)]
    prof_side_gutter_e = [(3.44, -2.91), (3.66, -2.91), (3.66, -2.95), (3.44, -2.95)]

    def _is_hero_s(s_val: float) -> bool:
        return (
            (spline.s_deep_mid - 155.0 <= s_val <= spline.s_deep_mid + 155.0)
            or (spline.s_beg_end <= s_val <= spline.s_beg_end + 55.0)
            or (spline.s_zen_start - 55.0 <= s_val <= spline.s_zen_start)
        )

    for s_a, s_b in intervals:
        # Adaptive ring stationing: 1.8m in hero zones, 7.2m in mid-transitions
        s_pts = [s_a]
        cur = s_a
        while cur < s_b - 0.1:
            step = 1.8 if _is_hero_s(cur) else 7.2
            cur = min(s_b, cur + step)
            s_pts.append(cur)

        # Sweep inner tubbing (flipped winding via reversed profile so normals point INWARD into tunnel)
        _sweep_profile_along_s(bm_struct, spline, s_pts, list(reversed(prof_inner)), True, m_tub, smooth=True)
        # Sweep outer structural shell
        _sweep_profile_along_s(bm_struct, spline, s_pts, prof_outer, True, m_tub, smooth=True)
        # Sweep flat horizontal ventilation ceiling slab & OPEN-trough LVT invert bed + side walkways
        _sweep_profile_along_s(bm_struct, spline, s_pts, prof_vent_slab, True, m_tub, smooth=False)
        _sweep_profile_along_s(bm_struct, spline, s_pts, prof_invert_bed, True, m_bed, smooth=False)
        # Wet reflective drainage puddle sheet on open trough floor & side gutters
        _sweep_profile_along_s(bm_struct, spline, s_pts, prof_wet_trough, True, m_wet, smooth=False)
        _sweep_profile_along_s(bm_struct, spline, s_pts, prof_side_gutter_w, True, m_wet, smooth=False)
        _sweep_profile_along_s(bm_struct, spline, s_pts, prof_side_gutter_e, True, m_wet, smooth=False)

        # 3D Tubbing ring seam ribs, transverse ceiling slab joints, beveled 45° triangular haunch corbels & bolt pockets
        for s_r in s_pts[:-1]:
            p, fwd, right, up, z_r = spline.sample(s_r)
            in_hero = _is_hero_s(s_r)
            # Beveled 45° triangular concrete haunch corbels supporting ventilation ceiling slab (`mref_01`, `mref_02`)
            for sgn in (-1.0, 1.0):
                tilt_r = (right * sgn * 0.707 + up * 0.707).normalized()
                tilt_u = (-right * sgn * 0.707 + up * 0.707).normalized()
                corb_c = Vector((p.x + right.x * sgn * 3.98, p.y + right.y * sgn * 3.98, p.z + 2.22))
                _add_oriented_box(bm_struct, corb_c, tilt_r, fwd, tilt_u, (0.44, 0.26, 0.24), m_tub)
            if in_hero:
                # Crisp transverse precast joint rib across underside of ventilation ceiling slab (`mref_01`, `mref_02`)
                _add_oriented_box(bm_struct, Vector((p.x, p.y, p.z + 2.335)), right, fwd, up, (7.75, 0.055, 0.03), m_mull)
                # 3D tubbing ring seam relief ribs around curved walls every 1.8m
                for k_ang in range(-6, 7):
                    ang = math.radians(k_ang * 14.0)
                    for sgn in (-1.0, 1.0):
                        rx = sgn * 4.66 * math.cos(ang)
                        rz = 4.66 * math.sin(ang)
                        if -2.0 <= rz <= 2.25:
                            rc = Vector((p.x + right.x * rx, p.y + right.y * rx, p.z + rz))
                            _add_oriented_box(bm_struct, rc, right, fwd, up, (0.06, 0.12, 0.34), m_tub)
                # 3D recessed bolt-pocket cavities (`bp_01b`) — 8 staggered pockets per ring
                for k_bp in range(-3, 4):
                    bp_ang = math.radians(k_bp * 24.0)
                    for sgn in (-1.0, 1.0):
                        bpx = sgn * 4.62 * math.cos(bp_ang)
                        bpz = 4.62 * math.sin(bp_ang)
                        if -1.6 <= bpz <= 2.0:
                            bp_c = Vector((p.x + right.x * bpx, p.y + right.y * bpx, p.z + bpz))
                            _add_oriented_box(bm_struct, bp_c, right, fwd, up, (0.10, 0.20, 0.10), m_mull)

        # UNBURIED Twin Continuous Glossy Red Ø160mm Fire-Suppression Pipes (`mref_02`!)
        # Elevated cleanly at z_rel = -2.96m (+0.26m ABOVE wet trough floor z=-3.22m!) so BOTH red pipes gleam clearly!
        s_pipes = s_pts[::2] + [s_pts[-1]]
        for pipe_lat in (-0.21, 0.21):
            pipe_prof = [
                (pipe_lat + 0.082 * math.cos(2.0 * math.pi * k / 10),
                 -2.96 + 0.082 * math.sin(2.0 * math.pi * k / 10))
                for k in range(10)
            ]
            _sweep_profile_along_s(bm_sys, spline, s_pipes, pipe_prof, True, m_fire, smooth=True)
        # Slender galvanized auxiliary drainage pipe along east trough edge (`mref_02`)
        aux_prof = [
            (0.45 + 0.042 * math.cos(2.0 * math.pi * k / 6),
             -3.12 + 0.042 * math.sin(2.0 * math.pi * k / 6))
            for k in range(6)
        ]
        _sweep_profile_along_s(bm_sys, spline, s_pipes, aux_prof, True, m_steel_sys, smooth=True)

        # Steel support saddles + bright red bolted flange couplings (`Ø220mm`) every 6.0m on twin fire pipes (`mref_02`)
        s_fl = s_a + 3.0
        while s_fl < s_b - 2.0:
            pf, fwdf, rightf, upf, _zrf = spline.sample(s_fl)
            # Transverse dark-steel saddle beam resting across wet trough supporting both pipes
            _add_oriented_box(bm_sys, Vector((pf.x, pf.y, pf.z - 3.12)), rightf, fwdf, upf, (0.98, 0.10, 0.16), m_mull_sys)
            for pipe_lat in (-0.21, 0.21):
                fc_p = Vector((pf.x + rightf.x * pipe_lat, pf.y + rightf.y * pipe_lat, pf.z - 2.96))
                # Bolted red flange collar (`Ø220mm`) + stainless clamping strap
                _add_oriented_box(bm_sys, fc_p, rightf, fwdf, upf, (0.21, 0.09, 0.21), m_fire)
                _add_oriented_box(bm_sys, fc_p + fwdf * 0.06, rightf, fwdf, upf, (0.19, 0.03, 0.19), m_steel_sys)
            s_fl += 6.0 if _is_hero_s(s_fl) else 18.0

        # Continuous safety orange-yellow ribbed third-rail protective covers + steel contact rail underneath (`bp_01`, `bp_05`)
        for sgn in (-1.0, 1.0):
            lat_tr = sgn * 3.30
            # Stepped/ribbed protective shroud profile
            prof_tr = [
                (lat_tr - 0.11, -2.58), (lat_tr + 0.11, -2.58),
                (lat_tr + 0.13, -2.44), (lat_tr + 0.08, -2.35),
                (lat_tr - 0.08, -2.35), (lat_tr - 0.13, -2.44),
            ]
            _sweep_profile_along_s(bm_sys, spline, s_pipes, prof_tr, True, m_third, smooth=False)
            # Steel busbar contact rail hanging beneath shroud
            prof_bus = [
                (lat_tr - 0.045, -2.66), (lat_tr + 0.045, -2.66),
                (lat_tr + 0.045, -2.57), (lat_tr - 0.045, -2.57),
            ]
            _sweep_profile_along_s(bm_sys, spline, s_pipes, prof_bus, True, m_rail, smooth=False)

        # Twin Overhead Steel Cable Ladder Trays flanking ceiling center (`mref_01` top!)
        for sgn in (-1.0, 1.0):
            for rail_off in (-0.28, 0.28):
                lt_l = sgn * 1.45 + rail_off
                prof_lt = [(lt_l - 0.025, 2.24), (lt_l + 0.025, 2.24), (lt_l + 0.025, 2.31), (lt_l - 0.025, 2.31)]
                _sweep_profile_along_s(bm_sys, spline, s_pipes, prof_lt, True, m_steel_sys, smooth=False)

        # Side evacuation walkway stainless handrails (`банкетки` at lat=+-3.84m, z_rel=-1.20m)
        for sgn in (-1.0, 1.0):
            lat_hr = sgn * 3.84
            hr_prof = [
                (lat_hr + 0.03 * math.cos(2.0 * math.pi * k / 6),
                 -1.22 + 0.03 * math.sin(2.0 * math.pi * k / 6))
                for k in range(6)
            ]
            _sweep_profile_along_s(bm_sys, spline, s_pipes, hr_prof, True, m_steel_sys, smooth=True)

        # Build wall ladder rack stations for 12 organic sagging wall cables (`mref_01`, `mref_02`)
        rack_s = []
        rs_cur = s_a + 3.6
        while rs_cur < s_b - 2.0:
            rack_s.append(rs_cur)
            rs_cur += 4.5 if _is_hero_s(rs_cur) else 14.4

        # 12 Cylindrical Black/Dark-Grey Wall Cable Runs w/ varied diameters (Ø24–56mm) & real 45–60mm catenary sag!
        cable_specs = [
            (-1.26, 0.028, 0.058), (-1.02, 0.022, 0.048), (-0.78, 0.026, 0.055),
            (-0.52, 0.018, 0.045), (-0.26, 0.024, 0.052), (0.00, 0.027, 0.058),
            (0.26, 0.020, 0.046), (0.50, 0.025, 0.054), (0.76, 0.016, 0.042),
            (1.00, 0.023, 0.050), (1.26, 0.026, 0.055), (1.50, 0.015, 0.040),
        ]
        s_cab_racks = [s_a] + rack_s + [s_b]
        for cz_b, c_rad, c_sag in cable_specs:
            for sgn in (-1.0, 1.0):
                _sweep_sagging_cable(bm_sys, spline, s_cab_racks, sgn, cz_b, c_rad, c_sag, m_cable)

        # Periodic tunnel systems at every rack station:
        # 7-segment curved black U-shaped C-brackets, curved vertical wall ladder racks w/ horizontal rungs,
        # angled 45° caged LED battens, overhead cable ladder rungs, blue SCБ cabinets w/ conduit drops, signals!
        for idx_k, cur_s in enumerate(rack_s):
            in_hero = _is_hero_s(cur_s)
            p, fwd, right, up, _zr = spline.sample(cur_s)
            for sgn in (-1.0, 1.0):
                # Handrail vertical post
                hp0 = Vector((p.x + right.x * sgn * 3.84, p.y + right.y * sgn * 3.84, p.z - 2.20))
                hp1 = Vector((p.x + right.x * sgn * 3.84, p.y + right.y * sgn * 3.84, p.z - 1.20))
                _add_strut(bm_sys, hp0, hp1, radius=0.024, segments=5, mat_index=m_steel_sys)

                # True 7-Segment Sweeping Curved Black U-Shaped Third-Rail C-Bracket (`bp_01`, `bp_05`, `mref_01`!)
                # Curves cleanly down from concrete plinth, wraps under & around contact rail, and hooks over top!
                c_arc_pts = [
                    (2.82, -2.88), (2.98, -2.92), (3.22, -2.88),
                    (3.44, -2.76), (3.48, -2.56), (3.42, -2.38),
                    (3.26, -2.32), (3.16, -2.42),
                ]
                for ai in range(len(c_arc_pts) - 1):
                    la0, za0 = c_arc_pts[ai]
                    la1, za1 = c_arc_pts[ai + 1]
                    pa0 = Vector((p.x + right.x * sgn * la0, p.y + right.y * sgn * la0, p.z + za0))
                    pa1 = Vector((p.x + right.x * sgn * la1, p.y + right.y * sgn * la1, p.z + za1))
                    _add_strut(bm_sys, pa0, pa1, radius=0.026, segments=6, mat_index=m_mull_sys, smooth=True)
                # Ceramic insulator clamp block gripping third rail shroud
                ins_c = Vector((p.x + right.x * sgn * 3.28, p.y + right.y * sgn * 3.28, p.z - 2.40))
                _add_oriented_box(bm_sys, ins_c, right, fwd, up, (0.14, 0.12, 0.14), m_steel_sys)

                # Curved vertical wall cable ladder rack following tubbing radius + horizontal ladder rungs (`mref_01`)
                rack_z_pts = (-1.35, -0.75, -0.10, 0.55, 1.15, 1.62)
                for ri in range(len(rack_z_pts) - 1):
                    z0r, z1r = rack_z_pts[ri], rack_z_pts[ri + 1]
                    l0r = math.sqrt(max(1.0, (METRO_TUNNEL_R_INNER - 0.10) ** 2 - z0r * z0r))
                    l1r = math.sqrt(max(1.0, (METRO_TUNNEL_R_INNER - 0.10) ** 2 - z1r * z1r))
                    pr0 = Vector((p.x + right.x * sgn * l0r, p.y + right.y * sgn * l0r, p.z + z0r))
                    pr1 = Vector((p.x + right.x * sgn * l1r, p.y + right.y * sgn * l1r, p.z + z1r))
                    _add_strut(bm_sys, pr0, pr1, radius=0.024, segments=4, mat_index=m_mull_sys)
                    if in_hero:
                        # Horizontal cantilever cable tray arm projecting inward from ladder spine
                        arm_c = Vector((p.x + right.x * sgn * (l0r - 0.14), p.y + right.y * sgn * (l0r - 0.14), p.z + z0r))
                        _add_oriented_box(bm_sys, arm_c, right, fwd, up, (0.28, 0.05, 0.045), m_mull_sys)

                # Angled 45° Caged 4800K LED Batten under both upper wall corbels (`mref_01`, `mref_02`)
                t_r = (right * sgn * 0.707 + up * 0.707).normalized()
                t_u = (-right * sgn * 0.707 + up * 0.707).normalized()
                lc = Vector((p.x + right.x * sgn * 4.00, p.y + right.y * sgn * 4.00, p.z + 1.88))
                _add_oriented_box(bm_sys, lc + t_r * 0.04, t_r, fwd, t_u, (0.06, 1.52, 0.14), m_mull_sys)
                _add_oriented_box(bm_led, lc - t_r * 0.015, t_r, fwd, t_u, (0.05, 1.38, 0.09), m_led_white)

                # Overhead steel cable ladder cross-rungs (`mref_01` top!)
                if in_hero:
                    for rung_off in (-1.5, 0.0, 1.5):
                        rg_c = Vector((p.x + right.x * sgn * 1.45 + fwd.x * rung_off, p.y + right.y * sgn * 1.45 + fwd.y * rung_off, p.z + 2.27))
                        _add_oriented_box(bm_sys, rg_c, right, fwd, up, (0.58, 0.04, 0.035), m_steel_sys)

            # Center ceiling LED strip + slender steel divider hanger post every 4th pitch (clear sightlines!)
            if idx_k % 2 == 0:
                cc = Vector((p.x, p.y, p.z + 2.28))
                _add_oriented_box(bm_led, cc, right, fwd, up, (0.11, 1.25, 0.065), m_led_white)
            if idx_k % 4 == 0:
                _add_strut(bm_sys, Vector((p.x, p.y, p.z - 3.22)), Vector((p.x, p.y, p.z + 2.34)), radius=0.022, segments=6, mat_index=m_steel_sys)

            # Cobalt-blue electrical SCБ signaling cabinets w/ curved black conduit drops + green exit signs
            if idx_k % 6 == 0:
                sgn_c = -1.0 if (idx_k // 6) % 2 == 0 else 1.0
                cab_c = Vector((p.x + right.x * sgn_c * 4.18, p.y + right.y * sgn_c * 4.18, p.z - 1.35))
                _add_oriented_box(bm_sys, cab_c, right, fwd, up, (0.42, 0.85, 1.45), m_cab_blue)
                # 3 Curved black conduit drops feeding from cable rack into SCБ cabinet (`mref_02`)
                for cd_off in (-0.22, 0.0, 0.22):
                    cd_top = Vector((p.x + right.x * sgn_c * 4.42 + fwd.x * (0.65 + cd_off), p.y + right.y * sgn_c * 4.42 + fwd.y * (0.65 + cd_off), p.z - 0.45))
                    cd_bot = Vector((cab_c.x + fwd.x * cd_off, cab_c.y + fwd.y * cd_off, cab_c.z + 0.65))
                    _add_strut(bm_sys, cd_top, cd_bot, radius=0.026, segments=5, mat_index=m_cable, smooth=True)
                ex_c = Vector((p.x + right.x * (-sgn_c) * 4.25, p.y + right.y * (-sgn_c) * 4.25, p.z + 0.55))
                _add_oriented_box(bm_led, ex_c, right, fwd, up, (0.06, 0.55, 0.24), m_led_exit)

            # Hooded 3-aspect metro auto-block trackside signal (`светофор`) every 10th pitch
            if idx_k % 10 == 4:
                for sgn_s, lit_mat in ((-1.0, m_sig_g), (1.0, m_sig_g if idx_k % 20 == 4 else m_sig_a)):
                    sc = Vector((p.x + right.x * sgn_s * 3.68, p.y + right.y * sgn_s * 3.68, p.z + 0.45))
                    _add_oriented_box(bm_sys, sc, right, fwd, up, (0.28, 0.24, 0.92), m_mull_sys)
                    for z_l, lm in ((0.26, m_sig_r), (0.0, m_sig_a), (-0.26, m_sig_g)):
                        lc_s = Vector((sc.x, sc.y, sc.z + z_l))
                        if lm == lit_mat:
                            _add_oriented_box(bm_led, lc_s, right, fwd, up, (0.16, 0.28, 0.16), lm)
                        else:
                            _add_oriented_box(bm_sys, lc_s, right, fwd, up, (0.14, 0.26, 0.14), m_cable)

    # Continuous twin 1.524m steel running rails (4 rails total) sweeping cleanly along ENTIRE 2,612.6m
    # including straight through both stations Begovaya & Zenit!
    s_rail_all = []
    cur_r = 6.0
    while cur_r < spline.s_total - 6.0:
        s_rail_all.append(cur_r)
        cur_r += 2.4 if _is_hero_s(cur_r) else 8.0
    s_rail_all.append(spline.s_total - 6.0)

    for tr_lat in (-METRO_TRACK_HALF_SEP, METRO_TRACK_HALF_SEP):
        for g_sgn in (-1.0, 1.0):
            rl = tr_lat + g_sgn * METRO_GAUGE_HALF
            # Profiled Vignoles steel rail cross-section (top at z_rel = -2.65)
            rail_prof = [
                (rl - 0.065, -2.82), (rl + 0.065, -2.82),
                (rl + 0.036, -2.74), (rl + 0.036, -2.65),
                (rl - 0.036, -2.65), (rl - 0.036, -2.74),
            ]
            _sweep_profile_along_s(bm_sys, spline, s_rail_all, rail_prof, True, m_rail, smooth=False)

    # Dense LVT concrete sleeper blocks w/ elastomeric black rubber boots & twin Pandrol rail clips (`bp_01`, `bp_05`)
    sl_s = 12.0
    while sl_s < spline.s_total - 12.0:
        in_dense = (
            _is_hero_s(sl_s)
            or (spline.s_beg_start <= sl_s <= spline.s_beg_end)
            or (spline.s_zen_start <= sl_s <= spline.s_zen_end)
        )
        p, fwd, right, up, _zr = spline.sample(sl_s)
        for tr_lat in (-METRO_TRACK_HALF_SEP, METRO_TRACK_HALF_SEP):
            for g_sgn in (-1.0, 1.0):
                rl = tr_lat + g_sgn * METRO_GAUGE_HALF
                sc_b = Vector((p.x + right.x * rl, p.y + right.y * rl, p.z - 2.86))
                _add_oriented_box(bm_sys, sc_b, right, fwd, up, (0.56, 0.28, 0.11), m_bed_sys)
                if in_dense:
                    # Black elastomeric LVT vibration-damping rubber boot collar surrounding concrete block
                    rb_b = Vector((p.x + right.x * rl, p.y + right.y * rl, p.z - 2.91))
                    _add_oriented_box(bm_sys, rb_b, right, fwd, up, (0.62, 0.34, 0.045), m_cable)
                    # Twin steel Pandrol fastening clip clamps flanking rail foot
                    for cl_sgn in (-0.11, 0.11):
                        cc_b = Vector((p.x + right.x * (rl + cl_sgn), p.y + right.y * (rl + cl_sgn), p.z - 2.79))
                        _add_oriented_box(bm_sys, cc_b, right, fwd, up, (0.075, 0.15, 0.045), m_mull_sys)
        sl_s += 0.85 if in_dense else 3.2

    # Undersea Watertight Pump-Station / Cross-Passage Niche (`водоотливная / гермозатвор`) at deepest s_deep_mid
    p_d, fwd_d, right_d, up_d, _zr = spline.sample(spline.s_deep_mid)
    # Recessed watertight steel bulkhead frame + riveted door + handwheel on West wall (+right)
    niche_c = Vector((p_d.x + right_d.x * 4.55, p_d.y + right_d.y * 4.55, p_d.z - 0.65))
    _add_oriented_box(bm_struct, niche_c, right_d, fwd_d, up_d, (0.75, 4.4, 3.3), m_tub)
    door_c = Vector((p_d.x + right_d.x * 4.22, p_d.y + right_d.y * 4.22, p_d.z - 0.80))
    _add_oriented_box(bm_struct, door_c, right_d, fwd_d, up_d, (0.22, 2.2, 2.55), m_mull)
    wheel_c = Vector((p_d.x + right_d.x * 4.05, p_d.y + right_d.y * 4.05, p_d.z - 0.85))
    _add_oriented_box(bm_struct, wheel_c, right_d, fwd_d, up_d, (0.08, 0.55, 0.55), m_steel)
    # Red fire-pump manifold pipes + bright green safety exit sign above bulkhead
    _add_oriented_box(bm_sys, Vector((p_d.x + right_d.x * 4.18, p_d.y + right_d.y * 4.18, p_d.z - 1.55)), right_d, fwd_d, up_d, (0.24, 1.8, 0.32), m_fire)
    _add_oriented_box(bm_led, Vector((p_d.x + right_d.x * 4.12, p_d.y + right_d.y * 4.12, p_d.z + 0.72)), right_d, fwd_d, up_d, (0.06, 0.95, 0.30), m_led_exit)

    # Illuminated Concrete End Bulkheads + Glowing Red Stop Buffers (`тупиковые упоры`) at s=4m & s=s_total-4m
    for s_end in (4.0, spline.s_total - 4.0):
        pe, fwde, righte, upe, _zr = spline.sample(s_end)
        _add_oriented_box(bm_struct, pe, righte, fwde, upe, (10.4, 0.8, 10.4), m_tub)
        for tr_lat in (-METRO_TRACK_HALF_SEP, METRO_TRACK_HALF_SEP):
            bc = Vector((pe.x + righte.x * tr_lat, pe.y + righte.y * tr_lat, pe.z - 1.95))
            _add_oriented_box(bm_sys, bc, righte, fwde, upe, (2.2, 1.4, 1.35), m_mull_sys)
            _add_oriented_box(bm_led, Vector((bc.x, bc.y, bc.z + 0.35)), righte, fwde, upe, (0.45, 1.5, 0.35), m_sig_r)


def _build_underground_station_common(
    spline: _Line3Spline,
    s_start: float,
    s_end: float,
    station_label: str,
    is_begovaya: bool,
    bm_st,
    bm_glass,
    bm_led,
    font_obj,
    st_idx: dict,
    gl_idx: dict,
    l_idx: dict,
):
    """
    Sprint 28 Photo-Grade Architectural Builder for St. Petersburg Line 3 Side-Platform Underground Stations:
    - Station «Беговая» (`mref_03`, `bp_02b`, `bp_02c`): 250mm deeply slatted burnt-tangerine walls,
      continuous smooth curved quarter-cylinder mirror-chrome upper wall cove w/ flush round downlights,
      large glass-framed Constructivist red/black/white aviation murals every 12m, true 45° triangular
      light-oak corner benches on stacked stainless tube rails, red fire-hydrant cabinets, wall CCTV,
      mirror-chrome cylindrical columns crowned with twin thin chrome wire rings + 4 smoothly curved 3D
      aerodynamic teardrop/airfoil chrome propeller blades w/ flush recessed LED spotlights, interlocking
      45° diagonal black & ochre granite diamond floor bands, deep slate-blue recessed ceiling coffers,
      smoked dark laminated PSD doors w/ white-bordered emerald header, bilingual Беговая/Begovaya text &
      white line-map decals!
    - Station «Зенит» (`bp_03b`, `mref_05`): deep midnight-navy sparkling mica glass columns & walls,
      3 sculpted angled matte-white folded architectural ceiling planes w/ 3 stepped diagonal indirect
      warm-white LED coves + dark black technical ceiling strictly over PSD, 1.8m mirror-black granite PSD
      strip, foreground right-side 50m frameless glass trophy vitrine w/ dark slate bench plinth, triple
      stainless handrails, LED top glass-edge trim & 3D chrome UEFA/Super Cup trophies on white pedestals,
      plus bilingual Зенит/Zenit PSD stripe & white line-map decals!
    """
    m_wall = st_idx["wall"]
    m_col = st_idx["col"]
    m_gran_l = st_idx["granite_light"]
    m_gran_d = st_idx["granite_dark"]
    m_steel = st_idx["steel"]
    m_mull = st_idx["mullion"]
    m_tact = st_idx["tactile"]
    m_wood = st_idx["wood"]
    m_bed = st_idx["bed"]
    m_accent = st_idx["accent"]
    m_gran_o = st_idx.get("granite_ochre", m_gran_d)
    m_ceil_b = st_idx.get("ceil_blue", m_mull)
    m_ceil_w = st_idx.get("ceil_white", m_gran_l)
    m_fire_c = st_idx.get("fire_cab", m_accent)
    m_line_map = st_idx.get("line_map", m_ceil_w)
    m_chrome_st = st_idx.get("chrome", m_col if is_begovaya else m_steel)

    m_psd = gl_idx["psd"]
    m_psd_dark = gl_idx.get("psd_dark", m_psd)

    m_led_w = l_idx["tunnel_led"]
    m_sign_bg = l_idx["sign_bg"]
    m_green = l_idx["green_led"]
    m_white = l_idx["white_led"]

    s_mid = 0.5 * (s_start + s_end)
    L = s_end - s_start
    p_mid, fwd, right, up, _zr = spline.sample(s_mid)
    # Station box is strictly level along horizontal fwd_xy
    fwd_h = Vector((fwd.x, fwd.y, 0.0)).normalized()
    right_h = Vector((fwd_h.y, -fwd_h.x, 0.0)).normalized()
    up_h = Vector((0.0, 0.0, 1.0))

    z_rail = METRO_STATION_RAIL_Z      # -18.50
    z_floor_tr = z_rail - 0.40         # -18.90
    z_plat = METRO_STATION_PLAT_Z      # -17.40
    z_ceil = z_plat + 5.20             # -12.20
    plat_inner = 3.38                  # PSD wall face (18cm clear of 3.20m train body)
    plat_outer = 9.70                  # Side station wall
    plat_w = plat_outer - plat_inner   # 6.32m wide side platforms

    def _st_pt(ds_val: float, lat: float, z_w: float) -> Vector:
        return Vector((
            p_mid.x + fwd_h.x * ds_val + right_h.x * lat,
            p_mid.y + fwd_h.y * ds_val + right_h.y * lat,
            z_w,
        ))

    # 1. Central Trackway Concrete Invert Slab & Upper Structural Roof Deck (raised cleanly above architectural ceilings!)
    _add_oriented_box(bm_st, _st_pt(0.0, 0.0, z_floor_tr - 0.25), right_h, fwd_h, up_h, (plat_inner * 2.0 + 0.4, L + 2.0, 0.50), m_bed)
    # Structural roof slab placed at z_ceil + 0.55 (bottom at z_ceil + 0.25) so sculpted station ceilings below are 100% exposed!
    _add_oriented_box(bm_st, _st_pt(0.0, 0.0, z_ceil + 0.55), right_h, fwd_h, up_h, (plat_outer * 2.0 + 1.2, L + 2.0, 0.60), m_ceil_b if is_begovaya else m_mull)

    # End concrete headwalls w/ twin-track 10.3m tunnel portal arch openings at both ends (s_start & s_end)
    for end_s in (-L * 0.5, L * 0.5):
        _add_oriented_box(bm_st, _st_pt(end_s, 0.0, z_ceil - 0.45), right_h, fwd_h, up_h, (plat_outer * 2.0 + 0.8, 0.85, 1.40), m_gran_d)
        for sgn in (-1.0, 1.0):
            _add_oriented_box(bm_st, _st_pt(end_s, sgn * 7.20, 0.5 * (z_plat + z_ceil)), right_h, fwd_h, up_h, (5.20, 0.85, z_ceil - z_plat), m_wall)

    # 2. Twin Side Platforms, Polished Granite Floors, Architectural Ceilings, Walls & PSD Glass Doors
    for sgn in (-1.0, 1.0):
        lat_pc = sgn * (plat_inner + plat_w * 0.5)
        # Main polished light-grey speckled granite platform deck slab
        _add_oriented_box(bm_st, _st_pt(0.0, lat_pc, z_plat - 0.75), right_h, fwd_h, up_h, (plat_w, L, 1.50), m_gran_l)
        # Yellow tactile safety line along PSD
        _add_oriented_box(bm_st, _st_pt(0.0, sgn * (plat_inner + 0.30), z_plat + 0.013), right_h, fwd_h, up_h, (0.26, L - 0.4, 0.014), m_tact)
        # Outer station side wall (`metro_begovaya_orange` or `metro_zenit_blue`)
        _add_oriented_box(bm_st, _st_pt(0.0, sgn * (plat_outer + 0.20), 0.5 * (z_plat + z_ceil)), right_h, fwd_h, up_h, (0.40, L + 0.6, z_ceil - z_plat + 0.4), m_wall)

        if is_begovaya:
            # --- BEGOVAYA CEILING: Deep Slate-Blue Recessed Ceiling Coffers + Brushed-Silver Cross-Beams (`mref_03`, `bp_02c`) ---
            _add_oriented_box(bm_st, _st_pt(0.0, lat_pc, z_ceil + 0.16), right_h, fwd_h, up_h, (plat_w + 0.4, L, 0.14), m_ceil_b)
            # Longitudinal brushed-silver soffit fascia borders along column line & outer wall
            _add_oriented_box(bm_st, _st_pt(0.0, sgn * (plat_inner + 1.55), z_ceil - 0.06), right_h, fwd_h, up_h, (2.20, L, 0.20), m_steel)
            _add_oriented_box(bm_st, _st_pt(0.0, sgn * (plat_outer - 0.80), z_ceil - 0.06), right_h, fwd_h, up_h, (1.50, L, 0.20), m_steel)
            # Transverse brushed-silver structural ceiling cross-beams framing each deep blue coffer (aligned to 9.5m column grid)
            for ci_b in range(16):
                ds_cb = -71.25 + ci_b * 9.5
                _add_oriented_box(bm_st, _st_pt(ds_cb, lat_pc, z_ceil - 0.08), right_h, fwd_h, up_h, (plat_w, 0.52, 0.26), m_steel)

            # Narrow black granite PSD edge border strip (`mref_03`)
            _add_oriented_box(bm_st, _st_pt(0.0, sgn * (plat_inner + 0.62), z_plat + 0.008), right_h, fwd_h, up_h, (1.18, L - 0.4, 0.016), m_gran_d)
            # Crisp dark recessed wall baseboard plinth (`mref_03`, `bp_02b`)
            _add_oriented_box(bm_st, _st_pt(0.0, sgn * (plat_outer - 0.04), z_plat + 0.12), right_h, fwd_h, up_h, (0.10, L - 0.6, 0.24), m_gran_d)

            # Deeply 3D-slatted burnt-tangerine orange wall shadow channels at 250mm pitch (`bp_02b`)
            n_slats = int((z_ceil - z_plat - 0.90) / 0.25)
            for si_s in range(n_slats):
                z_rib = z_plat + 0.35 + si_s * 0.25
                _add_oriented_box(bm_st, _st_pt(0.0, sgn * (plat_outer - 0.015), z_rib), right_h, fwd_h, up_h, (0.04, L - 1.0, 0.032), m_mull)

            # Continuous Smooth Curved Quarter-Cylinder Mirror-Chrome Upper Wall Valance Cove (`R=0.45m`, `mref_03`, `bp_02b`!)
            n_cove = 10
            cove_r = 0.46
            cove_y0, cove_y1 = -L * 0.5 + 0.6, L * 0.5 - 0.6
            cove_rings = []
            for ds_cv in (cove_y0, cove_y1):
                ring_cv = []
                for ki in range(n_cove + 1):
                    ang = (math.pi * 0.5) * (ki / n_cove)  # 0 (bottom at wall) -> pi/2 (top sticking out)
                    # Quarter cylinder bulging inward from corner (lat = plat_outer, z = z_ceil - 0.12)
                    l_off = plat_outer - cove_r * (1.0 - math.cos(ang))
                    z_off = (z_ceil - 0.12 - cove_r) + cove_r * (1.0 - math.sin(ang))
                    # Smooth convex chrome drum curving down & outward toward platform (`bp_02b`):
                    l_off = plat_outer - cove_r * math.sin(ang)
                    z_off = (z_ceil - 0.14) - cove_r * math.cos(ang)
                    ring_cv.append(bm_st.verts.new(_st_pt(ds_cv, sgn * l_off, z_off)))
                cove_rings.append(ring_cv)
            for ki in range(n_cove):
                try:
                    quad = (
                        (cove_rings[0][ki], cove_rings[0][ki + 1], cove_rings[1][ki + 1], cove_rings[1][ki])
                        if sgn > 0 else
                        (cove_rings[0][ki + 1], cove_rings[0][ki], cove_rings[1][ki], cove_rings[1][ki + 1])
                    )
                    f = bm_st.faces.new(quad)
                    f.material_index = m_col
                    f.smooth = True
                except ValueError:
                    pass
            # Round circular glowing warm-white downlights embedded along curved chrome valance cove every 2.4m (`mref_03`, `bp_02b`!)
            ds_dl = -72.0
            while ds_dl <= 72.0:
                dlp = _st_pt(ds_dl, sgn * (plat_outer - 0.30), z_ceil - 0.49)
                _add_disc_prism(bm_led, dlp.x, dlp.y, 0.115, 0.115, dlp.z - 0.025, dlp.z + 0.025, segments=14, mat_side=m_led_w, mat_top=m_led_w, smooth=True)
                ds_dl += 2.4

            # Interlocking 45° Diagonal Diamond Granite Floor Bands (`mref_03`, `bp_02c`!) framing every column base!
            diag_a = (right_h + fwd_h).normalized()
            diag_b = (right_h - fwd_h).normalized()
            for ci_d in range(16):
                ds_col = -71.25 + ci_d * 9.5
                lat_c_f = sgn * (plat_inner + 3.05)
                # Interlocking X-crossing 45° black & warm-ochre granite bands passing cleanly across walkway
                for d_vec, p_vec in ((diag_a, diag_b), (diag_b, diag_a)):
                    # Main jet-black mirror granite diagonal band (`0.56m` wide)
                    _add_oriented_box(bm_st, _st_pt(ds_col, lat_c_f, z_plat + 0.008), d_vec, p_vec, up_h, (6.20, 0.56, 0.015), m_gran_d)
                    # Flanking warm ochre-brown granite diagonal accent stripes (`0.36m` wide, offset ±0.62m)
                    for off_o in (-0.62, 0.62):
                        p_o = _st_pt(ds_col, lat_c_f, z_plat + 0.008) + p_vec * off_o
                        _add_oriented_box(bm_st, p_o, d_vec, p_vec, up_h, (5.80, 0.36, 0.015), m_gran_o)

            # Foreground Orange Wall Ensemble every 12m (clearly visible right in `metro_02` foreground: ds=-12, 0, +12, +24!):
            # Constructivist red/black/white aviation murals, true 45° triangular oak corner benches on stainless tube rails,
            # recessed stainless + red fire-hydrant cabinets, & wall CCTV cameras (`mref_03`, `bp_02b`!)
            for ds_m in range(-60, 61, 12):
                # 1) Large Glass-Framed Constructivist Aviation Art Mural (`2.6m × 3.0m`, `metro_begovaya_mural_red` has built-in Coat=1.0 glass!)
                mural_ds = float(ds_m) - 2.0
                # Thin brushed-stainless outer picture frame recessed against orange wall
                _add_oriented_box(bm_st, _st_pt(mural_ds, sgn * (plat_outer - 0.045), z_plat + 2.02), right_h, fwd_h, up_h, (0.06, 2.74, 3.12), m_steel)
                # Vivid glossy red/black/white Constructivist aviation mural cleanly IN FRONT (no extra grazing-glare glass sheet!)
                _add_oriented_box(bm_st, _st_pt(mural_ds, sgn * (plat_outer - 0.088), z_plat + 2.02), right_h, fwd_h, up_h, (0.035, 2.58, 2.96), m_accent)

                # 2) True 45° Triangular Light-Oak Corner Bench on 4 Stacked Horizontal Stainless Tube Rails (`mref_03`, `bp_02b`!)
                # Right-triangle wooden seat tucked against orange wall directly below/beside mural
                b_ds0 = mural_ds - 1.25
                b_ds1 = mural_ds + 1.25
                b_wall_lat = sgn * (plat_outer - 0.06)
                b_tip_lat = sgn * (plat_outer - 1.08)
                z_b0, z_b1 = z_plat + 0.40, z_plat + 0.48
                # 3 vertices of right triangle (corner at b_ds0/wall, tip at b_ds0/out, end at b_ds1/wall)
                tri_pts = [
                    (b_ds0, b_wall_lat),
                    (b_ds0, b_tip_lat),
                    (b_ds1, b_wall_lat),
                ]
                v_bot = [bm_st.verts.new(_st_pt(d_i, l_i, z_b0)) for d_i, l_i in tri_pts]
                v_top = [bm_st.verts.new(_st_pt(d_i, l_i, z_b1)) for d_i, l_i in tri_pts]
                for ti in range(3):
                    tn = (ti + 1) % 3
                    try:
                        f = bm_st.faces.new((v_bot[ti], v_bot[tn], v_top[tn], v_top[ti]))
                        f.material_index = m_wood
                    except ValueError:
                        pass
                for cap_t in (tuple(v_top), tuple(reversed(v_bot))):
                    try:
                        f = bm_st.faces.new(cap_t)
                        f.material_index = m_wood
                    except ValueError:
                        pass
                # 4 Stacked Horizontal Mirror-Stainless Tubular Rails supporting triangular oak bench along its diagonal front!
                p_rail_a_xy = _st_pt(b_ds0 + 0.08, sgn * (plat_outer - 0.96), z_plat)
                p_rail_b_xy = _st_pt(b_ds1 - 0.10, sgn * (plat_outer - 0.14), z_plat)
                p_rail_c_xy = _st_pt(b_ds0 + 0.08, sgn * (plat_outer - 0.14), z_plat)
                for rz_t in (0.09, 0.17, 0.25, 0.33):
                    _add_strut(bm_st, Vector((p_rail_a_xy.x, p_rail_a_xy.y, z_plat + rz_t)), Vector((p_rail_b_xy.x, p_rail_b_xy.y, z_plat + rz_t)), radius=0.020, segments=8, mat_index=m_col, smooth=True)
                    _add_strut(bm_st, Vector((p_rail_c_xy.x, p_rail_c_xy.y, z_plat + rz_t)), Vector((p_rail_a_xy.x, p_rail_a_xy.y, z_plat + rz_t)), radius=0.020, segments=8, mat_index=m_col, smooth=True)
                # Vertical chrome corner legs
                for p_leg in (p_rail_a_xy, p_rail_b_xy):
                    _add_strut(bm_st, Vector((p_leg.x, p_leg.y, z_plat)), Vector((p_leg.x, p_leg.y, z_b0)), radius=0.024, segments=8, mat_index=m_col, smooth=True)

                # 3) Recessed Stainless + Glossy Red Fire-Hydrant Cabinet (`metro_fire_cabinet_red`, `mref_03`, `bp_02b`!)
                fc_ds = float(ds_m) + 3.4
                _add_oriented_box(bm_st, _st_pt(fc_ds, sgn * (plat_outer - 0.10), z_plat + 0.96), right_h, fwd_h, up_h, (0.20, 0.96, 1.56), m_steel)
                _add_oriented_box(bm_st, _st_pt(fc_ds, sgn * (plat_outer - 0.185), z_plat + 0.96), right_h, fwd_h, up_h, (0.05, 0.80, 1.40), m_fire_c)
                # Small white instruction decal on fire cabinet door
                _add_oriented_box(bm_st, _st_pt(fc_ds, sgn * (plat_outer - 0.215), z_plat + 1.08), right_h, fwd_h, up_h, (0.015, 0.26, 0.36), m_ceil_w)

                # 4) Wall-Mounted CCTV Security Camera on Brushed-Silver Bracket (`mref_03`!)
                cam_ds = float(ds_m) + 1.2
                _add_oriented_box(bm_st, _st_pt(cam_ds, sgn * (plat_outer - 0.18), z_plat + 3.25), right_h, fwd_h, up_h, (0.34, 0.08, 0.08), m_steel)
                _add_oriented_box(bm_st, _st_pt(cam_ds + 0.10, sgn * (plat_outer - 0.34), z_plat + 3.28), right_h, fwd_h, up_h, (0.14, 0.26, 0.12), m_ceil_w)
                _add_oriented_box(bm_st, _st_pt(cam_ds + 0.24, sgn * (plat_outer - 0.34), z_plat + 3.28), right_h, fwd_h, up_h, (0.10, 0.04, 0.09), m_mull)

        else:
            # --- STATION «ЗЕНИТ» (`bp_03b`, `mref_05`): SCULPTED MATTE-WHITE FOLDED ARCHITECTURAL CEILING ---
            # 1) Dark Matte-Black Technical Slatted Ceiling STRICTLY over the PSD strip (`lat ∈ [plat_inner, plat_inner + 2.35]`)
            _add_oriented_box(bm_st, _st_pt(0.0, sgn * (plat_inner + 1.15), z_ceil - 0.18), right_h, fwd_h, up_h, (2.35, L - 1.0, 0.18), m_mull)
            # Linear recessed cool-white ceiling battens over PSD zone (`bp_03b` left!)
            for ds_pl in range(-68, 69, 6):
                _add_oriented_box(bm_led, _st_pt(float(ds_pl), sgn * (plat_inner + 1.05), z_ceil - 0.28), right_h, fwd_h, up_h, (0.12, 2.2, 0.04), m_led_w)

            # 2) 3 Sculpted Angled/Folded Matte-White Architectural Ceiling Planes (`metro_zenit_ceiling_white`)
            #    hanging CLEANLY BELOW structural roof slab (z_ceil - 0.38 .. z_ceil + 0.14) w/ 3 stepped diagonal indirect LED coves!
            fold_specs = [
                # (lat_inner, lat_outer, z_inner, z_outer, cove_lat, cove_z)
                (plat_inner + 2.25, plat_inner + 3.45, z_ceil - 0.12, z_ceil - 0.42, plat_inner + 2.32, z_ceil - 0.08),
                (plat_inner + 3.35, plat_inner + 4.80, z_ceil - 0.02, z_ceil - 0.34, plat_inner + 3.48, z_ceil - 0.06),
                (plat_inner + 4.70, plat_outer + 0.05, z_ceil + 0.10, z_ceil - 0.18, plat_inner + 4.82, z_ceil + 0.04),
            ]
            for l_in, l_out, z_in, z_out, c_lat, c_z in fold_specs:
                l_mid = 0.5 * (l_in + l_out)
                z_mid = 0.5 * (z_in + z_out)
                dl = l_out - l_in
                dz = z_out - z_in
                span_w = math.hypot(dl, dz)
                # Build properly tilted plane vector along slope (right_h * sgn * dl + up_h * dz)
                slope_r = (right_h * (sgn * dl) + up_h * dz).normalized()
                slope_u = fwd_h.cross(slope_r).normalized()
                if slope_u.z < 0.0:
                    slope_u = -slope_u
                _add_oriented_box(bm_st, _st_pt(0.0, sgn * l_mid, z_mid), slope_r, fwd_h, slope_u, (span_w, L - 0.8, 0.12), m_ceil_w)
                # Crisp glowing warm-white stepped indirect LED light cove tucked along fold recess (`bp_03b`!)
                _add_oriented_box(bm_led, _st_pt(0.0, sgn * c_lat, c_z), right_h, fwd_h, up_h, (0.24, L - 2.0, 0.06), m_led_w)
            # Transverse angled matte-white acoustic ceiling fold ribs every 9.5m
            for ci_z in range(16):
                ds_cz = -71.25 + ci_z * 9.5
                _add_oriented_box(bm_st, _st_pt(ds_cz, sgn * (plat_inner + 4.50), z_ceil + 0.02), right_h, fwd_h, up_h, (3.6, 0.28, 0.22), m_ceil_w)

            # 3) 1.80m Mirror-Polished Jet-Black Granite PSD Floor Strip (`bp_03b` left!) + Stainless Expansion Divider Strips
            _add_oriented_box(bm_st, _st_pt(0.0, sgn * (plat_inner + 0.90), z_plat + 0.009), right_h, fwd_h, up_h, (1.80, L - 0.4, 0.018), m_gran_d)
            for exp_l in (plat_inner + 1.82, plat_inner + 4.25):
                _add_oriented_box(bm_st, _st_pt(0.0, sgn * exp_l, z_plat + 0.010), right_h, fwd_h, up_h, (0.04, L - 1.0, 0.014), m_steel)

            # 4) FOREGROUND RIGHT-SIDE LONG FRAMELESS GLASS TROPHY VITRINE & ESCALATOR SHOWCASE (`bp_03b` right!)
            # Spans ds ∈ [-32.0 .. +18.0] (50m long!) so it fills the entire right foreground of `metro_03` (`ds=-22..+20`)!
            vit_ds_c = -7.0
            vit_len = 50.0
            vit_depth = 1.38
            vit_lat_c = sgn * (plat_outer - vit_depth * 0.5)
            vit_front = sgn * (plat_outer - vit_depth)
            # Stepped dark-slate granite bench plinth (`bp_03b` right bottom!)
            _add_oriented_box(bm_st, _st_pt(vit_ds_c, sgn * (plat_outer - vit_depth * 0.5 - 0.18), z_plat + 0.22), right_h, fwd_h, up_h, (vit_depth + 0.38, vit_len + 0.6, 0.44), m_gran_d)
            _add_oriented_box(bm_st, _st_pt(vit_ds_c, sgn * (plat_outer - vit_depth - 0.30), z_plat + 0.45), right_h, fwd_h, up_h, (0.44, vit_len + 0.6, 0.06), m_mull)
            # Illuminated matte-white interior showcase backing strip + maritime blue wave accent behind trophies
            _add_oriented_box(bm_st, _st_pt(vit_ds_c, sgn * (plat_outer - 0.12), z_plat + 2.30), right_h, fwd_h, up_h, (0.12, vit_len - 0.4, 3.85), m_ceil_w)
            _add_oriented_box(bm_st, _st_pt(vit_ds_c, sgn * (plat_outer - 0.20), z_plat + 2.35), right_h, fwd_h, up_h, (0.06, vit_len - 1.2, 1.40), m_wall)
            # Thin glowing white LED top glass-edge trim strip running the full 50m vitrine length (`bp_03b` right top!)
            _add_oriented_box(bm_led, _st_pt(vit_ds_c, vit_front, z_plat + 4.35), right_h, fwd_h, up_h, (0.08, vit_len, 0.05), m_led_w)
            _add_oriented_box(bm_led, _st_pt(vit_ds_c, vit_lat_c, z_plat + 4.32), right_h, fwd_h, up_h, (0.18, vit_len - 0.6, 0.04), m_led_w)
            # Segmented Frameless Clear Glass Showcase Panels (`2.5m` bays w/ crisp hairline joints)
            n_vpan = 20
            vp_step = vit_len / n_vpan
            for vi in range(n_vpan):
                vds = vit_ds_c - vit_len * 0.5 + (vi + 0.5) * vp_step
                _add_oriented_box(bm_glass, _st_pt(vds, vit_front, z_plat + 2.40), right_h, fwd_h, up_h, (0.03, vp_step - 0.04, 3.90), m_psd)
            # Glass end caps of vitrine
            for vend in (-vit_len * 0.5, vit_len * 0.5):
                _add_oriented_box(bm_glass, _st_pt(vit_ds_c + vend, vit_lat_c, z_plat + 2.40), right_h, fwd_h, up_h, (vit_depth, 0.03, 3.90), m_psd)
            # Triple Brushed-Stainless Tubular Safety Handrails + Vertical Stanchions every 2.5m (`bp_03b` right!)
            rail_lat = sgn * (plat_outer - vit_depth - 0.28)
            for rz in (0.64, 0.88, 1.12):
                _add_oriented_box(bm_st, _st_pt(vit_ds_c, rail_lat, z_plat + rz), right_h, fwd_h, up_h, (0.042, vit_len + 0.6, 0.042), m_steel)
            for si_r in range(n_vpan + 1):
                rds = vit_ds_c - vit_len * 0.5 + si_r * vp_step
                rp0 = _st_pt(rds, rail_lat, z_plat + 0.45)
                rp1 = _st_pt(rds, rail_lat, z_plat + 1.16)
                _add_strut(bm_st, rp0, rp1, radius=0.022, segments=8, mat_index=m_steel, smooth=True)
            # Sculpted 3D Chrome Football Trophies (UEFA Cup / Super Cup / RPL) on Illuminated White Museum Pedestals!
            # Positioned right in foreground of `metro_03` (`ds = -20.5, -15.0, -9.5, -4.0, +1.5, +7.0, +12.5`)!
            m_warm_vit = l_idx.get("warm_led", m_led_w)
            for ti_c, t_ds in enumerate((-26.0, -20.5, -15.0, -9.5, -4.0, 1.5, 7.0, 12.5)):
                ped_c = _st_pt(t_ds, sgn * (plat_outer - 0.78), z_plat + 0.92)
                _add_oriented_box(bm_st, ped_c, right_h, fwd_h, up_h, (0.56, 0.56, 0.98), m_ceil_w)
                # Warm focused museum accent glow on pedestal top & overhead brass-bezel showcase spotlight
                _add_oriented_box(bm_led, _st_pt(t_ds, sgn * (plat_outer - 0.78), z_plat + 1.42), right_h, fwd_h, up_h, (0.44, 0.44, 0.025), m_warm_vit)
                _add_oriented_box(bm_st, _st_pt(t_ds, sgn * (plat_outer - 0.80), z_plat + 4.24), right_h, fwd_h, up_h, (0.18, 0.18, 0.10), m_mull)
                _add_oriented_box(bm_led, _st_pt(t_ds, sgn * (plat_outer - 0.80), z_plat + 4.18), right_h, fwd_h, up_h, (0.13, 0.13, 0.03), m_warm_vit)
                cup_base = _st_pt(t_ds, sgn * (plat_outer - 0.78), z_plat + 1.43)
                _add_trophy_cup(bm_st, cup_base, m_chrome_st, m_tact, scale=1.05 if (ti_c % 2 == 0) else 0.88)

            # 5) 2 Distant Frameless Glass Lift/Escalator Enclosure Boxes at ds = ±46m w/ Maritime Blue Wave Core
            for ds_box in (-46.0, 46.0):
                bc = _st_pt(ds_box, sgn * (plat_outer - 1.75), z_plat + 2.55)
                _add_oriented_box(bm_glass, bc, right_h, fwd_h, up_h, (2.6, 8.8, 4.9), m_psd)
                _add_oriented_box(bm_st, _st_pt(ds_box, sgn * (plat_outer - 1.75), z_plat + 0.20), right_h, fwd_h, up_h, (2.75, 9.0, 0.40), m_gran_d)
                _add_oriented_box(bm_st, _st_pt(ds_box, sgn * (plat_outer - 0.55), z_plat + 2.50), right_h, fwd_h, up_h, (0.35, 7.6, 4.4), m_wall)
                _add_oriented_box(bm_led, _st_pt(ds_box, sgn * (plat_outer - 1.75), z_plat + 5.02), right_h, fwd_h, up_h, (2.65, 8.85, 0.06), m_led_w)
                for rz in (0.55, 0.82, 1.08):
                    _add_oriented_box(bm_st, _st_pt(ds_box, sgn * (plat_outer - 3.22), z_plat + rz), right_h, fwd_h, up_h, (0.05, 9.4, 0.05), m_steel)

        # 3. Columns along Platform Centerline (16 per side, pitch 9.5m — preserved exact Sprint 27 alignment for zero ped clip!)
        lat_col = sgn * (plat_inner + 3.05)
        for ci in range(16):
            ds_c = -71.25 + ci * 9.5
            cp = _st_pt(ds_c, lat_col, z_plat)
            col_r = 0.44 if is_begovaya else 0.46
            # 32-segment smooth cylindrical column (mirror chrome at Begovaya, sparkling midnight-navy glass at Zenit)
            _add_disc_prism(bm_st, cp.x, cp.y, col_r, col_r, z_plat, z_ceil - 0.12, segments=32, mat_side=m_col, mat_top=m_steel, smooth=True)
            # Brushed stainless base & capital collars
            _add_disc_prism(bm_st, cp.x, cp.y, col_r + 0.035, col_r + 0.035, z_plat, z_plat + 0.24, segments=32, mat_side=m_steel, mat_top=m_steel, smooth=True)
            _add_disc_prism(bm_st, cp.x, cp.y, col_r + 0.035, col_r + 0.035, z_ceil - 0.30, z_ceil - 0.02, segments=32, mat_side=m_steel, mat_top=m_steel, smooth=True)

            if is_begovaya:
                # --- TRUE SCULPTED 3D AERODYNAMIC 4-BLADE MIRROR-CHROME PROPELLER CAPITALS (`mref_03`, `bp_02b`!) ---
                z_prop = z_ceil - 1.02
                # 2 Thin Concentric Mirror-Chrome Tubular Pipe Rings (`Ø1.25m` & `Ø1.42m`, tube `Ø34mm`)!
                _add_torus_ring(bm_st, cp.x, cp.y, z_prop - 0.14, major_r=0.625, minor_r=0.017, seg_maj=28, seg_min=8, mat_index=m_col, smooth=True)
                _add_torus_ring(bm_st, cp.x, cp.y, z_prop + 0.02, major_r=0.710, minor_r=0.017, seg_maj=28, seg_min=8, mat_index=m_col, smooth=True)
                # 4 Radial thin chrome ring standoffs connecting rings to column shaft
                for ri_s in range(4):
                    ra = math.radians(ri_s * 90.0)
                    r_d = (right_h * math.cos(ra) + fwd_h * math.sin(ra)).normalized()
                    _add_strut(bm_st, Vector((cp.x + r_d.x * col_r, cp.y + r_d.y * col_r, z_prop - 0.14)), Vector((cp.x + r_d.x * 0.625, cp.y + r_d.y * 0.625, z_prop - 0.14)), radius=0.015, segments=6, mat_index=m_col, smooth=True)
                    _add_strut(bm_st, Vector((cp.x + r_d.x * col_r, cp.y + r_d.y * col_r, z_prop + 0.02)), Vector((cp.x + r_d.x * 0.710, cp.y + r_d.y * 0.710, z_prop + 0.02)), radius=0.015, segments=6, mat_index=m_col, smooth=True)
                # 4 Smoothly Curved 3D Teardrop/Airfoil Mirror-Chrome Propeller Blades w/ Recessed Belly Spotlights!
                for bi in range(4):
                    ang_b = math.radians(45.0 + bi * 90.0)
                    b_dir = (right_h * math.cos(ang_b) + fwd_h * math.sin(ang_b)).normalized()
                    b_perp = up_h.cross(b_dir).normalized()
                    _add_propeller_blade(bm_st, bm_led, cp, b_dir, b_perp, up_h, z_prop, m_col, m_led_w)

        # 4. Full-Height Smoked Dark Glass Platform Screen Doors (PSD, 24 bays/side at lat = +-3.38m)
        z_psd_top = z_plat + 2.68
        z_hdr_mid = z_plat + 2.98
        z_trans_bot = z_plat + 3.26
        z_trans_mid = 0.5 * (z_trans_bot + z_ceil)
        trans_h = z_ceil - z_trans_bot
        # Dark upper smoke-exhaust bulkhead wall above PSD header + crisp metallic mullion & louver grid (`mref_03`, `bp_03b`)
        _add_oriented_box(bm_st, _st_pt(0.0, sgn * plat_inner, z_trans_mid), right_h, fwd_h, up_h, (0.20, L, trans_h), m_mull)
        for z_tr in (z_trans_bot + 0.05, z_trans_mid, z_ceil - 0.06):
            _add_oriented_box(bm_st, _st_pt(0.0, sgn * (plat_inner + 0.115), z_tr), right_h, fwd_h, up_h, (0.06, L, 0.075), m_steel)

        # White-Bordered Line-3 Emerald Green Header Band above PSD doors (`mref_03`, `bp_03b` — crisp white borders!)
        _add_oriented_box(bm_led, _st_pt(0.0, sgn * plat_inner, z_hdr_mid), right_h, fwd_h, up_h, (0.26, L, 0.36), m_sign_bg)
        # Matte-white upper & lower horizontal header bands flanking the emerald stripe (`mref_03`!)
        _add_oriented_box(bm_st, _st_pt(0.0, sgn * (plat_inner + 0.02), z_hdr_mid + 0.23), right_h, fwd_h, up_h, (0.26, L, 0.11), m_ceil_w)
        _add_oriented_box(bm_st, _st_pt(0.0, sgn * (plat_inner + 0.02), z_hdr_mid - 0.23), right_h, fwd_h, up_h, (0.26, L, 0.11), m_ceil_w)

        # 24 Modular Smoked Dark Laminated Glass PSD Door Bays (`pitch = 6.2m`, covering 148.8m of the 162m platform)
        n_bays = 24
        bay_pitch = 6.2
        s0_bay = -0.5 * n_bays * bay_pitch
        for bi in range(n_bays + 1):
            ds_m = s0_bay + bi * bay_pitch
            # Vertical dark-anodized PSD structural mullion post
            _add_oriented_box(bm_st, _st_pt(ds_m, sgn * plat_inner, z_plat + 1.34), right_h, fwd_h, up_h, (0.18, 0.18, 2.68), m_mull)
            # Vertical brushed-silver louver frame mullion above PSD header
            _add_oriented_box(bm_st, _st_pt(ds_m, sgn * (plat_inner + 0.115), z_trans_mid), right_h, fwd_h, up_h, (0.065, 0.08, trans_h), m_steel)
            if bi < n_bays:
                ds_bc = ds_m + 0.5 * bay_pitch
                _add_oriented_box(bm_st, _st_pt(ds_bc, sgn * (plat_inner + 0.115), z_trans_mid), right_h, fwd_h, up_h, (0.055, 0.06, trans_h), m_steel)
                for z_lv_f in (0.22, 0.36, 0.64, 0.78):
                    z_lv = z_trans_bot + z_lv_f * trans_h
                    _add_oriented_box(bm_st, _st_pt(ds_bc, sgn * (plat_inner + 0.11), z_lv), right_h, fwd_h, up_h, (0.04, bay_pitch - 0.30, 0.035), m_steel)
                # Smoked dark laminated PSD glass doors (`metro_psd_dark_glass`, `mref_03`, `bp_03b`!)
                _add_oriented_box(bm_glass, _st_pt(ds_bc, sgn * plat_inner, z_plat + 1.36), right_h, fwd_h, up_h, (0.042, bay_pitch - 0.22, 2.58), m_psd_dark)
                for s_st in (-0.95, 0.95):
                    _add_oriented_box(bm_st, _st_pt(ds_bc + s_st, sgn * plat_inner, z_plat + 1.34), right_h, fwd_h, up_h, (0.10, 0.09, 2.64), m_steel)
                # Brushed stainless bottom kickplate
                _add_oriented_box(bm_st, _st_pt(ds_bc, sgn * plat_inner, z_plat + 0.08), right_h, fwd_h, up_h, (0.14, bay_pitch - 0.18, 0.14), m_steel)
                # Crisp Procedural St. Petersburg Line-3 Station Diagram Board (`0 TEX_IMAGE` — ZERO blank white rectangles!)
                if bi % 2 == 0:
                    map_ds = ds_bc + 2.02
                    map_lat = sgn * (plat_inner + 0.055)
                    map_face = sgn * (plat_inner + 0.072)
                    map_z = z_plat + 1.72
                    # Slim dark-anodized outer frame bezel + crisp white route diagram board
                    _add_oriented_box(bm_st, _st_pt(map_ds, map_lat, map_z), right_h, fwd_h, up_h, (0.024, 1.56, 0.60), m_mull)
                    _add_oriented_box(bm_st, _st_pt(map_ds, sgn * (plat_inner + 0.062), map_z), right_h, fwd_h, up_h, (0.018, 1.50, 0.54), m_line_map)
                    # Top dark-charcoal header band + bold Line-3 emerald green horizontal route spine!
                    _add_oriented_box(bm_st, _st_pt(map_ds, map_face, map_z + 0.21), right_h, fwd_h, up_h, (0.012, 1.42, 0.07), m_mull)
                    _add_oriented_box(bm_led, _st_pt(map_ds, map_face, map_z + 0.02), right_h, fwd_h, up_h, (0.014, 1.38, 0.055), m_sign_bg)
                    # 12 Crisp Station Stop Dots along Line-3 spine + current-station ring + transfer interchange ticks
                    cur_idx = 0 if is_begovaya else 1
                    for si_m in range(12):
                        s_dot = map_ds - 0.62 + si_m * (1.24 / 11.0)
                        is_cur = (si_m == cur_idx)
                        dot_sz = 0.062 if is_cur else 0.036
                        _add_oriented_box(bm_st, _st_pt(s_dot, sgn * (plat_inner + 0.079), map_z + 0.02), right_h, fwd_h, up_h, (0.012, dot_sz, dot_sz), m_mull if is_cur else m_line_map)
                        if is_cur:
                            _add_oriented_box(bm_led, _st_pt(s_dot, sgn * (plat_inner + 0.084), map_z + 0.02), right_h, fwd_h, up_h, (0.010, 0.038, 0.038), m_white)
                        # Stylized bilingual station label micro-bars alternating above/below spine
                        bar_z = map_z - 0.085 if (si_m % 2 == 0) else map_z + 0.115
                        _add_oriented_box(bm_st, _st_pt(s_dot, map_face, bar_z), right_h, fwd_h, up_h, (0.010, 0.082, 0.024), m_mull)
                        # Interchange transfer bars at Gostiny Dvor (4), Mayakovskaya (5), Pl. Al. Nevskogo (6)
                        if si_m in (4, 5, 6):
                            _add_oriented_box(bm_st, _st_pt(s_dot, map_face, map_z - 0.155), right_h, fwd_h, up_h, (0.012, 0.044, 0.085), m_wall)

        # Enlarged, Razor-Sharp Bilingual Glowing White Station Headers DIRECTLY on Emerald Green Band!
        if font_obj is not None:
            txt_r = (sgn * fwd_h.x, sgn * fwd_h.y, 0.0)
            ru_name = "БЕГОВАЯ" if is_begovaya else "ЗЕНИТ"
            en_name = "BEGOVAYA" if is_begovaya else "ZENIT"
            for bi_t in range(1, n_bays, 2):
                ds_t = s0_bay + (bi_t + 0.5) * bay_pitch
                tp_ru = _st_pt(ds_t, sgn * (plat_inner + 0.146), z_hdr_mid + 0.072)
                tp_en = _st_pt(ds_t, sgn * (plat_inner + 0.146), z_hdr_mid - 0.105)
                _add_3d_text_to_bm(
                    bm_led,
                    ru_name,
                    (tp_ru.x, tp_ru.y, tp_ru.z),
                    txt_r,
                    (0.0, 0.0, 1.0),
                    font_size=0.225,
                    extrude=0.006,
                    mat_index=m_white,
                    font_obj=font_obj,
                    space_character=1.14,
                )
                _add_3d_text_to_bm(
                    bm_led,
                    en_name,
                    (tp_en.x, tp_en.y, tp_en.z),
                    txt_r,
                    (0.0, 0.0, 1.0),
                    font_size=0.145,
                    extrude=0.006,
                    mat_index=m_white,
                    font_obj=font_obj,
                    space_character=1.14,
                )


def _add_travelator_shaft(
    bm_st,
    bm_glass,
    bm_led,
    p_top: Vector,
    p_bot: Vector,
    shaft_w: float,
    wall_mat: int,
    steel_mat: int,
    mull_mat: int,
    gran_mat: int,
    glass_mat: int,
    led_mat: int,
):
    """Builds an authentic St. Petersburg inclined brushed-stainless travelator/escalator shaft (mref_04)."""
    diff = p_bot - p_top
    horiz = Vector((diff.x, diff.y, 0.0))
    hl = max(1.0, horiz.length)
    fwd_h = horiz / hl
    right_h = Vector((fwd_h.y, -fwd_h.x, 0.0)).normalized()
    full_dir = diff.normalized()
    up_perp = right_h.cross(full_dir).normalized()
    if up_perp.z < 0.0:
        up_perp = -up_perp
    shaft_len = diff.length
    mid = (p_top + p_bot) * 0.5

    # Floor deck, coffered ceiling & orange/blue side walls enclosing the inclined shaft
    _add_oriented_box(bm_st, mid - up_perp * 0.30, right_h, full_dir, up_perp, (shaft_w + 0.6, shaft_len + 1.0, 0.50), gran_mat)
    _add_oriented_box(bm_st, mid + up_perp * 3.85, right_h, full_dir, up_perp, (shaft_w + 0.6, shaft_len + 1.0, 0.45), gran_mat)
    for sgn in (-1.0, 1.0):
        _add_oriented_box(bm_st, mid + right_h * sgn * (shaft_w * 0.5 + 0.18) + up_perp * 1.75, right_h, full_dir, up_perp, (0.36, shaft_len + 1.0, 4.1), wall_mat)
    # Continuous glowing ceiling LED strips
    for sgn in (-1.0, 1.0):
        _add_oriented_box(bm_led, mid + right_h * sgn * (shaft_w * 0.28) + up_perp * 3.55, right_h, full_dir, up_perp, (0.18, shaft_len - 1.5, 0.06), led_mat)

    # 3 Parallel Brushed-Stainless Travelator/Escalator Lanes with ribbed walkways & balustrades
    for lv in (-2.05, 0.0, 2.05):
        _add_oriented_box(bm_st, mid + right_h * lv + up_perp * 0.08, right_h, full_dir, up_perp, (1.18, shaft_len, 0.14), mull_mat)
    for bv in (-2.95, -1.02, 1.02, 2.95):
        _add_oriented_box(bm_st, mid + right_h * bv + up_perp * 0.55, right_h, full_dir, up_perp, (0.34, shaft_len, 0.92), steel_mat)
        _add_oriented_box(bm_glass, mid + right_h * bv + up_perp * 0.96, right_h, full_dir, up_perp, (0.04, shaft_len, 0.42), glass_mat)
        _add_oriented_box(bm_st, mid + right_h * bv + up_perp * 1.18, right_h, full_dir, up_perp, (0.10, shaft_len, 0.07), mull_mat)
        # Glowing balustrade lamp pedestals along travelator spine (mref_04)
        for k_l in (-0.32, 0.0, 0.32):
            lp = mid + full_dir * (k_l * shaft_len) + right_h * bv + up_perp * 1.30
            _add_disc_prism(bm_led, lp.x, lp.y, 0.12, 0.09, lp.z - 0.05, lp.z + 0.12, segments=8, mat_side=led_mat, mat_top=led_mat)


def _build_zenit_surface_canopy(
    center_xy,
    z_base: float,
    bm_st,
    bm_glass,
    bm_led,
    font_obj,
    st_idx: dict,
    gl_idx: dict,
    l_idx: dict,
):
    """
    Sprint 28 1-to-1 Photo-Calibrated Station «Зенит» Surface Entrance Pavilion (`mref_05b`):
    - Seated FLUSH on Krestovsky dark weathered SMA asphalt (`Z=0.72m`, ZERO reflective puddle apron!)
    - Narrow `0.65m` flush matte light-concrete entrance threshold strip (`metro_concrete_threshold_matte`)
    - 12 tall slim brushed-aluminum glass swing doors w/ yellow safety bars + upper green-tinted transom glazing
    - Crisp white doorway transom plaques (`Вход в метро / Subway entrance`, `Зенит / Zenit`)
    - Matte dark-grey architectural concrete end piers w/ white info plaque
    - Asymmetric upward-flared silver wing canopy (`+4.45m` left/North -> `+6.35m` right/South)
      w/ broad cantilevered matte cassette soffit, crisp seam ribs, slim dark V-struts & under-eave CCTV cameras
      (NO raw blinding front LED strip!)
    - Compact matte-white roof cube (`metro_cube_matte_white`) + 3D cobalt-blue SPb Metro `"M"` (`metro_spb_logo_blue`)!
    """
    cx, cy = center_xy
    yaw = ZENIT_AZIMUTH_NORTH - math.pi * 0.5  # Long facade faces West (-u) toward Gulf/Park asphalt forecourt
    ux, uy = math.cos(yaw), math.sin(yaw)      # East (+X-ish)
    vx, vy = -uy, ux                           # North (+Y-ish = LEFT in `metro_04`!)

    m_gran_d = st_idx["granite_dark"]
    m_gran_l = st_idx["granite_light"]
    m_steel = st_idx["steel"]
    m_mull = st_idx["mullion"]
    m_tact = st_idx["tactile"]
    m_thresh = st_idx.get("thresh_matte", m_gran_l)
    m_pier = st_idx.get("zenit_pier", st_idx["bed"])
    m_ceil_w = st_idx.get("ceil_white", m_gran_l)
    m_cube_w = st_idx.get("cube_white", m_ceil_w)
    m_logo_b = st_idx.get("logo_blue", st_idx["wall"])
    m_wood = st_idx["wood"]
    m_fol = st_idx.get("foliage", m_gran_d)
    m_bark = st_idx.get("birch_bark", m_wood)
    m_grass = st_idx.get("grass", m_fol)
    m_glass = gl_idx["surface_glass"]
    m_sign_bg = l_idx["sign_bg"]
    m_white = l_idx["white_led"]
    m_warm_lamp = l_idx.get("warm_led", m_white)

    can_w = 24.0   # depth (East-West)
    can_l = 36.0   # roof span (North-South, generous asymmetric overhangs matching `mref_05b`!)
    zf = z_base    # Strictly flush with Z=0.72m dark asphalt forecourt!

    front_u = -(can_w * 0.5 - 4.8)    # -7.2m (deep 4.8m front overhang!)
    rear_u = can_w * 0.5 - 3.6        # +8.4m
    pier_span = 26.8                  # Building body width between outer faces of concrete piers
    door_span = pier_span - 4.2       # 22.6m clear 12-door entrance zone

    # 1. Narrow `0.65m` Flush Matte Light-Concrete Entrance Threshold Strip (`mref_05b` — ZERO puddle apron!)
    th_x, th_y, _ = _to_world((cx, cy), ux, uy, vx, vy, front_u - 0.34, 0.0, 0.0)
    _add_box_prim(bm_st, (th_x, th_y, zf + 0.008), (0.68, pier_span + 0.4, 0.022), yaw=yaw, mat_index=m_thresh)
    # Interior matte concrete floor strictly INSIDE the pavilion footprint (zero protrusion onto asphalt!)
    in_u_mid = 0.5 * (front_u + rear_u)
    in_x, in_y, _ = _to_world((cx, cy), ux, uy, vx, vy, in_u_mid, 0.0, 0.0)
    _add_box_prim(bm_st, (in_x, in_y, zf + 0.015), (rear_u - front_u, pier_span - 0.2, 0.04), yaw=yaw, mat_index=m_thresh)

    # Helper for asymmetric upward-flared canopy soffit height at any (lu, lv):
    # Low on Left/North (+v -> +4.45m), flaring dramatically upward to Right/South (-v -> +6.35m) (`mref_05b`!)
    hw_u = can_w * 0.5
    hl_v = can_l * 0.5
    z_f_left = zf + 4.45   # +hl_v (North = Left in `metro_04`)
    z_f_right = zf + 6.35  # -hl_v (South = Right in `metro_04`)
    z_r_left = zf + 3.65
    z_r_right = zf + 4.95

    def _roof_z(lu_val: float, lv_val: float) -> float:
        tu = max(0.0, min(1.0, (lu_val + hw_u) / max(1e-4, 2.0 * hw_u)))     # 0=front, 1=rear
        tv = max(0.0, min(1.0, (hl_v - lv_val) / max(1e-4, 2.0 * hl_v)))     # 0=left(North), 1=right(South)
        zf_v = z_f_left + tv * (z_f_right - z_f_left)
        zr_v = z_r_left + tv * (z_r_right - z_r_left)
        return zf_v + tu * (zr_v - zf_v)

    # 2. Matte Dark-Grey Architectural Concrete End Piers (`mref_05b` left & right solid monoliths!)
    # Right pier (-v, South) is prominently wider (~3.4m face) as in `mref_05b`!
    pier_specs = [
        (+1.0, pier_span * 0.5 - 0.85, 1.70),   # North/Left concrete pier
        (-1.0, -(pier_span * 0.5 - 1.55), 3.10),  # South/Right broad concrete pier (`mref_05b` right!)
    ]
    for sv_p, pv_c, pv_w in pier_specs:
        z_p_top = _roof_z(front_u, pv_c) - 0.18
        p_h = max(3.6, z_p_top - zf)
        wx, wy, _ = _to_world((cx, cy), ux, uy, vx, vy, in_u_mid, pv_c, 0.0)
        _add_box_prim(bm_st, (wx, wy, zf + p_h * 0.5), (rear_u - front_u + 0.1, pv_w, p_h), yaw=yaw, mat_index=m_pier)
        # Brushed-stainless rainwater gutter downspout along outer pier edge (`ref_g_05` right!)
        ds_v = pv_c + sv_p * (pv_w * 0.5 + 0.08)
        p_ds_bot = _to_world((cx, cy), ux, uy, vx, vy, front_u + 0.45, ds_v, zf + 0.05)
        p_ds_top = _to_world((cx, cy), ux, uy, vx, vy, front_u + 0.45, ds_v, _roof_z(front_u + 0.45, ds_v) - 0.22)
        _add_strut(bm_st, p_ds_bot, p_ds_top, radius=0.052, segments=8, mat_index=m_mull)
        # Stainless clamp collars along downspout
        for z_cl in (1.2, 2.6, 4.0):
            if zf + z_cl < p_ds_top[2] - 0.3:
                _add_disc_prism(bm_st, p_ds_bot[0], p_ds_bot[1], 0.072, 0.072, zf + z_cl, zf + z_cl + 0.05, segments=8, mat_side=m_steel, mat_top=m_steel)
    # Small white station info notice board on the South/Right concrete pier (`ref_g_05` right!)
    nb_x, nb_y, _ = _to_world((cx, cy), ux, uy, vx, vy, front_u - 0.06, -(pier_span * 0.5 - 1.70), 0.0)
    _add_box_prim(bm_st, (nb_x, nb_y, zf + 1.68), (0.04, 0.72, 0.96), yaw=yaw, mat_index=m_cube_w)
    _add_box_prim(bm_led, (nb_x - 0.025 * ux, nb_y - 0.025 * uy, zf + 2.04), (0.015, 0.64, 0.14), yaw=yaw, mat_index=m_sign_bg)
    # Small dark-silver trash bin tucked at pier foot (`ref_g_05`)
    tb_x, tb_y, _ = _to_world((cx, cy), ux, uy, vx, vy, front_u - 0.18, -(pier_span * 0.5 - 0.45), 0.0)
    _add_box_prim(bm_st, (tb_x, tb_y, zf + 0.34), (0.38, 0.38, 0.68), yaw=yaw, mat_index=m_steel)

    # 3. Rear Curtain Glazing + Front 12-Door Glass Entrance Wall FLUSH on Matte Concrete Threshold (`mref_05b`!)
    rx_g, ry_g, _ = _to_world((cx, cy), ux, uy, vx, vy, rear_u, 0.0, 0.0)
    _add_box_prim(bm_glass, (rx_g, ry_g, zf + 2.05), (0.06, door_span + 0.4, 4.05), yaw=yaw, mat_index=m_glass)

    # Shift door center slightly North (+v) to match the broader South/Right concrete pier (`mref_05b`)
    door_v0 = -(pier_span * 0.5 - 3.15)
    door_v1 = +(pier_span * 0.5 - 1.75)
    door_w_tot = door_v1 - door_v0
    n_doors = 12
    dw = door_w_tot / n_doors
    door_h = 2.38
    for di in range(n_doors + 1):
        dv = door_v0 + di * dw
        z_top_d = _roof_z(front_u, dv) - 0.24
        mx, my, _ = _to_world((cx, cy), ux, uy, vx, vy, front_u, dv, 0.0)
        # Full-height slim brushed-aluminum vertical mullion up to sloped canopy soffit
        _add_box_prim(bm_st, (mx, my, 0.5 * (zf + z_top_d)), (0.12, 0.085, z_top_d - zf), yaw=yaw, mat_index=m_steel)
        if di < n_doors:
            dvc = dv + 0.5 * dw
            z_top_c = _roof_z(front_u, dvc) - 0.26
            dx_d, dy_d, _ = _to_world((cx, cy), ux, uy, vx, vy, front_u, dvc, 0.0)
            # Lower swing door glass leaf (`0 .. 2.34m`) + thin perimeter aluminum frame
            _add_box_prim(bm_glass, (dx_d, dy_d, zf + door_h * 0.5), (0.04, dw - 0.12, door_h - 0.08), yaw=yaw, mat_index=m_glass)
            # Yellow horizontal safety stripe bar at waist height (`mref_05b`!)
            _add_box_prim(bm_st, (dx_d - 0.025 * ux, dy_d - 0.025 * uy, zf + 1.15), (0.03, dw - 0.22, 0.15), yaw=yaw, mat_index=m_tact)
            # Brushed-aluminum door bottom kickplate & mid transom rail
            _add_box_prim(bm_st, (dx_d, dy_d, zf + 0.08), (0.09, dw - 0.08, 0.14), yaw=yaw, mat_index=m_steel)
            _add_box_prim(bm_st, (dx_d, dy_d, zf + door_h), (0.14, dw, 0.10), yaw=yaw, mat_index=m_steel)
            # Upper green-tinted transom curtain glazing cleanly filling door_h .. sloped canopy soffit (`ref_g_05`!)
            tr_h = max(0.40, z_top_c - (zf + door_h + 0.05))
            _add_box_prim(bm_glass, (dx_d, dy_d, zf + door_h + 0.05 + tr_h * 0.5), (0.045, dw - 0.10, tr_h), yaw=yaw, mat_index=m_glass)

    # Signature Interior Diagonal Steel Cross-Bracing Trusses visible behind upper sea-green transom glass (`ref_g_05`!)
    brace_vs = [door_v0 + 0.25, door_v0 + 4.8, door_v0 + 9.4, door_v0 + 14.0, door_v1 - 0.25]
    for bi_br in range(len(brace_vs) - 1):
        bv0 = brace_vs[bi_br]
        bv1 = brace_vs[bi_br + 1]
        bvm = 0.5 * (bv0 + bv1)
        p_b_l = _to_world((cx, cy), ux, uy, vx, vy, front_u + 0.32, bv0, zf + door_h + 0.06)
        p_b_r = _to_world((cx, cy), ux, uy, vx, vy, front_u + 0.32, bv1, zf + door_h + 0.06)
        p_b_top = _to_world((cx, cy), ux, uy, vx, vy, front_u + 0.32, bvm, _roof_z(front_u + 0.32, bvm) - 0.28)
        _add_strut(bm_st, p_b_l, p_b_top, radius=0.085, segments=6, mat_index=m_mull)
        _add_strut(bm_st, p_b_r, p_b_top, radius=0.085, segments=6, mat_index=m_mull)

    # 3 Crisp White Doorway Transom Plaques (`Вход в метро / Subway entrance`, `ЗЕНИТ / ZENIT`, `ref_g_05`!)
    plaque_specs = [
        (door_v0 + 0.22 * door_w_tot, 2.75, "Вход в метро", "Subway entrance"),
        (door_v0 + 0.54 * door_w_tot, 2.55, "ЗЕНИТ", "ZENIT"),
        (door_v0 + 0.84 * door_w_tot, 2.75, "Вход в метро", "Subway entrance"),
    ]
    for pv_p, pw_p, txt_ru, txt_en in plaque_specs:
        px_p, py_p, _ = _to_world((cx, cy), ux, uy, vx, vy, front_u - 0.08, pv_p, 0.0)
        _add_box_prim(bm_st, (px_p, py_p, zf + door_h + 0.16), (0.06, pw_p, 0.38), yaw=yaw, mat_index=m_cube_w)
        # Crisp Line-3 emerald green bottom accent border & M3 badge pill
        _add_box_prim(bm_led, (px_p - 0.032 * ux, py_p - 0.032 * uy, zf + door_h - 0.01), (0.018, pw_p - 0.06, 0.045), yaw=yaw, mat_index=m_sign_bg)
        bx_p, by_p, _ = _to_world((cx, cy), ux, uy, vx, vy, front_u - 0.115, pv_p + pw_p * 0.42, 0.0)
        _add_box_prim(bm_led, (bx_p, by_p, zf + door_h + 0.16), (0.02, 0.26, 0.20), yaw=yaw, mat_index=m_sign_bg)
        if font_obj is not None:
            _add_3d_text_to_bm(bm_st, txt_ru, (px_p - 0.04 * ux, py_p - 0.04 * uy, zf + door_h + 0.21), (-vx, -vy, 0.0), (0.0, 0.0, 1.0), font_size=0.125, extrude=0.005, mat_index=m_mull, font_obj=font_obj)
            _add_3d_text_to_bm(bm_st, txt_en, (px_p - 0.04 * ux, py_p - 0.04 * uy, zf + door_h + 0.08), (-vx, -vy, 0.0), (0.0, 0.0, 1.0), font_size=0.095, extrude=0.005, mat_index=m_mull, font_obj=font_obj)

    # 4. Asymmetric Upward-Flared Cantilevered Silver-Aluminum Wing Canopy (`mref_05b`!)
    # Slopes cleanly from Left/North (+4.45m) UP to Right/South (+6.35m) w/ knife-edge fascia & matte cassette soffit!
    c_bot = [
        _to_world((cx, cy), ux, uy, vx, vy, -hw_u, -hl_v, z_f_right - 0.24),
        _to_world((cx, cy), ux, uy, vx, vy, hw_u, -hl_v, z_r_right - 0.38),
        _to_world((cx, cy), ux, uy, vx, vy, hw_u, hl_v, z_r_left - 0.38),
        _to_world((cx, cy), ux, uy, vx, vy, -hw_u, hl_v, z_f_left - 0.24),
    ]
    c_top = [
        _to_world((cx, cy), ux, uy, vx, vy, -hw_u - 0.75, -hl_v - 0.65, z_f_right),
        _to_world((cx, cy), ux, uy, vx, vy, hw_u + 0.45, -hl_v - 0.65, z_r_right),
        _to_world((cx, cy), ux, uy, vx, vy, hw_u + 0.45, hl_v + 0.65, z_r_left),
        _to_world((cx, cy), ux, uy, vx, vy, -hw_u - 0.75, hl_v + 0.65, z_f_left),
    ]
    vb = [bm_st.verts.new(p) for p in c_bot]
    vt = [bm_st.verts.new(p) for p in c_top]
    for i in range(4):
        inext = (i + 1) % 4
        try:
            f = bm_st.faces.new((vb[i], vb[inext], vt[inext], vt[i]))
            f.material_index = m_steel
        except ValueError:
            pass
    # Matte light-silver architectural soffit underside (`m_ceil_w` — kills shiny mirror glare!) + brushed metal roof top
    for verts, mi in ((tuple(vt), m_steel), (tuple(reversed(vb)), m_ceil_w)):
        try:
            f = bm_st.faces.new(verts)
            f.material_index = mi
        except ValueError:
            pass

    # Transverse aluminum cassette soffit seam ribs running cleanly under the sloped cantilevered wing (`mref_05b`!)
    n_ribs = 14
    for ri in range(1, n_ribs):
        rv = -hl_v + ri * (can_l / n_ribs)
        p_rib0 = Vector(_to_world((cx, cy), ux, uy, vx, vy, -hw_u + 0.25, rv, _roof_z(-hw_u + 0.25, rv) - 0.25))
        p_rib1 = Vector(_to_world((cx, cy), ux, uy, vx, vy, front_u - 0.05, rv, _roof_z(front_u - 0.05, rv) - 0.28))
        _add_strut(bm_st, p_rib0, p_rib1, radius=0.024, segments=4, mat_index=m_mull)

    # 5. Angled Dark-Steel Structural V-Struts connecting Door Transom Line up to Sloped Wing Overhang (`mref_05b`!)
    for vs in (-8.5, -1.5, 5.5, 11.2):
        p_foot = _to_world((cx, cy), ux, uy, vx, vy, front_u + 0.15, vs, zf + door_h + 0.04)
        vl_tip = max(-hl_v + 1.0, vs - 2.8)
        vr_tip = min(+hl_v - 1.0, vs + 2.8)
        p_tip_l = _to_world((cx, cy), ux, uy, vx, vy, -hw_u + 1.35, vl_tip, _roof_z(-hw_u + 1.35, vl_tip) - 0.26)
        p_tip_r = _to_world((cx, cy), ux, uy, vx, vy, -hw_u + 1.35, vr_tip, _roof_z(-hw_u + 1.35, vr_tip) - 0.26)
        _add_strut(bm_st, p_foot, p_tip_l, radius=0.070, segments=6, mat_index=m_mull)
        _add_strut(bm_st, p_foot, p_tip_r, radius=0.070, segments=6, mat_index=m_mull)

    # 6. Dual Under-Eave White CCTV Security Cameras on Slim Drop Stalks (`mref_05b` — NO raw front LED bar!)
    for cv_cam, cu_cam in ((-15.2, -hw_u + 2.2), (-2.2, -hw_u + 2.6), (14.5, -hw_u + 2.2)):
        z_ce = _roof_z(cu_cam, cv_cam) - 0.26
        stalk_top = Vector(_to_world((cx, cy), ux, uy, vx, vy, cu_cam, cv_cam, z_ce))
        stalk_bot = Vector(_to_world((cx, cy), ux, uy, vx, vy, cu_cam, cv_cam, z_ce - 0.58))
        _add_strut(bm_st, stalk_top, stalk_bot, radius=0.022, segments=6, mat_index=m_steel)
        _add_box_prim(bm_st, (stalk_bot.x, stalk_bot.y, stalk_bot.z), (0.34, 0.12, 0.12), yaw=yaw, mat_index=m_cube_w)

    # 7. Authentic Matte-White Roof Cube (`metro_cube_matte_white`) + 3D Cobalt-Blue SPb Metro `"M"` Emblem (`metro_spb_logo_blue`)!
    cube_v = 1.2
    z_cube_base = _roof_z(-hw_u + 0.1, cube_v)
    sign_x, sign_y, _ = _to_world((cx, cy), ux, uy, vx, vy, -hw_u - 0.10, cube_v, 0.0)
    _add_box_prim(bm_st, (sign_x, sign_y, z_cube_base + 0.52), (0.96, 0.96, 0.96), yaw=yaw, mat_index=m_cube_w)
    if font_obj is not None:
        # Front (-u) and Rear (+u) 3D Cobalt-Blue SPb Metro `"M"` emblems cleanly embossed on matte-white cube!
        _add_3d_text_to_bm(
            bm_st,
            "М",
            (sign_x - 0.50 * ux, sign_y - 0.50 * uy, z_cube_base + 0.52),
            (-vx, -vy, 0.0),
            (0.0, 0.0, 1.0),
            font_size=0.58,
            extrude=0.022,
            mat_index=m_logo_b,
            font_obj=font_obj,
        )
        _add_3d_text_to_bm(
            bm_st,
            "М",
            (sign_x + 0.50 * ux, sign_y + 0.50 * uy, z_cube_base + 0.52),
            (vx, vy, 0.0),
            (0.0, 0.0, 1.0),
            font_size=0.58,
            extrude=0.022,
            mat_index=m_logo_b,
            font_obj=font_obj,
        )

    # ==========================================================================
    # 8. SPRINT 37 (BLOCK G) — REFINED KRESTOVSKY GRANITE ESPLANADE (`ref_g_05`)
    #    Transforms the bare grey expanse around the Zenit surface pavilion into
    #    a rich St. Petersburg granite esplanade (strictly clear of entry doors,
    #    `METRO_ZENIT_PLAZA_SPOTS` & `metro_04` camera at (1848,-1622,3.6)!):
    #    - Banded granite paving joints & forecourt curb frames
    #    - Realistic cast-iron manhole covers (`ref_g_05` foreground!)
    #    - Modern Krestovsky curved gooseneck streetlamps
    #    - Concrete-and-timber benches + bins, stainless U-bike racks & anti-ram bollards
    #    - Backlit St. Petersburg Metro blue-and-white wayfinding totems
    #    - Coastal grass borders w/ granite curbs, multi-leaf shrubs & branching Nordic birches!
    # ==========================================================================
    # 8a) Banded Krestovsky Granite Esplanade Paving Grid (`lu in [-30..-8], lv in [-22..+22]`)
    for bu_band in (-28.0, -21.0, -14.5, -9.2):
        bx_b, by_b, _ = _to_world((cx, cy), ux, uy, vx, vy, bu_band, 0.0, 0.0)
        _add_box_prim(bm_st, (bx_b, by_b, zf + 0.006), (0.36, 44.0, 0.014), yaw=yaw, mat_index=m_gran_d)
    for bv_band in (-21.8, -13.5, -5.0, 5.0, 13.5, 21.8):
        bx_b, by_b, _ = _to_world((cx, cy), ux, uy, vx, vy, -19.0, bv_band, 0.0)
        _add_box_prim(bm_st, (bx_b, by_b, zf + 0.006), (22.0, 0.32, 0.014), yaw=yaw, mat_index=m_gran_d)
    # Subtle light-granite architectural forecourt plaza mat inside banded frame (`Z = zf + 0.004`)
    fx_pl, fy_pl, _ = _to_world((cx, cy), ux, uy, vx, vy, -19.0, 0.0, 0.0)
    _add_box_prim(bm_st, (fx_pl, fy_pl, zf + 0.002), (22.0, 44.0, 0.008), yaw=yaw, mat_index=m_thresh)

    # 8b) 6 Realistic Cast-Iron Circular Manhole Covers scattered on West forecourt (`ref_g_05`!)
    for mh_u, mh_v in ((-17.2, -7.8), (-23.5, -3.2), (-15.0, 6.4), (-26.8, 2.5), (-19.8, 12.2), (-29.5, -9.4)):
        mx_h, my_h, _ = _to_world((cx, cy), ux, uy, vx, vy, mh_u, mh_v, 0.0)
        _add_disc_prism(bm_st, mx_h, my_h, 0.42, 0.40, zf + 0.004, zf + 0.018, segments=14, mat_side=m_mull, mat_top=m_mull)
        _add_disc_prism(bm_st, mx_h, my_h, 0.34, 0.34, zf + 0.016, zf + 0.024, segments=14, mat_side=m_pier, mat_top=m_pier)
        _add_box_prim(bm_st, (mx_h, my_h, zf + 0.024), (0.58, 0.05, 0.008), yaw=yaw, mat_index=m_mull)
        _add_box_prim(bm_st, (mx_h, my_h, zf + 0.024), (0.05, 0.58, 0.008), yaw=yaw, mat_index=m_mull)

    # 8c) 12 Anti-Ram Architectural Granite Bollards protecting entrance forecourt (`lu = -15.6m`, wide central gap!)
    for bol_v in (-17.5, -15.2, -12.8, -10.4, -8.0, -5.6, 5.6, 8.0, 10.4, 12.8, 15.2, 17.5):
        bx_o, by_o, _ = _to_world((cx, cy), ux, uy, vx, vy, -15.6, bol_v, 0.0)
        _add_disc_prism(bm_st, bx_o, by_o, 0.16, 0.145, zf, zf + 0.82, segments=12, mat_side=m_pier, mat_top=m_gran_l)
        _add_disc_prism(bm_st, bx_o, by_o, 0.152, 0.152, zf + 0.68, zf + 0.74, segments=12, mat_side=m_steel, mat_top=m_steel)

    # 8d) 6 Modern Krestovsky Curved Gooseneck Streetlamps flanking North & South esplanade borders!
    lamp_specs = [
        (-28.0, 21.5, -1.0), (-17.5, 21.5, -1.0), (-5.0, 21.5, -1.0),
        (-28.0, -21.5, +1.0), (-17.5, -21.5, +1.0), (-5.0, -21.5, +1.0),
    ]
    for lu_l, lv_l, in_sgn in lamp_specs:
        lx_l, ly_l, _ = _to_world((cx, cy), ux, uy, vx, vy, lu_l, lv_l, 0.0)
        # Flanged base + tapered dark-iron pole + curved gooseneck arm + warm LED luminaire
        _add_disc_prism(bm_st, lx_l, ly_l, 0.22, 0.14, zf, zf + 0.35, segments=10, mat_side=m_mull, mat_top=m_mull)
        p_mid_l = (lx_l, ly_l, zf + 5.65)
        p_arc_l = _to_world((cx, cy), ux, uy, vx, vy, lu_l, lv_l + in_sgn * 0.65, zf + 6.28)
        p_tip_l = _to_world((cx, cy), ux, uy, vx, vy, lu_l, lv_l + in_sgn * 1.85, zf + 6.45)
        _add_strut(bm_st, (lx_l, ly_l, zf + 0.30), p_mid_l, radius=0.095, r_top=0.062, segments=8, mat_index=m_mull)
        _add_strut(bm_st, p_mid_l, p_arc_l, radius=0.060, r_top=0.052, segments=7, mat_index=m_mull)
        _add_strut(bm_st, p_arc_l, p_tip_l, radius=0.050, r_top=0.042, segments=7, mat_index=m_mull)
        _add_box_prim(bm_st, (p_tip_l[0], p_tip_l[1], p_tip_l[2] - 0.04), (0.34, 0.72, 0.11), yaw=yaw, mat_index=m_mull)
        _add_box_prim(bm_led, (p_tip_l[0], p_tip_l[1], p_tip_l[2] - 0.10), (0.26, 0.58, 0.035), yaw=yaw, mat_index=m_warm_lamp)

    # 8e) 6 Concrete-and-Timber Benches + Litter Bins along North & South esplanade edges!
    for lu_b, lv_b in ((-23.0, 19.2), (-12.5, 19.2), (-2.0, 19.2), (-23.0, -19.2), (-12.5, -19.2), (-2.0, -19.2)):
        bx_b, by_b, _ = _to_world((cx, cy), ux, uy, vx, vy, lu_b, lv_b, 0.0)
        # Sculpted architectural concrete end blocks + warm oak slats
        for end_u in (-0.92, 0.92):
            ex_b, ey_b, _ = _to_world((cx, cy), ux, uy, vx, vy, lu_b + end_u, lv_b, 0.0)
            _add_box_prim(bm_st, (ex_b, ey_b, zf + 0.22), (0.32, 0.62, 0.44), yaw=yaw, mat_index=m_pier)
        for sl_v in (-0.20, 0.0, 0.20):
            sx_b, sy_b, _ = _to_world((cx, cy), ux, uy, vx, vy, lu_b, lv_b + sl_v, 0.0)
            _add_box_prim(bm_st, (sx_b, sy_b, zf + 0.47), (2.35, 0.15, 0.055), yaw=yaw, mat_index=m_wood)
        # Matching dark-concrete & stainless litter bin beside bench
        bin_x, bin_y, _ = _to_world((cx, cy), ux, uy, vx, vy, lu_b + 1.55, lv_b, 0.0)
        _add_disc_prism(bm_st, bin_x, bin_y, 0.22, 0.24, zf, zf + 0.74, segments=10, mat_side=m_pier, mat_top=m_steel)

    # 8f) 4 Brushed-Stainless Inverted-U Bike Racks (sets of 4 U-hoops on granite pads)
    for rk_u, rk_v in ((-10.8, 16.2), (-10.8, -16.2), (-25.5, 16.5), (-25.5, -16.5)):
        rx_p, ry_p, _ = _to_world((cx, cy), ux, uy, vx, vy, rk_u, rk_v, 0.0)
        _add_box_prim(bm_st, (rx_p, ry_p, zf + 0.02), (3.4, 1.15, 0.04), yaw=yaw, mat_index=m_gran_d)
        for hi in range(4):
            hu = rk_u - 1.2 + hi * 0.80
            p_l0 = _to_world((cx, cy), ux, uy, vx, vy, hu, rk_v - 0.34, zf + 0.03)
            p_l1 = _to_world((cx, cy), ux, uy, vx, vy, hu, rk_v - 0.34, zf + 0.80)
            p_r0 = _to_world((cx, cy), ux, uy, vx, vy, hu, rk_v + 0.34, zf + 0.03)
            p_r1 = _to_world((cx, cy), ux, uy, vx, vy, hu, rk_v + 0.34, zf + 0.80)
            _add_strut(bm_st, p_l0, p_l1, radius=0.026, segments=6, mat_index=m_steel)
            _add_strut(bm_st, p_r0, p_r1, radius=0.026, segments=6, mat_index=m_steel)
            _add_strut(bm_st, p_l1, p_r1, radius=0.026, segments=6, mat_index=m_steel)

    # 8g) 2 Backlit St. Petersburg Metro Wayfinding Totems welcoming West & North-West esplanade visitors!
    for tot_u, tot_v, tot_yaw_off in ((-18.8, 14.8, 0.0), (-18.8, -14.8, 0.0)):
        tx_t, ty_t, _ = _to_world((cx, cy), ux, uy, vx, vy, tot_u, tot_v, 0.0)
        tyaw = yaw + tot_yaw_off
        _add_box_prim(bm_st, (tx_t, ty_t, zf + 0.16), (0.38, 0.96, 0.32), yaw=tyaw, mat_index=m_gran_d)
        _add_box_prim(bm_st, (tx_t, ty_t, zf + 1.48), (0.16, 0.78, 2.34), yaw=tyaw, mat_index=m_logo_b)
        _add_box_prim(bm_st, (tx_t, ty_t, zf + 2.66), (0.22, 0.90, 0.10), yaw=tyaw, mat_index=m_steel)
        # Emerald Line-3 strip + backlit white map faces on BOTH West & East sides
        for s_face in (-0.09, 0.09):
            fx_t = tx_t + s_face * math.cos(tyaw)
            fy_t = ty_t + s_face * math.sin(tyaw)
            _add_box_prim(bm_led, (fx_t, fy_t, zf + 1.38), (0.02, 0.64, 1.38), yaw=tyaw, mat_index=m_white)
            _add_box_prim(bm_led, (fx_t, fy_t, zf + 2.22), (0.024, 0.64, 0.20), yaw=tyaw, mat_index=m_sign_bg)

    # 8h) Landscaped Coastal Grass Borders w/ Granite Curbs, Multi-Leaf Shrubs & 8 Branching Nordic Silver Birches!
    for side_g in (-1.0, 1.0):
        gv_c = side_g * 25.5
        gx_l, gy_l, _ = _to_world((cx, cy), ux, uy, vx, vy, -12.0, gv_c, 0.0)
        # Raised granite curb frame + coastal grass lawn strip
        _add_box_prim(bm_st, (gx_l, gy_l, zf + 0.12), (38.0, 5.8, 0.24), yaw=yaw, mat_index=m_gran_l)
        _add_box_prim(bm_st, (gx_l, gy_l, zf + 0.18), (37.2, 5.0, 0.18), yaw=yaw, mat_index=m_grass)
        # 4 Branching Nordic Silver Birch trees (`nordic_birch_bark` + layered leaf sprays) + 5 multi-leaf shrubs per flank!
        for ti_g, tu_g in enumerate((-27.0, -17.5, -7.5, 2.5)):
            tr_x, tr_y, _ = _to_world((cx, cy), ux, uy, vx, vy, tu_g, gv_c + side_g * 0.4, 0.0)
            _add_botanical_nordic_tree(
                bm_st,
                (tr_x, tr_y, zf + 0.25),
                height=5.6 + 0.75 * ((ti_g + int(side_g > 0)) % 3),
                mat_bark=m_bark,
                mat_foliage=m_fol,
                seed=ti_g * 2.17 + (3.4 if side_g > 0 else 0.8),
            )
        for si_g, su_g in enumerate((-29.5, -22.2, -12.5, -2.5, 5.5)):
            sh_x, sh_y, _ = _to_world((cx, cy), ux, uy, vx, vy, su_g, gv_c - side_g * 1.1, 0.0)
            _add_botanical_shrub(
                bm_st,
                (sh_x, sh_y, zf + 0.25),
                radius=0.82 + 0.14 * (si_g % 2),
                height=0.95 + 0.18 * (si_g % 3),
                mat_bark=m_bark,
                mat_foliage=m_fol,
                seed=si_g * 1.91 + (5.2 if side_g > 0 else 1.1),
            )


def _add_curved_tube(bm, pts, radius: float = 0.017, segments: int = 8, mat_index: int = 0, smooth: bool = True):
    """Sweeps a smooth parallel-transported circular tube along a 3D polyline `pts` (zero twists/kinks)."""
    if len(pts) < 2:
        return
    vecs = [Vector(p) for p in pts]
    tangents = []
    for i in range(len(vecs)):
        if i == 0:
            t = vecs[1] - vecs[0]
        elif i == len(vecs) - 1:
            t = vecs[-1] - vecs[-2]
        else:
            t = vecs[i + 1] - vecs[i - 1]
        if t.length < 1e-6:
            t = Vector((0.0, 0.0, 1.0))
        else:
            t.normalize()
        tangents.append(t)

    # Initial orthonormal frame perpendicular to tangents[0]
    t0 = tangents[0]
    ref = Vector((1.0, 0.0, 0.0)) if abs(t0.x) < 0.85 else Vector((0.0, 1.0, 0.0))
    u = t0.cross(ref).normalized()
    v = t0.cross(u).normalized()

    rings = []
    for i, p in enumerate(vecs):
        ti = tangents[i]
        if i > 0:
            # Parallel transport previous normal u onto plane perpendicular to ti
            u_proj = u - ti * u.dot(ti)
            if u_proj.length > 1e-5:
                u = u_proj.normalized()
            v = ti.cross(u).normalized()
        ring = []
        for k in range(segments):
            a = 2.0 * math.pi * k / segments
            offset = u * (radius * math.cos(a)) + v * (radius * math.sin(a))
            ring.append(bm.verts.new(p + offset))
        rings.append(ring)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(segments):
            kn = (k + 1) % segments
            try:
                f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
                f.material_index = mat_index
                f.smooth = smooth
            except ValueError:
                pass
    for cap in (tuple(reversed(rings[0])), tuple(rings[-1])):
        try:
            f = bm.faces.new(cap)
            f.material_index = mat_index
        except ValueError:
            pass


def _add_neva_ergonomic_bench(bm, sgn_x: float, y_center: float, n_seats: int, mat_cream: int, mat_seat: int, mat_graph: int, mat_steel: int):
    """
    Builds a 1-to-1 `81-556.2 «НеВа»` ergonomic contoured bench (`bp_04b`):
    - Recessed dark-graphite under-seat heater plinth w/ stainless louver grille
    - `n_seats` individual contoured bucket shells (warm-cream molded FRP outer ribs +
      curved waterfall-front royal-blue/turquoise moquette upholstery, `smooth=True`!)
    """
    seat_pitch = 0.405
    seat_w = 0.388
    tot_len = n_seats * seat_pitch

    # Recessed under-seat dark toe-kick & heater box (`Z = 1.04..1.35`)
    _add_box_prim(bm, (sgn_x * 1.03, y_center, 1.195), (0.36, tot_len - 0.04, 0.31), yaw=0.0, mat_index=mat_graph)
    # Brushed-stainless under-seat heater louver slats along aisle face
    for hz in (1.11, 1.17, 1.23, 1.29):
        _add_box_prim(bm, (sgn_x * 0.845, y_center, hz), (0.015, tot_len - 0.14, 0.022), yaw=0.0, mat_index=mat_steel)

    # 8-point ergonomic L-curve center profile in (dist_from_center_X, Z) from front knee-roll -> bucket -> lumbar -> top headrest
    # Plush front surface profile (facing aisle)
    cush_prof = [
        (0.755, 1.385),  # under front waterfall knee roll
        (0.745, 1.445),  # front waterfall lip
        (0.840, 1.468),  # front thigh support
        (0.975, 1.448),  # ergonomic bucket dip
        (1.075, 1.485),  # lower lumbar curve
        (1.118, 1.620),  # mid lumbar bolster
        (1.158, 1.825),  # upper shoulder backrest (11° recline)
        (1.195, 2.025),  # top headrest crown
        (1.225, 2.015),  # rear top lip
        (1.165, 1.425),  # rear lower shell corner
        (0.800, 1.365),  # bottom shell base
    ]
    n_p = len(cush_prof)
    hw = seat_w * 0.5
    # 4 longitudinal slice offsets with subtle side-bolster sculpting (+11mm raised outer cheeks)
    y_slices = [
        (-hw, 0.011, 0.010),
        (-hw * 0.56, 0.0, 0.0),
        (+hw * 0.56, 0.0, 0.0),
        (+hw, 0.011, 0.010),
    ]

    for k in range(n_seats):
        yk = y_center + (k - 0.5 * (n_seats - 1)) * seat_pitch
        rings = []
        for dy, b_x, b_z in y_slices:
            ring = []
            for pi, (px_d, pz) in enumerate(cush_prof):
                # Subtle side bolster curvature on seating & backrest faces (indices 1..7)
                bx = b_x if (1 <= pi <= 7) else 0.0
                bz = b_z if (1 <= pi <= 5) else 0.0
                ring.append(bm.verts.new((sgn_x * (px_d - bx), yk + dy, pz + bz)))
            rings.append(ring)

        for si in range(len(rings) - 1):
            r0, r1 = rings[si], rings[si + 1]
            for pi in range(n_p):
                pn = (pi + 1) % n_p
                try:
                    q = (r0[pi], r0[pn], r1[pn], r1[pi]) if sgn_x > 0 else (r0[pn], r0[pi], r1[pi], r1[pn])
                    f = bm.faces.new(q)
                    # Seating & backrest surfaces (indices 0..7) = vivid blue/turquoise moquette; back/bottom shell = warm cream FRP!
                    f.material_index = mat_seat if (pi <= 7) else mat_cream
                    f.smooth = True
                except ValueError:
                    pass
        # Molded warm-cream FRP side cheek caps + subtle visible warm-cream seat divider trim (`bp_04b`!)
        for cap_r, rev in ((rings[0], sgn_x > 0), (rings[-1], sgn_x < 0)):
            try:
                f = bm.faces.new(tuple(reversed(cap_r)) if rev else tuple(cap_r))
                f.material_index = mat_cream
            except ValueError:
                pass
        # Thin sculpted warm-cream outer FRP shell rib along seat seam (gives `bp_04b`'s signature cream contour between blue seats!)
        if k < n_seats - 1:
            y_seam = yk + 0.5 * seat_pitch
            seam_pts = [
                (sgn_x * 0.755, y_seam, 1.435),
                (sgn_x * 0.965, y_seam, 1.448),
                (sgn_x * 1.090, y_seam, 1.505),
                (sgn_x * 1.155, y_seam, 1.760),
                (sgn_x * 1.195, y_seam, 2.005),
            ]
            _add_curved_tube(bm, seam_pts, radius=0.011, segments=6, mat_index=mat_cream, smooth=True)


def _add_neva_lyre_pole(bm, x_c: float, y_c: float, z_floor: float, z_ceil: float, mat_steel: int):
    """Builds «НеВа»'s signature split-oval ("lyre/petal") brushed-stainless central grab pole (`bp_04b`)."""
    # Conical brushed-stainless floor socket & ceiling mounting flange
    _add_disc_prism(bm, x_c, y_c, 0.050, 0.022, z_floor, z_floor + 0.085, segments=14, mat_side=mat_steel, mat_top=mat_steel, smooth=True)
    _add_disc_prism(bm, x_c, y_c, 0.022, 0.048, z_ceil - 0.065, z_ceil, segments=14, mat_side=mat_steel, mat_top=mat_steel, smooth=True)
    # Lower & upper vertical single stems
    z_split_lo = z_floor + 0.34
    z_split_hi = z_ceil - 0.42
    _add_strut(bm, (x_c, y_c, z_floor + 0.07), (x_c, y_c, z_split_lo + 0.02), radius=0.0185, segments=10, mat_index=mat_steel, smooth=True)
    _add_strut(bm, (x_c, y_c, z_split_hi - 0.02), (x_c, y_c, z_ceil - 0.05), radius=0.0185, segments=10, mat_index=mat_steel, smooth=True)
    # Twin gracefully bowed elliptical stainless petals opening left-right (`±X`, `±0.145m` max span!)
    n_arc = 14
    for sgn_b in (-1.0, 1.0):
        pts = []
        for i in range(n_arc + 1):
            t = i / n_arc
            zt = z_split_lo + t * (z_split_hi - z_split_lo)
            xt = x_c + sgn_b * 0.148 * (math.sin(math.pi * t) ** 0.80)
            pts.append((xt, y_c, zt))
        _add_curved_tube(bm, pts, radius=0.017, segments=10, mat_index=mat_steel, smooth=True)


def _add_neva_hvac_grille(bm, y_c: float, z_ceil: float, mat_metal: int, mat_dark: int):
    """Builds a recessed 3D multi-louver square ceiling HVAC ventilation diffuser (`bp_04b` top center)."""
    # Dark interior plenum recess
    _add_box_prim(bm, (0.0, y_c, z_ceil + 0.015), (0.64, 0.64, 0.045), yaw=0.0, mat_index=mat_dark)
    # 3 Nested stepped concentric square brushed-aluminum diffuser louver rings
    for sz, dz in ((0.68, -0.012), (0.50, -0.020), (0.32, -0.028)):
        bar = 0.036
        h_s = sz * 0.5
        _add_box_prim(bm, (0.0, y_c - h_s + bar * 0.5, z_ceil + dz), (sz, bar, 0.022), yaw=0.0, mat_index=mat_metal)
        _add_box_prim(bm, (0.0, y_c + h_s - bar * 0.5, z_ceil + dz), (sz, bar, 0.022), yaw=0.0, mat_index=mat_metal)
        _add_box_prim(bm, (-h_s + bar * 0.5, y_c, z_ceil + dz), (bar, sz - 2.0 * bar, 0.022), yaw=0.0, mat_index=mat_metal)
        _add_box_prim(bm, (h_s - bar * 0.5, y_c, z_ceil + dz), (bar, sz - 2.0 * bar, 0.022), yaw=0.0, mat_index=mat_metal)
    # Center square diffuser core cap
    _add_box_prim(bm, (0.0, y_c, z_ceil - 0.032), (0.16, 0.16, 0.018), yaw=0.0, mat_index=mat_metal)


def _add_neva_driver_cab_interior(bm, ny_dir: float, y_nb: float, y_nt: float, y_cab_back: float, mat_idx: dict, font_obj=None, dest_label: str = "БЕГОВАЯ"):
    """
    Constructs the 1-to-1 photo-calibrated `81-556.2 «НеВа»` Driver Cab Cockpit (`bp_04c`, `bp_04c2`, `mref_06`):
    - Sculpted wrap-around dark-slate FRP cockpit console w/ continuous curved front tubular grab-rail bumper
    - Angled upper instrument binnacle: left diagnostic MFD, center-left recessed bay w/ timetable card,
      vertical 2×6 glowing jewel LED speed/status column (`80/70/60/40/0/НЧ`), right-center main driving MFD,
      far-right backlit dual-needle pneumatic pressure manometer (`0–12 kgf/cm²`) + rotary selectors
    - RIGHT-SIDE black ergonomic T-handle `Lekov` Master Controller (`+Х/Х/0/Т/+Т/Э`) in detent gate!
    - Center-left rotary toggles, colored push-buttons, black gooseneck PA mic, left A-pillar rear-view CCTV LCD
      + cab radio box below, lower-right `Сармат` keypad + red fire extinguisher + floor vigilance pedal
    - Contoured pneumatic driver seat w/ armrests & headrest, overhead drop-down sun-visor, rear cab bulkhead
      door w/ glass window & electrical breaker cabinet!
    """
    m_graph = mat_idx["graphite"]
    m_black = mat_idx["black_band"]
    m_steel = mat_idx["steel"]
    m_chrome = mat_idx["chrome"]
    m_glass = mat_idx["glass"]
    m_seat = mat_idx["seat_blue"]
    m_white = mat_idx["white"]
    m_wall_c = mat_idx["wall_cream"]
    m_floor_d = mat_idx["floor_door"]
    m_mfd = mat_idx["cab_mfd"]
    m_speedo = mat_idx.get("cab_speedo", m_mfd)
    m_dest = mat_idx["dest_led"]
    m_orange = mat_idx["door_orange"]
    m_tail = mat_idx["taillight"]
    m_fire = mat_idx["fire_red"]
    m_logo_b = mat_idx["logo_blue"]
    m_salon = mat_idx["diffuser_led"]

    # Local horizontal axis: `x_r = +ny_dir` is DRIVER'S RIGHT when looking forward along `ny_dir`!
    xr = ny_dir

    # 1. Cab Floor Pad, Cream Side Liners & Rear Cab Bulkhead Door w/ Window & Breaker Panel (`y_cab_back`)
    cab_len = abs(y_nt - y_cab_back)
    y_cab_mid = 0.5 * (y_cab_back + y_nt)
    _add_box_prim(bm, (0.0, y_cab_mid - ny_dir * 0.12, 1.045), (2.36, cab_len - 0.15, 0.02), yaw=0.0, mat_index=m_floor_d)
    # Rear cab bulkhead wall w/ central glass-windowed cab door & side circuit-breaker cabinet
    for sgn_x in (-1.0, 1.0):
        _add_box_prim(bm, (sgn_x * 0.82, y_cab_back, 2.08), (0.72, 0.08, 2.06), yaw=0.0, mat_index=m_wall_c)
    _add_box_prim(bm, (0.0, y_cab_back, 1.48), (0.92, 0.07, 0.88), yaw=0.0, mat_index=m_wall_c)
    _add_box_prim(bm, (0.0, y_cab_back, 2.94), (0.92, 0.07, 0.36), yaw=0.0, mat_index=m_wall_c)
    _add_box_prim(bm, (0.0, y_cab_back, 2.34), (0.58, 0.02, 0.82), yaw=0.0, mat_index=m_glass)
    # Circuit breaker / relay cabinet panel on right rear bulkhead
    _add_box_prim(bm, (xr * 0.78, y_cab_back + ny_dir * 0.05, 2.18), (0.52, 0.06, 1.15), yaw=0.0, mat_index=m_graph)
    # Warm cab ceiling recessed light panel + overhead tinted sun-visor above windshield
    _add_box_prim(bm, (0.0, y_nb - ny_dir * 0.15, 3.14), (1.10, 0.42, 0.035), yaw=0.0, mat_index=m_salon)
    _add_box_prim(bm, (0.0, y_nt - ny_dir * 0.54, 2.86), (1.65, 0.025, 0.24), yaw=0.0, mat_index=m_glass)

    # 2. Wrap-Around Sculpted Dark-Slate FRP Cockpit Console Desk (`bp_04c`, `bp_04c2`!)
    y_deck_f = y_nt - ny_dir * 0.22     # Front edge under windshield
    y_deck_b = y_nt - ny_dir * 0.92     # Rear edge facing driver
    y_deck_c = 0.5 * (y_deck_f + y_deck_b)
    # Continuous full-width lower front firewall bulkhead sealing under windshield cowl (ZERO light/track leaks behind MFDs!)
    _add_box_prim(bm, (0.0, y_deck_f + ny_dir * 0.04, 1.50), (2.26, 0.14, 0.96), yaw=0.0, mat_index=m_graph)
    # Main console lower pedestal wings (leaving open central knee well for driver legs + vigilance pedal!)
    for sgn_x in (-1.0, 1.0):
        _add_box_prim(bm, (sgn_x * 0.78, y_deck_c, 1.32), (0.64, 0.68, 0.56), yaw=0.0, mat_index=m_graph)
    # Main sculpted wrap-around switch deck (`Z = 1.56..1.66`)
    _add_box_prim(bm, (0.0, y_deck_c, 1.61), (2.14, 0.72, 0.11), yaw=0.0, mat_index=m_graph)
    # Solid continuous dark-charcoal upper instrument binnacle shroud (`Z = 1.64..2.00`, zero gaps between bays!)
    y_binn = y_nt - ny_dir * 0.34
    _add_box_prim(bm, (0.0, y_binn + ny_dir * 0.04, 1.82), (2.10, 0.28, 0.36), yaw=0.0, mat_index=m_black)
    # Left & right inward-angled cockpit binnacle wings (`±22°`)
    for sgn_w in (-1.0, 1.0):
        wing_yaw = -sgn_w * ny_dir * math.radians(22.0)
        _add_box_prim(bm, (sgn_w * xr * 0.74, y_binn - ny_dir * 0.09, 1.82), (0.54, 0.24, 0.34), yaw=wing_yaw, mat_index=m_black)
    # Top binnacle cowl lip hood shading monitors from windshield glare
    _add_box_prim(bm, (0.0, y_binn - ny_dir * 0.04, 2.00), (2.12, 0.34, 0.045), yaw=0.0, mat_index=m_graph)

    # Continuous Curved Tubular Grab-Rail Bumper arching along front lip of switch deck (`bp_04c`!)
    rail_pts = [
        (-xr * 0.98, y_deck_b - ny_dir * 0.04, 1.66),
        (-xr * 0.65, y_deck_b - ny_dir * 0.08, 1.67),
        (-xr * 0.28, y_deck_b - ny_dir * 0.06, 1.71),
        (0.0,        y_deck_b - ny_dir * 0.05, 1.72),
        (xr * 0.28,  y_deck_b - ny_dir * 0.06, 1.71),
        (xr * 0.65,  y_deck_b - ny_dir * 0.08, 1.67),
        (xr * 0.98,  y_deck_b - ny_dir * 0.04, 1.66),
    ]
    _add_curved_tube(bm, rail_pts, radius=0.018, segments=8, mat_index=m_graph, smooth=True)

    # 3. Upper Binnacle Instruments (EXACT `bp_04c` / `bp_04c2` layout left -> right!):
    y_scr = y_binn - ny_dir * 0.135
    # A) Left angled wing: Diagnostic Consist/Door MFD #1 (`m_cab_mfd`)
    _add_box_prim(bm, (-xr * 0.73, y_scr - ny_dir * 0.09, 1.82), (0.36, 0.025, 0.25), yaw=ny_dir * math.radians(22.0), mat_index=m_mfd)
    # B) Center-left recessed bay w/ crisp backlit ALS-ARS digital speedometer/signal display (`neva_cab_speedo`, Sprint 41)
    # 0.16m x 0.196m screen matched to Mat_Neva_Cab_Speedo's 0.16m x 0.20m cadence & framed by a slim dark anodized bezel!
    _add_box_prim(bm, (-xr * 0.27, y_scr, 1.82), (0.34, 0.02, 0.24), yaw=0.0, mat_index=m_black)
    _add_box_prim(bm, (-xr * 0.27, y_scr - ny_dir * 0.013, 1.82), (0.16, 0.008, 0.196), yaw=0.0, mat_index=m_speedo)
    _add_box_prim(bm, (-xr * 0.27, y_scr - ny_dir * 0.016, 1.923), (0.180, 0.012, 0.010), yaw=0.0, mat_index=m_graph)
    _add_box_prim(bm, (-xr * 0.27, y_scr - ny_dir * 0.016, 1.717), (0.180, 0.012, 0.010), yaw=0.0, mat_index=m_graph)
    _add_box_prim(bm, (-xr * 0.27 - xr * 0.085, y_scr - ny_dir * 0.016, 1.82), (0.010, 0.012, 0.216), yaw=0.0, mat_index=m_graph)
    _add_box_prim(bm, (-xr * 0.27 + xr * 0.085, y_scr - ny_dir * 0.016, 1.82), (0.010, 0.012, 0.216), yaw=0.0, mat_index=m_graph)
    # C) Vertical 2×6 Glowing Jewel LED Indicator Column (`80/70/60/40/0/НЧ` + `ДВЕРИ/АВТОСТОП`, `bp_04c`!)
    _add_box_prim(bm, (-xr * 0.02, y_scr, 1.82), (0.12, 0.025, 0.28), yaw=0.0, mat_index=m_graph)
    jewel_colors = (m_dest, m_dest, m_dest, m_orange, m_tail, m_tail)
    for ji, jm in enumerate(jewel_colors):
        zj = 1.92 - ji * 0.040
        _add_box_prim(bm, (-xr * 0.045, y_scr - ny_dir * 0.016, zj), (0.020, 0.014, 0.020), yaw=0.0, mat_index=jm)
        _add_box_prim(bm, (+xr * 0.015, y_scr - ny_dir * 0.016, zj), (0.020, 0.014, 0.020), yaw=0.0, mat_index=(m_dest if ji in (1, 5) else m_tail))
    # D) Right-center PRIMARY Driving Speedometer MFD #2 (`m_cab_mfd`, `bp_04c2`!)
    _add_box_prim(bm, (+xr * 0.30, y_scr, 1.82), (0.40, 0.025, 0.26), yaw=0.0, mat_index=m_mfd)
    # E) Far-right angled wing: Round Backlit Dual-Needle Pneumatic Pressure Manometer (`0–12 kgf/cm²`) + Rotary Selectors (`bp_04c`!)
    p_man_c = Vector((+xr * 0.74, y_scr - ny_dir * 0.08, 1.88))
    _add_strut(bm, p_man_c + Vector((0.0, ny_dir * 0.02, 0.0)), p_man_c - Vector((0.0, ny_dir * 0.02, 0.0)), radius=0.062, segments=16, mat_index=m_chrome, smooth=True)
    _add_strut(bm, p_man_c + Vector((0.0, ny_dir * 0.01, 0.0)), p_man_c - Vector((0.0, ny_dir * 0.024, 0.0)), radius=0.050, segments=16, mat_index=m_salon, smooth=True)
    # Red indicator needle on manometer + twin rotary selectors (`РЕВЕРС`, `КОМПРЕССОРЫ`) below
    _add_box_prim(bm, (p_man_c.x, p_man_c.y - ny_dir * 0.028, p_man_c.z + 0.01), (0.042, 0.008, 0.008), yaw=0.0, mat_index=m_fire)
    for rx_s in (0.66, 0.82):
        _add_box_prim(bm, (+xr * rx_s, y_scr - ny_dir * 0.11, 1.74), (0.045, 0.04, 0.022), yaw=0.0, mat_index=m_black)

    # 4. Flat Switch Deck Controls: RIGHT-SIDE T-Handle `Lekov` Master Controller + Switches + PA Mic (`bp_04c`!)
    # RIGHT-SIDE Master Controller (`контроллер` at `X = +0.44 * xr`, `bp_04c` KEY detail!)
    y_ctrl = y_deck_c - ny_dir * 0.06
    _add_box_prim(bm, (+xr * 0.44, y_ctrl, 1.675), (0.28, 0.18, 0.032), yaw=0.0, mat_index=m_black)
    # Subtle illuminated white detent gate slot
    _add_box_prim(bm, (+xr * 0.44, y_ctrl, 1.693), (0.022, 0.14, 0.006), yaw=0.0, mat_index=m_white)
    # Master Controller vertical lever shaft + sculpted ergonomic horizontal T-handle grip!
    _add_strut(bm, (+xr * 0.44, y_ctrl + ny_dir * 0.02, 1.69), (+xr * 0.44, y_ctrl + ny_dir * 0.05, 1.82), radius=0.016, segments=8, mat_index=m_black, smooth=True)
    _add_strut(bm, (+xr * 0.35, y_ctrl + ny_dir * 0.05, 1.83), (+xr * 0.53, y_ctrl + ny_dir * 0.05, 1.83), radius=0.026, segments=10, mat_index=m_black, smooth=True)

    # Center-left black rotary toggle switches (`ПС-НВ`, `АРС`, `СТЕКЛООЧИСТИТЕЛЬ`, `ДВЕРИ`) & colored push-buttons
    for sx_t in (-0.34, -0.22, -0.08, 0.05, 0.16):
        _add_disc_prism(bm, xr * sx_t, y_ctrl + ny_dir * 0.06, 0.024, 0.020, 1.665, 1.685, segments=10, mat_side=m_black, mat_top=m_black)
        _add_box_prim(bm, (xr * sx_t, y_ctrl + ny_dir * 0.06, 1.705), (0.016, 0.044, 0.040), yaw=0.0, mat_index=m_black)
    for bx_p, b_mat in ((-0.68, m_orange), (-0.58, m_white), (-0.72, m_fire), (-0.60, m_logo_b), (0.10, m_white), (0.20, m_dest)):
        _add_disc_prism(bm, xr * bx_p, y_ctrl - ny_dir * 0.08, 0.022, 0.020, 1.665, 1.682, segments=10, mat_side=m_steel, mat_top=b_mat)
    # Curved black gooseneck PA microphone rising between left & center screens (`bp_04c`!)
    mic_pts = [
        (-xr * 0.46, y_ctrl + ny_dir * 0.10, 1.67),
        (-xr * 0.48, y_ctrl + ny_dir * 0.08, 1.84),
        (-xr * 0.56, y_ctrl + ny_dir * 0.02, 2.02),
        (-xr * 0.64, y_ctrl - ny_dir * 0.05, 2.12),
    ]
    _add_curved_tube(bm, mic_pts, radius=0.010, segments=6, mat_index=m_black, smooth=True)

    # 5. Left A-Pillar Rear-View CCTV LCD Monitor + Cab Radio Box (`bp_04c2` left — cleanly above left MFD, zero overlap!)
    _add_box_prim(bm, (-xr * 0.92, y_nt - ny_dir * 0.52, 2.26), (0.28, 0.06, 0.22), yaw=ny_dir * math.radians(38.0), mat_index=m_black)
    _add_box_prim(bm, (-xr * 0.90, y_nt - ny_dir * 0.55, 2.26), (0.22, 0.02, 0.16), yaw=ny_dir * math.radians(38.0), mat_index=m_mfd)
    # Cab radio transceiver box tucked neatly directly below A-pillar CCTV monitor (well clear of left MFD!)
    _add_box_prim(bm, (-xr * 0.96, y_nt - ny_dir * 0.66, 2.04), (0.20, 0.14, 0.12), yaw=ny_dir * math.radians(36.0), mat_index=m_black)
    _add_box_prim(bm, (-xr * 0.93, y_nt - ny_dir * 0.72, 2.05), (0.09, 0.015, 0.040), yaw=ny_dir * math.radians(36.0), mat_index=m_salon)

    # 6. Lower Cab Details: `Сармат` Keypad, Glossy Red Fire Extinguisher & Floor Vigilance Pedal (`bp_04c`!)
    _add_box_prim(bm, (+xr * 0.68, y_deck_b + ny_dir * 0.08, 1.32), (0.34, 0.08, 0.36), yaw=0.0, mat_index=m_black)
    # Red fire extinguisher tucked beside right pedestal
    _add_disc_prism(bm, +xr * 0.96, y_deck_b + ny_dir * 0.06, 0.065, 0.065, 1.06, 1.48, segments=12, mat_side=m_fire, mat_top=m_black, smooth=True)
    # Brushed-aluminum floor vigilance pedal (`педаль бдительности`) in knee well
    _add_box_prim(bm, (-xr * 0.16, y_deck_b + ny_dir * 0.24, 1.12), (0.09, 0.16, 0.03), yaw=0.0, mat_index=m_steel)

    # 7. Contoured Pneumatic Driver Armchair (`y = y_nb - 0.18`, positioned behind desk w/ armrests & headrest)
    y_drv = y_nb - ny_dir * 0.18
    # Pneumatic pedestal column & base plate
    _add_disc_prism(bm, 0.0, y_drv, 0.16, 0.10, 1.05, 1.14, segments=12, mat_side=m_graph, mat_top=m_graph, smooth=True)
    _add_disc_prism(bm, 0.0, y_drv, 0.065, 0.055, 1.14, 1.44, segments=12, mat_side=m_black, mat_top=m_black, smooth=True)
    # Contoured driver seat pan, ergonomic high backrest, headrest & twin padded armrests
    _add_box_prim(bm, (0.0, y_drv + ny_dir * 0.06, 1.48), (0.50, 0.48, 0.11), yaw=0.0, mat_index=m_seat)
    _add_box_prim(bm, (0.0, y_drv - ny_dir * 0.18, 1.84), (0.48, 0.11, 0.66), yaw=0.0, mat_index=m_seat)
    _add_box_prim(bm, (0.0, y_drv - ny_dir * 0.20, 2.24), (0.30, 0.09, 0.18), yaw=0.0, mat_index=m_black)
    for sgn_a in (-1.0, 1.0):
        _add_box_prim(bm, (sgn_a * 0.29, y_drv + ny_dir * 0.04, 1.72), (0.07, 0.34, 0.06), yaw=0.0, mat_index=m_black)

    # 8. Exterior-Visible Glowing Green `"316"` Route Number & Upper `"БЕГОВАЯ"`/`"ЗЕНИТ"` Matrix Display (`mref_06`)
    rn_x = 0.44 * ny_dir
    _add_box_prim(bm, (rn_x, y_nt - ny_dir * 0.22, 2.02), (0.42, 0.12, 0.26), yaw=0.0, mat_index=m_black)
    if font_obj is not None:
        _add_3d_text_to_bm(bm, "316", (rn_x, y_nt - ny_dir * 0.15, 2.02), (ny_dir, 0.0, 0.0), (0.0, 0.0, 1.0), font_size=0.18, extrude=0.008, mat_index=m_dest, font_obj=font_obj)
    else:
        _add_box_prim(bm, (rn_x, y_nt - ny_dir * 0.15, 2.02), (0.32, 0.02, 0.18), yaw=0.0, mat_index=m_dest)
    _add_box_prim(bm, (0.0, y_nt - ny_dir * 0.46, 2.84), (1.52, 0.12, 0.26), yaw=0.0, mat_index=m_black)
    if font_obj is not None:
        _add_3d_text_to_bm(bm, dest_label, (0.0, y_nt - ny_dir * 0.39, 2.84), (ny_dir, 0.0, 0.0), (0.0, 0.0, 1.0), font_size=0.17, extrude=0.006, mat_index=m_dest, font_obj=font_obj, space_character=1.08)
    else:
        _add_box_prim(bm, (0.0, y_nt - ny_dir * 0.39, 2.84), (1.30, 0.03, 0.18), yaw=0.0, mat_index=m_dest)


def _build_neva_6car_train_mesh(mesh_name: str, materials: list, mat_idx: dict, font_obj=None, dest_label: str = "БЕГОВАЯ"):
    """
    Sprint 29 1-to-1 Photo-Grade 6-Car Line 3 «НеВа» (81-556.2) Emerald-Green Metro Train
    (`mref_06`, `bp_04`, `bp_04b`, `bp_04c`, `bp_04c2`, `bp_04d`):
    - TRUE HOLLOW SHELL WITH REAL OPEN WINDOW & DOOR APERTURES (ZERO solid wall behind glass!)
    - 1-to-1 PHOTO-GRADE PASSENGER SALON (`bp_04b`, `bp_04d`):
      * 6 individual sculpted ergonomic bucket seats/bay (molded warm-cream FRP shells + royal-blue/turquoise moquette)
      * Iconic split-oval ("lyre") brushed-stainless central grab poles at every doorway + curved overhead handrails & grab straps
      * Transparent bronze-tinted door windscreens clamped in champagne-brass bars w/ stainless clamp bosses
      * Emerald-green interior sliding door leaves w/ black center gaskets, safety-orange floor edge strips on dark-graphite door pads,
        matte light-grey anti-slip aisle linoleum (ZERO mirror glare!)
      * Over-door Line-3 red-LED route displays + yellow/red `ДВР` switch, passenger-driver intercom boxes, framed safety plaques
      * Vaulted brushed-aluminum center ceiling flanked by warm-cream coves, twin frosted 4000K diffuser LED strips,
        4 recessed multi-louver 3D square HVAC grilles, & 2 suspended double-sided electronic station ticker boxes!
    - 1-to-1 PHOTO-GRADE `81-556.2` DRIVER CAB (`bp_04c`, `bp_04c2`):
      * Sculpted wrap-around dark-slate cockpit desk w/ curved front grab rail, left diagnostic MFD, 2×6 jewel LED column,
        main driving speedometer MFD, backlit pneumatic manometer, RIGHT-SIDE T-handle `Lekov` master controller,
        switches, gooseneck PA mic, A-pillar CCTV monitor + radio, fire extinguisher & pneumatic driver chair!
    """
    bm = bmesh.new()
    m_green = mat_idx["green"]
    m_white = mat_idx["white"]
    m_graph = mat_idx["graphite"]
    m_steel = mat_idx["steel"]
    m_glass = mat_idx["glass"]
    m_head = mat_idx["headlight"]
    m_tail = mat_idx["taillight"]
    m_salon = mat_idx["salon"]
    m_dest = mat_idx["dest_led"]
    m_seat = mat_idx["seat_blue"]
    m_black = mat_idx.get("black_band", m_graph)
    m_logo_b = mat_idx.get("logo_blue", m_seat)
    m_chrome = mat_idx.get("chrome", m_steel)
    m_mull = mat_idx.get("mullion", m_graph)
    # Sprint 29 Interior Materials
    m_floor_g = mat_idx.get("floor_grey", m_graph)
    m_floor_d = mat_idx.get("floor_door", m_graph)
    m_wall_c = mat_idx.get("wall_cream", m_white)
    m_ceil_m = mat_idx.get("ceil_metal", m_steel)
    m_wind = mat_idx.get("windscreen", m_glass)
    m_diff_l = mat_idx.get("diffuser_led", m_salon)
    m_orange = mat_idx.get("door_orange", m_tail)
    m_info = mat_idx.get("info_disp", m_black)
    m_brass = mat_idx.get("brass_trim", m_steel)
    m_lmap = mat_idx.get("line_map", m_white)
    m_fire = mat_idx.get("fire_red", m_tail)

    car_len = 19.21  # bp_04: intermediate 19210mm, head 19850mm
    gap = 0.34
    pitch = car_len + gap
    n_cars = 6
    y_start = -0.5 * (n_cars - 1) * pitch

    for ci in range(n_cars):
        yc = y_start + ci * pitch
        is_front = (ci == n_cars - 1)
        is_rear = (ci == 0)
        head_ext = 0.32 if (is_front or is_rear) else 0.0
        nose_cut = 1.05 if (is_front or is_rear) else 0.0
        body_len = car_len + head_ext - nose_cut
        y_body = yc + (-0.5 * nose_cut if is_front else (0.5 * nose_cut if is_rear else 0.0))
        y_lo = y_body - 0.5 * body_len
        y_hi = y_body + 0.5 * body_len
        # Salon interior bounds stop cleanly at the cab bulkhead (`0.68m` back from nose joint!) on head/tail cars
        y_sal_lo = (y_lo + 0.68) if is_rear else y_lo
        y_sal_hi = (y_hi - 0.68) if is_front else y_hi
        sal_len = y_sal_hi - y_sal_lo
        y_sal_mid = 0.5 * (y_sal_lo + y_sal_hi)

        # 1. Underframe Bogie Skirt, Matte Two-Tone Metro Floor Deck & Vaulted Brushed-Metal Roof Shell (`bp_04b`!)
        _add_box_prim(bm, (0.0, y_body, 0.56), (2.54, body_len, 0.44), yaw=0.0, mat_index=m_graph)
        # Structural subfloor (`Z=0.78..1.03`) + matte anti-slip speckled light-grey linoleum floor (`Z=1.03..1.042`, ZERO mirror glare!)
        _add_box_prim(bm, (0.0, y_body, 0.905), (2.66, body_len, 0.25), yaw=0.0, mat_index=m_graph)
        _add_box_prim(bm, (0.0, y_sal_mid, 1.036), (2.46, sal_len, 0.012), yaw=0.0, mat_index=m_floor_g)

        # Smooth multi-segment vaulted roof shell (`Z=2.84..3.46`):
        # Exterior: emerald cantrail + anthracite crown; Interior (`bp_04b`!): warm-cream curved side coves + vaulted brushed-metal center ceiling!
        roof_prof = [
            (-1.35, 2.84), (-1.33, 3.04), (-1.22, 3.24), (-0.98, 3.39), (-0.52, 3.45),
            (0.52, 3.45), (0.98, 3.39), (1.22, 3.24), (1.33, 3.04), (1.35, 2.84),
            # Interior vaulted ceiling profile (indices 10..17):
            (1.22, 2.74), (1.06, 2.94), (0.64, 3.12), (0.48, 3.17),
            (-0.48, 3.17), (-0.64, 3.12), (-1.06, 2.94), (-1.22, 2.74),
        ]
        r_v0 = [bm.verts.new((rx, y_lo, rz)) for rx, rz in roof_prof]
        r_v1 = [bm.verts.new((rx, y_hi, rz)) for rx, rz in roof_prof]
        n_rp = len(roof_prof)
        for ri in range(n_rp):
            rn = (ri + 1) % n_rp
            try:
                f = bm.faces.new((r_v0[ri], r_v0[rn], r_v1[rn], r_v1[ri]))
                if ri in (0, 1, 7, 8):
                    f.material_index = m_green
                elif ri in (2, 3, 4, 5, 6):
                    f.material_index = m_graph
                elif ri == 13:
                    # Satin brushed-aluminum vaulted center ceiling panel (`X ∈ [-0.48, +0.48]`, `bp_04b`!)
                    f.material_index = m_ceil_m
                elif ri in (12, 14):
                    # Angled recessed linear diffuser cove backing
                    f.material_index = m_ceil_m
                else:
                    # Warm satin ivory-beige molded FRP upper side ceiling coves (`bp_04b`!)
                    f.material_index = m_wall_c
                f.smooth = (ri < 9) or (ri in (10, 11, 15, 16))
            except ValueError:
                pass
        # Twin roof HVAC equipment pods
        for hvac_y in (-4.8, 4.8):
            _add_box_prim(bm, (0.0, y_body + hvac_y, 3.55), (1.68, 3.2, 0.22), yaw=0.0, mat_index=m_graph)

        # Open-Gangway End Bulkheads at non-cab car ends w/ framed white safety/map plaques (`bp_04b` far end!)
        for end_y, skip_cab, in_dir in ((y_lo, is_rear, 1.0), (y_hi, is_front, -1.0)):
            if not skip_cab:
                for sgn_x in (-1.0, 1.0):
                    _add_box_prim(bm, (sgn_x * 0.88, end_y, 2.04), (0.76, 0.14, 1.98), yaw=0.0, mat_index=m_wall_c)
                    # Framed white metro map / passenger safety plaque on interior end wall (`bp_04b`)
                    _add_box_prim(bm, (sgn_x * 0.88, end_y + in_dir * 0.08, 2.12), (0.50, 0.02, 0.66), yaw=0.0, mat_index=m_steel)
                    _add_box_prim(bm, (sgn_x * 0.88, end_y + in_dir * 0.092, 2.12), (0.44, 0.015, 0.60), yaw=0.0, mat_index=m_lmap)
                _add_box_prim(bm, (0.0, end_y, 2.96), (2.48, 0.14, 0.38), yaw=0.0, mat_index=m_wall_c)
                # End-wall small oval gangway door window frame
                _add_box_prim(bm, (0.0, end_y, 2.14), (0.52, 0.025, 0.92), yaw=0.0, mat_index=m_glass)

        # 2. HOLLOW SIDE WALLS WITH REAL OPEN WINDOW & DOOR APERTURES (`mref_06`, `bp_04`, `bp_04b`!)
        apertures = [
            (-6.30, 0.67, True),
            (-4.20, 1.05, False),
            (-2.10, 0.67, True),
            (0.00, 1.05, False),
            (2.10, 0.67, True),
            (4.20, 1.05, False),
            (6.30, 0.67, True),
        ]
        if not is_rear and (y_body - 8.95 > y_lo + 0.15):
            apertures.insert(0, (-8.25, 0.72, False))
        if not is_front and (y_body + 8.95 < y_hi - 0.15):
            apertures.append((8.25, 0.72, False))

        pillar_spans = []
        cur_p = y_lo
        for ac, ah, _is_d in apertures:
            a0 = y_body + ac - ah
            a1 = y_body + ac + ah
            if a0 > cur_p + 0.04:
                pillar_spans.append((cur_p, a0))
            cur_p = max(cur_p, a1)
        if y_hi > cur_p + 0.04:
            pillar_spans.append((cur_p, y_hi))

        for sgn_x in (-1.0, 1.0):
            # A) Exterior lower emerald body wall + white speed stripes (`mref_06`, `bp_04`)
            _add_box_prim(bm, (sgn_x * 1.305, y_body, 1.15), (0.09, body_len, 0.72), yaw=0.0, mat_index=m_green)
            _add_box_prim(bm, (sgn_x * 1.352, y_body, 1.58), (0.025, body_len - 0.06, 0.16), yaw=0.0, mat_index=m_white)
            _add_box_prim(bm, (sgn_x * 1.352, y_body, 1.06), (0.022, body_len - 0.06, 0.10), yaw=0.0, mat_index=m_white)
            # Molded warm-cream FRP interior lower wall lining ONLY outside door apertures (so interior doors show emerald green!)
            for py0, py1 in pillar_spans:
                _add_box_prim(bm, (sgn_x * 1.225, 0.5 * (py0 + py1), 1.35), (0.05, py1 - py0 + 0.04, 0.62), yaw=0.0, mat_index=m_wall_c)
            for ac, ah, is_door in apertures:
                if not is_door:
                    _add_box_prim(bm, (sgn_x * 1.225, y_body + ac, 1.35), (0.05, 2.0 * ah + 0.06, 0.62), yaw=0.0, mat_index=m_wall_c)

            # B) Continuous Glossy Jet-Black Exterior Upper Header + Warm-Cream Interior Upper Fascia
            _add_box_prim(bm, (sgn_x * 1.305, y_body, 2.80), (0.10, body_len, 0.13), yaw=0.0, mat_index=m_black)
            _add_box_prim(bm, (sgn_x * 1.225, y_body, 2.74), (0.04, body_len - 0.08, 0.14), yaw=0.0, mat_index=m_wall_c)

            # C) Narrow Glossy Jet-Black Exterior Pillars + Warm-Cream Molded Interior Wall Pillars (`bp_04b`)
            for py0, py1 in pillar_spans:
                plen = py1 - py0
                pmid = 0.5 * (py0 + py1)
                _add_box_prim(bm, (sgn_x * 1.305, pmid, 2.20), (0.10, plen, 1.09), yaw=0.0, mat_index=m_black)
                _add_box_prim(bm, (sgn_x * 1.225, pmid, 2.20), (0.055, max(0.06, plen - 0.02), 1.12), yaw=0.0, mat_index=m_wall_c)

            # D) Open Window & Door Glazing + Authentic Interior Emerald Sliding Door Leaves (`bp_04b`, `bp_04d`!)
            for ac, ah, is_door in apertures:
                ay = y_body + ac
                aw = 2.0 * ah
                if is_door:
                    # Exterior black center seam & door indicator
                    _add_box_prim(bm, (sgn_x * 1.340, ay, 2.20), (0.04, 0.065, 1.08), yaw=0.0, mat_index=m_black)
                    _add_box_prim(bm, (sgn_x * 1.355, ay, 1.26), (0.02, 0.035, 0.88), yaw=0.0, mat_index=m_graph)
                    _add_box_prim(bm, (sgn_x * 1.358, ay, 2.82), (0.02, 0.24, 0.045), yaw=0.0, mat_index=m_dest)
                    # INTERIOR Emerald-Green Sliding Door Leaves (`bp_04b` left!) + thick black center rubber meeting gaskets
                    _add_box_prim(bm, (sgn_x * 1.265, ay, 1.88), (0.045, 0.075, 1.66), yaw=0.0, mat_index=m_black)  # center rubber gasket
                    for leaf_off in (-0.34, 0.34):
                        # Emerald-green lower interior door panel (`Z = 1.05..1.66`) + green perimeter stiles around open door window!
                        _add_box_prim(bm, (sgn_x * 1.265, ay + leaf_off, 1.355), (0.042, 0.61, 0.61), yaw=0.0, mat_index=m_green)
                        _add_box_prim(bm, (sgn_x * 1.265, ay + leaf_off, 2.66), (0.042, 0.61, 0.14), yaw=0.0, mat_index=m_green)
                        _add_box_prim(bm, (sgn_x * 1.265, ay + leaf_off + (0.28 if leaf_off > 0 else -0.28), 2.15), (0.042, 0.08, 0.98), yaw=0.0, mat_index=m_green)
                        # Dark molded inner rubber window gasket frame around open transparent door window (`bp_04d`)
                        _add_box_prim(bm, (sgn_x * 1.258, ay + leaf_off, 1.675), (0.048, 0.54, 0.038), yaw=0.0, mat_index=m_black)
                        _add_box_prim(bm, (sgn_x * 1.258, ay + leaf_off, 2.585), (0.048, 0.54, 0.038), yaw=0.0, mat_index=m_black)
                        # Single-layer transparent tinted door glass looking straight through to station/tunnel!
                        _add_box_prim(bm, (sgn_x * 1.325, ay + leaf_off, 2.13), (0.016, 0.52, 0.90), yaw=0.0, mat_index=m_glass)
                        # Interior vertical brushed-stainless door grab handle (`bp_04b`)
                        _add_strut(bm, (sgn_x * 1.215, ay + leaf_off * 1.68, 1.56), (sgn_x * 1.215, ay + leaf_off * 1.68, 1.88), radius=0.012, segments=6, mat_index=m_steel, smooth=True)

                    # OVER-DOOR LINE-3 ELECTRONIC ROUTE DISPLAY + YELLOW/RED `ДВР` SWITCH (`bp_04d`, `bp_04b`!)
                    # Mounted on angled cream upper cove right above every doorway (`Z = 2.86, X = ±1.10`)
                    _add_box_prim(bm, (sgn_x * 1.11, ay, 2.85), (0.04, 1.26, 0.24), yaw=0.0, mat_index=m_wall_c)
                    # Black horizontal LED route track + glowing red/pink station progress LED strip (`bp_04d`)
                    _add_box_prim(bm, (sgn_x * 1.085, ay - 0.08, 2.84), (0.018, 0.94, 0.032), yaw=0.0, mat_index=m_info)
                    _add_box_prim(bm, (sgn_x * 1.078, ay + 0.06, 2.84), (0.012, 0.52, 0.020), yaw=0.0, mat_index=m_tail)
                    # Emerald-green `"M3 ЛИНИЯ 3"` band underneath (`bp_04d`!)
                    _add_box_prim(bm, (sgn_x * 1.085, ay - 0.06, 2.79), (0.016, 0.88, 0.036), yaw=0.0, mat_index=m_dest)
                    # Speaker grille disc at right end + yellow/red `ДВР` emergency rotary door switch (`bp_04d` right!)
                    _add_box_prim(bm, (sgn_x * 1.085, ay + 0.48, 2.83), (0.016, 0.14, 0.11), yaw=0.0, mat_index=m_graph)
                    _add_box_prim(bm, (sgn_x * 1.11, ay + 0.72, 2.84), (0.035, 0.12, 0.12), yaw=0.0, mat_index=m_orange)
                    _add_box_prim(bm, (sgn_x * 1.09, ay + 0.72, 2.84), (0.025, 0.035, 0.08), yaw=0.0, mat_index=m_fire)

                    # EMERGENCY PASSENGER-DRIVER INTERCOM BOX (`Экстренная связь`) & SAFETY SIGN beside doorway (`bp_04b` left!)
                    _add_box_prim(bm, (sgn_x * 1.185, ay - 0.78, 2.16), (0.055, 0.14, 0.34), yaw=0.0, mat_index=m_wall_c)
                    _add_box_prim(bm, (sgn_x * 1.155, ay - 0.78, 2.22), (0.015, 0.09, 0.11), yaw=0.0, mat_index=m_graph)  # speaker grille
                    _add_box_prim(bm, (sgn_x * 1.152, ay - 0.78, 2.06), (0.018, 0.035, 0.035), yaw=0.0, mat_index=m_fire)  # red call button
                    # Blue/white Emergency Exit vertical decal right below intercom (`bp_04b` left!)
                    _add_box_prim(bm, (sgn_x * 1.192, ay - 0.78, 1.76), (0.015, 0.13, 0.28), yaw=0.0, mat_index=m_logo_b)

                else:
                    # Wide transparent tinted window pane + dark molded interior surround + curved upper tilt hopper (`bp_04b`)
                    _add_box_prim(bm, (sgn_x * 1.330, ay, 2.20), (0.016, aw - 0.04, 1.06), yaw=0.0, mat_index=m_glass)
                    _add_box_prim(bm, (sgn_x * 1.338, ay, 2.50), (0.025, aw - 0.02, 0.035), yaw=0.0, mat_index=m_black)
                    # Sculpted dark-graphite interior window surround sill & top bezel (`bp_04b`)
                    _add_box_prim(bm, (sgn_x * 1.245, ay, 1.665), (0.10, aw + 0.04, 0.042), yaw=0.0, mat_index=m_graph)
                    _add_box_prim(bm, (sgn_x * 1.245, ay, 2.715), (0.10, aw + 0.04, 0.042), yaw=0.0, mat_index=m_graph)
                    for e_sgn in (-1.0, 1.0):
                        _add_box_prim(bm, (sgn_x * 1.245, ay + e_sgn * (ah - 0.01), 2.19), (0.10, 0.045, 1.08), yaw=0.0, mat_index=m_graph)

        # 3. 1-TO-1 PHOTO-GRADE «НЕВА» PASSENGER SALON INTERIOR (`bp_04b`!)
        # A) Dark-Graphite Doorway Floor Pads + Safety-Orange Threshold Strips + Iconic Split-Lyre Central Grab Poles!
        for d_y in (-6.30, -2.10, 2.10, 6.30):
            ay_d = y_body + d_y
            # Dark-graphite anti-slip doorway floor pad contrasting cleanly w/ matte light-grey aisle (`bp_04b`!)
            _add_box_prim(bm, (0.0, ay_d, 1.044), (2.44, 1.70, 0.008), yaw=0.0, mat_index=m_floor_d)
            # Safety-orange doorway edge strips along BOTH door thresholds (`bp_04b` bottom corners!)
            for sgn_x in (-1.0, 1.0):
                _add_box_prim(bm, (sgn_x * 1.18, ay_d, 1.049), (0.07, 1.38, 0.006), yaw=0.0, mat_index=m_orange)
            # Signature «НеВа» Split-Oval ("Lyre") Brushed-Stainless Central Grab Pole (`bp_04b` center!)
            _add_neva_lyre_pole(bm, 0.0, ay_d, 1.045, 3.17, m_steel)
            # Recessed 3D Multi-Louver Square Ceiling HVAC Ventilation Grille directly over every doorway (`bp_04b` top!)
            _add_neva_hvac_grille(bm, ay_d, 3.17, m_ceil_m, m_black)

        # B) Sculpted Ergonomic 6-Seat Contoured Benches + Transparent Bronze Windscreens + Curved Stainless Handrail Frames!
        # Main 3 window bays (6 individual seats each) + 2-seat benches at non-cab car ends (just like `bp_04b` foreground!)
        bench_specs = [(-4.20, 6), (0.0, 6), (4.20, 6)]
        if not is_rear and (y_body - 8.10 > y_sal_lo + 0.45):
            bench_specs.append((-8.15, 3))
        if not is_front and (y_body + 8.10 < y_sal_hi - 0.45):
            bench_specs.append((8.15, 3))

        for sgn_x in (-1.0, 1.0):
            for wy_s, n_st in bench_specs:
                ay_b = y_body + wy_s
                _add_neva_ergonomic_bench(bm, sgn_x, ay_b, n_st, m_wall_c, m_seat, m_graph, m_steel)
                # Flanking Door-Side Windscreens + Curved Stainless Stanchion Frames (`bp_04b` foreground!)
                half_b = 0.5 * n_st * 0.405 + 0.03
                ends_to_build = (-half_b, half_b) if n_st == 6 else ((half_b,) if wy_s < 0 else (-half_b,))
                for ds_w in ends_to_build:
                    yw = ay_b + ds_w
                    # Continuous smooth curved tubular stainless frame: floor -> vertical -> sweeping inward to overhead handrail -> ceiling!
                    frame_pts = [
                        (sgn_x * 0.72, yw, 1.045),
                        (sgn_x * 0.72, yw, 1.65),
                        (sgn_x * 0.72, yw, 2.08),
                        (sgn_x * 0.70, yw, 2.42),
                        (sgn_x * 0.66, yw, 2.66),
                        (sgn_x * 0.61, yw, 2.94),
                        (sgn_x * 0.56, yw, 3.15),
                    ]
                    _add_curved_tube(bm, frame_pts, radius=0.017, segments=8, mat_index=m_steel, smooth=True)
                    # Ceiling & floor mounting collars on stanchion
                    _add_disc_prism(bm, sgn_x * 0.72, yw, 0.036, 0.020, 1.045, 1.09, segments=10, mat_side=m_steel, mat_top=m_steel, smooth=True)
                    _add_disc_prism(bm, sgn_x * 0.56, yw, 0.020, 0.036, 3.12, 3.16, segments=10, mat_side=m_steel, mat_top=m_steel, smooth=True)
                    # Curved bottom return under windscreen into seat plinth (`bp_04b` bottom!)
                    _add_curved_tube(bm, [(sgn_x * 0.72, yw, 1.12), (sgn_x * 0.86, yw, 1.07), (sgn_x * 1.14, yw, 1.07)], radius=0.016, segments=6, mat_index=m_steel, smooth=True)

                    # Transparent Warm Bronze-Tinted Tempered Safety Glass Windscreen (`bp_04b`!)
                    _add_box_prim(bm, (sgn_x * 0.96, yw, 1.59), (0.44, 0.014, 0.88), yaw=0.0, mat_index=m_wind)
                    # Twin Horizontal Champagne-Bronze/Brass Clamp Crossbars + 4 Circular Stainless Clamp Bosses (`bp_04b`!)
                    for z_bar in (1.62, 1.98):
                        _add_strut(bm, (sgn_x * 0.72, yw, z_bar), (sgn_x * 1.21, yw, z_bar), radius=0.016, segments=8, mat_index=m_brass, smooth=True)
                        for x_cl in (0.76, 1.15):
                            _add_box_prim(bm, (sgn_x * x_cl, yw, z_bar), (0.044, 0.042, 0.044), yaw=0.0, mat_index=m_steel)

            # Continuous Longitudinal Brushed-Stainless Overhead Handrails (`X = ±0.66, Z = 2.66`) + Hanging Grab-Strap Loops!
            _add_strut(bm, (sgn_x * 0.66, y_sal_lo + 0.35, 2.66), (sgn_x * 0.66, y_sal_hi - 0.35, 2.66), radius=0.017, segments=8, mat_index=m_steel, smooth=True)
            # Flexible hanging passenger grab-strap loops (`ремешки-поручни`) every 1.4m along main aisle
            for gy in (-5.0, -3.5, -0.7, 0.7, 3.5, 5.0):
                ay_g = y_body + gy
                _add_box_prim(bm, (sgn_x * 0.66, ay_g, 2.55), (0.018, 0.032, 0.18), yaw=0.0, mat_index=m_graph)
                _add_box_prim(bm, (sgn_x * 0.66, ay_g, 2.43), (0.095, 0.026, 0.022), yaw=0.0, mat_index=m_black)
                _add_box_prim(bm, (sgn_x * 0.66, ay_g, 2.38), (0.095, 0.026, 0.022), yaw=0.0, mat_index=m_black)

            # Twin Continuous Frosted 4000K Ceiling Light Diffuser Strips (`bp_04b` — angled cleanly along vaulted cove!)
            _add_box_prim(bm, (sgn_x * 0.56, y_sal_mid, 3.135), (0.16, sal_len - 0.5, 0.038), yaw=0.0, mat_index=m_diff_l)

            # Framed Advertising / Metro Map Plaques on Upper Cream Side Cove (`bp_04b` upper-left!)
            for ad_y in (-4.20, 0.0, 4.20):
                _add_box_prim(bm, (sgn_x * 1.11, y_body + ad_y, 2.86), (0.022, 0.78, 0.24), yaw=0.0, mat_index=m_steel)
                _add_box_prim(bm, (sgn_x * 1.095, y_body + ad_y, 2.86), (0.015, 0.72, 0.20), yaw=0.0, mat_index=m_lmap)

        # C) 2 Suspended Double-Sided Electronic Station Ticker Boxes hanging from Ceiling Centerline (`bp_04b` upper center!)
        for tk_y in (-3.15, 3.15):
            ay_tk = y_body + tk_y
            # Twin chrome suspension stalks
            for sx_st in (-0.28, 0.28):
                _add_strut(bm, (sx_st, ay_tk, 2.94), (sx_st, ay_tk, 3.17), radius=0.012, segments=6, mat_index=m_steel, smooth=True)
            # Cream/brushed housing + double-sided dark glossy electronic ticker screens + glowing text (`БЕГОВАЯ` / `ЗЕНИТ`)
            _add_box_prim(bm, (0.0, ay_tk, 2.86), (0.80, 0.12, 0.19), yaw=0.0, mat_index=m_wall_c)
            for sgn_f in (-1.0, 1.0):
                _add_box_prim(bm, (0.0, ay_tk + sgn_f * 0.062, 2.86), (0.72, 0.012, 0.13), yaw=0.0, mat_index=m_info)
                if font_obj is not None:
                    _add_3d_text_to_bm(bm, dest_label, (0.0, ay_tk + sgn_f * 0.072, 2.86), (sgn_f, 0.0, 0.0), (0.0, 0.0, 1.0), font_size=0.075, extrude=0.003, mat_index=m_dest, font_obj=font_obj, space_character=1.08)

        # 4. 2 Twin-Axle Bogies & 8 Cylindrical Steel Wheels at 1.524m gauge (Z=0.0)
        for bog_y in (-5.8, 5.8):
            _add_box_prim(bm, (0.0, yc + bog_y, 0.42), (1.95, 2.65, 0.34), yaw=0.0, mat_index=m_graph)
            for ax_y in (-0.95, 0.95):
                for wg in (-METRO_GAUGE_HALF, METRO_GAUGE_HALF):
                    _add_wheel(bm, (wg, yc + bog_y + ax_y, 0.39), math.pi * 0.5, radius=0.39, width=0.14, mat_tire=m_steel)

        # 5. SMOOTHLY SCULPTED 14°-RAKED CURVED FIBERGLASS CAB NOSE + 1-TO-1 DRIVER CAB (`mref_06`, `bp_04c`, `bp_04c2`!)
        if is_front or is_rear:
            ny_dir = 1.0 if is_front else -1.0
            y_nb = y_hi if is_front else y_lo           # Nose attachment to car body
            y_nt = y_nb + ny_dir * 1.28                 # Forwardmost bumper tip
            y_cab_back = y_nb - ny_dir * 0.68           # True 1.96m deep ergonomic cab room!

            # A) Smooth 7-ring sculpted rounded lower nose + curved side cheek loft (`Z = 0.56..1.66`, `smooth=True`!)
            lower_rings = []
            z_levels = [0.56, 0.72, 0.94, 1.18, 1.42, 1.62]
            for zl in z_levels:
                y_bow = y_nt - ny_dir * (0.10 * abs(zl - 1.05) + (0.08 if zl < 0.70 else 0.0))
                hw = 1.34 - (0.04 if zl < 0.70 else 0.0)
                pts_r = [
                    (-hw, y_nb),
                    (-hw, y_nb + ny_dir * 0.55),
                    (-hw * 0.96, y_bow - ny_dir * 0.22),
                    (-hw * 0.80, y_bow - ny_dir * 0.06),
                    (-hw * 0.44, y_bow - ny_dir * 0.01),
                    (0.0, y_bow),
                    (hw * 0.44, y_bow - ny_dir * 0.01),
                    (hw * 0.80, y_bow - ny_dir * 0.06),
                    (hw * 0.96, y_bow - ny_dir * 0.22),
                    (hw, y_nb + ny_dir * 0.55),
                    (hw, y_nb),
                ]
                lower_rings.append([bm.verts.new((px, py, zl)) for px, py in pts_r])
            for ri in range(len(lower_rings) - 1):
                r0, r1 = lower_rings[ri], lower_rings[ri + 1]
                z_mid_band = 0.5 * (z_levels[ri] + z_levels[ri + 1])
                for j in range(len(r0) - 1):
                    try:
                        q = (r0[j], r0[j + 1], r1[j + 1], r1[j]) if ny_dir > 0 else (r0[j + 1], r0[j], r1[j], r1[j + 1])
                        f = bm.faces.new(q)
                        if (1.18 <= z_mid_band <= 1.63) and (3 <= j <= 6):
                            f.material_index = m_white
                        elif (z_mid_band < 0.74) and (2 <= j <= 7):
                            f.material_index = m_white
                        else:
                            f.material_index = m_green
                        f.smooth = True
                    except ValueError:
                        pass

            # B) Smoothly Raked 14° Curved A-Pillars + Rounded Fiberglass Roof Brow (`Z = 1.62..3.45`, OPEN WINDSHIELD!)
            for sgn_x in (-1.0, 1.0):
                ap_bot = Vector((sgn_x * 1.18, y_nt - ny_dir * 0.14, 1.62))
                ap_top = Vector((sgn_x * 1.10, y_nt - ny_dir * 0.48, 3.04))
                _add_strut(bm, ap_bot, ap_top, radius=0.14, segments=10, mat_index=m_green, smooth=True)
                _add_box_prim(bm, (sgn_x * 1.28, y_nb + ny_dir * 0.42, 2.26), (0.02, 0.68, 1.16), yaw=0.0, mat_index=m_glass)
                _add_box_prim(bm, (sgn_x * 1.44, y_nb + ny_dir * 0.56, 2.42), (0.14, 0.16, 0.34), yaw=0.0, mat_index=m_black)
                _add_strut(bm, (sgn_x * 1.34, y_nb + ny_dir * 0.52, 2.42), (sgn_x * 1.44, y_nb + ny_dir * 0.56, 2.42), radius=0.025, segments=6, mat_index=m_black)
                _add_strut(bm, (sgn_x * 1.36, y_nb + ny_dir * 0.16, 1.35), (sgn_x * 1.36, y_nb + ny_dir * 0.16, 2.35), radius=0.018, segments=6, mat_index=m_chrome, smooth=True)

            brow_rings = []
            for bz, by_off, bhw in (
                (2.98, 0.46, 1.26),
                (3.16, 0.54, 1.16),
                (3.32, 0.66, 0.96),
                (3.44, 0.86, 0.64),
            ):
                yb_f = y_nt - ny_dir * by_off
                brow_rings.append([
                    bm.verts.new((-bhw, y_nb, bz)),
                    bm.verts.new((-bhw * 0.92, yb_f - ny_dir * 0.12, bz)),
                    bm.verts.new((-bhw * 0.48, yb_f - ny_dir * 0.02, bz)),
                    bm.verts.new((0.0, yb_f, bz)),
                    bm.verts.new((bhw * 0.48, yb_f - ny_dir * 0.02, bz)),
                    bm.verts.new((bhw * 0.92, yb_f - ny_dir * 0.12, bz)),
                    bm.verts.new((bhw, y_nb, bz)),
                ])
            for ri in range(len(brow_rings) - 1):
                r0, r1 = brow_rings[ri], brow_rings[ri + 1]
                for j in range(len(r0) - 1):
                    try:
                        q = (r0[j], r0[j + 1], r1[j + 1], r1[j]) if ny_dir > 0 else (r0[j + 1], r0[j], r1[j], r1[j + 1])
                        f = bm.faces.new(q)
                        f.material_index = m_black if (ri == 0 and 1 <= j <= 4) else m_green
                        f.smooth = True
                    except ValueError:
                        pass
            top_br = brow_rings[-1]
            try:
                f = bm.faces.new(tuple(top_br) if ny_dir > 0 else tuple(reversed(top_br)))
                f.material_index = m_graph
            except ValueError:
                pass

            # C) 3D Cobalt-Blue SPb Metro `"M"` Logo centered on Curved White Lower "Smile" (`mref_06`!)
            if font_obj is not None:
                _add_3d_text_to_bm(
                    bm,
                    "М",
                    (0.0, y_nt - ny_dir * 0.02, 1.38),
                    (ny_dir, 0.0, 0.0),
                    (0.0, 0.0, 1.0),
                    font_size=0.30,
                    extrude=0.015,
                    mat_index=m_logo_b,
                    font_obj=font_obj,
                )

            # D) Deep Recessed 3-Lens Teardrop Chrome Headlight Pods (`mref_06`, `bp_04`!)
            hl_mat = m_head if is_front else m_tail
            for lx in (-0.98, 0.98):
                _add_box_prim(bm, (lx, y_nt - ny_dir * 0.12, 1.10), (0.24, 0.18, 0.68), yaw=0.0, mat_index=m_chrome)
                _add_box_prim(bm, (lx, y_nt - ny_dir * 0.07, 1.10), (0.19, 0.12, 0.60), yaw=0.0, mat_index=m_black)
                for z_lens, r_lens, lm in ((0.88, 0.075, hl_mat), (1.10, 0.065, hl_mat), (1.30, 0.052, m_tail if not is_front else hl_mat)):
                    p_l0 = Vector((lx, y_nt - ny_dir * 0.06, z_lens))
                    p_l1 = Vector((lx, y_nt - ny_dir * 0.01, z_lens))
                    _add_strut(bm, p_l0, p_l1, radius=r_lens, segments=12, mat_index=lm, smooth=True)

            # E) OPEN TRANSPARENT PANORAMIC WINDSHIELD (`14°` Rake) + FULL 1-TO-1 3D DRIVER CAB COCKPIT (`bp_04c`, `bp_04c2`!)
            ws_bot = [
                bm.verts.new((-1.08, y_nt - ny_dir * 0.10, 1.64)),
                bm.verts.new((-0.55, y_nt - ny_dir * 0.02, 1.64)),
                bm.verts.new((0.0, y_nt + ny_dir * 0.01, 1.64)),
                bm.verts.new((0.55, y_nt - ny_dir * 0.02, 1.64)),
                bm.verts.new((1.08, y_nt - ny_dir * 0.10, 1.64)),
            ]
            ws_top = [
                bm.verts.new((-1.02, y_nt - ny_dir * 0.45, 2.98)),
                bm.verts.new((-0.52, y_nt - ny_dir * 0.39, 2.98)),
                bm.verts.new((0.0, y_nt - ny_dir * 0.37, 2.98)),
                bm.verts.new((0.52, y_nt - ny_dir * 0.39, 2.98)),
                bm.verts.new((1.02, y_nt - ny_dir * 0.45, 2.98)),
            ]
            for j in range(len(ws_bot) - 1):
                try:
                    q = (ws_bot[j], ws_bot[j + 1], ws_top[j + 1], ws_top[j]) if ny_dir > 0 else (ws_bot[j + 1], ws_bot[j], ws_top[j], ws_top[j + 1])
                    f = bm.faces.new(q)
                    f.material_index = m_glass
                    f.smooth = True
                except ValueError:
                    pass

            # Build full 1-to-1 photo-calibrated `81-556.2` driver cab interior!
            _add_neva_driver_cab_interior(bm, ny_dir, y_nb, y_nt, y_cab_back, mat_idx, font_obj=font_obj, dest_label=dest_label)

            # Diagonal Windshield Wiper Arm & Blade (`mref_06`!)
            w_p0 = Vector((-0.05 * ny_dir, y_nt + ny_dir * 0.02, 1.62))
            w_p1 = Vector((-0.58 * ny_dir, y_nt - ny_dir * 0.22, 2.38))
            _add_strut(bm, w_p0, w_p1, radius=0.018, segments=5, mat_index=m_black)
            _add_strut(bm, Vector((-0.52 * ny_dir, y_nt - ny_dir * 0.14, 2.02)), Vector((-0.62 * ny_dir, y_nt - ny_dir * 0.30, 2.68)), radius=0.014, segments=4, mat_index=m_black)

            # F) Detailed 3D Scharfenberg Automatic Coupler (`TOR + 0.72m`, `mref_06`, `bp_04`!)
            y_cp = y_nt + ny_dir * 0.36
            _add_box_prim(bm, (0.0, y_nt + ny_dir * 0.10, 0.72), (0.24, 0.56, 0.20), yaw=0.0, mat_index=m_graph)
            _add_strut(bm, (0.0, y_cp - ny_dir * 0.08, 0.72), (0.0, y_cp + ny_dir * 0.06, 0.72), radius=0.175, segments=12, mat_index=m_graph, smooth=True)
            _add_strut(bm, (0.08 * ny_dir, y_cp + ny_dir * 0.05, 0.72), (0.08 * ny_dir, y_cp + ny_dir * 0.22, 0.72), radius=0.055, r_top=0.018, segments=8, mat_index=m_steel, smooth=True)
            _add_box_prim(bm, (0.0, y_cp - ny_dir * 0.02, 0.52), (0.28, 0.20, 0.14), yaw=0.0, mat_index=m_mull)
            for hsgn in (-1.0, 1.0):
                _add_strut(bm, (hsgn * 0.20, y_nt + ny_dir * 0.06, 0.64), (hsgn * 0.14, y_cp - ny_dir * 0.04, 0.48), radius=0.022, segments=6, mat_index=m_black, smooth=True)

        # 6. Dark Flexible Gangway Bellows between cars
        if ci < n_cars - 1:
            _add_box_prim(bm, (0.0, yc + 0.5 * pitch, 1.92), (2.18, gap + 0.16, 2.48), yaw=0.0, mat_index=m_graph)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.get(mesh_name)
    if mesh is None:
        mesh = bpy.data.meshes.new(mesh_name)
    mesh.materials.clear()
    for m in materials:
        if m is not None:
            mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def _keyframe_metro_train_along_spline(obj, spline: _Line3Spline, lat_offset: float, heading_south: bool, keyframes_s):
    """
    Keyframes `location` and `rotation_euler` cleanly along the 3D spline across 1..1440.
    `keyframes_s` is a list of `(frame, s_arc, is_jump_after)`.
    """
    if obj.animation_data:
        obj.animation_data_clear()

    def _pose_at_s(s_val: float):
        p, fwd, right, _up, z_r = spline.sample(s_val)
        pos = Vector((p.x + right.x * lat_offset, p.y + right.y * lat_offset, z_r))
        if heading_south:
            f_dir = fwd
            r_dir = right
        else:
            f_dir = -fwd
            r_dir = -right
        u_dir = r_dir.cross(f_dir).normalized()
        rot_m = Matrix((
            (r_dir.x, f_dir.x, u_dir.x, 0.0),
            (r_dir.y, f_dir.y, u_dir.y, 0.0),
            (r_dir.z, f_dir.z, u_dir.z, 0.0),
            (0.0, 0.0, 0.0, 1.0),
        ))
        return pos, rot_m.to_euler("XYZ")

    jump_frames = set()
    # Densify between continuous keyframes (every 12 frames) so curved tunnel tangents stay razor-accurate
    dense_kf = []
    for i in range(len(keyframes_s)):
        f0, s0, is_jump = keyframes_s[i]
        dense_kf.append((f0, s0))
        if is_jump:
            jump_frames.add(f0)
            continue
        if i + 1 < len(keyframes_s):
            f1, s1, _ = keyframes_s[i + 1]
            span = f1 - f0
            if span > 12 and abs(s1 - s0) > 1.0:
                n_steps = max(2, int(span // 12))
                for k in range(1, n_steps):
                    tk = k / n_steps
                    dense_kf.append((int(round(f0 + tk * span)), s0 + tk * (s1 - s0)))

    prev_eu = None
    for f_num, s_val in dense_kf:
        pos, eu = _pose_at_s(s_val)
        # Unwrap yaw smoothly so Euler interpolation never spins 360 deg
        if prev_eu is not None and f_num not in jump_frames:
            for ax in range(3):
                while eu[ax] - prev_eu[ax] > math.pi:
                    eu[ax] -= 2.0 * math.pi
                while eu[ax] - prev_eu[ax] < -math.pi:
                    eu[ax] += 2.0 * math.pi
        prev_eu = eu.copy()
        obj.location = pos
        obj.rotation_euler = eu
        obj.keyframe_insert("location", frame=f_num)
        obj.keyframe_insert("rotation_euler", frame=f_num)

    # Set LINEAR interpolation everywhere except CONSTANT on headway-reset jump frames
    if obj.animation_data and obj.animation_data.action:
        act = obj.animation_data.action
        fcurves = []
        if hasattr(act, "fcurves") and act.fcurves:
            fcurves = list(act.fcurves)
        elif hasattr(act, "layers"):
            for lyr in act.layers:
                for st in lyr.strips:
                    if hasattr(st, "channelbags"):
                        for cb in st.channelbags:
                            fcurves.extend(cb.fcurves)
        for fc in fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT" if int(round(kp.co.x)) in jump_frames else "LINEAR"


def _add_underground_area_light(col, name: str, pos: Vector, energy: float, size_x: float, size_y: float, color, rot_euler=(0.0, 0.0, 0.0)):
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
    # Hide synthetic fill light cards from camera/glossy/transmission rays (3D LED meshes render the real fixtures!)
    lobj.visible_camera = False
    lobj.visible_glossy = False
    lobj.visible_transmission = False
    if lobj.name not in col.objects:
        col.objects.link(lobj)
    return lobj


def _build_metro_line3_undersea_tunnel_and_stations(parent_col, mats, z_sampler=None, font_obj=None) -> list:
    """
    Constructs the complete Sprint 26 St. Petersburg Metro Line 3 Underground Complex
    inside sibling collection `"SPB_Metro_Line3_Tunnel_And_Stations"`:
    - 10.3m Double-Track Undersea TBM Tunnel («Надежда», ~2,612m, deepest Z_center=-25.5m)
    - Underground Station «Беговая» + Concourse (Z=-5.5m) + Inclined Travelators
    - Underground Station «Зенит» + Inclined Travelators + 2 Modernist Surface Wing Canopies
    - 2 Animated 6-Car Line 3 «НеВа» Emerald-Green Metro Trains w/ Headlight Spot Beams
    - Calibrated Cycles Underground Lighting (`SPB_Metro_Line3_Lights`)
    """
    mats = mats if mats is not None else {}
    l3_col = _get_or_create_col("SPB_Metro_Line3_Tunnel_And_Stations", parent=parent_col)
    lights_col = _get_or_create_col("SPB_Metro_Line3_Lights", parent=l3_col)

    # Resolve Sprint 28 Photo-Grade Metro PBR shaders (0 TEX_IMAGE, 0 None)
    mat_tubbing = _resolve_mat(mats, ["metro_tunnel_tubbing", "tunnel_concrete"], "Fallback_Metro_Tunnel_Tubbing", (0.34, 0.35, 0.36, 1.0), roughness=0.68)
    mat_wet_invert = _resolve_mat(mats, ["metro_tunnel_wet_invert", "metro_tunnel_concrete_bed"], "Fallback_Metro_Tunnel_Wet_Invert", (0.14, 0.15, 0.16, 1.0), roughness=0.14, coat=0.65)
    mat_bed = _resolve_mat(mats, ["metro_tunnel_concrete_bed", "concrete_slab"], "Fallback_Metro_Tunnel_Bed", (0.26, 0.27, 0.28, 1.0), roughness=0.74)
    mat_rail = _resolve_mat(mats, ["metro_steel_rail", "tram_rails_steel", "brushed_stainless"], "Fallback_Metro_Steel_Rail", (0.68, 0.70, 0.72, 1.0), metallic=0.96, roughness=0.20)
    mat_third = _resolve_mat(mats, ["metro_third_rail_cover"], "Fallback_Metro_Third_Rail_Cover", (0.88, 0.34, 0.02, 1.0), roughness=0.34)
    mat_beg_orange = _resolve_mat(mats, ["metro_begovaya_orange"], "Fallback_Metro_Begovaya_Orange", (0.54, 0.052, 0.001, 1.0), metallic=0.25, roughness=0.16, coat=0.75)
    mat_zen_blue = _resolve_mat(mats, ["metro_zenit_blue"], "Fallback_Metro_Zenit_Blue", (0.004, 0.011, 0.052, 1.0), roughness=0.04, coat=1.0)
    mat_chrome = _resolve_mat(mats, ["metro_chrome_mirror", "brushed_stainless"], "Fallback_Metro_Chrome_Mirror", (0.92, 0.94, 0.96, 1.0), metallic=1.0, roughness=0.035)
    mat_psd = _resolve_mat(mats, ["metro_psd_glass", "begovaya_metro_glass"], "Fallback_Metro_PSD_Glass", (0.86, 0.94, 0.96, 1.0), roughness=0.03, transmission=0.88, alpha=0.26, ior=1.52, coat=0.85)
    mat_psd_dark = _resolve_mat(mats, ["metro_psd_dark_glass", "metro_psd_glass"], "Fallback_Metro_PSD_Dark_Glass", (0.14, 0.17, 0.19, 1.0), roughness=0.03, transmission=0.76, alpha=0.38, ior=1.52, coat=0.90)
    mat_surf_glass = _resolve_mat(mats, ["metro_green_glass", "begovaya_metro_glass", "metro_psd_glass"], "Fallback_Metro_Surf_Glass", (0.16, 0.40, 0.42, 1.0), metallic=0.12, roughness=0.05, transmission=0.52, alpha=0.55, ior=1.51, coat=0.80)
    mat_zen_pier = _resolve_mat(mats, ["metro_zenit_concrete_pier", "concrete_core"], "Fallback_Metro_Zenit_Pier", (0.29, 0.31, 0.33, 1.0), roughness=0.62)
    mat_birch_bark = _resolve_mat(mats, ["nordic_birch_bark", "tree_trunk_bark"], "Fallback_Metro_Nordic_Birch_Bark", (0.82, 0.81, 0.78, 1.0), roughness=0.76)
    mat_foliage = _resolve_mat(mats, ["baltic_birch_foliage", "visitor_foliage_canopy"], "Fallback_Metro_Nordic_Foliage", (0.10, 0.26, 0.08, 1.0), roughness=0.68)
    mat_grass = _resolve_mat(mats, ["terrain_biome_grass", "baltic_birch_foliage"], "Fallback_Metro_Coastal_Grass", (0.12, 0.26, 0.08, 1.0), roughness=0.84)
    mat_warm_led = _resolve_mat(mats, ["street_lamp_warm", "waterfront_step_cove_led", "plaza_warm_led"], "Fallback_Metro_Warm_LED", (1.0, 0.86, 0.60, 1.0), roughness=0.20, emission_color=(1.0, 0.80, 0.45, 1.0), emission_strength=6.5)
    mat_train_green = _resolve_mat(mats, ["metro_train_green"], "Fallback_Metro_Train_Green", (0.01, 0.36, 0.14, 1.0), metallic=0.42, roughness=0.20, coat=0.85)
    mat_train_graph = _resolve_mat(mats, ["metro_train_graphite"], "Fallback_Metro_Train_Graphite", (0.09, 0.10, 0.11, 1.0), metallic=0.45, roughness=0.28)
    mat_train_white = _resolve_mat(mats, ["metro_train_white"], "Fallback_Metro_Train_White_Lacquer", (0.86, 0.88, 0.89, 1.0), roughness=0.16, coat=0.90)
    mat_train_tinted = _resolve_mat(mats, ["metro_train_glass_tinted", "metro_psd_glass"], "Fallback_Metro_Train_Glass_Tinted", (0.18, 0.24, 0.26, 1.0), roughness=0.025, transmission=0.84, ior=1.52, coat=1.0)
    mat_train_seat = _resolve_mat(mats, ["metro_train_seat_blue"], "Fallback_Metro_Train_Seat_Blue", (0.04, 0.08, 0.28, 1.0), roughness=0.88)
    mat_train_black = _resolve_mat(mats, ["metro_train_black_band"], "Fallback_Metro_Train_Black_Band", (0.012, 0.014, 0.016, 1.0), roughness=0.06, coat=1.0)
    mat_tunnel_led = _resolve_mat(mats, ["metro_tunnel_led"], "Fallback_Metro_Tunnel_LED", (0.94, 0.97, 1.0, 1.0), roughness=0.18, emission_color=(0.92, 0.96, 1.0, 1.0), emission_strength=6.5)
    mat_exit_led = _resolve_mat(mats, ["metro_exit_green_led"], "Fallback_Metro_Exit_LED", (0.0, 0.69, 0.31, 1.0), roughness=0.20, emission_color=(0.0, 0.69, 0.31, 1.0), emission_strength=5.5)
    mat_sig_g = _resolve_mat(mats, ["metro_signal_green"], "Fallback_Metro_Sig_Green", (0.0, 0.92, 0.22, 1.0), roughness=0.18, emission_color=(0.0, 0.95, 0.25, 1.0), emission_strength=14.0)
    mat_sig_r = _resolve_mat(mats, ["metro_signal_red"], "Fallback_Metro_Sig_Red", (0.95, 0.04, 0.03, 1.0), roughness=0.18, emission_color=(1.0, 0.04, 0.03, 1.0), emission_strength=14.0)
    mat_sig_a = _resolve_mat(mats, ["metro_signal_amber"], "Fallback_Metro_Sig_Amber", (1.0, 0.62, 0.02, 1.0), roughness=0.18, emission_color=(1.0, 0.58, 0.02, 1.0), emission_strength=12.0)
    mat_fire_pipe = _resolve_mat(mats, ["metro_fire_pipe_red", "watermist_pipe_red"], "Fallback_Metro_Fire_Pipe", (0.68, 0.04, 0.03, 1.0), metallic=0.25, roughness=0.30)
    mat_fire_cab = _resolve_mat(mats, ["metro_fire_cabinet_red", "metro_fire_pipe_red"], "Fallback_Metro_Fire_Cabinet_Red", (0.55, 0.025, 0.015, 1.0), roughness=0.22, coat=0.65)
    mat_cable = _resolve_mat(mats, ["metro_cable_jacket"], "Fallback_Metro_Cable_Jacket", (0.05, 0.052, 0.056, 1.0), roughness=0.62)
    mat_headlight = _resolve_mat(mats, ["metro_train_headlight"], "Fallback_Metro_Train_Headlight", (1.0, 0.98, 0.94, 1.0), roughness=0.12, emission_color=(1.0, 0.97, 0.90, 1.0), emission_strength=22.0)
    mat_salon = _resolve_mat(mats, ["metro_train_salon_warm"], "Fallback_Metro_Train_Salon", (1.0, 0.88, 0.68, 1.0), roughness=0.24, emission_color=(1.0, 0.84, 0.56, 1.0), emission_strength=5.5)
    mat_mural_red = _resolve_mat(mats, ["metro_begovaya_mural_red"], "Fallback_Metro_Begovaya_Mural_Red", (0.52, 0.04, 0.03, 1.0), roughness=0.05, coat=1.0)
    mat_zen_ceil_w = _resolve_mat(mats, ["metro_zenit_ceiling_white"], "Fallback_Metro_Zenit_Ceiling_White", (0.82, 0.83, 0.85, 1.0), roughness=0.72)
    mat_beg_ceil_b = _resolve_mat(mats, ["metro_begovaya_ceiling_blue"], "Fallback_Metro_Begovaya_Ceiling_Blue", (0.045, 0.075, 0.16, 1.0), roughness=0.55)
    mat_logo_blue = _resolve_mat(mats, ["metro_spb_logo_blue"], "Fallback_Metro_SPB_Logo_Blue", (0.015, 0.12, 0.52, 1.0), roughness=0.28, emission_color=(0.015, 0.12, 0.52, 1.0), emission_strength=0.35)
    mat_cube_white = _resolve_mat(mats, ["metro_cube_matte_white"], "Fallback_Metro_Cube_Matte_White", (0.86, 0.87, 0.88, 1.0), roughness=0.50, emission_color=(0.86, 0.87, 0.88, 1.0), emission_strength=0.22)
    mat_thresh_matte = _resolve_mat(mats, ["metro_concrete_threshold_matte"], "Fallback_Metro_Concrete_Threshold_Matte", (0.58, 0.58, 0.57, 1.0), roughness=0.82)
    mat_line_map = _resolve_mat(mats, ["metro_line_map_white"], "Fallback_Metro_Line_Map_White", (0.90, 0.91, 0.92, 1.0), roughness=0.40)

    # Sprint 29 1-to-1 «НеВа» Passenger Salon & Driver Cab PBR Shaders (`#738`, 0 TEX_IMAGE, 0 None)
    mat_floor_grey = _resolve_mat(mats, ["metro_salon_floor_grey"], "Fallback_Metro_Salon_Floor_Grey", (0.26, 0.27, 0.28, 1.0), roughness=0.62)
    mat_floor_door = _resolve_mat(mats, ["metro_salon_floor_doorzone"], "Fallback_Metro_Salon_Floor_Doorzone", (0.085, 0.095, 0.105, 1.0), roughness=0.62)
    mat_wall_cream = _resolve_mat(mats, ["metro_salon_wall_cream"], "Fallback_Metro_Salon_Wall_Cream", (0.68, 0.63, 0.54, 1.0), roughness=0.36, coat=0.22)
    mat_ceil_metal = _resolve_mat(mats, ["metro_salon_ceiling_metal", "brushed_stainless"], "Fallback_Metro_Salon_Ceiling_Metal", (0.62, 0.64, 0.66, 1.0), metallic=0.88, roughness=0.26)
    mat_wind_bronze = _resolve_mat(mats, ["metro_salon_windscreen_bronze", "metro_train_glass_tinted"], "Fallback_Metro_Salon_Windscreen_Bronze", (0.52, 0.36, 0.18, 1.0), roughness=0.03, transmission=0.86, ior=1.52, coat=0.90)
    mat_diff_led = _resolve_mat(mats, ["metro_salon_diffuser_led", "metro_train_salon_warm"], "Fallback_Metro_Salon_Diffuser_LED", (1.0, 0.95, 0.86, 1.0), roughness=0.25, emission_color=(1.0, 0.95, 0.86, 1.0), emission_strength=5.2)
    mat_door_orange = _resolve_mat(mats, ["metro_salon_door_orange_edge"], "Fallback_Metro_Salon_Door_Orange_Edge", (0.76, 0.16, 0.008, 1.0), roughness=0.62)
    mat_info_disp = _resolve_mat(mats, ["metro_salon_info_display"], "Fallback_Metro_Salon_Info_Display", (0.012, 0.015, 0.02, 1.0), roughness=0.07, coat=0.88)
    mat_cab_mfd = _resolve_mat(mats, ["metro_cab_console_mfd"], "Fallback_Metro_Cab_Console_MFD", (0.02, 0.08, 0.14, 1.0), roughness=0.06, coat=0.90, emission_color=(0.12, 0.68, 0.82, 1.0), emission_strength=2.6)
    mat_cab_speedo = _resolve_mat(mats, ["neva_cab_speedo", "metro_cab_console_mfd"], "Fallback_Neva_Cab_Speedo", (0.015, 0.055, 0.09, 1.0), roughness=0.10, coat=0.90, emission_color=(0.10, 0.72, 0.52, 1.0), emission_strength=2.6)
    mat_brass_trim = _resolve_mat(mats, ["metro_salon_brass_trim", "brushed_stainless"], "Fallback_Metro_Salon_Brass_Trim", (0.64, 0.56, 0.42, 1.0), metallic=0.88, roughness=0.24)

    # Shared architectural materials
    mat_gran_l = _resolve_mat(mats, ["metro_floor_granite_polished", "promenade_granite"], "Fallback_Metro_Floor_Granite_Polished", (0.42, 0.41, 0.40, 1.0), roughness=0.09, coat=0.85)
    mat_gran_d = _resolve_mat(mats, ["metro_floor_granite_black", "waterfront_granite"], "Fallback_Metro_Floor_Granite_Black", (0.015, 0.016, 0.018, 1.0), roughness=0.06, coat=0.92)
    mat_gran_ochre = _resolve_mat(mats, ["metro_floor_granite_ochre"], "Fallback_Metro_Floor_Granite_Ochre", (0.18, 0.10, 0.045, 1.0), roughness=0.10, coat=0.82)
    mat_steel = _resolve_mat(mats, ["brushed_stainless", "steel_spire"], "Fallback_Begovaya_Stainless", (0.82, 0.84, 0.86, 1.0), metallic=0.96, roughness=0.14)
    mat_mull = _resolve_mat(mats, ["mullion", "crane_dark"], "Fallback_Begovaya_Mullion", (0.10, 0.11, 0.13, 1.0), metallic=0.80, roughness=0.30)
    mat_tact = _resolve_mat(mats, ["visitor_tactile_yellow"], "Fallback_Begovaya_Tactile", (0.90, 0.72, 0.08, 1.0), roughness=0.55)
    mat_wood = _resolve_mat(mats, ["visitor_oak_treads", "cottage_wall_wood"], "Fallback_Begovaya_Wood", (0.52, 0.34, 0.18, 1.0), roughness=0.45)
    mat_sign_bg = _resolve_mat(mats, ["begovaya_sign_bg_emerald"], "Fallback_Begovaya_Sign_BG_Emerald", (0.0, 0.22, 0.05, 1.0), roughness=0.28, emission_color=(0.0, 0.22, 0.05, 1.0), emission_strength=0.28)
    mat_green_led = _resolve_mat(mats, ["begovaya_metro_green_led", "exit_sign_green"], "Fallback_Begovaya_Green_LED", (0.0, 0.323, 0.067, 1.0), roughness=0.22, emission_color=(0.0, 0.323, 0.067, 1.0), emission_strength=1.4)
    mat_white_led = _resolve_mat(mats, [], "Mat_Begovaya_White_Sign_LED", (0.98, 0.99, 1.0, 1.0), roughness=0.16, emission_color=(0.96, 0.99, 1.0, 1.0), emission_strength=2.2)

    spline = _Line3Spline()
    created = []

    # ------------------------------------------------------------------
    # 1. 10.3m DOUBLE-TRACK UNDERSEA TBM TUNNEL («НАДЕЖДА»)
    # ------------------------------------------------------------------
    bm_tun_st = bmesh.new()
    tun_st_mats = [mat_tubbing, mat_bed, mat_mull, mat_steel, mat_wet_invert]
    tun_st_idx = {"tubbing": 0, "bed": 1, "mullion": 2, "steel": 3, "wet_invert": 4}

    bm_tun_sys = bmesh.new()
    tun_sys_mats = [mat_rail, mat_bed, mat_third, mat_fire_pipe, mat_cable, mat_steel, mat_mull, mat_zen_blue]
    tun_sys_idx = {
        "rail": 0, "bed": 1, "third_rail": 2, "fire_pipe": 3,
        "cable": 4, "steel": 5, "mullion": 6, "cabinet_blue": 7,
    }

    bm_tun_led = bmesh.new()
    tun_led_mats = [mat_tunnel_led, mat_exit_led, mat_sig_g, mat_sig_a, mat_sig_r]
    tun_led_idx = {"tunnel_led": 0, "exit_green": 1, "sig_green": 2, "sig_amber": 3, "sig_red": 4}

    _build_line3_tunnel_geometry(spline, bm_tun_st, bm_tun_sys, bm_tun_led, tun_st_idx, tun_sys_idx, tun_led_idx)

    for bm, mn, on, ml in (
        (bm_tun_st, "Mesh_SPB_Metro_Line3_Tunnel_Structure", "SPB_Metro_Line3_Tunnel_Structure", tun_st_mats),
        (bm_tun_sys, "Mesh_SPB_Metro_Line3_Tunnel_Tracks_And_Systems", "SPB_Metro_Line3_Tunnel_Tracks_And_Systems", tun_sys_mats),
        (bm_tun_led, "Mesh_SPB_Metro_Line3_Tunnel_LED", "SPB_Metro_Line3_Tunnel_LED", tun_led_mats),
    ):
        o = _finalize_bmesh_obj(bm, mn, on, l3_col, ml, stage=2)
        if o:
            created.append(o)

    # ------------------------------------------------------------------
    # 2. UNDERGROUND STATION «БЕГОВАЯ» + CONCOURSE + INCLINED TRAVELATORS
    # ------------------------------------------------------------------
    bm_beg_st = bmesh.new()
    beg_st_mats = [
        mat_beg_orange, mat_chrome, mat_gran_l, mat_gran_d, mat_mull,
        mat_tact, mat_wood, mat_bed, mat_mural_red, mat_gran_ochre,
        mat_steel, mat_beg_ceil_b, mat_zen_ceil_w, mat_fire_cab, mat_line_map,
    ]
    beg_st_idx = {
        "wall": 0, "col": 1, "granite_light": 2, "granite_dark": 3,
        "mullion": 4, "tactile": 5, "wood": 6, "bed": 7, "accent": 8,
        "granite_ochre": 9, "steel": 10, "ceil_blue": 11, "ceil_white": 12,
        "fire_cab": 13, "line_map": 14, "chrome": 1,
    }
    bm_beg_gl = bmesh.new()
    beg_gl_mats = [mat_psd, mat_psd_dark]
    beg_gl_idx = {"psd": 0, "psd_dark": 1}
    bm_beg_led = bmesh.new()
    beg_led_mats = [mat_tunnel_led, mat_sign_bg, mat_green_led, mat_white_led]
    beg_led_idx = {"tunnel_led": 0, "sign_bg": 1, "green_led": 2, "white_led": 3}

    _build_underground_station_common(
        spline, spline.s_beg_start, spline.s_beg_end, "БЕГОВАЯ", True,
        bm_beg_st, bm_beg_gl, bm_beg_led, font_obj,
        beg_st_idx, beg_gl_idx, beg_led_idx,
    )
    # Underground Concourse Hall (`кассовый зал`, Z = -5.5m) beneath Savushkina x Turistskaya
    bcx, bcy = BEGOVAYA_INTERSECTION_XY
    _add_box_prim(bm_beg_st, (bcx, bcy, -5.80), (34.0, 26.0, 0.60), yaw=SAVUSHKINA_YAW, mat_index=beg_st_idx["granite_light"])
    _add_box_prim(bm_beg_st, (bcx, bcy, -1.25), (34.0, 26.0, 0.55), yaw=SAVUSHKINA_YAW, mat_index=beg_st_idx["granite_dark"])
    for su in (-16.8, 16.8):
        wx, wy, _ = _to_world((bcx, bcy), SAV_UX, SAV_UY, SAV_VX, SAV_VY, su, 0.0, 0.0)
        _add_box_prim(bm_beg_st, (wx, wy, -3.50), (0.45, 26.0, 4.40), yaw=SAVUSHKINA_YAW, mat_index=beg_st_idx["wall"])
    _add_box_prim(bm_beg_led, (bcx, bcy, -1.58), (24.0, 0.35, 0.08), yaw=SAVUSHKINA_YAW, mat_index=beg_led_idx["tunnel_led"])

    # Two Inclined Orange-Walled Stainless Travelator Shafts (`траволаторы`, mref_04)
    # Descending from Z=-5.5m concourse down to North & South landings of Begovaya platforms (Z=-17.4m)
    p_beg_m, b_fwd, b_right, _bu, _bz = spline.sample(spline.s_beg_mid)
    b_fwd_h = Vector((b_fwd.x, b_fwd.y, 0.0)).normalized()
    b_right_h = Vector((b_fwd_h.y, -b_fwd_h.x, 0.0)).normalized()
    for sgn_end in (-1.0, 1.0):
        t_top = Vector((bcx + b_fwd_h.x * sgn_end * 12.0 + b_right_h.x * 6.5, bcy + b_fwd_h.y * sgn_end * 12.0 + b_right_h.y * 6.5, -5.50))
        t_bot = Vector((p_beg_m.x + b_fwd_h.x * sgn_end * 58.0 + b_right_h.x * 6.5, p_beg_m.y + b_fwd_h.y * sgn_end * 58.0 + b_right_h.y * 6.5, METRO_STATION_PLAT_Z))
        _add_travelator_shaft(
            bm_beg_st, bm_beg_gl, bm_beg_led, t_top, t_bot, 7.2,
            beg_st_idx["wall"], beg_st_idx["steel"], beg_st_idx["mullion"], beg_st_idx["granite_light"],
            beg_gl_idx["psd"], beg_led_idx["tunnel_led"],
        )

    for bm, mn, on, ml in (
        (bm_beg_st, "Mesh_SPB_Metro_Begovaya_Underground_Station", "SPB_Metro_Begovaya_Underground_Station", beg_st_mats),
        (bm_beg_gl, "Mesh_SPB_Metro_Begovaya_Underground_Glass", "SPB_Metro_Begovaya_Underground_Glass", beg_gl_mats),
        (bm_beg_led, "Mesh_SPB_Metro_Begovaya_Underground_LED", "SPB_Metro_Begovaya_Underground_LED", beg_led_mats),
    ):
        o = _finalize_bmesh_obj(bm, mn, on, l3_col, ml, stage=2)
        if o:
            created.append(o)

    # ------------------------------------------------------------------
    # 3. UNDERGROUND + SURFACE STATION «ЗЕНИТ» (bp_03b, mref_05 & mref_05b)
    # ------------------------------------------------------------------
    bm_zen_st = bmesh.new()
    zen_st_mats = [
        mat_zen_blue, mat_gran_l, mat_gran_d, mat_steel, mat_mull,
        mat_tact, mat_wood, mat_bed, mat_zen_ceil_w, mat_chrome,
        mat_thresh_matte, mat_cube_white, mat_logo_blue, mat_line_map,
        mat_zen_pier, mat_birch_bark, mat_foliage, mat_grass,
    ]
    zen_st_idx = {
        "wall": 0, "col": 0, "granite_light": 1, "granite_dark": 2,
        "steel": 3, "mullion": 4, "tactile": 5, "wood": 6, "bed": 7,
        "accent": 0, "ceil_white": 8, "chrome": 9, "thresh_matte": 10,
        "cube_white": 11, "logo_blue": 12, "line_map": 13,
        "zenit_pier": 14, "birch_bark": 15, "foliage": 16, "grass": 17,
    }
    bm_zen_gl = bmesh.new()
    zen_gl_mats = [mat_psd, mat_surf_glass, mat_psd_dark]
    zen_gl_idx = {"psd": 0, "surface_glass": 1, "psd_dark": 2}
    bm_zen_led = bmesh.new()
    zen_led_mats = [mat_tunnel_led, mat_sign_bg, mat_green_led, mat_white_led, mat_warm_led]
    zen_led_idx = {"tunnel_led": 0, "sign_bg": 1, "green_led": 2, "white_led": 3, "warm_led": 4}

    _build_underground_station_common(
        spline, spline.s_zen_start, spline.s_zen_end, "ЗЕНИТ", False,
        bm_zen_st, bm_zen_gl, bm_zen_led, font_obj,
        zen_st_idx, zen_gl_idx, zen_led_idx,
    )

    # 2 Modernist Cantilevered Wing-Roof Surface Entrance Canopies FLUSH at Z=0.72m Krestovsky asphalt datum!
    z_zen_surf = 0.72
    p_zen_m, z_fwd, z_right, _zu, _zz = spline.sample(spline.s_zen_mid)
    z_fwd_h = Vector((z_fwd.x, z_fwd.y, 0.0)).normalized()
    z_right_h = Vector((z_fwd_h.y, -z_fwd_h.x, 0.0)).normalized()
    for sgn_z, pav_xy in ((-1.0, ZENIT_PAV_NORTH_XY), (1.0, ZENIT_PAV_SOUTH_XY)):
        _build_zenit_surface_canopy(
            pav_xy, z_zen_surf, bm_zen_st, bm_zen_gl, bm_zen_led, font_obj,
            zen_st_idx, zen_gl_idx, zen_led_idx,
        )
        # Keep enclosed travelator shaft ceiling cleanly below Krestovsky ground datum (Z <= 0.6m)
        t_top = Vector((pav_xy[0] + z_fwd_h.x * (-sgn_z) * 6.0, pav_xy[1] + z_fwd_h.y * (-sgn_z) * 6.0, -4.40))
        t_bot = Vector((p_zen_m.x + z_fwd_h.x * sgn_z * 32.0 + z_right_h.x * 6.5, p_zen_m.y + z_fwd_h.y * sgn_z * 32.0 + z_right_h.y * 6.5, METRO_STATION_PLAT_Z))
        _add_travelator_shaft(
            bm_zen_st, bm_zen_gl, bm_zen_led, t_top, t_bot, 7.0,
            zen_st_idx["wall"], zen_st_idx["steel"], zen_st_idx["mullion"], zen_st_idx["granite_light"],
            zen_gl_idx["psd"], zen_led_idx["tunnel_led"],
        )

    for bm, mn, on, ml in (
        (bm_zen_st, "Mesh_SPB_Metro_Zenit_Station", "SPB_Metro_Zenit_Station", zen_st_mats),
        (bm_zen_gl, "Mesh_SPB_Metro_Zenit_Station_Glass", "SPB_Metro_Zenit_Station_Glass", zen_gl_mats),
        (bm_zen_led, "Mesh_SPB_Metro_Zenit_Station_LED", "SPB_Metro_Zenit_Station_LED", zen_led_mats),
    ):
        o = _finalize_bmesh_obj(bm, mn, on, l3_col, ml, stage=2)
        if o:
            created.append(o)

    # ------------------------------------------------------------------
    # 4. TWO ANIMATED 6-CAR LINE 3 «НЕВА» (81-556.2) EMERALD METRO TRAINS
    # ------------------------------------------------------------------
    train_mats = [
        mat_train_green, mat_train_white, mat_train_graph, mat_steel, mat_train_tinted,
        mat_headlight, mat_sig_r, mat_salon, mat_exit_led, mat_train_seat,
        mat_train_black, mat_logo_blue, mat_chrome, mat_mull,
        mat_floor_grey, mat_floor_door, mat_wall_cream, mat_ceil_metal, mat_wind_bronze,
        mat_diff_led, mat_door_orange, mat_info_disp, mat_cab_mfd, mat_brass_trim,
        mat_line_map, mat_fire_cab, mat_cab_speedo,
    ]
    train_idx = {
        "green": 0, "white": 1, "graphite": 2, "steel": 3, "glass": 4,
        "headlight": 5, "taillight": 6, "salon": 7, "dest_led": 8, "seat_blue": 9,
        "black_band": 10, "logo_blue": 11, "chrome": 12, "mullion": 13,
        "floor_grey": 14, "floor_door": 15, "wall_cream": 16, "ceil_metal": 17, "windscreen": 18,
        "diffuser_led": 19, "door_orange": 20, "info_disp": 21, "cab_mfd": 22, "brass_trim": 23,
        "line_map": 24, "fire_red": 25, "cab_speedo": 26,
    }
    train_mesh_nb = _build_neva_6car_train_mesh("Mesh_SPB_Metro_Line3_Neva_6Car_NB", train_mats, train_idx, font_obj=font_obj, dest_label="БЕГОВАЯ")
    train_mesh_sb = _build_neva_6car_train_mesh("Mesh_SPB_Metro_Line3_Neva_6Car_SB", train_mats, train_idx, font_obj=font_obj, dest_label="ЗЕНИТ")

    # Northbound Train (Track 1 East, lat=-1.85, heading North: s decreasing!)
    # - f=800: STOPPED at Station «Беговая» (s=381.0m) behind glass PSD doors!
    # - f=1120: SPEEDING NORTH in deepest 10.3m undersea tunnel (s=1405.0m)!
    nb_obj = bpy.data.objects.get("SPB_Metro_Line3_Train_Northbound")
    if nb_obj is None:
        nb_obj = bpy.data.objects.new("SPB_Metro_Line3_Train_Northbound", train_mesh_nb)
    else:
        nb_obj.data = train_mesh_nb
    if nb_obj.name not in l3_col.objects:
        l3_col.objects.link(nb_obj)
    nb_obj["stage"] = 2
    nb_schedule = [
        (1, spline.s_zen_mid, False),
        (200, 1920.0, False),
        (540, 740.0, False),
        (730, spline.s_beg_mid, False),
        (860, spline.s_beg_mid, False),        # f=800 stopped dead-center at Begovaya!
        (940, 120.0, True),                     # headway reset into next northbound consist
        (945, spline.s_zen_mid, False),
        (1120, spline.s_deep_mid + 38.0, False),  # f=1120 hero passing in deepest undersea tunnel!
        (1380, 620.0, False),
        (1440, 440.0, False),
    ]
    _keyframe_metro_train_along_spline(nb_obj, spline, -METRO_TRACK_HALF_SEP, False, nb_schedule)
    created.append(nb_obj)

    # Southbound Train (Track 2 West, lat=+1.85, heading South: s increasing!)
    # - f=800: STOPPED at Station «Зенит» (s=2351.6m) behind glass PSD doors!
    # - f=1120: APPROACHING HEAD-ON in deepest 10.3m undersea tunnel (s=1328.0m)!
    sb_obj = bpy.data.objects.get("SPB_Metro_Line3_Train_Southbound")
    if sb_obj is None:
        sb_obj = bpy.data.objects.new("SPB_Metro_Line3_Train_Southbound", train_mesh_sb)
    else:
        sb_obj.data = train_mesh_sb
    if sb_obj.name not in l3_col.objects:
        l3_col.objects.link(sb_obj)
    sb_obj["stage"] = 2
    sb_schedule = [
        (1, spline.s_beg_mid, False),
        (200, 820.0, False),
        (580, 1940.0, False),
        (740, spline.s_zen_mid, False),
        (860, spline.s_zen_mid, False),         # f=800 stopped dead-center at Zenit!
        (940, spline.s_total - 80.0, True),     # headway reset into next southbound consist
        (945, spline.s_beg_mid, False),
        (1120, spline.s_deep_mid - 38.0, False),  # f=1120 hero passing head-on in deepest tunnel!
        (1340, spline.s_zen_mid, False),
        (1440, spline.s_zen_mid, False),
    ]
    _keyframe_metro_train_along_spline(sb_obj, spline, +METRO_TRACK_HALF_SEP, True, sb_schedule)
    created.append(sb_obj)

    # Parent blazing twin 5500K LED SPOT headlight beams + warm 3800K interior passenger salon POINT fill lights onto BOTH trains!
    car_pitch_l = 19.21 + 0.34
    y_start_l = -0.5 * 5.0 * car_pitch_l
    for t_tag, t_obj in (("NB", nb_obj), ("SB", sb_obj)):
        for h_tag, lx in (("L", -0.98), ("R", 0.98)):
            lname = f"SPB_Metro_Line3_Light_{t_tag}_Head_{h_tag}"
            ldata = bpy.data.lights.get(lname + "_Data")
            if ldata is None:
                ldata = bpy.data.lights.new(lname + "_Data", type="SPOT")
            ldata.energy = 7500.0
            ldata.color = (1.0, 0.96, 0.88)
            ldata.spot_size = math.radians(42.0)
            ldata.spot_blend = 0.50
            ldata.shadow_soft_size = 0.22
            lobj = bpy.data.objects.get(lname)
            if lobj is None:
                lobj = bpy.data.objects.new(lname, ldata)
            else:
                lobj.data = ldata
            lobj.parent = t_obj
            lobj.location = (lx, 58.65, 1.05)
            lobj.rotation_euler = (math.radians(86.5), 0.0, 0.0)
            if lobj.name not in lights_col.objects:
                lights_col.objects.link(lobj)
        # Soft Linear 4000K Ceiling AREA Strip Lights tucked flush under twin diffuser strips (ZERO circular POINT floor glare orbs!)
        for ci_l in range(6):
            yc_l = y_start_l + ci_l * car_pitch_l
            for s_tag, lx_a in (("L", -0.56), ("R", 0.56)):
                for sub_i, dy_l in ((0, -5.4), (1, 0.0), (2, 5.4)):
                    aname = f"SPB_Metro_Line3_Light_{t_tag}_Salon_C{ci_l}_{s_tag}{sub_i}"
                    adata = bpy.data.lights.get(aname + "_Data")
                    if adata is None:
                        adata = bpy.data.lights.new(aname + "_Data", type="AREA")
                    else:
                        adata.type = "AREA"
                    adata.shape = "RECTANGLE"
                    adata.size = 0.22
                    adata.size_y = 4.80
                    adata.energy = 125.0
                    adata.color = (1.0, 0.95, 0.87)
                    aobj = bpy.data.objects.get(aname)
                    if aobj is None:
                        aobj = bpy.data.objects.new(aname, adata)
                    else:
                        aobj.data = adata
                    aobj.parent = t_obj
                    aobj.location = (lx_a, yc_l + dy_l, 3.07)
                    aobj.rotation_euler = (0.0, 0.0, 0.0)
                    aobj.visible_camera = False
                    aobj.visible_glossy = False
                    aobj.visible_transmission = False
                    if aobj.name not in lights_col.objects:
                        lights_col.objects.link(aobj)
        # Subtle soft Driver Cab ceiling fill AREA light (illuminates console/controller softly without washing out glowing MFDs!)
        for cab_tag, yc_cab in (("F", 57.55), ("R", -57.55)):
            cname = f"SPB_Metro_Line3_Light_{t_tag}_Cab_{cab_tag}"
            cdata = bpy.data.lights.get(cname + "_Data")
            if cdata is None:
                cdata = bpy.data.lights.new(cname + "_Data", type="AREA")
            cdata.shape = "RECTANGLE"
            cdata.size = 0.85
            cdata.size_y = 0.40
            cdata.energy = 24.0
            cdata.color = (0.94, 0.96, 1.0)
            cobj = bpy.data.objects.get(cname)
            if cobj is None:
                cobj = bpy.data.objects.new(cname, cdata)
            else:
                cobj.data = cdata
            cobj.parent = t_obj
            cobj.location = (0.0, yc_cab, 3.06)
            cobj.rotation_euler = (0.0, 0.0, 0.0)
            cobj.visible_camera = False
            cobj.visible_glossy = False
            cobj.visible_transmission = False
            if cobj.name not in lights_col.objects:
                lights_col.objects.link(cobj)

    # ------------------------------------------------------------------
    # 5. BALANCED CYCLES UNDERGROUND LIGHTING (TUNNEL + BEGOVAYA + ZENIT)
    # ------------------------------------------------------------------
    # 5A. Deepest Undersea Hero Tunnel Zone (smooth overlapping AREA lights every 12m for even concrete wash!)
    for k_t in range(-11, 12):
        st_l = spline.s_deep_mid + k_t * 12.0
        pt, _ft, rt, _ut, _zr = spline.sample(st_l)
        _add_underground_area_light(
            lights_col, f"SPB_Metro_Line3_Light_Tunnel_{k_t+12:02d}",
            Vector((pt.x, pt.y, pt.z + 1.98)),
            energy=310.0, size_x=5.6, size_y=7.5, color=(0.90, 0.96, 1.0),
        )
    # Extra dramatic pump-niche accent light at s_deep_mid
    p_dm, _fdm, r_dm, _udm, _zdm = spline.sample(spline.s_deep_mid)
    _add_underground_area_light(
        lights_col, "SPB_Metro_Line3_Light_PumpNiche",
        Vector((p_dm.x + r_dm.x * 2.8, p_dm.y + r_dm.y * 2.8, p_dm.z + 1.4)),
        energy=350.0, size_x=2.2, size_y=2.2, color=(0.86, 0.96, 1.0),
    )

    # 5B. Underground Station «Беговая» Platform & Trackway Lights (s_beg_start .. s_beg_end)
    for k_b in range(-4, 5):
        sb_l = spline.s_beg_mid + k_b * 18.0
        pb, _fb, rb, _ub, _zr = spline.sample(sb_l)
        for side_tag, sgn in (("W", 1.0), ("E", -1.0)):
            _add_underground_area_light(
                lights_col, f"SPB_Metro_Line3_Light_Beg_{side_tag}_{k_b+5:02d}",
                Vector((pb.x + rb.x * sgn * 6.4, pb.y + rb.y * sgn * 6.4, METRO_STATION_PLAT_Z + 4.85)),
                energy=1150.0, size_x=4.2, size_y=5.5, color=(0.97, 0.96, 0.94),
            )
        # Subtle trackway fill so train behind glass PSD reads clearly!
        _add_underground_area_light(
            lights_col, f"SPB_Metro_Line3_Light_Beg_Trk_{k_b+5:02d}",
            Vector((pb.x, pb.y, METRO_STATION_PLAT_Z + 4.40)),
            energy=550.0, size_x=4.0, size_y=5.0, color=(0.92, 0.96, 1.0),
        )
    # Begovaya Underground Concourse & Travelator Lights
    _add_underground_area_light(lights_col, "SPB_Metro_Line3_Light_Beg_Concourse", Vector((bcx, bcy, -1.75)), 1600.0, 14.0, 10.0, (0.98, 0.96, 0.92))

    # 5C. Underground Station «Зенит» Platform & Trackway Lights (s_zen_start .. s_zen_end)
    for k_z in range(-4, 5):
        sz_l = spline.s_zen_mid + k_z * 18.0
        pz, _fz, rz, _uz, _zr = spline.sample(sz_l)
        for side_tag, sgn in (("W", 1.0), ("E", -1.0)):
            _add_underground_area_light(
                lights_col, f"SPB_Metro_Line3_Light_Zen_{side_tag}_{k_z+5:02d}",
                Vector((pz.x + rz.x * sgn * 6.4, pz.y + rz.y * sgn * 6.4, METRO_STATION_PLAT_Z + 4.85)),
                energy=1250.0, size_x=4.2, size_y=5.5, color=(0.93, 0.96, 1.0),
            )
        _add_underground_area_light(
            lights_col, f"SPB_Metro_Line3_Light_Zen_Trk_{k_z+5:02d}",
            Vector((pz.x, pz.y, METRO_STATION_PLAT_Z + 4.40)),
            energy=550.0, size_x=4.0, size_y=5.0, color=(0.90, 0.95, 1.0),
        )
    # Warm 3200K Focused Museum Accent Lights inside the 50m Zenit Championship Trophy Vitrines (`metro_03`!)
    for vi_l, v_ds in enumerate((-20.5, -9.5, 1.5, 12.5), start=1):
        pv, _fv, rv, _uv, _zv = spline.sample(spline.s_zen_mid + v_ds)
        for side_tag, sgn in (("W", 1.0), ("E", -1.0)):
            _add_underground_area_light(
                lights_col, f"SPB_Metro_Line3_Light_Zen_Vitrine_{side_tag}_{vi_l:02d}",
                Vector((pv.x + rv.x * sgn * 8.95, pv.y + rv.y * sgn * 8.95, METRO_STATION_PLAT_Z + 4.10)),
                energy=420.0, size_x=0.85, size_y=5.20, color=(1.0, 0.84, 0.54),
            )

    return created
