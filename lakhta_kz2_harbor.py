"""
Lakhta Center - KZ-2 Office Complex, Viaduct Overpass & NW C-Shaped Breakwater Yacht Harbor
===========================================================================================
Blender 5.3+ batched BMesh procedural architecture built strictly in North-Up scene-meter
coordinates (+X=East, +Y=North, Tower=(0, 0)), strictly west of X=-248.0m and south of
Высотная ул. (Y<=+140.0m) plus the NW Gulf Breakwater Harbor (way/224342665).

Components:
1. Authentic KZ-2 (`Комплекс зданий и сооружений 2`, way/674245127, h~48m):
   - Twin linked stepped boomerang/F-shaped curtain-wall office wings (`mats["kz2_curtain_wall"]`)
     aligned to 4.0m floor modules with horizontal titanium spandrels & dark sapphire low-E glass.
   - Continuous +/-45 deg silver X-braced diagrid skylight roofs (`mats["kz2_diagrid_skylight"]`)
     crowned with physical 3D titanium ridge beams, diagonal ribs & parapet copings.
2. KZ-2 Landscaped Courtyard Plaza, Western Surface Parking Lot & Elevated Viaduct Overpass:
   - Granite stylobate/courtyard terrace (clearing X=-437 Granite_Embankment parapet cleanly),
     manicured lawns, coastal pedestrian/cycleway link, surface parking lot with 48 parked cars,
     and the N-S Viaduct Overpass (X=-264.6..-254.8, Y=-101.9..+140.0) ending in the exact
     teardrop U-turn turnaround loop (`way/1177152971`).
3. North-West C-Shaped Armored Breakwater Yacht Harbor (way/224342665):
   - Sloped angular granite rock armor (`mats["breakwater_boulder"]`) + 200 hero 3D boulders,
     concrete wave-deflector parapet & crown walkway, Chapel of St. Nicholas (way/1097748941),
     red/green harbor entrance navigation beacons, inner quay walls, 4 floating timber/aluminum
     yacht pontoons with finger slips, and 22 sleek moored motor & sailing yachts.
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix, geometry as _geom


# ==============================================================================
# SURVEYED GEODETIC CONSTANTS (North-Up Scene Meters: +X=East, +Y=North)
# ==============================================================================

GULF_WATER_Z = -0.60

# Exact OSM outer footprint of KZ-2 (way/674245127, h=47.6m, 14 levels)
KZ2_OUTER_POLY = [
    (-276.24, 45.02),
    (-473.21, 74.22),
    (-494.42, 76.24),
    (-511.66, 72.75),
    (-523.89, 66.07),
    (-533.44, 54.60),
    (-539.45, 36.34),
    (-538.73, -76.59),
    (-413.38, -69.35),
    (-419.26, -25.32),
    (-418.36, -19.50),
    (-414.92, -15.02),
    (-407.87, -11.27),
    (-293.43, -15.48),
]

# Exact OSM 52-vertex coastline of NW Breakwater Harbor & Marina (way/224342665)
DEFAULT_HARBOR_COAST_PTS = [
    (-952.96, -8.96), (-925.55, -26.49), (-905.43, -44.83), (-890.47, -68.71),
    (-890.55, -78.83), (-892.16, -100.30), (-895.50, -100.49), (-901.36, -115.99),
    (-966.64, -392.84), (-967.24, -408.98), (-963.65, -416.76), (-958.85, -425.73),
    (-947.48, -436.49), (-667.19, -502.27), (-655.81, -503.17), (-644.88, -498.52),
    (-635.75, -491.06), (-628.11, -475.51), (-600.41, -360.11), (-593.15, -361.82),
    (-591.13, -349.11), (-591.72, -340.44), (-594.42, -332.96), (-600.56, -327.22),
    (-608.70, -325.09), (-614.95, -325.30), (-621.30, -327.82), (-628.11, -334.09),
    (-632.12, -341.44), (-658.48, -454.62), (-833.60, -412.41), (-890.25, -398.76),
    (-830.45, -142.57), (-699.15, -173.69), (-710.68, -223.13), (-633.38, -241.12),
    (-637.51, -260.43), (-629.98, -260.32), (-623.36, -257.55), (-619.47, -251.98),
    (-606.02, -166.79), (-596.05, -168.71), (-575.89, -171.32), (-570.01, -168.83),
    (-565.92, -166.09), (-562.98, -163.53), (-559.08, -161.07), (-545.40, -156.31),
    (-503.76, -148.57), (-477.47, -177.62), (-451.58, -173.47), (-437.29, -173.19),
]

# Chapel of St. Nicholas on South Mole Head (way/1097748941)
CHAPEL_OUTER_POLY = [
    (-616.75, -337.40),
    (-607.53, -339.35),
    (-609.54, -348.83),
    (-618.76, -346.87),
]

# N-S Viaduct & Teardrop Turnaround Loop (way/1177152970 / 1177152971 / 1177152972)
VIADUCT_TEARDROP_PTS = [
    (-260.98, -94.92),
    (-260.94, -99.33),
    (-260.08, -101.08),
    (-258.51, -101.94),
    (-256.34, -101.76),
    (-255.22, -100.37),
    (-254.77, -98.51),
    (-254.84, -94.92),
]


def _harbor_mole_z(x: float) -> float:
    """Exact linear top elevation of Hercules Harbor mole & reclamation deck (Z=+2.00..+0.26m)."""
    if x <= -860.0:
        return 2.00
    if x >= -568.0:
        return 0.26
    return 2.00 + ((x + 860.0) / 292.0) * (0.26 - 2.00)


# Verified walkable world (x, y, z) pedestrian spots on Hercules Marina Quay,
# Striped Granite Terrace, Pavilion Cafe Patio & North Quay Promenade for @city_life_h.
HERCULES_QUAY_SPOTS = [
    # Striped granite waterfront terrace (clear of pavilion (-673,-210), lawns (-662,-182)/(-648,-174) & court (-626,-198))
    (-686.0, -225.0, round(_harbor_mole_z(-686.0) + 0.08, 3)),
    (-676.0, -228.0, round(_harbor_mole_z(-676.0) + 0.08, 3)),
    (-664.0, -231.0, round(_harbor_mole_z(-664.0) + 0.08, 3)),
    (-652.0, -233.0, round(_harbor_mole_z(-652.0) + 0.08, 3)),
    (-642.0, -236.0, round(_harbor_mole_z(-642.0) + 0.08, 3)),
    (-654.0, -216.0, round(_harbor_mole_z(-654.0) + 0.08, 3)),
    (-656.0, -202.0, round(_harbor_mole_z(-656.0) + 0.08, 3)),
    (-678.0, -193.0, round(_harbor_mole_z(-678.0) + 0.08, 3)),
    (-688.0, -184.0, round(_harbor_mole_z(-688.0) + 0.08, 3)),
    (-675.0, -172.0, round(_harbor_mole_z(-675.0) + 0.08, 3)),
    (-662.0, -166.0, round(_harbor_mole_z(-662.0) + 0.08, 3)),
    (-648.0, -224.0, round(_harbor_mole_z(-648.0) + 0.08, 3)),
    # North Quay promenade along floating yacht piers (clear of Yacht Club (-748,-138))
    (-728.0, -164.0, round(_harbor_mole_z(-728.0) + 0.06, 3)),
    (-752.0, -158.0, round(_harbor_mole_z(-752.0) + 0.06, 3)),
    (-778.0, -152.0, round(_harbor_mole_z(-778.0) + 0.06, 3)),
    (-806.0, -145.0, round(_harbor_mole_z(-806.0) + 0.06, 3)),
    # South-west waterfront overlook along striped terrace steps
    (-696.0, -222.0, round(_harbor_mole_z(-696.0) + 0.08, 3)),
    (-636.0, -246.0, round(_harbor_mole_z(-636.0) + 0.08, 3)),
]


# ==============================================================================
# COLLECTION & MATERIAL RESOLUTION HELPERS
# ==============================================================================

def _get_or_create_col(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def _resolve_mat(
    mats,
    keys,
    fallback_name,
    base_color=(0.35, 0.36, 0.38, 1.0),
    metallic=0.0,
    roughness=0.65,
    emission_color=None,
    emission_strength=0.0,
    coat_weight=0.0,
):
    """Safely resolves a material from `mats` dict or builds a clean Principled BSDF fallback."""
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
    out.location = (380, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (80, 0)
    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if coat_weight > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat_weight
    if emission_color is not None:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = emission_color
        elif "Emission" in bsdf.inputs:
            bsdf.inputs["Emission"].default_value = emission_color
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _finalize_bmesh_obj(bm, mesh_name, obj_name, parent_col, mat_list, stage=5, world_uv=True):
    """Converts a populated BMesh into a scene object with valid normals and UVs."""
    if not bm.verts or not bm.faces:
        bm.free()
        return None
    if world_uv:
        uv_layer = bm.loops.layers.uv.verify()
        for f in bm.faces:
            n = f.normal
            use_xz = abs(n.z) < 0.65
            for lp in f.loops:
                co = lp.vert.co
                if use_xz:
                    lp[uv_layer].uv = ((co.x + co.y) * 0.15, co.z * 0.15)
                else:
                    lp[uv_layer].uv = (co.x * 0.12, co.y * 0.12)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(mesh_name)
    bm.to_mesh(mesh)
    bm.free()
    for m in mat_list:
        if m is not None:
            mesh.materials.append(m)
    obj = bpy.data.objects.new(obj_name, mesh)
    parent_col.objects.link(obj)
    obj["stage"] = stage
    return obj


# ==============================================================================
# 2D GEOMETRY & BMESH PRIMITIVE HELPERS
# ==============================================================================

def _point_in_poly(x, y, poly):
    n = len(poly)
    if n < 3:
        return False
    inside = False
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        dy = (yj - yi) if abs(yj - yi) > 1e-12 else 1e-12
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / dy + xi):
            inside = not inside
        j = i
    return inside


def _dedup_poly(pts, min_dist=0.15):
    if not pts:
        return []
    out = [pts[0]]
    for p in pts[1:]:
        if math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) >= min_dist:
            out.append(p)
    if len(out) > 2 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < min_dist:
        out.pop()
    return out


def _add_prism_poly(bm, poly_xy, z_bot, z_top, mat_top=0, mat_side=0, mat_bot=None, smooth_sides=False):
    """Extrudes a 2D polygon cleanly from z_bot to z_top using mathutils.geometry.tessellate_polygon."""
    pts = _dedup_poly(poly_xy, min_dist=0.12)
    n = len(pts)
    if n < 3:
        return 0
    tris = _geom.tessellate_polygon([[Vector((p[0], p[1])) for p in pts]])
    if not tris:
        return 0

    bot_v = [bm.verts.new((x, y, z_bot)) for x, y in pts]
    top_v = [bm.verts.new((x, y, z_top)) for x, y in pts]
    added = 0

    for i0, i1, i2 in tris:
        v0, v1, v2 = top_v[i0], top_v[i1], top_v[i2]
        nz = (v1.co - v0.co).cross(v2.co - v0.co).z
        try:
            f = bm.faces.new((v0, v1, v2) if nz >= 0.0 else (v0, v2, v1))
            f.material_index = mat_top
            added += 1
        except ValueError:
            pass

        if mat_bot is not None:
            b0, b1, b2 = bot_v[i0], bot_v[i1], bot_v[i2]
            try:
                fb = bm.faces.new((b0, b2, b1) if nz >= 0.0 else (b0, b1, b2))
                fb.material_index = mat_bot
                added += 1
            except ValueError:
                pass

    # Compute signed area to orient side quads outward
    area2 = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    ccw = area2 >= 0.0
    for i in range(n):
        j = (i + 1) % n
        quad = (bot_v[i], bot_v[j], top_v[j], top_v[i]) if ccw else (bot_v[j], bot_v[i], top_v[i], top_v[j])
        try:
            fs = bm.faces.new(quad)
            fs.material_index = mat_side
            fs.smooth = smooth_sides
            added += 1
        except ValueError:
            pass
    return added


def _assign_mat_verts(verts, mat_index, smooth=None):
    """O(1) material assignment to newly created BMesh faces via vertex link_faces."""
    seen = set()
    for v in verts:
        for f in v.link_faces:
            if f not in seen:
                seen.add(f)
                f.material_index = mat_index
                if smooth is not None:
                    f.smooth = smooth


def _add_box(bm, cx, cy, cz, sx, sy, sz, yaw=0.0, mat_index=0):
    """Adds an oriented box centered at (cx, cy, cz)."""
    m = Matrix.Translation((cx, cy, cz)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Diagonal((sx, sy, sz, 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    _assign_mat_verts(ret["verts"], mat_index)
    return ret["verts"]


def _add_strut(bm, p0, p1, radius=0.14, segments=6, mat_index=0):
    """Adds a solid cylinder/beam strut between p0 and p1."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    dv = v1 - v0
    ln = dv.length
    if ln < 1e-3:
        return
    mid = (v0 + v1) * 0.5
    quat = Vector((0.0, 0.0, 1.0)).rotation_difference(dv.normalized())
    mat_x = Matrix.Translation(mid) @ quat.to_matrix().to_4x4()
    ret = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segments,
        radius1=radius, radius2=radius, depth=ln, matrix=mat_x,
    )
    _assign_mat_verts(ret["verts"], mat_index)


def _add_rect_beam(bm, p0, p1, width=0.28, height=0.35, mat_index=0):
    """Adds a crisp rectangular steel beam/rib between p0 and p1."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    dv = v1 - v0
    ln = dv.length
    if ln < 1e-3:
        return
    mid = (v0 + v1) * 0.5
    yaw = math.atan2(dv.y, dv.x)
    pitch = -math.asin(max(-1.0, min(1.0, dv.z / ln)))
    m = Matrix.Translation(mid) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(pitch, 4, 'Y') @ Matrix.Diagonal((ln, width, height, 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    _assign_mat_verts(ret["verts"], mat_index)


def _add_tapered_strut(bm, p0, p1, r0=0.14, r1=0.10, segments=8, mat_index=0, smooth=False):
    """Adds a tapered cylinder/cone strut between p0 and p1."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    dv = v1 - v0
    ln = dv.length
    if ln < 1e-3:
        return
    mid = (v0 + v1) * 0.5
    quat = Vector((0.0, 0.0, 1.0)).rotation_difference(dv.normalized())
    mat_x = Matrix.Translation(mid) @ quat.to_matrix().to_4x4()
    ret = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segments,
        radius1=r0, radius2=r1, depth=ln, matrix=mat_x,
    )
    _assign_mat_verts(ret["verts"], mat_index, smooth=smooth)


def _add_chamfered_pier(bm, cx, cy, z0, z1, wx, wy, chamfer=0.18, yaw=0.0, mat_index=0):
    """Adds an 8-sided chamfered rectangular architectural pier/pilaster from z0 to z1."""
    if z1 <= z0 + 1e-3:
        return
    hx = 0.5 * wx
    hy = 0.5 * wy
    c = min(chamfer, 0.36 * wx, 0.36 * wy)
    if c <= 1e-3:
        _add_box(bm, cx, cy, 0.5 * (z0 + z1), wx, wy, z1 - z0, yaw=yaw, mat_index=mat_index)
        return
    profile = [
        (-hx + c, -hy), (hx - c, -hy),
        (hx, -hy + c), (hx, hy - c),
        (hx - c, hy), (-hx + c, hy),
        (-hx, hy - c), (-hx, -hy + c),
    ]
    ca, sa = math.cos(yaw), math.sin(yaw)
    vb, vt = [], []
    for lx, ly in profile:
        px = cx + lx * ca - ly * sa
        py = cy + lx * sa + ly * ca
        vb.append(bm.verts.new((px, py, z0)))
        vt.append(bm.verts.new((px, py, z1)))
    m = len(profile)
    for k in range(m):
        kn = (k + 1) % m
        try:
            f = bm.faces.new((vb[k], vb[kn], vt[kn], vt[k]))
            f.material_index = mat_index
        except ValueError:
            pass
    for cap in (tuple(reversed(vb)), tuple(vt)):
        try:
            f = bm.faces.new(cap)
            f.material_index = mat_index
        except ValueError:
            pass


def _add_sloped_cabin(
    bm, base_mat,
    x_b0, x_b1, y_b, z_b,
    x_t0, x_t1, y_t, z_t,
    mat_side=2, mat_roof=0, mat_front=None,
):
    """Adds a lofted trapezoidal/raked cabin or superstructure in local yacht coordinates."""
    pts = [
        (x_b0, -y_b, z_b), (x_b1, -y_b, z_b), (x_b1, y_b, z_b), (x_b0, y_b, z_b),
        (x_t0, -y_t, z_t), (x_t1, -y_t, z_t), (x_t1, y_t, z_t), (x_t0, y_t, z_t),
    ]
    vs = [bm.verts.new(base_mat @ Vector(p)) for p in pts]
    front_mi = mat_side if mat_front is None else mat_front
    faces = [
        ((vs[0], vs[1], vs[5], vs[4]), mat_side),    # starboard
        ((vs[2], vs[3], vs[7], vs[6]), mat_side),    # port
        ((vs[1], vs[2], vs[6], vs[5]), front_mi),    # forward raked windshield
        ((vs[3], vs[0], vs[4], vs[7]), mat_side),    # aft bulkhead
        ((vs[4], vs[5], vs[6], vs[7]), mat_roof),    # roof
        ((vs[3], vs[2], vs[1], vs[0]), mat_roof),    # underside
    ]
    for q, mi in faces:
        try:
            f = bm.faces.new(q)
            f.material_index = mi
        except ValueError:
            pass


def _add_organic_tree(bm, tx, ty, tz, height, is_birch, seed_i, mat_bark, mat_birch, mat_pine):
    """
    Builds a botanical branching deciduous birch/linden or rugged Baltic Scots pine
    with flared tapered trunk, primary & secondary wood limbs, and 20-26 irregular
    overlapping faceted leaf/needle clusters (zero lollipop clay balls).
    """
    ang0 = (seed_i * 2.39996) % math.tau

    def _add_foliage_tuft(cx, cy, cz, rx, ry, rz, yaw, pitch, mat_idx, salt):
        m_f = (
            Matrix.Translation((cx, cy, cz))
            @ Matrix.Rotation(yaw, 4, 'Z')
            @ Matrix.Rotation(pitch, 4, 'X')
            @ Matrix.Diagonal((rx, ry, rz, 1.0))
        )
        ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0, matrix=m_f)
        # Organic vertex displacement so tufts read as natural ragged leaf clusters, never smooth balls
        for vi, v in enumerate(ret["verts"]):
            d = Vector((v.co.x - cx, v.co.y - cy, v.co.z - cz))
            wob = 0.80 + 0.36 * abs(math.sin(salt * 3.17 + vi * 2.13))
            v.co.x = cx + d.x * wob
            v.co.y = cy + d.y * wob
            v.co.z = cz + d.z * (0.85 + 0.25 * math.cos(salt * 1.9 + vi * 1.7))
        _assign_mat_verts(ret["verts"], mat_idx, smooth=False)

    if is_birch:
        mid_z = tz + height * 0.38
        lean_x = math.cos(ang0) * 0.26
        lean_y = math.sin(ang0) * 0.26
        # Flared root collar + tapered birch/deciduous trunk
        _add_tapered_strut(bm, (tx, ty, tz - 0.14), (tx + lean_x * 0.4, ty + lean_y * 0.4, tz + height * 0.16), r0=0.20, r1=0.13, segments=7, mat_index=mat_bark)
        _add_tapered_strut(bm, (tx + lean_x * 0.4, ty + lean_y * 0.4, tz + height * 0.15), (tx + lean_x, ty + lean_y, mid_z), r0=0.13, r1=0.085, segments=6, mat_index=mat_bark)
        # 5 primary angled limbs + secondary forks + layered ragged leaf clusters
        for bi in range(5):
            ba = ang0 + bi * (math.tau / 5.0) + 0.30 * math.sin(seed_i + bi * 1.7)
            reach = height * (0.22 + 0.045 * (bi % 3))
            bz = tz + height * (0.78 + 0.05 * ((bi + seed_i) % 3) - 0.04 * (bi % 2))
            bx = tx + lean_x + math.cos(ba) * reach
            by = ty + lean_y + math.sin(ba) * reach
            _add_tapered_strut(bm, (tx + lean_x, ty + lean_y, mid_z), (bx, by, bz), r0=0.065, r1=0.028, segments=5, mat_index=mat_bark)
            # 2 secondary branch forks + 4 irregular foliage clusters per limb (20+ clusters total)
            for fk in (-1, 1):
                fa = ba + fk * 0.55
                fx = bx + math.cos(fa) * (reach * 0.46)
                fy = by + math.sin(fa) * (reach * 0.46)
                fz = bz + height * (0.08 + 0.03 * fk)
                _add_tapered_strut(bm, (bx, by, bz), (fx, fy, fz), r0=0.030, r1=0.014, segments=4, mat_index=mat_bark)
                rad = height * (0.095 + 0.022 * ((seed_i + bi + fk) % 3))
                _add_foliage_tuft(fx, fy, fz, rad * 1.35, rad * 0.96, rad * 0.72, fa, 0.24 * fk, mat_birch, seed_i + bi * 7 + fk)
                _add_foliage_tuft(
                    0.55 * bx + 0.45 * fx, 0.55 * by + 0.45 * fy, fz - height * 0.06,
                    rad * 1.18, rad * 0.88, rad * 0.65, fa + 0.7, -0.18 * fk, mat_birch, seed_i + bi * 11 + fk * 3,
                )
        # Crown apex tuft pair
        rad_t = height * 0.115
        _add_foliage_tuft(tx + lean_x, ty + lean_y, tz + height * 0.93, rad_t * 1.25, rad_t * 1.05, rad_t * 0.72, ang0, 0.15, mat_birch, seed_i + 41)
        _add_foliage_tuft(tx + lean_x + 0.25, ty + lean_y - 0.20, tz + height * 0.88, rad_t * 1.10, rad_t * 0.90, rad_t * 0.65, ang0 + 1.2, -0.12, mat_birch, seed_i + 53)
    else:
        top_x = tx + math.cos(ang0) * 0.18
        top_y = ty + math.sin(ang0) * 0.18
        # Flared coastal Baltic pine trunk
        _add_tapered_strut(bm, (tx, ty, tz - 0.14), (top_x, top_y, tz + height * 0.92), r0=0.22, r1=0.055, segments=7, mat_index=mat_bark)
        n_whorls = 5
        for wi in range(n_whorls):
            frac = wi / (n_whorls - 1)
            wz = tz + height * (0.42 + 0.46 * frac)
            w_rad = height * (0.25 * (1.0 - 0.52 * frac) + 0.05)
            n_b = 5 if wi < 3 else 4
            for bi in range(n_b):
                ba = ang0 + wi * 1.25 + bi * (math.tau / n_b) + 0.18 * math.sin(seed_i + wi + bi)
                sx_t = tx + (top_x - tx) * frac
                sy_t = ty + (top_y - ty) * frac
                bx = sx_t + math.cos(ba) * w_rad
                by = sy_t + math.sin(ba) * w_rad
                bz = wz + 0.12 * w_rad * (1.0 if wi >= 2 else -0.4)
                _add_tapered_strut(bm, (sx_t, sy_t, wz), (bx, by, bz), r0=0.055 * (1.0 - 0.4 * frac), r1=0.018, segments=4, mat_index=mat_bark)
                pr = w_rad * 0.54
                _add_foliage_tuft(bx, by, bz + 0.10, pr * 1.38, pr * 0.95, pr * 0.44, ba, 0.14, mat_pine, seed_i + wi * 13 + bi * 5)
        _add_foliage_tuft(top_x, top_y, tz + height * 0.95, height * 0.10, height * 0.09, height * 0.065, ang0, 0.1, mat_pine, seed_i + 71)


def _add_extruded_strip(bm, pts, half_w, z_top_fn, z_bot_fn, mat_top=0, mat_side=0, cap_ends=True):
    """Extrudes a continuous road/walkway/curb strip along a 2D polyline."""
    if len(pts) < 2:
        return 0
    left_t, right_t, left_b, right_b = [], [], [], []
    n = len(pts)
    for i in range(n):
        x, y = pts[i]
        if i == 0:
            dx, dy = pts[1][0] - x, pts[1][1] - y
        elif i == n - 1:
            dx, dy = x - pts[n - 2][0], y - pts[n - 2][1]
        else:
            dx, dy = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1]
        ln = math.hypot(dx, dy)
        if ln < 1e-4:
            dx, dy, ln = 1.0, 0.0, 1.0
        nx, ny = (-dy / ln) * half_w, (dx / ln) * half_w
        zt = z_top_fn(x, y, i)
        zb = z_bot_fn(x, y, zt, i)
        left_t.append(bm.verts.new((x + nx, y + ny, zt)))
        right_t.append(bm.verts.new((x - nx, y - ny, zt)))
        left_b.append(bm.verts.new((x + nx, y + ny, zb)))
        right_b.append(bm.verts.new((x - nx, y - ny, zb)))

    added = 0
    for i in range(n - 1):
        for q, mi in (
            ((right_t[i], right_t[i + 1], left_t[i + 1], left_t[i]), mat_top),
            ((left_b[i], left_b[i + 1], left_t[i + 1], left_t[i]), mat_side),
            ((right_t[i], right_t[i + 1], right_b[i + 1], right_b[i]), mat_side),
        ):
            try:
                f = bm.faces.new(q)
                f.material_index = mi
                added += 1
            except ValueError:
                pass
    if cap_ends:
        for cap in (
            (left_b[0], left_t[0], right_t[0], right_b[0]),
            (right_b[-1], right_t[-1], left_t[-1], left_b[-1]),
        ):
            try:
                f = bm.faces.new(cap)
                f.material_index = mat_side
                added += 1
            except ValueError:
                pass
    return added


def _catmull_rom_2d(ctrl_pts, subdiv=6):
    """Smooth Catmull-Rom interpolation across 2D control stations."""
    if len(ctrl_pts) < 3:
        return list(ctrl_pts)
    ext = [ctrl_pts[0]] + list(ctrl_pts) + [ctrl_pts[-1]]
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        steps = subdiv if i < len(ext) - 3 else subdiv + 1
        for s in range(steps):
            t = s / subdiv
            t2 = t * t
            t3 = t2 * t
            x = 0.5 * (
                (2.0 * p1[0])
                + (-p0[0] + p2[0]) * t
                + (2.0 * p0[0] - 5.0 * p1[0] + 4.0 * p2[0] - p3[0]) * t2
                + (-p0[0] + 3.0 * p1[0] - 3.0 * p2[0] + p3[0]) * t3
            )
            y = 0.5 * (
                (2.0 * p1[1])
                + (-p0[1] + p2[1]) * t
                + (2.0 * p0[1] - 5.0 * p1[1] + 4.0 * p2[1] - p3[1]) * t2
                + (-p0[1] + 3.0 * p1[1] - 3.0 * p2[1] + p3[1]) * t3
            )
            out.append((x, y))
    return out


# ==============================================================================
# 1. AUTHENTIC KZ-2 OFFICE COMPLEX (TWIN STEPPED BOOMERANG/F-WINGS + DIAGRID)
# ==============================================================================

def _loft_ribbon_tier(
    bm_wall, bm_sky, stations, z_bot, z_top,
    mat_wall=0, mat_mullion=1, mat_roof_deck=2,
    mat_slab=3, mat_clear_glass=4, mat_timber=5, mat_louver=6,
    mat_travertine=7, mat_glow=8,
    add_diagrid_skylight=False, skylight_inset=1.4, crown_rise=1.25,
    parapet_h=1.1, floor_h=4.0,
    recess_ground_colonnade=False,
    add_3d_mullions=True,
    use_travertine_grid=True,
    bay_recess=0.58,
    add_terrace_balustrade_in=False,
    add_skybridge_truss=False,
):
    """
    Lofts a contemporary glass-and-travertine stepped architectural wing along ((ox, oy), (ix, iy)):
    - Recessed blue-grey low-E curtain-wall bays inset behind a sculpted travertine & titanium grid
    - Monumental chamfered architectural portal colonnade piers & timber/lit soffits (ground 2 floors)
    - Scattered subtle warm interior ceiling-cove floor glow pockets behind recessed glazing
    - Deep chamfered travertine end-cap portal frames & horizontal spandrel belt courses
    - Sculpted travertine parapet fascia + cantilevered brushed-titanium coping cap
    - Optional +/-45 deg X-braced diagrid skylight roof with 3D titanium ridge & truss ribs
    """
    n = len(stations)
    if n < 2:
        return

    def _station_basis(idx):
        (ox, oy), (ix, iy) = stations[idx]
        dx, dy = ix - ox, iy - oy
        w = max(math.hypot(dx, dy), 2.0)
        ux, uy = dx / w, dy / w  # points outer -> inner across wing width
        return ox, oy, ix, iy, w, ux, uy

    def _add_facade_band(st_list, zb, zt, cap_ends=True):
        ob, ot, ib, it = [], [], [], []
        for (ox, oy), (ix, iy) in st_list:
            ob.append(bm_wall.verts.new((ox, oy, zb)))
            ot.append(bm_wall.verts.new((ox, oy, zt)))
            ib.append(bm_wall.verts.new((ix, iy, zb)))
            it.append(bm_wall.verts.new((ix, iy, zt)))
        for i in range(n - 1):
            for quad, mi in (
                ((ob[i], ob[i + 1], ot[i + 1], ot[i]), mat_wall),
                ((ib[i + 1], ib[i], it[i], it[i + 1]), mat_wall),
                ((ot[i], ot[i + 1], it[i + 1], it[i]), mat_roof_deck),
                ((ib[i], ib[i + 1], ob[i + 1], ob[i]), mat_mullion),
            ):
                try:
                    f = bm_wall.faces.new(quad)
                    f.material_index = mi
                except ValueError:
                    pass
        if cap_ends:
            for cap in (
                (ib[0], ob[0], ot[0], it[0]),
                (ob[-1], ib[-1], it[-1], ot[-1]),
            ):
                try:
                    f = bm_wall.faces.new(cap)
                    f.material_index = mat_wall
                except ValueError:
                    pass

    # Recessed glass-bay stations (inset inward by bay_recess behind travertine/titanium exoskeleton)
    rec = bay_recess if (use_travertine_grid and bay_recess > 0.05) else 0.0
    glass_stations = []
    for i in range(n):
        ox, oy, ix, iy, w, ux, uy = _station_basis(i)
        r_side = min(rec, w * 0.14)
        end_dx, end_dy = 0.0, 0.0
        if rec > 0.05 and (i == 0 or i == n - 1):
            nx_i = 1 if i == 0 else n - 2
            cx0 = 0.5 * (ox + ix)
            cy0 = 0.5 * (oy + iy)
            cx1 = 0.5 * (stations[nx_i][0][0] + stations[nx_i][1][0])
            cy1 = 0.5 * (stations[nx_i][0][1] + stations[nx_i][1][1])
            tx, ty = cx1 - cx0, cy1 - cy0
            tl = max(math.hypot(tx, ty), 1e-4)
            er = min(0.50, tl * 0.22)
            end_dx, end_dy = (tx / tl) * er, (ty / tl) * er
        glass_stations.append((
            (ox + ux * r_side + end_dx, oy + uy * r_side + end_dy),
            (ix - ux * r_side + end_dx, iy - uy * r_side + end_dy),
        ))

    # 1. Main Structural Envelope (with optional 7.8m double-height chamfered portal colonnade on Tier 1)
    has_colonnade = recess_ground_colonnade and (z_top - z_bot) >= 12.0
    if has_colonnade:
        z_col_top = z_bot + 7.75
        rec_stations = []
        for i in range(n):
            (gox, goy), _ = glass_stations[i]
            _, _, ix, iy, _, ux, uy = _station_basis(i)
            # ux, uy point outer->inner, so moving inward from ix is -ux, -uy
            rec_stations.append(((gox, goy), (ix - ux * 3.4, iy - uy * 3.4)))
        _add_facade_band(rec_stations, z_bot, z_col_top, cap_ends=True)
        _add_facade_band(glass_stations, z_col_top, z_top, cap_ends=True)

        # Monumental chamfered travertine portal colonnade piers along the arcade rim
        pier_pts = []
        acc_len = 0.0
        for i in range(n):
            ox, oy, ix, iy, w, ux, uy = _station_basis(i)
            px, py = ix - ux * 0.85, iy - uy * 0.85
            if i == 0:
                yaw_p = math.atan2(stations[1][1][1] - iy, stations[1][1][0] - ix)
                pier_pts.append((px, py, yaw_p, True))
            else:
                pix_prev, piy_prev = stations[i - 1][1]
                seg_d = math.hypot(ix - pix_prev, iy - piy_prev)
                acc_len += seg_d
                yaw_p = math.atan2(iy - piy_prev, ix - pix_prev)
                if i == n - 1 or acc_len >= 10.5:
                    pier_pts.append((px, py, yaw_p, i == n - 1))
                    acc_len = 0.0

        for px, py, yaw_p, _is_end in pier_pts:
            _add_chamfered_pier(bm_wall, px, py, z_bot, z_bot + 0.85, 1.32, 1.42, chamfer=0.20, yaw=yaw_p, mat_index=mat_mullion)
            _add_chamfered_pier(bm_wall, px, py, z_bot + 0.85, z_col_top - 0.55, 1.14, 1.24, chamfer=0.22, yaw=yaw_p, mat_index=mat_travertine)
            _add_chamfered_pier(bm_wall, px, py, z_col_top - 0.55, z_col_top + 0.04, 1.36, 1.46, chamfer=0.18, yaw=yaw_p, mat_index=mat_mullion)

        # Continuous travertine & titanium architrave lintel, timber soffit & warm cove strips
        for i in range(n - 1):
            _, _, ix0, iy0, _, ux0, uy0 = _station_basis(i)
            _, _, ix1, iy1, _, ux1, uy1 = _station_basis(i + 1)
            a0 = (ix0 - ux0 * 0.85, iy0 - uy0 * 0.85)
            a1 = (ix1 - ux1 * 0.85, iy1 - uy1 * 0.85)
            _add_rect_beam(bm_wall, (a0[0], a0[1], z_col_top - 0.28), (a1[0], a1[1], z_col_top - 0.28), width=1.22, height=0.66, mat_index=mat_travertine)
            _add_rect_beam(bm_wall, (a0[0], a0[1], z_col_top - 0.64), (a1[0], a1[1], z_col_top - 0.64), width=1.28, height=0.12, mat_index=mat_mullion)
            # Timber arcade soffit & warm recessed downlight cove under overhang
            s0 = (ix0 - ux0 * 2.15, iy0 - uy0 * 2.15)
            s1 = (ix1 - ux1 * 2.15, iy1 - uy1 * 2.15)
            _add_rect_beam(bm_wall, (s0[0], s0[1], z_col_top - 0.07), (s1[0], s1[1], z_col_top - 0.07), width=2.25, height=0.10, mat_index=mat_timber)
            _add_rect_beam(bm_wall, (s0[0], s0[1], z_col_top - 0.14), (s1[0], s1[1], z_col_top - 0.14), width=0.28, height=0.06, mat_index=mat_glow)
            # Ground-floor granite arcade paving & recessed storefront mullions
            w0 = (ix0 - ux0 * 1.95, iy0 - uy0 * 1.95, z_bot + 0.08)
            w1 = (ix1 - ux1 * 1.95, iy1 - uy1 * 1.95, z_bot + 0.08)
            _add_rect_beam(bm_wall, w0, w1, width=3.1, height=0.14, mat_index=mat_roof_deck)
            g0 = (ix0 - ux0 * 3.4, iy0 - uy0 * 3.4)
            g1 = (ix1 - ux1 * 3.4, iy1 - uy1 * 3.4)
            seg_g = math.hypot(g1[0] - g0[0], g1[1] - g0[1])
            yaw_g = math.atan2(g1[1] - g0[1], g1[0] - g0[0])
            n_gm = max(1, int(round(seg_g / 3.6)))
            for gi in range(n_gm):
                tg = gi / n_gm
                _add_box(bm_wall, g0[0] + tg * (g1[0] - g0[0]), g0[1] + tg * (g1[1] - g0[1]), 0.5 * (z_bot + z_col_top), 0.14, 0.30, z_col_top - z_bot, yaw=yaw_g, mat_index=mat_mullion)
            _add_rect_beam(bm_wall, (g0[0], g0[1], z_bot + 3.9), (g1[0], g1[1], z_bot + 3.9), width=0.26, height=0.22, mat_index=mat_mullion)
    else:
        _add_facade_band(glass_stations, z_bot, z_top, cap_ends=True)

    # 2. Interior Floor Slabs visible behind the low-E glass every 4.0m
    n_floors = max(1, int(round((z_top - z_bot) / floor_h)))
    for fl in range(1, n_floors):
        zf = z_bot + fl * floor_h
        if zf >= z_top - 0.5:
            continue
        slab_out, slab_in = [], []
        for (ox, oy), (ix, iy) in glass_stations:
            dx, dy = ix - ox, iy - oy
            w = max(math.hypot(dx, dy), 2.0)
            ux, uy = dx / w, dy / w
            slab_out.append(bm_wall.verts.new((ox + ux * 0.35, oy + uy * 0.35, zf)))
            slab_in.append(bm_wall.verts.new((ix - ux * 0.35, iy - uy * 0.35, zf)))
        for i in range(n - 1):
            try:
                fs = bm_wall.faces.new((slab_out[i], slab_out[i + 1], slab_in[i + 1], slab_in[i]))
                fs.material_index = mat_slab
            except ValueError:
                pass

    # 3. Sculpted Travertine Architectural Grid, Anodized Mullions & Recessed Interior Light Pockets
    if add_3d_mullions:
        z_start_m = (z_bot + 8.0) if has_colonnade else z_bot
        m_h = z_top - z_start_m

        if use_travertine_grid:
            # Horizontal 8.0m Travertine Spandrel Belt Courses + 4.0m Anodized Titanium Transoms
            # Placed at inset=0.30m from outer stations so depth=0.68m spans [-0.04m .. +0.64m] into 0.58m glass
            for side_idx in (0, 1):
                sign_in = 1.0 if side_idx == 0 else -1.0
                for fl_idx in range(n_floors + 1):
                    fl_z = z_bot + fl_idx * floor_h
                    if fl_z < z_start_m - 0.15 or fl_z > z_top + 0.15:
                        continue
                    is_major = (fl_idx % 2 == 0) or abs(fl_z - z_start_m) < 0.25 or abs(fl_z - z_top) < 0.25
                    for i in range(n - 1):
                        if side_idx == 1 and has_colonnade and fl_z < z_bot + 7.9:
                            continue
                        _, _, _, _, _, ux0, uy0 = _station_basis(i)
                        _, _, _, _, _, ux1, uy1 = _station_basis(i + 1)
                        p0 = stations[i][side_idx]
                        p1 = stations[i + 1][side_idx]
                        if is_major:
                            q0 = (p0[0] + sign_in * ux0 * 0.28, p0[1] + sign_in * uy0 * 0.28, fl_z)
                            q1 = (p1[0] + sign_in * ux1 * 0.28, p1[1] + sign_in * uy1 * 0.28, fl_z)
                            _add_rect_beam(bm_wall, q0, q1, width=0.68, height=0.82, mat_index=mat_travertine)
                            _add_rect_beam(bm_wall, (q0[0], q0[1], fl_z - 0.45), (q1[0], q1[1], fl_z - 0.45), width=0.72, height=0.12, mat_index=mat_mullion)
                        else:
                            q0 = (p0[0] + sign_in * ux0 * 0.44, p0[1] + sign_in * uy0 * 0.44, fl_z)
                            q1 = (p1[0] + sign_in * ux1 * 0.44, p1[1] + sign_in * uy1 * 0.44, fl_z)
                            _add_rect_beam(bm_wall, q0, q1, width=0.34, height=0.22, mat_index=mat_mullion)

            # Vertical Chamfered Travertine Pilasters (~7.2m bays), Anodized Sub-Mullions & Scattered Interior Glow Pockets
            if m_h > 1.5:
                for side_idx in (0, 1):
                    sign_in = 1.0 if side_idx == 0 else -1.0
                    zb_side = z_start_m if side_idx == 1 else z_bot
                    if zb_side >= z_top - 0.5:
                        continue
                    for i in range(n - 1):
                        ax, ay = stations[i][side_idx]
                        bx, by = stations[i + 1][side_idx]
                        _, _, _, _, _, ux0, uy0 = _station_basis(i)
                        _, _, _, _, _, ux1, uy1 = _station_basis(i + 1)
                        seg_l = math.hypot(bx - ax, by - ay)
                        n_bays = max(1, int(round(seg_l / 7.2)))
                        bay_l = seg_l / n_bays
                        yaw_f = math.atan2(by - ay, bx - ax)
                        m_cz = 0.5 * (zb_side + z_top)
                        col_h = z_top - zb_side
                        for fi in range(n_bays):
                            t0 = fi / n_bays
                            t1 = (fi + 1) / n_bays
                            ux_b = ux0 + t0 * (ux1 - ux0)
                            uy_b = uy0 + t0 * (uy1 - uy0)
                            px = ax + t0 * (bx - ax) + sign_in * ux_b * 0.24
                            py = ay + t0 * (by - ay) + sign_in * uy_b * 0.24
                            if not (i == 0 and fi == 0):
                                _add_chamfered_pier(bm_wall, px, py, zb_side, z_top, 0.92, 0.72, chamfer=0.14, yaw=yaw_f, mat_index=mat_travertine)
                            # Two vertical anodized aluminum sub-mullions inside each bay
                            for sub_f in (0.333, 0.667):
                                ts = t0 + sub_f * (t1 - t0)
                                uxs = ux0 + ts * (ux1 - ux0)
                                uys = uy0 + ts * (uy1 - uy0)
                                sx = ax + ts * (bx - ax) + sign_in * uxs * 0.44
                                sy = ay + ts * (by - ay) + sign_in * uys * 0.44
                                _add_box(bm_wall, sx, sy, m_cz, 0.13, 0.34, col_h, yaw=yaw_f, mat_index=mat_mullion)
                            # Scattered warm architectural interior ceiling-cove pockets (~32% of bays, non-striped!)
                            tm = 0.5 * (t0 + t1)
                            uxm = ux0 + tm * (ux1 - ux0)
                            uym = uy0 + tm * (uy1 - uy0)
                            if bay_l > 3.2:
                                bx_c = ax + tm * (bx - ax) + sign_in * uxm * 0.53
                                by_c = ay + tm * (by - ay) + sign_in * uym * 0.53
                                pocket_w = max(1.8, bay_l - 1.25)
                                for fl_k in range(n_floors):
                                    z_fl_b = z_bot + fl_k * floor_h
                                    if z_fl_b < zb_side - 0.1 or z_fl_b + floor_h > z_top + 0.1:
                                        continue
                                    if (i * 7 + fi * 5 + fl_k * 3 + side_idx * 11) % 11 in (0, 4, 8):
                                        # Recessed subtle warm ceiling cove at top of office bay + clear glazing overlay
                                        _add_box(bm_wall, bx_c, by_c, z_fl_b + floor_h - 0.62, pocket_w, 0.08, 0.32, yaw=yaw_f, mat_index=mat_glow)
                                        _add_box(bm_wall, bx_c - sign_in * uxm * 0.04, by_c - sign_in * uym * 0.04, z_fl_b + 0.5 * floor_h, pocket_w, 0.03, floor_h - 0.92, yaw=yaw_f, mat_index=mat_clear_glass)

            # Monumental End-Cap Portal Frames (i == 0 and i == n - 1) so wing ends read crisp from afar
            for end_idx in (0, n - 1):
                ox, oy, ix, iy, w, ux, uy = _station_basis(end_idx)
                adj = 1 if end_idx == 0 else n - 2
                cx0 = 0.5 * (ox + ix)
                cy0 = 0.5 * (oy + iy)
                cx1 = 0.5 * (stations[adj][0][0] + stations[adj][1][0])
                cy1 = 0.5 * (stations[adj][0][1] + stations[adj][1][1])
                yaw_end = math.atan2(iy - oy, ix - ox)
                tx, ty = cx1 - cx0, cy1 - cy0
                tl = max(math.hypot(tx, ty), 1e-4)
                tux, tuy = tx / tl, ty / tl  # points inward along wing length
                # Corner chamfered travertine portal piers (full wing height down to z_bot on outer corner!)
                _add_chamfered_pier(bm_wall, ox + ux * 0.35 + tux * 0.35, oy + uy * 0.35 + tuy * 0.35, z_bot, z_top, 1.55, 1.55, chamfer=0.24, yaw=yaw_end, mat_index=mat_travertine)
                z_in_end = z_start_m if has_colonnade else z_bot
                _add_chamfered_pier(bm_wall, ix - ux * 0.35 + tux * 0.35, iy - uy * 0.35 + tuy * 0.35, z_in_end, z_top, 1.55, 1.55, chamfer=0.24, yaw=yaw_end, mat_index=mat_travertine)
                # Horizontal travertine spandrels & titanium mullions across recessed end-cap glass
                go_e, gi_e = glass_stations[end_idx]
                gi_e_col = (ix - ux * 3.4, iy - uy * 3.4) if has_colonnade else gi_e
                for fl_idx in range(n_floors + 1):
                    fl_z = z_bot + fl_idx * floor_h
                    if fl_z < z_bot - 0.1 or fl_z > z_top + 0.1:
                        continue
                    is_col_lvl = has_colonnade and fl_z < z_start_m - 0.1
                    is_maj = (fl_idx % 2 == 0) or abs(fl_z - z_top) < 0.25
                    off_e = 0.28 if (is_maj and not is_col_lvl) else 0.14
                    end_i_pt = gi_e_col if is_col_lvl else gi_e
                    e_a = (go_e[0] - tux * off_e, go_e[1] - tuy * off_e, fl_z)
                    e_b = (end_i_pt[0] - tux * off_e, end_i_pt[1] - tuy * off_e, fl_z)
                    _add_rect_beam(bm_wall, e_a, e_b, width=0.68 if (is_maj and not is_col_lvl) else 0.30, height=0.80 if (is_maj and not is_col_lvl) else 0.22, mat_index=mat_travertine if (is_maj and not is_col_lvl) else mat_mullion)
                z_em_b = z_start_m if has_colonnade else z_bot
                for sub_e in (0.25, 0.50, 0.75):
                    ex_m = go_e[0] + sub_e * (gi_e[0] - go_e[0]) - tux * 0.12
                    ey_m = go_e[1] + sub_e * (gi_e[1] - go_e[1]) - tuy * 0.12
                    _add_box(bm_wall, ex_m, ey_m, 0.5 * (z_em_b + z_top), 0.16, 0.34, z_top - z_em_b, yaw=yaw_end, mat_index=mat_mullion)
                if has_colonnade:
                    for sub_e in (0.25, 0.50, 0.75):
                        ex_m = go_e[0] + sub_e * (gi_e_col[0] - go_e[0]) - tux * 0.10
                        ey_m = go_e[1] + sub_e * (gi_e_col[1] - go_e[1]) - tuy * 0.10
                        _add_box(bm_wall, ex_m, ey_m, 0.5 * (z_bot + z_start_m), 0.15, 0.30, z_start_m - z_bot, yaw=yaw_end, mat_index=mat_mullion)
        else:
            # Lightweight anodized mullions for glazed skybridge links
            fl_z = z_start_m + floor_h
            while fl_z <= z_top + 0.1:
                for side_idx in (0, 1):
                    for i in range(n - 1):
                        p0 = stations[i][side_idx]
                        p1 = stations[i + 1][side_idx]
                        _add_rect_beam(bm_wall, (p0[0], p0[1], fl_z), (p1[0], p1[1], fl_z), width=0.34, height=0.28, mat_index=mat_mullion)
                fl_z += floor_h
            if m_h > 1.5:
                m_cz = 0.5 * (z_start_m + z_top)
                for side_idx in (0, 1):
                    for i in range(n - 1):
                        ax, ay = stations[i][side_idx]
                        bx, by = stations[i + 1][side_idx]
                        seg_l = math.hypot(bx - ax, by - ay)
                        n_fins = max(1, int(round(seg_l / 5.4)))
                        yaw_f = math.atan2(by - ay, bx - ax)
                        for fi in range(n_fins):
                            t = fi / n_fins
                            _add_box(bm_wall, ax + t * (bx - ax), ay + t * (by - ay), m_cz, 0.14, 0.34, m_h, yaw=yaw_f, mat_index=mat_mullion)

    # 4. Sculpted Travertine Roof Parapet Fascia + Cantilevered Titanium Coping Cap
    for side_idx in (0, 1):
        sign_in = 1.0 if side_idx == 0 else -1.0
        pts_par = []
        for i in range(n):
            _, _, _, _, _, ux, uy = _station_basis(i)
            px, py = stations[i][side_idx]
            off_p = 0.28 if use_travertine_grid else 0.0
            pts_par.append((px + sign_in * ux * off_p, py + sign_in * uy * off_p))
        _add_extruded_strip(
            bm_wall, pts_par, 0.34 if use_travertine_grid else 0.26,
            lambda x, y, k: z_top + parapet_h * 0.84,
            lambda x, y, zt, k: z_top - 0.15,
            mat_top=mat_travertine if use_travertine_grid else mat_mullion,
            mat_side=mat_travertine if use_travertine_grid else mat_mullion,
            cap_ends=True,
        )
        _add_extruded_strip(
            bm_wall, pts_par, 0.44 if use_travertine_grid else 0.32,
            lambda x, y, k: z_top + parapet_h + 0.16,
            lambda x, y, zt, k: z_top + parapet_h * 0.84,
            mat_top=mat_mullion, mat_side=mat_mullion, cap_ends=True,
        )

    # 5. Stepped Roof Terrace Timber Deck & Continuous Clear-Glass Balustrade along inner setback rim
    if add_terrace_balustrade_in:
        deck_pts = []
        bal_pts = []
        for (ox, oy), (ix, iy) in stations:
            dx, dy = ox - ix, oy - iy
            w = max(math.hypot(dx, dy), 2.0)
            ux, uy = dx / w, dy / w
            deck_pts.append((ix + ux * 2.2, iy + uy * 2.2))
            bal_pts.append((ix + ux * 0.40, iy + uy * 0.40))
        _add_extruded_strip(
            bm_wall, deck_pts, 1.75,
            lambda x, y, k: z_top + 0.14,
            lambda x, y, zt, k: z_top - 0.02,
            mat_top=mat_timber, mat_side=mat_mullion, cap_ends=True,
        )
        _add_extruded_strip(
            bm_wall, bal_pts, 0.035,
            lambda x, y, k: z_top + parapet_h + 1.05,
            lambda x, y, zt, k: z_top + parapet_h - 0.02,
            mat_top=mat_clear_glass, mat_side=mat_clear_glass, cap_ends=True,
        )
        for i in range(n - 1):
            p0 = (bal_pts[i][0], bal_pts[i][1], z_top + parapet_h + 1.08)
            p1 = (bal_pts[i + 1][0], bal_pts[i + 1][1], z_top + parapet_h + 1.08)
            _add_rect_beam(bm_wall, p0, p1, width=0.09, height=0.07, mat_index=mat_mullion)
            _add_strut(bm_wall, (bal_pts[i][0], bal_pts[i][1], z_top + parapet_h), p0, radius=0.04, segments=6, mat_index=mat_mullion)

    # 6. Optional Exposed 3D Steel Diagrid Truss Frame wrapping Glazed Link Skybridges
    if add_skybridge_truss:
        for i in range(n - 1):
            o0, i0 = stations[i]
            o1, i1 = stations[i + 1]
            for e0, e1 in ((o0, o1), (i0, i1)):
                _add_rect_beam(bm_wall, (e0[0], e0[1], z_bot + 0.2), (e1[0], e1[1], z_top - 0.2), width=0.22, height=0.24, mat_index=mat_mullion)
                _add_rect_beam(bm_wall, (e0[0], e0[1], z_top - 0.2), (e1[0], e1[1], z_bot + 0.2), width=0.22, height=0.24, mat_index=mat_mullion)
            _add_rect_beam(bm_wall, (o0[0], o0[1], z_bot - 0.25), (i0[0], i0[1], z_bot - 0.25), width=0.45, height=0.55, mat_index=mat_mullion)

    # 7. Signature +/-45 deg X-braced diagrid skylight roof + physical 3D titanium ridge & ribs
    if add_diagrid_skylight and bm_sky is not None:
        sky_l, sky_c, sky_r = [], [], []
        for (ox, oy), (ix, iy) in stations:
            dx, dy = ix - ox, iy - oy
            w = max(math.hypot(dx, dy), 2.0)
            ux, uy = dx / w, dy / w
            ins = min(w * 0.24, skylight_inset)
            p_l = (ox + ux * ins, oy + uy * ins, z_top + 0.12)
            p_r = (ix - ux * ins, iy - uy * ins, z_top + 0.12)
            p_c = (0.5 * (p_l[0] + p_r[0]), 0.5 * (p_l[1] + p_r[1]), z_top + crown_rise)
            sky_l.append(p_l)
            sky_c.append(p_c)
            sky_r.append(p_r)

        vl = [bm_sky.verts.new(p) for p in sky_l]
        vc = [bm_sky.verts.new(p) for p in sky_c]
        vr = [bm_sky.verts.new(p) for p in sky_r]
        for i in range(n - 1):
            for q in (
                (vl[i], vl[i + 1], vc[i + 1], vc[i]),
                (vc[i], vc[i + 1], vr[i + 1], vr[i]),
            ):
                try:
                    f = bm_sky.faces.new(q)
                    f.material_index = 0
                except ValueError:
                    pass

        for cap in ((vl[0], vr[0], vc[0]), (vr[-1], vl[-1], vc[-1])):
            try:
                f = bm_sky.faces.new(cap)
                f.material_index = 1
            except ValueError:
                pass

        for i in range(n - 1):
            _add_rect_beam(bm_sky, sky_l[i], sky_l[i + 1], width=0.45, height=0.42, mat_index=1)
            _add_rect_beam(bm_sky, sky_r[i], sky_r[i + 1], width=0.45, height=0.42, mat_index=1)
            _add_rect_beam(bm_sky, sky_c[i], sky_c[i + 1], width=0.52, height=0.48, mat_index=1)
            _add_rect_beam(bm_sky, sky_l[i], sky_c[i], width=0.28, height=0.32, mat_index=1)
            _add_rect_beam(bm_sky, sky_c[i], sky_r[i], width=0.28, height=0.32, mat_index=1)
            _add_rect_beam(bm_sky, sky_l[i], sky_c[i + 1], width=0.20, height=0.24, mat_index=1)
            _add_rect_beam(bm_sky, sky_c[i], sky_l[i + 1], width=0.20, height=0.24, mat_index=1)
            _add_rect_beam(bm_sky, sky_r[i], sky_c[i + 1], width=0.20, height=0.24, mat_index=1)
            _add_rect_beam(bm_sky, sky_c[i], sky_r[i + 1], width=0.20, height=0.24, mat_index=1)
        _add_rect_beam(bm_sky, sky_l[-1], sky_c[-1], width=0.32, height=0.36, mat_index=1)
        _add_rect_beam(bm_sky, sky_c[-1], sky_r[-1], width=0.32, height=0.36, mat_index=1)


def _offset_polyline_pair(center_pts, w_outer_list, w_inner_list):
    """Generates smooth ((ox, oy), (ix, iy)) station pairs from a spine centerline."""
    n = len(center_pts)
    pairs = []
    for i in range(n):
        x, y = center_pts[i]
        if i == 0:
            dx, dy = center_pts[1][0] - x, center_pts[1][1] - y
        elif i == n - 1:
            dx, dy = x - center_pts[n - 2][0], y - center_pts[n - 2][1]
        else:
            dx, dy = center_pts[i + 1][0] - center_pts[i - 1][0], center_pts[i + 1][1] - center_pts[i - 1][1]
        ln = max(math.hypot(dx, dy), 1e-4)
        nx, ny = -dy / ln, dx / ln
        wo = w_outer_list[i]
        wi = w_inner_list[i]
        pairs.append(((x + nx * wo, y + ny * wo), (x - nx * wi, y - ny * wi)))
    return pairs


def _build_kz2_complex(col, mats):
    """
    Builds the contemporary glass-and-travertine twin linked boomerang/F-shaped KZ-2 office complex
    (`way/674245127`, X[-539.5..-276.2], Y[-76.6..+76.2], h=48.0m + 1.45m diagrid skylight):
    - Recessed blue-grey low-E curtain-wall bays inset behind sculpted travertine pilasters & spandrels
    - Monumental chamfered travertine portal colonnade piers & lit timber arcade soffits
    - Scattered subtle warm interior ceiling-cove glow bays behind clear recessed glazing
    - Stepped roof terraces with timber decks & 1.15m clear-glass balustrades
    - Glazed link skybridges with exposed 3D steel diagrid truss frames
    - Architectural rooftop technical louver screen crowns (`aluminum_louver`) + chiller manifolds
    """
    mat_cw = _resolve_mat(mats, ["kz2_curtain_wall"], "Fallback_KZ2_CW", (0.04, 0.11, 0.19, 1.0), metallic=0.45, roughness=0.06)
    mat_sky = _resolve_mat(mats, ["kz2_diagrid_skylight"], "Fallback_KZ2_Diagrid", (0.55, 0.60, 0.65, 1.0), metallic=0.72, roughness=0.14)
    mat_mul = _resolve_mat(mats, ["mullion", "brushed_stainless"], "Fallback_KZ2_Mullion", (0.20, 0.22, 0.25, 1.0), metallic=0.84, roughness=0.28)
    mat_granite = _resolve_mat(mats, ["plaza_granite_radial", "promenade_granite"], "Fallback_KZ2_Terrace", (0.48, 0.47, 0.46, 1.0), roughness=0.58)
    mat_slab = _resolve_mat(mats, ["concrete_slab", "tunnel_concrete"], "Fallback_KZ2_InteriorSlab", (0.20, 0.21, 0.23, 1.0), roughness=0.78)
    mat_clear = _resolve_mat(mats, ["atrium_clear_glass"], "Fallback_KZ2_ClearGlass", (0.72, 0.84, 0.92, 1.0), metallic=0.1, roughness=0.04)
    mat_timber = _resolve_mat(mats, ["visitor_wood_slat", "cottage_wall_wood"], "Fallback_KZ2_TerraceDeck", (0.42, 0.28, 0.16, 1.0), roughness=0.70)
    mat_louver = _resolve_mat(mats, ["aluminum_louver", "mullion", "brushed_stainless"], "Fallback_KZ2_Louver", (0.28, 0.30, 0.33, 1.0), metallic=0.84, roughness=0.32)
    mat_travertine = _resolve_mat(mats, ["travertine_warm", "east_pavilion_stone"], "Fallback_KZ2_Travertine", (0.62, 0.56, 0.47, 1.0), roughness=0.56)
    mat_glow = _resolve_mat(
        mats, [], "Mat_KZ2_Interior_Glow", (0.98, 0.80, 0.50, 1.0),
        metallic=0.0, roughness=0.35, emission_color=(1.0, 0.76, 0.42, 1.0), emission_strength=1.05,
    )

    bm_wall = bmesh.new()
    bm_sky = bmesh.new()

    # 1. Outer North-West C/7 Boomerang Wing (12 floors @ 4.0m = 48.0m)
    outer_ctrl = [
        (-520.0, -75.0),
        (-520.5, -36.0),
        (-521.0, 2.0),
        (-520.5, 34.0),
        (-514.5, 53.5),
        (-497.0, 62.5),
        (-472.0, 60.5),
        (-422.0, 53.5),
        (-368.0, 46.2),
        (-318.0, 39.2),
        (-281.0, 34.5),
    ]
    outer_spine = _catmull_rom_2d(outer_ctrl, subdiv=3)
    ns = len(outer_spine)
    wo_arr = [16.5 - 5.5 * (i / max(1, ns - 1)) ** 1.4 for i in range(ns)]

    # Tier 1: Floors 1-4 (Z=0.25..16.0m) with recessed double-height chamfered portal colonnade
    wi_t1 = [20.5 - 6.0 * (i / max(1, ns - 1)) for i in range(ns)]
    st_t1 = _offset_polyline_pair(outer_spine, wo_arr, wi_t1)
    _loft_ribbon_tier(
        bm_wall, None, st_t1, 0.25, 16.0,
        mat_wall=0, mat_mullion=1, mat_roof_deck=2, mat_slab=3, mat_clear_glass=4, mat_timber=5, mat_louver=6,
        mat_travertine=7, mat_glow=8,
        add_diagrid_skylight=False, parapet_h=0.62, recess_ground_colonnade=True,
        use_travertine_grid=True, bay_recess=0.58, add_terrace_balustrade_in=True,
    )

    # Tier 2: Floors 5-8 (Z=16.0..32.0m) - setback terrace with timber deck & glass balustrade
    wi_t2 = [13.5 - 4.0 * (i / max(1, ns - 1)) for i in range(ns)]
    st_t2 = _offset_polyline_pair(outer_spine, wo_arr, wi_t2)
    _loft_ribbon_tier(
        bm_wall, None, st_t2, 16.0, 32.0,
        mat_wall=0, mat_mullion=1, mat_roof_deck=2, mat_slab=3, mat_clear_glass=4, mat_timber=5, mat_louver=6,
        mat_travertine=7, mat_glow=8,
        add_diagrid_skylight=False, parapet_h=0.62,
        use_travertine_grid=True, bay_recess=0.58, add_terrace_balustrade_in=True,
    )

    # Tier 3: Floors 9-12 (Z=32.0..48.0m) - upper boomerang spine + sculpted parapet + diagrid skylight
    wi_t3 = [6.5 - 1.5 * (i / max(1, ns - 1)) for i in range(ns)]
    st_t3 = _offset_polyline_pair(outer_spine, wo_arr, wi_t3)
    _loft_ribbon_tier(
        bm_wall, bm_sky, st_t3, 32.0, 48.0,
        mat_wall=0, mat_mullion=1, mat_roof_deck=1, mat_slab=3, mat_clear_glass=4, mat_timber=5, mat_louver=6,
        mat_travertine=7, mat_glow=8,
        add_diagrid_skylight=True, skylight_inset=2.2, crown_rise=1.45, parapet_h=1.35,
        use_travertine_grid=True, bay_recess=0.58,
    )

    # 2. Inner Nested L-Wing (9 floors @ 4.0m = 36.0m)
    inner_ctrl = [
        (-453.0, -70.5),
        (-454.5, -36.0),
        (-455.5, -2.0),
        (-451.0, 14.0),
        (-432.0, 18.5),
        (-395.0, 12.0),
        (-345.0, 4.0),
        (-297.0, -3.5),
    ]
    inner_spine = _catmull_rom_2d(inner_ctrl, subdiv=3)
    ni = len(inner_spine)

    # Tier 1: Floors 1-6 (Z=0.25..24.0m) with recessed ground colonnade along parking lot & terrace balustrade
    wo_i1 = [14.5 - 2.0 * (i / max(1, ni - 1)) for i in range(ni)]
    wi_i1 = [17.0 - 4.0 * (i / max(1, ni - 1)) for i in range(ni)]
    st_i1 = _offset_polyline_pair(inner_spine, wo_i1, wi_i1)
    _loft_ribbon_tier(
        bm_wall, None, st_i1, 0.25, 24.0,
        mat_wall=0, mat_mullion=1, mat_roof_deck=2, mat_slab=3, mat_clear_glass=4, mat_timber=5, mat_louver=6,
        mat_travertine=7, mat_glow=8,
        add_diagrid_skylight=False, parapet_h=0.62, recess_ground_colonnade=True,
        use_travertine_grid=True, bay_recess=0.58, add_terrace_balustrade_in=True,
    )

    # Tier 2: Floors 7-9 (Z=24.0..36.0m) - upper stepped spine + X-braced diagrid skylight
    wo_i2 = [11.5 - 2.0 * (i / max(1, ni - 1)) for i in range(ni)]
    wi_i2 = [9.5 - 2.0 * (i / max(1, ni - 1)) for i in range(ni)]
    st_i2 = _offset_polyline_pair(inner_spine, wo_i2, wi_i2)
    _loft_ribbon_tier(
        bm_wall, bm_sky, st_i2, 24.0, 36.0,
        mat_wall=0, mat_mullion=1, mat_roof_deck=1, mat_slab=3, mat_clear_glass=4, mat_timber=5, mat_louver=6,
        mat_travertine=7, mat_glow=8,
        add_diagrid_skylight=True, skylight_inset=2.0, crown_rise=1.20, parapet_h=1.25,
        use_travertine_grid=True, bay_recess=0.58,
    )

    # 3. Glazed East Atrium Link Hall & Exposed-Truss Skybridge (Z=0.25..20.0m)
    link_stations = [
        ((-325.0, 28.0), (-325.0, 6.0)),
        ((-302.0, 24.5), (-302.0, 3.0)),
        ((-284.0, 21.5), (-284.0, 1.0)),
    ]
    _loft_ribbon_tier(
        bm_wall, bm_sky, link_stations, 0.25, 20.0,
        mat_wall=4, mat_mullion=1, mat_roof_deck=1, mat_slab=3, mat_clear_glass=4, mat_timber=5, mat_louver=6,
        mat_travertine=7, mat_glow=8,
        add_diagrid_skylight=True, skylight_inset=1.8, crown_rise=1.05, parapet_h=0.85,
        use_travertine_grid=False, bay_recess=0.0, add_skybridge_truss=True,
    )

    # 4. West-Central Glazed Link Skybridge (Z=12.0..24.0m) spanning open courtyard with 3D diagrid truss frame
    west_link_stations = [
        ((-502.0, 32.0), (-502.0, 10.0)),
        ((-482.0, 32.0), (-482.0, 10.0)),
        ((-464.0, 30.0), (-464.0, 10.0)),
    ]
    _loft_ribbon_tier(
        bm_wall, bm_sky, west_link_stations, 12.0, 24.0,
        mat_wall=4, mat_mullion=1, mat_roof_deck=1, mat_slab=3, mat_clear_glass=4, mat_timber=5, mat_louver=6,
        mat_travertine=7, mat_glow=8,
        add_diagrid_skylight=True, skylight_inset=1.8, crown_rise=1.10, parapet_h=0.80,
        use_travertine_grid=False, bay_recess=0.0, add_skybridge_truss=True,
    )

    # 5. Architectural Rooftop Technical Louver Screen Crowns (vertical titanium ribs + acoustic louvers + coping)
    for px, py, pz, sx, sy, sz, yaw in (
        (-516.0, 12.0, 48.0, 11.2, 24.0, 3.4, 0.0),
        (-420.0, 52.0, 48.0, 25.0, 9.0, 3.4, -0.14),
        (-453.0, -34.0, 36.0, 9.2, 20.0, 3.0, 0.0),
        (-365.0, 7.0, 36.0, 19.0, 8.2, 3.0, -0.16),
    ):
        # Recessed technical louver box core
        _add_box(bm_wall, px, py, pz + sz * 0.5, sx, sy, sz, yaw=yaw, mat_index=6)
        # Travertine architectural base plinth collar + shadow reveal
        _add_box(bm_wall, px, py, pz + 0.25, sx + 0.45, sy + 0.45, 0.50, yaw=yaw, mat_index=7)
        # Projecting horizontal acoustic louver blades & overhanging titanium crown cornice
        for l_z in (pz + 0.85, pz + 1.45, pz + 2.05, pz + 2.65):
            if l_z < pz + sz - 0.15:
                _add_box(bm_wall, px, py, l_z, sx + 0.32, sy + 0.32, 0.14, yaw=yaw, mat_index=1)
        _add_box(bm_wall, px, py, pz + sz + 0.18, sx + 0.72, sy + 0.72, 0.28, yaw=yaw, mat_index=1)
        # Perimeter vertical titanium structural louver mullions
        ca, sa = math.cos(yaw), math.sin(yaw)
        n_rx = max(2, int(round(sx / 3.8)))
        n_ry = max(2, int(round(sy / 3.8)))
        for rx_i in range(n_rx + 1):
            lx = -0.5 * sx + (rx_i / n_rx) * sx
            for sgn_y in (-1.0, 1.0):
                ly = sgn_y * (0.5 * sy + 0.12)
                _add_box(bm_wall, px + lx * ca - ly * sa, py + lx * sa + ly * ca, pz + 0.5 * sz, 0.18, 0.28, sz + 0.1, yaw=yaw, mat_index=1)
        for ry_i in range(1, n_ry):
            ly = -0.5 * sy + (ry_i / n_ry) * sy
            for sgn_x in (-1.0, 1.0):
                lx = sgn_x * (0.5 * sx + 0.12)
                _add_box(bm_wall, px + lx * ca - ly * sa, py + lx * sa + ly * ca, pz + 0.5 * sz, 0.28, 0.18, sz + 0.1, yaw=yaw, mat_index=1)
        # Pair of rooftop chiller fans / condenser drums + insulated manifold bridge
        for off in (-0.26, 0.26):
            fx = px + (sx * off if sx > sy else 0.0) * ca - (sy * off if sy >= sx else 0.0) * sa
            fy = py + (sx * off if sx > sy else 0.0) * sa + (sy * off if sy >= sx else 0.0) * ca
            _add_strut(bm_wall, (fx, fy, pz + sz + 0.30), (fx, fy, pz + sz + 0.98), radius=1.15, segments=12, mat_index=1)
            _add_strut(bm_wall, (fx, fy, pz + sz + 0.98), (fx, fy, pz + sz + 1.12), radius=1.22, segments=12, mat_index=6)

    # 6. Dramatic Cantilevered Steel-and-Glass Entrance Canopies with Tension Tie-Rods
    canopy_specs = [
        (-352.0, -14.5, 4.9, 24.0, 5.8, -0.15, (0.0, -1.0)),  # South parking entrance
        (-277.0, 18.0, 5.1, 6.0, 20.0, 0.0, (1.0, 0.0)),      # East viaduct entrance
        (-446.0, -32.0, 4.9, 5.5, 16.0, 0.0, (-1.0, 0.0)),    # West courtyard entrance
    ]
    for cx, cy, cz, sx, sy, cyaw, (nx_t, ny_t) in canopy_specs:
        _add_box(bm_wall, cx, cy, cz, sx, sy, 0.28, yaw=cyaw, mat_index=1)
        _add_box(bm_wall, cx, cy, cz + 0.18, sx - 0.5, sy - 0.5, 0.08, yaw=cyaw, mat_index=4)
        for k_tie in (-0.35, 0.35):
            tx = cx + (sx * k_tie if sx > sy else nx_t * sx * 0.4)
            ty = cy + (sy * k_tie if sy >= sx else ny_t * sy * 0.4)
            bx = tx - nx_t * 2.6
            by = ty - ny_t * 2.6
            _add_strut(bm_wall, (tx, ty, cz + 0.12), (bx, by, cz + 2.85), radius=0.055, segments=6, mat_index=1)

    obj_wall = _finalize_bmesh_obj(
        bm_wall, "Mesh_Lakhta_KZ2_CurtainWall", "Lakhta_KZ2_Complex_CurtainWall",
        col, [mat_cw, mat_mul, mat_granite, mat_slab, mat_clear, mat_timber, mat_louver, mat_travertine, mat_glow], stage=5,
    )
    obj_sky = _finalize_bmesh_obj(
        bm_sky, "Mesh_Lakhta_KZ2_Diagrid_Skylights", "Lakhta_KZ2_Diagrid_Skylights",
        col, [mat_sky, mat_mul], stage=5,
    )
    return obj_wall, obj_sky


# ==============================================================================
# 2. KZ-2 COURTYARD PLAZA, SURFACE PARKING LOT & N-S VIADUCT OVERPASS
# ==============================================================================

def _build_kz2_plaza_and_parking(col, mats):
    """
    Builds the continuous KZ-2 granite plaza & stylobate (X[-565..-248.5], Y[-132..+140]),
    landscaped sunken courtyard, coastal pedestrian/cycleway strip, KPP 2/3 gatehouses,
    and the western/southern surface parking lot with 48 detailed parked cars.
    """
    mat_granite = _resolve_mat(mats, ["plaza_granite_radial", "promenade_granite"], "Fallback_KZ2_Granite", (0.48, 0.47, 0.46, 1.0), roughness=0.58)
    mat_dark_gran = _resolve_mat(mats, ["waterfront_granite", "embankment"], "Fallback_KZ2_DarkGranite", (0.26, 0.27, 0.28, 1.0), roughness=0.62)
    mat_lawn = _resolve_mat(mats, ["promenade_lawn"], "Fallback_KZ2_Lawn", (0.14, 0.28, 0.10, 1.0), roughness=0.85)
    mat_asphalt = _resolve_mat(mats, ["road_asphalt"], "Fallback_KZ2_Asphalt", (0.11, 0.115, 0.12, 1.0), roughness=0.78)
    mat_line = _resolve_mat(mats, ["visitor_white_sculpt", "podium"], "Fallback_KZ2_Paint", (0.86, 0.87, 0.88, 1.0), roughness=0.55)
    mat_lamp = _resolve_mat(mats, ["street_lamp_warm"], "Fallback_KZ2_Lamp", (1.0, 0.82, 0.50, 1.0), emission_color=(1.0, 0.82, 0.50, 1.0), emission_strength=12.0)
    mat_dark_metal = _resolve_mat(mats, ["crane_dark", "mullion"], "Fallback_KZ2_DarkMetal", (0.14, 0.15, 0.17, 1.0), metallic=0.8, roughness=0.35)
    mat_cw = _resolve_mat(mats, ["kz2_curtain_wall"], "Fallback_KZ2_KPP_Glass", (0.04, 0.10, 0.18, 1.0), metallic=0.45, roughness=0.08)
    mat_timber = _resolve_mat(mats, ["visitor_wood_slat", "cottage_wall_wood"], "Fallback_KZ2_BenchWood", (0.42, 0.28, 0.16, 1.0), roughness=0.72)
    mat_birch = _resolve_mat(mats, ["baltic_birch_foliage"], "Fallback_KZ2_CourtBirch", (0.12, 0.24, 0.06, 1.0), roughness=0.70)
    mat_pine = _resolve_mat(mats, ["baltic_pine_foliage"], "Fallback_KZ2_CourtPine", (0.045, 0.11, 0.042, 1.0), roughness=0.76)
    mat_bark = _resolve_mat(mats, ["tree_trunk_bark", "visitor_wood_slat"], "Fallback_KZ2_Bark", (0.28, 0.20, 0.14, 1.0), roughness=0.84)

    bm = bmesh.new()

    # 1. Main KZ-2 Granite Plaza Apron (strictly west of X=-248.5m, south of Y=+140.0m)
    # Follows exact coastal promenade contour from (-568,-162) east to (-437.3,-173.2) -> (-361,-129) -> (-248.5,-130)
    # so it seals 100% seamlessly against the NW Harbor Quay & HERO_PENINSULA_POLY!
    plaza_poly = [
        (-568.0, -162.0),
        (-559.1, -161.1),
        (-545.4, -156.3),
        (-503.8, -148.6),
        (-477.5, -177.6),
        (-451.6, -173.5),
        (-437.3, -173.2),
        (-432.5, -140.1),
        (-361.0, -129.0),
        (-248.5, -130.0),
        (-248.5, 140.0),
        (-568.0, 140.0),
    ]
    _add_prism_poly(bm, plaza_poly, -1.60, 0.24, mat_top=0, mat_side=1)

    # 2. Raised West Courtyard Stylobate Terrace (X[-546..-416], Y[-78..+78]) at Z=+0.95m
    # Cleanly envelops the X=-437 Granite_Embankment parapet (Z=+0.85m) inside the courtyard deck!
    west_terrace = [
        (-546.0, -78.0),
        (-416.0, -78.0),
        (-416.0, 78.0),
        (-546.0, 78.0),
    ]
    _add_prism_poly(bm, west_terrace, 0.20, 0.95, mat_top=0, mat_side=1)

    # Stepped granite stairs along the East & South edges of the raised west terrace
    for st_i in range(4):
        z_s = 0.25 + (st_i + 1) * 0.175
        x_s = -416.0 + (3 - st_i) * 0.85
        _add_box(bm, x_s, -45.0, z_s * 0.5 + 0.12, 0.90, 56.0, z_s - 0.24, mat_index=1)
        y_s = -78.0 - (3 - st_i) * 0.85
        _add_box(bm, -482.0, y_s, z_s * 0.5 + 0.12, 126.0, 0.90, z_s - 0.24, mat_index=1)

    # 3. Landscaped Green Lawn Planters & Dark Granite Curbs in Courtyard & Embankment Strip
    lawn_boxes = [
        (-490.0, -32.0, 26.0, 42.0, 1.08),   # Inner sunken courtyard lawn
        (-512.0, -100.0, 52.0, 14.0, 0.42),  # SW coastal lawn planter
        (-420.0, -100.0, 72.0, 14.0, 0.42),  # South coastal lawn planter
        (-318.0, -100.0, 78.0, 14.0, 0.42),  # SE KZ-2 lawn planter (west of viaduct)
        (-372.0, 131.5, 96.0, 9.0, 0.42),    # North landscaped median (north of tech buildings, south of Vysotnaya)
        (-492.0, 88.0, 22.0, 8.0, 0.42),     # NW courtyard flank planter (south of Gazprom Lakhta)
    ]
    for lx, ly, sx, sy, zt in lawn_boxes:
        _add_box(bm, lx, ly, zt - 0.12, sx + 0.7, sy + 0.7, 0.26, mat_index=1)
        _add_box(bm, lx, ly, zt + 0.02, sx, sy, 0.16, mat_index=2)

    # 4. Western/Southern Surface Parking Lot (X[-413..-282], Y[-75..-16], Z=+0.27m)
    park_x0, park_x1 = -413.0, -282.0
    park_y0, park_y1 = -75.0, -16.0
    _add_box(bm, 0.5 * (park_x0 + park_x1), 0.5 * (park_y0 + park_y1), 0.26, park_x1 - park_x0, park_y1 - park_y0, 0.06, mat_index=3)

    # Parking lane curbed median islands + white parking stall stripes (4 horizontal bay rows)
    row_ys = [-67.0, -52.5, -38.0, -23.5]
    for ry in row_ys:
        # Median curb between double rows
        if ry in (-52.5, -23.5):
            _add_box(bm, -347.5, ry + 7.2, 0.34, 118.0, 1.2, 0.16, mat_index=1)
        # White stall stripes every 2.75m along X[-404..-292]
        x_st = -404.0
        while x_st <= -292.0:
            _add_box(bm, x_st, ry, 0.30, 0.14, 5.2, 0.02, mat_index=4)
            x_st += 2.75

    # Northern Service Roadways (way/1215950378 & way/1099939170) at Z=+0.27m
    for rpts, hw in (
        ([(-264.0, 54.0), (-276.0, 55.0), (-566.0, 97.5)], 3.8),
        ([(-331.0, 125.0), (-491.0, 128.5), (-491.0, 105.0)], 3.6),
        ([(-566.0, -95.0), (-496.0, -88.0), (-261.0, -48.5)], 3.5),
    ):
        _add_extruded_strip(
            bm, rpts, hw,
            lambda x, y, k: 0.28,
            lambda x, y, zt, k: 0.22,
            mat_top=3, mat_side=1, cap_ends=True,
        )

    # 5. Coastal Promenade Walkway & Cycleway along Y=-111..-126 (connects west to harbor & east to X=-248.5)
    _add_extruded_strip(
        bm, [(-568.0, -124.8), (-475.0, -113.0), (-248.5, -113.0)], 2.2,
        lambda x, y, k: 0.30,
        lambda x, y, zt, k: 0.22,
        mat_top=1, mat_side=1, cap_ends=True,
    )

    # 6. Security Gatehouses КПП 2 & КПП 3 strictly west of X=-248.5m
    for kx, ky, ks_x, ks_y in (
        (-252.6, 110.6, 7.6, 4.8),   # КПП 2
        (-252.6, 91.1, 7.6, 13.0),   # КПП 3
    ):
        _add_box(bm, kx, ky, 1.95, ks_x, ks_y, 3.4, mat_index=7)
        _add_box(bm, kx, ky, 3.80, ks_x + 1.4, ks_y + 1.4, 0.35, mat_index=6)

    # 7. Plaza & Parking Light Poles (warm 3000K architectural streetlamps)
    lamp_coords = [
        (-540.0, -118.0), (-485.0, -118.0), (-430.0, -118.0), (-375.0, -118.0), (-320.0, -118.0),
        (-395.0, -45.3), (-347.5, -45.3), (-300.0, -45.3),
        (-395.0, -16.3), (-347.5, -16.3), (-300.0, -16.3),
        (-490.0, -48.0), (-490.0, -16.0),
    ]
    for lx, ly in lamp_coords:
        zb = 0.95 if (-546 <= lx <= -416 and -78 <= ly <= 78) else 0.26
        _add_strut(bm, (lx, ly, zb), (lx, ly, zb + 5.2), radius=0.09, segments=6, mat_index=6)
        _add_box(bm, lx + 0.35, ly, zb + 5.2, 0.95, 0.28, 0.14, mat_index=6)
        _add_box(bm, lx + 0.55, ly, zb + 5.08, 0.45, 0.20, 0.08, mat_index=5)

    # 7B. Courtyard Timber-and-Steel Benches, Pergola Canopies, Bollards, Crosswalks & 32 Organic Trees
    bench_spots = [
        (-474.0, -52.0, 0.95, 0.0), (-474.0, -34.0, 0.95, 0.0), (-474.0, -16.0, 0.95, 0.0),
        (-474.0, 2.0, 0.95, 0.0), (-502.0, -45.0, 0.95, 0.0), (-502.0, -25.0, 0.95, 0.0),
        (-522.0, -90.0, 0.26, 0.5 * math.pi), (-455.0, -90.0, 0.26, 0.5 * math.pi),
        (-395.0, -90.0, 0.26, 0.5 * math.pi), (-335.0, -90.0, 0.26, 0.5 * math.pi),
        (-525.0, -120.0, 0.26, 0.5 * math.pi), (-410.0, -120.0, 0.26, 0.5 * math.pi),
        (-310.0, -120.0, 0.26, 0.5 * math.pi), (-285.0, -90.0, 0.26, 0.5 * math.pi),
    ]
    for bx, by, zb, byaw in bench_spots:
        _add_box(bm, bx, by, zb + 0.42, 0.65, 2.4, 0.10, yaw=byaw, mat_index=8)
        _add_box(bm, bx, by - 0.85, zb + 0.20, 0.52, 0.12, 0.40, yaw=byaw, mat_index=6)
        _add_box(bm, bx, by + 0.85, zb + 0.20, 0.52, 0.12, 0.40, yaw=byaw, mat_index=6)

    # Courtyard architectural timber-and-steel pergola shelters & warm yard bollard lights
    for px, py, zb in ((-488.0, -64.0, 0.95), (-490.0, 4.0, 0.95), (-352.0, -90.0, 0.26)):
        for cx_o in (-3.2, 3.2):
            for cy_o in (-2.2, 2.2):
                _add_strut(bm, (px + cx_o, py + cy_o, zb), (px + cx_o, py + cy_o, zb + 3.2), radius=0.09, segments=6, mat_index=6)
        _add_box(bm, px, py, zb + 3.25, 7.2, 5.2, 0.14, mat_index=6)
        for sl in range(-5, 6):
            _add_box(bm, px + sl * 0.62, py, zb + 3.36, 0.12, 5.0, 0.12, mat_index=8)

    # 18 courtyard & plaza path bollard lights
    for bx, by in (
        (-480.0, -60.0), (-480.0, -40.0), (-480.0, -20.0), (-480.0, 0.0),
        (-535.0, -96.0), (-470.0, -96.0), (-415.0, -96.0), (-360.0, -96.0), (-305.0, -96.0),
        (-425.0, 84.0), (-375.0, 84.0), (-325.0, 84.0), (-280.0, 84.0),
        (-555.0, -108.0), (-500.0, -108.0), (-445.0, -108.0), (-385.0, -108.0), (-290.0, -108.0),
    ):
        zb = 0.95 if (-546 <= bx <= -416 and -78 <= by <= 78) else 0.26
        _add_strut(bm, (bx, by, zb), (bx, by, zb + 0.92), radius=0.09, segments=8, mat_index=6)
        _add_strut(bm, (bx, by, zb + 0.80), (bx, by, zb + 0.96), radius=0.085, segments=8, mat_index=5)

    # 6 Zebra Pedestrian Crosswalks across KZ-2 service roads & parking approaches
    crosswalk_specs = [
        (-285.0, 56.5, 0.14, 7.4),
        (-355.0, 66.5, 0.14, 7.4),
        (-435.0, 78.2, 0.14, 7.4),
        (-347.5, -77.5, 0.0, 6.8),
        (-468.0, -83.5, 0.15, 7.0),
        (-272.0, -50.2, 0.15, 7.0),
    ]
    for cwx, cwy, cyaw, cww in crosswalk_specs:
        for si in range(-4, 5):
            sx = cwx + si * 0.85 * math.cos(cyaw + 0.5 * math.pi)
            sy = cwy + si * 0.85 * math.sin(cyaw + 0.5 * math.pi)
            _add_box(bm, sx, sy, 0.305, cww * 0.48, 0.42, 0.025, yaw=cyaw, mat_index=4)

    # 32 Multi-Lobe Organic Birch & Baltic Pine Trees inside Courtyard & Plaza Planters
    court_trees = [
        (-490.0, -46.0, 1.10, 6.4, True), (-490.0, -32.0, 1.10, 7.6, False), (-490.0, -18.0, 1.10, 6.8, True),
        (-486.0, -2.0, 1.10, 7.2, True), (-496.0, 14.0, 1.10, 6.5, False),
        (-534.0, -100.0, 0.44, 7.0, True), (-514.0, -100.0, 0.44, 7.8, False), (-494.0, -100.0, 0.44, 6.6, True),
        (-448.0, -100.0, 0.44, 7.4, False), (-422.0, -100.0, 0.44, 6.8, True), (-394.0, -100.0, 0.44, 7.5, False),
        (-350.0, -100.0, 0.44, 6.9, True), (-320.0, -100.0, 0.44, 7.6, False), (-290.0, -100.0, 0.44, 6.5, True),
        (-412.0, 131.5, 0.44, 7.4, False), (-392.0, 131.5, 0.44, 6.7, True), (-372.0, 131.5, 0.44, 7.6, False),
        (-352.0, 131.5, 0.44, 6.8, True), (-332.0, 131.5, 0.44, 7.5, False),
        (-498.0, 88.0, 0.44, 7.0, True), (-485.0, 88.0, 0.44, 7.4, False), (-554.0, 55.0, 0.26, 6.6, True),
        (-552.0, 10.0, 0.26, 7.2, False), (-552.0, -24.0, 0.26, 6.8, True), (-552.0, -58.0, 0.26, 7.5, False),
        (-272.0, -18.0, 0.26, 6.7, True), (-272.0, 10.0, 0.26, 7.3, False), (-272.0, 38.0, 0.26, 6.6, True),
        (-472.0, -120.0, 0.26, 6.4, True), (-390.0, -120.0, 0.26, 7.1, False), (-340.0, -120.0, 0.26, 6.5, True),
        (-285.0, -120.0, 0.26, 7.2, False),
    ]
    for ti, (tx, ty, tz, th, is_birch) in enumerate(court_trees):
        _add_organic_tree(bm, tx, ty, tz, th, is_birch, ti + 11, mat_bark=11, mat_birch=9, mat_pine=10)

    obj_plaza = _finalize_bmesh_obj(
        bm, "Mesh_Lakhta_KZ2_Courtyard_Plaza", "Lakhta_KZ2_Courtyard_Plaza",
        col, [
            mat_granite, mat_dark_gran, mat_lawn, mat_asphalt, mat_line, mat_lamp,
            mat_dark_metal, mat_cw, mat_timber, mat_birch, mat_pine, mat_bark,
        ],
        stage=3,
    )

    # 8. Parked & Circulating Vehicles across KZ-2 Parking, Viaduct & Harbor Marina (72 vehicles)
    obj_cars = _build_parked_cars(col, mats)
    return obj_plaza, obj_cars


def _add_car_bmesh(
    bm, cx, cy, cz, yaw,
    body_mat_idx, glass_mat_idx, tire_mat_idx, alloy_mat_idx,
    head_mat_idx, tail_mat_idx, trim_mat_idx, plate_mat_idx,
    suv=False,
):
    """
    Adds a sleek sculpted 3D executive sedan or crossover/SUV (O(1) direct BMesh, ZERO LEGO boxes):
    - 10-station smooth-shaded aerodynamic lower bodywork (sloped hood, sculpted fender shoulders,
      tapered nose & tail, recessed dark front grille w/ alloy surround & rear diffuser w/ dual exhausts)
    - 5-station contoured aerodynamic greenhouse & arched painted roof w/ physical A/B/C pillars,
      tapered side wing mirrors, plus rear spoiler & twin alloy roof rails on crossovers
    - Swept LED headlamps, full-width glossy ruby-crimson LED tailbar (`car_taillight_red`),
      front & rear license plates
    - 4 wheel-arch fender flares, beveled 14-segment vulcanized rubber tires (`car_rubber_tire`)
      resting flush on asphalt (Z=cz), and recessed 5-spoke machined alloy rims (`car_alloy_wheel`)
    """
    L = 4.78 if suv else 4.68
    W = 1.94 if suv else 1.86
    hw = 0.5 * W
    r_w = 0.365 if suv else 0.325
    wx_f = 0.302 * L
    wx_r = -0.302 * L
    z_sill = 0.23 if suv else 0.185
    z_belt = 1.00 if suv else 0.87
    z_nose = 0.82 if suv else 0.66
    z_roof = 1.66 if suv else 1.42

    ca, sa = math.cos(yaw), math.sin(yaw)

    def _pt(lx, ly, lz):
        return Vector((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, cz + lz))

    def _add_quad(p0, p1, p2, p3, mi, smooth=False):
        try:
            f = bm.faces.new((bm.verts.new(p0), bm.verts.new(p1), bm.verts.new(p2), bm.verts.new(p3)))
            f.material_index = mi
            f.smooth = smooth
            return f
        except ValueError:
            return None

    def _add_local_box(lx, ly, lz, sx, sy, sz, mi, pitch=0.0, roll=0.0, smooth=False):
        hx, hy, hz = 0.5 * sx, 0.5 * sy, 0.5 * sz
        cp, sp = math.cos(pitch), math.sin(pitch)
        cr, sr = math.cos(roll), math.sin(roll)
        corners = [
            (-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
            (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz),
        ]
        vs = []
        for dx, dy, dz in corners:
            # Roll around X, then Pitch around Y
            dy1 = dy * cr - dz * sr
            dz1 = dy * sr + dz * cr
            dx2 = dx * cp + dz1 * sp
            dz2 = -dx * sp + dz1 * cp
            vs.append(bm.verts.new(_pt(lx + dx2, ly + dy1, lz + dz2)))
        for q in (
            (vs[0], vs[3], vs[2], vs[1]), (vs[4], vs[5], vs[6], vs[7]),
            (vs[0], vs[1], vs[5], vs[4]), (vs[2], vs[3], vs[7], vs[6]),
            (vs[1], vs[2], vs[6], vs[5]), (vs[3], vs[0], vs[4], vs[7]),
        ):
            try:
                f = bm.faces.new(q)
                f.material_index = mi
                f.smooth = smooth
            except ValueError:
                pass

    def _add_local_strut(p0_l, p1_l, r0, r1, sides, mi, smooth=True, cap=True):
        v0 = _pt(*p0_l)
        v1 = _pt(*p1_l)
        d = v1 - v0
        if d.length < 1e-4:
            return
        a = d.normalized()
        ref = Vector((0.0, 0.0, 1.0)) if abs(a.z) < 0.90 else Vector((1.0, 0.0, 0.0))
        u = ref.cross(a).normalized()
        v = a.cross(u).normalized()
        ring0, ring1 = [], []
        step = 2.0 * math.pi / sides
        for i in range(sides):
            ci, si = math.cos(i * step), math.sin(i * step)
            off = u * ci + v * si
            ring0.append(bm.verts.new(v0 + off * r0))
            ring1.append(bm.verts.new(v1 + off * r1))
        for i in range(sides):
            inext = (i + 1) % sides
            try:
                f = bm.faces.new((ring0[i], ring0[inext], ring1[inext], ring1[i]))
                f.material_index = mi
                f.smooth = smooth
            except ValueError:
                pass
        if cap:
            for c_verts in (tuple(reversed(ring0)), tuple(ring1)):
                try:
                    fc = bm.faces.new(c_verts)
                    fc.material_index = mi
                    fc.smooth = False
                except ValueError:
                    pass

    # -------------------------------------------------------------------------
    # 1. 10-Station Sculpted Aerodynamic Lower Bodywork Loft (Smooth Clearcoat)
    #    Each station: (x_frac, w_bot, w_mid, w_top, z_bot, z_mid, z_top, z_crown)
    # -------------------------------------------------------------------------
    z_mid_b = z_sill + (z_belt - z_sill) * 0.44
    z_trunk = (z_belt + 0.04) if suv else (z_belt + 0.01)
    stations = [
        (-0.500, 0.72, 0.80, 0.76, z_sill + 0.14, z_mid_b + 0.06, z_trunk - 0.09, z_trunk - 0.08),
        (-0.478, 0.86, 0.94, 0.89, z_sill + 0.05, z_mid_b + 0.02, z_trunk - 0.02, z_trunk + 0.01),
        (-0.375, 0.92, 0.99, 0.94, z_sill,        z_mid_b,        z_belt,         z_belt + 0.03),
        (-0.270, 0.93, 1.00, 0.95, z_sill,        z_mid_b,        z_belt + 0.01,  z_belt + 0.04),
        (-0.050, 0.91, 0.985, 0.94, z_sill,       z_mid_b,        z_belt,         z_belt + 0.03),
        ( 0.185, 0.92, 0.995, 0.95, z_sill,       z_mid_b,        z_belt - 0.01,  z_belt + 0.025),
        ( 0.305, 0.92, 1.00, 0.94, z_sill,        z_mid_b,        z_belt - 0.06,  z_belt - 0.02),
        ( 0.425, 0.87, 0.95, 0.88, z_sill + 0.02, z_mid_b - 0.02, z_nose + 0.05,  z_nose + 0.09),
        ( 0.482, 0.79, 0.87, 0.81, z_sill + 0.06, z_mid_b - 0.04, z_nose - 0.02,  z_nose + 0.01),
        ( 0.500, 0.66, 0.74, 0.69, z_sill + 0.11, z_mid_b - 0.05, z_nose - 0.07,  z_nose - 0.05),
    ]

    body_rings = []
    for xf, wb, wm, wt, zb, zm, zt, zc in stations:
        lx = xf * L
        # 8-point cross-section loop: right sill -> right bulge -> right belt -> right crown -> left crown -> left belt -> left bulge -> left sill
        pts = [
            _pt(lx, -wb * hw, zb),
            _pt(lx, -wm * hw, zm),
            _pt(lx, -wt * hw, zt),
            _pt(lx, -wt * hw * 0.58, zc),
            _pt(lx,  wt * hw * 0.58, zc),
            _pt(lx,  wt * hw, zt),
            _pt(lx,  wm * hw, zm),
            _pt(lx,  wb * hw, zb),
        ]
        body_rings.append([bm.verts.new(p) for p in pts])

    n_ring = 8
    for si in range(len(body_rings) - 1):
        r0 = body_rings[si]
        r1 = body_rings[si + 1]
        for k in range(n_ring):
            kn = (k + 1) % n_ring
            mi_s = trim_mat_idx if k == 7 else body_mat_idx
            try:
                f = bm.faces.new((r0[k], r1[k], r1[kn], r0[kn]))
                f.material_index = mi_s
                f.smooth = (k != 7)
            except ValueError:
                pass
    # Rear & front end caps (using existing ring vertices so bodywork is watertight)
    for cap_ring, rev in ((body_rings[0], False), (body_rings[-1], True)):
        seq = list(reversed(cap_ring)) if rev else list(cap_ring)
        for q_idx in ((0, 1, 6, 7), (1, 2, 5, 6), (2, 3, 4, 5)):
            try:
                f = bm.faces.new(tuple(seq[i] for i in q_idx))
                f.material_index = body_mat_idx
                f.smooth = True
            except ValueError:
                pass

    # -------------------------------------------------------------------------
    # 2. Contoured Aerodynamic Greenhouse, Arched Painted Roof & Physical A/B/C Pillars
    # -------------------------------------------------------------------------
    if suv:
        gh_stations = [
            (-0.445, 0.85, z_belt - 0.02, z_belt),
            (-0.355, 0.72, z_roof - 0.06, z_roof - 0.02),
            (-0.140, 0.73, z_roof - 0.02, z_roof + 0.02),
            ( 0.055, 0.71, z_roof - 0.05, z_roof - 0.015),
            ( 0.210, 0.86, z_belt - 0.04, z_belt - 0.02),
        ]
    else:
        gh_stations = [
            (-0.365, 0.85, z_belt - 0.02, z_belt),
            (-0.215, 0.71, z_roof - 0.06, z_roof - 0.025),
            (-0.055, 0.72, z_roof - 0.02, z_roof + 0.02),
            ( 0.050, 0.70, z_roof - 0.05, z_roof - 0.015),
            ( 0.215, 0.86, z_belt - 0.04, z_belt - 0.02),
        ]

    # Build tinted cabin glass shell (inset 0.015m) + painted arched roof cap
    gh_rings = []
    for xf, wf, zb_g, zc_g in gh_stations:
        lx = xf * L
        yw = wf * hw
        pts = [
            _pt(lx, -yw, zb_g),
            _pt(lx, -yw * 0.56, zc_g),
            _pt(lx,  yw * 0.56, zc_g),
            _pt(lx,  yw, zb_g),
        ]
        gh_rings.append([bm.verts.new(p) for p in pts])

    for si in range(len(gh_rings) - 1):
        r0, r1 = gh_rings[si], gh_rings[si + 1]
        is_roof_seg = (si in (1, 2))
        mi_top = body_mat_idx if is_roof_seg else glass_mat_idx
        for k in range(3):
            try:
                f = bm.faces.new((r0[k], r1[k], r1[k + 1], r0[k + 1]))
                f.material_index = mi_top if k == 1 else (body_mat_idx if is_roof_seg else glass_mat_idx)
                f.smooth = True
            except ValueError:
                pass
    # Side window flanks connecting greenhouse bottom edges smoothly to beltline
    for side_s in (-1.0, 1.0):
        idx_e = 0 if side_s < 0 else 3
        b_pts = [bm.verts.new(_pt(xf * L, side_s * (wf + 0.045) * hw, z_belt - 0.03)) for xf, wf, _, _ in gh_stations]
        for si in range(len(gh_rings) - 1):
            v_b0, v_b1 = b_pts[si], b_pts[si + 1]
            v_t0, v_t1 = gh_rings[si][idx_e], gh_rings[si + 1][idx_e]
            q = (v_b0, v_b1, v_t1, v_t0) if side_s < 0 else (v_b1, v_b0, v_t0, v_t1)
            try:
                f = bm.faces.new(q)
                f.material_index = glass_mat_idx
                f.smooth = True
            except ValueError:
                pass

    # Physical 3D A-pillars, B-pillars, C-pillars & roof cant rails (tucked flush into beltline & roof!)
    for side_s in (-1.0, 1.0):
        xf_rb, wf_rb, zb_rb, _ = gh_stations[0]
        xf_rt, wf_rt, zb_rt, _ = gh_stations[1]
        xf_ft, wf_ft, zb_ft, _ = gh_stations[3]
        xf_fb, wf_fb, zb_fb, _ = gh_stations[4]
        # A-pillar (painted body strut buried cleanly into cowl & roof cant rail)
        _add_local_strut(
            ((xf_fb + 0.005) * L, side_s * (wf_fb + 0.005) * hw, z_belt - 0.045),
            (xf_ft * L, side_s * (wf_ft - 0.005) * hw, zb_ft + 0.002),
            0.036, 0.032, 6, body_mat_idx, smooth=True, cap=True,
        )
        # C-pillar (sculpted painted sail pillar seamlessly anchored into rear shoulder & roof)
        _add_local_strut(
            ((xf_rb - 0.005) * L, side_s * (wf_rb + 0.005) * hw, z_belt - 0.045),
            (xf_rt * L, side_s * (wf_rt - 0.005) * hw, zb_rt + 0.002),
            0.056, 0.044, 6, body_mat_idx, smooth=True, cap=True,
        )
        # Roof side cant rail connecting A-pillar to C-pillar flush along roof edge
        _add_local_strut(
            (xf_rt * L, side_s * (wf_rt - 0.005) * hw, zb_rt + 0.002),
            (xf_ft * L, side_s * (wf_ft - 0.005) * hw, zb_ft + 0.002),
            0.036, 0.032, 6, body_mat_idx, smooth=True, cap=True,
        )
        # Gloss-dark B-pillar divider between front & rear side windows
        _add_local_strut(
            (-0.045 * L, side_s * 0.855 * hw, z_belt - 0.035),
            (-0.055 * L, side_s * 0.725 * hw, z_roof - 0.025),
            0.034, 0.030, 6, trim_mat_idx, smooth=False, cap=True,
        )
        # Side Wing Mirror (dark stalk + aerodynamic body-colored mirror cap)
        mx = 0.165 * L
        my = side_s * (hw * 0.96)
        mz = z_belt + 0.050
        _add_local_strut((mx, my - side_s * 0.04, mz - 0.03), (mx - 0.02, my + side_s * 0.085, mz + 0.015), 0.020, 0.018, 6, trim_mat_idx, smooth=True, cap=True)
        _add_local_box(mx - 0.03, my + side_s * 0.13, mz + 0.022, 0.15, 0.135, 0.09, body_mat_idx, smooth=True)

        # Crossover/SUV brushed-alloy longitudinal roof rails (capped smoothly)
        if suv:
            ry_rail = side_s * (0.63 * hw)
            _add_local_strut((-0.33 * L, ry_rail, z_roof + 0.038), (0.04 * L, ry_rail, z_roof + 0.035), 0.021, 0.019, 6, alloy_mat_idx, smooth=True, cap=True)
            for rx_st in (-0.31 * L, -0.14 * L, 0.02 * L):
                _add_local_strut((rx_st, ry_rail, z_roof - 0.02), (rx_st, ry_rail, z_roof + 0.036), 0.018, 0.016, 5, trim_mat_idx, smooth=False, cap=True)

    # Crossover rear roof aerodynamic spoiler lip (flush continuation of roofline)
    if suv:
        _add_local_box(-0.365 * L, 0.0, z_roof - 0.028, 0.19, hw * 1.34, 0.046, body_mat_idx, pitch=0.10, smooth=True)

    # -------------------------------------------------------------------------
    # 3. Front Grille, Lower Splitter, Swept LED Headlights, Full-Width Crimson Tailbar & Plates
    # -------------------------------------------------------------------------
    # Front recessed dark radiator grille + crisp alloy surround + lower air dam (cleanly proud of nose!)
    z_gr = z_sill + (z_nose - z_sill) * 0.54
    h_gr = (z_nose - z_sill) * 0.38
    _add_local_box(0.502 * L, 0.0, z_gr, 0.065, hw * 0.88, h_gr, trim_mat_idx)
    _add_local_box(0.506 * L, 0.0, z_gr + h_gr * 0.50, 0.036, hw * 0.94, 0.030, alloy_mat_idx)
    _add_local_box(0.506 * L, 0.0, z_gr - h_gr * 0.50, 0.036, hw * 0.86, 0.026, alloy_mat_idx)
    for gy_bar in (-hw * 0.45, hw * 0.45):
        _add_local_box(0.506 * L, gy_bar, z_gr, 0.036, 0.028, h_gr, alloy_mat_idx)
    _add_local_box(0.496 * L, 0.0, z_sill + 0.095, 0.09, hw * 1.38, 0.11, trim_mat_idx)

    # Rear dark lower diffuser valance + twin bright alloy exhaust tips
    _add_local_box(-0.492 * L, 0.0, z_sill + 0.095, 0.10, hw * 1.44, 0.13, trim_mat_idx)
    for ey in (-hw * 0.50, hw * 0.50):
        _add_local_strut((-0.470 * L, ey, z_sill + 0.09), (-0.508 * L, ey, z_sill + 0.09), 0.046, 0.042, 8, alloy_mat_idx, smooth=True, cap=True)

    # Swept-back LED Headlamps (crisp white DRL clusters clearly visible in tapered nose corners!)
    z_hl = z_nose - 0.068
    for side_s in (-1.0, 1.0):
        _add_local_box(0.488 * L, side_s * hw * 0.61, z_hl, 0.15, 0.36, 0.115, trim_mat_idx, pitch=0.10)
        _add_local_box(0.494 * L, side_s * hw * 0.60, z_hl, 0.13, 0.33, 0.092, head_mat_idx, pitch=0.10, smooth=True)
        _add_local_box(0.498 * L, side_s * hw * 0.61, z_hl + 0.044, 0.11, 0.33, 0.022, alloy_mat_idx, pitch=0.10)

    # Full-Width Glossy Ruby-Crimson LED Tailbar (`car_taillight_red`, diurnal 0.45->4.80)
    z_tl = z_trunk - 0.135
    # Recessed dark bezel backing
    _add_local_box(-0.494 * L, 0.0, z_tl, 0.055, hw * 1.54, 0.130, trim_mat_idx)
    # Continuous full-width crimson LED lightbar + bold outer corner ruby clusters
    _add_local_box(-0.499 * L, 0.0, z_tl, 0.042, hw * 1.48, 0.062, tail_mat_idx, smooth=True)
    for side_s in (-1.0, 1.0):
        _add_local_box(-0.496 * L, side_s * hw * 0.64, z_tl, 0.062, 0.34, 0.110, tail_mat_idx, smooth=True)

    # Front & Rear White License Plates (0.52m x 0.11m, cleanly proud of bumper fascia)
    _add_local_box(0.511 * L, 0.0, z_sill + 0.19, 0.022, 0.52, 0.11, plate_mat_idx)
    _add_local_box(-0.504 * L, 0.0, z_sill + 0.33, 0.022, 0.52, 0.11, plate_mat_idx)

    # -------------------------------------------------------------------------
    # 4. 4 Smooth Wheel-Arch Fender Flares, Beveled Rubber Tires (`car_rubber_tire`)
    #    & Recessed 5-Spoke Machined Alloy Rims (`car_alloy_wheel`)
    # -------------------------------------------------------------------------
    tire_w = 0.25 if suv else 0.23
    r_rim = r_w * 0.65
    r_hub = r_w * 0.17
    tire_segs = 12

    for wx in (wx_r, wx_f):
        for side_s in (-1.0, 1.0):
            y_out = side_s * (hw * 0.975)
            y_in = y_out - side_s * tire_w
            y_rim_lip = y_out + side_s * 0.008
            y_disc = y_out - side_s * 0.048

            # 4A. Smooth 14-segment dark wheel-arch fender eyebrow flare hugging the wheel opening
            arch_r0 = r_w + 0.026
            arch_r1 = r_w + 0.056
            arch_segs = 14
            y_a0 = y_out - side_s * 0.042
            y_a1 = y_out + side_s * 0.016
            for ai in range(arch_segs):
                a0 = -0.05 * math.pi + (ai / arch_segs) * (1.10 * math.pi)
                a1 = -0.05 * math.pi + ((ai + 1) / arch_segs) * (1.10 * math.pi)
                c0, s0 = math.cos(a0), math.sin(a0)
                c1, s1 = math.cos(a1), math.sin(a1)
                p_in0 = _pt(wx + arch_r0 * c0, y_a1, r_w + arch_r0 * s0)
                p_in1 = _pt(wx + arch_r0 * c1, y_a1, r_w + arch_r0 * s1)
                p_ex0 = _pt(wx + arch_r1 * c0, y_a0, r_w + arch_r1 * s0)
                p_ex1 = _pt(wx + arch_r1 * c1, y_a0, r_w + arch_r1 * s1)
                if side_s > 0:
                    _add_quad(p_in0, p_in1, p_ex1, p_ex0, trim_mat_idx, smooth=True)
                else:
                    _add_quad(p_in1, p_in0, p_ex0, p_ex1, trim_mat_idx, smooth=True)

            # 4B. Profiled 14-segment vulcanized rubber tire (beveled tread shoulders, bottom at Z=0.0!)
            # 4 axial rings: inner sidewall -> inner tread -> outer tread -> outer sidewall
            y_sh_in = y_in + side_s * 0.035
            y_sh_out = y_out - side_s * 0.035
            t_profile = [
                (y_in,      r_rim * 0.96),
                (y_sh_in,   r_w),
                (y_sh_out,  r_w),
                (y_out,     r_rim * 1.02),
            ]
            t_rings = []
            for ty, tr in t_profile:
                ring = []
                for k in range(tire_segs):
                    ang = k * (2.0 * math.pi / tire_segs)
                    ring.append(bm.verts.new(_pt(wx + tr * math.cos(ang), ty, r_w + tr * math.sin(ang))))
                t_rings.append(ring)
            for ri in range(len(t_rings) - 1):
                ra, rb = t_rings[ri], t_rings[ri + 1]
                for k in range(tire_segs):
                    kn = (k + 1) % tire_segs
                    q = (ra[k], ra[kn], rb[kn], rb[k]) if side_s < 0 else (ra[kn], ra[k], rb[k], rb[kn])
                    try:
                        f = bm.faces.new(q)
                        f.material_index = tire_mat_idx
                        f.smooth = True
                    except ValueError:
                        pass

            # 4C. Recessed dark brake rotor disc + machined alloy outer rim ring + central hub cap
            disc_ring = []
            rim_in_ring = []
            rim_out_ring = []
            for k in range(tire_segs):
                ang = k * (2.0 * math.pi / tire_segs)
                ck, sk = math.cos(ang), math.sin(ang)
                disc_ring.append(bm.verts.new(_pt(wx + (r_rim * 0.92) * ck, y_disc, r_w + (r_rim * 0.92) * sk)))
                rim_in_ring.append(bm.verts.new(_pt(wx + (r_rim * 0.86) * ck, y_rim_lip - side_s * 0.008, r_w + (r_rim * 0.86) * sk)))
                rim_out_ring.append(bm.verts.new(_pt(wx + (r_rim * 1.03) * ck, y_rim_lip, r_w + (r_rim * 1.03) * sk)))
            try:
                f_disc = bm.faces.new(tuple(disc_ring) if side_s < 0 else tuple(reversed(disc_ring)))
                f_disc.material_index = trim_mat_idx
                f_disc.smooth = False
            except ValueError:
                pass
            for k in range(tire_segs):
                kn = (k + 1) % tire_segs
                q_lip = (rim_in_ring[k], rim_in_ring[kn], rim_out_ring[kn], rim_out_ring[k]) if side_s > 0 else (rim_in_ring[kn], rim_in_ring[k], rim_out_ring[k], rim_out_ring[kn])
                try:
                    f_lip = bm.faces.new(q_lip)
                    f_lip.material_index = alloy_mat_idx
                    f_lip.smooth = True
                except ValueError:
                    pass

            # Central machined alloy hub cap + 5 crisp 3D radial alloy spokes!
            _add_local_strut((wx, y_disc, r_w), (wx, y_rim_lip + side_s * 0.006, r_w), r_hub, r_hub * 0.88, 8, alloy_mat_idx, smooth=True)
            for sp_i in range(5):
                sp_ang = sp_i * (2.0 * math.pi / 5.0) + (0.35 if wx > 0 else 0.0)
                cs, ss = math.cos(sp_ang), math.sin(sp_ang)
                _add_local_strut(
                    (wx + r_hub * 0.8 * cs, y_rim_lip - side_s * 0.010, r_w + r_hub * 0.8 * ss),
                    (wx + r_rim * 0.92 * cs, y_rim_lip - side_s * 0.018, r_w + r_rim * 0.92 * ss),
                    0.024, 0.018, 5, alloy_mat_idx, smooth=True,
                )


def _build_parked_cars(col, mats):
    """Populates KZ-2 parking lot, North Tech Yard, Hercules Marina Parking (20+ cars) & Viaduct with sculpted 3D sedans & crossovers."""
    # Realistic clearcoat St. Petersburg automotive paint palette (6 colors, Coat 0.90+, 0 TEX_IMAGE)
    mat_pearl_white = _resolve_mat(mats, [], "Mat_KZ2_Car_PearlWhite",    (0.76, 0.78, 0.80, 1.0), metallic=0.18, roughness=0.18, coat_weight=0.95)
    mat_silver      = _resolve_mat(mats, [], "Mat_KZ2_Car_LiquidSilver",  (0.54, 0.57, 0.61, 1.0), metallic=0.82, roughness=0.20, coat_weight=0.90)
    mat_obsidian    = _resolve_mat(mats, [], "Mat_KZ2_Car_ObsidianBlack", (0.035, 0.038, 0.044, 1.0), metallic=0.72, roughness=0.16, coat_weight=0.98)
    mat_graphite    = _resolve_mat(mats, [], "Mat_KZ2_Car_GraphiteGrey",  (0.16, 0.18, 0.21, 1.0), metallic=0.78, roughness=0.20, coat_weight=0.92)
    mat_navy        = _resolve_mat(mats, [], "Mat_KZ2_Car_BalticNavy",    (0.035, 0.075, 0.175, 1.0), metallic=0.75, roughness=0.18, coat_weight=0.95)
    mat_burgundy    = _resolve_mat(mats, [], "Mat_KZ2_Car_Burgundy",      (0.24, 0.032, 0.042, 1.0), metallic=0.72, roughness=0.18, coat_weight=0.95)
    # Tinted automotive glass, Sprint 41 tire/alloy/taillight shaders, crisp DRL headlamps, satin trim & white plates
    mat_glass = _resolve_mat(mats, [], "Mat_KZ2_Car_Glass",     (0.025, 0.042, 0.068, 1.0), metallic=0.15, roughness=0.04, coat_weight=1.0)
    mat_tire  = _resolve_mat(mats, ["car_rubber_tire", "visitor_dark_slot"], "Mat_KZ2_Car_Tire", (0.04, 0.042, 0.046, 1.0), roughness=0.84)
    mat_alloy = _resolve_mat(mats, ["car_alloy_wheel", "brushed_stainless"], "Mat_KZ2_Car_Alloy", (0.68, 0.71, 0.75, 1.0), metallic=0.92, roughness=0.20, coat_weight=0.35)
    mat_head  = _resolve_mat(mats, [], "Mat_KZ2_Car_Headlight", (0.92, 0.95, 1.0, 1.0), roughness=0.06, emission_color=(0.95, 0.97, 1.0, 1.0), emission_strength=1.8, coat_weight=1.0)
    mat_tail  = _resolve_mat(mats, ["car_taillight_red", "beacon"], "Mat_KZ2_Car_Taillight", (0.72, 0.025, 0.032, 1.0), roughness=0.06, emission_color=(0.95, 0.05, 0.04, 1.0), emission_strength=0.45, coat_weight=1.0)
    mat_trim  = _resolve_mat(mats, [], "Mat_KZ2_Car_Trim",      (0.045, 0.048, 0.054, 1.0), metallic=0.12, roughness=0.48)
    mat_plate = _resolve_mat(mats, [], "Mat_KZ2_Car_Plate",     (0.84, 0.85, 0.86, 1.0), metallic=0.05, roughness=0.35)

    mat_list = [
        mat_pearl_white, mat_silver, mat_obsidian, mat_graphite, mat_navy, mat_burgundy,
        mat_glass, mat_tire, mat_alloy, mat_head, mat_tail, mat_trim, mat_plate,
    ]
    n_paints = 6

    bm = bmesh.new()
    rows = [
        (-67.0, 0.5 * math.pi, 13),
        (-52.5, -0.5 * math.pi, 12),
        (-38.0, 0.5 * math.pi, 12),
        (-23.5, -0.5 * math.pi, 11),
    ]
    car_idx = 0
    for r_i, (ry, base_yaw, count) in enumerate(rows):
        for c_i in range(count):
            slot = c_i * 3 + (r_i % 2)
            cx = -402.5 + slot * 2.75
            if cx > -288.0:
                continue
            body_mi = (car_idx * 5 + r_i * 2) % n_paints
            yaw_jit = (((car_idx * 13) % 7) - 3) * 0.016
            _add_car_bmesh(
                bm, cx, ry, 0.29, base_yaw + yaw_jit,
                body_mat_idx=body_mi, glass_mat_idx=6, tire_mat_idx=7, alloy_mat_idx=8,
                head_mat_idx=9, tail_mat_idx=10, trim_mat_idx=11, plate_mat_idx=12,
                suv=(car_idx % 3 == 0),
            )
            car_idx += 1

    # 19 neatly lined marina visitor sedans & crossovers on Hercules Marina Parking Apron (-668, -138, yaw=-0.22)
    extra_vehicles = []
    ca_p, sa_p = math.cos(-0.22), math.sin(-0.22)
    for row_s, row_off, row_yaw in ((-1, -6.4, -0.22 + 0.5 * math.pi), (1, 6.4, -0.22 - 0.5 * math.pi)):
        for st_i in range(-5, 5):
            if (row_s == 1 and st_i == 0):
                continue  # leave 1 natural empty stall
            lx = (st_i + 0.5) * 3.3
            ly = row_off
            vx = -668.0 + lx * ca_p - ly * sa_p
            vy = -138.0 + lx * sa_p + ly * ca_p
            vz = _harbor_mole_z(vx) + 0.06
            extra_vehicles.append((vx, vy, vz, row_yaw + ((st_i * 7) % 5 - 2) * 0.016, (st_i + row_s) % 3 == 0))
    # Plus 3 yacht-club VIP crossovers & sedan beside Hercules Clubhouse (-714..-707, -133, directly on concrete mole deck!)
    for k_v, (vx, vy, vyaw, suv) in enumerate((
        (-714.0, -132.0, 1.35, True),
        (-710.5, -132.8, 1.35, False),
        (-707.0, -133.6, 1.35, True),
    )):
        extra_vehicles.append((vx, vy, _harbor_mole_z(vx) - 0.01, vyaw, suv))

    # Harbor access road, West Mole boatyard, KZ-2 Tech Yard & Viaduct traffic
    extra_vehicles.extend([
        (-615.0, -101.0, _harbor_mole_z(-615.0) + 0.06, 3.00, False),
        (-712.0, -112.0, _harbor_mole_z(-712.0) + 0.06, -0.12, True),
        (-810.0, -108.0, _harbor_mole_z(-810.0) + 0.06, 2.95, False),
        (-898.0, -245.0, _harbor_mole_z(-898.0) + 0.06, 1.341, True),
        (-888.0, -162.0, _harbor_mole_z(-888.0) + 0.06, -1.801, False),
        # KZ-2 North service road & Technical Yard parking
        (-312.0, 62.0, 0.29, 3.00, False), (-388.0, 73.0, 0.29, -0.15, True),
        (-458.0, 83.0, 0.29, 3.00, False), (-524.0, 93.0, 0.29, -0.14, True),
        (-332.0, 96.0, 0.29, 0.0, False), (-332.0, 102.0, 0.29, 0.0, True),
        (-428.0, 96.0, 0.29, 1.57, False), (-432.0, 96.0, 0.29, 1.57, True),
        (-595.0, 108.0, 0.29, 0.0, True), (-601.0, 108.0, 0.29, 0.0, False),
        # Moving traffic on N-S Viaduct Overpass
        (-258.5, 28.0, 4.82, -1.55, False), (-262.0, -12.0, 4.82, 1.59, True),
        (-257.6, -64.0, 2.85, -1.55, False), (-262.6, 120.0, 0.28, 1.59, True),
    ])
    for ei, (vx, vy, vz, vyaw, is_suv) in enumerate(extra_vehicles):
        _add_car_bmesh(
            bm, vx, vy, vz, vyaw,
            body_mat_idx=(ei * 5 + 1) % n_paints, glass_mat_idx=6, tire_mat_idx=7, alloy_mat_idx=8,
            head_mat_idx=9, tail_mat_idx=10, trim_mat_idx=11, plate_mat_idx=12,
            suv=is_suv,
        )

    return _finalize_bmesh_obj(
        bm, "Mesh_Lakhta_KZ2_Parked_Cars", "Lakhta_KZ2_Parked_Cars",
        col, mat_list, stage=5,
    )


def _build_kz2_utility_yard(col, mats):
    """
    Builds the detailed KZ-2 North Technical/Substation buildings (X[-420..-336], Y[86..120])
    plus auxiliary West Boiler Thermal Accumulators, overhead thermal pipe-bridge truss
    connecting TPK south yard (Y=102) into KZ-2 (Y=74), and HV Substation Transformer Bays
    with ceramic insulator bushings & security fence (strictly non-overlapping with TPK &
    Nevskaya Guba in lakhta_peninsula_paving.py).
    """
    mat_trav = _resolve_mat(mats, ["travertine_warm", "east_pavilion_stone"], "Fallback_Tech_Travertine", (0.76, 0.71, 0.62, 1.0), roughness=0.62)
    mat_brick = _resolve_mat(mats, ["brick_industrial_tpk", "primorsky_brick_warm"], "Fallback_Tech_Brick", (0.66, 0.51, 0.37, 1.0), roughness=0.80)
    mat_louver = _resolve_mat(mats, ["aluminum_louver", "mullion"], "Fallback_Tech_Louver", (0.28, 0.30, 0.34, 1.0), metallic=0.84, roughness=0.32)
    mat_steel = _resolve_mat(mats, ["brushed_stainless", "steel_spire"], "Fallback_Tech_Steel", (0.64, 0.66, 0.68, 1.0), metallic=0.88, roughness=0.26)
    mat_cw = _resolve_mat(mats, ["kz2_curtain_wall"], "Fallback_Tech_Glass", (0.04, 0.10, 0.18, 1.0), metallic=0.45, roughness=0.08)
    mat_conc = _resolve_mat(mats, ["concrete_slab", "waterfront_granite"], "Fallback_Tech_Conc", (0.44, 0.45, 0.46, 1.0), roughness=0.74)
    mat_ceramic = _resolve_mat(mats, ["visitor_white_sculpt"], "Fallback_Tech_Insulator", (0.86, 0.86, 0.88, 1.0), roughness=0.22)
    mat_dark = _resolve_mat(mats, ["crane_dark"], "Fallback_Tech_Dark", (0.14, 0.15, 0.17, 1.0), metallic=0.78, roughness=0.38)
    mat_red = _resolve_mat(mats, ["beacon"], "Fallback_Tech_GateRed", (0.85, 0.12, 0.08, 1.0), roughness=0.45)

    bm = bmesh.new()

    # 1. 4 Surveyed KZ-2 North Technical / Substation Pavilions (way/549162839, 1136556320, 846792477, 549162852)
    tech_bldgs = [
        (-346.0, 101.3, 18.0, 28.0, 7.6, 0, True),
        (-367.8, 105.2, 13.4, 27.5, 6.8, 1, True),
        (-390.8, 103.0, 14.2, 28.6, 7.2, 0, True),
        (-413.1, 106.5, 12.8, 17.6, 5.8, 1, False),
    ]
    for bx, by, sx, sy, bh, body_mi, has_chillers in tech_bldgs:
        # Concrete plinth + articulated facade + dark cornice coping
        _add_box(bm, bx, by, 0.55, sx + 0.8, sy + 0.8, 0.65, mat_index=5)
        _add_box(bm, bx, by, 0.85 + bh * 0.5, sx, sy, bh, mat_index=body_mi)
        _add_box(bm, bx, by, 0.85 + bh + 0.25, sx + 0.5, sy + 0.5, 0.45, mat_index=2)
        # Vertical pilasters & recessed HVAC louver bays + clerestory glazing
        for py_off in (-sy * 0.34, 0.0, sy * 0.34):
            _add_box(bm, bx - sx * 0.51, by + py_off, 0.85 + bh * 0.5, 0.32, 0.55, bh * 0.92, mat_index=5)
            _add_box(bm, bx + sx * 0.51, by + py_off, 0.85 + bh * 0.5, 0.32, 0.55, bh * 0.92, mat_index=5)
        for bay_y in (-sy * 0.18, sy * 0.18):
            _add_box(bm, bx, by + bay_y, 0.85 + bh * 0.48, sx + 0.18, sy * 0.24, bh * 0.52, mat_index=2)
            _add_box(bm, bx, by + bay_y, 0.85 + bh * 0.82, sx + 0.16, sy * 0.26, 1.05, mat_index=4)
        if has_chillers:
            # Cylindrical rooftop condenser drums & stainless piping manifold
            for cy_off in (-sy * 0.22, sy * 0.22):
                _add_strut(bm, (bx - 2.2, by + cy_off, 0.85 + bh + 0.45), (bx - 2.2, by + cy_off, 0.85 + bh + 1.85), radius=1.25, segments=10, mat_index=3)
                _add_strut(bm, (bx + 2.2, by + cy_off, 0.85 + bh + 0.45), (bx + 2.2, by + cy_off, 0.85 + bh + 1.85), radius=1.25, segments=10, mat_index=3)
            _add_strut(bm, (bx - 2.2, by - sy * 0.30, 0.85 + bh + 1.15), (bx - 2.2, by + sy * 0.30, 0.85 + bh + 1.15), radius=0.22, segments=8, mat_index=3)
            _add_strut(bm, (bx + 2.2, by - sy * 0.30, 0.85 + bh + 1.15), (bx + 2.2, by + sy * 0.30, 0.85 + bh + 1.15), radius=0.22, segments=8, mat_index=3)

    # 2. Auxiliary Boiler Thermal Accumulators & Overhead Pipe-Bridge Truss (TPK Y=108 -> KZ-2 Y=72)
    # Placed cleanly north of the North Service Road (Y=90..97) inside the TPK south buffer!
    for tx_a in (-542.0, -534.0, -514.0):
        _add_strut(bm, (tx_a, 108.5, 0.40), (tx_a, 108.5, 9.20), radius=2.10, segments=12, mat_index=3)
        _add_strut(bm, (tx_a, 108.5, 9.20), (tx_a, 108.5, 10.10), radius=1.60, segments=12, mat_index=2)
        _add_strut(bm, (tx_a, 108.5, 4.80), (tx_a, 108.5, 5.10), radius=2.24, segments=12, mat_index=7)
    _add_strut(bm, (-545.5, 108.5, 8.2), (-510.5, 108.5, 8.2), radius=0.38, segments=8, mat_index=3)

    # Overhead thermal pipe-bridge Pratt truss spanning cleanly over the service road from Y=105 to Y=74 at Z=6.4m
    pb_x = -524.0
    for py_s, py_e in ((105.0, 89.5), (89.5, 74.0)):
        for off_x in (-1.1, 1.1):
            _add_strut(bm, (pb_x + off_x, py_s, 6.2), (pb_x + off_x, py_e, 6.2), radius=0.11, segments=6, mat_index=7)
            _add_strut(bm, (pb_x + off_x, py_s, 7.5), (pb_x + off_x, py_e, 7.5), radius=0.11, segments=6, mat_index=7)
            _add_strut(bm, (pb_x + off_x, py_s, 6.2), (pb_x + off_x, py_e, 7.5), radius=0.08, segments=5, mat_index=7)
            _add_strut(bm, (pb_x + off_x, py_s, 7.5), (pb_x + off_x, py_e, 6.2), radius=0.08, segments=5, mat_index=7)
        for pipe_ox in (-0.45, 0.45):
            _add_strut(bm, (pb_x + pipe_ox, py_s, 6.75), (pb_x + pipe_ox, py_e, 6.75), radius=0.34, segments=8, mat_index=3)
    for off_x in (-1.1, 1.1):
        _add_strut(bm, (pb_x + off_x, 105.0, 0.25), (pb_x + off_x, 105.0, 7.6), radius=0.18, segments=6, mat_index=7)
        _add_strut(bm, (pb_x + off_x, 74.0, 0.25), (pb_x + off_x, 74.0, 7.6), radius=0.18, segments=6, mat_index=7)

    # 3. West HV Substation Outdoor Transformer Bays & Ceramic Insulator Bushings (X[-626..-565], Y[84..116])
    # Strictly south of Nevskaya Guba (Y>=120) so zero overlap with lakhta_peninsula_paving.py!
    _add_box(bm, -595.0, 100.0, 0.18, 66.0, 34.0, 0.30, mat_index=5)
    for bi, tx_h in enumerate((-614.0, -596.0, -578.0)):
        ty_h = 100.0
        _add_box(bm, tx_h, ty_h, 0.45, 6.2, 8.2, 0.45, mat_index=5)
        _add_box(bm, tx_h, ty_h, 2.35, 3.8, 5.2, 3.4, mat_index=2)
        # Radiator cooling fin banks on left/right sides of transformer tank
        for rx_o in (-2.25, 2.25):
            for ry_o in (-1.4, 0.0, 1.4):
                _add_box(bm, tx_h + rx_o, ty_h + ry_o, 2.2, 0.55, 0.95, 2.6, mat_index=3)
        # 6 ribbed ceramic HV insulator bushings per transformer (3 HV + 3 LV)
        for bx_o in (-1.2, 0.0, 1.2):
            for by_o in (-1.2, 1.2):
                _add_strut(bm, (tx_h + bx_o, ty_h + by_o, 4.05), (tx_h + bx_o, ty_h + by_o, 5.65), radius=0.16, segments=8, mat_index=6)
                for shed_z in (4.35, 4.75, 5.15):
                    _add_strut(bm, (tx_h + bx_o, ty_h + by_o, shed_z), (tx_h + bx_o, ty_h + by_o, shed_z + 0.08), radius=0.25, segments=8, mat_index=6)
        # Overhead portal gantry & busbars
        _add_strut(bm, (tx_h - 3.2, 89.0, 0.30), (tx_h - 3.2, 89.0, 8.6), radius=0.16, segments=6, mat_index=3)
        _add_strut(bm, (tx_h + 3.2, 89.0, 0.30), (tx_h + 3.2, 89.0, 8.6), radius=0.16, segments=6, mat_index=3)
        _add_strut(bm, (tx_h - 3.4, 89.0, 8.4), (tx_h + 3.4, 89.0, 8.4), radius=0.14, segments=6, mat_index=3)
        for bx_o in (-1.2, 0.0, 1.2):
            _add_strut(bm, (tx_h + bx_o, ty_h - 1.2, 5.6), (tx_h + bx_o, 89.0, 8.3), radius=0.04, segments=5, mat_index=3)

    # Perimeter security fence around West HV yard + Gatehouse КПП
    fence_pts = [(-628.0, 83.0), (-562.0, 83.0), (-562.0, 117.0), (-628.0, 117.0), (-628.0, 83.0)]
    _add_extruded_strip(bm, fence_pts, 0.12, lambda x, y, i: 2.55, lambda x, y, zt, i: 0.25, mat_top=7, mat_side=2)
    _add_box(bm, -558.5, 100.0, 1.85, 4.8, 5.6, 3.2, mat_index=4)
    _add_box(bm, -558.5, 100.0, 3.60, 5.8, 6.6, 0.32, mat_index=7)
    _add_strut(bm, (-556.0, 96.0, 1.15), (-556.0, 91.5, 1.15), radius=0.055, segments=6, mat_index=8)

    return _finalize_bmesh_obj(
        bm, "Mesh_Lakhta_KZ2_Tech_Yard_And_Substations", "Lakhta_KZ2_Tech_Yard_And_Substations",
        col, [mat_trav, mat_brick, mat_louver, mat_steel, mat_cw, mat_conc, mat_ceramic, mat_dark, mat_red],
        stage=3,
    )


def _build_viaduct_overpass(col, mats):
    """
    Builds the N-S Viaduct Overpass (`эстакада`) between MFB (X=-221) and KZ-2 (X=-276),
    spanning Y=+140.0m (meeting Высотная ул. at grade Z=+0.25m) over the pedestrian plaza
    (peak Z=+4.80m on tapered concrete piers) down to the exact teardrop turnaround loop
    (`way/1177152971`, (-258.0, -98.5)) at Z=+0.30m.
    """
    mat_asphalt = _resolve_mat(mats, ["road_asphalt"], "Fallback_Viaduct_Asphalt", (0.11, 0.115, 0.12, 1.0), roughness=0.76)
    mat_conc = _resolve_mat(mats, ["concrete_slab", "podium"], "Fallback_Viaduct_Concrete", (0.48, 0.49, 0.50, 1.0), roughness=0.72)
    mat_steel = _resolve_mat(mats, ["brushed_stainless", "mullion"], "Fallback_Viaduct_Rail", (0.58, 0.60, 0.62, 1.0), metallic=0.82, roughness=0.30)
    mat_line = _resolve_mat(mats, ["visitor_white_sculpt"], "Fallback_Viaduct_Line", (0.88, 0.88, 0.88, 1.0), roughness=0.55)
    mat_lamp = _resolve_mat(mats, ["street_lamp_warm"], "Fallback_Viaduct_Lamp", (1.0, 0.82, 0.50, 1.0), emission_color=(1.0, 0.82, 0.50, 1.0), emission_strength=12.0)
    mat_dark = _resolve_mat(mats, ["crane_dark"], "Fallback_Viaduct_Pole", (0.14, 0.15, 0.17, 1.0), metallic=0.80, roughness=0.36)

    bm = bmesh.new()

    def _viaduct_z(y):
        # Grade match at Высотная ул. (Y=+140 -> Z=+0.26m), level past KPP (Y=140..104),
        # smooth S-ramp up to elevated overpass deck (Z=+4.80m across Y=+55..-45),
        # smooth S-ramp down to embankment turnaround loop (Y=-95..-102 -> Z=+0.30m).
        if y >= 104.0:
            return 0.26
        if y >= 55.0:
            t = (104.0 - y) / 49.0
            s = 0.5 - 0.5 * math.cos(math.pi * t)
            return 0.26 + s * (4.80 - 0.26)
        if y >= -45.0:
            return 4.80
        if y >= -88.0:
            t = (-45.0 - y) / 43.0
            s = 0.5 - 0.5 * math.cos(math.pi * t)
            return 4.80 + s * (0.30 - 4.80)
        return 0.30

    # Centerline X tracks midpoint between way/1177152970 & way/1177152972
    spine_pts = []
    n_seg = 44
    for i in range(n_seg + 1):
        t = i / n_seg
        y = 140.0 - t * 235.0  # +140.0 down to -95.0
        # Smooth linear interpolation of X centerline (-261.8 at N -> -257.9 at S)
        x = -261.8 + t * 3.9
        spine_pts.append((x, y))

    # Box-girder concrete deck soffit + asphalt carriageway (total width 9.6m, strictly inside X[-266.6..-253.0])
    _add_extruded_strip(
        bm, spine_pts, 4.8,
        lambda x, y, k: _viaduct_z(y),
        lambda x, y, zt, k: max(-0.20, zt - 1.05) if -70.0 <= y <= 85.0 else 0.10,
        mat_top=0, mat_side=1, cap_ends=True,
    )

    # Raised concrete bridge parapet curbs & stainless guardrails on both edges
    for side in (-1.0, 1.0):
        edge_pts = []
        for i, (x, y) in enumerate(spine_pts):
            edge_pts.append((x + side * 4.55, y))
        _add_extruded_strip(
            bm, edge_pts, 0.32,
            lambda x, y, k: _viaduct_z(y) + 0.55,
            lambda x, y, zt, k: _viaduct_z(y) - 0.15,
            mat_top=1, mat_side=1, cap_ends=True,
        )
        # Top tubular steel guardrail
        for i in range(len(edge_pts) - 1):
            p0 = (edge_pts[i][0], edge_pts[i][1], _viaduct_z(edge_pts[i][1]) + 0.92)
            p1 = (edge_pts[i + 1][0], edge_pts[i + 1][1], _viaduct_z(edge_pts[i + 1][1]) + 0.92)
            _add_strut(bm, p0, p1, radius=0.055, segments=6, mat_index=2)

    # Dashed white centerline markings along the viaduct
    for i in range(len(spine_pts) - 1):
        if i % 2 == 0:
            x0, y0 = spine_pts[i]
            x1, y1 = spine_pts[i + 1]
            xm, ym = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
            zm = _viaduct_z(ym) + 0.025
            _add_box(bm, xm, ym, zm, 0.18, max(0.5, math.hypot(x1 - x0, y1 - y0) * 0.72), 0.03, mat_index=3)

    # Tapered oval concrete piers supporting elevated section (Y in [-65..+75])
    for py in (-62.0, -40.0, -18.0, 4.0, 26.0, 48.0, 70.0):
        t = (140.0 - py) / 235.0
        px = -261.8 + t * 3.9
        zt = _viaduct_z(py) - 0.95
        if zt > 0.65:
            _add_strut(bm, (px - 2.1, py, 0.10), (px - 2.1, py, zt), radius=0.58, segments=10, mat_index=1)
            _add_strut(bm, (px + 2.1, py, 0.10), (px + 2.1, py, zt), radius=0.58, segments=10, mat_index=1)
            _add_box(bm, px, py, zt - 0.15, 7.6, 1.35, 0.65, mat_index=1)

    # Twin-arm streetlamps along the viaduct deck every 34m
    for py in (-78.0, -44.0, -10.0, 24.0, 58.0, 92.0, 126.0):
        t = (140.0 - py) / 235.0
        px = -261.8 + t * 3.9
        zb = _viaduct_z(py)
        _add_strut(bm, (px - 4.55, py, zb + 0.45), (px - 4.55, py, zb + 6.4), radius=0.09, segments=6, mat_index=5)
        _add_box(bm, px - 3.95, py, zb + 6.4, 1.35, 0.26, 0.14, mat_index=5)
        _add_box(bm, px - 3.55, py, zb + 6.28, 0.48, 0.20, 0.08, mat_index=4)

    # Exact Teardrop Turnaround Loop (`way/1177152971`, (-258.0, -98.5)) at Z=+0.30m
    # Build an 18-point smooth turnaround arc connecting southbound X=-261.0 to northbound X=-254.8
    loop_pts = []
    for k in range(17):
        ang = math.pi + (k / 16.0) * math.pi  # pi -> 2*pi (West -> South -> East)
        lx = -257.9 + 5.6 * math.cos(ang)
        ly = -95.0 + 7.2 * math.sin(ang)
        loop_pts.append((lx, ly))
    _add_extruded_strip(
        bm, loop_pts, 3.6,
        lambda x, y, k: 0.30,
        lambda x, y, zt, k: 0.05,
        mat_top=0, mat_side=1, cap_ends=True,
    )
    # Central raised curb island inside the teardrop turnaround
    _add_box(bm, -257.9, -95.2, 0.36, 3.4, 5.2, 0.22, mat_index=1)

    return _finalize_bmesh_obj(
        bm, "Mesh_Lakhta_KZ2_Viaduct_Overpass", "Lakhta_KZ2_Viaduct_Overpass",
        col, [mat_asphalt, mat_conc, mat_steel, mat_line, mat_lamp, mat_dark],
        stage=3,
    )


# ==============================================================================
# 3. NW C-SHAPED ARMORED BREAKWATER YACHT HARBOR (way/224342665)
# ==============================================================================

def _build_harbor_mole_and_quays(col, mats, harbor_pts):
    """
    Constructs the massive NW C-shaped armored breakwater mole, outer sloped granite
    riprap (`mats["breakwater_boulder"]`), 300+ hero 3D boulders, concrete wave-deflector
    parapet & paved crown road, graded coastal reclamation neck (`harbor_reclamation_gravel`
    fallback-safe), coastal grass/pine windbreak berms, 3 marina service/port-control
    buildings, inner basin quay walls, Chapel of St. Nicholas (`way/1097748941`),
    red/green entrance beacons, and coastal promenade link east to (-437.3, -173.2).
    """
    mat_boulder = _resolve_mat(mats, ["breakwater_boulder"], "Fallback_Breakwater_Boulder", (0.32, 0.31, 0.30, 1.0), roughness=0.78)
    mat_conc = _resolve_mat(mats, ["concrete_slab", "podium"], "Fallback_Harbor_Concrete", (0.46, 0.47, 0.48, 1.0), roughness=0.74)
    mat_granite = _resolve_mat(mats, ["waterfront_granite", "promenade_granite"], "Fallback_Harbor_Granite", (0.36, 0.36, 0.37, 1.0), roughness=0.64)
    mat_reclaim = _resolve_mat(
        mats,
        ["harbor_reclamation_gravel", "railway_ballast", "embankment"],
        "Mat_Harbor_Reclamation_Gravel",
        (0.34, 0.31, 0.27, 1.0),
        roughness=0.88,
    )
    mat_asphalt = _resolve_mat(mats, ["road_asphalt"], "Fallback_Harbor_Road", (0.12, 0.125, 0.13, 1.0), roughness=0.78)
    mat_dark = _resolve_mat(mats, ["crane_dark", "visitor_dark_slot"], "Fallback_Harbor_Dark", (0.12, 0.12, 0.13, 1.0), metallic=0.65, roughness=0.45)
    mat_white = _resolve_mat(mats, ["visitor_white_sculpt"], "Fallback_Chapel_Wall", (0.86, 0.85, 0.82, 1.0), roughness=0.58)
    mat_gold = _resolve_mat(mats, ["brass_stanchion", "planetarium_collar_bronze"], "Fallback_Chapel_Gold", (0.84, 0.64, 0.22, 1.0), metallic=0.92, roughness=0.22)
    mat_roof = _resolve_mat(mats, ["cottage_roof_slate"], "Fallback_Chapel_Roof", (0.18, 0.22, 0.26, 1.0), roughness=0.52)
    mat_red_b = _resolve_mat(mats, ["beacon"], "Harbor_Beacon_Red", (0.95, 0.12, 0.06, 1.0), emission_color=(0.95, 0.12, 0.06, 1.0), emission_strength=12.0)
    mat_grn_b = _resolve_mat(mats, ["exit_sign_green"], "Harbor_Beacon_Green", (0.08, 0.90, 0.28, 1.0), emission_color=(0.08, 0.90, 0.28, 1.0), emission_strength=12.0)
    mat_lamp = _resolve_mat(mats, ["street_lamp_warm"], "Fallback_Harbor_Lamp", (1.0, 0.82, 0.50, 1.0), emission_color=(1.0, 0.82, 0.50, 1.0), emission_strength=12.0)
    mat_lawn = _resolve_mat(mats, ["promenade_lawn"], "Fallback_Harbor_Grass", (0.14, 0.26, 0.10, 1.0), roughness=0.86)
    mat_pine = _resolve_mat(mats, ["baltic_pine_foliage"], "Fallback_Harbor_Pine", (0.045, 0.11, 0.042, 1.0), roughness=0.76)
    mat_birch = _resolve_mat(mats, ["baltic_birch_foliage"], "Fallback_Harbor_Birch", (0.11, 0.22, 0.06, 1.0), roughness=0.70)
    mat_bark = _resolve_mat(mats, ["tree_trunk_bark", "visitor_wood_slat"], "Fallback_Harbor_Bark", (0.26, 0.18, 0.12, 1.0), roughness=0.85)
    mat_cw = _resolve_mat(mats, ["kz2_curtain_wall"], "Fallback_Harbor_ClubGlass", (0.04, 0.10, 0.18, 1.0), metallic=0.45, roughness=0.08)
    mat_striped = _resolve_mat(mats, ["hercules_striped_granite", "plaza_granite_radial", "waterfront_granite"], "Fallback_Hercules_StripedGranite", (0.58, 0.60, 0.62, 1.0), roughness=0.52)

    bm_mole = bmesh.new()

    # 1. C-Shaped Mole Crown & Graded Coastal Reclamation Neck
    # Keep the entire quay & reclamation yard strictly planar in X (`Z = +2.00m` at X<=-860 -> `+0.26m` at X=-568)
    # so every asphalt road, parking apron, berm & building plinth sits 100% flush on the deck with zero triangle-interpolation dip!
    # A dedicated 24m coastal slope skirt north of Y=-44m feathers the north edge seamlessly down to Z=-0.04m under Olgino shore.
    mole_poly = list(harbor_pts[:41]) + [
        (-596.05, -168.71),
        (-575.89, -171.32),
        (-568.0, -162.0),
        (-568.0, -44.0),
        (-680.0, -48.0),
        (-810.0, -48.0),
        (-890.0, -44.0),
    ]
    pts_d = _dedup_poly(mole_poly, min_dist=0.25)
    tris = _geom.tessellate_polygon([[Vector((p[0], p[1])) for p in pts_d]])

    def _mole_z(x, y):
        return _harbor_mole_z(x)

    top_vs = [bm_mole.verts.new((x, y, _mole_z(x, y))) for x, y in pts_d]
    bot_vs = [bm_mole.verts.new((x, y, -2.20)) for x, y in pts_d]
    for i0, i1, i2 in tris:
        v0, v1, v2 = top_vs[i0], top_vs[i1], top_vs[i2]
        nz = (v1.co - v0.co).cross(v2.co - v0.co).z
        cx_t = (v0.co.x + v1.co.x + v2.co.x) / 3.0
        cy_t = (v0.co.y + v1.co.y + v2.co.y) / 3.0
        is_lighthouse_head = (-632.0 <= cx_t <= -590.0 and -365.0 <= cy_t <= -324.0)
        is_hercules_cape = (-712.0 <= cx_t <= -604.0 and -262.0 <= cy_t <= -156.0)
        if is_hercules_cape:
            mi_top = 16  # hercules_striped_granite across Hercules waterfront promontory
        elif is_lighthouse_head:
            mi_top = 2   # waterfront granite around South Mole Head lighthouse
        else:
            mi_top = 5   # harbor_reclamation_gravel
        try:
            f = bm_mole.faces.new((v0, v1, v2) if nz >= 0.0 else (v0, v2, v1))
            f.material_index = mi_top
        except ValueError:
            pass

    # Feather the north shore slope from the Y=-44..-48 crest cleanly down to Z=-0.04m along Olgino coast (-953,-9)..(-568,-26)
    north_feather = [
        ((-952.96, -8.96), (-910.0, -34.0)),
        ((-865.0, -22.0), (-890.0, -44.0)),
        ((-760.0, -32.0), (-810.0, -48.0)),
        ((-650.0, -30.0), (-680.0, -48.0)),
        ((-568.0, -26.0), (-568.0, -44.0)),
    ]
    nf_out_v = [bm_mole.verts.new((p[0][0], p[0][1], -0.04)) for p in north_feather]
    nf_in_v = [bm_mole.verts.new((p[1][0], p[1][1], _mole_z(p[1][0], p[1][1]))) for p in north_feather]
    for i in range(len(north_feather) - 1):
        try:
            fn = bm_mole.faces.new((nf_in_v[i], nf_in_v[i + 1], nf_out_v[i + 1], nf_out_v[i]))
            fn.material_index = 5
        except ValueError:
            pass

    n_m = len(pts_d)
    area2 = sum(pts_d[i][0] * pts_d[(i + 1) % n_m][1] - pts_d[(i + 1) % n_m][0] * pts_d[i][1] for i in range(n_m))
    ccw = area2 >= 0.0
    for i in range(n_m):
        j = (i + 1) % n_m
        quad = (bot_vs[i], bot_vs[j], top_vs[j], top_vs[i]) if ccw else (bot_vs[j], bot_vs[i], top_vs[i], top_vs[j])
        try:
            fs = bm_mole.faces.new(quad)
            fs.material_index = 1  # concrete quay wall
        except ValueError:
            pass

    # 2. Outer Armored Granite Riprap Rock Slope (`mats["breakwater_boulder"]`) along ALL water edges:
    #    (a) Outer C-mole & South Mole Head (harbor_pts[0..25])
    #    (b) North Mole Head & Coastal Seawall link east to (-437.3, -173.2) (harbor_pts[38..51])
    def _add_riprap_arm(rim_pts, out_sign=1.0, z_crest=2.25, z_mid=-0.15, z_toe=-2.25, w_toe=10.5, b_per_seg=4):
        dense = [rim_pts[0]]
        for i in range(len(rim_pts) - 1):
            ax, ay = rim_pts[i]
            bx, by = rim_pts[i + 1]
            d = math.hypot(bx - ax, by - ay)
            steps = max(1, int(round(d / 13.0)))
            for s in range(1, steps + 1):
                t = s / steps
                dense.append((ax + t * (bx - ax), ay + t * (by - ay)))
        nr = len(dense)
        c_vs, m_vs, t_vs = [], [], []
        for i, (x, y) in enumerate(dense):
            if i == 0:
                dx, dy = dense[1][0] - x, dense[1][1] - y
            elif i == nr - 1:
                dx, dy = x - dense[nr - 2][0], y - dense[nr - 2][1]
            else:
                dx, dy = dense[i + 1][0] - dense[i - 1][0], dense[i + 1][1] - dense[i - 1][1]
            ln = max(math.hypot(dx, dy), 1e-4)
            nx, ny = (dy / ln) * out_sign, (-dx / ln) * out_sign
            jit = math.sin(i * 2.37) * 0.55 + math.cos(i * 4.13) * 0.35
            z_jit = math.sin(i * 3.11) * 0.24
            zc = z_crest(x, y) if callable(z_crest) else z_crest
            c_vs.append(bm_mole.verts.new((x + nx * (0.4 + jit * 0.25), y + ny * (0.4 + jit * 0.25), zc + z_jit * 0.35)))
            m_vs.append(bm_mole.verts.new((x + nx * (w_toe * 0.50 + jit * 0.8), y + ny * (w_toe * 0.50 + jit * 0.8), z_mid + z_jit)))
            t_vs.append(bm_mole.verts.new((x + nx * (w_toe + jit * 1.1), y + ny * (w_toe + jit * 1.1), z_toe)))
        for i in range(nr - 1):
            for q in (
                (c_vs[i], m_vs[i], m_vs[i + 1], c_vs[i + 1]),
                (m_vs[i], t_vs[i], t_vs[i + 1], m_vs[i + 1]),
            ):
                try:
                    fr = bm_mole.faces.new(q)
                    fr.material_index = 0
                    fr.smooth = False
                except ValueError:
                    pass
        for i in range(0, nr - 1):
            ax, ay = dense[i]
            bx, by = dense[i + 1]
            dx, dy = bx - ax, by - ay
            ln = max(math.hypot(dx, dy), 1e-4)
            nx, ny = (dy / ln) * out_sign, (-dx / ln) * out_sign
            for sub in range(b_per_seg):
                t = (sub + 0.25) / b_per_seg
                rx = ax + t * dx + nx * (2.0 + ((i + sub) % 4) * (w_toe * 0.16))
                ry = ay + t * dy + ny * (2.0 + ((i + sub) % 4) * (w_toe * 0.16))
                rz = 1.10 - ((i + sub) % 4) * 0.54
                rad = 1.35 + ((i * 5 + sub * 3) % 5) * 0.28
                m_b = (
                    Matrix.Translation((rx, ry, rz))
                    @ Matrix.Rotation(i * 0.9 + sub * 1.3, 4, 'Z')
                    @ Matrix.Rotation(0.4 * ((sub % 2) - 0.5), 4, 'X')
                    @ Matrix.Diagonal((rad * 1.25, rad * 0.95, rad * 0.78, 1.0))
                )
                ret = bmesh.ops.create_icosphere(bm_mole, subdivisions=1, radius=1.0, matrix=m_b)
                _assign_mat_verts(ret["verts"], 0, smooth=False)

    _add_riprap_arm(list(harbor_pts[:26]), out_sign=1.0, z_crest=2.25, w_toe=10.5, b_per_seg=4)
    _add_riprap_arm(list(harbor_pts[38:]), out_sign=-1.0, z_crest=lambda x, y: 1.05 if x < -560.0 else 0.55, w_toe=7.8, b_per_seg=2)

    # 3. Concrete Wave-Deflector Parapet Wall (Z=+2.00..+3.50m) + Paved Harbor Access Road & Turnaround
    parapet_pts = list(harbor_pts[3:25])
    _add_extruded_strip(
        bm_mole, parapet_pts, 0.75,
        lambda x, y, k: 3.50,
        lambda x, y, zt, k: 1.85,
        mat_top=1, mat_side=1, cap_ends=True,
    )

    # Full Harbor Access Road connecting KZ-2 service road (-566, -95) across reclamation neck
    # onto the C-breakwater crown all the way to the Chapel turnaround (-615, -342)
    harbor_road_ctrl = [
        (-566.0, -95.0), (-645.0, -106.0), (-755.0, -118.0), (-845.0, -106.0),
        (-862.0, -78.0), (-868.0, -118.0), (-932.0, -384.0), (-918.0, -412.0),
        (-662.0, -474.0), (-646.0, -464.0), (-615.0, -342.0),
    ]
    harbor_road_pts = _catmull_rom_2d(harbor_road_ctrl, subdiv=2)
    _add_extruded_strip(
        bm_mole, harbor_road_pts, 4.0,
        lambda x, y, k: _mole_z(x, y) + 0.06,
        lambda x, y, zt, k: _mole_z(x, y) - 0.14,
        mat_top=6, mat_side=2, cap_ends=True,
    )
    # Turnaround & expanded marina parking apron conforming smoothly to mole slope (-668, -138, yaw=-0.22, 20 stalls)
    ca_ap, sa_ap = math.cos(-0.22), math.sin(-0.22)
    apron_axis = [
        (-668.0 - 24.0 * ca_ap, -138.0 - 24.0 * sa_ap),
        (-668.0, -138.0),
        (-668.0 + 24.0 * ca_ap, -138.0 + 24.0 * sa_ap),
    ]
    _add_extruded_strip(
        bm_mole, apron_axis, 14.0,
        lambda x, y, k: _mole_z(x, y) + 0.06,
        lambda x, y, zt, k: _mole_z(x, y) - 0.16,
        mat_top=6, mat_side=2, cap_ends=True,
    )
    _add_extruded_strip(
        bm_mole, [(-645.0, -106.0), (-665.0, -138.0)], 3.6,
        lambda x, y, k: _mole_z(x, y) + 0.06,
        lambda x, y, zt, k: _mole_z(x, y) - 0.12,
        mat_top=6, mat_side=2, cap_ends=True,
    )
    # Dashed white centerline markings along the harbor access & breakwater road + twin parking rows
    for i in range(0, len(harbor_road_pts) - 1, 2):
        ax, ay = harbor_road_pts[i]
        bx, by = harbor_road_pts[i + 1]
        xm, ym = 0.5 * (ax + bx), 0.5 * (ay + by)
        yaw_r = math.atan2(by - ay, bx - ax)
        _add_box(bm_mole, xm, ym, _mole_z(xm, ym) + 0.08, max(0.8, math.hypot(bx - ax, by - ay) * 0.65), 0.16, 0.03, yaw=yaw_r, mat_index=7)
    ca_p, sa_p = math.cos(-0.22), math.sin(-0.22)
    for row_off in (-6.4, 6.4):
        for st_i in range(-5, 6):
            lx = st_i * 3.3
            sx = -668.0 + lx * ca_p - row_off * sa_p
            sy = -138.0 + lx * sa_p + row_off * ca_p
            _add_box(bm_mole, sx, sy, _mole_z(sx, sy) + 0.09, 0.14, 5.2, 0.03, yaw=-0.22, mat_index=7)

    # 3b. Hercules Striped Granite Waterfront Promontory Terrace, Circular Lawn Islands & Fenced Sports Court (ref_v_05)
    herc_cape_poly = [
        (-696.0, -172.0), (-707.5, -221.5), (-634.5, -239.5), (-635.5, -257.0),
        (-629.5, -257.5), (-623.5, -254.5), (-620.0, -249.0), (-608.0, -169.0),
        (-646.0, -161.0),
    ]
    hc_tris = _geom.tessellate_polygon([[Vector((p[0], p[1])) for p in herc_cape_poly]])
    hc_tvs = [bm_mole.verts.new((x, y, _mole_z(x, y) + 0.07)) for x, y in herc_cape_poly]
    for i0, i1, i2 in hc_tris:
        v0, v1, v2 = hc_tvs[i0], hc_tvs[i1], hc_tvs[i2]
        nz = (v1.co - v0.co).cross(v2.co - v0.co).z
        try:
            f = bm_mole.faces.new((v0, v1, v2) if nz >= 0.0 else (v0, v2, v1))
            f.material_index = 16  # hercules_striped_granite
        except ValueError:
            pass
    # Architectural contrasting mid-grey granite linear accent stripes across the terrace (ref_v_05)
    st_yaw = -0.23
    ca_st, sa_st = math.cos(st_yaw), math.sin(st_yaw)
    for si in range(-12, 13):
        if si % 2 != 0:
            continue
        ly_s = si * 3.1
        for seg_k, (lx0, lx1) in enumerate(((-28.0, -4.0), (2.0, 22.0))):
            if (si + seg_k) % 3 == 0:
                continue
            lxm = 0.5 * (lx0 + lx1)
            sx = -666.0 + lxm * ca_st - ly_s * sa_st
            sy = -205.0 + lxm * sa_st + ly_s * ca_st
            if _point_in_poly(sx, sy, herc_cape_poly) and not (-639.0 <= sx <= -614.0 and -214.0 <= sy <= -180.0):
                _add_box(bm_mole, sx, sy, _mole_z(sx, sy) + 0.082, (lx1 - lx0), 1.05, 0.02, yaw=st_yaw, mat_index=2)
    # 2 Circular recessed landscaped green lawn islands in the striped terrace (ref_v_05 center)
    for lx_c, ly_c, rad_l in ((-662.0, -182.0, 5.2), (-648.0, -174.0, 3.8)):
        zl = _mole_z(lx_c, ly_c) + 0.09
        ring_out = [(lx_c + (rad_l + 0.35) * math.cos(a), ly_c + (rad_l + 0.35) * math.sin(a)) for a in [k * math.tau / 20 for k in range(20)]]
        ring_in = [(lx_c + rad_l * math.cos(a), ly_c + rad_l * math.sin(a)) for a in [k * math.tau / 20 for k in range(20)]]
        _add_prism_poly(bm_mole, ring_out, zl - 0.04, zl + 0.05, mat_top=2, mat_side=2)
        _add_prism_poly(bm_mole, ring_in, zl, zl + 0.09, mat_top=12, mat_side=12)
        # Low ornamental shrub clusters inside lawn islands
        for sh_i in range(3):
            sa = sh_i * 2.1 + rad_l
            shx = lx_c + math.cos(sa) * (rad_l * 0.42)
            shy = ly_c + math.sin(sa) * (rad_l * 0.42)
            _add_organic_tree(bm_mole, shx, shy, zl + 0.08, 2.2 + 0.4 * (sh_i % 2), is_birch=False, seed_i=400 + sh_i + int(rad_l * 10), mat_bark=15, mat_birch=14, mat_pine=13)
    # Stepped granite waterfront seating terrace along south cape edge (pts[34]->pts[35])
    for step_k, off_s in enumerate((0.9, 1.8, 2.7)):
        p_a = (harbor_pts[34][0] + 6.0 + off_s * 0.22, harbor_pts[34][1] - 0.5 + off_s * 0.97)
        p_b = (harbor_pts[35][0] - 4.0 + off_s * 0.22, harbor_pts[35][1] + 0.5 + off_s * 0.97)
        _add_extruded_strip(
            bm_mole, [p_a, p_b], 0.48,
            lambda x, y, k, sk=step_k: _mole_z(x, y) + 0.14 + sk * 0.22,
            lambda x, y, zt, k: _mole_z(x, y) - 0.10,
            mat_top=2, mat_side=1, cap_ends=True,
        )
    # 12 low dark architectural waterfront perimeter bollard lights around Hercules Cape
    for bx_p, by_p in (
        (-701.0, -220.0), (-688.0, -225.0), (-675.0, -229.0), (-661.0, -233.0),
        (-647.0, -236.5), (-636.0, -242.0), (-631.0, -252.0), (-622.0, -246.0),
        (-618.0, -228.0), (-615.0, -210.0), (-612.0, -190.0), (-609.0, -172.0),
    ):
        zb_p = _mole_z(bx_p, by_p) + 0.07
        _add_tapered_strut(bm_mole, (bx_p, by_p, zb_p), (bx_p, by_p, zb_p + 0.78), r0=0.11, r1=0.095, segments=8, mat_index=3)
        _add_tapered_strut(bm_mole, (bx_p, by_p, zb_p + 0.78), (bx_p, by_p, zb_p + 0.92), r0=0.09, r1=0.09, segments=8, mat_index=4)
        _add_tapered_strut(bm_mole, (bx_p, by_p, zb_p + 0.92), (bx_p, by_p, zb_p + 0.98), r0=0.12, r1=0.04, segments=8, mat_index=3)

    # 3c. Fenced Dark-Asphalt Mini-Football / Basketball Sports Court + Cypress Hedge Row (ref_v_05 right!)
    sc_x, sc_y, sc_yaw = -626.5, -198.0, 1.41  # aligned parallel to east seawall pts[39]->pts[40]
    sc_z = _mole_z(sc_x, sc_y) + 0.08
    sc_l, sc_w = 25.0, 14.5
    ca_sc, sa_sc = math.cos(sc_yaw), math.sin(sc_yaw)
    _add_box(bm_mole, sc_x, sc_y, sc_z + 0.02, sc_l + 2.2, sc_w + 2.0, 0.10, yaw=sc_yaw, mat_index=1)
    _add_box(bm_mole, sc_x, sc_y, sc_z + 0.08, sc_l, sc_w, 0.06, yaw=sc_yaw, mat_index=6)
    # Crisp white painted court markings (outer boundary, center line, center circle, end key boxes)
    def _sc_pt(lx, ly, dz=0.118):
        return (sc_x + lx * ca_sc - ly * sa_sc, sc_y + lx * sa_sc + ly * ca_sc, sc_z + dz)
    for lx_m, ly_m, sx_m, sy_m in (
        (0.0, sc_w * 0.45, sc_l * 0.90, 0.14), (0.0, -sc_w * 0.45, sc_l * 0.90, 0.14),
        (sc_l * 0.45, 0.0, 0.14, sc_w * 0.90), (-sc_l * 0.45, 0.0, 0.14, sc_w * 0.90),
        (0.0, 0.0, 0.14, sc_w * 0.90),
        (sc_l * 0.34, 0.0, 0.12, 4.6), (-sc_l * 0.34, 0.0, 0.12, 4.6),
        (sc_l * 0.395, 2.3, sc_l * 0.11, 0.12), (sc_l * 0.395, -2.3, sc_l * 0.11, 0.12),
        (-sc_l * 0.395, 2.3, sc_l * 0.11, 0.12), (-sc_l * 0.395, -2.3, sc_l * 0.11, 0.12),
    ):
        px_m, py_m, pz_m = _sc_pt(lx_m, ly_m)
        _add_box(bm_mole, px_m, py_m, pz_m, sx_m, sy_m, 0.02, yaw=sc_yaw, mat_index=7)
    for ci in range(16):
        a0 = ci * math.tau / 16.0
        a1 = (ci + 1) * math.tau / 16.0
        p0 = _sc_pt(2.4 * math.cos(a0), 2.4 * math.sin(a0))
        p1 = _sc_pt(2.4 * math.cos(a1), 2.4 * math.sin(a1))
        _add_rect_beam(bm_mole, p0, p1, width=0.12, height=0.02, mat_index=7)
    # Twin basketball backboards & mini-football goal frames
    for end_s in (-1.0, 1.0):
        gx_p, gy_p, gz_p = _sc_pt(end_s * (sc_l * 0.46), 0.0, 0.12)
        _add_strut(bm_mole, (gx_p, gy_p, gz_p), (gx_p, gy_p, gz_p + 3.45), radius=0.07, segments=6, mat_index=3)
        bx_b, by_b, bz_b = _sc_pt(end_s * (sc_l * 0.43), 0.0, 3.25)
        _add_box(bm_mole, bx_b, by_b, bz_b, 0.08, 1.65, 1.05, yaw=sc_yaw, mat_index=7)
        for gp_y in (-1.5, 1.5):
            g0 = _sc_pt(end_s * (sc_l * 0.44), gp_y, 0.12)
            g1 = _sc_pt(end_s * (sc_l * 0.44), gp_y, 2.15)
            _add_strut(bm_mole, g0, g1, radius=0.045, segments=6, mat_index=7)
        _add_strut(bm_mole, _sc_pt(end_s * (sc_l * 0.44), -1.5, 2.15), _sc_pt(end_s * (sc_l * 0.44), 1.5, 2.15), radius=0.045, segments=6, mat_index=7)
    # 3.4m tall dark steel mesh sports fence around the court perimeter
    fp_pts = [
        (-sc_l * 0.51, -sc_w * 0.51), (sc_l * 0.51, -sc_w * 0.51),
        (sc_l * 0.51, sc_w * 0.51), (-sc_l * 0.51, sc_w * 0.51),
    ]
    for fi in range(4):
        fa, fb = fp_pts[fi], fp_pts[(fi + 1) % 4]
        slen = math.hypot(fb[0] - fa[0], fb[1] - fa[1])
        n_posts = max(3, int(round(slen / 3.2)))
        for pi in range(n_posts):
            t = pi / n_posts
            lx, ly = fa[0] + t * (fb[0] - fa[0]), fa[1] + t * (fb[1] - fa[1])
            p_b = _sc_pt(lx, ly, 0.08)
            p_t = _sc_pt(lx, ly, 3.45)
            _add_strut(bm_mole, p_b, p_t, radius=0.045, segments=6, mat_index=3)
            # Slender intermediate mesh verticals
            if pi < n_posts:
                for ms in (0.33, 0.67):
                    tm = (pi + ms) / n_posts
                    mx, my = fa[0] + tm * (fb[0] - fa[0]), fa[1] + tm * (fb[1] - fa[1])
                    _add_strut(bm_mole, _sc_pt(mx, my, 0.12), _sc_pt(mx, my, 3.42), radius=0.015, segments=4, mat_index=3)
        for rz_f in (1.15, 2.30, 3.42):
            _add_strut(bm_mole, _sc_pt(fa[0], fa[1], rz_f), _sc_pt(fb[0], fb[1], rz_f), radius=0.032, segments=6, mat_index=3)
    # Row of 14 tall evergreen cypress/thuja trees separating striped terrace & sports court (ref_v_05!)
    for hi in range(14):
        th_f = -0.46 + (hi / 13.0) * 0.92
        hx_c, hy_c, hz_c = _sc_pt(th_f * sc_l, sc_w * 0.66, 0.04)
        ch_h = 3.2 + 0.55 * ((hi * 3) % 3)
        _add_tapered_strut(bm_mole, (hx_c, hy_c, hz_c), (hx_c, hy_c, hz_c + 0.55), r0=0.10, r1=0.07, segments=6, mat_index=15)
        _add_tapered_strut(bm_mole, (hx_c, hy_c, hz_c + 0.45), (hx_c, hy_c, hz_c + ch_h), r0=0.62, r1=0.10, segments=7, mat_index=13)

    # 3d. West Mole Boatyard Service Apron & Coastal Pine/Birch Windbreak (aligned +1.341 rad along pts[31]->pts[32]!)
    _add_box(bm_mole, -880.0, -260.0, _mole_z(-880.0, -260.0) + 0.04, 182.0, 24.0, 0.14, yaw=1.341, mat_index=6)
    _add_extruded_strip(
        bm_mole, [(-900.0, -162.0), (-940.0, -335.0)], 5.2,
        lambda x, y, k: _mole_z(x, y) + 0.55,
        lambda x, y, zt, k: _mole_z(x, y) - 0.15,
        mat_top=12, mat_side=5, cap_ends=True,
    )
    for wi in range(14):
        tw = (wi + 0.5) / 14.0
        tx = -900.0 + tw * (-940.0 - (-900.0)) + math.sin(wi * 2.3) * 1.4
        ty = -162.0 + tw * (-335.0 - (-162.0)) + math.cos(wi * 1.9) * 1.4
        tz = _mole_z(tx, ty) + 0.48
        _add_organic_tree(bm_mole, tx, ty, tz, 5.2 + (wi % 3) * 1.1, is_birch=(wi % 3 == 0), seed_i=500 + wi, mat_bark=15, mat_birch=14, mat_pine=13)

    # Granite inner quay coping apron along West/South/North basin edges (pts[28..37])
    _add_extruded_strip(
        bm_mole, list(harbor_pts[28:38]), 3.8,
        lambda x, y, k: _mole_z(x, y) + 0.05,
        lambda x, y, zt, k: _mole_z(x, y) - 0.15,
        mat_top=2, mat_side=1, cap_ends=True,
    )

    # 4. Coastal Promenade Wall & Walkway connecting North Mole Head (-606, -167) East to (-437.3, -173.2)
    coast_link = list(harbor_pts[40:])
    _add_extruded_strip(
        bm_mole, coast_link, 3.6,
        lambda x, y, k: 0.95 if k < 4 else 0.45,
        lambda x, y, zt, k: -2.20,
        mat_top=2, mat_side=1, cap_ends=True,
    )

    # 5. Coastal Grass Windbreak Berms & Botanical Branching Trees framing Harbor & Marina Parking
    berm_specs = [
        ((-835.0, -68.0), (-695.0, -76.0), 11.0, 0.85),
        ((-675.0, -76.0), (-585.0, -66.0), 9.5, 0.75),
    ]
    for b_idx, (p_a, p_b, bw, bh) in enumerate(berm_specs):
        _add_extruded_strip(
            bm_mole, [p_a, p_b], bw,
            lambda x, y, k: _mole_z(x, y) + bh,
            lambda x, y, zt, k: _mole_z(x, y) - 0.25,
            mat_top=12, mat_side=5, cap_ends=True,
        )
        for ti in range(10):
            tt = (ti + 0.5) / 10.0
            tx = p_a[0] + tt * (p_b[0] - p_a[0]) + math.sin(ti * 2.1 + b_idx) * 2.5
            ty = p_a[1] + tt * (p_b[1] - p_a[1]) + math.cos(ti * 1.7 + b_idx) * 2.5
            tz = _mole_z(tx, ty) + bh * 0.8
            th = 5.6 + (ti % 3) * 1.3
            _add_organic_tree(bm_mole, tx, ty, tz, th, is_birch=(ti % 3 == 1), seed_i=ti + b_idx * 17, mat_bark=15, mat_birch=14, mat_pine=13)
    # 8 botanical trees framing the Marina Parking Apron (-698..-640, -120..-152)
    for pi_t, (tx, ty) in enumerate((
        (-696.0, -126.0), (-682.0, -122.0), (-652.0, -122.0), (-638.0, -128.0),
        (-698.0, -148.0), (-688.0, -154.0), (-646.0, -154.0), (-604.0, -138.0),
    )):
        _add_organic_tree(bm_mole, tx, ty, _mole_z(tx, ty), 5.8 + (pi_t % 3) * 1.2, is_birch=(pi_t % 2 == 0), seed_i=620 + pi_t, mat_bark=15, mat_birch=14, mat_pine=13)

    # 6. Inner Basin Vertical Rubber D-Fenders, Shore-Power Pedestals & Cast-Iron T-Head Mooring Bollards
    for i in range(28, 36):
        ax, ay = harbor_pts[i]
        bx, by = harbor_pts[i + 1]
        seg_l = math.hypot(bx - ax, by - ay)
        yaw_q = math.atan2(by - ay, bx - ax)
        nx_q, ny_q = -(by - ay) / max(seg_l, 1e-4), (bx - ax) / max(seg_l, 1e-4)
        n_bol = max(2, int(seg_l / 20.0))
        for b in range(1, n_bol):
            t = b / n_bol
            px, py = ax + t * (bx - ax), ay + t * (by - ay)
            zq = _mole_z(px, py)
            _add_chamfered_pier(bm_mole, px, py, zq - 0.02, zq + 0.12, 0.62, 0.62, chamfer=0.08, yaw=yaw_q, mat_index=1)
            _add_tapered_strut(bm_mole, (px, py, zq + 0.12), (px, py, zq + 0.58), r0=0.20, r1=0.14, segments=12, mat_index=3, smooth=True)
            _add_tapered_strut(bm_mole, (px, py, zq + 0.58), (px, py, zq + 0.72), r0=0.14, r1=0.25, segments=12, mat_index=3, smooth=True)
            _add_tapered_strut(bm_mole, (px, py, zq + 0.72), (px, py, zq + 0.78), r0=0.25, r1=0.08, segments=12, mat_index=3, smooth=True)
            hx_off, hy_off = 0.28 * math.cos(yaw_q), 0.28 * math.sin(yaw_q)
            _add_strut(bm_mole, (px - hx_off, py - hy_off, zq + 0.64), (px + hx_off, py + hy_off, zq + 0.64), radius=0.055, segments=8, mat_index=3)
            fx, fy = px - nx_q * 0.22, py - ny_q * 0.22
            _add_box(bm_mole, fx, fy, 0.5 * (zq - 0.50), 0.26, 0.24, max(0.9, zq + 0.45), yaw=yaw_q, mat_index=3)
            # Shore-power utility pedestal every second bollard inset 1.6m from quay edge
            if b % 2 == 0:
                ux_p, uy_p = px + nx_q * 1.65, py + ny_q * 1.65
                _add_box(bm_mole, ux_p, uy_p, zq + 0.48, 0.34, 0.26, 0.92, yaw=yaw_q, mat_index=7)
                _add_box(bm_mole, ux_p, uy_p, zq + 0.98, 0.38, 0.30, 0.12, yaw=yaw_q, mat_index=3)
                _add_box(bm_mole, ux_p, uy_p, zq + 0.86, 0.26, 0.28, 0.10, yaw=yaw_q, mat_index=4)

    # Warm mole walkway light poles along outer C-breakwater crown, West Mole quay & harbor access road
    for lx, ly in list(harbor_pts[5:21:2]) + [
        (-605.0, -96.0), (-675.0, -108.0), (-755.0, -118.0), (-825.0, -106.0),
        (-848.0, -180.0), (-858.0, -230.0), (-868.0, -280.0), (-878.0, -330.0),
    ]:
        zb = _mole_z(lx, ly)
        _add_strut(bm_mole, (lx, ly, zb), (lx, ly, zb + 5.2), radius=0.09, segments=6, mat_index=3)
        _add_box(bm_mole, lx, ly, zb + 5.25, 0.55, 0.55, 0.22, mat_index=4)

    obj_mole = _finalize_bmesh_obj(
        bm_mole, "Mesh_Lakhta_NW_Breakwater_Mole", "Lakhta_NW_Breakwater_Mole",
        col, [
            mat_boulder, mat_conc, mat_granite, mat_dark, mat_lamp, mat_reclaim, mat_asphalt,
            mat_white, mat_gold, mat_roof, mat_red_b, mat_grn_b, mat_lawn, mat_pine, mat_birch, mat_bark,
            mat_striped,
        ],
        stage=3,
    )

    # 7. Hercules Harbor Dark-Timber Lighthouse (ref_v_04), Modern Glass-and-Timber Pavilion (ref_v_05),
    #    Yacht Club, Port Control, Boatyard + Onshore Cradles, 50t Yellow Wheeled Travelift & Beacons
    bm_acc = bmesh.new()

    def _add_riprap_mound(cx, cy, z_base, r_min, r_max, count, seed_off, mat_b=13):
        """Scatters craggy angular granite riprap boulders around a harbor lighthouse head."""
        for bi in range(count):
            ang = bi * 2.39996 + seed_off
            frac = (bi + 0.5) / count
            rad_d = r_min + (r_max - r_min) * (frac ** 0.72)
            bx = cx + math.cos(ang) * rad_d
            by = cy + math.sin(ang) * rad_d
            bz = z_base + (1.0 - frac) * 1.95 - 0.55 + 0.28 * math.sin(bi * 2.9 + seed_off)
            br = 0.95 + ((bi * 7 + seed_off) % 5) * 0.26
            m_b = (
                Matrix.Translation((bx, by, bz))
                @ Matrix.Rotation(ang * 1.7, 4, 'Z')
                @ Matrix.Rotation(0.45 * math.sin(bi * 1.3), 4, 'X')
                @ Matrix.Diagonal((br * 1.28, br * 0.96, br * 0.74, 1.0))
            )
            ret = bmesh.ops.create_icosphere(bm_acc, subdivisions=1, radius=1.0, matrix=m_b)
            for vi, v in enumerate(ret["verts"]):
                d = Vector((v.co.x - bx, v.co.y - by, v.co.z - bz))
                jag = 0.78 + 0.42 * abs(math.sin(bi * 3.1 + vi * 2.7 + seed_off))
                v.co.x = bx + d.x * jag
                v.co.y = by + d.y * jag
                v.co.z = bz + d.z * (0.82 + 0.28 * math.cos(bi + vi * 1.9))
            _assign_mat_verts(ret["verts"], mat_b, smooth=False)

    def _add_hercules_lighthouse(lx, ly, z_deck, scale=1.0, optic_mat=3, mound_r=11.0, mound_cnt=44, seed_off=1):
        """
        Authentic Hercules dark timber-and-slate harbor entrance lighthouse (ref_v_04):
        octagonal granite plinth + tapered dark-timber tower + cantilevered gallery railing
        + glazed octagonal lantern room w/ glowing maritime optic + tiered slate cupola spire.
        """
        _add_riprap_mound(lx, ly, z_deck, 2.2 * scale, mound_r, mound_cnt, seed_off=seed_off, mat_b=13)
        zb = z_deck + 0.35
        # Octagonal stone masonry base plinth (Z = zb .. zb + 2.4*s)
        _add_tapered_strut(bm_acc, (lx, ly, zb - 0.5), (lx, ly, zb + 2.35 * scale), r0=2.65 * scale, r1=2.25 * scale, segments=8, mat_index=1)
        # Tapered dark-timber octagonal shaft (Z = +2.35 .. +7.05*s)
        z_sh0 = zb + 2.35 * scale
        z_sh1 = zb + 7.05 * scale
        _add_tapered_strut(bm_acc, (lx, ly, z_sh0), (lx, ly, z_sh1), r0=2.12 * scale, r1=1.42 * scale, segments=8, mat_index=9)
        # 8 dark timber corner battens + marine entrance door & recessed mullion windows
        for ki in range(8):
            ang = ki * math.tau / 8.0 + math.pi / 8.0
            p0 = (lx + math.cos(ang) * 2.10 * scale, ly + math.sin(ang) * 2.10 * scale, z_sh0)
            p1 = (lx + math.cos(ang) * 1.41 * scale, ly + math.sin(ang) * 1.41 * scale, z_sh1)
            _add_rect_beam(bm_acc, p0, p1, width=0.14 * scale, height=0.14 * scale, mat_index=11)
            if ki % 2 == 0:
                wa = ki * math.tau / 8.0
                wx = lx + math.cos(wa) * 1.72 * scale
                wy = ly + math.sin(wa) * 1.72 * scale
                _add_box(bm_acc, wx, wy, z_sh0 + 2.55 * scale, 0.16 * scale, 0.62 * scale, 1.05 * scale, yaw=wa, mat_index=10)
                _add_box(bm_acc, wx, wy, z_sh0 + 2.55 * scale, 0.22 * scale, 0.74 * scale, 0.10 * scale, yaw=wa, mat_index=11)
        # Cantilevered octagonal gallery deck & balustrade railing
        _add_tapered_strut(bm_acc, (lx, ly, z_sh1 - 0.15 * scale), (lx, ly, z_sh1 + 0.28 * scale), r0=1.55 * scale, r1=2.18 * scale, segments=8, mat_index=9)
        z_gal = z_sh1 + 0.28 * scale
        z_rail = z_gal + 0.96 * scale
        r_rail = 2.02 * scale
        for ki in range(8):
            a0 = ki * math.tau / 8.0
            a1 = (ki + 1) * math.tau / 8.0
            q0 = (lx + math.cos(a0) * r_rail, ly + math.sin(a0) * r_rail)
            q1 = (lx + math.cos(a1) * r_rail, ly + math.sin(a1) * r_rail)
            _add_strut(bm_acc, (q0[0], q0[1], z_gal), (q0[0], q0[1], z_rail), radius=0.048 * scale, segments=6, mat_index=11)
            _add_strut(bm_acc, (0.5 * (q0[0] + q1[0]), 0.5 * (q0[1] + q1[1]), z_gal), (0.5 * (q0[0] + q1[0]), 0.5 * (q0[1] + q1[1]), z_rail), radius=0.032 * scale, segments=5, mat_index=11)
            _add_strut(bm_acc, (q0[0], q0[1], z_rail), (q1[0], q1[1], z_rail), radius=0.045 * scale, segments=6, mat_index=11)
            _add_strut(bm_acc, (q0[0], q0[1], z_gal + 0.48 * scale), (q1[0], q1[1], z_gal + 0.48 * scale), radius=0.028 * scale, segments=5, mat_index=11)
        # Glazed octagonal lantern room + 8 mullions + glowing maritime Fresnel optic inside
        z_lan0 = z_gal
        z_lan1 = z_gal + 1.65 * scale
        _add_tapered_strut(bm_acc, (lx, ly, z_lan0), (lx, ly, z_lan1), r0=1.34 * scale, r1=1.34 * scale, segments=8, mat_index=10)
        _add_tapered_strut(bm_acc, (lx, ly, z_lan0 + 0.35 * scale), (lx, ly, z_lan1 - 0.35 * scale), r0=0.52 * scale, r1=0.52 * scale, segments=10, mat_index=optic_mat, smooth=True)
        for ki in range(8):
            ang = ki * math.tau / 8.0
            mx = lx + math.cos(ang) * 1.36 * scale
            my = ly + math.sin(ang) * 1.36 * scale
            _add_strut(bm_acc, (mx, my, z_lan0), (mx, my, z_lan1), radius=0.055 * scale, segments=6, mat_index=11)
        # Steep tiered dark-slate cupola spire roof + finial mast (total height ~10.8m above plinth)
        _add_tapered_strut(bm_acc, (lx, ly, z_lan1 - 0.05 * scale), (lx, ly, z_lan1 + 0.25 * scale), r0=1.68 * scale, r1=1.42 * scale, segments=8, mat_index=1)
        _add_tapered_strut(bm_acc, (lx, ly, z_lan1 + 0.25 * scale), (lx, ly, z_lan1 + 2.35 * scale), r0=1.42 * scale, r1=0.26 * scale, segments=8, mat_index=1)
        _add_tapered_strut(bm_acc, (lx, ly, z_lan1 + 2.35 * scale), (lx, ly, z_lan1 + 3.05 * scale), r0=0.34 * scale, r1=0.06 * scale, segments=8, mat_index=9)
        _add_strut(bm_acc, (lx, ly, z_lan1 + 3.00 * scale), (lx, ly, z_lan1 + 4.05 * scale), radius=0.045 * scale, segments=6, mat_index=2)

    # South Mole Head Hero Harbor Entrance Lighthouse (replaces crude white cube at CHAPEL_OUTER_POLY, ref_v_04!)
    ch_cx = sum(p[0] for p in CHAPEL_OUTER_POLY) / 4.0
    ch_cy = sum(p[1] for p in CHAPEL_OUTER_POLY) / 4.0
    _add_hercules_lighthouse(ch_cx, ch_cy, _mole_z(ch_cx, ch_cy), scale=1.0, optic_mat=3, mound_r=11.5, mound_cnt=46, seed_off=11)
    # North Mole Head matching dark-timber Starboard Green Harbor Beacon on angular granite riprap
    _add_hercules_lighthouse(-625.5, -253.5, _mole_z(-625.5, -253.5), scale=0.68, optic_mat=4, mound_r=6.8, mound_cnt=24, seed_off=37)

    # (0) Hercules Modern Dark-Framed Glass-and-Timber Waterfront Pavilion + Outdoor Cafe Terrace (ref_v_05 center!)
    pv_x, pv_y, pv_yaw = -673.0, -210.0, -0.23
    pv_z = _mole_z(pv_x, pv_y) + 0.08
    ca_pv, sa_pv = math.cos(pv_yaw), math.sin(pv_yaw)
    def _pv_pt(lx, ly, dz=0.0):
        return (pv_x + lx * ca_pv - ly * sa_pv, pv_y + lx * sa_pv + ly * ca_pv, pv_z + dz)
    # Dark granite base + warm timber floor + transparent glass curtain walls + dark steel mullions + wood ceiling
    _add_box(bm_acc, pv_x, pv_y, pv_z + 0.14, 21.8, 12.0, 0.28, yaw=pv_yaw, mat_index=6)
    _add_box(bm_acc, pv_x, pv_y, pv_z + 2.75, 20.6, 10.8, 4.95, yaw=pv_yaw, mat_index=10)  # transparent glass shell
    _add_box(bm_acc, pv_x, pv_y, pv_z + 5.02, 20.2, 10.4, 0.22, yaw=pv_yaw, mat_index=6)   # interior warm wood ceiling
    _add_box(bm_acc, pv_x, pv_y, pv_z + 5.45, 22.8, 12.8, 0.56, yaw=pv_yaw, mat_index=1)   # overhanging slate-grey flat roof
    # Interior dark service/bar core block visible through transparent glass
    ix_c, iy_c, iz_c = _pv_pt(5.2, 0.8, 2.65)
    _add_box(bm_acc, ix_c, iy_c, iz_c, 6.2, 5.4, 4.75, yaw=pv_yaw, mat_index=9)
    # Crisp dark vertical anodized mullions around all 4 facades (ref_v_05!)
    for mx_i in range(-5, 6):
        lx_m = mx_i * 2.06
        for sy_m in (-5.45, 5.45):
            px_m, py_m, _ = _pv_pt(lx_m, sy_m)
            _add_box(bm_acc, px_m, py_m, pv_z + 2.75, 0.14, 0.22, 5.05, yaw=pv_yaw, mat_index=11)
    for my_i in range(-2, 3):
        ly_m = my_i * 2.16
        for sx_m in (-10.35, 10.35):
            px_m, py_m, _ = _pv_pt(sx_m, ly_m)
            _add_box(bm_acc, px_m, py_m, pv_z + 2.75, 0.22, 0.14, 5.05, yaw=pv_yaw, mat_index=11)
    # Outdoor waterfront terrace cafe tables, modern white chairs & parasols (ref_v_05 SW side!)
    for ti in range(6):
        row_t = ti // 3
        col_t = ti % 3
        lx_t = -6.0 + col_t * 5.2
        ly_t = -8.4 - row_t * 3.4
        tx_c, ty_c, _ = _pv_pt(lx_t, ly_t)
        tz_c = _mole_z(tx_c, ty_c) + 0.08
        _add_strut(bm_acc, (tx_c, ty_c, tz_c), (tx_c, ty_c, tz_c + 0.76), radius=0.045, segments=6, mat_index=11)
        _add_strut(bm_acc, (tx_c, ty_c, tz_c + 0.76), (tx_c, ty_c, tz_c + 0.82), radius=0.62, segments=10, mat_index=0)
        for ch_a in (0.4, 2.5, 4.6):
            chx = tx_c + math.cos(ch_a) * 0.88
            chy = ty_c + math.sin(ch_a) * 0.88
            _add_box(bm_acc, chx, chy, tz_c + 0.44, 0.44, 0.44, 0.08, yaw=ch_a, mat_index=0)
            _add_box(bm_acc, chx + math.cos(ch_a) * 0.20, chy + math.sin(ch_a) * 0.20, tz_c + 0.68, 0.08, 0.44, 0.46, yaw=ch_a, mat_index=0)
        if row_t == 0:
            _add_strut(bm_acc, (tx_c, ty_c, tz_c + 0.82), (tx_c, ty_c, tz_c + 2.55), radius=0.035, segments=6, mat_index=7)
            ret_um = bmesh.ops.create_cone(
                bm_acc, cap_ends=True, cap_tris=False, segments=8, radius1=1.48, radius2=0.10, depth=0.42,
                matrix=Matrix.Translation((tx_c, ty_c, tz_c + 2.58)),
            )
            _assign_mat_verts(ret_um["verts"], 0)

    # (1) Hercules Yacht Club & Harbor Master (-748, -138): 2-story glazed facade + wrap-around timber terrace + brise-soleil
    yc_x, yc_y, yc_yaw = -748.0, -138.0, -0.23
    yc_z = _mole_z(yc_x, yc_y)
    _add_box(bm_acc, yc_x, yc_y, yc_z + 0.16, 27.0, 16.5, 0.38, yaw=yc_yaw, mat_index=6)
    _add_box(bm_acc, yc_x, yc_y, yc_z + 3.70, 22.0, 11.5, 6.80, yaw=yc_yaw, mat_index=5)
    _add_box(bm_acc, yc_x, yc_y, yc_z + 7.25, 25.0, 14.2, 0.44, yaw=yc_yaw, mat_index=1)
    _add_box(bm_acc, yc_x, yc_y, yc_z + 3.65, 23.0, 12.4, 0.28, yaw=yc_yaw, mat_index=7)
    for fi in range(-4, 5):
        lx_off = fi * 2.2 * math.cos(yc_yaw)
        ly_off = fi * 2.2 * math.sin(yc_yaw)
        _add_box(bm_acc, yc_x + lx_off, yc_y + ly_off, yc_z + 3.70, 0.16, 12.1, 6.7, yaw=yc_yaw, mat_index=7)
    ca_y, sa_y = math.cos(yc_yaw), math.sin(yc_yaw)
    for ti in (-7.5, -2.5, 2.5, 7.5):
        tx_c = yc_x + ti * ca_y + 7.0 * sa_y
        ty_c = yc_y + ti * sa_y - 7.0 * ca_y
        _add_strut(bm_acc, (tx_c, ty_c, yc_z + 0.35), (tx_c, ty_c, yc_z + 1.05), radius=0.06, segments=6, mat_index=7)
        _add_strut(bm_acc, (tx_c, ty_c, yc_z + 1.05), (tx_c, ty_c, yc_z + 1.12), radius=0.68, segments=10, mat_index=6)
        _add_strut(bm_acc, (tx_c, ty_c, yc_z + 1.12), (tx_c, ty_c, yc_z + 2.65), radius=0.04, segments=6, mat_index=7)
        ret_um = bmesh.ops.create_cone(
            bm_acc, cap_ends=True, cap_tris=False, segments=8, radius1=1.45, radius2=0.12, depth=0.45,
            matrix=Matrix.Translation((tx_c, ty_c, yc_z + 2.68)),
        )
        _assign_mat_verts(ret_um["verts"], 0)

    # (2) Port Control & Harbor Administration Wing (-624, -154, NE of sports court matching ref_v_05 right!)
    pc_x, pc_y, pc_yaw = -624.0, -154.0, -0.23
    pc_z = _mole_z(pc_x, pc_y)
    _add_box(bm_acc, pc_x, pc_y, pc_z + 0.15, 22.0, 14.0, 0.36, yaw=pc_yaw, mat_index=6)
    _add_box(bm_acc, pc_x, pc_y, pc_z + 3.40, 19.5, 11.2, 6.20, yaw=pc_yaw, mat_index=0)
    _add_box(bm_acc, pc_x, pc_y, pc_z + 3.50, 19.8, 11.5, 2.20, yaw=pc_yaw, mat_index=5)
    _add_box(bm_acc, pc_x, pc_y, pc_z + 6.72, 20.6, 12.2, 0.44, yaw=pc_yaw, mat_index=1)
    tw_x = pc_x + 6.5 * math.cos(pc_yaw)
    tw_y = pc_y + 6.5 * math.sin(pc_yaw)
    _add_strut(bm_acc, (tw_x, tw_y, pc_z + 6.7), (tw_x, tw_y, pc_z + 9.2), radius=1.8, segments=8, mat_index=0)
    _add_strut(bm_acc, (tw_x, tw_y, pc_z + 9.2), (tw_x, tw_y, pc_z + 11.2), radius=2.3, segments=8, mat_index=5)
    _add_strut(bm_acc, (tw_x, tw_y, pc_z + 11.2), (tw_x, tw_y, pc_z + 11.7), radius=2.7, segments=8, mat_index=1)
    _add_strut(bm_acc, (tw_x, tw_y, pc_z + 11.7), (tw_x, tw_y, pc_z + 14.0), radius=0.07, segments=6, mat_index=7)

    # (3) 2 Boatyard Hangar Sheds + 8 Sculpted Onshore Winter-Storage Boat Hulls on V-Cradles + Maritime Containers
    for by_x, by_y, sx_b, sy_b, bh_b in (
        (-822.0, -124.0, 15.5, 9.2, 4.8),
        (-850.0, -118.0, 14.0, 8.2, 4.4),
    ):
        by_yaw = -0.23
        by_z = _mole_z(by_x, by_y)
        _add_box(bm_acc, by_x, by_y, by_z + 0.14, sx_b + 2.5, sy_b + 2.0, 0.32, yaw=by_yaw, mat_index=6)
        _add_box(bm_acc, by_x, by_y, by_z + 0.30 + bh_b * 0.5, sx_b, sy_b, bh_b, yaw=by_yaw, mat_index=0)
        _add_box(bm_acc, by_x, by_y, by_z + 0.30 + bh_b * 0.72, sx_b + 0.25, sy_b + 0.15, 0.85, yaw=by_yaw, mat_index=5)
        _add_box(bm_acc, by_x, by_y, by_z + 0.30 + bh_b + 0.22, sx_b + 1.8, sy_b + 1.8, 0.38, yaw=by_yaw, mat_index=1)
        ca_b, sa_b = math.cos(by_yaw), math.sin(by_yaw)
        for rib in (-0.42, 0.0, 0.42):
            rx_r = by_x + rib * sx_b * ca_b
            ry_r = by_y + rib * sx_b * sa_b
            _add_box(bm_acc, rx_r, ry_r, by_z + 0.30 + bh_b * 0.5, 0.24, sy_b + 0.35, bh_b + 0.1, yaw=by_yaw, mat_index=7)

    def _add_cradled_cruiser(dx_c, dy_c, dz_c, yaw_c, hull_mi=0, scale_h=1.0, add_cradle=True):
        cr_rot = Matrix.Translation((dx_c, dy_c, dz_c)) @ Matrix.Rotation(yaw_c, 4, 'Z')
        if add_cradle:
            for cx_cr in (-2.8 * scale_h, 2.2 * scale_h):
                _add_strut(bm_acc, cr_rot @ Vector((cx_cr, -1.25 * scale_h, -0.35)), cr_rot @ Vector((cx_cr, -0.55 * scale_h, 0.55)), radius=0.09, segments=6, mat_index=7)
                _add_strut(bm_acc, cr_rot @ Vector((cx_cr, 1.25 * scale_h, -0.35)), cr_rot @ Vector((cx_cr, 0.55 * scale_h, 0.55)), radius=0.09, segments=6, mat_index=7)
                _add_strut(bm_acc, cr_rot @ Vector((cx_cr, -1.30 * scale_h, -0.35)), cr_rot @ Vector((cx_cr, 1.30 * scale_h, -0.35)), radius=0.09, segments=6, mat_index=7)
        d_stations = [
            (-5.0 * scale_h, 1.35 * scale_h, 0.10, 1.42 * scale_h),
            (-1.8 * scale_h, 1.55 * scale_h, 0.05, 1.52 * scale_h),
            (1.8 * scale_h, 1.40 * scale_h, 0.10, 1.68 * scale_h),
            (4.3 * scale_h, 0.72 * scale_h, 0.32, 1.88 * scale_h),
            (5.4 * scale_h, 0.04 * scale_h, 0.65, 2.04 * scale_h),
        ]
        d_rings = []
        for sx, hw, zb, zt in d_stations:
            d_rings.append([
                bm_acc.verts.new(cr_rot @ Vector((sx, -hw, zt))),
                bm_acc.verts.new(cr_rot @ Vector((sx, -0.65 * hw, 0.45 * zb + 0.55 * zt - 0.28))),
                bm_acc.verts.new(cr_rot @ Vector((sx, 0.0, zb))),
                bm_acc.verts.new(cr_rot @ Vector((sx, 0.65 * hw, 0.45 * zb + 0.55 * zt - 0.28))),
                bm_acc.verts.new(cr_rot @ Vector((sx, hw, zt))),
            ])
        for i in range(len(d_rings) - 1):
            r0, r1 = d_rings[i], d_rings[i + 1]
            for j in range(4):
                try:
                    f = bm_acc.faces.new((r0[j], r1[j], r1[j + 1], r0[j + 1]))
                    f.material_index = hull_mi
                    f.smooth = True
                except ValueError:
                    pass
            try:
                ft = bm_acc.faces.new((r0[4], r1[4], r1[0], r0[0]))
                ft.material_index = 6
            except ValueError:
                pass
        try:
            f_tr = bm_acc.faces.new(tuple(d_rings[0]))
            f_tr.material_index = hull_mi
        except ValueError:
            pass
        _add_sloped_cabin(
            bm_acc, cr_rot,
            -2.8 * scale_h, 1.8 * scale_h, 1.12 * scale_h, 1.48 * scale_h,
            -2.4 * scale_h, 0.5 * scale_h, 0.84 * scale_h, 2.38 * scale_h,
            mat_side=5, mat_roof=0,
        )

    # 3 winter-storage boats beside North Boatyard + 5 along West Mole Boatyard Apron (r2km_05 left!)
    for idx_b, (dx_c, dy_c, byaw_c, h_mi, sc_h) in enumerate((
        (-804.0, -128.0, -0.23 + 0.5 * math.pi, 0, 1.0),
        (-795.0, -130.0, -0.23 + 0.5 * math.pi, 12, 0.92),
        (-786.0, -132.0, -0.23 + 0.5 * math.pi, 0, 1.08),
        (-864.0, -185.0, 0.23, 0, 1.15),
        (-871.0, -215.0, 0.23, 12, 1.05),
        (-878.0, -245.0, 0.23, 0, 1.22),
        (-885.0, -275.0, 0.23, 12, 0.98),
        (-892.0, -305.0, 0.23, 0, 1.12),
    )):
        _add_cradled_cruiser(dx_c, dy_c, _mole_z(dx_c, dy_c) + 0.45, byaw_c, hull_mi=h_mi, scale_h=sc_h, add_cradle=True)
    # 3 Maritime boatyard equipment containers aligned cleanly along West Mole road (+1.341 rad)
    for cx_m, cy_m, mi_c in ((-908.0, -225.0, 12), (-915.0, -255.0, 1), (-922.0, -285.0, 0)):
        cz_m = _mole_z(cx_m, cy_m)
        _add_box(bm_acc, cx_m, cy_m, cz_m + 1.35, 6.2, 2.45, 2.60, yaw=1.341, mat_index=mi_c)
        _add_box(bm_acc, cx_m, cy_m, cz_m + 2.68, 6.3, 2.55, 0.10, yaw=1.341, mat_index=7)

    # (4) 50-Ton Yellow Wheeled Boat Travelift Gantry Crane (H=11.0m, 4 black rubber tires, black hoist straps)
    q33, q34 = harbor_pts[33], harbor_pts[34]
    cr_yaw = math.atan2(q34[1] - q33[1], q34[0] - q33[0]) + 0.5 * math.pi  # perpendicular to quay
    cr_x, cr_y = 0.5 * (q33[0] + q34[0]) - 6.0 * math.cos(cr_yaw), 0.5 * (q33[1] + q34[1]) - 6.0 * math.sin(cr_yaw)
    cr_z = _mole_z(q33[0], q33[1])
    ca_c, sa_c = math.cos(cr_yaw), math.sin(cr_yaw)
    # Twin concrete slipway piers extending out from quay leaving open water launch well in middle
    for ly_p in (-4.0, 4.0):
        px_p = cr_x - ly_p * sa_c
        py_p = cr_y + ly_p * ca_c
        _add_box(bm_acc, px_p, py_p, 0.25, 14.5, 2.0, 2.2, yaw=cr_yaw, mat_index=7)
    # 4 massive black rubber wheels/tires + yellow hubs + steerable wheel bogie forks
    for lx_l in (-4.1, 4.1):
        for ly_l in (-4.0, 4.0):
            wx = cr_x + lx_l * ca_c - ly_l * sa_c
            wy = cr_y + lx_l * sa_c + ly_l * ca_c
            wz_hub = cr_z + 0.90
            # Wheel cylinder axle aligned perpendicular to travel direction (cr_yaw + pi/2)
            ax_dx, ax_dy = -sa_c * 0.30, ca_c * 0.30
            _add_strut(bm_acc, (wx - ax_dx, wy - ax_dy, wz_hub), (wx + ax_dx, wy + ax_dy, wz_hub), radius=0.88, segments=14, mat_index=11)
            _add_strut(bm_acc, (wx - ax_dx * 1.06, wy - ax_dy * 1.06, wz_hub), (wx + ax_dx * 1.06, wy + ax_dy * 1.06, wz_hub), radius=0.42, segments=10, mat_index=8)
            # Heavy yellow wheel-yoke fork + vertical box gantry leg (H = 10.9m)
            _add_box(bm_acc, wx, wy, cr_z + 1.85, 1.35, 1.05, 0.65, yaw=cr_yaw, mat_index=8)
            _add_box(bm_acc, wx, wy, cr_z + 6.45, 0.72, 0.72, 8.80, yaw=cr_yaw, mat_index=8)
    # Twin lower longitudinal yellow side beams + upper cross-beams + winch housings + operator cab
    for ly_b in (-4.0, 4.0):
        bx = cr_x - ly_b * sa_c
        by = cr_y + ly_b * ca_c
        _add_box(bm_acc, bx, by, cr_z + 2.25, 9.4, 0.75, 0.85, yaw=cr_yaw, mat_index=8)
        _add_box(bm_acc, bx, by, cr_z + 10.85, 9.6, 0.82, 0.92, yaw=cr_yaw, mat_index=8)
    for lx_b in (-4.1, 4.1):
        bx = cr_x + lx_b * ca_c
        by = cr_y + lx_b * sa_c
        _add_box(bm_acc, bx, by, cr_z + 10.55, 0.82, 8.8, 0.85, yaw=cr_yaw, mat_index=8)
    # Operator glazed cab mounted on starboard leg
    cab_x = cr_x + 3.8 * ca_c + 4.8 * sa_c
    cab_y = cr_y + 3.8 * sa_c - 4.8 * ca_c
    _add_box(bm_acc, cab_x, cab_y, cr_z + 3.65, 1.9, 1.5, 2.1, yaw=cr_yaw, mat_index=8)
    _add_box(bm_acc, cab_x, cab_y, cr_z + 3.85, 1.96, 1.56, 1.15, yaw=cr_yaw, mat_index=10)
    # 4 heavy black nylon hoist sling straps suspending a sculpted cruiser hull cleanly over the well
    for sx_s in (-2.4, 2.2):
        for ly_s in (-3.8, 3.8):
            tx_s = cr_x + sx_s * ca_c - ly_s * sa_c
            ty_s = cr_y + sx_s * sa_c + ly_s * ca_c
            bx_s = cr_x + sx_s * ca_c - (0.38 * ly_s) * sa_c
            by_s = cr_y + sx_s * sa_c + (0.38 * ly_s) * ca_c
            _add_rect_beam(bm_acc, (tx_s, ty_s, cr_z + 10.4), (bx_s, by_s, cr_z + 2.0), width=0.22, height=0.06, mat_index=11)
        _add_rect_beam(
            bm_acc,
            (cr_x + sx_s * ca_c + 1.45 * sa_c, cr_y + sx_s * sa_c - 1.45 * ca_c, cr_z + 2.0),
            (cr_x + sx_s * ca_c - 1.45 * sa_c, cr_y + sx_s * sa_c + 1.45 * ca_c, cr_z + 2.0),
            width=0.24, height=0.08, mat_index=11,
        )
    _add_cradled_cruiser(cr_x, cr_y, cr_z + 2.02, cr_yaw, hull_mi=0, scale_h=0.92, add_cradle=False)

    mat_timber_acc = _resolve_mat(mats, ["visitor_wood_slat", "cottage_wall_wood"], "Fallback_Marina_Deck", (0.44, 0.29, 0.17, 1.0), roughness=0.72)
    mat_mul_acc = _resolve_mat(mats, ["mullion", "brushed_stainless"], "Fallback_Marina_Alu", (0.30, 0.32, 0.35, 1.0), metallic=0.82, roughness=0.28)
    mat_crane_y = _resolve_mat(mats, ["hercules_crane_yellow", "crane_yellow"], "Fallback_TravelLift_Yellow", (0.90, 0.70, 0.09, 1.0), metallic=0.35, roughness=0.32, coat_weight=0.45)
    mat_lh_timber = _resolve_mat(mats, ["hercules_lighthouse_timber", "cottage_wall_wood"], "Fallback_Hercules_Lighthouse_Timber", (0.22, 0.20, 0.18, 1.0), roughness=0.72)
    mat_clear_acc = _resolve_mat(mats, ["atrium_clear_glass"], "Fallback_Marina_ClearGlass", (0.76, 0.86, 0.94, 1.0), metallic=0.10, roughness=0.04)
    mat_dark_acc = _resolve_mat(mats, ["crane_dark", "visitor_dark_slot"], "Fallback_Marina_DarkSteel", (0.09, 0.10, 0.11, 1.0), metallic=0.55, roughness=0.42)
    mat_navy_acc = _resolve_mat(mats, ["acs_blue"], "Fallback_Marina_Navy", (0.06, 0.14, 0.28, 1.0), metallic=0.35, roughness=0.24, coat_weight=0.75)
    obj_acc = _finalize_bmesh_obj(
        bm_acc, "Mesh_Lakhta_NW_Harbor_Chapel_And_Beacons", "Lakhta_NW_Harbor_Chapel_And_Beacons",
        col, [
            mat_white, mat_roof, mat_gold, mat_red_b, mat_grn_b, mat_cw, mat_timber_acc, mat_mul_acc,
            mat_crane_y, mat_lh_timber, mat_clear_acc, mat_dark_acc, mat_navy_acc, mat_boulder,
        ],
        stage=3,
    )
    return obj_mole, obj_acc


def _build_pontoons_and_yachts(col, mats, harbor_pts):
    """
    Builds 4 floating timber/aluminum yacht pontoons with finger slips inside the sheltered
    NW harbor basin (`Gulf_Of_Finland_Water` Z=-0.60m) and 22 sleek moored sailing & motor yachts.
    """
    mat_timber = _resolve_mat(mats, ["visitor_wood_slat", "cottage_wall_wood"], "Fallback_Pontoon_Timber", (0.46, 0.31, 0.18, 1.0), roughness=0.72)
    mat_alu = _resolve_mat(mats, ["brushed_stainless", "mullion"], "Fallback_Pontoon_Alu", (0.64, 0.66, 0.68, 1.0), metallic=0.86, roughness=0.28)
    mat_hull_w = _resolve_mat(mats, ["visitor_white_sculpt"], "Fallback_Yacht_White", (0.88, 0.89, 0.90, 1.0), metallic=0.10, roughness=0.18, coat_weight=0.85)
    mat_hull_navy = _resolve_mat(mats, ["acs_blue"], "Fallback_Yacht_Navy", (0.06, 0.14, 0.28, 1.0), metallic=0.35, roughness=0.20, coat_weight=0.85)
    mat_glass = _resolve_mat(mats, ["kz2_curtain_wall"], "Fallback_Yacht_Glass", (0.03, 0.08, 0.14, 1.0), metallic=0.25, roughness=0.05)
    mat_mast = _resolve_mat(mats, ["steel_spire", "brushed_stainless"], "Fallback_Yacht_Mast", (0.74, 0.76, 0.78, 1.0), metallic=0.90, roughness=0.24)
    mat_lamp = _resolve_mat(mats, ["street_lamp_warm"], "Fallback_Pontoon_Lamp", (1.0, 0.82, 0.50, 1.0), emission_color=(1.0, 0.82, 0.50, 1.0), emission_strength=10.0)

    # Exact local basin basis aligned with North Quay (harbor_pts[32] -> harbor_pts[33], -13.33 deg)
    q0 = harbor_pts[32]  # (-830.45, -142.57)
    q1 = harbor_pts[33]  # (-699.15, -173.69)
    dx, dy = q1[0] - q0[0], q1[1] - q0[1]
    ln = max(math.hypot(dx, dy), 1e-4)
    ux, uy = dx / ln, dy / ln         # +s along North Quay (ESE)
    vx, vy = uy, -ux                  # +d straight South-Southwest into basin!
    yaw_u = math.atan2(uy, ux)
    yaw_v = math.atan2(vy, vx)

    basin_poly = harbor_pts[28:37]

    def _sd_to_xy(s, d):
        return (q0[0] + ux * s + vx * d, q0[1] + uy * s + vy * d)

    bm_pon = bmesh.new()

    def _add_floating_pier(s0, d0, length, yaw, finger_sides=(-1, 1), finger_step=20.0):
        # Main floating timber deck (Z=-0.16m) + aluminum side pontoon floats (Z=-0.68..-0.24m)
        cx, cy = (
            q0[0] + ux * s0 + vx * d0 + math.cos(yaw) * (length * 0.5),
            q0[1] + uy * s0 + vy * d0 + math.sin(yaw) * (length * 0.5),
        )
        _add_box(bm_pon, cx, cy, -0.18, length, 2.5, 0.14, yaw=yaw, mat_index=0)
        _add_box(bm_pon, cx, cy, -0.45, length, 2.7, 0.42, yaw=yaw, mat_index=1)
        # Articulated access gangway ramp with twin stainless safety handrails
        gx, gy = _sd_to_xy(s0, max(0.0, d0 - 2.0))
        _add_box(bm_pon, gx, gy, 0.65, 6.0, 2.2, 0.16, yaw=yaw, mat_index=1)
        ca_g, sa_g = math.cos(yaw), math.sin(yaw)
        for ry_g in (-1.02, 1.02):
            rx0 = gx - 2.8 * ca_g - ry_g * sa_g
            ry0 = gy - 2.8 * sa_g + ry_g * ca_g
            rx1 = gx + 2.8 * ca_g - ry_g * sa_g
            ry1 = gy + 2.8 * sa_g + ry_g * ca_g
            _add_strut(bm_pon, (rx0, ry0, 0.72), (rx0, ry0, 1.68), radius=0.035, segments=6, mat_index=1)
            _add_strut(bm_pon, (rx1, ry1, 0.72), (rx1, ry1, 1.68), radius=0.035, segments=6, mat_index=1)
            _add_strut(bm_pon, (rx0, ry0, 1.68), (rx1, ry1, 1.68), radius=0.040, segments=6, mat_index=1)

        # Steel guide mooring piles & octagonal marine power/lighting bollards
        n_piles = max(2, int(length / finger_step) + 1)
        for pi in range(n_piles):
            dist = min(length - 1.5, pi * finger_step + 4.0)
            px = q0[0] + ux * s0 + vx * d0 + math.cos(yaw) * dist
            py = q0[1] + uy * s0 + vy * d0 + math.sin(yaw) * dist
            _add_tapered_strut(bm_pon, (px, py, -1.8), (px, py, 1.38), r0=0.16, r1=0.14, segments=10, mat_index=1, smooth=True)
            _add_tapered_strut(bm_pon, (px, py, 1.38), (px, py, 1.48), r0=0.17, r1=0.06, segments=10, mat_index=1, smooth=True)
            # Sleek octagonal brushed-aluminum power/light pedestal slightly offset onto deck
            bx_l = px + math.cos(yaw) * 1.15
            by_l = py + math.sin(yaw) * 1.15
            _add_tapered_strut(bm_pon, (bx_l, by_l, -0.11), (bx_l, by_l, 0.68), r0=0.14, r1=0.11, segments=8, mat_index=1)
            _add_tapered_strut(bm_pon, (bx_l, by_l, 0.68), (bx_l, by_l, 0.84), r0=0.10, r1=0.10, segments=8, mat_index=2)
            _add_tapered_strut(bm_pon, (bx_l, by_l, 0.84), (bx_l, by_l, 0.94), r0=0.15, r1=0.03, segments=8, mat_index=1)

            # Perpendicular finger slips with mooring cleats & finger-tip bumper rollers
            if 8.0 <= dist <= length - 4.0:
                f_yaw = yaw + 0.5 * math.pi
                ca_f, sa_f = math.cos(f_yaw), math.sin(f_yaw)
                for side in finger_sides:
                    fx = px + ca_f * (side * 5.2)
                    fy = py + sa_f * (side * 5.2)
                    _add_box(bm_pon, fx, fy, -0.20, 8.8, 1.15, 0.12, yaw=f_yaw, mat_index=0)
                    _add_box(bm_pon, fx, fy, -0.46, 8.8, 1.30, 0.38, yaw=f_yaw, mat_index=1)
                    # Finger-tip aluminum mooring cleat & end-cap bumper
                    tx_f = px + ca_f * (side * 9.5)
                    ty_f = py + sa_f * (side * 9.5)
                    _add_strut(bm_pon, (tx_f, ty_f, -0.14), (tx_f, ty_f, 0.04), radius=0.09, segments=8, mat_index=1)
                    _add_box(bm_pon, tx_f, ty_f, -0.26, 0.24, 1.25, 0.28, yaw=f_yaw, mat_index=1)

    # 3 North-Quay floating finger piers + 1 South-Quay superyacht pier (fingers every 19m for 5 sleek cruisers!)
    _add_floating_pier(33.0, 2.0, 108.0, yaw_v, finger_sides=(-1, 1), finger_step=21.0)
    _add_floating_pier(75.0, 2.0, 108.0, yaw_v, finger_sides=(-1, 1), finger_step=21.0)
    _add_floating_pier(113.0, 2.0, 92.0, yaw_v, finger_sides=(-1,), finger_step=21.0)
    _add_floating_pier(55.0, 238.0, 122.0, yaw_u, finger_sides=(1,), finger_step=19.0)

    obj_pon = _finalize_bmesh_obj(
        bm_pon, "Mesh_Lakhta_NW_Harbor_Pontoons", "Lakhta_NW_Harbor_Pontoons",
        col, [mat_timber, mat_alu, mat_lamp], stage=3,
    )

    # Build 27 sleek moored sailing & motor yachts + 4 regatta sailboats under sail (ref_v_05/06)
    bm_yacht = bmesh.new()

    def _add_curved_hull(base, stations, hull_mi, boot_mi=1, deck_mi=4, rail_mi=3):
        """Lofts a sleek 9-station x 7-point curved-sheerline yacht hull w/ antifouling boot-stripe & rub-rail."""
        rings = []
        for sx, hw, zb, zt in stations:
            z_boot = 0.06  # dark waterline boot-stripe just above GULF_WATER_Z
            z_mid = 0.42 * z_boot + 0.58 * zt
            w_boot = 0.72 * hw
            w_mid = 0.94 * hw
            rings.append([
                bm_yacht.verts.new(base @ Vector((sx, -hw, zt))),
                bm_yacht.verts.new(base @ Vector((sx, -w_mid, z_mid))),
                bm_yacht.verts.new(base @ Vector((sx, -w_boot, z_boot))),
                bm_yacht.verts.new(base @ Vector((sx, 0.0, zb))),
                bm_yacht.verts.new(base @ Vector((sx, w_boot, z_boot))),
                bm_yacht.verts.new(base @ Vector((sx, w_mid, z_mid))),
                bm_yacht.verts.new(base @ Vector((sx, hw, zt))),
            ])
        for i in range(len(rings) - 1):
            r0, r1 = rings[i], rings[i + 1]
            for j in range(6):
                mi = boot_mi if j in (2, 3) else hull_mi
                try:
                    f = bm_yacht.faces.new((r0[j], r1[j], r1[j + 1], r0[j + 1]))
                    f.material_index = mi
                    f.smooth = True
                except ValueError:
                    pass
            try:
                fd = bm_yacht.faces.new((r0[6], r1[6], r1[0], r0[0]))
                fd.material_index = deck_mi
            except ValueError:
                pass
            # Subtle stainless sheerline rub-rail along port & starboard gunwales
            _add_strut(bm_yacht, r0[0].co, r1[0].co, radius=0.032, segments=4, mat_index=rail_mi)
            _add_strut(bm_yacht, r0[6].co, r1[6].co, radius=0.032, segments=4, mat_index=rail_mi)
        try:
            f_tr = bm_yacht.faces.new(tuple(rings[0]))
            f_tr.material_index = hull_mi
        except ValueError:
            pass

    def _add_sailing_yacht(cx, cy, yaw, loa=13.5, beam=3.8, mast_h=17.5, navy=False, under_sail=False):
        rot = Matrix.Rotation(yaw, 4, 'Z')
        base = Matrix.Translation((cx, cy, GULF_WATER_Z)) @ rot
        hull_mi = 1 if navy else 0

        # Sculpted 9-station curved-sheerline racing/cruising sailboat hull
        stations = [
            (-0.48 * loa, 0.34 * beam, -0.24, 0.90),
            (-0.36 * loa, 0.44 * beam, -0.36, 0.91),
            (-0.22 * loa, 0.49 * beam, -0.46, 0.93),
            (-0.06 * loa, 0.50 * beam, -0.50, 0.96),
            (0.10 * loa, 0.46 * beam, -0.46, 1.01),
            (0.24 * loa, 0.37 * beam, -0.36, 1.09),
            (0.36 * loa, 0.24 * beam, -0.24, 1.20),
            (0.46 * loa, 0.11 * beam, -0.10, 1.32),
            (0.54 * loa, 0.015 * beam, 0.02, 1.44),
        ]
        _add_curved_hull(base, stations, hull_mi=hull_mi, boot_mi=1, deck_mi=4, rail_mi=3)

        # Curved streamlined coachroof cabin + recessed wrap-around dark glass side windows
        _add_sloped_cabin(
            bm_yacht, base,
            -0.16 * loa, 0.25 * loa, 0.31 * beam, 0.96,
            -0.14 * loa, 0.14 * loa, 0.24 * beam, 1.56,
            mat_side=2, mat_roof=0, mat_front=2,
        )
        _add_sloped_cabin(
            bm_yacht, base,
            -0.14 * loa, 0.14 * loa, 0.25 * beam, 1.56,
            -0.13 * loa, 0.11 * loa, 0.21 * beam, 1.66,
            mat_side=0, mat_roof=0, mat_front=0,
        )
        for cy_off in (-0.34 * beam, 0.34 * beam):
            m_co = base @ Matrix.Translation((-0.28 * loa, cy_off, 1.12)) @ Matrix.Diagonal((0.26 * loa, 0.13, 0.30, 1.0))
            rc = bmesh.ops.create_cube(bm_yacht, size=1.0, matrix=m_co)
            _assign_mat_verts(rc["verts"], 0)
        # Twin helm pedestals + stainless bow pulpit & stanchion lifelines
        for hy_off in (-0.18 * beam, 0.18 * beam):
            _add_strut(bm_yacht, base @ Vector((-0.36 * loa, hy_off, 0.90)), base @ Vector((-0.36 * loa, hy_off, 1.65)), radius=0.065, segments=6, mat_index=3)
        for side_s in (-1.0, 1.0):
            r_pts = [
                base @ Vector((-0.44 * loa, side_s * 0.34 * beam, 1.50)),
                base @ Vector((-0.06 * loa, side_s * 0.47 * beam, 1.56)),
                base @ Vector((0.24 * loa, side_s * 0.35 * beam, 1.68)),
                base @ Vector((0.51 * loa, side_s * 0.03 * beam, 1.90)),
            ]
            for rk in range(len(r_pts) - 1):
                _add_strut(bm_yacht, r_pts[rk], r_pts[rk + 1], radius=0.022, segments=4, mat_index=3)
            for rp in r_pts:
                _add_strut(bm_yacht, Vector((rp.x, rp.y, rp.z - 0.56)), rp, radius=0.018, segments=4, mat_index=3)
        _add_strut(bm_yacht, base @ Vector((0.51 * loa, -0.03 * beam, 1.90)), base @ Vector((0.51 * loa, 0.03 * beam, 1.90)), radius=0.022, segments=4, mat_index=3)

        # Tapered aluminum mast, double spreaders, boom & full shroud/stay rigging
        mp_bot = base @ Vector((0.06 * loa, 0.0, 1.60))
        mp_top = base @ Vector((0.04 * loa, 0.0, 1.60 + mast_h))
        _add_tapered_strut(bm_yacht, mp_bot, mp_top, r0=0.12, r1=0.062, segments=8, mat_index=3, smooth=True)
        boom_end = base @ Vector((-0.36 * loa, 0.0, 2.55))
        _add_strut(bm_yacht, base @ Vector((0.06 * loa, 0.0, 2.65)), boom_end, radius=0.085, segments=6, mat_index=3)
        if under_sail:
            # Billowing hoisted crisp white regatta mainsail & jib (ref_v_05 left & ref_v_06!)
            sail_camber = 0.14 * loa
            ms_pts = [
                (0.06 * loa, 0.0, 2.75), (-0.36 * loa, 0.04 * loa, 2.60),
                (0.055 * loa, sail_camber * 0.65, 2.75 + mast_h * 0.34), (-0.24 * loa, sail_camber, 2.70 + mast_h * 0.34),
                (0.05 * loa, sail_camber * 0.45, 2.75 + mast_h * 0.68), (-0.11 * loa, sail_camber * 0.62, 2.70 + mast_h * 0.68),
                (0.04 * loa, 0.0, 1.55 + mast_h * 0.96),
            ]
            sv = [bm_yacht.verts.new(base @ Vector(p)) for p in ms_pts]
            for q in ((sv[0], sv[1], sv[3], sv[2]), (sv[2], sv[3], sv[5], sv[4]), (sv[4], sv[5], sv[6])):
                try:
                    fs = bm_yacht.faces.new(q)
                    fs.material_index = 0
                    fs.smooth = True
                except ValueError:
                    pass
            # Hoisted triangular jib sail from forestay
            jb_pts = [
                (0.51 * loa, 0.0, 1.55), (0.09 * loa, 0.12 * loa, 2.15),
                (0.28 * loa, 0.15 * loa, 2.10 + mast_h * 0.42), (0.045 * loa, 0.0, 1.55 + mast_h * 0.88),
            ]
            jv = [bm_yacht.verts.new(base @ Vector(p)) for p in jb_pts]
            for q in ((jv[0], jv[1], jv[2]), (jv[1], jv[3], jv[2]), (jv[0], jv[2], jv[3])):
                try:
                    fj = bm_yacht.faces.new(q)
                    fj.material_index = 0
                    fj.smooth = True
                except ValueError:
                    pass
        else:
            m_sail = base @ Matrix.Translation((-0.14 * loa, 0.0, 2.78)) @ Matrix.Diagonal((0.38 * loa, 0.22, 0.24, 1.0))
            ret_s = bmesh.ops.create_cube(bm_yacht, size=1.0, matrix=m_sail)
            _assign_mat_verts(ret_s["verts"], 1 if navy else 0)
        for sp_f, sp_w in ((0.38, 0.36 * beam), (0.70, 0.24 * beam)):
            sp_z = 1.60 + mast_h * sp_f
            sp_x = (0.06 - 0.02 * sp_f) * loa
            _add_strut(bm_yacht, base @ Vector((sp_x, -sp_w, sp_z)), base @ Vector((sp_x, sp_w, sp_z)), radius=0.042, segments=4, mat_index=3)
        for sy_s in (-0.44 * beam, 0.44 * beam):
            _add_strut(bm_yacht, mp_top, base @ Vector((0.02 * loa, sy_s, 1.02)), radius=0.024, segments=4, mat_index=3)
            _add_strut(bm_yacht, base @ Vector((0.05 * loa, 0.0, 1.60 + mast_h * 0.65)), base @ Vector((-0.05 * loa, sy_s, 1.02)), radius=0.022, segments=4, mat_index=3)
        _add_strut(bm_yacht, mp_top, base @ Vector((0.52 * loa, 0.0, 1.44)), radius=0.028, segments=4, mat_index=3)
        _add_strut(bm_yacht, mp_top, base @ Vector((-0.46 * loa, 0.0, 0.90)), radius=0.024, segments=4, mat_index=3)

    def _add_motor_yacht(cx, cy, yaw, loa=16.5, beam=4.6, navy=False):
        rot = Matrix.Rotation(yaw, 4, 'Z')
        base = Matrix.Translation((cx, cy, GULF_WATER_Z)) @ rot
        hull_mi = 1 if navy else 0

        # Sculpted 9-station flared-bow curved-sheerline luxury cabin cruiser hull
        stations = [
            (-0.48 * loa, 0.43 * beam, -0.32, 1.14),
            (-0.34 * loa, 0.47 * beam, -0.40, 1.18),
            (-0.18 * loa, 0.50 * beam, -0.45, 1.25),
            (-0.02 * loa, 0.49 * beam, -0.44, 1.34),
            (0.14 * loa, 0.44 * beam, -0.38, 1.45),
            (0.28 * loa, 0.34 * beam, -0.28, 1.56),
            (0.40 * loa, 0.21 * beam, -0.16, 1.70),
            (0.49 * loa, 0.09 * beam, -0.04, 1.82),
            (0.56 * loa, 0.015 * beam, 0.08, 1.92),
        ]
        _add_curved_hull(base, stations, hull_mi=hull_mi, boot_mi=1, deck_mi=4, rail_mi=3)

        # Recessed aft teak swim platform + aft cockpit bench
        m_swim = base @ Matrix.Translation((-0.51 * loa, 0.0, 0.30)) @ Matrix.Diagonal((0.11 * loa, 0.80 * beam, 0.16, 1.0))
        ret_sw = bmesh.ops.create_cube(bm_yacht, size=1.0, matrix=m_swim)
        _assign_mat_verts(ret_sw["verts"], 4)

        # Flush hull-side panoramic dark glass portlights tucked cleanly inside midships sheer
        for sy_p in (-0.43 * beam, 0.43 * beam):
            m_gl = base @ Matrix.Translation((-0.06 * loa, sy_p, 0.86)) @ Matrix.Diagonal((0.26 * loa, 0.07, 0.20, 1.0))
            ret_gl = bmesh.ops.create_cube(bm_yacht, size=1.0, matrix=m_gl)
            _assign_mat_verts(ret_gl["verts"], 2)

        # Sleek swept wrap-around dark glass saloon & raked cockpit windshield (low-profile aerodynamic!)
        _add_sloped_cabin(
            bm_yacht, base,
            -0.34 * loa, 0.26 * loa, 0.37 * beam, 1.24,
            -0.32 * loa, 0.06 * loa, 0.32 * beam, 2.24,
            mat_side=2, mat_roof=0, mat_front=2,
        )
        # Overhanging white fiberglass roof brow + sleek open-air flybridge deck & tinted windscreen
        _add_sloped_cabin(
            bm_yacht, base,
            -0.35 * loa, 0.09 * loa, 0.34 * beam, 2.24,
            -0.34 * loa, 0.06 * loa, 0.31 * beam, 2.42,
            mat_side=0, mat_roof=4, mat_front=0,
        )
        _add_sloped_cabin(
            bm_yacht, base,
            -0.22 * loa, 0.04 * loa, 0.25 * beam, 2.42,
            -0.20 * loa, -0.04 * loa, 0.20 * beam, 2.90,
            mat_side=2, mat_roof=0, mat_front=2,
        )
        # Swept white fiberglass radar arch + marine radome dome + anchor mast
        arch_top = base @ Vector((-0.24 * loa, 0.0, 3.82))
        _add_tapered_strut(bm_yacht, base @ Vector((-0.16 * loa, -0.26 * beam, 2.42)), arch_top, r0=0.13, r1=0.075, segments=8, mat_index=0, smooth=True)
        _add_tapered_strut(bm_yacht, base @ Vector((-0.16 * loa, 0.26 * beam, 2.42)), arch_top, r0=0.13, r1=0.075, segments=8, mat_index=0, smooth=True)
        _add_tapered_strut(bm_yacht, arch_top, arch_top + Vector((0.0, 0.0, 0.32)), r0=0.28, r1=0.22, segments=10, mat_index=0, smooth=True)
        _add_strut(bm_yacht, arch_top + Vector((0.0, 0.0, 0.30)), arch_top + Vector((0.0, 0.0, 1.05)), radius=0.025, segments=5, mat_index=3)
        # Continuous stainless bow pulpit & side safety railings with stanchion posts
        for side_s in (-1.0, 1.0):
            r_pts = [
                base @ Vector((-0.02 * loa, side_s * 0.44 * beam, 1.88)),
                base @ Vector((0.24 * loa, side_s * 0.34 * beam, 2.04)),
                base @ Vector((0.46 * loa, side_s * 0.12 * beam, 2.26)),
                base @ Vector((0.54 * loa, side_s * 0.02 * beam, 2.38)),
            ]
            for rk in range(len(r_pts) - 1):
                _add_strut(bm_yacht, r_pts[rk], r_pts[rk + 1], radius=0.026, segments=4, mat_index=3)
            for rp in r_pts:
                _add_strut(bm_yacht, Vector((rp.x, rp.y, rp.z - 0.52)), rp, radius=0.020, segments=4, mat_index=3)
        # Foredeck sunpad cushions flush on teak foredeck
        m_pad = base @ Matrix.Translation((0.25 * loa, 0.0, 1.54)) @ Matrix.Diagonal((0.16 * loa, 0.34 * beam, 0.09, 1.0))
        ret_pad = bmesh.ops.create_cube(bm_yacht, size=1.0, matrix=m_pad)
        _assign_mat_verts(ret_pad["verts"], 0)

    # 27 moored yachts in exact pontoon slip bays (14 rigged sailboats + 13 sleek motor cruisers, incl. 5 on Pier 4!)
    yacht_slots = [
        # Pier 1 (s=33) west & east slips
        (25.0, 17.5, yaw_u, "sail", 12.8, 3.7, 16.5, False),
        (25.0, 38.5, yaw_u, "motor", 14.2, 4.1, 0.0, True),
        (25.0, 59.5, yaw_u, "sail", 14.5, 4.0, 18.2, True),
        (25.0, 80.5, yaw_u, "sail", 11.8, 3.5, 15.0, False),
        (25.0, 100.5, yaw_u, "sail", 13.4, 3.8, 17.2, True),
        (41.0, 17.5, yaw_u + math.pi, "motor", 13.8, 4.0, 0.0, False),
        (41.0, 38.5, yaw_u + math.pi, "sail", 13.2, 3.8, 17.0, False),
        (41.0, 59.5, yaw_u + math.pi, "motor", 15.0, 4.3, 0.0, True),
        (41.0, 80.5, yaw_u + math.pi, "sail", 12.5, 3.6, 15.8, True),
        # Pier 2 (s=75) west & east slips
        (67.0, 17.5, yaw_u, "sail", 14.0, 3.9, 17.8, True),
        (67.0, 38.5, yaw_u, "motor", 14.8, 4.2, 0.0, False),
        (67.0, 59.5, yaw_u, "sail", 12.2, 3.6, 15.5, False),
        (67.0, 80.5, yaw_u, "motor", 15.5, 4.4, 0.0, True),
        (67.0, 100.5, yaw_u, "sail", 13.8, 3.9, 17.4, False),
        (83.0, 17.5, yaw_u + math.pi, "sail", 13.6, 3.8, 16.8, False),
        (83.0, 38.5, yaw_u + math.pi, "sail", 11.5, 3.4, 14.8, True),
        (83.0, 59.5, yaw_u + math.pi, "motor", 14.0, 4.0, 0.0, False),
        (83.0, 80.5, yaw_u + math.pi, "sail", 13.0, 3.7, 16.2, False),
        # Pier 3 (s=113) west slips
        (105.0, 17.5, yaw_u, "motor", 14.4, 4.1, 0.0, True),
        (105.0, 38.5, yaw_u, "sail", 12.6, 3.6, 16.0, False),
        (105.0, 59.5, yaw_u, "sail", 14.2, 3.9, 17.6, True),
        (105.0, 80.5, yaw_u, "motor", 13.5, 3.9, 0.0, False),
        # Pier 4 (South Quay Guest Cruisers moored cleanly in foreground slips pointing North into basin, r2km_05!)
        (65.0, 226.0, yaw_v + math.pi, "motor", 18.2, 4.9, 0.0, False),
        (83.5, 226.0, yaw_v + math.pi, "motor", 20.5, 5.3, 0.0, True),
        (102.0, 226.0, yaw_v + math.pi, "sail", 15.6, 4.2, 19.5, False),
        (120.5, 226.0, yaw_v + math.pi, "motor", 19.0, 5.0, 0.0, False),
        (139.0, 226.0, yaw_v + math.pi, "motor", 17.2, 4.7, 0.0, True),
    ]

    placed_yachts = 0
    for s, d, y_ang, kind, loa, beam, mh, navy in yacht_slots:
        yx, yy = _sd_to_xy(s, d)
        if not _point_in_poly(yx, yy, basin_poly):
            continue
        if kind == "sail":
            _add_sailing_yacht(yx, yy, y_ang, loa=loa, beam=beam, mast_h=mh, navy=navy, under_sail=False)
        else:
            _add_motor_yacht(yx, yy, y_ang, loa=loa, beam=beam, navy=navy)
        placed_yachts += 1

    # 4 Active Coastal Regatta Sailboats under crisp billowing white sails in basin & harbor approach (ref_v_05/06!)
    for rx, ry, ryaw, rloa, rbeam, rmh, rnavy in (
        (-748.0, -328.0, 0.42, 13.8, 3.8, 17.5, False),
        (-685.0, -305.0, 0.25, 11.4, 3.3, 14.8, True),
        (-642.0, -295.0, -0.35, 10.6, 3.1, 13.6, False),
        (-568.0, -280.0, 0.60, 12.2, 3.5, 15.8, False),
    ):
        _add_sailing_yacht(rx, ry, ryaw, loa=rloa, beam=rbeam, mast_h=rmh, navy=rnavy, under_sail=True)
        placed_yachts += 1

    obj_yachts = _finalize_bmesh_obj(
        bm_yacht, "Mesh_Lakhta_NW_Harbor_Yachts", "Lakhta_NW_Harbor_Yachts",
        col, [mat_hull_w, mat_hull_navy, mat_glass, mat_mast, mat_timber], stage=5,
    )
    if obj_yachts:
        obj_yachts["yacht_count"] = placed_yachts
    return obj_pon, obj_yachts


# ==============================================================================
# MASTER ENTRY POINT
# ==============================================================================

def build_kz2_and_harbor(parent_col, mats, osm_data=None, wf_data=None, z_sampler=None) -> dict:
    """
    Master entry point for KZ-2 Office Complex, Courtyard/Parking, Viaduct Overpass
    with Teardrop Turnaround, and NW C-Shaped Armored Breakwater Yacht Harbor.
    """
    col = _get_or_create_col("Lakhta_KZ2_And_Harbor", parent_col)
    mats = mats or {}

    harbor_pts = DEFAULT_HARBOR_COAST_PTS
    if osm_data:
        for wc in osm_data.get("water_coast", []):
            if wc.get("osm_id") == "way/224342665" and len(wc.get("pts_xy", [])) >= 40:
                harbor_pts = [tuple(p) for p in wc["pts_xy"]]
                break

    obj_kz2_cw, obj_kz2_sky = _build_kz2_complex(col, mats)
    obj_plaza, obj_cars = _build_kz2_plaza_and_parking(col, mats)
    obj_tech_yard = _build_kz2_utility_yard(col, mats)
    obj_viaduct = _build_viaduct_overpass(col, mats)
    obj_mole, obj_chapel_beacons = _build_harbor_mole_and_quays(col, mats, harbor_pts)
    obj_pontoons, obj_yachts = _build_pontoons_and_yachts(col, mats, harbor_pts)

    return {
        "collection": col,
        "kz2_curtain_wall": obj_kz2_cw,
        "kz2_diagrid_skylights": obj_kz2_sky,
        "kz2_courtyard_plaza": obj_plaza,
        "kz2_parked_cars": obj_cars,
        "kz2_tech_yard_substations": obj_tech_yard,
        "kz2_viaduct_overpass": obj_viaduct,
        "nw_breakwater_mole": obj_mole,
        "nw_harbor_chapel_beacons": obj_chapel_beacons,
        "nw_harbor_pontoons": obj_pontoons,
        "nw_harbor_yachts": obj_yachts,
    }
