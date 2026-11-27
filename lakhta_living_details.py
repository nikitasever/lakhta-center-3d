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

    # Piterland East Beach (5 umbrellas + 8 loungers = total 16 umbrellas & 28 loungers!)
    east_u_list = (0.16, 0.33, 0.50, 0.68, 0.84)
    for idx_u, u in enumerate(east_u_list):
        inland_d = 10.5 + (idx_u % 2) * 3.8
        px, py, pz, bay_yaw = _beach_sample(PITERLAND_EAST_BEACH, u, inland_d, 26.0, 0.54)
        _add_beach_umbrella(
            bm, (px, py, pz), yaw=bay_yaw + 0.4 * idx_u, tilt=0.05,
            radius=1.28, height=2.24, mat_canopy=0, mat_stripe_alt=1, mat_pole=2, mat_base=3,
        )
        n_lng = 2 if lounger_count <= 26 else 1
        if idx_u == 4:
            n_lng = max(0, 28 - lounger_count)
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

    return created
