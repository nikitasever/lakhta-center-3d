"""
Lakhta Center - Peninsula Granite Paving, Waterfront Steps, Cape Roads,
Three Bobylka Bridges, Primorskoye Shosse, Acoustic Barriers & Sestroretsk Railway
===================================================================================
Creates fast, batched Blender 5.3+ BMesh objects using exact North-Up (+X=East,
+Y=North, Tower=(0,0)) surveyed OSM & satellite coordinates:

1. Peninsula 3D Granite Paving, Geometric Banding, Lawns & Waterfront Steps (Stage 3+):
   - Covers HERO_PENINSULA_POLY (X >= -248.0m, Z=+0.055m above #180 Z=-0.04m sub-base)
     with exact cutouts for Foundation Pit/Tower, MFB ground footprint, East Pavilion,
     and Amphitheater bowl.
   - Contrasting dark granite concentric/radial promenade banding & perimeter runners.
   - Manicured geometric green lawn triangles with raised chamfered granite curbs.
   - Tiered Southern & Western/Eastern Cape waterfront steps descending to water with
     warm linear cove LED strips (`waterfront_step_cove_led`).
   - Surveyed OSM bike lane, timber/granite benches, and warm promenade light poles.

2. SE Circular Roundabout, Southern Cape Hairpin Loop & Three Bobylka Bridges:
   - Landscaped SE Circular Roundabout (`way/1538992546`) + `Триумфальный столб`.
   - Southern Cape Hairpin Loop (`Воздушная ул.`) + `Высотная ул.` E-W spine.
   - `1-й Лахтинский мост`, `Прозрачный мост`, and `Кристальный мост` across Bobylka.

3. Primorskoye Shosse, Teal Acoustic Barriers, Sestroretsk Railway & TPK Utilities:
   - Multi-lane curved Primorskoye Shosse + `Приморский путепровод` + lane markings,
     teal-green translucent acoustic barriers (`highway_acoustic_screen`), curved
     black cobra streetlamps (`street_lamp_warm`), and low-poly traffic cars.
   - Sestroretsk Railway embankment (`railway_ballast`), sleepers, twin rails,
     catenary portals, `Новая Лахта` transfer platform & canopy, beige-brick `ТПК`
     70MW plant with 4 smokestacks, `Невская губа` substation, and pipe bridge.
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler, geometry


# ==============================================================================
# Surveyed Geodetic Coordinates (North-Up: +X = East, +Y = North, Tower = 0,0)
# ==============================================================================

# Real East shore bulge per OSM way/329835750 wraps through (251.4, 154.9) -> (153.7, 211.9)
PENINSULA_PLAZA_OUTER_CCW = [
    (-248.0, -130.3),
    (-195.0, -130.0),
    (-25.0, -131.5),
    (60.5, -131.5),
    (114.0, -149.0),
    (176.9, -167.8),
    (207.9, -140.2),
    (206.3, -125.0),
    (215.4, 67.0),
    (235.5, 129.4),
    (246.1, 143.3),
    (251.4, 154.9),
    (226.0, 182.0),
    (195.0, 195.0),
    (153.7, 211.9),
    (128.0, 186.0),
    (52.7, 172.2),
    (-35.0, 192.0),
    (-230.0, 208.0),
    (-248.0, 208.8),
]

WATERFRONT_STEP_POLY = [
    (-248.0, -130.3),
    (-195.0, -130.0),
    (-25.0, -131.5),
    (60.5, -131.5),
    (114.0, -149.0),
    (176.9, -167.8),
    (207.9, -140.2),
    (206.3, -125.0),
    (213.2, 20.0),
]

BRIDGE_1_LAKHTINSKY_POLY = [
    (21.875, 271.835), (28.032, 273.206), (52.136, 278.531), (53.766, 271.178),
    (56.652, 258.143), (59.778, 244.060), (60.219, 242.088), (52.342, 240.339),
    (45.968, 238.935), (39.593, 237.520), (29.958, 235.393), (29.489, 237.509),
    (26.469, 251.113), (23.583, 264.148),
]

BRIDGE_PROZRACHNY_POLY = [
    (216.269, 205.423), (221.159, 200.599), (227.411, 194.437), (229.744, 192.142),
    (251.531, 210.303), (263.209, 218.670), (277.131, 226.814), (294.425, 234.067),
    (304.830, 237.275), (317.557, 240.272), (331.781, 242.289), (346.082, 242.434),
    (355.739, 242.066), (367.942, 240.941), (383.215, 238.701), (408.145, 233.097),
    (408.619, 235.905), (409.981, 243.882), (411.064, 250.210), (387.703, 256.483),
    (370.638, 259.547), (356.337, 261.496), (341.064, 261.942), (324.144, 260.371),
    (310.524, 258.733), (294.129, 254.388), (280.503, 249.308), (263.209, 240.863),
    (249.884, 231.382), (240.149, 224.496),
]

BRIDGE_KRISTALNY_POLY = [
    (427.906, 340.187), (364.124, 318.439), (331.407, 301.627), (301.386, 281.896),
    (215.387, 206.281), (211.663, 209.957), (206.762, 214.781), (296.373, 293.104),
    (324.892, 311.342), (357.983, 327.775), (398.560, 343.028), (424.914, 350.347),
    (534.961, 374.858), (585.569, 387.269), (652.940, 407.747), (722.868, 433.751),
    (840.250, 477.246), (841.673, 473.424), (843.097, 469.614), (726.759, 422.242),
    (661.481, 397.129), (639.169, 389.353), (589.610, 373.666), (538.405, 362.302),
]

PROZRACHNY_CENTERLINE = [
    (221.159, 200.599), (251.922, 225.789), (265.481, 234.546), (282.500, 242.500),
    (306.000, 249.500), (334.000, 252.500), (365.000, 250.800), (394.145, 248.116),
    (409.981, 243.882),
]

KRISTALNY_CENTERLINE = [
    (211.663, 209.957), (296.535, 285.862), (327.400, 306.400), (361.000, 323.000),
    (402.000, 338.000), (447.100, 350.000), (536.700, 368.500), (587.600, 380.400),
    (635.100, 394.300), (724.800, 428.000), (786.348, 450.485), (841.673, 473.424),
]

RAIL_ALIGNMENT = [
    (-1628.0, 919.2), (-1398.0, 830.0), (-1009.0, 683.4), (-640.0, 458.0),
    (-321.8, 308.5), (-185.0, 293.5), (-59.3, 282.0), (23.466, 284.180),
    (43.489, 286.575), (230.0, 316.0), (560.0, 412.0), (960.0, 558.0), (1474.1, 741.9),
]

NOISE_BARRIERS_FALLBACK = [
    [(-512.579, 357.678), (-526.278, 364.541), (-568.0, 392.0), (-618.691, 430.653), (-685.699, 495.774)],
    [(15.400, 274.621), (-20.086, 268.003), (-131.0, 266.0), (-265.0, 279.0), (-486.511, 345.668), (-512.579, 357.678)],
    [(-441.697, 400.940), (-375.448, 384.128), (-285.0, 364.0), (-190.834, 347.729), (-160.891, 344.298)],
]

CYCLEWAY_MAIN = [
    (-248.0, -126.10), (-145.0, -126.20), (-45.0, -126.35), (0.0, -126.35),
    (45.0, -126.35), (84.0, -126.60), (112.0, -135.50), (134.0, -147.50),
    (156.0, -150.50), (176.0, -142.00), (194.0, -118.00), (203.0, -72.00),
    (205.5, -24.00), (206.0, +16.00), (202.0, +48.00), (186.0, +74.00),
    (178.0, +96.00), (192.0, +128.00), (209.743, 167.075), (212.104, 172.924),
]

PIPE_BRIDGE_WAY = [
    (-526.0, 161.5), (-480.0, 225.0), (-390.0, 290.0), (-240.0, 348.0),
    (-145.8, 375.5), (-38.3, 350.4), (67.6, 363.6),
]
PIPE_BRIDGE_NORTH_SPUR = [
    (-145.8, 375.5), (-190.0, 525.0), (-237.6, 696.9),
]

# Verified walkable world (x, y, z) pedestrian spots on "Новая Лахта" platform,
# South Forecourt Commuter Plaza (bus shelter, bike rack, underpass entrance),
# and "Лахта" railway station platforms & forecourt for @city_life_h.
# Updated in-place with runtime terrain z_sampler elevations when built.
LAKHTA_STATION_SPOTS = [
    # "Новая Лахта" main boarding platform (clear of V-columns, benches & yellow tactile edge)
    (-276.0, 299.1, 2.15),
    (-252.0, 297.0, 2.15),
    (-228.0, 294.8, 2.15),
    (-204.0, 292.7, 2.15),
    (-180.0, 290.5, 2.15),
    (-156.0, 288.4, 2.15),
    (-132.0, 286.2, 2.15),
    (-108.0, 284.1, 2.15),
    # "Новая Лахта" landscaped South Forecourt Commuter Plaza (bus stop, crosswalk, bike rack, underpass)
    (-48.0, 169.8, 0.22),
    (-53.5, 169.5, 0.22),
    (-44.0, 178.0, 0.22),
    (-40.5, 198.0, 0.22),
    (-44.0, 222.5, 0.22),
    (-66.5, 221.0, 0.22),
    (-86.0, 221.0, 0.22),
    (-102.0, 221.5, 0.22),
    # "Лахта" railway station south/north platforms & approach plaza
    (74.0, 286.5, 2.20),
    (96.0, 289.9, 2.20),
    (126.0, 294.7, 2.20),
    (146.0, 297.8, 2.20),
    (104.5, 276.8, 2.00),
    (117.5, 278.9, 2.00),
]


# ==============================================================================
# Core Geometry & Material Utilities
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
    alpha=1.0,
    emission_color=None,
    emission_strength=0.0,
):
    if mats:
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
    if alpha < 1.0 and "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
    if emission_color is not None and emission_strength > 0.0:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = emission_color
        elif "Emission" in bsdf.inputs:
            bsdf.inputs["Emission"].default_value = emission_color
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _point_in_poly(x, y, poly):
    n = len(poly)
    if n < 3:
        return False
    inside = False
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        denom = yj - yi
        if abs(denom) < 1e-12:
            denom = 1e-12
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / denom + xi):
            inside = not inside
        j = i
    return inside


def _signed_dist_poly(x, y, poly):
    n = len(poly)
    inside = False
    min_d2 = float("inf")
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        denom_y = (yj - yi) if abs(yj - yi) > 1e-12 else 1e-12
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / denom_y + xi):
            inside = not inside
        vx, vy = xj - xi, yj - yi
        wx, wy = x - xi, y - yi
        d_sq = vx * vx + vy * vy
        t = max(0.0, min(1.0, (wx * vx + wy * vy) / d_sq)) if d_sq > 1e-12 else 0.0
        dx, dy = wx - t * vx, wy - t * vy
        dist2 = dx * dx + dy * dy
        if dist2 < min_d2:
            min_d2 = dist2
        j = i
    d = math.sqrt(min_d2)
    return -d if inside else d


def _terrain_z_at(x, y, z_sampler):
    if _point_in_poly(x, y, PENINSULA_PLAZA_OUTER_CCW) or (-540.0 <= x <= -248.0 and -130.0 <= y <= 145.0):
        return 0.0
    if z_sampler is None:
        return 0.16
    try:
        z_val = z_sampler(x, y, exclude_peninsula=True)
    except TypeError:
        z_val = z_sampler(x, y)
    return max(0.10, float(z_val))


def _ensure_ccw(pts):
    area2 = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        area2 += x0 * y1 - x1 * y0
    return list(pts) if area2 >= 0.0 else list(reversed(pts))


def _simplify_polyline(pts, min_step=1.6):
    if len(pts) <= 2:
        return list(pts)
    out = [pts[0]]
    for pt in pts[1:-1]:
        if math.hypot(pt[0] - out[-1][0], pt[1] - out[-1][1]) >= min_step:
            out.append(pt)
    if math.hypot(pts[-1][0] - out[-1][0], pts[-1][1] - out[-1][1]) > 0.25 or len(out) == 1:
        out.append(pts[-1])
    return out


def _resample_polyline(pts, step=12.0):
    if len(pts) < 2:
        return list(pts)
    out = [pts[0]]
    for i in range(len(pts) - 1):
        ax, ay = pts[i]
        bx, by = pts[i + 1]
        seg_l = math.hypot(bx - ax, by - ay)
        if seg_l < 1e-4:
            continue
        n_sub = max(1, int(math.ceil(seg_l / step)))
        for k in range(1, n_sub + 1):
            t = k / n_sub
            out.append((ax + t * (bx - ax), ay + t * (by - ay)))
    return out


def _catmull_rom_polyline(pts, step=2.5, closed=False):
    """Smooths a polyline using centripetal Catmull-Rom splines (alpha=0.5, cusp-free)."""
    if len(pts) < 2:
        return list(pts)
    raw = [(float(p[0]), float(p[1])) for p in pts]
    if closed and math.hypot(raw[0][0] - raw[-1][0], raw[0][1] - raw[-1][1]) < 0.2:
        raw = raw[:-1]
    n = len(raw)
    if n < 2:
        return raw

    def _pt(idx):
        if closed:
            return raw[idx % n]
        if idx < 0:
            return (2.0 * raw[0][0] - raw[1][0], 2.0 * raw[0][1] - raw[1][1])
        if idx >= n:
            return (2.0 * raw[-1][0] - raw[-2][0], 2.0 * raw[-1][1] - raw[-2][1])
        return raw[idx]

    def _tj(ti, pa, pb):
        d = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
        return ti + max(1e-3, d ** 0.5)

    out = [raw[0]]
    n_seg = n if closed else (n - 1)
    for i in range(n_seg):
        p0, p1, p2, p3 = _pt(i - 1), _pt(i), _pt(i + 1), _pt(i + 2)
        seg_l = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
        n_sub = max(1, int(math.ceil(seg_l / max(0.5, step))))
        t0 = 0.0
        t1 = _tj(t0, p0, p1)
        t2 = _tj(t1, p1, p2)
        t3 = _tj(t2, p2, p3)
        for k in range(1, n_sub + 1):
            t = t1 + (t2 - t1) * (k / n_sub)
            d10 = max(1e-6, t1 - t0)
            d21 = max(1e-6, t2 - t1)
            d32 = max(1e-6, t3 - t2)
            d20 = max(1e-6, t2 - t0)
            d31 = max(1e-6, t3 - t1)
            a1 = ((t1 - t) / d10 * p0[0] + (t - t0) / d10 * p1[0], (t1 - t) / d10 * p0[1] + (t - t0) / d10 * p1[1])
            a2 = ((t2 - t) / d21 * p1[0] + (t - t1) / d21 * p2[0], (t2 - t) / d21 * p1[1] + (t - t1) / d21 * p2[1])
            a3 = ((t3 - t) / d32 * p2[0] + (t - t2) / d32 * p3[0], (t3 - t) / d32 * p2[1] + (t - t2) / d32 * p3[1])
            b1 = ((t2 - t) / d20 * a1[0] + (t - t0) / d20 * a2[0], (t2 - t) / d20 * a1[1] + (t - t0) / d20 * a2[1])
            b2 = ((t3 - t) / d31 * a2[0] + (t - t1) / d31 * a3[0], (t3 - t) / d31 * a2[1] + (t - t1) / d31 * a3[1])
            cx = (t2 - t) / d21 * b1[0] + (t - t1) / d21 * b2[0]
            cy = (t2 - t) / d21 * b1[1] + (t - t1) / d21 * b2[1]
            out.append((cx, cy))
    return out


def _clean_closed_ring(pts, min_edge=0.4):
    raw = list(pts)
    if len(raw) >= 2 and math.hypot(raw[0][0] - raw[-1][0], raw[0][1] - raw[-1][1]) < 0.2:
        raw = raw[:-1]
    out = []
    for p in raw:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) >= min_edge:
            out.append((float(p[0]), float(p[1])))
    if len(out) >= 2 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < min_edge:
        out.pop()
    return out


def _finalize_bmesh_obj(bm, mesh_name, obj_name, parent_col, materials, stage=3, uv_scale=0.12):
    if not bm.verts or not bm.faces:
        bm.free()
        return None
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv_layer = bm.loops.layers.uv.verify()
    for fc in bm.faces:
        for lp in fc.loops:
            lp[uv_layer].uv = (lp.vert.co.x * uv_scale, lp.vert.co.y * uv_scale)
    mesh = bpy.data.meshes.new(mesh_name)
    bm.to_mesh(mesh)
    bm.free()
    for mat in materials:
        if mat is not None:
            mesh.materials.append(mat)
    obj = bpy.data.objects.new(obj_name, mesh)
    parent_col.objects.link(obj)
    obj["stage"] = stage
    return obj


def _add_box_prim(bm, center, size_xyz, yaw=0.0, mat_index=0):
    """O(1) direct BMesh box emitter (avoids O(N^2) bmesh.ops.create_cube scans)."""
    cx, cy, cz = center
    hx, hy, hz = size_xyz[0] * 0.5, size_xyz[1] * 0.5, size_xyz[2] * 0.5
    if abs(yaw) > 1e-6:
        ca, sa = math.cos(yaw), math.sin(yaw)
        vs = [
            bm.verts.new((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, cz + lz))
            for lx, ly, lz in (
                (-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
                (-hx, -hy,  hz), (hx, -hy,  hz), (hx, hy,  hz), (-hx, hy,  hz),
            )
        ]
    else:
        vs = [
            bm.verts.new((cx + lx, cy + ly, cz + lz))
            for lx, ly, lz in (
                (-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
                (-hx, -hy,  hz), (hx, -hy,  hz), (hx, hy,  hz), (-hx, hy,  hz),
            )
        ]
    for q in (
        (vs[0], vs[3], vs[2], vs[1]),
        (vs[4], vs[5], vs[6], vs[7]),
        (vs[0], vs[1], vs[5], vs[4]),
        (vs[1], vs[2], vs[6], vs[5]),
        (vs[2], vs[3], vs[7], vs[6]),
        (vs[3], vs[0], vs[4], vs[7]),
    ):
        try:
            bm.faces.new(q).material_index = mat_index
        except ValueError:
            pass


def _add_strut(bm, p0, p1, radius=0.12, segments=6, mat_index=0, r_top=None):
    """O(1) direct BMesh cylinder/frustum emitter (avoids O(N^2) bmesh.ops.create_cone scans)."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    dv = v1 - v0
    ln = dv.length
    if ln < 1e-4:
        return
    ax = dv / ln
    ref = Vector((0.0, 0.0, 1.0)) if abs(ax.z) < 0.92 else Vector((1.0, 0.0, 0.0))
    ua = ax.cross(ref).normalized()
    va = ax.cross(ua).normalized()
    r1 = float(radius)
    r2 = r1 if r_top is None else float(r_top)
    segs = max(3, int(segments))
    step = (2.0 * math.pi) / segs
    ring0, ring1 = [], []
    for i in range(segs):
        a = i * step
        ca, sa = math.cos(a), math.sin(a)
        dx = ua.x * ca + va.x * sa
        dy = ua.y * ca + va.y * sa
        dz = ua.z * ca + va.z * sa
        ring0.append(bm.verts.new((v0.x + dx * r1, v0.y + dy * r1, v0.z + dz * r1)))
        ring1.append(bm.verts.new((v1.x + dx * r2, v1.y + dy * r2, v1.z + dz * r2)))
    for i in range(segs):
        inxt = (i + 1) % segs
        try:
            bm.faces.new((ring0[i], ring0[inxt], ring1[inxt], ring1[i])).material_index = mat_index
        except ValueError:
            pass
    if r1 > 1e-6:
        try:
            bm.faces.new(tuple(reversed(ring0))).material_index = mat_index
        except ValueError:
            pass
    if r2 > 1e-6:
        try:
            bm.faces.new(tuple(ring1)).material_index = mat_index
        except ValueError:
            pass


def _add_polygon_slab(bm, outer_ccw, z_top, z_bot, holes_cw=None, mat_top=0, mat_side=0, cap_bot=False):
    loops = [[Vector((p[0], p[1])) for p in outer_ccw]]
    all_pts = list(outer_ccw)
    if holes_cw:
        for h in holes_cw:
            loops.append([Vector((p[0], p[1])) for p in h])
            all_pts.extend(h)

    tris = geometry.tessellate_polygon(loops)
    top_verts = [bm.verts.new((p[0], p[1], z_top)) for p in all_pts]
    for i0, i1, i2 in tris:
        v0, v1, v2 = top_verts[i0], top_verts[i1], top_verts[i2]
        if v0 == v1 or v1 == v2 or v0 == v2:
            continue
        nz = (v1.co - v0.co).cross(v2.co - v0.co).z
        try:
            fc = bm.faces.new((v0, v1, v2) if nz >= 0.0 else (v0, v2, v1))
            fc.material_index = mat_top
        except ValueError:
            pass

    if cap_bot:
        bot_verts = [bm.verts.new((p[0], p[1], z_bot)) for p in all_pts]
        for i0, i1, i2 in tris:
            v0, v1, v2 = bot_verts[i0], bot_verts[i1], bot_verts[i2]
            if v0 == v1 or v1 == v2 or v0 == v2:
                continue
            nz = (v1.co - v0.co).cross(v2.co - v0.co).z
            try:
                fc = bm.faces.new((v0, v2, v1) if nz >= 0.0 else (v0, v1, v2))
                fc.material_index = mat_side
            except ValueError:
                pass

    # Side walls around outer loop & hole loops
    offset = 0
    for lp_idx, lp_vecs in enumerate(loops):
        n_lp = len(lp_vecs)
        top_ring = top_verts[offset:offset + n_lp]
        bot_ring = [bm.verts.new((p.x, p.y, z_bot)) for p in lp_vecs]
        for k in range(n_lp):
            kn = (k + 1) % n_lp
            try:
                fc = bm.faces.new((bot_ring[k], bot_ring[kn], top_ring[kn], top_ring[k]))
                fc.material_index = mat_side
            except ValueError:
                pass
        offset += n_lp


def _add_extruded_strip(bm, pts, half_w, z_top_fn, z_bot_fn=None, mat_top=0, mat_side=0, cap_ends=True):
    if len(pts) < 2:
        return 0
    n_pts = len(pts)
    l_top, r_top, l_bot, r_bot = [], [], [], []
    for i, (px, py) in enumerate(pts):
        p_prev = pts[i - 1] if i > 0 else pts[0]
        p_next = pts[i + 1] if i + 1 < n_pts else pts[-1]
        dx, dy = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
        ln = math.hypot(dx, dy)
        if ln < 1e-6:
            nx, ny = 0.0, 1.0
        else:
            nx, ny = -dy / ln, dx / ln
        zt = z_top_fn(px, py, i)
        zb = z_bot_fn(px, py, i) if z_bot_fn is not None else None
        lx, ly = px + nx * half_w, py + ny * half_w
        rx, ry = px - nx * half_w, py - ny * half_w
        l_top.append(bm.verts.new((lx, ly, zt)))
        r_top.append(bm.verts.new((rx, ry, zt)))
        if zb is not None:
            l_bot.append(bm.verts.new((lx, ly, zb)))
            r_bot.append(bm.verts.new((rx, ry, zb)))

    added = 0
    for i in range(n_pts - 1):
        try:
            ft = bm.faces.new((r_top[i], r_top[i + 1], l_top[i + 1], l_top[i]))
            ft.material_index = mat_top
            added += 1
        except ValueError:
            pass
        if z_bot_fn is not None:
            try:
                fl = bm.faces.new((l_bot[i], l_bot[i + 1], l_top[i + 1], l_top[i]))
                fl.material_index = mat_side
                fr = bm.faces.new((r_top[i], r_top[i + 1], r_bot[i + 1], r_bot[i]))
                fr.material_index = mat_side
                fb = bm.faces.new((l_bot[i], r_bot[i], r_bot[i + 1], l_bot[i + 1]))
                fb.material_index = mat_side
            except ValueError:
                pass

    if cap_ends and z_bot_fn is not None:
        try:
            f0 = bm.faces.new((l_bot[0], l_top[0], r_top[0], r_bot[0]))
            f0.material_index = mat_side
            f1 = bm.faces.new((r_bot[-1], r_top[-1], l_top[-1], l_bot[-1]))
            f1.material_index = mat_side
        except ValueError:
            pass
    return added


def _add_dashed_line(bm, pts, width=0.14, z_fn=None, dash_len=3.2, gap_len=4.2, mat_index=0):
    if len(pts) < 2:
        return
    half_w = width * 0.5
    accum = 0.0
    for i in range(len(pts) - 1):
        ax, ay = pts[i]
        bx, by = pts[i + 1]
        dx, dy = bx - ax, by - ay
        seg_l = math.hypot(dx, dy)
        if seg_l < 0.2:
            continue
        ux, uy = dx / seg_l, dy / seg_l
        nx, ny = -uy * half_w, ux * half_w
        pos = 0.0
        period = dash_len + gap_len
        while pos < seg_l - 1e-4:
            mod = (accum + pos) % period
            if mod < dash_len - 1e-4:
                d_end = min(seg_l, pos + (dash_len - mod))
                if d_end - pos > 0.35:
                    p0x, p0y = ax + ux * pos, ay + uy * pos
                    p1x, p1y = ax + ux * d_end, ay + uy * d_end
                    z0 = z_fn(p0x, p0y) if z_fn else 0.082
                    z1 = z_fn(p1x, p1y) if z_fn else 0.082
                    v0 = bm.verts.new((p0x - nx, p0y - ny, z0))
                    v1 = bm.verts.new((p1x - nx, p1y - ny, z1))
                    v2 = bm.verts.new((p1x + nx, p1y + ny, z1))
                    v3 = bm.verts.new((p0x + nx, p0y + ny, z0))
                    try:
                        fc = bm.faces.new((v0, v1, v2, v3))
                        fc.material_index = mat_index
                    except ValueError:
                        pass
                pos = max(pos + 0.05, d_end)
            else:
                pos += max(0.05, period - mod)
        accum += seg_l


def _add_detailed_vehicle(
    bm,
    cx,
    cy,
    cz,
    yaw,
    kind="sedan",
    body_mat=0,
    glass_mat=7,
    wheel_mat=4,
    head_mat=5,
    tail_mat=6,
    rim_mat=None,
    trim_mat=None,
    plate_mat=None,
    is_taxi=False,
    taxi_mat=None,
):
    """Builds a sleek sculpted multi-station aerodynamic 3D vehicle (ZERO LEGO boxes!):
    sloped hood, raked windshield & rear glass, contoured roof, side wing mirrors,
    recessed grille, bright LED DRL headlights, ruby-crimson LED tailbar, license plates,
    and 4 rubber tires with recessed bright alloy rims."""
    ux, uy = math.cos(yaw), math.sin(yaw)
    nx, ny = -uy, ux
    m_rim = wheel_mat if rim_mat is None else rim_mat
    m_trim = wheel_mat if trim_mat is None else trim_mat
    m_plate = head_mat if plate_mat is None else plate_mat
    m_taxi = head_mat if taxi_mat is None else taxi_mat

    def _pt(lx, ly, lz):
        return (cx + ux * lx + nx * ly, cy + uy * lx + ny * ly, cz + lz)

    def _loft_stations(stations, mat_idx, cap_front=True, cap_rear=True):
        """Lofts closed 8-vertex symmetric cross-section stations `(x, [(y, z), ...])`."""
        rings = []
        for sx, half_prof in stations:
            # Mirror right (+y) -> top -> left (-y) -> bottom
            pts = list(half_prof) + [(-py, pz) for (py, pz) in reversed(half_prof)]
            rings.append([bm.verts.new(_pt(sx, py, pz)) for (py, pz) in pts])
        n_v = len(rings[0])
        for si in range(len(rings) - 1):
            r0, r1 = rings[si], rings[si + 1]
            for k in range(n_v):
                kn = (k + 1) % n_v
                try:
                    f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
                    f.material_index = mat_idx
                    f.smooth = True
                except ValueError:
                    pass
        if cap_rear:
            try:
                f_r = bm.faces.new(tuple(reversed(rings[0])))
                f_r.material_index = mat_idx
            except ValueError:
                pass
        if cap_front:
            try:
                f_f = bm.faces.new(tuple(rings[-1]))
                f_f.material_index = mat_idx
            except ValueError:
                pass

    if kind == "bus":
        L, W, H_body = 10.6, 2.46, 2.35
        wheel_xs = (-3.2, 3.2)
        wheel_r = 0.44
        _add_box_prim(bm, (cx, cy, cz + wheel_r + H_body * 0.46), (L, W, H_body * 0.92), yaw=yaw, mat_index=body_mat)
        _add_box_prim(bm, (cx + ux * 0.15, cy + uy * 0.15, cz + wheel_r + H_body * 0.62), (L * 0.92, W + 0.04, H_body * 0.42), yaw=yaw, mat_index=glass_mat)
        _add_box_prim(bm, (cx, cy, cz + wheel_r + H_body * 0.96), (L * 0.72, W * 0.72, 0.24), yaw=yaw, mat_index=body_mat)
    else:
        is_suv = (kind == "suv")
        L = 4.68 if is_suv else 4.58
        W = 1.90 if is_suv else 1.82
        hw = W * 0.5
        wheel_xs = (-1.40, 1.40) if is_suv else (-1.36, 1.36)
        wheel_r = 0.36 if is_suv else 0.32

        if is_suv:
            # Sleek modern crossover/SUV multi-station sculpted profile (rear -X -> front +X)
            body_stations = [
                (-2.34, [(0.68, 0.32), (0.86, 0.50), (0.84, 0.92), (0.72, 1.04)]),
                (-2.14, [(0.80, 0.24), (0.94, 0.48), (0.92, 0.98), (0.82, 1.08)]),
                (-1.75, [(0.86, 0.22), (0.95, 0.50), (0.93, 1.02), (0.84, 1.10)]),
                (+0.85, [(0.86, 0.22), (0.95, 0.50), (0.93, 1.02), (0.84, 1.10)]),
                (+1.55, [(0.84, 0.23), (0.93, 0.48), (0.90, 0.96), (0.78, 1.04)]),
                (+2.14, [(0.76, 0.25), (0.88, 0.48), (0.82, 0.84), (0.68, 0.90)]),
                (+2.34, [(0.62, 0.30), (0.78, 0.48), (0.72, 0.76), (0.56, 0.80)]),
            ]
            # Raked greenhouse/cabin shell (slightly inset inside beltline -> crisp window shoulders!)
            cab_stations = [
                (-1.96, [(0.80, 1.04), (0.74, 1.32), (0.62, 1.56)]),
                (-1.55, [(0.83, 1.06), (0.76, 1.36), (0.64, 1.62)]),
                (-0.15, [(0.84, 1.06), (0.77, 1.38), (0.65, 1.65)]),
                (+0.55, [(0.82, 1.05), (0.75, 1.35), (0.63, 1.60)]),
                (+1.18, [(0.80, 1.02), (0.72, 1.16), (0.62, 1.24)]),
            ]
            # Sculpted roof cap sitting cleanly atop greenhouse
            roof_stations = [
                (-1.62, [(0.64, 1.56), (0.54, 1.63)]),
                (-0.15, [(0.67, 1.64), (0.56, 1.68)]),
                (+0.56, [(0.65, 1.59), (0.54, 1.63)]),
            ]
            z_roof_top = 1.68
            mir_x, mir_z = 0.74, 1.08
            hl_z, tl_z = 0.72, 0.86
        else:
            # Sleek executive sedan multi-station aerodynamic profile (rear -X -> front +X)
            body_stations = [
                (-2.29, [(0.64, 0.28), (0.82, 0.44), (0.80, 0.84), (0.68, 0.94)]),
                (-2.06, [(0.76, 0.20), (0.90, 0.44), (0.88, 0.90), (0.78, 0.97)]),
                (-1.55, [(0.82, 0.19), (0.91, 0.45), (0.89, 0.92), (0.80, 0.98)]),
                (+0.88, [(0.82, 0.19), (0.91, 0.45), (0.89, 0.91), (0.80, 0.96)]),
                (+1.58, [(0.80, 0.20), (0.89, 0.44), (0.85, 0.84), (0.74, 0.90)]),
                (+2.08, [(0.72, 0.22), (0.84, 0.42), (0.78, 0.72), (0.64, 0.78)]),
                (+2.29, [(0.58, 0.26), (0.74, 0.40), (0.68, 0.64), (0.52, 0.68)]),
            ]
            cab_stations = [
                (-1.58, [(0.76, 0.94), (0.69, 1.14), (0.58, 1.24)]),
                (-1.05, [(0.79, 0.95), (0.72, 1.22), (0.60, 1.41)]),
                (-0.10, [(0.80, 0.95), (0.73, 1.24), (0.61, 1.44)]),
                (+0.48, [(0.78, 0.94), (0.71, 1.20), (0.59, 1.39)]),
                (+1.14, [(0.76, 0.91), (0.68, 1.04), (0.58, 1.10)]),
            ]
            roof_stations = [
                (-1.08, [(0.61, 1.40), (0.50, 1.44)]),
                (-0.10, [(0.63, 1.44), (0.52, 1.47)]),
                (+0.50, [(0.60, 1.38), (0.50, 1.42)]),
            ]
            z_roof_top = 1.47
            mir_x, mir_z = 0.72, 0.96
            hl_z, tl_z = 0.62, 0.78

        _loft_stations(body_stations, body_mat, cap_front=True, cap_rear=True)
        _loft_stations(cab_stations, glass_mat, cap_front=True, cap_rear=True)
        _loft_stations(roof_stations, body_mat, cap_front=True, cap_rear=True)

        # Recessed dark front honeycomb grille + chrome horizontal accent bar + lower air dam
        _add_box_prim(bm, _pt(L * 0.5 - 0.03, 0.0, hl_z - 0.08), (0.08, W * 0.46, 0.22), yaw=yaw, mat_index=m_trim)
        _add_box_prim(bm, _pt(L * 0.5 + 0.005, 0.0, hl_z - 0.06), (0.03, W * 0.40, 0.035), yaw=yaw, mat_index=m_rim)
        _add_box_prim(bm, _pt(L * 0.5 - 0.04, 0.0, 0.34), (0.08, W * 0.54, 0.12), yaw=yaw, mat_index=m_trim)

        # Front & rear white license plates
        _add_box_prim(bm, _pt(L * 0.5 + 0.015, 0.0, 0.44), (0.025, 0.52, 0.11), yaw=yaw, mat_index=m_plate)
        _add_box_prim(bm, _pt(-L * 0.5 - 0.015, 0.0, 0.54), (0.025, 0.52, 0.11), yaw=yaw, mat_index=m_plate)

        # Aerodynamic side wing mirrors on slender stalks
        for side in (-1.0, 1.0):
            _add_strut(bm, _pt(mir_x, side * (hw - 0.06), mir_z), _pt(mir_x - 0.04, side * (hw + 0.12), mir_z + 0.04), radius=0.022, segments=5, mat_index=m_trim)
            _add_box_prim(bm, _pt(mir_x - 0.04, side * (hw + 0.14), mir_z + 0.05), (0.14, 0.18, 0.095), yaw=yaw, mat_index=body_mat)

        # Brushed-aluminum roof rails on crossovers/SUVs
        if is_suv:
            for side in (-0.54, 0.54):
                _add_strut(bm, _pt(-1.42, side, z_roof_top + 0.02), _pt(0.44, side, z_roof_top + 0.02), radius=0.022, segments=6, mat_index=m_rim)

        # Taxi aerodynamic roof light box + side yellow taxi stripe
        if is_taxi:
            _add_box_prim(bm, _pt(0.05, 0.0, z_roof_top + 0.04), (0.24, 0.56, 0.05), yaw=yaw, mat_index=m_trim)
            _add_box_prim(bm, _pt(0.05, 0.0, z_roof_top + 0.12), (0.20, 0.50, 0.13), yaw=yaw, mat_index=m_taxi)
            for side in (-1.0, 1.0):
                _add_box_prim(bm, _pt(-0.10, side * (hw + 0.008), 0.62), (2.45, 0.022, 0.12), yaw=yaw, mat_index=m_taxi)

    # 4 Sculpted Wheels: dark vulcanized rubber tire + recessed machined bright alloy rim + center hub
    for wx in wheel_xs:
        for side in (-1.0, 1.0):
            ax_in = W * 0.31 * side
            ax_out = W * 0.495 * side
            p0 = _pt(wx, ax_in, wheel_r)
            p1 = _pt(wx, ax_out, wheel_r)
            _add_strut(bm, p0, p1, radius=wheel_r, segments=12, mat_index=wheel_mat)
            # Machined bright alloy rim face & lug center hub
            p_rim0 = _pt(wx, ax_out - 0.04 * side, wheel_r)
            p_rim1 = _pt(wx, ax_out + 0.012 * side, wheel_r)
            _add_strut(bm, p_rim0, p_rim1, radius=wheel_r * 0.64, segments=10, mat_index=m_rim)
            p_hub1 = _pt(wx, ax_out + 0.020 * side, wheel_r)
            _add_strut(bm, p_rim1, p_hub1, radius=wheel_r * 0.22, segments=8, mat_index=m_trim)

    # Crisp wrap-around LED DRL Headlights (front +ux) & Full-Width Ruby-Crimson LED Tailbar (rear -ux)
    if kind == "bus":
        hl_z_b = cz + wheel_r + 0.42
        for side in (-W * 0.34, W * 0.34):
            _add_box_prim(bm, (cx + ux * (L * 0.50) + nx * side, cy + uy * (L * 0.50) + ny * side, hl_z_b), (0.10, 0.32, 0.16), yaw=yaw, mat_index=head_mat)
            _add_box_prim(bm, (cx - ux * (L * 0.50) + nx * side, cy - uy * (L * 0.50) + ny * side, hl_z_b + 0.04), (0.10, 0.36, 0.18), yaw=yaw, mat_index=tail_mat)
    else:
        for side in (-W * 0.33, W * 0.33):
            _add_box_prim(bm, _pt(L * 0.5 - 0.06, side, hl_z), (0.14, 0.34, 0.11), yaw=yaw, mat_index=head_mat)
            _add_box_prim(bm, _pt(-L * 0.5 + 0.04, side, tl_z), (0.10, 0.42, 0.12), yaw=yaw, mat_index=tail_mat)
        # Continuous slim ruby-crimson LED tail light bar connecting left & right rear clusters
        _add_box_prim(bm, _pt(-L * 0.5 + 0.02, 0.0, tl_z), (0.06, W * 0.72, 0.055), yaw=yaw, mat_index=tail_mat)


def _add_3d_text_to_bmesh(bm, text, loc, rot_euler, size=1.0, extrude=0.05, mat_index=0):
    """Generates crisp 3D extruded typography directly into `bm` with zero leftover scene objects."""
    try:
        curve = bpy.data.curves.new(name="_TmpSignFont", type="FONT")
        curve.body = text
        curve.align_x = "CENTER"
        curve.align_y = "CENTER"
        curve.size = size
        curve.extrude = extrude
        curve.bevel_depth = 0.0
        curve.resolution_u = 2
        tmp_obj = bpy.data.objects.new("_TmpSignFontObj", curve)
        bpy.context.scene.collection.objects.link(tmp_obj)
        depsgraph = bpy.context.evaluated_depsgraph_get()
        eval_obj = tmp_obj.evaluated_get(depsgraph)
        tmp_mesh = bpy.data.meshes.new_from_object(eval_obj)
        rot_m = Euler(rot_euler, "XYZ").to_matrix().to_4x4()
        xf = Matrix.Translation(loc) @ rot_m
        tmp_mesh.transform(xf)
        v_map = [bm.verts.new(v.co) for v in tmp_mesh.vertices]
        for poly in tmp_mesh.polygons:
            if len(poly.vertices) >= 3:
                try:
                    fc = bm.faces.new([v_map[vi] for vi in poly.vertices])
                    fc.material_index = mat_index
                except ValueError:
                    pass
        bpy.data.meshes.remove(tmp_mesh)
        bpy.data.objects.remove(tmp_obj, do_unlink=True)
        bpy.data.curves.remove(curve)
    except Exception as exc:
        print(f"[lakhta_peninsula_paving] Note: 3D text fallback for '{text}': {exc}")


def _add_tapered_rib_beam(bm, pts_xyz, w_list, h_list, dir_vec, mat_index=0):
    """Sweeps a tapered structural steel beam along a 3D curved polyline `pts_xyz`.
    `dir_vec` is the longitudinal axis (beam width); vertical depth follows world Z."""
    n_pts = len(pts_xyz)
    if n_pts < 2:
        return
    d_n = Vector((dir_vec.x, dir_vec.y, 0.0))
    if d_n.length < 1e-6:
        d_n = Vector((1.0, 0.0, 0.0))
    else:
        d_n.normalize()
    rings = []
    for i in range(n_pts):
        p = Vector(pts_xyz[i])
        hw = 0.5 * float(w_list[i])
        hh = 0.5 * float(h_list[i])
        # Compute local upward normal perpendicular to curve tangent & dir_vec
        p_prev = Vector(pts_xyz[max(0, i - 1)])
        p_next = Vector(pts_xyz[min(n_pts - 1, i + 1)])
        tang = p_next - p_prev
        if tang.length < 1e-6:
            up = Vector((0.0, 0.0, 1.0))
        else:
            tang.normalize()
            up = tang.cross(d_n)
            if up.length < 1e-6:
                up = Vector((0.0, 0.0, 1.0))
            else:
                up.normalize()
                if up.z < 0.0:
                    up = -up
        # 4-corner ring (bottom-left, bottom-right, top-right, top-left)
        ring = [
            bm.verts.new(p - d_n * hw - up * hh),
            bm.verts.new(p + d_n * hw - up * hh),
            bm.verts.new(p + d_n * hw + up * hh),
            bm.verts.new(p - d_n * hw + up * hh),
        ]
        rings.append(ring)
    for i in range(n_pts - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(4):
            kn = (k + 1) % 4
            try:
                fc = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
                fc.material_index = mat_index
            except ValueError:
                pass
    # End caps
    for cap_vs in (tuple(reversed(rings[0])), tuple(rings[-1])):
        try:
            fc = bm.faces.new(cap_vs)
            fc.material_index = mat_index
        except ValueError:
            pass


def _add_organic_berm(bm, outer_ccw, z_base=0.06, z_crest=1.10, rings=4, seed=0, mat_index=10):
    """Builds a smooth contoured organic green earth embankment (zero flat sharp triangles)."""
    poly = _ensure_ccw(outer_ccw)
    if len(poly) < 3:
        return
    # Subdivide long edges so contour rings bend smoothly
    dense = []
    n_p = len(poly)
    for i in range(n_p):
        p0 = poly[i]
        p1 = poly[(i + 1) % n_p]
        seg_len = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        n_sub = max(1, min(6, int(seg_len / 10.0)))
        for s in range(n_sub):
            t = s / float(n_sub)
            dense.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t))
    m = len(dense)
    cx = sum(p[0] for p in dense) / m
    cy = sum(p[1] for p in dense) / m

    # Outer skirt ring flush into ground + contoured concentric rings rising gently to crown
    skirt_ring = [bm.verts.new((px, py, z_base - 0.18)) for (px, py) in dense]
    contour_rings = []
    for r_idx in range(rings):
        u = r_idx / float(rings)  # 0 at perimeter -> (rings-1)/rings near crest
        shrink = 1.0 - 0.78 * u
        elev_u = z_base + (z_crest - z_base) * (math.sin(u * math.pi * 0.5) ** 1.35)
        ring_vs = []
        for px, py in dense:
            qx = cx + (px - cx) * shrink
            qy = cy + (py - cy) * shrink
            undul = 0.0 if r_idx == 0 else (
                0.14 * u * math.sin(qx * 0.085 + seed * 1.37) * math.cos(qy * 0.075 - seed * 0.91)
            )
            ring_vs.append(bm.verts.new((qx, qy, elev_u + undul)))
        contour_rings.append(ring_vs)

    # Connect ground skirt to perimeter ring
    r_perim = contour_rings[0]
    for i in range(m):
        inxt = (i + 1) % m
        try:
            fc = bm.faces.new((skirt_ring[i], skirt_ring[inxt], r_perim[inxt], r_perim[i]))
            fc.material_index = mat_index
        except ValueError:
            pass

    # Connect concentric contour rings
    for r_idx in range(rings - 1):
        r0, r1 = contour_rings[r_idx], contour_rings[r_idx + 1]
        for i in range(m):
            inxt = (i + 1) % m
            try:
                fc = bm.faces.new((r0[i], r0[inxt], r1[inxt], r1[i]))
                fc.material_index = mat_index
            except ValueError:
                pass

    # Smooth central crown apex fan
    z_apex = z_crest + 0.08 * math.sin(cx * 0.07 + seed)
    v_ctr = bm.verts.new((cx, cy, z_apex))
    r_top = contour_rings[-1]
    for i in range(m):
        inxt = (i + 1) % m
        try:
            fc = bm.faces.new((r_top[i], r_top[inxt], v_ctr))
            fc.material_index = mat_index
        except ValueError:
            pass


def _add_leaf_tuft(bm, center, rx, ry, rz, yaw, pitch, mat_index):
    """Adds an asymmetrically faceted organic foliage spray (diamond-octahedron leaf cluster)."""
    cx, cy, cz = center
    rot = Euler((pitch, 0.0, yaw), "XYZ").to_matrix()
    # Irregular 6-point organic crown ring + asymmetric top/bottom apexes
    local_pts = [
        Vector((0.0, 0.0, rz * 1.05)),
        Vector((0.0, 0.0, -rz * 0.72)),
    ]
    n_eq = 6
    for k in range(n_eq):
        ang = (2.0 * math.pi * k) / n_eq
        jitter = 0.84 + 0.30 * ((k * 37) % 5) / 4.0
        z_jit = rz * (0.14 if k % 2 == 0 else -0.10)
        local_pts.append(Vector((math.cos(ang) * rx * jitter, math.sin(ang) * ry * jitter, z_jit)))
    vs = [bm.verts.new(Vector((cx, cy, cz)) + (rot @ lp)) for lp in local_pts]
    v_top, v_bot = vs[0], vs[1]
    ring = vs[2:]
    for k in range(n_eq):
        kn = (k + 1) % n_eq
        for tri in ((ring[k], ring[kn], v_top), (ring[kn], ring[k], v_bot)):
            try:
                fc = bm.faces.new(tri)
                fc.material_index = mat_index
            except ValueError:
                pass


def _add_botanical_tree(
    bm,
    x,
    y,
    z,
    h=6.8,
    r_crown=2.3,
    species="birch",
    seed=0,
    bark_mat=20,
    fol_mat_birch=21,
    fol_mat_pine=22,
):
    """True multi-branch botanical Baltic birch or pine tree (flared trunk + limbs + airy leaf sprays)."""
    is_pine = (species == "pine")
    fol_mat = fol_mat_pine if is_pine else fol_mat_birch
    lean_ang = (seed * 2.39996) % (2.0 * math.pi)
    lean_d = 0.18 if not is_pine else 0.10
    r_base = max(0.14, h * (0.032 if is_pine else 0.026))
    trunk_top_z = z + h * (0.72 if is_pine else 0.54)

    # 3-segment tapered organic trunk with subtle lean
    p0 = Vector((x, y, z - 0.12))
    p1 = Vector((x + math.cos(lean_ang) * lean_d * 0.45, y + math.sin(lean_ang) * lean_d * 0.45, z + h * 0.24))
    p2 = Vector((x + math.cos(lean_ang) * lean_d, y + math.sin(lean_ang) * lean_d, trunk_top_z))
    _add_strut(bm, p0, p1, radius=r_base * 1.18, r_top=r_base * 0.78, segments=6, mat_index=bark_mat)
    _add_strut(bm, p1, p2, radius=r_base * 0.78, r_top=r_base * 0.42, segments=6, mat_index=bark_mat)

    # 5 primary ascending limbs + forked secondary twigs + organic clustered foliage sprays
    n_limbs = 5
    for li in range(n_limbs):
        az = lean_ang + (2.0 * math.pi * li) / n_limbs + 0.28 * math.sin(seed + li * 1.7)
        frac_z = (0.48 + 0.08 * li) if is_pine else (0.38 + 0.07 * li)
        origin = p0.lerp(p2, min(0.98, frac_z / (0.72 if is_pine else 0.54)))
        limb_len = r_crown * (0.85 - 0.09 * (li % 3))
        limb_rise = limb_len * (0.32 if is_pine else 0.76)
        tip = Vector((
            origin.x + math.cos(az) * limb_len,
            origin.y + math.sin(az) * limb_len,
            origin.z + limb_rise,
        ))
        _add_strut(bm, origin, tip, radius=r_base * 0.44, r_top=r_base * 0.16, segments=5, mat_index=bark_mat)

        # Two forked sub-branches per primary limb with layered organic leaf sprays
        for s_sign in (-1.0, 1.0):
            sub_az = az + s_sign * 0.52
            sub_mid = origin.lerp(tip, 0.55)
            sub_len = limb_len * 0.52
            sub_tip = Vector((
                sub_mid.x + math.cos(sub_az) * sub_len,
                sub_mid.y + math.sin(sub_az) * sub_len,
                sub_mid.z + sub_len * (0.24 if is_pine else 0.58),
            ))
            _add_strut(bm, sub_mid, sub_tip, radius=r_base * 0.18, r_top=r_base * 0.08, segments=4, mat_index=bark_mat)
            _add_botanical_leaf_spray(bm, (sub_tip.x, sub_tip.y, sub_tip.z + 0.12), scale=r_crown * (0.72 if is_pine else 0.78), seed=seed + li * 2.1 + s_sign, mat_index=fol_mat)

        # Mid-limb & main limb tip airy organic leaf-fan sprays
        mid_pt = origin.lerp(tip, 0.58)
        _add_botanical_leaf_spray(bm, (mid_pt.x, mid_pt.y, mid_pt.z + 0.14), scale=r_crown * (0.68 if is_pine else 0.72), seed=seed + li * 3.7, mat_index=fol_mat)
        _add_botanical_leaf_spray(bm, (tip.x, tip.y, tip.z + 0.12), scale=r_crown * (0.80 if is_pine else 0.86), seed=seed + li * 4.9 + 0.5, mat_index=fol_mat)

    # Crown leader twigs & 4 staggered upper canopy leaf-fan sprays
    for ci, (off_r, off_z, sc) in enumerate(((0.0, 0.96, 0.90), (0.34, 0.86, 0.78), (-0.30, 0.82, 0.76), (0.15, 0.76, 0.72))):
        c_az = lean_ang + ci * 1.65
        cx_t = p2.x + math.cos(c_az) * r_crown * off_r
        cy_t = p2.y + math.sin(c_az) * r_crown * off_r
        cz_t = z + h * off_z
        _add_strut(bm, p2, (cx_t, cy_t, cz_t - 0.18), radius=r_base * 0.24, r_top=r_base * 0.09, segments=4, mat_index=bark_mat)
        _add_botanical_leaf_spray(bm, (cx_t, cy_t, cz_t), scale=r_crown * sc, seed=seed + 11.3 + ci * 1.9, mat_index=fol_mat)


def _add_botanical_leaf_spray(bm, center, scale=1.5, seed=0.0, mat_index=21):
    """Emits a lush 5-blade multi-angle crossed 5-vertex botanical ovate leaf-fan sprig (ZERO sharp diamonds/spheres!)."""
    cx, cy, cz = center
    for bi in range(5):
        ang = seed * 6.283 + bi * 1.2566 + 0.28 * math.sin(seed * 4.9 + bi)
        cd, sd = math.cos(ang), math.sin(ang)
        nx, ny = -sd, cd
        pitch = 0.28 + 0.38 * math.sin(seed * 6.7 + bi * 1.8)
        blen = (0.64 + 0.18 * (bi % 2)) * scale
        bw = 0.36 * scale
        lift = (0.16 if bi % 2 == 0 else -0.10) * scale
        v0 = bm.verts.new((cx, cy, cz))
        v1 = bm.verts.new((cx + cd * blen * 0.36 + nx * bw * 0.86, cy + sd * blen * 0.36 + ny * bw * 0.86, cz + blen * 0.34 * pitch + lift + 0.14 * scale))
        v2 = bm.verts.new((cx + cd * blen * 0.72 + nx * bw, cy + sd * blen * 0.72 + ny * bw, cz + blen * 0.48 * pitch + lift + 0.08 * scale))
        v3 = bm.verts.new((cx + cd * blen, cy + sd * blen, cz + blen * 0.30 * pitch + lift - 0.05 * scale))
        v4 = bm.verts.new((cx + cd * blen * 0.54 - nx * bw * 0.90, cy + sd * blen * 0.54 - ny * bw * 0.90, cz + blen * 0.40 * pitch + lift - 0.09 * scale))
        try:
            bm.faces.new((v0, v1, v2, v3, v4)).material_index = mat_index
        except ValueError:
            pass


def _add_ornamental_shrub(bm, x, y, z, r=0.85, h=0.72, seed=0, fol_mat=21):
    """Multi-lobe botanical shrub cluster for embankments and granite planters."""
    for k in range(4):
        ang = seed * 1.13 + k * 1.57
        off = r * 0.34 if k > 0 else 0.0
        sr = r * (0.62 if k == 0 else 0.48)
        sh = h * (0.62 if k == 0 else 0.48)
        _add_leaf_tuft(
            bm,
            (x + math.cos(ang) * off, y + math.sin(ang) * off, z + sh * 0.65),
            sr * 1.10, sr * 0.90, sh,
            yaw=ang, pitch=0.14 * ((k % 2) * 2 - 1), mat_index=fol_mat,
        )


def _add_underpass_pavilion(
    bm,
    cx,
    cy,
    z0,
    yaw,
    length=24.0,
    width=7.4,
    title="НОВАЯ ЛАХТА",
    mat_granite_red=19,
    mat_cream=6,
    mat_steel=2,
    mat_glass=4,
    mat_louver=7,
    mat_granite=1,
    mat_lamp=8,
    mat_red=17,
    mat_white=12,
):
    """Faithful Novaya Lakhta Underpass Entrance Pavilion (ref_v_02):
    Dark red-brown Baltic granite plinth, rhythmic light-stone portal piers,
    cantilevered laminated glass skylight roof on steel purlins, and descending
    granite underpass staircase with brushed-stainless handrails."""
    ux, uy = math.cos(yaw), math.sin(yaw)
    nx, ny = -uy, ux
    hl = length * 0.5
    hw = width * 0.5
    h_plinth = 1.42
    h_pier_top = 3.55

    def _pt(s, t, z):
        return (cx + ux * s + nx * t, cy + uy * s + ny * t, z)

    # 1. Dark red-brown Baltic granite plinth walls (both long sides + rear wall) + chamfered coping cap
    for side in (-1.0, 1.0):
        _add_box_prim(bm, _pt(0.0, side * (hw - 0.24), z0 + h_plinth * 0.5), (length, 0.48, h_plinth), yaw=yaw, mat_index=mat_granite_red)
        _add_box_prim(bm, _pt(0.0, side * (hw - 0.24), z0 + h_plinth + 0.07), (length + 0.16, 0.58, 0.14), yaw=yaw, mat_index=mat_granite_red)
    # Rear solid granite wall at -hl
    _add_box_prim(bm, _pt(-hl + 0.24, 0.0, z0 + h_plinth * 0.5), (0.48, width, h_plinth), yaw=yaw, mat_index=mat_granite_red)
    _add_box_prim(bm, _pt(-hl + 0.24, 0.0, z0 + h_plinth + 0.07), (0.58, width + 0.16, 0.14), yaw=yaw, mat_index=mat_granite_red)
    # Granite entrance threshold apron at +hl
    _add_box_prim(bm, _pt(hl + 1.1, 0.0, z0 + 0.05), (2.4, width + 0.8, 0.16), yaw=yaw, mat_index=mat_granite)

    # 2. Rhythmic colonnade of light-stone portal piers + inset clear glass glazing & dark mullions
    n_bays = max(4, int(round(length / 3.2)))
    for bi in range(n_bays + 1):
        s = -hl + 0.35 + (length - 0.70) * (bi / float(n_bays))
        for side in (-1.0, 1.0):
            _add_box_prim(
                bm,
                _pt(s, side * (hw - 0.24), z0 + h_plinth + 0.14 + (h_pier_top - h_plinth - 0.14) * 0.5),
                (0.42, 0.44, h_pier_top - h_plinth - 0.14),
                yaw=yaw, mat_index=mat_cream,
            )
            # Steel spider-fitting roof bracket atop each pier
            _add_strut(
                bm,
                _pt(s, side * (hw - 0.24), z0 + h_pier_top),
                _pt(s, side * (hw - 0.24), z0 + h_pier_top + 0.36),
                radius=0.06, segments=6, mat_index=mat_steel,
            )
        # Transverse steel roof purlin spanning between left & right piers + slight overhang
        _add_strut(
            bm,
            _pt(s, -(hw + 0.85), z0 + h_pier_top + 0.28),
            _pt(s, 0.0, z0 + h_pier_top + 0.56),
            radius=0.075, segments=6, mat_index=mat_steel,
        )
        _add_strut(
            bm,
            _pt(s, 0.0, z0 + h_pier_top + 0.56),
            _pt(s, +(hw + 0.85), z0 + h_pier_top + 0.28),
            radius=0.075, segments=6, mat_index=mat_steel,
        )

    # Clear glazed curtain walls inset between colonnade piers + rear glass transom
    for side in (-1.0, 1.0):
        _add_box_prim(
            bm,
            _pt(0.0, side * (hw - 0.22), z0 + h_plinth + 0.14 + (h_pier_top - h_plinth - 0.14) * 0.5),
            (length - 0.8, 0.08, h_pier_top - h_plinth - 0.22),
            yaw=yaw, mat_index=mat_glass,
        )
        # Longitudinal steel eaves beam & cornice trim
        _add_box_prim(bm, _pt(0.0, side * (hw - 0.24), z0 + h_pier_top + 0.06), (length + 0.4, 0.28, 0.18), yaw=yaw, mat_index=mat_louver)
    _add_box_prim(
        bm,
        _pt(-hl + 0.22, 0.0, z0 + h_plinth + 0.14 + (h_pier_top - h_plinth - 0.14) * 0.5),
        (0.08, width - 0.8, h_pier_top - h_plinth - 0.22),
        yaw=yaw, mat_index=mat_glass,
    )

    # 3. Cantilevered clear laminated glass skylight roof (pitched twin glass planes + central steel ridge + soffit LEDs)
    roof_len = length + 2.2
    _add_strut(bm, _pt(-roof_len * 0.5, 0.0, z0 + h_pier_top + 0.62), _pt(roof_len * 0.5, 0.0, z0 + h_pier_top + 0.62), radius=0.09, segments=6, mat_index=mat_steel)
    for side in (-1.0, 1.0):
        _add_strut(
            bm,
            _pt(-roof_len * 0.5, side * (hw + 0.88), z0 + h_pier_top + 0.30),
            _pt(roof_len * 0.5, side * (hw + 0.88), z0 + h_pier_top + 0.30),
            radius=0.07, segments=6, mat_index=mat_steel,
        )
        # Sloped roof glass panel (4 corner quad extruded gently)
        s0, s1 = -roof_len * 0.5, roof_len * 0.5
        t_in, z_in = 0.0, z0 + h_pier_top + 0.66
        t_out, z_out = side * (hw + 0.92), z0 + h_pier_top + 0.34
        p_a = _pt(s0, t_in, z_in)
        p_b = _pt(s1, t_in, z_in)
        p_c = _pt(s1, t_out, z_out)
        p_d = _pt(s0, t_out, z_out)
        verts_top = [bm.verts.new(p) for p in (p_a, p_b, p_c, p_d)]
        verts_bot = [bm.verts.new((p[0], p[1], p[2] - 0.08)) for p in (p_a, p_b, p_c, p_d)]
        if side < 0:
            verts_top = list(reversed(verts_top))
            verts_bot = list(reversed(verts_bot))
        try:
            f_t = bm.faces.new(verts_top)
            f_t.material_index = mat_glass
            f_b = bm.faces.new(list(reversed(verts_bot)))
            f_b.material_index = mat_glass
        except ValueError:
            pass
    # Warm linear interior soffit LED light strip along the ridge
    _add_box_prim(bm, _pt(0.0, 0.0, z0 + h_pier_top + 0.42), (length * 0.86, 0.24, 0.07), yaw=yaw, mat_index=mat_lamp)

    # 4. Recessed descending underpass granite staircase + twin brushed-stainless handrails + dark stairwell floor
    _add_box_prim(bm, _pt(-1.5, 0.0, z0 - 1.55), (length - 3.0, width - 1.0, 0.18), yaw=yaw, mat_index=mat_louver)
    n_steps = 8
    stair_w = width - 1.4
    for si in range(n_steps):
        s_step = hl - 1.2 - si * 0.52
        z_step = z0 - 0.08 - si * 0.18
        _add_box_prim(bm, _pt(s_step, 0.0, z_step), (0.50, stair_w, 0.16), yaw=yaw, mat_index=mat_granite)
    # Brushed-stainless tubular handrails (left, center divider, right) descending into the underpass
    for hr_t in (-stair_w * 0.46, 0.0, stair_w * 0.46):
        hr_p0 = _pt(hl - 0.9, hr_t, z0 + 0.92)
        hr_p1 = _pt(hl - 1.2 - (n_steps - 1) * 0.52, hr_t, z0 - 0.08 - (n_steps - 1) * 0.18 + 0.92)
        _add_strut(bm, hr_p0, hr_p1, radius=0.032, segments=6, mat_index=mat_steel)
        for p_frac in (0.0, 0.5, 1.0):
            s_bal = (hl - 0.9) * (1.0 - p_frac) + (hl - 1.2 - (n_steps - 1) * 0.52) * p_frac
            z_bal = (z0) * (1.0 - p_frac) + (z0 - 0.08 - (n_steps - 1) * 0.18) * p_frac
            _add_strut(bm, _pt(s_bal, hr_t, z_bal), _pt(s_bal, hr_t, z_bal + 0.92), radius=0.025, segments=5, mat_index=mat_steel)

    # 5. Illuminated entrance fascia header sign on the open +hl entrance portal
    _add_box_prim(bm, _pt(hl + 0.08, 0.0, z0 + h_pier_top - 0.25), (0.24, width - 0.6, 0.62), yaw=yaw, mat_index=mat_red)
    _add_3d_text_to_bmesh(
        bm, title,
        _pt(hl + 0.24, 0.0, z0 + h_pier_top - 0.25),
        (math.pi * 0.5, 0.0, yaw + math.pi * 0.5),
        size=0.38, extrude=0.025, mat_index=mat_white,
    )


def _add_commuter_bus_shelter(
    bm,
    cx,
    cy,
    z0,
    yaw,
    mat_louver=7,
    mat_glass=4,
    mat_wood=23,
    mat_lamp=8,
    mat_tactile=15,
    mat_red=17,
    mat_steel=2,
):
    """Modern St. Petersburg glazed commuter bus stop shelter with timber bench & timetable vitrine."""
    ux, uy = math.cos(yaw), math.sin(yaw)
    nx, ny = -uy, ux

    def _pt(s, t, z):
        return (cx + ux * s + nx * t, cy + uy * s + ny * t, z)

    # 4 Slim dark-anthracite steel columns + rear & left glass windbreak walls
    for sx in (-3.1, -1.0, 1.0, 3.1):
        _add_strut(bm, _pt(sx, 0.85, z0), _pt(sx, 0.85, z0 + 2.68), radius=0.055, segments=6, mat_index=mat_louver)
    _add_box_prim(bm, _pt(0.0, 0.85, z0 + 1.38), (6.1, 0.07, 2.35), yaw=yaw, mat_index=mat_glass)
    _add_box_prim(bm, _pt(-3.1, 0.0, z0 + 1.38), (0.07, 1.75, 2.35), yaw=yaw, mat_index=mat_glass)
    # Illuminated vertical citylight / timetable vitrine on right end
    _add_box_prim(bm, _pt(3.15, 0.0, z0 + 1.38), (0.24, 1.45, 2.35), yaw=yaw, mat_index=mat_louver)
    _add_box_prim(bm, _pt(3.15, 0.0, z0 + 1.40), (0.28, 1.18, 1.78), yaw=yaw, mat_index=mat_lamp)
    # Cantilevered flat glass + dark steel fascia roof + warm under-roof LED strip
    _add_box_prim(bm, _pt(0.0, -0.05, z0 + 2.74), (6.9, 2.25, 0.14), yaw=yaw, mat_index=mat_louver)
    _add_box_prim(bm, _pt(0.0, -0.05, z0 + 2.82), (6.5, 1.95, 0.06), yaw=yaw, mat_index=mat_glass)
    _add_box_prim(bm, _pt(0.0, 0.15, z0 + 2.64), (5.4, 0.18, 0.05), yaw=yaw, mat_index=mat_lamp)
    # Slatted warm timber commuter bench
    _add_box_prim(bm, _pt(-0.4, 0.42, z0 + 0.46), (3.8, 0.48, 0.08), yaw=yaw, mat_index=mat_wood)
    for leg_x in (-1.9, 0.0, 1.1):
        _add_box_prim(bm, _pt(leg_x, 0.42, z0 + 0.22), (0.08, 0.44, 0.44), yaw=yaw, mat_index=mat_louver)
    # Bus stop signpost totem + cylindrical waste bin with yellow rim
    _add_strut(bm, _pt(-3.9, -0.55, z0), _pt(-3.9, -0.55, z0 + 3.15), radius=0.045, segments=6, mat_index=mat_steel)
    _add_box_prim(bm, _pt(-3.9, -0.55, z0 + 2.85), (0.62, 0.08, 0.72), yaw=yaw, mat_index=mat_red)
    _add_strut(bm, _pt(3.8, -0.45, z0), _pt(3.8, -0.45, z0 + 0.78), radius=0.22, segments=8, mat_index=mat_louver)
    _add_strut(bm, _pt(3.8, -0.45, z0 + 0.74), _pt(3.8, -0.45, z0 + 0.80), radius=0.23, segments=8, mat_index=mat_tactile)


def _add_bike_rack(bm, cx, cy, z0, yaw, n_hoops=8, mat_granite=1, mat_steel=2):
    """Granite pad + tubular brushed-stainless U-hoop commuter bike parking rack (`велопарковка`)."""
    ux, uy = math.cos(yaw), math.sin(yaw)
    nx, ny = -uy, ux
    spacing = 0.82
    pad_len = max(2.2, n_hoops * spacing + 0.7)
    _add_box_prim(bm, (cx, cy, z0 + 0.04), (pad_len, 2.2, 0.10), yaw=yaw, mat_index=mat_granite)
    for i in range(n_hoops):
        s = -(n_hoops - 1) * 0.5 * spacing + i * spacing
        p_b0 = (cx + ux * s - nx * 0.38, cy + uy * s - ny * 0.38, z0 + 0.08)
        p_t0 = (cx + ux * s - nx * 0.38, cy + uy * s - ny * 0.38, z0 + 0.82)
        p_t1 = (cx + ux * s + nx * 0.38, cy + uy * s + ny * 0.38, z0 + 0.82)
        p_b1 = (cx + ux * s + nx * 0.38, cy + uy * s + ny * 0.38, z0 + 0.08)
        _add_strut(bm, p_b0, p_t0, radius=0.028, segments=6, mat_index=mat_steel)
        _add_strut(bm, p_t0, p_t1, radius=0.028, segments=6, mat_index=mat_steel)
        _add_strut(bm, p_t1, p_b1, radius=0.028, segments=6, mat_index=mat_steel)


# ==============================================================================
# Exact Building Cutout Polygons (Zero Ground-Floor Interior Clipping)
# ==============================================================================

def _build_pit_hole_cw():
    r_pit = 38.2
    n_pit = 80
    hole = []
    for s in range(n_pit):
        th = (n_pit - 1 - s) * (2.0 * math.pi / n_pit)
        phi = (th % (2.0 * math.pi / 5.0)) - (math.pi / 5.0)
        r_in = (r_pit * math.cos(math.pi / 5.0)) / math.cos(phi)
        hole.append((r_in * math.cos(th), r_in * math.sin(th)))
    return hole


def _build_mfb_grounded_hole_cw():
    """Exact grounded footprint of MFB (where Z_bot == 0, leaving cantilevered prows open for plaza paving)."""
    _u_dx, _u_dy = 55.0, 48.66
    _u_len = math.hypot(_u_dx, _u_dy)
    ux_a, uy_a = _u_dx / _u_len, _u_dy / _u_len
    nx_a, ny_a = -uy_a, ux_a

    _cx_j0 = -98.0 + (-27.8) * ux_a
    _cy_j0 = +17.0 + (-27.8) * uy_a
    _xs_j0, _ys_j0 = _cx_j0 - 39.8 * nx_a, _cy_j0 - 39.8 * ny_a
    _xn_j0, _yn_j0 = _cx_j0 + 24.7 * nx_a, _cy_j0 + 24.7 * ny_a

    south_chain = []
    north_chain = []

    # Grounded SW wing (t in 0.24..1.0)
    for i in range(6):
        t = 0.24 + 0.76 * (i / 5.0)
        xs = -222.5 + t * (_xs_j0 - (-222.5))
        ys = -48.0 * (1.0 - t) + _ys_j0 * t - 7.5 * math.sin(math.pi * t)
        xn = -212.5 * (1.0 - t) + _xn_j0 * t - 4.0 * math.sin(math.pi * t)
        yn = 40.5 * (1.0 - t) + _yn_j0 * t + 3.0 * math.sin(math.pi * t)
        south_chain.append((xs + 0.4, ys + 0.6))
        north_chain.append((xn + 0.4, yn - 0.6))

    # Grounded SE flank (s in -27.8..+27.8)
    for i in range(1, 7):
        t = i / 6.0
        s_val = -27.8 + t * 55.6
        cx_s = -98.0 + s_val * ux_a
        cy_s = 17.0 + s_val * uy_a
        u_out = -39.8 + 4.5 * (t ** 1.2)
        south_chain.append((cx_s + (u_out + 0.6) * nx_a, cy_s + (u_out + 0.6) * ny_a))

    # End cap across Atrium NE portal (-60.8, 16.9) -> (-93.9, 53.7)
    # Grounded NW/NE wing (t in 0.0..0.84 before NE prow lifts off ground)
    nw_outer = []
    for i in range(11):
        t = 0.84 * (i / 10.0)
        if t <= 0.55:
            tl = t / 0.55
            s_val = -27.8 + tl * 55.6
            cx_s = -98.0 + s_val * ux_a
            cy_s = 17.0 + s_val * uy_a
            u_out = 44.5 + 3.0 * math.sin(math.pi * tl)
            xn, yn = cx_s + (u_out - 0.6) * nx_a, cy_s + (u_out - 0.6) * ny_a
            nw_outer.append((xn, yn))
        else:
            tl = (t - 0.55) / 0.45
            cx0 = -98.0 + 27.8 * ux_a
            cy0 = 17.0 + 27.8 * uy_a
            xs0, ys0 = cx0 + 24.7 * nx_a, cy0 + 24.7 * ny_a
            xn0, yn0 = cx0 + 44.5 * nx_a, cy0 + 44.5 * ny_a
            xn = xn0 * (1.0 - tl) + (-72.0) * tl - 3.0 * math.sin(math.pi * tl)
            yn = yn0 * (1.0 - tl) + 109.2 * tl
            xs = xs0 * (1.0 - tl) + (-29.5) * tl + 3.5 * math.sin(math.pi * tl)
            ys = ys0 * (1.0 - tl) + 104.5 * tl
            nw_outer.append((xn + 0.5, yn - 0.5))
            if i == 10:
                ne_tip_s = (xs - 0.5, ys - 0.5)

    # Combine into clean CCW loop then reverse to CW for tessellate_polygon hole
    ccw_poly = south_chain + [ne_tip_s] + list(reversed(nw_outer))
    # Replace interior corner near SW junction cleanly
    ccw_poly = _ensure_ccw(ccw_poly)
    return list(reversed(ccw_poly))


def _build_east_pavilion_hole_cw():
    left_pts = []
    right_pts = []
    n_steps = 20
    for s in range(n_steps + 1):
        t = s / n_steps
        y_ep = -74.0 + t * 200.0
        t_vis = max(0.0, min(1.0, (y_ep + 64.0) / 182.0))
        x_in_vis = 41.0 + 11.0 * (t_vis ** 1.3)
        x_out_vis = 72.0 + 32.0 * (math.sin(math.pi * 0.5 * t_vis) ** 1.15)
        flare_s = max(0.0, (-28.0 - y_ep) / 46.0) ** 1.4
        flare_n = max(0.0, (y_ep - 55.0) / 71.0) ** 1.4
        x_in = x_in_vis - 0.15 + 3.5 * flare_n + 0.25
        x_out = max(x_out_vis + 0.25, 81.5) + 18.0 * flare_s + 9.0 * flare_n - 0.25
        left_pts.append((x_in, y_ep))
        right_pts.append((x_out, y_ep))
    ccw = _ensure_ccw(right_pts + list(reversed(left_pts)))
    return list(reversed(ccw))


def _build_amphitheater_hole_cw():
    am_cx, am_cy = -12.0, -106.0
    pts = []
    # Outer tier arc (r=42.2, a=2..178 deg)
    for k in range(25):
        a = math.radians(2.0 + 176.0 * (k / 24.0))
        pts.append((am_cx + 42.2 * math.cos(a), am_cy + 42.2 * math.sin(a)))
    # Stage semicircle (r=18.2 centered at (-12, -124), a=180..0 deg? Stage goes south to -124, arc goes north from -124)
    # Wait: in lakhta_geometry.py stage_pts = am_cy - 18 + 18*sin(a) for a in 0..180 -> y in [-124..-106]
    pts.append((am_cx - 30.0, am_cy - 0.5))
    pts.append((am_cx - 18.4, am_cy - 18.2))
    pts.append((am_cx + 18.4, am_cy - 18.2))
    pts.append((am_cx + 30.0, am_cy - 0.5))
    ccw = _ensure_ccw(pts)
    return list(reversed(ccw))


# ==============================================================================
# 1. Peninsula Granite Paving, Geometric Banding, Lawns & Waterfront Steps
# ==============================================================================

def _build_peninsula_paving_and_banding(parent_col, mats):
    mat_radial = _resolve_mat(
        mats, ["plaza_granite_radial", "promenade_granite"],
        "Fallback_Plaza_Granite_Radial", (0.52, 0.52, 0.53, 1.0), roughness=0.42,
    )
    mat_dark_gr = _resolve_mat(
        mats, ["waterfront_granite", "embankment"],
        "Fallback_Dark_Granite_Band", (0.28, 0.29, 0.31, 1.0), roughness=0.52,
    )
    mat_light_gr = _resolve_mat(
        mats, ["promenade_granite", "plaza_granite_radial"],
        "Fallback_Light_Granite_Inlay", (0.60, 0.60, 0.61, 1.0), roughness=0.46,
    )

    pit_hole = _build_pit_hole_cw()
    mfb_hole = _build_mfb_grounded_hole_cw()
    ep_hole = _build_east_pavilion_hole_cw()
    amph_hole = _build_amphitheater_hole_cw()

    bm_pave = bmesh.new()
    _add_polygon_slab(
        bm_pave,
        PENINSULA_PLAZA_OUTER_CCW,
        z_top=0.055,
        z_bot=-0.05,
        holes_cw=[pit_hole, mfb_hole, ep_hole, amph_hole],
        mat_top=0,
        mat_side=0,
        cap_bot=False,
    )
    obj_pave = _finalize_bmesh_obj(
        bm_pave,
        "Mesh_Lakhta_Promenade_Granite_Paving",
        "Lakhta_Promenade_Granite_Paving",
        parent_col,
        [mat_radial],
        stage=3,
        uv_scale=0.14,
    )

    # Geometric dark-granite concentric promenade rings, radial spokes, and coastal runners
    mfb_hole_ccw = list(reversed(mfb_hole))
    ep_hole_ccw = list(reversed(ep_hole))
    amph_hole_ccw = list(reversed(amph_hole))

    def _is_clear_for_band(x, y):
        if not _point_in_poly(x, y, PENINSULA_PLAZA_OUTER_CCW):
            return False
        if math.hypot(x, y) <= 39.2:
            return False
        if _point_in_poly(x, y, mfb_hole_ccw):
            return False
        if _point_in_poly(x, y, ep_hole_ccw):
            return False
        if _point_in_poly(x, y, amph_hole_ccw):
            return False
        if 37.0 <= x <= 103.0 and -125.0 <= y <= -120.0:
            return False
        # Keep Open Arch Courtyard & Diagonal Luminous Entrance Plaza (X[32..120.8], Y[-56..+39]) and Vozdushnaya St clear
        if 32.0 <= x <= 120.8 and -56.0 <= y <= 39.0:
            return False
        if 120.8 <= x <= 137.5 and -115.0 <= y <= 75.0:
            return False
        return True

    bm_band = bmesh.new()

    # Concentric radial rings around Tower center (0,0)
    for r_ring, hw_ring, mat_idx in ((41.0, 0.75, 0), (55.0, 0.55, 0), (70.0, 0.70, 0), (88.0, 0.55, 1), (104.0, 0.65, 0)):
        n_seg = 96
        cur_arc = []
        for s in range(n_seg + 1):
            ang = (s % n_seg) * (2.0 * math.pi / n_seg)
            px, py = r_ring * math.cos(ang), r_ring * math.sin(ang)
            if _is_clear_for_band(px, py):
                cur_arc.append((px, py))
            else:
                if len(cur_arc) >= 2:
                    _add_extruded_strip(bm_band, cur_arc, hw_ring, lambda x, y, i: 0.063, lambda x, y, i: 0.045, mat_top=mat_idx, mat_side=mat_idx)
                cur_arc = []
        if len(cur_arc) >= 2:
            _add_extruded_strip(bm_band, cur_arc, hw_ring, lambda x, y, i: 0.063, lambda x, y, i: 0.045, mat_top=mat_idx, mat_side=mat_idx)

    # Radial granite joints radiating out every 15 degrees
    for deg in range(0, 360, 15):
        ang = math.radians(deg)
        ca, sa = math.cos(ang), math.sin(ang)
        cur_ray = []
        for r in range(40, 195, 4):
            px, py = r * ca, r * sa
            if _is_clear_for_band(px, py) and px <= 122.0:
                cur_ray.append((px, py))
            else:
                if len(cur_ray) >= 2:
                    _add_extruded_strip(bm_band, cur_ray, 0.28, lambda x, y, i: 0.062, lambda x, y, i: 0.045, mat_top=0, mat_side=0)
                cur_ray = []
        if len(cur_ray) >= 2:
            _add_extruded_strip(bm_band, cur_ray, 0.28, lambda x, y, i: 0.062, lambda x, y, i: 0.045, mat_top=0, mat_side=0)

    # Perimeter waterfront granite runner along South & East Cape shoreline
    wf_runner = []
    for i in range(len(WATERFRONT_STEP_POLY) - 1):
        ax, ay = WATERFRONT_STEP_POLY[i]
        bx, by = WATERFRONT_STEP_POLY[i + 1]
        dx, dy = bx - ax, by - ay
        ln = max(1e-4, math.hypot(dx, dy))
        # Inward normal (left of CCW coast edge)
        nx, ny = -dy / ln, dx / ln
        wf_runner.append((ax + nx * 1.4, ay + ny * 1.4))
    ax, ay = WATERFRONT_STEP_POLY[-2]
    bx, by = WATERFRONT_STEP_POLY[-1]
    dx, dy = bx - ax, by - ay
    ln = max(1e-4, math.hypot(dx, dy))
    wf_runner.append((bx - (dy / ln) * 1.4, by + (dx / ln) * 1.4))
    _add_extruded_strip(bm_band, wf_runner, 1.05, lambda x, y, i: 0.064, lambda x, y, i: 0.045, mat_top=0, mat_side=0)

    # Geometric diagonal promenade walkway bands flanking Western Plaza & Arch approach (clear of X[32..120.8], Y[-56..+39])
    diag_strips = [
        [(-242.0, -76.0), (-150.0, -90.0), (-58.0, -96.0)],
        [(-242.0, -104.0), (-135.0, -110.0), (-48.0, -112.0)],
        [(+28.0, -92.0), (+75.0, -72.0), (+106.0, -58.0)],
        [(+114.0, +39.0), (+114.0, +52.0)],
    ]
    for strip in diag_strips:
        _add_extruded_strip(bm_band, strip, 0.65, lambda x, y, i: 0.063, lambda x, y, i: 0.045, mat_top=1, mat_side=0)

    # South-of-Tower striped granite ribs (X=14..41, Y=-68..-57, strictly outside ep_hole)
    for sy_rib in (-58.5, -61.5, -64.5, -67.5):
        _add_extruded_strip(
            bm_band, [(14.0, sy_rib), (41.0, sy_rib)], 0.42,
            lambda x, y, i: 0.064, lambda x, y, i: 0.045, mat_top=0, mat_side=0,
        )

    # Eastern Coastal Park OSM Granite Pathways (X=138..210, Y=-140..+125)
    park_paths = [
        [(139.65, 6.83), (146.96, 6.73), (158.82, 6.54), (187.44, 6.12), (207.49, 5.81)],
        [(185.88, -139.31), (170.90, -86.77), (162.88, -59.75), (154.02, -29.87), (146.73, -5.31), (146.96, 6.73), (147.29, 24.07), (156.54, 41.89), (167.25, 62.51), (181.70, 90.38), (198.60, 122.93)],
        [(187.35, -1.75), (179.32, -20.54), (170.39, -41.45), (162.88, -59.75)],
        [(158.37, -6.09), (158.82, 6.54), (159.31, 19.45), (165.75, 30.63), (174.95, 46.59), (185.56, 64.99), (194.05, 79.73), (205.05, 98.81)],
        [(158.37, -6.09), (162.99, -19.95), (170.39, -41.45), (178.00, -59.24), (185.68, -78.62), (192.49, -96.27)],
        [(205.05, 98.81), (199.34, 67.54)],
        [(187.62, 22.62), (187.44, 6.12), (187.35, -1.75)],
        [(167.25, 62.51), (174.95, 46.59), (187.62, 22.62)],
    ]
    for pp in park_paths:
        _add_extruded_strip(bm_band, pp, 1.30, lambda x, y, i: 0.066, lambda x, y, i: 0.045, mat_top=1, mat_side=0)

    obj_band = _finalize_bmesh_obj(
        bm_band,
        "Mesh_Lakhta_Promenade_Granite_Banding",
        "Lakhta_Promenade_Granite_Banding",
        parent_col,
        [mat_dark_gr, mat_light_gr],
        stage=3,
        uv_scale=0.18,
    )
    return [obj_pave, obj_band]


def _build_peninsula_lawns_and_curbs(parent_col, mats):
    mat_lawn = _resolve_mat(
        mats, ["promenade_lawn", "mainland"],
        "Fallback_Promenade_Lawn", (0.14, 0.30, 0.10, 1.0), roughness=0.82,
    )
    mat_curb = _resolve_mat(
        mats, ["waterfront_granite", "promenade_granite"],
        "Fallback_Lawn_Granite_Curb", (0.34, 0.35, 0.37, 1.0), roughness=0.48,
    )

    # Manicured geometric lawn triangles & trapezoids with raised granite curbs
    # Positioned strictly outside MFB, Amphitheater, Reka fountain, Prism skylights, and East Cape existing lawns
    lawn_polys = [
        # West Promenade triangular berms flanking SW MFB prow & Amphitheater West (visible in check_1200 & 73cfa739)
        [(-240.0, -72.0), (-196.0, -68.0), (-205.0, -102.0), (-240.0, -100.0)],
        [(-184.0, -64.0), (-106.0, -56.0), (-118.0, -101.0), (-188.0, -101.0)],
        [(-96.0, -56.0), (-58.0, -54.0), (-64.0, -98.0), (-104.0, -99.0)],
        # South-Central Plaza lawn triangles between Amphitheater & Vozdushnaya St (avoiding Reka & Skylights)
        [(36.0, -88.0), (96.0, -78.0), (112.0, -108.0), (42.0, -110.0)],
        # South-East Cape inner teardrop lawn neatly inset inside Vozdushnaya loop (Y=-136..-96)
        [(134.5, -98.0), (133.5, -110.0), (135.5, -124.0), (141.0, -134.5), (146.5, -136.5), (152.5, -133.5), (154.5, -126.0), (152.0, -116.5), (145.5, -105.5), (139.0, -96.5)],
        # Eastern Coastal Park raised triangular & trapezoidal lawn islands (X=138..203, Y=-124..+90)
        [(138.2, -52.0), (156.5, -52.0), (144.2, -7.0), (138.2, -7.0)],
        [(164.5, -120.0), (176.5, -124.0), (159.0, -64.0), (144.5, -64.0), (147.5, -86.0)],
        [(175.0, -86.0), (188.5, -94.0), (181.5, -116.0)],
        [(175.5, -42.0), (199.5, -42.0), (197.5, -85.0), (189.5, -84.0)],
        [(150.2, 3.5), (155.5, 3.5), (161.2, -46.0)],
        [(161.5, 3.5), (182.5, 3.5), (170.5, -30.0)],
        [(190.0, 3.5), (201.5, 3.5), (200.0, -38.0), (176.5, -38.0)],
        [(138.2, 9.5), (144.2, 9.5), (144.8, 26.0), (153.5, 44.0), (144.5, 46.0), (139.2, 28.0)],
        [(149.8, 9.5), (155.8, 9.5), (156.2, 20.0), (164.5, 36.0), (150.5, 24.0)],
        [(162.0, 9.5), (184.5, 9.5), (184.5, 22.0), (173.5, 41.5), (162.5, 20.0)],
        [(190.5, 9.5), (202.0, 9.5), (199.5, 48.0), (189.0, 62.0), (178.0, 46.0), (189.5, 24.0)],
        [(160.5, 42.5), (169.5, 59.0), (182.5, 85.0), (192.5, 82.0), (174.5, 50.0)],
        # North-West MFB forecourt lawn strip south of Vysotnaya St
        [(-235.0, 114.0), (-115.0, 118.0), (-112.0, 134.0), (-235.0, 134.0)],
    ]

    bm = bmesh.new()
    for lp in lawn_polys:
        lp_ccw = _ensure_ccw(lp)
        cx = sum(p[0] for p in lp_ccw) / len(lp_ccw)
        cy = sum(p[1] for p in lp_ccw) / len(lp_ccw)
        v_ctr = bm.verts.new((cx, cy, 0.44))
        v_ring = [bm.verts.new((px, py, 0.20)) for px, py in lp_ccw]
        n_v = len(lp_ccw)
        for i in range(n_v):
            inext = (i + 1) % n_v
            fc = bm.faces.new((v_ring[i], v_ring[inext], v_ctr))
            fc.material_index = 0
            fc.smooth = True

            # Continuous raised chamfered granite planter curb (0.28m wide, Z=0.05..0.24m)
            ax, ay = lp_ccw[i]
            bx, by = lp_ccw[inext]
            dx, dy = bx - ax, by - ay
            ln = math.hypot(dx, dy)
            if ln > 0.2:
                _add_box_prim(
                    bm,
                    ((ax + bx) * 0.5, (ay + by) * 0.5, 0.145),
                    (ln + 0.22, 0.28, 0.19),
                    yaw=math.atan2(dy, dx),
                    mat_index=1,
                )

    # Sloped Northeast Green Lawn Embankment between Zigzag Ramp & Vozdushnaya/Vysotnaya (7a5c2e7d.jpg right)
    # Rises cleanly from granite road curb at Y=135 (Z=0.22m) up to stylobate terrace level at Y=100 (Z=2.65m)
    sl_x0, sl_x1 = 102.0, 131.5
    sl_y0, sl_y1 = 99.0, 135.2
    sl_z0, sl_z1 = 2.65, 0.22

    def _slope_lawn_z(y):
        t_y = max(0.0, min(1.0, (sl_y1 - y) / (sl_y1 - sl_y0)))
        return sl_z1 + (sl_z0 - sl_z1) * t_y

    n_sy = 6
    prev_row = None
    for iy in range(n_sy + 1):
        ty = iy / n_sy
        yy = sl_y1 - ty * (sl_y1 - sl_y0)
        zz = _slope_lawn_z(yy)
        x_east = sl_x1 - ty * 2.5
        row = [bm.verts.new((sl_x0 + 0.25, yy, zz)), bm.verts.new((x_east - 0.25, yy, zz))]
        if prev_row is not None:
            fc = bm.faces.new((prev_row[0], row[0], row[1], prev_row[1]))
            fc.material_index = 0
            fc.smooth = True
        prev_row = row

    # Sloped granite retaining cheek walls & north front curb framing the NE sloped lawn (7a5c2e7d.jpg)
    _add_extruded_strip(
        bm, [(sl_x0, sl_y1), (sl_x1, sl_y1)], 0.26,
        lambda x, y, i: 0.36, lambda x, y, i: 0.04, mat_top=1, mat_side=1,
    )
    _add_extruded_strip(
        bm, [(sl_x0, sl_y1), (sl_x0, sl_y0)], 0.26,
        lambda x, y, i: _slope_lawn_z(y) + 0.14, lambda x, y, i: 0.04, mat_top=1, mat_side=1,
    )
    _add_extruded_strip(
        bm, [(sl_x1, sl_y1), (sl_x1 - 2.5, sl_y0)], 0.26,
        lambda x, y, i: _slope_lawn_z(y) + 0.14, lambda x, y, i: 0.04, mat_top=1, mat_side=1,
    )
    _add_extruded_strip(
        bm, [(sl_x0, sl_y0), (sl_x1 - 2.5, sl_y0)], 0.26,
        lambda x, y, i: sl_z0 + 0.14, lambda x, y, i: 0.04, mat_top=1, mat_side=1,
    )

    return _finalize_bmesh_obj(
        bm,
        "Mesh_Lakhta_Promenade_Lawns_And_Curbs",
        "Lakhta_Promenade_Lawns_And_Curbs",
        parent_col,
        [mat_lawn, mat_curb],
        stage=3,
        uv_scale=0.20,
    )


def _build_waterfront_steps_with_cove_led(parent_col, mats):
    mat_step_dark = _resolve_mat(
        mats, ["waterfront_granite", "embankment"],
        "Fallback_Waterfront_Step_Granite", (0.29, 0.30, 0.32, 1.0), roughness=0.45,
    )
    mat_step_tread = _resolve_mat(
        mats, ["promenade_granite", "plaza_granite_radial"],
        "Fallback_Waterfront_Step_Tread", (0.54, 0.54, 0.56, 1.0), roughness=0.38,
    )
    mat_cove_led = _resolve_mat(
        mats, ["waterfront_step_cove_led", "plaza_warm_led"],
        "Fallback_Waterfront_Cove_LED", (1.0, 0.80, 0.45, 1.0),
        emission_color=(1.0, 0.78, 0.42, 1.0), emission_strength=0.0,
    )
    mat_steel = _resolve_mat(
        mats, ["brushed_stainless", "steel_columns", "tram_rails_steel"],
        "Fallback_Stair_Handrail_Steel", (0.68, 0.70, 0.73, 1.0), metallic=0.88, roughness=0.22,
    )
    mat_glass = _resolve_mat(
        mats, ["atrium_clear_glass", "glass"],
        "Fallback_Terrace_Balustrade_Glass", (0.62, 0.78, 0.86, 1.0), roughness=0.06, alpha=0.40,
    )
    mat_tactile_yellow = _resolve_mat(
        mats, ["visitor_tactile_yellow"],
        "Fallback_Sidewalk_Tactile_Yellow", (0.92, 0.74, 0.08, 1.0), roughness=0.52,
    )

    bm = bmesh.new()

    # A. Outboard 4-Tier Stepped Waterfront Cascade along Southern & Eastern/Western Cape edges
    # Steps descend cleanly outward from Z=+0.02m down to Z=-0.62m into Gulf water
    # with recessed warm linear cove LED strips tucked under each overhanging nosing lip.
    coast = WATERFRONT_STEP_POLY
    n_c = len(coast)

    def _outward_offset_pt(idx, dist):
        p_cur = coast[idx]
        p_prev = coast[idx - 1] if idx > 0 else coast[0]
        p_next = coast[idx + 1] if idx + 1 < n_c else coast[-1]
        dx, dy = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
        ln = max(1e-4, math.hypot(dx, dy))
        # Outward right normal of CCW coast polygon
        nx, ny = dy / ln, -dx / ln
        return (p_cur[0] + nx * dist, p_cur[1] + ny * dist)

    n_tiers = 4
    tread_w = 1.15
    riser_h = 0.16
    for tier in range(n_tiers):
        d_in = 0.15 + tier * tread_w
        d_out = d_in + tread_w + 0.08  # 8cm overhanging nosing lip
        z_top = 0.02 - tier * riser_h
        z_bot = z_top - riser_h
        pts_in = [_outward_offset_pt(i, d_in) for i in range(n_c)]
        pts_out = [_outward_offset_pt(i, d_out) for i in range(n_c)]
        pts_led_in = [_outward_offset_pt(i, d_out - 0.12) for i in range(n_c)]
        pts_led_out = [_outward_offset_pt(i, d_out - 0.04) for i in range(n_c)]

        for i in range(n_c - 1):
            v_i0 = bm.verts.new((pts_in[i][0], pts_in[i][1], z_top))
            v_i1 = bm.verts.new((pts_in[i + 1][0], pts_in[i + 1][1], z_top))
            v_o1 = bm.verts.new((pts_out[i + 1][0], pts_out[i + 1][1], z_top))
            v_o0 = bm.verts.new((pts_out[i][0], pts_out[i][1], z_top))
            ft = bm.faces.new((v_i0, v_i1, v_o1, v_o0))
            ft.material_index = 1

            # Step riser (set back 6cm under nosing)
            v_b0 = bm.verts.new((pts_led_out[i][0], pts_led_out[i][1], z_bot))
            v_b1 = bm.verts.new((pts_led_out[i + 1][0], pts_led_out[i + 1][1], z_bot))
            v_t0 = bm.verts.new((pts_led_out[i][0], pts_led_out[i][1], z_top - 0.045))
            v_t1 = bm.verts.new((pts_led_out[i + 1][0], pts_led_out[i + 1][1], z_top - 0.045))
            fr = bm.faces.new((v_b0, v_b1, v_t1, v_t0))
            fr.material_index = 0

            # Linear warm cove LED strip tucked under nosing overhang
            vl0 = bm.verts.new((pts_led_in[i][0], pts_led_in[i][1], z_top - 0.045))
            vl1 = bm.verts.new((pts_led_in[i + 1][0], pts_led_in[i + 1][1], z_top - 0.045))
            fc_l = bm.faces.new((vl0, vl1, v_t1, v_t0))
            fc_l.material_index = 2
            # Vertical glowing lip face
            v_ltop0 = bm.verts.new((pts_led_out[i][0], pts_led_out[i][1], z_top))
            v_ltop1 = bm.verts.new((pts_led_out[i + 1][0], pts_led_out[i + 1][1], z_top))
            fc_lv = bm.faces.new((v_t0, v_t1, v_ltop1, v_ltop0))
            fc_lv.material_index = 2

    # B. Inboard Plaza Stepped Terraces (Western & Southern Promenade approach stairs with cove LEDs)
    terrace_runs = [
        [(-240.0, -115.0), (-140.0, -115.5), (-68.0, -115.8)],
        [(+28.0, -118.5), (+66.0, -118.5), (+104.0, -124.0)],
    ]
    for run in terrace_runs:
        for st in range(3):
            z_st = 0.06 + (st + 1) * 0.13
            off_y = st * 0.72
            pts_st = [(px, py + off_y) for px, py in run]
            _add_extruded_strip(bm, pts_st, 0.38, lambda x, y, i, z=z_st: z, lambda x, y, i, z=z_st: z - 0.14, mat_top=1, mat_side=0)
            pts_led = [(px, py + off_y - 0.36) for px, py in run]
            _add_extruded_strip(bm, pts_led, 0.04, lambda x, y, i, z=z_st: z - 0.03, lambda x, y, i, z=z_st: z - 0.075, mat_top=2, mat_side=2)

    # C. Northern Grand Granite Staircase (X=-26..+78, Y=136.5->113.5), Terrace (Z=+3.10m),
    # South Slope to Tower Plaza, Accessible Zigzag Ramp & Tactile Sidewalk (3080a6bf.jpg)
    x_st0, x_st1 = -26.0, 78.0
    st_w = x_st1 - x_st0
    st_cx = 0.5 * (x_st0 + x_st1)
    y_bot_st, y_top_st = 136.5, 113.5
    z_bot_st, z_top_st = 0.12, 3.10
    n_steps = 22
    step_d = (y_bot_st - y_top_st) / n_steps
    step_h = (z_top_st - z_bot_st) / n_steps

    # 1. Vysotnaya South Granite Sidewalk + Road Curb + Yellow Tactile Strip (X=-32..+112, strictly south of vys_south asphalt edge)
    sw_pts = [(-32.0, 140.75), (21.84, 141.55), (90.28, 142.78), (112.0, 143.02)]
    sw_poly = [(-32.0, 136.5), (112.0, 136.5), (112.0, 143.02), (90.28, 142.78), (21.84, 141.55), (-32.0, 140.75)]
    _add_polygon_slab(bm, _ensure_ccw(sw_poly), z_top=0.12, z_bot=0.02, mat_top=1, mat_side=0, cap_bot=False)
    _add_extruded_strip(bm, sw_pts, 0.14, lambda x, y, i: 0.20, lambda x, y, i: 0.04, mat_top=0, mat_side=0)
    _add_box_prim(bm, (36.0, 141.35, 0.128), (36.0, 0.62, 0.016), yaw=0.018, mat_index=5)
    for tx_rib in range(19, 54, 2):
        _add_box_prim(bm, (float(tx_rib), 141.35 + (tx_rib - 36.0) * 0.018, 0.138), (0.08, 0.58, 0.008), yaw=0.018, mat_index=0)

    # 2. 22 Granite Steps (dark recessed risers + overhanging light-grey granite treads)
    for sk in range(n_steps):
        y_front = y_bot_st - sk * step_d
        y_mid_step = y_front - step_d * 0.5
        z_tread = z_bot_st + (sk + 1) * step_h
        _add_box_prim(bm, (st_cx, y_mid_step - 0.02, 0.5 * (0.02 + z_tread - 0.045)), (st_w, step_d - 0.02, z_tread - 0.065), mat_index=0)
        _add_box_prim(bm, (st_cx, y_mid_step + 0.015, z_tread - 0.022), (st_w, step_d + 0.04, 0.045), mat_index=1)

    # 3. 4 Parallel Brushed-Stainless Double Handrail Flights (X = -18, +8, +32, +58)
    for hx in (-18.0, 8.0, 32.0, 58.0):
        for sk_p in (0, 4, 8, 12, 16, 20, 22):
            py_p = y_bot_st - sk_p * step_d + 0.15
            pz_p = z_bot_st + sk_p * step_h
            _add_strut(bm, (hx, py_p, pz_p), (hx, py_p, pz_p + 0.96), radius=0.030, segments=6, mat_index=3)
        p_b = (hx, y_bot_st + 0.25, z_bot_st)
        p_t = (hx, y_top_st - 0.15, z_top_st)
        _add_strut(bm, (p_b[0], p_b[1], p_b[2] + 0.96), (p_t[0], p_t[1], p_t[2] + 0.96), radius=0.028, segments=8, mat_index=3)
        _add_strut(bm, (p_b[0], p_b[1], p_b[2] + 0.56), (p_t[0], p_t[1], p_t[2] + 0.56), radius=0.020, segments=6, mat_index=3)

    # 4. Upper Stylobate Terrace (Z=+3.10m, Y=102..113.5 west/center; Y=104.3..113.5 east clear of EP maxY=104.19)
    _add_box_prim(bm, (0.5 * (-26.0 + 45.5), 0.5 * (102.0 + 113.5), 1.56), (71.5, 11.5, 3.08), mat_index=1)
    _add_box_prim(bm, (0.5 * (45.5 + 78.0), 0.5 * (104.3 + 113.5), 1.56), (32.5, 9.2, 3.08), mat_index=1)
    _add_box_prim(bm, (-26.25, 0.5 * (102.0 + 136.5), 1.60), (0.50, 34.5, 3.16), mat_index=0)
    _add_box_prim(bm, (78.20, 0.5 * (104.3 + 113.5), 1.60), (0.40, 9.2, 3.16), mat_index=0)

    # Glass & Stainless Brow Balustrade along East Wing terrace edge (X=+45.5..+78.0, Y=113.4, matching 3080a6bf.jpg left)
    _add_box_prim(bm, (0.5 * (45.5 + 78.0), 113.4, z_top_st + 0.52), (32.2, 0.05, 1.00), mat_index=4)
    _add_strut(bm, (45.5, 113.4, z_top_st + 1.04), (78.0, 113.4, z_top_st + 1.04), radius=0.032, segments=6, mat_index=3)
    for gx_b in range(46, 79, 4):
        _add_strut(bm, (float(gx_b), 113.4, z_top_st), (float(gx_b), 113.4, z_top_st + 1.04), radius=0.028, segments=6, mat_index=3)

    # 5. Smooth Southern Cascade / Slope back down to Tower Plaza (X=-26..+45.5, Y=102.0 -> 52.0, Z=3.10 -> 0.08m)
    n_sl = 10
    y_sl0, y_sl1 = 102.0, 52.0
    for iseg in range(n_sl):
        t0, t1 = iseg / n_sl, (iseg + 1) / n_sl
        ya = y_sl0 + t0 * (y_sl1 - y_sl0)
        yb = y_sl0 + t1 * (y_sl1 - y_sl0)
        za = z_top_st - (z_top_st - 0.08) * (0.5 - 0.5 * math.cos(math.pi * t0))
        zb = z_top_st - (z_top_st - 0.08) * (0.5 - 0.5 * math.cos(math.pi * t1))
        v0 = bm.verts.new((-26.0, ya, za))
        v1 = bm.verts.new((45.5, ya, za))
        v2 = bm.verts.new((45.5, yb, zb))
        v3 = bm.verts.new((-26.0, yb, zb))
        bm.faces.new((v0, v1, v2, v3)).material_index = 1
        for xs_side in (-26.0, 45.5):
            vb0 = bm.verts.new((xs_side, ya, 0.02))
            vb1 = bm.verts.new((xs_side, yb, 0.02))
            vt0 = bm.verts.new((xs_side, ya, za))
            vt1 = bm.verts.new((xs_side, yb, zb))
            bm.faces.new((vb0, vb1, vt1, vt0) if xs_side < 0.0 else (vb1, vb0, vt0, vt1)).material_index = 0

    # 6. Accessible Zigzag Switchback Ramp East of Staircase (X=+78..+102, Y=113.5..136.5, Z=+0.12 -> +3.10m)
    _add_box_prim(bm, (100.5, 124.0, 0.81), (4.0, 9.0, 1.60), mat_index=0)
    _add_box_prim(bm, (100.5, 124.0, 1.60), (4.0, 9.0, 0.06), mat_index=1)
    for (p0_r, p1_r) in (
        ((78.0, 133.5, 0.12), (98.5, 126.5, 1.61)),
        ((98.5, 121.0, 1.61), (78.0, 115.0, 3.10)),
    ):
        dx_r, dy_r = p1_r[0] - p0_r[0], p1_r[1] - p0_r[1]
        ln_r = max(1e-4, math.hypot(dx_r, dy_r))
        nx_r, ny_r = -dy_r / ln_r, dx_r / ln_r
        for side_off in (-1.35, +1.35):
            _add_strut(bm, (p0_r[0] + nx_r * side_off, p0_r[1] + ny_r * side_off, p0_r[2] + 0.94), (p1_r[0] + nx_r * side_off, p1_r[1] + ny_r * side_off, p1_r[2] + 0.94), radius=0.026, segments=6, mat_index=3)
            for t_post in (0.0, 0.33, 0.67, 1.0):
                px_p = p0_r[0] + t_post * dx_r + nx_r * side_off
                py_p = p0_r[1] + t_post * dy_r + ny_r * side_off
                pz_p = p0_r[2] + t_post * (p1_r[2] - p0_r[2])
                _add_strut(bm, (px_p, py_p, pz_p), (px_p, py_p, pz_p + 0.94), radius=0.026, segments=6, mat_index=3)
        va0 = bm.verts.new((p0_r[0] - nx_r * 1.35, p0_r[1] - ny_r * 1.35, p0_r[2]))
        va1 = bm.verts.new((p0_r[0] + nx_r * 1.35, p0_r[1] + ny_r * 1.35, p0_r[2]))
        vb1 = bm.verts.new((p1_r[0] + nx_r * 1.35, p1_r[1] + ny_r * 1.35, p1_r[2]))
        vb0 = bm.verts.new((p1_r[0] - nx_r * 1.35, p1_r[1] - ny_r * 1.35, p1_r[2]))
        bm.faces.new((va0, va1, vb1, vb0)).material_index = 1
        for side_s in (-1.35, +1.35):
            _add_box_prim(
                bm,
                (0.5 * (p0_r[0] + p1_r[0]) + nx_r * side_s, 0.5 * (p0_r[1] + p1_r[1]) + ny_r * side_s, 0.5 * (0.02 + min(p0_r[2], p1_r[2]))),
                (ln_r, 0.24, max(0.20, min(p0_r[2], p1_r[2]))),
                yaw=math.atan2(dy_r, dx_r),
                mat_index=0,
            )

    return _finalize_bmesh_obj(
        bm,
        "Mesh_Lakhta_Promenade_Waterfront_Steps",
        "Lakhta_Promenade_Waterfront_Steps",
        parent_col,
        [mat_step_dark, mat_step_tread, mat_cove_led, mat_steel, mat_glass, mat_tactile_yellow],
        stage=3,
        uv_scale=0.25,
    )


def _build_promenade_furniture_bikelane_lamps(parent_col, mats):
    mat_bike = _resolve_mat(
        mats, ["road_asphalt"],
        "Fallback_Bike_Lane_Asphalt", (0.14, 0.10, 0.11, 1.0), roughness=0.68,
    )
    mat_white = _resolve_mat(
        mats, ["crosswalk_white_paint", "visitor_white_sculpt", "podium"],
        "Fallback_Bike_Line_White", (0.88, 0.88, 0.89, 1.0), roughness=0.45,
    )
    mat_granite = _resolve_mat(
        mats, ["waterfront_granite", "promenade_granite"],
        "Fallback_Bench_Granite", (0.34, 0.35, 0.37, 1.0), roughness=0.45,
    )
    mat_wood = _resolve_mat(
        mats, ["visitor_wood_slat", "visitor_oak_treads"],
        "Fallback_Bench_Timber", (0.42, 0.25, 0.13, 1.0), roughness=0.58,
    )
    mat_pole = _resolve_mat(
        mats, ["mullion", "crane_dark"],
        "Fallback_Promenade_Pole", (0.09, 0.10, 0.11, 1.0), metallic=0.80, roughness=0.35,
    )
    mat_lamp = _resolve_mat(
        mats, ["street_lamp_warm", "waterfront_step_cove_led"],
        "Fallback_Promenade_Lamp_Warm", (1.0, 0.82, 0.48, 1.0),
        emission_color=(1.0, 0.80, 0.45, 1.0), emission_strength=12.0,
    )
    mat_glass = _resolve_mat(
        mats, ["atrium_clear_glass", "glass"],
        "Fallback_Shelter_Glass", (0.62, 0.78, 0.86, 1.0), roughness=0.06, alpha=0.40,
    )
    mat_tactile_yellow = _resolve_mat(
        mats, ["visitor_tactile_yellow"],
        "Fallback_Bin_Rim_Yellow", (0.92, 0.74, 0.08, 1.0), roughness=0.45,
    )
    mat_bin_concrete = (mats.get("exposed_aggregate_concrete") if mats else None) or bpy.data.materials.get("Mat_Exposed_Aggregate_Concrete")
    if mat_bin_concrete is None:
        mat_bin_concrete = bpy.data.materials.new("Mat_Exposed_Aggregate_Concrete")
        mat_bin_concrete.use_nodes = True
        nt_bc = mat_bin_concrete.node_tree
        nt_bc.nodes.clear()
        out_bc = nt_bc.nodes.new("ShaderNodeOutputMaterial")
        bsdf_bc = nt_bc.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf_bc.inputs["Roughness"].default_value = 0.84
        tex_c = nt_bc.nodes.new("ShaderNodeTexCoord")
        n_fine = nt_bc.nodes.new("ShaderNodeTexNoise")
        n_fine.inputs["Scale"].default_value = 140.0
        n_fine.inputs["Detail"].default_value = 10.0
        n_fine.inputs["Roughness"].default_value = 0.72
        ramp_bc = nt_bc.nodes.new("ShaderNodeValToRGB")
        ramp_bc.color_ramp.elements[0].position = 0.25
        ramp_bc.color_ramp.elements[0].color = (0.34, 0.35, 0.36, 1.0)
        ramp_bc.color_ramp.elements[1].position = 0.78
        ramp_bc.color_ramp.elements[1].color = (0.48, 0.49, 0.50, 1.0)
        bump_bc = nt_bc.nodes.new("ShaderNodeBump")
        bump_bc.inputs["Strength"].default_value = 0.22
        bump_bc.inputs["Distance"].default_value = 0.006
        nt_bc.links.new(tex_c.outputs["Object"], n_fine.inputs["Vector"])
        nt_bc.links.new(n_fine.outputs["Fac"], ramp_bc.inputs["Fac"])
        nt_bc.links.new(ramp_bc.outputs["Color"], bsdf_bc.inputs["Base Color"])
        nt_bc.links.new(n_fine.outputs["Fac"], bump_bc.inputs["Height"])
        nt_bc.links.new(bump_bc.outputs["Normal"], bsdf_bc.inputs["Normal"])
        nt_bc.links.new(bsdf_bc.outputs["BSDF"], out_bc.inputs["Surface"])

    bm = bmesh.new()

    # 1. Surveyed OSM Bike Lane (way/1282235648 -> 1102926407 -> 1282235672 -> 1282235673)
    bike_pts = _resample_polyline(CYCLEWAY_MAIN, step=8.0)
    _add_extruded_strip(bm, bike_pts, 1.15, lambda x, y, i: 0.068, lambda x, y, i: 0.045, mat_top=0, mat_side=2)
    _add_dashed_line(bm, bike_pts, width=0.10, z_fn=lambda x, y: 0.073, dash_len=2.2, gap_len=2.8, mat_index=1)

    # 2. Architectural Granite & Timber Promenade Benches along Waterfront & Amphitheater Wings
    bench_specs = []
    # West/South Waterfront benches along Y=-128.4m (cleanly south of bike lane Y=-126.2m)
    for bx in range(-232, -52, 16):
        bench_specs.append((float(bx), -128.4, 0.0))
    # South-East Waterfront benches along Y=-128..-155
    for bx, by, ang in [(28.0, -128.0, 0.0), (46.0, -128.0, 0.0), (64.0, -128.0, 0.0),
                        (82.0, -128.0, 0.0), (100.0, -134.0, -0.30), (122.0, -144.0, -0.32),
                        (168.0, -158.0, 0.55), (186.0, -148.0, 0.72), (199.0, -124.0, 1.55),
                        (202.0, -90.0, 1.55), (204.0, -52.0, 1.55), (206.0, -14.0, 1.55),
                        (208.0, 24.0, 1.55), (210.0, 62.0, 1.52)]:
        bench_specs.append((bx, by, ang))

    for bx, by, ang in bench_specs:
        # Granite plinth base
        _add_box_prim(bm, (bx, by, 0.24), (3.2, 0.62, 0.36), yaw=ang, mat_index=2)
        # Timber top slat deck
        _add_box_prim(bm, (bx, by, 0.45), (3.16, 0.56, 0.07), yaw=ang, mat_index=3)

    # 3. Sleek Warm Promenade Light Poles along South, West & East Cape Waterfront
    lamp_pts = _resample_polyline(WATERFRONT_STEP_POLY, step=18.5)
    for i, (lx, ly) in enumerate(lamp_pts):
        p_prev = lamp_pts[max(0, i - 1)]
        p_next = lamp_pts[min(len(lamp_pts) - 1, i + 1)]
        dx, dy = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
        ln = max(1e-4, math.hypot(dx, dy))
        nx, ny = -dy / ln, dx / ln
        px, py = lx + nx * 2.4, ly + ny * 2.4
        if not _point_in_poly(px, py, PENINSULA_PLAZA_OUTER_CCW):
            continue
        # Tapered dark pole (H=5.2m)
        _add_strut(bm, (px, py, 0.04), (px, py, 5.20), radius=0.095, r_top=0.055, segments=6, mat_index=4)
        # Cantilever arm & warm luminaire
        arm_dx, arm_dy = -nx * 1.1, -ny * 1.1
        _add_strut(bm, (px, py, 5.05), (px + arm_dx, py + arm_dy, 5.35), radius=0.045, r_top=0.038, segments=5, mat_index=4)
        _add_box_prim(bm, (px + arm_dx, py + arm_dy, 5.32), (0.65, 0.24, 0.09), yaw=math.atan2(arm_dy, arm_dx), mat_index=5)

    # 4. Flagship Bus Shelter "Лахта Центр" on Vysotnaya South Sidewalk ((36.0, 139.6, Z=0.12m), 3080a6bf.jpg)
    bs_x, bs_y, bs_z, bs_yaw = 36.0, 139.6, 0.12, 0.018
    ux_s, uy_s = math.cos(bs_yaw), math.sin(bs_yaw)
    nx_s, ny_s = -uy_s, ux_s
    _add_box_prim(bm, (bs_x, bs_y, bs_z + 2.58), (6.4, 2.0, 0.06), yaw=bs_yaw, mat_index=6)
    _add_box_prim(bm, (bs_x, bs_y + 1.0, bs_z + 2.58), (6.5, 0.10, 0.12), yaw=bs_yaw, mat_index=4)
    _add_box_prim(bm, (bs_x, bs_y - 1.0, bs_z + 2.58), (6.5, 0.10, 0.12), yaw=bs_yaw, mat_index=4)
    for su_e in (-3.2, +3.2):
        _add_box_prim(bm, (bs_x + ux_s * su_e, bs_y + uy_s * su_e, bs_z + 2.58), (0.10, 2.08, 0.12), yaw=bs_yaw, mat_index=4)
    for su_p in (-2.9, 0.0, +2.9):
        px_b = bs_x + ux_s * su_p - nx_s * 0.85
        py_b = bs_y + uy_s * su_p - ny_s * 0.85
        _add_strut(bm, (px_b, py_b, bs_z), (px_b, py_b, bs_z + 2.58), radius=0.055, segments=6, mat_index=4)
        _add_strut(bm, (px_b, py_b, bs_z + 2.52), (px_b + nx_s * 1.85, py_b + ny_s * 1.85, bs_z + 2.58), radius=0.045, segments=6, mat_index=4)
    _add_box_prim(bm, (bs_x - nx_s * 0.85, bs_y - ny_s * 0.85, bs_z + 1.35), (5.8, 0.04, 2.25), yaw=bs_yaw, mat_index=6)
    for hz in (0.98, 2.48):
        _add_box_prim(bm, (bs_x - nx_s * 0.85, bs_y - ny_s * 0.85, bs_z + hz), (5.85, 0.07, 0.06), yaw=bs_yaw, mat_index=4)
    _add_box_prim(bm, (bs_x - ux_s * 0.4 - nx_s * 0.42, bs_y - uy_s * 0.4 - ny_s * 0.42, bs_z + 0.48), (3.8, 0.48, 0.07), yaw=bs_yaw, mat_index=3)
    _add_box_prim(bm, (bs_x - ux_s * 0.4 - nx_s * 0.68, bs_y - uy_s * 0.4 - ny_s * 0.68, bs_z + 0.84), (3.8, 0.07, 0.24), yaw=bs_yaw, mat_index=3)
    for leg_u in (-1.9, -0.4, +1.1):
        lx_b = bs_x + ux_s * leg_u - nx_s * 0.42
        ly_b = bs_y + uy_s * leg_u - ny_s * 0.42
        _add_strut(bm, (lx_b, ly_b, bs_z), (lx_b, ly_b, bs_z + 0.48), radius=0.035, segments=6, mat_index=4)
    for bin_u in (-4.1, +4.0):
        bx_t = bs_x + ux_s * bin_u + nx_s * 0.25
        by_t = bs_y + uy_s * bin_u + ny_s * 0.25
        # Fine-grain matte exposed-aggregate concrete street bin (3080a6bf.jpg: recessed kick-base, beveled drum, dark void, matte yellow rim)
        _add_strut(bm, (bx_t, by_t, bs_z), (bx_t, by_t, bs_z + 0.05), radius=0.22, segments=24, mat_index=4)
        _add_strut(bm, (bx_t, by_t, bs_z + 0.05), (bx_t, by_t, bs_z + 0.68), radius=0.25, r_top=0.25, segments=24, mat_index=8)
        _add_strut(bm, (bx_t, by_t, bs_z + 0.68), (bx_t, by_t, bs_z + 0.72), radius=0.25, r_top=0.232, segments=24, mat_index=8)
        _add_strut(bm, (bx_t, by_t, bs_z + 0.71), (bx_t, by_t, bs_z + 0.765), radius=0.235, r_top=0.235, segments=24, mat_index=7)
        _add_strut(bm, (bx_t, by_t, bs_z + 0.72), (bx_t, by_t, bs_z + 0.768), radius=0.185, r_top=0.185, segments=20, mat_index=4)

    return _finalize_bmesh_obj(
        bm,
        "Mesh_Lakhta_Promenade_Furniture_And_Lighting",
        "Lakhta_Promenade_Furniture_And_Lighting",
        parent_col,
        [mat_bike, mat_white, mat_granite, mat_wood, mat_pole, mat_lamp, mat_glass, mat_tactile_yellow, mat_bin_concrete],
        stage=3,
        uv_scale=0.25,
    )


# ==============================================================================
# 2. SE Circular Roundabout, Cape Hairpin Loop, Vysotnaya & Three Bridges
# ==============================================================================

def _build_cape_roads_and_roundabout(parent_col, mats, osm_data=None):
    mat_asphalt = _resolve_mat(
        mats, ["road_asphalt"],
        "Fallback_Road_Asphalt", (0.08, 0.085, 0.095, 1.0), roughness=0.72,
    )
    mat_curb = _resolve_mat(
        mats, ["waterfront_granite", "promenade_granite"],
        "Fallback_Road_Granite_Curb", (0.36, 0.37, 0.39, 1.0), roughness=0.48,
    )
    mat_lawn = _resolve_mat(
        mats, ["promenade_lawn", "mainland"],
        "Fallback_Roundabout_Lawn", (0.14, 0.30, 0.10, 1.0), roughness=0.82,
    )
    mat_white = _resolve_mat(
        mats, ["crosswalk_white_paint", "visitor_white_sculpt", "podium"],
        "Fallback_Road_Mark_White", (0.90, 0.90, 0.91, 1.0), roughness=0.42,
    )
    mat_metal = _resolve_mat(
        mats, ["brushed_stainless", "steel_columns", "podium"],
        "Fallback_Triumph_Column", (0.72, 0.70, 0.66, 1.0), metallic=0.85, roughness=0.24,
    )
    mat_lamp = _resolve_mat(
        mats, ["street_lamp_warm"],
        "Fallback_Cape_Lamp_Warm", (1.0, 0.80, 0.45, 1.0),
        emission_color=(1.0, 0.78, 0.42, 1.0), emission_strength=12.0,
    )
    mat_travertine = _resolve_mat(
        mats, ["travertine_warm", "primorsky_porcelain_cream"],
        "Fallback_Monument_Travertine", (0.76, 0.72, 0.65, 1.0), roughness=0.62,
    )
    mat_dark = _resolve_mat(
        mats, ["mullion", "crane_dark"],
        "Fallback_Guardrail_Steel", (0.28, 0.30, 0.33, 1.0), metallic=0.68, roughness=0.42,
    )
    mat_sign_yellow = _resolve_mat(
        mats, ["visitor_tactile_yellow"],
        "Fallback_Sign_Yellow", (0.94, 0.74, 0.06, 1.0), roughness=0.35,
    )
    mat_sign_blue = _resolve_mat(
        mats, ["exhibition_cobalt_blue", "acs_blue"],
        "Fallback_Sign_Blue", (0.04, 0.22, 0.58, 1.0), roughness=0.35,
    )
    # Sprint 41 appended slots (10..14) for Russian 5.19.1 neon-yellow ped signs, Nordic birches & spirea drifts
    mat_ped_neon = _resolve_mat(
        mats, ["spb_ped_sign_neonyellow", "visitor_tactile_yellow"],
        "Fallback_SPB_Ped_NeonYellow", (0.85, 0.96, 0.04, 1.0), roughness=0.32,
    )
    mat_birch_bark = _resolve_mat(
        mats, ["nordic_birch_bark", "visitor_tree_bark"],
        "Fallback_Cape_Nordic_Birch_Bark", (0.84, 0.83, 0.80, 1.0), roughness=0.72,
    )
    mat_fol_birch = _resolve_mat(
        mats, ["baltic_birch_foliage", "promenade_lawn"],
        "Fallback_Cape_Birch_Foliage", (0.16, 0.30, 0.11, 1.0), roughness=0.58,
    )
    mat_fol_spirea = _resolve_mat(
        mats, ["baltic_pine_foliage", "baltic_birch_foliage"],
        "Fallback_Cape_Spirea_Foliage", (0.12, 0.24, 0.09, 1.0), roughness=0.64,
    )
    mat_spirea_blossom = _resolve_mat(
        mats, ["visitor_white_sculpt", "travertine_warm"],
        "Fallback_Cape_Spirea_Blossom", (0.86, 0.85, 0.82, 1.0), roughness=0.68,
    )

    bm = bmesh.new()

    # 1. SE Circular Roundabout (OSM way/336145577 + 1538992546: center=(164.5, 159.25), R_mid=30.2m, r_in=25.4m, r_out=34.8m)
    rcx, rcy = 164.5, 159.25
    r_in, r_out = 25.4, 34.8
    n_r = 64
    ring_in = [(rcx + r_in * math.cos(2.0 * math.pi * k / n_r), rcy + r_in * math.sin(2.0 * math.pi * k / n_r)) for k in range(n_r)]
    ring_out = [(rcx + r_out * math.cos(2.0 * math.pi * k / n_r), rcy + r_out * math.sin(2.0 * math.pi * k / n_r)) for k in range(n_r)]
    _add_polygon_slab(bm, ring_out, z_top=0.076, z_bot=-0.02, holes_cw=[list(reversed(ring_in))], mat_top=0, mat_side=1)

    # Central landscaped mounded green island + 4-pointed compass-rose granite star ("роза ветров") + raised curbs
    v_ctr = bm.verts.new((rcx, rcy, 0.56))
    v_isl = [bm.verts.new((p[0], p[1], 0.22)) for p in ring_in]
    for k in range(n_r):
        kn = (k + 1) % n_r
        fc = bm.faces.new((v_isl[k], v_isl[kn], v_ctr))
        fc.material_index = 2
        fc.smooth = True
    _add_extruded_strip(bm, ring_in + [ring_in[0]], 0.28, lambda x, y, i: 0.24, lambda x, y, i: 0.05, mat_top=1, mat_side=1, cap_ends=False)
    _add_extruded_strip(bm, ring_out + [ring_out[0]], 0.26, lambda x, y, i: 0.16, lambda x, y, i: 0.04, mat_top=1, mat_side=1, cap_ends=False)

    # Granite compass-rose / 4-pointed star on central green island + inner footpath ring + central medallion
    def _island_z(r):
        return 0.56 - min(1.0, r / r_in) * 0.34 + 0.025

    n_med = 24
    med_verts = [
        bm.verts.new((rcx + 5.8 * math.cos(2.0 * math.pi * k / n_med), rcy + 5.8 * math.sin(2.0 * math.pi * k / n_med), _island_z(5.8)))
        for k in range(n_med)
    ]
    v_med_c = bm.verts.new((rcx, rcy, _island_z(0.0)))
    for k in range(n_med):
        bm.faces.new((med_verts[k], med_verts[(k + 1) % n_med], v_med_c)).material_index = 1

    for r_ring_i, hw_ri, mat_ri in ((14.5, 0.75, 1),):
        ring_walk = [(rcx + r_ring_i * math.cos(2.0 * math.pi * k / 32), rcy + r_ring_i * math.sin(2.0 * math.pi * k / 32)) for k in range(33)]
        _add_extruded_strip(bm, ring_walk, hw_ri, lambda x, y, i: _island_z(r_ring_i), lambda x, y, i: _island_z(r_ring_i) - 0.12, mat_top=mat_ri, mat_side=1, cap_ends=False)

    for ray_i in range(8):
        ang_r = math.radians(ray_i * 45.0)
        is_primary = (ray_i % 2 == 0)
        r_tip = 24.8 if is_primary else 17.5
        hw_base = 2.6 if is_primary else 1.5
        mat_ray = 3 if is_primary else 1
        ca, sa = math.cos(ang_r), math.sin(ang_r)
        na, nb = -sa, ca
        vb0 = bm.verts.new((rcx + ca * 4.5 - na * hw_base, rcy + sa * 4.5 - nb * hw_base, _island_z(4.5)))
        vb1 = bm.verts.new((rcx + ca * 4.5 + na * hw_base, rcy + sa * 4.5 + nb * hw_base, _island_z(4.5)))
        vt = bm.verts.new((rcx + ca * r_tip, rcy + sa * r_tip, _island_z(r_tip)))
        bm.faces.new((vb0, vb1, vt)).material_index = mat_ray

    # Roundabout dashed lane ring (R_mid = 30.2m)
    ring_mid = [(rcx + 30.2 * math.cos(2.0 * math.pi * k / n_r), rcy + 30.2 * math.sin(2.0 * math.pi * k / n_r)) for k in range(n_r + 1)]
    _add_dashed_line(bm, ring_mid, width=0.14, z_fn=lambda x, y: 0.083, dash_len=2.4, gap_len=2.6, mat_index=3)

    # node/13373848920 Classical Monumental Tower-Pedestal "Триумфальный столб" @ (162.95, 161.09) (~16.55m, 7a5c2e7d.jpg)
    tx_c, ty_c = 162.95, 161.09
    # 6-course chamfered octagonal stepped stone plinth w/ horizontal shadow reveals & moulded plinth cornice (Z=0.25..5.35m)
    for z0_t, z1_t, rad_t, mat_t in (
        (0.25, 1.10, 6.30, 1),
        (1.10, 1.95, 5.90, 6),
        (1.95, 2.80, 5.50, 6),
        (2.80, 3.65, 5.10, 6),
        (3.65, 4.45, 4.72, 6),
        (4.45, 5.05, 4.40, 1),
        (5.05, 5.35, 4.68, 1),
    ):
        _add_strut(bm, (tx_c, ty_c, z0_t), (tx_c, ty_c, z1_t), radius=rad_t, segments=8, mat_index=mat_t)
    # Recessed West entrance doorway w/ stone jambs, lintel pediment & 2 steps
    _add_box_prim(bm, (tx_c - 5.15, ty_c, 0.52), (1.20, 2.60, 0.50), mat_index=1)
    _add_box_prim(bm, (tx_c - 4.70, ty_c, 2.25), (0.65, 1.65, 2.55), mat_index=7)
    _add_box_prim(bm, (tx_c - 4.95, ty_c - 0.98, 2.25), (0.36, 0.34, 2.75), mat_index=1)
    _add_box_prim(bm, (tx_c - 4.95, ty_c + 0.98, 2.25), (0.36, 0.34, 2.75), mat_index=1)
    _add_box_prim(bm, (tx_c - 4.98, ty_c, 3.72), (0.48, 2.50, 0.36), mat_index=1)

    # Recessed dark inner masonry core (5.40x5.40m) providing TRUE 0.60m deep shadow embrasures behind all 4 windows
    _add_box_prim(bm, (tx_c, ty_c, 9.60), (5.40, 5.40, 8.50), mat_index=7)
    # Outer 0.60m-thick solid ashlar masonry walls (lower spandrel Z=5.35..8.55, upper spandrel Z=11.35..13.85)
    _add_box_prim(bm, (tx_c, ty_c, 6.95), (6.60, 6.60, 3.20), mat_index=6)
    _add_box_prim(bm, (tx_c, ty_c, 12.60), (6.60, 6.60, 2.50), mat_index=6)
    # 4 Solid corner masonry piers & stepped pilasters framing the 2.30m wide window cavities (Z=8.55..11.35m)
    for sx_c in (-1.0, +1.0):
        for sy_c in (-1.0, +1.0):
            _add_box_prim(bm, (tx_c + sx_c * 2.225, ty_c + sy_c * 2.225, 9.95), (2.15, 2.15, 2.80), mat_index=6)
            # Stepped granite corner buttress pilaster + base pedestal + classical capital
            _add_box_prim(bm, (tx_c + sx_c * 3.16, ty_c + sy_c * 3.16, 9.60), (0.98, 0.98, 8.50), mat_index=1)
            _add_box_prim(bm, (tx_c + sx_c * 3.22, ty_c + sy_c * 3.22, 5.65), (1.16, 1.16, 0.60), mat_index=1)
            _add_box_prim(bm, (tx_c + sx_c * 3.22, ty_c + sy_c * 3.22, 13.52), (1.18, 1.18, 0.56), mat_index=1)

    # 12 Horizontal rusticated ashlar block reveal courses around the shaft (broken cleanly at window cavities)
    for rz_c in (5.95, 6.55, 7.15, 7.75, 8.35, 11.60, 12.20, 12.80, 13.35):
        _add_box_prim(bm, (tx_c, ty_c, rz_c), (6.72, 6.72, 0.14), mat_index=6)

    # Deeply recessed octagonal window embrasures (0.60m deep!) on all 4 cardinal faces w/ projecting stone sills & cross-mullions
    for ang_f in (0.0, math.pi * 0.5, math.pi, math.pi * 1.5):
        cf, sf = math.cos(ang_f), math.sin(ang_f)
        nf_x, nf_y = -sf, cf
        ox, oy = tx_c + cf * 3.00, ty_c + sf * 3.00
        # 4 Diagonal chamfered corner masonry blocks turning the 2.30x2.80m cavity into a deep recessed octagon
        for su_ch in (-1.0, +1.0):
            for sz_ch in (-1.0, +1.0):
                _add_box_prim(
                    bm,
                    (ox + nf_x * (su_ch * 0.95), oy + nf_y * (su_ch * 0.95), 9.95 + sz_ch * 1.12),
                    (0.58, 0.65, 0.65),
                    yaw=ang_f,
                    mat_index=6,
                )
        # Deep projecting classical stone window sill + twin stone console brackets
        _add_box_prim(bm, (tx_c + cf * 3.28, ty_c + sf * 3.28, 8.48), (0.76, 2.75, 0.22), yaw=ang_f, mat_index=1)
        for su_br in (-0.95, +0.95):
            _add_box_prim(bm, (tx_c + cf * 3.44 + nf_x * su_br, ty_c + sf * 3.44 + nf_y * su_br, 8.20), (0.32, 0.26, 0.36), yaw=ang_f, mat_index=1)
        # Outer moulded octagonal stone architrave trim + deeply recessed dark steel cross-mullions & inner ring
        for oi in range(8):
            a0 = oi * (math.pi * 0.25) + math.pi * 0.125
            a1 = (oi + 1) * (math.pi * 0.25) + math.pi * 0.125
            p0_o = (tx_c + cf * 3.36 + nf_x * (1.26 * math.cos(a0)), ty_c + sf * 3.36 + nf_y * (1.26 * math.cos(a0)), 9.95 + 1.32 * math.sin(a0))
            p1_o = (tx_c + cf * 3.36 + nf_x * (1.26 * math.cos(a1)), ty_c + sf * 3.36 + nf_y * (1.26 * math.cos(a1)), 9.95 + 1.32 * math.sin(a1))
            _add_strut(bm, p0_o, p1_o, radius=0.14, segments=6, mat_index=1)
            # Inner dark steel octagon frame recessed 0.42m inside the embrasure
            p0_i = (tx_c + cf * 2.88 + nf_x * (0.96 * math.cos(a0)), ty_c + sf * 2.88 + nf_y * (0.96 * math.cos(a0)), 9.95 + 1.02 * math.sin(a0))
            p1_i = (tx_c + cf * 2.88 + nf_x * (0.96 * math.cos(a1)), ty_c + sf * 2.88 + nf_y * (0.96 * math.cos(a1)), 9.95 + 1.02 * math.sin(a1))
            _add_strut(bm, p0_i, p1_i, radius=0.045, segments=6, mat_index=4)
        # Recessed cruciform window mullions (0.42m deep inside shadow cavity)
        _add_strut(bm, (tx_c + cf * 2.88 - nf_x * 1.05, ty_c + sf * 2.88 - nf_y * 1.05, 9.95), (tx_c + cf * 2.88 + nf_x * 1.05, ty_c + sf * 2.88 + nf_y * 1.05, 9.95), radius=0.055, segments=6, mat_index=4)
        _add_strut(bm, (tx_c + cf * 2.88, ty_c + sf * 2.88, 8.85), (tx_c + cf * 2.88, ty_c + sf * 2.88, 11.05), radius=0.055, segments=6, mat_index=4)

    # Stepped classical moulded entablature, dentil frieze, overhanging cornice & attic crown (Z=13.85..16.55m)
    _add_box_prim(bm, (tx_c, ty_c, 14.00), (7.05, 7.05, 0.30), mat_index=1)
    _add_box_prim(bm, (tx_c, ty_c, 14.35), (6.80, 6.80, 0.42), mat_index=6)
    for ang_f in (0.0, math.pi * 0.5, math.pi, math.pi * 1.5):
        cf, sf = math.cos(ang_f), math.sin(ang_f)
        nf_x, nf_y = -sf, cf
        for di in range(-3, 4):
            _add_box_prim(bm, (tx_c + cf * 3.50 + nf_x * (di * 0.88), ty_c + sf * 3.50 + nf_y * (di * 0.88), 14.38), (0.28, 0.24, 0.28), yaw=ang_f, mat_index=1)
    _add_box_prim(bm, (tx_c, ty_c, 14.76), (7.90, 7.90, 0.42), mat_index=1)
    _add_box_prim(bm, (tx_c, ty_c, 15.46), (7.10, 7.10, 0.98), mat_index=6)
    for sx_c in (-3.25, +3.25):
        for sy_c in (-3.25, +3.25):
            _add_box_prim(bm, (tx_c + sx_c, ty_c + sy_c, 15.55), (0.85, 0.85, 1.15), mat_index=1)
    _add_box_prim(bm, (tx_c, ty_c, 16.12), (5.90, 5.90, 0.38), mat_index=1)
    _add_box_prim(bm, (tx_c, ty_c, 16.42), (4.30, 4.30, 0.24), mat_index=6)

    # 2. Real OSM `Воздушная улица` (N-S corridor X=123.5..133.6, Southern Teardrop Loop Y=-143.4) + Высотная ул.
    vozd_south = _catmull_rom_polyline([
        (149.6, 132.9), (160.4, 121.4), (163.3, 112.9), (160.9, 102.9),
        (155.6, 95.8), (143.2, 82.7), (134.1, 69.7), (125.8, 46.1),
        (123.5, 33.7), (123.7, 7.1), (124.2, -41.1), (124.4, -65.7),
        (124.5, -77.5), (124.7, -106.9),
    ], step=2.5)
    vozd_loop = _catmull_rom_polyline([
        (124.7, -106.9), (126.1, -120.3), (130.7, -131.6), (139.8, -141.8),
        (145.2, -143.4), (152.6, -142.3), (159.5, -135.9), (160.8, -126.7),
        (158.0, -117.9), (151.6, -108.3), (140.7, -94.0), (134.9, -77.7),
        (133.3, -64.2),
    ], step=2.5)
    vozd_north = _catmull_rom_polyline([
        (133.3, -64.2), (133.6, 6.9), (133.6, 27.7), (136.5, 43.6),
        (140.6, 56.4), (146.0, 67.8), (152.0, 76.7), (163.1, 89.4),
        (170.8, 100.4), (177.0, 112.8), (173.7, 121.1), (165.9, 129.1),
    ], step=2.5)
    roundabout_to_bridges = _catmull_rom_polyline([
        (170.03, 188.87), (195.68, 197.48), (203.91, 203.05), (211.66, 209.96),
    ], step=2.5)
    roundabout_to_proz = _catmull_rom_polyline([
        (170.03, 188.87), (175.83, 187.17), (181.17, 184.35), (191.82, 180.19),
        (203.78, 180.25), (214.47, 194.46), (221.16, 200.60),
    ], step=2.5)

    # Бобыльская ул. (N-S connector along west utility perimeter X=-645..-601, Y=0..352)
    bobylskaya_st = _catmull_rom_polyline([
        (-644.894, -0.289), (-641.422, 8.502), (-634.667, 102.043), (-630.905, 170.361),
        (-628.968, 212.988), (-627.606, 235.860), (-622.018, 302.295), (-621.315, 315.665),
        (-617.642, 325.335), (-608.286, 349.969), (-600.878, 352.085),
    ], step=6.0)

    # Высотная ул. divided dual carriageways tied cleanly to new Roundabout (164.5, 159.25)
    vys_north = _catmull_rom_polyline([
        (-629.582, 196.209), (-622.118, 192.064), (-614.917, 189.524), (-420.334, 172.400),
        (-278.256, 155.755), (-258.624, 153.516), (-118.746, 154.719), (-10.161, 155.889),
        (3.934, 156.045), (88.627, 157.181), (112.127, 157.471), (126.898, 157.215), (134.473, 156.067),
    ], step=4.0)
    vys_north_flare = _catmull_rom_polyline([
        (138.93, 175.38), (128.68, 165.76), (122.24, 160.82), (115.50, 158.10),
    ], step=2.5)
    vys_south = _catmull_rom_polyline([
        (-630.173, 184.020), (-615.230, 179.063), (-542.678, 175.297), (-420.769, 164.011),
        (-278.602, 147.600), (-264.647, 146.207), (-249.424, 141.806), (-39.116, 144.870),
        (21.841, 145.750), (90.284, 146.987), (117.520, 147.310), (133.245, 143.790), (141.038, 140.135),
    ], step=4.0)
    vys_south_flare = _catmull_rom_polyline([
        (122.50, 148.20), (128.80, 149.90), (134.93, 152.75),
    ], step=2.5)

    for road_pts, hw, z_off in (
        (vozd_south, 2.70, 0.075),
        (vozd_loop, 2.85, 0.075),
        (vozd_north, 2.70, 0.075),
        (vys_north, 4.10, 0.075),
        (vys_north_flare, 2.80, 0.073),
        (vys_south, 4.10, 0.075),
        (vys_south_flare, 2.60, 0.073),
        (bobylskaya_st, 3.80, 0.075),
    ):
        _add_extruded_strip(bm, road_pts, hw, lambda x, y, i, z0=z_off: z0, lambda x, y, i: -0.02, mat_top=0, mat_side=1)
        _add_dashed_line(bm, road_pts, width=0.14, z_fn=lambda x, y, z0=z_off: z0 + 0.007, dash_len=3.0, gap_len=3.8, mat_index=3)

    # Smooth ramp elevation from Roundabout (Z=0.076m) up to Кристальный & Прозрачный bridge decks
    n_kris_r = len(roundabout_to_bridges)
    _add_extruded_strip(
        bm, roundabout_to_bridges, 4.20,
        lambda x, y, i: 0.076 + (0.28 - 0.076) * (i / max(1, n_kris_r - 1)),
        lambda x, y, i: -0.02,
        mat_top=0, mat_side=1,
    )
    _add_dashed_line(
        bm, roundabout_to_bridges, width=0.14,
        z_fn=lambda x, y: 0.083 + (0.28 - 0.076) * max(0.0, min(1.0, (x - 170.0) / 41.7)),
        dash_len=3.0, gap_len=3.8, mat_index=3,
    )
    n_proz_r = len(roundabout_to_proz)
    _add_extruded_strip(
        bm, roundabout_to_proz, 4.00,
        lambda x, y, i: 0.076 + (0.35 - 0.076) * (i / max(1, n_proz_r - 1)),
        lambda x, y, i: -0.02,
        mat_top=0, mat_side=1,
    )
    _add_dashed_line(
        bm, roundabout_to_proz, width=0.14,
        z_fn=lambda x, y: 0.083 + (0.35 - 0.076) * max(0.0, min(1.0, (x - 170.0) / 51.1)),
        dash_len=3.0, gap_len=3.8, mat_index=3,
    )

    # Narrow landscaped green/granite median divider between Vozdushnaya carriageways (X~128.9, Y=-80..+33), gapped cleanly at Y=+7.0 crosswalk
    for div_pts in (
        [(128.9, -80.0), (128.9, -40.0), (128.65, 4.8)],
        [(128.65, 9.2), (128.55, 33.0)],
    ):
        _add_extruded_strip(bm, div_pts, 1.25, lambda x, y, i: 0.22, lambda x, y, i: 0.04, mat_top=2, mat_side=1)
    # Flush granite pedestrian crossing refuge through divider at Y=+7.0
    _add_box_prim(bm, (128.65, 7.0, 0.085), (3.6, 3.8, 0.04), mat_index=1)
    # Zebra crosswalk across both Vozdushnaya carriageways at Y=+7.0 (X=121.2..136.8) connecting Arch sidewalk to Eastern Park
    for xb_lane in (124.1, 133.6):
        for sy_off in (-1.2, -0.4, +0.4, +1.2):
            _add_box_prim(bm, (xb_lane, 7.0 + sy_off, 0.086), (4.6, 0.42, 0.018), mat_index=3)

    # Landscaped green boulevard median between Vysotnaya carriageways & north roadside verges (clear of North Harbor ramps X>=0)
    vys_median = [(-246.0, 149.3), (-118.0, 150.1), (4.0, 150.9), (112.0, 152.2)]
    _add_extruded_strip(bm, vys_median, 1.45, lambda x, y, i: 0.22, lambda x, y, i: 0.04, mat_top=2, mat_side=1)
    for verge_pts in (
        [(-242.0, 165.0), (-205.0, 164.0), (-205.0, 174.0), (-242.0, 174.0)],
        [(-185.0, 163.0), (-154.0, 163.0), (-154.0, 174.0), (-185.0, 174.0)],
        [(-122.0, 162.5), (-96.0, 162.5), (-96.0, 174.0), (-122.0, 174.0)],
        [(-36.0, 162.0), (-2.0, 162.5), (-2.0, 174.0), (-36.0, 182.0)],
    ):
        _add_polygon_slab(bm, _ensure_ccw(verge_pts), z_top=0.20, z_bot=0.04, mat_top=2, mat_side=1)

    # Clean flush granite road curbs flanking Vozdushnaya St & loop (Z=0.070 below asphalt top Z=0.075)
    for curb_pts, chw in ((vozd_south, 2.95), (vozd_loop, 3.10), (vozd_north, 2.95)):
        _add_extruded_strip(bm, curb_pts, chw, lambda x, y, i: 0.070, lambda x, y, i: -0.02, mat_top=1, mat_side=1)

    # Diamond-Lattice Grey Steel Pedestrian Guardrails along Vysotnaya St (South curb & Center Median, 7a5c2e7d.jpg)
    def _vys_south_curb_y(x):
        if x <= 21.841:
            return 144.870 + (145.750 - 144.870) * ((x - (-39.116)) / (21.841 - (-39.116))) - 4.32
        if x <= 90.284:
            return 145.750 + (146.987 - 145.750) * ((x - 21.841) / (90.284 - 21.841)) - 4.32
        return 146.987 + (147.310 - 146.987) * ((x - 90.284) / (117.520 - 90.284)) - 4.32

    def _vys_median_y(x):
        return 150.45 + 0.0115 * (x + 70.0)

    def _add_diamond_guardrail_run(x_start, x_end, y_fn, z_base, step=2.2):
        n_bays = max(1, int(round((x_end - x_start) / step)))
        dx_b = (x_end - x_start) / n_bays
        for bi in range(n_bays + 1):
            px_g = x_start + bi * dx_b
            py_g = y_fn(px_g)
            _add_box_prim(bm, (px_g, py_g, z_base + 0.52), (0.06, 0.06, 1.04), mat_index=7)
            if bi < n_bays:
                nx_g = x_start + (bi + 1) * dx_b
                ny_g = y_fn(nx_g)
                _add_strut(bm, (px_g, py_g, z_base + 0.96), (nx_g, ny_g, z_base + 0.96), radius=0.024, segments=5, mat_index=7)
                _add_strut(bm, (px_g, py_g, z_base + 0.16), (nx_g, ny_g, z_base + 0.16), radius=0.020, segments=5, mat_index=7)
                # Diamond X infill bars
                _add_strut(bm, (px_g, py_g, z_base + 0.16), (nx_g, ny_g, z_base + 0.96), radius=0.014, segments=4, mat_index=7)
                _add_strut(bm, (px_g, py_g, z_base + 0.96), (nx_g, ny_g, z_base + 0.16), radius=0.014, segments=4, mat_index=7)

    # South curb guardrail (gapped cleanly at ramp mouth X=0.5..7.5 and Bus Shelter pocket X=28.0..44.0)
    for x0_g, x1_g in ((-70.0, 0.5), (7.5, 28.0), (44.0, 117.5)):
        _add_diamond_guardrail_run(x0_g, x1_g, _vys_south_curb_y, 0.14, step=2.2)
    # Center boulevard median guardrail (gapped cleanly at ramp connector X=0.5..7.5)
    for x0_g, x1_g in ((-70.0, 0.5), (7.5, 112.0)):
        _add_diamond_guardrail_run(x0_g, x1_g, _vys_median_y, 0.22, step=2.2)

    # Slender Tall Cantilevered Galvanized Streetlamps along Vysotnaya St (strictly outside lanes, bus bay & cameras, 7a5c2e7d.jpg)
    def _vys_north_shoulder_y(x):
        return 156.045 + 0.0128 * (x - 3.934) + 4.65

    for lx_v in (12.0, 52.0, 88.0, 122.0):
        ly_v = _vys_south_curb_y(lx_v) - 0.58
        _add_strut(bm, (lx_v, ly_v, 0.12), (lx_v, ly_v, 0.78), radius=0.135, r_top=0.11, segments=8, mat_index=7)
        _add_strut(bm, (lx_v, ly_v, 0.78), (lx_v, ly_v, 8.60), radius=0.095, r_top=0.055, segments=8, mat_index=7)
        _add_strut(bm, (lx_v, ly_v, 8.48), (lx_v, ly_v + 2.15, 9.02), radius=0.045, r_top=0.036, segments=6, mat_index=7)
        _add_box_prim(bm, (lx_v, ly_v + 2.18, 9.00), (0.30, 0.82, 0.10), mat_index=7)
        _add_box_prim(bm, (lx_v, ly_v + 2.18, 8.94), (0.24, 0.56, 0.04), mat_index=5)
    for lx_v in (-20.0, 22.0, 68.0, 106.0):
        ly_v = _vys_north_shoulder_y(lx_v)
        _add_strut(bm, (lx_v, ly_v, 0.12), (lx_v, ly_v, 0.78), radius=0.135, r_top=0.11, segments=8, mat_index=7)
        _add_strut(bm, (lx_v, ly_v, 0.78), (lx_v, ly_v, 8.60), radius=0.095, r_top=0.055, segments=8, mat_index=7)
        _add_strut(bm, (lx_v, ly_v, 8.48), (lx_v, ly_v - 2.15, 9.02), radius=0.045, r_top=0.036, segments=6, mat_index=7)
        _add_box_prim(bm, (lx_v, ly_v - 2.18, 9.00), (0.30, 0.82, 0.10), mat_index=7)
        _add_box_prim(bm, (lx_v, ly_v - 2.18, 8.94), (0.24, 0.56, 0.04), mat_index=5)

    # Understated Russian Traffic Signposts on Vysotnaya South Sidewalk approaching Roundabout (7a5c2e7d.jpg)
    # 1) Blue directional lane sign (5.15.1) on slender cantilevered L-post @ X=94.0
    sx_b = 94.0
    sy_b = _vys_south_curb_y(sx_b) - 0.52
    _add_strut(bm, (sx_b, sy_b, 0.12), (sx_b, sy_b, 4.95), radius=0.055, segments=8, mat_index=7)
    _add_strut(bm, (sx_b, sy_b, 4.85), (sx_b, sy_b + 1.45, 4.85), radius=0.045, segments=6, mat_index=7)
    _add_box_prim(bm, (sx_b, sy_b + 1.05, 4.85), (0.06, 1.32, 0.76), mat_index=3)
    _add_box_prim(bm, (sx_b - 0.02, sy_b + 1.05, 4.85), (0.04, 1.24, 0.68), mat_index=9)
    # Crisp white straight & right lane directional arrows on West face
    for ay_off in (-0.26, +0.26):
        _add_box_prim(bm, (sx_b - 0.045, sy_b + 1.05 + ay_off, 4.85), (0.015, 0.06, 0.44), mat_index=3)
    _add_box_prim(bm, (sx_b - 0.045, sy_b + 1.05 - 0.36, 4.90), (0.015, 0.22, 0.06), mat_index=3)

    # 2) Priority Road yellow-white diamond sign (2.1 "Главная дорога") @ X=108.0 facing West
    sx_d = 108.0
    sy_d = _vys_south_curb_y(sx_d) - 0.48
    _add_strut(bm, (sx_d, sy_d, 0.12), (sx_d, sy_d, 3.25), radius=0.038, segments=8, mat_index=7)
    for half_s, x_off_s, m_s in ((0.44, -0.02, 3), (0.29, -0.04, 8)):
        vd0 = bm.verts.new((sx_d + x_off_s, sy_d, 3.15 + half_s))
        vd1 = bm.verts.new((sx_d + x_off_s, sy_d - half_s, 3.15))
        vd2 = bm.verts.new((sx_d + x_off_s, sy_d, 3.15 - half_s))
        vd3 = bm.verts.new((sx_d + x_off_s, sy_d + half_s, 3.15))
        bm.faces.new((vd0, vd1, vd2, vd3)).material_index = m_s

    # ==========================================================================
    # SPRINT 41: УЛ. ВЫСОТНАЯ & КОЛЬЦО «РОЗА ВЕТРОВ» STREETSCAPE POLISH (arch_20, arch_18)
    # Strictly clear of all carriageways, arch_20 camera (45, 149.5, 1.85), ROAD_01, ENT_01 & CAM_01..03!
    # ==========================================================================
    # A. Low Nordic Coastal Shrub / Spirea Drifts along Vysotnaya Green Center Median & Compass Rose Verge
    for sp_i, sp_x in enumerate(
        list(range(-58, -6, 6)) + list(range(14, 38, 5)) + list(range(54, 109, 5))
    ):
        sp_y = _vys_median_y(float(sp_x)) + (0.35 if sp_i % 2 == 0 else -0.35)
        _add_ornamental_shrub(bm, float(sp_x), sp_y, 0.22, r=0.72 + 0.12 * (sp_i % 3), h=0.46 + 0.08 * (sp_i % 2), seed=sp_i + 7, fol_mat=(12 if sp_i % 2 == 0 else 13))
        if sp_i % 3 == 0:
            # Subtle creamy-white coastal spirea blossom tuft on shrub crest
            _add_leaf_tuft(bm, (float(sp_x) + 0.12, sp_y - 0.08, 0.56), 0.34, 0.28, 0.16, yaw=sp_i * 1.1, pitch=0.10, mat_index=14)

    # Compass Rose («Роза Ветров») central island coastal spirea drifts tucked inside all 8 green wedges (R=17.5..22.5m)
    for w_i in range(8):
        ang_w = math.radians(22.5 + w_i * 45.0)
        for d_ang_w, r_w, sh_r in ((-7.0, 19.2, 0.95), (0.0, 21.0, 1.15), (+7.0, 19.2, 0.95)):
            aw = ang_w + math.radians(d_ang_w)
            wx_s = rcx + r_w * math.cos(aw)
            wy_s = rcy + r_w * math.sin(aw)
            wz_s = _island_z(r_w) - 0.02
            _add_ornamental_shrub(bm, wx_s, wy_s, wz_s, r=sh_r, h=0.56, seed=w_i * 5 + r_w, fol_mat=(13 if d_ang_w == 0.0 else 12))
            if d_ang_w == 0.0:
                _add_leaf_tuft(bm, (wx_s, wy_s, wz_s + 0.44), 0.45, 0.38, 0.18, yaw=aw, pitch=0.08, mat_index=14)

    # B. Crisp Russian White + Yellow Zebra Pedestrian Crossings (Vysotnaya Roundabout Apron X=114.5, West X=14.5, South Y=122.0)
    def _add_ru_zebra(cx_z, cy_z, span_w, bar_len, yaw_z, z_z=0.088):
        """Alternating white (mat=3) & yellow (mat=8) Russian GOST pedestrian zebra bars."""
        ux_z, uy_z = math.cos(yaw_z), math.sin(yaw_z)
        nx_z, ny_z = -uy_z, ux_z
        step_z = 0.52
        n_bars = max(4, int(round(span_w / step_z)))
        for bi in range(n_bars):
            off_z = -0.5 * (n_bars - 1) * step_z + bi * step_z
            bx_z = cx_z + nx_z * off_z
            by_z = cy_z + ny_z * off_z
            m_bar = 3 if (bi % 2 == 0) else 8
            _add_box_prim(bm, (bx_z, by_z, z_z), (bar_len, 0.38, 0.016), yaw=yaw_z, mat_index=m_bar)

    # Vysotnaya St Eastbound & Westbound zebra crossings at Roundabout approach (X=114.5m) & West apron (X=14.5m)
    _add_ru_zebra(114.5, 147.2, 6.2, 3.6, yaw_z=0.0)
    _add_ru_zebra(114.5, 157.0, 6.2, 3.6, yaw_z=0.0)
    _add_ru_zebra(14.5,  145.6, 5.8, 3.4, yaw_z=0.0)
    _add_ru_zebra(14.5,  156.2, 5.8, 3.4, yaw_z=0.0)
    # South Roundabout approach (Vozdushnaya St Y=121.8m)
    _add_ru_zebra(164.5, 121.8, 12.2, 3.6, yaw_z=math.pi * 0.5)

    # C. Crisp Russian 5.19.1 Neon-Yellow Pedestrian Crossing Signs (spb_ped_sign_neonyellow) & 4.3 Blue Roundabout Signs
    def _add_ru_ped_sign(px, py, z0, face_yaw):
        """GOST 5.19.1 Pedestrian Crossing sign with fluorescent neon-yellow border (`mat=10`), blue face (`9`) & white triangle (`3`)."""
        _add_strut(bm, (px, py, z0), (px, py, z0 + 3.25), radius=0.040, segments=8, mat_index=4)
        ux_s, uy_s = math.cos(face_yaw), math.sin(face_yaw)
        # Double-sided fluorescent neon-yellow backing square (0.90 x 0.90m)
        _add_box_prim(bm, (px, py, z0 + 2.75), (0.045, 0.90, 0.90), yaw=face_yaw, mat_index=10)
        for s_dir in (-1.0, +1.0):
            fx = px + ux_s * (s_dir * 0.028)
            fy = py + uy_s * (s_dir * 0.028)
            # Cobalt-blue 5.19.1 inner sign square (0.64 x 0.64m)
            _add_box_prim(bm, (fx, fy, z0 + 2.75), (0.014, 0.64, 0.64), yaw=face_yaw, mat_index=9)
            # White inner pedestrian triangle + dark walking figure silhouette
            nx_s, ny_s = -uy_s, ux_s
            tx = fx + ux_s * (s_dir * 0.012)
            ty = fy + uy_s * (s_dir * 0.012)
            vt0 = bm.verts.new((tx, ty, z0 + 3.00))
            vt1 = bm.verts.new((tx - nx_s * 0.24, ty - ny_s * 0.24, z0 + 2.52))
            vt2 = bm.verts.new((tx + nx_s * 0.24, ty + ny_s * 0.24, z0 + 2.52))
            try:
                f_tri = bm.faces.new((vt0, vt1, vt2) if s_dir > 0 else (vt0, vt2, vt1))
                f_tri.material_index = 3
            except ValueError:
                pass
            _add_box_prim(bm, (tx + ux_s * (s_dir * 0.008), ty + uy_s * (s_dir * 0.008), z0 + 2.68), (0.010, 0.11, 0.22), yaw=face_yaw, mat_index=7)

    def _add_ru_roundabout_sign(px, py, z0, face_yaw):
        """GOST 4.3 Circular Blue Roundabout sign (`Круговое движение`) w/ white rim & circular arrows."""
        _add_strut(bm, (px, py, z0), (px, py, z0 + 2.85), radius=0.040, segments=8, mat_index=4)
        ux_s, uy_s = math.cos(face_yaw), math.sin(face_yaw)
        nx_s, ny_s = -uy_s, ux_s
        p_b = (px - ux_s * 0.025, py - uy_s * 0.025, z0 + 2.48)
        p_f = (px + ux_s * 0.025, py + uy_s * 0.025, z0 + 2.48)
        _add_strut(bm, p_b, p_f, radius=0.38, segments=16, mat_index=3)
        _add_strut(bm, (px + ux_s * 0.022, py + uy_s * 0.022, z0 + 2.48), (px + ux_s * 0.036, py + uy_s * 0.036, z0 + 2.48), radius=0.34, segments=16, mat_index=9)
        # 3 Crisp white circular chase arrow arcs on the blue face
        for ai in range(3):
            a0 = ai * (2.0 * math.pi / 3.0) + 0.25
            a1 = a0 + 1.15
            pa = (px + ux_s * 0.042 + nx_s * (0.20 * math.cos(a0)), py + uy_s * 0.042 + ny_s * (0.20 * math.cos(a0)), z0 + 2.48 + 0.20 * math.sin(a0))
            pb = (px + ux_s * 0.042 + nx_s * (0.20 * math.cos(a1)), py + uy_s * 0.042 + ny_s * (0.20 * math.cos(a1)), z0 + 2.48 + 0.20 * math.sin(a1))
            _add_strut(bm, pa, pb, radius=0.026, segments=5, mat_index=3)

    # 5.19.1 Pedestrian Crossing signs at Vysotnaya roundabout crossing (X=113.2/115.8) & South crossing (Y=121.5)
    _add_ru_ped_sign(112.8, _vys_south_curb_y(112.8) - 0.55, 0.12, face_yaw=math.pi)
    _add_ru_ped_sign(116.2, _vys_north_shoulder_y(116.2) - 0.50, 0.12, face_yaw=0.0)
    _add_ru_ped_sign(155.8, 121.6, 0.12, face_yaw=-math.pi * 0.5)
    _add_ru_ped_sign(173.2, 121.6, 0.12, face_yaw=+math.pi * 0.5)
    # 4.3 Blue Roundabout signs at West Vysotnaya entry, Compass Rose West & East island edges & South entry
    _add_ru_roundabout_sign(122.8, _vys_south_curb_y(122.8) - 0.55, 0.12, face_yaw=math.pi)
    _add_ru_roundabout_sign(140.5, 156.5, _island_z(24.0), face_yaw=math.pi)
    _add_ru_roundabout_sign(173.8, 127.8, 0.12, face_yaw=-math.pi * 0.5)
    _add_ru_roundabout_sign(188.2, 161.0, _island_z(24.0), face_yaw=0.0)

    # D. Architectural Granite Bollards protecting Pedestrian Aprons & North Vysotnaya Promenade Curb
    for bol_x, bol_y in (
        (110.5, _vys_south_curb_y(110.5) - 0.45), (112.2, _vys_south_curb_y(112.2) - 0.45),
        (116.8, _vys_south_curb_y(116.8) - 0.45), (118.5, _vys_south_curb_y(118.5) - 0.45),
        (110.5, _vys_north_shoulder_y(110.5) - 0.42), (112.2, _vys_north_shoulder_y(112.2) - 0.42),
        (116.8, _vys_north_shoulder_y(116.8) - 0.42), (118.5, _vys_north_shoulder_y(118.5) - 0.42),
        (54.0, 162.8), (64.0, 162.9), (74.0, 163.0), (84.0, 163.1), (94.0, 163.2), (104.0, 163.3),
        (155.2, 119.5), (155.2, 124.2), (173.8, 119.5), (173.8, 124.2),
    ):
        _add_strut(bm, (bol_x, bol_y, 0.10), (bol_x, bol_y, 0.90), radius=0.14, r_top=0.125, segments=10, mat_index=1)
        _add_strut(bm, (bol_x, bol_y, 0.76), (bol_x, bol_y, 0.82), radius=0.132, segments=10, mat_index=4)

    # E. Flanking White-Barked Nordic Silver Birches (`nordic_birch_bark`, ZERO clay spheres!)
    # 1) 4 Raised Granite Planters w/ Nordic Silver Birches & Coastal Spirea along Vysotnaya North Granite Promenade (left of arch_20!)
    for bi_n, (bx_n, by_n) in enumerate(((58.0, 165.4), (74.0, 165.6), (90.0, 165.8), (106.0, 166.0))):
        _add_box_prim(bm, (bx_n, by_n, 0.30), (2.8, 2.8, 0.42), mat_index=1)
        _add_box_prim(bm, (bx_n, by_n, 0.48), (2.3, 2.3, 0.12), mat_index=2)
        _add_botanical_tree(bm, bx_n, by_n, 0.52, h=7.0 + 0.5 * (bi_n % 3), r_crown=2.35, species="birch", seed=101 + bi_n, bark_mat=11, fol_mat_birch=12, fol_mat_pine=13)
        _add_ornamental_shrub(bm, bx_n + 0.75, by_n - 0.65, 0.52, r=0.62, h=0.48, seed=120 + bi_n, fol_mat=13)

    # 2) 8 White-Barked Nordic Silver Birches framing the outer Compass Rose Roundabout verges (R=39.0m, strictly clear of all roads & bridges!)
    for bi_r, ang_deg_r in enumerate((128.0, 142.0, 214.0, 228.0, 304.0, 318.0, 352.0, 8.0)):
        ar = math.radians(ang_deg_r)
        rx_b = rcx + 39.2 * math.cos(ar)
        ry_b = rcy + 39.2 * math.sin(ar)
        _add_botanical_tree(bm, rx_b, ry_b, 0.10, h=7.4 + 0.6 * (bi_r % 3), r_crown=2.45, species="birch", seed=140 + bi_r, bark_mat=11, fol_mat_birch=12, fol_mat_pine=13)
        _add_ornamental_shrub(bm, rx_b + 1.1 * math.cos(ar + 0.4), ry_b + 1.1 * math.sin(ar + 0.4), 0.10, r=0.85, h=0.58, seed=160 + bi_r, fol_mat=13)

    return _finalize_bmesh_obj(
        bm,
        "Mesh_Lakhta_Cape_Roads_And_Roundabout",
        "Lakhta_Cape_Roads_And_Roundabout",
        parent_col,
        [
            mat_asphalt, mat_curb, mat_lawn, mat_white, mat_metal, mat_lamp,
            mat_travertine, mat_dark, mat_sign_yellow, mat_sign_blue,
            mat_ped_neon, mat_birch_bark, mat_fol_birch, mat_fol_spirea, mat_spirea_blossom,
        ],
        stage=3,
        uv_scale=0.12,
    )


def _build_three_bobylka_bridges(parent_col, mats, z_sampler=None):
    mat_asphalt = _resolve_mat(mats, ["road_asphalt"], "Fallback_Bridge_Asphalt", (0.08, 0.085, 0.095, 1.0), roughness=0.70)
    mat_granite = _resolve_mat(mats, ["waterfront_granite", "embankment"], "Fallback_Bridge_Granite", (0.34, 0.35, 0.37, 1.0), roughness=0.52)
    mat_concrete = _resolve_mat(mats, ["podium", "concrete_core"], "Fallback_Bridge_Concrete", (0.58, 0.59, 0.60, 1.0), roughness=0.58)
    mat_steel = _resolve_mat(mats, ["steel_columns", "mullion"], "Fallback_Bridge_Steel", (0.22, 0.24, 0.26, 1.0), metallic=0.82, roughness=0.32)
    mat_glass = _resolve_mat(mats, ["atrium_clear_glass", "glass"], "Fallback_Bridge_Glass", (0.65, 0.80, 0.88, 1.0), roughness=0.08, alpha=0.45)
    mat_white = _resolve_mat(mats, ["crosswalk_white_paint", "visitor_white_sculpt", "podium"], "Fallback_Bridge_White", (0.90, 0.90, 0.91, 1.0), roughness=0.40)
    mat_lamp = _resolve_mat(
        mats, ["street_lamp_warm"], "Fallback_Bridge_Lamp", (1.0, 0.80, 0.45, 1.0),
        emission_color=(1.0, 0.78, 0.42, 1.0), emission_strength=12.0,
    )

    bm = bmesh.new()

    # 1. 1-й Лахтинский мост (way/376712858: X[21.9..60.2], Y[235.4..278.5])
    # Connects Primorskoye Shosse (Z ~ 2.2m) cleanly across Protoka Bobylka mouth
    b1_z_top = 2.25
    b1_z_bot = 0.85
    _add_polygon_slab(bm, _ensure_ccw(BRIDGE_1_LAKHTINSKY_POLY), z_top=b1_z_top, z_bot=b1_z_bot, mat_top=0, mat_side=2, cap_bot=True)
    # Granite bank abutments (West X=21..26, East X=54..61) + twin mid-channel concrete piers (X=34, 46)
    for px, py in ((24.0, 245.0), (23.0, 263.0), (57.0, 249.0), (55.0, 269.0)):
        _add_box_prim(bm, (px, py, -0.3), (4.5, 14.0, 4.4), yaw=-0.22, mat_index=1)
    for px, py in ((35.0, 247.0), (34.0, 265.0), (46.5, 250.0), (45.5, 268.0)):
        _add_strut(bm, (px, py, -2.5), (px, py, b1_z_bot + 0.1), radius=0.85, segments=10, mat_index=2)
    # Side guardrails on North & South bridge edges
    for edge in (((21.9, 271.8), (52.1, 278.5)), ((30.0, 235.4), (60.2, 242.1))):
        _add_strut(bm, (edge[0][0], edge[0][1], b1_z_top + 0.95), (edge[1][0], edge[1][1], b1_z_top + 0.95), radius=0.08, segments=6, mat_index=3)
        for k in range(11):
            t = k / 10.0
            gx = edge[0][0] + t * (edge[1][0] - edge[0][0])
            gy = edge[0][1] + t * (edge[1][1] - edge[0][1])
            _add_strut(bm, (gx, gy, b1_z_top), (gx, gy, b1_z_top + 1.05), radius=0.06, segments=6, mat_index=3)

    # 2. Прозрачный мост (way/1177152967: (216,205)->(411,250)) + East approach road to (564.9, 273.1)
    def _proz_z(x, y):
        t = max(0.0, min(1.0, (x - 216.0) / (411.0 - 216.0)))
        return 0.25 + 3.75 * math.sin(math.pi * t) ** 0.85 + 0.45 * t

    proz_pts = _catmull_rom_polyline(PROZRACHNY_CENTERLINE, step=6.0)
    _add_extruded_strip(bm, proz_pts, 6.8, lambda x, y, i: _proz_z(x, y), lambda x, y, i: _proz_z(x, y) - 1.15, mat_top=0, mat_side=2)
    _add_dashed_line(bm, proz_pts, width=0.14, z_fn=lambda x, y: _proz_z(x, y) + 0.015, dash_len=3.0, gap_len=3.8, mat_index=5)
    # Sleek arch ribs, glass parapets & piers in Bobylka channel
    for i, (px, py) in enumerate(proz_pts):
        zp = _proz_z(px, py)
        p_prev = proz_pts[max(0, i - 1)]
        p_next = proz_pts[min(len(proz_pts) - 1, i + 1)]
        dx, dy = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
        ln = max(1e-4, math.hypot(dx, dy))
        nx, ny = -dy / ln, dx / ln
        # Piers every ~30m over water (i % 3 == 1)
        if i % 3 == 1 and 245.0 < px < 395.0:
            for side in (-4.4, 4.4):
                _add_strut(bm, (px + nx * side, py + ny * side, -2.5), (px + nx * side, py + ny * side, zp - 1.0), radius=0.68, segments=10, mat_index=2)
            _add_strut(bm, (px - nx * 4.4, py - ny * 4.4, zp - 1.25), (px + nx * 4.4, py + ny * 4.4, zp - 1.25), radius=0.55, segments=6, mat_index=2)
        # Glass/steel side parapets + warm bridge light poles
        if i + 1 < len(proz_pts):
            qn = proz_pts[i + 1]
            zn = _proz_z(qn[0], qn[1])
            for side in (-6.5, 6.5):
                _add_strut(bm, (px + nx * side, py + ny * side, zp + 0.55), (qn[0] + nx * side, qn[1] + ny * side, zn + 0.55), radius=0.08, segments=6, mat_index=4)
                _add_strut(bm, (px + nx * side, py + ny * side, zp + 1.15), (qn[0] + nx * side, qn[1] + ny * side, zn + 1.15), radius=0.06, segments=6, mat_index=3)
        if i % 3 == 0:
            for side in (-6.5, 6.5):
                lx, ly = px + nx * side, py + ny * side
                _add_strut(bm, (lx, ly, zp), (lx, ly, zp + 6.2), radius=0.08, r_top=0.05, segments=6, mat_index=3)
                _add_box_prim(bm, (lx - nx * side * 0.14, ly - ny * side * 0.14, zp + 6.2), (0.9, 0.28, 0.10), yaw=math.atan2(ny, nx), mat_index=6)

    # East approach connecting Прозрачный мост (410, 244) to ул. Савушкина (564.9, 273.1)
    proz_east_approach = [(409.981, 243.882), (442.938, 238.401), (462.119, 238.189), (490.192, 241.464), (521.870, 252.517), (564.864, 273.094)]
    savushkina = [(222.560, 294.407), (306.666, 307.086), (357.805, 307.866), (409.384, 290.653), (471.067, 261.831), (518.415, 258.789), (564.864, 273.094), (636.277, 304.056)]
    for ap_pts, hw in ((proz_east_approach, 5.2), (savushkina, 4.8)):
        _add_extruded_strip(bm, ap_pts, hw, lambda x, y, i: _terrain_z_at(x, y, z_sampler) + 0.14, lambda x, y, i: _terrain_z_at(x, y, z_sampler) - 0.5, mat_top=0, mat_side=1)
        _add_dashed_line(bm, ap_pts, width=0.14, z_fn=lambda x, y: _terrain_z_at(x, y, z_sampler) + 0.16, mat_index=5)

    # 3. Кристальный мост (way/1177152966: (211.7,210)->(841.7,473.4))
    # Sweeping elevated viaduct crossing Bobylka & merging into Primorskoye Shosse
    def _kris_z(x, y):
        t = max(0.0, min(1.0, (x - 211.66) / (841.67 - 211.66)))
        z_end = _terrain_z_at(841.67, 473.42, z_sampler) + 0.25
        # Smooth bell arch peaking Z~6.8m across Bobylka / east interchange (t=0.25..0.55)
        arch = 6.5 * math.sin(math.pi * t) ** 0.75
        return 0.28 * (1.0 - t) + z_end * t + arch

    kris_pts = _catmull_rom_polyline(KRISTALNY_CENTERLINE, step=8.0)
    _add_extruded_strip(bm, kris_pts, 6.2, lambda x, y, i: _kris_z(x, y), lambda x, y, i: _kris_z(x, y) - 1.35, mat_top=0, mat_side=2)
    _add_dashed_line(bm, kris_pts, width=0.14, z_fn=lambda x, y: _kris_z(x, y) + 0.015, dash_len=3.2, gap_len=4.0, mat_index=5)

    for i, (px, py) in enumerate(kris_pts):
        zk = _kris_z(px, py)
        p_prev = kris_pts[max(0, i - 1)]
        p_next = kris_pts[min(len(kris_pts) - 1, i + 1)]
        dx, dy = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
        ln = max(1e-4, math.hypot(dx, dy))
        nx, ny = -dy / ln, dx / ln
        if i % 3 == 1 and 245.0 < px < 790.0:
            for side in (-3.8, 3.8):
                _add_strut(bm, (px + nx * side, py + ny * side, -2.5), (px + nx * side, py + ny * side, zk - 1.15), radius=0.72, segments=10, mat_index=2)
        if i + 1 < len(kris_pts):
            qn = kris_pts[i + 1]
            zn = _kris_z(qn[0], qn[1])
            for side in (-5.9, 5.9):
                _add_strut(bm, (px + nx * side, py + ny * side, zk + 0.48), (qn[0] + nx * side, qn[1] + ny * side, zn + 0.48), radius=0.16, segments=6, mat_index=2)
        if i % 3 == 0:
            lx, ly = px + nx * 5.7, py + ny * 5.7
            _add_strut(bm, (lx, ly, zk), (lx, ly, zk + 7.2), radius=0.09, r_top=0.055, segments=6, mat_index=3)
            _add_box_prim(bm, (lx - nx * 1.1, ly - ny * 1.1, zk + 7.2), (1.1, 0.30, 0.12), yaw=math.atan2(ny, nx), mat_index=6)

    return _finalize_bmesh_obj(
        bm,
        "Mesh_Lakhta_Bobylka_Three_Bridges",
        "Lakhta_Bobylka_Three_Bridges",
        parent_col,
        [mat_asphalt, mat_granite, mat_concrete, mat_steel, mat_glass, mat_white, mat_lamp],
        stage=3,
        uv_scale=0.10,
    )


# ==============================================================================
# 3. Primorskoye Shosse, Teal Acoustic Barriers, Sestroretsk Rail & TPK
# ==============================================================================

def _build_primorskoye_highway_and_barriers(parent_col, mats, osm_data=None, wf_data=None, z_sampler=None):
    mat_asphalt = _resolve_mat(mats, ["road_asphalt"], "Fallback_Hwy_Asphalt", (0.075, 0.08, 0.09, 1.0), roughness=0.72)
    mat_white = _resolve_mat(mats, ["crosswalk_white_paint", "visitor_white_sculpt", "podium"], "Fallback_Hwy_White", (0.90, 0.90, 0.91, 1.0), roughness=0.42)
    mat_concrete = _resolve_mat(mats, ["waterfront_granite", "podium"], "Fallback_Hwy_Jersey", (0.42, 0.43, 0.45, 1.0), roughness=0.60)
    mat_acoustic = _resolve_mat(
        mats, ["highway_acoustic_screen"],
        "Fallback_Highway_Acoustic_Screen", (0.04, 0.36, 0.32, 1.0), roughness=0.22, alpha=0.76,
    )
    mat_pole = _resolve_mat(mats, ["mullion", "crane_dark"], "Fallback_Hwy_Cobra_Pole", (0.07, 0.075, 0.085, 1.0), metallic=0.80, roughness=0.35)
    mat_lamp = _resolve_mat(
        mats, ["street_lamp_warm"], "Fallback_Hwy_Lamp_Warm", (1.0, 0.80, 0.45, 1.0),
        emission_color=(1.0, 0.78, 0.42, 1.0), emission_strength=12.0,
    )
    mat_taillight = _resolve_mat(
        mats, ["beacon"], "Fallback_Car_Taillight", (1.0, 0.06, 0.03, 1.0),
        emission_color=(1.0, 0.06, 0.03, 1.0), emission_strength=8.0,
    )
    mat_glass = _resolve_mat(mats, ["atrium_clear_glass", "glass"], "Fallback_Car_Glass", (0.08, 0.12, 0.16, 1.0), roughness=0.06)
    mat_sign_blue = _resolve_mat(
        mats, ["exhibition_cobalt_blue"], "Mat_Highway_Portal_Sign_Blue", (0.04, 0.22, 0.56, 1.0),
        roughness=0.35,
    )
    mat_bus_azure = _resolve_mat(
        mats, ["acs_blue", "exhibition_cobalt_blue"], "Mat_SPb_City_Bus_Azure", (0.08, 0.42, 0.72, 1.0),
        metallic=0.25, roughness=0.32,
    )

    bm = bmesh.new()

    # 1. Primorskoye Shosse & Lakhtinsky Prospekt Dual Carriageways (from OSM if provided + guaranteed main corridors)
    def _hwy_z(x, y):
        # Smooth ramp up to 1-й Лахтинский мост (X=22..60, Z=2.25m) and Приморский путепровод (X=579..775, Z=5.8m)
        zb = _terrain_z_at(x, y, z_sampler) + 0.18
        if -90.0 <= x <= 170.0 and 220.0 <= y <= 315.0:
            t_b = max(0.0, 1.0 - abs(x - 41.0) / 115.0)
            zb = max(zb, 2.25 * (0.5 - 0.5 * math.cos(math.pi * t_b)) + 0.25)
        if 480.0 <= x <= 880.0 and 320.0 <= y <= 465.0:
            t_f = max(0.0, 1.0 - abs(x - 677.0) / 195.0)
            zb = max(zb, 5.40 * (0.5 - 0.5 * math.cos(math.pi * t_f)) + 0.35)
        return zb

    # Real OSM Primorskoye Shosse dual carriageways: strictly y_north(x) > y_south(x) everywhere (-1650..+2218, 0 crossovers)
    hwy_main_north = [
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
    hwy_main_south = [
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

    for road_raw, hw in ((hwy_main_north, 5.4), (hwy_main_south, 5.4)):
        r_pts = _catmull_rom_polyline(road_raw, step=14.0)
        _add_extruded_strip(bm, r_pts, hw, lambda x, y, i: _hwy_z(x, y), lambda x, y, i: _hwy_z(x, y) - 1.1, mat_top=0, mat_side=2)
        # Solid outer edge lines & dashed centerlines
        _add_dashed_line(bm, r_pts, width=0.16, z_fn=lambda x, y: _hwy_z(x, y) + 0.018, dash_len=3.5, gap_len=4.5, mat_index=1)
        # Steel/concrete jersey guardrail along edges
        for side_s in (-hw + 0.25, hw - 0.25):
            guard_pts = []
            for i, (px, py) in enumerate(r_pts):
                if abs(px) > 1250.0:
                    continue
                p_p = r_pts[max(0, i - 1)]
                p_n = r_pts[min(len(r_pts) - 1, i + 1)]
                dx, dy = p_n[0] - p_p[0], p_n[1] - p_p[1]
                ln = max(1e-4, math.hypot(dx, dy))
                guard_pts.append((px + (-dy / ln) * side_s, py + (dx / ln) * side_s))
            if len(guard_pts) >= 2:
                _add_extruded_strip(bm, guard_pts, 0.18, lambda x, y, i: _hwy_z(x, y) + 0.62, lambda x, y, i: _hwy_z(x, y), mat_top=2, mat_side=2)

    # Twin Curved Interchange Ramps West of North Harbor (way/1093089822, way/1093089823 + 1161207103; strictly X < 39.4 water basin)
    ramp_to_primorskoye = _catmull_rom_polyline([
        (67.38, 156.22), (37.57, 161.43), (25.67, 165.30), (20.35, 170.09),
        (15.26, 175.63), (12.64, 181.08), (11.15, 187.44), (10.54, 228.31),
        (12.12, 232.05), (14.18, 234.45), (21.33, 242.07), (37.72, 253.73),
    ], step=2.5)
    z_end_ramp_e = _hwy_z(37.72, 253.73)

    def _ramp_e_z(x, y):
        u = max(0.0, min(1.0, (y - 175.0) / (253.73 - 175.0)))
        return 0.076 + (z_end_ramp_e - 0.076) * (0.5 - 0.5 * math.cos(math.pi * u))

    ramp_from_primorskoye = _catmull_rom_polyline([
        (-38.69, 243.20), (-10.71, 239.26), (-5.07, 236.53), (-1.88, 233.62),
        (-1.15, 232.22), (2.35, 226.64), (3.73, 222.71), (4.70, 216.16),
        (3.93, 156.04), (3.85, 145.49),
    ], step=2.5)
    z_start_ramp_w = _hwy_z(-38.69, 243.20)

    def _ramp_w_z(x, y):
        u = max(0.0, min(1.0, (y - 178.0) / (243.20 - 178.0)))
        return 0.076 + (z_start_ramp_w - 0.076) * (0.5 - 0.5 * math.cos(math.pi * u))

    for r_pts_i, z_fn_i, hw_r in ((ramp_to_primorskoye, _ramp_e_z, 3.1), (ramp_from_primorskoye, _ramp_w_z, 3.1)):
        _add_extruded_strip(bm, r_pts_i, hw_r, lambda x, y, i, fn=z_fn_i: fn(x, y), lambda x, y, i, fn=z_fn_i: min(-0.02, fn(x, y) - 0.95), mat_top=0, mat_side=2)
        _add_dashed_line(bm, r_pts_i, width=0.14, z_fn=lambda x, y, fn=z_fn_i: fn(x, y) + 0.016, dash_len=2.8, gap_len=3.4, mat_index=1)
        for side_r in (-hw_r + 0.22, hw_r - 0.22):
            curb_r = []
            for i, (px, py) in enumerate(r_pts_i):
                p_p = r_pts_i[max(0, i - 1)]
                p_n = r_pts_i[min(len(r_pts_i) - 1, i + 1)]
                dx, dy = p_n[0] - p_p[0], p_n[1] - p_p[1]
                ln = max(1e-4, math.hypot(dx, dy))
                curb_r.append((px + (-dy / ln) * side_r, py + (dx / ln) * side_r))
            _add_extruded_strip(bm, curb_r, 0.18, lambda x, y, i, fn=z_fn_i: fn(x, y) + (0.52 if fn(x, y) > 0.35 else 0.14), lambda x, y, i, fn=z_fn_i: fn(x, y), mat_top=2, mat_side=2)

    # Also add any secondary/tertiary OSM roads within [-1300..+1300, -100..+900] outside peninsula/KZ2/Bobylka water
    if osm_data:
        for r in osm_data.get("roads_bridges", []):
            hw_type = r.get("highway", "")
            if hw_type not in ("primary", "secondary", "tertiary"):
                continue
            name = r.get("name") or ""
            if any(k in name for k in ("Прозрачный", "Кристальный", "Лахтинский мост", "Приморское шоссе")):
                continue
            pts = r.get("pts_xy", [])
            if len(pts) < 2:
                continue
            cx = sum(p[0] for p in pts) / len(pts)
            cy = sum(p[1] for p in pts) / len(pts)
            if not (-1350.0 <= cx <= 1350.0 and 160.0 <= cy <= 950.0):
                continue
            simp = _simplify_polyline(pts, min_step=6.0)
            half_w = 4.2 if hw_type == "primary" else 3.4
            _add_extruded_strip(bm, simp, half_w, lambda x, y, i: _hwy_z(x, y) - 0.02, lambda x, y, i: _hwy_z(x, y) - 0.85, mat_top=0, mat_side=2)

    # 1B. Road Crosswalks & Directional Lane Arrows at Vysotnaya, Roundabout & Bridge Approaches
    for xw_x, xw_y, xw_yaw, xw_w, z_xw in (
        (-256.0, 150.0, 1.55, 7.6, 0.090),
        (-120.0, 150.5, 1.55, 7.6, 0.090),
        (129.0, 156.8, 0.14, 6.8, 0.090),
        (136.0, 142.4, -0.35, 6.8, 0.090),
        (152.5, 130.5, 0.78, 6.4, 0.090),
        (168.5, 127.5, -0.70, 6.4, 0.090),
        (194.5, 178.5, 0.28, 7.2, 0.090),
        (228.0, 294.5, 0.14, 7.6, _hwy_z(228.0, 294.5) + 0.02),
        (422.0, 244.0, -0.15, 8.8, _terrain_z_at(422.0, 244.0, z_sampler) + 0.16),
    ):
        n_bars = max(5, int(xw_w / 1.0))
        ux_x, uy_x = math.cos(xw_yaw), math.sin(xw_yaw)
        nx_x, ny_x = -uy_x, ux_x
        for bi in range(n_bars):
            off = -xw_w * 0.42 + bi * (xw_w * 0.84 / max(1, n_bars - 1))
            _add_box_prim(bm, (xw_x + nx_x * off, xw_y + ny_x * off, z_xw), (3.2, 0.48, 0.02), yaw=xw_yaw, mat_index=1)
        # Directional lane arrow 14m before crosswalk
        ax_a, ay_a = xw_x - ux_x * 14.0, xw_y - uy_x * 14.0
        _add_box_prim(bm, (ax_a, ay_a, z_xw), (3.2, 0.24, 0.02), yaw=xw_yaw, mat_index=1)
        _add_box_prim(bm, (ax_a + ux_x * 1.4 - nx_x * 0.35, ay_a + uy_x * 1.4 - ny_x * 0.35, z_xw), (1.1, 0.22, 0.02), yaw=xw_yaw + 0.55, mat_index=1)
        _add_box_prim(bm, (ax_a + ux_x * 1.4 + nx_x * 0.35, ay_a + uy_x * 1.4 + ny_x * 0.35, z_xw), (1.1, 0.22, 0.02), yaw=xw_yaw - 0.55, mat_index=1)

    # 1C. 4 Steel Overhead Highway Sign Portals ("ЛАХТА ЦЕНТР / ПРИМОРСКОЕ Ш.") straddling Primorskoye Shosse
    portal_specs = [
        (-360.0, 287.0, -0.22, 26.0, "ЛАХТА ЦЕНТР  ->"),
        (-145.0, 250.2, -0.05, 26.0, "ПРИМОРСКОЕ Ш."),
        (145.0, 286.2, 0.22, 30.0, "ЛАХТА ЦЕНТР"),
        (465.0, 337.3, 0.14, 15.0, "ПРИМОРСКОЕ Ш."),
    ]
    for px, py, pyaw, pspan, ptext in portal_specs:
        zp = _hwy_z(px, py)
        ux_p, uy_p = math.cos(pyaw), math.sin(pyaw)
        nx_p, ny_p = -uy_p, ux_p
        hw_p = pspan * 0.5
        for side in (-hw_p, hw_p):
            sx_p, sy_p = px + nx_p * side, py + ny_p * side
            _add_strut(bm, (sx_p, sy_p, zp - 0.5), (sx_p, sy_p, zp + 6.9), radius=0.18, segments=8, mat_index=4)
        # Double steel truss horizontal chords + diagonal lacing
        p_l0 = (px - nx_p * hw_p, py - ny_p * hw_p, zp + 6.1)
        p_r0 = (px + nx_p * hw_p, py + ny_p * hw_p, zp + 6.1)
        p_l1 = (px - nx_p * hw_p, py - ny_p * hw_p, zp + 6.9)
        p_r1 = (px + nx_p * hw_p, py + ny_p * hw_p, zp + 6.9)
        _add_strut(bm, p_l0, p_r0, radius=0.12, segments=6, mat_index=4)
        _add_strut(bm, p_l1, p_r1, radius=0.12, segments=6, mat_index=4)
        for bi in range(8):
            t0, t1 = bi / 8.0, (bi + 1) / 8.0
            a0 = (p_l0[0] + (p_r0[0] - p_l0[0]) * t0, p_l0[1] + (p_r0[1] - p_l0[1]) * t0, zp + 6.1)
            b1 = (p_l1[0] + (p_r1[0] - p_l1[0]) * t1, p_l1[1] + (p_r1[1] - p_l1[1]) * t1, zp + 6.9)
            _add_strut(bm, a0, b1, radius=0.06, segments=5, mat_index=4)
        # Blue gantry signboard + crisp white 3D text on front & back
        _add_box_prim(bm, (px, py, zp + 6.45), (0.18, 7.6, 1.55), yaw=pyaw, mat_index=8)
        _add_3d_text_to_bmesh(
            bm, ptext,
            (px - ux_p * 0.14, py - uy_p * 0.14, zp + 6.45),
            (math.pi * 0.5, 0.0, pyaw - math.pi * 0.5),
            size=0.68, extrude=0.03, mat_index=1,
        )
        _add_3d_text_to_bmesh(
            bm, ptext,
            (px + ux_p * 0.14, py + uy_p * 0.14, zp + 6.45),
            (math.pi * 0.5, 0.0, pyaw + math.pi * 0.5),
            size=0.68, extrude=0.03, mat_index=1,
        )

    # 1D. 4 Glass Transit / Bus Shelters along Primorskoye Shosse & Vysotnaya St (clear of carriageways)
    for bx, by, byaw, zb_f in (
        (-310.0, 261.5, -0.18, _hwy_z(-310.0, 261.5)),
        (-170.0, 238.5, -0.04, _hwy_z(-170.0, 238.5)),
        (160.0, 272.5, 0.22, _hwy_z(160.0, 272.5)),
        (-180.0, 137.0, 0.01, 0.08),
    ):
        _add_box_prim(bm, (bx, by, zb_f + 0.06), (5.8, 2.2, 0.12), yaw=byaw, mat_index=2)
        _add_box_prim(bm, (bx, by, zb_f + 2.65), (5.6, 2.0, 0.14), yaw=byaw, mat_index=4)
        ux_b, uy_b = math.cos(byaw), math.sin(byaw)
        nx_b, ny_b = -uy_b, ux_b
        _add_box_prim(bm, (bx + nx_b * 0.85, by + ny_b * 0.85, zb_f + 1.35), (5.2, 0.08, 2.45), yaw=byaw, mat_index=7)
        _add_box_prim(bm, (bx + nx_b * 0.35, by + ny_b * 0.35, zb_f + 0.50), (3.4, 0.45, 0.42), yaw=byaw, mat_index=2)
        for sx in (-2.4, 0.0, 2.4):
            _add_strut(bm, (bx + ux_b * sx + nx_b * 0.85, by + uy_b * sx + ny_b * 0.85, zb_f + 0.10), (bx + ux_b * sx + nx_b * 0.85, by + uy_b * sx + ny_b * 0.85, zb_f + 2.65), radius=0.06, segments=6, mat_index=4)

    # 2. Teal-Green Translucent Acoustic Barriers (wall=noise_barrier, structural steel H-posts every 4.5m)
    # Exclude way/763423787 (planned highway barrier floating across north Razliv marsh X[105..551], Y[348..472])
    barrier_ways = []
    if wf_data:
        for bw in wf_data.get("barriers_walls", []):
            if bw.get("wall") == "noise_barrier":
                if bw.get("osm_id") == "way/763423787":
                    continue
                pts = bw.get("pts_xy", [])
                if len(pts) >= 2:
                    cx_b = sum(p[0] for p in pts) / len(pts)
                    cy_b = sum(p[1] for p in pts) / len(pts)
                    if 80.0 <= cx_b <= 560.0 and 335.0 <= cy_b <= 480.0:
                        continue
                    barrier_ways.append(pts)
    if not barrier_ways:
        barrier_ways = NOISE_BARRIERS_FALLBACK

    for b_raw in barrier_ways:
        b_pts = _resample_polyline(b_raw, step=4.5)
        for i in range(len(b_pts) - 1):
            ax, ay = b_pts[i]
            bx, by = b_pts[i + 1]
            dx, dy = bx - ax, by - ay
            seg_l = math.hypot(dx, dy)
            if seg_l < 0.4:
                continue
            yaw = math.atan2(dy, dx)
            mx, my = 0.5 * (ax + bx), 0.5 * (ay + by)
            zb = _hwy_z(mx, my)
            # Concrete plinth base (0.65m high)
            _add_box_prim(bm, (mx, my, zb + 0.30), (seg_l + 0.06, 0.34, 0.65), yaw=yaw, mat_index=2)
            # Teal translucent polycarbonate panel (3.4m high above plinth) + top aluminum rail
            _add_box_prim(bm, (mx, my, zb + 2.32), (seg_l - 0.08, 0.10, 3.40), yaw=yaw, mat_index=3)
            _add_box_prim(bm, (mx, my, zb + 4.06), (seg_l + 0.04, 0.18, 0.12), yaw=yaw, mat_index=4)
            # Structural steel H-post every 4.5m
            _add_box_prim(bm, (ax, ay, zb + 2.08), (0.20, 0.28, 4.16), yaw=yaw, mat_index=4)

    # 3. Curved Black Cobra Streetlamps along Primorskoye Shosse (H=9.5m)
    lamp_line = _resample_polyline(hwy_main_north, step=32.0)
    for i, (lx, ly) in enumerate(lamp_line):
        if abs(lx) > 1350.0:
            continue
        p_p = lamp_line[max(0, i - 1)]
        p_n = lamp_line[min(len(lamp_line) - 1, i + 1)]
        dx, dy = p_n[0] - p_p[0], p_n[1] - p_p[1]
        ln = max(1e-4, math.hypot(dx, dy))
        nx, ny = -dy / ln, dx / ln
        zl = _hwy_z(lx, ly)
        px, py = lx - nx * 5.4, ly - ny * 5.4
        _add_strut(bm, (px, py, zl), (px, py, zl + 7.8), radius=0.11, r_top=0.075, segments=6, mat_index=4)
        mid_x, mid_y = px + nx * 1.1, py + ny * 1.1
        tip_x, tip_y = px + nx * 2.5, py + ny * 2.5
        _add_strut(bm, (px, py, zl + 7.75), (mid_x, mid_y, zl + 8.95), radius=0.07, r_top=0.06, segments=6, mat_index=4)
        _add_strut(bm, (mid_x, mid_y, zl + 8.95), (tip_x, tip_y, zl + 9.25), radius=0.06, r_top=0.045, segments=6, mat_index=4)
        _add_box_prim(bm, (tip_x, tip_y, zl + 9.22), (0.95, 0.34, 0.12), yaw=math.atan2(ny, nx), mat_index=5)

    # 4. In-lane highway/bridge traffic is animated by `@city_life_h` (`lakhta_city_activity.py`);
    # keep all driving lanes on Primorskoye Shosse, Vysotnaya St, and Bobylka bridges completely clear.

    return _finalize_bmesh_obj(
        bm,
        "Mesh_Lakhta_Primorskoye_Shosse_And_Barriers",
        "Lakhta_Primorskoye_Shosse_And_Barriers",
        parent_col,
        [mat_asphalt, mat_white, mat_concrete, mat_acoustic, mat_pole, mat_lamp, mat_taillight, mat_glass, mat_sign_blue, mat_bus_azure],
        stage=3,
        uv_scale=0.12,
    )


def _build_sestroretsk_rail_novaya_lakhta_and_tpk(parent_col, mats, z_sampler=None):
    mat_ballast = _resolve_mat(mats, ["railway_ballast", "embankment"], "Fallback_Railway_Ballast", (0.28, 0.26, 0.24, 1.0), roughness=0.92)
    mat_granite = _resolve_mat(mats, ["waterfront_granite", "promenade_granite"], "Fallback_Station_Granite", (0.40, 0.41, 0.43, 1.0), roughness=0.52)
    mat_steel = _resolve_mat(mats, ["tram_rails_steel", "steel_columns", "brushed_stainless"], "Fallback_Rail_Steel", (0.52, 0.54, 0.57, 1.0), metallic=0.88, roughness=0.28)
    mat_canopy = _resolve_mat(mats, ["podium", "visitor_white_sculpt"], "Fallback_Station_Canopy", (0.78, 0.80, 0.82, 1.0), metallic=0.55, roughness=0.28)
    mat_glass = _resolve_mat(mats, ["atrium_clear_glass", "glass"], "Fallback_Station_Glass", (0.60, 0.78, 0.88, 1.0), roughness=0.08, alpha=0.45)
    mat_brick = _resolve_mat(mats, ["brick_industrial_tpk", "primorsky_brick_warm"], "Fallback_TPK_Brick_Beige", (0.70, 0.54, 0.39, 1.0), roughness=0.80)
    mat_cream = _resolve_mat(mats, ["travertine_warm", "primorsky_porcelain_cream"], "Fallback_TPK_Travertine_Cream", (0.82, 0.76, 0.65, 1.0), roughness=0.58)
    mat_louver = _resolve_mat(mats, ["aluminum_louver", "mullion", "crane_dark"], "Fallback_Utility_Louver", (0.20, 0.22, 0.25, 1.0), metallic=0.72, roughness=0.38)
    mat_lamp = _resolve_mat(
        mats, ["street_lamp_warm"], "Fallback_Station_Lamp_Warm", (1.0, 0.80, 0.45, 1.0),
        emission_color=(1.0, 0.78, 0.42, 1.0), emission_strength=12.0,
    )
    mat_asphalt = _resolve_mat(mats, ["road_asphalt"], "Fallback_Utility_Asphalt", (0.09, 0.095, 0.105, 1.0), roughness=0.74)
    mat_grass = _resolve_mat(mats, ["terrain_biome_grass", "promenade_lawn"], "Fallback_Corridor_Grass", (0.14, 0.28, 0.10, 1.0), roughness=0.84)
    mat_beacon = _resolve_mat(
        mats, ["beacon"], "Fallback_Chimney_Aviation_Red", (0.92, 0.10, 0.06, 1.0),
        emission_color=(0.95, 0.12, 0.06, 1.0), emission_strength=2.5,
    )
    mat_paint_red = _resolve_mat(
        None, [], "Mat_TPK_Chimney_Paint_Red", (0.68, 0.08, 0.05, 1.0),
        roughness=0.55, emission_strength=0.0,
    )
    mat_paint_white = _resolve_mat(
        None, [], "Mat_TPK_Chimney_Paint_White", (0.86, 0.86, 0.87, 1.0),
        roughness=0.55, emission_strength=0.0,
    )
    mat_white = _resolve_mat(mats, ["crosswalk_white_paint", "visitor_white_sculpt", "podium"], "Fallback_Tactile_White", (0.88, 0.88, 0.89, 1.0), roughness=0.42)
    mat_tactile_yellow = _resolve_mat(mats, ["visitor_tactile_yellow"], "Fallback_Tactile_Yellow", (0.92, 0.74, 0.08, 1.0), roughness=0.52)
    mat_train_silver = _resolve_mat(mats, ["rzd_lastochka_silver", "brushed_stainless"], "Fallback_RZD_Lastochka_Silver", (0.76, 0.78, 0.81, 1.0), metallic=0.82, roughness=0.25)
    mat_train_red = _resolve_mat(mats, ["rzd_lastochka_red"], "Fallback_RZD_Lastochka_Red", (0.78, 0.07, 0.08, 1.0), roughness=0.28)
    mat_train_glass = _resolve_mat(
        mats, ["rzd_lastochka_cabin_glass", "atrium_clear_glass"],
        "Fallback_RZD_Lastochka_Cabin_Glass", (0.08, 0.12, 0.16, 1.0),
        roughness=0.08, emission_color=(1.0, 0.82, 0.48, 1.0), emission_strength=0.85,
    )
    # Sprint 36 appended material slots (indices 19..24, preserving 0..18 unchanged)
    mat_station_granite_red = _resolve_mat(
        mats, ["station_granite_red"],
        "Fallback_Station_Granite_Red", (0.42, 0.24, 0.21, 1.0), roughness=0.34,
    )
    mat_bark = _resolve_mat(
        mats, ["baltic_tree_bark", "visitor_tree_bark"],
        "Fallback_Station_Tree_Bark", (0.24, 0.20, 0.17, 1.0), roughness=0.88,
    )
    mat_foliage_birch = _resolve_mat(
        mats, ["baltic_birch_foliage", "promenade_lawn"],
        "Fallback_Station_Birch_Foliage", (0.16, 0.30, 0.11, 1.0), roughness=0.58,
    )
    mat_foliage_pine = _resolve_mat(
        mats, ["baltic_pine_foliage", "baltic_birch_foliage"],
        "Fallback_Station_Pine_Foliage", (0.10, 0.20, 0.09, 1.0), roughness=0.62,
    )
    mat_wood = _resolve_mat(
        mats, ["visitor_wood_slat", "visitor_oak_treads"],
        "Fallback_Station_Wood_Slat", (0.42, 0.25, 0.13, 1.0), roughness=0.56,
    )
    mat_canopy_white = _resolve_mat(
        mats, ["visitor_white_sculpt", "podium"],
        "Fallback_Station_Canopy_White", (0.86, 0.87, 0.89, 1.0), metallic=0.32, roughness=0.26,
    )
    mat_dark_metal = _resolve_mat(
        mats, ["mullion", "crane_dark"],
        "Fallback_Station_Dark_Metal", (0.12, 0.13, 0.15, 1.0), metallic=0.82, roughness=0.32,
    )
    # Sprint 41 automotive shader slots (indices 26..28) for sculpted static parked cars & taxis
    mat_car_tire = _resolve_mat(
        mats, ["car_rubber_tire"],
        "Fallback_Car_Rubber_Tire", (0.07, 0.08, 0.09, 1.0), roughness=0.84,
    )
    mat_car_alloy = _resolve_mat(
        mats, ["car_alloy_wheel", "brushed_stainless"],
        "Fallback_Car_Alloy_Wheel", (0.72, 0.75, 0.78, 1.0), metallic=0.92, roughness=0.20,
    )
    mat_car_tail = _resolve_mat(
        mats, ["car_taillight_red"],
        "Fallback_Car_Taillight_Red", (0.72, 0.07, 0.09, 1.0), roughness=0.08,
        emission_color=(0.85, 0.06, 0.07, 1.0), emission_strength=0.45,
    )
    mat_car_glass = _resolve_mat(
        None, [],
        "Mat_Peninsula_Car_Tinted_Glass", (0.018, 0.024, 0.036, 1.0),
        metallic=0.18, roughness=0.045, emission_strength=0.0,
    )

    bm = bmesh.new()

    def _rail_z(x, y):
        zb = _terrain_z_at(x, y, z_sampler) + 0.95
        if 10.0 <= x <= 60.0 and 270.0 <= y <= 300.0:
            zb = max(zb, 2.35)
        return zb

    # 1. Twin-Track Sestroretsk Railway Embankment (Ballast), Sleepers, Twin Steel Rails & Overhead Catenary
    rail_pts = _resample_polyline(RAIL_ALIGNMENT, step=14.0)
    _add_extruded_strip(bm, rail_pts, 3.1, lambda x, y, i: _rail_z(x, y), lambda x, y, i: _rail_z(x, y) - 1.05, mat_top=0, mat_side=0)

    # Second passing/station track at +4.4m north offset through Novaia Lakhta & Lakhta Station (X[-440..+195])
    siding_pts = []
    for i, (px, py) in enumerate(rail_pts):
        if -440.0 <= px <= 195.0:
            p_p = rail_pts[max(0, i - 1)]
            p_n = rail_pts[min(len(rail_pts) - 1, i + 1)]
            dx, dy = p_n[0] - p_p[0], p_n[1] - p_p[1]
            ln = max(1e-4, math.hypot(dx, dy))
            siding_pts.append((px + (-dy / ln) * 4.4, py + (dx / ln) * 4.4))
    if len(siding_pts) >= 2:
        _add_extruded_strip(bm, siding_pts, 2.5, lambda x, y, i: _rail_z(x, y), lambda x, y, i: _rail_z(x, y) - 1.05, mat_top=0, mat_side=0)

    for track_pts in (rail_pts, siding_pts):
        if len(track_pts) < 2:
            continue
        for gauge_off in (-0.76, 0.76):
            r_side_pts = []
            for i, (px, py) in enumerate(track_pts):
                p_p = track_pts[max(0, i - 1)]
                p_n = track_pts[min(len(track_pts) - 1, i + 1)]
                dx, dy = p_n[0] - p_p[0], p_n[1] - p_p[1]
                ln = max(1e-4, math.hypot(dx, dy))
                r_side_pts.append((px + (-dy / ln) * gauge_off, py + (dx / ln) * gauge_off))
            _add_extruded_strip(bm, r_side_pts, 0.08, lambda x, y, i: _rail_z(x, y) + 0.22, lambda x, y, i: _rail_z(x, y) + 0.06, mat_top=2, mat_side=2)

    # Sleepers + Catenary Portals & longitudinal catenary contact wires
    dense_rail = _resample_polyline(RAIL_ALIGNMENT, step=1.8)
    prev_portal = None
    for i, (px, py) in enumerate(dense_rail):
        p_p = dense_rail[max(0, i - 1)]
        p_n = dense_rail[min(len(dense_rail) - 1, i + 1)]
        dx, dy = p_n[0] - p_p[0], p_n[1] - p_p[1]
        yaw = math.atan2(dy, dx)
        zr = _rail_z(px, py)
        if -680.0 <= px <= 480.0:
            _add_box_prim(bm, (px, py, zr + 0.05), (0.28, 2.55, 0.14), yaw=yaw, mat_index=1)
            if -430.0 <= px <= 190.0:
                ln = max(1e-4, math.hypot(dx, dy))
                nx, ny = -dy / ln, dx / ln
                _add_box_prim(bm, (px + nx * 4.4, py + ny * 4.4, zr + 0.05), (0.28, 2.55, 0.14), yaw=yaw, mat_index=1)
        if i % 24 == 0:
            ln = max(1e-4, math.hypot(dx, dy))
            nx, ny = -dy / ln, dx / ln
            s_max = 6.8 if -430.0 <= px <= 190.0 else 2.6
            for side in (-2.6, s_max):
                _add_strut(bm, (px + nx * side, py + ny * side, zr), (px + nx * side, py + ny * side, zr + 6.5), radius=0.12, segments=6, mat_index=2)
            _add_strut(bm, (px - nx * 2.7, py - ny * 2.7, zr + 6.3), (px + nx * (s_max + 0.1), py + ny * (s_max + 0.1), zr + 6.3), radius=0.09, segments=6, mat_index=2)
            _add_strut(bm, (px - nx * 2.7, py - ny * 2.7, zr + 5.35), (px + nx * (s_max + 0.1), py + ny * (s_max + 0.1), zr + 5.35), radius=0.05, segments=5, mat_index=2)
            if prev_portal is not None and -750.0 <= px <= 550.0:
                p0x, p0y, z0p = prev_portal
                _add_strut(bm, (p0x, p0y, z0p + 5.35), (px, py, zr + 5.35), radius=0.025, segments=4, mat_index=2)
                _add_strut(bm, (p0x, p0y, z0p + 6.15), (px, py, zr + 6.15), radius=0.020, segments=4, mat_index=2)
            prev_portal = (px, py, zr)

    # Rail bridge deck over Bobylka (way/711113310 X[23.2..43.8], Y[281.6..289.1])
    rail_br_poly = [
        (23.159, 286.765), (43.182, 289.149), (43.489, 286.575), (43.796, 284.002),
        (23.773, 281.606), (23.466, 284.180),
    ]
    _add_polygon_slab(bm, _ensure_ccw(rail_br_poly), z_top=2.32, z_bot=1.15, mat_top=0, mat_side=2, cap_bot=True)
    for px, py in ((24.0, 285.0), (43.0, 286.5)):
        _add_box_prim(bm, (px, py, -0.2), (3.6, 8.2, 4.4), yaw=0.12, mat_index=1)

    # 2. `ТПУ Новая Лахта` Station Hub: Sculptural Y-Rib Gull-Wing Canopy (ref_v_01),
    #    Yellow Tactile Boarding Strip (ref_v_03), Red-Granite Underpass Pavilions (ref_v_02) & Skybridge
    nl_a = Vector((-298.0, 299.6, 0.0))
    nl_b = Vector((-92.0, 281.2, 0.0))
    nl_dir = (nl_b - nl_a).normalized()
    nl_perp = Vector((-nl_dir.y, nl_dir.x, 0.0))  # points NORTH toward main track
    nl_yaw = math.atan2(nl_dir.y, nl_dir.x)
    nl_ctr = 0.5 * (nl_a + nl_b)
    nl_len = (nl_b - nl_a).length
    z_plat = _rail_z(nl_ctr.x, nl_ctr.y) + 1.15

    # Granite commuter platform + dark granite edge coping + bright yellow tactile safety strip (ref_v_03)
    _add_box_prim(bm, (nl_ctr.x, nl_ctr.y, z_plat - 0.58), (nl_len, 6.8, 1.16), yaw=nl_yaw, mat_index=1)
    # Track-facing (+nl_perp, North) bright yellow tactile safety stripe (#E0B020, mat=15) & overhang coping
    _add_box_prim(bm, (nl_ctr.x + nl_perp.x * 3.00, nl_ctr.y + nl_perp.y * 3.00, z_plat + 0.02), (nl_len, 0.46, 0.045), yaw=nl_yaw, mat_index=15)
    _add_box_prim(bm, (nl_ctr.x + nl_perp.x * 3.36, nl_ctr.y + nl_perp.y * 3.36, z_plat - 0.04), (nl_len, 0.24, 0.14), yaw=nl_yaw, mat_index=25)
    # South rear safety guardrail + low dark-granite curb along highway-facing edge
    _add_box_prim(bm, (nl_ctr.x - nl_perp.x * 3.25, nl_ctr.y - nl_perp.y * 3.25, z_plat + 0.03), (nl_len, 0.26, 0.08), yaw=nl_yaw, mat_index=25)
    for gi in range(29):
        gt = gi / 28.0
        gp = nl_a.lerp(nl_b, gt) - nl_perp * 3.28
        _add_strut(bm, (gp.x, gp.y, z_plat + 0.04), (gp.x, gp.y, z_plat + 1.12), radius=0.042, segments=6, mat_index=25)
    for rz_g in (0.56, 1.08):
        p_g0 = nl_a - nl_perp * 3.28
        p_g1 = nl_b - nl_perp * 3.28
        _add_strut(bm, (p_g0.x, p_g0.y, z_plat + rz_g), (p_g1.x, p_g1.y, z_plat + rz_g), radius=0.032, segments=5, mat_index=2)

    # Iconic `ref_v_01` Sculptural White Steel Gull-Wing Y-Rib Canopy along 176m of platform
    can_a = nl_a.lerp(nl_b, 0.07)
    can_b = nl_a.lerp(nl_b, 0.93)
    can_ctr = 0.5 * (can_a + can_b)
    can_len = (can_b - can_a).length
    z_spine = z_plat + 4.12
    spine_half = 0.96

    # Twin longitudinal white circular steel spine beams + central dark drainage trough + warm linear cove LEDs
    for sp_s in (-spine_half, +spine_half):
        sp0 = can_a + nl_perp * sp_s
        sp1 = can_b + nl_perp * sp_s
        _add_strut(bm, (sp0.x, sp0.y, z_spine), (sp1.x, sp1.y, z_spine), radius=0.15, segments=10, mat_index=24)
        # Warm linear LED strip recessed neatly along the underside of each longitudinal spine beam
        _add_box_prim(bm, (can_ctr.x + nl_perp.x * sp_s, can_ctr.y + nl_perp.y * sp_s, z_spine - 0.17), (can_len * 0.96, 0.12, 0.05), yaw=nl_yaw, mat_index=8)
    _add_box_prim(bm, (can_ctr.x, can_ctr.y, z_spine + 0.18), (can_len, 0.42, 0.14), yaw=nl_yaw, mat_index=25)

    # 15 Twin splayed white circular-tube V-columns with base plates, circular bolted flange hubs & cross-ties
    n_vcols = 15
    for k in range(n_vcols):
        t_v = (k + 0.5) / float(n_vcols)
        pv = can_a.lerp(can_b, t_v)
        # Circular steel base flange seated cleanly on granite platform
        _add_strut(bm, (pv.x, pv.y, z_plat), (pv.x, pv.y, z_plat + 0.12), radius=0.38, segments=10, mat_index=2)
        for sp_s in (-spine_half, +spine_half):
            # Splayed white V-column leg rising from base hub up to longitudinal spine pipe
            top_p = pv + nl_perp * sp_s
            _add_strut(bm, (pv.x, pv.y, z_plat + 0.10), (top_p.x, top_p.y, z_spine), radius=0.14, r_top=0.13, segments=10, mat_index=24)
            # Signature ref_v_01 circular bolted steel gusset flange hub at spine/V-leg node
            _add_strut(
                bm,
                (top_p.x - nl_dir.x * 0.18, top_p.y - nl_dir.y * 0.18, z_spine),
                (top_p.x + nl_dir.x * 0.18, top_p.y + nl_dir.y * 0.18, z_spine),
                radius=0.30, segments=10, mat_index=24,
            )
        # Transverse tubular tie strut linking left & right spine hubs
        p_l = pv - nl_perp * spine_half
        p_r = pv + nl_perp * spine_half
        _add_strut(bm, (p_l.x, p_l.y, z_spine), (p_r.x, p_r.y, z_spine), radius=0.11, segments=8, mat_index=24)

    # 35 Sweeping tapered white steel gull-wing Y-ribs arching gracefully upward to both cantilevered tips (ref_v_01)
    n_yribs = 35
    rib_us = [-3.95, -3.10, -2.25, -1.45, -0.85, 0.0, 0.85, 1.45, 2.25, 3.10, 3.95]
    rib_ws = [0.13, 0.15, 0.17, 0.19, 0.21, 0.22, 0.21, 0.19, 0.17, 0.15, 0.13]
    rib_hs = [0.14, 0.22, 0.30, 0.40, 0.48, 0.50, 0.48, 0.40, 0.30, 0.22, 0.14]

    def _gull_wing_z(u_val):
        # Smooth upward-sweeping gull-wing curve: saddle over twin spines, soaring upward to tips (+1.06m lift)
        au = abs(u_val) / 3.95
        return z_spine + 0.36 + 1.06 * (au ** 1.65)

    for ri in range(n_yribs):
        t_r = ri / float(n_yribs - 1)
        pr = can_a.lerp(can_b, t_r)
        rib_pts = [
            (pr.x + nl_perp.x * u_v, pr.y + nl_perp.y * u_v, _gull_wing_z(u_v))
            for u_v in rib_us
        ]
        _add_tapered_rib_beam(bm, rib_pts, rib_ws, rib_hs, nl_dir, mat_index=24)

    # Curved translucent skylight glass canopy wings & upturned white longitudinal eaves purlins
    for side_w in (-1.0, 1.0):
        # Upturned outer white fascia beam + mid-wing purlin
        for u_p, r_p in ((3.88, 0.095), (2.25, 0.070)):
            zp_e = _gull_wing_z(u_p) + 0.06
            ep0 = can_a + nl_perp * (side_w * u_p)
            ep1 = can_b + nl_perp * (side_w * u_p)
            _add_strut(bm, (ep0.x, ep0.y, zp_e), (ep1.x, ep1.y, zp_e), radius=r_p, segments=8, mat_index=24)
        # 4-strip curved laminated glass wing skin following the exact gull-wing profile
        wing_us = [0.22, 1.15, 2.08, 3.00, 3.86]
        for wi in range(len(wing_us) - 1):
            u0_w = side_w * wing_us[wi]
            u1_w = side_w * wing_us[wi + 1]
            z0_w = _gull_wing_z(wing_us[wi]) + 0.18
            z1_w = _gull_wing_z(wing_us[wi + 1]) + 0.18
            p00 = (can_a.x + nl_perp.x * u0_w, can_a.y + nl_perp.y * u0_w, z0_w)
            p10 = (can_b.x + nl_perp.x * u0_w, can_b.y + nl_perp.y * u0_w, z0_w)
            p11 = (can_b.x + nl_perp.x * u1_w, can_b.y + nl_perp.y * u1_w, z1_w)
            p01 = (can_a.x + nl_perp.x * u1_w, can_a.y + nl_perp.y * u1_w, z1_w)
            vs_top = [bm.verts.new(p) for p in (p00, p10, p11, p01)]
            vs_bot = [bm.verts.new((p[0], p[1], p[2] - 0.07)) for p in (p00, p10, p11, p01)]
            if side_w < 0.0:
                vs_top = list(reversed(vs_top))
                vs_bot = list(reversed(vs_bot))
            try:
                f_t = bm.faces.new(vs_top)
                f_t.material_index = 4
                f_b = bm.faces.new(list(reversed(vs_bot)))
                f_b.material_index = 4
            except ValueError:
                pass

    # Platform RZD Furniture: slatted timber benches, glazed windscreens, departure info totems & waste bins
    for k in range(n_vcols - 1):
        t_m = (k + 1.0) / float(n_vcols)
        pm = can_a.lerp(can_b, t_m)
        if k % 2 == 0:
            # Modern slatted timber RZD bench on dark-steel cantilever legs (placed at center line)
            _add_box_prim(bm, (pm.x, pm.y, z_plat + 0.44), (3.0, 0.56, 0.09), yaw=nl_yaw, mat_index=23)
            _add_box_prim(bm, (pm.x - nl_perp.x * 0.22, pm.y - nl_perp.y * 0.22, z_plat + 0.78), (3.0, 0.08, 0.42), yaw=nl_yaw, mat_index=23)
            for l_off in (-1.15, 0.0, +1.15):
                _add_box_prim(bm, (pm.x + nl_dir.x * l_off, pm.y + nl_dir.y * l_off, z_plat + 0.22), (0.09, 0.52, 0.44), yaw=nl_yaw, mat_index=25)
            # Paired cylindrical waste bin with yellow rim collar
            wb = pm + nl_dir * 2.15
            _add_strut(bm, (wb.x, wb.y, z_plat), (wb.x, wb.y, z_plat + 0.78), radius=0.22, segments=8, mat_index=25)
            _add_strut(bm, (wb.x, wb.y, z_plat + 0.74), (wb.x, wb.y, z_plat + 0.80), radius=0.23, segments=8, mat_index=15)
        else:
            # Glazed windbreak shelter panel + RZD departure info totem
            _add_box_prim(bm, (pm.x - nl_perp.x * 0.35, pm.y - nl_perp.y * 0.35, z_plat + 1.28), (3.8, 0.09, 2.35), yaw=nl_yaw, mat_index=4)
            for w_off in (-1.92, 0.0, 1.92):
                wp = pm - nl_perp * 0.35 + nl_dir * w_off
                _add_strut(bm, (wp.x, wp.y, z_plat), (wp.x, wp.y, z_plat + 2.48), radius=0.05, segments=6, mat_index=25)
            tot = pm + nl_dir * 2.65
            _add_box_prim(bm, (tot.x, tot.y, z_plat + 1.28), (0.72, 0.22, 2.55), yaw=nl_yaw, mat_index=25)
            _add_box_prim(bm, (tot.x, tot.y, z_plat + 2.32), (0.76, 0.25, 0.36), yaw=nl_yaw, mat_index=17)
            _add_box_prim(bm, (tot.x, tot.y, z_plat + 1.48), (0.60, 0.26, 1.08), yaw=nl_yaw, mat_index=8)

    # Two suspended illuminated RZD station nameplates "НОВАЯ ЛАХТА" along canopy
    for t_sg in (0.28, 0.72):
        sg_nl = can_a.lerp(can_b, t_sg)
        _add_box_prim(bm, (sg_nl.x, sg_nl.y, z_plat + 3.28), (5.2, 0.22, 0.82), yaw=nl_yaw, mat_index=17)
        for s_off in (-2.1, +2.1):
            sp_h = sg_nl + nl_dir * s_off
            _add_strut(bm, (sp_h.x, sp_h.y, z_plat + 3.68), (sp_h.x, sp_h.y, z_spine + 0.10), radius=0.04, segments=5, mat_index=2)
        _add_3d_text_to_bmesh(
            bm, "НОВАЯ ЛАХТА",
            (sg_nl.x - nl_perp.x * 0.14, sg_nl.y - nl_perp.y * 0.14, z_plat + 3.28),
            (math.pi * 0.5, 0.0, nl_yaw),
            size=0.44, extrude=0.025, mat_index=12,
        )
        _add_3d_text_to_bmesh(
            bm, "НОВАЯ ЛАХТА",
            (sg_nl.x + nl_perp.x * 0.14, sg_nl.y + nl_perp.y * 0.14, z_plat + 3.28),
            (math.pi * 0.5, 0.0, nl_yaw + math.pi),
            size=0.44, extrude=0.025, mat_index=12,
        )

    # North Underpass Entrance Pavilion (X[-306..-278], Y[312..320]) — ref_v_02 red-granite plinth & glass skylight roof
    z_vest = _terrain_z_at(-292.0, 316.0, z_sampler)
    _add_underpass_pavilion(
        bm, -292.0, 316.0, z_vest, yaw=-0.16, length=26.0, width=8.2,
        title="НОВАЯ ЛАХТА",
        mat_granite_red=19, mat_cream=6, mat_steel=2, mat_glass=4,
        mat_louver=25, mat_granite=1, mat_lamp=8, mat_red=17, mat_white=12,
    )
    # South Forecourt Underpass Entrance Pavilion (-56.0, 224.5) — directly visible & unobstructed in r2km_01!
    # (Strictly south of Primorskoye Shosse Y>=236.7 and north of Drivepark Y<=210.0)
    _add_underpass_pavilion(
        bm, -56.0, 224.5, 0.20, yaw=-0.06, length=18.0, width=6.6,
        title="НОВАЯ ЛАХТА",
        mat_granite_red=19, mat_cream=6, mat_steel=2, mat_glass=4,
        mat_louver=25, mat_granite=1, mat_lamp=8, mat_red=17, mat_white=12,
    )

    # Elevated Enclosed Pedestrian Skybridge spanning Sestroretsk Rail & Primorskoye Shosse
    # North Tower (-285, 306) -> South Tower (-278, 224) at Z_floor = +6.8m
    sb_a = Vector((-285.0, 306.0, 0.0))
    sb_b = Vector((-278.0, 224.0, 0.0))
    sb_dir = (sb_b - sb_a).normalized()
    sb_perp = Vector((-sb_dir.y, sb_dir.x, 0.0))
    sb_yaw = math.atan2(sb_dir.y, sb_dir.x)
    sb_ctr = 0.5 * (sb_a + sb_b)
    sb_len = (sb_b - sb_a).length
    z_sb = _terrain_z_at(sb_ctr.x, sb_ctr.y, z_sampler) + 6.8

    # Glazed tube deck, roof canopy, interior warm ceiling glow strip & diagonal steel truss frames
    _add_box_prim(bm, (sb_ctr.x, sb_ctr.y, z_sb - 0.25), (sb_len, 4.8, 0.50), yaw=sb_yaw, mat_index=3)
    _add_box_prim(bm, (sb_ctr.x, sb_ctr.y, z_sb + 1.65), (sb_len, 4.2, 3.20), yaw=sb_yaw, mat_index=4)
    _add_box_prim(bm, (sb_ctr.x, sb_ctr.y, z_sb + 3.40), (sb_len + 1.4, 5.2, 0.35), yaw=sb_yaw, mat_index=3)
    _add_box_prim(bm, (sb_ctr.x, sb_ctr.y, z_sb + 3.15), (sb_len * 0.94, 0.85, 0.08), yaw=sb_yaw, mat_index=8)
    for k in range(11):
        t = k / 10.0
        pt = sb_a.lerp(sb_b, t)
        for side in (-2.2, 2.2):
            _add_strut(bm, (pt.x + sb_perp.x * side, pt.y + sb_perp.y * side, z_sb), (pt.x + sb_perp.x * side, pt.y + sb_perp.y * side, z_sb + 3.35), radius=0.10, segments=6, mat_index=7)
    # North & South Elevator/Stair Towers + Mid-Span Concrete Pier between Rail & Highway
    for tx_s, ty_s in ((-285.0, 306.0), (-278.0, 224.0)):
        zt = _terrain_z_at(tx_s, ty_s, z_sampler)
        _add_box_prim(bm, (tx_s, ty_s, zt + 5.1), (6.4, 6.8, 10.2), yaw=sb_yaw, mat_index=4)
        _add_box_prim(bm, (tx_s, ty_s, zt + 10.3), (7.0, 7.4, 0.40), yaw=sb_yaw, mat_index=3)
        for corner_x in (-3.1, 3.1):
            for corner_y in (-3.3, 3.3):
                _add_strut(bm, (tx_s + corner_x, ty_s + corner_y, zt), (tx_s + corner_x, ty_s + corner_y, zt + 10.2), radius=0.14, segments=6, mat_index=7)
    # Mid-span pier on median between Rail & Highway (-281.5, 271.0)
    _add_strut(bm, (-281.5, 271.0, _terrain_z_at(-281.5, 271.0, z_sampler)), (-281.5, 271.0, z_sb - 0.3), radius=0.65, segments=10, mat_index=1)

    # 3. 70 MW `ТПК` Energy Center (X[-538.8..-513.9], Y[121.9..161.3]) — Articulated Brick + Louvers + Lattice Stack Tower
    tpk_cx, tpk_cy = -526.3, 141.6
    _add_box_prim(bm, (tpk_cx, tpk_cy, 7.2), (24.8, 39.2, 14.4), mat_index=5)
    # Granite plinth base + upper travertine cornice + roof parapet
    _add_box_prim(bm, (tpk_cx, tpk_cy, 0.8), (25.4, 39.8, 1.6), mat_index=1)
    _add_box_prim(bm, (tpk_cx, tpk_cy, 13.6), (25.5, 39.9, 1.4), mat_index=6)
    _add_box_prim(bm, (tpk_cx, tpk_cy, 14.6), (25.2, 39.6, 0.6), mat_index=7)
    # Vertical brick pilasters & recessed ribbed acoustic louver bays on all 4 facades (West/East & North/South)
    for bay_y in (-16.0, -11.2, -6.4, -1.6, 3.2, 8.0, 12.8, 17.6):
        _add_box_prim(bm, (tpk_cx - 12.55, tpk_cy + bay_y, 7.6), (0.45, 0.65, 11.8), mat_index=5)
        _add_box_prim(bm, (tpk_cx + 12.55, tpk_cy + bay_y, 7.6), (0.45, 0.65, 11.8), mat_index=5)
        if bay_y < 16.0:
            yc_bay = tpk_cy + bay_y + 2.4
            _add_box_prim(bm, (tpk_cx - 12.46, yc_bay, 7.4), (0.28, 3.4, 6.2), mat_index=7)
            _add_box_prim(bm, (tpk_cx + 12.46, yc_bay, 7.4), (0.28, 3.4, 6.2), mat_index=7)
            # Horizontal acoustic louver fin slats
            for lz in (5.0, 6.2, 7.4, 8.6, 9.8):
                _add_box_prim(bm, (tpk_cx - 12.60, yc_bay, lz), (0.14, 3.3, 0.14), mat_index=3)
                _add_box_prim(bm, (tpk_cx + 12.60, yc_bay, lz), (0.14, 3.3, 0.14), mat_index=3)
            # Upper clerestory glass strip & East service roll-up doors on bottom bays
            _add_box_prim(bm, (tpk_cx - 12.48, yc_bay, 11.8), (0.24, 3.6, 1.4), mat_index=4)
            _add_box_prim(bm, (tpk_cx + 12.48, yc_bay, 11.8), (0.24, 3.6, 1.4), mat_index=4)
            if bay_y in (-11.2, +3.2):
                _add_box_prim(bm, (tpk_cx + 12.52, yc_bay, 2.2), (0.24, 3.2, 3.8), mat_index=3)
                _add_box_prim(bm, (tpk_cx + 13.15, yc_bay, 4.25), (1.4, 3.8, 0.18), mat_index=7)

    for bay_x in (-9.6, -4.8, 0.0, 4.8, 9.6):
        _add_box_prim(bm, (tpk_cx + bay_x, tpk_cy - 19.75, 7.6), (0.65, 0.45, 11.8), mat_index=5)
        _add_box_prim(bm, (tpk_cx + bay_x, tpk_cy + 19.75, 7.6), (0.65, 0.45, 11.8), mat_index=5)
        if bay_x < 9.0:
            xc_bay = tpk_cx + bay_x + 2.4
            _add_box_prim(bm, (xc_bay, tpk_cy - 19.66, 7.4), (3.4, 0.28, 6.2), mat_index=7)
            _add_box_prim(bm, (xc_bay, tpk_cy + 19.66, 11.4), (3.6, 0.24, 1.8), mat_index=4)
            for lz in (5.2, 6.6, 8.0, 9.4):
                _add_box_prim(bm, (xc_bay, tpk_cy - 19.80, lz), (3.3, 0.14, 0.14), mat_index=3)

    # Exterior yard heat-exchanger pipe manifold rack along South-East TPK apron
    for py_m in (110.0, 116.0, 121.0):
        _add_strut(bm, (-513.5, py_m, 0.26), (-513.5, py_m, 5.4), radius=0.14, segments=6, mat_index=7)
        _add_strut(bm, (-507.5, py_m, 0.26), (-507.5, py_m, 5.4), radius=0.14, segments=6, mat_index=7)
        _add_strut(bm, (-513.8, py_m, 5.2), (-507.2, py_m, 5.2), radius=0.12, segments=6, mat_index=7)
    for px_p in (-512.4, -510.6, -508.8):
        _add_strut(bm, (px_p, 108.5, 5.65), (px_p, 124.5, 5.65), radius=0.34, segments=8, mat_index=3)

    # Rooftop mechanical penthouse + 6 chiller condenser fan cowls
    _add_box_prim(bm, (tpk_cx, tpk_cy - 4.0, 16.2), (14.5, 22.0, 3.0), mat_index=7)
    for fi in range(3):
        for fj in range(2):
            fx = tpk_cx - 3.6 + fj * 7.2
            fy = tpk_cy - 11.0 + fi * 6.5
            _add_strut(bm, (fx, fy, 17.7), (fx, fy, 19.0), radius=1.35, r_top=1.42, segments=12, mat_index=3)
            _add_strut(bm, (fx, fy, 17.7), (fx, fy, 18.8), radius=1.10, segments=10, mat_index=7)

    # 4 Surveyed Stainless Flue Stacks (node/5341227416..19) + Braced Steel Lattice Tower Frame + Catwalks
    chimneys = [(-519.183, 158.284), (-523.827, 158.340), (-529.064, 158.362), (-534.757, 158.173)]
    for ch_x, ch_y in chimneys:
        _add_strut(bm, (ch_x, ch_y, 14.5), (ch_x, ch_y, 38.6), radius=0.90, r_top=0.75, segments=12, mat_index=2)
        # Matte painted red & white aviation warning bands near top (Z=33..38.6m, zero neon glow)
        _add_strut(bm, (ch_x, ch_y, 33.2), (ch_x, ch_y, 35.0), radius=0.81, r_top=0.79, segments=12, mat_index=13)
        _add_strut(bm, (ch_x, ch_y, 35.0), (ch_x, ch_y, 36.8), radius=0.79, r_top=0.77, segments=12, mat_index=14)
        _add_strut(bm, (ch_x, ch_y, 36.8), (ch_x, ch_y, 38.6), radius=0.77, r_top=0.75, segments=12, mat_index=13)
        # Tiny pinpoint 0.12m red obstruction beacon at stack tip
        _add_strut(bm, (ch_x, ch_y + 0.72, 38.6), (ch_x, ch_y + 0.72, 38.82), radius=0.12, segments=8, mat_index=11)
        # Flue breeching duct connecting into boiler hall
        _add_strut(bm, (ch_x, ch_y, 16.5), (ch_x, ch_y - 5.2, 15.2), radius=0.68, segments=8, mat_index=2)

    # Braced steel lattice tower enclosing the 4 stacks (X[-536.6..-517.4], Y[156.2..160.2], Z=14.6..33.5m)
    x_l, x_r = -536.6, -517.4
    y_f, y_b = 156.4, 160.2
    for cx_f in (x_l, -526.8, x_r):
        for cy_f in (y_f, y_b):
            _add_strut(bm, (cx_f, cy_f, 14.5), (cx_f, cy_f, 33.5), radius=0.16, segments=6, mat_index=7)
    for z_lvl in (19.5, 24.5, 29.5, 33.5):
        _add_box_prim(bm, (tpk_cx, 158.3, z_lvl), (19.6, 4.1, 0.22), mat_index=7)
    # Diagonal X-bracing bays on North/South lattice faces
    for z0_b, z1_b in ((14.6, 19.5), (19.5, 24.5), (24.5, 29.5), (29.5, 33.5)):
        for x0_b, x1_b in ((x_l, -526.8), (-526.8, x_r)):
            for cy_f in (y_f, y_b):
                _add_strut(bm, (x0_b, cy_f, z0_b), (x1_b, cy_f, z1_b), radius=0.09, segments=5, mat_index=7)
                _add_strut(bm, (x1_b, cy_f, z0_b), (x0_b, cy_f, z1_b), radius=0.09, segments=5, mat_index=7)

    # Gatehouse, Perimeter Fence & Vertical Fence Posts + Sliding Gate around TPK (way/537949198)
    _add_box_prim(bm, (-507.5, 163.5, 1.9), (6.5, 4.5, 3.8), mat_index=6)
    _add_box_prim(bm, (-507.5, 163.5, 3.9), (7.2, 5.2, 0.30), mat_index=7)
    _add_box_prim(bm, (-507.5, 165.8, 2.3), (3.8, 0.16, 1.4), mat_index=4)
    tpk_yard = [(-551.197, 167.297), (-504.156, 163.108), (-504.150, 102.355), (-551.286, 102.355), (-551.197, 167.297)]
    _add_extruded_strip(bm, tpk_yard, 0.12, lambda x, y, i: 2.55, lambda x, y, i: 0.25, mat_top=7, mat_side=7)
    for fx_p, fy_p in _resample_polyline(tpk_yard, step=5.5):
        _add_box_prim(bm, (fx_p, fy_p, 1.48), (0.20, 0.20, 2.65), mat_index=7)

    # 4. `ПС 110 кВ Невская губа` Substation (X[-620.6..-586.5], Y[120.0..158.4]) + Outdoor 110kV GIS Yard
    sub_poly = [(-620.622, 122.866), (-617.329, 158.440), (-586.459, 155.588), (-589.753, 120.014)]
    _add_polygon_slab(bm, _ensure_ccw(sub_poly), z_top=11.6, z_bot=0.25, mat_top=7, mat_side=6, cap_bot=False)
    _add_box_prim(bm, (-603.5, 139.2, 10.9), (31.8, 35.8, 1.4), yaw=-0.09, mat_index=5)
    # 4-Facade pilasters, ribbed acoustic louver intake bays, control-room windows & East entry vestibule
    sub_yaw = -0.09
    ux_s, uy_s = math.cos(sub_yaw), math.sin(sub_yaw)
    nx_s, ny_s = -uy_s, ux_s
    for k in range(-2, 3):
        for side_s in (-1.0, +1.0):
            px_w = -603.5 + ux_s * (k * 6.5) + nx_s * (side_s * 17.85)
            py_w = 139.2 + uy_s * (k * 6.5) + ny_s * (side_s * 17.85)
            _add_box_prim(bm, (px_w, py_w, 6.2), (0.45, 0.55, 10.8), yaw=sub_yaw, mat_index=6)
            if k < 2:
                bx_w = px_w + ux_s * 3.25
                by_w = py_w + uy_s * 3.25
                _add_box_prim(bm, (bx_w, by_w, 6.8), (4.2, 0.24, 4.4), yaw=sub_yaw, mat_index=7)
                for lz in (5.1, 6.0, 6.9, 7.8):
                    _add_box_prim(bm, (bx_w + nx_s * side_s * 0.16, by_w + ny_s * side_s * 0.16, lz), (4.0, 0.12, 0.12), yaw=sub_yaw, mat_index=3)
        # West & East pilasters + acoustic louvers
        for side_w in (-1.0, +1.0):
            px_e = -603.5 + ux_s * (side_w * 15.5) + nx_s * (k * 7.2)
            py_e = 139.2 + uy_s * (side_w * 15.5) + ny_s * (k * 7.2)
            _add_box_prim(bm, (px_e, py_e, 6.2), (0.55, 0.45, 10.8), yaw=sub_yaw, mat_index=6)
            if k < 2:
                bx_e = px_e + nx_s * 3.6
                by_e = py_e + ny_s * 3.6
                _add_box_prim(bm, (bx_e, by_e, 6.8), (0.24, 4.4, 4.4), yaw=sub_yaw, mat_index=7)
                for lz in (5.1, 6.0, 6.9, 7.8):
                    _add_box_prim(bm, (bx_e + ux_s * side_w * 0.16, by_e + uy_s * side_w * 0.16, lz), (0.12, 4.2, 0.12), yaw=sub_yaw, mat_index=3)
                _add_box_prim(bm, (bx_e, by_e, 9.8), (0.22, 4.4, 1.4), yaw=sub_yaw, mat_index=4)
    # Control-room entry vestibule + canopy on East facade facing GIS transformers
    _add_box_prim(bm, (-587.6, 139.2, 2.2), (2.4, 5.2, 3.8), yaw=sub_yaw, mat_index=4)
    _add_box_prim(bm, (-587.2, 139.2, 4.3), (3.4, 6.0, 0.24), yaw=sub_yaw, mat_index=3)
    # Rooftop HVAC chillers on substation roof
    for hx_s in (-608.0, -599.0):
        _add_box_prim(bm, (hx_s, 139.2, 12.6), (5.2, 6.8, 1.9), yaw=sub_yaw, mat_index=7)
        _add_strut(bm, (hx_s, 137.4, 13.55), (hx_s, 137.4, 14.3), radius=1.05, segments=10, mat_index=3)
        _add_strut(bm, (hx_s, 141.0, 13.55), (hx_s, 141.0, 14.3), radius=1.05, segments=10, mat_index=3)

    # Outdoor 110kV Transformer Bays (Radiator Fins + Conservator Tanks + Ribbed Bushings + Busbars) & GIS Fence
    for ti in range(3):
        tx_t = -578.0 + ti * 9.0
        ty_t = 138.0
        # Concrete pad + oil-containment bund curb
        _add_box_prim(bm, (tx_t, ty_t, 0.45), (5.8, 7.4, 0.40), mat_index=1)
        _add_box_prim(bm, (tx_t, ty_t, 2.35), (3.2, 4.8, 3.4), mat_index=7)
        # 6 Radiator cooling fin banks (3 on West, 3 on East) + top/bottom header pipes
        for side_r in (-1.0, +1.0):
            for ri_y in (-1.45, 0.0, +1.45):
                _add_box_prim(bm, (tx_t + side_r * 2.05, ty_t + ri_y, 2.35), (0.85, 0.95, 2.45), mat_index=3)
                for fin_k in (-0.32, 0.0, +0.32):
                    _add_box_prim(bm, (tx_t + side_r * 2.05, ty_t + ri_y + fin_k, 2.35), (0.94, 0.06, 2.52), mat_index=7)
        # Cylindrical oil conservator expansion tank above main tank
        _add_strut(bm, (tx_t - 0.9, ty_t - 1.9, 4.75), (tx_t - 0.9, ty_t + 1.9, 4.75), radius=0.46, segments=10, mat_index=3)
        _add_strut(bm, (tx_t - 0.9, ty_t - 1.1, 4.05), (tx_t - 0.9, ty_t - 1.1, 4.55), radius=0.07, segments=5, mat_index=7)
        _add_strut(bm, (tx_t - 0.9, ty_t + 1.1, 4.05), (tx_t - 0.9, ty_t + 1.1, 4.55), radius=0.07, segments=5, mat_index=7)
        # 3 Ribbed porcelain HV bushings + suspension leads up to overhead 110kV busbar
        for bi in (-1.2, 0.0, 1.2):
            _add_strut(bm, (tx_t + bi, ty_t + 0.4, 4.05), (tx_t + bi, ty_t + 0.4, 5.65), radius=0.14, r_top=0.08, segments=8, mat_index=3)
            _add_strut(bm, (tx_t + bi, ty_t + 0.4, 5.65), (tx_t + bi, ty_t + 0.4, 8.6), radius=0.035, segments=5, mat_index=2)
            for b_skirt in (4.45, 4.85, 5.25):
                _add_strut(bm, (tx_t + bi, ty_t + 0.4, b_skirt), (tx_t + bi, ty_t + 0.4, b_skirt + 0.07), radius=0.20, segments=8, mat_index=14)
    for gx in (-582.0, -569.0, -556.0):
        _add_strut(bm, (gx, 126.0, 0.25), (gx, 126.0, 8.8), radius=0.16, segments=6, mat_index=2)
        _add_strut(bm, (gx, 150.0, 0.25), (gx, 150.0, 8.8), radius=0.16, segments=6, mat_index=2)
        _add_strut(bm, (gx, 125.6, 8.6), (gx, 150.4, 8.6), radius=0.14, segments=6, mat_index=2)
    # 3-phase longitudinal overhead tubular busbars across all 3 portal gantries (staying Y >= 121m clear of KZ-2)
    for by_bus in (130.0, 138.0, 146.0):
        _add_strut(bm, (-582.5, by_bus, 8.65), (-555.5, by_bus, 8.65), radius=0.06, segments=6, mat_index=2)
    gis_fence = [(-585.5, 120.8), (-552.5, 120.8), (-552.5, 156.5), (-585.5, 156.5), (-585.5, 120.8)]
    _add_extruded_strip(bm, gis_fence, 0.10, lambda x, y, i: 2.45, lambda x, y, i: 0.25, mat_top=7, mat_side=7)
    for fx_p, fy_p in _resample_polyline(gis_fence, step=5.0):
        _add_box_prim(bm, (fx_p, fy_p, 1.40), (0.16, 0.16, 2.50), mat_index=7)

    # 5. Articulated `Газпром Лахта` Utility Buildings (way/371189767/68), `Драйвпарк` & Fuel Stations
    for b_idx, (ux, uy, uw, ud, uh, mat_w) in enumerate((
        (-454.5, 114.6, 49.6, 13.5, 8.6, 6),
        (-447.7, 139.3, 49.2, 15.8, 9.4, 5),
        (-67.2, 199.0, 51.6, 22.0, 7.2, 6),  # Драйвпарк (way/92352295)
    )):
        # Solid core + granite plinth + dark interior depth wall + upper parapet cornice
        _add_box_prim(bm, (ux, uy, uh * 0.5 + 0.2), (uw, ud, uh), mat_index=mat_w)
        _add_box_prim(bm, (ux, uy, 0.52), (uw + 0.36, ud + 0.36, 0.65), mat_index=1)
        _add_box_prim(bm, (ux, uy, uh + 0.35), (uw + 0.70, ud + 0.70, 0.55), mat_index=7)
        # Double-level glazed ribbon windows + dark mullions around all 4 facades
        _add_box_prim(bm, (ux, uy, uh * 0.64 + 0.2), (uw + 0.14, ud + 0.14, 1.85), mat_index=4)
        _add_box_prim(bm, (ux, uy, uh * 0.30 + 0.2), (uw + 0.14, ud + 0.14, 1.75), mat_index=4)
        # Vertical architectural pilasters along North & South facades every ~5.4m
        n_pil = max(4, int(uw / 5.4))
        for pi in range(n_pil + 1):
            px_pil = ux - uw * 0.5 + uw * (pi / n_pil)
            _add_box_prim(bm, (px_pil, uy - ud * 0.5 - 0.12, uh * 0.5 + 0.2), (0.55, 0.34, uh), mat_index=7)
            _add_box_prim(bm, (px_pil, uy + ud * 0.5 + 0.12, uh * 0.5 + 0.2), (0.55, 0.34, uh), mat_index=7)
        # End-wall pilasters & louvered mechanical panels on West & East facades
        for sy_p in (-ud * 0.32, 0.0, +ud * 0.32):
            _add_box_prim(bm, (ux - uw * 0.5 - 0.12, uy + sy_p, uh * 0.5 + 0.2), (0.34, 0.55, uh), mat_index=7)
            _add_box_prim(bm, (ux + uw * 0.5 + 0.12, uy + sy_p, uh * 0.5 + 0.2), (0.34, 0.55, uh), mat_index=7)
        # South cantilevered entrance canopy + glazed lobby door + warm soffit light
        _add_box_prim(bm, (ux, uy - ud * 0.5 - 0.08, 2.0), (5.6, 0.30, 3.6), mat_index=4)
        _add_box_prim(bm, (ux, uy - ud * 0.5 - 1.35, 3.95), (6.8, 2.8, 0.24), mat_index=3)
        _add_box_prim(bm, (ux, uy - ud * 0.5 - 1.15, 3.80), (5.2, 0.45, 0.08), mat_index=8)
        # Драйвпарк-specific South auto-service glass roll-up bays & facade fin louvers
        if b_idx == 2:
            for bay_dx in (-18.0, -9.5, +9.5, +18.0):
                _add_box_prim(bm, (ux + bay_dx, uy - ud * 0.5 - 0.08, 2.15), (4.6, 0.22, 3.5), mat_index=7)
                _add_box_prim(bm, (ux + bay_dx, uy - ud * 0.5 - 0.16, 2.55), (4.1, 0.14, 2.2), mat_index=4)
        # Rooftop mechanical penthouse + cylindrical chiller condenser cowls
        _add_box_prim(bm, (ux, uy, uh + 1.25), (uw * 0.42, ud * 0.42, 1.4), mat_index=7)
        for ch_ox in (-uw * 0.14, +uw * 0.14):
            _add_strut(bm, (ux + ch_ox, uy, uh + 1.95), (ux + ch_ox, uy, uh + 2.65), radius=0.95, segments=10, mat_index=3)

    # `Газпромнефть` (way/92352296) & `Роснефть` (way/104045975) Fuel Stations: Branded Canopies, Pump Dispensers, Shop & Totems
    for f_idx, (fx, fy, fw, fd) in enumerate(((-138.0, 195.0, 21.0, 14.0), (-195.6, 186.2, 11.0, 21.0))):
        _add_box_prim(bm, (fx, fy, 5.4), (fw, fd, 0.90), mat_index=3)
        # Branded fascia accent trim (crimson/red on Rosneft/GPN trim) + under-canopy luminaire strips
        _add_box_prim(bm, (fx, fy, 5.55), (fw + 0.12, fd + 0.12, 0.28), mat_index=(17 if f_idx == 1 else 7))
        for lx_s in ((-fw * 0.22, +fw * 0.22) if fw > fd else (0.0,)):
            _add_box_prim(bm, (fx + lx_s, fy, 4.92), (fw * 0.28, fd * 0.65, 0.10), mat_index=8)
        for sx in (-fw * 0.30, fw * 0.30):
            for sy in (-fd * 0.30, fd * 0.30):
                _add_strut(bm, (fx + sx, fy + sy, 0.16), (fx + sx, fy + sy, 4.95), radius=0.22, segments=8, mat_index=7)
        # Raised pump islands + twin digital fuel dispenser cabinets + protective bollards
        island_offsets = ((-4.2, 0.0), (+4.2, 0.0)) if fw > fd else ((0.0, -4.4), (0.0, +4.4))
        for ix, iy in island_offsets:
            px_i, py_i = fx + ix, fy + iy
            is_w, is_d = (1.6, 5.2) if fw > fd else (5.2, 1.6)
            _add_box_prim(bm, (px_i, py_i, 0.26), (is_w, is_d, 0.24), mat_index=1)
            for disp_off in (-1.3, +1.3):
                dx_i = px_i + (0.0 if fw > fd else disp_off)
                dy_i = py_i + (disp_off if fw > fd else 0.0)
                _add_box_prim(bm, (dx_i, dy_i, 1.05), (0.95, 0.68, 1.35), yaw=(0.0 if fw > fd else math.pi * 0.5), mat_index=14)
                _add_box_prim(bm, (dx_i, dy_i, 1.25), (0.72, 0.72, 0.36), yaw=(0.0 if fw > fd else math.pi * 0.5), mat_index=7)
    # Fuel Station Convenience Store Pavilion (-142.0, 213.0) + Two Fuel Price Totem Pylons
    _add_box_prim(bm, (-142.0, 213.0, 2.2), (13.5, 8.5, 4.0), mat_index=6)
    _add_box_prim(bm, (-142.0, 213.0, 4.35), (14.6, 9.6, 0.38), mat_index=7)
    _add_box_prim(bm, (-142.0, 208.7, 1.95), (11.2, 0.20, 2.8), mat_index=4)
    _add_box_prim(bm, (-142.0, 207.8, 3.65), (12.0, 2.0, 0.22), mat_index=3)
    for mp in (-148.6, -144.2, -139.8, -135.4):
        _add_box_prim(bm, (mp, 208.65, 2.2), (0.32, 0.28, 4.0), mat_index=7)
    for tx_p, ty_p in ((-124.5, 173.0), (-184.5, 171.0)):
        _add_box_prim(bm, (tx_p, ty_p, 3.2), (1.45, 0.48, 6.2), mat_index=7)
        _add_box_prim(bm, (tx_p, ty_p, 5.1), (1.52, 0.52, 1.4), mat_index=17)
        _add_box_prim(bm, (tx_p, ty_p, 3.4), (1.28, 0.52, 1.6), mat_index=8)

    # Off-lane Sculpted 3D Static Parked Commuter Cars & Yellow-Roof Taxis (10 vehicles total, ZERO LEGO boxes!)
    # Body mats: 25=graphite dark, 14=pearl white, 16=metallic silver, 15=taxi yellow, 3=champagne silver
    parked_cars = [
        # Drivepark parking stalls (4)
        (-83.0, 179.5, math.pi * 0.5, "sedan", 25, False),
        (-75.0, 179.5, math.pi * 0.5, "suv", 14, False),
        (-60.0, 179.5, math.pi * 0.5, "sedan", 16, False),
        (-52.0, 179.5, math.pi * 0.5, "suv", 25, False),
        # Fuel station pump bays (2)
        (-138.0, 191.6, 0.0, "sedan", 16, False),
        (-198.2, 186.2, math.pi * 0.5, "suv", 14, False),
        # Novaya Lakhta South Forecourt commuter drop-off & taxi bays along Y=214.0 (4)
        (-86.0, 214.0, 0.0, "sedan", 14, True),    # White commuter taxi + yellow roof light & stripe
        (-79.5, 214.0, 0.0, "sedan", 15, True),    # Bright yellow taxi + roof light
        (-62.0, 214.0, math.pi, "suv", 25, False), # Graphite crossover/SUV
        (-55.0, 214.0, math.pi, "sedan", 16, False), # Metallic silver executive sedan
    ]
    for vx, vy, vyaw, vkind, vmat, is_taxi in parked_cars:
        _add_detailed_vehicle(
            bm, vx, vy, 0.16, vyaw,
            kind=vkind, body_mat=vmat, glass_mat=29,
            wheel_mat=26, head_mat=12, tail_mat=28,
            rim_mat=27, trim_mat=25, plate_mat=12,
            is_taxi=is_taxi, taxi_mat=15,
        )
    # Crisp painted parking bay stall markings for the commuter drop-off & Drivepark bays
    for px_s in (-89.2, -82.7, -76.2, -65.2, -58.5, -51.8):
        _add_box_prim(bm, (px_s, 214.0, 0.172), (0.14, 2.4, 0.016), mat_index=12)
    for px_s in (-86.2, -79.0, -71.5, -63.5, -56.0, -48.5):
        _add_box_prim(bm, (px_s, 179.5, 0.172), (0.14, 4.8, 0.016), mat_index=12)

    # Forecourt parking-lot & commuter plaza luminaire poles
    for lx_p, ly_p in (
        (-104.0, 171.5), (-80.0, 171.5), (-56.0, 171.5), (-158.0, 171.5),
        (-116.0, 220.5), (-92.0, 220.5), (-68.0, 220.5), (-44.0, 220.5),
        (-40.5, 184.0), (-40.5, 202.0),
    ):
        _add_strut(bm, (lx_p, ly_p, 0.16), (lx_p, ly_p, 5.4), radius=0.085, segments=6, mat_index=25)
        _add_box_prim(bm, (lx_p, ly_p + 0.45, 5.45), (0.34, 1.05, 0.11), mat_index=25)
        _add_box_prim(bm, (lx_p, ly_p + 0.72, 5.36), (0.26, 0.52, 0.06), mat_index=8)

    # 6. Crisp 3D Asphalt Service Yards, Natural Organic Green Embankments & Landscaped Commuter Forecourt Plaza
    # Utility yards at Z=+0.26m south of Vysotnaya St (strictly outside KZ-2 buildings & Y<=140m north apron)
    utility_asphalt_pads = [
        [(-638.0, 102.0), (-552.0, 102.0), (-552.0, 170.0), (-638.0, 175.0)],  # Nevskaya Guba + GIS yard
        [(-552.0, 102.0), (-503.0, 102.0), (-503.0, 165.0), (-552.0, 169.0)],  # TPK yard
        [(-484.0, 106.0), (-420.0, 106.0), (-420.0, 152.0), (-484.0, 152.0)],  # Gazprom Lakhta yard
    ]
    for pad in utility_asphalt_pads:
        _add_polygon_slab(bm, _ensure_ccw(pad), z_top=0.26, z_bot=-0.05, mat_top=9, mat_side=1)

    # Smooth Viaduct North Connector (X=-258.6..252.8, Y=153.5..243.1) + Skybridge South Service Drive
    for conn_pts, hw_c in (
        ([(-258.6, 153.5), (-255.5, 198.0), (-252.8, 243.1)], 3.8),
        ([(-278.0, 155.5), (-278.0, 224.0)], 3.2),
        ([(-526.0, 164.0), (-526.0, 178.0)], 3.2),
        ([(-448.0, 150.0), (-448.0, 168.0)], 3.2),
    ):
        _add_extruded_strip(bm, conn_pts, hw_c, lambda x, y, i: 0.17, lambda x, y, i: -0.02, mat_top=9, mat_side=1)

    # Natural contoured organic green embankments (replacing bare flat striped triangles in r2km_01;
    # strictly clear of Vysotnaya St, Primorskoye Shosse & twin North Harbor ramps X in [-0.5..16.5]!)
    corridor_embankments = [
        ([(-622.0, 204.0), (-512.0, 192.0), (-516.0, 290.0), (-618.0, 326.0)], 1.05),
        ([(-504.0, 190.0), (-420.0, 180.0), (-296.0, 166.0), (-296.0, 244.0), (-506.0, 292.0)], 1.15),
        ([(-248.0, 165.0), (-205.0, 165.0), (-205.0, 240.0), (-248.0, 244.0)], 0.95),
        ([(-185.0, 165.0), (-152.0, 165.0), (-152.0, 236.0), (-185.0, 238.0)], 0.72),
        ([(-122.0, 165.0), (-96.0, 165.0), (-96.0, 210.0), (-122.0, 212.0)], 0.68),
        # r2km_01 foreground-left hero embankments with softly chamfered organic contours
        ([(-36.5, 166.0), (-30.0, 164.8), (-4.0, 165.0), (-1.4, 170.0), (-1.4, 218.0), (-5.5, 224.5), (-32.0, 232.0), (-37.2, 226.0)], 1.48),
        ([(17.6, 195.0), (22.5, 186.5), (29.5, 180.5), (36.2, 179.5), (36.8, 227.5), (27.5, 229.5), (17.4, 225.5)], 1.26),
    ]
    for e_idx, (lw, z_cr) in enumerate(corridor_embankments):
        _add_organic_berm(bm, lw, z_base=0.06, z_crest=z_cr, rings=4, seed=e_idx + 11, mat_index=10)

    # Natural Baltic coastal riprap boulders softening the East waterside embankment toe along Bobylka channel
    for b_i, (bx_r, by_r, br_r) in enumerate((
        (21.0, 188.5, 0.72), (24.8, 184.0, 0.85), (28.8, 180.8, 0.78), (33.0, 179.8, 0.92),
        (36.2, 183.5, 0.74), (36.6, 191.0, 0.86), (36.8, 199.5, 0.80), (36.8, 208.5, 0.88),
        (36.8, 217.5, 0.76), (36.5, 225.5, 0.82),
    )):
        _add_leaf_tuft(bm, (bx_r, by_r, 0.14), br_r * 1.15, br_r * 0.90, br_r * 0.58, yaw=b_i * 0.9, pitch=0.08, mat_index=1)

    # Multi-branch Baltic birch & pine trees + ornamental shrubs naturally clustered across the embankments
    embankment_trees = [
        # West hero embankment (-37..-1.4, 165..232) — lush natural Baltic grove in r2km_01 foreground-left!
        (-28.0, 177.0, 0.82, 8.2, 2.7, "birch", 1),
        (-18.5, 173.5, 0.80, 8.8, 2.6, "pine", 2),
        (-9.0,  176.5, 0.72, 7.6, 2.4, "birch", 21),
        (-25.0, 192.0, 1.25, 9.2, 2.9, "birch", 3),
        (-13.5, 189.0, 1.18, 8.4, 2.5, "pine", 4),
        (-31.0, 204.0, 0.96, 7.8, 2.5, "pine", 22),
        (-19.5, 206.0, 1.32, 9.0, 2.8, "birch", 6),
        (-9.5,  204.0, 1.02, 8.0, 2.4, "birch", 23),
        (-28.5, 218.0, 0.88, 7.6, 2.5, "birch", 5),
        (-15.0, 218.0, 1.05, 8.2, 2.5, "pine", 7),
        (-22.5, 226.0, 0.74, 7.4, 2.4, "birch", 8),
        # East waterside embankment (17.4..36.8, 179.5..229.5) — lush Nordic shoreline copse!
        (29.5,  188.0, 0.74, 7.8, 2.5, "birch", 9),
        (24.0,  198.0, 1.06, 8.8, 2.7, "pine", 10),
        (32.0,  202.0, 0.92, 7.6, 2.4, "birch", 11),
        (22.5,  211.0, 1.10, 8.6, 2.7, "birch", 12),
        (31.0,  214.0, 0.98, 8.2, 2.5, "pine", 24),
        (26.5,  223.0, 0.86, 7.4, 2.4, "birch", 13),
        # West corridor embankments (-248..-100) for continuous lush skyline depth
        (-112.0, 178.0, 0.55, 7.6, 2.5, "birch", 14),
        (-104.0, 196.0, 0.60, 8.2, 2.5, "pine", 15),
        (-168.0, 184.0, 0.62, 7.8, 2.6, "birch", 16),
        (-172.0, 218.0, 0.64, 8.4, 2.5, "pine", 17),
        (-226.0, 186.0, 0.82, 8.6, 2.7, "birch", 18),
        (-222.0, 218.0, 0.86, 9.0, 2.6, "pine", 19),
    ]
    for tx_e, ty_e, tz_e, th_e, tr_e, sp_e, sd_e in embankment_trees:
        _add_botanical_tree(
            bm, tx_e, ty_e, tz_e, h=th_e, r_crown=tr_e, species=sp_e, seed=sd_e,
            bark_mat=20, fol_mat_birch=21, fol_mat_pine=22,
        )
    for sh_i, (sx_e, sy_e, sz_e) in enumerate((
        (-33.0, 171.0, 0.52), (-23.0, 169.5, 0.56), (-12.5, 170.5, 0.52), (-6.0, 184.0, 0.55),
        (-32.0, 188.0, 0.72), (-15.5, 199.0, 1.24), (-29.0, 222.0, 0.68), (-8.5, 215.0, 0.72),
        (23.5, 190.5, 0.62), (33.0, 193.0, 0.68), (27.5, 206.0, 1.10), (33.5, 209.0, 0.74),
        (28.5, 220.0, 0.92), (21.5, 222.0, 0.72),
    )):
        _add_ornamental_shrub(bm, sx_e, sy_e, sz_e, r=1.18, h=0.92, seed=sh_i + 3, fol_mat=(21 if sh_i % 2 == 0 else 22))

    # Asphalt forecourt aprons + Landscaped Granite Commuter Forecourt Plaza (bus shelter, bike rack, planters, crosswalks)
    service_aprons = [
        [(-204.0, 164.0), (-38.0, 164.0), (-38.0, 234.0), (-204.0, 242.0)],
        [(-296.0, 212.0), (-260.0, 212.0), (-260.0, 250.0), (-296.0, 254.0)],
        [(-326.0, 304.0), (-262.0, 304.0), (-262.0, 336.0), (-326.0, 342.0)],
    ]
    for ap in service_aprons:
        _add_polygon_slab(bm, _ensure_ccw(ap), z_top=0.16, z_bot=-0.08, mat_top=9, mat_side=1)

    # Granite commuter promenade decks framing the South Underpass Pavilion, Drivepark & Bus Stop (Z=+0.22m)
    commuter_granite_decks = [
        [(-124.0, 217.5), (-38.0, 217.5), (-38.0, 233.0), (-124.0, 234.0)],
        [(-42.5, 165.0), (-37.5, 165.0), (-37.5, 218.0), (-42.5, 218.0)],
        [(-56.0, 165.5), (-42.0, 165.5), (-42.0, 172.0), (-56.0, 172.0)],
    ]
    for g_deck in commuter_granite_decks:
        _add_polygon_slab(bm, _ensure_ccw(g_deck), z_top=0.22, z_bot=0.06, mat_top=1, mat_side=7)
    # Architectural dark-granite paving banding across the north commuter plaza
    for bx_band in (-118.0, -102.0, -86.0, -70.0, -40.0):
        _add_box_prim(bm, (bx_band, 225.2, 0.226), (0.38, 15.2, 0.016), mat_index=7)

    # Raised granite tree planters with multi-branch birch trees & ornamental shrubs (clear of South Underpass Pavilion at X=-65..-47!)
    for p_i, (plx, ply) in enumerate((
        (-112.0, 226.5), (-96.0, 226.5), (-80.0, 226.5), (-41.5, 228.5),
    )):
        _add_box_prim(bm, (plx, ply, 0.42), (3.4, 3.4, 0.44), mat_index=1)
        _add_box_prim(bm, (plx, ply, 0.60), (2.8, 2.8, 0.14), mat_index=10)
        _add_botanical_tree(bm, plx, ply, 0.64, h=6.8 + 0.35 * (p_i % 3), r_crown=2.25, species="birch", seed=40 + p_i, bark_mat=20, fol_mat_birch=21, fol_mat_pine=22)
        _add_ornamental_shrub(bm, plx + 0.85, ply - 0.75, 0.64, r=0.68, h=0.56, seed=50 + p_i, fol_mat=21)

    # South planter islands along Vysotnaya forecourt edge + botanical street trees
    for pl_poly in (
        [(-93.0, 166.0), (-57.0, 166.0), (-57.0, 171.0), (-93.0, 171.0)],
        [(-170.0, 166.0), (-118.0, 166.0), (-118.0, 171.0), (-170.0, 171.0)],
    ):
        _add_polygon_slab(bm, _ensure_ccw(pl_poly), z_top=0.28, z_bot=0.10, mat_top=10, mat_side=1)
    for st_i, (stx, sty) in enumerate(((-86.0, 168.5), (-74.0, 168.5), (-63.0, 168.5), (-158.0, 168.5), (-136.0, 168.5))):
        _add_botanical_tree(bm, stx, sty, 0.28, h=6.8 + 0.3 * (st_i % 2), r_crown=2.25, species="birch", seed=60 + st_i, bark_mat=20, fol_mat_birch=21, fol_mat_pine=22)

    # Modern glazed commuter bus stop shelter (facing Vysotnaya) & 8-hoop stainless bike parking rack (beside South Underpass!)
    _add_commuter_bus_shelter(bm, -49.0, 168.5, 0.22, yaw=0.0, mat_louver=25, mat_glass=4, mat_wood=23, mat_lamp=8, mat_tactile=15, mat_red=17, mat_steel=2)
    _add_bike_rack(bm, -72.0, 220.5, 0.22, yaw=0.0, n_hoops=8, mat_granite=1, mat_steel=2)

    # Crisp white zebra pedestrian crosswalks linking Bus Stop, Drivepark & South Underpass Pavilion
    for cw_x, cw_y, cw_yaw in ((-48.5, 174.2, math.pi * 0.5), (-103.5, 214.0, math.pi * 0.5), (-70.0, 214.0, math.pi * 0.5)):
        c_ux, c_uy = math.cos(cw_yaw), math.sin(cw_yaw)
        c_nx, c_ny = -c_uy, c_ux
        for bi in range(-2, 3):
            sx_b = cw_x + c_nx * (bi * 0.85)
            sy_b = cw_y + c_ny * (bi * 0.85)
            _add_box_prim(bm, (sx_b, sy_b, 0.174), (3.1, 0.42, 0.018), yaw=cw_yaw, mat_index=12)

    # 7. Overhead District-Heating Pipe Bridge (way/171095427) — Matte insulated cladding + steel expansion collars
    for pipe_line in (PIPE_BRIDGE_WAY, PIPE_BRIDGE_NORTH_SPUR):
        p_pts = _resample_polyline(pipe_line, step=24.0)
        for i in range(len(p_pts) - 1):
            p0, p1 = p_pts[i], p_pts[i + 1]
            z0 = _terrain_z_at(p0[0], p0[1], z_sampler) + 6.8
            z1 = _terrain_z_at(p1[0], p1[1], z_sampler) + 6.8
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            ln = max(1e-4, math.hypot(dx, dy))
            nx, ny = -dy / ln, dx / ln
            for off in (-0.62, 0.62):
                _add_strut(bm, (p0[0] + nx * off, p0[1] + ny * off, z0), (p1[0] + nx * off, p1[1] + ny * off, z1), radius=0.42, segments=8, mat_index=3)
                # Steel expansion joint collar near each portal
                _add_strut(bm, (p0[0] + nx * off, p0[1] + ny * off, z0 - 0.01), (p0[0] + nx * off + (dx / ln) * 0.45, p0[1] + ny * off + (dy / ln) * 0.45, z0), radius=0.48, segments=8, mat_index=7)
            _add_strut(bm, (p0[0] - nx * 1.1, p0[1] - ny * 1.1, _terrain_z_at(p0[0], p0[1], z_sampler)), (p0[0] - nx * 1.1, p0[1] - ny * 1.1, z0 + 0.5), radius=0.16, segments=6, mat_index=7)
            _add_strut(bm, (p0[0] + nx * 1.1, p0[1] + ny * 1.1, _terrain_z_at(p0[0], p0[1], z_sampler)), (p0[0] + nx * 1.1, p0[1] + ny * 1.1, z0 + 0.5), radius=0.16, segments=6, mat_index=7)
            _add_strut(bm, (p0[0] - nx * 1.2, p0[1] - ny * 1.2, z0 - 0.5), (p0[0] + nx * 1.2, p0[1] + ny * 1.2, z0 - 0.5), radius=0.14, segments=6, mat_index=7)

    # 8. Sestroretsk Railway Station "Лахта" (X=+58..+164, East bank of Bobylka north of Primorskoye Shosse)
    def _sample_rail_pose(x_target):
        # RAIL_ALIGNMENT segment (43.489, 286.575) -> (230.0, 316.0), or (-59.3, 282.0) -> (23.466, 284.180)
        for idx_r in range(len(RAIL_ALIGNMENT) - 1):
            ax, ay = RAIL_ALIGNMENT[idx_r]
            bx, by = RAIL_ALIGNMENT[idx_r + 1]
            if (ax <= x_target <= bx) or (bx <= x_target <= ax):
                denom = (bx - ax) if abs(bx - ax) > 1e-6 else 1e-6
                t = (x_target - ax) / denom
                px = ax + t * (bx - ax)
                py = ay + t * (by - ay)
                yaw_r = math.atan2(by - ay, bx - ax)
                return px, py, yaw_r
        return x_target, 290.0, 0.15

    st_x0, st_y0, st_yaw = _sample_rail_pose(58.0)
    st_x1, st_y1, _ = _sample_rail_pose(164.0)
    st_ctr = Vector((0.5 * (st_x0 + st_x1), 0.5 * (st_y0 + st_y1), 0.0))
    st_dir = Vector((math.cos(st_yaw), math.sin(st_yaw), 0.0))
    st_perp = Vector((-st_dir.y, st_dir.x, 0.0))
    st_len = math.hypot(st_x1 - st_x0, st_y1 - st_y0)
    z_st_rail = _rail_z(st_ctr.x, st_ctr.y)
    z_st_plat = z_st_rail + 1.15

    # Two raised concrete platforms: South (-4.4m from main track) & North (+8.8m from main track = north of siding)
    for plat_off, edge_sign in ((-4.4, +1.0), (+8.8, -1.0)):
        pc = st_ctr + st_perp * plat_off
        _add_box_prim(bm, (pc.x, pc.y, z_st_plat - 0.72), (st_len, 4.6, 1.44), yaw=st_yaw, mat_index=1)
        # Yellow tactile safety border along track edge
        _add_box_prim(bm, (pc.x + st_perp.x * edge_sign * 2.02, pc.y + st_perp.y * edge_sign * 2.02, z_st_plat + 0.02), (st_len, 0.36, 0.04), yaw=st_yaw, mat_index=15)

        # Curved steel-and-glass vaulted canopy (84m long, 13 arched ribs + glass barrel panels + purlins)
        n_ribs = 13
        can_len = 84.0
        for ri in range(n_ribs):
            s_off = -can_len * 0.5 + can_len * (ri / (n_ribs - 1))
            pr = pc + st_dir * s_off
            # Twin steel support columns
            for c_off in (-1.35, 1.35):
                cp = pr + st_perp * c_off
                _add_strut(bm, (cp.x, cp.y, z_st_plat), (cp.x, cp.y, z_st_plat + 3.45), radius=0.11, segments=6, mat_index=7)
            # Curved arch rib (8 segments across 4.4m canopy width) + purlin brackets
            arch_pts = []
            for ai in range(9):
                u = -1.0 + 2.0 * (ai / 8.0)
                ap = pr + st_perp * (u * 2.25)
                az = z_st_plat + 3.35 + 0.95 * math.cos(u * math.pi * 0.5)
                arch_pts.append((ap.x, ap.y, az))
            for ai in range(8):
                _add_strut(bm, arch_pts[ai], arch_pts[ai + 1], radius=0.075, segments=6, mat_index=2)
            # Benches, ticket/schedule totems & warm platform lamps between ribs
            if ri % 2 == 1:
                _add_box_prim(bm, (pr.x, pr.y, z_st_plat + 0.28), (2.4, 0.58, 0.44), yaw=st_yaw, mat_index=6)
                _add_box_prim(bm, (pr.x, pr.y, z_st_plat + 3.92), (3.8, 0.24, 0.08), yaw=st_yaw, mat_index=8)
                lp = pr - st_perp * (edge_sign * 1.65)
                _add_strut(bm, (lp.x, lp.y, z_st_plat), (lp.x, lp.y, z_st_plat + 4.4), radius=0.07, segments=6, mat_index=7)
                _add_box_prim(bm, (lp.x, lp.y, z_st_plat + 4.45), (0.65, 0.25, 0.09), yaw=st_yaw, mat_index=8)
                # Platform information/ticket kiosk + trash bin
                _add_box_prim(bm, (pr.x + st_dir.x * 2.2, pr.y + st_dir.y * 2.2, z_st_plat + 1.05), (0.55, 0.24, 1.95), yaw=st_yaw, mat_index=7)
                _add_box_prim(bm, (pr.x + st_dir.x * 2.2, pr.y + st_dir.y * 2.2, z_st_plat + 1.35), (0.45, 0.28, 0.85), yaw=st_yaw, mat_index=8)
                _add_strut(bm, (pr.x - st_dir.x * 2.0, pr.y - st_dir.y * 2.0, z_st_plat), (pr.x - st_dir.x * 2.0, pr.y - st_dir.y * 2.0, z_st_plat + 0.78), radius=0.22, segments=8, mat_index=7)

        # Glazed vault skin + longitudinal steel purlins
        _add_box_prim(bm, (pc.x, pc.y, z_st_plat + 4.02), (can_len, 4.4, 0.14), yaw=st_yaw, mat_index=4)
        for p_u in (-1.8, -0.9, 0.0, 0.9, 1.8):
            pp = pc + st_perp * p_u
            pz = z_st_plat + 3.35 + 0.95 * math.cos((p_u / 2.25) * math.pi * 0.5)
            _add_box_prim(bm, (pp.x, pp.y, pz), (can_len, 0.09, 0.09), yaw=st_yaw, mat_index=2)

        # Station Signboard Totem "ЛАХТА"
        sg_p = pc - st_dir * 18.0 - st_perp * (edge_sign * 0.6)
        _add_strut(bm, (sg_p.x - st_dir.x * 1.8, sg_p.y - st_dir.y * 1.8, z_st_plat), (sg_p.x - st_dir.x * 1.8, sg_p.y - st_dir.y * 1.8, z_st_plat + 2.8), radius=0.09, segments=6, mat_index=7)
        _add_strut(bm, (sg_p.x + st_dir.x * 1.8, sg_p.y + st_dir.y * 1.8, z_st_plat), (sg_p.x + st_dir.x * 1.8, sg_p.y + st_dir.y * 1.8, z_st_plat + 2.8), radius=0.09, segments=6, mat_index=7)
        _add_box_prim(bm, (sg_p.x, sg_p.y, z_st_plat + 2.35), (4.2, 0.22, 0.95), yaw=st_yaw, mat_index=17)
        _add_3d_text_to_bmesh(
            bm, "ЛАХТА",
            (sg_p.x - st_perp.x * 0.14, sg_p.y - st_perp.y * 0.14, z_st_plat + 2.35),
            (math.pi * 0.5, 0.0, st_yaw),
            size=0.58, extrude=0.03, mat_index=12,
        )
        _add_3d_text_to_bmesh(
            bm, "ЛАХТА",
            (sg_p.x + st_perp.x * 0.14, sg_p.y + st_perp.y * 0.14, z_st_plat + 2.35),
            (math.pi * 0.5, 0.0, st_yaw + math.pi),
            size=0.58, extrude=0.03, mat_index=12,
        )

    # Pedestrian Footbridge spanning both tracks + stairs + glazed elevator shafts + Gatehouse
    fb_ctr = st_ctr + st_perp * 2.2
    fb_yaw = st_yaw + math.pi * 0.5
    z_fb = z_st_rail + 5.95
    _add_box_prim(bm, (fb_ctr.x, fb_ctr.y, z_fb - 0.22), (18.4, 3.6, 0.44), yaw=fb_yaw, mat_index=3)
    _add_box_prim(bm, (fb_ctr.x, fb_ctr.y, z_fb + 1.45), (18.4, 3.2, 2.8), yaw=fb_yaw, mat_index=4)
    _add_box_prim(bm, (fb_ctr.x, fb_ctr.y, z_fb + 2.95), (19.0, 3.9, 0.30), yaw=fb_yaw, mat_index=3)
    _add_box_prim(bm, (fb_ctr.x, fb_ctr.y, z_fb + 2.75), (17.5, 0.6, 0.08), yaw=fb_yaw, mat_index=8)
    for side_p in (-4.4, +8.8):
        pt = st_ctr + st_perp * side_p
        _add_box_prim(bm, (pt.x, pt.y, z_st_plat + 3.4), (3.6, 3.6, 6.8), yaw=st_yaw, mat_index=4)
        _add_box_prim(bm, (pt.x, pt.y, z_st_plat + 6.9), (4.0, 4.0, 0.32), yaw=st_yaw, mat_index=3)
        # Sloped enclosed stairway flight running along platform from bridge tower down to platform deck
        st_m = pt + st_dir * 6.5
        for step_k in range(12):
            f_t = (step_k + 0.5) / 12.0
            sp = pt + st_dir * (2.2 + f_t * 9.5)
            sz = z_st_plat + 0.2 + (1.0 - f_t) * 4.4
            _add_box_prim(bm, (sp.x, sp.y, sz), (0.95, 2.2, 0.28), yaw=st_yaw, mat_index=1)
        _add_box_prim(bm, (st_m.x, st_m.y, z_st_plat + 2.8), (10.5, 2.5, 2.6), yaw=st_yaw, mat_index=4)

    # Rear platform tubular steel safety guardrails & vertical posts along both 84m platforms
    for plat_off, edge_sign in ((-4.4, +1.0), (+8.8, -1.0)):
        pc = st_ctr + st_perp * plat_off
        rail_pts_p = []
        for ri in range(13):
            s_off = -42.0 + 84.0 * (ri / 12.0)
            pr_g = pc - st_perp * (edge_sign * 2.15) + st_dir * s_off
            rail_pts_p.append((pr_g.x, pr_g.y))
            _add_strut(bm, (pr_g.x, pr_g.y, z_st_plat), (pr_g.x, pr_g.y, z_st_plat + 1.08), radius=0.045, segments=6, mat_index=25)
        for ri in range(len(rail_pts_p) - 1):
            p0, p1 = rail_pts_p[ri], rail_pts_p[ri + 1]
            for rz in (0.52, 1.02):
                _add_strut(bm, (p0[0], p0[1], z_st_plat + rz), (p1[0], p1[1], z_st_plat + rz), radius=0.035, segments=5, mat_index=2)

    # Ticket Gatehouse Pavilion (upgraded with red-brown Baltic granite plinth & glass skylight roof per ref_v_02),
    # Granite Approach Plaza, Turnstiles, Glazed Commuter Shelter, Bike Rack & Botanical Trees
    gh_p = st_ctr - st_perp * 9.2
    _add_box_prim(bm, (gh_p.x, gh_p.y, z_st_plat - 0.10), (14.9, 7.2, 1.45), yaw=st_yaw, mat_index=19)
    _add_box_prim(bm, (gh_p.x, gh_p.y, z_st_plat + 1.55), (14.5, 6.8, 2.8), yaw=st_yaw, mat_index=6)
    _add_box_prim(bm, (gh_p.x, gh_p.y, z_st_plat + 3.12), (16.4, 8.4, 0.24), yaw=st_yaw, mat_index=4)
    _add_box_prim(bm, (gh_p.x, gh_p.y, z_st_plat + 3.00), (15.8, 7.8, 0.22), yaw=st_yaw, mat_index=2)
    _add_box_prim(bm, (gh_p.x, gh_p.y, z_st_plat + 1.55), (12.0, 7.0, 2.2), yaw=st_yaw, mat_index=4)
    # Paved station forecourt plaza + turnstile fare-gate array + shelter + bike rack + trees + approach lamps
    plz_c = st_ctr - st_perp * 15.5
    _add_box_prim(bm, (plz_c.x, plz_c.y, z_st_plat - 0.85), (26.0, 8.4, 1.3), yaw=st_yaw, mat_index=1)
    for ti in range(-3, 4):
        ts_p = gh_p - st_perp * 3.8 + st_dir * (ti * 1.45)
        _add_box_prim(bm, (ts_p.x, ts_p.y, z_st_plat - 0.15 + 0.55), (0.28, 1.35, 1.05), yaw=st_yaw, mat_index=2)
        _add_box_prim(bm, (ts_p.x, ts_p.y, z_st_plat - 0.15 + 1.08), (0.24, 0.36, 0.08), yaw=st_yaw, mat_index=17)
    for li in (-9.5, -3.2, +3.2, +9.5):
        lp_s = plz_c + st_dir * li - st_perp * 2.4
        _add_strut(bm, (lp_s.x, lp_s.y, z_st_plat - 0.2), (lp_s.x, lp_s.y, z_st_plat + 4.4), radius=0.08, segments=6, mat_index=7)
        _add_box_prim(bm, (lp_s.x, lp_s.y, z_st_plat + 4.45), (0.55, 0.55, 0.14), yaw=st_yaw, mat_index=8)
    # Commuter bus shelter, 6-hoop bike rack & 4 granite-planter birch trees framing "Лахта" forecourt
    sh_lk = plz_c + st_dir * 8.2 - st_perp * 1.4
    _add_commuter_bus_shelter(bm, sh_lk.x, sh_lk.y, z_st_plat - 0.20, yaw=st_yaw, mat_louver=25, mat_glass=4, mat_wood=23, mat_lamp=8, mat_tactile=15, mat_red=17, mat_steel=2)
    br_lk = plz_c - st_dir * 9.0 - st_perp * 1.2
    _add_bike_rack(bm, br_lk.x, br_lk.y, z_st_plat - 0.20, yaw=st_yaw, n_hoops=6, mat_granite=1, mat_steel=2)
    for tr_i, (s_off_t, p_off_t) in enumerate(((-11.8, 1.6), (-11.8, -2.6), (11.8, 1.6), (11.8, -2.6))):
        tp_lk = plz_c + st_dir * s_off_t + st_perp * p_off_t
        _add_box_prim(bm, (tp_lk.x, tp_lk.y, z_st_plat + 0.02), (2.2, 2.2, 0.44), yaw=st_yaw, mat_index=1)
        _add_botanical_tree(bm, tp_lk.x, tp_lk.y, z_st_plat + 0.22, h=6.0 + 0.4 * (tr_i % 2), r_crown=1.95, species="birch", seed=75 + tr_i, bark_mat=20, fol_mat_birch=21, fol_mat_pine=22)

    # Refresh exported LAKHTA_STATION_SPOTS in-place with exact runtime elevations for @city_life_h
    runtime_spots = []
    for t_sp in (0.11, 0.22, 0.34, 0.45, 0.56, 0.68, 0.79, 0.90):
        ps_nl = nl_a.lerp(nl_b, t_sp) + nl_perp * 1.35
        runtime_spots.append((round(ps_nl.x, 2), round(ps_nl.y, 2), round(z_plat, 3)))
    # Update South Forecourt spots so every spot is strictly clear of South Underpass Pavilion (-56, 224.5) & bike rack (-72, 220.5)
    runtime_spots.extend([
        (-48.0, 169.8, 0.22),
        (-53.5, 169.5, 0.22),
        (-44.0, 178.0, 0.22),
        (-40.5, 198.0, 0.22),
        (-44.0, 222.5, 0.22),
        (-66.5, 221.0, 0.22),
        (-86.0, 221.0, 0.22),
        (-102.0, 221.5, 0.22),
    ])
    for s_lk_off in (-36.0, -14.0, 16.0, 36.0):
        ps_lk = st_ctr + st_dir * s_lk_off - st_perp * 4.2
        runtime_spots.append((round(ps_lk.x, 2), round(ps_lk.y, 2), round(z_st_plat, 3)))
    for s_plz_off in (-4.5, 3.8):
        ps_plz = plz_c + st_dir * s_plz_off + st_perp * 0.8
        runtime_spots.append((round(ps_plz.x, 2), round(ps_plz.y, 2), round(z_st_plat - 0.20, 3)))
    LAKHTA_STATION_SPOTS[:] = runtime_spots

    # Trackside Railway Signals (`светофоры`), Relay Cabinets (`ШУ`) & Switch Point Motors along RAIL_ALIGNMENT
    for sig_x, sig_side in ((-320.0, -3.4), (-140.0, +7.8), (35.0, -3.4), (185.0, +7.8), (310.0, -3.4)):
        sx, sy, syaw = _sample_rail_pose(sig_x)
        zr_s = _rail_z(sx, sy)
        ux_r, uy_r = math.cos(syaw), math.sin(syaw)
        nx_r, ny_r = -uy_r, ux_r
        mx, my = sx + nx_r * sig_side, sy + ny_r * sig_side
        # Signal mast + maintenance ladder + 3-aspect hood head + trackside relay cabinet
        _add_strut(bm, (mx, my, zr_s - 0.4), (mx, my, zr_s + 5.6), radius=0.11, segments=6, mat_index=2)
        _add_box_prim(bm, (mx, my, zr_s + 4.8), (0.36, 0.44, 1.45), yaw=syaw, mat_index=7)
        for aspect_z, aspect_mat in ((4.35, 11), (4.80, 8), (5.25, 10)):
            _add_strut(bm, (mx + ux_r * 0.18, my + uy_r * 0.18, zr_s + aspect_z), (mx + ux_r * 0.42, my + uy_r * 0.42, zr_s + aspect_z), radius=0.11, segments=6, mat_index=aspect_mat)
        # Ribbed trackside relay cabinet (`ШУ`) on concrete plinth 2.2m behind mast
        rx_c, ry_c = mx - ux_r * 2.2, my - uy_r * 2.2
        _add_box_prim(bm, (rx_c, ry_c, zr_s - 0.10), (1.75, 1.15, 0.35), yaw=syaw, mat_index=1)
        _add_box_prim(bm, (rx_c, ry_c, zr_s + 0.95), (1.45, 0.88, 1.75), yaw=syaw, mat_index=3)
        _add_box_prim(bm, (rx_c, ry_c, zr_s + 1.86), (1.58, 0.98, 0.12), yaw=syaw, mat_index=7)

    # Siding Turnout Switch Point Motors & Indicator Targets (X = -435, -335, +45, +190)
    for sw_x in (-435.0, -335.0, 45.0, 190.0):
        sx, sy, syaw = _sample_rail_pose(sw_x)
        zr_s = _rail_z(sx, sy)
        nx_r, ny_r = -math.sin(syaw), math.cos(syaw)
        _add_box_prim(bm, (sx + nx_r * 1.95, sy + ny_r * 1.95, zr_s + 0.22), (0.95, 0.65, 0.38), yaw=syaw, mat_index=7)
        _add_strut(bm, (sx + nx_r * 2.15, sy + ny_r * 2.15, zr_s + 0.35), (sx + nx_r * 2.15, sy + ny_r * 2.15, zr_s + 1.25), radius=0.04, segments=5, mat_index=2)
        _add_box_prim(bm, (sx + nx_r * 2.15, sy + ny_r * 2.15, zr_s + 1.22), (0.36, 0.08, 0.36), yaw=syaw, mat_index=15)

    # 9. Main Track & Siding left completely clear of static rolling stock so `@city_life_h`'s
    # animated `SPB_Activity_Lastochka_Train` (`lakhta_city_activity.py`) operates unobstructed.

    return _finalize_bmesh_obj(
        bm,
        "Mesh_Lakhta_Sestroretsk_Railway_And_TPK",
        "Lakhta_Sestroretsk_Railway_And_TPK",
        parent_col,
        [
            mat_ballast, mat_granite, mat_steel, mat_canopy, mat_glass,
            mat_brick, mat_cream, mat_louver, mat_lamp, mat_asphalt,
            mat_grass, mat_beacon, mat_white, mat_paint_red, mat_paint_white,
            mat_tactile_yellow, mat_train_silver, mat_train_red, mat_train_glass,
            mat_station_granite_red, mat_bark, mat_foliage_birch, mat_foliage_pine,
            mat_wood, mat_canopy_white, mat_dark_metal,
            mat_car_tire, mat_car_alloy, mat_car_tail, mat_car_glass,
        ],
        stage=3,
        uv_scale=0.14,
    )


def _clip_line_to_rect(px, py, ux, uy, xmin, xmax, ymin, ymax):
    """Clips infinite line P + t*U to [xmin, xmax] x [ymin, ymax]; returns (t0, t1) or None."""
    t0, t1 = -1e9, 1e9
    for p, q in (
        (-ux, px - xmin),
        (ux, xmax - px),
        (-uy, py - ymin),
        (uy, ymax - py),
    ):
        if abs(p) < 1e-9:
            if q < 0.0:
                return None
        else:
            r = q / p
            if p < 0.0:
                if r > t1:
                    return None
                if r > t0:
                    t0 = r
            else:
                if r < t0:
                    return None
                if r < t1:
                    t1 = r
    return (t0, t1) if t1 - t0 > 0.5 else None


def _build_diagonal_entrance_plaza(parent_col, mats):
    """
    Builds the Diagonal Luminous Granite Entrance Plaza (X=+112..+168m, Y=-55..+25m)
    matching media_1794886048486_91a0a6b8.jpg: continuous gently sloped ceremonial
    granite promenade rising smoothly from Z=+0.08m (X=+168m) to Z=+0.42m at the Open
    Arch threshold (X=+112..+118m), inlaid with 15 crisp flush 38-deg diagonal
    cool-white LED light strips (zero sawtooth riser gaps or Z-clipping).
    """
    mat_granite = _resolve_mat(
        mats, ["plaza_granite_radial", "promenade_granite"],
        "Fallback_Entrance_Plaza_Granite", (0.52, 0.52, 0.53, 1.0), roughness=0.40,
    )
    mat_riser = _resolve_mat(
        mats, ["waterfront_granite", "embankment"],
        "Fallback_Entrance_Plaza_Riser", (0.30, 0.31, 0.33, 1.0), roughness=0.48,
    )
    mat_diag_led = _resolve_mat(
        mats, ["plaza_diagonal_cool_led"],
        "Mat_Plaza_Diagonal_Cool_LED", (0.88, 0.93, 1.0, 1.0),
        roughness=0.16, emission_color=(0.84, 0.92, 1.0, 1.0), emission_strength=1.8,
    )

    bm = bmesh.new()

    x_min, x_max = 108.5, 120.8
    x_flat = 117.5  # Z=+0.10m sub-base under steps (X=108.5..117.5) + luminous sidewalk (X=117.5..120.8) west of Vozdushnaya St
    y_min, y_max = -56.0, 39.0

    def _ramp_z(x):
        if x <= x_flat:
            return 0.10
        t = max(0.0, min(1.0, (x_max - x) / (x_max - x_flat)))
        return 0.08 + 0.02 * t

    # 1. Continuous smooth-sloped granite sidewalk slab (X=108.5..117.5 @ Z=+0.10m -> X=120.8 @ Z=+0.08m)
    v_w0 = bm.verts.new((x_min, y_min, 0.10))
    v_w3 = bm.verts.new((x_min, y_max, 0.10))
    v_f0 = bm.verts.new((x_flat, y_min, 0.10))
    v_f3 = bm.verts.new((x_flat, y_max, 0.10))
    v_e0 = bm.verts.new((x_max, y_min, 0.08))
    v_e3 = bm.verts.new((x_max, y_max, 0.08))

    bm.faces.new((v_w0, v_f0, v_f3, v_w3)).material_index = 0
    bm.faces.new((v_f0, v_e0, v_e3, v_f3)).material_index = 0

    # Clean granite border skirts down to Z=0.04m
    vb_w0 = bm.verts.new((x_min, y_min, 0.04))
    vb_w3 = bm.verts.new((x_min, y_max, 0.04))
    vb_f0 = bm.verts.new((x_flat, y_min, 0.04))
    vb_f3 = bm.verts.new((x_flat, y_max, 0.04))
    vb_e0 = bm.verts.new((x_max, y_min, 0.04))
    vb_e3 = bm.verts.new((x_max, y_max, 0.04))
    for quad in (
        (vb_w0, vb_f0, v_f0, v_w0),
        (vb_f0, vb_e0, v_e0, v_f0),
        (vb_e0, vb_e3, v_e3, v_e0),
        (vb_e3, vb_f3, v_f3, v_e3),
        (vb_f3, vb_w3, v_w3, v_f3),
        (vb_w3, vb_w0, v_w0, v_w3),
    ):
        bm.faces.new(quad).material_index = 1

    # 2. Crisp flush 38-deg diagonal cool-white LED light strips along the visible sidewalk apron (X=117.5..120.5)
    theta = math.radians(38.0)
    ux, uy = math.cos(theta), math.sin(theta)
    nx, ny = -uy, ux
    cx_pl, cy_pl = 119.0, -8.5

    for k in range(-14, 15):
        offset_d = k * 3.8
        px = cx_pl + nx * offset_d
        py = cy_pl + ny * offset_d
        clipped = _clip_line_to_rect(px, py, ux, uy, x_flat + 0.15, x_max - 0.35, y_min + 0.6, y_max - 0.6)
        if clipped is None:
            continue
        t_start, t_end = clipped
        pts_run = [(px + ux * t_start, py + uy * t_start), (px + ux * t_end, py + uy * t_end)]
        _add_extruded_strip(
            bm,
            pts_run,
            0.08,
            lambda x, y, i: _ramp_z(x) + 0.005,
            lambda x, y, i: _ramp_z(x) - 0.004,
            mat_top=2,
            mat_side=2,
            cap_ends=True,
        )

    return _finalize_bmesh_obj(
        bm,
        "Mesh_Lakhta_Promenade_Diagonal_Entrance_Plaza",
        "Lakhta_Promenade_Diagonal_Entrance_Plaza",
        parent_col,
        [mat_granite, mat_riser, mat_diag_led],
        stage=3,
        uv_scale=0.14,
    )


# ==============================================================================
# Public Entry Point
# ==============================================================================

def build_peninsula_and_roads(parent_col, mats, osm_data=None, wf_data=None, z_sampler=None) -> dict:
    """
    Builds crisp 3D peninsula granite paving, lawns, waterfront steps with linear
    cove LEDs, Diagonal Luminous Granite Entrance Plaza, SE roundabout, Southern Cape
    hairpin loop, three Bobylka bridges, Primorskoye Shosse with teal acoustic
    barriers & cobra streetlamps, Sestroretsk Railway with Novaia Lakhta platform,
    and the TPK plant + pipe bridge.
    """
    col = _get_or_create_col("Lakhta_Peninsula_Paving_And_Roads", parent_col)
    mats = mats or {}

    pave_objs = _build_peninsula_paving_and_banding(col, mats)
    lawn_obj = _build_peninsula_lawns_and_curbs(col, mats)
    steps_obj = _build_waterfront_steps_with_cove_led(col, mats)
    furn_obj = _build_promenade_furniture_bikelane_lamps(col, mats)
    diag_plaza_obj = _build_diagonal_entrance_plaza(col, mats)
    cape_obj = _build_cape_roads_and_roundabout(col, mats, osm_data=osm_data)
    bridges_obj = _build_three_bobylka_bridges(col, mats, z_sampler=z_sampler)
    hwy_obj = _build_primorskoye_highway_and_barriers(col, mats, osm_data=osm_data, wf_data=wf_data, z_sampler=z_sampler)
    rail_tpk_obj = _build_sestroretsk_rail_novaya_lakhta_and_tpk(col, mats, z_sampler=z_sampler)

    created = [
        o for o in (pave_objs + [lawn_obj, steps_obj, furn_obj, diag_plaza_obj, cape_obj, bridges_obj, hwy_obj, rail_tpk_obj])
        if o is not None
    ]
    print(f"[lakhta_peninsula_paving] Built {len(created)} batched objects in {col.name}.")
    return {
        "collection": col,
        "granite_paving": pave_objs[0] if len(pave_objs) > 0 else None,
        "granite_banding": pave_objs[1] if len(pave_objs) > 1 else None,
        "lawns_and_curbs": lawn_obj,
        "waterfront_steps": steps_obj,
        "furniture_bikelane_lamps": furn_obj,
        "diagonal_entrance_plaza": diag_plaza_obj,
        "cape_roads_roundabout": cape_obj,
        "bobylka_three_bridges": bridges_obj,
        "primorskoye_highway_barriers": hwy_obj,
        "railway_novaya_lakhta_tpk": rail_tpk_obj,
        "objects": created,
    }
