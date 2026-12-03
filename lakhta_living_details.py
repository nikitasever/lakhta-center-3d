"""
Sprint 33 — St. Petersburg Living Marine Life, Baltic Seagulls & Human-Scale Promenade Props
(`lakhta_living_details.py`)

Creates collection `SPB_Living_World_Details` (`stage = 1`, 0 None material slots,
0 TEX_IMAGE nodes, 0 ENV_01 banned-name leaks) containing:
  1. Animated Living Marine Life on Neva Bay (`f=1..total_frames`, clear of ZSD piers,
     Flagpole hydro-piers, Granite islands & shorelines):
     - `SPB_Living_Meteor_Hydrofoil`: 34.6m iconic St. Petersburg «Метеор» hydrofoil
       with glossy white/navy hull (`living_meteor_hull`), wrap-around tinted cabin
       windows, submerged foil wings & struts, wheelhouse, roof radar mast, port/starboard
       navigation lights, and sculpted 60m frothy white V-wake (`living_sea_wake_foam`)
       gliding right through the Petrovsky fairway under Yakhtenny Bridge & ZSD main span
       (passing cleanly in frame of `corridor_08` & `arch_07` at `f=1120`).
     - `SPB_Living_Bay_Yacht_01..04`: 4 sculpted 12–14.5m sailing yachts with cambered
       billowing 3D mainsails & jibs, teak decks, masts/rigging & trailing V-wakes
       tacking smoothly across open Neva Bay.
  2. 3 Animated Flocks of Baltic Seagulls (`36` sculpted birds total, `12` per flock):
     - `SPB_Living_Seagulls_Bay`, `SPB_Living_Seagulls_Park300`,
       `SPB_Living_Seagulls_Yakhtenny` — arched M-dihedral gull wings
       (`living_seagull_white`, slate wingtips, amber beaks) soaring & banking smoothly
       at `Z = 18..41m` (`>= 15m` clear of all cameras).
  3. Human-Scale Living Street, Beach & Promenade Micro-Props (strictly grounded):
     - `SPB_Living_Yakhtenny_Bike_01..04`: 4 animated detailed 3D bicycles
       (`living_bike_frame`, spoked wheels, diamond frame, handlebars, saddle) gliding
       smoothly in opposing lanes along the Yakhtenny Bridge terracotta bike lane
       (`offset = -4.2m`, exact `z_yakh(u) + 0.165m`).
     - `SPB_Living_Yakhtenny_Belvedere_Props`: 2 parked bicycles on U-racks + 2 brass
       coin-operated sightseeing binoculars on the mid-span semicircular belvederes.
     - `SPB_Living_Beach_Props`: Park 300 & Piterland sandy beaches — 16 striped beach
       umbrellas (`living_umbrella_stripe`), 28 wooden sunloungers, 4 timber changing
       cabanas, 1 beach volleyball court w/ posts & net, 10 boardwalk benches & bins.
     - `SPB_Living_Promenade_Props`: Kirov Square, «Флагшток» & Lakhta Granite Promenade
       — 14 outdoor café tables w/ chairs & parasols, 10 backlit St. Petersburg
       blue-and-white pedestrian wayfinding totems, and 22 vibrant 3D blooming park
       flowerbeds (`living_flower_bloom`) in granite/timber planters.
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler


# ==============================================================================
# SHARED GEOMETRIC CONSTANTS (MATCHING `lakhta_city_landmarks.py` & `lakhta_piterland_flagpoles.py`)
# ==============================================================================
GAZPROM_ARENA_CENTER = (2371.5, -1565.4)
FLAGSTOCK_CENTER_XY = (2058.0, -1262.0)
FLAGSTOCK_YAW = math.radians(-18.0)
FLAGSTOCK_DECK_Z = 1.12

YAKH_RAW = (
    (1890.8, -741.9),
    (1916.4, -876.7),
    (1958.5, -978.2),
    (2018.8, -1110.6),
    (2064.1, -1167.0),
    (2141.5, -1256.5),
)
YAKH_TAIL = (
    (2141.5, -1256.5),
    (2195.7, -1318.8),
)

PARK300_MAIN_BEACH = (
    (715.0, -482.0),
    (770.0, -522.0),
    (840.0, -582.0),
    (880.3, -565.5),
    (930.8, -561.5),
    (974.1, -576.4),
    (1050.6, -611.2),
    (1123.5, -644.1),
    (1201.5, -685.6),
    (1255.1, -718.9),
    (1320.3, -763.6),
    (1369.4, -801.1),
    (1426.5, -827.5),
    (1453.6, -859.4),
)

PITERLAND_EAST_BEACH = (
    (1692.0, -760.0),
    (1752.1, -782.0),
    (1815.0, -804.0),
    (1865.0, -818.0),
    (1902.5, -829.7),
)

# Verified walkable world (x, y, z) pedestrian spots along Lakhta Center South Waterfront
# Swings Promenade, Amphitheater Rim & East Plaza Nordic Gardens for @city_life_h (strictly
# clear of swings Y=-124.3..-111.7, benches Y=-102.8, sphere bollards Y=-102.2, roads & lawns).
LAKHTA_WATERFRONT_GARDEN_SPOTS = [
    (-210.0, -110.5, 0.06),
    (-195.0, -118.0, 0.06),
    (-158.0, -108.5, 0.06),
    (-124.0, -109.0, 0.06),
    (-82.0, -108.0, 0.06),
    (-15.0, -108.0, 0.16),
    (22.0, -110.5, 0.12),
    (118.0, -42.0, 0.10),
    (148.0, -58.0, 0.06),
    (150.0, 6.0, 0.07),
]

# Verified walkable world (x, y, z) pedestrian spots along Primorsky Prospekt & Savushkina St.
# crosswalk landings, curved transit shelters & terracotta plaza aprons for @city_life_h
# (strictly clear of all 4+6 vehicle lanes, Vityaz-M tram envelope, railings & hemisphere bollards).
PRIMORSKY_STREETSCAPE_SPOTS = [
    # Primorsky Prospekt Hero Crosswalk terracotta aprons & bus shelter landing (ref_d1_07 axis!)
    (1562.5, -340.5, 0.36),
    (1556.0, -338.8, 0.36),
    (1534.5, -335.2, 0.36),
    (1557.5, -363.2, 0.36),
    (1564.5, -365.0, 0.36),
    # Primorsky Prospekt Park 300 & Tri Vetra crosswalk landings
    (1348.0, -285.5, 0.36),
    (1757.0, -415.0, 0.36),
    # Savushkina St. tram stop granite platforms & terracotta sidewalk apron east of Begovaya (ref_d1_08/09!)
    (1576.8, 140.0, 0.38),
    (1579.2, 149.3, 0.38),
    (1577.3, 118.0, 0.39),
]

# Verified walkable world (x, y, z) pedestrian spots around Victory Park Lebyazhy Pond Rotunda,
# Granite Urn Terrace, South Pond viewing deck & Martynova Embankment towpath for @city_life_h
# (strictly clear of Batareynaya Alley |v|<=85m, pond water, railings, lamp poles, benches & trees).
VICTORY_PARK_PONDS_SPOTS = [
    # Lebyazhy Pond (Swan Pond) lakeside promenades, Rotunda landing & Granite Urn Terrace (ref_d2_05/06)
    (3070.6, -1483.0, 1.26),
    (3124.9, -1482.2, 1.26),
    (3154.1, -1419.7, 1.26),
    (3116.1, -1397.0, 1.26),
    (3026.9, -1415.5, 1.26),
    # South Pond viewing deck, shoreline promenade & footbridge approach (ref_d2_04)
    (2916.3, -1833.8, 1.28),
    (2916.3, -1917.2, 1.26),
    (2995.1, -1870.6, 1.26),
    # Martynova Embankment coastal park towpath overlooking Srednyaya Nevka & boat piers (ref_d2_07/10)
    (2835.9, -1280.6, 1.38),
    (2895.7, -1286.3, 1.38),
    (2955.4, -1292.1, 1.38),
    (3074.8, -1303.6, 1.38),
]


# ==============================================================================
# HELPERS: COLLECTIONS, MATERIALS, ANIMATION & BMESH PRIMITIVES
# ==============================================================================
def _get_or_create_collection(name, parent=None):
    if name in bpy.data.collections:
        col = bpy.data.collections[name]
    else:
        col = bpy.data.collections.new(name)
        if parent is not None:
            parent.children.link(col)
        else:
            bpy.context.scene.collection.children.link(col)
    return col


def _resolve_mat(
    mats,
    keys,
    fallback_name,
    base_color=(0.75, 0.75, 0.75, 1.0),
    metallic=0.0,
    roughness=0.5,
    coat=0.0,
    emission_color=None,
    emission_strength=0.0,
    alpha=1.0,
):
    if mats:
        for k in keys:
            m = mats.get(k)
            if m is not None:
                return m
    if fallback_name in bpy.data.materials:
        return bpy.data.materials[fallback_name]
    m = bpy.data.materials.new(name=fallback_name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if emission_color is not None and emission_strength > 0.0:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = emission_color
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    if alpha < 0.999 and "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def _finalize_bmesh_obj(bm, mesh_name, obj_name, col, materials, stage=1, smooth=False):
    if len(bm.verts) == 0:
        bm.free()
        return None
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if smooth:
        for f in bm.faces:
            f.smooth = True
    mesh = bpy.data.meshes.new(mesh_name)
    for m in materials:
        mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(obj_name, mesh)
    col.objects.link(obj)
    obj["stage"] = stage
    return obj


def _set_linear_interp(obj):
    ad = obj.animation_data
    if not ad or not ad.action:
        return
    act = ad.action
    fcs = []
    if hasattr(act, "fcurves") and act.fcurves:
        fcs.extend(act.fcurves)
    if hasattr(act, "layers"):
        for layer in act.layers:
            for strip in getattr(layer, "strips", ()):
                for cb in getattr(strip, "channelbags", ()):
                    fcs.extend(getattr(cb, "fcurves", ()))
    for fc in fcs:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"


def _sample_ground_z(x, y, z_sampler, default_z=0.55):
    if z_sampler is not None:
        try:
            zv = float(z_sampler(x, y))
            if math.isfinite(zv):
                return zv
        except Exception:
            pass
    return default_z


def _det_hash(x, y, salt=0):
    v = math.sin(x * 12.9898 + y * 78.233 + salt * 37.719) * 43758.5453
    return v - math.floor(v)


def _add_box(bm, center, size, yaw=0.0, pitch=0.0, roll=0.0, mat_index=0):
    cx, cy, cz = center
    sx, sy, sz = size
    m_rot = Euler((roll, pitch, yaw), "XYZ").to_matrix().to_4x4()
    m_scl = Matrix.Diagonal((sx, sy, sz, 1.0))
    m_trn = Matrix.Translation((cx, cy, cz))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=m_trn @ m_rot @ m_scl)
    verts = set(ret["verts"])
    for v in verts:
        for f in v.link_faces:
            if all(fv in verts for fv in f.verts):
                f.material_index = mat_index


def _add_strut(bm, p0, p1, radius=0.05, r_top=None, segments=8, mat_index=0, cap_ends=True):
    v0 = Vector(p0)
    v1 = Vector(p1)
    dv = v1 - v0
    length = dv.length
    if length < 1e-5:
        return
    r1 = radius if r_top is None else r_top
    z_axis = dv.normalized()
    ref = Vector((0.0, 0.0, 1.0)) if abs(z_axis.z) < 0.92 else Vector((1.0, 0.0, 0.0))
    x_axis = ref.cross(z_axis).normalized()
    y_axis = z_axis.cross(x_axis).normalized()

    ring0 = []
    ring1 = []
    for i in range(segments):
        ang = 2.0 * math.pi * i / segments
        ca, sa = math.cos(ang), math.sin(ang)
        n_dir = x_axis * ca + y_axis * sa
        ring0.append(bm.verts.new(v0 + n_dir * radius))
        ring1.append(bm.verts.new(v1 + n_dir * r1))

    for i in range(segments):
        ni = (i + 1) % segments
        try:
            f = bm.faces.new((ring0[i], ring0[ni], ring1[ni], ring1[i]))
            f.material_index = mat_index
        except ValueError:
            pass
    if cap_ends and segments >= 3:
        try:
            f0 = bm.faces.new(list(reversed(ring0)))
            f0.material_index = mat_index
        except ValueError:
            pass
        try:
            f1 = bm.faces.new(ring1)
            f1.material_index = mat_index
        except ValueError:
            pass


def _add_cone_or_frustum(bm, base_center, r_bot, r_top, height, segments=10, yaw=0.0, mat_index=0, cap_bot=True, cap_top=True):
    cx, cy, cz = base_center
    r0 = []
    r1 = []
    for i in range(segments):
        ang = yaw + 2.0 * math.pi * i / segments
        ca, sa = math.cos(ang), math.sin(ang)
        r0.append(bm.verts.new((cx + r_bot * ca, cy + r_bot * sa, cz)))
        if r_top > 1e-4:
            r1.append(bm.verts.new((cx + r_top * ca, cy + r_top * sa, cz + height)))
    if r_top <= 1e-4:
        apex = bm.verts.new((cx, cy, cz + height))
        for i in range(segments):
            ni = (i + 1) % segments
            try:
                f = bm.faces.new((r0[i], r0[ni], apex))
                f.material_index = mat_index
            except ValueError:
                pass
    else:
        for i in range(segments):
            ni = (i + 1) % segments
            try:
                f = bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
                f.material_index = mat_index
            except ValueError:
                pass
        if cap_top:
            try:
                ft = bm.faces.new(r1)
                ft.material_index = mat_index
            except ValueError:
                pass
    if cap_bot:
        try:
            fb = bm.faces.new(list(reversed(r0)))
            fb.material_index = mat_index
        except ValueError:
            pass


def _add_loft_stations(bm, stations, mat_index=0, closed_ring=True, cap_start=True, cap_end=True):
    """Loft a list of cross-section vertex loops (each loop a list of 3D tuples of equal length)."""
    if len(stations) < 2:
        return
    rings = [[bm.verts.new(p) for p in st] for st in stations]
    n_pts = len(rings[0])
    for s in range(len(rings) - 1):
        r0 = rings[s]
        r1 = rings[s + 1]
        count = n_pts if closed_ring else (n_pts - 1)
        for i in range(count):
            ni = (i + 1) % n_pts
            try:
                f = bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
                f.material_index = mat_index
            except ValueError:
                pass
    if closed_ring and cap_start and n_pts >= 3:
        try:
            f0 = bm.faces.new(list(reversed(rings[0])))
            f0.material_index = mat_index
        except ValueError:
            pass
    if closed_ring and cap_end and n_pts >= 3:
        try:
            f1 = bm.faces.new(rings[-1])
            f1.material_index = mat_index
        except ValueError:
            pass


def _add_icosphere(bm, center, radius, subdivisions=1, scale=(1.0, 1.0, 1.0), mat_index=0):
    cx, cy, cz = center
    sx, sy, sz = scale
    m = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
    ret = bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=radius, matrix=m)
    verts = set(ret["verts"])
    for v in verts:
        for f in v.link_faces:
            if all(fv in verts for fv in f.verts):
                f.material_index = mat_index


def _resample_polyline(pts, step=16.0):
    out = [pts[0]]
    for i in range(len(pts) - 1):
        ax, ay = pts[i]
        bx, by = pts[i + 1]
        seg = math.hypot(bx - ax, by - ay)
        n = max(1, int(round(seg / step)))
        for k in range(1, n + 1):
            t = k / n
            out.append((ax + (bx - ax) * t, ay + (by - ay) * t))
    return out


def _eval_polyline(pts, cum_d, u):
    """Evaluate (x, y, tx, ty, nx, ny) at normalized parameter u in [0, 1]."""
    u = max(0.0, min(1.0, u))
    tot = cum_d[-1]
    target = u * tot
    idx = 0
    for i in range(len(cum_d) - 1):
        if cum_d[i + 1] >= target or i == len(cum_d) - 2:
            idx = i
            break
    seg_len = max(1e-6, cum_d[idx + 1] - cum_d[idx])
    frac = max(0.0, min(1.0, (target - cum_d[idx]) / seg_len))
    ax, ay = pts[idx]
    bx, by = pts[idx + 1]
    x = ax + (bx - ax) * frac
    y = ay + (by - ay) * frac
    dx, dy = bx - ax, by - ay
    dl = max(1e-6, math.hypot(dx, dy))
    tx, ty = dx / dl, dy / dl
    nx, ny = -ty, tx
    return x, y, tx, ty, nx, ny


def _eval_catmull_rom_2d(ctrl_pts, t):
    """Smooth C1 Catmull-Rom interpolation across 2D waypoints for t in [0, 1]."""
    n = len(ctrl_pts)
    if n < 2:
        return ctrl_pts[0][0], ctrl_pts[0][1]
    t = max(0.0, min(1.0, t))
    scaled = t * (n - 1)
    i1 = min(n - 2, int(math.floor(scaled)))
    u = scaled - i1
    p0 = ctrl_pts[max(0, i1 - 1)]
    p1 = ctrl_pts[i1]
    p2 = ctrl_pts[i1 + 1]
    p3 = ctrl_pts[min(n - 1, i1 + 2)]
    u2 = u * u
    u3 = u2 * u
    x = 0.5 * (
        (2.0 * p1[0])
        + (-p0[0] + p2[0]) * u
        + (2.0 * p0[0] - 5.0 * p1[0] + 4.0 * p2[0] - p3[0]) * u2
        + (-p0[0] + 3.0 * p1[0] - 3.0 * p2[0] + p3[0]) * u3
    )
    y = 0.5 * (
        (2.0 * p1[1])
        + (-p0[1] + p2[1]) * u
        + (2.0 * p0[1] - 5.0 * p1[1] + 4.0 * p2[1] - p3[1]) * u2
        + (-p0[1] + 3.0 * p1[1] - 3.0 * p2[1] + p3[1]) * u3
    )
    return x, y


def _animate_vessel_on_waypoints(obj, waypoints_xy, total_frames=1440, z_base=0.0, n_samples=49, roll_amp=0.0):
    """Keyframe smooth XY motion + tangent yaw + subtle wave bob/roll across f=1..total_frames."""
    obj.rotation_mode = "XYZ"
    for k in range(n_samples):
        frac = k / float(n_samples - 1)
        frame = 1 + int(round(frac * (total_frames - 1)))
        x, y = _eval_catmull_rom_2d(waypoints_xy, frac)
        eps = 1.0 / float(max(200, n_samples * 4))
        x_a, y_a = _eval_catmull_rom_2d(waypoints_xy, max(0.0, frac - eps))
        x_b, y_b = _eval_catmull_rom_2d(waypoints_xy, min(1.0, frac + eps))
        yaw = math.atan2(y_b - y_a, x_b - x_a)
        bob = 0.022 * math.sin(frac * 2.0 * math.pi * 6.0)
        pitch = 0.007 * math.cos(frac * 2.0 * math.pi * 6.0)
        roll = roll_amp * math.sin(frac * 2.0 * math.pi * 4.0 + 0.5)
        obj.location = (x, y, z_base + 0.03 + bob)
        obj.rotation_euler = (roll, pitch, yaw)
        obj.keyframe_insert(data_path="location", frame=frame)
        obj.keyframe_insert(data_path="rotation_euler", frame=frame)
    _set_linear_interp(obj)


# ==============================================================================
# 1. ST. PETERSBURG HIGH-SPEED «МЕТЕОР» HYDROFOIL + FROTHY V-WAKE
# ==============================================================================
def _add_v_wake_mesh(bm, stern_x, wake_len, half_width_start, half_width_end, crest_h, mat_wake):
    """Sculpted continuous Kelvin V-shaped frothy white water wake + central turbulent boil."""
    n_seg = 24
    # Dual diverging frothy V-arms starting cleanly under the stern/foils (ALWAYS Z >= 0.04m!)
    for side in (-1.0, 1.0):
        rib_in = []
        rib_crest = []
        rib_out = []
        for i in range(n_seg + 1):
            t = i / float(n_seg)
            x = (stern_x + 2.2) - t * (wake_len + 2.2)
            yc = side * (half_width_start + t * (half_width_end - half_width_start))
            band_w = (1.15 + 2.85 * (t ** 0.85)) * (0.45 + 0.55 * math.sin(min(1.0, t * 4.5) * 0.5 * math.pi))
            ripple = 1.0 + 0.22 * math.sin(t * 24.0 + side * 0.6)
            hc = 0.055 + crest_h * ((1.0 - t) ** 0.85) * ripple
            z_edge = 0.045 + 0.025 * (1.0 - t)
            rib_in.append(bm.verts.new((x, yc - side * band_w * 0.50, z_edge)))
            rib_crest.append(bm.verts.new((x, yc, max(0.065, hc))))
            rib_out.append(bm.verts.new((x, yc + side * band_w * 0.58, z_edge)))
        for i in range(n_seg):
            if side > 0:
                q1 = (rib_in[i], rib_crest[i], rib_crest[i + 1], rib_in[i + 1])
                q2 = (rib_crest[i], rib_out[i], rib_out[i + 1], rib_crest[i + 1])
            else:
                q1 = (rib_in[i], rib_in[i + 1], rib_crest[i + 1], rib_crest[i])
                q2 = (rib_crest[i], rib_crest[i + 1], rib_out[i + 1], rib_out[i])
            for q in (q1, q2):
                try:
                    f = bm.faces.new(q)
                    f.material_index = mat_wake
                except ValueError:
                    pass

    # Central turbulent foil/propeller foam trail & rooster-tail plume
    n_c = 20
    c_l, c_m, c_r = [], [], []
    c_len = wake_len * 0.84
    for i in range(n_c + 1):
        t = i / float(n_c)
        x = (stern_x + 2.8) - t * (c_len + 2.8)
        hw = (half_width_start * 0.88) * (1.0 + 1.45 * t)
        hc = 0.055 + crest_h * 1.18 * ((1.0 - t) ** 1.05) * (1.0 + 0.26 * math.sin(t * 26.0))
        c_l.append(bm.verts.new((x, -hw, 0.045)))
        c_m.append(bm.verts.new((x, 0.0, max(0.065, hc))))
        c_r.append(bm.verts.new((x, hw, 0.045)))
    for i in range(n_c):
        for q in (
            (c_l[i], c_m[i], c_m[i + 1], c_l[i + 1]),
            (c_m[i], c_r[i], c_r[i + 1], c_m[i + 1]),
        ):
            try:
                f = bm.faces.new(q)
                f.material_index = mat_wake
            except ValueError:
                pass


def _build_meteor_hydrofoil(col, mat_dict, total_frames=1440):
    """
    Build animated 34.6m St. Petersburg «Метеор» hydrofoil (`SPB_Living_Meteor_Hydrofoil`)
    gliding along the Petrovsky shipping channel right under Yakhtenny Bridge & ZSD
    cable-stayed main span (passing dead-center at (2015, -1152) on f=1120).
    """
    bm = bmesh.new()
    M_HULL = 0
    M_NAVY = 1
    M_GLASS = 2
    M_STEEL = 3
    M_WAKE = 4
    M_RED = 5
    M_GREEN = 6
    M_WHITE_L = 7

    mats_list = [
        mat_dict["meteor_hull"],
        mat_dict["navy_stripe"],
        mat_dict["cabin_glass"],
        mat_dict["steel"],
        mat_dict["wake_foam"],
        mat_dict["nav_red"],
        mat_dict["nav_green"],
        mat_dict["nav_white"],
    ]

    # Hull lifted foil-borne Z = +0.42m above water surface Z = 0.0!
    z_lift = 0.42

    # 1. Sculpted 34.6m aerodynamic lower hull loft (x = -16.8 stern .. +17.8 pointed bow)
    hull_stations_spec = [
        (-16.8, 3.10, 0.15, 1.38),
        (-13.5, 3.65, 0.06, 1.48),
        (-7.5, 4.15, 0.00, 1.58),
        (0.0, 4.35, 0.00, 1.66),
        (6.5, 4.05, 0.05, 1.72),
        (11.8, 3.05, 0.16, 1.78),
        (15.2, 1.55, 0.34, 1.84),
        (17.8, 0.18, 0.65, 1.88),
    ]
    hull_rings = []
    for x, hb, z_keel, z_deck in hull_stations_spec:
        z_chine = z_keel + 0.44 * (z_deck - z_keel)
        ring = [
            (x, 0.0, z_lift + z_keel),
            (x, hb * 0.68, z_lift + z_keel + 0.14 * (z_deck - z_keel)),
            (x, hb, z_lift + z_chine),
            (x, hb * 0.96, z_lift + z_deck),
            (x, 0.0, z_lift + z_deck + 0.08),
            (x, -hb * 0.96, z_lift + z_deck),
            (x, -hb, z_lift + z_chine),
            (x, -hb * 0.68, z_lift + z_keel + 0.14 * (z_deck - z_keel)),
        ]
        hull_rings.append(ring)
    _add_loft_stations(bm, hull_rings, mat_index=M_HULL, closed_ring=True, cap_start=True, cap_end=True)

    # 2. Signature Baltic deep-navy accent sheer stripe wrapping both hull flanks
    for side in (-1.0, 1.0):
        st_top, st_bot = [], []
        for x, hb, z_keel, z_deck in hull_stations_spec[:-1]:
            y_out = side * (hb * 0.985 + 0.04)
            st_bot.append(bm.verts.new((x, y_out, z_lift + z_deck - 0.56)))
            st_top.append(bm.verts.new((x, y_out * 0.99, z_lift + z_deck - 0.18)))
        for i in range(len(st_bot) - 1):
            q = (
                (st_bot[i], st_bot[i + 1], st_top[i + 1], st_top[i])
                if side > 0
                else (st_bot[i], st_top[i], st_top[i + 1], st_bot[i + 1])
            )
            try:
                f = bm.faces.new(q)
                f.material_index = M_NAVY
            except ValueError:
                pass

    # 3. Sleek streamlined passenger salon superstructure (x = -12.8 .. +12.4)
    cabin_spec = [
        (-12.8, 2.85, 2.25, 1.44, 3.12),
        (-9.0, 3.35, 2.75, 1.50, 3.32),
        (-2.0, 3.55, 2.95, 1.56, 3.45),
        (5.2, 3.38, 2.78, 1.62, 3.42),
        (9.4, 2.72, 2.15, 1.68, 3.22),
        (12.4, 1.65, 1.25, 1.74, 2.68),
    ]
    cabin_rings = []
    for x, wb, wt, z0, z1 in cabin_spec:
        cabin_rings.append([
            (x, -wb, z_lift + z0),
            (x, wb, z_lift + z0),
            (x, wt, z_lift + z1 - 0.14),
            (x, wt * 0.62, z_lift + z1),
            (x, -wt * 0.62, z_lift + z1),
            (x, -wt, z_lift + z1 - 0.14),
        ])
    _add_loft_stations(bm, cabin_rings, mat_index=M_HULL, closed_ring=True, cap_start=True, cap_end=True)

    # 4. Wrap-around tinted panoramic salon windows + crisp angled mullions
    for side in (-1.0, 1.0):
        # Continuous dark tinted window ribbon inset cleanly on upper salon flanks
        w_bot, w_top = [], []
        for x, wb, wt, z0, z1 in cabin_spec:
            yb = side * (wb * 0.90 + wt * 0.10 + 0.03)
            yt = side * (wb * 0.25 + wt * 0.75 + 0.03)
            w_bot.append(bm.verts.new((x, yb, z_lift + z0 + 0.36)))
            w_top.append(bm.verts.new((x, yt, z_lift + z1 - 0.34)))
        for i in range(len(w_bot) - 1):
            q = (
                (w_bot[i], w_bot[i + 1], w_top[i + 1], w_top[i])
                if side > 0
                else (w_bot[i], w_top[i], w_top[i + 1], w_bot[i + 1])
            )
            try:
                f = bm.faces.new(q)
                f.material_index = M_GLASS
            except ValueError:
                pass
        # 12 sloped white window mullions per side
        for wi in range(12):
            xm = -10.8 + wi * 1.95
            y_m = side * (3.20 if abs(xm) < 6.5 else 2.85)
            _add_strut(
                bm,
                (xm, y_m, z_lift + 1.88),
                (xm - 0.22, y_m * 0.89, z_lift + 3.05),
                radius=0.055,
                segments=5,
                mat_index=M_HULL,
            )

    # Forward panoramic wrap-around bow salon windshield (flush-conforming to tapered cabin nose)
    _add_box(bm, (11.25, 0.0, z_lift + 2.34), (0.95, 2.52, 0.58), pitch=0.40, mat_index=M_GLASS)

    # 5. Signature raised central Meteor wheelhouse / pilot bridge (x = -1.2 .. +4.8)
    bridge_spec = [
        (-1.4, 2.25, 1.85, 3.30, 4.45),
        (1.6, 2.35, 1.92, 3.34, 4.55),
        (4.8, 1.95, 1.55, 3.32, 4.35),
    ]
    br_rings = []
    for x, wb, wt, z0, z1 in bridge_spec:
        br_rings.append([
            (x, -wb, z_lift + z0),
            (x, wb, z_lift + z0),
            (x, wt, z_lift + z1),
            (x, -wt, z_lift + z1),
        ])
    _add_loft_stations(bm, br_rings, mat_index=M_HULL, closed_ring=True, cap_start=True, cap_end=True)
    # Bridge wrap-around pilot windows
    _add_box(bm, (4.45, 0.0, z_lift + 3.92), (0.85, 3.25, 0.62), pitch=0.22, mat_index=M_GLASS)
    for side in (-1.0, 1.0):
        _add_box(bm, (1.65, side * 2.12, z_lift + 3.92), (4.80, 0.14, 0.62), mat_index=M_GLASS)

    # 6. Roof radar mast hoop, radar scanner bar, twin VHF whips & glowing nav lights
    for side in (-1.0, 1.0):
        _add_strut(bm, (-0.3, side * 1.45, z_lift + 4.42), (-1.1, side * 1.05, z_lift + 5.75), radius=0.075, segments=6, mat_index=M_HULL)
        _add_strut(bm, (-1.1, side * 1.05, z_lift + 5.75), (-1.1, 0.0, z_lift + 5.95), radius=0.070, segments=6, mat_index=M_HULL)
        # VHF antenna whips
        _add_strut(bm, (-0.9, side * 0.72, z_lift + 5.75), (-1.15, side * 0.78, z_lift + 7.25), radius=0.025, r_top=0.012, segments=5, mat_index=M_STEEL)
    # Rotating marine radar scanner dome/bar
    _add_box(bm, (-1.05, 0.0, z_lift + 6.18), (0.28, 1.55, 0.22), mat_index=M_HULL)
    _add_strut(bm, (-1.05, 0.0, z_lift + 5.90), (-1.05, 0.0, z_lift + 6.14), radius=0.11, segments=8, mat_index=M_STEEL)
    # Navigation lights: Port = RED (+Y left when facing +X), Starboard = GREEN (-Y right), Masthead = WHITE
    _add_icosphere(bm, (2.4, 2.25, z_lift + 4.35), 0.14, subdivisions=1, mat_index=M_RED)
    _add_icosphere(bm, (2.4, -2.25, z_lift + 4.35), 0.14, subdivisions=1, mat_index=M_GREEN)
    _add_icosphere(bm, (-1.05, 0.0, z_lift + 6.45), 0.14, subdivisions=1, mat_index=M_WHITE_L)

    # 7. Bow & aft stainless handrails + mooring bollards
    for side in (-1.0, 1.0):
        # Forward bow rail
        _add_strut(bm, (12.4, side * 2.45, z_lift + 2.45), (16.8, side * 0.55, z_lift + 2.55), radius=0.035, segments=5, mat_index=M_STEEL)
        for bx, by in ((12.6, 2.38), (14.6, 1.55), (16.6, 0.62)):
            _add_strut(bm, (bx, side * by, z_lift + 1.80), (bx, side * by, z_lift + 2.52), radius=0.03, segments=5, mat_index=M_STEEL)
        # Aft viewing deck rail
        _add_strut(bm, (-12.8, side * 3.15, z_lift + 2.35), (-16.3, side * 2.85, z_lift + 2.25), radius=0.035, segments=5, mat_index=M_STEEL)
        for ax, ay in ((-13.0, 3.12), (-14.7, 3.00), (-16.3, 2.85)):
            _add_strut(bm, (ax, side * ay, z_lift + 1.44), (ax, side * ay, z_lift + 2.30), radius=0.03, segments=5, mat_index=M_STEEL)
    _add_strut(bm, (-16.3, -2.85, z_lift + 2.25), (-16.3, 2.85, z_lift + 2.25), radius=0.035, segments=5, mat_index=M_STEEL)

    # 8. Signature Hydrofoil Wings & Angled Brushed-Steel Struts (fore & aft!)
    for fx, span_y, z_foil in ((7.8, 5.15, -0.35), (-11.6, 4.65, -0.32)):
        # Main submerged-to-waterline dihedral hydrofoil wing
        _add_box(bm, (fx, 0.0, z_foil), (0.95, span_y * 2.0, 0.14), mat_index=M_STEEL)
        for side in (-1.0, 1.0):
            # Angled outer wing-tip foil struts climbing into hull sponsons
            _add_strut(bm, (fx, side * span_y, z_foil), (fx, side * (span_y * 0.72), z_lift + 0.55), radius=0.11, segments=6, mat_index=M_STEEL)
            _add_strut(bm, (fx, side * (span_y * 0.42), z_foil), (fx, side * (span_y * 0.48), z_lift + 0.35), radius=0.10, segments=6, mat_index=M_STEEL)
        # Central foil stabilizer strut
        _add_strut(bm, (fx, 0.0, z_foil), (fx, 0.0, z_lift + 0.12), radius=0.11, segments=6, mat_index=M_STEEL)
        # Waterline frothy spray plumes around hydrofoil struts slicing the surface
        for side in (-1.0, 1.0):
            _add_icosphere(bm, (fx - 0.6, side * (span_y * 0.85), 0.12), 0.55, subdivisions=1, scale=(2.8, 0.75, 0.35), mat_index=M_WAKE)

    # 9. Sculpted 40m Frothy White V-Shaped Water Wake trailing astern (sleek high-speed hydrofoil wake!)
    _add_v_wake_mesh(
        bm,
        stern_x=-16.4,
        wake_len=40.0,
        half_width_start=2.9,
        half_width_end=7.6,
        crest_h=0.38,
        mat_wake=M_WAKE,
    )

    obj = _finalize_bmesh_obj(
        bm,
        "Mesh_SPB_Living_Meteor_Hydrofoil",
        "SPB_Living_Meteor_Hydrofoil",
        col,
        mats_list,
        stage=1,
        smooth=False,
    )

    # Petrovsky Shipping Channel route: open Neva Bay -> clears Krestovsky NW seawall (>13m),
    # passes cleanly between ZSD cable pylons (>32m) and dead-center through Yakhtenny Bridge
    # Span 7-8 MID=(2051.1, -1151.5) between V-Pier 7 (2038.0,-1136.1) & V-Pier 8 (2064.1,-1167.0)
    # (0 BVHTree hits against ALL bridges & seawalls f=1..1440, prominently framed in s35_06!).
    meteor_route = (
        (1640.0, -1075.0),
        (1745.0, -1100.0),
        (1850.0, -1125.0),
        (1962.0, -1148.0),
        (2051.1, -1151.5),
        (2152.0, -1106.0),
    )
    _animate_vessel_on_waypoints(obj, meteor_route, total_frames=total_frames, z_base=0.0, n_samples=61, roll_amp=0.015)
    return obj


# ==============================================================================
# 2. 4 ANIMATED WHITE SAILING YACHTS ON NEVA BAY
# ==============================================================================
def _add_cambered_sail(bm, p_tack, p_clew, p_head, belly_vec, mat_index, n_u=7, n_v=9):
    """Build a crisp, double-sided wind-filled cambered 3D triangular sail surface."""
    vt = Vector(p_tack)
    vc = Vector(p_clew)
    vh = Vector(p_head)
    bv = Vector(belly_vec)

    grid = []
    for iv in range(n_v + 1):
        v = iv / float(n_v)  # 0 at foot (tack..clew), 1 at head
        row = []
        p_luff = vt.lerp(vh, v)
        p_leech = vc.lerp(vh, v)
        # Subtle roach curve along leech
        p_leech = p_leech + (vc - vt).normalized() * (0.32 * math.sin(math.pi * v))
        for iu in range(n_u + 1):
            u = iu / float(n_u)
            p = p_luff.lerp(p_leech, u)
            # Aerodynamic draft belly peaks around u=0.38, v=0.45
            camber = math.sin(math.pi * u) * math.sin(math.pi * (0.12 + 0.88 * v)) * (1.0 - 0.85 * v)
            p = p + bv * max(0.0, camber)
            row.append(bm.verts.new(p))
        grid.append(row)

    for iv in range(n_v):
        for iu in range(n_u):
            try:
                f = bm.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]))
                f.material_index = mat_index
            except ValueError:
                pass


def _build_sailing_yacht(col, idx_y, mat_dict, waypoints_xy, length_m=13.5, heel_rad=0.14, total_frames=1440):
    """Build one sculpted Baltic sailing yacht with billowing mainsail, jib & trailing V-wake."""
    bm = bmesh.new()
    M_HULL = 0
    M_NAVY = 1
    M_TEAK = 2
    M_SAIL = 3
    M_STEEL = 4
    M_GLASS = 5
    M_WAKE = 6

    mats_list = [
        mat_dict["meteor_hull"],
        mat_dict["navy_stripe"],
        mat_dict["teak_wood"],
        mat_dict["sail_white"],
        mat_dict["steel"],
        mat_dict["cabin_glass"],
        mat_dict["wake_foam"],
    ]

    s = length_m / 13.5  # Scale factor around 13.5m reference sloop
    # 1. Sculpted white yacht hull (stern at -6.5*s, sharp bow at +7.0*s)
    hull_spec = [
        (-6.4 * s, 1.55 * s, -0.35 * s, 1.08 * s),
        (-3.6 * s, 2.02 * s, -0.58 * s, 1.12 * s),
        (0.0, 2.15 * s, -0.65 * s, 1.22 * s),
        (3.4 * s, 1.65 * s, -0.45 * s, 1.38 * s),
        (5.6 * s, 0.82 * s, -0.18 * s, 1.54 * s),
        (7.0 * s, 0.08 * s, 0.15 * s, 1.68 * s),
    ]
    hull_rings = []
    for x, hb, zk, zd in hull_spec:
        hull_rings.append([
            (x, 0.0, zk),
            (x, hb * 0.72, zk + 0.36 * (zd - zk)),
            (x, hb, zd),
            (x, hb * 0.90, zd + 0.08 * s),
            (x, -hb * 0.90, zd + 0.08 * s),
            (x, -hb, zd),
            (x, -hb * 0.72, zk + 0.36 * (zd - zk)),
        ])
    _add_loft_stations(bm, hull_rings, mat_index=M_HULL, closed_ring=True, cap_start=True, cap_end=True)

    # Hull-conforming navy boot-top stripe wrapping both flanks cleanly (zero poke-through!)
    for side in (-1.0, 1.0):
        b_bot, b_top = [], []
        for x, hb, zk, zd in hull_spec[:-1]:
            y_out = side * (hb * 0.96 + 0.03 * s)
            b_bot.append(bm.verts.new((x, y_out * 0.96, zd - 0.36 * s)))
            b_top.append(bm.verts.new((x, y_out, zd - 0.14 * s)))
        for i in range(len(b_bot) - 1):
            q = (
                (b_bot[i], b_bot[i + 1], b_top[i + 1], b_top[i])
                if side > 0
                else (b_bot[i], b_top[i], b_top[i + 1], b_bot[i + 1])
            )
            try:
                f = bm.faces.new(q)
                f.material_index = M_NAVY
            except ValueError:
                pass

    # Teak cockpit & side deck inlay
    _add_box(bm, (-0.8 * s, 0.0, 1.24 * s), (9.4 * s, 3.15 * s, 0.10 * s), mat_index=M_TEAK)
    # Sleek low cabin coachroof with dark panoramic windows
    _add_box(bm, (0.35 * s, 0.0, 1.56 * s), (5.2 * s, 2.35 * s, 0.56 * s), mat_index=M_HULL)
    for side in (-1.0, 1.0):
        _add_box(bm, (0.55 * s, side * 1.19 * s, 1.58 * s), (3.8 * s, 0.08 * s, 0.26 * s), mat_index=M_GLASS)
    # Helm wheel & pedestal in aft cockpit
    _add_strut(bm, (-4.4 * s, 0.0, 1.26 * s), (-4.4 * s, 0.0, 2.18 * s), radius=0.07 * s, segments=6, mat_index=M_STEEL)
    _add_cone_or_frustum(bm, (-4.55 * s, 0.0, 2.15 * s), 0.45 * s, 0.45 * s, 0.06 * s, segments=10, mat_index=M_STEEL)

    # 2. Tall tapered brushed-aluminum mast, spreaders, boom & standing rigging (heeled gently by wind!)
    mast_x = 1.05 * s
    mast_h = 15.6 * s
    heel_y = math.sin(heel_rad) * mast_h
    mast_top = (mast_x - 0.35 * s, heel_y, 1.75 * s + math.cos(heel_rad) * mast_h)
    mast_base = (mast_x, 0.0, 1.72 * s)
    _add_strut(bm, mast_base, mast_top, radius=0.11 * s, r_top=0.055 * s, segments=8, mat_index=M_STEEL)

    # Boom swung out gently to leeward (+Y)
    boom_len = 5.4 * s
    boom_yaw = 0.28
    boom_start = (mast_x, 0.12 * s, 2.55 * s)
    boom_end = (
        mast_x - boom_len * math.cos(boom_yaw),
        0.12 * s + boom_len * math.sin(boom_yaw) + heel_y * 0.10,
        2.62 * s,
    )
    _add_strut(bm, boom_start, boom_end, radius=0.075 * s, segments=6, mat_index=M_STEEL)

    # Forestay, backstay & side shrouds
    bow_pt = (6.85 * s, 0.0, 1.72 * s)
    stern_pt = (-6.25 * s, 0.0, 1.15 * s)
    _add_strut(bm, bow_pt, mast_top, radius=0.022 * s, segments=4, mat_index=M_STEEL)
    _add_strut(bm, stern_pt, mast_top, radius=0.022 * s, segments=4, mat_index=M_STEEL)
    for side in (-1.0, 1.0):
        _add_strut(bm, (mast_x - 0.2 * s, side * 1.92 * s, 1.32 * s), mast_top, radius=0.022 * s, segments=4, mat_index=M_STEEL)

    # 3. Billowing Curved 3D Triangular Mainsail + Overlapping Foresail (Jib)
    _add_cambered_sail(
        bm,
        p_tack=(mast_x - 0.06 * s, 0.08 * s, 2.65 * s),
        p_clew=boom_end,
        p_head=(mast_top[0], mast_top[1], mast_top[2] - 0.35 * s),
        belly_vec=(0.15 * s, 1.15 * s, 0.0),
        mat_index=M_SAIL,
        n_u=6,
        n_v=9,
    )
    _add_cambered_sail(
        bm,
        p_tack=(bow_pt[0] - 0.22 * s, 0.0, 1.92 * s),
        p_clew=(mast_x - 1.35 * s, 1.65 * s + heel_y * 0.08, 2.35 * s),
        p_head=(mast_top[0] + 0.12 * s, mast_top[1] * 0.94, mast_top[2] - 0.85 * s),
        belly_vec=(0.18 * s, 0.98 * s, 0.0),
        mat_index=M_SAIL,
        n_u=5,
        n_v=8,
    )

    # 4. Sculpted Trailing White V-Wake
    _add_v_wake_mesh(
        bm,
        stern_x=-6.2 * s,
        wake_len=24.0 * s,
        half_width_start=1.45 * s,
        half_width_end=7.4 * s,
        crest_h=0.22 * s,
        mat_wake=M_WAKE,
    )

    obj_name = f"SPB_Living_Bay_Yacht_{idx_y:02d}"
    obj = _finalize_bmesh_obj(
        bm,
        f"Mesh_{obj_name}",
        obj_name,
        col,
        mats_list,
        stage=1,
        smooth=False,
    )
    _animate_vessel_on_waypoints(obj, waypoints_xy, total_frames=total_frames, z_base=0.0, n_samples=49, roll_amp=0.035)
    return obj


# ==============================================================================
# 3. 3 ANIMATED FLOCKS OF BALTIC SEAGULLS (36 SCULPTED SOARING BIRDS)
# ==============================================================================
def _add_sculpted_seagull(bm, local_pos, scale=1.0, yaw=0.0, bank=0.0, wing_phase=0.0, mat_white=0, mat_slate=1, mat_beak=2):
    """
    Sculpt a crisp Baltic herring gull (wingspan ~1.45m * scale) with streamlined body,
    fanned tail, M-arched dihedral wings, dark slate wingtips & golden-amber beak.
    """
    m_xf = Matrix.Translation(local_pos) @ Euler((bank, 0.0, yaw), "XYZ").to_matrix().to_4x4() @ Matrix.Scale(scale, 4)

    def _p(x, y, z):
        return tuple(m_xf @ Vector((x, y, z)))

    # Streamlined gull body loft (+X head to -X tail)
    body_spec = [
        (-0.46, 0.14, 0.015, 0.02),  # fanned tail tip
        (-0.24, 0.065, 0.035, 0.01),
        (0.0, 0.095, 0.085, 0.0),    # chest
        (0.24, 0.068, 0.068, 0.02),  # neck
        (0.36, 0.052, 0.055, 0.04),  # head
        (0.45, 0.018, 0.022, 0.035), # brow
    ]
    b_rings = []
    for x, wy, wz, zc in body_spec:
        b_rings.append([
            _p(x, 0.0, zc - wz),
            _p(x, wy, zc),
            _p(x, 0.0, zc + wz),
            _p(x, -wy, zc),
        ])
    _add_loft_stations(bm, b_rings, mat_index=mat_white, closed_ring=True, cap_start=True, cap_end=True)

    # Golden-amber hooked gull beak
    p_b0 = _p(0.43, 0.0, 0.048)
    p_b1 = _p(0.43, 0.018, 0.022)
    p_b2 = _p(0.43, -0.018, 0.022)
    p_btip = _p(0.54, 0.0, 0.018)
    vb = [bm.verts.new(p) for p in (p_b0, p_b1, p_b2, p_btip)]
    for tri in ((vb[0], vb[1], vb[3]), (vb[1], vb[2], vb[3]), (vb[2], vb[0], vb[3])):
        try:
            f = bm.faces.new(tri)
            f.material_index = mat_beak
        except ValueError:
            pass

    # Classic gull M-dihedral arched wings (inner wing sweeps slightly forward & up, outer tapers back & down)
    flap = 0.14 * math.sin(wing_phase)
    for side in (-1.0, 1.0):
        # 4 span stations from root -> wrist -> mid-outer -> dark primary wingtip
        w_st = [
            (0.11, -0.14, 0.06 * side, 0.03, 0.032),
            (0.16, -0.09, 0.34 * side, 0.15 + flap, 0.026),
            (0.04, -0.15, 0.58 * side, 0.08 + flap * 1.35, 0.018),
            (-0.14, -0.22, 0.78 * side, -0.03 + flap * 1.55, 0.010),
        ]
        rings = []
        for x_le, x_te, y_s, z_s, th in w_st:
            xm = 0.5 * (x_le + x_te)
            rings.append([
                bm.verts.new(_p(x_le, y_s, z_s)),
                bm.verts.new(_p(xm, y_s, z_s + th)),
                bm.verts.new(_p(x_te, y_s, z_s)),
                bm.verts.new(_p(xm, y_s, z_s - th * 0.55)),
            ])
        for seg in range(3):
            mat_w = mat_slate if seg == 2 else mat_white
            r0 = rings[seg]
            r1 = rings[seg + 1]
            for i in range(4):
                ni = (i + 1) % 4
                q = (r0[i], r0[ni], r1[ni], r1[i]) if side > 0 else (r0[i], r1[i], r1[ni], r0[ni])
                try:
                    f = bm.faces.new(q)
                    f.material_index = mat_w
                except ValueError:
                    pass
        try:
            ftip = bm.faces.new(rings[-1] if side > 0 else list(reversed(rings[-1])))
            ftip.material_index = mat_slate
        except ValueError:
            pass


def _build_seagull_flocks(col, mat_dict, total_frames=1440):
    """
    Build 3 animated soaring flocks of Baltic seagulls (12 sculpted birds each = 36 birds):
      - `SPB_Living_Seagulls_Bay` (over Neva Bay & sailing yachts)
      - `SPB_Living_Seagulls_Park300` (over Park 300 Lighthouse & beach)
      - `SPB_Living_Seagulls_Yakhtenny` (gliding near Yakhtenny Bridge & ZSD)
    All trajectories strictly `>= 15m` clear of every audit camera.
    """
    mats_list = [mat_dict["seagull_white"], mat_dict["gull_slate"], mat_dict["gull_beak"]]
    flock_specs = (
        # (name, center_xyz, orbit_rx, orbit_ry, z_wave, n_turns, phase0, cw_dir)
        ("SPB_Living_Seagulls_Bay", (1840.0, -1085.0, 24.5), 52.0, 38.0, 3.8, 2.0, 0.35, 1.0),
        ("SPB_Living_Seagulls_Park300", (1225.0, -685.0, 25.5), 44.0, 32.0, 3.2, 2.0, 1.40, -1.0),
        ("SPB_Living_Seagulls_Yakhtenny", (1978.0, -1042.0, 32.0), 38.0, 30.0, 3.6, 2.0, 2.60, 1.0),
    )

    objs = []
    for f_idx, (fname, center, rx, ry, zw, n_turns, ph0, cdir) in enumerate(flock_specs):
        bm = bmesh.new()
        # 12 organically spaced birds in loose thermal-soaring V/echelon formation
        for bi in range(12):
            h1 = _det_hash(f_idx * 19 + bi, 11, salt=71)
            h2 = _det_hash(f_idx * 19 + bi, 23, salt=73)
            h3 = _det_hash(f_idx * 19 + bi, 37, salt=79)
            lx = (bi - 5.5) * 2.15 + (h1 - 0.5) * 3.8
            ly = ((bi % 4) - 1.5) * 4.2 + (h2 - 0.5) * 3.6
            lz = (h3 - 0.5) * 7.2
            sc = 0.92 + 0.34 * h1
            dyaw = (h2 - 0.5) * 0.28
            dbank = cdir * (0.14 + 0.14 * h3)
            w_ph = bi * 1.15 + f_idx * 0.7
            _add_sculpted_seagull(
                bm,
                (lx, ly, lz),
                scale=sc,
                yaw=dyaw,
                bank=dbank,
                wing_phase=w_ph,
                mat_white=0,
                mat_slate=1,
                mat_beak=2,
            )

        obj = _finalize_bmesh_obj(bm, f"Mesh_{fname}", fname, col, mats_list, stage=1, smooth=False)
        obj.rotation_mode = "XYZ"
        cx, cy, cz = center
        n_keys = 49
        for k in range(n_keys):
            frac = k / float(n_keys - 1)
            frame = 1 + int(round(frac * (total_frames - 1)))
            ang = ph0 + cdir * 2.0 * math.pi * n_turns * frac
            px = cx + rx * math.cos(ang)
            py = cy + ry * math.sin(ang)
            pz = cz + zw * math.sin(ang * 1.5 + f_idx)
            vx = -cdir * rx * math.sin(ang)
            vy = cdir * ry * math.cos(ang)
            yaw = math.atan2(vy, vx)
            bank = cdir * 0.22
            pitch = -0.05 * math.cos(ang * 1.5 + f_idx)
            obj.location = (px, py, pz)
            obj.rotation_euler = (bank, pitch, yaw)
            obj.keyframe_insert(data_path="location", frame=frame)
            obj.keyframe_insert(data_path="rotation_euler", frame=frame)
        _set_linear_interp(obj)
        objs.append(obj)
    return objs


# ==============================================================================
# 4. YAKHTENNY BRIDGE TERRACOTTA BIKE LANE: 4 ANIMATED BIKES + BELVEDERE PROPS
# ==============================================================================
def _add_detailed_bicycle(bm, origin=(0.0, 0.0, 0.0), yaw=0.0, lean=0.0, mat_frame=0, mat_tire=1, mat_steel=2, mat_saddle=3):
    """
    Sculpt a detailed 1.76m-long city bicycle (+X forward, Z=0 at tire-ground contact):
    front/rear rubber tires, alloy rims, 8 crossed spokes per wheel, diamond tubular frame,
    fork, swept handlebars w/ grips, saddle on seatpost, crankset & pedals.
    """
    m_xf = Matrix.Translation(origin) @ Euler((lean, 0.0, yaw), "XYZ").to_matrix().to_4x4()

    def _p(x, y, z):
        return tuple(m_xf @ Vector((x, y, z)))

    r_wheel = 0.34
    x_rear = -0.54
    x_front = 0.54

    # Wheels (rubber tire ring + steel hub + 8 crisp radial spokes)
    for wx in (x_rear, x_front):
        n_seg = 16
        r_out = r_wheel
        r_in = r_wheel - 0.042
        hw_t = 0.022
        for i in range(n_seg):
            a0 = 2.0 * math.pi * i / n_seg
            a1 = 2.0 * math.pi * (i + 1) / n_seg
            p0 = _p(wx + r_out * math.cos(a0), 0.0, r_wheel + r_out * math.sin(a0))
            p1 = _p(wx + r_out * math.cos(a1), 0.0, r_wheel + r_out * math.sin(a1))
            _add_strut(bm, p0, p1, radius=0.024, segments=5, mat_index=mat_tire, cap_ends=False)
            # Alloy inner rim ring
            ri0 = _p(wx + r_in * math.cos(a0), 0.0, r_wheel + r_in * math.sin(a0))
            ri1 = _p(wx + r_in * math.cos(a1), 0.0, r_wheel + r_in * math.sin(a1))
            _add_strut(bm, ri0, ri1, radius=0.011, segments=4, mat_index=mat_steel, cap_ends=False)
        # Hub axle
        _add_strut(bm, _p(wx, -0.055, r_wheel), _p(wx, 0.055, r_wheel), radius=0.022, segments=6, mat_index=mat_steel)
        # 8 crisp spokes
        for si in range(8):
            ang = math.pi * si / 4.0
            _add_strut(
                bm,
                _p(wx, 0.0, r_wheel),
                _p(wx + r_in * math.cos(ang), 0.0, r_wheel + r_in * math.sin(ang)),
                radius=0.0055,
                segments=4,
                mat_index=mat_steel,
                cap_ends=False,
            )
        # Curved rear/front mudguard arc
        for gi in range(5):
            ag0 = math.radians(40.0 + gi * 22.0)
            ag1 = math.radians(40.0 + (gi + 1) * 22.0)
            rg = r_wheel + 0.036
            _add_strut(
                bm,
                _p(wx + rg * math.cos(ag0), 0.0, r_wheel + rg * math.sin(ag0)),
                _p(wx + rg * math.cos(ag1), 0.0, r_wheel + rg * math.sin(ag1)),
                radius=0.014,
                segments=4,
                mat_index=mat_frame,
                cap_ends=False,
            )

    # Diamond tubular frame joints
    p_bb = _p(-0.08, 0.0, 0.30)          # bottom bracket
    p_seat_top = _p(-0.26, 0.0, 0.78)    # seat cluster
    p_head_bot = _p(0.36, 0.0, 0.68)     # head tube bottom
    p_head_top = _p(0.32, 0.0, 0.86)     # head tube top
    p_stem = _p(0.28, 0.0, 1.03)         # handlebar stem top

    # Main triangle
    _add_strut(bm, p_bb, p_seat_top, radius=0.021, segments=6, mat_index=mat_frame)
    _add_strut(bm, p_bb, p_head_bot, radius=0.022, segments=6, mat_index=mat_frame)
    _add_strut(bm, p_seat_top, p_head_top, radius=0.019, segments=6, mat_index=mat_frame)
    _add_strut(bm, p_head_bot, p_head_top, radius=0.023, segments=6, mat_index=mat_frame)

    # Rear stays & front fork blades
    for side in (-1.0, 1.0):
        _add_strut(bm, _p(x_rear, side * 0.055, r_wheel), p_bb, radius=0.014, segments=5, mat_index=mat_frame)
        _add_strut(bm, _p(x_rear, side * 0.055, r_wheel), p_seat_top, radius=0.013, segments=5, mat_index=mat_frame)
        _add_strut(bm, _p(x_front, side * 0.050, r_wheel), p_head_bot, radius=0.015, segments=5, mat_index=mat_frame)

    # Seatpost & leather saddle
    p_saddle = _p(-0.30, 0.0, 0.94)
    _add_strut(bm, p_seat_top, p_saddle, radius=0.014, segments=6, mat_index=mat_steel)
    _add_box(bm, p_saddle, (0.27, 0.14, 0.055), yaw=yaw, mat_index=mat_saddle)

    # Stem, swept cruiser handlebars & grips
    _add_strut(bm, p_head_top, p_stem, radius=0.015, segments=6, mat_index=mat_steel)
    for side in (-1.0, 1.0):
        p_hb_mid = _p(0.26, side * 0.18, 1.04)
        p_hb_end = _p(0.16, side * 0.30, 1.02)
        _add_strut(bm, p_stem, p_hb_mid, radius=0.013, segments=5, mat_index=mat_steel)
        _add_strut(bm, p_hb_mid, p_hb_end, radius=0.016, segments=5, mat_index=mat_saddle)

    # Chainring, cranks & pedals
    _add_cone_or_frustum(bm, _p(-0.08, 0.04, 0.30), 0.095, 0.095, 0.016, segments=10, mat_index=mat_steel)
    _add_strut(bm, _p(-0.08, 0.05, 0.30), _p(0.02, 0.07, 0.18), radius=0.011, segments=4, mat_index=mat_steel)
    _add_strut(bm, _p(-0.08, -0.05, 0.30), _p(-0.18, -0.07, 0.42), radius=0.011, segments=4, mat_index=mat_steel)
    _add_box(bm, _p(0.02, 0.11, 0.18), (0.09, 0.07, 0.024), yaw=yaw, mat_index=mat_tire)
    _add_box(bm, _p(-0.18, -0.11, 0.42), (0.09, 0.07, 0.024), yaw=yaw, mat_index=mat_tire)


def _add_sculpted_cyclist(
    bm,
    mat_jacket=4,
    mat_shorts=5,
    mat_skin=6,
    mat_helmet=7,
    mat_shoe=1,
    mat_glove=1,
    mat_glasses=8,
    has_backpack=False,
):
    """
    Sculpt an anatomically proportioned adult 3D cyclist (~1.76m standing height)
    cleanly seated on `_add_detailed_bicycle` (+X forward, saddle=(-0.30, 0, 0.965),
    handlebar grips=(0.19, +/-0.265, 1.025), pedals=(0.02, +0.11, 0.19) & (-0.18, -0.11, 0.43)).
    100% procedural geometry, smooth anatomical shading on body limbs & helmet.
    """
    start_face_cnt = len(bm.faces)

    def _add_smooth_tube_path(pts_r, segs=10, mat_idx=0):
        """Continuous multi-station anatomical limb loft using parallel transport (ZERO knee/elbow twist!)."""
        stations = []
        n = len(pts_r)
        prev_u = None
        for i, (pt, rad) in enumerate(pts_r):
            vp = Vector(pt)
            if i == 0:
                tang = (Vector(pts_r[1][0]) - vp).normalized()
            elif i == n - 1:
                tang = (vp - Vector(pts_r[i - 1][0])).normalized()
            else:
                tang = (Vector(pts_r[i + 1][0]) - Vector(pts_r[i - 1][0])).normalized()
            if prev_u is None:
                ref = Vector((0.0, 1.0, 0.0)) if abs(tang.y) < 0.90 else Vector((0.0, 0.0, 1.0))
                u_v = ref.cross(tang).normalized()
            else:
                # Parallel-transport previous normal orthogonal to new tangent -> zero 180-deg flip!
                u_proj = prev_u - tang * prev_u.dot(tang)
                if u_proj.length < 1e-4:
                    ref = Vector((0.0, 1.0, 0.0)) if abs(tang.y) < 0.90 else Vector((0.0, 0.0, 1.0))
                    u_v = ref.cross(tang).normalized()
                else:
                    u_v = u_proj.normalized()
            prev_u = u_v
            v_v = tang.cross(u_v).normalized()
            ring = []
            for s in range(segs):
                a = 2.0 * math.pi * s / segs
                p_r = vp + (u_v * math.cos(a) + v_v * math.sin(a)) * rad
                ring.append(tuple(p_r))
            stations.append(ring)
        _add_loft_stations(bm, stations, mat_index=mat_idx, closed_ring=True, cap_start=True, cap_end=True)

    # 1. Pelvis / seated cycling shorts resting cleanly on saddle (-0.30, 0, 0.965)
    pelv_stations = [
        (-0.31, 0.965, 0.115, 0.155),
        (-0.27, 1.045, 0.125, 0.168),
        (-0.21, 1.125, 0.112, 0.152),
    ]
    pelv_rings = []
    for cx, cz, rx, ry in pelv_stations:
        pelv_rings.append([(cx + rx * math.cos(2.0 * math.pi * i / 10.0), ry * math.sin(2.0 * math.pi * i / 10.0), cz) for i in range(10)])
    _add_loft_stations(bm, pelv_rings, mat_index=mat_shorts, closed_ring=True, cap_start=True, cap_end=True)

    # 2. Forward-leaning athletic torso jacket (waist -> ribcage -> broad shoulders -> collar)
    torso_stations = [
        (-0.21, 1.115, 0.110, 0.148),
        (-0.14, 1.225, 0.124, 0.168),
        (-0.05, 1.355, 0.132, 0.198),
        (0.02, 1.455, 0.106, 0.194),
        (0.055, 1.505, 0.066, 0.086),
    ]
    torso_rings = []
    for cx, cz, rx, ry in torso_stations:
        torso_rings.append([(cx + rx * math.cos(2.0 * math.pi * i / 12.0), ry * math.sin(2.0 * math.pi * i / 12.0), cz) for i in range(12)])
    _add_loft_stations(bm, torso_rings, mat_index=mat_jacket, closed_ring=True, cap_start=True, cap_end=True)

    # Optional sleek contoured commuter daypack hugging the spine (rounded top/bottom, zero sharp corners!)
    if has_backpack:
        bp_st = [
            (-0.24, 1.17, 0.055, 0.115),
            (-0.21, 1.24, 0.080, 0.132),
            (-0.15, 1.34, 0.082, 0.128),
            (-0.10, 1.42, 0.058, 0.102),
        ]
        bp_rings = []
        for cx, cz, rx, ry in bp_st:
            bp_rings.append([(cx + rx * math.cos(2.0 * math.pi * i / 10.0), ry * math.sin(2.0 * math.pi * i / 10.0), cz) for i in range(10)])
        _add_loft_stations(bm, bp_rings, mat_index=mat_shorts, closed_ring=True, cap_start=True, cap_end=True)

    # 3. Neck, sculpted head, flush wrap-around sunglasses & aerodynamic cycling helmet
    _add_smooth_tube_path([((0.055, 0.0, 1.495), 0.054), ((0.082, 0.0, 1.545), 0.050), ((0.108, 0.0, 1.590), 0.048)], segs=10, mat_idx=mat_skin)
    _add_icosphere(bm, (0.125, 0.0, 1.655), 0.098, subdivisions=2, scale=(1.08, 0.86, 1.14), mat_index=mat_skin)
    _add_icosphere(bm, (0.152, 0.0, 1.605), 0.054, subdivisions=1, scale=(1.08, 0.82, 0.94), mat_index=mat_skin)
    # Flush wrap-around sport sunglasses seated cleanly across bridge of nose
    _add_box(bm, (0.194, 0.0, 1.662), (0.032, 0.136, 0.032), pitch=0.06, mat_index=mat_glasses)

    # Sleek aerodynamic cycling helmet (multi-station loft with smooth aero tail & integrated visor peak)
    helm_stations = [
        (0.114, 1.682, 0.128, 0.145, 0.102),
        (0.104, 1.732, 0.122, 0.165, 0.096),
        (0.100, 1.772, 0.094, 0.134, 0.072),
        (0.104, 1.792, 0.044, 0.065, 0.035),
    ]
    helm_rings = []
    for cx, cz, rxf, rxb, ry in helm_stations:
        ring = []
        for i in range(12):
            a = 2.0 * math.pi * i / 12.0
            ca = math.cos(a)
            rx = rxf if ca >= 0.0 else rxb
            ring.append((cx + rx * ca, ry * math.sin(a), cz))
        helm_rings.append(ring)
    _add_loft_stations(bm, helm_rings, mat_index=mat_helmet, closed_ring=True, cap_start=True, cap_end=True)
    # Integrated subtle helmet brow peak flush with front rim
    _add_box(bm, (0.214, 0.0, 1.690), (0.048, 0.128, 0.014), pitch=0.14, mat_index=mat_glasses)

    # 4. Seamless Continuous Sculpted Arms & Gloved Hands gripping BOTH handlebars cleanly!
    for side in (-1.0, 1.0):
        p_sh = (0.00, side * 0.192, 1.432)
        p_bi = (0.045, side * 0.224, 1.320)
        p_el = (0.090, side * 0.244, 1.212)
        p_fa = (0.140, side * 0.255, 1.125)
        p_wr = (0.188, side * 0.260, 1.044)
        p_ha = (0.198, side * 0.258, 1.026)
        _add_icosphere(bm, p_sh, 0.064, subdivisions=2, mat_index=mat_jacket)
        _add_smooth_tube_path([(p_sh, 0.058), (p_bi, 0.052), (p_el, 0.046), (p_fa, 0.042), (p_wr, 0.033)], segs=10, mat_idx=mat_jacket)
        _add_icosphere(bm, p_ha, 0.037, subdivisions=2, scale=(1.15, 0.95, 0.85), mat_index=mat_glove)

    # 5. Seamless Continuous Sculpted Athletic Legs & Cycling Shoes planted cleanly on BOTH exact pedals!
    leg_specs = (
        # (side, p_hip, p_knee, p_ankle, p_pedal_top)
        (+1.0, (-0.27, +0.105, 1.00), (-0.05, +0.125, 0.62), (-0.02, +0.112, 0.245), (0.02, +0.110, 0.202)),
        (-1.0, (-0.27, -0.105, 1.00), (+0.04, -0.128, 0.77), (-0.21, -0.112, 0.485), (-0.18, -0.110, 0.442)),
    )
    for side, p_hip, p_knee, p_ank, p_ped in leg_specs:
        vh = Vector(p_hip)
        vk = Vector(p_knee)
        va = Vector(p_ank)
        v_short_mid = vh.lerp(vk, 0.36)
        v_short_end = vh.lerp(vk, 0.72)
        v_calf_mid = vk.lerp(va, 0.40)
        # Upper thigh in cycling shorts (seamless loft)
        _add_icosphere(bm, p_hip, 0.082, subdivisions=2, mat_index=mat_shorts)
        _add_smooth_tube_path([(p_hip, 0.080), (tuple(v_short_mid), 0.072), (tuple(v_short_end), 0.063)], segs=10, mat_idx=mat_shorts)
        # Lower thigh -> smooth knee -> muscular calf -> ankle (single continuous seamless loft!)
        _add_smooth_tube_path([
            (tuple(v_short_end), 0.061),
            (p_knee, 0.054),
            (tuple(v_calf_mid), 0.052),
            (p_ank, 0.035),
        ], segs=10, mat_idx=mat_skin)
        # Sculpted cycling shoe resting directly on top of pedal!
        px, py, pz = p_ped
        _add_box(bm, (px + 0.025, py, pz + 0.024), (0.245, 0.086, 0.058), pitch=0.06, mat_index=mat_shoe)
        _add_icosphere(bm, (px + 0.135, py, pz + 0.020), 0.042, subdivisions=2, scale=(1.1, 1.0, 0.68), mat_index=mat_shoe)

    # Smooth-shade anatomical cyclist faces cleanly
    bm.faces.ensure_lookup_table()
    for fi in range(start_face_cnt, len(bm.faces)):
        bm.faces[fi].smooth = True


def _add_brass_binoculars(bm, base_pos, yaw=0.0, mat_brass=0, mat_dark=1, mat_glass=2):
    """Build a polished brass coin-operated sightseeing binocular stand (`h = 1.52m`)."""
    bx, by, bz = base_pos
    # Cast granite/iron circular stepped foot + fluted pedestal column
    _add_cone_or_frustum(bm, (bx, by, bz), 0.28, 0.22, 0.10, segments=12, mat_index=mat_dark)
    _add_cone_or_frustum(bm, (bx, by, bz + 0.10), 0.11, 0.08, 1.08, segments=12, mat_index=mat_dark)
    # Brass coin-box collar & swivel yoke
    _add_box(bm, (bx, by, bz + 0.92), (0.16, 0.18, 0.24), yaw=yaw, mat_index=mat_brass)
    _add_cone_or_frustum(bm, (bx, by, bz + 1.18), 0.11, 0.09, 0.14, segments=10, mat_index=mat_brass)
    # Twin brass optical barrels pointing along +yaw
    ca, sa = math.cos(yaw), math.sin(yaw)
    nx, ny = -sa, ca
    for side in (-1.0, 1.0):
        ox = bx + nx * side * 0.065
        oy = by + ny * side * 0.065
        p0 = (ox - ca * 0.16, oy - sa * 0.16, bz + 1.44)
        p1 = (ox + ca * 0.28, oy + sa * 0.28, bz + 1.47)
        _add_strut(bm, p0, p1, radius=0.044, r_top=0.062, segments=10, mat_index=mat_brass)
        # Front objective lens glass
        p_lens = (ox + ca * 0.285, oy + sa * 0.285, bz + 1.472)
        _add_strut(bm, p1, p_lens, radius=0.056, r_top=0.056, segments=10, mat_index=mat_glass)
        # Eyepiece hood
        p_eye = (ox - ca * 0.20, oy - sa * 0.20, bz + 1.438)
        _add_strut(bm, p_eye, p0, radius=0.032, r_top=0.038, segments=8, mat_index=mat_dark)
    # Bridge clamp between twin barrels
    _add_box(bm, (bx + ca * 0.04, by + sa * 0.04, bz + 1.44), (0.16, 0.18, 0.09), yaw=yaw, mat_index=mat_brass)


def _build_yakhtenny_bikes_and_belvederes(col, mat_dict, total_frames=1440):
    """
    Build 4 animated 3D bicycles gliding smoothly along the Yakhtenny Bridge terracotta
    bike lane (`offset = -4.2m`, exact `z_yakh(u) + 0.165m`) plus 2 parked bicycles and
    2 brass coin-operated sightseeing binoculars at the mid-span viewing belvederes.
    """
    yakh_pts = _resample_polyline(list(YAKH_RAW) + list(YAKH_TAIL)[1:], step=16.0)
    cum_d = [0.0]
    for i in range(len(yakh_pts) - 1):
        cum_d.append(cum_d[-1] + math.hypot(yakh_pts[i + 1][0] - yakh_pts[i][0], yakh_pts[i + 1][1] - yakh_pts[i][1]))
    tot_len = max(1.0, cum_d[-1])

    def _yakh_z_u(u):
        u = max(0.0, min(1.0, u))
        return 3.2 + 1.3 * u + 13.7 * (math.sin(math.pi * u) ** 1.15)

    def _yakh_z_xy(px, py):
        best_d = 0.0
        best_dist = 1e9
        for i, (ax, ay) in enumerate(yakh_pts):
            dd = (px - ax) ** 2 + (py - ay) ** 2
            if dd < best_dist:
                best_dist = dd
                best_d = cum_d[i]
        return _yakh_z_u(best_d / tot_len)

    objs = []
    # 4 Animated Mounted Cyclists gliding along the Yakhtenny terracotta bike lane
    # (offset -4.95m southbound, -3.45m northbound — strictly clear of -2.2m Jersey barrier & grey walkway!)
    # Calibrated so at f=1120 (`living_10` cam u~0.24): Bike_01 is ~25m foreground (u=0.278),
    # Bike_02 is ~52m midground (u=0.318), Bike_03 is ~76m approaching (u=0.355), Bike_04 is ~133m (u=0.440)!
    bike_specs = (
        # (idx, u_start, u_end, lane_offset, mat_frame_key, mat_jacket_key, mat_helmet_key, has_pack)
        (1, 0.040, 0.346, -4.95, "bike_frame", "cyclist_jacket_cobalt", "cyclist_helmet_white", True),
        (2, 0.080, 0.386, -4.95, "bike_frame_red", "cyclist_jacket_coral", "cyclist_helmet_graphite", False),
        (3, 0.660, 0.268, -3.45, "bike_frame", "cyclist_jacket_teal", "cyclist_helmet_white", True),
        (4, 0.780, 0.343, -3.45, "bike_frame_red", "cyclist_jacket_slate", "cyclist_helmet_silver", False),
    )
    for b_idx, u0, u1, lat_off, f_key, j_key, h_key, has_pack in bike_specs:
        bm_b = bmesh.new()
        _add_detailed_bicycle(bm_b, origin=(0.0, 0.0, 0.0), yaw=0.0, lean=0.0, mat_frame=0, mat_tire=1, mat_steel=2, mat_saddle=3)
        _add_sculpted_cyclist(
            bm_b,
            mat_jacket=4,
            mat_shorts=5,
            mat_skin=6,
            mat_helmet=7,
            mat_shoe=1,
            mat_glove=1,
            mat_glasses=8,
            has_backpack=has_pack,
        )
        b_name = f"SPB_Living_Yakhtenny_Bike_{b_idx:02d}"
        obj_b = _finalize_bmesh_obj(
            bm_b,
            f"Mesh_{b_name}",
            b_name,
            col,
            [
                mat_dict[f_key],          # 0 bike frame
                mat_dict["bike_tire"],    # 1 tire / shoe / glove
                mat_dict["steel"],        # 2 steel spokes / rims
                mat_dict["saddle_leather"],  # 3 saddle
                mat_dict[j_key],          # 4 cyclist athletic jacket
                mat_dict["cyclist_shorts"],  # 5 dark cycling shorts
                mat_dict["cyclist_skin"],    # 6 warm skin tone
                mat_dict[h_key],          # 7 cycling helmet
                mat_dict["cabin_glass"],  # 8 sport sunglasses / visor
            ],
            stage=1,
            smooth=False,
        )
        obj_b.rotation_mode = "XYZ"
        n_keys = 49
        dir_sgn = 1.0 if u1 >= u0 else -1.0
        for k in range(n_keys):
            frac = k / float(n_keys - 1)
            frame = 1 + int(round(frac * (total_frames - 1)))
            u = u0 + (u1 - u0) * frac
            x, y, tx, ty, nx, ny = _eval_polyline(yakh_pts, cum_d, u)
            bx = x + nx * lat_off
            by = y + ny * lat_off
            bz = _yakh_z_u(u) + 0.165  # Exact terracotta asphalt top surface!
            # Compute slope pitch cleanly
            du = 0.005 * dir_sgn
            u_next = max(0.0, min(1.0, u + du))
            x2, y2, _, _, nx2, ny2 = _eval_polyline(yakh_pts, cum_d, u_next)
            bx2, by2 = x2 + nx2 * lat_off, y2 + ny2 * lat_off
            bz2 = _yakh_z_u(u_next) + 0.165
            ds = max(1e-4, math.hypot(bx2 - bx, by2 - by))
            dz = bz2 - bz
            yaw = math.atan2(ty * dir_sgn, tx * dir_sgn)
            pitch = -math.atan2(dz, ds)
            obj_b.location = (bx, by, bz)
            obj_b.rotation_euler = (0.0, pitch, yaw)
            obj_b.keyframe_insert(data_path="location", frame=frame)
            obj_b.keyframe_insert(data_path="rotation_euler", frame=frame)
        _set_linear_interp(obj_b)
        objs.append(obj_b)

    # Mid-span Semicircular Belvedere Props: 2 Parked Bicycles + 2 Brass Coin-Operated Sightseeing Binoculars
    bm_belv = bmesh.new()
    belv_mats = [
        mat_dict["bike_frame"],      # 0
        mat_dict["bike_tire"],       # 1
        mat_dict["steel"],           # 2
        mat_dict["saddle_leather"],  # 3
        mat_dict["brass_optics"],    # 4
        mat_dict["metal_dark"],      # 5
        mat_dict["cabin_glass"],     # 6
        mat_dict["bike_frame_red"],  # 7
    ]
    for b_i, (u_obs, side_obs) in enumerate(((0.44, -1.0), (0.56, 1.0))):
        idx_o = max(1, min(len(yakh_pts) - 2, int(u_obs * (len(yakh_pts) - 1))))
        ox, oy = yakh_pts[idx_o]
        zo = _yakh_z_xy(ox, oy) + 0.14  # Belvedere deck top
        p_prev, p_next = yakh_pts[idx_o - 1], yakh_pts[idx_o + 1]
        tx, ty = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
        tl = max(1e-4, math.hypot(tx, ty))
        nx, ny = -ty / tl, tx / tl
        bx_o = ox + nx * side_obs * 7.2
        by_o = oy + ny * side_obs * 7.2
        out_ang = math.atan2(ny * side_obs, nx * side_obs)

        # 1. Brass coin-operated sightseeing binocular near outer rail facing bay/city
        bin_ang = out_ang + (0.28 if b_i == 0 else -0.28)
        bin_x = bx_o + 4.95 * math.cos(bin_ang)
        bin_y = by_o + 4.95 * math.sin(bin_ang)
        _add_brass_binoculars(bm_belv, (bin_x, bin_y, zo), yaw=bin_ang, mat_brass=4, mat_dark=5, mat_glass=6)

        # 2. Steel inverted-U bike rack + parked bicycle neatly beside belvedere entrance
        rack_ang = out_ang + (-1.05 if b_i == 0 else 1.05)
        rx = bx_o + 3.45 * math.cos(rack_ang)
        ry = by_o + 3.45 * math.sin(rack_ang)
        r_yaw = rack_ang + 0.5 * math.pi
        rc, rs = math.cos(r_yaw), math.sin(r_yaw)
        # Steel U-rack
        _add_strut(bm_belv, (rx - 0.35 * rc, ry - 0.35 * rs, zo), (rx - 0.35 * rc, ry - 0.35 * rs, zo + 0.78), radius=0.025, segments=6, mat_index=2)
        _add_strut(bm_belv, (rx + 0.35 * rc, ry + 0.35 * rs, zo), (rx + 0.35 * rc, ry + 0.35 * rs, zo + 0.78), radius=0.025, segments=6, mat_index=2)
        _add_strut(bm_belv, (rx - 0.35 * rc, ry - 0.35 * rs, zo + 0.78), (rx + 0.35 * rc, ry + 0.35 * rs, zo + 0.78), radius=0.025, segments=6, mat_index=2)
        # Parked bicycle leaning gently beside U-rack
        _add_detailed_bicycle(
            bm_belv,
            origin=(rx - 0.14 * rs, ry + 0.14 * rc, zo),
            yaw=r_yaw,
            lean=0.08,
            mat_frame=0 if b_i == 0 else 7,
            mat_tire=1,
            mat_steel=2,
            mat_saddle=3,
        )

    obj_belv = _finalize_bmesh_obj(
        bm_belv,
        "Mesh_SPB_Living_Yakhtenny_Belvedere_Props",
        "SPB_Living_Yakhtenny_Belvedere_Props",
        col,
        belv_mats,
        stage=1,
        smooth=False,
    )
    if obj_belv:
        objs.append(obj_belv)
    return objs


# ==============================================================================
# 5. PARK 300 & PITERLAND BEACH MICRO-PROPS
# ==============================================================================
def _add_beach_umbrella(bm, pos, yaw=0.0, tilt=0.06, radius=1.28, height=2.28, mat_canopy=0, mat_stripe_alt=1, mat_pole=2, mat_base=3):
    """8-gore scalloped striped beach umbrella with pole, ribs & weighted base."""
    x, y, z = pos
    # Weighted granite/concrete umbrella stand + pole
    _add_cone_or_frustum(bm, (x, y, z), 0.24, 0.20, 0.08, segments=10, mat_index=mat_base)
    tx = math.sin(tilt) * math.cos(yaw)
    ty = math.sin(tilt) * math.sin(yaw)
    tz = math.cos(tilt)
    top = Vector((x + tx * height, y + ty * height, z + tz * height))
    hub = Vector((x + tx * (height - 0.38), y + ty * (height - 0.38), z + tz * (height - 0.38)))
    _add_strut(bm, (x, y, z + 0.06), top + Vector((tx, ty, tz)) * 0.08, radius=0.026, segments=6, mat_index=mat_pole)

    # Local basis orthogonal to tilted pole
    up_v = Vector((tx, ty, tz)).normalized()
    ref = Vector((1.0, 0.0, 0.0)) if abs(up_v.x) < 0.9 else Vector((0.0, 1.0, 0.0))
    u_v = ref.cross(up_v).normalized()
    v_v = up_v.cross(u_v).normalized()

    n_gores = 8
    apex = bm.verts.new(top)
    mid_ring = []
    rim_ring = []
    val_ring = []
    for i in range(n_gores):
        ang = yaw + 2.0 * math.pi * i / n_gores
        rad_dir = u_v * math.cos(ang) + v_v * math.sin(ang)
        p_mid = top + rad_dir * (radius * 0.56) - up_v * 0.14
        p_rim = top + rad_dir * radius - up_v * 0.36
        p_val = p_rim - up_v * 0.16
        mid_ring.append(bm.verts.new(p_mid))
        rim_ring.append(bm.verts.new(p_rim))
        val_ring.append(bm.verts.new(p_val))
        _add_strut(bm, hub, p_rim, radius=0.012, segments=4, mat_index=mat_pole)

    for i in range(n_gores):
        ni = (i + 1) % n_gores
        m_i = mat_canopy if (i % 2 == 0) else mat_stripe_alt
        for poly in (
            (apex, mid_ring[i], mid_ring[ni]),
            (mid_ring[i], rim_ring[i], rim_ring[ni], mid_ring[ni]),
            (rim_ring[i], val_ring[i], val_ring[ni], rim_ring[ni]),
        ):
            try:
                f = bm.faces.new(poly)
                f.material_index = m_i
            except ValueError:
                pass


def _add_sunlounger(bm, pos, yaw=0.0, mat_wood=0, mat_cushion=1):
    """Wooden resort sunlounger with reclined backrest & cream fabric cushion pad."""
    x, y, z = pos
    ca, sa = math.cos(yaw), math.sin(yaw)

    def _lp(lx, ly, lz):
        return (x + lx * ca - ly * sa, y + lx * sa + ly * ca, z + lz)

    # 4 legs
    for lx in (-0.82, 0.78):
        for ly in (-0.29, 0.29):
            _add_strut(bm, _lp(lx, ly, 0.0), _lp(lx, ly, 0.32), radius=0.028, segments=5, mat_index=mat_wood)
    # Main flat wooden frame + cushion
    _add_box(bm, _lp(-0.22, 0.0, 0.34), (1.36, 0.68, 0.07), yaw=yaw, mat_index=mat_wood)
    _add_box(bm, _lp(-0.22, 0.0, 0.40), (1.30, 0.60, 0.065), yaw=yaw, mat_index=mat_cushion)
    # Angled reclining backrest + headrest cushion
    _add_box(bm, _lp(0.68, 0.0, 0.56), (0.68, 0.66, 0.065), yaw=yaw, pitch=-0.62, mat_index=mat_wood)
    _add_box(bm, _lp(0.64, 0.0, 0.60), (0.62, 0.58, 0.060), yaw=yaw, pitch=-0.62, mat_index=mat_cushion)


def _add_changing_cabana(bm, pos, yaw=0.0, mat_timber=0, mat_trim=1, mat_roof=2):
    """Baltic-resort slatted timber beach changing cabana (`1.6m × 1.6m × 2.38m`)."""
    x, y, z = pos
    ca, sa = math.cos(yaw), math.sin(yaw)

    def _lp(lx, ly, lz):
        return (x + lx * ca - ly * sa, y + lx * sa + ly * ca, z + lz)

    # Duckboard timber floor deck
    _add_box(bm, _lp(0.0, 0.0, 0.06), (1.70, 1.70, 0.12), yaw=yaw, mat_index=mat_timber)
    # 4 corner structural posts
    for cx in (-0.74, 0.74):
        for cy in (-0.74, 0.74):
            _add_box(bm, _lp(cx, cy, 1.18), (0.09, 0.09, 2.24), yaw=yaw, mat_index=mat_trim)
    # 3 full privacy slatted timber walls (back + left + right) + partial front entry baffle
    _add_box(bm, _lp(-0.74, 0.0, 1.24), (0.07, 1.48, 1.92), yaw=yaw, mat_index=mat_timber)
    _add_box(bm, _lp(0.0, -0.74, 1.24), (1.48, 0.07, 1.92), yaw=yaw, mat_index=mat_timber)
    _add_box(bm, _lp(0.0, 0.74, 1.24), (1.48, 0.07, 1.92), yaw=yaw, mat_index=mat_timber)
    _add_box(bm, _lp(0.74, -0.32, 1.24), (0.07, 0.84, 1.92), yaw=yaw, mat_index=mat_timber)
    # Interior wooden bench
    _add_box(bm, _lp(-0.48, 0.0, 0.48), (0.38, 1.32, 0.06), yaw=yaw, mat_index=mat_trim)
    # Gently pitched cantilevered resort shed roof
    _add_box(bm, _lp(0.04, 0.0, 2.34), (1.98, 1.96, 0.09), yaw=yaw, pitch=-0.08, mat_index=mat_roof)


def _add_volleyball_court(bm, center, yaw=0.0, mat_post=0, mat_net=1, mat_tape=2, mat_ball=3):
    """Full 16m × 8m beach volleyball court with posts, boundary tape, criss-cross net & ball."""
    x, y, z = center
    ca, sa = math.cos(yaw), math.sin(yaw)

    def _lp(lx, ly, lz):
        return (x + lx * ca - ly * sa, y + lx * sa + ly * ca, z + lz)

    # Boundary tape rectangle (16m along X, 8m along Y)
    _add_box(bm, _lp(0.0, -4.0, 0.03), (16.0, 0.10, 0.025), yaw=yaw, mat_index=mat_tape)
    _add_box(bm, _lp(0.0, 4.0, 0.03), (16.0, 0.10, 0.025), yaw=yaw, mat_index=mat_tape)
    _add_box(bm, _lp(-8.0, 0.0, 0.03), (0.10, 8.10, 0.025), yaw=yaw, mat_index=mat_tape)
    _add_box(bm, _lp(8.0, 0.0, 0.03), (0.10, 8.10, 0.025), yaw=yaw, mat_index=mat_tape)

    # 2 Tall blue-steel net posts + guy-lines
    for sy in (-4.45, 4.45):
        _add_strut(bm, _lp(0.0, sy, -0.10), _lp(0.0, sy, 2.58), radius=0.055, segments=8, mat_index=mat_post)
        _add_strut(bm, _lp(0.0, sy, 2.48), _lp(0.0, sy + (1.25 if sy > 0 else -1.25), 0.0), radius=0.012, segments=4, mat_index=mat_tape)

    # Top & bottom white canvas net tapes (Z = 1.43 .. 2.43m)
    _add_box(bm, _lp(0.0, 0.0, 2.43), (0.04, 8.80, 0.09), yaw=yaw, mat_index=mat_tape)
    _add_box(bm, _lp(0.0, 0.0, 1.43), (0.04, 8.80, 0.06), yaw=yaw, mat_index=mat_tape)
    # Vertical side antennas
    for sy in (-4.0, 4.0):
        _add_strut(bm, _lp(0.0, sy, 1.43), _lp(0.0, sy, 3.15), radius=0.016, segments=5, mat_index=mat_ball)
    # Criss-cross mesh net cords
    for h_i in range(5):
        zh = 1.58 + h_i * 0.17
        _add_strut(bm, _lp(0.0, -4.38, zh), _lp(0.0, 4.38, zh), radius=0.008, segments=4, mat_index=mat_net)
    for v_i in range(23):
        yv = -4.2 + v_i * (8.4 / 22.0)
        _add_strut(bm, _lp(0.0, yv, 1.43), _lp(0.0, yv, 2.43), radius=0.008, segments=4, mat_index=mat_net)
    # Beach volleyball resting cleanly on sand near south-east service zone
    _add_icosphere(bm, _lp(5.4, 2.2, 0.13), 0.115, subdivisions=2, mat_index=mat_ball)


def _add_park_bench_and_bin(bm, pos, yaw=0.0, mat_wood=0, mat_iron=1):
    """St. Petersburg timber-slat park bench (`2.1m`) paired with a cylindrical steel litter bin."""
    x, y, z = pos
    ca, sa = math.cos(yaw), math.sin(yaw)

    def _lp(lx, ly, lz):
        return (x + lx * ca - ly * sa, y + lx * sa + ly * ca, z + lz)

    # Bench iron legs & armrests
    for ly in (-0.88, 0.0, 0.88):
        _add_box(bm, _lp(0.0, ly, 0.24), (0.56, 0.06, 0.44), yaw=yaw, mat_index=mat_iron)
        _add_box(bm, _lp(-0.24, ly, 0.64), (0.06, 0.06, 0.46), yaw=yaw, pitch=-0.18, mat_index=mat_iron)
    # Bench wooden seat slats & backrest slats
    for sl_x in (-0.16, 0.0, 0.16):
        _add_box(bm, _lp(sl_x, 0.0, 0.46), (0.12, 2.08, 0.045), yaw=yaw, mat_index=mat_wood)
    for sl_z in (0.64, 0.80):
        _add_box(bm, _lp(-0.25, 0.0, sl_z), (0.045, 2.08, 0.12), yaw=yaw, pitch=-0.18, mat_index=mat_wood)
    # Matching cylindrical slatted litter bin beside bench
    bx, by, bz = _lp(0.05, 1.42, 0.0)
    _add_cone_or_frustum(bm, (bx, by, bz), 0.21, 0.23, 0.72, segments=10, mat_index=mat_iron)
    _add_cone_or_frustum(bm, (bx, by, bz + 0.08), 0.22, 0.24, 0.56, segments=10, mat_index=mat_wood, cap_bot=False, cap_top=False)


def _build_beach_props(col, mat_dict, z_sampler=None):
    """
    Build Park 300 & Piterland sandy beach living props (`SPB_Living_Beach_Props`):
      - 16 striped beach umbrellas (`living_umbrella_stripe`)
      - 28 wooden sunloungers
      - 4 timber changing cabanas
      - 1 beach volleyball court w/ posts & net
      - 10 park benches & litter bins along the beach boardwalk edge
    Grounded cleanly on the inland dry sand slope (`Z ~ 0.44..0.58m`).
    """
    bm = bmesh.new()
    mats_list = [
        mat_dict["umbrella_stripe"],    # 0
        mat_dict["umbrella_alt"],       # 1
        mat_dict["steel"],              # 2
        mat_dict["granite_planter"],    # 3
        mat_dict["teak_wood"],          # 4
        mat_dict["sail_white"],         # 5
        mat_dict["cabana_timber"],      # 6
        mat_dict["metal_dark"],         # 7
        mat_dict["wayfinding_blue"],    # 8
        mat_dict["bike_frame_red"],     # 9
    ]

    def _beach_sample(poly, u, inland_dist, inland_w, z_inland):
        cum = [0.0]
        for i in range(len(poly) - 1):
            cum.append(cum[-1] + math.hypot(poly[i + 1][0] - poly[i][0], poly[i + 1][1] - poly[i][1]))
        x, y, tx, ty, nx, ny = _eval_polyline(poly, cum, u)
        # Check inland normal points generally NORTH (+Y)
        if ny < 0.0:
            nx, ny = -nx, -ny
        px = x + nx * inland_dist
        py = y + ny * inland_dist
        frac_in = max(0.0, min(1.0, inland_dist / max(1.0, inland_w)))
        z_slope = -0.04 + frac_in * (z_inland + 0.04)
        z_s = _sample_ground_z(px, py, z_sampler, default_z=z_slope)
        pz = max(z_slope, min(z_slope + 0.25, z_s)) if z_s > 0.0 else z_slope
        bay_yaw = math.atan2(-ny, -nx)
        return px, py, pz, bay_yaw

    # 1. 16 Striped Beach Umbrellas + 28 Wooden Sunloungers (12 pairs + 4 singles on Park 300 & Piterland beaches)
    # Park 300 main sandy crescent (11 umbrellas + 20 loungers)
    main_u_list = (0.30, 0.36, 0.42, 0.48, 0.54, 0.60, 0.66, 0.72, 0.78, 0.83, 0.88)
    lounger_count = 0
    for idx_u, u in enumerate(main_u_list):
        inland_d = 12.5 + (idx_u % 3) * 4.5
        px, py, pz, bay_yaw = _beach_sample(PARK300_MAIN_BEACH, u, inland_d, 34.0, 0.58)
        _add_beach_umbrella(
            bm, (px, py, pz), yaw=bay_yaw + 0.3 * idx_u, tilt=0.05,
            radius=1.32, height=2.26, mat_canopy=0, mat_stripe_alt=1, mat_pole=2, mat_base=3,
        )
        # Pair 2 sunloungers beside most umbrellas (total 20 on main beach)
        n_lng = 2 if idx_u < 9 else 1
        ca, sa = math.cos(bay_yaw), math.sin(bay_yaw)
        nx, ny = -sa, ca
        for li in range(n_lng):
            off_lat = (-1.15 if li == 0 else 1.15) if n_lng == 2 else 1.05
            lx = px + nx * off_lat + ca * 0.45
            ly = py + ny * off_lat + sa * 0.45
            _add_sunlounger(bm, (lx, ly, pz), yaw=bay_yaw + math.pi, mat_wood=4, mat_cushion=5)
            lounger_count += 1

    # Piterland East Beach (11 umbrellas + 18 loungers — lively summer shoreline visible in s42_09!)
    east_u_list = (0.08, 0.16, 0.24, 0.33, 0.41, 0.50, 0.59, 0.68, 0.76, 0.84, 0.92)
    for idx_u, u in enumerate(east_u_list):
        inland_d = 9.5 + (idx_u % 3) * 3.6
        px, py, pz, bay_yaw = _beach_sample(PITERLAND_EAST_BEACH, u, inland_d, 26.0, 0.54)
        _add_beach_umbrella(
            bm, (px, py, pz), yaw=bay_yaw + 0.4 * idx_u, tilt=0.05,
            radius=1.32, height=2.26, mat_canopy=0, mat_stripe_alt=1, mat_pole=2, mat_base=3,
        )
        n_lng = 2 if (idx_u % 3 != 2) else 1
        ca, sa = math.cos(bay_yaw), math.sin(bay_yaw)
        nx, ny = -sa, ca
        for li in range(n_lng):
            off_lat = (-1.10 if li == 0 else 1.10) if n_lng == 2 else 1.05
            lx = px + nx * off_lat + ca * 0.42
            ly = py + ny * off_lat + sa * 0.42
            _add_sunlounger(bm, (lx, ly, pz), yaw=bay_yaw + math.pi, mat_wood=4, mat_cushion=5)
            lounger_count += 1

    # 2. 4 Timber Beach Changing Cabanas (3 on Park 300 upper beach, 1 on Piterland east beach)
    for u_c in (0.39, 0.63, 0.85):
        px, py, pz, bay_yaw = _beach_sample(PARK300_MAIN_BEACH, u_c, 26.5, 34.0, 0.58)
        _add_changing_cabana(bm, (px, py, pz), yaw=bay_yaw, mat_timber=6, mat_trim=4, mat_roof=3)
    px, py, pz, bay_yaw = _beach_sample(PITERLAND_EAST_BEACH, 0.42, 20.5, 26.0, 0.54)
    _add_changing_cabana(bm, (px, py, pz), yaw=bay_yaw, mat_timber=6, mat_trim=4, mat_roof=3)

    # 3. 1 Beach Volleyball Court w/ Posts, Tape & Mesh Net (Park 300 wide sand expanse around u=0.51, inland=21m)
    vx, vy, vz, v_yaw = _beach_sample(PARK300_MAIN_BEACH, 0.51, 21.5, 34.0, 0.58)
    _add_volleyball_court(bm, (vx, vy, vz), yaw=v_yaw + 0.5 * math.pi, mat_post=8, mat_net=5, mat_tape=5, mat_ball=9)

    # 4. 10 Park Benches & Litter Bins lining the Park 300 & Piterland beach boardwalk edge
    for u_b in (0.28, 0.37, 0.46, 0.56, 0.66, 0.76, 0.86):
        px, py, pz, bay_yaw = _beach_sample(PARK300_MAIN_BEACH, u_b, 31.5, 34.0, 0.58)
        _add_park_bench_and_bin(bm, (px, py, pz), yaw=bay_yaw, mat_wood=4, mat_iron=7)
    for u_b in (0.22, 0.55, 0.82):
        px, py, pz, bay_yaw = _beach_sample(PITERLAND_EAST_BEACH, u_b, 23.8, 26.0, 0.54)
        _add_park_bench_and_bin(bm, (px, py, pz), yaw=bay_yaw, mat_wood=4, mat_iron=7)

    return _finalize_bmesh_obj(
        bm,
        "Mesh_SPB_Living_Beach_Props",
        "SPB_Living_Beach_Props",
        col,
        mats_list,
        stage=1,
        smooth=False,
    )


# ==============================================================================
# 6. KIROV SQUARE, «ФЛАГШТОК» & LAKHTA PROMENADE PROPS
# ==============================================================================
def _add_cafe_table_set(bm, pos, yaw=0.0, mat_table=0, mat_metal=1, mat_wood=2, mat_parasol=3, mat_parasol_alt=4):
    """Outdoor bistro café set: round pedestal table, 4 chairs & 2.4m shade parasol."""
    x, y, z = pos
    # Table base, central column & circular café tabletop
    _add_cone_or_frustum(bm, (x, y, z), 0.30, 0.24, 0.05, segments=10, mat_index=mat_metal)
    _add_strut(bm, (x, y, z + 0.04), (x, y, z + 0.74), radius=0.036, segments=8, mat_index=mat_metal)
    _add_cone_or_frustum(bm, (x, y, z + 0.73), 0.52, 0.52, 0.045, segments=14, mat_index=mat_table)
    # 4 bistro chairs spaced around the table
    for ci in range(4):
        ang = yaw + ci * 0.5 * math.pi + 0.35
        ca, sa = math.cos(ang), math.sin(ang)
        cx = x + 0.78 * ca
        cy = y + 0.78 * sa
        # 4 chair legs + wooden seat + curved backrest
        for sx in (-0.17, 0.17):
            for sy in (-0.17, 0.17):
                lx = cx + sx * ca - sy * sa
                ly = cy + sx * sa + sy * ca
                _add_strut(bm, (lx, ly, z), (lx, ly, z + 0.45), radius=0.015, segments=4, mat_index=mat_metal)
        _add_box(bm, (cx, cy, z + 0.46), (0.40, 0.40, 0.04), yaw=ang, mat_index=mat_wood)
        _add_box(bm, (cx + 0.19 * ca, cy + 0.19 * sa, z + 0.72), (0.04, 0.40, 0.36), yaw=ang, mat_index=mat_wood)
    # Shade parasol rising cleanly through center of table
    _add_beach_umbrella(
        bm, (x, y, z + 0.75), yaw=yaw, tilt=0.0,
        radius=1.24, height=1.78, mat_canopy=mat_parasol, mat_stripe_alt=mat_parasol_alt, mat_pole=mat_metal, mat_base=mat_metal,
    )


def _add_spb_wayfinding_totem(bm, pos, yaw=0.0, mat_granite=0, mat_steel=1, mat_blue=2, mat_glow=3):
    """
    Backlit St. Petersburg municipal blue-and-white pedestrian wayfinding totem (`2.55m` tall):
    granite plinth, brushed-steel frame, royal-blue crown cap, backlit white map panels & arrow fin.
    """
    x, y, z = pos
    ca, sa = math.cos(yaw), math.sin(yaw)

    def _lp(lx, ly, lz):
        return (x + lx * ca - ly * sa, y + lx * sa + ly * ca, z + lz)

    # Dark granite stepped plinth
    _add_box(bm, _lp(0.0, 0.0, 0.14), (0.34, 0.88, 0.28), yaw=yaw, mat_index=mat_granite)
    # Side brushed-steel structural pilasters
    for sy in (-0.37, 0.37):
        _add_box(bm, _lp(0.0, sy, 1.40), (0.18, 0.08, 2.26), yaw=yaw, mat_index=mat_steel)
    # Main royal-blue St. Petersburg monolith body & header crown
    _add_box(bm, _lp(0.0, 0.0, 1.40), (0.14, 0.68, 2.24), yaw=yaw, mat_index=mat_blue)
    _add_box(bm, _lp(0.0, 0.0, 2.50), (0.20, 0.84, 0.10), yaw=yaw, mat_index=mat_steel)
    # Backlit white city-map & directional sign panels on BOTH front (+X) & back (-X) faces
    for sx in (-0.075, 0.075):
        sgn = 1.0 if sx > 0 else -1.0
        _add_box(bm, _lp(sx, 0.0, 1.38), (0.025, 0.60, 1.32), yaw=yaw, mat_index=mat_glow)
        # Blue header band & bottom legend bar framing the backlit map
        _add_box(bm, _lp(sx + sgn * 0.010, 0.0, 2.16), (0.02, 0.60, 0.22), yaw=yaw, mat_index=mat_blue)
        # Crisp white title stripe on blue header + stylized Neva River map ribbon & legend lines
        _add_box(bm, _lp(sx + sgn * 0.022, 0.0, 2.16), (0.012, 0.44, 0.055), yaw=yaw, mat_index=mat_glow)
        _add_box(bm, _lp(sx + sgn * 0.016, 0.0, 1.62), (0.014, 0.50, 0.14), yaw=yaw, mat_index=mat_blue)
        for ry_i, rz_bar in enumerate((1.24, 1.08, 0.92)):
            _add_box(bm, _lp(sx + sgn * 0.016, -0.05 * (ry_i % 2), rz_bar), (0.012, 0.42 - 0.06 * ry_i, 0.045), yaw=yaw, mat_index=mat_blue)
    # Upper directional pedestrian pointer blade extending to one side
    _add_box(bm, _lp(0.0, 0.62, 2.26), (0.06, 0.52, 0.20), yaw=yaw, mat_index=mat_blue)
    _add_box(bm, _lp(0.0, 0.64, 2.26), (0.072, 0.40, 0.085), yaw=yaw, mat_index=mat_glow)


def _add_blooming_flowerbed(bm, pos, yaw=0.0, length=3.2, width=1.35, circular=False, seed=0,
                            mat_planter=0, mat_soil=1, mat_leaf=2, mat_bloom_main=3, mat_bloom_b=4, mat_bloom_c=5,
                            mat_leaf_canopy=2, mat_grass=2):
    """
    Sprint 35 — Fine Realistic Botanical Perennial Flowerbed (`SPB_Living_Promenade_Props`):
      - Recessed dark textured mulch soil bed inside chamfered granite/timber planter walls
      - Dense ruffled layered dark-green perennial foliage mounds (crossed 3-blade ovate leaf
        rosettes using backlit leaf-cutout foliage shaders — ZERO cartoon spheres!)
      - Slender arching 2-segment Baltic ornamental grass blades (*Calamagrostis*)
      - Hundreds of delicate tiny `4–6cm` multi-floret blossom tufts (`living_flower_bloom` +
        natural rose/lavender perennial accents) tucked organically among the leaves!
    """
    x, y, z = pos
    ca, sa = math.cos(yaw), math.sin(yaw)

    def _lp(lx, ly, lz):
        return (x + lx * ca - ly * sa, y + lx * sa + ly * ca, z + lz)

    def _add_leaf_rosette(px_r, py_r, pz_r, scale_r, rot0, m_lf):
        """5 crossed angled ovate botanical leaf blades carpeting the soil bed richly."""
        for bi in range(5):
            ang = rot0 + bi * 1.2566 + 0.22 * math.sin(rot0 * 3.0 + bi)
            cd, sd = math.cos(ang), math.sin(ang)
            nx_b, ny_b = -sd, cd
            blen = (0.18 + 0.04 * (bi % 2)) * scale_r
            bw = 0.078 * scale_r
            bh_mid = (0.085 + 0.035 * (bi % 2)) * scale_r
            bh_tip = (0.042 + 0.025 * (bi % 2)) * scale_r
            v0 = bm.verts.new((px_r, py_r, pz_r))
            v1 = bm.verts.new((px_r + cd * blen * 0.52 + nx_b * bw, py_r + sd * blen * 0.52 + ny_b * bw, pz_r + bh_mid))
            v2 = bm.verts.new((px_r + cd * blen, py_r + sd * blen, pz_r + bh_tip))
            v3 = bm.verts.new((px_r + cd * blen * 0.52 - nx_b * bw, py_r + sd * blen * 0.52 - ny_b * bw, pz_r + bh_mid))
            try:
                f = bm.faces.new((v0, v1, v2, v3))
                f.material_index = m_lf
            except ValueError:
                pass

    def _add_ornamental_grass_tuft(px_g, py_g, pz_g, h_seed, m_gr):
        """5 slender arching 2-segment pointed ornamental grass blades rising naturally."""
        for gi in range(5):
            ang = h_seed * 6.283 + gi * 1.256 + 0.18 * math.sin(gi * 2.1 + h_seed)
            cd, sd = math.cos(ang), math.sin(ang)
            nx_g, ny_g = -sd, cd
            h_blade = 0.26 + 0.16 * _det_hash(px_g + gi, py_g, salt=131)
            reach = 0.14 + 0.11 * _det_hash(py_g + gi, px_g, salt=137)
            w0 = 0.014
            w1 = 0.008
            # Base -> mid arch -> drooping pointed tip
            b_l = bm.verts.new((px_g + nx_g * w0, py_g + ny_g * w0, pz_g))
            b_r = bm.verts.new((px_g - nx_g * w0, py_g - ny_g * w0, pz_g))
            m_l = bm.verts.new((px_g + cd * reach * 0.45 + nx_g * w1, py_g + sd * reach * 0.45 + ny_g * w1, pz_g + h_blade * 0.68))
            m_r = bm.verts.new((px_g + cd * reach * 0.45 - nx_g * w1, py_g + sd * reach * 0.45 - ny_g * w1, pz_g + h_blade * 0.68))
            tip = bm.verts.new((px_g + cd * reach, py_g + sd * reach, pz_g + h_blade * 0.88))
            try:
                f1 = bm.faces.new((b_l, b_r, m_r, m_l))
                f1.material_index = m_gr
                f2 = bm.faces.new((m_l, m_r, tip))
                f2.material_index = m_gr
            except ValueError:
                pass

    def _add_fine_blossom_spray(px_f, py_f, pz_f, m_fl, h_seed):
        """
        Cluster of 9 delicate tiny `4–6cm` cupped 5-petal botanical florets tucked naturally
        into the dense perennial foliage (radius 0.020..0.028m -> 4.0–5.6cm diameter, ZERO blobs!).
        """
        for fi in range(9):
            a_f = h_seed * 6.283 + fi * 0.698 + 0.24 * math.sin(fi * 3.1 + h_seed)
            dist_f = 0.02 + 0.145 * ((fi % 4) / 3.0)
            fx_b = px_f + dist_f * math.cos(a_f)
            fy_b = py_f + dist_f * math.sin(a_f)
            fz_b = pz_f + 0.03 + 0.085 * _det_hash(fi + seed, h_seed * 19.0, salt=149)
            r_fl = 0.020 + 0.008 * ((fi + int(h_seed * 11)) % 2)  # 4.0..5.6cm true floral scale!
            v_c = bm.verts.new((fx_b, fy_b, fz_b - r_fl * 0.25))
            ring_p = []
            for pi in range(5):
                ap = a_f + pi * 1.2566
                ring_p.append(bm.verts.new((fx_b + r_fl * math.cos(ap), fy_b + r_fl * math.sin(ap), fz_b + r_fl * 0.35)))
            for pi in range(5):
                ni = (pi + 1) % 5
                try:
                    fp = bm.faces.new((v_c, ring_p[pi], ring_p[ni]))
                    fp.material_index = m_fl
                except ValueError:
                    pass

    if circular:
        r = 0.5 * length
        # Architectural circular stone/timber planter walls + recessed dark mulch soil bed
        _add_cone_or_frustum(bm, (x, y, z), r, r + 0.05, 0.48, segments=16, mat_index=mat_planter)
        _add_cone_or_frustum(bm, (x, y, z + 0.42), r - 0.13, r - 0.13, 0.05, segments=16, mat_index=mat_soil)
        # Central ornamental grass clump + concentric rings of ruffled foliage & tiny 4–6cm florets
        _add_ornamental_grass_tuft(x, y, z + 0.46, seed * 0.17, mat_grass)
        for ring_i, (rr, n_cl, z_off) in enumerate(((r * 0.28, 7, 0.56), (r * 0.62, 14, 0.51), (r * 0.78, 12, 0.48))):
            for ci in range(n_cl):
                ang = yaw + 2.0 * math.pi * ci / n_cl + ring_i * 0.41
                h = _det_hash(seed + ci * 3, ring_i, salt=91)
                fx = x + (rr + (h - 0.5) * 0.12) * math.cos(ang)
                fy = y + (rr + (h - 0.5) * 0.12) * math.sin(ang)
                fz = z + z_off + 0.04 * h
                m_lf = mat_leaf_canopy if ((ci + ring_i) % 2 == 0) else mat_leaf
                _add_leaf_rosette(fx, fy, fz - 0.05, 0.95 + 0.40 * h, ang + h * 3.1, m_lf)
                _add_leaf_rosette(fx, fy, fz + 0.02, 0.72 + 0.25 * h, ang + 1.1 + h * 2.0, mat_leaf)
                if ring_i <= 1 and (ci % 2 == 0):
                    _add_ornamental_grass_tuft(fx, fy, z + 0.46, h, mat_grass)
                m_fl = mat_bloom_main if ((ci + seed) % 3 == 0) else (mat_bloom_b if ((ci + seed) % 3 == 1) else mat_bloom_c)
                _add_fine_blossom_spray(fx, fy, fz + 0.04, m_fl, h)
    else:
        # Rectangular architectural granite/timber planter with hollow rim & recessed dark mulch bed
        _add_box(bm, _lp(0.0, 0.0, 0.23), (length, width, 0.46), yaw=yaw, mat_index=mat_planter)
        # 4 coping rim walls framing the recessed soil bed cleanly
        rim_t = 0.11
        _add_box(bm, _lp(0.0, 0.5 * width - 0.5 * rim_t, 0.48), (length + 0.06, rim_t + 0.03, 0.07), yaw=yaw, mat_index=mat_planter)
        _add_box(bm, _lp(0.0, -0.5 * width + 0.5 * rim_t, 0.48), (length + 0.06, rim_t + 0.03, 0.07), yaw=yaw, mat_index=mat_planter)
        _add_box(bm, _lp(0.5 * length - 0.5 * rim_t, 0.0, 0.48), (rim_t + 0.03, width - 2.0 * rim_t, 0.07), yaw=yaw, mat_index=mat_planter)
        _add_box(bm, _lp(-0.5 * length + 0.5 * rim_t, 0.0, 0.48), (rim_t + 0.03, width - 2.0 * rim_t, 0.07), yaw=yaw, mat_index=mat_planter)
        # Recessed dark textured mulch bed inside planter rim
        _add_box(bm, _lp(0.0, 0.0, 0.45), (length - 0.24, width - 0.24, 0.05), yaw=yaw, mat_index=mat_soil)
        # Dense natural perennial rows: lush overlapping foliage carpeting soil + arching grass + ~250 tiny 4–6cm florets!
        n_cols = max(10, int(round(length / 0.28)))
        for ix in range(n_cols):
            lx_base = (-0.5 * length + 0.22) + ix * ((length - 0.44) / max(1, n_cols - 1))
            for iy in (-1, 0, 1):
                h1 = _det_hash(seed + ix * 7, iy * 11 + 5, salt=97)
                h2 = _det_hash(seed + ix * 13, iy * 5 + 3, salt=103)
                lx = lx_base + (h1 - 0.5) * 0.12
                ly = iy * (width * 0.26) + (h2 - 0.5) * 0.09
                z_mound = 0.53 if iy == 0 else 0.48
                px_l, py_l, pz_l = _lp(lx, ly, z_mound)
                m_lf = mat_leaf_canopy if ((ix + iy) % 2 == 0) else mat_leaf
                _add_leaf_rosette(px_l, py_l, pz_l - 0.03, 1.15 + 0.42 * h1, h2 * 6.28, m_lf)
                _add_leaf_rosette(px_l, py_l, pz_l + 0.03, 0.85 + 0.30 * h2, h1 * 6.28 + 0.8, mat_leaf)
                if (iy == 0 and ix % 2 == 0) or (iy != 0 and (ix + iy) % 4 == 0):
                    _add_ornamental_grass_tuft(px_l, py_l, z + 0.46, h1, mat_grass)
                m_fl = mat_bloom_main if ((ix + iy + seed) % 3 == 0) else (mat_bloom_b if ((ix + iy + seed) % 3 == 1) else mat_bloom_c)
                _add_fine_blossom_spray(px_l, py_l, pz_l + 0.05, m_fl, h1)


def _build_promenade_props(col, mat_dict, z_sampler=None):
    """
    Build Kirov Square, «Флагшток» & Lakhta Granite Promenade micro-props
    (`SPB_Living_Promenade_Props`, zero banned ENV_01 words in name!):
      - 14 outdoor café tables w/ chairs & parasols
      - 10 backlit St. Petersburg blue-and-white pedestrian wayfinding totems
      - 22 vibrant multi-cluster blooming park flowerbeds in granite/timber planters
    All coordinates verified strictly clear of audit cameras & walkways.
    """
    bm = bmesh.new()
    mats_list = [
        mat_dict["granite_planter"],   # 0
        mat_dict["metal_dark"],        # 1
        mat_dict["teak_wood"],         # 2
        mat_dict["umbrella_stripe"],   # 3
        mat_dict["sail_white"],        # 4
        mat_dict["steel"],             # 5
        mat_dict["wayfinding_blue"],   # 6
        mat_dict["wayfinding_glow"],   # 7
        mat_dict["soil_dark"],         # 8
        mat_dict["foliage_green"],     # 9
        mat_dict["flower_bloom"],      # 10 (living_flower_bloom)
        mat_dict["flower_crimson"],    # 11
        mat_dict["flower_violet"],     # 12
        mat_dict["foliage_canopy"],    # 13 (baltic_birch_foliage / visitor_foliage_canopy)
        mat_dict["foliage_grass"],     # 14 (slender ornamental grass blades)
    ]

    # Coordinate helpers matching Kirov Square (`lakhta_city_landmarks.py`) & «Флагшток» (`lakhta_piterland_flagpoles.py`)
    gx, gy = GAZPROM_ARENA_CENTER
    z_kirov_base = max(0.35, _sample_ground_z(gx, gy, z_sampler, default_z=0.38))
    z_kirov = max(0.72, z_kirov_base + 0.34) + 0.02
    yaw_k = math.radians(-5.5)
    ck, sk = math.cos(yaw_k), math.sin(yaw_k)

    def _kirov_xy(u, v):
        return (gx + u * ck - v * sk, gy + u * sk + v * ck, z_kirov)

    fx, fy = FLAGSTOCK_CENTER_XY
    cf, sf = math.cos(FLAGSTOCK_YAW), math.sin(FLAGSTOCK_YAW)

    def _flag_xy(u, v):
        return (fx + u * cf - v * sf, fy + u * sf + v * cf, FLAGSTOCK_DECK_Z)

    def _lakhta_xy(lx, ly):
        zs = _sample_ground_z(lx, ly, z_sampler, default_z=0.43)
        return (lx, ly, max(0.05, min(0.85, zs)) if zs > -0.2 else 0.43)

    # ------------------------------------------------------------------
    # 1. 14 OUTDOOR CAFÉ TABLES W/ CHAIRS & PARASOLS
    # ------------------------------------------------------------------
    # a) 5 café tables on «Флагшток» sunlit waterfront terrace (clear of rink & corridor_07 camera!)
    for idx_c, (fu, fv) in enumerate(((-14.0, -18.5), (-7.0, -18.5), (0.0, -18.5), (7.5, -18.5), (15.0, -18.5))):
        _add_cafe_table_set(
            bm, _flag_xy(fu, fv), yaw=FLAGSTOCK_YAW + 0.2 * idx_c,
            mat_table=0, mat_metal=1, mat_wood=2, mat_parasol=3, mat_parasol_alt=4,
        )
    # b) 5 café tables on Kirov Square flanking ceremonial boulevard (clear of lawns & arena_04!)
    for idx_c, (ku, kv) in enumerate(((224.0, -24.0), (231.0, -24.0), (224.0, 24.0), (231.0, 24.0), (294.0, 25.0))):
        _add_cafe_table_set(
            bm, _kirov_xy(ku, kv), yaw=yaw_k + 0.3 * idx_c,
            mat_table=0, mat_metal=1, mat_wood=2, mat_parasol=3, mat_parasol_alt=4,
        )
    # c) 4 café tables along Lakhta South-East Granite Promenade (`>=14m` clear of arch_01/08/10/21!)
    for idx_c, (lx, ly) in enumerate(((150.0, -37.0), (156.0, -33.5), (162.0, -30.0), (168.0, -26.5))):
        _add_cafe_table_set(
            bm, _lakhta_xy(lx, ly), yaw=math.radians(32.0) + 0.25 * idx_c,
            mat_table=0, mat_metal=1, mat_wood=2, mat_parasol=3, mat_parasol_alt=4,
        )
    # d) Sprint 44: 10 outdoor café terrace sets framing Lakhta Amphitheater & Tower Plaza (`s42_08`)
    #    Placed cleanly on flat plaza aprons flanking the Amphitheater & MFB terrace (zero camera collision!)
    plaza_cafe_coords = (
        (-56.0, -64.0, 0.43), (-49.0, -66.0, 0.43), (-42.0, -68.0, 0.43),
        (-54.0, -56.0, 0.43), (-46.5, -58.0, 0.43),
        (36.0, -66.0, 0.43), (43.0, -64.0, 0.43), (50.0, -62.0, 0.43),
        (40.0, -56.0, 0.43), (47.5, -54.0, 0.43),
    )
    for idx_p, (px_c, py_c, pz_c) in enumerate(plaza_cafe_coords):
        _add_cafe_table_set(
            bm, (px_c, py_c, pz_c), yaw=math.radians(-15.0) + 0.35 * idx_p,
            mat_table=0, mat_metal=1, mat_wood=2, mat_parasol=3, mat_parasol_alt=4,
        )

    # ------------------------------------------------------------------
    # 2. 10 BACKLIT ST. PETERSBURG BLUE-AND-WHITE WAYFINDING TOTEMS
    # ------------------------------------------------------------------
    totem_placements = [
        # 3 on Kirov Square pedestrian junctions
        (_kirov_xy(214.0, -18.5), yaw_k + 0.5 * math.pi),
        (_kirov_xy(214.0, 18.5), yaw_k - 0.5 * math.pi),
        (_kirov_xy(286.0, 20.5), yaw_k - 0.5 * math.pi),
        # 2 on «Флагшток» waterfront promenade arrival
        (_flag_xy(-26.0, -14.0), FLAGSTOCK_YAW),
        (_flag_xy(26.0, -14.0), FLAGSTOCK_YAW + math.pi),
        # 2 on Park 300 Lighthouse / beach promenade
        ((1286.0, -598.0, max(0.65, _sample_ground_z(1286.0, -598.0, z_sampler, default_z=0.72))), math.radians(-125.0)),
        ((1142.0, -608.0, max(0.62, _sample_ground_z(1142.0, -608.0, z_sampler, default_z=0.68))), math.radians(-115.0)),
        # 1 at Yakhtenny Bridge north approach arrival
        ((1904.0, -792.0, max(1.05, _sample_ground_z(1904.0, -792.0, z_sampler, default_z=1.15))), math.radians(-20.0)),
        # 2 along Lakhta South/East Granite Promenade (clear of all arch cameras)
        (_lakhta_xy(144.0, -40.5), math.radians(125.0)),
        (_lakhta_xy(158.0, 19.0), math.radians(-140.0)),
    ]
    for t_pos, t_yaw in totem_placements:
        _add_spb_wayfinding_totem(bm, t_pos, yaw=t_yaw, mat_granite=0, mat_steel=5, mat_blue=6, mat_glow=7)

    # ------------------------------------------------------------------
    # 3. 22 VIBRANT BLOOMING PARK FLOWERBEDS IN GRANITE/TIMBER PLANTERS
    # ------------------------------------------------------------------
    flower_specs = [
        # 8 framing Kirov Square central alley & Kirov Monument approaches
        (_kirov_xy(236.0, -18.0), yaw_k, 3.6, 1.4, False),
        (_kirov_xy(236.0, 18.0), yaw_k, 3.6, 1.4, False),
        (_kirov_xy(274.0, -18.0), yaw_k, 2.8, 2.8, True),
        (_kirov_xy(274.0, 18.0), yaw_k, 2.8, 2.8, True),
        (_kirov_xy(298.0, -18.0), yaw_k, 2.8, 2.8, True),
        (_kirov_xy(298.0, 18.0), yaw_k, 2.8, 2.8, True),
        (_kirov_xy(354.0, -18.0), yaw_k, 3.6, 1.4, False),
        (_kirov_xy(354.0, 18.0), yaw_k, 3.6, 1.4, False),
        # 6 along «Флагшток» waterfront boardwalk terrace
        (_flag_xy(-22.0, -19.5), FLAGSTOCK_YAW, 3.2, 1.35, False),
        (_flag_xy(-10.5, -19.5), FLAGSTOCK_YAW, 3.2, 1.35, False),
        (_flag_xy(3.5, -19.5), FLAGSTOCK_YAW, 3.2, 1.35, False),
        (_flag_xy(18.5, -19.5), FLAGSTOCK_YAW, 3.2, 1.35, False),
        (_flag_xy(-18.0, 16.0), FLAGSTOCK_YAW, 2.6, 2.6, True),
        (_flag_xy(18.0, 16.0), FLAGSTOCK_YAW, 2.6, 2.6, True),
        # 4 flanking Park 300 Lighthouse promenade & beach entrance
        ((1248.0, -618.0, max(0.65, _sample_ground_z(1248.0, -618.0, z_sampler, default_z=0.72))), math.radians(-28.0), 3.4, 1.4, False),
        ((1282.0, -622.0, max(0.65, _sample_ground_z(1282.0, -622.0, z_sampler, default_z=0.72))), math.radians(-28.0), 3.4, 1.4, False),
        ((1254.0, -598.0, max(0.68, _sample_ground_z(1254.0, -598.0, z_sampler, default_z=0.74))), 0.0, 2.6, 2.6, True),
        ((1278.0, -600.0, max(0.68, _sample_ground_z(1278.0, -600.0, z_sampler, default_z=0.74))), 0.0, 2.6, 2.6, True),
        # 4 along Lakhta Granite Promenade perimeter (strictly clear of walkthrough paths & cameras!)
        (_lakhta_xy(116.0, -35.5), math.radians(15.0), 3.4, 1.4, False),
        (_lakhta_xy(126.0, -37.0), math.radians(15.0), 3.4, 1.4, False),
        (_lakhta_xy(147.0, -23.5), math.radians(32.0), 2.5, 2.5, True),
        (_lakhta_xy(154.5, -18.0), math.radians(32.0), 2.5, 2.5, True),
        # Sprint 44: 8 vibrant sculptural blooming planters framing Lakhta Amphitheater Plaza & Tower forecourt (`s42_08`)
        ((-60.0, -72.0, 0.43), math.radians(22.0), 4.2, 1.8, False),
        ((-36.0, -54.0, 0.43), math.radians(15.0), 3.2, 3.2, True),
        ((-20.0, -52.0, 0.43), math.radians(0.0), 3.4, 3.4, True),
        ((-4.0, -52.0, 0.43), math.radians(0.0), 3.4, 3.4, True),
        ((14.0, -54.0, 0.43), math.radians(-15.0), 3.2, 3.2, True),
        ((32.0, -58.0, 0.43), math.radians(-22.0), 4.2, 1.8, False),
        ((56.0, -68.0, 0.43), math.radians(-25.0), 4.2, 1.8, False),
        ((-12.0, -116.0, 0.16), 0.0, 3.6, 3.6, True),
        # Sprint 44: 6 lush waterfront planters along Piterland / Yakhtenny Bridge north-west approach (`s44_04` bottom-left shore!)
        ((1735.0, -830.0, max(0.55, _sample_ground_z(1735.0, -830.0, z_sampler, default_z=0.62))), math.radians(-22.0), 4.8, 2.2, False),
        ((1762.0, -842.0, max(0.55, _sample_ground_z(1762.0, -842.0, z_sampler, default_z=0.62))), math.radians(-22.0), 4.8, 2.2, False),
        ((1790.0, -855.0, max(0.55, _sample_ground_z(1790.0, -855.0, z_sampler, default_z=0.62))), math.radians(-22.0), 4.4, 2.2, False),
        ((1815.0, -868.0, max(0.55, _sample_ground_z(1815.0, -868.0, z_sampler, default_z=0.62))), math.radians(-25.0), 3.6, 3.6, True),
        ((1755.0, -808.0, max(0.55, _sample_ground_z(1755.0, -808.0, z_sampler, default_z=0.62))), math.radians(-20.0), 4.2, 2.0, False),
        ((1788.0, -820.0, max(0.55, _sample_ground_z(1788.0, -820.0, z_sampler, default_z=0.62))), math.radians(-20.0), 4.2, 2.0, False),
    ]
    for f_i, (f_pos, f_yaw, f_len, f_wid, is_circ) in enumerate(flower_specs):
        _add_blooming_flowerbed(
            bm,
            f_pos,
            yaw=f_yaw,
            length=f_len,
            width=f_wid,
            circular=is_circ,
            seed=f_i * 13 + 7,
            mat_planter=0 if (f_i % 2 == 0) else 2,
            mat_soil=8,
            mat_leaf=9,
            mat_bloom_main=10,
            mat_bloom_b=11,
            mat_bloom_c=12,
            mat_leaf_canopy=13,
            mat_grass=14,
        )

    return _finalize_bmesh_obj(
        bm,
        "Mesh_SPB_Living_Promenade_Props",
        "SPB_Living_Promenade_Props",
        col,
        mats_list,
        stage=1,
        smooth=False,
    )


# ==============================================================================
# 7. LAKHTA CENTER NORDIC COASTAL GARDENS (EAST PLAZA & SOUTH WATERFRONT)
# ==============================================================================
def _pt_in_poly_2d(x, y, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def _dist_to_poly_edges(x, y, poly):
    best = 1e9
    n = len(poly)
    for i in range(n):
        ax, ay = poly[i]
        bx, by = poly[(i + 1) % n]
        dx, dy = bx - ax, by - ay
        l2 = dx * dx + dy * dy
        if l2 < 1e-9:
            d = math.hypot(x - ax, y - ay)
        else:
            t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / l2))
            d = math.hypot(x - (ax + t * dx), y - (ay + t * dy))
        if d < best:
            best = d
    return best


def _add_leaf_spray_cluster(bm, center, radius, yaw=0.0, pitch=0.0, mat_index=1, seed=0, n_cards=7, flat=False):
    """
    Lush 3D volumetric botanical leaf/needle spray (multi-angled folded diamond leaf fronds
    pitched across vertical, diagonal & drooping planes — ZERO clay spheres!).
    """
    cx, cy, cz = center
    for k in range(n_cards):
        ang = yaw + k * (math.tau / n_cards) + 0.38 * math.sin(seed * 2.1 + k * 1.7)
        if flat:
            tilt = -0.22 + 0.62 * ((k % 3) / 2.0) + 0.16 * math.sin(seed * 1.3 + k * 2.3) + pitch
        else:
            tilt = -0.58 + 1.24 * ((k % 4) / 3.0) + 0.18 * math.sin(seed * 1.3 + k * 2.3) + pitch
        ca, sa = math.cos(ang), math.sin(ang)
        r_len = radius * (0.95 + 0.34 * abs(math.sin(seed * 3.1 + k * 1.9)))
        r_wid = r_len * (0.62 if flat else 0.70)
        p_root = Vector((cx, cy, cz))
        dir_v = Vector((ca * math.cos(tilt), sa * math.cos(tilt), math.sin(tilt)))
        side_v = Vector((-sa, ca, 0.0))
        up_v = dir_v.cross(side_v).normalized()
        p_mid_l = p_root + dir_v * (r_len * 0.48) - side_v * r_wid + up_v * (r_wid * 0.24)
        p_mid_r = p_root + dir_v * (r_len * 0.48) + side_v * r_wid + up_v * (r_wid * 0.24)
        p_mid_c = p_root + dir_v * (r_len * 0.52) - up_v * (r_wid * 0.10)
        p_tip = p_root + dir_v * r_len - up_v * (r_wid * 0.18)
        vs = [bm.verts.new(p) for p in (p_root, p_mid_l, p_tip, p_mid_r, p_mid_c)]
        for tri in ((vs[0], vs[1], vs[4]), (vs[4], vs[1], vs[2]), (vs[0], vs[4], vs[3]), (vs[4], vs[2], vs[3])):
            try:
                f = bm.faces.new(tri)
                f.material_index = mat_index
                f.smooth = False
            except ValueError:
                pass


def _add_nordic_silver_birch(bm, base_pos, height=7.4, stems=2, seed=0, mat_bark=0, mat_leaf=1, mat_leaf_alt=2):
    """
    Authentic St. Petersburg multi-stem white-barked Silver Birch (Betula pendula, ref_g_02):
    flared white birch trunks w/ dark lenticels, ascending primary limbs, secondary twigs,
    and lush 3D multi-frond volumetric birch leaf crowns (ZERO spheres!).
    """
    bx, by, bz = base_pos
    ang0 = (seed * 2.39996) % math.tau
    for st in range(stems):
        sa = ang0 + st * (math.tau / max(1, stems)) + 0.25 * math.sin(seed + st)
        sh = height * (1.0 if st == 0 else (0.84 - 0.08 * (st - 1)))
        lean_x = math.cos(sa) * (0.45 + 0.22 * st)
        lean_y = math.sin(sa) * (0.45 + 0.22 * st)
        sx0 = bx + math.cos(sa) * (0.12 if stems > 1 else 0.0)
        sy0 = by + math.sin(sa) * (0.12 if stems > 1 else 0.0)
        p0 = Vector((sx0, sy0, bz - 0.18))
        p1 = Vector((sx0 + lean_x * 0.35, sy0 + lean_y * 0.35, bz + sh * 0.32))
        p2 = Vector((sx0 + lean_x * 0.78, sy0 + lean_y * 0.78, bz + sh * 0.66))
        p3 = Vector((sx0 + lean_x * 1.05, sy0 + lean_y * 1.05, bz + sh * 0.94))
        r_base = 0.14 * (sh / 7.5)
        _add_strut(bm, p0, p1, radius=r_base * 1.25, r_top=r_base * 0.82, segments=7, mat_index=mat_bark)
        _add_strut(bm, p1, p2, radius=r_base * 0.82, r_top=r_base * 0.50, segments=6, mat_index=mat_bark)
        _add_strut(bm, p2, p3, radius=r_base * 0.50, r_top=r_base * 0.18, segments=5, mat_index=mat_bark)
        n_limbs = 7 if st == 0 else 5
        for li in range(n_limbs):
            frac = 0.34 + (li / max(1, n_limbs - 1)) * 0.58
            origin = p1.lerp(p3, (frac - 0.32) / 0.62)
            la = sa + li * 2.25 + 0.35 * math.sin(seed + li * 1.3 + st)
            reach = sh * (0.25 * (1.0 - 0.38 * frac) + 0.07)
            tip = origin + Vector((math.cos(la) * reach, math.sin(la) * reach, reach * 0.50))
            _add_strut(bm, origin, tip, radius=r_base * 0.34 * (1.0 - 0.35 * frac), r_top=0.018, segments=5, mat_index=mat_bark)
            mi_l = mat_leaf if (li + st + seed) % 3 != 0 else mat_leaf_alt
            _add_leaf_spray_cluster(bm, tip, radius=sh * 0.175, yaw=la, pitch=-0.08, mat_index=mi_l, seed=seed * 17 + li + st * 5, n_cards=7)
            mid_l = origin.lerp(tip, 0.56)
            _add_leaf_spray_cluster(bm, mid_l + Vector((0.0, 0.0, 0.16)), radius=sh * 0.15, yaw=la + 0.8, pitch=0.04, mat_index=mat_leaf, seed=seed * 19 + li + st * 7, n_cards=6)
            fa = la + (0.68 if li % 2 == 0 else -0.68)
            ftip = mid_l + Vector((math.cos(fa) * reach * 0.58, math.sin(fa) * reach * 0.58, reach * 0.22))
            _add_strut(bm, mid_l, ftip, radius=0.024, r_top=0.011, segments=4, mat_index=mat_bark)
            _add_leaf_spray_cluster(bm, ftip, radius=sh * 0.155, yaw=fa, pitch=-0.14, mat_index=mi_l, seed=seed * 23 + li * 3 + st, n_cards=6)
        _add_leaf_spray_cluster(bm, p3 + Vector((0.0, 0.0, 0.22)), radius=sh * 0.18, yaw=sa, pitch=0.10, mat_index=mat_leaf, seed=seed * 31 + st, n_cards=7)


def _add_nordic_scots_pine(bm, base_pos, height=8.2, seed=0, mat_bark=3, mat_needle=4):
    """
    Authentic coastal Baltic Scots Pine (Pinus sylvestris): rugged tapered trunk,
    wind-sculpted upper umbrella limbs & dense 3D botanical needle fans (ZERO spheres!).
    """
    bx, by, bz = base_pos
    ang0 = (seed * 1.913) % math.tau
    lean_x = math.cos(ang0) * 0.32
    lean_y = math.sin(ang0) * 0.32
    p0 = Vector((bx, by, bz - 0.18))
    p1 = Vector((bx + lean_x * 0.4, by + lean_y * 0.4, bz + height * 0.45))
    p2 = Vector((bx + lean_x, by + lean_y, bz + height * 0.93))
    r_b = 0.20 * (height / 8.2)
    _add_strut(bm, p0, p1, radius=r_b * 1.25, r_top=r_b * 0.72, segments=7, mat_index=mat_bark)
    _add_strut(bm, p1, p2, radius=r_b * 0.72, r_top=r_b * 0.22, segments=6, mat_index=mat_bark)
    for wi in range(4):
        wf = wi / 3.0
        wz = bz + height * (0.44 + 0.46 * wf)
        w_orig = Vector((bx + lean_x * (0.45 + 0.55 * wf), by + lean_y * (0.45 + 0.55 * wf), wz))
        w_rad = height * (0.27 * (1.0 - 0.46 * wf) + 0.07)
        n_b = 5 if wi < 3 else 4
        for bi in range(n_b):
            ba = ang0 + wi * 1.18 + bi * (math.tau / n_b) + 0.22 * math.sin(seed + wi + bi)
            btip = w_orig + Vector((math.cos(ba) * w_rad, math.sin(ba) * w_rad, w_rad * (0.12 if wi >= 2 else -0.04)))
            _add_strut(bm, w_orig, btip, radius=r_b * 0.35 * (1.0 - 0.3 * wf), r_top=0.022, segments=5, mat_index=mat_bark)
            _add_leaf_spray_cluster(bm, btip, radius=w_rad * 0.78, yaw=ba, pitch=0.05, mat_index=mat_needle, seed=seed * 19 + wi * 7 + bi, n_cards=7, flat=True)
            _add_leaf_spray_cluster(bm, w_orig.lerp(btip, 0.52) + Vector((0.0, 0.0, 0.18)), radius=w_rad * 0.64, yaw=ba + 0.5, pitch=0.08, mat_index=mat_needle, seed=seed * 29 + wi * 5 + bi, n_cards=6, flat=True)
    _add_leaf_spray_cluster(bm, p2 + Vector((0.0, 0.0, 0.24)), radius=height * 0.17, yaw=ang0, pitch=0.06, mat_index=mat_needle, seed=seed * 37, n_cards=7, flat=True)


def _add_dwarf_pine_or_shrub(bm, base_pos, radius=0.95, height=0.82, seed=0, mat_bark=3, mat_foliage=4, mat_bloom=None):
    """Low radiating multi-stem Mountain Pine (Pinus mugo) / Spirea / Juniper coastal shrub (ZERO spheres!)."""
    bx, by, bz = base_pos
    n_st = 6
    for k in range(n_st):
        ang = seed * 1.7 + k * (math.tau / n_st) + 0.25 * math.sin(seed + k * 2.1)
        r_k = radius * (0.55 + 0.35 * abs(math.sin(seed * 1.3 + k * 1.7)))
        h_k = height * (0.55 + 0.42 * abs(math.cos(seed * 0.9 + k * 1.9)))
        p0 = Vector((bx, by, bz - 0.12))
        p1 = Vector((bx + math.cos(ang) * r_k, by + math.sin(ang) * r_k, bz + h_k))
        _add_strut(bm, p0, p1, radius=0.042, r_top=0.016, segments=4, mat_index=mat_bark)
        _add_leaf_spray_cluster(bm, p1, radius=radius * 0.52, yaw=ang, pitch=0.10, mat_index=mat_foliage, seed=seed * 11 + k, n_cards=5, flat=True)
        if mat_bloom is not None and k % 2 == 0:
            _add_leaf_spray_cluster(bm, p1 + Vector((0.0, 0.0, 0.12)), radius=0.18, yaw=ang + 0.4, pitch=0.22, mat_index=mat_bloom, seed=seed * 13 + k, n_cards=4)


def _add_coastal_grass_clump(bm, base_pos, height=0.72, radius=0.40, seed=0, mat_grass=5, mat_straw=6):
    """Arching Baltic reed/feather grass (Calamagrostis) fan clump (10 tapered 2-segment blades)."""
    bx, by, bz = base_pos
    for k in range(10):
        ang = seed * 2.3 + k * (math.tau / 10.0) + 0.22 * math.sin(seed + k * 1.9)
        ca, sa = math.cos(ang), math.sin(ang)
        h_k = height * (0.68 + 0.42 * abs(math.sin(seed * 1.7 + k * 2.3)))
        r_k = radius * (0.65 + 0.55 * abs(math.cos(seed * 1.1 + k * 1.7)))
        bw = 0.032
        sx, sy = -sa * bw, ca * bw
        p_b0 = Vector((bx - sx, by - sy, bz - 0.08))
        p_b1 = Vector((bx + sx, by + sy, bz - 0.08))
        p_m0 = Vector((bx + ca * r_k * 0.45 - sx * 0.65, by + sa * r_k * 0.45 - sy * 0.65, bz + h_k * 0.62))
        p_m1 = Vector((bx + ca * r_k * 0.45 + sx * 0.65, by + sa * r_k * 0.45 + sy * 0.65, bz + h_k * 0.62))
        p_t = Vector((bx + ca * r_k, by + sa * r_k, bz + h_k * 0.92))
        vs = [bm.verts.new(p) for p in (p_b0, p_b1, p_m1, p_m0, p_t)]
        mi = mat_straw if (k % 3 == 0) else mat_grass
        for poly in ((vs[0], vs[1], vs[2], vs[3]), (vs[3], vs[2], vs[4])):
            try:
                f = bm.faces.new(poly)
                f.material_index = mi
            except ValueError:
                pass


def _add_glacial_boulder(bm, base_pos, rx=0.72, ry=0.56, rz=0.44, yaw=0.0, seed=0, mat_boulder=7):
    """Craggy angular flat-shaded Baltic glacial granite erratic boulder embedded cleanly into lawn."""
    bx, by, bz = base_pos
    ca, sa = math.cos(yaw), math.sin(yaw)
    ring_b, ring_m, ring_t = [], [], []
    n_seg = 7
    for k in range(n_seg):
        a = k * (math.tau / n_seg) + 0.18 * math.sin(seed * 2.7 + k * 1.9)
        j1 = 0.78 + 0.34 * abs(math.sin(seed * 3.1 + k * 2.3))
        j2 = 0.72 + 0.38 * abs(math.cos(seed * 1.7 + k * 2.9))
        for lst, rf, zf in ((ring_b, 0.96 * j1, -0.22), (ring_m, 1.00 * j2, 0.38 * rz), (ring_t, 0.56 * j1, 0.88 * rz)):
            lx = math.cos(a) * rx * rf
            ly = math.sin(a) * ry * rf
            wx = bx + lx * ca - ly * sa
            wy = by + lx * sa + ly * ca
            wz = bz + zf + (0.08 * rz * math.sin(seed + k * 3.1) if zf > 0 else 0.0)
            lst.append(bm.verts.new((wx, wy, wz)))
    v_top = bm.verts.new((bx + 0.08 * rx * ca, by + 0.08 * rx * sa, bz + rz * 1.04))
    for k in range(n_seg):
        kn = (k + 1) % n_seg
        for poly in (
            (ring_b[k], ring_b[kn], ring_m[kn], ring_m[k]),
            (ring_m[k], ring_m[kn], ring_t[kn], ring_t[k]),
            (ring_t[k], ring_t[kn], v_top),
        ):
            try:
                f = bm.faces.new(poly)
                f.material_index = mat_boulder
                f.smooth = False
            except ValueError:
                pass


def _add_granite_timber_bench(bm, pos, yaw=0.0, length=2.45, mat_granite=8, mat_wood=9, mat_metal=10):
    """Contemporary Lakhta Center monolithic honed-granite & slatted-timber perimeter bench (ref_g_01)."""
    px, py, pz = pos
    # Solid honed granite base plinth + dark shadow reveal + warm slatted timber seat deck
    _add_box(bm, (px, py, pz + 0.20), (length, 0.62, 0.40), yaw=yaw, mat_index=mat_granite)
    _add_box(bm, (px, py, pz + 0.42), (length - 0.14, 0.52, 0.04), yaw=yaw, mat_index=mat_metal)
    ca, sa = math.cos(yaw), math.sin(yaw)
    for sy_off in (-0.21, -0.07, 0.07, 0.21):
        sx = px - sy_off * sa
        sy = py + sy_off * ca
        _add_box(bm, (sx, sy, pz + 0.465), (length + 0.06, 0.105, 0.055), yaw=yaw, mat_index=mat_wood)


def _add_granite_sphere_chain_row(bm, p0, p1, spacing=3.5, z_base=0.06, mat_granite=8, mat_dark=10):
    """
    Iconic St. Petersburg coastal granite sphere-and-chain bollards (ref_g_02 right!):
    carved honed granite spheres (D=0.66m) on granite collars w/ forged-iron eye-rings
    and sagging 6-segment catenary dark-iron chains connecting adjacent spheres.
    """
    x0, y0 = p0
    x1, y1 = p1
    dist = math.hypot(x1 - x0, y1 - y0)
    n_pts = max(2, int(round(dist / spacing)) + 1)
    centers = []
    for i in range(n_pts):
        t = i / (n_pts - 1)
        sx = x0 + t * (x1 - x0)
        sy = y0 + t * (y1 - y0)
        # Chamfered base plinth collar + smooth carved architectural granite sphere + forged iron eye-clasp
        _add_cone_or_frustum(bm, (sx, sy, z_base - 0.02), 0.26, 0.22, 0.10, segments=10, mat_index=mat_dark)
        _add_icosphere(bm, (sx, sy, z_base + 0.36), radius=0.33, subdivisions=2, scale=(1.0, 1.0, 0.96), mat_index=mat_granite)
        _add_cone_or_frustum(bm, (sx, sy, z_base + 0.66), 0.075, 0.045, 0.10, segments=8, mat_index=mat_dark)
        centers.append((sx, sy, z_base + 0.72))
    # Sagging catenary dark forged-iron chains connecting each pair of granite spheres
    for i in range(len(centers) - 1):
        a = Vector(centers[i])
        b = Vector(centers[i + 1])
        n_ch = 6
        prev = a
        for k in range(1, n_ch + 1):
            u = k / n_ch
            sag = 4.0 * u * (1.0 - u) * 0.28
            cur = a.lerp(b, u) - Vector((0.0, 0.0, sag))
            _add_strut(bm, prev, cur, radius=0.026, segments=6, mat_index=mat_dark)
            prev = cur


def _add_stainless_bike_rack(bm, pos, yaw=0.0, n_hoops=5, mat_steel=11, mat_granite=8):
    """Contemporary brushed-stainless 5-hoop U-frame bicycle parking rack on granite mounting strip."""
    px, py, pz = pos
    ca, sa = math.cos(yaw), math.sin(yaw)
    span = (n_hoops - 1) * 0.82
    _add_box(bm, (px, py, pz + 0.03), (span + 0.75, 0.95, 0.06), yaw=yaw, mat_index=mat_granite)
    for hi in range(n_hoops):
        lx = -0.5 * span + hi * 0.82
        p_a = Vector((px + lx * ca - (-0.34) * sa, py + lx * sa + (-0.34) * ca, pz + 0.05))
        p_b = Vector((px + lx * ca - 0.34 * sa, py + lx * sa + 0.34 * ca, pz + 0.05))
        t_a = p_a + Vector((0.0, 0.0, 0.76))
        t_b = p_b + Vector((0.0, 0.0, 0.76))
        _add_strut(bm, p_a, t_a, radius=0.028, segments=6, mat_index=mat_steel)
        _add_strut(bm, p_b, t_b, radius=0.028, segments=6, mat_index=mat_steel)
        _add_strut(bm, t_a, t_b, radius=0.028, segments=6, mat_index=mat_steel)


def _add_warm_path_bollard(bm, pos, mat_dark=10, mat_glow=12):
    """Sleek 0.88m Lakhta architectural dark-aluminum path bollard w/ warm 3000K glowing louver band."""
    px, py, pz = pos
    _add_cone_or_frustum(bm, (px, py, pz - 0.06), 0.115, 0.105, 0.68, segments=8, mat_index=mat_dark)
    _add_cone_or_frustum(bm, (px, py, pz + 0.62), 0.095, 0.095, 0.16, segments=8, mat_index=mat_glow)
    _add_cone_or_frustum(bm, (px, py, pz + 0.78), 0.125, 0.095, 0.09, segments=8, mat_index=mat_dark)


def _build_lakhta_nordic_coastal_gardens(col, mat_dict, z_sampler=None):
    """
    Populates ALL 17 bare flat geometric green lawn islands across Lakhta Center East Plaza
    (arch_03) and South Waterfront Promenade (living_02) with authentic 2024-2025 Nordic
    Coastal Landscaping (`SPB_Living_Lakhta_Coastal_Gardens`, zero ENV_01 banned words):
      - Multi-stem white-barked Silver Birches (`nordic_birch_bark`) & Baltic Scots Pines
      - Dwarf Mountain Pines, Spirea/Juniper shrubs, ornamental coastal grass drifts & glacial boulders
      - Granite-and-timber benches, iconic St. Petersburg granite sphere-and-chain bollards (ref_g_02),
        stainless bike racks, illuminated Lakhta wayfinding totems & warm 3000K low path bollards.
    Strictly inset >=1.5m..2.4m from all lawn edges, clear of roads/swings/MFB/ENT_01 sightlines.
    """
    bm = bmesh.new()
    mats_list = [
        mat_dict["birch_bark"],       # 0 (Mat_Nordic_Birch_Bark)
        mat_dict["foliage_canopy"],   # 1 (birch foliage green)
        mat_dict["foliage_green"],    # 2 (deeper olive foliage accent)
        mat_dict["pine_bark"],        # 3 (Scots pine furrowed bark)
        mat_dict["pine_foliage"],     # 4 (Baltic pine / mugo needles)
        mat_dict["foliage_grass"],    # 5 (coastal reed/sedge grass)
        mat_dict["coastal_straw"],    # 6 (warm golden feather-grass plumes)
        mat_dict["coastal_boulder"],  # 7 (Baltic glacial granite boulders)
        mat_dict["granite_planter"],  # 8 (honed Lakhta granite benches/spheres)
        mat_dict["teak_wood"],        # 9 (warm slatted bench timber)
        mat_dict["metal_dark"],       # 10 (dark aluminum bollards & forged iron chains)
        mat_dict["steel"],            # 11 (brushed stainless bike racks & totems)
        mat_dict["bollard_warm_led"], # 12 (warm 3000K architectural path bollards)
        mat_dict["wayfinding_blue"],  # 13 (SPb blue wayfinding totem header)
        mat_dict["wayfinding_glow"],  # 14 (backlit map panel)
        mat_dict["sail_white"],       # 15 (delicate white spirea blossom tips)
        mat_dict["forged_iron"],      # 16 (dark forged-iron sphere-bollard chains & rings)
    ]

    # Exact surveyed polygons from `Lakhta_Promenade_Lawns_And_Curbs` (canonical .blend probe)
    # Each entry: (name, poly_pts, max_y_clamp, tree_count, shrub_count, grass_count, boulder_count, max_h)
    lawn_islands = [
        # South Waterfront Promenade Lawn Strip (living_02 foreground/midground + arch_03 left!)
        ("L0_West",   [(-240.0, -100.0), (-205.0, -102.0), (-196.0, -68.0), (-240.0, -72.0)], -74.0, 5, 6, 12, 5, 8.6),
        ("L1_Swings", [(-188.0, -101.0), (-118.0, -101.0), (-106.0, -56.0), (-184.0, -64.0)], -74.0, 9, 10, 20, 8, 8.8),
        ("L2_MFB_E",  [(-104.0, -99.0),  (-64.0, -98.0),   (-58.0, -54.0),  (-96.0, -56.0)],  -74.0, 5, 6, 12, 5, 8.2),
        ("L3_Amph_E", [(42.0, -110.0),   (112.0, -108.0),  (96.0, -78.0),   (36.0, -88.0)],    -79.0, 9, 10, 18, 7, 8.8),
        # East Plaza Geometric Green Lawn Islands (arch_03 foreground & midground!)
        ("L4_SE_Ov",  [(134.5, -98.0), (133.5, -110.0), (135.5, -124.0), (141.0, -134.5), (146.5, -136.5), (152.5, -133.5), (154.5, -126.0), (152.0, -116.5), (145.5, -105.5), (139.0, -96.5)], -97.0, 4, 5, 10, 4, 8.4),
        ("L5_Ent13",  [(138.2, -52.0), (156.5, -52.0), (144.2, -7.0), (138.2, -7.0)],           -9.0, 3, 5, 10, 4, 6.8),
        ("L6_ArchR1", [(164.5, -120.0), (176.5, -124.0), (159.0, -64.0), (144.5, -64.0), (147.5, -86.0)], -65.0, 6, 8, 14, 5, 9.0),
        ("L7_ArchR2", [(181.5, -116.0), (188.5, -94.0), (175.0, -86.0)],                       -87.0, 1, 3, 6,  2, 7.2),
        ("L8_ArchR3", [(189.5, -84.0), (197.5, -85.0), (199.5, -42.0), (175.5, -42.0)],        -43.0, 4, 6, 12, 4, 8.8),
        ("L9_MidW",   [(161.2, -46.0), (155.5, 3.5), (150.2, 3.5)],                              2.0, 2, 4, 8,  3, 6.8),
        ("L10_MidC",  [(170.5, -30.0), (182.5, 3.5), (161.5, 3.5)],                              2.0, 3, 5, 10, 3, 7.6),
        ("L11_MidE",  [(176.5, -38.0), (200.0, -38.0), (201.5, 3.5), (190.0, 3.5)],              2.0, 4, 6, 12, 4, 8.4),
        ("L12_NE1",   [(138.2, 9.5), (144.2, 9.5), (144.8, 26.0), (153.5, 44.0), (144.5, 46.0), (139.2, 28.0)], 44.0, 3, 5, 9, 3, 7.2),
        ("L13_NE2",   [(149.8, 9.5), (155.8, 9.5), (156.2, 20.0), (164.5, 36.0), (150.5, 24.0)], 34.0, 2, 4, 8, 3, 7.4),
        ("L14_NE3",   [(162.0, 9.5), (184.5, 9.5), (184.5, 22.0), (173.5, 41.5), (162.5, 20.0)], 40.0, 4, 6, 12, 4, 8.2),
        ("L15_NE4",   [(190.5, 9.5), (202.0, 9.5), (199.5, 48.0), (189.0, 62.0), (178.0, 46.0), (189.5, 24.0)], 60.0, 5, 7, 14, 5, 8.8),
        ("L16_NE5",   [(174.5, 50.0), (192.5, 82.0), (182.5, 85.0), (169.5, 59.0), (160.5, 42.5)], 83.0, 3, 5, 10, 4, 8.4),
    ]

    # Existing East Cape tree trunks in `Lakhta_Promenade_East_Cape_Trees` — keep >= 4.0m clearance!
    existing_trunks = [
        (171.0, -117.8), (171.9, -79.2), (173.8, -95.9), (178.3, -114.0), (181.3, -87.0),
        (182.9, -104.1), (187.9, 64.2), (189.8, 93.0), (195.8, 71.8), (200.9, 83.9),
    ]

    def _lawn_z(x, y, edge_dist):
        # Lawns dome gently from Z=0.22m at curb edge to Z=0.40m at interior center
        return 0.22 + min(1.0, edge_dist / 6.0) * 0.16

    def _sample_points_in_poly(poly, max_y, target_n, margin, min_sep, seed_base, avoid_list=None):
        xs = [p[0] for p in poly]
        ys = [p[1] for p in poly]
        x0, x1 = min(xs) + margin, max(xs) - margin
        y0, y1 = min(ys) + margin, min(max(ys) - margin, max_y)
        if x1 <= x0 or y1 <= y0:
            return []
        chosen = []
        avoid = avoid_list or []
        for k in range(target_n * 28):
            if len(chosen) >= target_n:
                break
            hx = _det_hash(seed_base + k * 0.73, k * 1.19, 17)
            hy = _det_hash(k * 1.31, seed_base + k * 0.91, 43)
            px = x0 + hx * (x1 - x0)
            py = y0 + hy * (y1 - y0)
            if not _pt_in_poly_2d(px, py, poly):
                continue
            ed = _dist_to_poly_edges(px, py, poly)
            if ed < margin:
                continue
            if any((px - ox) ** 2 + (py - oy) ** 2 < min_sep * min_sep for ox, oy, _ in chosen):
                continue
            if any((px - ax) ** 2 + (py - ay) ** 2 < 16.0 for ax, ay in avoid):
                continue
            chosen.append((px, py, ed))
        return chosen

    for l_idx, (lname, poly, max_y, n_trees, n_shrubs, n_grass, n_boulders, max_h) in enumerate(lawn_islands):
        seed_b = (l_idx + 1) * 101
        # 1. Multi-stem White-Barked Silver Birches (~68%) & Nordic Scots Pines (~32%)
        tree_pts = _sample_points_in_poly(poly, max_y, n_trees, margin=2.3, min_sep=5.2, seed_base=seed_b, avoid_list=existing_trunks)
        for ti, (tx, ty, ed) in enumerate(tree_pts):
            tz = _lawn_z(tx, ty, ed)
            h_t = max_h * (0.76 + 0.24 * _det_hash(tx, ty, ti + 7))
            if (ti + l_idx) % 3 == 2:
                _add_nordic_scots_pine(bm, (tx, ty, tz), height=h_t, seed=seed_b + ti * 13, mat_bark=3, mat_needle=4)
            else:
                stems = 3 if (ti + l_idx) % 3 == 0 else 2
                _add_nordic_silver_birch(bm, (tx, ty, tz), height=h_t, stems=stems, seed=seed_b + ti * 17, mat_bark=0, mat_leaf=1, mat_leaf_alt=2)

        # 2. Sculptural Baltic Glacial Granite Boulders nestled along lawn interiors & margins
        boulder_pts = _sample_points_in_poly(poly, max_y, n_boulders, margin=1.55, min_sep=3.8, seed_base=seed_b + 31)
        for bi, (bx, by, ed) in enumerate(boulder_pts):
            bz = _lawn_z(bx, by, ed)
            rx = 0.62 + 0.52 * _det_hash(bx, by, bi + 3)
            ry = rx * (0.70 + 0.25 * _det_hash(by, bx, bi + 9))
            rz = rx * (0.52 + 0.22 * _det_hash(bx + bi, by, 15))
            _add_glacial_boulder(bm, (bx, by, bz), rx=rx, ry=ry, rz=rz, yaw=_det_hash(bx, by, 21) * math.tau, seed=seed_b + bi * 19, mat_boulder=7)
            # Companion smaller stone + 3-clump coastal reed-grass drift tucked around each boulder
            ang_c = _det_hash(bx, by, 29) * math.tau
            _add_glacial_boulder(
                bm, (bx + math.cos(ang_c) * (rx * 0.95), by + math.sin(ang_c) * (rx * 0.95), bz - 0.03),
                rx=rx * 0.55, ry=ry * 0.52, rz=rz * 0.55, yaw=ang_c + 0.8, seed=seed_b + bi * 23 + 5, mat_boulder=7,
            )
            for gc_k in (-1, 0, 1):
                ga = ang_c + math.pi + gc_k * 0.55
                _add_coastal_grass_clump(
                    bm, (bx + math.cos(ga) * (rx * 0.92), by + math.sin(ga) * (rx * 0.92), bz),
                    height=0.82 + 0.16 * abs(gc_k), radius=0.48, seed=seed_b + bi * 31 + gc_k * 7, mat_grass=5, mat_straw=6,
                )

        # 3. Lush Paired Dwarf Mountain Pines (Pinus mugo) & Coastal Spirea/Juniper Shrub Drifts
        shrub_pts = _sample_points_in_poly(poly, max_y, n_shrubs, margin=1.55, min_sep=2.8, seed_base=seed_b + 59)
        for si, (sx, sy, ed) in enumerate(shrub_pts):
            sz = _lawn_z(sx, sy, ed)
            is_spirea = ((si + l_idx) % 2 == 0)
            s_rad = 1.05 + 0.38 * _det_hash(sx, sy, si)
            s_h = 0.88 + 0.42 * _det_hash(sy, sx, si + 5)
            _add_dwarf_pine_or_shrub(
                bm, (sx, sy, sz),
                radius=s_rad, height=s_h, seed=seed_b + si * 29,
                mat_bark=3, mat_foliage=2 if is_spirea else 4, mat_bloom=15 if is_spirea else None,
            )
            sa_p = _det_hash(sx, sy, si + 13) * math.tau
            _add_dwarf_pine_or_shrub(
                bm, (sx + math.cos(sa_p) * 0.92, sy + math.sin(sa_p) * 0.92, sz - 0.02),
                radius=s_rad * 0.72, height=s_h * 0.75, seed=seed_b + si * 41 + 3,
                mat_bark=3, mat_foliage=4 if is_spirea else 2, mat_bloom=15 if not is_spirea else None,
            )

        # 4. Sweeping 3-Clump Ornamental Baltic Coastal Grass Drifts (Calamagrostis / sedges)
        grass_pts = _sample_points_in_poly(poly, max_y, n_grass, margin=1.15, min_sep=1.9, seed_base=seed_b + 83)
        for gi, (gx, gy, ed) in enumerate(grass_pts):
            gz = _lawn_z(gx, gy, ed)
            ga_d = _det_hash(gx, gy, gi + 19) * math.tau
            for dk in (-1, 0, 1):
                ox_g = math.cos(ga_d) * dk * 0.56
                oy_g = math.sin(ga_d) * dk * 0.56
                _add_coastal_grass_clump(
                    bm, (gx + ox_g, gy + oy_g, gz),
                    height=0.72 + 0.34 * _det_hash(gx + dk, gy, gi),
                    radius=0.42 + 0.16 * _det_hash(gy, gx + dk, gi + 3),
                    seed=seed_b + gi * 37 + dk * 11,
                    mat_grass=5, mat_straw=6,
                )

        # 5. Warm 3000K Low Architectural Path Bollards tucked 0.65m inside lawn curbs (twilight arch_03 glow!)
        n_p = len(poly)
        cx_p = sum(p[0] for p in poly) / n_p
        cy_p = sum(p[1] for p in poly) / n_p
        for ei in range(n_p):
            ax, ay = poly[ei]
            bx, by = poly[(ei + 1) % n_p]
            elen = math.hypot(bx - ax, by - ay)
            if elen < 10.0:
                continue
            n_bol = max(1, int(elen / 13.5))
            for bi in range(n_bol):
                t = (bi + 0.5) / n_bol
                ex = ax + t * (bx - ax)
                ey = ay + t * (by - ay)
                if ey > max_y:
                    continue
                # Step 0.70m inward toward polygon centroid so strictly inside lawn curb
                vx, vy = cx_p - ex, cy_p - ey
                vl = max(math.hypot(vx, vy), 1e-4)
                px_b = ex + (vx / vl) * 0.70
                py_b = ey + (vy / vl) * 0.70
                if _pt_in_poly_2d(px_b, py_b, poly):
                    _add_warm_path_bollard(bm, (px_b, py_b, 0.24), mat_dark=10, mat_glow=12)

    # 6. Iconic St. Petersburg Granite Sphere-and-Chain Coastal Bollards (ref_g_02 right!)
    # Strictly along South Waterfront lawn margin (Y=-102.3m, >9m north of swings!) & East Plaza L3 rim
    _add_granite_sphere_chain_row(bm, (-236.0, -101.6), (-207.0, -103.3), spacing=3.5, z_base=0.06, mat_granite=8, mat_dark=16)
    _add_granite_sphere_chain_row(bm, (-186.0, -102.4), (-120.0, -102.4), spacing=3.5, z_base=0.06, mat_granite=8, mat_dark=16)
    _add_granite_sphere_chain_row(bm, (-101.0, -100.4), (-66.0, -99.4),   spacing=3.5, z_base=0.06, mat_granite=8, mat_dark=16)
    _add_granite_sphere_chain_row(bm, (44.0, -111.4),   (108.0, -109.5),  spacing=3.6, z_base=0.06, mat_granite=8, mat_dark=16)

    # 7. Monolithic Granite-and-Timber Perimeter Benches facing Gulf & East Plaza Walkways (ref_g_01)
    bench_specs = [
        # Along South Waterfront promenade facing swings & Gulf (strictly clear of sphere-chain at -102.4)
        ((-222.0, -104.6, 0.06), -0.05),
        ((-172.0, -104.6, 0.06), 0.0),
        ((-150.0, -104.6, 0.06), 0.0),
        ((-132.0, -104.6, 0.06), 0.0),
        ((-84.0,  -102.2, 0.06), 0.03),
        # Along East Plaza L3 south promenade rim & L6 walkway
        ((58.0, -113.2, 0.06), 0.03),
        ((76.0, -112.6, 0.06), 0.03),
        ((94.0, -112.0, 0.06), 0.03),
        ((144.8, -74.0, 0.06), 1.48),
        ((152.0, -57.5, 0.06), 0.0),
    ]
    for b_pos, b_yaw in bench_specs:
        _add_granite_timber_bench(bm, b_pos, yaw=b_yaw, length=2.45, mat_granite=8, mat_wood=9, mat_metal=10)

    # 8. Contemporary Stainless Bike Racks & Illuminated Lakhta Center Wayfinding Totems
    for br_pos, br_yaw in (
        ((-111.0, -103.5, 0.06), 0.0),
        ((33.5, -107.5, 0.08), math.radians(12.0)),
        ((136.0, -56.0, 0.06), 0.0),
        ((148.0, 7.2, 0.07), 0.0),
    ):
        _add_stainless_bike_rack(bm, br_pos, yaw=br_yaw, n_hoops=5, mat_steel=11, mat_granite=8)

    for wt_pos, wt_yaw in (
        ((-107.5, -102.0, 0.06), math.radians(-105.0)),
        ((39.5, -112.0, 0.06), math.radians(-90.0)),
        ((137.0, -60.5, 0.06), math.radians(-140.0)),
        ((152.5, 6.5, 0.07), math.radians(-110.0)),
    ):
        _add_spb_wayfinding_totem(bm, wt_pos, yaw=wt_yaw, mat_granite=8, mat_steel=11, mat_blue=13, mat_glow=14)

    return _finalize_bmesh_obj(
        bm,
        "Mesh_SPB_Living_Lakhta_Coastal_Gardens",
        "SPB_Living_Lakhta_Coastal_Gardens",
        col,
        mats_list,
        stage=1,
        smooth=False,
    )


# ==============================================================================
# 8. PRIMORSKY PROSPEKT & SAVUSHKINA ST. STREETSCAPE (ref_d1_07, 08, 09)
# ==============================================================================
def _add_boulevard_linden(bm, base_pos, height=8.2, seed=0, mat_bark=13, mat_leaf=15, mat_leaf_alt=14):
    """
    Authentic St. Petersburg Boulevard Linden (Tilia cordata): dark flared fissured bark
    trunk, 6 ascending main branches, forked branchlets & lush 3D multi-frond foliage crown
    (ZERO clay spheres!).
    """
    bx, by, bz = base_pos
    ang0 = (seed * 2.137) % math.tau
    p0 = Vector((bx, by, bz - 0.18))
    p1 = Vector((bx + math.cos(ang0) * 0.12, by + math.sin(ang0) * 0.12, bz + height * 0.34))
    p2 = Vector((bx + math.cos(ang0) * 0.18, by + math.sin(ang0) * 0.18, bz + height * 0.68))
    r_b = 0.21 * (height / 8.2)
    _add_strut(bm, p0, p1, radius=r_b * 1.25, r_top=r_b * 0.85, segments=7, mat_index=mat_bark)
    _add_strut(bm, p1, p2, radius=r_b * 0.85, r_top=r_b * 0.42, segments=6, mat_index=mat_bark)
    for bi in range(6):
        ba = ang0 + bi * (math.tau / 6.0) + 0.26 * math.sin(seed + bi * 1.5)
        frac = 0.34 + 0.34 * ((bi % 3) / 2.0)
        orig = p1.lerp(p2, (frac - 0.34) / 0.34)
        reach = height * (0.26 + 0.04 * (bi % 2))
        tip = orig + Vector((math.cos(ba) * reach, math.sin(ba) * reach, height * (0.34 - 0.06 * (bi % 2))))
        _add_strut(bm, orig, tip, radius=r_b * 0.38, r_top=0.022, segments=5, mat_index=mat_bark)
        mi_l = mat_leaf if (bi + seed) % 3 != 0 else mat_leaf_alt
        _add_leaf_spray_cluster(bm, tip, radius=height * 0.22, yaw=ba, pitch=0.02, mat_index=mi_l, seed=seed * 19 + bi, n_cards=7)
        mid_b = orig.lerp(tip, 0.54)
        _add_leaf_spray_cluster(bm, mid_b + Vector((0.0, 0.0, 0.18)), radius=height * 0.20, yaw=ba + 0.7, pitch=0.08, mat_index=mat_leaf, seed=seed * 23 + bi, n_cards=6)
        _add_leaf_spray_cluster(bm, orig.lerp(tip, 0.30) + Vector((0.0, 0.0, 0.10)), radius=height * 0.16, yaw=ba - 0.8, pitch=-0.04, mat_index=mat_leaf_alt, seed=seed * 31 + bi, n_cards=5)
        fa = ba + (0.62 if bi % 2 == 0 else -0.62)
        ftip = mid_b + Vector((math.cos(fa) * reach * 0.55, math.sin(fa) * reach * 0.55, height * 0.14))
        _add_strut(bm, mid_b, ftip, radius=0.028, r_top=0.012, segments=4, mat_index=mat_bark)
        _add_leaf_spray_cluster(bm, ftip, radius=height * 0.19, yaw=fa, pitch=-0.06, mat_index=mi_l, seed=seed * 29 + bi, n_cards=6)
    _add_leaf_spray_cluster(bm, p2 + Vector((0.0, 0.0, height * 0.24)), radius=height * 0.24, yaw=ang0, pitch=0.12, mat_index=mat_leaf, seed=seed * 37, n_cards=8)


def _add_spb_crossing_gantry_pair(
    bm, center_xy, yaw, road_half_w=7.2, z_road=0.26, z_sidewalk=0.36,
    mat_steel=0, mat_iron=1, mat_neon=2, mat_blue=3, mat_white=4, mat_yellow=5,
    mat_red=6, mat_amber=7, mat_green=8, add_zebra=True,
):
    """
    St. Petersburg Overhead Galvanized L-Arm Pedestrian Crossing Gantries on BOTH sides
    of a carriageway (ref_d1_07!):
      - Tapered galvanized L-arm cantilever poles outside the curbs (5.4m outreach @ Z=6.15m)
      - Retro-reflective neon-yellow-bordered blue 5.19.1 pedestrian crossing signs overhead & side
        with crisp 3D white equilateral triangle + walking pedestrian silhouette + zebra bars
      - 3-aspect Red/Amber/Green LED traffic signal heads (single active lit aspect + dark unlit lenses!)
      - Crisp alternating WHITE + YELLOW zebra crossing bars flush across the carriageway.
    """
    cx, cy = center_xy
    ux, uy = math.cos(yaw), math.sin(yaw)
    nx, ny = -uy, ux  # +v left/North of heading

    # 1. Crisp alternating WHITE + YELLOW zebra pedestrian crossing bars (ref_d1_07 foreground!)
    if add_zebra:
        bar_len = 4.8
        step_v = 0.92
        n_bars = max(4, int((2.0 * road_half_w - 0.8) / step_v))
        for bi in range(n_bars):
            v_off = -road_half_w + 0.75 + bi * ((2.0 * road_half_w - 1.5) / max(1, n_bars - 1))
            bx = cx + nx * v_off
            by = cy + ny * v_off
            mi_bar = mat_white if (bi % 2 == 0) else mat_yellow
            _add_box(bm, (bx, by, z_road + 0.016), (bar_len, 0.44, 0.018), yaw=yaw, mat_index=mi_bar)

    def _add_ped_sign_board(pos, sign_yaw, size_m=0.92):
        px, py, pz = pos
        s_ux, s_uy = math.cos(sign_yaw), math.sin(sign_yaw)
        s_nx, s_ny = -s_uy, s_ux
        # Neon-yellow retro-reflective outer square + deep blue inner square
        _add_box(bm, (px, py, pz), (0.044, size_m, size_m), yaw=sign_yaw, mat_index=mat_neon)
        _add_box(bm, (px, py, pz), (0.056, size_m * 0.78, size_m * 0.78), yaw=sign_yaw, mat_index=mat_blue)
        # Double-sided crisp WHITE equilateral triangle (Russian 5.19.1 pedestrian crossing emblem!)
        tri_w = size_m * 0.31
        tri_bot = -size_m * 0.25
        tri_top = size_m * 0.29
        for sgn_f in (-1.0, 1.0):
            dx_f = sgn_f * 0.032
            p_bl = Vector((px + s_ux * dx_f - s_nx * tri_w, py + s_uy * dx_f - s_ny * tri_w, pz + tri_bot))
            p_br = Vector((px + s_ux * dx_f + s_nx * tri_w, py + s_uy * dx_f + s_ny * tri_w, pz + tri_bot))
            p_tp = Vector((px + s_ux * dx_f, py + s_uy * dx_f, pz + tri_top))
            verts = [bm.verts.new(p) for p in ((p_bl, p_br, p_tp) if sgn_f > 0 else (p_br, p_bl, p_tp))]
            try:
                f = bm.faces.new(verts)
                f.material_index = mat_white
            except ValueError:
                pass
        # Dark walking pedestrian figure (head, torso, striding legs) + 3 dark zebra dashes inside white triangle
        _add_box(bm, (px, py, pz + size_m * 0.14), (0.072, size_m * 0.075, size_m * 0.075), yaw=sign_yaw, mat_index=mat_iron)
        _add_box(bm, (px, py, pz + size_m * 0.01), (0.072, size_m * 0.095, size_m * 0.16), yaw=sign_yaw, mat_index=mat_iron)
        _add_box(bm, (px - s_nx * size_m * 0.07, py - s_ny * size_m * 0.07, pz - size_m * 0.12), (0.072, size_m * 0.055, size_m * 0.14), yaw=sign_yaw, mat_index=mat_iron)
        _add_box(bm, (px + s_nx * size_m * 0.07, py + s_ny * size_m * 0.07, pz - size_m * 0.12), (0.072, size_m * 0.055, size_m * 0.14), yaw=sign_yaw, mat_index=mat_iron)
        for zd in (-0.15, 0.0, 0.15):
            _add_box(bm, (px + s_nx * size_m * zd, py + s_ny * size_m * zd, pz - size_m * 0.215), (0.072, size_m * 0.085, size_m * 0.032), yaw=sign_yaw, mat_index=mat_iron)

    def _add_signal_head(sx_sig, sy_sig, z_mid, face_dir, active_idx=2):
        """3-aspect SPb LED signal head: only ONE active lamp lit (0=Red, 1=Amber, 2=Green), others dark."""
        _add_box(bm, (sx_sig, sy_sig, z_mid), (0.26, 0.34, 0.96), yaw=yaw, mat_index=mat_iron)
        aspects = ((0.30, mat_red), (0.0, mat_amber), (-0.30, mat_green))
        for idx_a, (dz_l, mi_lit) in enumerate(aspects):
            mi_use = mi_lit if idx_a == active_idx else mat_iron
            lx_s = sx_sig + ux * (face_dir * 0.142)
            ly_s = sy_sig + uy * (face_dir * 0.142)
            _add_box(bm, (lx_s, ly_s, z_mid + dz_l), (0.036, 0.20, 0.20), yaw=yaw, mat_index=mi_use)
            # Deep black visor hood over each signal aspect
            _add_box(bm, (lx_s + ux * face_dir * 0.07, ly_s + uy * face_dir * 0.07, z_mid + dz_l + 0.105), (0.16, 0.24, 0.03), yaw=yaw, mat_index=mat_iron)

    # 2. Pair of Galvanized L-Arm Gantries on South (-1) and North (+1) sidewalks
    for side in (-1.0, 1.0):
        # Stagger slightly along crosswalk edges (upstream of zebra crossing for each direction!)
        u_off = -3.4 * side
        v_pole = side * (road_half_w + 1.25)
        px = cx + ux * u_off + nx * v_pole
        py = cy + uy * u_off + ny * v_pole
        zb = z_sidewalk
        # Anchor flange + tapered vertical galvanized steel column (Z = zb .. zb + 5.55m)
        _add_cone_or_frustum(bm, (px, py, zb - 0.04), 0.24, 0.18, 0.35, segments=8, mat_index=mat_steel)
        _add_strut(bm, (px, py, zb + 0.25), (px, py, zb + 5.45), radius=0.125, r_top=0.095, segments=8, mat_index=mat_steel)
        # Smooth 3-segment curved elbow transitioning into 5.3m horizontal cantilever arm over traffic
        in_x, in_y = -nx * side, -ny * side  # points inward over carriageway
        e0 = Vector((px, py, zb + 5.42))
        e1 = Vector((px + in_x * 0.45, py + in_y * 0.45, zb + 5.95))
        e2 = Vector((px + in_x * 1.15, py + in_y * 1.15, zb + 6.22))
        e3 = Vector((px + in_x * 5.35, py + in_y * 5.35, zb + 6.18))
        _add_strut(bm, e0, e1, radius=0.095, r_top=0.088, segments=8, mat_index=mat_steel)
        _add_strut(bm, e1, e2, radius=0.088, r_top=0.082, segments=8, mat_index=mat_steel)
        _add_strut(bm, e2, e3, radius=0.082, r_top=0.068, segments=8, mat_index=mat_steel)
        # Overhead neon-yellow-bordered pedestrian crossing sign hanging near cantilever tip (Z ~ 5.55m)
        sp_pos = Vector((px + in_x * 4.55, py + in_y * 4.55, zb + 5.52))
        _add_strut(bm, Vector((sp_pos.x, sp_pos.y, zb + 6.20)), sp_pos + Vector((0.0, 0.0, 0.45)), radius=0.028, segments=6, mat_index=mat_steel)
        _add_ped_sign_board(sp_pos, sign_yaw=yaw, size_m=0.98)
        # Side-mounted pedestrian crossing sign at Z = 3.05m on vertical pole
        _add_ped_sign_board((px + in_x * 0.34, py + in_y * 0.34, zb + 3.05), sign_yaw=yaw, size_m=0.82)
        # 3-Aspect LED Traffic Signal Head mounted on pole at Z = 4.05m:
        # Right-hand traffic approaching along -u (toward Lakhta Tower) sees GREEN on right (+side) pole
        # and a repeater GREEN (or opposing RED on left pole) just like ref_d1_07!
        sx_sig = px + in_x * 0.38
        sy_sig = py + in_y * 0.38
        if side > 0:
            # Right pole (North side for WNW camera): primary vehicle signal facing +u (East, toward camera), GREEN active
            _add_signal_head(sx_sig, sy_sig, zb + 4.05, face_dir=1.0, active_idx=2)
        else:
            # Left pole (South side for WNW camera): oncoming signal facing -u (West), GREEN active + repeater facing +u (RED/GREEN)
            _add_signal_head(sx_sig, sy_sig, zb + 4.05, face_dir=-1.0, active_idx=2)
            _add_signal_head(sx_sig + ux * 0.28, sy_sig + uy * 0.28, zb + 4.05, face_dir=1.0, active_idx=0)


def _add_spb_x_railing_run(bm, p0, p1, z_base=0.36, mat_iron=1):
    """Authentic black St. Petersburg X-pattern pedestrian safety guardrail (ref_d1_07, 08)."""
    x0, y0 = p0
    x1, y1 = p1
    dist = math.hypot(x1 - x0, y1 - y0)
    if dist < 1.2:
        return
    n_bays = max(1, int(round(dist / 1.90)))
    h_top = 1.02
    h_bot = 0.18
    pts = [(x0 + (i / n_bays) * (x1 - x0), y0 + (i / n_bays) * (y1 - y0)) for i in range(n_bays + 1)]
    for i, (px, py) in enumerate(pts):
        _add_strut(bm, (px, py, z_base - 0.04), (px, py, z_base + h_top), radius=0.032, segments=6, mat_index=mat_iron)
        if i < n_bays:
            qx, qy = pts[i + 1]
            # Top & bottom horizontal rails + crisp St. Petersburg X-pattern diagonal cross-bars
            _add_strut(bm, (px, py, z_base + h_top - 0.04), (qx, qy, z_base + h_top - 0.04), radius=0.026, segments=5, mat_index=mat_iron)
            _add_strut(bm, (px, py, z_base + h_bot), (qx, qy, z_base + h_bot), radius=0.022, segments=5, mat_index=mat_iron)
            _add_strut(bm, (px, py, z_base + h_bot), (qx, qy, z_base + h_top - 0.04), radius=0.018, segments=4, mat_index=mat_iron)
            _add_strut(bm, (px, py, z_base + h_top - 0.04), (qx, qy, z_base + h_bot), radius=0.018, segments=4, mat_index=mat_iron)


def _add_curved_spb_transit_shelter(
    bm, pos, yaw=0.0,
    mat_iron=1, mat_glass=9, mat_wood=10, mat_glow=11, mat_blue=3, mat_steel=0,
):
    """
    Authentic St. Petersburg Curved Dark-Framed Glass Tram & Bus Stop Shelter (ref_d1_08!):
    4 arched dark steel ribs, curved glass roof canopy, rear/side windscreens, illuminated
    vertical Citylight advertising panel, warm slatted timber bench, waste bin & stop sign.
    """
    px, py, pz = pos
    ux, uy = math.cos(yaw), math.sin(yaw)
    nx, ny = -uy, ux  # +v = front open waiting side facing street/tram
    L = 4.6
    D = 1.65
    H = 2.48

    def _pt(u, v, dz):
        return Vector((px + ux * u + nx * v, py + uy * u + ny * v, pz + dz))

    # 4 vertical rear steel columns + curved 4-segment arched roof canopy ribs
    for ui in (-0.5 * L, -0.17 * L, 0.17 * L, 0.5 * L):
        _add_strut(bm, _pt(ui, -0.5 * D, -0.05), _pt(ui, -0.5 * D, H), radius=0.048, segments=6, mat_index=mat_iron)
        arch_pts = [
            _pt(ui, -0.52 * D, H),
            _pt(ui, -0.12 * D, H + 0.34),
            _pt(ui, 0.30 * D, H + 0.36),
            _pt(ui, 0.68 * D, H + 0.08),
        ]
        for k in range(len(arch_pts) - 1):
            _add_strut(bm, arch_pts[k], arch_pts[k + 1], radius=0.040, segments=6, mat_index=mat_iron)
    # Longitudinal roof purlins & curved glass canopy panels
    for v_p, dz_p in ((-0.52 * D, H), (-0.12 * D, H + 0.34), (0.30 * D, H + 0.36), (0.68 * D, H + 0.08)):
        _add_strut(bm, _pt(-0.52 * L, v_p, dz_p), _pt(0.52 * L, v_p, dz_p), radius=0.032, segments=6, mat_index=mat_iron)
    # 3 curved roof glass deck strips
    for (v0, z0), (v1, z1) in (((-0.50 * D, H + 0.03), (-0.12 * D, H + 0.37)), ((-0.12 * D, H + 0.37), (0.30 * D, H + 0.39)), ((0.30 * D, H + 0.39), (0.66 * D, H + 0.11))):
        vs = [bm.verts.new(p) for p in (_pt(-0.50 * L, v0, z0), _pt(0.50 * L, v0, z0), _pt(0.50 * L, v1, z1), _pt(-0.50 * L, v1, z1))]
        try:
            f = bm.faces.new(vs)
            f.material_index = mat_glass
        except ValueError:
            pass
    # Rear clear glass windscreen + horizontal transom rail
    _add_box(bm, _pt(0.0, -0.48 * D, 1.25), (L - 0.14, 0.03, 2.08), yaw=yaw, mat_index=mat_glass)
    _add_strut(bm, _pt(-0.5 * L, -0.48 * D, 0.22), _pt(0.5 * L, -0.48 * D, 0.22), radius=0.032, segments=5, mat_index=mat_iron)
    # Illuminated Vertical Citylight Advertising Box on upstream (-u) end panel (ref_d1_08!)
    _add_box(bm, _pt(-0.5 * L, 0.05 * D, 1.28), (0.20, 1.32, 2.04), yaw=yaw, mat_index=mat_iron)
    _add_box(bm, _pt(-0.5 * L, 0.05 * D, 2.08), (0.22, 1.14, 0.24), yaw=yaw, mat_index=mat_blue)
    _add_box(bm, _pt(-0.5 * L, 0.05 * D, 1.16), (0.22, 1.08, 1.50), yaw=yaw, mat_index=mat_glow)
    # Thin dark mullion framing the citylight poster vitrine
    _add_box(bm, _pt(-0.5 * L, 0.05 * D, 1.93), (0.23, 1.14, 0.045), yaw=yaw, mat_index=mat_iron)
    # Slatted warm timber waiting bench inside shelter
    for u_leg in (-1.2, 0.4, 1.7):
        _add_strut(bm, _pt(u_leg, -0.18 * D, 0.0), _pt(u_leg, -0.18 * D, 0.46), radius=0.035, segments=6, mat_index=mat_iron)
    _add_box(bm, _pt(0.32, -0.15 * D, 0.48), (3.15, 0.46, 0.07), yaw=yaw, mat_index=mat_wood)
    # Street waste bin + slim blue transit stop signpost beside downstream (+u) end
    _add_cone_or_frustum(bm, _pt(0.5 * L + 0.65, -0.25 * D, 0.0), 0.20, 0.24, 0.72, segments=10, mat_index=mat_iron)
    _add_strut(bm, _pt(0.5 * L + 1.15, 0.25 * D, -0.04), _pt(0.5 * L + 1.15, 0.25 * D, 3.35), radius=0.042, segments=6, mat_index=mat_steel)
    _add_box(bm, _pt(0.5 * L + 1.15, 0.25 * D, 2.95), (0.05, 0.56, 0.72), yaw=yaw, mat_index=mat_blue)


def _add_terracotta_plaza_apron(
    bm, center_xy, yaw, length=24.0, width=7.2, z_top=0.35, bollard_side=-1.0,
    mat_terracotta=12, mat_granite=16, mat_bollard_w=17, mat_iron=1,
):
    """
    Terracotta-red interlocking herringbone plaza apron w/ light-grey honed granite divider
    bands, perimeter curb, white concrete hemisphere anti-parking bollards & waste bins (ref_d1_09!).
    """
    cx, cy = center_xy
    ux, uy = math.cos(yaw), math.sin(yaw)
    nx, ny = -uy, ux
    # Raised terracotta herringbone slab + granite border curb
    _add_box(bm, (cx, cy, z_top - 0.07), (length + 0.40, width + 0.40, 0.14), yaw=yaw, mat_index=mat_granite)
    _add_box(bm, (cx, cy, z_top - 0.05), (length, width, 0.115), yaw=yaw, mat_index=mat_terracotta)
    # Crisp light-grey granite transverse divider bands every ~6.0m (ref_d1_09!)
    n_div = max(2, int(round(length / 6.2)))
    for di in range(1, n_div):
        u_d = -0.5 * length + (di / n_div) * length
        _add_box(bm, (cx + ux * u_d, cy + uy * u_d, z_top + 0.012), (0.46, width + 0.02, 0.016), yaw=yaw, mat_index=mat_granite)
    # Row of iconic St. Petersburg white concrete hemisphere anti-parking bollards along street curb (ref_d1_09!)
    v_bol = bollard_side * (0.5 * width - 0.38)
    n_bol = max(4, int(length / 1.85))
    for bi in range(n_bol):
        u_b = -0.5 * length + 0.9 + bi * ((length - 1.8) / max(1, n_bol - 1))
        bx = cx + ux * u_b + nx * v_bol
        by = cy + uy * u_b + ny * v_bol
        _add_icosphere(bm, (bx, by, z_top + 0.01), radius=0.25, subdivisions=2, scale=(1.0, 1.0, 0.72), mat_index=mat_bollard_w)
    # Pair of dark steel street waste bins on inner corners
    for sgn_u in (-0.42, 0.42):
        wx = cx + ux * (sgn_u * length) - nx * (bollard_side * (0.5 * width - 0.85))
        wy = cy + uy * (sgn_u * length) - ny * (bollard_side * (0.5 * width - 0.85))
        _add_cone_or_frustum(bm, (wx, wy, z_top), 0.19, 0.23, 0.68, segments=10, mat_index=mat_iron)


def _add_spb_boulevard_streetlamp(bm, pos, arm_yaw, mat_steel=0, mat_glow=11):
    """Slender 8.8m curved-arm galvanized St. Petersburg boulevard streetlamp (ref_d1_07!)."""
    px, py, pz = pos
    ux, uy = math.cos(arm_yaw), math.sin(arm_yaw)
    _add_strut(bm, (px, py, pz - 0.08), (px, py, pz + 7.9), radius=0.10, r_top=0.065, segments=8, mat_index=mat_steel)
    p1 = Vector((px, py, pz + 7.85))
    p2 = Vector((px + ux * 0.95, py + uy * 0.95, pz + 8.55))
    p3 = Vector((px + ux * 2.25, py + uy * 2.25, pz + 8.80))
    _add_strut(bm, p1, p2, radius=0.062, r_top=0.052, segments=6, mat_index=mat_steel)
    _add_strut(bm, p2, p3, radius=0.052, r_top=0.044, segments=6, mat_index=mat_steel)
    _add_box(bm, p3 + Vector((ux * 0.18, uy * 0.18, -0.04)), (0.68, 0.28, 0.12), yaw=arm_yaw, mat_index=mat_steel)
    _add_box(bm, p3 + Vector((ux * 0.18, uy * 0.18, -0.10)), (0.52, 0.20, 0.04), yaw=arm_yaw, mat_index=mat_glow)


def _build_primorsky_savushkina_streetscape(col, mat_dict, z_sampler=None):
    """
    1-to-1 Photo-Grade Приморский проспект & ул. Савушкина Streetscape
    (`SPB_Living_Primorsky_Streetscape`, zero ENV_01 banned words, 0 None, 0 TEX_IMAGE):
      - Crisp 4-lane Primorsky Prospekt asphalt avenue & curbs along exact surveyed OSM spine
        (pointing straight WNW toward Lakhta Tower, ref_d1_07!)
      - 7 St. Petersburg Overhead Galvanized L-Arm Pedestrian Crossing Gantries w/ neon-yellow
        5.19.1 signs (`spb_ped_sign_neonyellow`), 3-aspect LED signals & white+yellow zebra bars
      - Black SPb X-pattern pedestrian safety railings flanking crosswalks & Savushkina tramway
      - 5 Curved dark-framed glass tram & bus stop shelters w/ glowing citylight boxes (ref_d1_08)
      - 4 Terracotta herringbone plaza aprons (`primorsky_terracotta_paver`) w/ granite divider
        bands & white concrete hemisphere anti-parking bollards (ref_d1_09)
      - 36 Multi-branch Nordic Silver Birches (`nordic_birch_bark`) & St. Petersburg Lindens
        (ZERO clay spheres!) + curved galvanized boulevard streetlamps.
    """
    bm = bmesh.new()
    mats_list = [
        mat_dict["steel"],            # 0 galvanized steel gantries & poles
        mat_dict["spb_black_iron"],   # 1 matte black SPb X-railings, shelter frames & signal housings
        mat_dict["ped_sign_neon"],    # 2 retro-reflective neon-yellow crossing sign border
        mat_dict["wayfinding_blue"],  # 3 SPb blue crossing & transit stop sign faces
        mat_dict["crosswalk_white"],  # 4 crisp white zebra bars & lane markings
        mat_dict["crosswalk_yellow"], # 5 crisp yellow alternating zebra bars
        mat_dict["nav_red"],          # 6 LED red traffic signal
        mat_dict["sig_amber"],        # 7 LED amber traffic signal
        mat_dict["nav_green"],        # 8 LED green traffic signal
        mat_dict["shelter_glass"],    # 9 clear glass shelter roof & windscreens
        mat_dict["teak_wood"],        # 10 warm slatted timber shelter benches
        mat_dict["wayfinding_glow"],  # 11 glowing citylight & streetlamp panels
        mat_dict["terracotta_paver"], # 12 terracotta-red herringbone plaza aprons
        mat_dict["pine_bark"],        # 13 dark linden trunk bark
        mat_dict["foliage_canopy"],   # 14 birch/linden foliage bright
        mat_dict["linden_foliage"],   # 15 deeper linden boulevard foliage
        mat_dict["granite_planter"],  # 16 light-grey granite curbs & divider bands
        mat_dict["bollard_white"],    # 17 white concrete hemisphere anti-parking bollards
        mat_dict["birch_bark"],       # 18 Mat_Nordic_Birch_Bark (papery white silver birch)
        mat_dict["road_asphalt"],     # 19 Primorsky Prospekt 4-lane asphalt carriageway
    ]

    # Exact surveyed OSM Primorsky Prospekt spine (Lakhta Plaza -> Park 300 -> Atlantic City -> Tri Vetra)
    prim_pts = [
        (975.0, -186.8),
        (1242.0, -268.5),
        (1292.0, -282.5),
        (1426.4, -317.4),
        (1547.7, -348.8),
        (1750.0, -401.5),
        (1945.0, -452.2),
    ]
    # 1. Crisp 4-Lane Primorsky Prospekt Asphalt Carriageway + Curbs + Sidewalks + Lane Markings
    #    (skip segment across 1242..1292 Turistskaya intersection where OSM Streets sits at z=0.28)
    for si in range(len(prim_pts) - 1):
        if si == 1:
            continue
        p0 = prim_pts[si]
        p1 = prim_pts[si + 1]
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        seg_l = math.hypot(dx, dy)
        yaw = math.atan2(dy, dx)
        ux, uy = dx / seg_l, dy / seg_l
        nx, ny = -uy, ux
        mx, my = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
        # 14.2m asphalt carriageway (4 lanes @ 3.55m, z=0.24m)
        _add_box(bm, (mx, my, 0.17), (seg_l + 0.6, 14.2, 0.14), yaw=yaw, mat_index=19)
        # Double solid white centerline + dashed lane dividers (every 8.5m)
        for c_off in (-0.12, 0.12):
            _add_box(bm, (mx + nx * c_off, my + ny * c_off, 0.246), (seg_l, 0.12, 0.012), yaw=yaw, mat_index=4)
        n_dash = max(2, int(seg_l / 9.0))
        for di in range(n_dash):
            u_d = -0.5 * seg_l + (di + 0.5) * (seg_l / n_dash)
            for l_off in (-3.55, 3.55):
                _add_box(bm, (mx + ux * u_d + nx * l_off, my + uy * u_d + ny * l_off, 0.246), (3.4, 0.12, 0.012), yaw=yaw, mat_index=4)
        # Raised granite curbs & 3.4m pedestrian sidewalks on South (-8.9m) and North (+8.9m) edges
        for sgn in (-1.0, 1.0):
            _add_box(bm, (mx + nx * sgn * 7.25, my + ny * sgn * 7.25, 0.27), (seg_l + 0.4, 0.34, 0.22), yaw=yaw, mat_index=16)
            _add_box(bm, (mx + nx * sgn * 9.05, my + ny * sgn * 9.05, 0.25), (seg_l + 0.4, 3.30, 0.20), yaw=yaw, mat_index=16)

    # Helper to evaluate (x, y, yaw) on Primorsky Prospekt main straight (1264.8,-275.5) -> (1956.9,-455.3)
    px0, py0 = 1264.8, -275.5
    px1, py1 = 1956.9, -455.3
    prim_yaw = math.atan2(py1 - py0, px1 - px0)
    pux, puy = math.cos(prim_yaw), math.sin(prim_yaw)
    pnx, pny = -puy, pux

    def _prim_xy(u, v=0.0):
        return (px0 + pux * u + pnx * v, py0 + puy * u + pny * v)

    # Helper to evaluate (x, y) on Savushkina St. (origin Begovaya (1382.7,180.3), yaw=-14.566 deg)
    sox, soy = 1382.7, 180.3
    sav_yaw = math.atan2(156.0 - 201.5, 1476.3 - 1301.2)
    sux, suy = math.cos(sav_yaw), math.sin(sav_yaw)
    snx, sny = -suy, sux

    def _sav_xy(u, v=0.0):
        return (sox + sux * u + snx * v, soy + suy * u + sny * v)

    # 2. 7 St. Petersburg Overhead Galvanized L-Arm Pedestrian Crossing Gantries + White/Yellow Zebras (ref_d1_07!)
    # (a) 4 crossings along Primorsky Prospekt East (Park 300 -> Atlantic City Hero Axis -> Tri Vetra)
    prim_west_yaw = math.atan2(-275.5 - (-135.2), 1264.8 - 806.5)
    prim_north_yaw = math.atan2(304.1 - (-54.9), 636.3 - 772.5)
    crossings = [
        # 1. Primorsky Prospekt @ Lakhta Plaza / Tinkoff Arena approach
        ((728.0, 62.0), prim_north_yaw, 6.8, 0.30, 0.36, True),
        # 2. Primorsky Prospekt West @ Park 300 West Gate
        ((1085.0, -220.4), prim_west_yaw, 7.1, 0.24, 0.35, True),
        # 3. Primorsky Prospekt @ Park 300 / Turistskaya East
        (_prim_xy(88.0), prim_yaw, 7.1, 0.24, 0.35, True),
        # 4. Primorsky Prospekt HERO AXIS @ Atlantic City / Park 300 (u=305m -> (1560.0,-352.0), ref_d1_07!)
        (_prim_xy(305.0), prim_yaw, 7.1, 0.24, 0.35, True),
        # 5. Primorsky Prospekt East @ ЖК «Три ветра»
        (_prim_xy(512.0), prim_yaw, 7.1, 0.24, 0.35, True),
        # 6 & 7. Savushkina St. East of Begovaya / ТРК «Меркурий» (South & North carriageways, clear asphalt u=180..226!)
        (_sav_xy(212.0, 0.0), sav_yaw, 6.0, 0.34, 0.37, True),
        (_sav_xy(212.0, 27.6), sav_yaw, 6.0, 0.34, 0.37, True),
    ]
    for c_xy, c_yaw, hw, zr, zs, do_zeb in crossings:
        _add_spb_crossing_gantry_pair(
            bm, c_xy, c_yaw, road_half_w=hw, z_road=zr, z_sidewalk=zs,
            mat_steel=0, mat_iron=1, mat_neon=2, mat_blue=3, mat_white=4, mat_yellow=5,
            mat_red=6, mat_amber=7, mat_green=8, add_zebra=do_zeb,
        )

    # 2b. Savushkina St. Dual Asphalt Carriageways + Dedicated Concrete Tramway Bed + Gleaming Twin
    #     Broad-Gauge Steel Tram Rails (1.524m gauge, z_top=0.350m strictly 10mm BELOW Vityaz-M tram wheels!)
    #     & Granite Tram Boarding Platforms along clear ground zones east of Begovaya (ref_d1_08!)
    for u0_s, u1_s in ((178.0, 226.0), (324.0, 366.0), (438.0, 480.0)):
        seg_l = u1_s - u0_s
        u_mid = 0.5 * (u0_s + u1_s)
        # Dual Savushkina asphalt carriageways (South v=0.0, North v=27.6, width 11.8m)
        for v_c in (0.0, 27.6):
            cx_s, cy_s = _sav_xy(u_mid, v_c)
            _add_box(bm, (cx_s, cy_s, 0.27), (seg_l, 11.8, 0.14), yaw=sav_yaw, mat_index=19)
            n_dash = max(2, int(seg_l / 9.0))
            for di in range(n_dash):
                u_d = u0_s + (di + 0.5) * (seg_l / n_dash)
                dx_s, dy_s = _sav_xy(u_d, v_c)
                _add_box(bm, (dx_s, dy_s, 0.345), (3.2, 0.12, 0.012), yaw=sav_yaw, mat_index=4)
        # Dedicated concrete/ballast tramway bed (v=10.8..18.2, z_top=0.338m)
        tx_b, ty_b = _sav_xy(u_mid, 14.5)
        _add_box(bm, (tx_b, ty_b, 0.268), (seg_l, 7.4, 0.14), yaw=sav_yaw, mat_index=16)
        # 4 gleaming steel tram rails (Eastbound v=12.85 +/- 0.762m, Westbound v=16.15 +/- 0.762m; z_top=0.350m!)
        for v_rail in (12.088, 13.612, 15.388, 16.912):
            rx_s, ry_s = _sav_xy(u_mid, v_rail)
            _add_box(bm, (rx_s, ry_s, 0.344), (seg_l, 0.085, 0.014), yaw=sav_yaw, mat_index=0)
        # Raised granite tramway boarding platforms flanking the track (v=8.8 & v=20.2, z_top=0.365m)
        for v_pl in (8.8, 20.2):
            px_p, py_p = _sav_xy(u_mid, v_pl)
            _add_box(bm, (px_p, py_p, 0.275), (seg_l, 3.2, 0.18), yaw=sav_yaw, mat_index=16)

    # 3. Black SPb X-Pattern Pedestrian Safety Railings flanking crosswalks & Savushkina tramway (ref_d1_07, 08!)
    for u_c in (88.0, 305.0, 512.0):
        for sgn in (-1.0, 1.0):
            v_r = sgn * 7.45
            _add_spb_x_railing_run(bm, _prim_xy(u_c - 22.0, v_r), _prim_xy(u_c - 3.6, v_r), z_base=0.35, mat_iron=1)
            _add_spb_x_railing_run(bm, _prim_xy(u_c + 3.6, v_r), _prim_xy(u_c + 22.0, v_r), z_base=0.35, mat_iron=1)
    # Savushkina St. Tramway safety railings strictly OUTSIDE Vityaz-M tram envelope (v=+11.2..+18.2m!)
    for u0_s, u1_s in ((178.0, 206.0), (218.0, 226.0), (324.0, 366.0), (438.0, 480.0)):
        _add_spb_x_railing_run(bm, _sav_xy(u0_s, 10.6), _sav_xy(u1_s, 10.6), z_base=0.36, mat_iron=1)
        _add_spb_x_railing_run(bm, _sav_xy(u0_s, 18.6), _sav_xy(u1_s, 18.6), z_base=0.36, mat_iron=1)
        _add_spb_x_railing_run(bm, _sav_xy(u0_s, -6.8), _sav_xy(u1_s, -6.8), z_base=0.36, mat_iron=1)

    # 4. 5 Curved Dark-Framed Glass Tram & Bus Stop Shelters w/ Glowing Citylight Panels (ref_d1_08!)
    shelter_specs = [
        # Savushkina Tram Stop Eastbound & Westbound near Begovaya / ТРК «Меркурий» (on granite platforms!)
        (_sav_xy(196.0, 8.9),  sav_yaw,           0.365),  # faces North (+v) toward tram rails
        (_sav_xy(196.0, 20.3), sav_yaw + math.pi, 0.365),  # faces South (-v) toward tram rails
        # Savushkina Bus Stop East residential boulevard
        (_sav_xy(456.0, -8.4), sav_yaw,           0.36),
        # Primorsky Prospekt Hero Bus Stop (just West of hero crosswalk, visible in ref_d1_07 axis!)
        (_prim_xy(274.0, 9.6), prim_yaw + math.pi, 0.35),
        # Primorsky Prospekt South Bus Stop near ЖК «Три ветра»
        (_prim_xy(480.0, -9.6), prim_yaw,          0.35),
    ]
    for (sx, sy), syaw, sz in shelter_specs:
        _add_curved_spb_transit_shelter(
            bm, (sx, sy, sz), yaw=syaw,
            mat_iron=1, mat_glass=9, mat_wood=10, mat_glow=11, mat_blue=3, mat_steel=0,
        )

    # 5. 4 Terracotta-Red Herringbone Plaza Aprons w/ Granite Divider Bands & White Hemisphere Bollards (ref_d1_09!)
    apron_specs = [
        (_prim_xy(305.0, 14.5), prim_yaw, 28.0, 7.6, 0.35, -1.0),  # Primorsky Hero Crosswalk North Apron
        (_prim_xy(305.0, -14.5), prim_yaw, 28.0, 7.6, 0.35, +1.0), # Primorsky Hero Crosswalk South Apron
        (_sav_xy(204.0, -11.4), sav_yaw, 26.0, 7.4, 0.38, +1.0),   # Savushkina / ТРК «Меркурий» South Apron
        (_sav_xy(456.0, 37.8),  sav_yaw, 26.0, 7.4, 0.38, -1.0),   # Savushkina East Boulevard North Apron
    ]
    for c_xy, ayaw, alen, awid, az, bside in apron_specs:
        _add_terracotta_plaza_apron(
            bm, c_xy, ayaw, length=alen, width=awid, z_top=az, bollard_side=bside,
            mat_terracotta=12, mat_granite=16, mat_bollard_w=17, mat_iron=1,
        )

    # 6. Galvanized Curved-Arm SPb Boulevard Streetlamps along Primorsky Prospekt (ref_d1_07 perspective line!)
    for li, u_l in enumerate(range(45, 650, 38)):
        for sgn in (-1.0, 1.0):
            if abs(u_l - 305) < 16 or abs(u_l - 88) < 14 or abs(u_l - 512) < 14:
                continue
            lx, ly = _prim_xy(float(u_l), sgn * 8.2)
            arm_yaw = prim_yaw + (-0.5 * math.pi if sgn > 0 else 0.5 * math.pi)
            _add_spb_boulevard_streetlamp(bm, (lx, ly, 0.35), arm_yaw=arm_yaw, mat_steel=0, mat_glow=11)

    # 7. 36 Multi-Branch Nordic Silver Birches (`nordic_birch_bark`) & St. Petersburg Boulevard Lindens (ZERO spheres!)
    tree_placements = []
    # 22 boulevard trees lining Primorsky Prospekt North & South verges (strictly outside curbs & aprons!)
    for ti, u_t in enumerate(range(58, 635, 52)):
        for sgn in (-1.0, 1.0):
            v_t = sgn * (19.5 if abs(u_t - 305) < 22 else 12.6)
            tx, ty = _prim_xy(float(u_t), v_t)
            tree_placements.append((tx, ty, 0.24, 7.4 + (ti % 3) * 0.85, (ti + (1 if sgn > 0 else 0)) % 2 == 0, 700 + ti * 7 + (3 if sgn > 0 else 0)))
    # 14 boulevard trees lining Savushkina St. South & North verges east of Begovaya (u=195..535)
    for ti, u_t in enumerate(range(195, 540, 54)):
        for sgn, v_t in ((-1.0, -16.8), (1.0, 42.8)):
            tx, ty = _sav_xy(float(u_t), v_t)
            tree_placements.append((tx, ty, 0.34, 7.8 + (ti % 3) * 0.75, (ti + (1 if sgn > 0 else 0)) % 2 == 1, 900 + ti * 11 + (5 if sgn > 0 else 0)))

    for tx, ty, tz, th, is_birch, tseed in tree_placements:
        if is_birch:
            _add_nordic_silver_birch(bm, (tx, ty, tz), height=th, stems=2 + (tseed % 2), seed=tseed, mat_bark=18, mat_leaf=14, mat_leaf_alt=15)
        else:
            _add_boulevard_linden(bm, (tx, ty, tz), height=th, seed=tseed, mat_bark=13, mat_leaf=15, mat_leaf_alt=14)

    return _finalize_bmesh_obj(
        bm,
        "Mesh_SPB_Living_Primorsky_Streetscape",
        "SPB_Living_Primorsky_Streetscape",
        col,
        mats_list,
        stage=1,
        smooth=False,
    )


# ==============================================================================
# 9. VICTORY PARK PONDS (LEBYAZHY ROTUNDA, URN TERRACE, SOUTH POND) &
#    MARTYNOVA EMBANKMENT ALONG SREDNYAYA NEVKA (ref_d2_04, 05, 06, 07, 10)
# ==============================================================================
def _add_victory_park_spruce(bm, base_pos, height=16.5, seed=0, mat_bark=11, mat_needle=12):
    """
    Tall pyramidal St. Petersburg Blue Spruce (Picea pungens / abies) flanking Lebyazhy Pond
    Rotunda & South Pond skyline (ref_d2_04, ref_d2_05): tapered trunk + 14 tiered radial
    whorls of drooping woody evergreen boughs w/ dense feathery needle-frond clusters right up
    to the tapered spire apex (ZERO cones/spheres, ZERO bare pole gaps!).
    """
    bx, by, bz = base_pos
    ang0 = (seed * 1.917) % math.tau
    r_b = 0.24 * (height / 16.5)
    _add_strut(bm, (bx, by, bz - 0.18), (bx, by, bz + height * 0.92), radius=r_b, r_top=0.028, segments=7, mat_index=mat_bark)
    n_tiers = 14
    for ti in range(n_tiers):
        frac = 0.13 + 0.83 * (ti / float(n_tiers - 1))
        z_t = bz + height * frac
        tier_r = height * 0.215 * ((1.0 - (frac - 0.11) / 0.89) ** 0.78)
        n_boughs = 7 if ti < 8 else 6
        for bi in range(n_boughs):
            ba = ang0 + ti * 0.52 + bi * (math.tau / n_boughs) + 0.14 * math.sin(seed + ti * 3 + bi)
            reach = max(0.32, tier_r * (0.88 + 0.22 * _det_hash(ti, bi, seed)))
            droop = -0.32 * reach if ti < 9 else -0.05 * reach
            orig = Vector((bx, by, z_t))
            tip = Vector((bx + math.cos(ba) * reach, by + math.sin(ba) * reach, z_t + droop))
            if ti < 9:
                _add_strut(bm, orig, tip, radius=max(0.022, r_b * 0.24 * (1.0 - frac)), r_top=0.012, segments=4, mat_index=mat_bark)
            rad_c = max(0.62, reach * 0.54) if ti < 11 else max(0.46, reach * 0.68)
            _add_leaf_spray_cluster(
                bm, tip, radius=rad_c, yaw=ba, pitch=-0.20,
                mat_index=mat_needle, seed=seed * 41 + ti * 13 + bi, n_cards=5,
            )
            if reach > 1.15:
                mid = orig.lerp(tip, 0.52)
                _add_leaf_spray_cluster(
                    bm, mid + Vector((0.0, 0.0, 0.12)), radius=max(0.55, reach * 0.44), yaw=ba + 0.35, pitch=-0.14,
                    mat_index=mat_needle, seed=seed * 47 + ti * 11 + bi, n_cards=4,
                )
    # Dense tapered central spire crown along top 24% so zero bare trunk peeks through
    for si, (sf, sr) in enumerate(((0.76, 0.115), (0.83, 0.095), (0.90, 0.075), (0.96, 0.055))):
        _add_leaf_spray_cluster(
            bm, Vector((bx, by, bz + height * sf)), radius=height * sr,
            yaw=ang0 + si * 0.9, pitch=0.18, mat_index=mat_needle, seed=seed * 53 + si * 7, n_cards=6,
        )


def _add_weeping_willow(bm, base_pos, height=10.5, lean_yaw=0.0, seed=0, mat_bark=11, mat_leaf=13, mat_leaf_alt=14):
    """
    Graceful lakeside Weeping Willow (Salix babylonica / alba) leaning gently over pond/river
    water: gnarled trunk, 6 sweeping arched crown limbs & cascading vertical weeping-frond curtains
    (ZERO clay spheres!).
    """
    bx, by, bz = base_pos
    lx, ly = math.cos(lean_yaw), math.sin(lean_yaw)
    p0 = Vector((bx, by, bz - 0.18))
    p1 = Vector((bx + lx * 0.45, by + ly * 0.45, bz + height * 0.32))
    p2 = Vector((bx + lx * 0.85, by + ly * 0.85, bz + height * 0.60))
    r_b = 0.28 * (height / 10.5)
    _add_strut(bm, p0, p1, radius=r_b * 1.25, r_top=r_b * 0.88, segments=7, mat_index=mat_bark)
    _add_strut(bm, p1, p2, radius=r_b * 0.88, r_top=r_b * 0.46, segments=6, mat_index=mat_bark)
    for bi in range(6):
        ba = lean_yaw + bi * (math.tau / 6.0) + 0.22 * math.sin(seed + bi * 1.7)
        reach = height * (0.34 + 0.06 * (bi % 2))
        orig = p1.lerp(p2, 0.35 + 0.65 * ((bi % 3) / 2.0))
        arch_mid = orig + Vector((math.cos(ba) * reach * 0.55, math.sin(ba) * reach * 0.55, height * 0.26))
        tip = orig + Vector((math.cos(ba) * reach, math.sin(ba) * reach, height * 0.08))
        _add_strut(bm, orig, arch_mid, radius=r_b * 0.34, r_top=r_b * 0.18, segments=5, mat_index=mat_bark)
        _add_strut(bm, arch_mid, tip, radius=r_b * 0.18, r_top=0.02, segments=4, mat_index=mat_bark)
        mi_l = mat_leaf if (bi + seed) % 3 != 0 else mat_leaf_alt
        _add_leaf_spray_cluster(bm, arch_mid, radius=height * 0.19, yaw=ba, pitch=0.05, mat_index=mi_l, seed=seed * 29 + bi, n_cards=6)
        # Cascading vertical weeping frond ribbons hanging down from limb arch & tip
        for ci, c_pt in enumerate((arch_mid.lerp(tip, 0.45), tip)):
            hang_len = height * (0.28 + 0.06 * ((bi + ci) % 2))
            for ri in range(3):
                ra = ba + (ri - 1) * 0.65
                rx = c_pt.x + math.cos(ra) * 0.45
                ry = c_pt.y + math.sin(ra) * 0.45
                _add_box(bm, (rx, ry, c_pt.z - 0.48 * hang_len), (0.04, 0.48, hang_len), yaw=ra, pitch=0.06, mat_index=mi_l)
    _add_leaf_spray_cluster(bm, p2 + Vector((0.0, 0.0, height * 0.24)), radius=height * 0.22, yaw=lean_yaw, pitch=0.10, mat_index=mat_leaf, seed=seed * 37, n_cards=7)


def _add_heritage_3globe_lamp(bm, pos, yaw=0.0, mat_iron=4, mat_globe=5):
    """Ornate St. Petersburg Victory Park fluted black cast-iron 3-globe lamppost (ref_d2_02/05)."""
    px, py, pz = pos
    ux, uy = math.cos(yaw), math.sin(yaw)
    _add_cone_or_frustum(bm, (px, py, pz - 0.05), 0.26, 0.17, 0.85, segments=8, mat_index=mat_iron)
    _add_strut(bm, (px, py, pz + 0.78), (px, py, pz + 4.25), radius=0.085, r_top=0.052, segments=8, mat_index=mat_iron)
    _add_cone_or_frustum(bm, (px, py, pz + 4.18), 0.13, 0.07, 0.22, segments=8, mat_index=mat_iron)
    # Center globe on top + 2 arched side scroll brackets w/ frosted milk-glass globes
    _add_icosphere(bm, (px, py, pz + 4.62), radius=0.22, subdivisions=2, mat_index=mat_globe)
    _add_cone_or_frustum(bm, (px, py, pz + 4.81), 0.08, 0.015, 0.10, segments=6, mat_index=mat_iron)
    for sgn in (-1.0, 1.0):
        p_a = Vector((px, py, pz + 3.92))
        p_b = Vector((px + ux * sgn * 0.42, py + uy * sgn * 0.42, pz + 4.16))
        p_c = Vector((px + ux * sgn * 0.68, py + uy * sgn * 0.68, pz + 4.02))
        _add_strut(bm, p_a, p_b, radius=0.028, r_top=0.024, segments=5, mat_index=mat_iron)
        _add_strut(bm, p_b, p_c, radius=0.024, r_top=0.022, segments=5, mat_index=mat_iron)
        _add_icosphere(bm, (p_c.x, p_c.y, p_c.z + 0.22), radius=0.19, subdivisions=2, mat_index=mat_globe)
        _add_cone_or_frustum(bm, (p_c.x, p_c.y, p_c.z + 0.39), 0.07, 0.015, 0.08, segments=6, mat_index=mat_iron)


def _add_heritage_hex_lantern_lamp(bm, pos, yaw=0.0, mat_iron=4, mat_globe=5):
    """Classic Krestovsky / Martynova black cast-iron hexagonal glass-lantern lamppost (ref_d2_09/10)."""
    px, py, pz = pos
    _add_cone_or_frustum(bm, (px, py, pz - 0.05), 0.24, 0.15, 0.78, segments=6, mat_index=mat_iron)
    _add_strut(bm, (px, py, pz + 0.72), (px, py, pz + 3.85), radius=0.075, r_top=0.048, segments=8, mat_index=mat_iron)
    _add_cone_or_frustum(bm, (px, py, pz + 3.78), 0.14, 0.08, 0.16, segments=6, mat_index=mat_iron)
    # Flared hexagonal frosted-glass lantern cage + peaked cast-iron hood & finial
    _add_cone_or_frustum(bm, (px, py, pz + 3.92), 0.13, 0.22, 0.44, segments=6, mat_index=mat_globe)
    for ki in range(6):
        ka = yaw + ki * (math.tau / 6.0)
        _add_strut(
            bm,
            (px + math.cos(ka) * 0.135, py + math.sin(ka) * 0.135, pz + 3.92),
            (px + math.cos(ka) * 0.225, py + math.sin(ka) * 0.225, pz + 4.36),
            radius=0.016, segments=4, mat_index=mat_iron,
        )
    _add_cone_or_frustum(bm, (px, py, pz + 4.36), 0.26, 0.04, 0.24, segments=6, mat_index=mat_iron)
    _add_strut(bm, (px, py, pz + 4.58), (px, py, pz + 4.76), radius=0.022, r_top=0.008, segments=5, mat_index=mat_iron)


def _add_victory_park_bench(bm, pos, yaw=0.0, mat_iron=4, mat_wood=6):
    """Classic St. Petersburg Victory Park cast-iron & slatted timber bench."""
    px, py, pz = pos
    ux, uy = math.cos(yaw), math.sin(yaw)
    nx, ny = -uy, ux

    def _pt(u, v, dz):
        return Vector((px + ux * u + nx * v, py + uy * u + ny * v, pz + dz))

    for u_leg in (-0.78, 0.0, 0.78):
        _add_strut(bm, _pt(u_leg, -0.22, 0.0), _pt(u_leg, -0.20, 0.44), radius=0.032, segments=5, mat_index=mat_iron)
        _add_strut(bm, _pt(u_leg, 0.22, 0.0), _pt(u_leg, 0.20, 0.44), radius=0.032, segments=5, mat_index=mat_iron)
        _add_strut(bm, _pt(u_leg, -0.22, 0.42), _pt(u_leg, 0.22, 0.42), radius=0.026, segments=5, mat_index=mat_iron)
        _add_strut(bm, _pt(u_leg, -0.20, 0.42), _pt(u_leg, -0.32, 0.88), radius=0.026, segments=5, mat_index=mat_iron)
    for v_s in (-0.14, 0.02, 0.18):
        _add_box(bm, _pt(0.0, v_s, 0.45), (1.92, 0.11, 0.04), yaw=yaw, mat_index=mat_wood)
    for dz_b, v_b in ((0.66, -0.26), (0.82, -0.30)):
        _add_box(bm, _pt(0.0, v_b, dz_b), (1.92, 0.045, 0.12), yaw=yaw, mat_index=mat_wood)


def _add_lebyazhy_rotunda(
    bm, center_xy, yaw_facing_water, z_lawn=1.25, z_water=0.96,
    mat_plaster=1, mat_copper=2, mat_granite=0, mat_gran_dk=8,
):
    """
    Iconic St. Petersburg 8-Column Neoclassical Rotunda Pavilion on Lebyazhy Pond (ref_d2_05!):
      - 2-tier circular granite plinth + wide 6-step lakeside granite staircase descending
        straight to the pond waterline w/ granite cheek walls
      - 8 slender classical alabaster-white columns w/ Attic bases & capitals
      - Circular molded classical entablature & projecting cornice
      - Ribbed oxidized verdigris-copper saucer dome w/ 16 standing-seam ribs & spire finial.
    """
    cx, cy = center_xy
    ux, uy = math.cos(yaw_facing_water), math.sin(yaw_facing_water)  # points straight toward pond water
    nx, ny = -uy, ux

    # 1. 2-tier circular granite plinth (z_lawn - 0.14 .. z_lawn + 0.44m)
    _add_cone_or_frustum(bm, (cx, cy, z_lawn - 0.14), 5.10, 5.05, 0.32, segments=24, mat_index=mat_gran_dk)
    _add_cone_or_frustum(bm, (cx, cy, z_lawn + 0.16), 4.65, 4.60, 0.28, segments=24, mat_index=mat_granite)
    z_flr = z_lawn + 0.44

    # 2. Wide 6-step Karelian granite lakeside staircase descending toward pond water (ref_d2_05!)
    n_steps = 6
    step_w = 5.0
    for si in range(n_steps):
        frac = si / float(n_steps)
        d_out = 4.45 + si * 0.56
        z_top_s = z_flr - frac * (z_flr - (z_water - 0.04))
        z_bot_s = z_water - 0.22
        sx = cx + ux * d_out
        sy = cy + uy * d_out
        _add_box(bm, (sx, sy, 0.5 * (z_top_s + z_bot_s)), (0.62, step_w, max(0.08, z_top_s - z_bot_s)), yaw=yaw_facing_water, mat_index=mat_granite)
    # Flanking sloped granite cheek walls beside lakeside stairs
    for sgn in (-1.0, 1.0):
        for si in range(3):
            d_c = 4.85 + si * 1.12
            z_ch = z_flr + 0.14 - si * 0.22
            px_c = cx + ux * d_c + nx * (sgn * (0.5 * step_w + 0.28))
            py_c = cy + uy * d_c + ny * (sgn * (0.5 * step_w + 0.28))
            _add_box(bm, (px_c, py_c, 0.5 * (z_ch + z_water - 0.18)), (1.16, 0.48, z_ch - (z_water - 0.18)), yaw=yaw_facing_water, mat_index=mat_gran_dk)

    # 3. 8 Slender Neoclassical Alabaster-White Columns on R = 3.62m
    r_col = 3.62
    col_h = 4.65
    for ci in range(8):
        ang = yaw_facing_water + (ci + 0.5) * (math.tau / 8.0)  # open bay directly facing pond stairs!
        px = cx + math.cos(ang) * r_col
        py = cy + math.sin(ang) * r_col
        # Square plinth + Attic molded torus base
        _add_box(bm, (px, py, z_flr + 0.11), (0.66, 0.66, 0.22), yaw=ang, mat_index=mat_plaster)
        _add_cone_or_frustum(bm, (px, py, z_flr + 0.22), 0.32, 0.27, 0.18, segments=12, mat_index=mat_plaster)
        # Tapered 12-sided classical fluted shaft
        _add_cone_or_frustum(bm, (px, py, z_flr + 0.40), 0.245, 0.205, col_h - 0.72, segments=12, mat_index=mat_plaster)
        # Flared classical echinus capital + square abacus
        _add_cone_or_frustum(bm, (px, py, z_flr + col_h - 0.32), 0.21, 0.32, 0.18, segments=12, mat_index=mat_plaster)
        _add_box(bm, (px, py, z_flr + col_h - 0.07), (0.68, 0.68, 0.14), yaw=ang, mat_index=mat_plaster)

    # 4. Circular Molded Classical Entablature & Projecting Cornice (hollow underside ring + ceiling soffit!)
    z_ent = z_flr + col_h
    n_seg = 24
    # Outer architrave + frieze + stepped projecting cornice rings
    _add_cone_or_frustum(bm, (cx, cy, z_ent), 4.02, 4.02, 0.52, segments=n_seg, mat_index=mat_plaster)
    _add_cone_or_frustum(bm, (cx, cy, z_ent + 0.52), 4.18, 4.42, 0.26, segments=n_seg, mat_index=mat_plaster)
    _add_cone_or_frustum(bm, (cx, cy, z_ent + 0.78), 4.42, 4.38, 0.14, segments=n_seg, mat_index=mat_plaster)
    # Recessed interior drum plinth above cornice
    z_dome_base = z_ent + 0.92
    _add_cone_or_frustum(bm, (cx, cy, z_dome_base - 0.02), 4.05, 3.96, 0.24, segments=n_seg, mat_index=mat_plaster)

    # 5. Ribbed Oxidized Verdigris-Copper Saucer Dome (`victory_verdigris_copper`) + 16 Standing-Seam Ribs + Finial
    dome_r = 3.96
    dome_h = 1.62
    n_rings = 6
    ring_verts = []
    for ri in range(n_rings):
        phi = (ri / float(n_rings)) * (0.48 * math.pi)
        rr = dome_r * math.cos(phi)
        zz = z_dome_base + 0.20 + dome_h * math.sin(phi)
        row = [bm.verts.new(Vector((cx + math.cos(k * math.tau / n_seg) * rr, cy + math.sin(k * math.tau / n_seg) * rr, zz))) for k in range(n_seg)]
        ring_verts.append(row)
    apex_v = bm.verts.new(Vector((cx, cy, z_dome_base + 0.20 + dome_h)))
    for ri in range(n_rings - 1):
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            try:
                f = bm.faces.new((ring_verts[ri][k], ring_verts[ri][kn], ring_verts[ri + 1][kn], ring_verts[ri + 1][k]))
                f.material_index = mat_copper
            except ValueError:
                pass
    for k in range(n_seg):
        kn = (k + 1) % n_seg
        try:
            f = bm.faces.new((ring_verts[-1][k], ring_verts[-1][kn], apex_v))
            f.material_index = mat_copper
        except ValueError:
            pass
    # 16 raised standing-seam copper ribs along dome meridians + classical finial spire
    for ki in range(16):
        ka = ki * (math.tau / 16.0)
        pts_rib = []
        for ri in range(6):
            phi = (ri / 5.0) * (0.49 * math.pi)
            rr = (dome_r + 0.03) * math.cos(phi)
            zz = z_dome_base + 0.20 + (dome_h + 0.03) * math.sin(phi)
            pts_rib.append(Vector((cx + math.cos(ka) * rr, cy + math.sin(ka) * rr, zz)))
        for ri in range(len(pts_rib) - 1):
            _add_strut(bm, pts_rib[ri], pts_rib[ri + 1], radius=0.026, r_top=0.020, segments=4, mat_index=mat_copper)
    _add_cone_or_frustum(bm, (cx, cy, z_dome_base + 0.18 + dome_h), 0.24, 0.06, 0.34, segments=10, mat_index=mat_copper)
    _add_icosphere(bm, (cx, cy, z_dome_base + 0.62 + dome_h), radius=0.11, subdivisions=1, mat_index=mat_copper)


def _add_granite_urn_terrace(
    bm, center_xy, yaw, z_base=1.25,
    mat_granite=0, mat_gran_dk=8, mat_plaster=1, mat_lawn=9, mat_leaf=13, mat_flower=17,
):
    """
    Stepped Rough Karelian Granite Pondside Terrace w/ Classical Carved Alabaster-White Stone
    Flower Urns (`ref_d2_06`!): lower granite walk, low front curb, sloped green terrace lawn,
    massive jointed upper granite retaining wall, flanking broad stepped granite staircases &
    4 fluted classical Medici/campana flower urns on square granite corner pedestals.
    """
    cx, cy = center_xy
    ux, uy = math.cos(yaw), math.sin(yaw)  # along shoreline
    nx, ny = -uy, ux                       # +v = inland uphill from pond promenade

    def _pt(u, v, dz):
        return Vector((cx + ux * u + nx * v, cy + uy * u + ny * v, z_base + dz))

    L_wall = 22.0
    # Lower lakeside granite promenade apron + low front granite curb
    _add_box(bm, _pt(0.0, -2.0, -0.05), (L_wall + 8.0, 4.2, 0.12), yaw=yaw, mat_index=mat_granite)
    _add_box(bm, _pt(0.0, 0.15, 0.16), (L_wall + 0.6, 0.56, 0.36), yaw=yaw, mat_index=mat_granite)
    # Sloped lush green lawn terrace between front curb (v=0.4) & upper granite wall (v=4.8)
    vs_lawn = [bm.verts.new(p) for p in (_pt(-0.5 * L_wall, 0.35, 0.26), _pt(0.5 * L_wall, 0.35, 0.26), _pt(0.5 * L_wall, 4.85, 1.18), _pt(-0.5 * L_wall, 4.85, 1.18))]
    try:
        fl = bm.faces.new(vs_lawn)
        fl.material_index = mat_lawn
    except ValueError:
        pass
    # Massive segmented rough Karelian granite upper retaining wall (ref_d2_06 block courses!)
    n_blk = 12
    blk_l = L_wall / n_blk
    for bi in range(n_blk):
        u_b = -0.5 * L_wall + (bi + 0.5) * blk_l
        _add_box(bm, _pt(u_b, 5.15, 0.78), (blk_l - 0.04, 0.68, 1.62), yaw=yaw, mat_index=mat_granite)
    # Upper garden terrace lawn behind retaining wall
    _add_box(bm, _pt(0.0, 7.6, 1.38), (L_wall + 6.0, 4.6, 0.28), yaw=yaw, mat_index=mat_lawn)

    # Flanking broad stepped granite stairways & massive stepped granite cheek blocks at BOTH ends
    for sgn in (-1.0, 1.0):
        u_st = sgn * (0.5 * L_wall + 2.15)
        for si in range(6):
            v_s = 0.45 + si * 0.82
            z_s = 0.20 + si * 0.24
            _add_box(bm, _pt(u_st, v_s, 0.5 * z_s), (3.4, 0.86, z_s + 0.08), yaw=yaw, mat_index=mat_granite)
        # Stepped heavy granite cheek blocks along inner stair edge (exact ref_d2_06 profile!)
        for bi_c, (v_c, h_c) in enumerate(((0.55, 0.52), (1.85, 0.82), (3.25, 1.16), (4.85, 1.62))):
            _add_box(bm, _pt(sgn * (0.5 * L_wall + 0.35), v_c, 0.5 * h_c), (0.85, 1.32, h_c + 0.08), yaw=yaw, mat_index=mat_gran_dk)

    # 4 Classical Carved Alabaster-White Stone Flower Urns (`victory_rotunda_plaster`) on granite pedestals
    for u_urn in (-0.5 * L_wall - 0.35, -0.5 * L_wall + 2.2, 0.5 * L_wall - 2.2, 0.5 * L_wall + 0.35):
        up = _pt(u_urn, 5.15, 1.62)
        _add_box(bm, up + Vector((0.0, 0.0, 0.12)), (0.98, 0.98, 0.24), yaw=yaw, mat_index=mat_granite)
        # Classical turned campana/Medici urn profile (foot -> stem -> wide fluted shallow bowl -> rolled lip)
        _add_cone_or_frustum(bm, up + Vector((0.0, 0.0, 0.24)), 0.34, 0.20, 0.20, segments=12, mat_index=mat_plaster)
        _add_cone_or_frustum(bm, up + Vector((0.0, 0.0, 0.44)), 0.22, 0.64, 0.28, segments=14, mat_index=mat_plaster)
        _add_cone_or_frustum(bm, up + Vector((0.0, 0.0, 0.72)), 0.68, 0.64, 0.10, segments=14, mat_index=mat_plaster)
        # Lush low greenery & blooms tucked inside each carved stone urn
        _add_leaf_spray_cluster(bm, up + Vector((0.0, 0.0, 0.84)), radius=0.46, yaw=yaw, pitch=0.18, mat_index=mat_leaf, seed=int(abs(u_urn) * 17), n_cards=6)
        _add_leaf_spray_cluster(bm, up + Vector((0.0, 0.0, 0.92)), radius=0.28, yaw=yaw + 1.1, pitch=0.25, mat_index=mat_flower, seed=int(abs(u_urn) * 31), n_cards=4)


def _add_lakeside_timber_pavilion_and_jetty(
    bm, pos, yaw, z_lawn=1.25, z_water=0.96,
    mat_wood=6, mat_roof=17, mat_glass=18, mat_glow=5, mat_iron=4, mat_white=1,
):
    """
    Warm timber lakeside chalet/restaurant & timber-pile boat jetty extending over Lebyazhy Pond
    (ref_d2_05 left shore!), complete w/ pitched terracotta hipped roof & 2 moored wooden skiffs.
    """
    px, py, _ = pos
    ux, uy = math.cos(yaw), math.sin(yaw)  # points straight out onto pond water
    nx, ny = -uy, ux

    def _pt(u, v, z):
        return Vector((px + ux * u + nx * v, py + uy * u + ny * v, z))

    # Warm timber lakeside chalet body (set back at u=-6.5..0.5, width 11.5m)
    _add_box(bm, _pt(-3.0, 0.0, z_lawn + 1.95), (7.2, 11.4, 3.90), yaw=yaw, mat_index=mat_wood)
    # Recessed glazed lakeside veranda windows w/ warm interior glow
    _add_box(bm, _pt(0.62, 0.0, z_lawn + 1.85), (0.14, 9.4, 2.35), yaw=yaw, mat_index=mat_glass)
    _add_box(bm, _pt(0.50, 0.0, z_lawn + 1.85), (0.08, 8.8, 2.10), yaw=yaw, mat_index=mat_glow)
    for vm in (-3.2, -1.0, 1.0, 3.2):
        _add_strut(bm, _pt(0.68, vm, z_lawn + 0.65), _pt(0.68, vm, z_lawn + 3.05), radius=0.045, segments=5, mat_index=mat_iron)
    # Pitched hipped terracotta shingle roof w/ generous overhanging eaves (ref_d2_05 left!)
    z_eave = z_lawn + 3.92
    z_ridge = z_lawn + 6.45
    rb = [_pt(-7.3, -6.5, z_eave), _pt(1.5, -6.5, z_eave), _pt(1.5, 6.5, z_eave), _pt(-7.3, 6.5, z_eave)]
    rt = [_pt(-2.9, -2.6, z_ridge), _pt(-2.9, 2.6, z_ridge)]
    vb = [bm.verts.new(p) for p in rb]
    vt = [bm.verts.new(p) for p in rt]
    for fverts in ((vb[0], vb[1], vt[0]), (vb[1], vb[2], vt[1], vt[0]), (vb[2], vb[3], vt[1]), (vb[3], vb[0], vt[0], vt[1])):
        try:
            fr = bm.faces.new(fverts)
            fr.material_index = mat_roof
        except ValueError:
            pass
    # Cantilevered timber lakeside veranda & timber-pile boat jetty extending u=+0.5..+9.5m over water
    _add_box(bm, _pt(3.0, 0.0, z_lawn + 0.16), (5.2, 12.2, 0.24), yaw=yaw, mat_index=mat_wood)
    _add_box(bm, _pt(7.6, -1.8, z_water + 0.42), (4.6, 3.8, 0.20), yaw=yaw, mat_index=mat_wood)
    for u_p in (1.5, 4.8, 6.6, 9.4):
        for v_p in (-4.8, -3.4, -0.2, 4.8):
            if u_p > 5.4 and v_p > 0.2:
                continue
            _add_strut(bm, _pt(u_p, v_p, z_water - 0.55), _pt(u_p, v_p, z_lawn + 0.26 if u_p < 5.4 else z_water + 0.52), radius=0.11, segments=6, mat_index=mat_iron)
    # 2 moored wooden park rowboats beside the jetty
    _add_wooden_skiff_or_shell(bm, (_pt(8.2, 1.4, z_water).x, _pt(8.2, 1.4, z_water).y), yaw=yaw + 0.15, z_water=z_water, length=4.4, is_shell=False, mat_wood=mat_wood, mat_white=mat_white, mat_iron=mat_iron)
    _add_wooden_skiff_or_shell(bm, (_pt(8.6, 3.3, z_water).x, _pt(8.6, 3.3, z_water).y), yaw=yaw - 0.08, z_water=z_water, length=4.4, is_shell=False, mat_wood=mat_wood, mat_white=mat_white, mat_iron=mat_iron)


def _add_arched_wooden_footbridge(bm, center_xy, yaw, span=14.0, width=3.0, z_base=1.24, mat_wood=6, mat_granite=0, mat_iron=4):
    """Gracefully arched St. Petersburg park wooden pedestrian footbridge w/ stone abutments."""
    cx, cy = center_xy
    ux, uy = math.cos(yaw), math.sin(yaw)
    nx, ny = -uy, ux

    def _pt(u, v, dz):
        return Vector((cx + ux * u + nx * v, cy + uy * u + ny * v, z_base + dz))

    n_seg = 10
    crown = 1.25
    # Stone abutments at both bridge ends
    for sgn in (-1.0, 1.0):
        _add_box(bm, _pt(sgn * (0.5 * span + 0.55), 0.0, -0.15), (1.4, width + 0.7, 0.72), yaw=yaw, mat_index=mat_granite)
    # Cambered timber deck segments, curved stringers & balusters
    prev_l = prev_r = None
    for si in range(n_seg + 1):
        t = (si / float(n_seg)) * 2.0 - 1.0  # -1..+1
        u_cur = t * 0.5 * span
        dz = crown * (1.0 - t * t)
        pl = _pt(u_cur, -0.5 * width, dz + 0.96)
        pr = _pt(u_cur, 0.5 * width, dz + 0.96)
        _add_strut(bm, _pt(u_cur, -0.5 * width, dz), pl, radius=0.042, segments=5, mat_index=mat_iron)
        _add_strut(bm, _pt(u_cur, 0.5 * width, dz), pr, radius=0.042, segments=5, mat_index=mat_iron)
        if prev_l is not None:
            _add_strut(bm, prev_l, pl, radius=0.046, segments=5, mat_index=mat_wood)
            _add_strut(bm, prev_r, pr, radius=0.046, segments=5, mat_index=mat_wood)
            _add_strut(bm, prev_l - Vector((0, 0, 0.48)), pl - Vector((0, 0, 0.48)), radius=0.026, segments=4, mat_index=mat_iron)
            _add_strut(bm, prev_r - Vector((0, 0, 0.48)), pr - Vector((0, 0, 0.48)), radius=0.026, segments=4, mat_index=mat_iron)
            t_mid = ((si - 0.5) / float(n_seg)) * 2.0 - 1.0
            u_m = t_mid * 0.5 * span
            dz_m = crown * (1.0 - t_mid * t_mid)
            slope_pitch = -math.atan2(-2.0 * crown * t_mid, 0.5 * span)
            _add_box(bm, _pt(u_m, 0.0, dz_m - 0.06), (span / n_seg + 0.12, width, 0.16), yaw=yaw, pitch=slope_pitch, mat_index=mat_wood)
        prev_l, prev_r = pl, pr


def _add_wooden_skiff_or_shell(bm, pos_xy, yaw=0.0, z_water=0.44, length=4.8, is_shell=False, mat_wood=6, mat_white=1, mat_iron=4):
    """Sleek moored wooden skiff or racing rowing shell resting cleanly on the water surface."""
    cx, cy = pos_xy
    ux, uy = math.cos(yaw), math.sin(yaw)
    nx, ny = -uy, ux
    beam = 0.56 if is_shell else 1.48
    h_hull = 0.30 if is_shell else 0.54
    mi_hull = mat_white if is_shell else mat_wood
    # 5-station double-ended boat hull loft
    stations = ((-0.50, 0.02), (-0.28, 0.78), (0.0, 1.0), (0.28, 0.82), (0.50, 0.05 if is_shell else 0.52))
    rings = []
    for u_f, w_f in stations:
        u = u_f * length
        hw = 0.5 * beam * w_f
        p_keel = Vector((cx + ux * u, cy + uy * u, z_water - 0.08))
        p_l = Vector((cx + ux * u - nx * hw, cy + uy * u - ny * hw, z_water + h_hull))
        p_r = Vector((cx + ux * u + nx * hw, cy + uy * u + ny * hw, z_water + h_hull))
        rings.append((bm.verts.new(p_l), bm.verts.new(p_keel), bm.verts.new(p_r)))
    for i in range(len(rings) - 1):
        l0, k0, r0 = rings[i]
        l1, k1, r1 = rings[i + 1]
        for fv in ((l0, k0, k1, l1), (k0, r0, r1, k1), (l0, l1, r1, r0)):
            try:
                f = bm.faces.new(fv)
                f.material_index = mi_hull
            except ValueError:
                pass
    # Thwarts & resting wooden oars
    for u_t in (-0.18, 0.16):
        _add_box(bm, (cx + ux * (u_t * length), cy + uy * (u_t * length), z_water + h_hull * 0.78), (0.28, beam * 0.78, 0.05), yaw=yaw, mat_index=mat_wood)
    for sgn in (-1.0, 1.0):
        p_o0 = Vector((cx + ux * (-0.32 * length) + nx * (sgn * beam * 0.22), cy + uy * (-0.32 * length) + ny * (sgn * beam * 0.22), z_water + h_hull + 0.05))
        p_o1 = Vector((cx + ux * (0.28 * length) + nx * (sgn * beam * 0.34), cy + uy * (0.28 * length) + ny * (sgn * beam * 0.34), z_water + h_hull + 0.06))
        _add_strut(bm, p_o0, p_o1, radius=0.022, segments=4, mat_index=mat_wood if not is_shell else mat_iron)


def _add_white_swan(bm, pos_xy, yaw=0.0, z_water=0.96, mat_white=1, mat_iron=4):
    """Graceful stylized white swan gliding on Lebyazhy Pond (ref_d2_05!)."""
    cx, cy = pos_xy
    ux, uy = math.cos(yaw), math.sin(yaw)
    _add_icosphere(bm, (cx, cy, z_water + 0.12), radius=0.34, subdivisions=1, scale=(1.45, 0.85, 0.72), mat_index=mat_white)
    p0 = Vector((cx + ux * 0.32, cy + uy * 0.32, z_water + 0.24))
    p1 = Vector((cx + ux * 0.44, cy + uy * 0.44, z_water + 0.56))
    p2 = Vector((cx + ux * 0.56, cy + uy * 0.56, z_water + 0.70))
    _add_strut(bm, p0, p1, radius=0.065, r_top=0.050, segments=5, mat_index=mat_white)
    _add_strut(bm, p1, p2, radius=0.050, r_top=0.045, segments=5, mat_index=mat_white)
    _add_box(bm, (cx + ux * 0.65, cy + uy * 0.65, z_water + 0.67), (0.14, 0.06, 0.05), yaw=yaw, mat_index=mat_iron)


def _add_curved_pond_basin(
    bm, center_uv, rx, ry, tw_fn, z_water=0.96, z_lawn=1.25, z_outer=0.78,
    wobble_seed=0.0, n_pts=44,
    mat_water=3, mat_gran_dk=8, mat_granite=0, mat_lawn=9, mat_reed=10, mat_leaf=13,
):
    """
    Smooth curving mirror-reflective park pond (`victory_pond_water`) edged continuously by:
      - Dark-grey stone retaining curb along the waterline (`ref_d2_04`, `ref_d2_05`)
      - Sculpted green sloping lakeside lawn apron descending cleanly to underlying terrain
      - Continuous `3.8m` perimeter granite/gravel lakeside promenade walkway
      - Sheltered shoreline reed clusters (`coastal_straw` + green blades).
    """
    cu, cv = center_uv
    ring_w = []
    ring_curb_in = []
    ring_curb_out = []
    ring_path_in = []
    ring_path_out = []
    ring_turf_out = []
    ring_skirt = []

    for i in range(n_pts):
        ang = i * (math.tau / n_pts)
        # Gentle natural organic shoreline modulation (smooth low-frequency harmonics)
        mod = (
            1.0
            + 0.08 * math.sin(2.0 * ang + wobble_seed)
            + 0.05 * math.cos(3.0 * ang - wobble_seed * 0.7)
            - 0.03 * math.sin(4.0 * ang + 0.5)
        )
        du = math.cos(ang) * rx * mod
        dv = math.sin(ang) * ry * mod
        # Outward unit normal in (u, v)
        d_len = max(1e-3, math.hypot(du, dv))
        nu, nv = du / d_len, dv / d_len

        def _v(off_m, z):
            wx, wy = tw_fn(cu + du + nu * off_m, cv + dv + nv * off_m)
            return bm.verts.new(Vector((wx, wy, z)))

        ring_w.append(_v(0.25, z_water))
        ring_curb_in.append(_v(0.0, z_lawn))
        ring_curb_out.append(_v(0.68, z_lawn))
        ring_path_in.append(_v(2.8, z_lawn + 0.01))
        ring_path_out.append(_v(6.6, z_lawn + 0.01))
        ring_turf_out.append(_v(16.0, z_lawn - 0.04))
        ring_skirt.append(_v(23.5, z_outer))

        # Subtle shoreline reed clumps every 5th segment in sheltered coves
        if i % 5 == 2:
            wx_r, wy_r = tw_fn(cu + du - nu * 0.65, cv + dv - nv * 0.65)
            for ri in range(5):
                ra = ang + (ri - 2) * 0.55
                rx_p = wx_r + math.cos(ra) * (0.35 + 0.15 * (ri % 2))
                ry_p = wy_r + math.sin(ra) * (0.35 + 0.15 * (ri % 2))
                _add_box(bm, (rx_p, ry_p, z_water + 0.36), (0.04, 0.09, 0.85), yaw=ra, pitch=0.14 * ((ri % 3) - 1), mat_index=mat_reed if ri % 2 == 0 else mat_leaf)

    # Mirror-reflective pond water fan
    wx_c, wy_c = tw_fn(cu, cv)
    v_ctr = bm.verts.new(Vector((wx_c, wy_c, z_water)))
    for i in range(n_pts):
        inext = (i + 1) % n_pts
        try:
            fw = bm.faces.new((v_ctr, ring_w[i], ring_w[inext]))
            fw.material_index = mat_water
        except ValueError:
            pass
        # Curb face dropping into water + curb top + grassy bank + promenade path + outer turf skirt
        strips = (
            (ring_w, ring_curb_in, mat_gran_dk),
            (ring_curb_in, ring_curb_out, mat_gran_dk),
            (ring_curb_out, ring_path_in, mat_lawn),
            (ring_path_in, ring_path_out, mat_granite),
            (ring_path_out, ring_turf_out, mat_lawn),
            (ring_turf_out, ring_skirt, mat_lawn),
        )
        for r0, r1, mi_s in strips:
            try:
                fs = bm.faces.new((r0[i], r0[inext], r1[inext], r1[i]))
                fs.material_index = mi_s
            except ValueError:
                pass


def _build_victory_park_ponds_and_martynova(col, mat_dict, z_sampler=None):
    """
    1-to-1 Photo-Grade Primorsky Victory Park Ponds & Martynova Embankment along Srednyaya Nevka
    (`SPB_Living_Victory_Park_Ponds_And_Martynova`, stage=1, ZERO ENV_01 banned words,
     strictly clear of Batareynaya Alley |v|<=85m, Gazprom Arena, ZSD, Metro Zenit & ALL OSM buildings!):
      1. Лебяжий пруд (Swan Pond, u=610..790, v=+140..+260): mirror-reflective pond (`victory_pond_water`),
         iconic white 8-column neoclassical Rotunda (`victory_rotunda_plaster`) w/ ribbed verdigris
         copper dome (`victory_verdigris_copper`) & stepped granite stairs (`ref_d2_05`),
         stepped rough Karelian granite pondside terrace w/ 4 carved white stone flower urns (`ref_d2_06`),
         warm timber lakeside chalet & boat jetty w/ 2 rowboats, arched wooden footbridge, 4 white swans,
         towering dark blue spruces, weeping willows, white-barked birches, lindens & 3-globe lamps.
      2. Южный пруд (South Pond, u=545..670, v=-305..-200, `ref_d2_04`): natural curving reflective pond,
         stone curb, wooden lakeside viewing deck, arched wooden footbridge, blue spruces, willows,
         birches, benches & 3-globe heritage lamps.
      3. Набережная Мартынова (Northern Krestovsky Shore along Средняя Невка, u=365..775, v=+310..+435,
         X>=2700m, `ref_d2_07` & `ref_d2_10`): mirror-reflective Srednyaya Nevka river channel strip,
         sloped lush green riverbank, sandy coastal park towpath, 3 timber-pile boat & rowing club piers
         w/ 7 moored wooden skiffs & racing shells, black cast-iron railings (`krestovsky_heritage_iron`),
         hexagonal heritage park lamps (`krestovsky_lamp_globe`), benches & mature riverside trees.
    """
    bm = bmesh.new()
    mats_list = [
        mat_dict["victory_fountain_granite"],  # 0 warm Karelian granite (terrace, rotunda steps, paths)
        mat_dict["victory_rotunda_plaster"],   # 1 classical alabaster-white stucco (rotunda & urns)
        mat_dict["victory_verdigris_copper"],  # 2 oxidized verdigris-copper ribbed rotunda dome
        mat_dict["victory_pond_water"],        # 3 mirror-calm olive-slate park pond & river water
        mat_dict["krestovsky_heritage_iron"],  # 4 ornate St. Petersburg black cast iron (lamps/railings/benches)
        mat_dict["krestovsky_lamp_globe"],     # 5 frosted milk-glass heritage lamp globes (diurnal warm glow!)
        mat_dict["wood"],                      # 6 warm timber (piers, jetty, chalet, footbridges, boats)
        mat_dict["steel"],                     # 7 brushed steel cleats/hardware
        mat_dict["granite_dark"],              # 8 dark-grey pond retaining curb stone
        mat_dict["park_lawn"],                 # 9 lush manicured Victory Park lawn & riverbank grass
        mat_dict["coastal_straw"],             # 10 lakeside reeds
        mat_dict["pine_bark"],                 # 11 spruce/willow/linden dark fissured tree bark
        mat_dict["pine_foliage"],              # 12 dark blue spruce evergreen needles
        mat_dict["linden_foliage"],            # 13 rich mid-green willow/linden foliage
        mat_dict["birch_foliage"],             # 14 bright summer birch/willow foliage accent
        mat_dict["birch_bark"],                # 15 white-barked Nordic Silver Birch bark
        mat_dict["granite_light"],             # 16 light grey park gravel/stone promenade
        mat_dict["terracotta_paver"],          # 17 terracotta pitched roof shingles & urn flowers
        mat_dict["shelter_glass"],             # 18 lakeside chalet veranda glazing
        mat_dict["sandy_towpath"],             # 19 warm pale sandy-earth Martynova park towpath (ref_d2_10!)
    ]

    # Exact Gazprom Arena / Batareynaya Road (u, v) coordinate frame (matches lakhta_city_landmarks.py!)
    gx, gy = 2371.5, -1565.4
    yaw_e = math.radians(-5.5)
    ce, se = math.cos(yaw_e), math.sin(yaw_e)

    def _tw(u, v):
        return (gx + u * ce - v * se, gy + u * se + v * ce)

    # ==========================================================================
    # ZONE 1: ЛЕБЯЖИЙ ПРУД (SWAN POND) + 8-COLUMN ROTUNDA + GRANITE URN TERRACE
    #         (Centered at u=698, v=+200; strictly v>=+135m clear of Batareynaya!)
    # ==========================================================================
    z_w1 = 0.96
    z_l1 = 1.25
    _add_curved_pond_basin(
        bm, (698.0, 200.0), rx=74.0, ry=42.0, tw_fn=_tw,
        z_water=z_w1, z_lawn=z_l1, z_outer=0.76, wobble_seed=0.45, n_pts=48,
        mat_water=3, mat_gran_dk=8, mat_granite=16, mat_lawn=9, mat_reed=10, mat_leaf=13,
    )

    # 1a) Iconic White 8-Column Neoclassical Rotunda Pavilion on North-East Promontory (ref_d2_05!)
    rot_xy = _tw(734.0, 238.0)
    # Faces SSW across the glassy pond toward south-shore viewing promenade (u=688, v=149)
    rot_yaw = yaw_e + math.radians(-122.0)
    _add_lebyazhy_rotunda(
        bm, rot_xy, yaw_facing_water=rot_yaw, z_lawn=z_l1, z_water=z_w1,
        mat_plaster=1, mat_copper=2, mat_granite=0, mat_gran_dk=8,
    )

    # 1b) Stepped Rough Karelian Granite Pondside Terrace & 4 Classical Carved White Urns (ref_d2_06!)
    ter_xy = _tw(746.0, 154.0)
    _add_granite_urn_terrace(
        bm, ter_xy, yaw=yaw_e + math.radians(18.0), z_base=z_l1,
        mat_granite=0, mat_gran_dk=8, mat_plaster=1, mat_lawn=9, mat_leaf=13, mat_flower=17,
    )

    # 1c) Warm Timber Lakeside Restaurant / Boathouse & Boat Jetty on West/NW Cove (ref_d2_05 left!)
    pav_xy = _tw(630.0, 224.0)
    _add_lakeside_timber_pavilion_and_jetty(
        bm, (pav_xy[0], pav_xy[1], z_l1), yaw=yaw_e + math.radians(-38.0),
        z_lawn=z_l1, z_water=z_w1,
        mat_wood=6, mat_roof=17, mat_glass=18, mat_glow=5, mat_iron=4, mat_white=1,
    )

    # 1d) Arched Wooden Park Footbridge spanning Eastern Pond Cove
    _add_arched_wooden_footbridge(
        bm, _tw(772.0, 200.0), yaw=yaw_e + math.radians(88.0),
        span=14.0, width=3.0, z_base=z_l1, mat_wood=6, mat_granite=0, mat_iron=4,
    )

    # 1e) 4 Graceful White Swans gliding near the Rotunda reflection (ref_d2_05!)
    for su, sv, syaw in ((724.0, 214.0, -0.6), (719.0, 210.0, -0.2), (706.0, 218.0, 0.8), (694.0, 204.0, -1.3)):
        _add_white_swan(bm, _tw(su, sv), yaw=yaw_e + syaw, z_water=z_w1, mat_white=1, mat_iron=4)

    # 1f) Towering Dark Blue Spruces tightly flanking the Rotunda (exact ref_d2_05 silhouette!)
    rot_spruces = (
        (722.0, 248.0, 17.8, 101), (727.5, 250.5, 16.4, 102),
        (743.0, 246.5, 18.6, 103), (748.5, 243.5, 17.2, 104),
        (753.0, 238.5, 15.8, 105), (716.0, 246.0, 15.2, 106),
        (615.0, 218.0, 14.5, 107), (784.0, 222.0, 15.5, 108),
    )
    for su, sv, sh, ss in rot_spruces:
        sx, sy = _tw(su, sv)
        _add_victory_park_spruce(bm, (sx, sy, z_l1), height=sh, seed=ss, mat_bark=11, mat_needle=12)

    # 1g) White-Barked Birches, Weeping Willows & Lindens framing Lebyazhy Pond (ZERO clay spheres!)
    leb_birches = (
        (736.5, 252.0, 13.5, 201), (731.5, 253.5, 12.8, 202),
        (652.0, 250.0, 11.4, 203), (668.0, 251.5, 12.2, 204),
        (638.0, 150.0, 10.8, 205), (712.0, 145.5, 11.6, 206),
        (768.0, 236.0, 12.0, 207), (788.0, 178.0, 11.2, 208),
    )
    for bu, bv, bh, bs in leb_birches:
        bx, by = _tw(bu, bv)
        _add_nordic_silver_birch(bm, (bx, by, z_l1), height=bh, stems=2 + (bs % 2), seed=bs, mat_bark=15, mat_leaf=14, mat_leaf_alt=13)

    leb_willows = (
        (686.0, 251.0, 10.8, -1.55, 301), (615.0, 186.0, 10.2, 0.25, 302),
        (658.0, 148.5, 10.4, 1.35, 303), (779.0, 164.0, 10.6, 2.45, 304),
    )
    for wu, wv, wh, wy, ws in leb_willows:
        wx, wy_c = _tw(wu, wv)
        _add_weeping_willow(bm, (wx, wy_c, z_l1), height=wh, lean_yaw=yaw_e + wy, seed=ws, mat_bark=11, mat_leaf=13, mat_leaf_alt=14)

    leb_lindens = (
        (606.0, 204.0, 11.8, 401), (620.0, 238.0, 12.4, 402),
        (698.0, 252.0, 12.2, 403), (762.0, 244.0, 12.6, 404),
        (792.0, 198.0, 11.6, 405), (674.0, 146.0, 11.5, 406),
    )
    for lu, lv, lh, ls in leb_lindens:
        lx, ly = _tw(lu, lv)
        _add_boulevard_linden(bm, (lx, ly, z_l1), height=lh, seed=ls, mat_bark=11, mat_leaf=13, mat_leaf_alt=14)

    # 1h) Ornate 3-Globe Heritage Lampposts & Park Benches around Lebyazhy Pond Promenades
    for ang_deg in range(0, 360, 36):
        ar = math.radians(ang_deg)
        lu = 698.0 + math.cos(ar) * 80.5
        lv = 200.0 + math.sin(ar) * 48.0
        # Keep clear of Rotunda plinth, Chalet & Footbridge
        if math.hypot(lu - 734.0, lv - 238.0) < 12.0 or math.hypot(lu - 630.0, lv - 224.0) < 14.0 or math.hypot(lu - 772.0, lv - 200.0) < 9.0:
            continue
        lx, ly = _tw(lu, lv)
        _add_heritage_3globe_lamp(bm, (lx, ly, z_l1), yaw=yaw_e + ar + 0.5 * math.pi, mat_iron=4, mat_globe=5)
        if ang_deg % 72 == 0:
            bu = 698.0 + math.cos(ar + 0.14) * 79.0
            bv = 200.0 + math.sin(ar + 0.14) * 46.8
            bx, by = _tw(bu, bv)
            _add_victory_park_bench(bm, (bx, by, z_l1), yaw=yaw_e + ar + 0.5 * math.pi, mat_iron=4, mat_wood=6)

    # ==========================================================================
    # ZONE 2: ЮЖНЫЙ ПРУД (SOUTH POND — ref_d2_04!)
    #         (Centered at u=606, v=-255; strictly v<=-195m, 0 building overlap!)
    # ==========================================================================
    _add_curved_pond_basin(
        bm, (606.0, -255.0), rx=56.0, ry=36.0, tw_fn=_tw,
        z_water=z_w1, z_lawn=z_l1, z_outer=0.76, wobble_seed=1.85, n_pts=40,
        mat_water=3, mat_gran_dk=8, mat_granite=16, mat_lawn=9, mat_reed=10, mat_leaf=13,
    )

    # 2a) Wooden Lakeside Viewing Deck on North-West Bank (u=568, v=-218)
    dk_xy = _tw(568.0, -218.0)
    dk_yaw = yaw_e + math.radians(-42.0)
    _add_box(bm, (dk_xy[0], dk_xy[1], z_l1 - 0.04), (10.5, 5.2, 0.22), yaw=dk_yaw, mat_index=6)
    d_ux, d_uy = math.cos(dk_yaw), math.sin(dk_yaw)
    d_nx, d_ny = -d_uy, d_ux
    for sgn in (-1.0, 1.0):
        px_d = dk_xy[0] + d_ux * (sgn * 4.6) + d_nx * (-2.2)
        py_d = dk_xy[1] + d_uy * (sgn * 4.6) + d_ny * (-2.2)
        _add_strut(bm, (px_d, py_d, z_w1 - 0.5), (px_d, py_d, z_l1 + 0.02), radius=0.11, segments=6, mat_index=4)
    # Cast-iron waterside railing along viewing deck edge
    _add_spb_x_railing_run(
        bm,
        (dk_xy[0] - d_ux * 5.0 - d_nx * 2.4, dk_xy[1] - d_uy * 5.0 - d_ny * 2.4),
        (dk_xy[0] + d_ux * 5.0 - d_nx * 2.4, dk_xy[1] + d_uy * 5.0 - d_ny * 2.4),
        z_base=z_l1 + 0.05, mat_iron=4,
    )
    _add_victory_park_bench(bm, (dk_xy[0] - d_ux * 2.4 + d_nx * 1.4, dk_xy[1] - d_uy * 2.4 + d_ny * 1.4, z_l1 + 0.07), yaw=dk_yaw + math.pi, mat_iron=4, mat_wood=6)
    _add_victory_park_bench(bm, (dk_xy[0] + d_ux * 2.4 + d_nx * 1.4, dk_xy[1] + d_uy * 2.4 + d_ny * 1.4, z_l1 + 0.07), yaw=dk_yaw + math.pi, mat_iron=4, mat_wood=6)

    # 2b) Arched Wooden Pedestrian Footbridge on Eastern Cove of South Pond
    _add_arched_wooden_footbridge(
        bm, _tw(660.0, -254.0), yaw=yaw_e + math.radians(85.0),
        span=13.5, width=2.8, z_base=z_l1, mat_wood=6, mat_granite=0, mat_iron=4,
    )

    # 2c) South Pond Spruces, Weeping Willows, Birches, Lindens, 3-Globe Lamps & Benches (ref_d2_04!)
    for su, sv, sh, ss in (
        (652.0, -214.0, 16.2, 501), (662.0, -220.0, 15.0, 502),
        (668.0, -228.0, 16.8, 503), (642.0, -210.0, 14.4, 504),
        (542.0, -242.0, 15.4, 505), (546.0, -276.0, 14.8, 506),
    ):
        sx, sy = _tw(su, sv)
        _add_victory_park_spruce(bm, (sx, sy, z_l1), height=sh, seed=ss, mat_bark=11, mat_needle=12)

    for wu, wv, wh, wy, ws in (
        (596.0, -210.0, 10.2, -1.6, 511), (632.0, -298.0, 10.6, 1.5, 512),
        (556.0, -288.0, 9.8, 0.7, 513),
    ):
        wx, wy_c = _tw(wu, wv)
        _add_weeping_willow(bm, (wx, wy_c, z_l1), height=wh, lean_yaw=yaw_e + wy, seed=ws, mat_bark=11, mat_leaf=13, mat_leaf_alt=14)

    for bu, bv, bh, bs in (
        (618.0, -208.0, 11.4, 521), (582.0, -299.0, 11.0, 522),
        (654.0, -288.0, 11.8, 523), (544.0, -260.0, 10.6, 524),
    ):
        bx, by = _tw(bu, bv)
        _add_nordic_silver_birch(bm, (bx, by, z_l1), height=bh, stems=2, seed=bs, mat_bark=15, mat_leaf=14, mat_leaf_alt=13)

    for lu, lv, lh, ls in ((608.0, -301.0, 11.8, 531), (566.0, -300.0, 11.2, 532), (668.0, -274.0, 11.5, 533)):
        lx, ly = _tw(lu, lv)
        _add_boulevard_linden(bm, (lx, ly, z_l1), height=lh, seed=ls, mat_bark=11, mat_leaf=13, mat_leaf_alt=14)

    for ang_deg in range(20, 360, 45):
        ar = math.radians(ang_deg)
        lu = 606.0 + math.cos(ar) * 63.0
        lv = -255.0 + math.sin(ar) * 42.5
        if math.hypot(lu - 568.0, lv - (-218.0)) < 10.0 or math.hypot(lu - 660.0, lv - (-254.0)) < 9.0:
            continue
        lx, ly = _tw(lu, lv)
        _add_heritage_3globe_lamp(bm, (lx, ly, z_l1), yaw=yaw_e + ar + 0.5 * math.pi, mat_iron=4, mat_globe=5)
        if ang_deg % 90 == 20:
            bx, by = _tw(606.0 + math.cos(ar + 0.16) * 61.5, -255.0 + math.sin(ar + 0.16) * 41.2)
            _add_victory_park_bench(bm, (bx, by, z_l1), yaw=yaw_e + ar + 0.5 * math.pi, mat_iron=4, mat_wood=6)

    # ==========================================================================
    # ZONE 3: НАБЕРЕЖНАЯ МАРТЫНОВА ALONG СРЕДНЯЯ НЕВКА (ref_d2_07, ref_d2_10!)
    #         (u=365..775, v=+310..+440 -> X=2700..3140m strictly east of seawall!)
    # ==========================================================================
    z_riv = 0.44   # Mirror-reflective Srednyaya Nevka channel cleanly above 0.28..0.32m shelf
    z_bank = 1.38  # Lush green Martynova embankment crest & compacted granite screenings towpath
    u_starts = list(range(365, 785, 10))
    n_mu = len(u_starts)

    # Sloped green riverbank, compacted granite-screenings park towpath (`park_gravel_otsev`),
    # upper green verge & Srednyaya Nevka river water strip
    profile_specs = (
        (304.0, 0.30),   # 0 south turf skirt grounding cleanly to terrain
        (319.5, z_bank), # 1 south edge of compacted gravel park towpath (otsev)
        (326.8, z_bank), # 2 north edge of compacted gravel park towpath (keeps riverbank trees on grass verge!)
        (335.5, z_bank), # 3 embankment crest & railing line
        (357.5, z_riv + 0.04), # 4 green grassy riverbank toe meeting waterline
        (359.0, z_riv),  # 5 river water south edge
        (438.0, z_riv),  # 6 river water north edge (80m wide Srednyaya Nevka channel!)
    )

    def _mart_path_bend(u_m):
        # Gentle organic park-path curve around existing mature riverbank tree at u~569m
        return -3.6 * math.exp(-((u_m - 569.0) / 14.0) ** 2)

    m_rows = []
    for idx_p, (v_p, z_p) in enumerate(profile_specs):
        row_v = []
        for u_m in u_starts:
            # Subtle organic riverfront curve along Martynova Embankment
            v_curv = v_p + 5.5 * math.sin((u_m - 365.0) * 0.0085)
            if idx_p in (1, 2):
                v_curv += _mart_path_bend(float(u_m))
            wx, wy = _tw(float(u_m), v_curv)
            row_v.append(bm.verts.new(Vector((wx, wy, z_p))))
        m_rows.append(row_v)

    strip_mats = (
        (0, 1, 9),   # south green park turf slope
        (1, 2, 19),  # compacted St. Petersburg granite screenings park towpath (`park_gravel_otsev`)
        (2, 3, 9),   # lush embankment grass verge (all riverside trees & lamps sit cleanly on grass!)
        (3, 4, 9),   # lush sloped green riverbank descending to Srednyaya Nevka
        (4, 5, 8),   # subtle natural stone/gravel water edge
        (5, 6, 3),   # mirror-reflective Srednyaya Nevka water surface (`victory_pond_water`)
    )
    for r0_i, r1_i, mi_m in strip_mats:
        for j in range(n_mu - 1):
            try:
                fm = bm.faces.new((m_rows[r0_i][j], m_rows[r0_i][j + 1], m_rows[r1_i][j + 1], m_rows[r1_i][j]))
                fm.material_index = mi_m
            except ValueError:
                pass

    def _mart_v(u_m, v_base):
        return v_base + 5.5 * math.sin((u_m - 365.0) * 0.0085)

    # Low riverside shrub & reed drifts along the sloped green Martynova riverbank (ref_d2_10!)
    for ui_s, u_s in enumerate(range(380, 765, 16)):
        sx, sy = _tw(float(u_s), _mart_v(float(u_s), 344.5 + 3.0 * math.sin(ui_s * 1.4)))
        _add_leaf_spray_cluster(bm, Vector((sx, sy, 0.98)), radius=1.35 + 0.35 * (ui_s % 3), yaw=yaw_e + ui_s * 0.7, pitch=0.05, mat_index=13 if ui_s % 2 == 0 else 14, seed=600 + ui_s, n_cards=6)
        if ui_s % 2 == 0:
            rx, ry = _tw(float(u_s + 4.0), _mart_v(float(u_s + 4.0), 357.2))
            for ri in range(4):
                _add_box(bm, (rx + (ri - 1.5) * 0.38, ry + (ri % 2) * 0.25, z_riv + 0.38), (0.04, 0.09, 0.88), yaw=yaw_e + ri * 0.6, pitch=0.14, mat_index=10 if ri % 2 == 0 else 13)

    # Black Cast-Iron Waterfront Railings (`krestovsky_heritage_iron`), Hexagonal Heritage Park Lamps
    # (`krestovsky_lamp_globe`) & Benches lining Martynova Towpath
    pier_us = (435.0, 555.0, 675.0)
    for u_seg in range(375, 760, 22):
        # Leave clean openings at each timber boat-pier gangway!
        if any(abs((u_seg + 11.0) - pu) < 10.0 for pu in pier_us):
            continue
        p_r0 = _tw(float(u_seg), _mart_v(float(u_seg), 334.6))
        p_r1 = _tw(float(u_seg + 22.0), _mart_v(float(u_seg + 22.0), 334.6))
        _add_spb_x_railing_run(bm, p_r0, p_r1, z_base=z_bank, mat_iron=4)

    for li_m, u_l in enumerate(range(385, 765, 28)):
        lx, ly = _tw(float(u_l), _mart_v(float(u_l), 333.2))
        _add_heritage_hex_lantern_lamp(bm, (lx, ly, z_bank), yaw=yaw_e, mat_iron=4, mat_globe=5)
        if li_m % 2 == 0:
            u_b = float(u_l + 6.5)
            bx, by = _tw(u_b, _mart_v(u_b, 320.2) + _mart_path_bend(u_b))
            _add_victory_park_bench(bm, (bx, by, z_bank), yaw=yaw_e, mat_iron=4, mat_wood=6)

    # 3 Timber-Pile Boat & Rowing Club Piers jutting over Srednyaya Nevka w/ 7 Moored Wooden Skiffs & Rowing Shells!
    for pi_idx, u_p in enumerate(pier_us):
        v_crest = _mart_v(u_p, 334.6)
        v_toe = _mart_v(u_p, 358.0)
        v_tip = _mart_v(u_p, 378.0)
        pier_yaw = yaw_e + 0.5 * math.pi  # points North (+v) out over Srednyaya Nevka!
        # Sloped timber gangway ramp descending from towpath crest to boat-pier deck
        p_ramp = _tw(u_p, 0.5 * (v_crest + v_toe))
        ramp_len = v_toe - v_crest
        ramp_pitch = math.atan2(z_bank - 1.05, ramp_len)
        _add_box(bm, (p_ramp[0], p_ramp[1], 0.5 * (z_bank + 1.05)), (ramp_len + 0.5, 3.2, 0.18), yaw=pier_yaw, pitch=ramp_pitch, mat_index=6)
        # Main timber boat-pier jetty deck extending out over river water + T-head pontoon landing
        p_deck = _tw(u_p, 0.5 * (v_toe + v_tip))
        _add_box(bm, (p_deck[0], p_deck[1], 1.05), (v_tip - v_toe, 4.2, 0.22), yaw=pier_yaw, mat_index=6)
        p_head = _tw(u_p, v_tip)
        _add_box(bm, (p_head[0], p_head[1], 1.05), (4.4, 15.5, 0.24), yaw=pier_yaw, mat_index=6)
        # Heavy dark timber pilings driven into the riverbed + brushed steel mooring bollards
        for v_pile in (v_toe + 3.0, v_toe + 10.0, v_tip - 2.0, v_tip + 1.6):
            for u_off in (-1.9, 1.9):
                px_pl, py_pl = _tw(u_p + u_off, v_pile)
                _add_strut(bm, (px_pl, py_pl, z_riv - 0.8), (px_pl, py_pl, 1.48), radius=0.13, segments=6, mat_index=4)
        for u_hd in (-6.8, -3.5, 3.5, 6.8):
            px_pl, py_pl = _tw(u_p + u_hd, v_tip + 1.6)
            _add_strut(bm, (px_pl, py_pl, z_riv - 0.8), (px_pl, py_pl, 1.52), radius=0.13, segments=6, mat_index=4)
            _add_cone_or_frustum(bm, (px_pl, py_pl, 1.15), 0.14, 0.12, 0.26, segments=8, mat_index=7)
        # Hexagonal lamp welcoming boaters at pier head
        lhx, lhy = _tw(u_p, v_tip - 1.2)
        _add_heritage_hex_lantern_lamp(bm, (lhx, lhy, 1.16), yaw=yaw_e, mat_iron=4, mat_globe=5)
        # Moored wooden skiffs & slender racing rowing shells resting cleanly on Srednyaya Nevka!
        _add_wooden_skiff_or_shell(bm, _tw(u_p - 5.2, v_tip + 4.0), yaw=yaw_e + 0.06, z_water=z_riv, length=4.8, is_shell=False, mat_wood=6, mat_white=1, mat_iron=4)
        _add_wooden_skiff_or_shell(bm, _tw(u_p + 5.2, v_tip + 4.4), yaw=yaw_e - 0.08, z_water=z_riv, length=8.4 if pi_idx == 1 else 4.9, is_shell=(pi_idx == 1), mat_wood=6, mat_white=1, mat_iron=4)
        if pi_idx == 1:
            _add_wooden_skiff_or_shell(bm, _tw(u_p - 1.0, v_tip + 6.4), yaw=yaw_e + 0.04, z_water=z_riv, length=8.6, is_shell=True, mat_wood=6, mat_white=1, mat_iron=4)

    # Mature Riverside Weeping Willows, Lindens & Nordic Birches lining Martynova Park Embankment (ZERO spheres!)
    # Strictly >= 3.0m clear of compacted gravel towpath border on the adjacent green grass verge!
    for ti_m, u_t in enumerate(range(382, 768, 24)):
        v_tr = _mart_v(float(u_t), 313.0) + _mart_path_bend(float(u_t))
        tx, ty = _tw(float(u_t), v_tr)
        kind = ti_m % 3
        if kind == 0:
            _add_weeping_willow(bm, (tx, ty, z_bank - 0.08), height=10.8 + (ti_m % 2) * 1.1, lean_yaw=yaw_e + 1.45, seed=710 + ti_m, mat_bark=11, mat_leaf=13, mat_leaf_alt=14)
        elif kind == 1:
            _add_boulevard_linden(bm, (tx, ty, z_bank - 0.08), height=11.4 + (ti_m % 2) * 0.9, seed=750 + ti_m, mat_bark=11, mat_leaf=13, mat_leaf_alt=14)
        else:
            _add_nordic_silver_birch(bm, (tx, ty, z_bank - 0.08), height=11.0 + (ti_m % 2) * 0.8, stems=2, seed=790 + ti_m, mat_bark=15, mat_leaf=14, mat_leaf_alt=13)

    return _finalize_bmesh_obj(
        bm,
        "Mesh_SPB_Living_Victory_Park_Ponds_And_Martynova",
        "SPB_Living_Victory_Park_Ponds_And_Martynova",
        col,
        mats_list,
        stage=1,
        smooth=False,
    )


# ==============================================================================
# PUBLIC ENTRY POINT
# ==============================================================================
def build_living_world_details(parent_col, mats, total_frames=1440, z_sampler=None):
    """
    Build all Sprint 33 living marine, avian & human-scale promenade details inside
    collection `SPB_Living_World_Details` (`stage = 1`, 0 None slots, 0 TEX_IMAGE).
    """
    col = _get_or_create_collection("SPB_Living_World_Details", parent=parent_col)

    # Resolve all 6 Sprint 33 materials + supporting procedural PBR shaders (0 TEX_IMAGE!)
    mat_dict = {
        "meteor_hull": _resolve_mat(
            mats, ("living_meteor_hull", "visitor_white_sculpt", "podium"),
            "Living_Fallback_MeteorHull",
            base_color=(0.91, 0.94, 0.97, 1.0), metallic=0.06, roughness=0.14, coat=0.95,
        ),
        "wake_foam": _resolve_mat(
            mats, ("living_sea_wake_foam", "park300_fountain_water"),
            "Living_Fallback_SeaWakeFoam",
            base_color=(0.92, 0.96, 0.99, 1.0), metallic=0.0, roughness=0.52,
        ),
        "seagull_white": _resolve_mat(
            mats, ("living_seagull_white", "visitor_white_sculpt"),
            "Living_Fallback_SeagullWhite",
            base_color=(0.92, 0.93, 0.94, 1.0), metallic=0.0, roughness=0.72,
        ),
        "umbrella_stripe": _resolve_mat(
            mats, ("living_umbrella_stripe", "gazprom_sign_blue"),
            "Living_Fallback_UmbrellaStripe",
            base_color=(0.12, 0.44, 0.76, 1.0), metallic=0.0, roughness=0.80,
        ),
        "umbrella_alt": _resolve_mat(
            mats, ("living_umbrella_stripe_warm",),
            "Living_Fallback_UmbrellaAlt",
            base_color=(0.94, 0.91, 0.85, 1.0), metallic=0.0, roughness=0.82,
        ),
        "bike_frame": _resolve_mat(
            mats, ("living_bike_frame",),
            "Living_Fallback_BikeFrame",
            base_color=(0.08, 0.36, 0.72, 1.0), metallic=0.85, roughness=0.22, coat=0.6,
        ),
        "bike_frame_red": _resolve_mat(
            mats, ("peri_acs_red", "living_bike_frame"),
            "Living_Fallback_BikeFrameRed",
            base_color=(0.74, 0.12, 0.14, 1.0), metallic=0.80, roughness=0.24, coat=0.6,
        ),
        "flower_bloom": _resolve_mat(
            mats, ("living_flower_bloom",),
            "Living_Fallback_FlowerBloom",
            base_color=(0.94, 0.56, 0.10, 1.0), metallic=0.0, roughness=0.55,
        ),
        "flower_crimson": _resolve_mat(
            mats, ("living_flower_bloom", "living_flower_crimson"),
            "Living_Fallback_FlowerRose",
            base_color=(0.72, 0.24, 0.32, 1.0), metallic=0.0, roughness=0.58,
        ),
        "flower_violet": _resolve_mat(
            mats, ("living_flower_violet",),
            "Living_Fallback_FlowerLavender",
            base_color=(0.52, 0.36, 0.72, 1.0), metallic=0.0, roughness=0.58,
        ),
        "navy_stripe": _resolve_mat(
            mats, ("living_meteor_navy",),
            "Living_Fallback_NavyStripe",
            base_color=(0.018, 0.075, 0.22, 1.0), metallic=0.14, roughness=0.18, coat=0.90,
        ),
        "cabin_glass": _resolve_mat(
            mats, ("living_marine_cabin_glass",),
            "Living_Fallback_CabinGlass",
            base_color=(0.014, 0.030, 0.052, 1.0), metallic=0.26, roughness=0.04, coat=1.0,
        ),
        "steel": _resolve_mat(
            mats, ("brushed_stainless", "machined_guide_rail_steel", "steel_columns"),
            "Living_Fallback_Steel",
            base_color=(0.72, 0.74, 0.77, 1.0), metallic=0.88, roughness=0.24,
        ),
        "teak_wood": _resolve_mat(
            mats, ("visitor_wood_slat", "oak_slats", "wood_bench"),
            "Living_Fallback_TeakWood",
            base_color=(0.46, 0.29, 0.15, 1.0), metallic=0.0, roughness=0.58,
        ),
        "cabana_timber": _resolve_mat(
            mats, ("visitor_wood_slat", "wood_bench"),
            "Living_Fallback_CabanaTimber",
            base_color=(0.64, 0.50, 0.34, 1.0), metallic=0.0, roughness=0.72,
        ),
        "sail_white": _resolve_mat(
            mats, ("gazprom_etfe_membrane", "visitor_white_sculpt"),
            "Living_Fallback_SailWhite",
            base_color=(0.94, 0.94, 0.91, 1.0), metallic=0.0, roughness=0.64,
        ),
        "gull_slate": _resolve_mat(
            mats, ("mullion_dark",),
            "Living_Fallback_GullSlate",
            base_color=(0.24, 0.27, 0.31, 1.0), metallic=0.0, roughness=0.76,
        ),
        "gull_beak": _resolve_mat(
            mats, ("liebherr_yellow",),
            "Living_Fallback_GullBeak",
            base_color=(0.88, 0.64, 0.12, 1.0), metallic=0.0, roughness=0.45,
        ),
        "bike_tire": _resolve_mat(
            mats, ("road_asphalt",),
            "Living_Fallback_BikeTire",
            base_color=(0.06, 0.06, 0.07, 1.0), metallic=0.0, roughness=0.85,
        ),
        "saddle_leather": _resolve_mat(
            mats, ("tree_trunk_bark",),
            "Living_Fallback_SaddleLeather",
            base_color=(0.20, 0.11, 0.06, 1.0), metallic=0.0, roughness=0.52,
        ),
        "brass_optics": _resolve_mat(
            mats, ("tmd_mass_gold_steel", "bronze_dark"),
            "Living_Fallback_BrassOptics",
            base_color=(0.76, 0.58, 0.24, 1.0), metallic=0.92, roughness=0.22,
        ),
        "metal_dark": _resolve_mat(
            mats, ("metal_dark", "mullion_dark", "mullion"),
            "Living_Fallback_MetalDark",
            base_color=(0.12, 0.13, 0.15, 1.0), metallic=0.76, roughness=0.36,
        ),
        "granite_planter": _resolve_mat(
            mats, ("park300_granite_warm", "promenade_granite", "granite_light"),
            "Living_Fallback_GranitePlanter",
            base_color=(0.56, 0.53, 0.50, 1.0), metallic=0.0, roughness=0.58,
        ),
        "soil_dark": _resolve_mat(
            mats, ("living_mulch_soil",),
            "Living_Fallback_SoilDark",
            base_color=(0.055, 0.036, 0.022, 1.0), metallic=0.0, roughness=0.95,
        ),
        "foliage_green": _resolve_mat(
            mats, ("baltic_birch_foliage", "visitor_foliage_canopy", "phytowall_living_green"),
            "Living_Fallback_FoliageGreen",
            base_color=(0.075, 0.22, 0.065, 1.0), metallic=0.0, roughness=0.68,
        ),
        "foliage_canopy": _resolve_mat(
            mats, ("visitor_foliage_canopy", "baltic_birch_foliage", "phytowall_living_green"),
            "Living_Fallback_FoliageCanopy",
            base_color=(0.11, 0.28, 0.08, 1.0), metallic=0.0, roughness=0.64,
        ),
        "foliage_grass": _resolve_mat(
            mats, ("wetland_reed_foliage", "baltic_birch_foliage"),
            "Living_Fallback_OrnamentalGrass",
            base_color=(0.24, 0.34, 0.13, 1.0), metallic=0.0, roughness=0.62,
        ),
        "cyclist_jacket_cobalt": _resolve_mat(
            mats, ("living_cyclist_jacket_cobalt",),
            "Living_Fallback_CyclistCobalt",
            base_color=(0.06, 0.22, 0.56, 1.0), metallic=0.0, roughness=0.62,
        ),
        "cyclist_jacket_coral": _resolve_mat(
            mats, ("living_cyclist_jacket_coral",),
            "Living_Fallback_CyclistCoral",
            base_color=(0.72, 0.18, 0.14, 1.0), metallic=0.0, roughness=0.60,
        ),
        "cyclist_jacket_teal": _resolve_mat(
            mats, ("living_cyclist_jacket_teal",),
            "Living_Fallback_CyclistTeal",
            base_color=(0.06, 0.38, 0.36, 1.0), metallic=0.0, roughness=0.62,
        ),
        "cyclist_jacket_slate": _resolve_mat(
            mats, ("living_cyclist_jacket_slate",),
            "Living_Fallback_CyclistSlate",
            base_color=(0.14, 0.17, 0.23, 1.0), metallic=0.0, roughness=0.64,
        ),
        "cyclist_shorts": _resolve_mat(
            mats, ("living_cyclist_shorts",),
            "Living_Fallback_CyclistShorts",
            base_color=(0.055, 0.060, 0.072, 1.0), metallic=0.0, roughness=0.74,
        ),
        "cyclist_skin": _resolve_mat(
            mats, ("living_cyclist_skin",),
            "Living_Fallback_CyclistSkin",
            base_color=(0.74, 0.54, 0.42, 1.0), metallic=0.0, roughness=0.52,
        ),
        "cyclist_helmet_white": _resolve_mat(
            mats, ("living_cyclist_helmet_white",),
            "Living_Fallback_CyclistHelmetWhite",
            base_color=(0.90, 0.92, 0.94, 1.0), metallic=0.08, roughness=0.20, coat=0.85,
        ),
        "cyclist_helmet_graphite": _resolve_mat(
            mats, ("living_cyclist_helmet_graphite",),
            "Living_Fallback_CyclistHelmetGraphite",
            base_color=(0.14, 0.16, 0.19, 1.0), metallic=0.18, roughness=0.22, coat=0.80,
        ),
        "cyclist_helmet_silver": _resolve_mat(
            mats, ("living_cyclist_helmet_silver",),
            "Living_Fallback_CyclistHelmetSilver",
            base_color=(0.66, 0.69, 0.73, 1.0), metallic=0.35, roughness=0.20, coat=0.85,
        ),
        "wayfinding_blue": _resolve_mat(
            mats, ("living_spb_wayfinding_blue",),
            "Living_Fallback_WayfindingBlue",
            base_color=(0.022, 0.135, 0.38, 1.0), metallic=0.10, roughness=0.26, coat=0.6,
        ),
        "wayfinding_glow": _resolve_mat(
            mats, ("gazprom_sign_white_glow", "plaza_warm_led"),
            "Living_Fallback_WayfindingGlow",
            base_color=(0.94, 0.96, 0.98, 1.0), metallic=0.0, roughness=0.25,
            emission_color=(0.92, 0.96, 1.0, 1.0), emission_strength=3.2,
        ),
        "nav_red": _resolve_mat(
            mats, ("living_nav_red",),
            "Living_Fallback_NavRed",
            base_color=(0.95, 0.12, 0.10, 1.0), roughness=0.20,
            emission_color=(1.0, 0.14, 0.10, 1.0), emission_strength=6.5,
        ),
        "nav_green": _resolve_mat(
            mats, ("living_nav_green",),
            "Living_Fallback_NavGreen",
            base_color=(0.10, 0.92, 0.28, 1.0), roughness=0.20,
            emission_color=(0.12, 1.0, 0.34, 1.0), emission_strength=6.5,
        ),
        "nav_white": _resolve_mat(
            mats, ("living_nav_white",),
            "Living_Fallback_NavWhite",
            base_color=(0.98, 0.98, 0.95, 1.0), roughness=0.20,
            emission_color=(1.0, 0.98, 0.92, 1.0), emission_strength=5.5,
        ),
        "birch_bark": _resolve_mat(
            mats, ("nordic_birch_bark", "tree_trunk_bark"),
            "Living_Fallback_BirchBark",
            base_color=(0.82, 0.81, 0.78, 1.0), metallic=0.0, roughness=0.80,
        ),
        "pine_bark": _resolve_mat(
            mats, ("tree_trunk_bark", "visitor_tree_bark"),
            "Living_Fallback_PineBark",
            base_color=(0.24, 0.16, 0.11, 1.0), metallic=0.0, roughness=0.88,
        ),
        "pine_foliage": _resolve_mat(
            mats, ("baltic_pine_foliage", "visitor_foliage_canopy"),
            "Living_Fallback_PineFoliage",
            base_color=(0.06, 0.14, 0.05, 1.0), metallic=0.0, roughness=0.62,
        ),
        "coastal_boulder": _resolve_mat(
            mats, ("breakwater_boulder", "park300_shore_boulder", "waterfront_granite"),
            "Living_Fallback_CoastalBoulder",
            base_color=(0.38, 0.36, 0.34, 1.0), metallic=0.0, roughness=0.76,
        ),
        "coastal_straw": _resolve_mat(
            mats, ("wetland_reed_foliage", "sandy_beach"),
            "Living_Fallback_CoastalStraw",
            base_color=(0.48, 0.42, 0.24, 1.0), metallic=0.0, roughness=0.78,
        ),
        "bollard_warm_led": _resolve_mat(
            mats, ("plaza_warm_led", "street_lamp_warm"),
            "Living_Fallback_PathBollardWarm",
            base_color=(1.0, 0.80, 0.46, 1.0), metallic=0.0, roughness=0.25,
            emission_color=(1.0, 0.76, 0.38, 1.0), emission_strength=3.6,
        ),
        "forged_iron": _resolve_mat(
            mats, ("crane_dark", "visitor_dark_slot"),
            "Living_Fallback_ForgedIron",
            base_color=(0.06, 0.065, 0.07, 1.0), metallic=0.65, roughness=0.52,
        ),
        "spb_black_iron": _resolve_mat(
            mats, ("tinkoff_visor_charcoal", "visitor_dark_slot"),
            "Living_Fallback_SPB_BlackIron",
            base_color=(0.045, 0.048, 0.055, 1.0), metallic=0.28, roughness=0.50,
        ),
        "terracotta_paver": _resolve_mat(
            mats, ("primorsky_terracotta_paver", "yakhtenny_red_bikelane"),
            "Living_Fallback_TerracottaPaver",
            base_color=(0.50, 0.25, 0.20, 1.0), metallic=0.0, roughness=0.76,
        ),
        "ped_sign_neon": _resolve_mat(
            mats, ("spb_ped_sign_neonyellow",),
            "Living_Fallback_PedSignNeon",
            base_color=(0.86, 0.96, 0.08, 1.0), metallic=0.0, roughness=0.22,
            emission_color=(0.82, 0.95, 0.10, 1.0), emission_strength=0.45,
        ),
        "road_asphalt": _resolve_mat(
            mats, ("road_asphalt",),
            "Living_Fallback_RoadAsphalt",
            base_color=(0.11, 0.115, 0.12, 1.0), metallic=0.0, roughness=0.78,
        ),
        "crosswalk_white": _resolve_mat(
            mats, ("crosswalk_white_paint", "visitor_white_sculpt"),
            "Living_Fallback_CrosswalkWhite",
            base_color=(0.88, 0.89, 0.90, 1.0), metallic=0.0, roughness=0.62,
        ),
        "crosswalk_yellow": _resolve_mat(
            mats, ("hercules_crane_yellow", "crane_yellow"),
            "Living_Fallback_CrosswalkYellow",
            base_color=(0.88, 0.68, 0.08, 1.0), metallic=0.0, roughness=0.58,
        ),
        "sig_amber": _resolve_mat(
            mats, ("street_lamp_warm",),
            "Living_Fallback_SigAmber",
            base_color=(1.0, 0.68, 0.08, 1.0), metallic=0.0, roughness=0.20,
            emission_color=(1.0, 0.64, 0.06, 1.0), emission_strength=5.0,
        ),
        "shelter_glass": _resolve_mat(
            mats, ("atrium_clear_glass", "begovaya_metro_glass"),
            "Living_Fallback_ShelterGlass",
            base_color=(0.76, 0.86, 0.92, 1.0), metallic=0.05, roughness=0.04,
        ),
        "bollard_white": _resolve_mat(
            mats, ("visitor_white_sculpt", "atrium_corian_white"),
            "Living_Fallback_BollardWhite",
            base_color=(0.84, 0.84, 0.82, 1.0), metallic=0.0, roughness=0.66,
        ),
        "linden_foliage": _resolve_mat(
            mats, ("baltic_birch_foliage", "visitor_foliage_canopy"),
            "Living_Fallback_LindenFoliage",
            base_color=(0.12, 0.24, 0.08, 1.0), metallic=0.0, roughness=0.58,
        ),
        "birch_foliage": _resolve_mat(
            mats, ("visitor_foliage_canopy", "baltic_birch_foliage"),
            "Living_Fallback_BirchFoliage",
            base_color=(0.16, 0.30, 0.09, 1.0), metallic=0.0, roughness=0.58,
        ),
        "wood": _resolve_mat(
            mats, ("visitor_wood_slat", "oak_slats", "wood_bench"),
            "Living_Fallback_TimberDeck",
            base_color=(0.44, 0.28, 0.14, 1.0), metallic=0.0, roughness=0.62,
        ),
        "granite_light": _resolve_mat(
            mats, ("park300_granite_warm", "promenade_granite", "granite_light"),
            "Living_Fallback_GraniteLight",
            base_color=(0.56, 0.54, 0.50, 1.0), metallic=0.0, roughness=0.62,
        ),
        "granite_dark": _resolve_mat(
            mats, ("lakhta_waterfront_granite", "waterfront_granite", "granite_dark"),
            "Living_Fallback_GraniteDark",
            base_color=(0.24, 0.24, 0.25, 1.0), metallic=0.0, roughness=0.58,
        ),
        "park_lawn": _resolve_mat(
            mats, ("promenade_lawn", "park_grass", "grass_lawn"),
            "Living_Fallback_ParkLawn",
            base_color=(0.14, 0.30, 0.09, 1.0), metallic=0.0, roughness=0.84,
        ),
        "victory_fountain_granite": _resolve_mat(
            mats, ("victory_fountain_granite", "park300_granite_warm"),
            "Living_Fallback_VictoryGranite",
            base_color=(0.48, 0.35, 0.31, 1.0), metallic=0.0, roughness=0.34,
        ),
        "victory_rotunda_plaster": _resolve_mat(
            mats, ("victory_rotunda_plaster", "visitor_white_sculpt"),
            "Living_Fallback_RotundaPlaster",
            base_color=(0.84, 0.83, 0.80, 1.0), metallic=0.0, roughness=0.52,
        ),
        "victory_verdigris_copper": _resolve_mat(
            mats, ("victory_verdigris_copper",),
            "Living_Fallback_VerdigrisCopper",
            base_color=(0.30, 0.50, 0.40, 1.0), metallic=0.38, roughness=0.44,
        ),
        "victory_pond_water": _resolve_mat(
            mats, ("victory_pond_water",),
            "Living_Fallback_VictoryPondWater",
            base_color=(0.09, 0.14, 0.11, 1.0), metallic=0.0, roughness=0.03,
        ),
        "krestovsky_heritage_iron": _resolve_mat(
            mats, ("krestovsky_heritage_iron", "tinkoff_visor_charcoal"),
            "Living_Fallback_HeritageIron",
            base_color=(0.09, 0.11, 0.13, 1.0), metallic=0.82, roughness=0.34,
        ),
        "krestovsky_lamp_globe": _resolve_mat(
            mats, ("krestovsky_lamp_globe", "plaza_warm_led"),
            "Living_Fallback_LampGlobe",
            base_color=(0.95, 0.92, 0.84, 1.0), metallic=0.0, roughness=0.22,
            emission_color=(1.0, 0.84, 0.58, 1.0), emission_strength=0.45,
        ),
        "sandy_towpath": _resolve_mat(
            mats, ("park_gravel_otsev", "park300_granite_warm"),
            "Living_Fallback_ParkGravelOtsev",
            base_color=(0.64, 0.59, 0.55, 1.0), metallic=0.0, roughness=0.84,
        ),
    }

    created = []

    # 1. Iconic St. Petersburg «Метеор» Hydrofoil + V-Wake
    meteor = _build_meteor_hydrofoil(col, mat_dict, total_frames=total_frames)
    if meteor:
        created.append(meteor)

    # 2. 4 Animated White Sailing Yachts on open Neva Bay
    yacht_routes = (
        # Yacht 01: Hero sloop gliding across Piterland / Yakhtenny bay (visible in corridor_08 & corridor_01!)
        ((1480.0, -1040.0), (1630.0, -1020.0), (1775.0, -1045.0), (1890.0, -1095.0)),
        # Yacht 02: Off Park 300 Lighthouse & Flagpole piers (strictly >280m offshore!)
        ((1320.0, -985.0), (1140.0, -965.0), (960.0, -920.0), (820.0, -860.0)),
        # Yacht 03: Central Neva Bay south of Lakhta Center
        ((460.0, -760.0), (640.0, -860.0), (830.0, -990.0), (980.0, -1100.0)),
        # Yacht 04: Open bay west of Krestovsky Island
        ((1720.0, -1380.0), (1590.0, -1290.0), (1460.0, -1240.0), (1320.0, -1260.0)),
    )
    yacht_lens = (14.5, 13.2, 12.2, 13.8)
    for y_i, (route, ylen) in enumerate(zip(yacht_routes, yacht_lens), start=1):
        y_obj = _build_sailing_yacht(
            col, y_i, mat_dict, route, length_m=ylen,
            heel_rad=0.12 + 0.02 * (y_i % 2), total_frames=total_frames,
        )
        if y_obj:
            created.append(y_obj)

    # 3. 3 Animated Flocks of Baltic Seagulls (36 sculpted birds total)
    created.extend(_build_seagull_flocks(col, mat_dict, total_frames=total_frames))

    # 4. Yakhtenny Bridge Terracotta Bike Lane (4 animated bicycles + 2 parked bikes + 2 brass binoculars)
    created.extend(_build_yakhtenny_bikes_and_belvederes(col, mat_dict, total_frames=total_frames))

    # 5. Park 300 & Piterland Beach Props (16 umbrellas, 28 loungers, 4 cabanas, 1 volleyball court, 10 benches/bins)
    beach_obj = _build_beach_props(col, mat_dict, z_sampler=z_sampler)
    if beach_obj:
        created.append(beach_obj)

    # 6. Kirov Square, «Флагшток» & Lakhta Promenade Props (14 café sets, 10 wayfinding totems, 22 blooming flowerbeds)
    prom_obj = _build_promenade_props(col, mat_dict, z_sampler=z_sampler)
    if prom_obj:
        created.append(prom_obj)

    # 7. Lakhta Center East Plaza & South Waterfront Nordic Coastal Gardens (birches, pines, grasses, boulders, bollards, benches)
    gardens_obj = _build_lakhta_nordic_coastal_gardens(col, mat_dict, z_sampler=z_sampler)
    if gardens_obj:
        created.append(gardens_obj)

    # 8. Primorsky Prospekt & Savushkina St. Streetscape (L-arm crossing gantries, X-railings, shelters, terracotta aprons, boulevard trees)
    prim_obj = _build_primorsky_savushkina_streetscape(col, mat_dict, z_sampler=z_sampler)
    if prim_obj:
        created.append(prim_obj)

    # 9. Primorsky Victory Park Ponds (Lebyazhy Rotunda, Granite Urn Terrace, South Pond) & Martynova Embankment
    vp_obj = _build_victory_park_ponds_and_martynova(col, mat_dict, z_sampler=z_sampler)
    if vp_obj:
        created.append(vp_obj)

    return created
